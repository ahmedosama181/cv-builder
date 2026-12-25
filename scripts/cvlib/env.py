"""Environment check and install. Standard library only, so it runs on a bare Python.

Install policy: nothing is installed unless `setup --yes` is passed, and the skill only
passes --yes after the user agreed in chat. Packages go into a private environment in the
user's cache folder (never system-wide), pinned to exact versions, wheels only.
"""
from __future__ import annotations

import datetime as dt
import os
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from . import paths, update

MIN_PY = (3, 11)
WHY_PY = ("3.11 or newer is needed: pillow 13.0.0, fonttools 4.69.1 and pycparser 3.12, which read and check the PDF, "
          "don't run on older versions")
OFFLINE = re.compile(r"Temporary failure in name resolution|nodename nor servname|getaddrinfo failed|Name or service not known|Network is unreachable|Connection refused|NewConnectionError")
READY_MARKER = ".cvb-ready"
IMPORT_TEST = ("import typst, pdfplumber, pypdfium2, yaml, spellchecker, docx, fontTools; "
               "print(typst.__version__ if hasattr(typst, '__version__') else 'ok')")


def python_fix() -> str:
    """The one line that gets a newer Python on this computer."""
    if sys.platform == "darwin":
        return "Fix: " + ("brew install python@3.14" if shutil.which("brew") else "install Python 3.14 from https://www.python.org/downloads/")
    if sys.platform == "win32":
        return "Fix: winget install --id Python.Python.3.14 -e"
    return "Fix: " + next((c for tool, c in (("apt", "sudo apt install python3.14 python3.14-venv"), ("dnf", "sudo dnf install python3.14"))
                           if shutil.which(tool)), "install Python 3.14 with your package manager") + " (or any version from 3.11)"


def install_problem(log: str) -> str:
    """Which package stopped the install, why, and one line to fix it, from pip's own message."""
    name = re.search(r"(?:No matching distribution found for|requirement|Failed building wheel for) ([A-Za-z0-9_.-]+(?:==[\w.]+)?)", log)
    what = name.group(1) if name else "a package"
    v = f"{sys.version_info.major}.{sys.version_info.minor}"
    if re.search(r"No space left|Errno 28|not enough space", log, re.I):
        return f"✗ {what}: the disk is full.\n  Fix: free about 300 MB and run setup again"
    if re.search(r"CERTIFICATE_VERIFY_FAILED|SSLError|SSL:", log):
        return (f"✗ {what}: the secure connection to pypi.org was refused, usually by a company network.\n"
                "  Fix: use another network, or set PIP_CERT to your company's certificate file, and run setup again")
    if re.search(r"ProxyError|Tunnel connection failed|\b407\b", log):
        return f"✗ {what}: the proxy refused the download.\n  Fix: set HTTPS_PROXY to your company's proxy and run setup again"
    if re.search(r"DO NOT MATCH THE HASHES|THESE PACKAGES DO NOT MATCH", log):
        return (f"✗ {what}: the downloaded file is not the one this skill was tested with, so it was refused.\n"
                "  Fix: try another network (some change downloads), and open an issue if it happens again")
    if OFFLINE.search(log):
        return "✗ No internet connection: the packages can't be downloaded.\n  Fix: connect and run setup again"
    if re.search(r"Read timed out|ConnectTimeout|ConnectionError|NewConnectionError|Temporary failure|Max retries", log):
        return f"✗ {what}: the download didn't finish.\n  Fix: check the connection and run setup again"
    if "No matching distribution" in log or "Requires-Python" in log:
        return (f"✗ {what} has no ready-made build for Python {v} on {os_label()}.\n"
                f"  {python_fix()}, then run setup again with that Python")
    last = next((ln.strip() for ln in reversed(log.splitlines()) if "ERROR" in ln), "see the message above")
    return f"✗ {what}: {last}\n  Fix: run setup again; if it stops at the same place, open an issue with this line"


def in_private_env() -> bool:
    try:
        return Path(sys.prefix).resolve() == paths.venv_dir().resolve()
    except OSError:
        return False


def venv_ready() -> bool:
    v = paths.venv_dir()
    return paths.venv_python(v).exists() and (v / READY_MARKER).exists()


def private_folder(root: Path) -> None:
    """The CV folder is for its owner only: other accounts on this computer can't read it. (Windows does this for every user folder.)"""
    root.mkdir(parents=True, exist_ok=True)
    if sys.platform != "win32" and root.stat().st_uid == os.getuid() and root.stat().st_mode & 0o077:
        root.chmod(0o700)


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
        print(f"✗ Python {v.major}.{v.minor} is too old ({sys.executable}). {WHY_PY}.\n  {python_fix()}")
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
            print(f"✗ Tools are installed but broken: {(r.stderr.strip().splitlines() or ['no message'])[-1]}\n  Fix: run setup again; it replaces them")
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
        private_folder(root)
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

    news = update_message()
    if news:
        print(news)

    if blocked:
        print("STATUS: BLOCKED (fix the ✗ items above; nothing was installed)")
        return 4
    if not ok:
        print("STATUS: NEEDS_SETUP (ask the user first, then run: cvb.py setup --yes; "
              "downloads about 60 MB once into a private folder and can take several minutes)")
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
        print(f"✗ This is Python {sys.version_info.major}.{sys.version_info.minor}. {WHY_PY}. Nothing was installed.\n  {python_fix()}")
        return 4
    arch = python_arch_problem()
    if arch:
        print(f"✗ {arch}\nNothing was installed.")
        return 4
    lock = paths.cache_dir() / "setup.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    if (other := running_setup(lock)) is not None:
        print(f"• Setup is already running (started {other} minute(s) ago). Wait for it, then run doctor. Starting it twice would break both.")
        return 8
    lock.write_text(str(os.getpid()), encoding="utf-8")
    try:
        return install()
    finally:
        lock.unlink(missing_ok=True)


def running_setup(lock: Path) -> int | None:
    """Minutes since another setup started, or None when none is running."""
    try:
        pid, age = int(lock.read_text(encoding="utf-8")), (dt.datetime.now().timestamp() - lock.stat().st_mtime) / 60
    except (OSError, ValueError):
        return None
    if age > 40:                                       # longer than pip may take: it was killed
        return None
    return int(age) if alive(pid) else None


def alive(pid: int) -> bool:
    if sys.platform == "win32":                        # os.kill would end the process there, not ask about it
        import ctypes
        k = ctypes.windll.kernel32
        k.OpenProcess.restype = ctypes.c_void_p
        h = k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code))
        k.CloseHandle(ctypes.c_void_p(h))
        return bool(ok) and code.value == 259          # STILL_ACTIVE
    try:
        os.kill(pid, 0)                                # sends nothing: it only asks whether that process is alive
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def install() -> int:
    venv = paths.venv_dir()
    if venv.exists():                       # unfinished or broken earlier install: start clean
        shutil.rmtree(venv, ignore_errors=True)
    venv.parent.mkdir(parents=True, exist_ok=True)
    print(f"• Creating private environment {venv}")
    r = subprocess.run([sys.executable, "-I", "-m", "venv", str(venv)])          # -I: never a file called venv.py from the current folder
    if r.returncode != 0:
        print("✗ Could not create the environment (on Linux: install the python3-venv package).")
        shutil.rmtree(venv, ignore_errors=True)
        return 6
    py = str(paths.venv_python(venv))
    pip = [py, "-I", "-m", "pip", "--disable-pip-version-check", "--no-input"]
    print("• Installing pinned packages (wheels only, about 60 MB)")
    r = subprocess.run([*pip, "install", "-q", "--only-binary=:all:", "--timeout", "60", "--retries", "2",
                        "--require-hashes", "-r", str(paths.hashes_file())], timeout=1800, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        shutil.rmtree(venv, ignore_errors=True)
        log = (r.stdout or "") + (r.stderr or "")
        print(log.strip()[-1500:])
        print(install_problem(log) + ". Nothing was installed.")
        return 5 if OFFLINE.search(log) else 7
    t = subprocess.run([py, "-I", "-c", IMPORT_TEST], capture_output=True, text=True)
    if t.returncode != 0:
        shutil.rmtree(venv, ignore_errors=True)
        last = (t.stderr.strip().splitlines() or ["no message"])[-1]
        print(f"✗ A package installed but doesn't load: {last}\n  Fix: run setup again with a standard Python from python.org")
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
    if not paths.slug(role) or not paths.slug(region):
        print("✗ Give both the target role and the region, for example: research-status \"Data Analyst\" \"UK\"")
        return 2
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

