# Data model

One folder per person: `~/cv-data/<person>/`

```
profile.yaml        who they are, what they want, what must never print
cv.yaml             the CV content: the only text the template prints
style.yaml          layout choices (only what differs from the approved default)
variants/<v>.yaml   versions per target role or job ad
review.yaml         the meaning review: your judgment of every sentence, with a quote as evidence (references/standards.md)
context.md          the story behind each role: what it was, who relied on it, what changed (references/context.md)
sources/            their material (originals + extracted .txt), facts.md, answers.md (dated log)
wordlist.txt        names, employers, places the spell-checker should accept
onboarding.yaml     setup progress (deleted when setup finishes)
output/             numbered PDFs + .docx (if exported) + .txt + .cv.yaml snapshot + .changes.diff + _report.md, .preview/
.backup/            copies made before a migration
```
`~/cv-data/config.yaml` has `default_person: <slug>` and the update choices (`references/updates.md`). `~/cv-data/_research/` holds the role and region research.

## profile.yaml (schema 2)
| Field | Meaning |
|---|---|
| `schema` | format version (2). `CVB migrate` upgrades older ones |
| `person`, `full_name`, `owner` | slug, name as printed, `true` for the computer's owner |
| `current_role` | title and employer today |
| `target_role`, `other_target_roles` | drive research, keywords, file names and variants |
| `target_region` | e.g. "UK", "UAE", "Germany", "Global"; drives research and norms |
| `spelling` | `en-GB` or `en-US` (enforced) |
| `experience_level` | student · early · mid · senior · veteran · switcher (guides length and order) |
| `degree_fit` | students and new graduates: `related` or `unrelated` to the target role. Decides the section order (a variant can set its own) |
| `tone` | concise · balanced · energetic |
| `job_description` | path under `sources/` when tailoring the master CV to one ad |
| `confidential`, `never_on_cv` | terms that must never print; the build fails if one appears |
| `excluded_keywords` | skills they declined; never suggested again |
| `decisions` | standing choices, in plain words: what they never want changed, what they don't want to be asked again, how they like to work ("rebuild without asking"). Shown by `CVB people` and `CVB status` at the start |
| `output.mode` | `versions` (default) or `single` (one fixed file at `output.path/output.file_name`, replaced each build; the one before it is kept in `output/versions/`) |

## cv.yaml
```yaml
sources:                       # key → file under the person folder; cite keys in every src
  cv: sources/old-cv.txt
  li: sources/linkedin-export.txt
  ans: sources/answers.md
  ctx: context.md
numbers:                       # every number printed (except years and contact details)
  "12": {src: cv, quote: "12 campaigns a month"}           # quote = word for word from the source
  "8–10": {src: ans, quote: "usability tests with 8–10 patients"}   # a range covers both ends
  "7+": {from_dates: true}                                  # years of experience, worked out from the job dates
  "38": {src: ans, quote: "operating budget about €38 million"}   # key = the bare number as printed:
                                                            # "€38 million" → "38", "22%" → "22%"
  "2":                                                      # one number, several claims
    - {src: ans, quote: "Team size: 2–3 people"}
    - {src: cv, quote: "2 regional offices"}
meta:
  name: Full Name
  headline: Target-role headline
  headline_src: ans
  location: City, Country           # city level only
  phone: "+44 7700 900000"          # optional (one of phone/email required)
  email: name@example.com           # optional
  linkedin: linkedin.com/in/handle  # optional, no https://
  website: example.com/portfolio    # optional, no https://
  pdf_keywords: Comma, Separated    # optional PDF metadata
summary: {src: "cv ans", text: "2–4 lines, no 'I'"}
experience:                    # newest first
  - company: Employer
    location: City, Country    # optional
    mode: Hybrid               # optional: On-site / Hybrid / Remote
    src: cv
    roles:                     # one or more titles here, newest first. Each prints as its own job, with the employer repeated
      - {title: Job Title, start: Mar 2022, end: Present}
    note: Promoted in March 2024.   # optional italic line under the newest title; needs note_src
    note_src: ans
    bullets:                   # with more than one title, every bullet also needs `role: <the title it belongs to>`
      - {src: "cv ans", text: "Verb-first bullet with *bold* key phrase."}
      - {src: ans, text: "Provided daily personal care."}   # said in other words than the source: fine, if the meaning review (review.yaml) agrees
experience_earlier: {src: cv, text: "Coordinator roles at Bluebay Shipping (2005–2010)"}   # optional one-liner
volunteering: []               # same shape as experience; dates may be years only ("2015", "Present")
projects:                      # optional
  - {name: Project, date: "2024", src: ans, bullets: [{src: ans, text: "…"}]}
skills:
  - {group: Analytics, src: cv, items: "SQL, Python, Excel"}
education:
  - {degree: BSc Economics, school: University, location: City, start: "2017", end: "2020", details: "First-class honours", src: cv}
    # students: end: "Expected Jun 2026"; optional bullets: [...] for projects or modules
certifications:
  - {name: Cert, issuer: Body, date: "2024", url: https://example.com/verify, src: cv}   # issuer, date, url optional
awards: [{src: ans, text: "…"}]
publications: [{src: cv, text: "…"}]
languages: {src: ans, text: "English (native), French (B2)"}
additional: [{src: ans, text: "Full UK driving licence."}]
```
Build rules:
- Job dates are required: `Mon YYYY` or `Present`, or a year alone if the person can't remember the month. Each must appear in a source (as "March 2022" or "Mar 2022"); start ≤ end;
  newest first (warning).
- Every `src` names at least one key from `sources:`. Contact details must appear in a source.
- Years of experience may use `{from_dates: true}`. The build checks that the figure is no more than the full years the jobs
  add up to: gaps don't count, and jobs held at the same time count once. The person's own words ("I have 4+ years") count too: quote them instead.
- Employers, job titles, schools, degrees, certifications, issuers and locations must be found, word for word in any
  order, in the person's sources (their files or answers.md). This stops invented details.
- With several titles at one employer, every bullet names its title: `{role: Junior Analyst, src: cv, text: "…"}`. The build stops at one that doesn't, or
  that names a title the job doesn't have.
- Every sentence needs a meaning review in `review.yaml` (`standards.md`): `supported`, with a word-for-word quote from a source its `src` names.
- Text fields allow `*bold*` only. Every other symbol prints literally.

## style.yaml
Only changed keys: `font`, `accent`, `text_size`, `paper`, `page_limit`, `photo`, `section_order`, `hidden`, `titles`.
Defaults and pros/cons: `SKILL/assets/styles.yaml`. Use `CVB style` to change them; it validates every value.

## variants/<slug>.yaml
```yaml
target_role: Senior BI Developer
target_region: UAE            # optional; defaults to the profile's
job_description: sources/jd-acme.md
style: {page_limit: 1}        # optional, this version only
override:                     # replaces whole top-level parts of cv.yaml (meta merges per field)
  meta: {headline: Senior BI Developer}
  summary: {src: "cv ans", text: "…"}
```

## sources/answers.md
A dated log of everything the person said that isn't in their files:
```
## 2026-12-01: onboarding
- Team size: 2–3 people.
```
