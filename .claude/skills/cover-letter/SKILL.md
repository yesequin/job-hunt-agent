---
name: cover-letter
description: Writes a short, specific cover letter for one job from the candidate's experience list, matching their writing style and avoiding AI-sounding phrases. Use for /cover-letter or when the user asks for a cover letter or motivation letter for a job.
---

# Cover Letter

Read `CLAUDE.md`, then the job card (create it if missing, per `CLAUDE.md`), `my-data/experience-list.md` and `my-data/writing-sample.md`.

If the employer sets a length, format or questions to answer, follow that instead of the structure below. If the posting says not to use AI, tell the candidate before writing anything and stop until they decide.

Language: English (US) by default. If the posting is in Spanish, write in Spanish and use the Spanish banned list below.

## Before writing

**Step 1 — Three facts**, each with the experience-list line it comes from:
- One number to lead with. Never make up a number. If the list has no number, use a concrete moment instead and say so.
- One project, tool or situation directly relevant to this role.
- One thing in the candidate's background most applicants won't have (for example: data skills plus C1 English plus LATAM time zone; an international competition; a domain they know well).

**Step 2 — Company and motivation**
- One concrete thing from the job description — specific enough that swapping the company name would break the sentence. Not the mission statement.
- Why the candidate wants this job. If they have not said, **ask and wait**. Never invent motivation.

Show steps 1 and 2 to the candidate in a few lines before writing.

## Write

- Under 250 words. Three short paragraphs at most: hook, evidence, close.
- No paragraph that only says "I am applying".
- Open with the number or moment from Step 1.
- Say "I did X. It did Y." — not "By doing X, I was able to achieve Y."
- Vary sentence length. In English, use at least two contractions.
- Do not summarize in the closing paragraph. Close by asking for the interview plainly, in one sentence, e.g. "I'd like to talk about how I'd do this for <Company>. Can we set up a call?"
- Match the vocabulary and formality of the writing sample.
- Do not mention visa, salary or location unless the posting asks; if the role is remote and open to LATAM, one short clause about time-zone overlap is allowed when it helps.

## Banned (English)
- Openers: "I am writing to express my interest", "I am excited/thrilled/passionate about", "I am confident that my skills and experience", "I believe I would be a great fit".
- Phrases: proven track record, results-driven, spearheaded, seasoned, diverse background, dynamic leader, honed my skills.
- Words: delve, realm, intricate, showcasing, pivotal, harness, leverage, utilize, underscore, illuminate, elevate, foster, facilitate, embark, navigate, streamline, revolutionize, unlock, unveil, propel, bolster, enhance, robust, meticulous, multifaceted, nuanced, vibrant, cutting-edge, innovative, seamless, dynamic, paramount, comprehensive, impactful, crucial, tapestry, testament, landscape, interplay, synergy, ecosystem, paradigm.

## Banned (Spanish)
- "Por medio de la presente", "me dirijo a ustedes", "me apasiona", "estoy segura de que mi perfil", "en el dinámico mundo de", "sinergia", "potenciar", "apalancar", "robusto", "proactiva", "orientada a resultados", "valor agregado", "de cara a".

## Check before showing
- Replace any banned word with a plain one.
- Remove any fact not in the experience list. Do not upgrade roles.
- Count words.

## Output
Save to `my-data/jobs/<job-slug>/cover-letter.md` and show:
1. The letter, clean, ready to copy.
2. Sources: each claim → the experience-list line behind it.
3. Gaps: what the job asks for that the list does not cover, and whether to address it or leave it for the interview.
4. What was cut to fit the length, if anything.

Tick "Cover letter" in the job card. On the board (see the `track` skill): if the project is `New`, run `set-status <slug> Preparing`. Then run `done` on its "Cover letter" ticket (a Skipped ticket can be marked Done too).
