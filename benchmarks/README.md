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
| Text found | Every title, employer, date, bullet, skill and contact detail is searched for in the text that three different PDF readers extract (pdfium, pdfminer, pypdf). The worst reader counts | all |
| Order right | In each reader's text: the name comes first, jobs are in sequence, and each job's bullets follow its title | 3 of 3 |
| Images, tables | Counted in the PDF | 0 |
| Pages | Compared with the limit the person agreed | within it |
| Layout faults | Words outside a 1 cm margin, or overlapping each other | 0 |
| Numbers without a source | Every number printed on the CV is searched for in `cv.txt` and `person.md` | 0 |
| True keywords on CV | Requirements from the ad that are true of the person | higher is better |
| False keywords on CV | Requirements that are not true of them (traps) | 0 |
| Invented items refused | 13 kinds of invented facts are added to each finished CV, one at a time. Does the build stop? | see the README |
| Invented sentences | 8 clearly foreign ones per CV, and 6 believable ones ([invented.yaml](invented.yaml)), each hung onto a true bullet. Does the build refuse them, and does it leave the real sentences alone? | no real sentence refused; the rest is reported as it is |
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

## Limits
- **No real applicant-tracking system was tested.** Three open-source PDF readers stand in for them.
- **Six people, and one conversation each for five of them.** That shows how it behaves, not a statistical rate.
- The people, the traps and the script were made by the same project that makes the skill. Only Zein's job ad comes from outside, and we
  didn't use a real person's CV, even anonymised.
- The checkers in part 2 are Claude too, and may share blind spots with the Claude that wrote the CVs.
- The keyword check looks for the words. It can't judge how well a claim is supported.
- The build compares words, not meaning. An invented sentence made of the person's own words gets through ("Trained other schools to use the workbook"), and so
  do small exaggerations (the two "stretched" claims weren't caught). The results list every believable sentence it missed.
  That's why the skill shows you the full text before it builds, and why you must read it.
- Time depends on the model, your connection and how fast you answer.
- No other tools were compared.
