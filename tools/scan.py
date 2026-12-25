#!/usr/bin/env python3
"""Privacy and secrets scan (developer tool; not in the release zip).

Usage:
  scan.py <dir-or-zip> [--data-root ~/cv-data] [--report out.md]   scan a staged package or a zip
  scan.py --repo <repo>           scan every tracked file as it is in the index
  scan.py --git-history <repo>    scan every version of every file in every commit, plus messages, authors and tags
  scan.py --stdin                 scan a `git diff --cached` patch (pre-commit)

Builds a block list IN MEMORY from every real profile in the data root (names, emails, phones, LinkedIn handles,
employers, schools, cities, confidential terms, Drive ids, 40-char passages of summaries and bullets), plus this
computer's identity (user name, home path, host name, git identity). The list is never written to disk; the report
shows masked terms only. On a computer without profiles (a contributor's, or GitHub Actions) only the generic checks
run. The maintainer's chosen public contact details (tools/public-contact.txt) are allowed in a few named files only.
Also flags generic personal patterns: real-looking emails and phone numbers, home-folder
paths, Drive file ids, access tokens and private keys, unreviewed binaries and junk files.
Exit code 1 if anything blocking is found.
"""
from __future__ import annotations

import hashlib
import os
import re
import socket
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import yaml

TEXT_EXT = {".md", ".py", ".typ", ".yaml", ".yml", ".txt", ".lock", ".json", ".keep", "", ".svg", ".html", ".css",
            ".sh", ".ps1", ".mjs", ".toml", ".cfg", ".csv"}
JUNK = re.compile(r"(^|/)(\.DS_Store|__pycache__|.*\.pyc|\.git|\.venv|output|\.preview|cv-data|\.backup|Thumbs\.db)(/|$)")
FICTION_PHONE = re.compile(r"\+44 ?7700 ?900\d{3}")
SAFE_EMAIL = re.compile(r"@example\.(com|org|net)$|^team@latofonts\.com$|^noreply@anthropic\.com$", re.I)  # Lato licence contact; commit attribution
SAFE_HOME_NAMES = {"cv-data", ".claude", "you", "<you>", "<your name>", "your name", "name", "user", "<user>", "username", "runner"}
# Commit identity of the maintainer (GitHub's private no-reply address) and the automated ones.
REPO_SLUG = "ahmedosama181/cv-builder"
HANDLE = REPO_SLUG.split("/")[0]
SAFE_EMAIL_MORE = re.compile(rf"^(77306992\+{HANDLE}|41898282\+github-actions\[bot\]|noreply)@(users\.noreply\.)?github\.com$", re.I)
SECRETS = [("GitHub token", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")),
           ("Anthropic or OpenAI key", re.compile(r"\bsk-[A-Za-z0-9_-]{24,}")),
           ("AWS key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")), ("Google key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
           ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
           ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"))]
# The maintainer's own contact details: public by choice, but only in these files.
CONTACT = [x for x in Path(__file__).with_name("public-contact.txt").read_text(encoding="utf-8").splitlines()
           if x.strip() and not x.startswith("#")]
CONTACT_FILES = {"README.md", "LICENSE", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "public-contact.txt",
                 "config.yml"}
# Images, PDFs and similar that a person looked at: "<sha256>  <path>".
REVIEWED_FILE = Path(__file__).with_name("reviewed-binaries.txt")
REVIEWED = {x.split()[0] for x in REVIEWED_FILE.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")} \
    if REVIEWED_FILE.exists() else set()


def public_parts_removed(line: str, name: str) -> str:
    """The line without the parts that are public on purpose."""
    line = re.sub(rf"(?i)\b(?:77306992\+)?{HANDLE}@users\.noreply\.github\.com|{re.escape(REPO_SLUG)}(?![\w-])", "", line)
    if name == "commit-messages.txt":
        # GitHub signs merges with the profile name, which README and LICENSE show too. Only that whole name, and only beside the private address removed above.
        names = "|".join(re.escape(c) for c in CONTACT if " " in c)
        line = re.sub(rf"^(Author|Committer): (?:{HANDLE}|{names}) <>$|^(Author|Committer): {HANDLE} <", "", line)
    if name in CONTACT_FILES:
        for c in CONTACT:
            line = re.sub(re.escape(c) + r"(?![\w-])", "", line)
    return line


# Fonts shipped in the package: SHA-256 of the upstream files (google/fonts, SIL OFL).
FONT_HASHES_FILE = Path(__file__).with_name("font-hashes.txt")


def mask(t: str) -> str:
    t = str(t)
    return t[:2] + "…" + t[-1:] if len(t) > 4 else t[0] + "…"


def blocklist(data_root: Path) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(hard terms, weak terms) as (category, term)."""
    hard, weak = [], []

    def add(cat, t, strong=True, minlen=4):
        t = str(t or "").strip()
        if len(t) >= minlen:
            (hard if strong else weak).append((cat, t))

    if data_root.exists():
        for person in sorted(p for p in data_root.iterdir() if p.is_dir() and not p.name.startswith(("_", "."))):
            try:
                pr = yaml.safe_load((person / "profile.yaml").read_text(encoding="utf-8")) or {}
                cv = yaml.safe_load((person / "cv.yaml").read_text(encoding="utf-8")) or {}
            except (OSError, yaml.YAMLError):
                continue
            m = cv.get("meta") or {}
            add("name", m.get("name"))
            add("name", pr.get("full_name"))
            for tok in re.split(r"\s+", str(m.get("name") or "")):
                add("name part", tok, minlen=4)
            add("profile slug", person.name, minlen=4)
            add("email", m.get("email"))
            if m.get("email"):
                add("email user", str(m["email"]).split("@")[0], minlen=5)
            add("linkedin", m.get("linkedin"))
            if m.get("linkedin"):
                add("linkedin handle", str(m["linkedin"]).rstrip("/").split("/")[-1], minlen=5)
            add("website", m.get("website"))
            ph = re.sub(r"\D", "", str(m.get("phone") or ""))
            if len(ph) >= 8:
                hard.append(("phone digits", ph[-8:]))
            loc = str(m.get("location") or "")
            if loc:
                add("city", loc.split(",")[0])
                if "," in loc:
                    add("country", loc.split(",")[-1], strong=False)
            for sec in ("experience", "volunteering"):
                for e in cv.get(sec) or []:
                    add("employer", e.get("company"), minlen=3)
            for ed in cv.get("education") or []:
                add("school", ed.get("school"))
            for t in (pr.get("confidential") or []) + (pr.get("never_on_cv") or []):
                add("confidential", t, minlen=3)
            out = pr.get("output") or {}
            add("output file", out.get("file_name"))
            for k, v in (pr.get("drive") or {}).items():
                if isinstance(v, str) and ("drive.google" in v or re.fullmatch(r"[A-Za-z0-9_-]{25,}", v)):
                    add("drive id", v)
            texts = [str((cv.get("summary") or {}).get("text") or "")]
            texts += [b.get("text", "") for sec in ("experience", "volunteering", "projects")
                      for e in cv.get(sec) or [] for b in e.get("bullets") or []]
            for t in texts:
                t = re.sub(r"\s+", " ", t.replace("*", "")).strip()
                for i in range(0, max(len(t) - 40, 0) + 1, 20):
                    if len(t[i:i + 40]) >= 40:
                        hard.append(("CV passage", t[i:i + 40]))
    if os.environ.get("GITHUB_ACTIONS"):               # a throwaway machine: its user name is just "runner"
        return hard, weak
    home = Path.home()
    add("os user", home.name, minlen=3)
    add("home path", str(home))
    add("host name", socket.gethostname().split(".")[0], minlen=4)
    for key in ("user.name", "user.email"):
        try:
            v = subprocess.run(["git", "config", "--global", key], capture_output=True, text=True).stdout.strip()
            add("git identity", v)
        except OSError:
            pass
    # de-duplicate, longest first
    seen, h2 = set(), []
    for c, t in sorted(hard, key=lambda x: -len(x[1])):
        if t.casefold() not in seen:
            seen.add(t.casefold())
            h2.append((c, t))
    return h2, [(c, t) for c, t in weak if t.casefold() not in seen]


def generic_hits(text: str) -> list[tuple[str, str]]:
    hits = []
    for e in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b", text):
        if not SAFE_EMAIL.search(e) and not SAFE_EMAIL_MORE.search(e) and not e.startswith("git@"):
            hits.append(("email address", e))
    for p in re.findall(r"\+\d[\d ()-]{8,}\d", text):
        if not FICTION_PHONE.fullmatch(p.strip()):
            hits.append(("phone number", p))
    for p in re.findall(r"(?:/Users/|/home/|[A-Z]:\\\\?Users\\\\?)([A-Za-z0-9][^/\\\s\"'`<>]*)", text):
        if p.casefold() not in SAFE_HOME_NAMES and not p.startswith("<"):
            hits.append(("home-folder path", p))
    for d in re.findall(r"drive\.google\.com/\S*?/(?:d|folders)/([A-Za-z0-9_-]{20,})", text):
        hits.append(("drive id", d))
    return hits


def binary_text(f: Path) -> str | None:
    """Text and metadata inside a PDF, Word or PNG file (None: can't look inside this type)."""
    ext = f.suffix.lower()
    try:
        if ext == ".pdf":
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(str(f))
            return "\n".join([str(doc.get_metadata_dict())] + [p.get_textpage().get_text_range() for p in doc])
        if ext == ".docx":
            with zipfile.ZipFile(f) as z:
                return "\n".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "replace"))
                                 for n in z.namelist() if n.endswith((".xml", ".rels")))
        if ext in (".png", ".jpg", ".jpeg"):
            from PIL import Image
            with Image.open(f) as im:
                return str({k: v for k, v in im.info.items() if k not in ("icc_profile", "dpi", "gamma", "srgb")}) + str(dict(im.getexif()))
    except Exception as e:                                 # unreadable: treat as unreviewed
        return f"unreadable {type(e).__name__}"
    return None


def split_patch(patch: str, dest: Path, keep_context: bool = False) -> None:
    """Write each file's added lines (and, for history, commit headers) to dest/<path> so per-path rules apply."""
    cur = "commit-messages.txt"
    chunks: dict[str, list[str]] = {}
    for line in patch.splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:]
            continue
        if line.startswith("commit ") and keep_context:
            cur = "commit-messages.txt"
        if line.startswith("+") and not line.startswith("+++"):
            chunks.setdefault(cur, []).append(line[1:])
        elif cur == "commit-messages.txt" and not line.startswith(("-", "diff ", "index ", "@@", "---")):
            chunks.setdefault(cur, []).append(line)
    for rel, lines in chunks.items():
        f = dest / (rel.replace("..", "_") + (".txt" if Path(rel).suffix not in TEXT_EXT else ""))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join(lines), encoding="utf-8")


def term_re(t: str):
    return re.compile(r"(?<![A-Za-z0-9])" + re.escape(t) + r"(?![A-Za-z0-9])", re.I)


RELAXED = ("tests/",)   # dev-only fixtures with invented contact details: generic patterns only warn there


def scan_tree(root: Path, hard, weak, font_hashes: set[str]):
    fails, warns, files = [], [], 0
    pats = [(c, t, term_re(t)) for c, t in hard if c not in ("CV passage", "phone digits")]
    passages = [(c, t, re.compile(re.escape(t), re.I)) for c, t in hard if c == "CV passage"]   # may start mid-word
    phones = [(c, t) for c, t in hard if c == "phone digits"]
    wpats = [(c, t, term_re(t)) for c, t in weak]
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root).as_posix()
        if JUNK.search(rel):
            fails.append((rel, 0, "junk file or folder", rel))
            continue
        if not f.is_file():
            continue
        files += 1
        # someone has looked inside a reviewed file, so only known private terms and secrets block there
        reviewed = f.suffix.lower() not in TEXT_EXT and hashlib.sha256(f.read_bytes()).hexdigest() in REVIEWED

        def check_text(text, label=""):
            for ln, line in enumerate(text.splitlines(), 1):
                for c, rx in SECRETS:
                    if rx.search(line):
                        fails.append((rel, ln, label + c, "hidden"))
                line = public_parts_removed(line, f.name)
                for c, t, rx in pats:
                    if rx.search(line):
                        fails.append((rel, ln, label + c, mask(t)))
                for c, t, rx in wpats:
                    if rx.search(line):
                        warns.append((rel, ln, label + c, mask(t)))
                digits = re.sub(r"[\s().\-\u2010-\u2015/]", "", line)      # phone numbers however they are spaced
                for c, t in phones:
                    if t in digits:
                        fails.append((rel, ln, label + c, mask(t)))
                for c, v in generic_hits(line):
                    (warns if rel.startswith(RELAXED) or reviewed else fails).append((rel, ln, label + c, mask(v)))
            flat = re.sub(r"\s+", " ", text.replace("*", ""))
            for c, t, rx in passages:                      # passages can wrap across lines
                if rx.search(flat):
                    fails.append((rel, 0, label + c, mask(t)))
                    break

        if f.suffix.lower() in TEXT_EXT or f.name in ("VERSION", ".gitignore", ".gitattributes"):
            check_text(f.read_text(encoding="utf-8", errors="replace"))
        elif f.suffix.lower() in (".ttf", ".otf"):
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            if h not in font_hashes:
                fails.append((rel, 0, "unknown font file (hash not on the allowlist)", h[:12]))
        else:
            inside = binary_text(f)
            if inside:
                check_text(inside, "inside the file: ")
            if not reviewed:
                fails.append((rel, 0, "unexpected binary file (not in tools/reviewed-binaries.txt)", rel))
    return fails, warns, files


def report(target: str, hard, weak, fails, warns, files) -> str:
    cats = {}
    for c, _ in hard:
        cats[c] = cats.get(c, 0) + 1
    lines = [f"# Privacy scan: {target}", "",
             f"- Files scanned: {files}",
             f"- Blocked terms built in memory from real profiles and this computer: {len(hard)} "
             f"({', '.join(f'{k} {v}' for k, v in sorted(cats.items()))})",
             f"- Weak terms (warning only): {len(weak)}",
             "- Generic checks: real-looking emails, phone numbers, home-folder paths, Drive ids, tokens and keys, junk files, "
             "unreviewed binaries", "",
             f"## Result: {'PASS (0 blocking findings)' if not fails else f'FAIL ({len(fails)} blocking findings)'}", ""]
    for rel, ln, c, t in fails:
        lines.append(f"- ✗ {rel}:{ln} {c} [{t}]")
    for rel, ln, c, t in warns:
        lines.append(f"- ⚠ {rel}:{ln} {c} [{t}]")
    return "\n".join(lines) + "\n"


def main(argv):
    data_root = Path(os.environ.get("CV_DATA_ROOT_REAL") or (Path.home() / "cv-data"))
    if "--data-root" in argv:
        data_root = Path(argv[argv.index("--data-root") + 1]).expanduser()
    out = Path(argv[argv.index("--report") + 1]) if "--report" in argv else None
    hard, weak = blocklist(data_root)
    font_hashes = {line.split()[0] for line in FONT_HASHES_FILE.read_text().splitlines() if line.strip()} \
        if FONT_HASHES_FILE.exists() else set()
    if argv[0] in ("--git-history", "--repo"):
        repo = Path(argv[1]).resolve()

        def git(*a, text=True):
            return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=text, check=True,
                                  **({"encoding": "utf-8"} if text else {})).stdout
        with tempfile.TemporaryDirectory() as td:
            blobs = {}                                     # (sha, path) of every version of every file
            if argv[0] == "--repo":
                for row in git("ls-files", "-s", "-z").split("\0"):
                    if row:
                        meta, path = row.split("\t", 1)
                        blobs[(meta.split()[1], path)] = None
                target = f"tracked files of {repo.name}"
            else:
                commits = git("rev-list", "--all").split()
                for c in commits:
                    for row in git("ls-tree", "-r", "-z", c).split("\0"):
                        if row:
                            meta, path = row.split("\t", 1)
                            blobs[(meta.split()[2], path)] = None
                msgs = git("log", "--all", "--format=commit %H%nAuthor: %an <%ae>%nCommitter: %cn <%ce>%n%B")
                msgs += git("for-each-ref", "--format=%(refname) %(taggername) %(taggeremail) %(contents)")
                (Path(td) / "commit-messages.txt").write_text(msgs, encoding="utf-8")
                target = f"git history of {repo.name} ({len(commits)} commits, {len(blobs)} file versions)"
            seen = {}
            for sha, path in blobs:                        # each version in its own folder when a path has several
                n = seen[path] = seen.get(path, 0) + 1
                base = Path(td) if n == 1 else Path(td) / path.split("/")[0] / f"older-{n}" if "/" in path else Path(td) / f"older-{n}"
                f = base / (path if n == 1 or "/" not in path else path.split("/", 1)[1])
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(git("cat-file", "blob", sha, text=False))
            fails, warns, files = scan_tree(Path(td), hard, weak, font_hashes)
    elif argv[0] == "--stdin":                      # a `git diff --cached` patch, split per file
        with tempfile.TemporaryDirectory() as td:
            split_patch(sys.stdin.read(), Path(td))
            fails, warns, files = scan_tree(Path(td), hard, weak, font_hashes)
        target = "staged changes"
    else:
        p = Path(argv[0])
        if p.suffix == ".zip":
            with tempfile.TemporaryDirectory() as td, zipfile.ZipFile(p) as z:
                z.extractall(td)
                fails, warns, files = scan_tree(Path(td), hard, weak, font_hashes)
        else:
            fails, warns, files = scan_tree(p, hard, weak, font_hashes)
        target = p.name
    rep = report(target, hard, weak, fails, warns, files)
    if out:
        out.write_text(rep, encoding="utf-8")
    print(rep)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

