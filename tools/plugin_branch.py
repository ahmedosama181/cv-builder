#!/usr/bin/env python3
"""Put a slim copy of the plugin on the local branch `plugin`: what the release zip ships, plus the manifest, icon and README.

Claude's plugin directory reads that branch. The full repository also holds tests, benchmarks and pictures, and its check
ran out of time on them. Run after a release, from a clean checkout of it, then: git push origin refs/heads/plugin

  plugin_branch.py            stage → privacy scan → commit on `plugin` (never pushes; the current branch isn't touched)
  plugin_branch.py --to DIR   only write the files to DIR, a folder that doesn't exist yet
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from release import ROOT, stage

URL = "https://github.com/ahmedosama181/cv-builder"
RAW = "https://raw.githubusercontent.com/ahmedosama181/cv-builder/main"
BRANCH = "refs/heads/plugin"


def write(dest: Path) -> None:
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    with tempfile.TemporaryDirectory() as td:
        shutil.copytree(stage(Path(td), version) / "cv-builder", dest)
    (dest / ".claude-plugin").mkdir()
    for name in ("plugin.json", "icon.png"):
        shutil.copyfile(ROOT / ".claude-plugin" / name, dest / ".claude-plugin" / name)
    shutil.copyfile(ROOT / ".gitattributes", dest / ".gitattributes")
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    text = re.sub(r'((?:src|srcset)=")(?!https?:)', rf"\1{RAW}/", text)                 # pictures and pages stay on main
    text = re.sub(r"\]\((?!https?:|#|mailto:)", f"]({URL}/blob/main/", text)
    (dest / "README.md").write_text(text, encoding="utf-8", newline="\n")


def git(*args: str, **env: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=True,
                          env=dict(os.environ, **env)).stdout.strip()


def main(argv: list[str]) -> int:
    if argv[:1] == ["--to"] and len(argv) == 2:
        write(Path(argv[1]))
        return 0
    if git("status", "--porcelain", "--untracked-files=no"):
        print("✗ Commit or undo your edits first.")
        return 1
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "cv-builder"
        write(dest)
        if subprocess.run([sys.executable, str(ROOT / "tools" / "scan.py"), str(dest)]).returncode:
            print("✗ The privacy scan failed; nothing committed.")
            return 1
        idx = {"GIT_INDEX_FILE": str(Path(td) / "index")}
        git("--work-tree", str(dest), "add", "-A", "-f", ".", **idx)
        tree = git("write-tree", **idx)
    old = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "-q", "--verify", BRANCH], capture_output=True, text=True).stdout.strip()
    if old and git("rev-parse", f"{old}^{{tree}}") == tree:
        print("Nothing changed.")
        return 0
    msg = f"Plugin files of cv-builder {(ROOT / 'VERSION').read_text(encoding='utf-8').strip()}, from {git('rev-parse', '--short', 'HEAD')}"
    new = git("commit-tree", tree, *(["-p", old] if old else []), "-m", msg, "-m", "Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    git("update-ref", BRANCH, new)
    print(f"✓ {BRANCH} is now {new[:10]}. Next: git push origin {BRANCH}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
