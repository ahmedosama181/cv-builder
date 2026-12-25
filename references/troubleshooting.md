# Troubleshooting and installs

Always ask before installing anything, and say what it is, how big it is and where it goes.

## Installing Python (none found, or older than 3.11)
cv-builder needs Python 3.11 or newer, because pillow 13, fonttools 4.69 and pycparser 3.12 don't run on older versions. Use this section when `python3`, `py` and `python` are all missing, or when
`doctor` says the Python it found is too old. Apple's built-in `/usr/bin/python3` is 3.9, which is too old.

**macOS.** Offer these, recommended first:
1. **The official installer from python.org (Recommended):** download "macOS 64-bit universal2 installer" for
   Python 3.14 from https://www.python.org/downloads/macos/ (about 45 MB). Open it and click through. It installs
   into `/Library/Frameworks/Python.framework` and adds `python3` to the Terminal path. The person runs it
   themselves; it asks for their Mac password.
2. If Homebrew is already installed (`brew --version` works): `brew install python@3.14` (after a yes).

Don't rely on Apple's "install developer tools" dialog, which can pop up when you type `python3`. It installs
Python 3.9, which is too old.

**Windows.** Offer these, recommended first:
1. **winget (Recommended, built into Windows 10/11):** `winget install --id Python.Python.3.14 -e` (after a yes;
   about 30 MB, into `%LOCALAPPDATA%\Programs\Python`).
2. Or python.org → Downloads → Windows → "Windows installer (64-bit)". Tick **"Add python.exe to PATH"**.

**Windows on ARM** (Surface Pro X, Copilot+ PCs): the tools need the **x64** Python. Use
`winget install --id Python.Python.3.14 -e --architecture x64`. Windows runs it through emulation.

**Linux:** `sudo apt install python3 python3-venv` (Debian/Ubuntu) or the distribution's equivalent. This needs the
person's password, so they run it themselves.

Then **quit and reopen the Claude app**: running sessions don't see a newly installed Python. Start a new session and
type /cv-builder.

If the person says "not now", give them the exact choice above as a short checklist (what to download, from where,
then restart Claude and type /cv-builder), and stop there. Don't create a profile before the tools work.

## Doctor and setup messages
| Message | Meaning and fix |
|---|---|
| `NEEDS_SETUP` | Normal on first use. Ask, then run `CVB setup --yes` (about a 60 MB download; about 200 MB on disk, in the user's cache folder) |
| "No internet connection" (setup) | Setup and research need it; building an existing CV doesn't once the tools are installed. Behind a company proxy, set `HTTPS_PROXY` first |
| "Setup is already running" | It takes minutes and may have moved to the background. Wait, then run doctor. Never start it twice |
| "not the one this skill was tested with" | A downloaded package didn't match its checksum and was refused. Try another network; if it repeats, report it on GitHub |
| "An earlier install did not finish" | Setup was interrupted. `setup --yes` deletes the half-finished folder and starts clean |
| "Tools are installed but broken" | Run `CVB setup --yes` again (after a yes) |
| "This Python is the ARM64 build" | Windows on ARM: install x64 Python (above) |
| "… can't be a folder name on Windows" | A profile called con, prn, aux, nul, com1–9 or lpt1–9. Add the surname or a number (`con-1`) |
| "Data folder … is inside a Git repository" | Move `~/cv-data` somewhere outside any Git project, or set `CV_DATA_ROOT` |
| "✗ <package>: …" during setup | The package that stopped the install, why, and a one-line fix. Nothing half-installed is kept |

## Build messages
| Message | Fix |
|---|---|
| "uses an older format (schema N)" | The skill was updated. Run `CVB migrate <person>` (backs up first) |
| "is not valid YAML (line X)" | Fix that line. Usually a missing quote around text containing `: ` or `#` |
| "the character(s) … are not in the font" | Emoji or a non-Latin script in the text. Use Latin spelling, or remove the emoji |
| "N pages (limit M)" | Cut using the suggestions printed. Ask the person what to drop. Past 2 pages, warn them that 2 is the maximum; set `page_limit=3` only if they insist. Never shrink the text below 9.5pt |
| "unknown words" | Fix typos. Add real names (people, employers, tools) to the person's `wordlist.txt` |
| "number(s) not in the evidence" | The quotes of that line don't state the figure, whole and with its unit. Quote the words where the person says it, or take the number out |
| "N fact(s) … have no review yet" | New since 1.5: jobs, degrees, skills, the headline and languages need a quote too. `CVB review <person>`, then fill in `facts:` |
| "no single quote shows this title and employer together" | Quote the lines where they stand side by side. If there are none, ask the person and log the answer in one line |
| "differs from the main CV" | A version has its own copy of a job with other dates. Correct the wrong one |
| "skill 'X' is not in any source" | Log it if they said it, take it out, or add their own words as a quote with `for: X` |
| "N sentence(s) have no meaning review yet" | New or edited sentences. Run `CVB review <person>`, judge each one against the person's material, fill in `review.yaml` (`standards.md` → Meaning review) |
| "not supported by its source (review says stretched / unsupported)" | Your own review says the sentence goes beyond what they said. Cut it, say it as they said it, or ask them and log the answer |
| "evidence rejected …" / "review incomplete …" / "review contradicts itself …" | The quote isn't in a source the sentence cites (or is from a job ad), a field is missing, or "supported" has something in `beyond` or a "not-stated". Fix the entry; never loosen the verdict to pass |
| "has N job titles, so each bullet needs `role:`" | A promotion: each title prints as its own job. Add `role: <title>` to each bullet from the person's material, or ask them which title it belongs to |
| "review is for another job title" | The bullet moved to another title after it was reviewed. Judge it again for that title and set the entry's `role` |
| "Build it again first" (Word export) | The Word copy is made only from the last PDF that passed the checks |
| "date … not found in any source" | Ask the person; log the answer in `answers.md` |
| "leak: …'s email" | Another person's data got into this profile. Remove it; never copy between profiles. Family with one phone or name: ask once, then `shares_with:` |
| "'…' is not a style setting" | A typo in `style --set`. The message names the real settings ("colour" is `accent`). Nothing was saved |
| "style setting '…' does nothing" | `style.yaml` holds a key the build doesn't know, so the look isn't what the person thinks. Fix the name or remove it |

## Update messages
| Message | Fix |
|---|---|
| "Couldn't check for updates: …" | Offline, or GitHub's hourly limit (60 requests per network). Nothing changed. Try again later |
| "doesn't match its SHA-256 checksum" | The download was damaged or altered. It was thrown away. Try again; if it repeats, report it on GitHub |
| "files in the skill folder were edited" | Git clone with local edits: commit or undo them, then update |
| "the skill folder is in use" | Windows: close other Claude sessions and File Explorer windows showing that folder, then retry |
| The new version misbehaves | `CVB self-update --rollback` |
| The computer stopped in the middle of an update and `cv-builder` is gone from the skills folder | Rename the hidden `.cv-builder-old-…` folder next to it back to `cv-builder` |

## Where things are
`CVB paths` prints the skill folder, the data folder, the tool cache and whether the tools are ready.
- Data: `~/cv-data/` (Windows: `C:\Users\<you>\cv-data`).
- Tools: macOS `~/Library/Caches/cv-builder`; Windows `%LOCALAPPDATA%\cv-builder`; Linux `~/.cache/cv-builder`.
