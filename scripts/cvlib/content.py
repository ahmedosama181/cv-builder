"""Everything the CV prints, once, in printed order. The text check, the fact check, the meaning review and the exports all read this
list, so nothing on the page can be unknown to one of them."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import data
from . import facts as facts_mod

# What a reader sees as a sentence: it gets a full meaning review. Everything else is a fact (review.py: `facts`).
SENTENCES = {"summary", "bullet", "note", "details", "text"}


@dataclass
class Piece:
    section: str                     # header, summary, experience, … (the key in section_order)
    kind: str
    text: str
    where: str = ""                  # employer, project or school it belongs to
    src: str = ""
    item: dict = field(default_factory=dict)


def shown(st: dict, key: str) -> bool:
    return key in st["section_order"] and key not in (st.get("hidden") or [])


def period(e: dict) -> str:
    a, b = str(e.get("start") or "").strip(), str(e.get("end") or "").strip()
    return (a if a == b else f"{a} – {b}") if a and b else a or b


def _jobs(sec: str, items) -> list[Piece]:
    out = []
    for item in items or []:
        for e in data.entries(item):
            who, src = str(e.get("company") or ""), str(e.get("src") or "")

            def add(kind, text, src=src, it=e, who=who):
                if str(text or "").strip():
                    out.append(Piece(sec, kind, str(text), who, str(src or ""), it))
            add("title", e.get("title"))
            add("dates", period(e))
            add("employer", who)
            add("place", e.get("location"))
            add("mode", e.get("mode"))
            add("note", e.get("note"), e.get("note_src"))
            for b in e.get("bullets") or []:
                add("bullet", b.get("text"), b.get("src"), b)
    return out


def _section(cv: dict, st: dict, key: str) -> list[Piece]:
    titles, out = st.get("titles") or {}, []
    if not cv.get(key):
        return out

    def add(kind, text, where="", src="", item=None):
        if str(text or "").strip():
            out.append(Piece(key, kind, str(text), str(where or ""), str(src or ""), item or {}))
    default = {"certifications": "Professional Certifications", "additional": "Additional Information"}.get(key, key.title())
    add("heading", titles.get(key, default))
    if key == "summary":
        add("summary", cv[key].get("text"), "Summary", cv[key].get("src"), cv[key])
    elif key in ("experience", "volunteering"):
        out += _jobs(key, cv[key])
        if key == "experience" and (early := cv.get("experience_earlier")):
            add("heading", titles.get("experience_earlier", "Earlier career"))
            add("earlier", early.get("text"), "Earlier career", early.get("src"), early)
    elif key == "projects":
        for p in cv[key]:
            add("project", p.get("name"), p.get("name"), p.get("src"), p)
            add("dates", p.get("date"), p.get("name"), p.get("src"), p)
            for b in p.get("bullets") or []:
                add("bullet", b.get("text"), p.get("name"), b.get("src"), b)
    elif key == "skills":
        for s in cv[key]:
            add("group", s.get("group"), s.get("group"), s.get("src"), s)
            add("skills", s.get("items"), s.get("group"), s.get("src"), s)
    elif key == "education":
        for ed in cv[key]:
            who, src = ed.get("degree"), ed.get("src")
            add("degree", ed.get("degree"), who, src, ed)
            add("dates", period(ed), who, src, ed)
            add("school", ed.get("school"), who, src, ed)
            add("place", ed.get("location"), who, src, ed)
            add("mode", ed.get("mode"), who, src, ed)
            add("details", ed.get("details"), who, src, ed)
            for b in ed.get("bullets") or []:
                add("bullet", b.get("text"), who, b.get("src"), b)
    elif key == "certifications":
        for c in cv[key]:
            for kind, k in (("certificate", "name"), ("issuer", "issuer"), ("dates", "date")):
                add(kind, c.get(k), c.get("name"), c.get("src"), c)
    elif key == "languages":
        add("languages", cv[key].get("text"), "Languages", cv[key].get("src"), cv[key])
    elif key in ("awards", "publications", "additional"):
        for a in cv[key]:
            add("text", a.get("text"), key.title(), a.get("src"), a)
    return out


def header(cv: dict) -> list[Piece]:
    m = cv.get("meta") or {}
    out = [Piece("header", "name", str(m.get("name") or ""), "Header"),
           Piece("header", "headline", str(m.get("headline") or ""), "Headline", str(m.get("headline_src") or ""), m)]
    out += [Piece("header", k, facts_mod.address(m[k]) if k in ("linkedin", "website") else str(m[k]), "Contact") for k in ("location", "phone", "email", "linkedin", "website") if m.get(k)]
    return [p for p in out if p.text.strip()]


def pieces(cv: dict, st: dict) -> list[Piece]:
    return header(cv) + [p for key in st["section_order"] if shown(st, key) for p in _section(cv, st, key)]


def facts(cv: dict, st: dict) -> list[dict]:
    """The parts that are not sentences, each as one line to judge: {kind, fact, where, cited-from src, item}. A job is one fact: title, employer and dates
    belong together, so a true date can't stand next to the wrong employer."""
    out, seen = [], set()

    def add(kind, text, p: Piece):
        k = " ".join(text.split()).casefold()
        if k not in seen:
            seen.add(k)
            out.append({"kind": kind, "fact": text, "where": p.where, "src": p.src, "item": p.item})

    for p in pieces(cv, st):
        if p.kind == "headline":
            add("headline", f"Headline: {p.text}", p)
        elif p.kind == "title":
            add("job", " | ".join(x for x in (p.text, p.where, period(p.item)) if x), p)
        elif p.kind == "degree":
            add("degree", " | ".join(x for x in (p.text, str(p.item.get("school") or ""), period(p.item)) if x), p)
        elif p.kind == "certificate":
            add("certificate", " | ".join(str(x) for x in (p.text, p.item.get("issuer"), p.item.get("date")) if x), p)
        elif p.kind == "project":
            add("project", " | ".join(str(x) for x in (p.text, p.item.get("date")) if x), p)
        elif p.kind == "skills":
            add("skills", f"{p.where}: {p.text}", p)
        elif p.kind == "languages":
            add("languages", f"Languages: {p.text}", p)
        elif p.kind == "earlier":
            add("earlier", f"Earlier career: {p.text}", p)
    return out
