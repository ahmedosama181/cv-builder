# Guided setup (first run)

Goal: a person who knows nothing about how this works answers a few easy questions and gets a
strong CV. Keep messages short and friendly, with no jargon ("ATS" is fine, but explain it once:
the software employers use to read and rank CVs).

Save progress: when you **start** a stage, run `CVB onboard <person> --stage <that stage>`. After each decision, run
`CVB onboard <person> --note "<what was decided>"`.
If the conversation stops, `CVB status <person>` shows where to resume and what was decided.
Answers also live in `sources/answers.md`, so nothing is asked twice.

Stages: `materials → reading → target → research → questions → style → confirm → build → done`

**Every answer** goes in `sources/answers.md` under a dated heading, including "who" and the name, the moment the
profile exists.

**If the person leaves mid-setup** ("I have to go"):
1. Log what's been answered.
2. Run `CVB onboard <person> --note "<what's left to ask>"`.
3. Say goodbye with: "Type /cv-builder any time and I'll continue from here."
Next time, `CVB status` shows the stage and the notes. Continue from there without re-asking.

## Stage 0: who is it for? (before the profile exists)

If their message already says whose CV it is ("I need a CV", "my CV" → them; "a CV for my sister" → someone else),
don't ask. Otherwise ask one question (AskUserQuestion):
- "Who is this CV for?" **Me (Recommended)** · **Someone else (a friend or family member)**

Then ask for their full name as it should appear on the CV, unless you already know it from their message.
- Pick a profile name: a lowercase slug of the first name, e.g. `sara`. Add a surname letter if it's taken (`sara-k`).
- Create the profile: `CVB new <slug> --name "<Full Name>" [--self]`. Use `--self` only for the computer's owner. If it says someone is already the default
  person, this isn't the owner: leave `--self` out. (`--replace-default` is for when the owner really has changed. Ask first.)
  A name that Windows reserves ("con", "aux", "nul") gets a number added: `con-1`.
- If `new` says the name exists, ask whether it's the same person (then resume) or someone else (then pick another slug).
  Never overwrite.

## Stage 1: materials (`--stage materials`)

Ask once, in one message, for everything they have. Say that everything is optional:

> To write your CV I'll use whatever you already have. The more you share, the more accurate it gets, but nothing is
> required. If you have nothing, I'll ask you questions instead:
> 1. Old CVs (PDF or Word; several versions are fine, even old ones)
> 2. LinkedIn: your profile link, or better the PDF export (LinkedIn → your profile → **More** → **Save to PDF**)
> 3. Portfolio or personal website, GitHub
> 4. Certificates (PDFs, screenshots or verification links)
> 5. Job ads you're interested in (a link or the text)
> 6. Anything else: performance reviews, award letters, project write-ups
>
> Drag files here or paste paths/links. If you have nothing, just say so and I'll ask a few questions instead.

**Whatever comes back, carry on.** Don't ask again for an item they don't have, and don't make them feel it's a problem:

| They have | Do this |
|---|---|
| An old CV, LinkedIn and a job ad | Read everything, ask about conflicts and gaps |
| Only an old CV, or only LinkedIn | Use it as the base. Ask what changed since, then about gaps |
| Only a job ad | The ad sets the target. Build their side from the interview, starting with what the ad asks for |
| Only notes or a voice-style message | Treat it as a source: save it, pull out the facts, ask for the rest |
| Nothing | The interview in `questions.md`, until `CVB status` says **Enough to build: yes** |

They can attach files or give paths. Save attachments to a temporary place first, then run
`CVB extract <person> <file>...`. Links (LinkedIn, GitHub, portfolio, job ads) are read with the browser or fetch
tools: see `references/materials.md`.

## Stage 2: read everything first (`--stage reading`)

- Run `CVB extract` on every file. Open every extracted `.txt`, and every page image it points to (scanned or Arabic files).
- Read links. A LinkedIn page behind a sign-in wall counts as **not readable**: say so and ask for the PDF export. Never guess.
- Build the fact sheet `sources/facts.md`: every job (title, employer, dates), education, certifications, skills,
  numbers, and links. Record the source of each item.
- List conflicts: the same fact with different values across sources (dates, titles, certification years).
- Draft `profile.yaml` and the plain facts of `cv.yaml` (jobs, dates, education), with `src` on everything. The
  summary, headline and final bullets come after the research.
- Write employers, schools, places and the person's name into `wordlist.txt`.
- `CVB status <person>` lists what's still missing.
- With **no material at all**, still agree the target first (stage 3), then build the profile from the interview groups
  in `references/questions.md` (stage 4).

## Stage 3: target (`--stage target`)

One group (skip any question the materials already answer):
1. **Target role.** Offer 2–3 options derived from their history, the recommended one first, plus "Other". For a
   career switcher, the history doesn't predict the target, so ask openly: "What kind of role are you aiming for?"
2. **Where they're applying.** Offer the region their location suggests (Recommended), plus 2–3 likely alternatives
   (e.g. UK · GCC/UAE · USA · Europe), plus "Several". If their location isn't known yet, ask for their city in the
   same group and mark nothing as recommended.
3. **Job ad.** "Do you have a specific job ad to tailor to?" **No, a general CV for the role (Recommended)** ·
   **Yes, I'll paste it**. Add: "Even without one target job, pasting 2–3 ads you like makes the CV sharper."
(Length is asked in stage 5, once their history is known.)

Several target roles become versions: `references/customization.md` → Versions.

Set these from the region without asking, unless it's unclear:
- spelling in profile.yaml: UK/Europe/GCC/Asia → `en-GB`; US/Canada → `en-US`;
- paper: US/Canada → `CVB style <p> --set paper=us-letter`;
- `experience_level`: student · early · mid · senior · veteran · switcher.
- for students and new graduates, `degree_fit` in profile.yaml: `related` if the degree is in the field of the target role (Computer Science for a developer),
  `unrelated` if not (Economics for a data analyst). Decide it yourself when it's clear. Ask one question only when it isn't: "Is your degree in the same
  field as <role>?" **Yes** · **No** · **Partly**. Partly counts as related only if the research lists that subject among the degrees the ads ask for.

**Section order** follows from this, once their jobs and projects are in `cv.yaml`: run `CVB style <p> --recommend` and apply what it shows.
- Degree fits the role: Education first. It's the strongest proof a new graduate has.
- Degree doesn't fit: projects or work first, whichever is closer to the role (the tool suggests one, you check it), and Education after Skills.
- Everyone else: Experience first, Education after Skills (the default).
Say the reason in one line ("Your degree is in another field, so your projects come first"). If they want another order, it's their choice: record it
in `decisions`.

**Research comes next, before the questions.** Once the target is agreed, do the research in "Research" below
(`--stage research`, without writing `cv.yaml` yet). Counting what the ads ask for first lets the discovery questions
in stage 4 aim at it (languages, systems, budgets, team sizes), so the gap review after the build doesn't ask again.
If research fails or there is no web search, log it (`CVB onboard <p> --note "research not possible: <why>"`), go on with the questions, and
say so in the report. Write no research file.

## Stage 4: questions (`--stage questions`)

Ask **only** about what's missing, conflicting or weak. Use `references/questions.md`:
- at most 4 questions at a time, about 6 answers in all;
- multiple choice, with a recommended option, "Other" and "Skip" (a skipped must-have comes back in the next round, asked
  in an easier way: `standards.md`);
- after each round, log the answers, update `cv.yaml` and run `CVB status <p>`. While it says **Enough to build: NO**, ask its
  questions next. Don't move on to the style or the build before it says yes;
- conflicts first, then missing essentials (dates, titles, contact), then achievements and numbers (discovery questions).
- **Promotions:** when an employer has two or more titles and the material doesn't say which one a piece of work belongs to, ask, in the same message
  ("The barcode project at Norwell: were you Warehouse Manager or already Logistics Manager?"). Each title prints as its own job.
- **The story behind the work** (`references/context.md`): once the jobs are in `cv.yaml`, run `CVB context <p>` and ask what each role's main work was,
  who relied on it and what changed, in one message per role. Save the answers in `context.md`. Do this before any bullet is written.
- Pick discovery questions from what the research says the ads ask for most.
- Log every answer in `sources/answers.md` with the date, written so a number can be quoted word for word.
- "Skip" means unknown: leave it out and list it in the report. Never fill it in yourself. Log it as
  `- [skipped] <the question>` and a no as `- [no] <the question>`. Lines starting with these markers are never
  read as evidence, and they record what was already asked, so nobody asks again.

## Stage 5: style (`--stage style`)

**Length first.** One page is preferred and two is the maximum:
- **1 page (Recommended)** for almost everyone, and always for students, fresh graduates, under ~5 years and the US;
- 2 pages only for 5+ years when one page would drop strong content;
- never offer 3. If they ask for 3, warn them (most recruiters stop after page 2) and recommend 2. Only if they insist
  after that: `page_limit=3`, recorded in `decisions`.
For a long career, measure first: draft the content, run `CVB build <p> --dry-run` (page count + what to cut, nothing
saved), then advise from the real number.
Then ask about the look.

One question, with the heading colour in it: **Standard layout, blue headings (Recommended)** · **Standard layout, black headings**
(`CVB style <p> --set accent=black`: black and greys only, no blue anywhere) · **Let me customise the look**. Both are equally safe for ATS.
If they customise, follow `references/customization.md`. Show pros and cons, and warn about ATS problems.
Ask about a photo only if the region usually expects one (GCC, Germany, France), or the research found sources that
disagree (e.g. the Netherlands): **No photo (Recommended for ATS)** · **Add a photo**.

## Research (`--stage research`), straight after the target

It comes here in the file but before stage 4 in practice. Run the research step from SKILL.md section 4, so the questions
and the summary they approve already use the right wording. Count requirements from real ads as you go
(`requirements:` in the research file, see `references/gaps.md` step 1); the gap review after the build needs them.
After the style stage, finish `cv.yaml` (summary, headline, bullets, skills).

Before showing it, do the meaning review (`CVB review <p>`, `standards.md` → Meaning review) and the fresh-eyes audit (`CVB audit <p>`): reread every sentence of the summary and every bullet. Each claim must come from their materials or
answers. Remove anything you inferred ("clear communicator", "passionate"); the build can't catch adjectives.

## Stage 7: confirm (`--stage confirm`)

Run `CVB summary <person>` and show it, lightly formatted: it includes every bullet. Ask: **Looks right, build it (Recommended)** ·
**Change something**. Never build the first PDF before a yes. If the yes comes with a small addition ("and I got a C in maths"), add it, build, and point it
out when you deliver. A bigger change gets shown again first.

## Stage 8: build (`--stage build`)

Run the build loop in SKILL.md section 4 (research is already done). Then run the **CV gap review**
(`references/gaps.md`): `CVB gaps <person> <research-file>`. With neither research nor a job ad there's nothing to compare with: skip it, say so,
and offer to run it when they find an ad they like. Otherwise, do its ADD and REWORD fixes yourself, rebuild, and offer
the questions that are left: "Your CV now shows about **X%** of what the ads for <role> ask for. N short questions could
raise it to about **Y%**." Options: **Answer them now (Recommended)** · **Later**. If they said "just build it", don't
ask; list the questions in the report. Then run `CVB onboard <person> --done`.
Tell them how to come back:
- "Say **/cv-builder** any time to rebuild, edit or tailor it."
- "Your data is in ~/cv-data/<person>."

## Pace

**"Just build it":** if the must-haves are there, skip the optional questions (style, discovery) and use the defaults. If not, say
exactly what's missing and ask only that. Still show the one-line
confirmation ("Build it with what we have?"), because a yes is required before the first PDF.

**Interview path (no material):** put employers, schools and places into `wordlist.txt` as you go, just as the reading
stage would.

The latest job needs at least 2 things they did. An older job without bullets is fine when the person gave nothing for it: show the
title, employer and dates, and list it as a gap. Never invent duties.

**Thin CV after they declined more questions:** mention the options once in the report's next steps (more questions
later, or text size 10.8). Don't ask again.

A typical setup is 3–5 short question rounds. If the person seems tired or says "just build it", stop asking.
Build with what you have, and list the open questions in the report as gaps.
