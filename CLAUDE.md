# Job Hunt Agent — shared rules

This repository is a job-search system run by Claude. Every skill in `.claude/skills/` follows the rules in this file. Read it before running any skill.

## Who this is for

A candidate based in **Colombia**, with no work visa for other countries, applying mostly **in English** (C1). Target roles are:

1. **Contractor roles** with companies abroad, paid in **USD** (often through Deel, Remote, Ontop, Oyster or direct invoicing).
2. **Indefinite-term contracts** (*contrato a término indefinido*) with outsourcing / nearshore companies in Colombia that require high English, paid in **COP**.
3. Other roles, including ones that need little English, are not excluded.

The candidate's own details (name, roles, salary ranges) live in `my-data/`, never in this file.

## Where things live

```
my-data/                      ← private, git-ignored. Never commit it.
├─ experience-list.md         ← SINGLE SOURCE OF TRUTH for every fact about the candidate
├─ search-profile.md          ← approved search profile, salary ranges, exclusions
├─ standard-answers.md        ← reusable answers for application forms
├─ writing-sample.md          ← how the candidate writes
├─ job-history.csv            ← every job already shown in an alert
├─ tracker.html               ← job board: one project per job, tickets with due dates
│                                (data in its save-data block; edit only via scripts/board.py)
├─ resumes/
│  ├─ Master Resume EN.docx   ← format template for English resumes
│  └─ Master Resume ES.docx   ← optional, for Spanish postings
├─ alerts/YYYY-MM-DD.md       ← one daily alert per day
└─ jobs/<job-slug>/           ← one folder per job the candidate acts on
   ├─ job-card.md             ← the posting, saved verbatim (postings expire)
   ├─ resume-<company>.docx
   ├─ cover-letter.md
   ├─ outreach.md
   └─ application-notes.md
```

Templates for every file are in `templates/`. The `setup` skill copies them into `my-data/`.

`<job-slug>` is `company-role-YYYYMMDD` in lowercase with hyphens, for example `acme-data-analyst-20261130`.

## The job card is the hand-off between skills

Every skill that works on one job (`cv`, `cover-letter`, `reach-human`, `apply`) starts the same way:

1. Ask which job, unless it is obvious from the conversation.
2. If `my-data/jobs/<job-slug>/job-card.md` exists, read it and do not ask for the posting again.
3. If it does not exist, create it from `templates/job-card.md`: open the link, save the **full description verbatim**, fill the header fields. If the posting cannot be read, ask the candidate to paste the text. **Never work from a job title alone.**

## Hard rules (all skills)

1. **Never invent anything about the candidate.** Every fact, number, title, date, tool or result must trace to a line in `my-data/experience-list.md` or `my-data/standard-answers.md`. You may reword. You may not add. "Supported" stays "supported". "Five-figure" never becomes "$50,000".
2. **Never invent anything about a job or company**: vacancies, salaries, dates, links, requisition IDs, names, emails or hiring status. If it is not stated, write `Not listed`. Never estimate a salary.
3. **Never claim you searched or opened a source you could not reach.** List what failed.
4. **Never submit, send or apply on the candidate's behalf.** Claude prepares; the candidate clicks Submit and Send.
5. **Never type passwords, create accounts, or tick consent, declaration or demographic boxes.**
6. **Never modify an original file** (master resumes, uploads). Always work on copies.
7. **Language:** write outputs in English unless the posting is in Spanish, in which case write in Spanish and use the ES master resume if it exists. Talk to the candidate in whichever language they write in.
8. **After any action the candidate completes** (applied, reached out, followed up, booked interview, got a reply), update the job board in `my-data/tracker.html` with `scripts/board.py`, following the `track` skill. Never edit the board's JSON by hand. Only mark a ticket Done when the candidate says it happened.

## Location and contract checks (every job)

For every job, determine and show:

- **Open to Colombia:** `Yes – Colombia named` / `Yes – LATAM` / `Yes – worldwide` / `Unclear` / `No`. Read the full posting for phrases like "US only", "must be authorized to work in", "EU residents", "LATAM", "Americas time zones". **Drop jobs marked `No`.** For `Unclear`, keep them only if otherwise strong and say what to verify.
- **Contract type:** `Contractor (USD)` / `Indefinite-term (COP)` / `Fixed-term` / `Freelance / per project` / `Not listed`.
- **Time-zone overlap** with Colombia (UTC-5) when the posting states hours or a time zone.
- **English level required:** `High` / `Medium` / `Low` / `Not stated`. Never exclude a job only because it needs little English.
- **Pay vs target range:** compare any posted pay with the matching range in `search-profile.md` (USD range for contractor roles, COP range for indefinite-term roles). Convert to the same period (monthly or yearly) before comparing. Label `Below range` / `Within range` / `Above range` / `Not listed`.
