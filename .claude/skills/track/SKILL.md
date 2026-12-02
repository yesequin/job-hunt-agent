---
name: track
description: Updates the candidate's job board (my-data/tracker.html), a Jira-style board where each job is a project and each pending step is a ticket with a due date. Turns what the candidate says ("I applied to X", "rejected by Y", "interview Friday with Z", "sent the message") into scripts/board.py commands, and shows overdue tickets at the start of a session. Use for /track, "log what I did", "I applied to…", "what's due", or automatically after another skill's action is confirmed.
---

# Track (the job board)

The board is `my-data/tracker.html`. Its data lives in `<script id="save-data" type="application/json">…</script>`. The page is a read-only viewer: it shows the Today list, the Kanban board, project details, the streak, the week calendar and the activity feed.

**Never edit the JSON by hand.** Every change goes through `scripts/board.py`. It changes only the save-data block, validates before saving, refuses unknown statuses and keeps a `.bak` copy. Run it from the repository root:

```
python3 scripts/board.py <command> ...          # --file defaults to my-data/tracker.html
python3 scripts/board.py --as-of YYYY-MM-DD ...  # when the candidate says it happened on another day
```

## Model

- **Project** = one job. Its id is the job slug (`company-role-YYYYMMDD`), the same as `my-data/jobs/<slug>/`.
- **Project statuses:** `New` → `Preparing` → `Applied` → `Interviewing` → `Offer` → `Hired`. Closed statuses are `Rejected` and `Discarded` (both need `--reason`) and `No response`.
- **Ticket** = one pending step, with a due date and the skill that helps. Ticket statuses: `To do` / `In progress` / `Done` / `Skipped`.

`set-status` creates the default tickets automatically:

| Move to | Tickets created |
|---|---|
| `New` (add-project) | Review job card and confirm it is open to Colombia (due today) |
| `Preparing` | Tailor resume `/cv` · Review resume in Word or LibreOffice · Cover letter `/cover-letter` (Skipped unless `--cover-letter`) · Prepare application form `/apply` · Submit application (due +2 days) |
| `Applied` | Find contacts `/reach-human` (+1) · Follow-up #1 (+7) · Follow-up #2 (+14) |
| `Interviewing` | Prepare for interview · Send thank-you note within 24 h · Log interview outcome (use `--interview DATE`) |
| a closed status | every open ticket of that project → Skipped |

Moving forward closes the open tickets of earlier stages. Review and Submit tickets become Done; the others become Skipped. `expire-new` discards projects left in `New` for more than 7 days, with the reason "Not reviewed in time". They are archived, not deleted.

**Streak:** a weekday counts when at least one ticket was completed that day. Weekends are optional.

## Start of a session

Run `python3 scripts/board.py list --overdue`. If anything is overdue, show it as one short list (ticket, job, due date, skill to run). If nothing is overdue, say nothing about the board.

## What the candidate says → command

| Candidate says | Command |
|---|---|
| "I'll apply to X" / "let's prepare X" | `set-status <slug> Preparing` (add `--cover-letter` if the posting asks for one) |
| "I applied to X" / "I submitted it" | `set-status <slug> Applied` (marks Submit application Done). If X is not on the board, first `add-project` from its job card. |
| "I sent the message to <name>" | `done <ticket>` on that person's "Send message to…" ticket |
| "I followed up with X" | `done` on the next open Follow-up ticket of that project |
| "Interview with X on Friday" | `set-status <slug> Interviewing --interview YYYY-MM-DD` |
| "Interview done" / "sent the thank-you" | `done` on the matching ticket |
| "Offer from X" / "I accepted" | `set-status <slug> Offer` / `set-status <slug> Hired` |
| "Rejected by X" | `set-status <slug> Rejected --reason "<their words, short>"` |
| "Not applying to X" / "posting closed" | `set-status <slug> Discarded --reason "..."` |
| "No answer from X" (after both follow-ups) | `set-status <slug> "No response"` |
| "Skip that" | `skip <ticket> --reason "..."` |
| "I'm working on it" | `start <ticket>` |
| Anything else that needs doing | `add-ticket <slug> --title "..." --type other --due YYYY-MM-DD [--skill /x]` |
| "What's due?" | `list --today`, `list --week` or `list --overdue` |
| "Show X" | `show <slug>` |
| "Change my end date / name" | `set-info --hunt-ends YYYY-MM-DD` / `--player` / `--looking-for` |

Rules:
1. Never mark Done anything the candidate did not say they did. Plans do not count. If it is unclear which job or ticket they mean, run `list` and ask one question.
2. Use the date the candidate gives (`--as-of`, or `--date` on `set-status` and `done`). Otherwise use today.
3. Reply in one line: what changed, plus the next due ticket for that job.
4. If the action belongs to a job folder, also tick the matching box in its `job-card.md`.
5. If `board.py` prints an error, fix the command. Never work around it by editing the JSON.

## Setup (once, from the `setup` skill)

`setup` copies `templates/tracker.html` to `my-data/tracker.html`. Then run:
```
python3 scripts/board.py set-info --player "<first name>" --looking-for "<one line from the search profile>" --hunt-ends <6 weeks from today>
python3 scripts/board.py validate
``` Tell the candidate to open `my-data/tracker.html` in a browser and bookmark it.

## Changes

If the candidate asks to change statuses, default tickets or the design, change `scripts/board.py` and `templates/tracker.html` together. Keep every project, ticket and activity row, and run `validate` afterwards.
