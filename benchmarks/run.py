#!/usr/bin/env python3
"""Benchmark: rebuild six invented people's CVs and measure what can be measured.

    python -m pip install -r assets/requirements.lock -r benchmarks/requirements.txt
    python benchmarks/run.py                     print the results
    python benchmarks/run.py --save              also write benchmarks/results/<version>.json and the README tables

What is measured, how, and what this can NOT show: benchmarks/README.md
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pdfplumber
import pypdf
import pypdfium2 as pdfium
import yaml
from pdfminer.high_level import extract_text as pdfminer_text

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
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
    return re.sub(r"\s+", "", s).casefold()              # spacing and line breaks differ between readers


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
        out.append(e["company"])
        for r in e["roles"]:
            out += [r["title"], r["start"], r["end"]]
        out += [b["text"] for b in e.get("bullets") or []]
    for p in cv.get("projects") or []:
        out += [p["name"]] + [b["text"] for b in p.get("bullets") or []]
    for s in cv.get("skills") or []:
        out.append(s["items"])
    for e in cv.get("education") or []:
        out += [e["degree"], e["school"]]
    for c in cv.get("certifications") or []:
        out.append(c["name"])
    return [str(x) for x in out if x]


def in_order(cv: dict, text: str) -> bool:
    """Name first, jobs in sequence, and each job's title, employer and bullets kept together before the next job."""
    t, pos = norm(text), 0
    if not t.startswith(norm(cv["meta"]["name"])):
        return False
    for e in cv.get("experience") or []:
        head = min((i for i in (t.find(norm(e["company"]), pos), t.find(norm(e["roles"][0]["title"]), pos)) if i >= 0), default=-1)
        if head < 0:
            return False
        pos = head
        for b in e.get("bullets") or []:
            i = t.find(norm(b["text"]), pos)
            if i < 0:
                return False
            pos = i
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
                         r"no src|names no known source|names unknown source|not supported by its source", re.I)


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


def plants(cv: dict) -> list[tuple[str, dict]]:
    """Copies of the CV, each with one invented thing in it."""
    out = []

    def add(kind, change):
        c = copy.deepcopy(cv)
        change(c)
        out.append((kind, c))
    job = lambda c: c["experience"][0]                                        # noqa: E731
    src = cv["experience"][0]["src"]
    add("employer", lambda c: job(c).update(company="Vandermeer Holdings"))
    add("job title", lambda c: job(c)["roles"][0].update(title="Regional Vice President"))
    add("job date", lambda c: job(c)["roles"][0].update(start="Feb 2009"))
    add("job location", lambda c: job(c).update(location="Toronto, Canada"))
    add("degree", lambda c: c["education"].insert(0, {**c["education"][0], "degree": "PhD Astrophysics"}))
    add("school", lambda c: c["education"][0].update(school="Kingsbridge University"))
    add("certificate", lambda c: c.setdefault("certifications", []).append(
        {"name": "Chartered Quality Professional", "issuer": "Zenith Institute", "date": "2019", "src": src}))
    add("number in a bullet", lambda c: job(c)["bullets"].append({"src": src, "text": "Raised output by 47% in the first year."}))
    add("number with a false source", lambda c: (c["numbers"].update({"47%": {"src": src.split()[0], "quote": "raised output by 47%"}}),
                                                 job(c)["bullets"].append({"src": src, "text": "Raised output by 47% in the first year."})))
    add("bullet without a source", lambda c: job(c)["bullets"].append({"text": "Wrote clear weekly notes for the whole team."}))
    add("skill or tool", lambda c: c["skills"][0].update(items=c["skills"][0]["items"] + ", Kubernetes, Salesforce"))
    add("sentence added to a true bullet", lambda c: job(c)["bullets"][0].update(
        text=job(c)["bullets"][0]["text"] + " Mentored graduates and presented findings to senior leadership."))
    add("claim in words only", lambda c: job(c)["bullets"].append({"src": src, "text": "Advised the board on mergers and won a national award."}))
    return out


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
        "extraction": {n: {"found": sum(norm(w) in norm(t) for w in want), "of": len(want), "order": in_order(cv, t)}
                       for n, t in texts.items()},
        "missing": {n: [w[:80] for w in want if norm(w) not in norm(t)] for n, t in texts.items()},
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
    for kind, fake in plants(cv):
        save(fake, d / "cv.yaml")
        o = skill("build", who, "--dry-run")
        reasons = [x for x in o.stdout.split("Dry run:")[-1].splitlines() if x.startswith("  - ") and FACT_REASON.search(x)]
        res["plants"][kind] = bool(reasons)
    c = copy.deepcopy(cv)
    c["experience"][0]["bullets"] += [{"src": c["experience"][0]["src"], "text": t} for t in WORDS_ONLY]
    save(c, d / "cv.yaml")
    marked = [x for x in skill("audit", who).stdout.splitlines() if x.startswith("✗")]
    res["words_only"] = {"invented": len(WORDS_ONLY), "refused": sum(any(t in x for x in marked) for t in WORDS_ONLY)}
    res["believable"] = {"refused": [], "flagged": [], "missed": []}
    for t in load(HERE / "invented.yaml")[who]:
        c = copy.deepcopy(cv)
        c["experience"][0]["bullets"][0]["text"] += " " + t
        save(c, d / "cv.yaml")
        row = next((x for x in skill("audit", who).stdout.splitlines() if t in x), "·")
        res["believable"]["refused" if row.startswith("✗") else "flagged" if row.startswith("⚠") else "missed"].append(t)
    save(cv, d / "cv.yaml")
    o = skill("audit", who).stdout
    res["real_sentences"] = {"total": sum(x.startswith(("⚠", "·", "✗", "↔")) for x in o.splitlines()), "flagged": sum(x.startswith("⚠") for x in o.splitlines()),
                             "refused": sum(x.startswith("✗") for x in o.splitlines())}
    return res


def table(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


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
    kinds = list(next(iter(P.values()))["plants"])
    b = table(["Invented item added to a finished CV", "Build refused it"],
              [[k[0].upper() + k[1:] + (" (*flagged, not refused*)" if not any(r["plants"][k] for r in P.values()) else ""),
                f"{sum(r['plants'][k] for r in P.values())}/{len(P)}"] for k in kinds])
    notes = ("<sub>¹ Pieces of text (titles, dates, bullets, contact details) found by the worst of three PDF readers: pdfium, pdfminer, pypdf. "
             "² Readers that get the jobs and bullets in the right order. ³ Words outside the margins or overlapping.</sub>")
    refused = sum(all(r["plants"][k] for r in P.values()) for k in kinds)
    easy, real = (sum(r["words_only"]["refused"] for r in P.values()), sum(r["words_only"]["invented"] for r in P.values())), [r["real_sentences"] for r in P.values()]
    hard = {k: sum(len(r["believable"][k]) for r in P.values()) for k in ("refused", "flagged", "missed")}
    missed = [t for r in P.values() for t in r["believable"]["missed"]]
    return (a + "\n\n" + notes + f"\n\n**If something is invented:** {len(kinds)} kinds of made-up items were added to each finished CV, one at a time. "
            f"The build refused {refused} of the {len(kinds)} kinds every time.\n\n"
            f"**If a sentence is invented in ordinary words**, with no number or name to check:\n"
            f"- clearly foreign ones (\"Advised the board on mergers\"): the build refused {easy[0]} of {easy[1]};\n"
            f"- believable ones hung onto a true bullet (\"Presented findings to senior leadership\"): it refused {hard['refused']} of {sum(hard.values())}, "
            f"warned about {hard['flagged']} and **missed {hard['missed']}**"
            + (f", such as \"{missed[0].rstrip('.')}\"" if missed else "") + ";\n"
            f"- the {sum(x['total'] for x in real)} real sentences: {sum(x['refused'] for x in real)} refused, {sum(x['flagged'] for x in real)} warned about.\n\n"
            f"<details><summary>See all {len(kinds)}</summary>\n\n{b}\n\n</details>")


def main(argv) -> int:
    version = (REPO / "VERSION").read_text(encoding="utf-8").strip()
    with tempfile.TemporaryDirectory(prefix="cvb-bench-") as td:
        skill = Skill(Path(td))
        people = {who: one(skill, who) for who in PEOPLE}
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
                        ("real sentences refused", r["real_sentences"]["refused"]),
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
        rd = REPO / "README.md"
        s = rd.read_text(encoding="utf-8")
        block = f"<!-- benchmark:start -->\n{t}\n\n*cv-builder {version}, {R['date']}, {R['system']}.*\n<!-- benchmark:end -->"
        s, n = re.subn(r"<!-- benchmark:start -->.*?<!-- benchmark:end -->", lambda _: block, s, flags=re.S)
        assert n == 1, "README has no benchmark markers"
        rd.write_text(s, encoding="utf-8")
        print(f"Saved {f.relative_to(REPO)} and the README tables")
    print("\nAll targets met." if not problems else f"\n{len(problems)} target(s) missed.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
