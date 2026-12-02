---
name: cv
description: Tailors the candidate's master resume to one job without breaking its Word layout or adding a page, using only facts from the experience list; also adds new achievements to the list. Use for /cv, "tailor my resume", "resume for this job", or "add this to my experience list".
---

# CV

Read `CLAUDE.md` first. Facts come **only** from `my-data/experience-list.md`. Layout comes **only** from the master resume. Measurements come **only** from `scripts/resume_tool.py` — never by eye.

If the candidate runs `/cv` with nothing else, ask one question: **"Do you want to add something to your experience list, or tailor your resume for a job?"**

## ADD mode

Write what the candidate tells you to `my-data/experience-list.md` as new lines under the right role, ending with `[interview YYYY-MM-DD]`. Show the lines added. Nothing else.

## RESUME mode

One job at a time. If given several, ask which one.

### 1. Job and master
- Open or create the job card (see `CLAUDE.md`). Never work from a title alone.
- Master: `my-data/resumes/Master Resume EN.docx`. If the posting is in Spanish and `Master Resume ES.docx` exists, use that instead and write in Spanish.

### 2. Measure
```
python scripts/resume_tool.py scan "<master>"
python scripts/resume_tool.py measure "<master>"
```
From the output, identify (by reading the text, not guessing):
- the replaceable blocks — bullets, or prose paragraphs if the resume uses prose — per role, with their `idx` and character length;
- the summary paragraph, the background paragraph and the current-title line, **only if they exist**. If one is missing, note it and move on. Picking the wrong paragraph would rewrite the wrong text.
- each block's tense, opening pattern (verb or not) and final punctuation;
- the total character count.

### 3. Map before writing
Choose the experience-list lines that best match the job. Map **every** block (and the summary) to a source line before writing anything. Only lines already in the list can be used.

### 4. Write
- Each replacement is **90–100 % of the length of the text it replaces. Never longer. Aim low.** (A two-way tolerance lets twenty paragraphs each grow a little and the resume spills onto a second page. Shrinking is always safe.)
- Same number of blocks per role as the master. Same tense, opening pattern and punctuation.
- Use the job description's own wording where the fact supports it (ATS filters match exact terms: "SQL", "Power BI", "stakeholder reporting").
- Summary: if it exists, rewrite it for this job under the same rules. A recruiter reads the top third and decides. If there is no summary, do not add one; tell the candidate at the end that adding one to the master is the highest-value change they could make, and that it is their decision.
- Current title: change only if the experience list records more than one variant; pick the one that fits and say why. Never invent a title.
- Do not touch headings, dates, past titles, employer descriptions, education or contact details.

Save the edits as `my-data/jobs/<job-slug>/edits.json` (format documented at the top of `resume_tool.py`).

### 5. Apply and verify
```
python scripts/resume_tool.py apply "<master>" "my-data/jobs/<job-slug>/resume-<company>.docx" "my-data/jobs/<job-slug>/edits.json"
python scripts/resume_tool.py verify "<master>" "my-data/jobs/<job-slug>/resume-<company>.docx" --edits "my-data/jobs/<job-slug>/edits.json" --terms "my-data/jobs/<job-slug>/terms.txt"
```
`terms.txt` holds the job description's key requirements, one per line (tools, skills, domain words), written by you before verifying.

Also check yourself, on the saved file:
- every changed block traces to a specific experience-list line;
- no company, number, title, date or tool appears that is not in the list;
- read the top of the page cold against the job: does it read like someone applying for this job?

If anything fails, fix and re-run. Up to three attempts. If it still fails, tell the candidate exactly what failed instead of handing over the file. If the script says a block was skipped (mixed formatting), give that block's new text for manual pasting.

### If the layout scan said DOES NOT WORK
Skip `apply`. Give the new text as plain text, grouped by role, each showing the first words of the paragraph it replaces, with new and original character counts. All other rules still apply.

### 6. Hand over
- The file (or the text).
- A list: each block → the experience-list line it came from.
- Total characters vs the master's.
- Job terms present and missing.
- What the job asks for that the list does not contain.
- This reminder, always last: **"Read every bullet before you send this. If a line doesn't sound like you, reword it and keep the fact. If a number looks wrong, check it against your experience list. You are the only person who can confirm it is accurate."**

Tick "Resume tailored" in the job card. On the board (see the `track` skill): if the project is not there, add it with `board.py add-project` from the job card. If it is `New`, run `set-status <slug> Preparing`. Then run `done` on its "Tailor resume" ticket. "Review resume in Word or LibreOffice" stays open for the candidate.

## Hard rules
- Never invent anything. You may reword; you may not add.
- Never edit the master or any original file.
- Never change the number of blocks or paragraphs. Never make a paragraph longer than the one it replaces (the title line excepted).
- Never guess a number. "Five-figure" stays "five-figure".
- Never work from a job title alone.
- Never state a page count. PDF converters here use different fonts from Word and report wrong page counts. The total character count is the only reliable page-fit check.
