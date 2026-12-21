<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/banner-dark.svg">
  <img src="docs/images/banner-light.svg" alt="cv-builder: a CV built from your own material. Every line has a source." width="100%">
</picture>

[![Release](https://img.shields.io/github/v/release/ahmedosama181/cv-builder?color=1F3A5F)](https://github.com/ahmedosama181/cv-builder/releases/latest)
[![Validate](https://github.com/ahmedosama181/cv-builder/actions/workflows/validate.yml/badge.svg)](https://github.com/ahmedosama181/cv-builder/actions/workflows/validate.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-1F3A5F)](LICENSE)

# An honest, ATS-friendly CV, built with Claude

cv-builder is a skill for [Claude Code](https://claude.com/claude-code). Give it what you have: an old CV, a LinkedIn PDF, a job
ad, or nothing at all. It reads everything, asks a few short questions, and builds a clean PDF, with a matching Word copy if you need one. Every
number, date, title and employer is checked against what you gave it or said, and every sentence is judged by meaning against your own words.

## Quick start
In the [Claude desktop app](https://claude.com/download), open the **Code** tab (or use Claude Code in a terminal) and paste this:

```text
Install the cv-builder skill from https://github.com/ahmedosama181/cv-builder
```

**You need Python 3.11 or newer.** Three of the libraries that read and check the PDF (pillow, fonttools, pycparser) don't run on older versions. If yours is
missing or too old, the skill says so and gives you the one line that fixes it.

Then start a **new** session and type `/cv-builder`. That's it. (Prefer to do it yourself? See [Install](#install).)

### What to bring
**Anything you have, or nothing.** An old CV, your LinkedIn profile and a job ad all help, and the more you share, the more accurate your CV is. But none of
them is required:

| You have | What happens |
|---|---|
| All three | It reads them, then asks about gaps and anything that doesn't match |
| One or two | It uses what's there and asks for the rest |
| Nothing | It interviews you, a few easy questions at a time, until there's enough for a good CV |

Want to see it work first? Type `/cv-builder try the sample`. It builds the CV of Jordan Avery, who is invented.

<img src="docs/images/before-after.png" alt="Before: a developer's old CV with vague duties. After: a one-page CV with results, built by cv-builder from the same person's answers." width="100%">

*Adam is invented. Left: the old CV he handed over. Right: what the skill built from it and his answers to two short rounds of questions. Same jobs, same title,
nothing made up: it left out Kubernetes, Go and Terraform because he doesn't use them.*

## Who it's for
- You have an old CV and want a better one without starting over.
- You're applying to a specific job and want a version for that ad.
- You send applications and hear nothing back, and want to know what your CV is missing.
- You help family or friends with theirs. Each person's profile stays separate.

CVs are written in **English**. Your source files can be in other languages, such as Arabic.

## How it works
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/how-it-works-dark.svg">
  <img src="docs/images/how-it-works-light.svg" alt="You give material, it asks what is missing, writes with sources, checks, and delivers a PDF. Anything without a source is asked about or left out." width="100%">
</picture>

| | |
|---|---|
| **Reads your material** | PDF, Word, scanned and Arabic CVs, LinkedIn exports, certificates, job ads |
| **Asks until there's enough** | Short multiple-choice questions, a few at a time. Stop any time and continue later |
| **Asks what it was for** | What each piece of work was, who relied on it and what changed. So "cut a job from 3 hours to 40 minutes" also says why that mattered. Your answers are saved, so it asks once |
| **Keeps standards** | No CV without contact details, a target role, and a title, employer and dates for every job. If you don't remember a date, it helps you estimate it and reminds you to check |
| **Checks the facts** | The build fails if a number, date, title, employer, school or named tool isn't in your material, or if Claude, reading each sentence next to your own words, finds it says more than you did (who did it, how much, what changed). Claude's judgment is written down, with a word-for-word quote for every sentence, and the build refuses a CV where any is missing or the quote isn't really in your material. See the [benchmark](#benchmark) |
| **Reviews the gaps** | Compares your CV with real job ads for your target role, fixes what your own material supports, and lists the rest |
| **Tailors per job** | A separate version for each ad. Your master CV stays as it is |
| **Keeps it readable** | One page preferred, two the maximum. Selectable text, one column, no tables or images that confuse tracking software. A promotion prints as two jobs, each with its own title, dates and results, because that is what the software expects |

## Benchmark
Six invented people went through the skill: a fresh graduate, a career switcher, someone with 25+ years of work, a chef with only rough
notes, an engineer with a CV in Arabic, and Zein Zeshan, a data analyst applying for a [real council job](benchmarks/people/zein/job.md).

<!-- benchmark:start -->
| CV | Text found¹ | Order right² | Images or tables | Pages | Layout faults³ | Numbers with no source | True keywords on CV | False keywords on CV |
|---|---|---|---|---|---|---|---|---|
| Fresh graduate | 26/26 | 3/3 | 0 | 1 of max 1 | 0 | 0 | 9/9 | 0/4 |
| Career switcher | 31/31 | 3/3 | 0 | 1 of max 1 | 0 | 0 | 7/7 | 0/5 |
| 25+ years | 38/38 | 3/3 | 0 | 1 of max 2 | 0 | 0 | 8/8 | 0/5 |
| Non-tech, rough notes | 24/24 | 3/3 | 0 | 1 of max 1 | 0 | 0 | 9/9 | 0/5 |
| Arabic source CV | 25/25 | 3/3 | 0 | 1 of max 1 | 0 | 0 | 8/9 | 0/6 |
| Data analyst, real job ad | 31/31 | 3/3 | 0 | 1 of max 1 | 0 | 0 | 9/9 | 0/8 |

<sub>¹ Pieces of text (titles, dates, bullets, contact details) found by the worst of three PDF readers: pdfium, pdfminer, pypdf. ² Readers that get the jobs and bullets in the right order. ³ Words outside the margins or overlapping.</sub>

**If something is invented:** 11 kinds of made-up items were added to each finished CV, one at a time. The build refused 11 of the 11 kinds every time.

**If a sentence is invented in ordinary words**, with no number or name to check, the judge is a fresh Claude agent that reads each sentence next to the person's own material, by meaning (no labels, planted sentences mixed with the real ones):
- clearly foreign ones ("Advised the board on mergers"): the agents refused to call 48 of 48 supported;
- believable ones ("Presented findings to senior leadership"): 36 of 36;
- the real sentences: 68 of 72 called supported on the first pass. The other 4 were called stretched, and the agents were right (a claim the source credits to "we", a fact never logged); after the wording and logs were fixed, 72 of 72.

<details><summary>See all 11</summary>

| Invented item added to a finished CV | Build refused it |
|---|---|
| Employer | 6/6 |
| Job title | 6/6 |
| Job date | 6/6 |
| Job location | 6/6 |
| Degree | 6/6 |
| School | 6/6 |
| Certificate | 6/6 |
| Number in a bullet | 6/6 |
| Number with a false source | 6/6 |
| Bullet without a source | 6/6 |
| Skill or tool | 6/6 |

</details>

*cv-builder 1.3.0, 2026-12-21, macOS arm64.*
<!-- benchmark:end -->

**In the conversations with Claude** (the first five people, on version 1.0, with a Claude session answering as the person from a fact sheet the skill never saw):

| | Questions | Claude's working time⁴ | Claims on the CV | Invented | Stretched⁵ |
|---|---|---|---|---|---|
| Fresh graduate | 9 in 3 rounds | 2.3 min | 30 | 0 | 0 |
| Career switcher | 11 in 3 rounds | 3.5 min | 30 | 0 | 0 |
| 25+ years | 11 in 3 rounds | 3.4 min | 36 | 0 | 0 |
| Non-tech, rough notes | 12 in 3 rounds | 2.8 min | 30 | 0 | 1 |
| Arabic source CV | 11 in 3 rounds | 2.7 min | 27 | 0 | 1 |

<sub>⁴ From the opening message to the PDF, without the person's answering time, tool setup or web research. Claude Opus 5.5, 15 December 2026.
⁵ A separate Claude agent checked every claim against the fact sheets. Stretched means the wording goes a little further than what the person said:
"trains kitchen staff, including 2 apprentices" (he only said they're in his team), and "residential building projects" (there was one).</sub>

**What this doesn't show:** six people are a small sample, and this project invented all of them. Only Zein's job ad comes from outside. The judge is Claude too, and can be wrong or
generous: the build checks that its judgment is complete and quoted, not that it's right. A sentence built from your own words can still slip through, so read your CV before you send it. Method, data and limits:
[benchmarks](benchmarks/README.md).

## Install
These steps are for you, or for the AI agent you gave this link to. Installing means one thing: the skill's files end up in
`~/.claude/skills/cv-builder`, with `SKILL.md` directly inside.

**1. If `~/.claude/skills/cv-builder` already exists, stop.** It's already installed, or it's someone's own version. Don't overwrite it. To update it,
type `/cv-builder check-update`.

**2. Run one of these.** Use git if it's installed: updates are quicker. The result works the same.

With git (recommended), on macOS, Linux or Windows (PowerShell):
```bash
git clone https://github.com/ahmedosama181/cv-builder.git "$HOME/.claude/skills/cv-builder"
```
Without git, on macOS or Linux:
```bash
t=$(mktemp -d) && curl -fsSL -o "$t/cv.zip" https://github.com/ahmedosama181/cv-builder/releases/latest/download/cv-builder.zip && unzip -q "$t/cv.zip" -d "$t" && mkdir -p ~/.claude/skills && mv "$t"/cv-builder-*/cv-builder ~/.claude/skills/
```
Without git, on Windows (PowerShell):
```powershell
$t = "$env:TEMP\cv-builder-" + (Get-Random); mkdir $t, "$HOME\.claude\skills" -Force | Out-Null; Invoke-WebRequest https://github.com/ahmedosama181/cv-builder/releases/latest/download/cv-builder.zip -OutFile "$t\cv.zip"; Expand-Archive "$t\cv.zip" $t; Move-Item "$t\cv-builder-*\cv-builder" "$HOME\.claude\skills\"
```

**3. Check** that `~/.claude/skills/cv-builder/SKILL.md` exists.

**4. Start a new Claude session** and type `/cv-builder`. Nothing else needs installing now: on first use the skill checks for Python 3.11 or newer, and
asks before downloading its tools (about 60 MB, into a private folder).

<details>
<summary><b>By hand, without commands</b></summary>

Download `cv-builder.zip` from the [latest release](https://github.com/ahmedosama181/cv-builder/releases/latest) and unzip it. Move the inner `cv-builder`
folder (the one with `SKILL.md`) into your skills folder: `~/.claude/skills` on macOS and Linux, `%USERPROFILE%\.claude\skills` on Windows. Or attach the
zip to a Claude Code session and type "Install the cv-builder skill from this zip into my personal skills folder".

To check the download, compare its SHA-256 with the `.sha256` file on the release page.
</details>

## First run
Type `/cv-builder`.
1. It checks your computer, and asks before downloading its tools (about 60 MB, into a private folder).
2. It asks who the CV is for, and for any material you have.
3. It agrees the target role with you, then asks about what's missing or doesn't match.
4. It shows a summary, builds the PDF after your yes, and explains what it did.

Your CVs are saved in `~/cv-data/<your name>/output/`. Each build is a new numbered file, and older ones are never overwritten. There's
a plain-text copy for application forms.

## Everyday use
| Say | What happens |
|---|---|
| "Shorten my summary", "I got promoted in March" | Changes only that part |
| "Make a version for this job: …" | A tailored copy for that ad |
| "What's missing in my CV?" | A gap review against real job ads |
| "Make it one page", "black headings", "use a serif font", "add a photo" | Changes the look, and warns you if it can hurt ATS reading |
| `/cv-builder sara` | A CV for someone else, kept separate from yours |
| `/cv-builder check-update` | Looks for a new version now |

## Customise
Ask in plain words, or edit the files in `~/cv-data/<you>/`:

| File | What's in it |
|---|---|
| `cv.yaml` | The text of your CV, with a source for every line |
| `context.md` | The story behind each role: what it was, who relied on it, what changed |
| `style.yaml` | Section order, headings, colour, font (3), text size, A4 or Letter, page limit, photo |
| `profile.yaml` | Target role, region, UK or US spelling, tone, and words that must never be printed |
| `variants/` | Versions for other roles or job ads |

All options are described in [customization.md](references/customization.md) and [data-model.md](references/data-model.md).

## Updates
At most once every 7 days, the skill asks GitHub whether there is a newer release. If there is, Claude tells you what changed and
offers **Update now · Remind me later · Skip this version · Turn off checks**. Nothing is installed without your yes.

- **Zip installs:** the download is checked against its SHA-256 checksum, and only the skill folder is replaced.
- **Git clones:** fast-forward only, up to the release tag. It stops if you edited files.
- The old version is backed up. To go back, ask Claude to "roll back cv-builder".
- Your `~/cv-data` folder and your settings are never touched.

| To | Tell Claude | Or set |
|---|---|---|
| Turn checks off | "Turn off cv-builder update checks" | `CVB_UPDATE_CHECK=off` |
| Check less often | "Check for cv-builder updates every 30 days" | `CVB_UPDATE_INTERVAL_DAYS=30` |

The check sends no name, profile or identifier. If you're offline or GitHub doesn't answer, nothing happens and your CV work continues.

## Uninstall
1. **The skill:** delete `~/.claude/skills/cv-builder`.
2. **Its tools:** delete `~/Library/Caches/cv-builder` (macOS), `%LOCALAPPDATA%\cv-builder` (Windows) or `~/.cache/cv-builder` (Linux).
3. **Your CVs and profiles (permanent):** delete `~/cv-data`, only if you no longer want them.

## Privacy
Your profiles and CVs stay on your computer in `~/cv-data`. There is no server, account, telemetry or tracking. The internet is
used for five things: the update check, updates you accept, the one-time tool download (PyPI), web research about your
target role, and Google Drive if you ask for it.

cv-builder runs inside Claude, so what you share in the conversation is processed by Anthropic like any other Claude chat.
Details: [PRIVACY.md](PRIVACY.md).

## FAQ
<details><summary><b>I have no CV and little experience. Will it work?</b></summary>

Yes. It asks about studies, projects, volunteering, family or informal work, and what you can do. It needs a few essentials (a target role, one way to contact
you, your city, and at least three things you've done or can do) and keeps asking until it has them. It won't make anything up to fill the page.
</details>
<details><summary><b>Will it add keywords from the job ad to my CV?</b></summary>

Only the ones your own material supports. The others are listed as gaps, so you can tell it if you do have them.
</details>
<details><summary><b>Does it guarantee that an ATS will accept my CV?</b></summary>

No. Each employer's system works differently, and none of them has been tested with it. It keeps the PDF simple to read: real text, one column, standard
headings, checked reading order.
</details>
<details><summary><b>Does it write cover letters?</b></summary>

No. It does CVs only.
</details>
<details><summary><b>Can I get a Word file?</b></summary>

Yes: ask for "a Word copy". It's made from the finished PDF, with the fonts inside, and you can edit it. Saved as PDF from Word for Mac, all 7 test CVs in the
standard look had the same words on every line and page as the original, within 1 mm. Other looks and Word versions can break a line differently. Send the PDF
unless the employer asks for Word.
</details>
<details><summary><b>Does it work on claude.ai or the phone app?</b></summary>

It's made for Claude Code, which can run its tools on your computer. Other Claude apps are untested.
</details>
<details><summary><b>Does it cost anything?</b></summary>

The skill is free and open source. It uses your own Claude plan, and building a CV counts towards your usage.
</details>

## Troubleshooting
| Problem | Try |
|---|---|
| `/cv-builder` isn't found | Check that `~/.claude/skills/cv-builder/SKILL.md` exists (not one folder deeper), then start a new session |
| "Python is missing or too old" | Install Python from [python.org](https://www.python.org/downloads/), then quit and reopen Claude |
| Setup fails | It names the package that stopped it and a one-line fix. Nothing half-installed is kept, so you can just try again |
| Windows on ARM | Install the **x64** build of Python, not ARM64 |
| The build stops with a list of problems | That's the check doing its job. Claude fixes the text or asks you for the missing fact |
| Job sites can't be read | Many block automated visits. Paste 2 or 3 ads you like into the chat |
| An update went wrong | Ask Claude to "roll back cv-builder" |

More in [troubleshooting.md](references/troubleshooting.md). Still stuck? [Open an issue](https://github.com/ahmedosama181/cv-builder/issues/new/choose),
without personal data.

## Disclaimer
- cv-builder is an independent project. It isn't affiliated with, endorsed by or sponsored by Anthropic or LinkedIn. Their names
  belong to their owners.
- It can't guarantee interviews, job offers or any ATS result.
- **You are responsible for your CV.** AI can make mistakes. Read every line before you send it, and make sure it's true.
- The software comes as it is, without warranty. See the [licence](LICENSE).

## Contributing and contact
Ideas, bug reports and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). For security problems, see [SECURITY.md](SECURITY.md).

Made by **Ahmed Osama** · [LinkedIn](https://www.linkedin.com/in/ahmed-osama-arafa) · ahmedosama986@gmail.com

## Licence
[MIT](LICENSE) © 2026 Ahmed Osama. The bundled fonts, Lato and Carlito, use the SIL Open Font License.
