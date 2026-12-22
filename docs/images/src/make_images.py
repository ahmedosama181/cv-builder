#!/usr/bin/env python3
"""Make the README images. SVGs are written by hand here; the before/after picture shows the
old CV of Zein Zeshan (invented, benchmarks/people/zein/) and the one the skill built from it. Run: .venv/bin/python docs/images/src/make_images.py"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pypdfium2 as pdfium
import typst

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
REPO = OUT.parents[1]
NAVY, INK, MUTED, LINE, PAPER, TINT = "#1F3A5F", "#16202C", "#5A6778", "#D5DDE7", "#FFFFFF", "#F3F6FA"
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
DARK = {NAVY: "#A9C7EC", INK: "#E8EEF6", MUTED: "#9DABBD", LINE: "#33424F", PAPER: "#1A2430", TINT: "#121A23"}


def svg(w: int, h: int, title: str, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{title}" font-family="{FONT}">\n<title>{title}</title>\n{body}\n</svg>\n')


def save(name: str, s: str) -> None:
    (OUT / f"{name}-light.svg").write_text(s, encoding="utf-8")
    import re
    (OUT / f"{name}-dark.svg").write_text(re.sub("|".join(DARK), lambda m: DARK[m.group(0)], s), encoding="utf-8")


def mark(x: float, y: float, k: float = 1.0) -> str:
    """The logo: a page whose lines are joined to a source point."""
    return (f'<g transform="translate({x} {y}) scale({k})" fill="none" stroke="{NAVY}" stroke-width="5" stroke-linecap="round" '
            f'stroke-linejoin="round"><path d="M14 4h44l18 18v66a6 6 0 0 1-6 6H14a6 6 0 0 1-6-6V10a6 6 0 0 1 6-6z"/>'
            f'<path d="M58 4v18h18"/><path d="M24 42h26M24 57h36M24 72h18"/>'
            f'<path d="M56 74l8 8 17-19" stroke="#2E9E6B" stroke-width="7"/></g>')


def icon() -> None:
    """The plugin icon, 512 px."""
    s = svg(512, 512, "cv-builder", f'<rect width="512" height="512" fill="{TINT}"/>' + mark(76, 70, 4.0))
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "a.svg").write_text(s, encoding="utf-8")
        (Path(td) / "a.typ").write_text('#set page(width: 512pt, height: 512pt, margin: 0pt)\n#image("a.svg", width: 512pt)', encoding="utf-8")
        typst.compile(str(Path(td) / "a.typ"), output=str(REPO / ".claude-plugin" / "icon.png"), format="png", ppi=72)


def banner() -> None:
    b = (f'<rect x="1" y="1" width="1198" height="278" rx="20" fill="{TINT}" stroke="{LINE}"/>' + mark(84, 78, 1.28) +
         f'<text x="232" y="132" font-size="64" font-weight="700" fill="{INK}" letter-spacing="-1.5">cv-builder</text>'
         f'<text x="234" y="176" font-size="26" fill="{MUTED}">A CV built from your own material.</text>'
         f'<text x="234" y="210" font-size="26" fill="{MUTED}">Every line has a source.</text>')
    # What you give → what you get
    for t, y in (("Your old CV", 32), ("LinkedIn profile", 73), ("Job ad", 114), ("Your answers", 200)):
        b += (f'<rect x="690" y="{y}" width="190" height="35" rx="8" fill="{PAPER}" stroke="{LINE}"/>'
              f'<text x="785" y="{y + 23.5}" font-size="17" text-anchor="middle" fill="{INK}">{t}</text>')
    b += (f'<text x="785" y="169" font-size="15" text-anchor="middle" fill="{MUTED}">any of these, or none</text>'
          f'<text x="785" y="193" font-size="20" font-weight="600" text-anchor="middle" fill="{NAVY}">+</text>')
    b += (f'<path d="M902 134h58m-13-13l13 13-13 13" fill="none" stroke="{NAVY}" stroke-width="4" stroke-linecap="round" '
          f'stroke-linejoin="round"/>')
    x, y = 988, 36
    b += (f'<rect x="{x}" y="{y}" width="140" height="186" rx="8" fill="{PAPER}" stroke="{NAVY}" stroke-width="2"/>'
          f'<rect x="{x + 35}" y="{y + 16}" width="70" height="9" rx="4.5" fill="{NAVY}"/>'
          f'<rect x="{x + 25}" y="{y + 31}" width="90" height="5" rx="2.5" fill="{LINE}"/>')
    for k, (dy, w) in enumerate([(52, 34), (64, 108), (74, 96), (94, 34), (106, 108), (116, 100), (126, 72), (146, 34), (158, 92)]):
        b += f'<rect x="{x + 16}" y="{y + dy}" width="{w}" height="5" rx="2.5" fill="{NAVY if w == 34 else LINE}"/>'
    b += (f'<circle cx="{x + 136}" cy="{y + 180}" r="17" fill="#2E9E6B"/><path d="M{x + 128} {y + 180}l6 6 11-12" fill="none" stroke="#FFFFFF" '
          f'stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>'
          f'<text x="{x + 70}" y="{y + 212}" font-size="17" font-weight="600" text-anchor="middle" fill="{INK}">Your new CV</text>')
    save("banner", svg(1200, 280, "cv-builder: your old CV, LinkedIn profile, a job ad and your answers become your new CV. Every line has a source.", b))


def how() -> None:
    steps = [("1", "You give", ["old CV, LinkedIn,", "job ad: any of them,", "or none"]),
             ("2", "It asks", ["what's missing,", "until there's enough", "for a good CV"]),
             ("3", "It writes", ["a source for every", "bullet, number", "and date"]),
             ("4", "It checks", ["facts, layout and", "reading order;", "fails if one breaks"]),
             ("5", "You get", ["a PDF, plain text,", "and a list of", "honest gaps"])]
    w, gap, b = 208, 30, ""
    for i, (n, t, ls) in enumerate(steps):
        x = 20 + i * (w + gap)
        b += (f'<rect x="{x}" y="20" width="{w}" height="176" rx="14" fill="{TINT}" stroke="{LINE}"/>'
              f'<circle cx="{x + 34}" cy="54" r="15" fill="{NAVY}"/><text x="{x + 34}" y="59.5" font-size="16" font-weight="700" '
              f'text-anchor="middle" fill="{PAPER}">{n}</text>'
              f'<text x="{x + 58}" y="61" font-size="20" font-weight="700" fill="{INK}">{t}</text>')
        b += "".join(f'<text x="{x + 20}" y="{102 + k * 26}" font-size="18" fill="{MUTED}">{v}</text>' for k, v in enumerate(ls))
        if i < 4:
            b += (f'<path d="M{x + w + 6} 108h14m-6-6l6 6-6 6" fill="none" stroke="{NAVY}" stroke-width="2.5" stroke-linecap="round" '
                  f'stroke-linejoin="round"/>')
    b += (f'<g fill="none" stroke="{NAVY}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
          f'<path d="M838 202v24a8 8 0 0 1-8 8H760M436 234H370a8 8 0 0 1-8-8v-20" stroke-dasharray="1 6"/><path d="M355 209l7-7 7 7"/></g>'
          f'<text x="598" y="240" font-size="18" text-anchor="middle" fill="{MUTED}">no source? it asks you, or leaves it out</text>')
    save("how-it-works", svg(1200, 262, "How it works: you give material, it asks what is missing, writes with sources, checks, and "
                                        "delivers a PDF. Anything without a source is asked about or left out.", b))


def old_cv(text: str) -> str:
    """The old CV the way people really make them: a plain Word look."""
    esc = lambda t: "".join("\\" + c if c in "\\#$*_`<>@[]=~" else c for c in t)               # noqa: E731
    out = ["""#set page(paper: "a4", margin: (x: 2.3cm, y: 1.9cm))
#set text(font: "Libertinus Serif", size: 11.2pt)
#set par(leading: 0.62em, spacing: 0.62em)
#set list(indent: 1em, spacing: 0.62em)"""]
    lines = text.splitlines()
    for i, line in enumerate(lines):
        dated = [bool(re.search(r"(?:19|20)\d\d - (?:Present|\w+ ?\d*)$", x)) for x in (line, "".join(lines[i + 1:i + 2]))]
        if i < 2:
            out.append(f"#align(center, text(size: {18 if i == 0 else 13}pt, weight: \"bold\")[{esc(line)}])")
        elif not line.strip():
            out.append("#v(0.55em)")
        elif line.isupper():
            out.append(f"#underline(text(weight: \"bold\")[{esc(line)}])\n")
        elif line.startswith("- "):
            out.append(f"- {esc(line[2:])}")
        elif dated[1] and not dated[0] and line.count(",") > 1:
            out.append(f"*{esc(line)}*\n")
        else:
            out.append(esc(line) + "\n")
    return "\n".join(out)


def before_after() -> None:
    """An invented person's old CV next to the one the skill built."""
    who = REPO / "benchmarks" / "people" / "zein"
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        env = dict(os.environ, CV_DATA_ROOT=str(t / "data"), CVB_UPDATE_CHECK="off")
        import shutil
        shutil.copytree(who / "result", t / "data" / "zein")
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "cvb.py"), "build", "zein"], env=env, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout
        pdf = next((t / "data" / "zein" / "output").glob("*.pdf"))
        (t / "old.typ").write_text(old_cv((who / "cv.txt").read_text(encoding="utf-8")), encoding="utf-8")
        typst.compile(str(t / "old.typ"), output=str(t / "old.pdf"), root=td)
        from PIL import Image, ImageDraw, ImageFont
        fonts = REPO / "assets" / "fonts" / "lato"
        bold, plain = ImageFont.truetype(str(fonts / "Lato-Bold.ttf"), 46), ImageFont.truetype(str(fonts / "Lato-Regular.ttf"), 38)
        w, shown, top, gap = 1020, 1185, 150, 50              # page width, visible height (the empty foot runs off the edge)
        im = Image.new("RGB", (2 * w + 3 * gap, top + shown), "#E3EAF3")
        d = ImageDraw.Draw(im)
        for i, (f, label, sub, colour) in enumerate(((t / "old.pdf", "Before", "the old CV", "#7C8797"),
                                                     (pdf, "After", "built with cv-builder", "#2E9E6B"))):
            x = gap + i * (w + gap)
            page = pdfium.PdfDocument(str(f))[0]
            pic = page.render(scale=4).to_pil().convert("RGB")
            pic = pic.resize((w, round(pic.height * w / pic.width)), Image.Resampling.LANCZOS).crop((0, 0, w, shown))
            tw = d.textlength(label, font=bold)
            d.rounded_rectangle((x, 40, x + tw + 48, 112), 14, fill=colour)
            d.text((x + 24, 76), label, font=bold, fill="white", anchor="lm")
            d.text((x + tw + 72, 77), sub, font=plain, fill="#4A5768", anchor="lm")
            d.rectangle((x + 8, top + 8, x + w + 8, top + shown), fill="#C6D1DF")
            im.paste(pic, (x, top))
            d.rectangle((x, top, x + w, top + shown + 2), outline="#B7C4D3", width=2)
        im.quantize(220, dither=Image.Dither.NONE).save(OUT / "before-after.png", optimize=True)


if __name__ == "__main__":
    icon()
    banner()
    how()
    before_after()
