"""CV gap review: where this CV falls short of what employers for the target role ask for, and how to fix each gap *on the CV* with true facts.

Whether a CV shows a requirement is a question of meaning, so the agent answers it, in `fit.yaml`: a manager who "ran three depots" shows people management
without the words, and an assistant who "typed reports for managers" doesn't. The program never judges. It lists what the ads ask for, checks that each
judgment is complete and quoted, keeps track of what was already asked, and does the sums.

Input: a market file (the role research cache or a saved job ad) whose front matter lists the `requirements:` (references/gaps.md).

    fits:
      - market: data-analyst__uk.md          # and `version:` for a tailored CV
        requirements:
          - {name: SQL, status: shown, quote: "Rewrote the nightly SQL job"}
          - {name: ACCA, status: partly, quote: "ACCA, part-qualified (9 of 13 papers)", missing: "not qualified yet"}
          - {name: Budget management, status: hidden, source: cv, quote: "looked after a £2m budget", fix: "add it to the Logistics Manager job"}
          - {name: Tableau, status: unknown, question: "Have you built anything in Tableau, at work or while studying?"}
        notes:
          - {area: Positioning, problem: "the headline says Analyst, 8 of 10 ads say BI Developer", fix: "…"}

Each requirement gets one status:
  shown      the CV shows it in use: a bullet, a job, a project; or the degree, certificate or language itself
  partly     the CV shows less than they ask: fewer years, a lower level, still studying  (`missing:` says what)
  listed     only in the skills list, headline or summary: recruiters trust it less
  hidden     the person's own papers show it, the CV doesn't
  unknown    nothing says either way: `question:` asks the person
  declined   the person said they don't have it
"""
from __future__ import annotations

import datetime as dt
import hashlib
import re
from pathlib import Path

import yaml

from . import content, data, facts, paths
from .facts import ORDER
from .match import evidence_text, front_matter, own_sources, resolve
from .pdftext import norm

FILE, ASKED = "fit.yaml", "asked.yaml"
STATUS = ("shown", "partly", "listed", "hidden", "unknown", "declined")
CREDIT = {"shown": 1.0, "partly": 0.5, "listed": 0.5}
LISTS = {"skills", "group", "headline", "summary"}                 # saying it, not showing it
PAPERS = {"education", "certification", "licence", "license", "language"}
UNFINISHED = re.compile(r"part[- ]?qualified|in progress|studying|stud(?:ent|ying) (?:for|towards)|working towards|expected|pending|expired|lapsed|awaiting|candidate|finalist|not yet|ongoing|to be completed", re.I)
AREAS = ("Positioning", "Impact", "Seniority", "Sections", "Stand out", "Wording")
LINKS = {"linkedin": ("linkedin", ""), "github": ("website", "github"), "portfolio": ("website", ""), "website": ("website", "")}
DATE_RE = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (19|20)\d\d"


def squash(s) -> str:
    return re.sub(r"\s+", " ", norm(str(s or ""))).casefold().strip()


def _ym(s: str, end: bool = False):
    s = str(s or "").strip()
    if s == "Present":
        t = dt.date.today()
        return (t.year, t.month)
    if re.fullmatch(DATE_RE, s):
        mon, yr = s.split()
        return (int(yr), ORDER[mon])
    if re.fullmatch(r"(19|20)\d\d", s):
        return (int(s), 12 if end else 1)
    return None


MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _fmt(ym, shift: int = 0) -> str:
    n = ym[0] * 12 + (ym[1] - 1) + shift
    return f"{MON[n % 12]} {n // 12}"


def _months(a, b) -> int:
    return (b[0] * 12 + b[1]) - (a[0] * 12 + a[1])


def timeline_gaps(cv: dict, min_months: int = 6) -> list[tuple[str, str, int]]:
    """Stretches of 6+ months with no job, study, volunteering or project after the first job started."""
    spans = []
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            for r in data.roles(e):
                a, b = _ym(r.get("start")), _ym(r.get("end"), end=True)
                if a and b:
                    spans.append((a, b))
    jobs = sorted(spans)
    if not jobs:
        return []
    for e in cv.get("education") or []:
        a, b = _ym(e.get("start")), _ym(e.get("end"), end=True)
        if a and b:
            spans.append((a, b))
    # A dated line such as "Military service: completed (Jan 2022 – Mar 2023)" explains that time too.
    date = r"((?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) )?(?:19|20)\d\d|Present|present|now)"
    for a in cv.get("additional") or []:
        for m in re.finditer(date + r"\s*(?:–|-|to|until)\s*" + date, str(a.get("text", ""))):
            x, y = _ym(m.group(1)), _ym("Present" if m.group(2) in ("present", "now") else m.group(2), end=True)
            if x and y and x <= y:
                spans.append((x, y))
    spans.sort()
    first_job = jobs[0][0]
    out, covered = [], None
    for a, b in spans:
        if covered and a > covered and covered >= first_job:
            m = _months(covered, a) - 1
            if m >= min_months:
                out.append((_fmt(covered, 1), _fmt(a, -1), m))
        covered = b if not covered or b > covered else covered
    t = dt.date.today()
    if covered and _months(covered, (t.year, t.month)) - 1 >= min_months:
        out.append((_fmt(covered, 1), "now", _months(covered, (t.year, t.month)) - 1))
    return out


REQ_KEYS = {"name", "kind", "ads", "must", "also", "years", "in_roles", "level"}
PAPER_KINDS = {"education", "certification", "licence", "license"}
KINDS = {"skill", "tool", "method", "domain", "soft", "certification", "licence", "license", "language", "education",
         "years", "keyword"}


def validate(fm: dict) -> list[str]:
    """Catch YAML traps (an unquoted comma splits a name into a stray key) before they skew the review."""
    probs = []
    for i, r in enumerate(fm.get("requirements") or [], 1):
        if not isinstance(r, dict):
            probs.append(f"requirement {i} ({r!r}) is not a {{name: …}} entry")
            continue
        extra = [k for k in r if k not in REQ_KEYS]
        nulls = [k for k, v in r.items() if v is None]
        if extra or nulls:
            probs.append(f"requirement {i} ({r.get('name')!r}): unexpected {sorted(map(str, extra + nulls))}. "
                         "A name with a comma must be in quotes: {name: \"A, B and C\", …}")
        elif not str(r.get("name", "")).strip():
            probs.append(f"requirement {i} has no name")
        elif str(r.get("kind", "keyword")).casefold() not in KINDS:
            probs.append(f"requirement {i} ({r['name']!r}): kind must be one of {sorted(KINDS)}")
        else:
            for k in ("ads", "years"):                      # words here ("three", "many") would otherwise stop the review or skew the weights
                v = r.get(k)
                if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
                    probs.append(f"requirement {i} ({r['name']!r}): `{k}` must be a number (like {k}: 4), not {v!r}")
    ar = fm.get("ads_read")
    if ar is not None and (isinstance(ar, bool) or not isinstance(ar, (int, float)) or ar <= 0):
        probs.append(f"`ads_read` must be the number of ads read (like ads_read: 8), not {ar!r}")
    return probs



def _clip(t: str, n: int = 90) -> str:
    t = re.sub(r"\s+", " ", norm(t)).strip()
    return t if len(t) <= n else t[: t.rfind(" ", 0, n)].rstrip(",;:") + " …"


def _weight(r: dict, ads_read: int | None) -> float:
    ads = r.get("ads")
    share = min(1.0, ads / ads_read) if ads and ads_read else 0.5
    return share * (2.0 if r.get("must") else 1.0) * (0.5 if r.get("kind") == "soft" else 1.0)


def _priority(w: float) -> str:
    return "HIGH" if w >= 0.6 else "MEDIUM" if w >= 0.3 else "LOW"           # a must-have counts double, so it is HIGH from 30% of the ads


# ── what was already asked ───────────────────────────────────────────────────
def qid(text: str) -> str:
    """The same question gets the same id every time, whatever its wording today: it belongs to the requirement."""
    return "q" + hashlib.sha1(facts.fold(text).encode()).hexdigest()[:5]


def asked(P: data.Person) -> dict[str, dict]:
    """{id: the newest answer}."""
    return {str(e["id"]): e for e in data.load_yaml(P.dir / ASKED, []) or [] if isinstance(e, dict) and e.get("id")}


def declined(P: data.Person) -> dict[str, str]:
    """{folded name: how we know}. A later yes wins over an older no."""
    out = {facts.fold(k): "excluded_keywords" for k in P.profile.get("excluded_keywords") or []}
    for e in asked(P).values():
        name = facts.fold(e.get("about", ""))
        if e.get("answer") == "no" and not e.get("part"):
            out[name] = f"their answer of {e.get('date')}"
        elif e.get("answer") == "yes":
            out.pop(name, None)
    return out


def answer(person: str, ids: list[str], what: str, note: str) -> int:
    """Log an answer against the question. "no": never suggested again; with a note, only the part named in it ("no Oracle", when they do have SQL).
    "skip": stays open, not asked again. "yes": the note goes to answers.md. The judgment in fit.yaml follows, so nothing is left contradicting the answer."""
    P = data.load(person)
    log, open_q = data.load_yaml(P.dir / ASKED, []) or [], data.load_yaml(P.dir / "output" / "questions.yaml", {}) or {}
    today, rc, doc = dt.date.today().isoformat(), 0, data.load_yaml(P.dir / FILE, {}) or {}
    if what == "yes" and not note.strip():
        print("✗ A yes needs what they said: cvb.py answer <person> <id> yes \"their words\"")
        return 2
    for i in ids:
        q = open_q.get(i)
        if not q:
            print(f"✗ No open question {i}. Open: {', '.join(open_q) or 'none'}")
            rc = 2
            continue
        part = what == "no" and bool(note.strip())
        log.append({"id": i, "about": q["about"], "question": q["question"], "answer": what, "date": today, **({"note": note} if note else {}), **({"part": True} if part else {})})
        ex = [k for k in P.profile.get("excluded_keywords") or [] if facts.fold(k) != facts.fold(q["about"])]
        if part:
            ex.append(note.strip())
        elif what == "no" and q.get("requirement"):
            ex.append(q["about"])
        if ex != (P.profile.get("excluded_keywords") or []):
            P.profile["excluded_keywords"] = ex
            data.dump_yaml(P.profile, P.dir / "profile.yaml")
        f = P.dir / "sources" / "answers.md"
        f.parent.mkdir(exist_ok=True)
        line = {"yes": f"- {q['about']}: {note}", "no": f"- [no] {note.strip() if part else q['about']}", "skip": f"- [skipped] {q['question']}"}[what]
        with f.open("a", encoding="utf-8") as out:
            out.write(f"\n## {today}: gap review\n{line}\n")
        for f in (doc.get("fits") or []) if q.get("requirement") else []:
            for e in f.get("requirements") or []:
                if facts.fold(e.get("name", "")) == facts.fold(q["about"]):
                    if what == "no" and not part:
                        e.clear()
                        e.update(name=q["about"], status="declined")
                    elif what != "skip":
                        e["status"] = ""                       # judge it again with what they said
        print(f"✓ {i} {what}: {note.strip() if part else q['about']}" + (". It's in answers.md: use it on the CV, then judge this requirement again" if what == "yes" else
                                                                  ". Only that part is off the CV: judge the rest of the requirement again" if part else ""))
    if doc:
        (P.dir / FILE).write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    (P.dir / ASKED).write_text(yaml.safe_dump(log, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    return rc


# ── the judgment and its guardrails ──────────────────────────────────────────
def _reqs(fm: dict) -> list[dict]:
    raw = fm.get("requirements") or [{"name": str(k), "kind": "keyword"} for k in fm.get("keywords") or []]
    return [dict(r) if isinstance(r, dict) else {"name": str(r), "kind": "keyword"} for r in raw if str(r.get("name") if isinstance(r, dict) else r).strip()]


def _entry(doc: dict, P: data.Person, market: Path) -> dict | None:
    return next((f for f in doc.get("fits") or [] if isinstance(f, dict) and f.get("market") == market.name and (f.get("version") or None) == P.variant), None)


def cv_mark(P: data.Person) -> str:
    return hashlib.sha1("\n".join(p.text for p in content.pieces(P.cv, P.style)).encode()).hexdigest()[:10]


def check(P: data.Person, reqs: list[dict], fit: dict) -> dict:
    """{name: (requirement, entry, problem or None)}. Judges nothing: is each answer complete, quoted and possible?"""
    printed = [(p.kind, squash(p.text)) for p in content.pieces(P.cv, P.style)]
    printed += [("job", squash(f["fact"])) for f in content.facts(P.cv, P.style) if f["kind"] in ("job", "degree", "certificate")]
    sources = {k: squash(evidence_text(P.dir / str(rel))) for k, rel in (P.cv.get("sources") or {}).items() if (P.dir / str(rel)).is_file()}
    own = {f.name: squash(evidence_text(f)) for f in own_sources(P)}
    no, out = declined(P), {}
    given = {facts.fold(e.get("name", "")): e for e in fit.get("requirements") or [] if isinstance(e, dict)}
    for r in reqs:
        name, kind = str(r["name"]).strip(), str(r.get("kind", "keyword")).casefold()
        e = given.get(facts.fold(name)) or {}
        st, q, bad = str(e.get("status") or ""), squash(e.get("quote")), None
        where = {k for k, t in printed if q and q in t}
        if not st:
            bad = "not judged yet"
        elif st not in STATUS:
            bad = f"status must be one of {', '.join(STATUS)}"
        elif facts.fold(name) in no and st != "declined":
            bad = f"they said no to this ({no[facts.fold(name)]}): status declined. If they have changed their mind, log it: cvb.py answer"
        elif st == "declined" and facts.fold(name) not in no:
            bad = "nothing says they declined it. Ask (status unknown), then log the answer"
        elif st in CREDIT and (len(q) < 2 or not where):
            bad = f"the quote is not on this version of the CV: {str(e.get('quote'))[:70]!r}" if q else "quote the CV's own words that show it"
        elif st == "shown" and kind not in PAPERS and kind != "years" and where <= LISTS:
            bad = "that quote is from the skills list, headline or summary: it says it, it doesn't show it. Status listed, or quote the bullet where it is used"
        elif st == "shown" and kind in PAPERS and UNFINISHED.search(" ".join(t for k, t in printed if q in t)):
            bad = "that line says it isn't finished or valid: status partly, with `missing:`"
        elif st == "partly" and not str(e.get("missing") or "").strip():
            bad = "`missing:` must say what falls short"
        elif st == "hidden" and (not q or not any(q in t for t in [*sources.values(), *own.values()])):
            bad = "quote the line of their own papers that shows it, word for word"
        elif st == "unknown" and not str(e.get("question") or "").strip():
            bad = "write the `question:` to ask them"
        elif kind == "years" and st == "shown":
            need = float(r.get("years") or (re.findall(r"\d+", name) or [0])[0])
            counted = e.get("jobs")                                        # "3 years as a nurse": the agent names the job titles that count
            have = data.years_worked(P.cv, [str(x) for x in counted] if counted else None)
            if r.get("in_roles") and not counted:
                bad = "`jobs:` must name the job titles on the CV that count toward this"
            elif have < need:
                bad = f"those jobs add up to {have} full years, not {need:g}: status partly"
        out[name] = (r, e, bad)
    return out


def _worksheet(P: data.Person, rows: dict, todo: list[str]) -> None:
    from .review import _best
    from .support import keys
    print("HOW (references/gaps.md): for each requirement, does this CV SHOW it, whatever words it uses? Judge the meaning as a recruiter would, then fill in fit.yaml.\n"
          "Titles and employers count. A lower level, fewer years or an unfinished qualification is `partly`. Doing a task for a manager is not managing.\n")
    printed = [p for p in content.pieces(P.cv, P.style) if p.kind in content.SENTENCES | {"title", "degree", "certificate", "skills", "languages", "earlier"}]
    for name in todo:
        r, e, bad = rows[name]
        want = keys(" ".join([name, *map(str, r.get("also") or [])]))
        print(f"• {name} ({r.get('kind', 'keyword')}" + (f", {r['ads']} ads" if r.get("ads") else "") + (", must-have" if r.get("must") else "") + ")" + (f"\n    ✗ {bad}" if e.get("status") else ""))
        near = sorted(printed, key=lambda p: -len(want & keys(p.text)))[:2]
        for p in near:
            if want & keys(p.text):
                print(f"    on the CV ({p.kind}): {_clip(p.text, 150)}")
        for c in _best(P, list(P.cv.get("sources") or {}), " ".join([name, *map(str, r.get("also") or [])]), 1):
            print(f"    in their papers: {c[:170]}")
    print("\nThe whole CV is what counts, not only the lines above: they are the nearest by words, and the best proof often uses other words.")


def facts_for_review(P: data.Person, fm: dict) -> list[str]:
    """What can be counted, for the agent to weigh."""
    cv = P.cv
    out = [f"Years in the jobs on the CV: {data.years_worked(cv)} (all of them, part-time ones too; gaps don't count)"]
    per = {str(r.get("title")): data.years_worked(cv, [str(r.get("title"))]) for e in cv.get("experience") or [] for r in data.roles(e)}
    out.append("Years by job title: " + ", ".join(f"{k} {v}" for k, v in per.items())) if per else None
    bullets = [p.text for p in content.pieces(cv, P.style) if p.kind == "bullet"]
    bare = [b for b in bullets if not facts.numbers_in(b)]
    if bullets:
        out.append(f"Bullets with a figure: {len(bullets) - len(bare)} of {len(bullets)}")
    for a, b, n in timeline_gaps(cv):
        out.append(f"Timeline: nothing on the CV from {a} to {b} ({n} months)")
    for x in fm.get("expects") or []:
        k = str(x).casefold()
        if k in LINKS:
            fld, must = LINKS[k]
            if must not in str((cv.get("meta") or {}).get(fld) or "") or not (cv.get("meta") or {}).get(fld):
                out.append(f"Employers expect a {x} link: none on the CV")
        elif k in ("certifications", "projects", "publications", "awards", "volunteering", "languages") and not cv.get(k):
            out.append(f"Employers expect {x}: no such section on the CV")
    return [x for x in out if x]


def _score(rows: dict, ads_read, up: dict[str, float]) -> float:
    total = got = 0.0
    for r, e, _ in rows.values():
        w = _weight(r, ads_read)
        total += w
        got += w * up.get(e["status"], CREDIT.get(e["status"], 0.0))
    return 100 * got / total if total else 0.0


def gaps(person: str, market_file: str | None, variant: str | None) -> int:
    P = data.load(person, variant)
    ref = market_file or P.variant_data.get("job_description") or P.profile.get("job_description")
    if not ref:
        slug = f"{paths.slug(P.target_role)}__{paths.slug(P.target_region)}.md"
        ref = str(paths.data_root() / "_research" / slug)
    f = resolve(P, str(ref))
    if not f.is_file():
        print(f"✗ {f} not found. Give the research file (~/cv-data/_research/<role>__<region>.md) or a saved job ad (references/gaps.md, step 1)")
        return 2
    try:
        fm = front_matter(f)
    except data.DataError as e:
        print(f"✗ {e}. Fix it first; nothing was judged.")
        return 2
    head = f.read_text(encoding="utf-8", errors="ignore")[:4000]
    if not isinstance(fm, dict) or not (fm.get("requirements") or fm.get("keywords")):
        print(f"✗ {f.name} has no `requirements:` (or `keywords:`) in its front matter: read the ad and add them (references/gaps.md, step 1)"
              + (". The file starts with `---` but the block isn't closed" if head.lstrip().startswith("---") and head.count("\n---") < 1 else ""))
        return 2
    if probs := validate(fm):
        print(f"✗ {f.name}: fix the requirements first, or the review will be skewed:\n  - " + "\n  - ".join(probs))
        return 2
    reqs, ads_read = _reqs(fm), fm.get("ads_read")
    file = P.dir / FILE
    doc = data.load_yaml(file, {}) or {}
    fit = _entry(doc, P, f)
    if fit is None:
        fit = {"market": f.name, **({"version": P.variant} if P.variant else {}), "requirements": [], "notes": []}
        doc.setdefault("fits", []).append(fit)
    rows = check(P, reqs, fit)
    todo = [n for n, (_, _, bad) in rows.items() if bad]
    cmd = f"cvb.py gaps {person} {market_file or ''}{' --variant ' + variant if variant else ''}".replace("  ", " ").strip()
    if todo:
        have = {facts.fold(e.get("name", "")) for e in fit["requirements"] if isinstance(e, dict)}
        for n in todo:
            if facts.fold(n) not in have:
                gone = facts.fold(n) in declined(P)
                fit["requirements"].append({"name": n, "status": "declined"} if gone else {"name": n, "status": "", "quote": "", "missing": "", "source": "", "fix": "", "question": ""})
        rows = check(P, reqs, fit)
        todo = [n for n, (_, _, bad) in rows.items() if bad]
    if todo:
        fit["cv"] = cv_mark(P)
        file.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
        print(f"Gap review of {person}{f' ({variant})' if variant else ''} against {f.name}: {len(rows) - len(todo)} of {len(rows)} requirements judged, {len(todo)} to do.\n")
        _worksheet(P, rows, todo)
        print("\nCounted for you:\n" + "\n".join(f"  - {x}" for x in facts_for_review(P, fm)))
        print("\nThen `notes:` for what no requirement covers: does the headline fit the target, do the bullets show results, does it show the level they ask for? "
              f"One line each: area ({', '.join(AREAS)}), problem, fix (or a question).")
        print(f"\n✓ Empty entries added to {file}. Fill them in, then run again: {cmd}")
        return 3
    return _report(P, f, fm, fit, rows, ads_read, doc, file)


def _report(P, f, fm, fit, rows, ads_read, doc, file) -> int:
    changed = fit.get("cv") not in (None, cv_mark(P))
    fit["cv"] = cv_mark(P)
    by = {s: [(r, e) for r, e, _ in rows.values() if e["status"] == s] for s in STATUS}
    now, own = _score(rows, ads_read, {}), _score(rows, ads_read, {"hidden": 1.0, "listed": 1.0})
    top = _score(rows, ads_read, {"hidden": 1.0, "listed": 1.0, "unknown": 1.0})
    done, today = asked(P), dt.date.today().isoformat()
    out = [f"# CV gap review: {(P.cv.get('meta') or {}).get('name')}, {P.target_role}" + (f" ({P.variant})" if P.variant else ""), "",
           f"{today} · against `{f.name}`" + (f", {ads_read} ads read" if ads_read else "") + (" (counted from search excerpts: a floor)" if fm.get("evidence") == "excerpts" else ""), "",
           f"- Now: **{now:.0f}%** of what the ads ask for, by weight", f"- With your own material: **{own:.0f}%**", f"- If every open question is a yes: **{top:.0f}%**", "",
           "A guide for this list of requirements, judged by meaning by Claude. It is not a score any employer uses."]
    last = fit.get("history") or []
    names = sorted(rows)
    if last and last[-1].get("list") == len(names) and last[-1]["now"] != round(now):
        out.append(f"\nLast time ({last[-1]['date']}): {last[-1]['now']}%.")
    if changed:
        out.append("\n⚠ The CV changed since this was judged. The quotes still hold, but look again at everything that isn't `shown`.")
    say = {"shown": "Shown on the CV", "partly": "Partly there", "listed": "Listed, not shown in use", "hidden": "In your papers, not on the CV", "unknown": "Not known yet", "declined": "You said you don't have it"}
    out += ["", "## Requirements", ""]
    for s in STATUS:
        out.append(f"- **{say[s]}** ({len(by[s])}): " + (", ".join(str(r["name"]) for r, _ in by[s]) or "none"))
    fixes, questions = [], []
    for s in ("hidden", "partly", "listed", "unknown", "declined"):
        for r, e in by[s]:
            w, freq = _weight(r, ads_read), f"{r['ads']}/{ads_read} ads" if r.get("ads") and ads_read else ""
            why = ", ".join(x for x in (freq, "must-have" if r.get("must") else "") if x)
            fix = str(e.get("fix") or "").strip()
            text = {"hidden": fix or f"add it to the job it belongs to: {_clip(str(e.get('quote')), 110)!r}", "partly": f"{e.get('missing')}" + (f". {fix}" if fix else ". Say exactly what you have, no more"),
                    "listed": fix or "show it in a bullet: where you used it and what came of it", "unknown": "ask",
                    "declined": "keep it off, and lead with your closest real strengths. It may come up at interview"}[s]
            i = qid(str(r["name"]))
            if e.get("question") and s != "declined":
                a = done.get(i)
                if a and a["answer"] in ("no", "skip"):
                    text = f"{'skipped' if a['answer'] == 'skip' else 'answered'} on {a['date']}: not asked again" if s == "unknown" else text
                else:
                    questions.append((w, i, str(r["name"]), str(e["question"]), True))
                    text = f"question {i}" if s == "unknown" else f"{text} (question {i})"
            fixes.append((w, f"{_priority(w)} · **{r['name']}**{f' ({why})' if why else ''}: {text}"))
    for n in fit.get("notes") or []:
        if not isinstance(n, dict) or not n.get("problem"):
            continue
        i, a = qid(f"{n.get('area')} {n['problem']}"), None
        text = str(n.get("fix") or "")
        if n.get("question"):
            a = done.get(i)
            if not a or a["answer"] == "yes":
                questions.append((0.5, i, str(n["problem"]), str(n["question"]), False))
                text += f" (question {i})"
        fixes.append((0.55, f"{n.get('area', 'Note')} · {n['problem']}" + (f": {text}" if text.strip() else "")))
    out += ["", "## What to change, most important first", ""] + ([f"{k}. {t}" for k, (_, t) in enumerate(sorted(fixes, key=lambda x: -x[0]), 1)] or ["Nothing: the CV shows everything these ads ask for."])
    seen, qs = set(), []
    for w, i, about, q, is_req in sorted(questions, key=lambda x: -x[0]):
        if i not in seen and not (i in done and done[i]["answer"] == "yes" and is_req and rows[about][1]["status"] != "unknown"):
            seen.add(i)
            qs.append((i, about, q, is_req))
    out += ["", "## Questions", ""]
    out += ([f"- `{i}` {q}" for i, _, q, _ in qs[:5]] + ([f"\n{len(qs) - 5} more, less important: ask only if they want to go on."] if len(qs) > 5 else [])) or ["None open."]
    if qs:
        out.append(f"\nLog each answer: `cvb.py answer {P.slug} <id> yes \"their words\"` · `… <id> no` · `… <id> skip`. An answered question doesn't come back.")
    dest = P.dir / "output" / (f"gaps-{P.variant}.md" if P.variant else "gaps.md")
    dest.parent.mkdir(exist_ok=True)
    text = "\n".join(out) + "\n"
    dest.write_text(text, encoding="utf-8")
    (P.dir / "output" / "questions.yaml").write_text(yaml.safe_dump({i: {"about": about, "question": q, "requirement": is_req} for i, about, q, is_req in qs}, sort_keys=False, allow_unicode=True, width=110),
                                                      encoding="utf-8")
    if not last or last[-1].get("now") != round(now) or last[-1].get("list") != len(names):
        fit["history"] = [*last, {"date": today, "now": round(now), "list": len(names)}][-10:]
    file.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110), encoding="utf-8")
    print(text + f"\nSaved: {dest}")
    return 0
