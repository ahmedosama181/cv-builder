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

<img src="docs/images/before-after.png" alt="Before: a data analyst's old CV with vague duties. After: a one-page CV that says what each piece of work was for, built by cv-builder from the same person's answers." width="100%">

*Zein is invented; the job ad is real. Same jobs, nothing made up: the skill asked what the work was for, and left out Tableau, Git and machine learning because Zein doesn't use them at work.*

## Install
You need [Claude Code](https://claude.com/claude-code) (in the [desktop app](https://claude.com/download), open the **Code** tab) and Python 3.11 or newer. Paste this:

```text
Install the cv-builder skill from https://github.com/ahmedosama181/cv-builder
```

Then start a **new** session and type `/cv-builder`. On first use it asks before downloading its tools (about 60 MB, into a private folder).

Prefer plugins? Type this in Claude Code instead (use one way, not both):
```text
/plugin install cv-builder --marketplace ahmedosama181/cv-builder
```

<details>
<summary><b>Install it yourself, or steps for an AI agent</b></summary>

The skill's files must end up in `~/.claude/skills/cv-builder`, with `SKILL.md` directly inside. **If that folder already exists, stop:** don't overwrite it. To
update it, type `/cv-builder check-update`. Otherwise run one of these, check that `SKILL.md` is there, and start a new session.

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

No commands? See [the guide](docs/guide.md#install-by-hand).
</details>

## Use
Bring an old CV, your LinkedIn PDF, a job ad, or nothing: it asks for the rest. To see it work first, type `/cv-builder try the sample`.

| Say | What happens |
|---|---|
| `/cv-builder` | Builds or rebuilds your CV |
| "Make a version for this job: …" | A tailored copy for that ad |
| "What's missing in my CV?" | A review against real job ads for your role |
| "I got promoted in March", "make it one page", "black headings" | Changes only that |
| "Give me a Word copy" | An editable copy that matches the PDF |

## What to expect
- **Nothing invented.** The build stops if a number, date, title or employer isn't in your material, or if a sentence is judged to say more than you did.
- **Easy for software to read.** Real text, one column, standard headings, no tables or images. One page preferred, two at most.
- **Private.** Your files stay in `~/cv-data` on your computer, with no account or tracking. What you share in the chat is processed by Anthropic, like any
  other Claude chat. [More](PRIVACY.md)
- **English CVs only.** Your own files can be in other languages, such as Arabic. No cover letters.

**Tested on six invented people:** all 11 kinds of made-up facts were refused, and separate Claude agents caught all 84 invented sentences. No employer's ATS has
been tested, and AI can make mistakes: **read every line before you send it.** [Results and limits](benchmarks/README.md)

## More
[Guide](docs/guide.md): options, updates, uninstall, questions, troubleshooting · [What's new](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) ·
[Report a problem](https://github.com/ahmedosama181/cv-builder/issues/new/choose) (without personal data) · [Security](SECURITY.md)

Made by **Ahmed Osama** · [LinkedIn](https://www.linkedin.com/in/ahmed-osama-arafa) · ahmedosama986@gmail.com

[MIT licence](LICENSE). The bundled fonts, Lato and Carlito, use the SIL Open Font License. Independent project, not affiliated with Anthropic or LinkedIn.
