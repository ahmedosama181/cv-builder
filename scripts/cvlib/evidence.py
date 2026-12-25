"""Two guardrails around the facts.

1. `needed(P)`: the minimum a CV can't do without, with the question to ask for each missing part. `status` lists it,
   and `build` refuses to make a CV until it's there. It never fills anything in.
2. `audit(P)`: every sentence on the CV next to the closest passage in the person's own material. Sentences made
   mostly of words the person never used are flagged, because no rule can judge whether ordinary words are true.
"""
from __future__ import annotations

import re

from . import data
from .match import STOP, evidence_text, own_sources, stem
from .pdftext import norm

# Words every CV uses to rephrase a duty: not evidence either way.
COMMON = {stem(w) for w in """
about across achieve achieved adding also around based build built career carried check checked clear coordinate coordinated cover
covering create created daily deliver delivered develop developed during each every experience experienced focus focused from give handle
handled help helped including improve improved into introduce introduced keep kept lead leading made maintain maintained make manage managed
many monthly more most moving over plan planned prepare prepared produce produced provide provided ready responsible review reviewed role run
running seeking serve served several set skilled skills step strong support supported supervise supervised team that their them then these they
this three through track tracked trained under update updated used user uses using various week weekly well were when where which while with within
work worked working year years yearly present annual annually organise organize organised organized oversee oversaw ran led own owned
background professional looking aiming""".split()}


ESTIMATE = ("If you don't remember, give your best estimate: which season or school year was it, and was it before or after "
            "something you do remember?")


def _text(x) -> str:
    s = str(x or "").strip()
    return "" if s.startswith("<") or s in ("None", "null") else s


def needed(P: data.Person) -> list[tuple[str, str]]:
    """[(what is missing, the question to ask)] in the order to ask. Empty: there is enough for an honest CV."""
    cv, pr = P.cv or {}, P.profile or {}
    m = cv.get("meta") or {}
    out = []
    if not (_text(P.variant_data.get("target_role")) or _text(pr.get("target_role"))):
        out.append(("target role", "What kind of job are you applying for?"))
    if not (_text(m.get("name")) or _text(pr.get("full_name"))):
        out.append(("name", "What is your full name, as it should appear on the CV?"))
    if not (_text(m.get("email")) or _text(m.get("phone"))):
        out.append(("a way to contact you", "Which email or phone number should employers use? One is enough."))
    if not _text(m.get("location")):
        out.append(("city and country", "Which city and country do you live in? (No street address.)"))

    for s in ("experience", "volunteering"):
        for e in cv.get(s) or []:
            if not _text(e.get("company")):
                out.append((f"employer: {_text(data.roles(e)[0].get('title')) or 'a job'}", f"Who did you work for as {_text(data.roles(e)[0].get('title')) or 'the job without an employer'}? For your own or informal work, 'Self-employed' is fine."))
    for e in cv.get("education") or []:
        if bool(_text(e.get("degree"))) != bool(_text(e.get("school"))):
            out.append((f"{'school' if _text(e.get('degree')) else 'name'} of a course: {_text(e.get('degree') or e.get('school'))}", f"{'Where did you study' if _text(e.get('degree')) else 'What did you study at'} {_text(e.get('degree') or e.get('school'))}?"))
    if m and not _text(m.get("headline")):
        out.append(("headline", "(Not a question for the person: write the headline, the job title and field under the name)"))
    jobs = [e for s in ("experience", "volunteering") for e in cv.get(s) or [] if _text(e.get("company"))]
    projects = [p for p in cv.get("projects") or [] if _text(p.get("name"))]
    education = [e for e in cv.get("education") or [] if _text(e.get("degree")) and _text(e.get("school"))]
    earlier = _text((cv.get("experience_earlier") or {}).get("text"))
    if not (jobs or projects or education or earlier):
        out.append(("something you have done", "What have you done so far? Any of these counts: a job (title, employer, years), studies "
                    "(course, school, year), volunteering, a project, or work for family or freelance."))
    # Every job needs a title and both dates; every course needs a year. If they can't remember: their best estimate.
    for e in jobs:
        for r in data.roles(e):
            what = f"{_text(r.get('title')) or 'your job'} at {_text(e.get('company'))}"
            if not _text(r.get("title")):
                out.append((f"job title at {_text(e.get('company'))}", f"What was your job title at {_text(e.get('company'))}?"))
            lacks = [k for k in ("start", "end") if not _text(r.get(k))]
            if lacks:
                out.append((f"{' and '.join(lacks)} date: {what}", f"When did you {' and '.join({'start': 'start', 'end': 'finish'}[k] for k in lacks)} as "
                            f"{what}? Month and year if you can, or 'still there'. {ESTIMATE}"))
    for e in education:
        if not (_text(e.get("end")) or _text(e.get("date"))):
            out.append((f"year: {_text(e['degree'])}", f"Which year did you finish {_text(e['degree'])}, or expect to? {ESTIMATE}"))
    if earlier and not re.search(r"(?:19|20)\d\d", earlier):
        out.append(("years in the earlier-career line", f"Roughly which years were those earlier jobs? {ESTIMATE}"))
    latest = next(iter(cv.get("experience") or []), None)
    if latest and _text(latest.get("company")) and len([b for b in latest.get("bullets") or [] if _text(b.get("text"))]) < 2:
        out.append((f"what you did at {_text(latest['company'])} (at least 2 things)",
                    f"What were your main tasks at {_text(latest['company'])}, and what are you most proud of there? Short notes are fine."))
    did = [b for e in jobs + projects + education for b in e.get("bullets") or [] if _text(b.get("text"))]
    did += [e for e in education if _text(e.get("details"))] + ([earlier] if earlier else [])
    skills = [i for s in cv.get("skills") or [] for i in re.split(r",\s*(?![^()]*\))", _text(s.get("items"))) if i.strip()]
    if len(did) + len(skills) < 3:
        where = _text((jobs[0] if jobs else projects[0] if projects else {}).get("company") or (projects[0]["name"] if projects else ""))
        out.append(("what you did or can do (at least 3 things)",
                    (f"What did you do in a normal week at {where}?" if where else "What did you work on in your studies or at home?")
                    + " And which tools, languages or skills could you use in the new job from day one?"))
    return out


def print_needed(items: list[tuple[str, str]]) -> None:
    for i, (what, ask) in enumerate(items, 1):
        print(f"  {i}. {what}: \"{ask}\"")


def statements(P: data.Person) -> list[tuple[str, str]]:
    """(where, sentence) for every sentence the CV prints."""
    from . import support
    return [(where, s) for where, text, _, _ in support.items(P) for s in re.split(r"(?<=[.!?])\s+", norm(_text(text))) if s]


def content_words(s: str) -> list[str]:
    seen, out = set(), []
    for w in re.findall(r"[A-Za-z][A-Za-z'+#-]*[A-Za-z+#]", norm(s)):
        for part in w.split("-"):
            k = stem(part.casefold())
            if len(part) >= 4 and k not in COMMON and part.casefold() not in STOP and k not in seen:
                seen.add(k)
                out.append(part)
    return out


def check(P: data.Person) -> list[dict]:
    """One row per sentence: the words found in no source, whether to look again, and the closest passage."""
    passages = []
    for f in own_sources(P):
        for line in evidence_text(f).splitlines():
            t = norm(line.strip(" -*•\t#"))
            if len(t) > 8:
                passages.append((f.name, t, {stem(w.casefold()) for w in re.findall(r"[A-Za-z][A-Za-z+#]+", t)}))
    known = set().union(*(p[2] for p in passages)) if passages else set()
    target = " ".join(str(x or "") for x in (P.target_role, P.target_region))
    known |= {stem(w.casefold()) for w in re.findall(r"[A-Za-z]+", target)}        # "seeking a Project Engineer role" is a wish
    rows = []
    for where, s in statements(P):
        words = content_words(s)
        new = [w for w in words if stem(w.casefold()) not in known]
        best = max(passages, key=lambda p: len(p[2] & {stem(w.casefold()) for w in words}), default=None)
        rows.append({"where": where, "text": s, "new": new, "flag": len(new) >= 2 and len(new) >= 0.5 * len(words),
                     "closest": f"{best[0]}: {best[1][:140]}" if best and best[2] & {stem(w.casefold()) for w in words} else "nothing similar"})
    return rows


def audit(person: str, variant: str | None) -> int:
    from . import support
    P = data.load(person, variant)
    rows = check(P)
    units = support.check(P)
    refused = [u for u in units if u.level == "refused"]
    old = {r["text"] for r in rows if r["flag"]}
    look = [u for u in units if u.level == "look" or (u.level == "ok" and any(u.sentence in t for t in old))]
    print(f"Fact audit of {person}: {len(units)} sentences, {len(refused)} not supported, {len(look)} to look at again.\n"
          "Compare each sentence with the passage under it. Who did it, how much, how often, and the result must match.\n")
    from . import review
    rv = review.verify(P)
    print(f"Meaning review (review.yaml, {rv['by'] or 'none yet'}): {rv['ok']} supported with evidence, {len(rv['refused'])} stretched or unsupported, "
          f"{len(rv['missing'])} not reviewed, {len(rv['problems'])} entries to fix. The build needs every sentence supported.\n")
    for line in rv["refused"] + rv["problems"] + rv["disagree"]:
        print(f"✗ {line}")
    for m in rv["missing"] + rv["missing_facts"]:
        print(f"? not reviewed: [{m['where']}] {m.get('sentence') or m['fact']}")
    print("\nWord-match tripwire (a hint, not the judge):")
    mark = {"refused": "✗", "ok": "·", "look": "⚠"}
    passages = [(f.name, norm(ln.strip(" -*•\t#"))) for f in own_sources(P) for ln in evidence_text(f).splitlines()]
    passages = [(n, t, support.keys(t)) for n, t in passages if len(t) > 8]
    order = {"✗": 0, "⚠": 1, "·": 2}
    shown = [("⚠" if u in look else mark[u.level], u) for u in units]
    for m, u in sorted(shown, key=lambda x: order[x[0]]):
        print(f"{m} [{u.where}] {u.sentence}")
        if u.part and u.part != u.sentence:
            print(f"    this part stands out: {u.part}")
        if u.new:
            print(f"    words not in its source ({', '.join(u.cited) or 'none cited'}): {', '.join(u.new)}")
        if u.elsewhere:
            print(f"    but {u.elsewhere} has them: cite it if that's where this comes from")
        want = {support.key(w) for w in content_words(u.part or u.sentence)}
        best = max(passages, key=lambda p: len(p[2] & want), default=None)
        print(f"    closest passage → {f'{best[0]}: {best[1][:140]}' if best and best[2] & want else 'nothing similar'}")
    print()
    if refused:
        print("✗ here means its words are not in its sources: judge it by meaning in the review, and cut or reword it if it says more than they do.")
    if look:
        print("⚠ lines go further than the source in places. Reword them closer to what the person said, or ask.")
    if not (refused or look):
        print(f"All {len(units)} sentences use words from the sources they cite. Meaning is judged in review.yaml, not by this list.")
    return 0


def left_out(P: data.Person) -> list[tuple[str, str, list[str]]]:
    """[(file, line, its words that the CV doesn't have)]: what the person's own papers say and the CV doesn't. Answers and stories are not papers."""
    from . import content, support
    printed = support.keys(" ".join(p.text for p in content.pieces(P.cv, P.style)))
    out, seen = [], set()
    for f in own_sources(P):
        if f.name in ("answers.md", "context.md", "facts.md"):
            continue
        for line in evidence_text(f).splitlines():
            t = norm(line.strip(" -*•·|\t#"))
            if t.startswith("Addresses behind the words"):
                break
            words = [w for w in content_words(t) if support.key(w) not in printed]
            k = " ".join(t.casefold().split())
            if len(t.split()) < 2 or t.startswith("<!--") or re.search(r"@|\+?\d[\d ]{8,}", t) or k in seen or not words:
                continue
            seen.add(k)
            if len(words) >= 0.4 * max(len(content_words(t)), 1):
                out.append((f.name, t, words))
    return out


def show_left_out(person: str, variant: str | None) -> int:
    P = data.load(person, variant)
    rows = left_out(P)
    if not rows:
        print("Everything in their own papers is on the CV, in some form.")
        return 0
    print(f"{len(rows)} line(s) of {person}'s own papers are not on this CV. Show the person the ones that matter, with why each was left out, before they approve it.\n"
          "Good reasons: they asked for it, it's old, it repeats something, it doesn't help for this job. \"It was forgotten\" is not one.\n")
    for name, t, words in rows:
        print(f"• {t[:200]}\n    ({name}; not on the CV: {', '.join(words[:8])})")
    return 0
