#!/usr/bin/env python3
"""Build every benchmark CV, parse it with OpenResume and compare what the parser read with what the CV says.

    git clone https://github.com/xitanggg/open-resume <folder> && git -C <folder> checkout 4f8255a
    npm install --prefix benchmarks/ats
    .venv/bin/python benchmarks/ats/score.py <folder> [--save]

Spaces are ignored when comparing: OpenResume drops the space next to bold text, which the three PDF readers in run.py keep.
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "benchmarks")]
import run  # noqa: E402
from cvlib import data  # noqa: E402
from cvlib.build import make_pdf  # noqa: E402

COMMIT = "4f8255a"


def flat(s) -> str:
    return re.sub(r"[\s*]+", "", str(s or "")).replace("’", "'").replace("–", "-").casefold()


def compare(cv: dict, got: dict) -> dict:
    jobs = [x for e in cv.get("experience") or [] for x in data.entries(e)]
    read = got["workExperiences"]
    rows = []
    for i, j in enumerate(jobs):
        r = read[i] if i < len(read) else {}
        rows.append({"job": f"{j['title']}, {j['company']}", "employer": flat(r.get("company")) == flat(j["company"]), "title": flat(r.get("jobTitle")) == flat(j["title"]),
                     "dates": flat(r.get("date")) == flat(f"{j['start']} – {j['end']}"),
                     "bullets": [flat(b) for b in r.get("descriptions") or []] == [flat(b["text"]) for b in j["bullets"]],
                     "read_as": {k: r.get(k, "") for k in ("company", "jobTitle", "date")}})
    m, p = cv["meta"], got["profile"]
    eds = cv.get("education") or []
    return {"jobs": rows, "extra_entries": max(0, len(read) - len(jobs)),
            "contact": {k: flat(p[k]) == flat(m[k]) for k in ("name", "email", "phone", "location") if m.get(k)},
            "contact_read_as": {k: p[k] for k in ("name", "email", "phone", "location")},
            "schools": [sum(any(flat(e["school"]) == flat(g["school"]) for g in got["educations"]) for e in eds), len(eds)]}


def build(who: str, work: Path) -> Path:
    """The CV as the skill builds it, without the checks (run.py covers those)."""
    P = data.load(who)
    pdf, err = make_pdf(P, work / who)
    assert pdf, err
    return Path(shutil.copy(pdf, work / f"{who}.pdf"))


def main(argv) -> int:
    if not argv:
        print(__doc__)
        return 2
    repo = Path(argv[0]).resolve()
    at = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout
    if not at.startswith(COMMIT):
        print(f"✗ Check out commit {COMMIT} of OpenResume first (this folder is at {at[:7] or 'no commit'})")
        return 2
    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        os.environ["CV_DATA_ROOT"] = str(work / "data")
        for who in run.PEOPLE:
            shutil.copytree(run.HERE / "people" / who / "result", work / "data" / who)
            (work / who).mkdir()
        pdfs = [build(who, work) for who in run.PEOPLE]
        out = subprocess.run(["node", str(HERE / "openresume.mjs"), str(repo), *map(str, pdfs)], capture_output=True, text=True, encoding="utf-8")
        if out.returncode:
            print(out.stderr[-1500:])
            return 1
        parsed = json.loads(out.stdout)
        res = {who: compare(data.load(who).cv, parsed[f"{who}.pdf"]["resume"]) for who in run.PEOPLE}

    print("| CV | Job titles printed | Employer | Title | Dates | Own bullets | School | Name | Email | Phone | Place |\n|---|---|---|---|---|---|---|---|---|---|---|")
    n = {}
    for who, r in res.items():
        J, c = r["jobs"], r["contact"]
        cells = {k: sum(j[k] for j in J) for k in ("employer", "title", "dates", "bullets")}
        for k, v in {**cells, "jobs": len(J), "schools": r["schools"][0], "of_schools": r["schools"][1], **c, **{f"of_{k}": 1 for k in c}}.items():
            n[k] = n.get(k, 0) + v
        print(f"| {run.PEOPLE[who]} | {len(J)} | " + " | ".join(f"{v}/{len(J)}" for v in cells.values())
              + f" | {r['schools'][0]}/{r['schools'][1]} | " + " | ".join(("yes" if c[k] else "no") if k in c else "none on CV" for k in ("name", "email", "phone", "location")) + " |")
    print(f"| **All** | {n['jobs']} | " + " | ".join(f"{n[k]}/{n['jobs']}" for k in ("employer", "title", "dates", "bullets"))
          + f" | {n['schools']}/{n['of_schools']} | " + " | ".join(f"{n[k]}/{n[f'of_{k}']}" for k in ("name", "email", "phone", "location")) + " |")
    for who, r in res.items():
        for j in r["jobs"]:
            if not (j["employer"] and j["title"] and j["dates"] and j["bullets"]):
                print(f"{who}: {j['job']}: read as {j['read_as']}, bullets {'right' if j['bullets'] else 'wrong'}")
        if r["extra_entries"]:
            print(f"{who}: {r['extra_entries']} extra job entry read")
    if "--save" in argv:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        f = ROOT / "benchmarks" / "results" / f"ats-openresume-{version}.json"
        f.write_text(json.dumps({"parser": f"OpenResume (github.com/xitanggg/open-resume) commit {COMMIT}, parsing steps 2-4 unchanged, PDF reading with pdfjs-dist 3.7.107 in Node",
                                 "date": dt.date.today().isoformat(), "cv_version": version, "totals": n, "people": res}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Saved", f.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
