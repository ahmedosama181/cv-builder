# Customising the look, and versions per role

The default is the approved ATS-friendly layout: single column, Lato, navy headings, A4, 2 pages max, no photo. Every job title is its own entry (title and dates
on one line, employer and city on the next), so a promotion prints as two jobs with the same employer.
Choices are saved in `~/cv-data/<person>/style.yaml` (only what changed). They're never saved in the skill.

## Offering choices
1. `CVB style <person> --options` prints every option with its pros and cons.
2. Ask with AskUserQuestion, at most 4 questions with 4 options each. Put the current or default value first as "(Recommended)",
   and keep the pros and cons to one short line each.
3. Save: `CVB style <person> --set key=value [key=value ...]`. It refuses unsafe values, such as unreadable colours or
   unknown fonts. It prints ⚠ for choices that hurt ATS parsing or readability: repeat that warning to the person in
   plain words before you build.
4. Rebuild and show the new preview.

| Option | Key | Values | Notes |
|---|---|---|---|
| Section order | `section_order` | the full list of sections in the new order | `CVB style <p> --recommend` gives the right order and why. Education first suits new graduates whose degree fits the role only (⚠ otherwise) |
| Hide a section | `hidden` | list, e.g. `[languages]` | Hiding experience or education ⚠ |
| Headings | `titles` | e.g. `{summary: Profile}` | Only standard ATS headings: anything else ⚠ |
| Colour of the name, headings and links | `accent` | `blue` (default) · `black` (black and greys only) · `green`, `burgundy`, `charcoal`, `purple` · or any hex | Must have contrast ≥ 4.5:1 on white (pale colours are refused) |
| Font | `font` | `Lato` · `Carlito` · `Libertinus Serif` | All embedded and ATS-safe. Only Lato's Word copy matches the PDF exactly |
| Text size | `text_size` | 9.5–11.5 (default 10.2) | Below 10 ⚠ |
| Paper | `paper` | `a4` · `us-letter` | US/Canada use Letter |
| Page limit | `page_limit` | 1 (preferred) · 2 (maximum) · 3 | 3 only if they insist after a warning ⚠; keep aiming for 2 |
| Photo | `photo` | path inside their folder, e.g. `sources/photo.jpg`, or `null` | ⚠ ATS and UK/US norms; ask the region first |
| Whole jobs | `keep_jobs_whole` | `false` (default) · `true` | When a job would open a new page, the last bullet of the job before moves there with it, because some parsers merge a job at the top of a page into the one before. `true` never splits a job |
| Tone | profile `tone` | `concise` · `balanced` · `energetic` | Wording only; facts never change |

Examples:
- `CVB style sara --set accent=black` (no blue anywhere: black headings, grey company lines and dates)
- `CVB style sara --set accent=#1B5E4B font=Carlito`
- `CVB style sara --set hidden='[languages]'`
- `CVB style sara --set reset` (back to the default layout)

**Never** offer two columns, tables, icons, skill bars, or text in images. They break ATS reading order, so the
template doesn't support them.

## Versions per target role (variants)

"Tailor it to this job ad": keep the master CV general and make a version for the ad (recommended), unless they say the
master itself should change. To show what a version changes, run `CVB summary <person> --variant <v>` and
`CVB diff <person> --variant <v>`.

One master profile, with one small file per target role or job ad. Facts stay shared, so a correction fixes every version.

1. `CVB variant <person> new <slug> --role "Senior BI Developer" [--region "UAE"] [--jd sources/jd-acme.md]`
2. Edit `variants/<slug>.yaml`:
   - `override:` replaces whole top-level parts of `cv.yaml` for this version: typically `summary`, `skills`, and
     `experience` with reordered or reselected bullets.
   - `meta:` inside `override` merges field by field, so you can override just the `headline`.
   - `style:` changes the look for this version only, e.g. `page_limit: 1` for a US job.
3. `CVB match <person> <jd-or-research> --variant <slug>`, then judge the changed lines: `CVB review <person> --variant <slug>` (always with the version's name),
   `CVB gaps <person> --variant <slug>`, and `CVB build <person> --variant <slug>`.

Every bullet in an override still needs its `src` and its judgment. A version may **select and reword**; it may never add facts the master doesn't support, and its jobs and degrees keep
the master's dates (the build compares them). Lines it shares with the master keep their judgment. Output files carry the version's name and their own version numbers.
