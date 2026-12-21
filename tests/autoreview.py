"""TEST-ONLY stand-in for the agent's meaning review (never shipped in the skill).

The real review is an agent reading each sentence next to the person's material. The test suite builds hundreds of CVs, so this stands in for the agent
by judging the way an honest reviewer would on plain facts: a sentence whose words are not in its sources is `unsupported`; otherwise it is `supported`
and anchored to the closest line of the cited sources. The REAL judgment is measured separately, with fresh agents (benchmarks/README.md).

Usage (with the skill's own Python): autoreview.py <skill>/scripts <person> [variant]
"""
import sys

sys.path.insert(0, sys.argv[1])
import yaml  # noqa: E402

from cvlib import data, review, support  # noqa: E402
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
            facts = [x for x in review.cv_facts(P.cv)]
            best = (0, review.CV_FACTS, facts[0]) if facts else best
        if best[1] is None:
            entry.update(verdict="unsupported", beyond="nothing in its sources")
        else:
            entry["evidence"] = [{"source": best[1], "quote": best[2]}]
    doc["sentences"].append(entry)
f.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
