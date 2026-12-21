"""Prove that no other person's data appears in this person's CV or profile.

For every OTHER profile under the data folder:
  identity (name, email, phone, LinkedIn)       → FAIL if found
  distinctive text (summary, bullets, 40+ chars) → FAIL if found
  employers and schools                          → WARN (friends can share them)
"""
from __future__ import annotations

import re

from . import data, paths, pdftext


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", pdftext.norm(str(s))).strip().casefold()


def run(P: data.Person, pdf) -> tuple[list[str], list[str], int]:
    hay = _norm(pdftext.reading_text(pdf)) if pdf else ""
    for f in ("cv.yaml", "profile.yaml", "style.yaml"):
        if (P.dir / f).exists():
            hay += " " + _norm((P.dir / f).read_text(encoding="utf-8"))
    for vf in (P.dir / "variants").glob("*.yaml"):
        hay += " " + _norm(vf.read_text(encoding="utf-8"))
    if (P.dir / "context.md").exists():
        hay += " " + _norm((P.dir / "context.md").read_text(encoding="utf-8"))
    digits = re.sub(r"\D", "", hay)
    fails, warns, others = [], [], 0
    for other in data.list_people():
        if other == P.slug:
            continue
        od = paths.person_dir(other)
        try:
            cv = data.load_yaml(od / "cv.yaml", {}) or {}
        except data.DataError:
            continue
        others += 1
        m = cv.get("meta") or {}
        for key in ("name", "email", "linkedin"):
            v = _norm(m.get(key) or "")
            if len(v) < 3 or v.startswith("<"):         # blank or a placeholder: it identifies nobody, and must not block everyone else
                continue
            if re.search(r"(?<!\w)" + re.escape(v) + r"(?!\w)", hay):      # whole words: "Li" is not in "Lily"
                fails.append(f"{other}'s {key} ({m[key]})")
        phone = re.sub(r"\D", "", str(m.get("phone") or ""))
        if len(phone) >= 8 and phone[-8:] in digits:
            fails.append(f"{other}'s phone number")
        texts = [str((cv.get("summary") or {}).get("text") or "")]
        texts += [b.get("text", "") for sec in ("experience", "volunteering", "projects")
                  for e in cv.get(sec) or [] for b in e.get("bullets") or []]
        if (od / "context.md").exists():                       # the story behind their roles, line by line
            from .match import evidence_text
            texts += [ln.strip(" -*") for ln in evidence_text(od / "context.md").splitlines() if not ln.startswith("#")]
        for t in texts:
            t = _norm(t)
            for i in range(0, max(len(t) - 60, 0) + 1, 30):
                w = t[i:i + 60]
                if len(w) >= 40 and w in hay:
                    fails.append(f"text from {other}'s CV: …{w}…")
                    break
        shared = [e.get("company") for e in cv.get("experience") or []] + \
                 [ed.get("school") for ed in cv.get("education") or []]
        for s in filter(None, shared):
            if _norm(s) in hay:
                warns.append(f"shares '{s}' with {other} (fine only if this person really worked/studied there)")
    return fails, warns, others
