"""Where things live, on every OS. Standard library only.

Nothing here is hard-coded to a user name: everything starts from the home folder
(or an environment variable override, used by tests).
"""
from __future__ import annotations

import hashlib
import os
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2]          # .../cv-builder
ASSETS = SKILL / "assets"
SCHEMA = 2                                            # profile format version


def home() -> Path:
    return Path.home()


def data_root() -> Path:
    """Personal data: ~/cv-data (CV_DATA_ROOT overrides; tests use it)."""
    return Path(os.environ.get("CV_DATA_ROOT") or (home() / "cv-data")).expanduser()


def cache_dir() -> Path:
    """Private Python environment and caches. Never inside the skill or the data folder."""
    if os.environ.get("CVB_CACHE"):
        return Path(os.environ["CVB_CACHE"]).expanduser()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (home() / "AppData" / "Local"))
        return base / "cv-builder"
    if sys.platform == "darwin":
        return home() / "Library" / "Caches" / "cv-builder"
    return Path(os.environ.get("XDG_CACHE_HOME") or (home() / ".cache")) / "cv-builder"


def hashes_file() -> Path:
    """The same pins with the SHA-256 of every build: what pip installs from."""
    return ASSETS / "requirements-hashes.lock"


def lock_file() -> Path:
    return ASSETS / "requirements.lock"


def lock_hash() -> str:
    return hashlib.sha256(lock_file().read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:10]


def venv_dir() -> Path:
    return cache_dir() / f"venv-{lock_hash()}"


def venv_python(v: Path | None = None) -> Path:
    v = v or venv_dir()
    return v / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")


_LETTERS = str.maketrans({"ß": "ss", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L",
                          "ı": "i", "þ": "th", "Þ": "Th"})


def plain(s: str) -> str:
    """José → Jose, Müller → Muller, Šimić → Simic: file and folder names are ASCII, and must stay readable."""
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).translate(_LETTERS)) if not unicodedata.combining(c))


def slug(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", plain(s).casefold())).strip("-")


def file_slug(s: str) -> str:
    """For file names: keeps case, ASCII letters/digits only."""
    return re.sub(r"-+", "-", re.sub(r"[^A-Za-z0-9]+", "-", plain(s))).strip("-")


def person_dir(person: str) -> Path:
    return data_root() / person


def inside_git_repo(p: Path) -> Path | None:
    """Personal data must never sit in a Git work tree (it could get committed)."""
    p = p.resolve()
    for d in [p, *p.parents]:
        if (d / ".git").exists():
            return d
    return None


def skill_version() -> str:
    return (SKILL / "VERSION").read_text(encoding="utf-8").strip()
