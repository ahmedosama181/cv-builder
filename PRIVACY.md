# Privacy

cv-builder has no server, no account, no telemetry and no tracking. The author never receives anything from you.

## Where your data lives
- Your profiles, source files and finished CVs stay on your computer in `~/cv-data`
  (Windows: `C:\Users\<you>\cv-data`).
- The skill folder never holds your data. Updating or deleting the skill doesn't touch `~/cv-data`.

## What uses the internet
| What | When | Where to | What is sent |
|---|---|---|---|
| Update check (not in plugin installs) | Once every 7 days when you use the skill, again at the next start if it failed, or when you run `check-update` | GitHub | An ordinary web request for the latest release. No name, profile or identifier |
| Updating | Only after you say yes | GitHub | An ordinary download request |
| Installing the tools | Once, after you say yes, and again if a new version needs newer tools | PyPI (Python's package site) | Ordinary download requests, for exact versions. A file whose SHA-256 isn't the expected one is refused |
| Role research | When you build, tailor or review a CV | Claude's web search, and the pages it opens | The role, region and skills, not your personal details |
| Google Drive | Only if you turn it on | Your own Google Drive | Your CV, after each build |

As with any website, GitHub and PyPI can see your IP address.

**Claude itself:** cv-builder runs inside Claude. What you type, and the files Claude reads to build your CV, are processed by
Anthropic like the rest of your Claude conversations, under Anthropic's own privacy terms and your Claude settings.

**Copies on your computer:** Claude Code keeps its own plain-text record of each conversation, and of files it changed, in `~/.claude`, by default for 30 days.
Your CV can be in there too.

**Other people using this computer:** on macOS and Linux, `~/cv-data` can be opened only from your own user account.

## Turning the update check off
Tell Claude "turn off cv-builder update checks", set the environment variable `CVB_UPDATE_CHECK=off`, or add
`update_checks: 'off'` to `~/cv-data/config.yaml`. To change the interval, use `update_interval_days` or
`CVB_UPDATE_INTERVAL_DAYS`.

## Deleting everything
To delete Claude Code's own records as well, run `claude purge` in a terminal. Then delete `~/cv-data`, the skill folder `~/.claude/skills/cv-builder`, and the tools folder (macOS
`~/Library/Caches/cv-builder`, Windows `%LOCALAPPDATA%\cv-builder`, Linux `~/.cache/cv-builder`).
