"""Load one person's data: profile, CV content, style and (optionally) a role variant."""
from __future__ import annotations

import copy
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


def load(person: str, variant: str | None = None, need_cv: bool = True) -> Person:
    d = paths.person_dir(person)
    if not d.is_dir():
        raise DataError(f"No profile called '{person}' in {paths.data_root()}. "
                        f"Existing: {', '.join(list_people()) or 'none'}")
    profile = load_yaml(d / "profile.yaml", {}) or {}
    schema = int(profile.get("schema", 1))
    if schema < paths.SCHEMA:
        raise DataError(f"{person}'s profile uses an older format (schema {schema}). "
                        f"Run: cvb.py migrate {person}  (a backup is made first)")
    if schema > paths.SCHEMA:
        raise DataError(f"{person}'s profile was written by a newer cv-builder (schema {schema}); "
                        "update the skill first")
    cv = load_yaml(d / "cv.yaml", {}) or {}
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
MARKUP_FIELDS = ("summary", "experience", "volunteering", "projects", "education", "awards", "publications")


def escape_markup(s: str) -> str:
    """Make free text safe for Typst markup. Keeps *bold*; everything else prints literally
    (so 'C#', '@company', '<5%' or a planted '#read(...)' can never run as code)."""
    s = str(s).replace("\\", "\\\\")
    return re.sub(r"([#$@<>_~`\[\]=/+-])", r"\\\1", s)


def escaped_cv(cv: dict) -> dict:
    out = copy.deepcopy(cv)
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
