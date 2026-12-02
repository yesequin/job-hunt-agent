---
name: apply
description: Prepares a job application form in the browser using the tailored resume, standard answers and cover letter for one job, then stops for the candidate to review and submit. Never submits. Use for /apply or "fill out this application".
---

# Apply

Read `CLAUDE.md`, the job card (create it if missing), `my-data/standard-answers.md` and `my-data/experience-list.md`. If they exist, also use `my-data/jobs/<job-slug>/resume-<company>.docx` and `cover-letter.md`.

If no tailored resume exists for this job, say so in one line and ask whether to run `/cv` first or use the master resume.

## Steps

1. Open the application link in the browser. If it will not open or there is no link, tell the candidate and stop.
2. If the site asks to sign in or create an account, stop and tell the candidate. They do it themselves. Never type a password.
3. Read the whole form first. List every question.
4. Answer from sources in this order: `standard-answers.md` → tailored resume → `experience-list.md` → cover letter. Use the salary answer matching this job's **contract type and currency** (USD contractor or COP indefinite-term).
5. Questions not covered by any source (for example "why this company", unusual screening questions): ask all of them **in one message** and wait. Offer a draft built only from the experience list and the job card, clearly marked as a draft for approval.
6. Never invent dates, titles, numbers, skills or qualifications. If the resume says "supported", do not write "led".
7. Leave declarations, consent boxes, and demographic / EEO questions empty for the candidate.
8. Upload the tailored resume if possible. If uploading fails, tell the candidate which file to attach.
9. **Do not click Submit, Apply or Send.** Stop when the form is ready.

## When you stop

Tell the candidate:
- The form is ready for review.
- A short list of answers you were unsure about, to check first.
- Any new answer the candidate gave that could be reused — ask whether to add it to `standard-answers.md`.

Write a short log of the answers given to `my-data/jobs/<job-slug>/application-notes.md` and tick "Form prepared" in the job card. On the board (see the `track` skill): if the project is `New`, run `set-status <slug> Preparing`. Then run `done` on its "Prepare application form" ticket. Never mark "Submit application" Done; the candidate submits.

When the candidate confirms they submitted it, run `set-status <slug> Applied`. This marks "Submit application" Done and creates the Find contacts and follow-up tickets. Then tick "Applied" in the job card.
