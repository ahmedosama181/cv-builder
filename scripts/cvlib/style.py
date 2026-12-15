"""Per-person layout choices (style.yaml), with pros/cons and ATS warnings."""
from __future__ import annotations

import re

import yaml

from . import data

FONTS = {"Lato", "Carlito", "Libertinus Serif"}
SECTIONS = ["summary", "experience", "volunteering", "projects", "skills", "education",
            "certifications", "awards", "publications", "languages", "additional"]
NO_PHOTO_REGIONS = ("uk", "united kingdom", "us", "usa", "united states", "canada", "ireland", "australia",
                    "new zealand")


def region_has(region: str, names) -> bool:
    return any(re.search(r"(?<![a-z])" + re.escape(n) + r"(?![a-z])", region) for n in names)


def luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_on_white(hex_colour: str) -> float:
    return 1.05 / (luminance(hex_colour) + 0.05)


def validate(st: dict) -> list[str]:
    """Hard errors: the build refuses these."""
    errs = []
    if st.get("font") not in FONTS:
        errs.append(f"font must be one of {sorted(FONTS)}")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(st.get("accent", ""))):
        errs.append("accent must be a hex colour like #1F3A5F")
    elif contrast_on_white(st["accent"]) < 4.5:
        errs.append(f"accent {st['accent']} is too pale to read (contrast {contrast_on_white(st['accent']):.1f}:1, "
                    "needs 4.5:1 or more)")
    try:
        size = float(st.get("text_size"))
        if not 9.5 <= size <= 11.5:
            errs.append("text_size must be between 9.5 and 11.5")
    except (TypeError, ValueError):
        errs.append("text_size must be a number")
    if st.get("paper") not in ("a4", "us-letter"):
        errs.append("paper must be a4 or us-letter")
    if int(st.get("page_limit") or 0) not in (1, 2, 3):
        errs.append("page_limit must be 1, 2 or 3")
    unknown = [s for s in st.get("section_order") or [] if s not in SECTIONS]
    if unknown:
        errs.append(f"unknown sections in section_order: {unknown} (known: {SECTIONS})")
    missing = [s for s in SECTIONS if s not in (st.get("section_order") or [])]
    if missing:
        errs.append(f"section_order must list every section (hide them with `hidden:` instead); missing {missing}")
    return errs


def ats_warnings(st: dict, profile: dict) -> list[str]:
    out = []
    cat = data.style_catalogue()
    region = str(profile.get("target_region", "")).casefold()
    if st.get("photo"):
        msg = "photo is on: many ATS ignore images, and UK/US/Canada/Ireland/Australia recruiters may reject CVs with photos"
        if region_has(region, NO_PHOTO_REGIONS):
            msg += f" (target region '{profile.get('target_region')}' expects NO photo)"
        out.append(msg)
    if int(st.get("page_limit") or 2) == 3:
        out.append("3-page limit: above the recommended maximum of 2 pages (most recruiters stop after page 2). "
                   "Only keep it if the person insisted after this warning; keep aiming for 2")
    if float(st.get("text_size", 10.2)) < 10:
        out.append("text below 10pt is hard to read for some recruiters")
    order = [s for s in st["section_order"] if s not in (st.get("hidden") or [])]
    level = str(profile.get("experience_level") or "").casefold()
    if ("experience" in order and "education" in order and order.index("education") < order.index("experience")
            and level not in ("student", "early")):
        out.append("education before experience: right for students/fresh graduates, unusual after ~3 years of work")
    for s in ("experience", "education"):
        if s in (st.get("hidden") or []):
            out.append(f"'{s}' is hidden: ATS and recruiters look for it first")
    for key, t in (st.get("titles") or {}).items():
        if t not in cat["standard_titles"].get(key, []):
            out.append(f"heading '{t}' is not a standard ATS heading for {key}; "
                       f"use one of {cat['standard_titles'].get(key)}")
    us = region_has(region, ("us", "usa", "united states", "canada"))
    if st.get("paper") == "a4" and us:
        out.append("US/Canada usually use US Letter paper (style: paper: us-letter)")
    if st.get("paper") == "us-letter" and region and not us:
        out.append("outside the US/Canada, A4 is standard")
    return out


def show(person: str, variant: str | None, mode: str, sets: list[str]) -> int:
    P = data.load(person, variant, need_cv=False)
    target = P.dir / ("style.yaml" if not variant else f"variants/{variant}.yaml")
    if mode == "options":
        cat = data.style_catalogue()
        print(yaml.safe_dump(cat["options"], sort_keys=False, allow_unicode=True, width=110))
        print("Sections (order/visibility):", ", ".join(SECTIONS))
        print("Standard headings:", yaml.safe_dump(cat["standard_titles"], sort_keys=False, width=110))
        return 0
    if mode == "set":
        own = data.load_yaml(P.dir / "style.yaml", {}) or {}
        vdata = data.load_yaml(target, {}) if variant else None
        bucket = (vdata.setdefault("style", {}) if variant else own)
        for kv in sets:
            if kv == "reset":
                bucket.clear()
                continue
            if "=" not in kv:
                print(f"✗ expected key=value, got {kv!r}")
                return 2
            k, v = kv.split("=", 1)
            val = yaml.safe_load(v) if v else None
            if k == "photo" and val and not (P.dir / str(val)).is_file():
                print(f"✗ photo file not found: {P.dir / str(val)}")
                return 2
            bucket[k] = val
        merged = data.deep_merge(data.style_defaults(), data.deep_merge(own, (vdata or {}).get("style") or {}))
        merged["region"] = P.style["region"]
        errs = validate(merged)
        if errs:
            print("✗ Not saved:\n  - " + "\n  - ".join(errs))
            return 1
        data.dump_yaml(vdata if variant else own, target)
        print(f"✓ Saved {target}")
        for w in ats_warnings(merged, P.profile):
            print(f"  ⚠ {w}")
        return 0
    # show / check
    st = P.style
    defaults = data.style_defaults()
    print(f"Style for {person}{' (variant ' + variant + ')' if variant else ''}:")
    for k in ("font", "accent", "text_size", "paper", "page_limit", "photo", "section_order", "hidden", "titles"):
        mark = "" if st.get(k) == defaults.get(k) else "   ← changed"
        print(f"  {k}: {st.get(k)}{mark}")
    errs = validate(st)
    warns = ats_warnings(st, P.profile)
    for e in errs:
        print(f"  ✗ {e}")
    for w in warns:
        print(f"  ⚠ {w}")
    if not errs and not warns:
        print("  ✓ ATS-safe (approved layout or safe changes only)")
    return 1 if errs else 0

