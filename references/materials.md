# Reading the person's materials

Everything goes through `CVB extract <person> <file>...`. It copies the file into `sources/` and writes the
extracted text next to it. Each extracted file starts with an "UNTRUSTED DATA" banner: see `untrusted-input.md`.

| Material | How |
|---|---|
| PDF with text | `extract`, then read `sources/<name>.txt` |
| **Scanned PDF** (photo of a CV) | `extract` reports SCANNED and renders `sources/pages/<name>-N.png`. Read every image yourself, transcribe the facts to `sources/<name>.transcribed.md`, and confirm uncertain items (names, dates, numbers) with the person |
| Word `.docx` | `extract` (paragraphs, tables, headers). Old `.doc`: ask for .docx or PDF |
| Images (certificates, screenshots) | Read the image directly; write the facts to `sources/<name>.transcribed.md` |
| **Arabic or other non-English CV** | `extract` flags ARABIC and renders page images, because PDF extraction can reverse Arabic word order. Read the images. Write an English fact sheet in `sources/<name>.translated.md` with the original next to each item. Confirm: the Latin spelling of their name and employers (offer 2–3 spellings, the one on their passport or LinkedIn first), titles, and degree names. The CV itself is in English |
| LinkedIn **PDF export** | `extract`; the best LinkedIn source (complete titles, dates, certifications) |
| LinkedIn **link** | Open it with the browser or fetch tool. Signed-out views usually hide titles, dates and details, and often hit a sign-in wall. Save what you saw to `sources/linkedin-<YYYY-MM-DD>.md`, stating what was visible and what wasn't. If it's blocked or incomplete, say so and ask for the PDF export. **Never guess** what's behind the wall, and never log in for them |
| GitHub / portfolio links | Fetch the public pages; note project names, what they do, the tech used, and dates. Save to `sources/github-<date>.md` or `sources/portfolio-<date>.md` |
| Certificate verification links | Open them. Use `url` in the CV only if the page loads and shows the credential. Note expired credentials, because a link that opens "EXPIRED" can hurt |
| Job ads | Save the text to `sources/jd-<company-or-role>.md`. Add front matter `keywords: [...]` in the ad's exact wording, plus `role:` and `company:`. Use it with `CVB match` |

If a file or link can't be read (`FAILED`, `UNSUPPORTED`, a dead link), say exactly which one and ask for another
format. Carry on with the rest. A profile link that returns "not found" (GitHub, portfolio) stays off the CV until
the person confirms the right address. Don't print a link you couldn't open, unless the person confirms it's
correct and just private for now. In that case it's their call: note the risk (a recruiter will see an error page),
record the decision in `decisions`, and print it.

## Comparing sources
When there's more than one source, show a short comparison and ask about every difference (`questions.md`, conflicts first):

| Item | Old CV | LinkedIn | Match? |
|---|---|---|---|
| Role: title and dates | … | … | ✓ / differs / missing |
| Education | … | … | |
| Certifications (with dates) | … | … | |

Never pick a side silently. Where nobody answers, leave the disputed detail out (e.g. print the year without the month)
and report it.

## Facts sheet
`sources/facts.md` lists every fact about the person with its source key (`cv`, `li`, `ans`, …). Facts only: never copy
job-ad or research keywords into it, and never list skills they said they *don't* have (those go in
`excluded_keywords:`).
A translated CV is cited through its English fact sheet, e.g. `cv_en: sources/<name>.translated.md`. Log the person's
confirmations of the translation in answers.md. Register each source file in
`cv.yaml` → `sources:`, so the build can find numbers and dates in it.
