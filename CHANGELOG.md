# Changelog

Versions follow [Semantic Versioning](https://semver.org): the last number is a fix, the middle one a new feature, the
first one a change that needs action from you. The current version is in the `VERSION` file.

## 1.3.0 (2026-12-20)
- **Bullets that make sense to an outsider.** Before writing, the skill asks what each piece of work was, who relied on it and what changed, one message per
  role. Your answers are saved in `context.md` and reused, and anything you skip stays a question in the report, never a guess.
- **Every sentence is checked, not just every bullet.** An invented sentence added to a true bullet used to pass. Now the build takes each sentence, and each
  part of it, looks for its words in the source it names, and fails if they aren't there. Honest rewording still works: the skill shows the passage it came from.
- **Blue or black headings.** Setup now asks which you want, and you can switch at any time: "make the headings black".
- **Short forms written out once.** When the ad says "row-level security" and the CV only "RLS" (or the reverse), the keyword check says
  exactly what to write, so a search for either finds you.
- **Section order for new graduates follows the degree.** If it fits the job, Education comes first. If it doesn't, projects or work come first,
  whichever is closer to the job, and Education moves below Skills. `style --recommend` shows the order and why.
- **School results are left off** (high school, A levels and similar), unless you ask for them.
- **Word copy.** `export --format docx` makes an editable Word file with the same text, fonts, lines and pages as the PDF.
- **Old versions are kept** even if you chose one fixed file: the previous one goes to `output/versions/`.
- **Clearer setup errors:** the package that failed, why, and one line to fix it. The README says why Python 3.11 is needed.
- **Benchmark:** a sixth person with a real job ad, and 36 believable invented sentences, including the ones it misses.
- Existing profiles keep working. A build may now stop at a sentence that passed before: it says which one and what to do.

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
