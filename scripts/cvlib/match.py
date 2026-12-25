"""Keyword coverage against a job description or the role research.

The keywords file (a job description saved under sources/, or a research cache file) has YAML
front matter with `keywords:` written in the posting's exact wording. Each keyword lands in:
  in CV                 already printed
  in CV, different wording   printed in another form (mentor ~ mentorship): consider the ad's exact wording
  supported, not in CV  the person's sources mention it: a candidate to add after reading the passage
  supported, different wording   a source mentions it in another form: read the passage before using it
  in CV, other form     the CV has "RLS" and the ad says "row-level security" (or the reverse): write both once
  gap                   none of its words are in their material: judge the meaning in the gap review, never add it on a guess
  excluded by person    declined on purpose (`excluded_keywords`): never suggest it
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from . import data


def front_matter(p: Path) -> dict:
    t = p.read_text(encoding="utf-8")
    t = re.sub(r"^<!--.*?-->\s*", "", t, flags=re.S)
    if not t.startswith("---"):
        return {}
    try:
        fm = yaml.safe_load(t.split("---", 2)[1])
    except yaml.YAMLError as e:
        if re.search(r"^(?:keywords|requirements)\s*:", t, re.M):              # a market file with a slip in it, not notes that happen to start with a line
            mark = getattr(e, "problem_mark", None)
            raise data.DataError(f"the front matter of {p.name} is not valid YAML" + (f" (line {mark.line + 2})" if mark else "") + f": {getattr(e, 'problem', e)}. Usually a missing bracket or quote") from None
        return {}
    return fm if isinstance(fm, dict) else {}


def has(hay: str, kw: str) -> bool:
    return re.search(r"(?<![A-Za-z])" + re.escape(kw.casefold()) + (r"s?" if len(kw) > 3 and kw[-1:].isalpha() and not kw.endswith("s") else "") + r"(?![A-Za-z])",
                     re.sub(r"\s+", " ", hay.casefold())) is not None


STOP = {"and", "or", "of", "the", "a", "an", "in", "for", "to", "with", "on", "at"}


def stem(w: str) -> str:
    """Tiny stemmer: plurals first, then common endings (mentorship → mentor, registered → regist)."""
    w = w.casefold()
    if len(w) > 4 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 4 and w.endswith(("sses", "xes", "zes", "ches", "shes")):
        w = w[:-2]
    elif len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        w = w[:-1]
    for suf in ("ationally", "ational", "ation", "ship", "ment", "ing", "ered", "er", "ied", "ed", "ion", "ive",
                "al", "ly"):
        if len(w) - len(suf) >= 4 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def stems(text: str) -> set[str]:
    return {stem(w) for w in re.findall(r"[A-Za-z][A-Za-z0-9+#.]*", text)}


def near(hay_stems: set[str], kw: str) -> bool:
    """Every meaningful word of the keyword appears in some form (mentor ~ mentorship, registered ~ registration)."""
    toks = [t for t in re.findall(r"[A-Za-z][A-Za-z0-9+#.]*", kw) if t.casefold() not in STOP]
    return bool(toks) and all(stem(t) in hay_stems for t in toks)


NOT_EVIDENCE = re.compile(r"^.*\[(?:skipped|skip|no|declined|open)\].*$"            # - [skipped] … / - [no] …
                          r"|^.*(?::|—|–|-)\s*\(?(?:skipped|not answered|declined)\)?\.?\s*$",  # "…: skipped"
                          re.I | re.M)


LOG_HEADER = re.compile(r"\A# Answers \(evidence log\).*?(?=^## |\Z)", re.S | re.M)   # the skeleton's own intro


def evidence_text(f: Path) -> str:
    """A source file's text minus logged non-answers ("- [skipped] …", "- [no] …") and the log's own intro."""
    t = f.read_text(encoding="utf-8", errors="ignore")
    if f.name == "answers.md" and re.search(r"^## ", t, re.M):
        t = LOG_HEADER.sub("", t)
    if f.name == "context.md":                       # the questions' own words are not the person's
        t = re.sub(r"\A.*?(?=^## |\Z)", "", t, flags=re.S | re.M)
        t = re.sub(r"^(\s*[-*]\s*)(?:\*\*)?(?:What it was|Who relied on it|What changed|Your part)\s*:?(?:\*\*)?\s*:?", r"\1", t, flags=re.I | re.M)
    return NOT_EVIDENCE.sub("", t)


def resolve(P, file: str) -> Path:
    f = Path(file).expanduser()
    if not f.is_absolute() and not f.exists():
        f = P.dir / file
    return f


def wanted_wording(f: Path) -> bool:
    """Job ads and research files describe what employers want: never evidence about the person."""
    if f.name.startswith(("jd-", "jd_")):
        return True
    fm = front_matter(f) if f.suffix.lower() in (".md", ".txt", ".yaml", ".yml") else {}
    return bool(fm.get("keywords") or fm.get("requirements"))


def own_sources(P) -> list[Path]:
    """The person's own material: the files cv.yaml cites, plus answers.md and context.md, minus job ads and research."""
    files = [P.dir / rel for rel in (P.cv.get("sources") or {}).values()]
    files += [P.dir / "sources" / "answers.md", P.dir / "context.md"]
    seen, out = set(), []
    for f in files:
        if f.is_file() and f.resolve() not in seen and not wanted_wording(f):
            seen.add(f.resolve())
            out.append(f)
    return out


ABBR = re.compile(r"^[A-Z][A-Za-z0-9&]{0,1}[A-Z0-9&]{0,5}s?$")
SMALL = {"of", "and", "the", "for", "to", "in", "on", "&", "a", "an", "with"}


def is_abbr(kw: str) -> bool:
    """RLS, KPIs, CI/CD, ETL, P&L: short forms, not ordinary words."""
    kw = kw.strip()
    return 2 <= len(kw.rstrip("s")) <= 6 and all(ABBR.match(p) and sum(c.isupper() for c in p) >= 2 for p in kw.split("/"))


# Short forms with one usual meaning on a CV. Guessing by first letters made "accurate invoices" out of AI.
SHORT = {k.strip(): v.strip() for k, v in (x.split("=") for x in """AI=artificial intelligence|ML=machine learning|NLP=natural language processing|LLM=large language model|RLS=row-level security
KPI=key performance indicator|OKR=objectives and key results|ETL=extract, transform, load|SQL=structured query language|BI=business intelligence|API=application programming interface
CI/CD=continuous integration and continuous delivery|QA=quality assurance|UX=user experience|UI=user interface|SEO=search engine optimisation|SEM=search engine marketing|PPC=pay-per-click
CRM=customer relationship management|ERP=enterprise resource planning|HR=human resources|PR=public relations|P&L=profit and loss|M&A=mergers and acquisitions|AML=anti-money laundering
KYC=know your customer|VAT=value added tax|IFRS=international financial reporting standards|GAAP=generally accepted accounting principles|AP=accounts payable|AR=accounts receivable
S&OP=sales and operations planning|WMS=warehouse management system|TMS=transport management system|GDPR=general data protection regulation|HSE=health, safety and environment
H&S=health and safety|HACCP=hazard analysis and critical control points|EHR=electronic health record|EMR=electronic medical record|ICU=intensive care unit|CBT=cognitive behavioural therapy
SEN=special educational needs|EAL=english as an additional language|CAD=computer-aided design|BIM=building information modelling|PLC=programmable logic controller|SLA=service level agreement
SOP=standard operating procedure|RFP=request for proposal|SME=small and medium-sized enterprises|B2B=business-to-business|B2C=business-to-consumer|ROI=return on investment
NPS=net promoter score|CSAT=customer satisfaction|A&E=accident and emergency|CPD=continuing professional development|IoT=internet of things|OOP=object-oriented programming
TDD=test-driven development|MFA=multi-factor authentication|SSO=single sign-on|IAM=identity and access management|FP&A=financial planning and analysis""".replace("\n", "|").split("|"))}


def _plain(s: str) -> str:
    return re.sub(r"[^a-z0-9&]+", " ", re.sub(r"(?<=\w)s\b", "", s.casefold().replace("isation", "ization").replace("behavioural", "behavioral").replace("modelling", "modeling"))).strip()


def ad_pairs(text: str) -> dict[str, str]:
    """Pairs the job ad itself gives: "row-level security (RLS)" and "RLS (row-level security)"."""
    out = {}
    for m in re.finditer(r"((?:[A-Za-z][\w'&/-]*[ ,]+){1,7})\(([A-Z][A-Za-z&/]{1,6})\)", text):
        words = re.findall(r"[A-Za-z][\w'&-]*", m[1])
        letters = m[2].rstrip("s").replace("/", "").replace("&", "")
        for n in range(1, len(words) + 1):                     # the shortest run before the bracket whose first letters spell it
            chunk = words[-n:]
            first = "".join(p[0] for w in chunk for p in re.split(r"[-/]", w) if p and p.casefold() not in SMALL).upper()
            if first == letters.upper():
                out[m[2].rstrip("s")] = " ".join(chunk)
                break
    for m in re.finditer(r"\b([A-Z][A-Za-z&/]{1,6})\s*\(([a-z][\w' &/-]{6,60})\)", text):
        out[m[1].rstrip("s")] = m[2]
    return out


def other_form(cv_text: str, kw: str, pairs: dict[str, str]) -> str | None:
    """How to write the keyword both ways, when the CV has only the other form. None when it has both, or neither, or the pair isn't certain."""
    known = {**{k.upper(): v for k, v in SHORT.items()}, **{k.upper(): v for k, v in pairs.items()}}
    if has(cv_text, kw):
        return None
    if is_abbr(kw):
        full = known.get(kw.rstrip("s").upper())
        if not full:
            return None
        body = r"[\s,/-]+".join(re.escape(w) + "s?" for w in re.findall(r"[A-Za-z]+", full))
        m = re.search(r"(?<![A-Za-z])" + body + r"(?![A-Za-z])", re.sub(r"\s+", " ", cv_text), re.I)
        return f"{m.group(0)} ({kw})" if m else None
    for short, full in known.items():
        if _plain(full) == _plain(kw):
            for a in (short, short + "s"):
                if m := re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", cv_text, re.I if len(a) > 3 else 0):
                    return f"{kw} ({m.group(0)})"
    return None


def match(person: str, kw_file: str, variant: str | None) -> int:
    P = data.load(person, variant)
    f = resolve(P, kw_file)
    if not f.is_file():
        print(f"✗ {f} not found. Give the research file (~/cv-data/_research/<role>__<region>.md) or a saved job ad.")
        return 2
    fm = front_matter(f)
    keywords = fm.get("keywords") or []
    also = {str(r.get("name", "")).casefold(): [str(a) for a in r.get("also") or []]
            for r in fm.get("requirements") or [] if isinstance(r, dict)}      # same variants as the gap review
    if not keywords:
        print(f"✗ {f} has no `keywords:` list in its front matter (the format is in references/research.md)")
        return 2
    visible = {k: v for k, v in P.cv.items() if k not in ("sources", "numbers")}
    visible["meta"] = {k: v for k, v in (P.cv.get("meta") or {}).items()
                       if k not in ("pdf_keywords", "headline_src")}          # metadata is not visible text
    cv_text = yaml.safe_dump(visible, allow_unicode=True)
    # Evidence = the person's own material only. Job ads and research files (they carry `keywords:`) are wanted
    # wording, not proof, so they never count as "supported".
    src_text = " ".join(evidence_text(f) for f in own_sources(P))
    excluded = {k.casefold() for k in P.profile.get("excluded_keywords") or []}
    rows = {"in CV": [], "in CV, different wording": [], "in CV, other form (write both once)": [], "supported, not in CV": [],
            "supported, different wording (read the passage)": [], "gap": [], "excluded by person": []}
    pairs = ad_pairs(f.read_text(encoding="utf-8", errors="ignore"))
    cv_st, src_st = stems(cv_text), stems(src_text)
    for kw in keywords:
        kw = str(kw)
        if kw.casefold() in excluded:
            rows["excluded by person"].append(kw)
        elif has(cv_text, kw):
            rows["in CV"].append(kw)
        elif (both := other_form(cv_text, kw, pairs)):
            rows["in CV, other form (write both once)"].append(f"{kw} → write \"{both}\" once")
        elif near(cv_st, kw) or any(has(cv_text, a) for a in also.get(kw.casefold(), [])):
            rows["in CV, different wording"].append(kw)
        elif has(src_text, kw):
            rows["supported, not in CV"].append(kw)
        elif near(src_st, kw):
            rows["supported, different wording (read the passage)"].append(kw)
        else:
            rows["gap"].append(kw)
    for k, v in rows.items():
        print(f"{k} ({len(v)}): {', '.join(v) if v else '—'}")
    counted = len(keywords) - len(rows["excluded by person"])
    if counted:
        now = 100 * len(rows["in CV"]) / counted
        best = 100 * (counted - len(rows["gap"])) / counted
        print(f"Exact words: {now:.0f}% of {counted} are on the CV; {best:.0f}% possible with what they have. This counts words only: whether the CV shows what the ad asks for is "
              "the gap review's question (cvb.py gaps), and that is the figure to tell the person")
    return 0
