# cv-builder guide

The details behind the short [README](../README.md).

## How it works
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/how-it-works-dark.svg">
  <img src="images/how-it-works-light.svg" alt="You give material, it asks what is missing, writes with sources, checks, and delivers a PDF. Anything without a source is asked about or left out." width="100%">
</picture>

| | |
|---|---|
| **Reads your material** | PDF, Word, scanned and Arabic CVs, LinkedIn exports, certificates, job ads |
| **Asks until there's enough** | Short multiple-choice questions, a few at a time. Stop any time and continue later |
| **Asks what it was for** | What each piece of work was, who relied on it and what changed. So "cut a job from 3 hours to 40 minutes" also says why that mattered. Your answers are saved, so it asks once |
| **Keeps standards** | No CV without contact details, a target role, and a title, employer and dates for every job. If you don't remember a date, it helps you estimate it and reminds you to check |
| **Checks the facts** | The build fails if a number, date, title, employer, school or named tool isn't in your material, or if Claude, reading each sentence next to your own words, finds it says more than you did (who did it, how much, what changed). Claude's judgment is written down, with a word-for-word quote for every sentence, and the build refuses a CV where any is missing or the quote isn't really in your material. See the [benchmark](../benchmarks/README.md) |
| **Reviews the gaps** | Compares your CV with real job ads for your target role, fixes what your own material supports, and lists the rest |
| **Tailors per job** | A separate version for each ad. Your master CV stays as it is |
| **Keeps it readable** | One page preferred, two the maximum. Selectable text, one column, no tables or images that confuse tracking software. A promotion prints as two jobs, each with its own title, dates and results, because that is what the software expects |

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

All options are described in [customization.md](../references/customization.md) and [data-model.md](../references/data-model.md).

## Updates
At most once every 7 days, the skill asks GitHub whether there is a newer release. If there is, Claude tells you what changed and
offers **Update now · Remind me later · Skip this version · Turn off checks**. Nothing is installed without your yes.

- **Zip installs:** the download is checked against its SHA-256 checksum, and only the skill folder is replaced.
- **Git clones:** fast-forward only, up to the release tag. It stops if you edited files.
- **Plugin installs:** the skill doesn't check or update itself; Claude's plugin system does. Type `/plugin` and choose cv-builder to update it.
- The old version is backed up. To go back, ask Claude to "roll back cv-builder".
- Your `~/cv-data` folder and your settings are never touched.

| To | Tell Claude | Or set |
|---|---|---|
| Turn checks off | "Turn off cv-builder update checks" | `CVB_UPDATE_CHECK=off` |
| Check less often | "Check for cv-builder updates every 30 days" | `CVB_UPDATE_INTERVAL_DAYS=30` |

The check sends no name, profile or identifier. If you're offline or GitHub doesn't answer, nothing happens and your CV work continues.

## Uninstall
1. **The skill:** delete `~/.claude/skills/cv-builder`, or, if you installed the plugin, remove it with `/plugin`.
2. **Its tools:** delete `~/Library/Caches/cv-builder` (macOS), `%LOCALAPPDATA%\cv-builder` (Windows) or `~/.cache/cv-builder` (Linux).
3. **Your CVs and profiles (permanent):** delete `~/cv-data`, only if you no longer want them.

## Install by hand
Download `cv-builder.zip` from the [latest release](https://github.com/ahmedosama181/cv-builder/releases/latest) and unzip it. Move the inner `cv-builder`
folder (the one with `SKILL.md`) into your skills folder: `~/.claude/skills` on macOS and Linux, `%USERPROFILE%\.claude\skills` on Windows. Or attach the
zip to a Claude Code session and type "Install the cv-builder skill from this zip into my personal skills folder".

To check the download, compare its SHA-256 with the `.sha256` file on the release page.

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

More in [troubleshooting.md](../references/troubleshooting.md). Still stuck? [Open an issue](https://github.com/ahmedosama181/cv-builder/issues/new/choose),
without personal data.
