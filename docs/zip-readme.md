# cv-builder: your CV, built with Claude

A skill for **Claude Code** (the Code tab in the Claude desktop app, in a local session; it needs a paid Claude plan and Python 3.11 or newer). Works on macOS, Windows and
Linux, not in the claude.ai chat, the phone app or Cowork.
Full guide, updates and help: https://github.com/ahmedosama181/cv-builder

## Install
**Easiest:** open the Claude desktop app, go to the **Code** tab, start a session in any folder, attach this zip and type:

> Install the cv-builder skill from this zip into my personal skills folder.

**By hand:**
1. Unzip this file. Inside `cv-builder-<version>` is the folder you need: `cv-builder`, the one that contains `SKILL.md`.
2. Move that `cv-builder` folder into your personal skills folder (create it if it doesn't exist):
   - **macOS and Linux:** `~/.claude/skills`. In Finder press ⇧⌘G and paste that path.
   - **Windows:** `%USERPROFILE%\.claude\skills`. Paste that in File Explorer's address bar.
3. Start a **new** Claude session.

## First run
Type **/cv-builder**. The first time, it asks before downloading its tools (about 60 MB, into a private folder). Then it asks for
whatever you have (an old CV, a LinkedIn PDF, a job ad, or nothing) and for what's missing, in about five messages.

To see it work first, type */cv-builder try the sample*. It builds the CV of Jordan Avery, who is invented.

Your CVs are saved in `~/cv-data/<your name>/output/`.

## Update
Once a week at most, it checks GitHub for a new version and asks before installing anything. To check yourself, type
**/cv-builder check-update**.

## Uninstall
- **The skill:** delete the `cv-builder` folder from your skills folder.
- **Its tools:** delete `~/Library/Caches/cv-builder` (macOS), `%LOCALAPPDATA%\cv-builder` (Windows) or
  `~/.cache/cv-builder` (Linux).
- **Your CV data (permanent):** delete `~/cv-data`.

Privacy: see `cv-builder/PRIVACY.md`. Licence: MIT. Fonts: Lato and Carlito (SIL Open Font License).
cv-builder isn't affiliated with Anthropic or LinkedIn, and can't guarantee interviews, jobs or ATS results. You are
responsible for checking that your CV is accurate.
