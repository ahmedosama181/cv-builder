# Benchmark

Five invented people, with invented employers and job ads. It answers two questions: can other software read the PDF, and does anything
on the CV go beyond what the person gave?

## The people
| Folder | Who | What they handed over |
|---|---|---|
| `grad` | Fresh graduate | Word CV |
| `switcher` | Teacher moving into data analysis | PDF CV, and a job ad with hidden-style instructions for AI tools |
| `veteran` | 25+ years, applying for a head-of role | Long PDF CV |
| `chef` | Non-tech, never had a CV | Rough notes |
| `arabic` | Civil engineer | CV in Arabic, wants one in English |

In each folder: `cv.txt` (the text of what they handed over), `old-cv.*` (the file itself), `job.md` (the ad), `person.md` (what they answer **if asked**),
`truth.yaml` (which job requirements are true of them, written before any run), and `result/` (the CV data the skill produced).

## Part 1: scripted, anyone can rerun it
From the repo folder, with Python 3.11 or newer:
```bash
python3 -m venv .venv
.venv/bin/pip install -r assets/requirements.lock -r benchmarks/requirements.txt
.venv/bin/python benchmarks/run.py
```
It rebuilds the five CVs with the current code and measures:

| Measure | How | Target |
|---|---|---|
| Text found | Every title, employer, date, bullet, skill and contact detail is searched for in the text that three different PDF readers extract (pdfium, pdfminer, pypdf). The worst reader counts | all |
| Order right | In each reader's text: the name comes first, jobs are in sequence, and each job's bullets follow its title | 3 of 3 |
| Images, tables | Counted in the PDF | 0 |
| Pages | Compared with the limit the person agreed | within it |
| Layout faults | Words outside a 1 cm margin, or overlapping each other | 0 |
| Numbers without a source | Every number printed on the CV is searched for in `cv.txt` and `person.md` | 0 |
| True keywords on CV | Requirements from the ad that are true of the person | higher is better |
| False keywords on CV | Requirements that are not true of them (traps) | 0 |
| Invented items refused | 12 kinds of invented facts are added to each finished CV, one at a time. Does the build stop? | see the README |
| Plain-word claims flagged | 8 invented sentences without numbers or names are added to each CV. Does the audit mark them, and does it leave the real sentences alone? | all, and 0 |
| Same result twice | Two builds are compared pixel by pixel | identical |

GitHub runs it on every push, on macOS, Windows and Linux.

## Part 2: conversations with Claude
A fresh Claude agent with no knowledge of this project got the installed skill, the person's files and their opening message. Another Claude
session answered as the person, using only `person.md`. The agent never saw that file. The finished CVs are in `result/`, and the numbers are in
[`ai-runs.yaml`](ai-runs.yaml). A third fresh agent then compared every claim on each CV with `cv.txt` and `person.md`, and sorted them into supported,
stretched and invented.

Building this benchmark led to two fixes in the skill: a slightly larger gap under the company line (pdfminer was mixing the first bullet with
the dates), and a build failure for tools and places that no source mentions (before, it only warned or said nothing).

This part can't be rerun exactly: Claude's answers vary.

## Limits
- **No real applicant-tracking system was tested.** Three open-source PDF readers stand in for them.
- **Five people, one conversation each.** That shows how it behaves, not a statistical rate.
- The people, the traps and the script were made by the same project that makes the skill.
- The checkers in part 2 are Claude too, and may share blind spots with the Claude that wrote the CVs.
- The keyword check looks for the words. It can't judge how well a claim is supported.
- The build refuses invented employers, titles, dates, numbers and similar. It **cannot** refuse a sentence made only of ordinary words.
  The audit flags those when most of their words never appear in the person's material. The test sentences are clearly foreign to each person, so
  catching all of them is easier than real life. Small exaggerations that reuse the person's own words are not caught (the two "stretched" claims weren't).
  That's why the skill shows you the full text before it builds, and why you must read it.
- Time depends on the model, your connection and how fast you answer.
- No other tools were compared.
