"""The story behind each role: what the work was, who relied on it, what changed for the business.

Saved in ~/cv-data/<person>/context.md, so it's asked once. `cvb.py context <person>` says which roles still have no
answer and gives the questions, all in one message. It never writes an answer.

    ## Brightwater Retail Group
    ### Weekly campaign reporting
    - What it was: a weekly report on which emails and adverts worked
    - Who relied on it: the marketing team, to plan the next week
    - What changed: [skipped]
    - Your part: built it alone; a colleague checks it
"""
from __future__ import annotations

import re

from . import data, paths
from .match import NOT_EVIDENCE
from .pdftext import norm

FILE = "context.md"
FULL_ROLES = 3        # a long career: full questions for the latest roles, one combined message for the rest
PARTS = (("what", "What it was"), ("who", "Who relied on it"), ("changed", "What changed"), ("part", "Your part"))
LINE = re.compile(r"^\s*[-*]\s*(?:\*\*)?(What it was|Who relied on it|What changed|Your part)\s*:?(?:\*\*)?\s*:?\s*(.*)$", re.I)


def _known(s: str) -> str:
    """Letters and digits in any script, so an employer written in Arabic is still told apart from the others."""
    return re.sub(r"[\W_]+", " ", norm(str(s)).casefold()).strip()


def _same(a: str, b: str) -> bool:
    """One name is the other, or whole words of it ("Acme" and "Acme Retail Ltd", but not "Meta" and "Metal Works")."""
    a, b = _known(a), _known(b)
    return bool(a and b) and (a == b or f" {a} " in f" {b} " or f" {b} " in f" {a} ")


def parse(text: str) -> list[dict]:
    """[{role, name, what, who, changed}]: one entry per `###`, or per `##` without any. "" = empty, None = skipped."""
    out, role, cur = [], "", None
    for ln in text.lstrip("\ufeff").splitlines():            # Windows editors add a byte-order mark
        if m := re.match(r"^##\s+(.+)$", ln):
            role, cur = m.group(1).strip(), None
        elif m := re.match(r"^###\s+(.+)$", ln):
            cur = {"role": role, "name": m.group(1).strip()}
            out.append(cur)
        elif role and cur is None and re.match(r"^\s*[-*]?\s*\[(?:skipped|skip|no)\]\s*$", ln, re.I):       # the whole role skipped, in one word
            cur = {"role": role, "name": "", **{k: None for k, _ in PARTS}}
            out.append(cur)
        elif role and (m := LINE.match(ln)):
            if cur is None:
                cur = {"role": role, "name": ""}
                out.append(cur)
            k = next(k for k, label in PARTS if label.casefold() == m.group(1).casefold())
            cur[k] = None if NOT_EVIDENCE.match(ln) else m.group(2).strip()
    return out


def places(cv: dict) -> list[tuple[str, str]]:
    """(name, what it's called in a question) for every job, volunteering role and project, in CV order."""
    out = []
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            titles = " · ".join(str(r.get("title")) for r in data.roles(e) if r.get("title"))
            out.append((str(e.get("company") or ""), f"{e.get('company')}" + (f" ({titles})" if titles else "")))
    out += [(str(p.get("name") or ""), f"the project {p.get('name')}") for p in cv.get("projects") or []]
    return [(n, q) for n, q in out if n and n != "None"]


def review(P: data.Person) -> dict:
    """Which roles are answered, partly answered, and never asked."""
    f = P.dir / FILE
    entries = parse(f.read_text(encoding="utf-8")) if f.is_file() else []
    res = {"file": f.is_file(), "answered": [], "gaps": [], "ask": []}
    for name, label in places(P.cv or {}):
        k = _known(name)
        mine = [e for e in entries if _same(name, e["role"]) or (e["name"] and _same(name, e["name"]))]
        if not mine:
            res["ask"].append(label)
            continue
        for e in mine:
            lacks = [lab for key, lab in PARTS if not e.get(key) and (key != "part" or key in e)]      # files from before 1.5 have no "Your part"
            what = label + (f", {e['name']}" if e["name"] and _known(e["name"]) != k else "")
            if any(e.get(key) for key, _ in PARTS):
                res["answered"].append(what)
            if lacks:
                res["gaps"].append((what, lacks, all(key in e and e[key] is None for key, lab in PARTS if lab in lacks)))
    return res


def line(P: data.Person) -> str:
    r = review(P)
    n = len(places(P.cv or {}))
    asked = n - len(r["ask"])
    return (f"{asked}/{n} roles and projects have their story in {FILE}"
            + (f"; not asked yet: {', '.join(r['ask'][:6])}" if r["ask"] else ""))


def context(person: str, variant: str | None = None) -> int:
    P = data.load(person, variant, need_cv=False)
    f = P.dir / FILE
    if not f.is_file():
        f.write_text((paths.ASSETS / "profile-skeleton" / FILE).read_text(encoding="utf-8"), encoding="utf-8")
        print(f"✓ Created {f}")
    if FILE not in [str(v) for v in (P.cv.get("sources") or {}).values()]:
        print(f"• Add `ctx: {FILE}` under `sources:` in cv.yaml, so bullets can cite it")
    r = review(P)
    if not places(P.cv or {}):
        print("No jobs or projects in cv.yaml yet: add them first, then ask.")
        return 0
    if r["answered"]:
        print("Already answered (reuse it, don't ask again):")
        for a in r["answered"]:
            print(f"  ✓ {a}")
    if r["ask"]:
        full, rest = r["ask"][:FULL_ROLES], r["ask"][FULL_ROLES:]
        print("\nASK: all of these in ONE message, newest first, in open text (references/context.md has the wording):")
        for a in full:
            print(f"  {a}")
        print("    1. What was the main work: in plain words, or what did a normal day look like and what were you trusted with?\n"
              "    2. Who relied on it: which team, clients, customers, patients or guests?\n"
              "    3. What changed for them because of your work?\n"
              "    4. What was your own part, and who else worked on it?")
        if rest:
            print(f"\nOLDER ({len(rest)}): one shared question at the end of the same message. Only the latest {FULL_ROLES} roles get the full questions:")
            for a in rest:
                print(f"  {a}")
            print("    \"For the older roles, is there anything where you know who used your work and what it changed? Tell me the ones that come to mind; "
                  "'skip' is fine.\" Save what they say, and mark the others `[skipped]`.")
    if r["gaps"]:
        print("\nGAPS: keep these bullets factual and list them in the report:")
        for what, lacks, skipped in r["gaps"]:
            print(f"  • {what}: {', '.join(x.lower() for x in lacks)}" + (" (they skipped it: don't ask again)" if skipped else " (not answered yet)"))
    if not r["ask"]:
        print("\nNothing new to ask: every role and project has been covered.")
    return 0
