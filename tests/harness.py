"""Shared test helpers: throwaway home folders, install from the release zip, run cvb."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
DIST = KIT / "dist"
WORK = Path(os.environ.get("CVB_TEST_WORK") or (Path(tempfile.gettempdir()) / "cvb-tests"))
SHARED_CACHE = WORK / "_shared-cache"
FRIEND_PY = os.environ.get("CVB_TEST_PYTHON") or getattr(sys, "_base_executable", "") or sys.executable
FIX = KIT / "tests" / "fixtures"


def version() -> str:
    return (KIT / "VERSION").read_text().strip()


def zip_path() -> Path:
    return DIST / f"cv-builder-{version()}.zip"


class Sandbox:
    """A fake user: own home folder, skill installed from the zip, own data folder."""

    def __init__(self, name: str, fresh_cache: bool = False, install: bool = True):
        self.root = WORK / name
        shutil.rmtree(self.root, ignore_errors=True)
        self.home = self.root / "home"
        self.home.mkdir(parents=True)
        self.cache = (self.root / "cache") if fresh_cache else SHARED_CACHE
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("CV_", "CVB_"))}
        self.env.update(HOME=str(self.home), USERPROFILE=str(self.home), CVB_CACHE=str(self.cache),
                        CVB_UPDATE_CHECK="off")   # no bytecode override: the skill must not write caches itself
        self.skill = self.home / ".claude" / "skills" / "cv-builder"
        if install:
            self.install()

    @property
    def data(self) -> Path:
        return self.home / "cv-data"

    def install(self, zp: Path | None = None):
        zp = zp or zip_path()
        dest = self.home / ".claude" / "skills"
        dest.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(zp) as z:
            z.extractall(td)
            top = next(Path(td).iterdir())
            shutil.rmtree(dest / "cv-builder", ignore_errors=True)
            shutil.copytree(top / "cv-builder", dest / "cv-builder")
            shutil.copyfile(top / "README.md", self.root / "README.md")

    def cvb(self, *args, check=False, input=None, env_extra=None) -> subprocess.CompletedProcess:
        env = dict(self.env, **(env_extra or {}))
        r = subprocess.run([FRIEND_PY, str(self.skill / "scripts" / "cvb.py"), *map(str, args)],
                           env=env, capture_output=True, text=True, encoding="utf-8", input=input, cwd=str(self.home))
        if check and r.returncode != 0:
            raise AssertionError(f"cvb {' '.join(map(str, args))} → {r.returncode}\n{r.stdout}\n{r.stderr}")
        return r

    def ensure_tools(self):
        r = self.cvb("doctor")
        if "STATUS: READY" not in r.stdout:
            self.cvb("setup", "--yes", check=True)

    def person(self, slug: str) -> Path:
        return self.data / slug


def out(r: subprocess.CompletedProcess) -> str:
    return (r.stdout or "") + (r.stderr or "")


def tree_hash(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    for f in sorted(p.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts:
            h.update(f.relative_to(p).as_posix().encode())
            h.update(f.read_bytes())
    return h.hexdigest()


def save_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")

