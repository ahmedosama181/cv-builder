"""Export the CV as Word, plain text (for application forms) or JSON Resume (jsonresume.org schema)."""
from __future__ import annotations

import json
import re
import tempfile
from pathlib import Path

import yaml

from . import data, facts
from .pdftext import norm

MON = {m: f"{i:02d}" for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def iso(d: str) -> str | None:
    d = str(d or "")
    if d == "Present" or not d:
        return None
    m = re.fullmatch(r"(\w{3}) (\d{4})", d)
    if m and m.group(1) in MON:
        return f"{m.group(2)}-{MON[m.group(1)]}"
    y = re.findall(r"(?:19|20)\d\d", d)
    return y[-1] if y else None


def plain(s) -> str:
    return norm(str(s or ""))


def json_resume(P: data.Person) -> dict:
    from . import checks
    cv = P.cv
    m = cv["meta"]
    hidden = P.style.get("hidden") or []
    basics = {"name": m["name"], "label": m.get("headline"), "email": m.get("email"), "phone": m.get("phone"),
              "summary": plain((cv.get("summary") or {}).get("text")),
              "location": {"address": m.get("location")},
              "profiles": ([{"network": "LinkedIn", "url": facts.link(m["linkedin"])}] if m.get("linkedin") else [])}
    if m.get("website"):
        basics["url"] = facts.link(m["website"])

    def jobs(sec):
        out = []
        for e in cv.get(sec) or []:
            for r in data.entries(e):
                out.append({"name" if sec == "experience" else "organization": e.get("company"),
                            "position": r["title"], "location": e.get("location"),
                            "startDate": iso(r["start"]), "endDate": iso(r["end"]),
                            "highlights": [plain(b["text"]) for b in r["bullets"]]})
        return out

    res = {"$schema": "https://raw.githubusercontent.com/jsonresume/resume-schema/v1.0.0/schema.json",
           "basics": {k: v for k, v in basics.items() if v}}
    if "experience" not in hidden:
        res["work"] = jobs("experience")
    if "volunteering" not in hidden and cv.get("volunteering"):
        res["volunteer"] = jobs("volunteering")
    if "education" not in hidden:
        res["education"] = [{"institution": ed["school"], "studyType": ed["degree"], "startDate": iso(ed.get("start")),
                             "endDate": iso(ed.get("end")), "score": plain(ed.get("details"))}
                            for ed in cv.get("education") or []]
    if "skills" not in hidden:
        res["skills"] = [{"name": s["group"], "keywords": checks.skill_items(str(s["items"]))}
                         for s in cv.get("skills") or []]
    if "certifications" not in hidden:
        res["certificates"] = [{"name": c["name"], "issuer": c.get("issuer"), "date": iso(c.get("date")),
                                "url": c.get("url")} for c in cv.get("certifications") or []]
    if "projects" not in hidden:
        res["projects"] = [{"name": p["name"], "highlights": [plain(b["text"]) for b in p.get("bullets") or []]}
                           for p in cv.get("projects") or []]
    if cv.get("languages") and "languages" not in hidden:
        res["languages"] = [{"language": x.split("(")[0].strip(),
                             "fluency": (re.search(r"\((.*?)\)", x) or [None, None])[1]}
                            for x in str(cv["languages"]["text"]).split(",")]
    if cv.get("awards") and "awards" not in hidden:
        res["awards"] = [{"title": plain(a["text"])} for a in cv["awards"]]
    if cv.get("publications") and "publications" not in hidden:
        res["publications"] = [{"name": plain(a["text"])} for a in cv["publications"]]
    return _filled(res)


def _filled(x):
    """Without the empty fields: the format wants a date or nothing, and a current job has no end date."""
    if isinstance(x, dict):
        return {k: _filled(v) for k, v in x.items() if v not in (None, "", [], {})}
    return [_filled(v) for v in x] if isinstance(x, list) else x


def unchecked(P: data.Person) -> str | None:
    """Why this CV can't be exported, or None. Only what the last passed build contained may leave, in any format."""
    from . import build
    last = build.last_build(P)
    if not last or not last[1].is_file():
        return "Build the CV first: exports are made from the last CV that passed the checks."
    pdf, snap = last
    if snap.read_text(encoding="utf-8") != yaml.safe_dump(P.cv, allow_unicode=True, sort_keys=False):
        return f"The CV changed since {pdf.name}. Build it again first, so the copy passes the same checks."
    with tempfile.TemporaryDirectory(prefix="cvb-") as tmp:
        fresh, err = build.make_pdf(P, Path(tmp))
        if err or not build.same_look(fresh, pdf):
            return f"The look changed since {pdf.name}. Build it again first."
    text = yaml.safe_dump({k: v for k, v in P.cv.items() if k not in ("sources", "numbers")}, allow_unicode=True, width=10 ** 6)
    if hit := [t for t in (P.profile.get("confidential") or []) + (P.profile.get("never_on_cv") or []) if t and facts.protected_in(str(t), text)]:
        return f"Confidential or never-on-CV terms are in the CV: {hit}. Build it again to see where."
    return None


def word_file(P: data.Person) -> int:
    """The last build as a Word file. Only a CV that passed every check can be exported, so it must be built first."""
    from . import build, checks, word
    pdf = build.last_build(P)[0]
    # single mode keeps one CV where the person wants it, so the Word copy stays in their profile's output folder
    dest = P.dir / "output" / f"{pdf.stem}.docx"
    photo = P.style.get("photo")
    with tempfile.TemporaryDirectory(prefix="cvb-") as tmp:
        fresh, _ = build.make_pdf(P, Path(tmp))
        try:
            notes = word.write(P.cv, P.style, fresh, Path(tmp) / "cv.docx", next(Path(tmp).glob("photo.*")) if photo else None)
        except word.WordError as e:
            print(f"✗ The Word file couldn't be made: {e}. The PDF isn't affected.")
            return 1
        text = norm(word.plain_text(Path(tmp) / "cv.docx")).casefold()
        missing = checks.order_problems(checks.expected_pieces(P.cv, P.style), text)
        if missing:
            print(f"✗ The Word file doesn't hold the same text as the PDF, so it wasn't saved: {missing[:3]}")
            return 1
        dest.write_bytes((Path(tmp) / "cv.docx").read_bytes())
    print(f"✓ Wrote {dest}\n  Same text, fonts, lines and pages as {pdf.name}")
    for n in notes:
        print(f"  ⚠ {n}")
    return 0


def export(person: str, fmt: str, variant: str | None) -> int:
    P = data.load(person, variant)
    out = P.dir / "output"
    out.mkdir(exist_ok=True)
    tag = f"_{variant}" if variant else ""
    if unplaced := data.role_problems(P.cv):
        print("✗ Nothing was exported. Every bullet needs the right job title:\n  - " + "\n  - ".join(unplaced))
        return 1
    if fmt not in ("docx", "json", "txt"):
        print("✗ --format must be docx, txt or json")
        return 2
    if why := unchecked(P):
        print(f"✗ {why}")
        return 1
    if fmt == "docx":
        return word_file(P)
    if fmt == "json":
        f = out / f"resume{tag}.json"
        f.write_text(json.dumps(json_resume(P), indent=2, ensure_ascii=False), encoding="utf-8")
    else:
        from . import build
        f = out / f"CV{tag}.txt"
        f.write_text(build.plain_text(P), encoding="utf-8")
    print(f"✓ Wrote {f}")
    return 0
