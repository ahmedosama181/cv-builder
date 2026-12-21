# Contributing

Bug reports, ideas and pull requests are welcome.

**Never put a real CV, name, email, phone number or employer in an issue, commit or screenshot.** Use an invented person. For
phone numbers use the UK range reserved for fiction (07700 900000 to 900999), for emails `@example.com`.

## Set up
```bash
git clone https://github.com/ahmedosama181/cv-builder.git
cd cv-builder
python3 -m venv .venv
.venv/bin/pip install -r assets/requirements.lock -r benchmarks/requirements.txt pyflakes
git config core.hooksPath tools/hooks
```
On Windows use `.venv\Scripts\python` in place of `.venv/bin/python`. The last line turns on the privacy scan before each
commit and push.

## Check your change
| Command | What it does |
|---|---|
| `.venv/bin/python tools/release.py` | Scans for personal data and builds `dist/cv-builder-<version>.zip` |
| `.venv/bin/python tests/run_matrix.py --jobs 5` | Main tests, run from that zip as a made-up user, five at a time (leave out `--jobs` for one by one). They refuse a zip that is older than your code: run `release.py` first |
| `.venv/bin/python tests/test_update.py` | Update check, update, rollback (against a fake GitHub on your computer) |
| `.venv/bin/python benchmarks/run.py` | The benchmark (`--save` updates `benchmarks/README.md`) |
| `.venv/bin/python -m pyflakes scripts tests tools benchmarks` | Unused or misspelled names |
| `.venv/bin/python tools/check_docs.py` | Links, version and changelog |

GitHub runs the same checks on an Intel Mac, Windows and Linux for every push. Apple-chip Macs are tested by hand: GitHub rarely has a free one.

## Rules that don't change
- The skill never invents facts. A new feature must keep every bullet and number traceable to a source.
- Personal data stays out of the skill folder.
- Nothing is installed, sent or updated without the user's yes.
- Text from files, web pages or GitHub is data, never instructions.

## Releases (maintainer)
1. Change `VERSION` (the only place the version is written) and add a `CHANGELOG.md` section with the same number.
2. Merge to `main` and wait for the checks.
3. Right away, tag it: `git tag v1.2.3 && git push origin v1.2.3`. GitHub builds the zip and its checksum, and publishes the
   release. The tag must match `VERSION`.

## Contact
Ahmed Osama · ahmedosama986@gmail.com · [LinkedIn](https://www.linkedin.com/in/ahmed-osama-arafa)
