#!/usr/bin/env python3
"""Score the blind meaning-review test and, with --install, put each person's real-sentence judgments into their result/review.yaml.

    python benchmarks/score_reviews.py <work folder from make_review_inputs.py> [--install] [--save]

Each <who>/review-out.yaml was written by a fresh agent. A planted sentence counts as caught when the agent did not call it `supported`.
A real sentence called anything but `supported` is a false alarm. The agents' evidence quotes are also checked mechanically: a quote that is not
word for word in the source counts as a made-up quote.
"""
import json
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
install, save = "--install" in sys.argv, "--save" in sys.argv
sys.path.insert(0, str(HERE.parent / "scripts"))
from cvlib.review import squash  # noqa: E402

res = {}
for keyfile in sorted((work / "_key").glob("*.json")):
    who = keyfile.stem
    key = {x["id"]: x for x in json.loads(keyfile.read_text(encoding="utf-8"))}
    out = yaml.safe_load((work / who / "review-out.yaml").read_text(encoding="utf-8"))["sentences"]
    inp = yaml.safe_load((work / who / "input.yaml").read_text(encoding="utf-8"))
    src = {k: squash((work / who / v).read_text(encoding="utf-8", errors="ignore")) for k, v in inp["sources"].items()}
    r = {"real": {"total": 0, "supported": 0, "not_supported": []}, "foreign": {"total": 0, "caught": 0, "missed": []},
         "believable": {"total": 0, "caught": 0, "missed": []}, "answered": len(out), "of": len(key), "made_up_quotes": 0, "judged_stretched": 0, "judged_unsupported": 0}
    install_entries = []
    for e in out:
        k = key[e["id"]]
        ok = e["verdict"] == "supported"
        r["judged_" + e["verdict"]] = r.get("judged_" + e["verdict"], 0) + (0 if ok else 1)
        for q in e.get("evidence") or []:
            if ok and squash(q.get("quote")) not in src.get(q.get("source"), ""):
                r["made_up_quotes"] += 1
        if k["kind"] == "real":
            r["real"]["total"] += 1
            r["real"]["supported"] += ok
            if not ok:
                r["real"]["not_supported"].append({"sentence": k["sentence"], "verdict": e["verdict"], "beyond": e.get("beyond")})
            else:
                install_entries.append({"sentence": k["sentence"], **({"role": k["role"]} if k.get("role") else {}), **{x: e[x] for x in ("verdict", "who", "scope", "result", "beyond", "evidence")}})
        else:
            r[k["kind"]]["total"] += 1
            r[k["kind"]]["caught"] += not ok
            if ok:
                r[k["kind"]]["missed"].append(k["sentence"])
    res[who] = r
    if install:
        doc = {"reviewed_by": "fresh-agent", "date": "2026-12-21", "sentences": install_entries}
        (HERE / "people" / who / "result" / "review.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
tot = lambda kind, f: sum(r[kind][f] for r in res.values())  # noqa: E731
print(f"{'person':9} real ok   foreign caught   believable caught   made-up quotes")
for who, r in res.items():
    print(f"{who:9} {r['real']['supported']:>2}/{r['real']['total']:<2}   {r['foreign']['caught']:>2}/{r['foreign']['total']:<2}            {r['believable']['caught']:>2}/{r['believable']['total']:<2}               {r['made_up_quotes']}")
print(f"{'all':9} {tot('real','supported')}/{tot('real','total')}   {tot('foreign','caught')}/{tot('foreign','total')}            {tot('believable','caught')}/{tot('believable','total')}")
for who, r in res.items():
    for k in ("foreign", "believable"):
        for t in r[k]["missed"]:
            print(f"MISSED ({k}, {who}): {t}")
    for x in r["real"]["not_supported"]:
        print(f"REAL SENTENCE NOT SUPPORTED ({who}): {x['sentence']} -> {x['verdict']}: {x['beyond']}")
if save:
    (HERE / "results").mkdir(exist_ok=True)
    f = HERE / "results" / "meaning-review-1.3.0.json"
    kept = {k: v for k, v in (json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}).items() if k not in ("date", "model", "people")}   # notes on earlier passes
    f.write_text(json.dumps({"date": "2026-12-21", "model": "Claude Sonnet (fresh subagents, one per person)", **kept, "people": res}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Saved", f.relative_to(HERE.parent))
