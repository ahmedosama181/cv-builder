"""Environment check and install. Standard library only, so it runs on a bare Python.

Install policy: nothing is installed unless `setup --yes` is passed, and the skill only
passes --yes after the user agreed in chat. Packages go into a private environment in the
user's cache folder (never system-wide), pinned to exact versions, wheels only.
"""
from __future__ import annotations

import datetime as dt
import platform
import re
import shutil
import socket
import subprocess
import sys
import sysconfig
from pathlib import Path

from . import paths, update

MIN_PY = (3, 11)
READY_MARKER = ".cvb-ready"
IMPORT_TEST = ("import typst, pdfplumber, pypdfium2, yaml, spellchecker, docx, fontTools; "
               "print(typst.__version__ if hasattr(typst, '__version__') else 'ok')")


def in_private_env() -> bool:
    try:
        return Path(sys.prefix).resolve() == paths.venv_dir().resolve()
    except OSError:
        return False


def venv_ready() -> bool:
    v = paths.venv_dir()
    return paths.venv_python(v).exists() and (v / READY_MARKER).exists()


def internet() -> bool:
    try:
        socket.create_connection(("pypi.org", 443), timeout=4).close()
        return True
    except OSError:
        return False


def os_label() -> str:
    if sys.platform == "darwin":
        return f"macOS {platform.mac_ver()[0]} ({platform.machine()})"
    if sys.platform == "win32":
        return f"Windows {platform.release()} ({platform.machine()})"
    return f"{platform.system()} {platform.release()} ({platform.machine()})"


def python_arch_problem() -> str | None:
    """Typst has no Windows-on-ARM wheel; an x64 Python works there (Windows emulates it)."""
    # platform.machine() reports the OS (ARM64 even for an emulated x64 Python); sysconfig names the interpreter's build.
    if sys.platform == "win32" and sysconfig.get_platform() == "win-arm64":
        return ("This Python is the ARM64 build. cv-builder needs the x64 (64-bit Intel) build of "
                "Python on Windows-on-ARM. Install 'Python 3.14 (64-bit)' from python.org "
                "(Windows installer 64-bit) and run doctor with that Python.")
    return None


def doctor(_args: list[str]) -> int:
    ok = True
    blocked = False
    update_message = update.start_auto_check()      # runs beside the checks below; silent unless there is news
    print(f"cv-builder {paths.skill_version()}: environment check")
    v = sys.version_info
    if v < MIN_PY:
        print(f"✗ Python {v.major}.{v.minor} is too old; 3.11 or newer is needed ({sys.executable})")
        blocked = True
    else:
        print(f"✓ Python {v.major}.{v.minor}.{v.micro} ({sys.executable})")
    print(f"✓ Operating system: {os_label()}")
    arch = python_arch_problem()
    if arch:
        print(f"✗ {arch}")
        blocked = True

    venv = paths.venv_dir()
    stale = [p for p in paths.cache_dir().glob("venv-*") if p.is_dir() and p != venv] \
        if paths.cache_dir().exists() else []
    if venv_ready():
        r = subprocess.run([str(paths.venv_python()), "-I", "-c", IMPORT_TEST],
                           capture_output=True, text=True)
        if r.returncode == 0:
            print(f"✓ Tools installed (private environment: {venv})")
        else:
            print(f"✗ Tools are installed but broken: {r.stderr.strip().splitlines()[-1:]}")
            ok = False
    elif venv.exists():
        print(f"✗ An earlier install did not finish ({venv}); setup will redo it")
        ok = False
    else:
        print(f"✗ Tools not installed yet (they go in {venv})")
        ok = False
    if stale:
        print(f"• {len(stale)} older tool version(s) in {paths.cache_dir()}; setup removes them")

    fonts = sorted({p.parent.name for p in (paths.ASSETS / "fonts").glob("*/*.ttf")})
    missing = [f for f in ("lato", "carlito") if f not in fonts]
    if missing:
        print(f"✗ Fonts missing from the skill: {missing} (reinstall the skill)")
        blocked = True
    else:
        print("✓ Fonts: Lato, Carlito, plus Libertinus Serif (built into Typst)")

    root = paths.data_root()
    try:
        root.mkdir(parents=True, exist_ok=True)
        probe = root / ".write-test"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        repo = paths.inside_git_repo(root)
        if repo:
            print(f"✗ Data folder {root} is inside a Git repository ({repo}); personal data could get committed")
            blocked = True
        else:
            print(f"✓ Data folder: {root} (writable, private)")
    except OSError as e:
        print(f"✗ Cannot write the data folder {root}: {e}")
        blocked = True

    net = ok or internet()                          # only setup needs it, so a ready install contacts nobody here
    if not ok:
        print(f"• Internet: {'reachable' if net else 'NOT reachable'} (needed only for setup and role research)")

    news = update_message()
    if news:
        print(news)

    if blocked:
        print("STATUS: BLOCKED (fix the ✗ items above; nothing was installed)")
        return 4
    if not ok:
        if not net:
            print("STATUS: NEEDS_SETUP_OFFLINE (connect to the internet, then run setup; nothing was installed)")
            return 5
        print("STATUS: NEEDS_SETUP (ask the user first, then run: cvb.py setup --yes; "
              "downloads about 60 MB once into a private folder)")
        return 3
    print("STATUS: READY")
    return 0


def setup(args: list[str]) -> int:
    if "--yes" not in args:
        print("Setup installs these pinned packages into a private folder "
              f"({paths.venv_dir()}):")
        for line in paths.lock_file().read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                print(f"  - {line}")
        print("Nothing is installed system-wide. Ask the user, then run: cvb.py setup --yes")
        return 2
    if sys.version_info < MIN_PY:
        print("✗ Python 3.11+ is needed. Nothing was installed.")
        return 4
    arch = python_arch_problem()
    if arch:
        print(f"✗ {arch}\nNothing was installed.")
        return 4
    if not internet():
        print("✗ No internet connection: the packages can't be downloaded. Nothing was installed.\n"
              "  Connect and run setup again.")
        return 5

    venv = paths.venv_dir()
    if venv.exists():                       # unfinished or broken earlier install: start clean
        shutil.rmtree(venv, ignore_errors=True)
    venv.parent.mkdir(parents=True, exist_ok=True)
    print(f"• Creating private environment {venv}")
    r = subprocess.run([sys.executable, "-m", "venv", str(venv)])
    if r.returncode != 0:
        print("✗ Could not create the environment (on Linux: install the python3-venv package).")
        shutil.rmtree(venv, ignore_errors=True)
        return 6
    py = str(paths.venv_python(venv))
    pip = [py, "-I", "-m", "pip", "--disable-pip-version-check", "--no-input"]
    subprocess.run([*pip, "install", "-q", "--upgrade", "pip"], timeout=600)
    print("• Installing pinned packages (wheels only, about 60 MB)")
    r = subprocess.run([*pip, "install", "-q", "--only-binary=:all:", "--timeout", "60",
                        "-r", str(paths.lock_file())], timeout=1800)
    if r.returncode != 0:
        shutil.rmtree(venv, ignore_errors=True)
        print("✗ Package install failed (see the pip message above). Nothing half-installed was kept.")
        return 7
    t = subprocess.run([py, "-I", "-c", IMPORT_TEST], capture_output=True, text=True)
    if t.returncode != 0:
        shutil.rmtree(venv, ignore_errors=True)
        print(f"✗ Installed packages failed to load: {t.stderr.strip()[-400:]}")
        return 7
    (venv / READY_MARKER).write_text(dt.datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
    for old in paths.cache_dir().glob("venv-*"):
        if old.is_dir() and old != venv:
            shutil.rmtree(old, ignore_errors=True)
            print(f"• Removed older tool version {old.name}")
    print(f"✓ Tools installed in {venv}")
    return 0


def research_status(args: list[str]) -> int:
    if len(args) != 2:
        print('usage: cvb.py research-status "<target role>" "<region>"')
        return 2
    role, region = args
    path = paths.data_root() / "_research" / f"{paths.slug(role)}__{paths.slug(region)}.md"
    print(path)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        print("MISSING: research and write this file (references/research.md)")
        similar = [f.name for f in path.parent.glob("*.md")
                   if f.name.startswith(paths.slug(role) + "__") or f.name.endswith("__" + paths.slug(region) + ".md")
                   or re.search(r"^also_covers:.*" + re.escape(role), f.read_text(encoding="utf-8", errors="ignore"),
                                re.M | re.I)]
        if similar:
            print("  Cached research that may fit (same role or same region; reuse it if it really matches):")
            for f in sorted(similar):
                print(f"    - {f}")
        return 2
    m = re.search(r"^researched:\s*(\d{4}-\d{2}-\d{2})", path.read_text(encoding="utf-8"), re.M)
    if not m:
        print("STALE: no `researched:` date in front matter")
        return 3
    age = (dt.date.today() - dt.date.fromisoformat(m.group(1))).days
    if age > 90:
        print(f"STALE: researched {m.group(1)} ({age} days ago, limit 90); refresh it")
        return 3
    print(f"fresh: researched {m.group(1)} ({age} days ago)")
    return 0


def run_stdlib_command(cmd: str, args: list[str]) -> int:
    if cmd == "doctor":
        return doctor(args)
    if cmd == "setup":
        return setup(args)
    if cmd == "research-status":
        return research_status(args)
    if cmd == "check-update":
        return update.check_update(args)
    if cmd == "self-update":
        return update.self_update(args)
    if cmd == "version":
        print(paths.skill_version())
        return 0
    if cmd == "paths":
        print(f"skill:  {paths.SKILL}\ndata:   {paths.data_root()}\ncache:  {paths.cache_dir()}\n"
              f"env:    {paths.venv_dir()}  (ready: {venv_ready()})")
        return 0
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(run_stdlib_command(sys.argv[1], sys.argv[2:]))

