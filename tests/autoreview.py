"""TEST-ONLY stand-in for the agent's meaning review (never shipped in the skill).

The real review is an agent reading each sentence next to the person's material. The test suite builds hundreds of CVs, so this stands in for the agent
by judging the way an honest reviewer would on plain facts: a sentence whose words are not in its sources is `unsupported`; otherwise it is `supported`
and anchored to the closest line of the cited sources. The REAL judgment is measured separately, with fresh agents (benchmarks/README.md).

Usage (with the skill's own Python): autoreview.py <skill>/scripts <person> [variant]
"""
import sys

sys.path.insert(0, sys.argv[1])
import yaml  # noqa: E402

from cvlib import data, facts, review, support  # noqa: E402
from cvlib.match import evidence_text, wanted_wording  # noqa: E402
from cvlib.pdftext import norm  # noqa: E402

person, variant = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else None)
P = data.load(person, variant)
doc = review.load(P) or {}
# an honest reviewer looks again after new information: earlier "not supported" verdicts are judged afresh
# (and a sentence moved to another job title is judged again for that title)
under = {review.squash(r["sentence"]): r["role"] for r in review.sentences(P)}
doc["sentences"] = [e for e in doc.get("sentences") or [] if isinstance(e, dict) and e.get("verdict") == "supported"
                    and data.same_title(e.get("role"), under.get(review.squash(e.get("sentence")), e.get("role")))]
(P.dir / review.FILE).write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
res = review.verify(P)
stale = {p.split('"')[1] for p in res["problems"] if p.startswith(("evidence rejected", "number(s) not in")) and p.count('"') >= 2}       # its proof changed: judge again
if stale:
    doc["sentences"] = [e for e in doc["sentences"] if str(e.get("sentence"))[:110] not in stale]
    (P.dir / review.FILE).write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    res = review.verify(P)
units = {review.squash(u.sentence): u for u in support.check(P)}
f = P.dir / review.FILE
doc.setdefault("reviewed_by", "same-agent")
doc.setdefault("date", "2026-12-21")
doc.setdefault("sentences", [])
for r in res["missing"]:
    u = units.get(review.squash(r["sentence"]))
    entry = {"sentence": r["sentence"], **({"role": r["role"]} if r["role"] else {}), "verdict": "supported", "who": "matches", "scope": "none-claimed", "result": "none-claimed", "beyond": "", "evidence": []}
    if u and u.level == "refused":
        entry.update(verdict="unsupported", beyond="not in its sources: " + ", ".join(u.new[:6]), evidence=[])
    else:
        want = {support.key(w) for w in support.claim_words(r["sentence"])}
        best = (0, None, None)
        for k in r["cited"]:
            src = P.dir / str((P.cv.get("sources") or {}).get(k, ""))
            if src.is_file() and not wanted_wording(src):
                for ln in evidence_text(src).splitlines():
                    t = norm(ln.strip(" -*•\t#"))
                    if len(t.split()) >= 3 and (sc := len(want & support.keys(t))) > best[0]:
                        best = (sc, k, t)
        if best[1] is None:
            lines = review.cv_facts(P.cv)
            best = (0, review.CV_FACTS, lines[0]) if lines else best
        if best[1] is None:
            entry.update(verdict="unsupported", beyond="nothing in its sources")
        else:
            entry["evidence"] = [{"source": best[1], "quote": best[2]}]
            for n in review._number_proof(P, r["sentence"], [best[2]], r["cited"], review._pool(P)):           # a figure in another line of theirs
                more = next(((k, norm(ln.strip(" -*•\t#"))) for k in r["cited"] for ln in evidence_text(P.dir / str(P.cv["sources"][k])).splitlines()
                             if not wanted_wording(P.dir / str(P.cv["sources"][k])) and not facts.missing_numbers(n, ln) and want & support.keys(ln) and len(ln.split()) >= 3), None)
                if more:
                    entry["evidence"].append({"source": more[0], "quote": more[1]})
    doc["sentences"].append(entry)


def passages(cited):
    """Every run of 1 to 6 lines in the cited sources, shortest first: what a reader would quote."""
    out = []
    for k in cited:
        src = P.dir / str((P.cv.get("sources") or {}).get(k, ""))
        if src.is_file() and not wanted_wording(src):
            lines = [ln for ln in evidence_text(src).splitlines() if ln.strip()]
            out += [(k, " ".join(lines[i:i + n])) for n in range(1, 7) for i in range(len(lines) - n + 1)]
    return sorted(out, key=lambda x: len(x[1]))


def prove(r):
    """Quotes that satisfy the checks, the way an honest reviewer would pick them. None: nothing shows it."""
    cands = [c for c in passages(r["cited"]) if len(c[1].split()) >= 3 and support.keys(c[1]) & support.keys(r["fact"])]
    if r["kind"] == "skills":
        return cands[:1] or passages(r["cited"])[:1]
    cands = cands[:400]
    for c in cands:
        if not review.fact_problems(P, r, [review.squash(c[1])]):
            return [c]
    # one passage for the title and employer, others for what is still missing
    chosen = []
    while len(chosen) < 5:
        left = len(review.fact_problems(P, r, [review.squash(c[1]) for c in chosen])) if chosen else 99
        if not left:
            return chosen
        best = min(cands, key=lambda c: len(review.fact_problems(P, r, [review.squash(x[1]) for x in [*chosen, c]])), default=None)
        if best is None or len(review.fact_problems(P, r, [review.squash(x[1]) for x in [*chosen, best]])) >= left:
            return None
        chosen.append(best)
    return None


doc["facts"] = [e for e in doc.get("facts") or [] if isinstance(e, dict) and e.get("verdict") == "supported"]
have = {review.squash(e["fact"]) for e in doc["facts"]}
bad = {p.split('"')[1] for p in res["problems"] if p.startswith("evidence rejected [") and p.count('"') >= 2}      # proof that no longer holds is looked at again
doc["facts"] = [e for e in doc["facts"] if e["fact"][:110] not in bad]
for r in review.fact_rows(P):
    if review.squash(r["fact"]) in have and r["fact"][:110] not in bad:
        continue
    q = prove(r)
    doc["facts"].append({"fact": r["fact"], "verdict": "supported" if q else "unsupported", "beyond": "" if q else "nothing in its sources shows this",
                         "evidence": [{"source": k, "quote": t} for k, t in q or []]})
f.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
