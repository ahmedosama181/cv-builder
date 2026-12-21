"""Quality checks for a built CV PDF.

1. Text: every piece of content is in the PDF text, in content-stream order (what ATS reads).
2. Layout: page limit, paper size, fonts embedded, no images except an opted-in photo,
   nothing outside the margins, every certification url is a live link.
3. Spelling: dictionary + wordlists; UK/US variant from profile.yaml.
4. Grammar lint: repeated words, doubled punctuation.
5. Dates: valid form, start <= end, newest first, each job date found in a source.
6. Facts: every item has a `src`; contact details, years and every number trace to a source; every sentence's words are in
   the sources it cites, judged by meaning and anchored in a quote (review.py).
7. Confidentiality: nothing from `confidential:` or `never_on_cv:` prints.
8. Style: ATS and readability warnings for the chosen options.
9. Writing: weak or cliché phrases (warnings) and a scorecard.
"""
from __future__ import annotations

import re
from pathlib import Path

from spellchecker import SpellChecker

from . import data, paths, pdftext
from .pdftext import norm

MONTHS = dict(Jan="January", Feb="February", Mar="March", Apr="April", May="May", Jun="June",
              Jul="July", Aug="August", Sep="September", Oct="October", Nov="November", Dec="December")
ORDER = {k: i for i, k in enumerate(MONTHS, 1)}
YEAR_RE = r"(?:19|20)\d\d"
DATE_RE = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (19|20)\d\d"
UNITS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                      "seventeen eighteen nineteen".split(), 1)}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
YEARS_IN_WORDS = re.compile(
    r"\b(?:(" + "|".join(TENS) + r")(?:[- ](" + "|".join(list(UNITS)[:9]) + r"))?|(" + "|".join(sorted(UNITS, key=len, reverse=True)) + r")|(?:a|one)\s+(decade))"
    r"\s*(?:\+\s*|plus\s+)?(?:or\s+more\s+)?(?:(years?|yrs?)\b)?", re.I)


def years_in_words(text: str) -> list[tuple[str, int]]:
    """'twelve years', 'twenty-five years', 'a decade' → what the text says, in years. Digits are checked through `numbers:`; words weren't."""
    out = []
    for m in YEARS_IN_WORDS.finditer(text):
        tens, unit, small, decade, years = m.groups()
        if not (years or decade):
            continue
        n = 10 if decade else (TENS[tens.casefold()] + (UNITS[unit.casefold()] if unit else 0) if tens else UNITS[small.casefold()])
        out.append((m.group(0).strip(), n))
    return out


PAPER = {"a4": (595.3, 841.9), "us-letter": (612.0, 792.0)}
MX, MY = 1.7 / 2.54 * 72, 1.4 / 2.54 * 72

WEAK_PHRASES = [
    "responsible for", "duties included", "tasked with", "helped with", "worked on", "involved in",
    "results-driven", "results driven", "detail-oriented", "detail oriented", "hard-working",
    "hardworking", "team player", "go-getter", "self-starter", "think outside the box", "synergy",
    "proven track record", "passionate about", "dynamic professional", "fast-paced environment",
    "leveraged", "spearheaded", "delve", "tapestry", "seamlessly", "cutting-edge", "best-in-class",
    "various", "etc.",
]


NAME_STOP = {"and", "the", "for", "with", "from", "into", "of", "in", "at", "on", "to", "hons", "honours", "honors",
             "present", "remote", "hybrid", "site", "onsite"}



VERB_BASES = """lead build design deliver develop create launch manage own drive cut reduce increase grow improve automate
analyse analyze implement introduce negotiate mentor coach train teach win secure save streamline standardise standardize
partner present run organise organize coordinate produce write publish research model support resolve handle serve
translate prepare plan establish scale migrate optimise optimize ship engineer architect audit assess advise close sell
recruit hire contribute collaborate facilitate conduct achieve generate expand transform redesign rebuild monitor maintain
operate oversee direct supervise treat care administer assist prioritise prioritize restructure acquire collect clean
engage restructure deploy test review define shape set start found co-found pioneer spearhead champion influence
convert lower raise boost accelerate consolidate centralise centralize integrate map identify forecast budget source
procure schedule allocate cook wash feed drive accompany remind restock stock fix repair sew paint plant pack sort answer greet welcome help support evaluate validate verify document report track measure quantify inspect examine diagnose
nurse counsel guide tutor lecture edit curate design illustrate photograph film compose perform record
deputise deputize cover chair take step act audit""".split()
IRREGULAR = {"led", "built", "ran", "won", "taught", "wrote", "drove", "grew", "cut", "sold", "made", "set", "began",
             "oversaw", "brought", "bought", "held", "kept", "met", "spoke", "took", "gave", "chose", "rebuilt",
             "co-led", "co-founded", "founded", "shipped", "took", "stood", "sat"}


def has_number(text: str) -> bool:
    """A real figure: years and digits inside product or grade names (S/4HANA, GA4, B2, Analytics 4) don't count."""
    t = re.sub(r"(?<!\d)(?:19|20)\d\d(?!\d)", "", text.replace("*", ""))
    t = re.sub(r"(?<![\w£$€])[A-Za-z]+[/-]?\d\w*", "", t)
    t = re.sub(r"\b(?:Analytics|Windows|Office|Angular|Python|Band|Grade|Level|Web|Industry) \d+(?:\.\d+)*", "", t)
    return re.search(r"\d", t) is not None


def strong_opening(first: str) -> bool:
    w = first.casefold().strip("*.,;:")
    if w in IRREGULAR:
        return True
    for b in VERB_BASES:
        stem = b[:-1] if b.endswith("e") else b
        if w in (b, b + "s", b + "es", b + "d", b + "ed", stem + "ed", stem + "ing", b[:-1] + "ied", b + b[-1] + "ed"):
            return True
    return False


class Result:
    def __init__(self):
        self.failures: list[str] = []
        self.warnings: list[str] = []
        self.lines: list[str] = []
        self.score: dict = {}

    def fail(self, m):
        self.failures.append(m)

    def warn(self, m):
        self.warnings.append(m)


# "Microsoft Excel" is fine when the source says "Excel".
MAKERS = {"microsoft", "ms", "google", "adobe", "apple", "amazon", "ibm", "oracle"}


def visible(st: dict, key: str) -> bool:
    return key in st["section_order"] and key not in (st.get("hidden") or [])


def ym(d: str, end: bool = False):
    if d == "Present":
        return (9999, 12)
    if re.fullmatch(YEAR_RE, d):
        return (int(d), 12 if end else 1)
    mon, yr = d.split()
    return (int(yr), ORDER[mon])


def expected_pieces(cv: dict, st: dict) -> list[str]:
    """Content in the order the template prints it."""
    m = cv["meta"]
    out = [m["name"], m["headline"]] + [m[k] for k in ("location", "phone", "email", "linkedin", "website") if m.get(k)]
    titles = st.get("titles") or {}

    def t(key, default):
        return titles.get(key, default)

    def jobs(items):
        res = []
        for e in (x for item in items for x in data.entries(item)):
            res += [e["title"], e["start"] if e["start"] == e["end"] else f'{e["start"]} – {e["end"]}']
            res += [e[k] for k in ("company", "location", "mode") if e.get(k)]
            if e.get("note"):
                res.append(e["note"])
            res += [b["text"] for b in e.get("bullets") or []]
        return res

    blocks = {
        "summary": lambda: [t("summary", "Summary"), cv["summary"]["text"]] if cv.get("summary") else [],
        "experience": lambda: ([t("experience", "Experience")] + jobs(cv["experience"]) +
                               (["Earlier career", cv["experience_earlier"]["text"]] if cv.get("experience_earlier") else []))
        if cv.get("experience") else [],
        "volunteering": lambda: [t("volunteering", "Volunteering")] + jobs(cv["volunteering"]) if cv.get("volunteering") else [],
        "projects": lambda: ([t("projects", "Projects")] + [x for p in cv["projects"] for x in
                             [p["name"]] + [b["text"] for b in p.get("bullets") or []]]) if cv.get("projects") else [],
        "skills": lambda: ([t("skills", "Skills")] + [x for s in cv["skills"] for x in (s["group"], s["items"])])
        if cv.get("skills") else [],
        "education": lambda: ([t("education", "Education")] + [x for ed in cv["education"] for x in
                              [ed["degree"], ed["school"]] + ([ed["details"]] if ed.get("details") else [])
                              + [b["text"] for b in ed.get("bullets") or []]]) if cv.get("education") else [],
        "certifications": lambda: ([t("certifications", "Professional Certifications")] +
                                   [x for c in cv["certifications"] for x in (c["name"], c.get("issuer"), c.get("date")) if x])
        if cv.get("certifications") else [],
        "awards": lambda: [t("awards", "Awards")] + [a["text"] for a in cv["awards"]] if cv.get("awards") else [],
        "publications": lambda: [t("publications", "Publications")] + [a["text"] for a in cv["publications"]]
        if cv.get("publications") else [],
        "languages": lambda: [t("languages", "Languages"), cv["languages"]["text"]] if cv.get("languages") else [],
        "additional": lambda: [t("additional", "Additional Information")] + [a["text"] for a in cv["additional"]]
        if cv.get("additional") else [],
    }
    for key in st["section_order"]:
        if key in blocks and visible(st, key):
            out += blocks[key]()
    return [str(x) for x in out if str(x).strip()]


def order_problems(expected: list[str], hay: str) -> list[str]:
    out, pos = [], 0
    for chunk in expected:
        needle = norm(chunk).casefold()
        i = hay.find(needle, pos)
        if i == -1:
            out.append(f"{'out of order' if needle in hay else 'MISSING'}: {needle[:80]!r}")
        else:
            pos = i + len(needle)
    return out


def wordfile(p: Path) -> set[str]:
    if not p.exists():
        return set()
    return {w.strip().casefold() for w in p.read_text(encoding="utf-8").splitlines()
            if w.strip() and not w.startswith("#")}


def run(pdf: Path, P: data.Person) -> Result:
    R = Result()
    cv, st, profile, PERSON = P.cv, P.style, P.profile, P.dir
    m = cv["meta"]

    # ── 1. text ─────────────────────────────────────────────────────────────
    reading = pdftext.reading_text(pdf)
    flat = norm(reading).casefold()
    raw_flat = norm(pdftext.content_text(pdf)).casefold()
    expected = expected_pieces(cv, st)
    for p in order_problems(expected, raw_flat):
        R.fail(f"text (content order) {p}")
    guessed = order_problems(expected, flat)
    if guessed:
        R.warn(f"layout-mode extraction moves {len(guessed)} piece(s) (e.g. {guessed[0]}); "
               "very short bullets next to right-aligned dates can cause this: lengthen them")
    R.lines.append(f"• text: {len(expected)} content pieces found in reading order")

    # ── 2. layout ───────────────────────────────────────────────────────────
    inf = pdftext.info(pdf)
    # Length rule: one page preferred, two pages the maximum; three only when the person insisted after a warning.
    limit = int(st.get("page_limit") or 2)
    pages = inf["pages"]
    R.over_two = False
    if pages > limit:
        if pages > 2 and limit <= 2:
            R.fail(f"{pages} pages (limit {limit}): more than the 2-page maximum. Tell the person and shrink it to "
                   "2 pages with the cut list below. Only if they still want 3 after that warning: page_limit=3")
        else:
            R.fail(f"{pages} pages (limit {limit})")
    elif pages == 3:
        R.over_two = True
        R.warn("3 pages: above the recommended maximum of 2. Kept because the person chose page_limit=3; "
               "keep aiming for 2 (cut list below) and say so in the report")
    elif limit == 3:
        R.warn(f"the CV fits in {pages} page(s): set page_limit back to 2, the recommended maximum")
    if pages == 2:
        last = [w for w in inf["words"] if w[0] == 2]
        if last:
            used = (max(w[4] for w in last) - MY) / (last[0][7] - 2 * MY)
            if used < 0.35:
                R.warn(f"page 2 is only about {max(used, 0) * 100:.0f}% full: one page is preferred; "
                       "offer to cut it to 1 page")
    want_w, want_h = PAPER[st["paper"]]
    if any(abs(w - want_w) > 2 or abs(h - want_h) > 2 for w, h in inf["sizes"]):
        R.fail(f"page size is not {st['paper']}")
    not_embedded = [f for f, ok in inf["fonts"].items() if not ok]
    if not_embedded:
        R.fail(f"fonts not embedded: {not_embedded}")
    allowed_images = 1 if st.get("photo") else 0
    if inf["images"] > allowed_images:
        R.fail(f"{inf['images']} image(s) found; only an opted-in photo is allowed")
    # The last line of a full page stands on the margin, so its letter tails (g, y) reach up to 4pt into it.
    out_of_bounds = [w[5] for w in inf["words"]
                     if w[1] < MX - 1 or w[3] > w[6] - MX + 1 or w[2] < MY - 8 or w[4] > w[7] - MY + 4]
    if out_of_bounds:
        R.fail(f"text outside the margins: {out_of_bounds[:8]}")
    links = set(inf["links"])
    want = {c["url"] for c in cv.get("certifications") or [] if c.get("url")} if visible(st, "certifications") else set()
    for u in sorted(want - links):
        R.fail(f"certification link missing from PDF: {u}")
    R.lines.append(f"• layout: {inf['pages']}/{limit} page(s), {st['paper']}, fonts {sorted(inf['fonts'])} "
                   f"(all embedded: {not not_embedded}), images {inf['images']}, "
                   f"{len(out_of_bounds)} words outside margins, links {len(want & links)}/{len(want)}")

    # ── 3. spelling ─────────────────────────────────────────────────────────
    wordlist = wordfile(paths.ASSETS / "base-wordlist.txt") | wordfile(PERSON / "wordlist.txt")
    body = norm(reading)
    spell_body = body
    for key in ("email", "linkedin", "website"):
        if m.get(key):
            spell_body = spell_body.replace(str(m[key]), " ")
    words = {w for w in re.findall(r"[^\W\d_](?:[^\W\d_]|')*", spell_body) if len(w) > 1}      # any letters: "Müller" is one word, not "M" and "ller"
    words = {w[:-2] if w.endswith("'s") else w.rstrip("'") for w in words}
    spell = SpellChecker(language="en")
    unknown = sorted(w for w in words if w.casefold() not in wordlist and spell.unknown([w.casefold()]))
    if unknown:
        R.fail(f"unknown words (fix them, or add real names/terms to {PERSON.name}/wordlist.txt): {unknown}")
    variant = str(profile.get("spelling", "en-GB"))
    lower = {w.casefold() for w in words}
    if variant == "en-GB":
        ok = {"size", "sized", "prize", "seize", "capsize", "program", "programs"} | wordlist
        bad = {w for w in lower if (re.search(r"(?:iz(?:e|es|ed|ing|ation|ations)|yz(?:e|ed|es|ing))$", w)
               or w in {"behavior", "color", "modeling", "center", "favorite", "labor", "organization"})
               and w not in ok}
    else:
        ise_ok = {"raise", "advise", "exercise", "otherwise", "promise", "expertise", "enterprise", "rise",
                  "wise", "precise", "concise", "premise", "franchise", "comprise", "surprise", "compromise",
                  "devise", "revise", "supervise", "merchandise", "noise", "praise", "advertise", "advertising",
                  "cruise", "disguise", "excise", "incise", "raised", "advised", "revised", "supervised",
                  "comprised", "exercised", "promised", "surprised", "devised", "televise", "despise",
                  "arise", "arising", "rising", "raising", "advising", "supervising", "revising"} | wordlist
        bad = {w for w in lower if (re.search(r"(?:is(?:e|es|ed|ing|ation|ations)|ys(?:e|ed|es|ing))$", w)
               or w in {"behaviour", "colour", "modelling", "centre", "favourite", "labour", "programme"})
               and w not in ise_ok}
    if bad:
        R.fail(f"spelling not in {variant}: {sorted(bad)}")
    R.lines.append(f"• spelling: {len(words)} distinct words checked ({variant})")

    # ── 4. grammar lint ─────────────────────────────────────────────────────
    for pat, msg in [(r"\b(\w+) \1\b", "repeated word"), (r",\s*,", "double comma"),
                     (r"\s[,.;:](?!\d)", "space before punctuation"), (r"(?<!\.)\.\.(?!\.)", "double full stop")]:
        for hit in re.finditer(pat, body, flags=re.I):
            R.fail(f"{msg}: …{body[max(0, hit.start() - 25):hit.end() + 25]}…")
    R.lines.append("• grammar lint: done")

    # ── 5 & 6. facts ────────────────────────────────────────────────────────
    sources = cv.get("sources") or {}
    src_keys = set(sources)
    for key, rel in sources.items():
        if not (PERSON / rel).exists():
            R.fail(f"source file missing: {rel}")

    def src_text(key: str) -> str:
        f = PERSON / str(sources.get(key, ""))
        if not f.is_file():
            return ""
        from .match import evidence_text
        return evidence_text(f)

    def need_src(label, item, fld="src"):
        s = str(item.get(fld) or "")
        if not s:
            R.fail(f"no {fld}: {label}")
        elif not src_keys & set(re.split(r"[\s;,]+", s)):
            R.fail(f"{fld} names no known source ({sorted(src_keys)}): {label} → {s!r}")

    need_src("headline", m, "headline_src")
    if cv.get("summary"):
        need_src("summary", cv["summary"])
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            need_src(e.get("company", "?"), e)
            if e.get("note"):
                need_src(f'{e["company"]} note', e, "note_src")
            for b in e.get("bullets") or []:
                need_src(f'{e.get("company")}: {b.get("text", "")[:40]}', b)
    for p in cv.get("projects") or []:
        need_src(p["name"], p)
        for b in p.get("bullets") or []:
            need_src(f'{p["name"]}: {b["text"][:40]}', b)
    for s in cv.get("skills") or []:
        need_src(s["group"], s)
    for ed in cv.get("education") or []:
        need_src(ed["degree"], ed)
    for c in cv.get("certifications") or []:
        need_src(c["name"], c)
    if cv.get("languages"):
        need_src("languages", cv["languages"])
    for sec in ("awards", "publications", "additional"):
        for a in cv.get(sec) or []:
            need_src(a["text"][:40], a)
    if cv.get("experience_earlier"):
        need_src("earlier career", cv["experience_earlier"])

    all_src = " ".join(src_text(k) for k in sources)
    all_src_lines = [ln for k in sources for ln in src_text(k).splitlines()]
    # Names and places must come from the person's own sources: no invented employer, title, school,
    # degree, certification or location. Word order may differ; every meaningful word must be found.
    from .match import stem
    src_words = {stem(w) for w in re.findall(r"[a-z0-9&+#]+", norm(all_src).casefold())}
    named = []
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            named += [("employer", e.get("company")), ("location", e.get("location"))]
            named += [("job title", r.get("title")) for r in data.roles(e)]
    for ed in cv.get("education") or []:
        named += [("school", ed.get("school")), ("degree", ed.get("degree")), ("location", ed.get("location"))]
    for c in cv.get("certifications") or []:
        named += [("certification", c.get("name")), ("issuer", c.get("issuer"))]
    named.append(("location", m.get("location")))
    # Unpaid family care has no employer: these neutral labels need no source (the dates and bullets still do).
    unpaid = {str(v) for e in (cv.get("experience") or []) + (cv.get("volunteering") or []) for r in data.roles(e)
              if re.fullmatch(r"(?:Family )?Carer \(unpaid\)|(?:Family )?Caregiver \(unpaid\)", str(r.get("title")))
              for v in (r.get("title"), e.get("company") if str(e.get("company")) == "Private household" else r.get("title"))}
    for kind, val in named:
        if not val or str(val) in unpaid:
            continue
        missing = [w for w in re.findall(r"[a-z0-9&+#]+", norm(str(val)).casefold())
                   if len(w) >= 3 and w not in NAME_STOP and stem(w) not in src_words]
        if missing:
            msg = (f"{kind} '{val}' is not supported by any source (not found: {missing}); "
                   "log it in answers.md if the person said it, or fix it")
            # places and issuing bodies are often abbreviated (UAE, CFI): warn if part of the name is known, else block
            known = any(stem(w) in src_words for w in re.findall(r"[a-z0-9&+#]{3,}", norm(str(val)).casefold()))
            (R.warn if kind == "issuer" or (kind == "location" and known) else R.fail)(msg)
    dictionary = SpellChecker()
    # Named tools in the skills list (Kubernetes, SAP, GA4) must be in the person's sources too. Plain words
    # ("wedding catering") are a matter of wording, so they aren't checked here.
    for s in cv.get("skills") or []:
        for i, item in enumerate(re.split(r",\s*(?![^()]*\))", norm(str(s.get("items") or "")))):
            words = re.findall(r"[A-Za-z0-9&+#]+", item)
            names = [w for k, w in enumerate(words) if re.search(r"[A-Z0-9]", w) and not (i == 0 and k == 0 and w[1:].islower())]
            unseen = [w for w in names if stem(w.casefold()) not in src_words and w.casefold() not in MAKERS]
            brand = [w for w in unseen if not w[1:].islower() or not dictionary.known([w.casefold()])]   # not just Title Case
            if brand or (names and len(unseen) == len(names)):
                R.fail(f"skill '{item}' is not in any source; log it in answers.md if the person said it, or remove it")
    if m.get("phone") and re.sub(r"\D", "", m["phone"]) not in re.sub(r"\D", "", all_src):
        R.fail(f"phone {m['phone']} not found in any source")
    for key in ("email", "linkedin", "website"):
        if m.get(key) and m[key].casefold() not in all_src.casefold():
            R.fail(f"{key} {m[key]} not found in any source")

    starts, years_only = [], set()
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            for r in data.roles(e):
                good = True
                for d in (r["start"], r["end"]):
                    d = str(d)
                    if re.fullmatch(YEAR_RE, d):           # years only: fine when the person doesn't remember the month
                        if d not in all_src:
                            R.fail(f"year {d} ({e.get('company')}) not found in any source")
                        elif sec == "experience" and not any("[estimate]" in ln.casefold() and norm(str(e.get("company"))).casefold()
                                                             in norm(ln).casefold() for ln in all_src_lines):
                            years_only.add(str(e.get("company")))
                        continue
                    if d != "Present" and not re.fullmatch(DATE_RE, d):
                        R.fail(f"date {d!r} ({e.get('company')}) is not in 'Mon YYYY' form (three-letter month and year, like Sep 2020; the year alone is fine; Present for a current job)")
                        good = False
                        continue
                    if d != "Present":
                        mon, yr = d.split()
                        if f"{MONTHS[mon]} {yr}" not in all_src and d not in all_src:
                            R.fail(f"date {d} ({e.get('company')}) not found in any source")
                if not good:
                    continue
                if ym(str(r["start"])) > ym(str(r["end"]), end=True):
                    R.fail(f"{e.get('company')}: start {r['start']} is after end {r['end']}")
                if sec == "experience":
                    starts.append((ym(str(r["start"])), e.get("company")))
    if years_only:
        R.warn(f"years without months: {', '.join(sorted(years_only))}. Ask once; if they don't remember, years are fine")
    if [s for s, _ in starts] != sorted([s for s, _ in starts], reverse=True):
        R.warn("experience is not newest-first: " + ", ".join(str(c) for _, c in starts))
    for ed in cv.get("education") or []:
        s, e = str(ed.get("start") or ""), str(ed.get("end") or "")
        ys, ye = re.findall(r"(?:19|20)\d\d", s), re.findall(r"(?:19|20)\d\d", e)
        if ys and ye and ys[-1] > ye[-1]:
            R.fail(f"education {ed['degree'][:30]}: start after end")

    def squash(s: str) -> str:
        return re.sub(r"\s+", " ", s.replace("’", "'")).strip()

    registry = cv.get("numbers") or {}
    import datetime as _dt
    today = _dt.date.today()
    career_years = data.years_worked(cv)
    for num, claims in registry.items():
        for claim in (claims if isinstance(claims, list) else [claims]):
            quote = squash(str(claim.get("quote", "")))
            if claim.get("from_dates"):
                # years of experience worked out from the job dates: never more than the dates allow
                val = float(re.match(r"[\d.]+", str(num)).group(0))
                if val > career_years:
                    R.fail(f"numbers[{num}]: the jobs on the CV add up to {career_years} full years (gaps don't count)")
                continue
            if claim.get("src") not in sources:
                R.fail(f"numbers[{num}] names unknown source {claim.get('src')!r}")
            elif not quote or quote.casefold() not in squash(src_text(claim["src"])).casefold():
                R.fail(f"numbers[{num}] quote not found word for word in {claim['src']}: {quote!r}")
            elif re.match(r"[\d.,]+", str(num)) and re.match(r"[\d.,]+", str(num)).group(0) not in quote:
                R.fail(f"numbers[{num}] quote does not contain the number")
    # a registered range ("8–10", "40-50%") also registers its ends
    registered = {str(k) for k in registry}
    for k in list(registered):
        parts = re.split(r"\s*(?:–|-|to)\s*", k)
        if len(parts) == 2:
            suffix = re.sub(r"[\d.,]", "", parts[1])
            registered |= {parts[0], parts[0] + suffix, parts[1]}
    # "twelve years" written in words escaped every number check. In the summary and headline it needs the job dates, or the person's own words, behind it.
    said = re.sub(r"\s+", " ", " ".join(str(x) for x in ((cv.get("summary") or {}).get("text"), m.get("headline"), (cv.get("experience_earlier") or {}).get("text")) if x))
    stated = {n for _, n in years_in_words(all_src)} | {int(x) for x in re.findall(r"(?<![\d.])(\d{1,2})\+?\s*(?:years?|yrs?)\b", all_src, re.I)}
    for phrase, n in years_in_words(said):
        if n > career_years and n not in stated:
            R.fail(f"'{phrase}' in the summary or headline claims more than the job dates support (the jobs add up to {career_years} full years, gaps not counted) and no source of theirs says {n} years. "
                   "Use the real figure, or log what the person said in answers.md")
    no_urls = re.sub(r"\S*(?:https?://|www\.|\.com|\.org)\S*", " ", all_src)
    source_years = set(re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", no_urls))
    body_wo_contact = body
    for key in ("phone", "email", "linkedin", "website"):
        if m.get(key):
            body_wo_contact = body_wo_contact.replace(m[key], " ")
    tokens = sorted(set(re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?(?:M\+?|K\+?|\+|%|st|nd|rd|th)?", body_wo_contact)))
    for t in tokens:
        if re.fullmatch(r"(?:19|20)\d\d", t):
            if t not in source_years:
                R.fail(f"year {t} not found in any source")
        elif t not in registered:
            R.fail(f"number {t!r} has no registered claim in cv.yaml `numbers:`")
    R.lines.append(f"• facts: {len(tokens)} distinct numbers, {len(registry)} registered claims, sources and dates checked")

    # Every sentence, judged by meaning by the agent and anchored in a word-for-word quote (review.py). The word matcher is only a tripwire.
    from . import review
    res = review.verify(P)
    fails, warns, info = review.report_lines(res)
    for x in fails:
        R.fail(x)
    for x in warns:
        R.warn(x)
    R.lines.extend(info)

    from . import evidence
    rows = evidence.check(P)
    flagged = [r for r in rows if r["flag"]]
    R.lines.append(f"• wording: {len(rows)} sentences compared with the person's material, {len(flagged)} to look at again")
    if flagged:
        R.warn(f"{len(flagged)} sentence(s) say things in words the person never used. Check each one (cvb.py audit) and fix, ask or cut: "
               + " | ".join(f"\"{r['text'][:70]}\" ({', '.join(r['new'][:4])})" for r in flagged[:5]))

    from . import context
    if context.places(cv):
        R.lines.append(f"• context: {context.line(P)}")

    estimates = [ln.strip(" -*") for k in sources for ln in src_text(k).splitlines() if "[estimate]" in ln.casefold()]
    if estimates:
        R.warn(f"{len(estimates)} date(s) are the person's own estimates: list them in the report so they can check them before applying: "
               + " | ".join(e[:80] for e in estimates[:6]))

    # ── 6b. standards every CV must meet ────────────────────────────────────
    claims = [(e.get("company") or e.get("name"), norm(b.get("text", ""))) for sec in ("experience", "volunteering", "projects")
              for e in cv.get(sec) or [] for b in e.get("bullets") or []]
    summ = norm((cv.get("summary") or {}).get("text", ""))
    hit = re.search(r"<[A-Za-z][^>]*>|\[(?:insert|your|todo|tbc|name|company|x+)\b[^\]]*\]|\b(?:TODO|TBC|TBD|XX+%?)\b|lorem ipsum", body)
    if hit:
        R.fail(f"unfinished text left in the CV: {hit.group(0)!r}")
    first_person = re.compile(r"\bI(?:'m|'ve|'d|'ll)\b|(?:^|[.!?;,] )I [a-z]|\b[Mm]y(?:self)?\b")
    for who, t in claims:
        if first_person.search(t):
            R.fail(f"bullet in the first person ({who}): {t[:60]!r}. Start with a verb instead")
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            for v in [e.get("company"), *(r.get("title") for r in data.roles(e))]:
                if re.search(r"\b(?:my|our)\b", str(v or ""), re.I):
                    R.fail(f"'{v}' is written in the first person: use a plain title such as 'Family Carer (unpaid)'")
    short = [t for _, t in claims if len(t.split()) < 5]
    if short:
        R.warn(f"{len(short)} bullet(s) of only a few words ({', '.join(repr(t) for t in short[:3])}): join related ones, or ask for a detail")
    if first_person.search(summ):
        R.warn("the summary uses 'I' or 'my': reword it, unless the person wrote it themselves and wants to keep it")
    if m.get("email") and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", str(m["email"])):
        R.fail(f"the email address doesn't look right: {m['email']}")
    if m.get("phone") and len(re.sub(r"\D", "", str(m["phone"]))) < 7:
        R.fail(f"the phone number looks incomplete: {m['phone']}")
    now = (today.year, today.month)
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            for r in data.roles(e):
                for k in ("start", "end"):
                    v = str(r.get(k) or "")
                    if re.fullmatch(f"{DATE_RE}|{YEAR_RE}", v) and ym(v) > now:
                        R.fail(f"{e.get('company')}: {k} date {v} is in the future (use 'Present' for a current job)")
            if sec == "experience" and not e.get("bullets"):
                R.warn(f"nothing said about the job at {e.get('company')}: ask for one thing they did there")
            for x in data.entries(e):
                if len(x["bullets"]) > 8:
                    R.warn(f"{len(x['bullets'])} bullets for {x['title']} at {e.get('company')}: keep the best 4 to 6")
    texts = [t.casefold() for _, t in claims]
    twice = sorted({t[:60] for t in texts if texts.count(t) > 1})
    if twice:
        R.warn(f"the same bullet appears more than once: {twice[:3]}")
    n_words = len(summ.split())
    if summ and not 12 <= n_words <= 90:
        R.warn(f"the summary has {n_words} words: 2 to 4 lines (about 30 to 70 words) reads best")
    private = re.search(r"\b(?:date of birth|born (?:on|in)|marital status|married|single|religion|passport (?:no|number)|national id|"
                        r"social security|salary)\b", body, re.I)
    if private:
        R.warn(f"private detail on the CV ({private.group(0)!r}): leave it off unless the person asked for it")
    school = re.compile(r"\b(?:A[- ]?levels?|AS[- ]levels?|O[- ]levels?|I?GCSEs?|high school|secondary school|sixth form|"
                        r"Thanaw(?:e|i)ya|baccalaur[eé]ate?|IB diploma|matric(?:ulation)?|school leaving)\b", re.I)
    asked = any(re.search(r"\bschool|A[- ]?level|GCSE|Thanaw|high school", str(dc), re.I) for dc in profile.get("decisions") or [])
    for ed in cv.get("education") or []:
        if not asked and school.search(f"{ed.get('degree', '')} {ed.get('school', '')}"):
            R.warn(f"school-level results on the CV ({ed.get('degree')}): leave them out unless the person asked for them; "
                   "if they did, record it in profile.yaml `decisions`")
    R.lines.append("• standards: contact, dates, wording, length and private details checked")

    # ── 7. confidentiality ──────────────────────────────────────────────────
    blocked = [str(t) for t in (profile.get("confidential") or []) + (profile.get("never_on_cv") or []) if t]
    leaked = [t for t in blocked if re.search(r"(?<!\w)" + re.escape(t.casefold()) + r"(?!\w)", flat)]
    if leaked:
        R.fail(f"confidential / never-on-CV terms in the PDF: {leaked}")
    R.lines.append(f"• confidentiality: {len(blocked)} protected terms checked")

    # ── 8. style warnings ───────────────────────────────────────────────────
    from . import style as style_mod
    for w in style_mod.ats_warnings(st, {**P.profile, **{k: v for k, v in P.variant_data.items() if k == "degree_fit"}}):
        R.warn(w)

    # ── 9. writing quality + scorecard ──────────────────────────────────────
    bullets = [b["text"] for sec in ("experience", "volunteering", "projects")
               for e in cv.get(sec) or [] for b in e.get("bullets") or []]
    weak = sorted({p for p in WEAK_PHRASES if re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", body, re.I)})
    if weak:
        R.warn(f"weak or overused phrases: {weak} (prefer concrete verbs and results)")
    with_num = sum(1 for b in bullets if has_number(b))
    first = [norm(b).split(" ")[0] for b in bullets if norm(b)]
    strong = sum(1 for w in first if strong_opening(w))
    long_b = [b for b in bullets if len(norm(b)) > 230]
    if long_b:
        R.warn(f"{len(long_b)} bullet(s) longer than 2 lines; split or trim: "
               + " | ".join(f"\"{norm(b)[:50]}…\"" for b in long_b[:4]))
    R.score = {
        "pages": f"{inf['pages']}/{limit}",
        "bullets": len(bullets),
        "bullets_with_a_number": f"{with_num}/{len(bullets)}",
        "bullets_with_a_strong_opening": f"{strong}/{len(bullets)}",
        "weak_phrases": len(weak),
    }
    return R


def pruning_suggestions(P: data.Person, limit: int = 6) -> list[str]:
    """When content is over the page limit: what to cut first (oldest, longest, least specific)."""
    cands = []
    exp = P.cv.get("experience") or []
    for i, e in enumerate(exp):
        for b in e.get("bullets") or []:
            t = norm(b["text"])
            score = i * 3 + len(t) / 80 - (2 if re.search(r"\d", t) else 0)
            cands.append((score, f"{e.get('company')}: {t[:90]}"))
    for p in P.cv.get("projects") or []:
        for b in p.get("bullets") or []:
            cands.append((len(exp) * 3 + 1, f"Project {p['name']}: {norm(b['text'])[:90]}"))
    cands.sort(reverse=True)
    return [c for _, c in cands[:limit]]
