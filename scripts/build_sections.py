#!/usr/bin/env python3
"""
Build the "Sections" area of the website from the sections/ folder.

USAGE (repository root):   python3 scripts/build_sections.py

FOLDER LAYOUT  (the admin only adds files here and pushes to GitHub)
    sections/
      customised-quizzes/              <- one folder = one section card on Home
        _section.json                  optional: {"title","emoji","description","order","hidden"}
        _src/01-weekly-mock.quiz.txt   quiz files (answers) - this folder is hidden from the live site
        02-another.quiz.txt            (quiz files may also sit directly in the folder)
      infographics/
        01-poshan-tracker.html         opens inside the app
        02-banking-structure.png       image gallery (swipe / zoom)
        03-notes.pdf                   open / download
    Names starting with "_" or "." are ignored. A leading number sets the order (01-, 02- ...).
    Optional per-file overrides in _section.json:
      "items": {"03-notes.pdf": {"title": "Quick notes", "description": "...", "hidden": false, "new": true}}

QUIZ FILE  (*.quiz.txt)  = a few settings lines, then ordinary MCQs in the usual format
    QUIZ: Weekly Mock Test 12            title shown to members
    DESCRIPTION: 25 questions on banking awareness
    TIME: 30                             minutes (countdown + auto-submit). Leave out = no countdown
    NEGATIVE: 0.25                       marks lost per wrong answer (0 or leave out = none)
    OPENS: 2026-12-08 10:00              when the timed attempt opens   (India time unless you add +05:30 / Z)
    CLOSES: 2026-12-10 23:59             when it closes -> AFTER this the same quiz turns into normal practice (no timer)
    ATTEMPTS: 1                          timed attempts allowed during the live window (unlimited = no limit)
    SOLUTIONS: after_submit              or after_close (hide solutions until the quiz closes)
    SHUFFLE: yes                         shuffle question order (default no)
    INSTRUCTIONS: Read every question.   (more lines may follow; each line becomes a bullet; blank line ends it)
    <blank line>
    QUESTION: ...                        <- normal MCQs; TAG is optional here

OUTPUT   data/sections.json   +   data/quizzes/<id>.json
    If the environment variable GA_CONTENT_KEY is set these become *.enc.json (AES-256-GCM),
    exactly like the main question bank.
"""

import json
import os
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mcq_to_json as M  # noqa: E402  (re-use the proven MCQ parser)

ROOT = HERE.parent
DEFAULT_TZ = "+05:30"          # India. Change here if you ever need another zone.
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif"}
HEADER_RE = re.compile(r"^\s*(QUIZ|DESCRIPTION|TIME|NEGATIVE|OPENS|CLOSES|ATTEMPTS|SOLUTIONS|SHUFFLE|INSTRUCTIONS|MONTH|TZ)\s*:\s*(.*?)\s*$")
BODY_START_RE = re.compile(r"^\s*(TEXT|PASSAGE|QUESTION)\s*:")


# ---------------------------------------------------------------- helpers
def warn(msg, path=None, line=None):
    M.gh_warn(msg, str(path) if path else None, line)


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


def quiz_stem(name):
    return re.sub(r"(\.quiz)?\.txt$", "", name, flags=re.I)


def is_quiz_file(name):
    n = name.lower()
    return n.endswith(".txt") and not n.startswith(("readme", "license", "_", "."))


def pretty_title(stem):
    s = re.sub(r"^\d+[-_. ]+", "", stem)
    s = re.sub(r"[-_]+", " ", s).strip()
    return " ".join(w[:1].upper() + w[1:] if w.islower() else w for w in s.split(" ")) or stem


def order_of(name):
    m = re.match(r"^(\d+)", name)
    return int(m.group(1)) if m else 1000


def tz_offset(text):
    t = (text or DEFAULT_TZ).strip().upper()
    if t in ("Z", "UTC"):
        return timezone.utc
    if t == "IST":
        return timezone(timedelta(hours=5, minutes=30))
    m = re.match(r"^([+-])(\d{2}):?(\d{2})$", t)
    if not m:
        raise ValueError(f"unknown time zone '{text}' (use +05:30, Z or IST)")
    delta = timedelta(hours=int(m.group(2)), minutes=int(m.group(3)))
    return timezone(delta if m.group(1) == "+" else -delta)


def parse_dt(text, default_tz, end_of_day=False):
    """'2026-12-08 10:00' / '2026-12-08' / '...T10:00+05:30' -> epoch milliseconds."""
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T](\d{1,2}):(\d{2})(?::(\d{2}))?)?\s*(Z|UTC|IST|[+-]\d{2}:?\d{2})?$", text.strip(), re.I)
    if not m:
        raise ValueError(f"cannot read the date '{text}' (write it like 2026-12-08 10:00)")
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if m.group(4) is None:
        hh, mm, ss = (23, 59, 59) if end_of_day else (0, 0, 0)
    else:
        hh, mm, ss = int(m.group(4)), int(m.group(5)), int(m.group(6) or 0)
    tz = tz_offset(m.group(7)) if m.group(7) else default_tz
    return int(datetime(y, mo, d, hh, mm, ss, tzinfo=tz).timestamp() * 1000)


# ---------------------------------------------------------------- quiz files
def parse_quiz_file(path, rel, slug, tax, report):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    n_header = next((i for i, l in enumerate(lines) if BODY_START_RE.match(l)), len(lines))
    head = {}
    cur = None
    for i, raw in enumerate(lines[:n_header], 1):
        s = raw.strip()
        if not s or s.startswith("#"):
            cur = None if not s else cur
            continue
        m = HEADER_RE.match(raw)
        if m:
            cur = m.group(1)
            head[cur] = [m.group(2)] if m.group(2) else []
        elif cur == "INSTRUCTIONS":
            head[cur].append(s)
        else:
            warn(f"unrecognised line in the quiz settings was ignored: {s[:60]}", rel, i)

    def one(key, default=""):
        v = head.get(key)
        return v[0] if v else default

    problems, fatal = [], []
    title = one("QUIZ") or pretty_title(quiz_stem(path.name))
    try:
        tz = tz_offset(one("TZ", DEFAULT_TZ))
    except ValueError as e:
        fatal.append(str(e)); tz = tz_offset(DEFAULT_TZ)
    opens = closes = 0
    try:
        if one("OPENS"):
            opens = parse_dt(one("OPENS"), tz)
        if one("CLOSES"):
            closes = parse_dt(one("CLOSES"), tz, end_of_day=True)
    except ValueError as e:
        fatal.append(str(e))
    if opens and closes and closes <= opens:
        fatal.append("CLOSES must be later than OPENS")
    minutes = 0
    if one("TIME"):
        try:
            minutes = max(0, int(float(one("TIME"))))
        except ValueError:
            problems.append(f"TIME '{one('TIME')}' is not a number of minutes")
    try:
        negative = max(0.0, float(one("NEGATIVE", "0") or 0))
    except ValueError:
        negative = 0.0; problems.append(f"NEGATIVE '{one('NEGATIVE')}' is not a number")
    att_raw = one("ATTEMPTS", "1").strip().lower()
    attempts = 0 if att_raw in ("unlimited", "0", "any") else (int(att_raw) if att_raw.isdigit() else 1)
    solutions = one("SOLUTIONS", "after_submit").strip().lower()
    if solutions not in ("after_submit", "after_close"):
        problems.append(f"SOLUTIONS '{solutions}' must be after_submit or after_close"); solutions = "after_submit"
    shuffle = one("SHUFFLE", "no").strip().lower() in ("yes", "true", "1", "on")
    for p in problems:
        warn(p, rel)
    if fatal:
        for p in fatal:
            print(f"::error file={rel}::{p} - the quiz was NOT published (a wrong schedule could open it at the wrong time)")
        return None, [], []

    month = M.parse_month(one("MONTH"))
    if not month:
        month = (datetime.fromtimestamp(opens / 1000, tz).month if opens else 1)

    # MCQ part: keep the original line numbers so error messages point to the right line
    body = "\n" * n_header + "\n".join(lines[n_header:]) + "\n"
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(body)
        tmp = Path(f.name)
    try:
        blocks, defaults, stray = M.parse_file(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    for line_no, msg in stray:
        warn(msg, rel, line_no)

    local = {"skipped": [], "warnings": [], "auto": {}, "unmapped": {}}
    qs, seen = [], set()
    for b in blocks:
        rec = M.build_record(b, rel, defaults, month, tax, local)
        if not rec:
            continue
        rec.pop("_unmapped", None)
        if rec["id"] in seen:
            warn("duplicate question inside this quiz skipped", rel, b["line"]); continue
        seen.add(rec["id"])
        for k in ("passage", "solution", "tag"):
            if not rec[k]:
                del rec[k]
        qs.append(rec)
    for s in local["skipped"]:
        warn(f"Quiz question INVALID and skipped - {s['reason']}", s["where"][0], s["where"][1])
    for (p, ln), msg in local["warnings"]:
        if "matched no topic" not in msg:           # categories are optional inside quizzes
            warn(msg, p, ln)

    qid = f"{slug}--{slugify(quiz_stem(path.name))}"
    meta = {
        "type": "quiz", "id": qid, "title": title, "description": one("DESCRIPTION"),
        "instructions": [re.sub(r"^[-•*]\s*", "", x) for x in head.get("INSTRUCTIONS", []) if x.strip()],
        "questions": len(qs), "time": minutes, "negative": negative, "opens": opens, "closes": closes,
        "attempts": attempts, "solutions": solutions, "shuffle": shuffle,
    }
    return meta, qs, local["skipped"]


# ---------------------------------------------------------------- main
def html_title(path):
    try:
        m = re.search(r"<title[^>]*>(.*?)</title>", path.read_text(encoding="utf-8", errors="ignore")[:20000], re.I | re.S)
        return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    except OSError:
        return ""


def main():
    sec_dir = ROOT / "sections"
    out_dir = ROOT / "data"
    topics = json.loads((out_dir / "topics.json").read_text(encoding="utf-8"))
    tm = out_dir / "tag_map.json"
    tax = M.Taxonomy(topics, json.loads(tm.read_text(encoding="utf-8")) if tm.exists() else {})
    key = os.environ.get("GA_CONTENT_KEY", "").strip()
    (out_dir / "quizzes").mkdir(parents=True, exist_ok=True)

    sections, quiz_files, n_invalid, n_bad_quiz = [], {}, 0, 0
    for d in sorted(p for p in sec_dir.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))) if sec_dir.exists() else []:
        cfg = {}
        cj = d / "_section.json"
        if cj.exists():
            try:
                cfg = json.loads(cj.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                warn(f"_section.json is not valid JSON ({e}) - defaults used", cj.relative_to(ROOT))
        if cfg.get("hidden"):
            continue
        overrides = cfg.get("items", {}) or {}
        items = []
        for f in sorted(p for p in d.rglob("*") if p.is_file()):
            relparts = f.relative_to(d).parts
            if any(part.startswith(".") for part in relparts) or f.name.startswith("_"):
                continue
            if any(part.startswith("_") and part != "_src" for part in relparts[:-1]):
                continue
            ov = overrides.get(f.name, {}) or {}
            if ov.get("hidden"):
                continue
            rel = f.relative_to(ROOT)
            ext = f.suffix.lower()
            if is_quiz_file(f.name):
                meta, qs, skipped = parse_quiz_file(f, rel, d.name, tax, {})
                if meta is None:
                    n_bad_quiz += 1; continue
                n_invalid += len(skipped)
                if not qs:
                    warn("this file has no valid questions, so it was NOT published (check the format: QUESTION:, options A. B. C. ..., ANSWER:)", rel); continue
                if ov.get("title"):
                    meta["title"] = ov["title"]
                meta.update({"file": f.name, "order": order_of(f.name), "new": bool(ov.get("new"))})
                quiz_files[meta["id"]] = {"id": meta["id"], "title": meta["title"], "questions": qs}
                items.append(meta)
            elif ext in (".html", ".htm"):
                items.append({"type": "page", "title": ov.get("title") or html_title(f) or pretty_title(f.stem), "description": ov.get("description", ""),
                              "file": f.name, "path": "/".join(("sections", d.name) + relparts), "order": order_of(f.name), "new": bool(ov.get("new"))})
            elif ext in IMAGE_EXT:
                items.append({"type": "image", "title": ov.get("title") or pretty_title(f.stem), "description": ov.get("description", ""),
                              "file": f.name, "path": "/".join(("sections", d.name) + relparts), "order": order_of(f.name), "new": bool(ov.get("new"))})
            elif ext == ".pdf":
                items.append({"type": "pdf", "title": ov.get("title") or pretty_title(f.stem), "description": ov.get("description", ""),
                              "file": f.name, "path": "/".join(("sections", d.name) + relparts), "size": f.stat().st_size, "order": order_of(f.name), "new": bool(ov.get("new"))})
        items.sort(key=lambda x: (x["order"], x["file"].lower()))
        sections.append({"slug": d.name, "title": cfg.get("title") or pretty_title(d.name), "emoji": cfg.get("emoji", "📁"),
                         "description": cfg.get("description", ""), "order": cfg.get("order", 100), "items": items})
    sections.sort(key=lambda s: (s["order"], s["title"].lower()))

    def write(name, obj):
        plain = out_dir / f"{name}.json"
        enc = out_dir / f"{name}.enc.json"
        text = json.dumps(obj, ensure_ascii=False, indent=1)
        plain.parent.mkdir(parents=True, exist_ok=True)
        if key:
            enc.write_text(json.dumps(M.encrypt_text(text, key)), encoding="utf-8")
            plain.unlink(missing_ok=True)
        else:
            plain.write_text(text, encoding="utf-8")
            enc.unlink(missing_ok=True)

    write("sections", {"built": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sections": sections})
    for qid, obj in quiz_files.items():
        write(f"quizzes/{qid}", obj)
    for stale in (out_dir / "quizzes").glob("*.json"):                       # deleted quizzes disappear
        base = stale.name[:-9] if stale.name.endswith(".enc.json") else stale.name[:-5]
        if base not in quiz_files:
            stale.unlink()

    kinds = {}
    for s in sections:
        for it in s["items"]:
            kinds[it["type"]] = kinds.get(it["type"], 0) + 1
    print(f"\n✅ {len(sections)} section(s): " + (", ".join(f"{n} {k}" for k, n in sorted(kinds.items())) or "no items yet")
          + (f"  [ENCRYPTED]" if key else ""))
    for s in sections:
        print(f"   {s['emoji']} {s['title']}: " + ", ".join(f"{it['type']}:{it['title']}" for it in s["items"]))
    if n_invalid:
        print(f"\n⚠️  {n_invalid} invalid quiz question(s) were skipped (see warnings above).")
    if n_bad_quiz:
        print(f"\n❌ {n_bad_quiz} quiz file(s) were NOT published because of a schedule error (see errors above).")


if __name__ == "__main__":
    main()
