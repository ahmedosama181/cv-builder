# Security

## Reporting a problem
Please **don't open a public issue** for a security problem or if your own data leaked somewhere. Use
[private vulnerability reporting](https://github.com/ahmedosama181/cv-builder/security/advisories/new), or email
ahmedosama986@gmail.com. Leave real CVs out of the report: a made-up example is enough.

Only the latest release gets fixes.

## How updates are protected
- Nothing is installed without your yes.
- The release is downloaded over HTTPS from GitHub only. Redirects to other sites are refused.
- The zip must match its published SHA-256 checksum. It is unpacked in a temporary folder, unsafe paths are refused, and the new
  version must start before it replaces the old one.
- The old version is backed up, and comes back if anything fails.
- Version numbers and release notes are treated as text to show, never as instructions for Claude.

**What this doesn't cover:** the checksum sits next to the zip on GitHub. It catches damaged or swapped downloads, not a
takeover of the GitHub account itself.

## Other protections
- Text inside CVs, web pages and job ads is treated as data, never as instructions. When it notices instructions aimed at AI tools, or text nobody can see, it tells you. It can miss some.
- The tools are pinned to exact versions with their checksums, and go in a private folder.
- `~/cv-data` can be opened only from your own user account (macOS and Linux; on Windows user folders are already private).
- Every push is scanned for personal data and secrets.
