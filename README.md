# Job Hunt Agent

An AI job-search system built on Claude skills. It finds remote jobs open to candidates in Latin America, tailors a resume and cover letter to each one without inventing anything, finds the person behind the role, prepares the application form, and tracks every job on a Jira-style board: one project per job, one ticket per pending step, each with a due date.

Built for a data analyst based in Colombia applying mostly in English to **contractor roles abroad (USD)** and **indefinite-term roles with nearshore companies (COP)**. Everything is configurable for other candidates.

## Why this design

Most "AI job hunt" prompts are standalone: each one asks for the resume again, keeps its own idea of who the candidate is, and invents details when it runs out of facts. This project fixes that with three ideas:

1. **One source of truth.** Every claim in every output traces to a line in `experience-list.md`. Skills may reword; they may not add.
2. **A job card as the hand-off.** The posting is captured once, verbatim, and every later step reads it. Nothing asks for the link twice.
3. **Code for anything that must be exact.** Resume layout is measured and edited by `scripts/resume_tool.py`, not by the model's eye, so a tailored resume never gains a line or breaks its Word formatting. The job board is changed only by `scripts/board.py`, which validates every write.

Claude prepares; the candidate decides. No skill submits an application, sends an email or types a password.

## Architecture

```
                      ┌──────────────────────────┐
                      │  /setup  (once)           │
                      │  resumes → experience list│
                      │  interview → search profile│
                      │  standard answers, tracker │
                      └────────────┬─────────────┘
                                   ▼
   9:00 AM Mon–Fri     ┌──────────────────────┐
   scheduled task ───▶ │  /job-alert           │──▶ alerts/YYYY-MM-DD.md
                       │  ATS feeds + LATAM    │──▶ job-history.csv
                       │  boards, Colombia     │
                       │  filter, ghost check  │──▶ board: New projects
                       └──────────┬───────────┘
                                  ▼ candidate picks a job
                       ┌──────────────────────┐
                       │  job card (verbatim)  │  jobs/<slug>/job-card.md
                       └──────────┬───────────┘
          ┌───────────────┬───────┴────────┬────────────────┐
          ▼               ▼                ▼                ▼
        /cv        /cover-letter     /reach-human        /apply
   tailored .docx   letter + sources  contact + drafts  form filled,
   (resume_tool.py)                                     NOT submitted
          └───────────────┴───────┬────────┴────────────────┘
                                  ▼ each skill closes its ticket; candidate confirms actions
                     /track  ──▶ scripts/board.py ──▶ tracker.html
                                (projects, tickets, due dates, streak)
```

## Skills

| Skill | What it does | Replaces the original prompt |
|---|---|---|
| `setup` | Builds `my-data/`: experience list from all resumes + interview, search profile, salary ranges, standard answers, tracker | 3.1 steps 1–5, 1.1 / 2 steps 1–2, 1.2 |
| `job-alert` | Daily search, Colombia/LATAM eligibility filter, contract type, pay vs range, ghost-job risk, strict match score, short alert | 1.1 + 2 (merged) |
| `cv` | Tailors the master resume to one job, same length or shorter, every bullet sourced | 3.1 step 6 |
| `cover-letter` | Short letter, three sourced facts, no AI clichés (EN + ES banned lists) | 3.2 |
| `reach-human` | Finds hiring manager / recruiter, verifies email format, one distinct message per person | 5 |
| `apply` | Fills the application form in the browser from standard answers, stops before Submit | 4 |
| `track` | Turns what the candidate did into board updates (status changes, tickets done), shows overdue tickets | Job Tracker |

Shared rules for all skills are in `CLAUDE.md`.

## The board

`my-data/tracker.html` is a single self-contained page; open it in a browser. Each job is a **project** and each pending step is a **ticket** with a due date and the skill that helps.

- **Today:** overdue tickets (red), tickets due today and the next 7 days, across all jobs.
- **Board:** one column per status, `New → Preparing → Applied → Interviewing → Offer → Hired`, plus a collapsed Closed column (`Rejected`, `No response`, `Discarded`). Click a card to see its tickets and status history.
- **Streak, week calendar, activity feed:** a weekday counts when at least one ticket was completed.

Moving a project to a new status creates that stage's default tickets. For example, `Applied` adds "Find contacts", "Follow-up #1" (+7 days) and "Follow-up #2" (+14 days). Jobs left in `New` for more than 7 days are discarded automatically.

The page is read-only. Claude updates it through `scripts/board.py`, which edits only the JSON inside the page and refuses invalid data:

```bash
python3 scripts/board.py add-project --id acme-data-analyst-20261130 --company "Acme Analytics" --role "Data Analyst" --url https://example.com/jobs/1 --match 72
python3 scripts/board.py set-status acme-data-analyst-20261130 Preparing
python3 scripts/board.py done T-2
python3 scripts/board.py set-status acme-data-analyst-20261130 Applied
python3 scripts/board.py list --overdue
python3 scripts/board.py validate
```

Run `python3 scripts/board.py --help` for every command. Add `--file PATH` to work on another tracker file, for example a copy of `templates/tracker.html` for testing.

## Setup

### Option A — Claude Code (recommended for testing)

```bash
git clone <this repo> job-hunt-agent
cd job-hunt-agent
pip install python-docx
claude
```
Then type `/setup`. Skills in `.claude/skills/` load automatically.

### Option B — Claude desktop app

Connect the `job-hunt-agent` folder to a conversation and ask Claude to run the setup skill. Upload the skills from `.claude/skills/` in Settings if you want them available everywhere.

### Daily alert at 9:00 AM Colombia time

- **Claude desktop app:** ask Claude to create a scheduled task, Monday–Friday at 9:00 AM America/Bogota, that runs the `job-alert` skill on this folder and requires this computer.
- **Claude Code + cron:** use `scripts/daily-alert.sh` (instructions inside).

Run `/job-alert` once by hand and adjust the profile before scheduling it.

## Privacy

All personal data lives in `my-data/`, which is git-ignored. Never commit it. The repo only contains skills, templates and scripts.

## Testing `resume_tool.py`

```bash
python scripts/resume_tool.py scan    "my-data/resumes/Master Resume EN.docx"
python scripts/resume_tool.py measure "my-data/resumes/Master Resume EN.docx"
python scripts/resume_tool.py apply   master.docx out.docx edits.json
python scripts/resume_tool.py verify  master.docx out.docx --edits edits.json --terms terms.txt
```

Guards built in: refuses to overwrite the master, skips any replacement longer than the original, skips bullets with mixed bold/italic, preserves tabs and right-aligned dates on title lines, and fails verification if paragraph count, styles, bullet count or total length change.

## Credits

Adapted and merged from a set of public job-search prompts, then rewritten for LATAM remote hiring, a single source of truth, and deterministic resume editing.
