"""Read dates, phone numbers, web addresses, numbers and names the way people write them.

Every check that compares the CV with the person's material uses these, so one fact isn't true for one check and unknown to another.
Nothing here decides whether a sentence is true: that is a judgment by meaning (review.py).
"""
from __future__ import annotations

import re
import unicodedata

from .pdftext import norm

MONTHS = dict(Jan="January", Feb="February", Mar="March", Apr="April", May="May", Jun="June",
              Jul="July", Aug="August", Sep="September", Oct="October", Nov="November", Dec="December")
ORDER = {k: i for i, k in enumerate(MONTHS, 1)}
YEAR = r"(?:19|20)\d\d"


def ascii_digits(s: str) -> str:
    """٢٠٢٠ → 2020."""
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() and unicodedata.digit(c, None) is not None else c for c in str(s))


# ── dates ────────────────────────────────────────────────────────────────────
_NAME = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?"
_TO = r"\s*(?:-|–|—|to|until|till|and)\s*"


def _month(name: str) -> int:
    return ORDER[name[:3].title()]


def months_in(text: str) -> set[tuple[int, int]]:
    """Every (year, month) the text states: October 2007, Oct. 2007, 10/2007, 2007-10, 1 October 2007, Oct '07, Jan to March 2019."""
    t = ascii_digits(str(text)).casefold().replace("’", "'")
    out: set[tuple[int, int]] = set()
    for m in re.finditer(_NAME + r"(?:\s+\d{1,2}(?:st|nd|rd|th)?)?[\s,/-]*(?:of\s+)?(" + YEAR + r")(?!\d)", t):
        out.add((int(m[2]), _month(m[1])))
    for m in re.finditer(_NAME + r"\s*'(\d\d)(?!\d)", t):                                    # Oct '07
        out.add(((1900 if int(m[2]) > 50 else 2000) + int(m[2]), _month(m[1])))
    for m in re.finditer(_NAME + _TO + _NAME + r"[\s,]*(" + YEAR + r")(?!\d)", t):           # January to March 2019
        out.add((int(m[3]), _month(m[1])))
    for m in re.finditer(r"(?<!\d)(" + YEAR + r")\s+" + _NAME, t):                           # 2019 October
        out.add((int(m[1]), _month(m[2])))
    for m in re.finditer(r"(?<![\d/.-])(0?[1-9]|1[0-2])\s?[/.-]\s?(" + YEAR + r")(?!\d)", t):    # 10/2007
        out.add((int(m[2]), int(m[1])))
    for m in re.finditer(r"(?<!\d)(" + YEAR + r")\s?[/.-]\s?(0[1-9]|1[0-2])(?!\d)", t):      # 2007-10
        out.add((int(m[1]), int(m[2])))
    for m in re.finditer(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](" + YEAR + r")(?!\d)", t):    # 01/10/2007: day or month first, both are read
        out |= {(int(m[3]), int(x)) for x in (m[1], m[2]) if 1 <= int(x) <= 12}
    for m in re.finditer(r"(?<![\d/])(0?[1-9]|1[0-2])/(\d\d)" + _TO + r"(?:(0?[1-9]|1[0-2])/(\d\d)(?![\d/])|present|now|current|date)", t):   # 10/07 - 03/09
        for a, b in ((m[1], m[2]), (m[3], m[4])):
            if a:
                out.add(((1900 if int(b) > 50 else 2000) + int(b), int(a)))
    return out


def years_in(text: str) -> set[int]:
    """Every year the text states, web addresses left out."""
    t = re.sub(r"\S*(?:https?://|www\.|\.com|\.org)\S*", " ", ascii_digits(str(text)))
    return {int(y) for y in re.findall(r"(?<!\d)" + YEAR + r"(?!\d)", t)} | {y for y, _ in months_in(t)}


ONGOING = re.compile(r"\b(?:present|now|current(?:ly)?|today|to date|till date|ongoing|still|since|start(?:ed|ing)?|joined)\b|(?:19|20)\d\d\s*[-–—]\s*(?:$|\n|[|,;)])", re.I)


def date_in(value: str, text: str) -> bool:
    """Is this CV date ("Oct 2007", "2007", "Present") stated in the text?"""
    value = str(value).strip()
    if value == "Present":
        return ONGOING.search(str(text)) is not None
    if re.fullmatch(YEAR, value):
        return int(value) in years_in(text)
    m = re.fullmatch(r"([A-Z][a-z]{2}) (" + YEAR + ")", value)
    if m and m[1] in ORDER:
        return (int(m[2]), ORDER[m[1]]) in months_in(text)
    if not re.search(r"\d", value):                                      # "In progress"
        return fold(value) in fold(text)
    return bool(ys := years_in(value)) and ys <= years_in(text)          # "Expected 2027", "2019 (distance learning)"


# ── phone numbers and addresses ──────────────────────────────────────────────
def _phone(s: str) -> tuple[str, bool]:
    """(digits, international?)"""
    s = re.sub(r"\(0\)", "", ascii_digits(s)).strip()
    d = re.sub(r"\D", "", s)
    if s.startswith("+"):
        return d, True
    return (d[2:], True) if d.startswith("00") else (d, False)


def same_phone(a: str, b: str) -> bool:
    """07700 900618 and +44 7700 900618 are one number. A number with a digit missing is another one."""
    (x, xi), (y, yi) = _phone(a), _phone(b)
    if x == y:
        return len(x) >= 7
    if xi == yi:
        return False
    full, local = (x, y) if xi else (y, x)
    local = local.lstrip("0")
    return len(local) >= 7 and full.endswith(local) and 1 <= len(full) - len(local) <= 3


def phones_in(text: str) -> list[str]:
    return [m.group(0) for m in re.finditer(r"(?<![\w+])(?:\+|00)?[ \t]?\(?\d[\d \t().\-\u00a0/]{5,}\d(?!\d)", ascii_digits(str(text)))]


def address(url: str) -> str:
    """A web address as it is printed: without https://, www. and the last slash."""
    return re.sub(r"^(?:https?://)?(?:www\.)?", "", str(url).strip(), flags=re.I).rstrip("/")


def link(url: str) -> str:
    """The address a click opens. "www." is kept when the person wrote it: some sites answer only there."""
    bare = re.sub(r"^https?://", "", str(url).strip(), flags=re.I)
    return "https://" + ("www." if bare.casefold().startswith("linkedin.com/") else "") + bare


def address_in(value: str, text: str) -> bool:
    """The whole address, not the beginning of a longer one (linkedin.com/in/sam is not linkedin.com/in/sam-rivera)."""
    want = address(value).casefold()
    if "linkedin.com/" in want:
        want = re.sub(r"^[a-z]{2,3}\.(?=linkedin\.com)", "", want)
    joined = re.sub(r"(?<=[/\-_.])\s*\n\s*(?=\w)", "", str(text))              # an address broken over two lines
    hay = str(text).casefold() + "\n" + joined.casefold()
    return bool(want) and re.search(r"(?<![\w-])" + re.escape(want) + r"(?![\w-]|%\w|\.\w)", hay) is not None


def email_in(value: str, text: str) -> bool:
    return re.search(r"(?<![\w.+-])" + re.escape(str(value).casefold()) + r"(?![\w-]|\.\w)", str(text).casefold()) is not None


# ── numbers ──────────────────────────────────────────────────────────────────
UNITS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
                                    "seventeen eighteen nineteen".split(), 1)}
TENS = {w: 10 * i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "bn": 1e9, "b": 1e9, "billion": 1e9, "hundred": 100, "dozen": 12}
MONEY = {"£": "£", "gbp": "£", "pound": "£", "pounds": "£", "$": "$", "usd": "$", "dollar": "$", "dollars": "$", "€": "€", "eur": "€", "euro": "€", "euros": "€"}
_NUM = re.compile(
    r"(?P<cur>[£$€]|\b(?:gbp|usd|eur|egp|aed|sar)\s?)?\s?"
    r"(?<![A-Za-z0-9.,])(?P<n>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:[.,]\d+)?)"
    r"(?P<suf>\s?%|\s?per ?cent\b|\s?(?:million|billion|thousand|hundred|bn|mn)\b|[km](?![a-z])|(?:st|nd|rd|th)\b)?(?P<plus>\+)?"
    r"(?P<after>\s?(?:pounds?|dollars?|euros?|gbp|usd|eur)\b)?", re.I)
_WORD = re.compile(r"\b(?:(?P<tens>" + "|".join(TENS) + r")(?:[- ](?P<unit>" + "|".join(list(UNITS)[:9]) + r"))?|(?P<small>" + "|".join(sorted(UNITS, key=len, reverse=True))
                   + r")|(?P<a>a|an))(?P<scale>[- ](?:hundred|thousand|million|dozen))?\b(?P<suf>\s?per ?cent\b)?", re.I)
RATIO = re.compile(r"(?<![\w.,/:])\d{1,2}[:/]\d{1,2}(?![\w/:]|\.\d)")               # 2:1, 24/7
CODE = re.compile(r"(?<![\w/&.-])[A-Za-z][\w&]*(?:[-/]\w+)*|(?<![\w.,])\d+[A-Za-z]+\d*\b")            # PL-300, S/4HANA, GA4, 3D


class Num:
    __slots__ = ("value", "unit", "raw")

    def __init__(self, value: float, unit: str, raw: str):
        self.value, self.unit, self.raw = value, unit, raw.strip()

    def same(self, other: "Num") -> bool:
        """Equal value, and the same kind of thing: 12% is not 12 campaigns, £5 is not 5 people."""
        if abs(self.value - other.value) > 1e-9 * max(1.0, abs(self.value)):
            return False
        return self.unit == other.unit or (other.unit == "" and self.unit in "£$€") or (self.unit == "" and other.unit in ("£", "$", "€"))


def codes_in(text: str) -> set[str]:
    """Names with a digit in them (PL-300, S/4HANA, GA4): part of a name, not a figure."""
    out = set()
    for m in CODE.finditer(norm(ascii_digits(text))):
        w = m.group(0).rstrip("-/")
        if re.search(r"\d", w) and re.search(r"[A-Z]", m.group(0)) and not re.fullmatch(r"\d+(?:st|nd|rd|th|[kmx]|bn|mn)|[A-Za-z]+-" + YEAR, w, re.I):
            out.add(w)
    return out


def numbers_in(text: str) -> list[Num]:
    """The figures in a text, written in digits or words, each with its size and unit. Years, codes and ratios are not in the list."""
    t = norm(ascii_digits(text))
    for c in sorted(codes_in(t), key=len, reverse=True):
        t = re.sub(r"(?<!\w)" + re.escape(c) + r"(?!\w)", " ", t)
    t = RATIO.sub(" ", t)
    out, ends = [], []
    for m in _NUM.finditer(t):
        n = m["n"]
        if re.fullmatch(YEAR, n) and not m["cur"] and not m["suf"] and not m["plus"]:
            continue
        v = float(n.replace(",", "") if re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?", n) else n.replace(",", "."))
        suf = (m["suf"] or "").strip().casefold().replace(" ", "")
        unit = MONEY.get((m["cur"] or m["after"] or "").strip().casefold(), (m["cur"] or "").strip().casefold())
        if suf in ("%", "percent"):
            unit = "%"
        k = SCALE.get(suf, 1)
        if out and re.fullmatch(r"\s*(?:-|–|—|to)\s*", t[ends[-1]:m.start()]):         # "40–50%", "£1–2m": the unit belongs to both ends
            a = out[-1]
            a.unit, unit = a.unit or unit, unit or a.unit
            if k > 1 and a.value < 1000:
                a.value *= k
        out.append(Num(v * k, unit, m.group(0)))
        ends.append(m.end())
    return out


def words_as_numbers(text: str) -> list[Num]:
    out = []
    for m in _WORD.finditer(norm(text)):
        if m["a"] and not m["scale"]:
            continue
        v = (TENS[m["tens"].casefold()] + (UNITS[m["unit"].casefold()] if m["unit"] else 0)) if m["tens"] else UNITS[m["small"].casefold()] if m["small"] else 1
        out.append(Num(v * SCALE.get((m["scale"] or "").strip(" -").casefold(), 1), "%" if m["suf"] else "", m.group(0)))
    return out


def number_in(n: Num, text: str) -> bool:
    return any(n.same(x) for x in numbers_in(text) + words_as_numbers(text))


def missing_numbers(sentence: str, proof: str) -> list[str]:
    """Figures, ratios and years of the sentence that the proof doesn't state."""
    p = norm(ascii_digits(proof))
    out = [n.raw for n in numbers_in(sentence) if not number_in(n, p)]
    out += [r for r in RATIO.findall(norm(sentence)) if not re.search(r"(?<!\d)" + re.escape(r) + r"(?!\d)", p)]
    out += [str(y) for y in sorted(years_in(sentence)) if y not in years_in(p)]
    return list(dict.fromkeys(out))


# ── names ────────────────────────────────────────────────────────────────────
STOP = {"and", "the", "for", "with", "from", "into", "of", "in", "at", "on", "to", "hons", "honours", "honors", "present", "remote", "hybrid", "site", "onsite", "a", "an"}
DEGREES = {"bsc": "bachelor science", "ba": "bachelor arts", "beng": "bachelor engineering", "bba": "bachelor business administration", "llb": "bachelor law", "bcom": "bachelor commerce",
           "bed": "bachelor education", "msc": "master science", "ma": "master arts", "meng": "master engineering", "mba": "master business administration", "llm": "master law",
           "phd": "doctor philosophy"}
# The person's own words for these roles vary ("I volunteered at…", "helped out"), so on their own they never make a title false.
PLAIN_ROLES = {"volunteer", "assistant", "helper", "carer", "caregiver", "tutor", "worker", "freelance", "freelancer", "intern", "trainee", "member", "organiser", "organizer", "self", "employed"}


def fold(s: str) -> str:
    """One form for comparing names: no accents, straight apostrophes, any dash as a space, small letters."""
    s = norm(str(s)).casefold()
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    s = re.sub(r"[\u2010-\u2015\u2212_/\\-]", " ", s).replace("`", "'").replace("\u02bc", "'").replace("´", "'")
    return re.sub(r"\s+", " ", s).strip()


def name_words(s: str) -> list[str]:
    s = re.sub(r"\b([a-z])\.(?=[a-z]\b)", r"\1", fold(s))                      # b.sc → bsc
    return [w for w in re.findall(r"[^\W_]+(?:[+#]+|'s\b)?", s.replace(".sc", "sc")) if (len(w) > 1 or w.isdigit()) and w not in STOP]


def missing_words(name: str, text: str) -> list[str]:
    """Words of a name (employer, title, school, degree) that the text doesn't have, in any ending."""
    from .support import key
    have = {key(w) for w in name_words(text)}
    glued = fold(text).replace(" ", "")
    out = []
    for w in name_words(name):
        if key(w) in have or (len(w) >= 6 and w in glued):
            continue
        if w in DEGREES and all(key(x) in have for x in DEGREES[w].split()):
            continue
        out.append(w)
    # the other way round: "Bachelor of Science" on the CV, "BSc" in the person's papers
    for short, full in DEGREES.items():
        if short in name_words(text) and all(any(key(x) == key(w) for w in name_words(name)) for x in full.split()):
            out = [w for w in out if key(w) not in {key(x) for x in full.split()}]
    return out


# First words that many organisations share: on their own they don't say which one it is.
SHARED = set("university college school academy institute bank hotel hospital clinic royal national international global general first new old north south east west great city st saint al el "
             "group company studio restaurant cafe the united american british egyptian arab european central public private green blue red golden star best home".split())


def same_place(name: str, text: str) -> bool:
    """Does the text name this employer or school, in full or the short way people say it: "Norvane" for Norvane Digital Delivery Centre, "NHS" for National Health Service?"""
    miss, words = set(missing_words(name, text)), name_words(name)
    if not miss:
        return True
    lead = next((n for n, w in enumerate(words) if w not in SHARED), len(words)) + 1                 # up to and with the first word that is really its own
    if len(words) >= lead and not miss & set(words[:lead]):
        return True
    capitals = "".join(w[0] for w in re.findall(r"[^\W\d_]+", name) if w[0].isupper())
    short = {w for w in re.findall(r"\b[A-Z][A-Z&]+\b", name)} | ({capitals} if len(capitals) >= 3 else set())
    return any(re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", str(text)) for w in short)


def protected_in(term: str, text: str) -> bool:
    """Does a confidential name show up, whatever the apostrophe, dash, accent, plural or spacing? Also inside links (project-kingfisher)."""
    t = fold(term).replace("'", "")
    hay = fold(text).replace("'", "")
    if not t:
        return False
    body = r"\s*".join(re.escape(w) for w in t.split()) if len(t) >= 5 else re.escape(t)
    return re.search(r"(?<!\w)" + body + r"(?:e?s)?(?!\w)", hay) is not None
