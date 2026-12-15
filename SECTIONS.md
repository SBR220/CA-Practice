# SECTIONS — add quizzes, pages, images and PDFs (admin guide)

You manage everything by adding files to the `sections/` folder of your GitHub repo. Push → the Action rebuilds → members see it in ~1–2 minutes. **No Sheet or Apps Script change is needed.** Every member sees every section.

## 1. Folder layout

```
sections/
  customised-quizzes/                 ← one folder = one card on Home
    _section.json                     (optional) title, emoji, description, order
    _src/                             quiz files go here (this folder is hidden from the live site)
      01-weekly-mock-12.quiz.txt
      02-banking-sprint.quiz.txt
  infographics/
    _section.json
    01-poshan-tracker.html            opens inside the app
    02-banking-structure.png          shown in an image gallery
    03-RBI-instruments.png
    04-quick-notes.pdf                open / download
```

* A leading number sets the order (`01-`, `02-` …). Names starting with `_` or `.` are ignored (handy for drafts: rename to `_draft.html`).
* The title comes from the file name (`03-RBI-instruments.png` → "RBI Instruments"; capitals are kept, so write acronyms in CAPITALS). For HTML pages the page's own `<title>` is used.
* `_section.json` example:
  ```json
  {
    "title": "Infographics & Notes",
    "emoji": "🖼️",
    "description": "Quick-revision pages, images and PDFs.",
    "order": 2,
    "hidden": false,
    "items": {
      "01-poshan-tracker.html": { "new": true },
      "04-quick-notes.pdf": { "title": "Payments cheat-sheet", "description": "One page" },
      "old-file.png": { "hidden": true }
    }
  }
  ```
  `"new": true` shows a NEW badge · `"hidden": true` hides a file or (at section level) the whole section.
* To add a new section, just create a new folder. To remove one, delete the folder.

## 2. Customised quizzes (`*.quiz.txt`)

A few settings lines, a blank line, then ordinary MCQs in the **same format as your normal questions** (`TAG:` is optional here).

```
QUIZ: Weekly Mock Test 12
DESCRIPTION: 25 questions on banking awareness
TIME: 30
NEGATIVE: 0.25
OPENS: 2026-12-08 10:00
CLOSES: 2026-12-10 23:59
ATTEMPTS: 1
SOLUTIONS: after_submit
SHUFFLE: yes
INSTRUCTIONS: Read every question carefully.
Each wrong answer costs 1/4 mark.
Your quiz is submitted automatically when time ends.

QUESTION: ...
A. ...
ANSWER: B
SOLUTION: ...
```

| Setting | Meaning | Default |
|---|---|---|
| `QUIZ` | title shown to members | file name |
| `TIME` | minutes; countdown + auto-submit | no time limit |
| `NEGATIVE` | marks lost per wrong answer (`0.25` = ¼) | 0 |
| `OPENS` / `CLOSES` | schedule, **India time** unless you add `+05:30` / `Z`. Date alone is fine (`CLOSES: 2026-12-10` = end of that day) | no schedule |
| `ATTEMPTS` | timed attempts during the live window (`unlimited` allowed) | 1 |
| `SOLUTIONS` | `after_submit`, or `after_close` (hidden until the quiz closes) | after_submit |
| `SHUFFLE` | `yes` shuffles question order | no |
| `INSTRUCTIONS` | one bullet per line; a blank line ends the list | none |

### What members see — the lifecycle

| Stage | When | What happens |
|---|---|---|
| ⏰ **Upcoming** | before `OPENS` | countdown, cannot start. A "SOON" ribbon appears on Home 3 days before. |
| 🔴 **Live** | between `OPENS` and `CLOSES` | **timed attempt** with countdown; no instant answers; auto-submit when time ends; limited by `ATTEMPTS`. A red LIVE ribbon is shown on Home. |
| ✅ **Closed** | after `CLOSES` | the **same quiz automatically becomes normal practice** — no timer, instant solutions, unlimited attempts, PDF download. |
| 🟢 **Open** | quiz has no dates | always available: timed (if `TIME` set) or practice. |

Good to know
* **If the schedule has a mistake** (unreadable date, `CLOSES` before `OPENS`) the quiz is **not published** and the Action shows a red error — a wrong schedule could otherwise open it at the wrong time.
* Time is checked against **server time**, so changing the phone's clock does not unlock a quiz or add minutes. A refresh never restarts the countdown; if time runs out while the member is away, the quiz is submitted automatically when they next log in.
* Re-attempts of a timed result are disabled until the quiz closes.
* Quiz attempts show in the **admin panel → 🎯 Custom quizzes** (attempts, members, average, best, and a **leaderboard** per quiz).
* Quiz questions never appear in the month/topic bank and are not added to "My Mistakes" or "Saved".
* Quiz attempts are saved to the Google Sheet with the label `🎯 <quiz title>` (practice attempts end with `(Practice)`).

## 3. Pages, images, PDFs

* **HTML pages** open inside the app in a sandboxed frame (they cannot read members' data). Pages should be self-contained (inline CSS). Web fonts loaded from your own repo may not load inside the frame; Google Fonts and normal images/CSS work.
* **Images**: use PNG/JPG/WebP, ideally under ~300 KB each so they load fast on mobile data. Members can swipe next/previous, pinch to zoom and save.
* **PDFs** open in a new tab and can be downloaded.

## 4. Protection

Nothing here is paid, so by default files are public URLs (anyone who knows an exact link could open it). Quiz **answers** stay in `_src/` which `vercel.json` hides. If you later set the `GA_CONTENT_KEY` secret (see SETUP.md part 4), the sections index and every quiz file are **encrypted** and only open after login. (Images/HTML/PDF files themselves stay public.)

## 5. Quick start / check it worked

1. Add or edit files under `sections/` → commit & push.
2. GitHub → **Actions** → *Build questions and sections* → green tick (yellow warnings tell you exactly which file/line to fix).
3. Refresh the site, log in → your sections are on Home. 
Local check: `python3 scripts/build_sections.py`.
