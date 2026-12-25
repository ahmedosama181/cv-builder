"""Does the person's own material say it? The agent judges by meaning; this module makes that judgment checkable.

Everything the CV prints needs an entry in `review.yaml`, written by the agent after reading the line next to the person's material:

    reviewed_by: fresh-agent            # fresh-agent (a second pair of eyes that saw only the lines and the sources) or same-agent
    date: 2026-12-21
    facts:                              # jobs, degrees, certificates, headline, skills, languages, projects, earlier career
      - fact: "Data Analyst | Brightwater Retail Group | Mar 2022 – Present"
        verdict: supported              # supported | stretched | unsupported
        beyond: ""                      # anything the line says that the evidence doesn't (empty when supported)
        evidence:                       # for a job or degree: one quote with title and employer together, and the dates
          - {source: cv, quote: "Data Analyst, Brightwater Retail Group, March 2022 - present"}
    sentences:
      - sentence: "Built a customer segmentation in SQL and Python that a CRM team of 6 now uses for every send."
        role: Data Analyst              # only at an employer with several job titles: the one it is printed under
        verdict: supported
        by: same-agent                  # only on entries added to a finished review: who judged this one
        who: matches                    # does the evidence say THIS person did it, in this role?   matches | not-stated | none-claimed
        scope: matches                  # how much, how many, how often, how long                   matches | not-stated | none-claimed
        result: matches                 # what changed because of it                                matches | not-stated | none-claimed
        beyond: ""
        evidence:
          - {source: ans, quote: "The segmentation is used by a CRM team of 6 people."}

The meaning is the agent's call. What the program guards, so the call can't be careless or made up:
  - every line has an entry, and an edited line needs a new one (entries belong to the exact text, and to its job title);
  - every quote is word for word in a source that line cites (never a job ad), and shares a word with it; one bad quote stops the entry;
  - title, employer and dates come from quotes about the same job (a short name such as "Norvane" is enough: how it is written is the person's choice), and every figure is in a quote, whole and with its unit;
  - the rubric is complete, and contradicts nothing: "supported" with a `beyond:` or a "not-stated" is refused;
  - one quote can't be the only proof of more than three sentences, and one sentence can't stand under two jobs.
The older word-matching (support.py) no longer decides anything: where it disagrees with a "supported", the build warns so a person looks.
"""
from __future__ import annotations

import datetime as dt
import re

import yaml

from . import content, data, facts, support
from .match import evidence_text, wanted_wording
from .pdftext import norm

FILE = "review.yaml"
VERDICTS = ("supported", "stretched", "unsupported")
RUBRIC = {"who": ("matches", "not-stated", "none-claimed"), "scope": ("matches", "not-stated", "none-claimed"), "result": ("matches", "not-stated", "none-claimed")}
BY = ("fresh-agent", "same-agent")
CV_FACTS = "cv.yaml"                      # job titles, employers, schools and dates, already checked against the sources by the build
MAX_USES = 3


def squash(s: str) -> str:
    return re.sub(r"\s+", " ", norm(str(s or ""))).casefold().strip()


def cited_in(P: data.Person, src) -> list[str]:
    return [k for k in re.split(r"[\s;,]+", str(src or "")) if k in (P.cv.get("sources") or {})]


def sentences(P: data.Person) -> list[dict]:
    """One row per distinct sentence on the CV: {where, sentence, cited, role, also}. `also` = other jobs or projects that repeat it."""
    rows, seen = [], {}
    for where, text, src, item in support.items(P):
        for s in (u.strip() for u in support.SENTENCE.split(norm(str(text or "")))):
            if not s:
                continue
            role = str(item.get("role") or "")                # the title it is printed under, at an employer with more than one
            place = f"{where}, as {role}" if role else where
            if (first := seen.get(squash(s))) is None:
                seen[squash(s)] = row = {"where": place, "sentence": s, "cited": cited_in(P, src), "role": role, "also": []}
                rows.append(row)
            elif place != first["where"] and "text" in item:       # a bullet; a grade such as "First-class honours" may repeat
                first["also"].append(place)
    return rows


def fact_rows(P: data.Person) -> list[dict]:
    """Jobs, degrees, certificates, headline, skills, languages, projects and the earlier-career line, each as one fact to judge."""
    return [{**f, "cited": cited_in(P, f["src"])} for f in content.facts(P.cv, P.style)]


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
    pool[CV_FACTS] = squash("\n".join(cv_facts(P.cv)))                       # each line is itself a fact with its own review
    return pool


def _quotes(entry: dict, cited: list[str], pool: dict, want: set[str], facts_ok: bool) -> tuple[list[str], list[str]]:
    """(the quotes, what is wrong with them). A quote that isn't there word for word always stops the entry: a good one can't hide a made-up one beside it.
    Extra true quotes are welcome; at least one must be about this very line."""
    found, strong, why, weak = [], 0, [], []
    for x in (x for x in (entry.get("evidence") or []) if isinstance(x, dict)):
        q, src = squash(CONTEXT_LABEL.sub("", str(x.get("quote") or ""))), str(x.get("source") or "")
        if src == CV_FACTS and not facts_ok:
            weak.append(f"{CV_FACTS} only proves what the summary says about jobs and studies; quote the person's own material here")
            continue
        if src != CV_FACTS and src not in cited:
            why.append(f"source {src!r} isn't one this line cites ({', '.join(cited) or 'none'}): add it to `src` if that's where it comes from")
            continue
        if not q or q not in pool.get(src, ""):
            why.append(f"quote not found word for word in {src}: {str(x.get('quote'))[:80]!r}")
            continue
        found.append(q)
        if want and len(q.split()) < 3 and not (len(q.split()) == 2 and len(q) >= 12):
            weak.append("a quote needs 3 words or more")
        elif want and not (want & support.keys(q)):                              # a bare "2:1" has no words to share
            weak.append(f"quote shares no word with the line: {str(x.get('quote'))[:80]!r}")
        else:
            strong += 1
    return found, why or ([] if strong else weak or ["a quote from the person's material is needed"])


CONTEXT_LABEL = re.compile(r"^\s*[-*]?\s*(?:What it was|Who relied on it|What changed|Your part)\s*:\s*", re.I)          # the question's words, not the person's


def _number_proof(P: data.Person, text: str, quotes: list[str], cited: list[str], pool: dict, career: bool = False) -> list[str]:
    """Figures in the text that its own quotes don't state. A `numbers:` entry counts too, when it is about this line.
    `career`: the line may state years of experience, which the job dates prove."""
    proof, words = " \n ".join(quotes), support.keys(text)
    if career:
        worked = data.years_worked(P.cv)
        proof += " \n " + " ".join(f"{n} years" for n in re.findall(r"(?<![\d.])(\d{1,2})\+?\s*(?:years?|yrs?)\b", norm(text), re.I) if int(n) <= worked)
    for num, claims in (P.cv.get("numbers") or {}).items():
        for c in (claims if isinstance(claims, list) else [claims]):
            if c.get("from_dates"):
                m = re.match(r"\d+", str(num))
                if m and int(m.group(0)) <= data.years_worked(P.cv) and re.search(r"(?<!\d)" + m.group(0) + r"\+?\s*(?:years?|yrs?)", norm(text), re.I):
                    proof += f" \n {m.group(0)} years"
            elif c.get("src") in cited and words & support.keys(str(c.get("quote"))):
                proof += " \n " + str(c.get("quote"))
    proof += " \n " + " ".join(str(y) for k in cited for y in facts.years_in(pool.get(k, "")))        # a year may stand anywhere in the cited papers
    return facts.missing_numbers(text, proof)


MAX_QUOTE = 420                         # one quote about one job or degree; longer ones start to cover the next job too


def fact_problems(P: data.Person, r: dict, quotes: list[str]) -> list[str]:
    """What the quotes of a fact must show, by kind. The agent judges the meaning; this makes sure title, employer and dates come from one place."""
    e, both, out = r["item"], " \n ".join(quotes), []
    if r["kind"] in ("job", "degree"):
        name, place = (e.get("title"), e.get("company")) if r["kind"] == "job" else (e.get("degree"), e.get("school"))
        others = {str(x.get("company")) for s in ("experience", "volunteering") for x in P.cv.get(s) or []} if r["kind"] == "job" else {str(x.get("school")) for x in P.cv.get("education") or []}
        others = [o for o in others if o and not (set(facts.name_words(o)) & set(facts.name_words(str(place))))]
        household = str(place) == "Private household" or "(unpaid)" in str(name)
        plain = lambda miss: set(miss) <= facts.PLAIN_ROLES                                              # noqa: E731
        together = [q for q in quotes if plain(facts.missing_words(str(name), q)) and facts.same_place(str(place), q)
                    and len(q) <= MAX_QUOTE and not any(not facts.missing_words(o, q) for o in others)]
        what = "title and employer" if r["kind"] == "job" else "degree and school"
        if not together and not household:
            out.append(f"no single quote shows this {what} together (at most {MAX_QUOTE} characters, naming no other {'employer' if r['kind'] == 'job' else 'school'}). "
                       "Quote the lines where they stand side by side, or ask the person and log the answer")
        near = " \n ".join(q for q in quotes if set(facts.name_words(q)) & set(facts.name_words(f"{name} {place}")))
        for k in ("start", "end"):
            v = str(e.get(k) or "")
            if v and not (k == "start" and str(e.get("end")) == v) and not facts.date_in(v, near):
                out.append(f"no quote about this {'job' if r['kind'] == 'job' else 'degree'} shows the {k} date {v}")
    elif r["kind"] == "certificate":
        if miss := facts.missing_words(str(e.get("name")), both):
            out.append(f"the quotes don't show the certificate's name (missing: {', '.join(miss)})")
        if e.get("date") and not facts.date_in(str(e["date"]), both):
            out.append(f"no quote shows its date {e['date']}")
    elif r["kind"] == "project":
        if miss := facts.missing_words(str(e.get("name")), both):
            if len(miss) == len(facts.name_words(str(e.get("name")))):
                out.append("the quotes don't show this project")
    elif r["kind"] == "headline":
        # A job title in it must be theirs; the job they are looking for is a wish, and a wish isn't a headline.
        for part in (x.strip() for x in re.split(r"\s*[|•·]\s*", r["fact"].removeprefix("Headline: ")) if x.strip()):
            miss = facts.missing_words(part, both)
            if len(miss) > len(facts.name_words(part)) / 2:
                out.append(f"no quote shows {part!r} (missing: {', '.join(miss)})")
    elif r["kind"] == "languages":
        for lang in re.findall(r"(?:^|[,;|]\s*)([^\W\d_]+)", r["fact"].removeprefix("Languages: ")):
            if facts.missing_words(lang, both):
                out.append(f"no quote shows {lang}")
    elif r["kind"] == "earlier":
        named = [w for w in re.findall(r"\b[A-Z][\w&'’-]+", r["fact"].removeprefix("Earlier career: "))]
        if miss := [w for w in named if facts.missing_words(w, both)]:
            out.append(f"no quote shows {', '.join(miss)}")
    return out


def _entries(doc: dict, key: str, name: str) -> dict:
    return {squash(e.get(name)): e for e in (doc.get(key) or []) if isinstance(e, dict)}


def skill_quotes(P: data.Person, piece) -> set[str]:
    """Skills of this group that a quote vouches for (`for: Negotiation` beside "haggled with suppliers")."""
    e = _entries(load(P), "facts", "fact").get(squash(f"{piece.where}: {piece.text}")) or {}
    pool, cited = _pool(P), cited_in(P, piece.src)
    return {str(x["for"]).strip().casefold() for x in e.get("evidence") or [] if isinstance(x, dict) and x.get("for")
            and x.get("source") in cited and len(squash(x.get("quote")).split()) >= 3 and squash(x.get("quote")) in pool.get(x["source"], "")}


def _only_title(P: data.Person):
    """{sentence: the one title its employer had in the last build}, read when first needed. After a promotion, an old bullet that stays under its old title was
    already judged for that title."""
    memo: dict[str, str] = {}
    done = []

    def get() -> dict[str, str]:
        if not done:
            done.append(True)
            from . import build
            last = build.last_build(P)
            old = data.load_yaml(last[1], {}) if last and last[1].is_file() else {}
            for sec in ("experience", "volunteering"):
                for e in (old or {}).get(sec) or []:
                    if len(data.roles(e)) == 1:
                        for b in e.get("bullets") or []:
                            for u in support.SENTENCE.split(norm(str(b.get("text") or ""))):
                                memo[squash(u)] = str(data.roles(e)[0].get("title"))
        return memo
    return get


def verify(P: data.Person) -> dict:
    """Judge nothing: check that the agent's judgment is complete, consistent and anchored in the sources."""
    doc = load(P)
    entries, done = _entries(doc, "sentences", "sentence"), _entries(doc, "facts", "fact")
    pool = _pool(P)
    rows, frows = sentences(P), fact_rows(P)
    before = _only_title(P)
    res = {"rows": rows, "facts": frows, "missing": [], "missing_facts": [], "problems": [], "refused": [], "ok": 0, "facts_ok": 0,
           "by": doc.get("reviewed_by"), "same": 0, "orphans": 0, "disagree": []}
    if doc and doc.get("reviewed_by") not in BY:
        res["problems"].append(f"{FILE}: `reviewed_by` must be one of {list(BY)}")
    used: dict[str, int] = {}
    units = {squash(u.sentence): u for u in support.check(P)}

    def common(e: dict, label: str) -> bool:
        """The parts every entry shares. True: go on to its evidence."""
        beyond = str(e.get("beyond") or "").strip()
        if e["verdict"] not in VERDICTS:
            res["problems"].append(f"review incomplete {label}: verdict must be one of {list(VERDICTS)}")
        elif e.get("by") is not None and e["by"] not in BY:
            res["problems"].append(f"review incomplete {label}: fill in `by`, who judged this line: {' or '.join(BY)}")
        elif e["verdict"] != "supported":
            res["refused"].append(f"not supported by its source (review says {e['verdict']}) {label}"
                                  + (f". Beyond the evidence: {beyond}" if beyond else "")
                                  + ". Cut it, reword it to what the person said, or ask them and log the answer. If they have since told you more, judge it again and change its entry")
        elif beyond:
            res["problems"].append(f"review contradicts itself {label}: 'supported' needs `beyond:` empty")
        elif not e.get("evidence"):
            res["problems"].append(f"review has no evidence {label}: a quote from the person's material is needed")
        else:
            return True
        return False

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
        if bad := [f"`{k}` must be one of {list(allowed)}" for k, allowed in RUBRIC.items() if e.get(k) not in allowed]:
            res["problems"].append(f"review incomplete {label}: " + "; ".join(bad))
            continue
        if r["role"] and not data.same_title(e.get("role") or before().get(squash(s)), r["role"]):
            res["problems"].append(f"review is for another job title {label}: it was judged for `role: {e.get('role') or 'none'}`, but the CV prints it under "
                                   f"{r['role']}. Judge it again for that title and set its `role`")
            continue
        if e["verdict"] == "supported" and "not-stated" in (e["who"], e["scope"], e["result"]):
            res["problems"].append(f"review contradicts itself {label}: 'supported' needs no 'not-stated' (use 'none-claimed' when the sentence doesn't claim a scope or result)")
            continue
        if not common(e, label):
            continue
        want = {support.key(w) for w in support.claim_words(s)}
        good, why = _quotes(e, r["cited"], pool, want, facts_ok=r["where"] == "Summary" or not want)
        if why:
            res["problems"].append(f"evidence rejected {label}: " + "; ".join(why))
            continue
        if miss := _number_proof(P, s, good, r["cited"], pool, r["where"] == "Summary"):
            res["problems"].append(f"number(s) not in the evidence {label}: {', '.join(miss)}. Quote the words where the person says it, or take the number out")
            continue
        if len(set(good)) == 1:                                  # short notes may back several lines, but not alone
            used[good[0]] = used.get(good[0], 0) + 1
        res["ok"] += 1
        res["same"] += (e.get("by") or res["by"]) == "same-agent"
        if (u := units.get(squash(s))) and u.level == "refused":
            res["disagree"].append(f"{label}: review says supported, but these words are in none of its sources: {', '.join(u.new[:6])}. Read it again")
    for q, n in used.items():
        if n > MAX_USES:
            res["problems"].append(f"one quote is the only proof of {n} sentences ({q[:70]!r}...): add the words that show what each one adds")

    for r in frows:
        e = done.get(squash(r["fact"]))
        if not e or not e.get("verdict"):
            res["missing_facts"].append(r)
            continue
        label = f"[{r['kind']}] \"{r['fact'][:110]}\""
        if not common(e, label):
            continue
        good, why = _quotes(e, r["cited"], pool, support.keys(r["fact"]), facts_ok=r["kind"] == "headline")
        why += [] if why else fact_problems(P, r, good)
        if not why and r["kind"] not in ("job", "degree") and (miss := _number_proof(P, r["fact"], good, r["cited"], pool, r["kind"] == "headline")):
            why.append(f"number(s) not in the evidence: {', '.join(miss)}")
        if why:
            res["problems"].append(f"evidence rejected {label}: " + "; ".join(why))
            continue
        res["facts_ok"] += 1
    res["orphans"] = len(set(entries) - {squash(r["sentence"]) for r in rows}) + len(set(done) - {squash(r["fact"]) for r in frows})
    return res


def report_lines(res: dict, version: str = "") -> tuple[list[str], list[str], list[str]]:
    """(failures, warnings, info lines) for the build."""
    fails = list(res["refused"]) + list(res["problems"])
    if res["missing"]:
        n = len(res["missing"])
        fails.append(f"{n} sentence(s) have no meaning review yet (or were edited since): run `cvb.py review {version}`, judge each one against the person's "
                     "material, and fill in review.yaml. First: " + " | ".join(f"\"{m['sentence'][:70]}\"" for m in res["missing"][:3]))
    warns = [f"agent and word check disagree: {d}" for d in res["disagree"]]
    if res["missing_facts"]:
        n = len(res["missing_facts"])
        fails.append(f"{n} fact(s) (jobs, degrees, certificates, headline, skills, languages) have no review yet: run `cvb.py review {version}` and give each one the quote "
                     "that shows it. First: " + " | ".join(f"\"{m['fact'][:70]}\"" for m in res["missing_facts"][:3]))
    if res["same"]:
        n = "all" if res["same"] == res["ok"] else f"{res['same']} of {res['ok']}"
        warns.append(f"{n} sentences were judged by the same agent that wrote the CV, not a fresh pair of eyes: say so in the report")
    if res["orphans"]:
        warns.append(f"review.yaml has {res['orphans']} entr{'y' if res['orphans'] == 1 else 'ies'} this version doesn't use (harmless; `review --tidy` removes those that no version uses)")
    info = [f"• support: {len(res['rows'])} sentences, {res['ok']} reviewed as supported by their quoted evidence ({res['by'] or 'no review'}), "
            f"{len(res['refused'])} stretched or unsupported, {len(res['missing'])} not reviewed",
            f"• facts: {len(res['facts'])} jobs, degrees and other facts, {res['facts_ok']} proven by a quote, {len(res['missing_facts'])} not reviewed"]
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


def versions(P: data.Person) -> list[data.Person]:
    """The main CV and every tailored version. They share one review.yaml."""
    return [data.load(P.slug, v) for v in [None, *sorted(f.stem for f in (P.dir / "variants").glob("*.yaml"))]]


def tidy_up(P: data.Person) -> int:
    """Remove entries that no version of the CV uses any more. How many were removed."""
    doc, n = load(P), 0
    everyone = versions(P)
    for key, name, rows in (("sentences", "sentence", sentences), ("facts", "fact", fact_rows)):
        keep = {squash(r[name]) for V in everyone for r in rows(V)}
        old = [e for e in doc.get(key) or [] if isinstance(e, dict)]
        doc[key] = [e for e in old if squash(e.get(name)) in keep]
        n += len(old) - len(doc[key])
    _write(P, doc)
    return n


def _write(P: data.Person, doc: dict) -> None:
    (P.dir / FILE).write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")


def command(person: str, variant: str | None, tidy: bool = False) -> int:
    """List what needs a review, and add empty entries to fill in. Never writes a verdict."""
    P = data.load(person, variant)
    if tidy:
        print(f"✓ Removed {tidy_up(P)} entries that no version of the CV uses any more")
        return 0
    res, doc = verify(P), load(P)
    todo, ftodo, wrong = res["missing"], res["missing_facts"], res["refused"] + res["problems"]
    print(f"Meaning review of {person}{f' ({variant})' if variant else ''}: {len(res['rows'])} sentences and {len(res['facts'])} facts, {res['ok'] + res['facts_ok']} done, "
          f"{len(todo) + len(ftodo)} to review, {len(res['refused'])} judged stretched or unsupported, {len(res['problems'])} entries to fix.\n")
    if not (todo or ftodo or wrong):
        others = [f.stem for f in sorted((P.dir / "variants").glob("*.yaml")) if f.stem != variant]
        print("Nothing to review: every sentence and fact has a complete review with evidence."
              + (f"\nThis is the {'version ' + repr(variant) if variant else 'main CV'}. Other versions are reviewed on their own: --variant {' | '.join(others)}" if others else ""))
        return 0
    if todo or ftodo:
        later = {"by": ""} if doc.get("sentences") or doc.get("facts") else {}            # added to a finished review: who judged this one?
        doc.setdefault("reviewed_by", "same-agent")
        doc.setdefault("date", dt.date.today().isoformat())
        print("HOW (references/standards.md → Meaning review): read each line next to the person's own words and judge what it MEANS, not whether the words match.\n"
              "Prefer a fresh agent that sees only these lines and the sources (reviewed_by: fresh-agent). Never fill in a verdict you haven't judged.\n"
              + ("These entries are added to an existing review: fill in `by` (fresh-agent or same-agent) for each.\n" if later else ""))
    if ftodo:
        print("FACTS: is each one exactly what the person's papers or answers say? Verdict, and the quote that shows it. For a job or degree, quote the lines where title, employer\n"
              "and dates stand together. If no such lines exist, ask the person: don't piece it together.")
        have = set(_entries(doc, "facts", "fact"))
        for r in ftodo:
            print(f"• [{r['kind']}] {r['fact']}\n    cites: {', '.join(r['cited']) or 'nothing'}")
            for c in _best(P, r["cited"], r["fact"]) or ["(no passage in its sources shares a word with it: ask the person)"]:
                print(f"    closest: {c}")
            if squash(r["fact"]) not in have:
                doc.setdefault("facts", []).append({"fact": r["fact"], "verdict": "", **later, "beyond": "", "evidence": [{"source": "", "quote": ""}]})
        print()
    if todo:
        print("SENTENCES: who did it, how much or how often, and what changed. Fill in verdict, who, scope, result, beyond and word-for-word quotes. Every figure must be in a quote.")
        if any(r["where"] == "Summary" for r in todo):
            print(f"The summary may also quote these lines (source: {CV_FACTS}):")
            for x in cv_facts(P.cv):
                print(f"  {x}")
        have = set(_entries(doc, "sentences", "sentence"))
        for r in todo:
            print(f"• [{r['where']}] {r['sentence']}\n    cites: {', '.join(r['cited']) or 'nothing'}")
            for c in _best(P, r["cited"], r["sentence"]) or ["(no passage in its sources shares a word with it: probably unsupported)"]:
                print(f"    closest: {c}")
            if squash(r["sentence"]) not in have:
                doc.setdefault("sentences", []).append({"sentence": r["sentence"], **({"role": r["role"]} if r["role"] else {}), "verdict": "", **later, "who": "", "scope": "", "result": "",
                                                        "beyond": "", "evidence": [{"source": "", "quote": ""}]})
    if todo or ftodo:
        _write(P, doc)
        print(f"\n✓ Empty entries added to {P.dir / FILE}. Fill them in, then: cvb.py build {person}{f' --variant {variant}' if variant else ''}")
    for p in wrong:
        print(f"✗ {p}")
    return 1
