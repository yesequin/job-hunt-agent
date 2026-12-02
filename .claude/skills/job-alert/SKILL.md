---
name: job-alert
description: Daily job search for the candidate. Searches employer career pages, ATS feeds and LATAM/remote boards using the approved search profile, filters out jobs not open to Colombia, scores fit, checks ghost-job risk, compares pay with the candidate's USD contractor and COP indefinite-term ranges, writes a short daily alert and adds the kept jobs to the job board as New projects. Use for /job-alert, the 9 AM scheduled run, or "find me jobs".
---

# Job Alert

Read `CLAUDE.md`, `my-data/search-profile.md`, `my-data/experience-list.md` and `my-data/job-history.csv` before searching.

If the search profile is not `APPROVED`, stop and tell the candidate to finish `/setup`.

## 1. Search

Search broadly, by **responsibilities, not titles**. Use every title in the profile (primary, adjacent, off-the-obvious-path, synonyms).

Order of sources:
1. **ATS feeds** for companies in the profile and any company found along the way. Find the company's jobs page, take the company identifier from its address, then open the public feed (Ashby, Greenhouse, Lever URLs are in the profile). Posting dates: Ashby `publishedAt`, Greenhouse `first_published` (not `updated_at`), Lever `createdAt`.
2. **Company career pages** listed in the profile.
3. **LATAM and remote boards** listed in the profile.
4. The Google searches in the profile, and general web search.

LinkedIn is never the core source. If a source cannot be opened, add it to the "Could not reach" list. Never skip it quietly.

## 2. Filter

Read the **full job description** of every candidate job. If only a title or snippet is visible, leave the job out and count it as "unreadable".

Drop a job if any of these is true:
- Open to Colombia is `No` (see `CLAUDE.md`).
- It hits a hard exclusion in the profile.
- It is already in `job-history.csv` with `shown_to_me = yes` and nothing material changed (pay, location, responsibilities, reopened). If something changed, keep it and say what.

## 3. Check each remaining job

- **Ghost risk** `Low` / `Moderate` / `High` / `Unknown`. Check: is it still on the employer's own site or ATS? Real posting date vs board date? Reposted repeatedly (check history)? Talent-pool or "future opportunities" wording? Deadline passed? If it is on boards but gone from the employer's site, it is `High` and must not be recommended. Explain every `High`.
- **Contract type, pay vs range, time-zone overlap, English level** as defined in `CLAUDE.md`.
- **Match score /100**, strict. Weigh responsibilities, seniority, direct experience, skills, location and contract fit, pay fit and the candidate's priorities. Above 90 means genuinely exceptional. A gap the candidate would have to bridge still lowers the score. Every score must be backed by lines in the experience list.

## 4. Write the alert

Keep it short. **Three great jobs beat thirty average ones.** Maximum 5 jobs in total. If nothing good came up, say so and list what was checked.

Save to `my-data/alerts/YYYY-MM-DD.md` in this exact format, then show it in the chat:

```markdown
# Job Alert — YYYY-MM-DD

**Reviewed:** ~N jobs · **Kept:** N · **Dropped (not open to Colombia):** N · **Duplicates/reposts filtered:** N

## 🎯 Apply today
### <Role> — <Company>
- **Match:** XX/100 · **Ghost risk:** Low · **Posted:** YYYY-MM-DD (<source field>)
- **Open to Colombia:** Yes – LATAM · **Contract:** Contractor (USD) · **English:** High
- **Pay:** USD 3,000–3,800/month → **Within range** (or "Not listed")
- **Time zone:** <overlap, if stated>
- **Why it fits:** <1–2 sentences tied to specific lines in experience-list.md>
- **Watch out:** <biggest gap or uncertainty>
- **Apply:** <employer or ATS link>

## 👀 Worth a look
<same format>

## 🔎 Off the obvious path
<only if something genuinely non-obvious was found; say why the unexpected title fits>

## ♻️ Possibly stale
<one line each, with the warning>

---
**Sources searched:** <types and names> · **Could not reach:** <list or "none">
**New titles or companies worth adding to the profile:** <list or "none">
**Market today:** <one line: active / quiet / normal, only if evidence supports it>

Next step: reply with a job name to start → `/cv`, `/cover-letter`, `/reach-human`, `/apply`.
```

## 5. Update history

Append or update one row per job reviewed in `my-data/job-history.csv` (columns in the header). Set `shown_to_me = yes` only for jobs in the alert. Update `last_seen`, `times_seen`, `disappeared` and `reappeared` for jobs seen before. `job_key` = requisition ID if present, otherwise `company|title|location` in lowercase.

## 6. Add the kept jobs to the board

Every kept job (Apply today + Worth a look + Off the obvious path; never Possibly stale) becomes a `New` project on the board. Write them to a temporary JSON file (a list), then run:

```
python3 scripts/board.py add-project --json <file>
python3 scripts/board.py expire-new
```

Each object: `{"id": "<company-role-YYYYMMDD, alert date>", "company", "role", "url" (employer/ATS link), "match" (number), "ghost", "colombia", "contract", "pay", "english", "alertDate": "YYYY-MM-DD", "posted": "YYYY-MM-DD" or null, "why" (one short sentence), "watch" (one short sentence)}`. Copy values from the alert; never add anything that is not in it.

`add-project` skips jobs already on the board (same id or same link) and creates each new job's "Review job card" ticket. `expire-new` moves jobs left in `New` for more than 7 days to `Discarded`. Add one line to the end of the alert: `Board: N added, N already there, N expired.` Never edit the tracker JSON by hand.

## Rules
- Never invent a vacancy, salary, date, link, requisition ID, hiring signal or count. Use `~` for estimates of how many jobs were reviewed, and say "unknown" if you cannot tell.
- Never estimate a salary. `Not listed` when absent.
- Prefer the employer or official ATS link over any board link.
- If the candidate gives feedback on an alert ("too senior", "more fintech", "never show X"), update `search-profile.md`, add a line to its change log, and tell the candidate what changed.
