"""Does the source a sentence cites really say it?

`src:` proves that a file exists. This module goes one step further: it takes every sentence on the CV, and every clause
in it, and looks for its words in the source files that sentence cites.

  refused     at least two of its words, and half or more of them, are in none of the cited sources → the build fails
  look again  a smaller part is new → a warning, and a ⚠ in `cvb.py audit`
  fine        the rest

Honest rewording is allowed. Common CV verbs and word endings don't count, and when the CV says something in quite
different words, the item can show the passage it came from:

  - src: ans
    text: "Provided daily personal care."
    reworded:
      - {says: "Provided daily personal care", quote: "helped her wash and get dressed, care every day"}

The quote must be in a cited source word for word, share a word with the sentence, and is used for one sentence only.
It matches words, not meaning: a lie built from the person's own words still gets through, so people must read the CV.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from . import data
from .match import evidence_text, own_sources, stem, wanted_wording
from .pdftext import norm

SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[\"'(]?[A-Z0-9])|;\s+")
# Where a second claim is often hung onto a true one: ", and mentored…", ", advising…", " and presented…"
CLAUSE = re.compile(r",\s+(?:and|then|while|plus|also|as well as)\s+|,\s+(?=[a-z]+(?:ed|ing)\b)|\s+and\s+(?=[a-z]+ed\b)")
FILLER = {"have", "having", "been", "being", "both", "whose", "also", "than", "such", "some", "other", "others", "still", "there",
          "turn", "turned", "turning", "take", "taken", "taking", "goes", "going", "gone", "need", "needed", "instead",
          "because", "before", "after", "until", "since", "without", "between", "through", "every", "including"}


@dataclass
class Unit:
    where: str                                   # employer, project or section
    sentence: str
    level: str = "ok"                            # ok | look | refused | reworded
    part: str = ""                               # the clause that stands out (the sentence itself if the whole does)
    new: list[str] = field(default_factory=list)      # its words that no cited source contains
    elsewhere: str = ""                          # another source of theirs that does contain them
    cited: list[str] = field(default_factory=list)
    quote: str = ""


ALIKE = {"manual": "hand", "manually": "hand", "maths": "mathematics", "adverts": "ads", "advert": "ad", "staff": "team", "colleagues": "team"}


def key(w: str) -> str:
    """One form for UK and US spelling and for word endings: behaviour = behavior, planning = plans, saving = saved."""
    w = re.sub(r"(?<=\w\w)our(?=s?$|al|ed|ing|ite|able)", "or", w.casefold().removesuffix("'s"))
    w = re.sub(r"(?<=\w\w)([iy])s(?=(?:e|es|ed|ing|er|ation|ations)$)", r"\1z", w)
    w = ALIKE.get(w, w)
    k = stem(w)
    if k == w and len(w) >= 5 and w.endswith(("ing", "ed")):
        k = w[:-3] if w.endswith("ing") else w[:-2]           # short words the stemmer leaves alone: saved, using
    k = k.removesuffix("e") if len(k) > 3 else k
    return k[:-1] if len(k) > 3 and k[-1] == k[-2] and k[-1] not in "aeiousz" else k


def keys(text: str) -> set[str]:
    return {key(p) for w in re.findall(r"[A-Za-z][A-Za-z'+#-]*", norm(text)) for p in [*w.split("-"), w] if len(p) > 1}


def claim_words(s: str) -> list[str]:
    from .evidence import content_words
    return [w for w in content_words(s) if w.casefold() not in FILLER]


def items(cv: dict):
    """(where, text, src, item) for every free-text claim."""
    if (cv.get("summary") or {}).get("text"):
        yield "Summary", cv["summary"]["text"], cv["summary"].get("src"), cv["summary"]
    for sec in ("experience", "volunteering", "projects", "education"):
        for e in cv.get(sec) or []:
            where = str(e.get("company") or e.get("name") or e.get("degree") or sec)
            for b in e.get("bullets") or []:
                yield where, b.get("text"), b.get("src"), b
            if e.get("note"):
                yield where, e["note"], e.get("note_src"), e
            if e.get("details"):
                yield where, e["details"], e.get("src"), e
    for sec in ("awards", "publications", "additional"):
        for a in cv.get(sec) or []:
            yield sec.title(), a.get("text"), a.get("src"), a


def _judge(text: str, known: set[str], anywhere: set[str]) -> tuple[str, list[str]]:
    words = claim_words(text)
    new = [w for w in words if key(w) not in known]
    nowhere = [w for w in new if key(w) not in anywhere]
    if len(new) >= 2 and len(new) >= 0.5 * len(words):
        return "refused", new
    if nowhere and (len(nowhere) >= 0.5 * len(words) or (len(nowhere) >= 2 and len(nowhere) >= 0.4 * len(words))):
        return "look", nowhere
    return "ok", new


def check(P: data.Person) -> tuple[list[Unit], list[str]]:
    """Every sentence with its verdict, and the problems with `reworded:` entries themselves."""
    sources = P.cv.get("sources") or {}
    texts, words = {}, {}
    for k, rel in sources.items():
        f = P.dir / str(rel)
        texts[k] = evidence_text(f) if f.is_file() and not wanted_wording(f) else ""       # a job ad is never proof
        words[k] = keys(texts[k])
    others = {f.name: keys(evidence_text(f)) for f in own_sources(P)}
    anywhere = set().union(*others.values()) if others else set()
    wish = keys(f"{P.target_role} {P.target_region}")                  # "seeking a Project Engineer role in Dubai" is a wish
    # The summary may also repeat the CV's own job titles, employers and degrees (checks.py proves those), and say what they look for.
    named = keys(" ".join(str(x or "") for sec in ("experience", "volunteering", "education") for e in P.cv.get(sec) or []
                          for x in [e.get("company"), e.get("degree"), e.get("school"), *(r.get("title") for r in data.roles(e))])
                 + " first next paid entry level role position opportunity")
    out, problems, used = [], [], {}
    for where, text, src, item in items(P.cv):
        cited = [k for k in re.split(r"[\s;,]+", str(src or "")) if k in sources]
        known = set().union(wish, *(words[k] for k in cited), named if where == "Summary" else ())
        hay = " ".join(_squash(texts[k]) for k in cited)
        shown = []
        for r in item.get("reworded") or []:
            says, quote = _squash(str((r or {}).get("says") or "")), _squash(str((r or {}).get("quote") or ""))
            why = ("its `says` isn't in the text" if not says or says not in _squash(str(text)) else
                   "its quote is too short (3 words or more)" if len(quote.split()) < 3 else
                   f"its quote isn't in the cited source word for word: {quote!r}" if quote not in hay else
                   "its quote has no word in common with the sentence: ask the person and log their answer"
                   if not ({key(w) for w in claim_words(says)} & keys(quote)) else
                   f"its quote already supports another sentence ({used[quote]!r})" if quote in used else "")
            if why:
                problems.append(f"reworded ({where}, {says[:50]!r}): {why}")
            else:
                used[quote] = says[:50]
                shown.append((says, quote))
        for s in (u.strip() for u in SENTENCE.split(norm(str(text or "")))):
            if not s:
                continue
            u = Unit(where, s, cited=[str(sources[k]) for k in cited])
            # The whole sentence first, then each clause, so a true beginning can't hide an invented ending.
            for part in [s, *(c for c in CLAUSE.split(s) if c != s)]:
                level, new = _judge(part, known, anywhere)
                if level in ("refused", "look") and (hit := next((q for says, q in shown if says in _squash(s) and
                                                        (part is s or _overlap(says, _squash(part)))), None)):
                    level, u.quote = "reworded", hit
                if ("ok", "reworded", "look", "refused").index(level) > ("ok", "reworded", "look", "refused").index(u.level):
                    u.level, u.part, u.new = level, part, new
                if u.level == "refused":
                    break
            if u.level == "refused":
                u.elsewhere = next((n for n, k in others.items() if all(key(w) in k for w in u.new)), "")
            out.append(u)
    return out, problems


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", norm(s)).casefold().strip()


def _overlap(a: str, b: str) -> bool:
    return a in b or b in a


def explain(u: Unit) -> str:
    src = ", ".join(u.cited) or "no source"
    part = "" if u.part == u.sentence else f" (the part \"{u.part[:90]}\")"
    fix = (f"those words are in {u.elsewhere}: if that's where it comes from, add it to `src`" if u.elsewhere else
           "cut it, or ask the person and log their answer; if it's an honest rewording, show the passage with `reworded:`")
    return f"not supported by its source: [{u.where}] \"{u.sentence[:160]}\"{part}. Not in {src}: {', '.join(u.new[:8])}. {fix[0].upper() + fix[1:]}"
