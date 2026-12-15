"""Export the CV as plain text (for application forms) or JSON Resume (jsonresume.org schema)."""
from __future__ import annotations

import json
import re

from . import data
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
    return norm(str(s or "")).replace("*", "")


def json_resume(P: data.Person) -> dict:
    cv = P.cv
    m = cv["meta"]
    hidden = P.style.get("hidden") or []
    basics = {"name": m["name"], "label": m.get("headline"), "email": m.get("email"), "phone": m.get("phone"),
              "summary": plain((cv.get("summary") or {}).get("text")),
              "location": {"address": m.get("location")},
              "profiles": ([{"network": "LinkedIn", "url": "https://www." + m["linkedin"]}] if m.get("linkedin") else [])}
    if m.get("website"):
        basics["url"] = "https://" + m["website"]

    def jobs(sec):
        out = []
        for e in cv.get(sec) or []:
            for r in data.roles(e):
                out.append({"name" if sec == "experience" else "organization": e.get("company"),
                            "position": r["title"], "location": e.get("location"),
                            "startDate": iso(r["start"]), "endDate": iso(r["end"]),
                            "highlights": [plain(b["text"]) for b in e.get("bullets") or []]})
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
        res["skills"] = [{"name": s["group"], "keywords": [x.strip() for x in str(s["items"]).split(",")]}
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
    return res


def export(person: str, fmt: str, variant: str | None) -> int:
    P = data.load(person, variant)
    out = P.dir / "output"
    out.mkdir(exist_ok=True)
    tag = f"_{variant}" if variant else ""
    if fmt == "json":
        f = out / f"resume{tag}.json"
        f.write_text(json.dumps(json_resume(P), indent=2, ensure_ascii=False), encoding="utf-8")
    elif fmt == "txt":
        from . import checks
        f = out / f"CV{tag}.txt"
        lines = [P.cv["meta"]["name"], P.cv["meta"].get("headline", "")]
        pieces = checks.expected_pieces(P.cv, P.style)[2:]
        lines += [plain(x) for x in pieces]
        f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        print("✗ --format must be txt or json")
        return 2
    print(f"✓ Wrote {f}")
    return 0
