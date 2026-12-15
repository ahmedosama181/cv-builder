# Changelog

Versions follow [Semantic Versioning](https://semver.org): the last number is a fix, the middle one a new feature, the
first one a change that needs action from you. The current version is in the `VERSION` file.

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
