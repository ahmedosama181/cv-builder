# Writing rules

These keep CVs honest, ATS-readable and easy for a recruiter to scan in under a minute.

## Voice and tone
- No "I" anywhere. The summary uses implied first person ("Leads a team of…").
- Present tense for the current job, past tense for earlier ones.
- `tone` in profile.yaml changes wording only:
  - **concise:** short, plain statements; minimal adjectives. Good for engineering, finance and the public sector.
  - **balanced** (default): professional and natural, with clear verbs and results.
  - **energetic:** livelier verbs and more emphasis on impact. Good for sales, marketing and start-ups.
  Facts and numbers are identical in every tone.

## Headline (under the name)
A positioning title for the target role, close to the person's real title. If it differs from their actual job
title, note the trade-off in the report: better ATS matching, but a background check shows the real title.

### First job in a field
If they have never held the target title, don't use it as theirs: "Aspiring Care Assistant | Family carer and kitchen assistant", or lead with what they
are ("Maths Teacher | Moving into data analysis").

### Step-up targets (applying one level up)
Keep the real title in the headline and add the target area after a bar ("Senior Staff Nurse | Ward leadership").
Name the target role in the summary's first line ("…ready to step up to Ward Manager"). Show the step-up evidence in
bullets: acting up, deputising, covering, leading audits or rotas, sitting on interview panels. Never present a title
they haven't held as theirs.

## Summary (2–4 lines)
A positioning statement, not a recap of the bullets. In this order:
1. who they are and their years of experience;
2. areas of expertise and industries;
3. what sets them apart (as true for them: people leadership, a technical depth, a sector, languages);
4. optionally one proof number that's already registered.
- Career switchers say the switch plainly ("Secondary-school maths teacher moving into data analysis…").
- If the person wrote their own summary, keep it word for word, and record that in `decisions`.

## Bullets
- **Context → action → result.** Say what the thing was and who relied on it, what they did, and what changed for the business. The answers are in
  `context.md`; how to ask and write it is in `references/context.md`. Read it before writing bullets.
- **Their part, not the team's.** "Led", "built" and "delivered" need an answer that says so. Otherwise: "Worked with 4 engineers on…", "Supported…".
- Start with a strong verb. No jargon an outsider wouldn't know, except the terms the job ads ask for.
- Bold one key phrase per bullet (`*…*`).
- 1–2 lines each. Use 4–6 bullets for the current role, 2–4 for earlier ones, and 1–2 for short or old roles.
- **Promotions:** each title at an employer prints as its own job, with its own dates, employer line and bullets, because parsers expect one title and one
  employer per job. Give every bullet the title it belongs to (`role:`), from the person's material. If it doesn't say, ask: a result under the wrong title is a
  false claim. For work done in every title, use the newest one and say so in the sentence ("In both roles, trained new starters"). A title with nothing to
  say about it can stand without bullets.
- Prefer outcomes to duties: "cut reporting time by 40%" beats "responsible for reporting". The build warns about
  weak openings and clichés ("responsible for", "results-driven", "team player", "spearheaded", "leveraged").
- A bullet that could sit on anyone's CV needs a detail or should go. Ask; never invent.

### Plain words in, professional words out
People describe their work modestly, most of all when they have no old CV. Keep their facts exactly and lift the wording to how the field says it. One
short fact per bullet looks thin: join related ones.

| They said | On the CV | Why it's still true |
|---|---|---|
| "helped her wash and get dressed, every day" | Provided daily personal care, including washing and dressing | "Personal care" is the field's name for exactly that |
| "reminded her about tablets, took her to the doctors" | Gave medication reminders and accompanied her to medical appointments | Same two tasks, joined |
| "did the till and filled shelves" | Served customers, handled till payments and restocked shelves | Nothing bigger than the till |
| "sorted out the rota" | Planned the team's weekly rota | Only if it was weekly: ask |

Not allowed: "managed medication" (they only reminded), "led patient care", "ensured excellence". If a stronger word adds a duty, a scope or a result, ask first
or leave it.

**Unpaid, family and informal work** gets a proper entry: a plain title ("Volunteer Football Coach", "Shop Assistant"), a neutral second line, dates and
bullets. For looking after a relative use `title: Family Carer (unpaid)` and `company: Private household`: the build accepts exactly these two without
a source, while the dates and bullets still need one. Never "my grandmother" or a relative's name.

**A career break** (children, health, study, travel) goes in `additional` as one neutral line, only if they want it: "Career break for family reasons,
2021 to present."

## Length: one page preferred, two pages maximum
| Level | Typical | Pages |
|---|---|---|
| Student / fresh graduate | education, projects, internships, volunteering | 1 (order by degree: `onboarding.md` → Section order) |
| Early career (under ~5 years) | 2–3 roles | 1 |
| Mid (5–9 years) | 3–5 roles | 1, or 2 if one page drops strong content (US: 1) |
| Senior (10–14 years) | recent 10 years in detail, older roles 1 line each | 2 at most |
| Veteran (15+ years) | last 10–15 years in detail; older roles as "Earlier career: …" | 2 at most |
More than 2 pages: warn the person, then shrink to 2 (the build lists what to cut first). Three pages only if they insist
after that warning; record it and keep suggesting cuts toward 2.
For 15+ years, ask before dropping or condensing any role, and keep the dates honest.

## Thin profiles (little to say)
A short, true CV beats a padded one. If the page is a third empty:
- ask 1–2 discovery questions;
- offer sections that fit them (projects, volunteering, courses);
- or offer text size 10.8.
Otherwise leave the white space and say why in the report. Never stretch bullets with filler.

## Long careers (15+ years)
Detail the last 10–15 years. Older roles go in one line:
`experience_earlier: {src: cv, text: "Logistics Coordinator and Shift Supervisor, Bluebay Shipping (2005–2010)"}`.
It prints as "Earlier career: …" under Experience. Ask before condensing.

## Numbers
- Write numbers as digits ("4 nurses"). Each one must stand in a quote of that line's judgment (`standards.md` → Meaning review), whole and with its unit.
- Use only numbers the person stated (logged in `answers.md`) or that appear in their papers.
- When work wasn't measured, suggest what could be counted and offer ranges (`questions.md`). Record exactly what they choose.
- A figure that looks implausible for the job (a graduate managing 10 people): ask once. If confirmed, keep it, log it, and note in the report that an interviewer may ask.
- Write floors with "+" ("3+" for 3–5); ranges are fine ("40–50%"). Never round up.

## Anonymising
- No client, deal or project code names, and no confidential figures, unless the person confirms they're public.
- Describe clients generically ("a national retailer") only as far as the source supports.
- Put sensitive terms in `confidential:`. Put anything else they never want printed in `never_on_cv:`.

## Keywords
- Use the job ad's and the research's exact wording where it's true for the person.
- Never add a keyword the profile doesn't support; report it as a gap. Never add one that is in `excluded_keywords`.
- No keyword stuffing, no hidden text. The skills section lists only skills they'd be happy to be tested on.

## Short forms (RLS, KPI, ETL)
An employer's software searches for the exact words of its job ad. If the ad says "row-level security" and the CV says only "RLS", the search can miss it, and
the reverse. So write a short form out once, with the short form after it: "Power BI row-level security (RLS)". Later mentions can use "RLS".
- `CVB match` lists these under "in CV, other form", with the words to write: only pairs the ad itself gives, or with one usual meaning. Check each one reads right.
- Short forms everyone knows (SQL, CEO, UK, PDF) stay as they are, unless the ad spells them out.
- In the skills list, "Row-level security (RLS)" counts as writing it out.

## Spelling and format
- `en-GB`: analyse, modelling, behaviour, prioritise, centre. `en-US`: analyze, modeling, behavior, prioritize, center.
  The build names each word from the other country, with its fix. Names keep their own spelling (World Health Organization).
- Every job has a start and an end: `Mon YYYY` (Jan…Dec), or `Present`. Use years only when the person can't remember the month.
  Education can use years only.
- Contact line: city and country, phone, email, LinkedIn, optional website.
- Professional registration (nursing, medical, legal, engineering): name the registration and year ("NMC Registered
  Nurse (Adult), 2015"). Print the registration number only if the person asks. For regulated professions, offer the
  heading "Licences and Certifications" or "Professional Registration".
- Never include a street address, date of birth, marital status, nationality, ID numbers or salary, unless the person
  asks. If they want a GCC-style personal-details line, put it under `additional`, and note the ATS and norm
  trade-off in the report.

## Sections
The default order is Summary, Experience, Volunteering, Projects, Skills, Education, Certifications, Awards,
Publications, Languages, Additional Information. Empty sections disappear. To change it, see `customization.md`.

## School results
Leave out school-level results (high school, secondary school, Thanaweya Amma, A levels, GCSEs, IB and similar) at every level of experience, and don't ask about them. They go on only when
**the job ad asks for them, or employers in that country normally do** (the research says so; for example many UK graduate schemes ask for A levels, and Gulf forms for the school certificate). Then ask for
them, and write who asks in `profile.yaml`, or in the version for that ad: `school_results: "required: <the ad's words>"`. The build warns until that is there.

## Certifications
One line each: **Name** | Issuer | Year (or "In progress"). Add `url` only if the verification page loads and shows the
credential. Note expired credentials in the report.

## Skills
The build refuses a tool, system or standard that no paper or answer of theirs names, an ordinary skill nobody mentioned, and anything in `excluded_keywords`. If they said it in other words, their
quote vouches for it (`standards.md` → Facts). If they told you, log it first. Otherwise leave it out.

## Every line needs its source to say it, by meaning
You judge it, not a word counter. After the content is written, run `CVB review <person>`. Read each line next to the person's own words and decide
what it **means** against what they said:
- **Who:** did they do it, in this role, or was it the team's work?
- **How much, how often, how long:** a floor is fine; a bigger number, "daily" for "weekly" or "all" for "some" is not.
- **The result:** did that change really happen because of their work, or did you add the "so that…"?
- **Scope:** one project stays one, "trained apprentices" is not "had apprentices in the team".
Write the judgment in `review.yaml` (format and example: `standards.md` → Meaning review). A sentence that is `supported` needs a word-for-word quote from a source it
cites. If it's `stretched` or `unsupported`, don't leave it in: cut it, say it the way they said it, or ask them and log the answer.
The build can't tell whether you judged right, so be strict: when in doubt, it's `stretched`.

**Don't let the scope grow while rewording.** One project stays one ("Residential building project", not "projects"). "Trains
staff on allergens" doesn't become "trains staff". Having apprentices in the team isn't the same as training them: ask.
