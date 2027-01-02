# SECTIONS — add quizzes, pages, images and PDFs (admin guide)

You manage everything by adding files to the `sections/` folder of your GitHub repo. Push → the Action rebuilds → members see it in ~1–2 minutes. **No Sheet or Apps Script change is needed.** Every member sees every section.

## 1. Folder layout

```
sections/
  customised-quizzes/                 ← one folder = one card on Home
    _section.json                     (optional) title, emoji, description, order
    _src/                             quiz files go here (this folder is hidden from the live site)
      01-weekly-mock-12.txt              ← any .txt file is a quiz (.quiz.txt also works)
      02-banking-sprint.txt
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

## 2. Customised quizzes (any `.txt` file)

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

## 6. My quiz / change does not show on the website — checklist

The website shows only what the GitHub Action has **built**. A new or edited file appears only after a green Action run.

1. **Right place?** The file must be a `.txt` inside `sections/<section-folder>/` or `sections/<section-folder>/_src/`.
   * NOT in `data/raw/` — that folder is only for the normal month-wise question bank.
   * NOT at the top of the repo, and not outside `sections/`.
   * Names starting with `_` or `.` (and `README.txt`) are ignored on purpose.
2. **Did the Action run?** GitHub → **Actions** tab → *Build questions and sections*.
   * **No run at all after your push** → your workflow file is the old one. Replace `.github/workflows/build-questions.yml` with the new one (it must contain `"sections/**"` under `paths`), and make sure `scripts/build_sections.py` is in the repo. You can also press **Run workflow** to start it by hand.
   * **Red ✗** → open the run → open the red step → read the line starting with `error` / `warning`. It names the file and line (for example "CLOSES must be later than OPENS", "no valid questions", "ANSWER D is not one of the options").
   * **Green ✓** → continue below.
3. **Did it publish?** Open `data/sections.json` in the repo; the quiz should be listed, with a matching `data/quizzes/<section>--<file>.json`. The commit "Auto-build question bank and sections" should be recent.
4. **Did the site update?** Vercel redeploys after that commit (1–2 minutes). Then **log out and log in again** (sections load at login). Admin check: **Admin Panel → 🎯 Custom quizzes** shows every published quiz with its status, time, negative marking and the **build date the site is serving**. If that date is old, the build or the deploy did not happen.
5. **Editing an existing quiz shows old numbers?** Same cause — it shows the last successful build. Fix the Action error, or run it again.
6. **No Action at all?** Run `python3 scripts/build_sections.py` on your computer and upload the changed `data/sections.json` and `data/quizzes/` folder to GitHub by hand.

## 7. Scheduling cookbook — managing timing, live, upcoming and closed

Everything is controlled by the lines at the top of the quiz file. The status is automatic; you only change dates and push.

| I want … | Write this |
|---|---|
| A timed test in a fixed window | `TIME: 30` · `OPENS: 2026-12-08 10:00` · `CLOSES: 2026-12-10 23:59` · `ATTEMPTS: 1` |
| To announce it early (**upcoming**) | Set `OPENS` in the future. Members see a countdown and cannot start; a "SOON" ribbon appears 3 days before. |
| It to be **live** | Nothing — it goes live at `OPENS` by itself. |
| It to **close** and become practice | Nothing — after `CLOSES` it becomes normal practice (no timer, instant solutions, unlimited). To close it **right now**, set `CLOSES` to a time in the past and push. |
| To extend a running quiz | Change `CLOSES` to a later time and push (members' earlier attempts still count). |
| A test with no countdown but a deadline | Leave out `TIME`, keep `CLOSES` (must be finished by then). |
| Always-available practice quiz | Leave out `OPENS`, `CLOSES` and `TIME`. |
| Solutions hidden until the test ends | `SOLUTIONS: after_close` |
| More than one timed attempt | `ATTEMPTS: 2` (or `unlimited`) |
| Negative marking | `NEGATIVE: 0.25` (¼) · `0.5` (½) · `0` (none) |
| Several tests in order | Number the files: `01-`, `02-`, `03-` |
| To hide / remove a quiz | Rename it to start with `_`, or delete it. |
| Everyone to get a fresh attempt | Save it as a **new file name** (attempt counts belong to the quiz), or raise `ATTEMPTS`. |

Tips
* Times are **India time**. For another zone add `+05:30`-style offsets, e.g. `OPENS: 2026-12-08 10:00 +00:00`.
* Don't change the questions of a quiz after members have attempted it — old results refer to the old questions. Publish a corrected copy under a new file name instead.
* A member who is mid-attempt keeps the deadline they started with, even if you change `TIME` afterwards.
* The admin panel's **🎯 Custom quizzes** tab is your control board: status of every quiz, plus attempts and a leaderboard per quiz.
