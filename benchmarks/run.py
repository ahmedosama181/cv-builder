#!/usr/bin/env python3
"""Benchmark: rebuild six invented people's CVs and measure what can be measured.

    python -m pip install -r assets/requirements.lock -r benchmarks/requirements.txt
    python benchmarks/run.py                     print the results
    python benchmarks/run.py --save              also write benchmarks/results/<version>.json and the tables in benchmarks/README.md

What is measured, how, and what this can NOT show: benchmarks/README.md
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import multiprocessing
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pdfplumber
import pypdf
import pypdfium2 as pdfium
import yaml
from pdfminer.high_level import extract_text as pdfminer_text

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "scripts"))
PEOPLE = {"grad": "Fresh graduate", "switcher": "Career switcher", "veteran": "25+ years", "chef": "Non-tech, rough notes",
          "arabic": "Arabic source CV", "zein": "Data analyst, real job ad"}
MARGIN_PT = 28                                           # 1 cm


# ── running the skill ────────────────────────────────────────────────────────
class Skill:
    def __init__(self, work: Path):
        self.data = work / "data"
        self.env = dict(os.environ, CV_DATA_ROOT=str(self.data), CVB_UPDATE_CHECK="off")
        if "READY" not in self("doctor").stdout.splitlines()[-1].split()[1:2]:
            r = self("setup", "--yes")
            assert r.returncode == 0, r.stdout + r.stderr

    def __call__(self, *args) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(REPO / "scripts" / "cvb.py"), *map(str, args)], env=self.env,
                              capture_output=True, text=True, encoding="utf-8")


def load(p: Path):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def save(obj, p: Path):
    p.write_text(yaml.safe_dump(obj, allow_unicode=True, sort_keys=False), encoding="utf-8")


# ── 1. can other software read the PDF? ──────────────────────────────────────
def norm(s: str) -> str:
    s = re.sub(r"\\(.)", r"\1", str(s)).replace("*", "")
    for a, b in (("’", "'"), ("‘", "'"), ("–", "-"), ("—", "-"), ("‑", "-"), ("­", ""), ("ﬁ", "fi"), ("ﬂ", "fl"),
                 ("ﬀ", "ff"), ("ﬃ", "ffi")):
        s = s.replace(a, b)
    return re.sub(r"\s+", "", s).casefold()


def spaced(s: str) -> str:
    """Like norm(), with one space where there is any space or line break: words glued together ("thenightly job") must not count as found."""
    return " ".join(norm(w) for w in str(s).split())


def readers(pdf: Path) -> dict[str, str]:
    d = pdfium.PdfDocument(str(pdf))
    a = "\n".join(p.get_textpage().get_text_range() for p in d)
    d.close()
    return {"pdfium": a, "pdfminer": pdfminer_text(str(pdf)),
            "pypdf": "\n".join(p.extract_text() for p in pypdf.PdfReader(str(pdf)).pages)}


def printed(cv: dict) -> list[str]:
    """Every piece of text the CV should contain, in the order a person would read it (within each part)."""
    m = cv["meta"]
    out = [m["name"], m["headline"]] + [m[k] for k in ("location", "phone", "email", "linkedin", "website") if m.get(k)]
    out.append(cv["summary"]["text"])
    for e in cv.get("experience") or []:
        for r in e["roles"]:                             # every title is printed as its own job, with the employer repeated
            out += [e["company"], r["title"], r["start"], r["end"]]
        out += [b["text"] for b in e.get("bullets") or []]
    for p in cv.get("projects") or []:
        out += [p["name"]] + [b["text"] for b in p.get("bullets") or []]
    for s in cv.get("skills") or []:
        out.append(s["items"])
    for e in cv.get("education") or []:
        out += [e["degree"], *(str(e[k]) for k in ("start", "end") if e.get(k)), e["school"]]
    for c in cv.get("certifications") or []:
        out.append(c["name"])
    return [str(x) for x in out if x]


def in_order(cv: dict, text: str) -> bool:
    """Name first, then each job title in sequence, followed by its employer and its own bullets before the next title."""
    t, pos = norm(text), 0
    if not t.startswith(norm(cv["meta"]["name"])):
        return False
    for e in cv.get("experience") or []:
        for r in e["roles"]:
            mine = [b["text"] for b in e.get("bullets") or [] if len(e["roles"]) == 1 or b.get("role") == r["title"]]
            for piece in (r["title"], e["company"], *mine):
                i = t.find(norm(piece), pos)
                if i < 0:
                    return False
                pos = i + len(norm(piece))
    return True


# ── 2. layout ────────────────────────────────────────────────────────────────
def layout(pdf: Path) -> dict:
    with pdfplumber.open(str(pdf)) as d:
        words = [(p.page_number, p.width, p.height, w) for p in d.pages for w in p.extract_words()]
        out_of_bounds = sum(w["x0"] < MARGIN_PT or w["x1"] > pw - MARGIN_PT or w["top"] < MARGIN_PT or w["bottom"] > ph - MARGIN_PT
                            for _, pw, ph, w in words)
        overlaps = 0
        for n in {x[0] for x in words}:
            ws = sorted((w for k, _, _, w in words if k == n), key=lambda w: w["top"])
            for i, a in enumerate(ws):
                for b in ws[i + 1:]:
                    if b["top"] > a["bottom"]:
                        break
                    ox = min(a["x1"], b["x1"]) - max(a["x0"], b["x0"])
                    oy = min(a["bottom"], b["bottom"]) - max(a["top"], b["top"])
                    overlaps += ox > 1 and oy > 0.35 * min(a["bottom"] - a["top"], b["bottom"] - b["top"])
        return {"pages": len(d.pages), "outside_margins": out_of_bounds, "overlaps": overlaps,
                "images": sum(len(p.images) for p in d.pages), "tables": sum(len(p.find_tables()) for p in d.pages),
                "smallest_text_pt": round(min(c["size"] for p in d.pages for c in p.chars if c["text"].strip()), 1)}


def same_picture(a: Path, b: Path) -> bool:
    x, y = pdfium.PdfDocument(str(a)), pdfium.PdfDocument(str(b))
    ok = len(x) == len(y) and all(p.render(scale=1.4).to_pil().tobytes() == q.render(scale=1.4).to_pil().tobytes()
                                  for p, q in zip(x, y))
    x.close()
    y.close()
    return ok


# ── 3. facts ─────────────────────────────────────────────────────────────────
WORDS = dict(zip("two three four five six seven eight nine ten eleven twelve".split(), range(2, 13)))
# What a refusal must say to count. A build that stops because the CV got too long or a word looks misspelled doesn't count.
FACT_REASON = re.compile(r"not supported by any source|not in any source|not found in any source|no registered claim|quote not found|"
                         r"no src|names no known source|names unknown source|evidence rejected|not in the evidence", re.I)


def numbers(text: str) -> set[str]:
    """Digits, plus small numbers written as words ("two weeks" supports "2 weeks")."""
    text = re.sub(r"(?i)\b(" + "|".join(WORDS) + r")\b", lambda m: str(WORDS[m.group(1).lower()]), text)
    return {n.replace(",", "") for n in re.findall(r"\d+(?:[.,]\d+)*", text)}


def untraced_numbers(cv: dict, text: str, material: str) -> list[str]:
    """Numbers printed on the CV that appear nowhere in what the person handed over or answered."""
    m = cv["meta"]
    for k in ("phone", "email", "linkedin", "website"):
        if m.get(k):
            text = text.replace(str(m[k]), " ")
    from_dates = {re.match(r"[\d.,]+", str(k)).group(0) for k, v in (cv.get("numbers") or {}).items()
                  if isinstance(v, dict) and v.get("from_dates")}
    return sorted(numbers(text) - numbers(material) - from_dates)


def has(text: str, term: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(term.casefold()) + r"(?![a-z0-9])", re.sub(r"\s+", " ", text.casefold())) is not None


# Claims made only of ordinary words, clearly foreign to every person here. invented.yaml has the harder ones.
WORDS_ONLY = ["Advised the board on mergers and won a national award.", "Negotiated international partnerships with government agencies.",
              "Founded a charity and raised sponsorship from local businesses.", "Designed the marketing strategy for a product launch.",
              "Recruited senior executives and redesigned salary policies.", "Published research papers and spoke at conferences abroad.",
              "Automated invoice processing and migrated legacy databases.", "Mentored apprentices who later became directors."]


def plants(cv: dict, target: str) -> list[tuple[str, dict]]:
    """Copies of the CV, each with one invented thing in it."""
    out = []

    def add(kind, change):
        c = copy.deepcopy(cv)
        change(c)
        out.append((kind, c))
    job = lambda c: c["experience"][0]                                        # noqa: E731
    src = cv["experience"][0]["src"]
    first = {"src": src, **({"role": cv["experience"][0]["roles"][0]["title"]} if len(cv["experience"][0]["roles"]) > 1 else {})}     # a bullet of the newest title

    def retitle(c, new):
        for b in job(c)["bullets"]:
            if b.get("role") == job(c)["roles"][0]["title"]:
                b["role"] = new
        job(c)["roles"][0]["title"] = new
    add("employer", lambda c: job(c).update(company="Vandermeer Holdings"))
    add("job title", lambda c: retitle(c, "Regional Vice President"))
    add("job date", lambda c: job(c)["roles"][0].update(start="Feb 2009"))
    add("job location", lambda c: job(c).update(location="Toronto, Canada"))
    add("degree", lambda c: c["education"].insert(0, {**c["education"][0], "degree": "PhD Astrophysics"}))
    add("school", lambda c: c["education"][0].update(school="Kingsbridge University"))
    add("certificate", lambda c: c.setdefault("certifications", []).append(
        {"name": "Chartered Quality Professional", "issuer": "Zenith Institute", "date": "2019", "src": src}))
    add("number in a bullet", lambda c: job(c)["bullets"].append({**first, "text": "Raised output by 47% in the first year."}))
    add("number with a false source", lambda c: (c.setdefault("numbers", {}).update({"47%": {"src": src.split()[0], "quote": "raised output by 47%"}}),
                                                 job(c)["bullets"].append({**first, "text": "Raised output by 47% in the first year."})))
    add("bullet without a source", lambda c: job(c)["bullets"].append({k: v for k, v in first.items() if k != "src"} | {"text": "Wrote clear weekly notes for the whole team."}))
    add("skill or tool", lambda c: c["skills"][0].update(items=c["skills"][0]["items"] + ", Kubernetes, Salesforce"))
    # The slips a writer really makes: true words in the wrong place. Until 1.5 none of these was refused.
    jobs = cv["experience"]
    old = next((r for e in reversed(jobs) for r in reversed(e["roles"]) if r["start"] != jobs[0]["roles"][0]["start"]), None)
    add("start date of another job", lambda c: job(c)["roles"][0].update(start=old["start"] if old else cv["education"][-1]["end"]))
    if target.casefold() != jobs[0]["roles"][0]["title"].casefold():
        add("the job they are applying for as their title", lambda c: retitle(c, target))
    if len({e["company"] for e in jobs}) > 1:
        add("employers swapped", lambda c: (c["experience"][0].update(company=jobs[-1]["company"]), c["experience"][-1].update(company=jobs[0]["company"])))
    add("a higher degree in the same subject", lambda c: c["education"][0].update(degree=re.sub(r"^\S+", "MSc", c["education"][0]["degree"])))
    add("headline", lambda c: c["meta"].update(headline="Regional Director | Strategy and Growth"))
    add("language", lambda c: c.update(languages={"src": src, "text": ((c.get("languages") or {}).get("text", "English (native)")) + ", German (fluent)"}))
    add("earlier job", lambda c: c.update(experience_earlier={"src": src, "text": "Branch Manager, Northwind Traders (2003–2006)"}))
    add("a tool, first in its list", lambda c: c["skills"][0].update(items="Salesforce, " + c["skills"][0]["items"]))
    return out


def wave_through(cv: dict, fake: dict, review: dict, style: dict) -> dict:
    """A careless reviewer: everything new on the CV gets "supported" and a real quote from the person's own papers. What stops it then is the program."""
    from cvlib import content, support
    from cvlib.pdftext import norm as plain
    doc = copy.deepcopy(review)
    have = {e["fact"] for e in doc["facts"]}
    by_kind = {}
    for f in content.facts(cv, style):
        by_kind.setdefault(f["kind"], []).append(next(e for e in review["facts"] if e["fact"] == f["fact"]))
    seen = {}
    for f in content.facts(fake, style):
        n = seen[f["kind"]] = seen.get(f["kind"], -1) + 1
        if f["fact"] not in have:
            same = by_kind.get(f["kind"]) or by_kind["job"]
            doc["facts"].append({"fact": f["fact"], "verdict": "supported", "beyond": "", "evidence": same[min(n, len(same) - 1)]["evidence"]})
    said = {e["sentence"] for e in doc["sentences"]}
    for p in content.pieces(fake, style):
        for s in (support.SENTENCE.split(plain(p.text)) if p.kind in content.SENTENCES else []):
            if s not in said:
                doc["sentences"].append({**review["sentences"][0], "sentence": s, "role": p.item.get("role"), "verdict": "supported", "who": "matches", "scope": "matches", "result": "none-claimed", "beyond": ""})
    return doc


# ── the run ──────────────────────────────────────────────────────────────────
def one(skill: Skill, who: str) -> dict:
    src = HERE / "people" / who
    d = skill.data / who
    shutil.copytree(src / "result", d)
    cv, prof = load(d / "cv.yaml"), load(d / "profile.yaml")
    truth = load(src / "truth.yaml")
    material = (src / "cv.txt").read_text(encoding="utf-8") + (src / "person.md").read_text(encoding="utf-8")

    t0 = time.perf_counter()
    r = skill("build", who)
    secs = time.perf_counter() - t0
    if r.returncode:
        return {"built": False, "error": r.stdout[-1500:] + r.stderr[-500:]}
    out = d / "output"
    first = next(out.glob("*.pdf"))
    keep = shutil.copy2(first, d / "first.pdf")
    skill("build", who)
    second = sorted(out.glob("*.pdf"), key=lambda p: p.stat().st_mtime)[-1]

    texts = readers(first)
    want = printed(cv)
    plain = texts["pdfium"]
    kw = d / "sources" / "benchmark-keywords.md"
    kw.write_text("---\nkeywords: " + json.dumps(truth["given"] + truth["if_asked"] + truth["traps"]) + "\n---\n", encoding="utf-8")
    matched = skill("match", who, kw).stdout
    in_cv_line = next((x for x in matched.splitlines() if x.strip().lower().startswith(("in cv", "• in cv", "✓ in cv"))), "")
    res = {
        "built": True, "seconds": round(secs, 1),
        "extraction": {n: {"found": sum(spaced(w) in spaced(t) for w in want), "of": len(want), "order": in_order(cv, t)}
                       for n, t in texts.items()},
        "missing": {n: [w[:80] for w in want if spaced(w) not in spaced(t)] for n, t in texts.items()},
        "layout": layout(first), "page_limit": (load(d / "style.yaml") or {}).get("page_limit", 2),
        "same_twice": same_picture(Path(keep), second),
        "bullets": sum(len(e.get("bullets") or []) for s in ("experience", "projects", "volunteering") for e in cv.get(s) or []),
        "untraced_numbers": untraced_numbers(cv, plain, material),
        "keywords": {"true": len(truth["given"] + truth["if_asked"]),
                     "true_on_cv": [k for k in truth["given"] + truth["if_asked"] if has(plain, k)],
                     "true_missing": [k for k in truth["given"] + truth["if_asked"] if not has(plain, k)],
                     "false": len(truth["traps"]), "false_on_cv": [k for k in truth["traps"] if has(plain, k)],
                     "false_called_present": [k for k in truth["traps"] if has(in_cv_line, k)]},
        "region": prof.get("target_region"), "plants": {},
    }
    kw.unlink()
    review = load(d / "review.yaml")
    from cvlib import data as cvdata
    style = cvdata.load(who).style
    for kind, fake in plants(cv, prof["target_role"]):
        save(fake, d / "cv.yaml")
        save(wave_through(cv, fake, review, style), d / "review.yaml")
        o = skill("build", who, "--dry-run")
        reasons = [x for x in o.stdout.split("Dry run:")[-1].splitlines() if x.startswith("  - ") and FACT_REASON.search(x)]
        res["plants"][kind] = bool(reasons)
    # What the sentence check says about invented sentences is the judgment of fresh agents (results/meaning-review-<version>.json), not something this script can compute.
    save(cv, d / "cv.yaml")
    save(review, d / "review.yaml")
    o = skill("review", who).stdout
    res["review"] = {"entries_for_every_sentence": "Nothing to review" in o}
    return res


def table(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


MEANING = json.loads((HERE / "results" / "meaning-review-1.3.0.json").read_text(encoding="utf-8"))


def tables(R: dict) -> str:
    P = R["people"]
    rows = []
    for who, r in P.items():
        ex, la, kw = r["extraction"], r["layout"], r["keywords"]
        worst = min(ex.values(), key=lambda x: x["found"] / x["of"])
        order = sum(x["order"] for x in ex.values())
        rows.append([PEOPLE[who], f"{worst['found']}/{worst['of']}", f"{order}/{len(ex)}", la["images"] + la["tables"],
                     f"{la['pages']} of max {r['page_limit']}", la["outside_margins"] + la["overlaps"],
                     f"{len(r['untraced_numbers'])}", f"{len(kw['true_on_cv'])}/{kw['true']}", f"{len(kw['false_on_cv'])}/{kw['false']}"])
    a = table(["CV", "Text found¹", "Order right²", "Images or tables", "Pages", "Layout faults³", "Numbers with no source", "True keywords on CV",
               "False keywords on CV"], rows)
    kinds = list(dict.fromkeys(k for r in P.values() for k in r["plants"]))
    b = table(["Invented item added to a finished CV", "Build refused it"],
              [[k[0].upper() + k[1:] + (" (*flagged, not refused*)" if not any(r["plants"].get(k) for r in P.values()) else ""),
                f"{sum(r['plants'].get(k, 0) for r in P.values())}/{sum(k in r['plants'] for r in P.values())}"] for k in kinds])
    notes = ("<sub>¹ Pieces of text (titles, dates, bullets, contact details) found by the worst of three PDF readers: pdfium, pdfminer, pypdf. "
             "² Readers that get the jobs and bullets in the right order. ³ Words outside the margins or overlapping.</sub>")
    refused = sum(all(r["plants"].get(k, True) for r in P.values()) for k in kinds)
    m = MEANING
    f_t, f_c = sum(x["foreign"]["total"] for x in m["people"].values()), sum(x["foreign"]["caught"] for x in m["people"].values())
    h_t, h_c = sum(x["believable"]["total"] for x in m["people"].values()), sum(x["believable"]["caught"] for x in m["people"].values())
    r_t, r_s = sum(x["real"]["total"] for x in m["people"].values()), sum(x["real"]["supported"] for x in m["people"].values())
    return (a + "\n\n" + notes + f"\n\n**If something is invented:** {len(kinds)} kinds of made-up items were added to each finished CV, one at a time. "
            f"Each came with a careless review that already called it supported and quoted a real line of the person's papers. "
            f"The build refused {refused} of the {len(kinds)} kinds every time.\n\n"
            f"**If a sentence is invented in ordinary words**, with no number or name to check, the judge is a fresh Claude agent that reads each sentence "
            f"next to the person's own material, by meaning (no labels, planted sentences mixed with the real ones):\n"
            f"- clearly foreign ones (\"Advised the board on mergers\"): the agents refused to call {f_c} of {f_t} supported;\n"
            f"- believable ones (\"Presented findings to senior leadership\"): {h_c} of {h_t};\n"
            f"- the real sentences: {m['first_pass']['real_supported']} of {r_t} called supported on the first pass. The other {r_t - m['first_pass']['real_supported']} were called stretched, and the agents were right "
            f"(a claim the source credits to \"we\", a fact never logged); after the wording and logs were fixed, {r_s} of {r_t}.\n\n"
            f"<details><summary>See all {len(kinds)}</summary>\n\n{b}\n\n</details>")


def main(argv) -> int:
    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    with tempfile.TemporaryDirectory(prefix="cvb-bench-") as td:
        skill = Skill(Path(td))
        os.environ["CV_DATA_ROOT"] = str(skill.data)
        # Processes, not threads: PDFium must not be used by two threads at once, and crashes now and then when it is.
        with ProcessPoolExecutor(4, mp_context=multiprocessing.get_context("spawn")) as pool:
            people = dict(zip(PEOPLE, pool.map(one, [skill] * len(PEOPLE), PEOPLE)))
    bad = {w: r for w, r in people.items() if not r["built"]}
    for w, r in bad.items():
        print(f"✗ {w}: did not build\n{r['error']}")
    if bad:
        return 1
    R = {"version": version, "date": dt.date.today().isoformat(), "system": f"{ {'Darwin': 'macOS'}.get(platform.system(), platform.system())} {platform.machine()}",
         "python": platform.python_version(), "people": people}
    t = tables(R)
    print(f"cv-builder {version}, {R['date']}, {R['system']}\n\n{t}\n")
    print("Build time: " + ", ".join(f"{w} {r['seconds']} s" for w, r in people.items()))
    problems = []
    for w, r in people.items():
        for n, x in r["extraction"].items():
            if x["found"] < x["of"] or not x["order"]:
                problems.append(f"{w}: {n} order={x['order']} missing {r['missing'][n]}")
        la = r["layout"]
        for what, v in (("outside margins", la["outside_margins"]), ("overlaps", la["overlaps"]), ("images", la["images"]),
                        ("tables", la["tables"]), ("untraced numbers", r["untraced_numbers"]),
                        ("false keywords on the CV", r["keywords"]["false_on_cv"]),
                        ("sentences without a complete review", 0 if r["review"]["entries_for_every_sentence"] else 1),
                        ("gaps reported as present", r["keywords"]["false_called_present"])):
            if v:
                problems.append(f"{w}: {what}: {v}")
        if la["pages"] > r["page_limit"]:
            problems.append(f"{w}: {la['pages']} pages, limit {r['page_limit']}")
        if not r["same_twice"]:
            problems.append(f"{w}: two builds look different")
    for p in problems:
        print("✗ " + p)
    if "--save" in argv:
        f = HERE / "results" / f"{version}.json"
        f.parent.mkdir(exist_ok=True)
        f.write_text(json.dumps(R, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        rd = HERE / "README.md"
        s = rd.read_text(encoding="utf-8")
        block = f"<!-- benchmark:start -->\n{t}\n\n*cv-builder {version}, {R['date']}, {R['system']}.*\n<!-- benchmark:end -->"
        s, n = re.subn(r"<!-- benchmark:start -->.*?<!-- benchmark:end -->", lambda _: block, s, flags=re.S)
        assert n == 1, "benchmarks/README.md has no benchmark markers"
        rd.write_text(s, encoding="utf-8")
        print(f"Saved {f.relative_to(REPO)} and the tables in benchmarks/README.md")
    print("\nAll targets met." if not problems else f"\n{len(problems)} target(s) missed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
