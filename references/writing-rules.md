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
- Start with a strong verb; put the result or scope first and the method second.
- Bold one key phrase per bullet (`*…*`).
- 1–3 lines each. Use 4–6 bullets for the current role, 2–4 for earlier ones, and 1–2 for short or old roles.
- Promotions under one employer print the bullets once under both titles. When it matters which role a result belongs
  to, say so in the bullet ("As Director, cut late deliveries by 22% in 2023").
- Prefer outcomes to duties: "cut reporting time by 40%" beats "responsible for reporting". The build warns about
  weak openings and clichés ("responsible for", "results-driven", "team player", "spearheaded", "leveraged").
- A bullet that could sit on anyone's CV needs a detail or should go. Ask; never invent.

## Length: one page preferred, two pages maximum
| Level | Typical | Pages |
|---|---|---|
| Student / fresh graduate | education, projects, internships, volunteering | 1 (put education before experience) |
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
- Write numbers as digits ("4 nurses"), so the build can check them. Numbers written in words aren't checked, so
  they still need a source.
- Use only numbers the person stated (logged in `answers.md`) or that appear in their sources.
- When work wasn't measured, suggest what could be counted and offer ranges (see `questions.md`). Record exactly what
  they choose.
- A figure that looks implausible for the role (a graduate managing 10 people): ask once. If confirmed, keep it,
  log the confirmation, and note in the report that an interviewer may ask about it.
- Write floors with "+" ("3+" for 3–5); ranges are fine ("40–50%"). Never round up.
- Register every number in `numbers:` with a word-for-word quote, or the build fails.

## Anonymising
- No client, deal or project code names, and no confidential figures, unless the person confirms they're public.
- Describe clients generically ("a national retailer") only as far as the source supports.
- Put sensitive terms in `confidential:`. Put anything else they never want printed in `never_on_cv:`.

## Keywords
- Use the job ad's and the research's exact wording where it's true for the person.
- Never add a keyword the profile doesn't support; report it as a gap. Never add `excluded_keywords`.
- No keyword stuffing, no hidden text. The skills section lists only skills they'd be happy to be tested on.

## Spelling and format
- `en-GB`: analyse, modelling, behaviour, prioritise, centre. `en-US`: analyze, modeling, behavior, prioritize, center.
  The build enforces the variant.
- Job dates are `Mon YYYY` (Jan…Dec), or `Present`. Education can use years only.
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

## Certifications
One line each: **Name** | Issuer | Year (or "In progress"). Add `url` only if the verification page loads and shows the
credential. Note expired credentials in the report.

## Named tools in the skills list
The build fails if the skills list names a tool, system or standard (a word with capitals or digits, such as SAP or GA4) that no
source mentions. If the person said they use it, log that in `sources/answers.md` first. Otherwise leave it out. Sentences written
in ordinary words can't be checked this way: re-read each one against its source before you show the text.

**Don't let the scope grow while rewording.** One project stays one ("Residential building project", not "projects"). "Trains
staff on allergens" doesn't become "trains staff". Having apprentices in the team isn't the same as training them: ask.
