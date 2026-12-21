"""Keyword coverage against a job description or the role research.

The keywords file (a job description saved under sources/, or a research cache file) has YAML
front matter with `keywords:` written in the posting's exact wording. Each keyword lands in:
  in CV                 already printed
  in CV, different wording   printed in another form (mentor ~ mentorship): consider the ad's exact wording
  supported, not in CV  the person's sources mention it: a candidate to add after reading the passage
  supported, different wording   a source mentions it in another form: read the passage before using it
  in CV, other form     the CV has "RLS" and the ad says "row-level security" (or the reverse): write both once
  gap                   nothing supports it: report it, never add it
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
    return yaml.safe_load(t.split("---", 2)[1]) or {}


def has(hay: str, kw: str) -> bool:
    return re.search(r"(?<![A-Za-z])" + re.escape(kw.casefold()) + r"(?![A-Za-z])",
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
        t = re.sub(r"^(\s*[-*]\s*)(?:\*\*)?(?:What it was|Who relied on it|What changed)\s*:?(?:\*\*)?\s*:?", r"\1", t, flags=re.I | re.M)
    return NOT_EVIDENCE.sub("", t)


def asked_lines(f: Path) -> dict[str, list[str]]:
    """Questions already put to the person without a usable answer: {"skipped": [...], "no": [...]}."""
    out: dict[str, list[str]] = {"skipped": [], "no": []}
    if f.is_file():
        for m in NOT_EVIDENCE.finditer(f.read_text(encoding="utf-8", errors="ignore")):
            ln = m.group(0)
            out["no" if re.search(r"\[(?:no|declined)\]|declined\W*$", ln, re.I) else "skipped"].append(ln)
    return out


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


def initials(words: list[str]) -> str:
    return "".join(w[0] for w in words if w.casefold() not in SMALL and w[:1].isalpha()).upper()


def long_form(text: str, abbr: str) -> str | None:
    """The words in `text` whose initials spell `abbr`: 'row-level security' for RLS, 'Key Performance Indicators' for KPIs."""
    want = abbr.rstrip("s").replace("/", "").replace("&", "").upper()
    words = re.findall(r"[A-Za-z][A-Za-z']*|&", re.sub(r"[-/]", " ", text))
    for n in range(len(want), len(want) + 3):
        for i in range(len(words) - n + 1):
            chunk = words[i:i + n]
            if chunk[0].casefold() in SMALL or chunk[-1].casefold() in SMALL:
                continue
            if len(chunk) > 1 and initials(chunk) == want and any(len(w) > 3 for w in chunk):
                m = re.search(r"(?<![A-Za-z])" + r"[\s/-]+".join(map(re.escape, chunk)) + r"(?![A-Za-z])", text)
                return m.group(0) if m else " ".join(chunk)
    return None


def other_form(cv_text: str, kw: str, also_texts: list[str]) -> str | None:
    """How to write the keyword both ways, when the CV has only the other form. None when it has both, or neither."""
    if is_abbr(kw):
        if has(cv_text, kw):
            return None
        full = long_form(cv_text, kw)
        return f"{full} ({kw})" if full else None
    abbr = initials(re.findall(r"[A-Za-z][A-Za-z']*", re.sub(r"[-/]", " ", kw)))
    if len(abbr) < 2 or has(cv_text, kw):
        return None
    for a in (abbr, abbr + "s"):
        if re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", cv_text):
            return f"{kw} ({a})"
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
    cv_st, src_st = stems(cv_text), stems(src_text)
    for kw in keywords:
        kw = str(kw)
        if kw.casefold() in excluded:
            rows["excluded by person"].append(kw)
        elif has(cv_text, kw):
            rows["in CV"].append(kw)
        elif (both := other_form(cv_text, kw, [])):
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
        print(f"Coverage: {now:.0f}% now; {best:.0f}% possible with supported keywords "
              f"({counted} keywords counted, gaps are never filled)")
    return 0
