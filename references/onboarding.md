# Guided setup (first run)

Someone who knows nothing about how this works answers a few easy messages and gets a strong CV. Short and friendly, no jargon ("ATS" once, explained:
the software employers use to read and sort CVs).

**The budget: about five messages to them, at most 20 answers in all.** Do everything else yourself between the messages. A question earns its place only if
its answer changes the CV. When a must-have is still missing, ask one more; when they say "just build it", stop.

| | You send | You do before the next one |
|---|---|---|
| 1 | Send me what you have, and tell me the job you want | read everything, research the role, draft the facts |
| 2 | Is this right? | correct the facts, draft bullets from their material |
| 3 | The story behind your latest jobs | write the CV, judge every line, run the gap review on the draft |
| 4 | The few answers that would help most, and the look | finish the text, judge what changed, check what's left out |
| 5 | Here is the text, and what I left out: build it? | build, look, report, deliver |

**Save progress.** When you start a stage: `CVB onboard <person> --stage <stage>`. Stages: `materials → reading → research → facts → story → questions →
confirm → build`. Decisions: `--note "…"`. Every answer goes in `sources/answers.md` under a dated heading the moment you get it, written so that it can be quoted.
If they leave: log what's answered, note what's left, and say "Type /cv-builder any time and I'll continue from here." Next time, `CVB status` shows where.

## Before message 1: whose CV?
If it's clear ("I need a CV" → them; "for my sister" → someone else), don't ask. Otherwise: "Who is this CV for?" **Me (Recommended)** · **Someone else**.
Get the full name as it should be printed, then `CVB new <slug> --name "<Full Name>" [--self]`.
- The slug is the first name in small letters (`sara`), plus a surname letter if it's taken. If `new` says the name exists, ask: same person or someone new? Never overwrite.
- `--self` only for the computer's owner. If someone is already the default, leave it out (`--replace-default` only if the owner really changed: ask).

## Message 1: material and target (`--stage materials`)

> To write your CV I'll use whatever you already have. Drag it in here, or paste it. Nothing is required: with nothing at all, I'll ask you instead.
> - an old CV, even a very old one
> - LinkedIn: on a computer, open your profile → **More** (or **Resources**) → **Save to PDF**. No such button? Copy the text of the page and paste it
> - certificates, job references, reviews, a portfolio or GitHub link
>
> And three things about where you're going:
> 1. What job do you want, and in which city or country will you apply?
> 2. Do you have an ad for a job like that? Paste one or two if you can: it makes the CV much sharper.
> 3. Anything that must **not** be on the CV, such as a client's name?

Leave out what they already told you. If their first message gave you all of it (the material, the job, the place), skip this one and ask "anything that must not be on the CV?" in message 2. Whatever comes back, carry on; don't ask twice for something they don't have.
- **No target yet, or a career change:** suggest 2–3 jobs that fit their history and let them pick, or ask what they'd like to do.
- **Nothing at all:** ask for contact, jobs and dates here (`questions.md` → Interview), then read them back in message 2 as for everyone else.
- **Several target jobs:** build the main one; the others become versions later (`customization.md`).

## Between 1 and 2: read, then research
**Reading** (`--stage reading`, `materials.md`): `CVB extract` everything. Read every `.txt` and every picture it points to, and act on each ⚠. Then draft
`profile.yaml`, the facts of `cv.yaml` (jobs, dates, studies, certificates, contact) with a `src` on each, and the duties they list as plain bullets.
Names of people, places and employers go in `wordlist.txt`. Note every conflict between sources.

**Research** (`--stage research`, `research.md`): what employers ask for in this role and place, before you ask anything else. If it isn't possible or they don't want it, note why
and use their ad. In both cases save the ad as `sources/jd-<company>.md` with the front matter of `gaps.md` step 1: `match` and `gaps` read that file.

If they said "I get no replies", judge the CV they sent against that ad as well (`gaps.md`), and open message 2 with the two or three things that held it back.

Decide these yourself unless they're unclear, and say so in message 5:
- spelling: UK, Europe, Gulf, Asia → `en-GB`; US, Canada → `en-US` with `CVB style <p> --set paper=us-letter`;
- `experience_level`; for students and new graduates also `degree_fit`: `related` when the degree is in the field of the job, else `unrelated`;
- section order: `CVB style <p> --recommend`, then apply it. A degree that fits comes first for a new graduate; for everyone else experience does;
- length: one page; two only for 5+ years when one would drop strong content (`writing-rules.md` → Length).

## Message 2: is this right? (`--stage facts`)
Old CVs hold old mistakes, and employers check. Read it back in one short list and ask for one reply:

> Here is what I have. Please check each line: is it exactly right, and still valid?
> - **Data Analyst, Larkmoor Logistics**, Feb 2023 to now
> - **Junior Data Analyst, Fennimore**, Sep 2020 to Jan 2023. Your old CV says Sept, LinkedIn says Oct: which one?
> - **BSc Mathematics**, Averham, 2020 · **PL-300**, 2024
>
> Did you finish each of these, with exactly this title? Is anything missing, such as another job, volunteering, languages, a membership?
> And the month you left the shop job? A best guess is fine if you mark it as one.

- Conflicts and missing must-haves (`CVB status <p>` lists them) go in here, not in a message of their own. At most 6 things to answer.
- For someone applying in a country other than their own, or when an ad mentions it, add: "Do you need a visa or permit to work there?" It goes on the CV only if it
  helps them and they want it ("Right to work in the UK", as one line in `additional`).
- Never ask about school results. They go on only when the ad or that country's employers ask for them (`writing-rules.md` → School results).

## Message 3: the story (`--stage story`)
One message for the latest three jobs together, `context.md` has the wording. Older jobs: one shared question at the end. Say that notes are fine and "skip" is fine.
Then write the whole CV (`writing-rules.md`), judge it (`CVB review <p>`), and run the gap review on the draft (`gaps.md`).

## Message 4: what would help most (`--stage questions`)
At most 5 questions, the look included: the top ones of `CVB gaps`, one thing per question (log them with `CVB answer`), then: **Standard layout, blue headings (Recommended)** ·
**Standard layout, black headings** (`CVB style <p> --set accent=black`) · **Let me customise it** (`customization.md`). A photo only where employers expect one.
Skip this message when nothing important is open: use the standard look and say so.
While `CVB status <p>` says **Enough to build: NO**, its questions come first.

## Message 5: the text (`--stage confirm`)
Add the answers, judge the lines that changed, run `CVB leftout <p>`, and reread everything once with the eyes of `standards.md` → Fresh eyes. Then show `CVB summary <p>`,
lightly formatted, and under it:

> **Left out, and why:** stored procedures (say if you want them in) · the 2008 first aid certificate (expired) · interests.
> **I decided:** one page, UK spelling, experience first.

**Looks right, build it (Recommended)** · **Change something**. Never build the first PDF before a yes. A small addition with the yes: add it, build, point it out.

## Build (`--stage build`)
SKILL.md section 4, from step 7. Then `CVB onboard <person> --done`, and tell them how to come back: "Say **/cv-builder** any time to change, rebuild or tailor it.
Your data is in ~/cv-data/<person>."

## When it goes differently
- **"Just build it":** if the must-haves are there, skip messages 3 and 4, show the text, and build on their yes. If not, ask only for what's missing. Open questions go in the report.
- **They skip a must-have:** ask once more in an easier way (`standards.md`). If they won't say, save, name what's missing and stop.
- **Long careers:** measure first (`CVB build <p> --dry-run`), then advise on the length with the real number.
- **A thin CV after they declined more questions:** mention the options once in the report. Don't ask again.
- **Promotions:** when you can't tell under which title a piece of work belongs, ask it in message 2 or 3.
