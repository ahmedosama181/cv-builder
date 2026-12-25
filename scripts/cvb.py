#!/usr/bin/env python3
"""cv-builder command line. One entry point for macOS, Windows and Linux.

Run it with any Python 3.11+:
    macOS/Linux:  python3 <skill>/scripts/cvb.py <command> ...
    Windows:      py -3 <skill>\\scripts\\cvb.py <command> ...   (or: python ...)

Commands that only need the standard library run directly (doctor, setup, paths,
research-status, version, check-update, self-update). Every other command re-runs itself inside the private Python
environment that `setup` creates, so the user's own Python packages are never touched.

  doctor                         check everything needed; says what is missing
  setup --yes                    install the pinned packages (only after the user agreed)
  people                         list profiles and who is the default
  try-sample                     build the fictional sample profile (no personal data needed)
  new <person> --name "Full Name" [--self [--replace-default]]
  status <person>                onboarding stage, whether there's enough to build, what to ask next
  onboard <person> --stage <s> [--note "..."] | --done
  summary <person>               profile summary to confirm before building
  extract <person> <file>...     copy materials into sources/ and extract their text
  context <person>               the story behind each role: what's answered, what to ask (saved in context.md)
  review <person> [--variant v] [--tidy]   list the sentences that need a meaning review and add empty entries to review.yaml
  leftout <person> [--variant v] what their own papers say and the CV doesn't: show it before they approve
  audit <person> [--variant v]   every sentence, its meaning review, and the closest passage in the person's own material
  build <person> [--variant v] [--dry-run]   compile, check, save a new version (dry run: measure only)
  match <person> <keywords-file> [--variant v]   keyword coverage: in CV / supported / gap
  gaps <person> [<market-file>] [--variant v]    CV gap review against the role's ads: what to judge, then ranked fixes + questions
  answer <person> <id>... yes|no|skip ["their words"]   log the answer to a gap question, so it isn't asked again
  style <person> [--options | --check | --recommend | --set k=v ... ] [--variant v]
  variant <person> new <slug> --role "..." [--region "..."] [--jd sources/x.md] | list
  diff <person> [--variant v]    what changed since the last build (YAML paths)
  export <person> --format docx|txt|json [--variant v]   Word, plain text or JSON Resume
  migrate <person>|--all         upgrade old profiles (backup first)
  research-status "<role>" "<region>"
  paths | version
  check-update                   look for a new release now [--status | --skip X.Y.Z | --off | --on | --every DAYS]
  self-update --yes | --rollback update the skill (only after the user agreed), or undo the last update
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True   # never write __pycache__ into the installed skill folder

from cvlib import env  # noqa: E402  (stdlib only)

STDLIB_COMMANDS = {"doctor", "setup", "paths", "version", "research-status", "check-update", "self-update"}


def main(argv: list[str]) -> int:
    if not argv or argv[0] in {"-h", "--help", "help"}:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd in STDLIB_COMMANDS:
        return env.run_stdlib_command(cmd, argv[1:])

    # Everything else needs the private environment.
    if not env.in_private_env():
        py = env.paths.venv_python()
        if not env.venv_ready():
            print("✗ cv-builder's tools are not installed yet (or need an update).\n"
                  "  Run the check first:  cvb.py doctor", file=sys.stderr)
            return 3
        return subprocess.run([str(py), "-I", str(Path(__file__).resolve()), *argv]).returncode

    from cvlib import commands  # imports third-party packages; only inside the private env
    return commands.dispatch(cmd, argv[1:])


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to a legacy code page
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    sys.exit(main(sys.argv[1:]))
