"""Does the person's own material say it? The agent judges by meaning; this module makes that judgment checkable.

Every sentence on the CV needs an entry in `review.yaml`, written by the agent after reading the sentence next to the person's material:

    reviewed_by: fresh-agent            # fresh-agent (a second pair of eyes that saw only the sentences and the sources) or same-agent
    date: 2026-12-21
    sentences:
      - sentence: "Built a customer segmentation in SQL and Python that a CRM team of 6 now uses for every send."
        role: Data Analyst              # only at an employer with several job titles: the one it is printed under
        verdict: supported              # supported | stretched | unsupported
        who: matches                    # does the evidence say THIS person did it, in this role?   matches | not-stated
        scope: matches                  # how much, how many, how often, how long                   matches | not-stated | none-claimed
        result: matches                 # what changed because of it                                matches | not-stated | none-claimed
        beyond: ""                      # anything the sentence says that the evidence doesn't (empty when supported)
        evidence:
          - {source: ans, quote: "The segmentation is used by a CRM team of 6 people."}

The meaning is the agent's call. What the program guards, so the call can't be careless or made up:
  - every sentence has an entry, and an edited sentence needs a new one (entries belong to the exact text, and to its job title);
  - the evidence quote is word for word in a source that sentence cites (never a job ad), and shares a word with the sentence;
  - the rubric is complete, and contradicts nothing: "supported" with a `beyond:` or a "not-stated" is refused;
  - one quote can't vouch for more than three sentences, and one sentence can't stand under two jobs.
The older word-matching (support.py) no longer decides anything: where it disagrees with a "supported", the build warns so a person looks.
"""
from __future__ import annotations

import datetime as dt
import re

import yaml

from . import data, support
from .match import evidence_text, wanted_wording
from .pdftext import norm

FILE = "review.yaml"
VERDICTS = ("supported", "stretched", "unsupported")
RUBRIC = {"who": ("matches", "not-stated"), "scope": ("matches", "not-stated", "none-claimed"), "result": ("matches", "not-stated", "none-claimed")}
BY = ("fresh-agent", "same-agent")
CV_FACTS = "cv.yaml"                      # job titles, employers, schools and dates, already checked against the sources by the build
MAX_USES = 3


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", norm(str(s or ""))).casefold().strip()


def sentences(P: data.Person) -> list[dict]:
    """One row per distinct sentence on the CV: {where, sentence, cited, role, also}. `also` = other jobs or projects that repeat it."""
    sources = P.cv.get("sources") or {}
    rows, seen = [], {}
    for where, text, src, item in support.items(P.cv):
        cited = [k for k in re.split(r"[\s;,]+", str(src or "")) if k in sources]
        for s in (u.strip() for u in support.SENTENCE.split(norm(str(text or "")))):
            if not s:
                continue
            role = str(item.get("role") or "")                # the title it is printed under, at an employer with more than one
            place = f"{where}, as {role}" if role else where
            if (first := seen.get(squash(s))) is None:
                seen[squash(s)] = row = {"where": place, "sentence": s, "cited": cited, "role": role, "also": []}
                rows.append(row)
            elif place != first["where"] and "text" in item:       # a bullet; a grade such as "First-class honours" may repeat
                first["also"].append(place)
    return rows


def cv_facts(cv: dict) -> list[str]:
    """What the CV itself states about jobs and studies, as lines an evidence quote may come from (the build proves these separately)."""
    out = []
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            for r in data.roles(e):
                out.append(f"{r.get('title')}, {e.get('company')}, {r.get('start')} – {r.get('end')}")
    for e in cv.get("education") or []:
        out.append(f"{e.get('degree')}, {e.get('school')}, {e.get('start')} – {e.get('end')}")
    for p in cv.get("projects") or []:
        out.append(f"{p.get('name')}, {p.get('date')}")
    return [x for x in out if x.strip(", –")]


def load(P: data.Person) -> dict:
    f = P.dir / FILE
    if not f.is_file():
        return {}
    try:
        return yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise data.DataError(f"{f} is not valid YAML: {e}")


def _pool(P: data.Person) -> dict[str, str]:
    """source key → squashed text a quote must be found in."""
    pool = {}
    for k, rel in (P.cv.get("sources") or {}).items():
        f = P.dir / str(rel)
        pool[k] = squash(evidence_text(f)) if f.is_file() and not wanted_wording(f) else ""
    pool[CV_FACTS] = squash("\n".join(cv_facts(P.cv)))
    return pool


def verify(P: data.Person) -> dict:
    """Judge nothing: check that the agent's judgment is complete, consistent and anchored in the sources."""
    doc = load(P)
    entries = {squash(e.get("sentence")): e for e in (doc.get("sentences") or []) if isinstance(e, dict)}
    pool = _pool(P)
    rows = sentences(P)
    res = {"rows": rows, "missing": [], "problems": [], "refused": [], "ok": 0, "by": doc.get("reviewed_by"), "orphans": 0,
           "disagree": [], "quotes": {}}
    if doc and doc.get("reviewed_by") not in BY:
        res["problems"].append(f"{FILE}: `reviewed_by` must be one of {list(BY)}")
    used: dict[str, int] = {}
    units = {squash(u.sentence): u for u in support.check(P)}
    for r in rows:
        s, e = r["sentence"], entries.get(squash(r["sentence"]))
        if not e or not e.get("verdict"):
            res["missing"].append(r)
            continue
        label = f"[{r['where']}] \"{s[:110]}\""
        if r["also"]:
            res["problems"].append(f"the same sentence stands in two places {label} and [{'], ['.join(r['also'])}]: a review covers one job. Keep it where it "
                                   "belongs, or say what was different in each")
            continue
        bad = []
        if e["verdict"] not in VERDICTS:
            bad.append(f"verdict must be one of {list(VERDICTS)}")
        for k, allowed in RUBRIC.items():
            if e.get(k) not in allowed:
                bad.append(f"`{k}` must be one of {list(allowed)}")
        if bad:
            res["problems"].append(f"review incomplete {label}: " + "; ".join(bad))
            continue
        beyond = str(e.get("beyond") or "").strip()
        if r["role"] and not data.same_title(e.get("role"), r["role"]):
            res["problems"].append(f"review is for another job title {label}: it was judged for `role: {e.get('role') or 'none'}`, but the CV prints it under "
                                   f"{r['role']}. Judge it again for that title and set its `role`")
            continue
        if e["verdict"] != "supported":
            res["refused"].append(f"not supported by its source (review says {e['verdict']}) {label}"
                                  + (f". Beyond the evidence: {beyond}" if beyond else "")
                                  + ". Cut it, reword it to what the person said, or ask them and log the answer. If they have since told you more, judge it again and change its entry")
            continue
        if beyond or "not-stated" in (e["who"], e["scope"], e["result"]):
            res["problems"].append(f"review contradicts itself {label}: 'supported' needs `beyond:` empty and no 'not-stated' "
                                   "(use 'none-claimed' when the sentence doesn't claim a scope or result)")
            continue
        ev = [x for x in (e.get("evidence") or []) if isinstance(x, dict)]
        if not ev:
            res["problems"].append(f"review has no evidence {label}: a quote from the person's material is needed")
            continue
        ok_ev, why = False, []
        want = {support.key(w) for w in support.claim_words(s)}
        for x in ev:
            q, src = squash(x.get("quote")), str(x.get("source") or "")
            if src != CV_FACTS and src not in r["cited"]:
                why.append(f"source {src!r} isn't one this sentence cites ({', '.join(r['cited']) or 'none'}): add it to `src` if that's where it comes from")
            elif len(q.split()) < 3 and not (len(q.split()) == 2 and len(q) >= 12):
                why.append("a quote needs 3 words or more")
            elif q not in pool.get(src, ""):
                why.append(f"quote not found word for word in {src}: {str(x.get('quote'))[:80]!r}")
            elif src != CV_FACTS and want and not (want & support.keys(q)):       # a bare "2:1" has no words to share
                why.append(f"quote shares no word with the sentence: {str(x.get('quote'))[:80]!r}")
            else:
                ok_ev = True
                used[q] = used.get(q, 0) + 1
        if not ok_ev:
            res["problems"].append(f"evidence rejected {label}: " + "; ".join(why))
            continue
        res["ok"] += 1
        if (u := units.get(squash(s))) and u.level == "refused":
            res["disagree"].append(f"{label}: review says supported, but these words are in none of its sources: {', '.join(u.new[:6])}. Read it again")
    for q, n in used.items():
        if n > MAX_USES:
            res["problems"].append(f"one quote vouches for {n} sentences ({q[:70]!r}...): a quote should back the sentence it is next to")
    res["orphans"] = len(set(entries) - {squash(r["sentence"]) for r in rows})
    res["pool"] = pool
    return res


def report_lines(res: dict) -> tuple[list[str], list[str], list[str]]:
    """(failures, warnings, info lines) for the build."""
    fails = list(res["refused"]) + list(res["problems"])
    if res["missing"]:
        n = len(res["missing"])
        fails.append(f"{n} sentence(s) have no meaning review yet (or were edited since): run `cvb.py review <person>`, judge each one against the person's "
                     "material, and fill in review.yaml. First: " + " | ".join(f"\"{m['sentence'][:70]}\"" for m in res["missing"][:3]))
    warns = [f"agent and word check disagree: {d}" for d in res["disagree"]]
    if res["by"] == "same-agent" and res["rows"]:
        warns.append("the review was done by the same agent that wrote the CV, not a fresh pair of eyes: say so in the report")
    if res["orphans"]:
        warns.append(f"review.yaml has {res['orphans']} entr{'y' if res['orphans'] == 1 else 'ies'} for sentences no longer on the CV (harmless; `review --tidy` removes them)")
    info = [f"• support: {len(res['rows'])} sentences, {res['ok']} reviewed as supported by their quoted evidence ({res['by'] or 'no review'}), "
            f"{len(res['refused'])} stretched or unsupported, {len(res['missing'])} not reviewed"]
    return fails, warns, info


def _best(P: data.Person, cited: list[str], sentence: str, n: int = 3) -> list[str]:
    want = {support.key(w) for w in support.claim_words(sentence)}
    cands = []
    for k in cited:
        f = P.dir / str((P.cv.get("sources") or {}).get(k, ""))
        if f.is_file() and not wanted_wording(f):
            for ln in evidence_text(f).splitlines():
                t = norm(ln.strip(" -*•\t#"))
                if len(t) > 8:
                    cands.append((len(want & support.keys(t)), f"{k}: {t[:200]}"))
    return [c for score, c in sorted(cands, key=lambda x: -x[0])[:n] if score]


def command(person: str, variant: str | None, tidy: bool = False) -> int:
    """List what needs a meaning review, and add empty entries to fill in. Never writes a verdict."""
    P = data.load(person, variant)
    res = verify(P)
    f = P.dir / FILE
    doc = load(P)
    if tidy:
        keep = {squash(r["sentence"]) for r in res["rows"]}
        before = len(doc.get("sentences") or [])
        doc["sentences"] = [e for e in doc.get("sentences") or [] if isinstance(e, dict) and squash(e.get("sentence")) in keep]
        f.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
        print(f"✓ Removed {before - len(doc['sentences'])} entries for sentences no longer on the CV")
        return 0
    todo = res["missing"]
    print(f"Meaning review of {person}: {len(res['rows'])} sentences, {res['ok']} done, {len(todo)} to review, "
          f"{len(res['refused'])} judged stretched or unsupported, {len(res['problems'])} entries to fix.\n")
    if not todo and not res["problems"] and not res["refused"]:
        print("Nothing to review: every sentence has a complete review with evidence.")
        return 0
    if todo:
        doc.setdefault("reviewed_by", "same-agent")
        doc.setdefault("date", dt.date.today().isoformat())
        doc.setdefault("sentences", [])
        have = {squash(e.get("sentence")) for e in doc["sentences"] if isinstance(e, dict)}
        print("HOW (references/standards.md → Meaning review): for each sentence, read it next to the person's own words and judge what it MEANS, not whether the\n"
              "words match. Check who did it, how much / how often, and what changed. Then fill in verdict, who, scope, result, beyond and a word-for-word quote.\n"
              "Prefer a fresh agent that sees only the sentences and the sources (set reviewed_by: fresh-agent). Never fill in a verdict you haven't judged.\n")
        print(f"cv.yaml facts a quote may come from (source: {CV_FACTS}):")
        for x in cv_facts(P.cv):
            print(f"  {x}")
        print()
        for r in todo:
            print(f"• [{r['where']}] {r['sentence']}\n    cites: {', '.join(r['cited']) or 'nothing'}")
            for c in _best(P, r["cited"], r["sentence"]) or ["(no passage in its sources shares a word with it: probably unsupported)"]:
                print(f"    closest: {c}")
            if squash(r["sentence"]) not in have:
                doc["sentences"].append({"sentence": r["sentence"], **({"role": r["role"]} if r["role"] else {}), "verdict": "", "who": "", "scope": "", "result": "", "beyond": "", "evidence": [{"source": "", "quote": ""}]})
        f.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
        print(f"\n✓ Empty entries added to {f}. Fill them in, then build.")
    for p in res["refused"] + res["problems"]:
        print(f"✗ {p}")
    return 1 if (todo or res["problems"] or res["refused"]) else 0
