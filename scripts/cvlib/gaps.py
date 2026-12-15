"""CV gap review: where this CV falls short of what employers for the target role ask for, and how to fix
each gap *on the CV* with true facts.

Input: a market file — the role research cache or a saved job ad — whose front matter lists what employers ask for:

    requirements:                       # preferred: counted from real ads
      - {name: SQL, kind: skill, ads: 9, must: true}
      - {name: Power BI, kind: tool, ads: 6, also: [PowerBI]}
      - {name: 5+ years of experience, kind: years, years: 5, ads: 7}
      - {name: Bachelor's degree, kind: education, ads: 6, also: [BSc, BA, degree]}
      - {name: PL-300, kind: certification, ads: 2, also: [Power BI Data Analyst Associate]}
    ads_read: 10
    title_variants: [Data Analyst, BI Analyst]
    expects: [portfolio, certifications]
    keywords: [...]                     # used when there is no requirements list

Each requirement gets one status:
  proven     shown in a bullet, project, degree or certificate: the strongest signal
  listed     only in the skills list, headline or summary: recruiters trust it less → PROVE it in a bullet
  hidden     the person's own sources mention it, the CV doesn't → ADD it (read the passage first)
  unknown    nothing says either way → ASK the person; never add it on a guess
  declined   the person said they don't have it (`excluded_keywords`) → not fixable on the CV; lead with strengths

Gaps never go on the CV by themselves: every fix is either the person's own material or their answer.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

from . import data
from .checks import DATE_RE, ORDER, has_number, strong_opening, visible
from .match import STOP, asked_lines, evidence_text, front_matter, own_sources, resolve
from .match import has as _has

HARD = {"skill", "tool", "keyword", "domain", "method"}
SENIOR = re.compile(r"\b(senior|sr\.?|lead|principal|staff|head|manager|director|chief|vp|architect)\b", re.I)
LEAD_VERBS = re.compile(r"\b(led|lead|leads|managed|manage|mentored|mentor|coached|coach|hired|supervised|"
                        r"owned|own|owns|directed|headed|trained|built and led|line[- ]managed)\b", re.I)
PEOPLE_NUM = re.compile(r"\b\d+\+?\s*(?:-|–|to)?\s*\d*\s*(people|engineers|analysts|staff|reports|members|"
                        r"developers|nurses|teachers|students|colleagues|direct reports|team|stakeholders|clients|"
                        r"departments|teams|countries|sites|branches)|\b(team|group|squad) of \d+", re.I)
YEARS_WORDS = r"(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty)\+?\s*(full\s+)?years?"
MONEY = re.compile(r"[£$€¥]|\b(usd|gbp|eur|egp|aed|sar|qar|kwd|inr)\b|\b\d+(\.\d+)?\s*(k|m|bn|million|billion)\b",
                   re.I)
PCT = re.compile(r"\d\s*%|\bper ?cent\b", re.I)
TIME = re.compile(r"\b\d+\+?\s*(hours?|days?|weeks?|months?|minutes?)\b", re.I)
DUTY_OPENERS = ("responsible for", "duties included", "tasked with", "helped with", "worked on", "involved in",
                "assisted with", "participated in")

EXPECT_MAP = {   # what employers in the field expect to see → how the CV shows it
    "portfolio": ("a portfolio or website link", lambda cv, st: bool((cv.get("meta") or {}).get("website"))),
    "website": ("a website link", lambda cv, st: bool((cv.get("meta") or {}).get("website"))),
    "github": ("a GitHub link", lambda cv, st: "github" in str((cv.get("meta") or {}).get("website", "")).casefold()),
    "linkedin": ("a LinkedIn link", lambda cv, st: bool((cv.get("meta") or {}).get("linkedin"))),
    "certifications": ("a certifications section", lambda cv, st: bool(cv.get("certifications")) and visible(st, "certifications")),
    "projects": ("a projects section", lambda cv, st: bool(cv.get("projects")) and visible(st, "projects")),
    "publications": ("publications", lambda cv, st: bool(cv.get("publications")) and visible(st, "publications")),
    "awards": ("awards", lambda cv, st: bool(cv.get("awards")) and visible(st, "awards")),
    "volunteering": ("volunteering", lambda cv, st: bool(cv.get("volunteering")) and visible(st, "volunteering")),
    "languages": ("languages", lambda cv, st: bool(cv.get("languages")) and visible(st, "languages")),
    "licence": ("a professional licence or registration",
                lambda cv, st: bool(re.search(r"licen[cs]|registered|registration|chartered",
                                              str(cv.get("certifications", "")) + str(cv.get("additional", "")), re.I))),
}
EXPECT_MAP["license"] = EXPECT_MAP["licence"]
EXPECT_Q = {
    "portfolio": "CVs for this role often link to a portfolio or personal site. Do you have one (or work you could show)?",
    "github": "CVs for this role often link to GitHub. Do you have a GitHub profile with work you're happy to show?",
    "certifications": "Do you hold any certificates, licences or completed courses relevant to this role?",
    "projects": "Have you done any projects (work, study or personal) that show the skills this role asks for?",
    "publications": "Have you published anything (papers, articles, talks) relevant to this role?",
    "licence": "Does this role need a professional licence or registration, and do you hold it?",
    "license": "Does this role need a professional licence or registration, and do you hold it?",
    "languages": "Which languages do you speak, and at what level?",
    "volunteering": "Have you done any volunteering relevant to this role?",
    "awards": "Have you received any awards, prizes or formal recognition at work or in study?",
}


def _texts(P: data.Person) -> dict[str, str]:
    cv, st = P.cv, P.style
    proof, papers = [], []       # papers: degrees and certificates, proof only for education/certification asks
    for sec in ("experience", "volunteering", "projects"):
        if sec == "experience" or visible(st, sec):
            for e in cv.get(sec) or []:
                proof += [b.get("text", "") for b in e.get("bullets") or []]
                proof += [e.get("name", "")] if sec == "projects" else []
    if cv.get("experience_earlier"):
        proof.append(cv["experience_earlier"].get("text", ""))
    if visible(st, "education"):
        for e in cv.get("education") or []:
            papers += [e.get("degree", ""), e.get("details", "")]
            proof += [b.get("text", "") for b in e.get("bullets") or []]
    if visible(st, "certifications"):
        papers += [f"{c.get('name', '')} {c.get('issuer', '')}" for c in cv.get("certifications") or []]
    for sec in ("awards", "publications"):
        if visible(st, sec):
            proof += [a.get("text", "") for a in cv.get(sec) or []]
    meta = cv.get("meta") or {}
    listed = [meta.get("headline", "")]
    if visible(st, "summary"):
        listed.append((cv.get("summary") or {}).get("text", ""))
    if visible(st, "skills"):
        listed += [f"{s.get('group', '')}: {s.get('items', '')}" for s in cv.get("skills") or []]
    if visible(st, "languages"):
        listed.append((cv.get("languages") or {}).get("text", ""))
    if visible(st, "additional"):
        listed += [a.get("text", "") for a in cv.get("additional") or []]
    return {"proof": " \n".join(map(str, proof)), "papers": " \n".join(map(str, papers)),
            "listed": " \n".join(map(str, listed))}


def lstem(w: str) -> str:
    """Light stemmer for proof matching: plurals and -ing/-ed/-ship only (medication ≠ medical, mentoring = mentor)."""
    w = w.casefold()
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith(("sses", "xes", "zes", "ches", "shes")):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for suf in ("ship", "ing", "ed"):
        if len(w) - len(suf) >= 4 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    return w[:-1] if len(w) > 4 and w.endswith("e") else w


TOK = r"[A-Za-z][A-Za-z0-9+#.]*[A-Za-z0-9+#]|[A-Za-z]"


def segments(text: str) -> list[str]:
    """Bullets, lines and sentences: proof must sit inside one of them, not be stitched across the CV."""
    return [x for x in re.split(r"\n+|(?<=[.!?;|])\s+", text) if x.strip()]


def _close(seg_toks: list[str], kw: list[str]) -> bool:
    need = set(kw)
    span = len(kw) + 3
    for i, t in enumerate(seg_toks):
        if t in need and need <= set(seg_toks[i:i + span]):
            return True
    return False


# Tool names that are also everyday words: only the capitalised form counts ("Word", not "word for word").
AMBIGUOUS = {"word", "excel", "access", "outlook", "teams", "go", "r", "c", "swift", "rust", "spark", "slack", "notion",
             "sheets", "drive", "looker", "monday", "asana", "oracle", "sage", "sap", "chef", "puppet", "node", "react",
             "express", "flask", "spring", "unity", "sketch", "motion", "craft", "segment", "lean"}


def has(hay: str, kw: str) -> bool:
    if kw.casefold() in AMBIGUOUS and kw[:1].isupper():
        return re.search(r"(?<![A-Za-z])" + re.escape(kw) + r"(?![A-Za-z])", hay) is not None
    return _has(hay, kw)


GENERIC = {"certificate", "certification", "qualification", "course", "degree", "diploma", "training", "professional",
           "management", "short", "level", "relevant", "equivalent", "similar", "award", "practice", "advanced"}


def _possible(papers: list[str], names: list[str]) -> str | None:
    """A degree or certificate on the CV that shares a telling word with the ask: confirm, don't assume."""
    want = {lstem(t) for n in names for t in re.findall(TOK, n)
            if len(t) > 4 and t.casefold() not in GENERIC and t.casefold() not in STOP}
    for p in papers:
        if want & {lstem(t) for t in re.findall(TOK, p)}:
            return p.strip()
    return None


LEVELS = [(6, r"native|mother tongue|bilingual|\bC2\b"), (5, r"fluent|full professional|\bC1\b|proficient"),
          (4, r"\bB2\b|professional working|upper.intermediate|working"), (3, r"\bB1\b|intermediate|conversational"),
          (2, r"\bA2\b|basic|elementary"), (1, r"\bA1\b|beginner")]


def _level(text: str) -> int | None:
    for n, pat in LEVELS:
        if re.search(pat, text, re.I):
            return n
    return None


def _match(segs: list[str], names: list[str]) -> str | None:
    """'exact' (the phrase itself), 'close' (all its words near each other in one sentence), or None."""
    for n in names:
        if any(has(s, n) for s in segs):
            return "exact"
    for n in names:
        if n.casefold() in AMBIGUOUS:
            continue
        kw = [lstem(t) for t in re.findall(TOK, n) if t.casefold() not in STOP]
        if kw and any(_close([lstem(t) for t in re.findall(TOK, s)], kw) for s in segs):
            return "close"
    return None


def _found(text: str, names: list[str]) -> bool:
    return _match(segments(text), names) is not None


def _snippet(files: list[Path], names: list[str]) -> str | None:
    for f in files:
        t = evidence_text(f)
        for sent in re.split(r"(?<=[.!?])\s+|\n+", t):
            if any(has(sent, n) for n in names) and len(re.findall(r"[,;]", sent)) < 3 \
                    and not re.match(r"\W*skills\b", sent, re.I):   # a skills list is not proof of use
                s = re.sub(r"\s+", " ", sent).strip()
                return f"{f.name}: \"{s[:170]}{'…' if len(s) > 170 else ''}\""
    return None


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


def role_years(cv: dict, terms: list[str]) -> int:
    """Years in roles whose title contains one of the terms (for '2+ years as X' requirements)."""
    months = 0
    for e in cv.get("experience") or []:
        for r in data.roles(e):
            if any(t.casefold() in str(r.get("title", "")).casefold() for t in terms):
                a, b = _ym(r.get("start")), _ym(r.get("end"), end=True)
                if a and b:
                    months += _months(a, b) + 1
    return months // 12


def career_years(cv: dict) -> int:
    starts = [_ym(r.get("start")) for e in cv.get("experience") or [] for r in data.roles(e)]
    starts = [s for s in starts if s]
    early = re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", str((cv.get("experience_earlier") or {}).get("text", "")))
    if early:
        starts.append((int(min(early)), 1))
    if not starts:
        return 0
    t = dt.date.today()
    return _months(min(starts), (t.year, t.month)) // 12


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
    return probs


def _clip(t: str, n: int = 90) -> str:
    t = re.sub(r"\s+", " ", t.replace("*", "")).strip()
    return t if len(t) <= n else t[: t.rfind(" ", 0, n)].rstrip(",;:") + " …"


def pri_of(w: float, r: dict) -> str:
    return _priority(w, bool(r.get("must")))


def _weight(r: dict, ads_read: int | None) -> float:
    ads = r.get("ads")
    share = min(1.0, ads / ads_read) if ads and ads_read else 0.5
    w = share * (2.0 if r.get("must") else 1.0)
    return w * (0.5 if r.get("kind") == "soft" else 1.0)


def _priority(w: float, must: bool) -> str:
    # `must` already doubles the weight, so a must-have is HIGH from 30% of the ads; one stray ad isn't
    return "HIGH" if w >= 0.6 else "MEDIUM" if w >= 0.3 else "LOW"


def review(P: data.Person, market: Path) -> dict:
    fm = front_matter(market)
    reqs = fm.get("requirements") or [{"name": str(k), "kind": "keyword"} for k in fm.get("keywords") or []]
    ads_read = fm.get("ads_read")
    T = _texts(P)
    proof_seg, listed_seg, paper_seg = segments(T["proof"]), segments(T["listed"]), segments(T["papers"])
    asked = asked_lines(P.dir / "sources" / "answers.md")
    files = own_sources(P)
    src_text = "\n".join(evidence_text(f) for f in files)
    src_seg = segments(src_text)
    excluded = {str(k).casefold() for k in P.profile.get("excluded_keywords") or []}
    cv = P.cv
    gaps, rows = [], []
    pend: dict[str, list] = {"PROVE": [], "ASK": [], "LEAD": []}
    yrs = career_years(cv)
    exact_proven: list = []

    for r in reqs:
        r = dict(r) if isinstance(r, dict) else {"name": str(r), "kind": "keyword"}
        name = str(r.get("name", "")).strip()
        if not name:
            continue
        kind = str(r.get("kind", "keyword")).casefold()
        names = [name] + [str(a) for a in r.get("also") or []]
        w = _weight(r, ads_read)
        freq = f"{r['ads']}/{ads_read} ads" if r.get("ads") and ads_read else (f"{r['ads']} ads" if r.get("ads") else "")
        why = ", ".join(x for x in (freq, "must-have" if r.get("must") else "") if x)
        if kind == "years":
            need = int(r.get("years") or (re.findall(r"\d+", name) or [0])[0])
            summ = (cv.get("summary") or {}).get("text", "")
            have = role_years(cv, [str(t) for t in r["in_roles"]]) if r.get("in_roles") else yrs
            if r.get("in_roles"):
                terms = [str(t) for t in r["in_roles"]]
                literal = [t for t in terms if t.casefold() in name.casefold()]
                stated = role_years(cv, literal) >= need if literal else False
                confirmed = any(has(src_text, t) for t in literal) or (not literal and len(terms) == 1
                                                                       and terms[0].casefold() in name.casefold())
                if have >= need and (stated or confirmed):
                    status = "proven"
                elif have >= need:                 # only a similar title matches: never credit it on a guess
                    proxy = ", ".join(t for t in terms if t not in literal)
                    status = "skipped" if _match(asked["skipped"], names + literal) else "unknown"
                    if status == "unknown":
                        gaps.append(dict(pri=_priority(w, bool(r.get("must"))), w=w, area="Experience level", what=name,
                                         why=why, fix="ASK",
                                         how=f"The CV shows {have} years as {proxy}; whether that meets \"{name}\" is an "
                                             "assumption. Ask, log the answer, and say the level on the CV if they confirm.",
                                         question=f"The ads ask for {name}. Does your time as {proxy} count as that? "
                                                  "Yes · No · Skip"))
                else:
                    status = "unknown"
                    gaps.append(dict(pri=_priority(w, bool(r.get("must"))), w=w, area="Experience level", what=name,
                                     why=why, fix="ASK",
                                     how=f"Roles titled {', '.join(map(str, r['in_roles']))} add up to about {have} years. "
                                         "Ask whether a role is missing or mis-titled; never stretch dates. If not, "
                                         "lead with the closest real experience (acting up, covering, deputising).",
                                     question=f"The ads ask for {name}. Your CV shows about {have} years in such roles. "
                                              "Is any relevant role or acting-up period missing? Yes — I'll add it · No · Skip"))
                rows.append((name, kind, status, w))
                continue
            if yrs >= need:
                status = "proven" if re.search(YEARS_WORDS, summ, re.I) else "listed"
                if status == "listed":
                    gaps.append(dict(pri=_priority(w, bool(r.get("must"))), w=w, area="Experience level", what=name,
                                     why=why, fix="REWORD",
                                     how=f"Your job dates support {yrs} years. Say \"{need}+ years\" (or {yrs}+) in the "
                                         "summary and register it in numbers: with from_dates: true."))
            else:
                status = "unknown"
                gaps.append(dict(pri=_priority(w, bool(r.get("must"))), w=w, area="Experience level", what=name,
                                 why=why, fix="ASK",
                                 how=f"Your job dates show {yrs} years. Ask whether earlier relevant work is missing "
                                     "(internships, freelance, part-time, volunteering) and add it only if real. "
                                     "If not, don't stretch dates: lead the summary with depth and results instead.",
                                 question=f"The ads ask for {name}; your CV dates show about {yrs} years. Is there earlier "
                                          "relevant work not on the CV yet (internship, freelance, part-time, volunteering)?"))
            rows.append((name, kind, status, w))
            continue

        hit = None
        if name.casefold() in excluded:            # the requirement itself, not its variants
            status = "declined"
        elif kind == "language":
            lang = (cv.get("languages") or {}).get("text", "") if visible(P.style, "languages") else ""
            bare = re.sub(r"(?i)\b(native|fluent|fluency|proficient|working|basic|business|professional|good|level|in|"
                          r"[ABC][12])\b", " ", name).strip(" -()")          # "fluent Dutch" → Dutch, wanted level: fluent
            names = names + ([bare] if bare and bare.casefold() != name.casefold() else [])
            parts = [x for x in re.split(r"[,;·|\n]", lang) if _found(x, names)]
            status = "proven" if parts else ("hidden" if _match(src_seg, names) else "unknown")
            want_l, have_l = _level(str(r.get("level") or name)), _level(" ".join(parts))
            if parts and want_l and have_l and have_l < want_l:
                status = "short"
                gaps.append(dict(pri=pri_of(w, r), w=w * 0.3, area="Languages", what=f"{name}: below the level asked",
                                 why=why, fix="LEAD",
                                 how=f"The ads want {r.get('level') or name}; the CV says \"{parts[0].strip()}\". Keep the true level "
                                     "on the CV; never round it up."))
                rows.append((name, kind, status, w))
                continue
        elif kind in PAPER_KINDS and (hit := _match(proof_seg + paper_seg, names)):
            status = "proven"
        elif hit := _match(proof_seg, names):
            status = "proven"
        elif hit := _match(listed_seg + paper_seg, names):
            status = "listed"                      # a certificate shows study, not use at work
        elif hit := _match(src_seg, names):
            status = "hidden"
        else:
            status = "unknown"
        if status in ("unknown", "hidden") and _match(asked["no"], [name]):
            status = "declined"
        elif status == "unknown" and _match(asked["skipped"], names):
            status = "skipped"
        via = ""
        if status == "proven" and kind not in PAPER_KINDS and not _match(proof_seg, [name]):
            via = next((n for n in names[1:] if _match(proof_seg, [n])), "")
        rows.append((name + (f" (via \"{via}\")" if via else ""), kind, status, w))
        if status == "skipped":
            continue
        if status == "proven" and hit == "exact":
            exact_proven.append((w, name, names))
        pri = _priority(w, bool(r.get("must")))
        area = {"certification": "Certifications", "licence": "Certifications", "license": "Certifications",
                "education": "Education", "soft": "Soft skills", "language": "Languages",
                "domain": "Industry knowledge"}.get(kind, "Skills and tools")
        snip = _snippet(files, names) if status in ("listed", "hidden") else None
        if kind == "language" and status != "proven":
            gaps.append(dict(pri=pri, w=w, area=area, what=name, why=why, fix="ADD" if status == "hidden" else "ASK",
                             how="Show it in the languages section with a level (native, fluent, CEFR B2…), only as "
                                 "the person states it.",
                             question=None if status == "hidden" else
                             f"{freq[0].upper() + freq[1:] if freq else 'The ads'} ask for {name}. What's your level? Native · Fluent · Working (B2) · "
                             "Basic · None"))
            continue
        if status == "listed" and kind != "soft":
            pend["PROVE"].append(dict(pri=pri, w=w * 0.5, area=area, what=name, why=why, fix="PROVE", snip=snip,
                             how=("Listed but never shown in a bullet. Show where it was used and what came of it. "
                                  + (f"Your material says {snip}" if snip else "Ask where they used it and the result.")),
                             question=None if snip else
                             f"Your CV lists {name}, but no bullet shows it in use. In which job did you use it most, and "
                             "what came of it? Give an example · It's minor, leave it in skills · Skip"))
        elif status == "hidden":
            gaps.append(dict(pri=pri, w=w, area=area, what=name, why=why, fix="ADD",
                             how=f"Your own material mentions it but the CV doesn't. Read the passage, then add it "
                                 f"(skills list and, better, a bullet). {snip or ''}".strip()))
        elif status == "unknown":
            poss = _possible(paper_seg, names) if kind in PAPER_KINDS else None
            if poss:
                q = f"The ads ask for {name}. Does your \"{_clip(poss, 70)}\" count as that? Yes · No · Skip"
            elif kind == "certification":
                q = (f"{('In ' + freq) if freq else 'Many ads'}, employers ask for {name}. Do you hold it? Yes · "
                     "Studying for it (give the expected month) · No · Skip")
            elif kind in ("licence", "license"):
                q = f"The ads ask for {name}. Do you hold it? Yes · No · Skip"
            elif kind == "education":
                q = f"The ads ask for {name}. Does your education include it? Yes · No · Skip"
            elif kind == "soft":
                q = (f"The ads ask for {name}. Is there one moment at work that shows it, and what came of it? "
                     "Give an example · Skip")
            else:
                q = f"The ads ask for {name}. Have you used it in real work? Yes (I'll give an example) · No · Skip"
            (pend["ASK"] if kind in HARD and pri != "HIGH" else gaps).append(dict(pri=pri, w=w, area=area, what=name, why=why, fix="ASK",
                             how="Nothing in the CV or your material shows it. Ask; add it only after a yes with an "
                                 "example. A \"no\" goes in excluded_keywords so it isn't suggested again.",
                             question=q))
        elif status == "declined":
            pend["LEAD"].append(dict(pri=pri, w=w * 0.3, area=area, what=name, why=why, fix="LEAD",
                             how="You said you don't have it, so it stays off the CV. Lead with the closest real "
                                 "strengths instead; if most ads make it a must-have, expect it to come up."))

    # Many items of one kind read better as one entry (and one multi-select question) than as a wall of lines.
    order_p = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    for fix, items in pend.items():
        if len(items) < 3:
            gaps.extend(items)
            continue
        names = [g["what"] for g in sorted(items, key=lambda g: -g["w"])]
        top = min(items, key=lambda g: order_p[g["pri"]])["pri"]
        w = max(g["w"] for g in items)
        joined = ", ".join(names)
        if fix == "PROVE":
            snips = list(dict.fromkeys(g["snip"] for g in items if g.get("snip")))[:3]
            gaps.append(dict(pri=top, w=w, area="Skills and tools", fix="PROVE",
                             what=f"{len(names)} skills are listed but never shown in a bullet: {joined}",
                             why="recruiters trust a skill shown in work far more than one in a list",
                             how="Weave the most-asked ones into bullets where they were really used (one or two per "
                                 "bullet, with the result). " + (("Your material: " + " | ".join(snips)) if snips else ""),
                             question=f"Your CV lists {joined} without showing them in use. Which 2–3 did you use most "
                                      "at work? (multi-select; then one example each) · None, leave them in skills"))
        elif fix == "ASK":
            gaps.append(dict(pri=top, w=w, area="Skills and tools", fix="ASK",
                             what=f"{len(names)} asked-for skills not known yet: {joined}",
                             why="the ads ask for them; nothing in the CV or material says either way",
                             how="Ask one multi-select question. Each one picked needs a short example before it goes "
                                 "on the CV. Then ask about the ones not picked in one line (\"So none of X, Y? No · "
                                 "Some, I'll say which\"); only an explicit no goes in excluded_keywords.",
                             question=f"Which of these have you used in real work (job, study or projects)? "
                                      f"{' · '.join(names)} · None of these"))
        else:
            gaps.append(dict(pri="LOW" if top != "HIGH" else "MEDIUM", w=w * 0.5, area="Skills and tools", fix="LEAD",
                             what=f"Not on the CV because you don't have them: {joined}",
                             why="asked for in the ads",
                             how="They stay off. Lead with the nearest real strengths in the summary and skills; expect "
                                 "the most-asked ones to come up at interview."))

    # ── job title and summary positioning (ATS title match) ───────────────────────────────────────────────
    meta = cv.get("meta") or {}
    titles = [P.target_role] + [str(t) for t in fm.get("title_variants") or []]
    if titles[0] != "CV" and not _found(meta.get("headline", ""), titles):
        summ0 = (cv.get("summary") or {}).get("text", "")
        if _found(summ0, titles):
            gaps.append(dict(pri="LOW", w=0.3, area="Positioning", what="Headline shows another title; the summary names the target",
                             why="fine for a step up; the headline is still the strongest place for the title", fix="REWORD",
                             how="Optional: keep the real title and add the target area after a bar (\"Senior Staff Nurse | "
                                 "Ward leadership\"). Never put a title they haven't held as if it were theirs."))
        else:
            gaps.append(dict(pri="HIGH", w=1.0, area="Positioning", what="Neither headline nor summary names the target role",
                             why="ATS and recruiters match on the job title first", fix="REWORD",
                             how=f"Use the ads' wording (\"{titles[0]}\" or {', '.join(titles[1:3]) or 'a close variant'}). "
                                 "If they already hold that title, put it in the headline. If it's a step up, keep the "
                                 "real title in the headline and name the target in the summary's first line (see "
                                 "writing-rules.md, Step-up targets)."))
    proven_top = sorted(exact_proven, key=lambda x: -x[0])[:6]
    summ = (cv.get("summary") or {}).get("text", "")
    in_summ = [n for _, n, ns in proven_top if _found(summ, ns)]
    missing_summ = [n for _, n, _ in proven_top if n not in in_summ]
    proven_top = [n for _, n, _ in proven_top]
    if summ and proven_top and len(in_summ) < min(2, len(proven_top)):
        gaps.append(dict(pri="MEDIUM", w=0.6, area="Positioning", what="Summary misses the top requirements",
                         why="the summary is read first; it should answer the ad's top asks",
                         fix="REWORD", how=f"Work one or two of these into the summary, in plain words: {', '.join(missing_summ[:4])}"
                         + (f" (already there: {', '.join(in_summ)})." if in_summ else ".")))
    if not summ and visible(P.style, "summary"):
        gaps.append(dict(pri="MEDIUM", w=0.6, area="Positioning", what="No summary", why="recruiters skim the top third",
                         fix="REWORD", how="Write a 2–4 line summary led by the target role and the top proven strengths."))

    # ── impact: numbers, duty-style bullets, thin roles (most recent two employers) ─────────────────────────
    exp = cv.get("experience") or []
    for i, e in enumerate(exp[:2]):
        bl = e.get("bullets") or []
        plain = [b["text"] for b in bl if not has_number(b.get("text", ""))
                 and not re.search(r"\breport(s|ed|ing)? (in)?to\b|\bpresent(s|ed)? (monthly |quarterly )?to\b",
                                   b.get("text", ""), re.I)]     # reporting lines can't take a number
        duty = [b["text"] for b in bl if b.get("text", "").strip("* ").casefold().startswith(DUTY_OPENERS)
                or not (strong_opening(b.get("text", "").strip("* ").split(" ")[0] if b.get("text") else "")
                        or b.get("text", "").strip("* ").casefold().startswith("in charge of"))]
        where = e.get("company", "?")
        want = 4 if i == 0 else 2
        if len(bl) < want:
            gaps.append(dict(pri="HIGH" if i == 0 and len(bl) < 3 else "MEDIUM", w=0.8 if i == 0 else 0.4, area="Impact",
                             what=f"{where}: " + (f"only {len(bl)} bullet(s)" if bl else "no bullets yet"), why="the most recent roles carry the CV",
                             fix="ASK", how="Run 2–3 discovery questions (scale, time saved, money, people, quality) "
                                            "for this role and add what they confirm.",
                             question=f"At {where}, which of these can you give 1–2 results for? (multi-select) Scale "
                                      "(how many) · Time saved · Money · People led or trained · Quality or safety · Skip"))
        if plain:
            gaps.append(dict(pri="MEDIUM", w=0.5 if i == 0 else 0.3, area="Impact",
                             what=f"{where}: {len(plain)} of {len(bl)} bullet(s) have no number",
                             why="numbers are what make a bullet credible and comparable",
                             fix="ASK", how="Ask one discovery question per bullet, fitted to what it describes "
                                            "(scale, time, money, people, quality), with ranges as options: "
                                            + " | ".join(f"\"{_clip(p, 70)}\"" for p in plain[:3]),
                             question=f"At {where}: \"{_clip(plain[0])}\" What changed because of it, and roughly by "
                                      "how much? A range · Not measured · Skip"))
        if duty:
            gaps.append(dict(pri="MEDIUM", w=0.35, area="Impact", what=f"{where}: {len(duty)} bullet(s) read as duties",
                             why="duty wording hides results", fix="REWORD",
                             how="Rewrite to start with a strong verb and put the result first, using only facts already "
                                 "in the bullet: " + " | ".join(f"\"{_clip(d, 60)}\"" for d in duty[:2])))

    # ── kinds of proof (what strong CVs in most fields show) ───────────────────────────────────────────────
    bullets = " ".join(b.get("text", "") for sec in ("experience", "projects") for e in cv.get(sec) or []
                       for b in e.get("bullets") or [])
    kinds = {"percentages": bool(PCT.search(bullets)), "money": bool(MONEY.search(bullets)),
             "time saved": bool(TIME.search(bullets)), "scale (counts)": bool(re.search(r"\b\d{2,}\b", bullets))}
    missing_kinds = [k for k, v in kinds.items() if not v]
    if bullets and len(missing_kinds) >= 2:
        gaps.append(dict(pri="LOW", w=0.25, area="Impact", what=f"No {', no '.join(missing_kinds)} in any bullet",
                         why="a mix of proof types reads as stronger impact",
                         fix="ASK", how="Use the discovery bank (money, time saved, scale) for the strongest bullets."))

    # ── seniority signals for senior / lead targets ─────────────────────────────────────────────────────────
    if SENIOR.search(P.target_role):
        recent = " ".join(b.get("text", "") for e in exp[:2] for b in e.get("bullets") or [])
        lead, people = bool(LEAD_VERBS.search(recent)), bool(PEOPLE_NUM.search(recent))
        if not (lead and people):
            missing = [x for x, ok in (("leading or mentoring people", lead), ("the size of a team or stakeholder group", people)) if not ok]
            gaps.append(dict(pri="HIGH", w=0.9, area="Seniority",
                             what=f"Senior target, but the last two roles don't show {' or '.join(missing)}",
                             why=f"\"{P.target_role}\" is screened for scope: people, ownership, budget, stakeholders",
                             fix="ASK", how="Ask the 'People' and 'Money' discovery questions for the last two roles; "
                                            "add only what they confirm.",
                             question="In your last two roles, did you lead, mentor or train anyone, or own a budget or "
                                      "a key stakeholder? Roughly how many people or how much?"))

    # ── timeline gaps ────────────────────────────────────────────────────────────────────────────────────────
    for a, b, m in timeline_gaps(cv):
        gaps.append(dict(pri="MEDIUM", w=0.5, area="Timeline", what=f"{m}-month gap ({a} – {b})",
                         why="unexplained gaps make recruiters guess", fix="ASK",
                         how="Ask what filled it. Options: a one-line entry with a neutral reason (national service, "
                             "study, relocation, family, health, a planned break), real freelance or volunteering "
                             "work, or leave it (fine for shorter gaps). Never invent an activity.",
                         question=f"Your CV shows about {m} months with nothing listed ({a} – {b}). How should it read? "
                                  "A one-line entry with the reason (e.g. national service, study, relocation, family) · "
                                  "freelance or volunteering I did · leave it as is"))

    # ── sections the field expects ───────────────────────────────────────────────────────────────────────────
    asked_certs = any(k == "certification" and s in ("unknown", "hidden") for _, k, s, _ in rows)
    for item in fm.get("expects") or []:
        key = str(item.get("item") if isinstance(item, dict) else item).strip()
        if key.casefold() == "certifications" and asked_certs:
            continue                                   # the certification requirements above already ask
        label, check = EXPECT_MAP.get(key.casefold(), (key, None))
        if check is None:
            gaps.append(dict(pri="LOW", w=0.2, area="Sections", what=f"Expected in this field: {key}",
                             why="from the research", fix="CHECK", how="Judge by hand whether the CV shows it."))
        elif key.casefold() in excluded or label.casefold() in excluded or \
                _match(asked["skipped"] + asked["no"], [key]):
            continue                                       # they chose to leave it off, or skipped the question
        elif not check(cv, P.style):
            links = {"portfolio": r"https?://|www\.", "website": r"https?://|www\.", "github": r"github\.com/\w",
                     "linkedin": r"linkedin\.com/in/\w"}
            pat = links.get(key.casefold())
            hint = bool(re.search(pat, src_text, re.I)) if pat else False    # a word mention isn't a link or a section
            gaps.append(dict(pri="MEDIUM", w=0.4, area="Sections", what=f"Missing: {label}",
                             why="common for this role in this region", fix="ADD" if hint else "ASK",
                             how=("Your material mentions it: add it." if hint else
                                  f"Ask whether they have {label}; add it only if they do."),
                             question=None if hint else EXPECT_Q.get(key.casefold(),
                                 f"CVs for this role usually show {label}. Do you have one to add?")))

    # ── what makes a CV stand out in this field (from the research; auto-checked when `also:` terms are given) ──
    standouts = []
    alltext = T["proof"] + " " + T["listed"]
    for item in fm.get("standouts") or []:
        label = str(item.get("item") if isinstance(item, dict) else item)
        terms = [str(t) for t in (item.get("also") or [])] if isinstance(item, dict) else []
        shown = bool(terms) and _found(alltext, terms)
        standouts.append((label, "shown" if shown else ("not shown" if terms else "judge by hand")))
        if terms and not shown:
            gaps.append(dict(pri="LOW", w=0.3, area="Stand out", what=label,
                             why="what strong CVs for this role tend to show", fix="ASK",
                             how="Ask whether they have something true that shows this; add it only if they do.",
                             question=f"Strong CVs for this role often show {label}. Do you have a true example? "
                                      "Give an example · No · Skip"))

    # ── score ─────────────────────────────────────────────────────────────────────────────────────────────────
    credit = {"proven": 1.0, "listed": 0.6, "short": 0.5, "hidden": 0.0, "unknown": 0.0, "declined": 0.0, "skipped": 0.0}
    total = sum(w for *_, w in rows) or 1.0
    now = sum(credit[s] * w for _, _, s, w in rows) / total
    own = sum((1.0 if s in ("proven", "hidden", "listed") else credit[s]) * w for _, _, s, w in rows) / total
    best = sum((credit[s] if s in ("declined", "skipped", "short") else 1.0) * w for _, _, s, w in rows) / total
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    gaps.sort(key=lambda g: (order[g["pri"]], -g["w"]))
    return dict(rows=rows, gaps=gaps, standouts=standouts, evidence=str(fm.get("evidence") or ""), fit_now=now, fit_own=own, fit_best=best, ads_read=ads_read,
                market=market, years=yrs, has_requirements=bool(fm.get("requirements")), ads_open=fm.get("ads_open"),
                fingerprint=hashlib.sha256(json.dumps([reqs, ads_read], sort_keys=True, default=str).encode()).hexdigest()[:10])


def render(P: data.Person, R: dict) -> str:
    L = [f"# CV gap review: {P.cv.get('meta', {}).get('name', P.slug)} · {P.target_role}"
         + (f" · {P.target_region}" if P.target_region else ""),
         "", f"Compared with: {R['market'].name}"
         + (f" ({R['ads_read']} job ads read)" if R["ads_read"] else "")
         + ("" if R["has_requirements"] else " — keywords only; add a `requirements:` list with ad counts for "
            "a ranked review"),
         f"Generated {dt.date.today().isoformat()}. A to-do list for the CV: nothing here is added without the "
         "person's own material or their yes.", "",
         "## Market fit (requirements weighted by how often the ads ask)",
         f"- Now: **{R['fit_now'] * 100:.0f}%** (shown in a bullet = full credit; only listed = partial)"
         + ((f" · last review {R['last'][0]}: {R['last'][1]}%" if R["last"][2] == R["fingerprint"] else
             " · the last review used a different requirements list, so its score isn't comparable") if R.get("last") else ""),
         f"- If everything already listed or in your material were shown in bullets: **{R['fit_own'] * 100:.0f}%**",
         f"- Ceiling if every open question is a yes: {R['fit_best'] * 100:.0f}% (declined and skipped items stay out)"]
    if R.get("ads_open") is not None and R["ads_read"] and R["ads_open"] < R["ads_read"]:
        L.append(f"- Caveat: {R['ads_open']} of the {R['ads_read']} ads were still open when read; the rest show what "
                 "employers asked for recently.")
    if R.get("evidence") and R["evidence"].casefold() != "full":
        L.append(f"- Caveat: the ad counts come from {R['evidence']} (some job boards block reading); "
                 "treat the counts as a floor.")
    L.append("")
    groups = {}
    for name, _kind, status, _w in R["rows"]:
        groups.setdefault(status, []).append(name)
    labels = [("proven", "Shown with proof"), ("listed", "Listed, not proven"), ("hidden", "In your material, not on the CV"),
              ("short", "Have it, below the level asked"), ("unknown", "Not known yet"),
              ("skipped", "Asked before, you skipped it (not asked again)"), ("declined", "You said you don't have it")]
    L.append("## Requirements")
    for k, lab in labels:
        if groups.get(k):
            L.append(f"- **{lab}** ({len(groups[k])}): {', '.join(groups[k])}")
    if R["standouts"]:
        L += ["", "## What stands out in this field"]
        L += [f"- {lab}: {st}" for lab, st in R["standouts"]]
    L += ["", "## Gaps, most important first", ""]
    fixes = {"ADD": "add from your material", "PROVE": "show it in a bullet", "ASK": "ask the person",
             "REWORD": "rewrite with facts already there", "LEAD": "not fixable on the CV; lead with strengths",
             "CHECK": "check by hand"}
    for g in R["gaps"]:
        for k in ("how", "question", "what"):
            if g.get(k):
                g[k] = g[k].replace("*", "")
    for i, g in enumerate(R["gaps"], 1):
        L.append(f"{i}. **[{g['pri']}] {g['area']}: {g['what']}**" + (f" ({g['why']})" if g.get("why") else ""))
        L.append(f"   - Fix ({g['fix']}: {fixes[g['fix']]}): {g['how']}")
        if g.get("question"):
            L.append(f"   - Question: {g['question']}")
    if not R["gaps"]:
        L.append("No gaps found against this file.")
    qs = [g for g in R["gaps"] if g.get("question")]
    if qs:
        L += ["", f"## Questions to ask ({len(qs)}, most important first; up to 4 per round)",
              "Starting points: reword them to fit the person and the conversation, and don't ask what the material "
              "already answers."]
        for n, g in enumerate(qs):
            if n % 4 == 0:
                L.append(f"- Round {n // 4 + 1}:")
            L.append(f"  {n + 1}. {g['question']}")
    return "\n".join(L) + "\n"


def gaps(person: str, market_file: str | None, variant: str | None) -> int:
    P = data.load(person, variant)
    if not market_file:
        jd = P.variant_data.get("job_description") or P.profile.get("job_description")
        market_file = jd
    if not market_file:
        print("✗ Give a market file: the role research (~/cv-data/_research/<role>__<region>.md) or a saved job ad.\n"
              "  Run research-status first; see references/gaps.md for the `requirements:` format.")
        return 2
    f = resolve(P, market_file)
    if not f.is_file():
        print(f"✗ {f} not found")
        return 2
    fm = front_matter(f)
    if not (fm.get("requirements") or fm.get("keywords")):
        print(f"✗ {f} has no `requirements:` or `keywords:` list in its front matter")
        return 2
    probs = validate(fm)
    if probs:
        print(f"✗ {f.name}: fix the requirements list first (nothing reviewed):")
        for p in probs:
            print(f"  - {p}")
        return 2
    out = P.dir / "output"
    hist = out / (f"gaps-history-{variant}.tsv" if variant else "gaps-history.tsv")
    last = None
    if hist.is_file():
        rows = [ln.split("\t") for ln in hist.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if rows:
            last = (rows[-1][0], rows[-1][2], rows[-1][5] if len(rows[-1]) > 5 else "")
    R = review(P, f)
    R["last"] = last
    text = render(P, R)
    out.mkdir(exist_ok=True)
    with hist.open("a", encoding="utf-8") as h:
        h.write(f"{dt.datetime.now().isoformat(timespec='minutes')}\t{f.name}\t{R['fit_now'] * 100:.0f}\t"
                f"{R['fit_own'] * 100:.0f}\t{R['fit_best'] * 100:.0f}\t{R['fingerprint']}\n")
    dest = out / (f"gaps-{variant}.md" if variant else "gaps.md")
    dest.write_text(text, encoding="utf-8")
    print(text)
    print(f"Saved: {dest}")
    return 0
