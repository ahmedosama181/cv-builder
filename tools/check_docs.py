#!/usr/bin/env python3
"""Check the documents: links between files, the version, and (with --online) web links.

  check_docs.py                              local links, headings, workflow files, VERSION = newest CHANGELOG entry
  check_docs.py --online                     also open every web link
  check_docs.py --tag v1.2.3 --notes out.md  release check: tag = VERSION; write that version's notes
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def anchors(md: str) -> set[str]:
    heads = re.findall(r"^#{1,6}\s+(.+)$", md, re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-") for h in heads}


def main(argv) -> int:
    bad = []
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    log = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    entries = re.findall(r"^## (\S+)", log, re.M)
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        bad.append(f"VERSION is not X.Y.Z: {version}")
    if not entries or entries[0] != version:
        bad.append(f"VERSION is {version} but the newest CHANGELOG entry is {entries[:1]}")
    plugin = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    market = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
    if plugin.get("version") != version:                   # plugin users only get an update when this string changes
        bad.append(f".claude-plugin/plugin.json says {plugin.get('version')}, VERSION says {version}")
    if [p.get("name") for p in market["plugins"]] != [plugin.get("name")]:
        bad.append("marketplace.json doesn't list exactly the plugin in plugin.json")
    if "--tag" in argv and argv[argv.index("--tag") + 1] != f"v{version}":
        bad.append(f"the tag {argv[argv.index('--tag') + 1]} doesn't match VERSION {version}")

    tracked = subprocess.run(["git", "-C", str(ROOT), "ls-files", "*.md", "*.yml"], capture_output=True, text=True,
                             check=True).stdout.split("\n")
    for name in filter(None, tracked):
        if name.endswith(".yml"):
            try:
                yaml.safe_load((ROOT / name).read_text(encoding="utf-8"))
            except yaml.YAMLError as e:
                bad.append(f"{name}: not valid YAML: {str(e).splitlines()[-1].strip()}")
    web: dict[str, str] = {}
    n = 0
    for name in filter(None, tracked):
        text = (ROOT / name).read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)\s]+)\)", text) + re.findall(r"(?:src|srcset|href)=\"([^\"]+)\"", text):
            n += 1
            if re.match(r"https?://", target):
                web.setdefault(target, name)
            elif target.startswith("mailto:"):
                continue
            else:
                path, _, frag = target.partition("#")
                f = (ROOT / name).parent / path if path else ROOT / name
                if not f.exists():
                    bad.append(f"{name}: {target} doesn't exist")
                elif frag and f.suffix == ".md" and frag not in anchors(f.read_text(encoding="utf-8")):
                    bad.append(f"{name}: no heading for #{frag}")
        for u in re.findall(r"(?<![\w(\"])https://[^\s)>\"'`|,]+", text):
            web.setdefault(u.rstrip(".:;"), name)
    if "--online" in argv:
        for u, name in sorted(web.items()):
            if "<" in u or "…" in u or "img.shields.io" in u or u.startswith("https://example.com"):
                continue
            try:
                req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 link-check"})
                with urllib.request.urlopen(req, timeout=20) as r:
                    print(f"✓ {r.status} {u}")
            except urllib.error.HTTPError as e:
                (print if e.code in (403, 429, 999) else lambda m: bad.append(f"{name}: {m}"))(f"? {e.code} {u} (blocks automated visits)"
                                                                                                if e.code in (403, 429, 999) else f"{e.code} {u}")
            except OSError as e:
                bad.append(f"{name}: {u}: {e}")
    for b in bad:
        print("✗ " + b)
    if "--notes" in argv and not bad:
        m = re.search(rf"^## {re.escape(version)}[^\n]*\n(.*?)(?=^## |\Z)", log, re.M | re.S)
        out = Path(argv[argv.index("--notes") + 1])
        notes = re.sub(r"\n  +(?=\S)", " ", m.group(1).strip())     # GitHub shows every line break in release notes
        out.write_text(notes + "\n\n---\n\n**Install or update:** see the [README](https://github.com/ahmedosama181/cv-builder#install). "
                       "`cv-builder.zip` and the numbered zip are the same file. The `.sha256` file lets you check the download.\n", encoding="utf-8")
    print(f"{len(bad)} problem(s); {n} links in {len(tracked) - 1} files; version {version}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
