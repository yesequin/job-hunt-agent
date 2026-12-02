---
name: setup
description: One-time onboarding for the job-hunt system. Builds my-data/ (experience list, search profile with salary ranges, standard answers, tracker) from the candidate's resumes and a short interview. Use when the user says setup, onboarding, start the job hunt, or my-data/ does not exist yet. Also use to resume an unfinished setup.
---

# Setup

Read `CLAUDE.md` first. Work through the stages in order. After each stage, save files and tell the candidate in one line what was saved. The candidate can stop at any point and resume later; when resumed, check which files already exist and continue from the first unfinished stage.

Tell the candidate at the start: setup takes about 30–40 minutes, they can stop any time, and everything stays on their computer in `my-data/`.

## Stage 1 — Create the folder

If `my-data/` does not exist, create it with the structure in `CLAUDE.md` and copy every file from `templates/` into it (except `job-card.md`, which stays a template).

## Stage 2 — Check the resumes

Ask the candidate to put every resume version in `my-data/resumes/`, with the one whose layout all future resumes should follow named `Master Resume EN.docx` (and optionally `Master Resume ES.docx`).

- PDFs: do not reject them. Extract their text for Stage 3, and tell the candidate that only a `.docx` can be used as the format master.
- Run `python scripts/resume_tool.py scan "my-data/resumes/Master Resume EN.docx"` and report the verdict in one line: `works`, `partly works (N blocks with mixed formatting will be skipped)` or `does not work (reason)`. If it does not work, continue anyway: the `cv` skill will hand over text to paste instead of a file.
- Describe the structure back in 3–4 lines (sections, bullets vs paragraphs, how roles are grouped, whether a summary exists). Ask the candidate to confirm.

## Stage 3 — Build the experience list

1. Read **every** resume and document in `my-data/resumes/`, not only the master.
2. Write `my-data/experience-list.md` following its template: one line per distinct thing done, grouped by employer, most recent first, each line ending with its source file.
3. Where versions disagree (title wording, a number, dates), record both under **Contradictions to resolve**. Do not silently pick one.
4. Save the file **before asking any question**.

## Stage 4 — Interview

Fill the gaps. Never ask about anything already in the list.

- One role at a time, most recent first. Up to five questions per role in one message. Roles older than ten years: one question.
- Ask about what resumes leave out: day-to-day work, what changed because of the candidate, numbers (money, people, time, volume, data size), things built or fixed, what people came to them for, tools used.
- Also ask about academic, competition and personal projects (they count as evidence for junior data roles).
- Last question for every role: "What are you proudest of here that your resume undersells?"
- After each role, save the answers to the list with `[interview YYYY-MM-DD]`, say the role is covered, and ask whether to continue.
- Never write down anything the candidate did not say. Never guess a number. Never make a small thing bigger.
- Ask the candidate to resolve each open contradiction.

## Stage 5 — Search profile

Ask these in one message (skip any the candidate already answered):

1. What roles do you want next?
2. What seniority are you aiming for?
3. Remote only, or hybrid/on-site in a Colombian city?
4. Salary ranges, in two forms: **(a)** contractor in USD per month — minimum and target range; **(b)** indefinite-term contract in COP per month — minimum and target range.
5. Industries or company types that interest you?
6. What should never be sent to you?
7. Any career change your resume does not show?
8. Dream companies?
9. What makes one job much better than another?

Then draft `my-data/search-profile.md` from the template, using the experience list and these answers:

- Primary, adjacent and off-the-obvious-path roles, each with one line on why it fits, tied to a line in the experience list. Judge by responsibilities, not keywords.
- Title synonyms.
- Google searches, max 3 titles each, using the corrected `site:` operators in the template.
- Salary table filled with the candidate's own numbers only.

Show the profile and ask for approval. Do not continue until approved. Mark it `Status: APPROVED YYYY-MM-DD`.

## Stage 6 — Standard answers and writing sample

Ask the candidate to fill `my-data/standard-answers.md` (offer to fill it by asking the questions in one message, then write only what they answer). Salary answers must match the search-profile ranges. Ask for a short writing sample for `my-data/writing-sample.md`; if skipped, later drafts use plain professional English.

## Stage 7 — Job board

`my-data/tracker.html` is the job board, copied from `templates/tracker.html` in Stage 1. If it is missing, copy it now. Then follow the setup section of the `track` skill to set the name, the one-line goal and the end date. Tell the candidate in two lines how it works: each job is a project, each pending step is a ticket with a due date, and Claude updates it with `scripts/board.py` when they say what they did.

## Stage 8 — What next

Tell the candidate, briefly:
- which roles in the experience list are still thin;
- how to run each skill: `/job-alert` (adds jobs to the board's New column), `/cv`, `/cover-letter`, `/reach-human`, `/apply`, `/track` (updates the board and shows what is due);
- that the daily alert runs at 9:00 AM Colombia time once scheduled (see README), and to run `/job-alert` once now as a test before scheduling it.
