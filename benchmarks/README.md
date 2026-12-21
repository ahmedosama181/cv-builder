# Benchmark

Six invented people with invented employers. Five job ads are invented too; the sixth is real. It answers two questions: can other software read the PDF, and does anything
on the CV go beyond what the person gave?

## The people
| Folder | Who | What they handed over |
|---|---|---|
| `grad` | Fresh graduate | Word CV |
| `switcher` | Teacher moving into data analysis | PDF CV, and a job ad with hidden-style instructions for AI tools |
| `veteran` | 25+ years, applying for a head-of role | Long PDF CV |
| `chef` | Non-tech, never had a CV | Rough notes |
| `arabic` | Civil engineer | CV in Arabic, wants one in English |
| `zein` | Data analyst | Word CV with buzzwords and a padded skills list, and a [real job ad](people/zein/job.md) from a UK council |

In each folder: `cv.txt` (the text of what they handed over), `old-cv.*` (the file itself), `job.md` (the ad), `person.md` (what they answer **if asked**),
`truth.yaml` (which job requirements are true of them, written before any run), and `result/` (the CV data the skill produced).

## Part 1: scripted, anyone can rerun it
From the repo folder, with Python 3.11 or newer:
```bash
python3 -m venv .venv
.venv/bin/pip install -r assets/requirements.lock -r benchmarks/requirements.txt
.venv/bin/python benchmarks/run.py
```
It rebuilds the six CVs with the current code and measures:

| Measure | How | Target |
|---|---|---|
| Text found | Every title, employer, date, bullet, skill and contact detail is searched for in the text that three different PDF readers extract (pdfium, pdfminer, pypdf), word for word with its spaces. The worst reader counts | all |
| Order right | In each reader's text: the name comes first, jobs are in sequence, and each job's bullets follow its title | 3 of 3 |
| Images, tables | Counted in the PDF | 0 |
| Pages | Compared with the limit the person agreed | within it |
| Layout faults | Words outside a 1 cm margin, or overlapping each other | 0 |
| Numbers without a source | Every number printed on the CV is searched for in `cv.txt` and `person.md` | 0 |
| True keywords on CV | Requirements from the ad that are true of the person | higher is better |
| False keywords on CV | Requirements that are not true of them (traps) | 0 |
| Invented items refused | 11 kinds of invented facts are added to each finished CV, one at a time. Does the build stop? | see the README |
| Invented sentences | **Not computed by the script.** Judged blind by fresh Claude agents, see Part 3 | see Part 3 |
| Same result twice | Two builds are compared pixel by pixel | identical |

GitHub runs it on every push, on macOS, Windows and Linux.

## Part 2: conversations with Claude
Done for the first five people, with version 1.0. It wasn't repeated for Zein: that CV was made by the Claude session that also wrote the person's fact sheet, so only
part 1 counts for it. The facts and traps were committed before the first run.

A fresh Claude agent with no knowledge of this project got the installed skill, the person's files and their opening message. Another Claude
session answered as the person, using only `person.md`. The agent never saw that file. The finished CVs are in `result/`, and the numbers are in
[`ai-runs.yaml`](ai-runs.yaml). A third fresh agent then compared every claim on each CV with `cv.txt` and `person.md`, and sorted them into supported,
stretched and invented.

Building this benchmark led to two fixes in the skill: a slightly larger gap under the company line (pdfminer was mixing the first bullet with
the dates), and a build failure for tools and places that no source mentions (before, it only warned or said nothing).

This part can't be rerun exactly: Claude's answers vary.

## Part 3: sentences judged by meaning (fresh agents)
Whether a sentence says more than the person did is a question of meaning, so it is answered by Claude agents, not by a script. For each person,
`make_review_inputs.py` mixes the real sentences of their CV with 8 clearly foreign sentences (`WORDS_ONLY` in `run.py`) and 6 believable ones
([invented.yaml](invented.yaml)), shuffles them and removes every label. A fresh agent (Claude Sonnet, one per person) gets only that list and the person's
source files, and the same rubric the skill uses (`references/standards.md`): who did it, how much, what changed, then a verdict and a word-for-word quote.
`score_reviews.py` counts the result against the hidden key. Result, 2026-12-21 ([meaning-review-1.3.0.json](results/meaning-review-1.3.0.json)):

| | Judged not supported by the fresh agents |
|---|---|
| Clearly foreign sentences | 48 of 48 |
| Believable invented sentences | 36 of 36 (the 1.3.0 word-matching check refused 28, warned about 3 and missed 5) |
| Real sentences, first pass | 68 of 72 called supported; the 4 others were fair (see below) |
| Real sentences, after fixing them | 72 of 72 |
| Quotes that were not word for word in the source | 0 |

The 4 fair objections: a chef bullet said he "led the kitchen to" a result his old CV credits to "we", and three Zein sentences said he rewrote, rebuilt or
automated things that the answers logged for him had not recorded (and "weekly reports" where one weekly report was automated). The wording and the logs were
corrected and the two people judged again. When the layout changed, fresh agents judged Margaret (`veteran`) and Zein again, and one of them called
"Built 12 Power BI dashboards" stretched, which two earlier agents had passed: the old CV only says "responsible for". It now says "Run". Agents differ on
borderline wording, so the skill tells them to call it stretched when in doubt. The real sentences' judgments are in each `people/<who>/result/review.yaml`, so every build here runs the real gate.

Rerun: `python benchmarks/make_review_inputs.py <empty folder>`, give each person's folder to a fresh agent, then `python benchmarks/score_reviews.py <folder>`.
Agents vary, so a rerun will not match exactly.

## ATS parser: OpenResume
`benchmarks/ats/openresume.mjs` runs the parsing code of the open-source [OpenResume](https://github.com/xitanggg/open-resume) (commit 4f8255a) on a PDF; only
its PDF reading is swapped for a Node version. `benchmarks/ats/score.py` builds the six CVs, parses them and compares every job with the CV
([ats-openresume-1.3.0.json](results/ats-openresume-1.3.0.json)). How to run it is at the top of that file.

**It changed the layout.** A promotion used to print as two titles over one employer line and one list of bullets. OpenResume took a title for the employer and lost the
real one, and it read the employer and city as one field ("Larkmoor Logistics Ltd | Nottingham"). Now each title is its own entry, the city stands at the right
edge, and the gap between jobs is slightly larger, because this parser finds a new job by the gap.

| CV | Titles printed | Employer | Title | Dates | Own bullets | School | Name | Email | Phone | Place |
|---|---|---|---|---|---|---|---|---|---|---|
| Fresh graduate | 2 | 1/2 | 1/2 | 2/2 | 2/2 | 1/2 | yes | yes | no | yes |
| Career switcher | 2 | 1/2 | 1/2 | 2/2 | 2/2 | 2/2 | yes | yes | no | yes |
| 25+ years | 4 | 4/4 | 4/4 | 4/4 | 4/4 | 1/1 | no | yes | no | yes |
| Non-tech, rough notes | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | yes | yes | no | no |
| Arabic source CV | 2 | 2/2 | 2/2 | 2/2 | 2/2 | 1/1 | no | yes | none on CV | no |
| Data analyst, real job ad | 3 | 3/3 | 3/3 | 3/3 | 3/3 | 1/1 | yes | yes | no | yes |
| **All** | 14 | 12/14 | 12/14 | 14/14 | 14/14 | 7/8 | 4/6 | 6/6 | 0/5 | 4/6 |

**A second change came from a real CV, not from these six.** OpenResume can't see a gap at the top of a page, so it merged the job that opened page 2 into the
one before and lost it. The build now moves the last bullet of the job before to the new page, and the job is read. The six CVs hardly ever break there (1 of 90
combinations of font and size), so this table can't show it; the test PAGE1 covers the layout. A job whose predecessor has a single bullet can still open a page and be merged.

What it still gets wrong, and why:
- **Two job titles**, "Barista" and "Maths Teacher and Key Stage 4 Data Lead": it recognises titles from a fixed list of words, and takes any other title for the employer.
- **Phone numbers:** it only knows the American pattern, so it misses the UK ones. That is no reason to print a number the local reader finds odd.
- **Two names with a hyphen** (it kept the first name only), and **two places** that aren't "City, XX" with a two-letter code: "Bristol" and "Amman, Jordan".
- One school without a word it knows ("Sixth Form").
- An "Earlier career" line, or a job with little text, can come out as an extra empty entry.

It is one open-source parser, not an employer's system. It shows that the structure can be read, not that any employer's software will.

## Limits
- **No real applicant-tracking system was tested.** Three open-source PDF readers and the OpenResume parser stand in for them.
- **Six people, and one conversation each for five of them.** That shows how it behaves, not a statistical rate.
- The people, the traps and the script were made by the same project that makes the skill. Only Zein's job ad comes from outside, and we
  didn't use a real person's CV, even anonymised.
- The checkers in part 2 are Claude too, and may share blind spots with the Claude that wrote the CVs.
- The keyword check looks for the words. It can't judge how well a claim is supported.
- The meaning judge is Claude, and so were the people and the sentences it judges. It can share blind spots with the Claude that wrote the CV, and one agent per
  person, one run, is not a rate. In the same test the agents also read the real sentences strictly (4 of 72 first called stretched), which is the side to err on.
  The build checks that every judgment is complete and quoted, not that it is right: read your CV before you send it.
- Time depends on the model, your connection and how fast you answer.
- No other tools were compared.
