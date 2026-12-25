"""Quality checks for a built CV PDF, all of them on one list of what the CV prints (content.py).

1. Text: every piece of content is in the PDF text, in content-stream order (what ATS reads).
2. Layout: page limit, paper size, fonts embedded, no images except an opted-in photo, nothing outside the margins, live links.
3. Spelling: dictionary + wordlists; UK/US variant from profile.yaml, from real word pairs.
4. Grammar lint, inside single sentences.
5. Facts: every item has a `src`; names, dates and contact details are in the person's material; declined skills never print;
   every sentence, fact and number is judged by meaning and anchored in a quote (review.py).
6. Standards: unfinished text, first person, future dates, private details.
7. Confidentiality: nothing from `confidential:` or `never_on_cv:` prints, in the text, the links or the file's properties.
8. Style: ATS and readability warnings for the chosen options.
9. Writing: weak or cliché phrases (warnings) and a scorecard.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from spellchecker import SpellChecker

from . import content, data, facts, paths, pdftext, spelling
from .facts import ORDER
from .pdftext import norm

YEAR_RE = facts.YEAR
DATE_RE = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) (19|20)\d\d"
YEARS_IN_WORDS = re.compile(r"\b(?:(?:a|one)\s+(decade)\b|((?:" + "|".join(facts.TENS) + r")(?:[- ]\w+)?|" + "|".join(sorted(facts.UNITS, key=len, reverse=True))
                            + r")\s*(?:\+\s*|plus\s+)?(?:or\s+more\s+)?(?:years?|yrs?)\b)", re.I)


def years_in_words(text: str) -> list[tuple[str, int]]:
    """'twelve years', 'twenty-five years', 'a decade' → what the text says, in years."""
    out = []
    for m in YEARS_IN_WORDS.finditer(text):
        n = 10 if m[1] else next((int(x.value) for x in facts.words_as_numbers(m[2])), 0)
        if n:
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
visible = content.shown


def ym(d: str, end: bool = False):
    if d == "Present":
        return (9999, 12)
    if re.fullmatch(YEAR_RE, d):
        return (int(d), 12 if end else 1)
    mon, yr = d.split()
    return (int(yr), ORDER[mon])


def expected_pieces(cv: dict, st: dict) -> list[str]:
    """Content in the order the template prints it."""
    return [p.text for p in content.pieces(cv, st)]


def unwrapped(s: str) -> str:
    """A line may end after a dash, a slash or inside an address ("40–/50%", "CI//CD"): the text is still all there."""
    return re.sub(r"(?<=[-–—/&@._])\s+", "", norm(s).casefold())


def order_problems(expected: list[str], hay: str) -> list[str]:
    out, pos, hay = [], 0, unwrapped(hay)
    for chunk in expected:
        needle = unwrapped(chunk)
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


class Check:
    """What the single checks share: the person, the printed pieces, the PDF's text and the person's own words."""

    def __init__(self, pdf: Path, P: data.Person, R: Result):
        from .match import evidence_text, wanted_wording
        self.pdf, self.P, self.R = pdf, P, R
        self.cv, self.st, self.profile = P.cv, P.style, P.profile
        self.meta = self.cv["meta"]
        self.pieces = content.pieces(self.cv, self.st)
        self.reading = pdftext.reading_text(pdf)
        self.body = norm(self.reading)
        self.info = pdftext.info(pdf)
        self.sources = self.cv.get("sources") or {}
        self.src = {}
        for k, rel in self.sources.items():
            f = P.dir / str(rel)
            self.src[k] = evidence_text(f) if f.is_file() and not wanted_wording(f) else ""         # a job ad proves nothing
        self.all_src = "\n".join(self.src.values())

    def free_texts(self) -> list[tuple[str, str]]:
        return [(p.where, norm(p.text)) for p in self.pieces if p.kind in content.SENTENCES]


def run(pdf: Path, P: data.Person) -> Result:
    R = Result()
    c = Check(pdf, P, R)
    for step in (_text, _layout, _spelling, _grammar, _sources, _names, _skills, _contact, _dates, _versions, _career_years, _meaning, _standards, _confidential, _look, _writing):
        step(c)
    return R


def _text(c: Check) -> None:
    R = c.R
    expected = [p.text for p in c.pieces]
    for p in order_problems(expected, pdftext.content_text(c.pdf)):
        R.fail(f"text (content order) {p}")
    if guessed := order_problems(expected, c.reading):
        R.warn(f"layout-mode extraction moves {len(guessed)} piece(s) (e.g. {guessed[0]})")
    R.lines.append(f"• text: {len(expected)} content pieces found in reading order")


def _layout(c: Check) -> None:
    R, cv, st, inf = c.R, c.cv, c.st, c.info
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


def _spelling(c: Check) -> None:
    R, PERSON = c.R, c.P.dir
    wordlist = wordfile(paths.ASSETS / "base-wordlist.txt") | wordfile(PERSON / "wordlist.txt") | set(spelling.UK_US)      # the dictionary is American
    text = " ".join(norm(p.text) for p in c.pieces if p.kind not in ("email", "linkedin", "website"))
    text = re.sub(r"\S*(?:https?://|www\.|\w\.(?:com|org|net|io|dev|co|me|uk)\b)\S*", " ", text)
    words = {w for w in re.findall(r"[^\W\d_](?:[^\W\d_]|')*", text) if len(w) > 1}      # any letters: "Müller" is one word, not "M" and "ller"
    words = {w[:-2] if w.endswith("'s") else w.rstrip("'") for w in words}
    spell = SpellChecker(language="en")
    # A name, a tool or an abbreviation (a capital in it) written the same way in the person's own papers is theirs, not a slip.
    theirs = set(re.findall(r"[^\W\d_]+", norm(c.all_src)))
    unknown = sorted(w for w in words if w.casefold() not in wordlist and not (w != w.lower() and w in theirs) and spell.unknown([w.casefold()]))
    if unknown:
        R.fail(f"unknown words (fix them, or add real names/terms to {PERSON.name}/wordlist.txt): {unknown}")
    variant = str(c.profile.get("spelling", "en-GB"))
    small = spelling.lower_words([norm(p.text) for p in c.pieces if p.kind in content.SENTENCES | {"skills", "earlier", "headline"}])
    bad = {w: fix for w in small if w not in wordfile(PERSON / "wordlist.txt") and (fix := spelling.wrong(w, variant))}
    if bad:
        R.fail(f"spelling not in {variant}: " + ", ".join(f"{w} → {fix}" for w, fix in sorted(bad.items())))
    R.lines.append(f"• spelling: {len(words)} distinct words checked ({variant})")


def _grammar(c: Check) -> None:
    """Inside one piece of text at a time: "University of Leeds" above "Leeds, UK" is not a repeated word."""
    for p in c.pieces:
        t = norm(p.text)
        lint = [(r",\s*,", "double comma"), (r"\s[,;:](?!\d)|\s\.(?=\s|$)", "space before punctuation"), (r"(?<!\.)\.\.(?!\.)", "double full stop")]
        if p.kind in content.SENTENCES:                              # "Mohamed Mohamed" and "Walla Walla" are names, and "had had" is English
            lint.append((r"\b(?i:(?!had\b|that\b)([a-z]+)) (?=[a-z])(?i:\1)\b", "repeated word"))
        for pat, msg in lint:
            for hit in re.finditer(pat, t):
                c.R.fail(f"{msg}: …{t[max(0, hit.start() - 25):hit.end() + 25]}…")
    c.R.lines.append("• grammar lint: done")


def _sources(c: Check) -> None:
    R, cv, keys = c.R, c.cv, set(c.sources)
    for rel in c.sources.values():
        if not (c.P.dir / str(rel)).exists():
            R.fail(f"source file missing: {rel}")

    def need(label, value, fld="src"):
        s = str(value or "")
        if not s:
            R.fail(f"no {fld}: {label}")
        elif not keys & set(re.split(r"[\s;,]+", s)):
            R.fail(f"{fld} names no known source ({sorted(keys)}): {label} → {s!r}")

    done = set()
    for p in c.pieces:
        fld = {"headline": "headline_src", "note": "note_src"}.get(p.kind, "src")
        if p.section == "header" and p.kind != "headline" or p.kind == "heading":
            continue
        label = f"{p.where}: {p.text[:40]}" if p.kind in ("bullet", "note", "text") else p.where or p.text[:40]
        if (label, fld) not in done:
            done.add((label, fld))
            need(label, p.src, fld)
    if cv.get("numbers"):
        registry(c)


def registry(c: Check) -> None:
    """`numbers:` entries (optional since 1.5): each quote is word for word in its source and states the number itself."""
    career = data.years_worked(c.cv)
    for num, claims in (c.cv.get("numbers") or {}).items():
        for claim in (claims if isinstance(claims, list) else [claims]):
            quote = str((claim or {}).get("quote", ""))
            if claim.get("from_dates"):                           # never more years than the job dates allow
                val = re.match(r"[\d.]+", str(num))
                if val and float(val.group(0)) > career:
                    c.R.fail(f"numbers[{num}]: the jobs on the CV add up to {career} full years (gaps don't count)")
            elif claim.get("src") not in c.sources:
                c.R.fail(f"numbers[{num}] names unknown source {claim.get('src')!r}")
            elif not quote.strip() or norm(quote).casefold() not in norm(c.src[claim["src"]]).casefold():
                c.R.fail(f"numbers[{num}] quote not found word for word in {claim['src']}: {quote!r}")
            elif (d := re.search(r"\d[\d.,]*", str(num))) and not re.search(r"(?<![\d.,])" + re.escape(d.group(0).rstrip(".,")) + r"(?!\d)", quote):
                c.R.fail(f"numbers[{num}] quote does not contain the number")


def _names(c: Check) -> None:
    """A first look: every word of a name must be somewhere in the person's material. That it belongs to this job is proven in the review (review.py)."""
    unpaid = re.compile(r"(?:Family )?(?:Carer|Caregiver) \(unpaid\)|Private household")            # unpaid family care has no employer
    label = {"title": "job title", "place": "location", "certificate": "certification", "project": "project name"}
    for kind, val in {(p.kind, p.text) for p in c.pieces if p.kind in ("employer", "title", "place", "location", "school", "degree", "certificate", "issuer", "project")}:
        if unpaid.fullmatch(val):
            continue
        missing = facts.missing_words(val, c.all_src)
        if not missing:
            continue
        msg = (f"{label.get(kind, kind)} '{val}' is not supported by any source (not found: {missing}); "
               "log it in answers.md if the person said it, or fix it")
        known = len(missing) < len(facts.name_words(val))
        # places and issuing bodies are often abbreviated (UAE, CFI); "Volunteer" is a plain word for what they described
        soft = kind == "issuer" or (kind in ("place", "location") and known) or (kind == "title" and known and set(missing) <= facts.PLAIN_ROLES)
        (c.R.warn if soft else c.R.fail)(msg)


def skill_items(text: str) -> list[str]:
    """'SQL, Excel (pivot tables, macros)' → SQL · Excel (pivot tables, macros)"""
    return [x.strip() for x in re.split(r"[,;]\s*(?![^()]*\))", norm(text)) if x.strip()]


def unknown_skills(c_or_items, known_text: str) -> list[tuple[str, list[str]]]:
    """[(skill, words nobody said)]: named tools need their own name in the person's material; ordinary words need at least one word of theirs."""
    from . import support
    known, folded, dictionary, out = support.keys(known_text), facts.fold(known_text), SpellChecker(), []
    exact = set(re.findall(r"[a-z0-9&+#.]+", folded))
    for item in c_or_items:
        words = [w for w in re.findall(r"[A-Za-z0-9&+#.]*[A-Za-z0-9&+#]", item)]
        seen = {w for w in words if support.key(w) in known or w.casefold() in exact or w.casefold() in MAKERS}
        # A capital inside, a digit, or a word no dictionary has: a name (Kubernetes, SAP, GA4), and each one must be theirs.
        names = [w for w in words if re.search(r"[A-Z0-9+#&]", w[1:]) or (w[0].isupper() and not dictionary.known([w.casefold()]))]
        brand = [w for w in names if w not in seen]
        content_words = [w for w in words if len(w) > 2 and w.casefold() not in facts.STOP] or words
        if brand or (content_words and not seen & set(content_words)):
            out.append((item, brand or content_words))
    return out


def _skills(c: Check) -> None:
    from . import review
    from .match import has
    declined = [str(k) for k in c.profile.get("excluded_keywords") or []]
    for p in c.pieces:
        if p.kind in ("skills", "group", "headline", "summary"):
            for kw in declined:
                if has(norm(p.text), kw):
                    c.R.fail(f"'{kw}' is on the CV ({p.where or p.kind}), but the person said they don't have it or don't want it (`excluded_keywords`). Remove it")
        if p.kind == "skills":
            shown = review.skill_quotes(c.P, p)                       # a quote in review.yaml can vouch for a skill named in other words
            for item, words in unknown_skills(skill_items(p.text), c.all_src):
                if item.casefold() not in shown:
                    c.R.fail(f"skill '{item}' is not in any source; log it in answers.md if the person said it, or remove it (not found: {', '.join(words)}). "
                             "If they described it in other words, add the quote to this group's evidence in review.yaml with `for: " + item + "`")


def _contact(c: Check) -> None:
    R, m = c.R, c.meta
    if m.get("phone"):
        if len(re.sub(r"\D", "", str(m["phone"]))) < 7:
            R.fail(f"the phone number looks incomplete: {m['phone']}")
        elif not any(facts.same_phone(str(m["phone"]), x) for x in facts.phones_in(c.all_src)):
            R.fail(f"phone {m['phone']} not found in any source (the whole number must be there)")
    if m.get("email"):
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", str(m["email"])):
            R.fail(f"the email address doesn't look right: {m['email']}")
        elif not facts.email_in(m["email"], c.all_src):
            R.fail(f"email {m['email']} not found in any source")
    for k in ("linkedin", "website"):
        if m.get(k) and not facts.address_in(m[k], c.all_src):
            R.fail(f"{k} {m[k]} not found in any source (the whole address must be there)")


def _dates(c: Check) -> None:
    R, cv = c.R, c.cv
    today = dt.date.today()
    now, starts, years_only = (today.year, today.month), [], set()
    lines = c.all_src.splitlines()
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            who, good = e.get("company"), True
            for r in data.roles(e):
                for k in ("start", "end"):
                    d = str(r[k])
                    if not re.fullmatch(f"{DATE_RE}|{YEAR_RE}|Present", d):
                        R.fail(f"date {d!r} ({who}) is not in 'Mon YYYY' form (three-letter month and year, like Sep 2020; the year alone is fine; Present for a current job)")
                        good = False
                        continue
                    if d == "Present":
                        continue
                    if not facts.date_in(d, c.all_src):
                        R.fail(f"{'year' if len(d) == 4 else 'date'} {d} ({who}) not found in any source")
                    elif len(d) == 4 and sec == "experience" and not any("[estimate]" in ln.casefold() and facts.fold(who) in facts.fold(ln) for ln in lines):
                        years_only.add(str(who))                 # fine when the person doesn't remember the month
                    if ym(d) > now:
                        R.fail(f"{who}: {k} date {d} is in the future (use 'Present' for a current job)")
                if good and ym(str(r["start"])) > ym(str(r["end"]), end=True):
                    R.fail(f"{who}: start {r['start']} is after end {r['end']}")
                if good and sec == "experience":
                    starts.append(((ym(str(r["end"]), end=True), ym(str(r["start"]))), who))
    if years_only:
        R.warn(f"years without months: {', '.join(sorted(years_only))}. Ask once; if they don't remember, years are fine")
    if [s for s, _ in starts] != sorted([s for s, _ in starts], reverse=True):
        R.warn("experience is not newest-first: " + ", ".join(str(x) for _, x in starts))
    for ed in cv.get("education") or []:
        ys, ye = (re.findall(YEAR_RE, str(ed.get(k) or "")) for k in ("start", "end"))
        if ys and ye and ys[-1] > ye[-1]:
            R.fail(f"education {str(ed.get('degree'))[:30]}: start after end")
    estimates = [ln.strip(" -*") for ln in lines if "[estimate]" in ln.casefold()]
    if estimates:
        R.warn(f"{len(estimates)} date(s) are the person's own estimates: list them in the report so they can check them before applying: "
               + " | ".join(e[:80] for e in estimates[:6]))


def _versions(c: Check) -> None:
    """A tailored version may choose and reword, but a job or a degree has the same dates in every version."""
    if not c.P.variant:
        return
    main = data.load(c.P.slug).cv
    for sec, name, place in (("experience", "title", "company"), ("volunteering", "title", "company"), ("education", "degree", "school")):
        def rows(cv):
            return {(facts.fold(e.get(place)), facts.fold(r.get(name))): (r, e) for e in cv.get(sec) or [] for r in (data.roles(e) if sec != "education" else [e])}
        theirs = rows(main)
        for k, (r, e) in rows(c.cv).items():
            if k in theirs and (a := content.period(theirs[k][0])) != (b := content.period(r)):
                c.R.fail(f"{r.get(name)} at {e.get(place)}: '{b}' in this version differs from the main CV ('{a}'). Correct the wrong one: variants/{c.P.variant}.yaml or cv.yaml")


def _career_years(c: Check) -> None:
    """"Twelve years" in the summary, the headline or the earlier-career line needs the job dates, or the person's own words, behind it."""
    career = data.years_worked(c.cv)
    said = " ".join(norm(p.text) for p in c.pieces if p.kind in ("summary", "headline", "earlier"))
    digits = re.compile(r"(?<![\d.])(\d{1,2})\+?\s*(?:years?|yrs?)\b", re.I)
    stated = {n for _, n in years_in_words(c.all_src)} | {int(x) for x in digits.findall(c.all_src)}
    for phrase, n in years_in_words(said):
        if n > career and n not in stated:
            c.R.fail(f"'{phrase}' in the summary or headline claims more than the job dates support (the jobs add up to {career} full years, gaps not counted) and no source of theirs says {n} years. "
                     "Use the real figure, or log what the person said in answers.md")


def _meaning(c: Check) -> None:
    """Every sentence, fact and number, judged by meaning by the agent and anchored in a word-for-word quote (review.py). The word matcher is only a tripwire."""
    from . import context, evidence, review
    R = c.R
    fails, warns, lines = review.report_lines(review.verify(c.P), c.P.slug + (f" --variant {c.P.variant}" if c.P.variant else ""))
    R.failures += fails
    R.warnings += warns
    R.lines += lines
    rows = evidence.check(c.P)
    flagged = [r for r in rows if r["flag"]]
    R.lines.append(f"• wording: {len(rows)} sentences compared with the person's material, {len(flagged)} to look at again")
    if flagged:
        R.warn(f"{len(flagged)} sentence(s) say things in words the person never used. Check each one (cvb.py audit) and fix, ask or cut: "
               + " | ".join(f"\"{r['text'][:70]}\" ({', '.join(r['new'][:4])})" for r in flagged[:5]))
    if n := len(evidence.left_out(c.P)):
        R.lines.append(f"• left out: {n} line(s) of their own papers are not on the CV (cvb.py leftout {c.P.slug}{' --variant ' + c.P.variant if c.P.variant else ''})")
    if context.places(c.cv):
        R.lines.append(f"• context: {context.line(c.P)}")


def _standards(c: Check) -> None:
    R, cv, profile = c.R, c.cv, c.profile
    claims = [(p.where, norm(p.text)) for p in c.pieces if p.kind == "bullet"]
    summ = " ".join(norm(p.text) for p in c.pieces if p.kind == "summary")
    names = " ".join(p.text for p in c.pieces if p.kind in ("employer", "school", "issuer", "name"))       # "TBC Bank" is a bank
    for p in c.pieces:
        hit = re.search(r"<[A-Za-z][^>]*>|\[(?:insert|your|todo|tbc|name|company|x+)\b[^\]]*\]|\b(?:TODO|TBC|TBD|XX+%?)\b|lorem ipsum", norm(p.text))
        if hit and not (re.fullmatch(r"\w+", hit.group(0)) and re.search(r"\b" + hit.group(0) + r" [A-Z]", names)):
            R.fail(f"unfinished text left in the CV: {hit.group(0)!r}")
            break
    first_person = re.compile(r"\bI(?:'m|'ve|'d|'ll)\b|(?:^|[.!?;,] )I [a-z]|\bmy(?:self)?\b|(?:^|[.!?;] )My(?:self)? [a-z]")
    for who, t in claims:
        if first_person.search(t):
            R.fail(f"bullet in the first person ({who}): {t[:60]!r}. Start with a verb instead")
    for v in {p.text for p in c.pieces if p.kind in ("title", "employer")}:
        if re.search(r"\bmy\b|^(?:My|Our) [a-z]|\bour [a-z]", v):                    # "Our Lady of Lourdes Hospital" is a name
            R.fail(f"'{v}' is written in the first person: use a plain title such as 'Family Carer (unpaid)'")
    if first_person.search(summ):
        R.warn("the summary uses 'I' or 'my': reword it, unless the person wrote it themselves and wants to keep it")
    if short := [t for _, t in claims if len(t.split()) < 5]:
        R.warn(f"{len(short)} bullet(s) of only a few words ({', '.join(repr(t) for t in short[:3])}): join related ones, or ask for a detail")
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            if sec == "experience" and not e.get("bullets"):
                R.warn(f"nothing said about the job at {e.get('company')}: ask for one thing they did there")
            for x in data.entries(e):
                if len(x["bullets"]) > 8:
                    R.warn(f"{len(x['bullets'])} bullets for {x['title']} at {e.get('company')}: keep the best 4 to 6")
    texts = [t.casefold() for _, t in claims]
    if twice := sorted({t[:60] for t in texts if texts.count(t) > 1}):
        R.warn(f"the same bullet appears more than once: {twice[:3]}")
    n_words = len(summ.split())
    if summ and not 12 <= n_words <= 90:
        R.warn(f"the summary has {n_words} words: 2 to 4 lines (about 30 to 70 words) reads best")
    if private := re.search(r"\b(?:date of birth|born (?:on|in)|marital status|married|single(?! (?:sign|point|source|customer|page|view|user|market|cell|use|handed|most|largest|platform))|"
                            r"religion|passport (?:no|number)|national id|social security|salary)\b(?!-)", c.body, re.I):
        R.warn(f"private detail on the CV ({private.group(0)!r}): leave it off unless the person asked for it")
    school = re.compile(r"\b(?:A[- ]?levels?|AS[- ]levels?|O[- ]levels?|I?GCSEs?|high school|secondary school|sixth form|"
                        r"Thanaw(?:e|i)ya|baccalaur[eé]ate?|IB diploma|matric(?:ulation)?|school leaving)\b", re.I)
    wanted = [str(x) for x in profile.get("decisions") or []] + [str(c.P.variant_data.get("school_results") or profile.get("school_results") or "")]
    asked = any(re.search(r"\bschool|A[- ]?level|GCSE|Thanaw|high school|required", x, re.I) for x in wanted)
    for ed in cv.get("education") or []:
        if not asked and school.search(f"{ed.get('degree', '')} {ed.get('school', '')}"):
            R.warn(f"school-level results on the CV ({ed.get('degree')}): they stay off unless the job ad or the country's employers ask for them. "
                   "If they do, write who asks in profile.yaml (or the variant) as `school_results: \"required: <the ad's words>\"`")
    R.lines.append("• standards: contact, dates, wording, length and private details checked")


def _confidential(c: Check) -> None:
    blocked = [str(t) for t in (c.profile.get("confidential") or []) + (c.profile.get("never_on_cv") or []) if t]
    places = {"the PDF": c.reading, "the PDF (line by line)": pdftext.content_text(c.pdf).replace("\n", " "), "a link": "\n".join(c.info["links"]),
              "the file's hidden properties": " ".join(str(v) for v in c.info["meta"].values()) + " " + str(c.meta.get("pdf_keywords") or "")}
    for t in blocked:
        if where := next((w for w, text in places.items() if facts.protected_in(t, text)), None):
            c.R.fail(f"confidential / never-on-CV terms in the PDF: ['{t}'] (found in {where})")
    # Words nobody sees are read by software only: they must be on the page too.
    visible_text = " ".join(p.text for p in c.pieces)
    if hidden := [k for k in re.split(r",\s*", str(c.meta.get("pdf_keywords") or "")) if k.strip() and facts.missing_words(k, visible_text)]:
        c.R.fail(f"`pdf_keywords` has words that are not on the CV itself: {hidden}. Hidden keywords count as cheating: remove them")
    c.R.lines.append(f"• confidentiality: {len(blocked)} protected terms checked")


def _look(c: Check) -> None:
    from . import style
    for w in style.ats_warnings(c.st, {**c.profile, **{k: v for k, v in c.P.variant_data.items() if k == "degree_fit"}}):
        c.R.warn(w)


def _writing(c: Check) -> None:
    R = c.R
    bullets = [p.text for p in c.pieces if p.kind == "bullet" and p.section != "education"]
    weak = sorted({p for p in WEAK_PHRASES if re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", c.body, re.I)})
    if weak:
        R.warn(f"weak or overused phrases: {weak} (prefer concrete verbs and results)")
    with_num = sum(1 for b in bullets if has_number(b))
    strong = sum(1 for b in bullets if norm(b) and strong_opening(norm(b).split(" ")[0]))
    if long_b := [norm(b) for b in bullets if len(norm(b)) > 230]:
        R.warn(f"{len(long_b)} bullet(s) longer than 2 lines; split or trim: " + " | ".join(f"\"{b[:50]}…\"" for b in long_b[:4]))
    limit = int(c.st.get("page_limit") or 2)
    R.score = {
        "pages": f"{c.info['pages']}/{limit}",
        "bullets": len(bullets),
        "bullets_with_a_number": f"{with_num}/{len(bullets)}",
        "bullets_with_a_strong_opening": f"{strong}/{len(bullets)}",
        "weak_phrases": len(weak),
    }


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
