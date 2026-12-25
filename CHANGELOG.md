# Changelog

Versions follow [Semantic Versioning](https://semver.org): the last number is a fix, the middle one a new feature, the
first one a change that needs action from you. The current version is in the `VERSION` file.

## 1.5.1 (2026-12-25)
- How a company or school name is written is your choice. 1.5.0 refused a job when your papers said "Norvane" and the CV printed the full name. Now either builds; if your papers only have the
  short name, you are asked once which one you want. Another company is still refused.
- A certificate marked "In progress" can be proven. 1.5.0 always refused it.

## 1.5.0 (2026-12-25)
A full review of the skill found that its checks refused some true CVs and let some false facts through. This version fixes both. **After updating, each CV needs its jobs, degrees,
headline, skills and languages judged once** (Claude does it at the next build).

**True CVs build**
- ".NET", "University of Leeds, Leeds", "4* hotels", "40–50%", "CI/CD", 24/7, 1,250,000, dates such as 10/2019, a local phone number for +44, everyday terms (GDPR, JSON, webinar) and names such as
  "TBC Bank" or "Our Lady of Lourdes Hospital" no longer stop the build. UK and US spelling is checked with real word pairs.
- A family can share a computer, a phone number and a surname.

**False facts don't**
- Jobs, degrees, certificates, headline, skills, languages, projects and the earlier-career line need a quote like sentences do. A job's title, employer and dates must be shown to belong together, and
  every figure must be in a quote with its unit. One made-up quote stops the line, even beside a real one. A skill you turned down is refused.
- Setup asks once whether each title, degree and certificate is exactly right, and what your own part was in a team's work.

**Private things stay private**
- Confidential names are found with any apostrophe, dash or accent, in links, and in the file's hidden keywords. The text and JSON copies follow the last passed build, like the Word copy. A photo
  loses its GPS position and phone details. `~/cv-data` can be opened only from your own account. Every downloaded package is checked by SHA-256.

**Your files are read properly**
- Sidebar CVs and LinkedIn exports column by column, scanned pages one by one, Word text boxes, form fields and tracked changes, old Windows text, links behind words, iPhone photos. Hidden text is
  left out and reported. `leftout` lists what your papers say and the CV doesn't.

**The gap review reads like a recruiter**
- Claude judges each requirement by meaning, with a quote (`fit.yaml`). It used to compare words: a manager could score 0% and an assistant 100%. An unfinished qualification is never credited, and an
  answered question doesn't come back.

**Also**
- A first CV takes about five messages, in one fixed order. Small changes take a short path. Fewer permission questions for the skill's own commands.
- Dates stand beside the job title and cities beside the employer: at the right edge, some PDF readers moved them to another job.
- School results only when the job ad or the country asks for them. Tailored versions get their own file names, and their dates are compared with the main CV.

## 1.4.0 (2026-12-22)
- **Install it as a Claude plugin.** `/plugin install cv-builder --marketplace ahmedosama181/cv-builder` now works. Copies installed this way are updated by
  Claude's plugin system, so the skill's own update check and self-update stay off in them. Existing installs work and update as before.

## 1.3.1 (2026-12-22)
- **Google Drive: no more "uploads within a minute" when the app is closed.** The build now checks that Google Drive for desktop is running (macOS and Windows).
  If it's closed, it says your link still opens the old CV and that opening the app is enough. This only matters if you turned Drive on.

## 1.3.0 (2026-12-21)
- **Bullets that make sense to an outsider.** Before writing, the skill asks what each piece of work was, who relied on it and what changed, one message per
  role. Your answers are saved in `context.md` and reused, and anything you skip stays a question in the report, never a guess.
- **Every sentence is judged by meaning, not just every bullet.** An invented sentence added to a true bullet used to pass. Now Claude reads each sentence next to
  your own words (who did it, how much, what changed) and writes its verdict into `review.yaml` with a word-for-word quote. The build refuses a sentence with no
  review, one judged stretched or unsupported, or a quote that isn't really in your material. In the benchmark, fresh agents refused 84 of 84 invented sentences.
  A word-matching tripwire stays, only as a warning.
- **Promotions that parsers can read.** Two titles at one employer used to share one employer line and one list of bullets, and the OpenResume parser took a job
  title for the employer. Now each title is its own entry with its own dates, employer and bullets, and the city stands apart at the right edge. OpenResume
  now reads the employer, title and dates of every such job correctly. The build asks which title each bullet belongs to,
  and refuses one sentence printed under two jobs.
- **No job is lost at a page break.** A parser that finds each job by the gap above it can merge a job at the top of page 2 into the one before (OpenResume does).
  When that would happen, the last bullet of the job before now moves to the new page with it. `keep_jobs_whole: true` turns it off.
- **Years of experience count the time worked.** The market review and the date check used to count from the first job to today, breaks included, so
  someone could be credited with "5+ years" they hadn't worked. Now gaps don't count and jobs held at the same time count once.
- **A completely full page builds.** The margin check mistook the letter tails of the very last line for text outside the margin.
- **Blue or black headings.** Setup now asks which you want, and you can switch at any time: "make the headings black".
- **Short forms written out once.** When the ad says "row-level security" and the CV only "RLS" (or the reverse), the keyword check says
  exactly what to write, so a search for either finds you.
- **Section order for new graduates follows the degree.** If it fits the job, Education comes first. If it doesn't, projects or work come first,
  whichever is closer to the job, and Education moves below Skills. `style --recommend` shows the order and why.
- **School results are left off** (high school, A levels and similar), unless you ask for them.
- **Word copy.** `export --format docx` makes an editable Word file with the same text, fonts, lines and pages as the PDF.
- **Old versions are kept** even if you chose one fixed file: the previous one goes to `output/versions/`.
- **Clearer setup errors:** the package that failed, why, and one line to fix it. The README says why Python 3.11 is needed.
- **Benchmark:** a sixth person with a real job ad, and 36 believable invented sentences judged blind by fresh agents. All six CVs also go through the open-source OpenResume parser, results in `benchmarks/README.md`.
- **Long careers:** full context questions only for the latest 3 roles; the older ones in one combined message.
- **Checked against odd input before release.** Fixed: a blank name made every other profile's build fail; `--self` could silently replace the default
  person; a typo in `style --set` (for example `colour=black`) was saved and did nothing; extracting `CV.pdf` and `CV.docx` (or two Arabic-named files)
  overwrote the first one's text; names with accents (José, Müller) were cut into fragments by the spelling check and printed as `Jos-M-ller` in the
  file name; "twelve years of experience" in words was never checked against the job dates; a bullet written as plain text or a wrongly shaped
  `cv.yaml` ended in a Python error instead of one plain line; a profile called `con` or `aux` can't exist on Windows; employers written in Arabic were
  matched to the wrong story. Files with invisible characters (some hide instructions for an AI) are now reported, and the text copy leaves them out.
- **A short README.** The details moved to `docs/guide.md`, the benchmark tables to `benchmarks/README.md`.
- Existing profiles keep working. A build may now stop at a sentence that passed before, or at a bullet that doesn't say which of two job titles it belongs to:
  it says which one and what to do.

## 1.2.0 (2026-12-15)
- **Standing choices.** What you've decided once ("rebuild without asking", "keep my summary word for word", "two pages") is now shown to
  Claude at the start of every session and followed.
- **Google Drive** (optional): with Google Drive for desktop, every build updates the same file, so the link you shared keeps working and always
  opens your newest CV.
- The gap review no longer reports a gap that a dated line such as military service or a career break already explains.

## 1.1.0 (2026-12-15)
- **Start with anything, or nothing.** An old CV, LinkedIn and a job ad all help, but none is required. With no material, the skill
  interviews you and keeps asking until there's enough for a good CV.
- **Must-haves.** No CV is built without a target role, a way to contact you, your city, a title, employer and dates for every job, a
  year for every course, and a few real facts or skills. The skill says exactly what's missing and asks for it.
- **Forgotten dates.** It helps you work out your best estimate, asks you to confirm it, and reminds you in the report to check it.
  Years without months are now accepted when you can't remember the month.
- **Better wording from plain answers.** Everyday descriptions are turned into professional wording without adding facts. Unpaid family
  care, informal work and career breaks have a proper place.
- **Fact audit.** Every sentence is compared with your own material, and sentences in words you never used are flagged.
- **More checks:** unfinished text, first-person bullets, future dates, broken contact details, repeated bullets, private details.
- **Clearer rules for Claude:** what it may never do, and where it should use its own judgement: research, positioning, questions,
  and an honest critique of the CV.

## 1.0.0 (2026-12-15)
First public release.
- **Guided setup:** reads old CVs (PDF, Word, scanned, Arabic), a LinkedIn PDF or link, certificates and job ads. Asks only
  about what is missing or doesn't match, in small multiple-choice groups. You can stop and continue later.
- **Checked builds:** every bullet must name a source, and every number, date, title, employer, school and named tool must
  be in your own material. Each build also checks text order, pages, margins, fonts, links, spelling, confidential terms
  and leaks between profiles.
- **CV gap review:** compares your CV with real job ads for your target role, shows how much it proves, and fixes the
  gaps that your own material supports. Real gaps are listed, never faked.
- **Versions per job ad**, with keyword coverage. Your master CV stays as it is.
- **Length rule:** one page preferred, two the maximum, with a list of what to cut.
- **Safe styling:** section order, headings, colour, three fonts, text size, paper and optional photo, with a warning when a choice can
  hurt how tracking software reads the CV.
- **Update check:** at most one anonymous request every 7 days. Updates only after your yes, with a checksum, a backup
  and a rollback. Can be turned off.
- Needs Python 3.11 or newer. Tested on macOS (Apple and Intel), Windows and Linux.
- Exports: PDF, plain text, JSON Resume. Several people on one computer, kept fully apart.
