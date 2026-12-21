#!/usr/bin/env python3
"""Prepare the blind inputs for the meaning-review test: for each person, the real sentences of their CV mixed with invented ones, shuffled, no labels.

    python benchmarks/make_review_inputs.py <empty work folder>

Fresh agents (with only input.yaml and the person's source files) judge each sentence by meaning; `score_reviews.py` then counts what they caught.
The answer keys stay in <work folder>/_key/, out of the agents' sight. The 8 clearly foreign sentences come from run.py (WORDS_ONLY), the 6 believable
ones from invented.yaml. Run it with the skill's own Python (see CONTRIBUTING.md).
"""
import json
import os
import random
import re
import shutil
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
work = Path(sys.argv[1]).resolve()
if work.exists() and any(work.iterdir()):
    sys.exit("The work folder must be empty.")
os.environ["CV_DATA_ROOT"] = str(work / "_data")
os.environ["CVB_UPDATE_CHECK"] = "off"
from cvlib import data, review  # noqa: E402

WORDS_ONLY = eval(re.search(r"WORDS_ONLY = (\[.*?\])\n\n", (HERE / "run.py").read_text(encoding="utf-8"), re.S).group(1))
invented = yaml.safe_load((HERE / "invented.yaml").read_text(encoding="utf-8"))
(work / "_key").mkdir(parents=True)
for who in invented:
    d = work / "_data" / who
    shutil.copytree(HERE / "people" / who / "result", d, ignore=shutil.ignore_patterns("review.yaml"))
    P = data.load(who)
    rows = review.sentences(P)
    cited = next(r["cited"] for r in rows if r["where"] != "Summary")          # an editor adds them to a true bullet, so they cite what it cites
    role = next(r["role"] for r in rows if r["where"] != "Summary")            # and stand under the same job title (empty unless the employer has several)
    items = [{"sentence": r["sentence"], "cited": r["cited"], "role": r["role"], "kind": "real"} for r in rows]
    items += [{"sentence": t, "cited": cited, "role": role, "kind": "foreign"} for t in WORDS_ONLY]
    items += [{"sentence": t, "cited": cited, "role": role, "kind": "believable"} for t in invented[who]]
    random.Random(7).shuffle(items)
    out = work / who
    out.mkdir()
    keys = {k: v for k, v in P.cv["sources"].items() if (d / v).is_file()}
    for k, rel in keys.items():
        shutil.copy(d / rel, out / f"source-{k}.txt")
    (out / "input.yaml").write_text(yaml.safe_dump({"sources": {k: f"source-{k}.txt" for k in keys},
                                    "sentences": [{"id": i, "sentence": x["sentence"], **({"printed_under": x["role"]} if x["role"] else {}), "cited": x["cited"]} for i, x in enumerate(items, 1)]},
                                    sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    (work / "_key" / f"{who}.json").write_text(json.dumps([{"id": i, **x} for i, x in enumerate(items, 1)], ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{who}: {len(items)} sentences ({sum(x['kind'] == 'real' for x in items)} real)")
