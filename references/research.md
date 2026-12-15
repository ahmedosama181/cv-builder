# Research (by target role and region)

Research guides wording, keywords and regional norms. It is never evidence about the person.

## When
Run `CVB research-status "<target role>" "<region>"`:
- **fresh** (90 days or less): reuse the file.
- **MISSING / STALE**: research now and write the file at the printed path.
- With several target roles, research each role, or cover related roles in one file (`also_covers:`).

## What to look up (3–6 searches is usually enough)
1. **CV norms for the region:** length, photo, personal details, summary, section order, paper size.
   Prefer university careers services, government career guidance, professional bodies, and established
   recruiters in that market. Treat CV-builder vendors as weaker sources and say so.
2. **What recruiters and ATS screen for** in the target role.
3. **Real job ads** for the role in the region (8–15; at least 5): count how many ads ask for each requirement, and
   note whether it's required or "nice to have", the tools, the years of experience, and their exact keyword wording.
   These counts drive the CV gap review (`references/gaps.md`).
Note the date you accessed each source.

**When job pages won't open** (403, 404, closed ads, rate limits): don't work around a refusal (no scrapers, no fake
browser headers). Use, in this order: the employer's own careers page or the ad's PDF job description or person
specification; other boards that show the same ad; the text in search results. Count only what you could read.
Best of all, ask the person to paste the text of 2–3 ads they'd apply for: nothing beats the real text, and no
site can block it. Closed ads from the last 6 months still show what employers ask for: count them, set `ads_open:` to
how many were still open, and never call a closed ad a current vacancy. If counts come mostly from search excerpts, set `evidence: excerpts` in the front matter; the gap review then says the
counts are a floor.

**How applications are judged.** Note whether employers in this field shortlist from the CV or from an application
form scored against a person specification (NHS, UK civil service, many universities and public bodies). If it's a
form, tell the person in the report that the CV still matters, but the form and supporting statement are what get
scored.

Older research files without `requirements:` still work for keywords. Before a gap review, add the counts (read the ads
again if needed) and update `researched:`.

## Cache file
`~/cv-data/_research/<role-slug>__<region-slug>.md`
```markdown
---
role: <target role>
also_covers: [<other roles>]
region: <region>
researched: YYYY-MM-DD
method: <how many searches, what was read>
ads_read: <number of ads actually read>
ads_open: <how many of those were still open>
title_variants: [<job titles the ads use>]
evidence: full                 # or "excerpts" when most counts come from search-result text
requirements:                  # counted from the ads; see references/gaps.md. Quote names with commas: "A, B and C"
  - {name: "<exact wording>", kind: skill|tool|method|domain|soft|certification|licence|language|education|years, ads: <n>, must: true, also: [<variants>]}
  - {name: "2+ years as a Marketing Analyst", kind: years, years: 2, in_roles: [Marketing Analyst], ads: <n>}
  - {name: "Fluent Dutch", kind: language, level: fluent, also: [Dutch], ads: <n>}
expects: [<portfolio, github, certifications, projects, licence, …>]
standouts: [{item: <what strong CVs show>, also: [<words that show it>]}]
keywords: [<exact wording from ads, one per item>]
---
# Research: <role> — <region>
## CV norms         (table: norm | source | fits the layout? | how handled)
## What ads ask for (examples, not a survey)
## Sources (accessed YYYY-MM-DD)  (title — URL)
## Caveats
```
The file holds no personal data, so any profile can reuse it.

## Norms that clash with the layout
For example: a photo or a personal-details line in the GCC, or a strict 1-page expectation. Offer the matching option
from `customization.md` with its pros and cons. If they decline, put it under "Regional-norm flags" in the report.

## When research fails (no internet, no results, blocked pages)
Say what failed, build without it, and mark the region as "not researched" in the report. Don't write a research
file, not even a placeholder: the next run should find it MISSING and try again. **Never** fill the gap from memory. Keyword matching then uses only the job ad, if there is one.
