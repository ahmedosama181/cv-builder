#!/usr/bin/env python3
"""Write assets/requirements-hashes.lock: the pins of requirements.lock with the SHA-256 of every wheel on PyPI. Run after changing a pin."""
import json
import re
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / "assets"
out = ["# The packages of requirements.lock with the SHA-256 of every ready-made build on PyPI. pip refuses a file that doesn't match.",
       "# The pins must be the same as in requirements.lock (test SETUP1). To refresh: tools/lock_hashes.py"]
for line in (ASSETS / "requirements.lock").read_text(encoding="utf-8").splitlines():
    if m := re.match(r"([\w.\-]+)==([\w.]+)", line):
        with urllib.request.urlopen(f"https://pypi.org/pypi/{m[1]}/{m[2]}/json", timeout=20) as r:
            hashes = sorted(u["digests"]["sha256"] for u in json.load(r)["urls"] if u["packagetype"] == "bdist_wheel" and not u["yanked"])
        out += [line.strip() + " \\", " \\\n".join(f"    --hash=sha256:{h}" for h in hashes)]
(ASSETS / "requirements-hashes.lock").write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"wrote {ASSETS / 'requirements-hashes.lock'}")
