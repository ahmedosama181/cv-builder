"""Load one person's data: profile, CV content, style and (optionally) a role variant."""
from __future__ import annotations

import copy
import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import paths


# Colours by name (style.yaml can say `accent: black`). Black keeps the whole CV in black and greys, with no blue anywhere.
COLOURS = {"blue": "#1F3A5F", "navy": "#1F3A5F", "black": "#1A1A1A", "green": "#1B5E4B", "burgundy": "#7A1F2B", "charcoal": "#2D3748",
           "purple": "#4B2E83"}


class DataError(Exception):
    pass


def load_yaml(p: Path, default=None):
    if not p.exists():
        return copy.deepcopy(default)
    try:
        return yaml.safe_load(p.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        where = f" (line {mark.line + 1}, column {mark.column + 1})" if mark else ""
        raise DataError(f"{p} is not valid YAML{where}: {getattr(e, 'problem', e)}") from None


def dump_yaml(data, p: Path) -> None:
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")


def style_defaults() -> dict:
    return load_yaml(paths.ASSETS / "styles.yaml")["defaults"]


def style_catalogue() -> dict:
    return load_yaml(paths.ASSETS / "styles.yaml")


@dataclass
class Person:
    slug: str
    dir: Path
    profile: dict
    cv: dict
    style: dict                      # merged: defaults ← person style.yaml ← variant style
    style_overrides: dict            # what the person (and variant) changed
    variant: str | None = None
    variant_data: dict = field(default_factory=dict)

    @property
    def target_role(self) -> str:
        return str(self.variant_data.get("target_role") or self.profile.get("target_role") or "CV")

    @property
    def target_region(self) -> str:
        return str(self.variant_data.get("target_region") or self.profile.get("target_region") or "")


def deep_merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


LISTS_OF_ITEMS = ("experience", "volunteering", "projects", "education", "certifications", "skills", "awards", "publications", "additional")
MUST = {"projects": ("name",), "skills": ("group", "items"), "certifications": ("name",), "awards": ("text",), "publications": ("text",), "additional": ("text",)}
HOW = {"bullets": "- {src: ans, text: \"Verb-first sentence.\"}", "roles": "- {title: Job Title, start: Mar 2022, end: Present}"}


def shape_problems(cv) -> list[str]:
    """Mistakes in the shape of cv.yaml (a bullet written as plain text, `numbers` as a list), told in plain words.
    Without this they surface as a Python error with no hint about which line is wrong."""
    if not isinstance(cv, dict):
        return ["cv.yaml must be a set of `key: value` lines, starting with `sources:` and `meta:` (references/data-model.md)"]
    out = []

    def show(x) -> str:
        return f"{str(x)[:40]!r}" if not isinstance(x, (dict, list)) else type(x).__name__

    for k in ("sources", "numbers", "meta", "summary", "experience_earlier"):
        if cv.get(k) not in (None, "") and not isinstance(cv[k], dict):
            out.append(f"`{k}:` must be a set of `key: value` lines, not {show(cv[k])}")
    for sec in LISTS_OF_ITEMS:
        items = cv.get(sec)
        if items in (None, ""):
            continue
        if not isinstance(items, list):
            out.append(f"`{sec}:` must be a list (each item starts with `- `), not {show(items)}")
            continue
        for i, e in enumerate(items):
            if not isinstance(e, dict):
                out.append(f"{sec}[{i}] is plain text ({show(e)}). Each item needs its fields, such as `- {{src: ans, text: \"…\"}}`")
                continue
            for need in MUST.get(sec, ()):
                if not str(e.get(need) or "").strip():
                    out.append(f"{sec}[{i}] has no `{need}:`" + (f" ({show(e.get(MUST[sec][0]))})" if need != MUST[sec][0] and e.get(MUST[sec][0]) else ""))
            for sub in ("bullets", "roles"):
                subs = e.get(sub)
                if subs in (None, ""):
                    continue
                if not isinstance(subs, list):
                    out.append(f"{sec}[{i}].{sub} must be a list, not {show(subs)}")
                    continue
                out += [f"{sec}[{i}].{sub}[{j}] is plain text ({show(b)}). Write it as {HOW[sub]}" for j, b in enumerate(subs) if not isinstance(b, dict)]
    return out


def load(person: str, variant: str | None = None, need_cv: bool = True) -> Person:
    d = paths.person_dir(person)
    if not d.is_dir():
        raise DataError(f"No profile called '{person}' in {paths.data_root()}. "
                        f"Existing: {', '.join(list_people()) or 'none'}")
    if not (d / "profile.yaml").is_file():
        raise DataError(f"{d / 'profile.yaml'} is missing, so this isn't a complete profile. Restore it from a backup (the `.backup/` folder next to it, or the computer's own backups). "
                        f"If there is none, make a new profile with another name and carry the answers over.")
    profile = load_yaml(d / "profile.yaml", {}) or {}
    schema = int(profile.get("schema", 1))
    if schema < paths.SCHEMA:
        raise DataError(f"{person}'s profile uses an older format (schema {schema}). "
                        f"Run: cvb.py migrate {person}  (a backup is made first)")
    if schema > paths.SCHEMA:
        raise DataError(f"{person}'s profile was written by a newer cv-builder (schema {schema}); "
                        "update the skill first")
    cv = load_yaml(d / "cv.yaml", {}) or {}
    if bad := shape_problems(cv):
        raise DataError(f"{d / 'cv.yaml'} has a part that is the wrong shape:\n  - " + "\n  - ".join(bad[:6])
                        + ("\n  (and more)" if len(bad) > 6 else ""))
    if need_cv and not cv.get("meta"):
        raise DataError(f"{d / 'cv.yaml'} has no `meta:` block yet (finish onboarding first)")
    own_style = load_yaml(d / "style.yaml", {}) or {}
    if profile.get("page_limit") and "page_limit" not in own_style:
        own_style["page_limit"] = profile["page_limit"]
    vdata: dict = {}
    if variant:
        vf = d / "variants" / f"{variant}.yaml"
        if not vf.exists():
            raise DataError(f"No variant '{variant}' for {person} ({vf})")
        vdata = load_yaml(vf, {}) or {}
        cv = deep_merge(cv, {k: v for k, v in (vdata.get("override") or {}).items() if k != "meta"})
        if (vdata.get("override") or {}).get("meta"):
            cv["meta"] = {**cv.get("meta", {}), **vdata["override"]["meta"]}
        if bad := shape_problems(cv):
            raise DataError(f"{vf} (the `override:` part) has a part that is the wrong shape:\n  - " + "\n  - ".join(bad[:6]))
    for sec in ("experience", "volunteering", "projects", "education"):      # YAML reads an unquoted 2019 as a number
        for e in cv.get(sec) or []:
            for r in [e, *(e.get("roles") or [])]:
                for k in ("start", "end", "date"):
                    if isinstance(r.get(k), int):
                        r[k] = str(r[k])
    overrides = deep_merge(own_style, vdata.get("style") or {})
    style = deep_merge(style_defaults(), overrides)
    style["accent"] = COLOURS.get(str(style.get("accent", "")).strip().casefold(), style.get("accent"))
    style["region"] = "us" if str(profile.get("spelling", "en-GB")) == "en-US" else "gb"
    return Person(person, d, profile, cv, style, overrides, variant, vdata)


def list_people() -> list[str]:
    root = paths.data_root()
    if not root.exists():
        return []
    return sorted(p.name for p in root.iterdir()
                  if p.is_dir() and not p.name.startswith(("_", ".")) and (p / "profile.yaml").exists())


def config() -> dict:
    return load_yaml(paths.data_root() / "config.yaml", {}) or {}


def set_default(person: str) -> None:
    c = config()
    c["default_person"] = person
    paths.data_root().mkdir(parents=True, exist_ok=True)
    dump_yaml(c, paths.data_root() / "config.yaml")


# ── text helpers shared by build and checks ──────────────────────────────────
def escape_markup(s: str) -> str:
    """Make free text safe for Typst markup. Keeps *bold*; everything else prints literally
    (so 'C#', '@company', '4* hotels', '<5%' or a planted '#read(...)' can never run as code)."""
    from .pdftext import BOLD

    def safe(t: str) -> str:
        return re.sub(r"([#$@<>_~`\[\]=/+*-])", r"\\\1", t.replace("\\", "\\\\"))
    out, at = [], 0
    for m in BOLD.finditer(s := str(s)):
        out += [safe(s[at:m.start()]), "#strong[", safe(m.group(1)), "];"]
        at = m.end()
    return "".join(out + [safe(s[at:])])


def escaped_cv(cv: dict) -> dict:
    """What the template prints: jobs split into one entry per title, free text made safe."""
    from . import facts
    out = copy.deepcopy(cv)
    m = out.get("meta") or {}
    m["links"] = {k: facts.link(m[k]) for k in ("linkedin", "website") if m.get(k)}
    m.update({k: facts.address(m[k]) for k in ("linkedin", "website") if m.get(k)})
    for sec in ("experience", "volunteering"):
        if out.get(sec):
            out[sec] = [x for e in out[sec] for x in entries(e)]
    if out.get("summary", {}).get("text"):
        out["summary"]["text"] = escape_markup(out["summary"]["text"])
    for sec in ("experience", "volunteering", "projects", "education"):
        for e in out.get(sec) or []:
            for b in e.get("bullets") or []:
                b["text"] = escape_markup(b.get("text", ""))
    for sec in ("awards", "publications", "additional"):
        for a in out.get(sec) or []:
            a["text"] = escape_markup(a.get("text", ""))
    if out.get("experience_earlier", {}).get("text"):
        out["experience_earlier"]["text"] = escape_markup(out["experience_earlier"]["text"])
    return out


def roles(e: dict) -> list[dict]:
    return e.get("roles") or [{"title": e.get("title", ""), "start": e.get("start", ""), "end": e.get("end", "")}]


def entries(e: dict) -> list[dict]:
    """The job as it is printed: one entry per title, each with its own dates and bullets, and the employer on every one.
    Parsers expect one title, one employer and one date range per job, so a promotion is printed as two entries."""
    rs, shared = roles(e), {k: v for k, v in e.items() if k not in ("roles", "bullets", "note", "title", "start", "end")}
    out = []
    for i, r in enumerate(rs):
        mine = [b for b in e.get("bullets") or [] if len(rs) == 1 or same_title(b.get("role"), r.get("title"))]
        out.append({**shared, "title": r.get("title", ""), "start": r.get("start", ""), "end": r.get("end", ""), "bullets": mine,
                    **({"note": e["note"]} if i == 0 and e.get("note") is not None else {})})
    return out


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _month_no(s, end: bool) -> int | None:
    """A month as one running number. A year alone counts from its middle, so "2010 to 2015" is five years, not four or six."""
    s = str(s or "").strip()
    if s == "Present":
        t = dt.date.today()
        return t.year * 12 + t.month
    if m := re.fullmatch(r"([A-Z][a-z]{2}) ((?:19|20)\d\d)", s):
        return int(m[2]) * 12 + MONTHS.index(m[1]) + 1 if m[1] in MONTHS else None
    return int(s) * 12 + (6 if end else 7) if re.fullmatch(r"(?:19|20)\d\d", s) else None


def years_worked(cv: dict, titles: list[str] | None = None) -> int:
    """Full years in the jobs on the CV: gaps don't count, and jobs held at the same time count once.
    `titles`: only the jobs whose title contains one of these."""
    months: set[int] = set()

    def add(start, end) -> None:
        a, b = _month_no(start, False), _month_no(end, True)
        if a and b:
            months.update(range(a, max(a + 5, b) + 1) if str(start) == str(end) and len(str(start)) == 4 else range(a, b + 1))

    for e in cv.get("experience") or []:
        for r in roles(e):
            if titles is None or any(t.casefold() in str(r.get("title", "")).casefold() for t in titles):
                add(r.get("start"), r.get("end"))
    if titles is None:                                    # "Earlier career (2002–2010): …"
        text = str((cv.get("experience_earlier") or {}).get("text", ""))
        spans = re.findall(r"(?<!\d)((?:19|20)\d\d)\s*(?:–|-|to)\s*((?:19|20)\d\d)(?!\d)", text)
        for a, b in spans:
            add(a, b)
        lone = re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", text)
        if lone and not spans:                            # a first year only: that work ran up to the first job listed
            first = int(min(lone)) * 12 + 7
            months.update(range(first, min(months, default=first)))
    return len(months) // 12


def same_title(a, b) -> bool:
    return " ".join(str(a or "").split()).casefold() == " ".join(str(b or "").split()).casefold()


def role_problems(cv: dict) -> list[str]:
    """Bullets that don't say which title they belong to. Printed under the wrong title, a true sentence becomes a false one."""
    out = []
    for sec in ("experience", "volunteering"):
        for e in cv.get(sec) or []:
            titles = [str(r.get("title") or "") for r in roles(e)]
            if len({t.casefold() for t in titles}) < len(titles):
                out.append(f"{e.get('company')}: the same job title is listed twice. Write each period as its own job (its own `- company:` item)")
                continue
            for b in e.get("bullets") or []:
                who = b.get("role")
                if (who is None and len(titles) == 1) or any(same_title(who, t) for t in titles):
                    continue
                text = f"\"{str(b.get('text'))[:60]}\""
                out.append(f"{e.get('company')}: `role: {who}` isn't one of the job titles there ({', '.join(titles)}): {text}" if who is not None else
                           f"{e.get('company')} has {len(titles)} job titles, so each bullet needs `role:` with the title it belongs to: {text}. "
                           "Look in the person's material, or ask them. For work done in every title, use the newest one and say so in the sentence (\"In both roles, …\")")
    return out
