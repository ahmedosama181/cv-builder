"""Build one person's CV: stage, compile, check, save a new version (never overwrite)."""
from __future__ import annotations

import datetime as dt
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import typst
import yaml

from . import checks, content, data, evidence, leak, paths, pdftext, style


def _compile(stage: Path, out_pdf: Path) -> str | None:
    try:
        typst.compile(str(stage / "cv.typ"), output=str(out_pdf), root=str(stage),
                      font_paths=[str(p) for p in (paths.ASSETS / "fonts").iterdir() if p.is_dir()],
                      ignore_system_fonts=True, pdf_standards=["a-2a"],
                      timestamp=int(os.environ.get("SOURCE_DATE_EPOCH", "0")) or None)
        return None
    except typst.TypstError as e:
        msg = str(e)
        m = re.search(r"the text `\"(.+?)\"` could not be displayed with font `\"(.+?)\"`", msg)
        if m:
            return (f"the character(s) {m.group(1)!r} are not in the font {m.group(2)}. Replace them "
                    "(e.g. write names in Latin letters, drop emoji) or choose another font.")
        return msg


def clean_photo(src: Path, dest: Path) -> Path:
    """A copy of the picture alone: a phone writes where and when it was taken, and on which phone, into the file. Employers would receive all of it."""
    from PIL import Image, ImageOps
    try:
        with Image.open(src) as im:
            pic = ImageOps.exif_transpose(im)
            pic.thumbnail((900, 900))
            alpha = pic.mode in ("RGBA", "LA", "P")
            pic = pic.convert("RGBA" if alpha else "RGB")
            bare = Image.new(pic.mode, pic.size)
            bare.paste(pic)                                        # the pixels only: no EXIF, GPS, comments or thumbnails
            out = dest.with_suffix(".png" if alpha else ".jpg")
            bare.save(out, **({} if alpha else {"quality": 92}))
            return out
    except (OSError, ValueError) as e:
        raise data.DataError(f"the photo {src.name} can't be read ({e}). Save it as JPG or PNG and set it again") from None


def make_pdf(P: data.Person, stage: Path) -> tuple[Path, str | None]:
    """Compile the person's CV in `stage`. (the PDF, an error message or None)."""
    shutil.copy2(paths.ASSETS / "template" / "cv.typ", stage / "cv.typ")
    (stage / "cv.yaml").write_text(yaml.safe_dump(data.escaped_cv(P.cv), allow_unicode=True, sort_keys=False), encoding="utf-8")
    st = dict(P.style)
    if photo := P.style.get("photo"):
        st["photo_ext"] = clean_photo(P.dir / photo, stage / "photo").suffix
    (stage / "style.yaml").write_text(yaml.safe_dump(st, allow_unicode=True, sort_keys=False), encoding="utf-8")
    pdf = stage / "cv.pdf"
    err = _compile(stage, pdf)
    if err or P.style.get("keep_jobs_whole"):
        return pdf, err
    _no_job_opens_a_page(stage, pdf)
    return pdf, None


def _no_job_opens_a_page(stage: Path, pdf: Path) -> None:
    """A parser that finds a new job by the gap above it sees no gap at the top of a page, and adds that job to the one
    before (OpenResume does). So the job before sends its last bullet over, and the new job follows it with its usual gap.
    Kept only if the CV stays as many pages long."""
    file = stage / "cv.yaml"
    cv = yaml.safe_load(file.read_text(encoding="utf-8"))
    flat = lambda s: re.sub(r"\s+", "", pdftext.norm(str(s)))                                                # noqa: E731
    pages, tried = pdftext.page_texts(pdf), set()
    while True:
        tops = [flat(t) for t in pages[1:]]
        hit = next(((sec, i) for sec in ("experience", "volunteering") for i, e in enumerate(cv.get(sec) or []) if i and (sec, i) not in tried
                    and any(t.startswith(flat(e["title"]) + flat(e["start"])) for t in tops)), None)
        if not hit:
            return
        tried.add(hit)
        before = cv[hit[0]][hit[1] - 1]
        if len(before.get("bullets") or []) < 2 or before.get("carry"):                          # its only bullet stays under its title
            continue
        kept_yaml, kept_pdf = file.read_text(encoding="utf-8"), pdf.read_bytes()
        before["carry"] = True
        file.write_text(yaml.safe_dump(cv, allow_unicode=True, sort_keys=False), encoding="utf-8")
        err = _compile(stage, pdf)
        new = [] if err else pdftext.page_texts(pdf)
        if len(new) != len(pages):
            before.pop("carry")
            file.write_text(kept_yaml, encoding="utf-8")
            pdf.write_bytes(kept_pdf)
        else:
            pages = new


def build(person: str, variant: str | None = None, dry_run: bool = False) -> int:
    try:
        P = data.load(person, variant)
    except data.DataError as e:
        print(f"✗ {e}")
        return 1
    repo = paths.inside_git_repo(P.dir)
    if repo:
        print(f"✗ {P.dir} is inside a Git repository ({repo}). Personal CV data must never be committed: move it out.")
        return 1
    errs = style.validate(P.style)
    if errs:
        print("✗ Style problems (cvb.py style " + person + "):\n  - " + "\n  - ".join(errs))
        return 1
    need = evidence.needed(P)
    if need and not dry_run:
        print("✗ NEEDS_INFO: not enough for an honest CV yet. Nothing was built. Ask the person:")
        evidence.print_needed(need)
        print("  Log the answers in sources/answers.md, add them to cv.yaml, then build again. Never fill these in yourself.")
        return 1
    if unplaced := data.role_problems(P.cv):
        print("✗ Nothing was built. Each job title is printed as its own job, so every bullet needs the right one:\n  - " + "\n  - ".join(unplaced))
        return 1
    photo = P.style.get("photo")
    if photo and not (P.dir / photo).is_file():
        print(f"✗ Photo file not found: {P.dir / photo}")
        return 1

    out_dir = P.dir / "output"
    out_dir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cvb-") as tmp:
        pdf, err = make_pdf(P, Path(tmp))
        if err:
            print(f"✗ Compile failed: {err}")
            return 1
        prev_dir = out_dir / (".preview" if not P.variant else f".preview-{P.variant}")
        shutil.rmtree(prev_dir, ignore_errors=True)
        previews = pdftext.render_pages(pdf, prev_dir, "page")
        print(f"✓ Compiled ({len(previews)} page(s)); previews in {prev_dir}")

        R = checks.run(pdf, P)
        lfails, lwarns, others = leak.run(P, pdf)
        R.failures += [f"leak: {x}" for x in lfails]
        R.warnings += [f"leak check: {x}" for x in lwarns]
        R.lines.append(f"• leak check: {others} other profile(s) on this computer, "
                       f"{len(lfails)} of their details found")
        for line in R.lines:
            print(line)
        for w in R.warnings:
            print(f"  ⚠ {w}")
        if dry_run:
            print(f"\nDry run: {R.score.get('pages', '?')} page(s); {len(R.failures)} check(s) would fail; nothing saved.")
            for f in R.failures:
                print(f"  - {f}")
            over = any("pages (limit" in f or "2-page maximum" in f for f in R.failures)
            one_page = str(R.score.get("pages", "")).startswith("1/")
            if over:
                print("  Shorten or cut first (oldest, longest, no number):")
            else:
                print("  Within the page limit: nothing needs cutting."
                      + ("" if one_page else " To get it onto fewer pages, start with (oldest, longest, no number):"))
            if over or not one_page:
                for c in checks.pruning_suggestions(P):
                    print(f"    · {c}")
            return 0
        if R.failures:
            shutil.copy2(pdf, out_dir / ".failed-latest.pdf")
            print(f"\n✗ {len(R.failures)} check(s) failed, nothing saved:")
            for f in R.failures:
                print(f"  - {f}")
            if any("pages (limit" in f for f in R.failures):
                print("\n  Over the page limit. Candidates to shorten or cut first (oldest, longest, no number):")
                for c in checks.pruning_suggestions(P):
                    print(f"    · {c}")
                print("  Never shrink the text below 9.5pt or squeeze the layout to beat the limit: cut content.")
            print(f"  Inspect: {out_dir / '.failed-latest.pdf'}")
            return 1
        (out_dir / ".failed-latest.pdf").unlink(missing_ok=True)
        saved = _save(P, pdf, out_dir)
    if getattr(R, "over_two", False):
        print("\n  To get back to 2 pages, shorten or cut first:")
        for c in checks.pruning_suggestions(P):
            print(f"    · {c}")
    print("\nScorecard: " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in R.score.items()))
    print("✓ All checks passed")
    if P.profile.get("sample"):
        saved.pop("Next", None)                      # the sample needs no report
    for k, v in saved.items():
        print(f"  {k:8}{v}")
    if (P.profile.get("drive") or {}).get("enabled") and not P.variant:
        print("  Drive   " + _publish(P.profile["drive"], Path(str(saved["Saved"]).split(" (replaced")[0])))
    return 0


def last_build(P: data.Person) -> tuple[Path, Path] | None:
    """The newest saved PDF of this version of the CV, and the snapshot of its content."""
    out_dir, out = P.dir / "output", P.profile.get("output") or {}
    if out.get("mode") == "single":
        pdf, snap = _single(P, out_dir)
        return (pdf, snap) if pdf.is_file() and snap.is_file() else None
    role = paths.file_slug(P.target_role) + (f"_{paths.file_slug(P.variant)}" if P.variant else "")
    name = re.compile(re.escape(f"{paths.file_slug(P.cv['meta']['name'])}_{role}_") + r"\d{4}-\d\d-\d\d_v(\d+)\.pdf")
    found = sorted((int(m.group(1)), f) for f in out_dir.glob("*.pdf") if (m := name.fullmatch(f.name)))
    return (found[-1][1], found[-1][1].with_suffix(".cv.yaml")) if found else None


def same_look(a: Path, b: Path) -> bool:
    """Do two PDFs show the same pages? (Their bytes differ by the time they were made.)"""
    import pypdfium2 as pdfium
    x, y = pdfium.PdfDocument(str(a)), pdfium.PdfDocument(str(b))
    try:
        return len(x) == len(y) and all(p.render(scale=1).to_pil().tobytes() == q.render(scale=1).to_pil().tobytes() for p, q in zip(x, y))
    finally:
        x.close()
        y.close()


def drive_app_running() -> bool | None:
    """Is Google Drive for desktop running for this user? None: can't tell (Linux has no official app, or the check failed)."""
    ask = {"darwin": ["ps", "-xo", "comm="],
           "win32": ["tasklist", "/FO", "CSV", "/NH", "/FI", "IMAGENAME eq GoogleDriveFS.exe"]}.get(sys.platform)
    if not ask:
        return None
    try:
        r = subprocess.run(ask, capture_output=True, text=True, errors="replace", timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode or not r.stdout.strip():
        return None
    if sys.platform == "win32":
        return "googledrivefs.exe" in r.stdout.lower()
    return any(line.strip().endswith("/Google Drive") for line in r.stdout.splitlines())     # not its helpers


def _publish(drive: dict, pdf: Path) -> str:
    """Put the new PDF in the person's synced Google Drive file. The same file is overwritten, so its shared link
    keeps working and opens the new version. Without a synced folder, say what to do."""
    if not drive.get("sync_path"):
        return "this person publishes every build: update the file in their folder now (references/drive.md)"
    target = Path(os.path.expanduser(str(drive["sync_path"])))
    if not target.parent.is_dir():
        return (f"⚠ NOT updated: {target.parent} isn't there. Is Google Drive for desktop open and signed in? "
                "Fix that and build again. Don't upload a new file: it would change the shared link")
    body = pdf.read_bytes()
    try:
        with open(target, "r+b" if target.exists() else "wb") as f:      # same file, new content: Drive keeps its id
            f.write(body)
            f.truncate()
    except OSError as e:
        return f"⚠ NOT updated: {target.name} can't be written ({e.strerror}). Fix that and build again"
    if target.read_bytes() != body:
        return f"⚠ NOT updated: {target.name} doesn't match the new CV. Build again"
    done, running = f"updated in place: {target} (same shared link", drive_app_running()
    if running is False:
        return (f"{done})\n          ⚠ NOT uploaded yet: the Google Drive app is closed, so the link still opens the old CV. "
                "Open the app and it uploads this file by itself; no new build needed")
    if running is None:
        return f"{done}). It uploads when the Google Drive app is running; check that it is"
    return f"{done}; the Google Drive app is running and normally uploads it within a minute or so)"


def _diff(old: Path | None, new_text: str, label: str) -> str:
    if old is None or not old.exists():
        return f"First version{label}.\n"
    d = "".join(difflib.unified_diff(old.read_text(encoding="utf-8").splitlines(True),
                                     new_text.splitlines(True), str(old.name), "current"))
    return d or f"No content changes since {old.name}.\n"


def _single(P: data.Person, out_dir: Path) -> tuple[Path, Path]:
    """Single-file mode: the one PDF and the snapshot of its content."""
    out = P.profile.get("output") or {}
    name = str(out.get("file_name") or f"{paths.file_slug(P.cv['meta']['name'])}_CV.pdf")
    if P.variant:
        name = name[:-4] + f"_{paths.file_slug(P.variant)}.pdf"       # the version's own name: two companies can want the same role
    return (Path(os.path.expanduser(str(out.get("path") or out_dir))) / name,
            out_dir / f".last-build{('.' + P.variant) if P.variant else ''}.cv.yaml")


def _keep_old(target: Path, snap: Path, new: Path, folder: Path) -> Path | None:
    """Before the one file is replaced, keep the old one in output/versions/, dated. Nothing to keep if it looks the same."""
    if not target.is_file() or same_look(target, new):
        return None
    folder.mkdir(exist_ok=True)
    day = dt.date.fromtimestamp(target.stat().st_mtime).isoformat()
    n = max((int(m.group(1)) for f in folder.glob(f"{target.stem}_*_v*.pdf") if (m := re.search(r"_v(\d+)\.pdf$", f.name))), default=0) + 1
    old = folder / f"{target.stem}_{day}_v{n}.pdf"
    shutil.copy2(target, old)
    if snap.is_file():
        shutil.copy2(snap, old.with_suffix(".cv.yaml"))
    return old


def _save(P: data.Person, pdf: Path, out_dir: Path) -> dict:
    content = yaml.safe_dump(P.cv, allow_unicode=True, sort_keys=False)
    out = P.profile.get("output") or {}
    if out.get("mode") == "single":
        target, snap = _single(P, out_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        kept = _keep_old(target, snap, pdf, out_dir / "versions")
        (out_dir / "changes.diff").write_text(_diff(snap if snap.exists() else None, content, ""), encoding="utf-8")
        tmp = target.with_suffix(".pdf.tmp")
        shutil.copy2(pdf, tmp)
        os.replace(tmp, target)                # atomic: never half-written
        if snap.exists():
            shutil.copy2(snap, snap.with_name(snap.name.replace(".last-build", ".prev-build")))
        snap.write_text(content, encoding="utf-8")
        (out_dir / f"CV{'.' + P.variant if P.variant else ''}.txt").write_text(plain_text(P), encoding="utf-8")
        return {"Saved": f"{target} (replaced; single-file mode)", **({"Kept": f"{kept} (the version before this one)"} if kept else {}), "Changes": out_dir / "changes.diff",
                "Preview": out_dir / (".preview" if not P.variant else f".preview-{P.variant}"),
                "Next": f"write the report to {out_dir / 'CV_report.md'} (references/report.md)"}
    name = paths.file_slug(P.cv["meta"]["name"])
    role = paths.file_slug(P.target_role) + (f"_{paths.file_slug(P.variant)}" if P.variant else "")
    prefix = f"{name}_{role}_"
    mine = re.compile(re.escape(prefix) + r"\d{4}-\d\d-\d\d_v(\d+)\.(?:pdf|cv\.yaml)")          # this version only, not "…_Data-Analyst_acme_…"
    n = max((int(m.group(1)) for f in out_dir.iterdir() if (m := mine.fullmatch(f.name))), default=0) + 1
    base = f"{prefix}{dt.date.today().isoformat()}_v{n}"
    target = out_dir / f"{base}.pdf"
    if target.exists():
        raise SystemExit(f"✗ {target.name} already exists; refusing to overwrite")
    prev = sorted((f for f in out_dir.glob("*.cv.yaml") if mine.fullmatch(f.name)), key=lambda f: int(mine.fullmatch(f.name).group(1)))
    shutil.copy2(pdf, target)
    (out_dir / f"{base}.cv.yaml").write_text(content, encoding="utf-8")
    (out_dir / f"{base}.changes.diff").write_text(_diff(prev[-1] if prev else None, content,
                                                        f" for {P.slug} ({P.target_role})"), encoding="utf-8")
    (out_dir / f"{base}.txt").write_text(plain_text(P), encoding="utf-8")
    return {"Saved": target, "Text": out_dir / f"{base}.txt", "Changes": out_dir / f"{base}.changes.diff",
            "Preview": out_dir / (".preview" if not P.variant else f".preview-{P.variant}"),
            "Next": f"write the report to {out_dir / (base + '_report.md')} (references/report.md)"}


def plain_text(P: data.Person) -> str:
    """The CV as clean text for application forms: whole sentences on one line, every date next to its title."""
    out, head = [], [p for p in content.header(P.cv)]
    out += [p.text for p in head[:2]] + [" | ".join(p.text for p in head[2:])]
    join = {"dates", "place", "mode", "issuer"}                    # stands on the line of the title, employer or certificate before it
    for p in content.pieces(P.cv, P.style)[len(head):]:
        t = pdftext.norm(p.text)
        if p.kind == "heading":
            out += ["", t + ":" if p.text == ((P.style.get("titles") or {}).get("experience_earlier") or "Earlier career") else t.upper()]
        elif p.kind in join and out[-1]:
            out[-1] += f" | {t}"
        elif p.kind == "skills":
            out[-1] += f": {t}"
        elif p.kind in ("title", "degree", "project"):
            out += ([""] if out[-1] != out[-1].upper() or out[-1].startswith("- ") else []) + [t]
        else:
            out.append(("- " if p.kind in ("bullet", "text", "certificate") else "") + t)
    return "\n".join(out).strip() + "\n"
