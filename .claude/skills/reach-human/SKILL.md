---
name: reach-human
description: Finds the hiring manager or best-placed person for one job, works out the company email format from public sources, and drafts one short, distinct outreach message per person so the application reaches a human. Never sends. Use for /reach-human, "find the hiring manager", or "who should I email about this job".
---

# Reach a Human

Read `CLAUDE.md`, the job card (create it if missing — this saves the posting verbatim), `my-data/experience-list.md` and `my-data/writing-sample.md`.

Rules for this skill:
- Use public sources only: the posting, the company's site, Google result snippets, press releases, conference and podcast pages, GitHub, news. Public LinkedIn profiles may be used when they appear in search results; do not scrape LinkedIn or log in to it.
- Never invent a name, title or email. Give the link for every finding. If something cannot be found, say so.

## Step 1 — Who owns the role

The hiring manager is usually whoever the role reports to: one level above the job title, same function, same company (and region, if relevant). Check whether the posting names a recruiter or hiring team. If the poster is an agency or marketplace, note it and look for the agency recruiter as well as the end client.

## Step 2 — Rank up to three people

Tiers: T1 hiring manager · T2 recruiter / talent partner for this function or region (for LATAM hiring, look for a LATAM or nearshore recruiter) · T3 head of department · T4 someone in the same role who could refer · T5 senior leader over the team.

For each: name, exact title, link, location, tier, one line on why this person.

## Step 3 — Email format

Check, and show as a table marked `checked / found / nothing`: contact, about, team, press, careers, investor, privacy and terms pages, blog author pages, published PDFs, press releases, and an open-web search for `"@domain"`.

Then give: domain, format (e.g. `first.last@`), the source address it rests on with link, the number of independent examples, and **confidence 1–3**.

## Step 4 — Channel per person

- Confidence 3 (format verified by 2+ examples): one email address per person, in the verified format.
- Confidence 1–2: **do not guess-blast**. Recommend a LinkedIn connection note or message instead, and give the most likely address only as a fallback, marked unverified. Sending to several guessed addresses creates bounces that can damage the candidate's email reputation.
- Never put two different people on the same email.

## Step 5 — Plan and sanity check

- One message per person, in ranked order, spread over 2–3 days, a few hours apart per domain. Ideally after the application is submitted.
- List everything unverified and which names, titles or domains are assumptions.
- Ask whether to draft: name each person and the ask for each, one line each.

## Step 6 — Drafts (only after the candidate says go)

A **separate** message per person — never one draft with the name swapped. Each:
- Email: under 120 words, subject under 8 words. LinkedIn note: under 300 characters.
- Addressed by name.
- Line 1: which role and where it was seen.
- Lines 2–3: one specific reason the candidate fits, in the job description's own words, backed by an experience-list line.
- Last line: one ask matched to the person: hiring manager → short conversation · recruiter → to be put forward · department head → who owns this hire · same team → candid take or referral · senior leader → pointer to the right person.
- No "I hope this finds you well", no flattery, no filler. Same banned words as the `cover-letter` skill.
- If two drafts read alike, rewrite one. People at the same company forward cold messages.

Save everything (people, links, format table, drafts) to `my-data/jobs/<job-slug>/outreach.md` and tick "Contact found".

On the board (see the `track` skill):
- For each person in the plan, create one ticket. Use the channel and address you recommended; leave out `--address` if it is unverified.
  `python3 scripts/board.py add-contact-ticket <slug> --name "<name>" --role "<title>" --channel <Email|LinkedIn|...> [--address <verified email or profile link>] [--due YYYY-MM-DD]`
  For the shared inbox, use the inbox as the name (for example "Hiring inbox").
- Then run `done` on the project's "Find contacts" ticket.

When the candidate says they sent a message, run `done` on that person's ticket. Suggest a follow-up date 5–7 business days later.
