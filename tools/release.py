#!/usr/bin/env python3
"""Build a release zip: stage an allowlist of files → privacy scan → deterministic zip → re-scan the zip.

Usage: release.py [--out dist]
Output: dist/cv-builder-<version>.zip, dist/cv-builder-<version>.zip.sha256, dist/SCAN-REPORT-<version>.md
Refuses to write the zip if either scan finds anything.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT
SHIPPED = ("SKILL.md", "VERSION", "CHANGELOG.md", "LICENSE", "PRIVACY.md", "scripts", "references", "assets", "examples")
ALLOWED_EXT = {".md", ".py", ".typ", ".yaml", ".txt", ".lock", ".ttf", ".keep"}
ALLOWED_NAMES = {"VERSION", "LICENSE", "OFL.txt", ".keep"}
SKIP = {"__pycache__", ".DS_Store", "output", ".preview", ".backup"}
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def stage(dest: Path, version: str) -> Path:
    top = dest / f"cv-builder-{version}"
    (top / "cv-builder").mkdir(parents=True)
    files = [f for name in SHIPPED for f in ([SKILL / name] if (SKILL / name).is_file() else (SKILL / name).rglob("*"))]
    for f in sorted(files):
        rel = f.relative_to(SKILL)
        if any(part in SKIP for part in rel.parts) or not f.is_file():
            continue
        if f.suffix not in ALLOWED_EXT and f.name not in ALLOWED_NAMES:
            print(f"✗ not on the allowlist, refusing: {rel}")
            sys.exit(1)
        (top / "cv-builder" / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, top / "cv-builder" / rel)
    shutil.copyfile(ROOT / "docs" / "zip-readme.md", top / "README.md")
    return top


def deterministic_zip(src: Path, zpath: Path) -> None:
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(src.rglob("*")):
            arc = f.relative_to(src.parent).as_posix()
            if f.is_dir():
                zi = zipfile.ZipInfo(arc + "/", FIXED_TIME)
                zi.external_attr = (0o40755 << 16) | 0x10
                z.writestr(zi, b"")
            else:
                zi = zipfile.ZipInfo(arc, FIXED_TIME)
                zi.external_attr = ((0o100755 if f.suffix == ".py" else 0o100644) << 16)
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, f.read_bytes(), compresslevel=9)


def main(argv):
    out = ROOT / (argv[argv.index("--out") + 1] if "--out" in argv else "dist")
    out.mkdir(parents=True, exist_ok=True)
    version = (SKILL / "VERSION").read_text().strip()
    py = sys.executable
    with tempfile.TemporaryDirectory() as td:
        top = stage(Path(td), version)
        rep = out / f"SCAN-REPORT-{version}.md"
        r1 = subprocess.run([py, str(ROOT / "tools" / "scan.py"), str(top), "--report", str(rep)])
        if r1.returncode:
            print("✗ Staged package failed the privacy scan; no zip written.")
            return 1
        zpath = out / f"cv-builder-{version}.zip"
        tmpzip = Path(td) / zpath.name
        deterministic_zip(top, tmpzip)
        rep2 = Path(td) / "zip-scan.md"
        r2 = subprocess.run([py, str(ROOT / "tools" / "scan.py"), str(tmpzip), "--report", str(rep2)],
                            capture_output=True, text=True)
        if r2.returncode:
            print(r2.stdout)
            print("✗ The zip failed the privacy scan; nothing written.")
            return 1
        shutil.copyfile(tmpzip, zpath)
        with rep.open("a", encoding="utf-8") as f:
            f.write("\n---\n\n## Re-scan of the finished zip\n\n" + rep2.read_text(encoding="utf-8").split("\n", 2)[2])
    digest = hashlib.sha256(zpath.read_bytes()).hexdigest()
    (out / f"{zpath.name}.sha256").write_text(f"{digest}  {zpath.name}\n", newline="\n")
    print(f"✓ {zpath} ({zpath.stat().st_size // 1024} KB)\n  sha256 {digest}\n  report {rep}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
