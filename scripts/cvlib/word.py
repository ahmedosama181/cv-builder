"""The same CV as an editable Word file.

The finished PDF is the measure: every paragraph here is placed where the PDF has it (line height, space above, page
breaks), with the same fonts built into the file. Saved as PDF from Word it has the same lines on the same pages.
It keeps the PDF's ATS rules: one column, real text, real headings and lists, no tables, no text boxes.
"""
from __future__ import annotations

import datetime as dt
import io
import re
import uuid
from pathlib import Path

import pdfplumber
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Emu, Pt, RGBColor

from . import data, facts, paths
from .pdftext import BOLD

INK = "1A1A1A"
CM = 72 / 2.54
MX = 1.7 * CM
TOP = 1.4 * CM - 10                              # a little higher than in the PDF: Word needs room above the first line
FONT_FILES = {"Lato": "lato/Lato", "Carlito": "carlito/Carlito"}
# Where Word puts the baseline inside a line of exact height: (ascent, descent) of each font, per em (its hhea table).
METRICS = {"Lato": (0.987, 0.213), "Carlito": (0.952, 0.269)}


class WordError(Exception):
    pass


class Run:
    def __init__(self, text, bold=False, italic=False, size=None, color=INK, link=None, underline=False):
        self.text, self.bold, self.italic, self.size = str(text), bold, italic, size
        self.color, self.link, self.underline = color, link, underline
        self.adjust: dict[int, int] = {}             # character → letter spacing (1/20 pt) that keeps the PDF's line breaks
        self.solid: set[int] = set()                 # hyphens that must not end a line
        self.breaks: set[int] = set()                # characters that start a new line where Word wouldn't break


class Para:
    def __init__(self, kind: str, runs: list[Run], right: list[Run] | None = None, **kw):
        self.kind, self.runs, self.right = kind, runs, right or []
        self.right_x: float | None = None            # where `right` starts on the same line; None: it starts a new line
        self.keep = kw.get("keep", False)            # stay on the page with the next paragraph
        self.lines: list[tuple[int, float, float]] = []    # (page, baseline, x) of each printed line
        self.rule = None


def rich(text: str, **kw) -> list[Run]:
    """'plain *bold* plain' → runs."""
    parts = BOLD.split(re.sub(r"\s+", " ", str(text)).strip())                 # the bold parts are the odd ones
    return [Run(t, bold=i % 2 == 1, **kw) for i, t in enumerate(parts) if t]


def paragraphs(cv: dict, st: dict) -> list[Para]:
    """What the template prints, in the same order (assets/template/cv.typ)."""
    m = dict(cv["meta"], links={k: facts.link(cv["meta"][k]) for k in ("linkedin", "website") if cv["meta"].get(k)})
    m.update({k: facts.address(m[k]) for k in m["links"]})
    size, accent = float(st["text_size"]), st["accent"].lstrip("#")
    muted = "4D4D4D" if accent.upper() == INK else "4A5568"          # as in the template
    titles, out = st.get("titles") or {}, []

    def heading(key, default):
        out.append(Para("heading", [Run(str(titles.get(key, default)).upper(), bold=True, size=11, color=accent)], keep=True))

    def bullets(items):
        for b in items or []:
            out.append(Para("bullet", rich(b["text"])))

    def dates(a, b):
        return str(a) if str(a) == str(b) else f"{a} – {b}"

    out.append(Para("name", [Run(m["name"], bold=True, size=21, color=accent)]))
    out.append(Para("headline", [Run(m["headline"], bold=True, size=11.5, color=muted)]))
    contact = [(m.get("location"), None), (m.get("phone"), None), (m.get("email"), f"mailto:{m.get('email')}"),
               (m.get("linkedin"), m["links"].get("linkedin")), (m.get("website"), m["links"].get("website"))]
    runs: list[Run] = []
    for text, url in contact:
        if text:
            runs += ([Run(" | ", size=9.6)] if runs else []) + [Run(text, size=9.6, link=url)]
    out.append(Para("contact", runs))

    def at_place(name, e, keep):
        place = " | ".join(str(e[k]) for k in ("location", "mode") if e.get(k) is not None)
        return Para("line", [Run(name, color=muted)], [Run(place, color=muted)] if place else None, keep=keep)

    def jobs(items):
        for e in (x for item in items for x in data.entries(item)):
            lines = [Para("jobtitle", [Run(e["title"], bold=True, size=10.6)], [Run(dates(e["start"], e["end"]), bold=True, color=muted)], keep=True),
                     at_place(e["company"], e, True)]
            if e.get("note") is not None:
                lines.append(Para("line", [Run(e["note"], italic=True, color=muted)], keep=True))
            if not e.get("bullets"):
                lines[-1].keep = False
            out.extend(lines)
            bullets(e.get("bullets"))

    def simple(key):
        for a in cv[key]:
            out.append(Para("bullet", rich(a["text"])))

    for key in st["section_order"]:
        if key in (st.get("hidden") or []) or not cv.get(key):
            continue
        if key == "summary":
            heading(key, "Summary")
            out.append(Para("text", rich(cv["summary"]["text"])))
        elif key == "experience":
            heading(key, "Experience")
            jobs(cv["experience"])
            if cv.get("experience_earlier") is not None:
                out.append(Para("text", [Run(f"{titles.get('experience_earlier', 'Earlier career')}:", bold=True), Run(" ")]
                                + rich(cv["experience_earlier"]["text"])))
        elif key == "volunteering":
            heading(key, "Volunteering")
            jobs(cv["volunteering"])
        elif key == "projects":
            heading(key, "Projects")
            for p in cv["projects"]:
                out.append(Para("line", [Run(p["name"], bold=True)], [Run(p["date"], color=muted)] if p.get("date") else None, keep=bool(p.get("bullets"))))
                bullets(p.get("bullets"))
        elif key == "skills":
            heading(key, "Skills")
            for s in cv["skills"]:
                out.append(Para("skill", [Run(f"{s['group']}:", bold=True), Run(" " + str(s["items"]))]))
        elif key == "education":
            heading(key, "Education")
            for ed in cv["education"]:
                start, end = str(ed.get("start") or ""), str(ed.get("end") or "")
                out.append(Para("line", [Run(ed["degree"], bold=True)], [Run(f"{start} – {end}" if start else end, bold=True, color=muted)], keep=True))
                more = bool(ed.get("details") or ed.get("bullets"))
                out.append(at_place(ed["school"], ed, more))
                if ed.get("details"):
                    out.append(Para("line", [Run(ed["details"])], keep=bool(ed.get("bullets"))))
                bullets(ed.get("bullets"))
        elif key == "certifications":
            heading(key, "Professional Certifications")
            for c in cv["certifications"]:
                url = c.get("url")
                rest = "".join(f" | {c[k]}" for k in ("issuer", "date") if str(c.get(k) or ""))
                out.append(Para("bullet", [Run(c["name"], bold=True, color=accent if url else INK, link=url, underline=bool(url))]
                                + ([Run(rest)] if rest else [])))
        elif key in ("awards", "publications"):
            heading(key, key.title())
            simple(key)
        elif key == "languages":
            heading(key, "Languages")
            out.append(Para("text", [Run(cv["languages"]["text"])]))
        elif key == "additional":
            heading(key, "Additional Information")
            for a in cv["additional"]:
                out.append(Para("line", rich(a["text"])))
    for p in out:
        for r in p.runs + p.right:
            r.size = r.size or size
    return out


# ── reading the PDF ──────────────────────────────────────────────────────────
SAME = {"’": "'", "‘": "'", "“": '"', "”": '"', "‑": "-", "\u00a0": " "}


def measure(pdf: Path, paras: list[Para]) -> dict:
    """Give every paragraph the printed position of its lines, by walking the PDF's characters in reading order."""
    chars, rules, photo = [], [], None
    with pdfplumber.open(str(pdf)) as doc:
        size = (float(doc.pages[0].width), float(doc.pages[0].height))
        for n, page in enumerate(doc.pages):
            h = float(page.height)
            for c in page.chars:
                for t in c["text"]:
                    if t.strip():
                        chars.append((t, n, h - c["matrix"][5], c["x0"], c["x1"]))
            rules += [(n, ln["top"]) for ln in [*page.lines, *page.rects] if ln["x1"] - ln["x0"] > 300]
            for im in page.images:
                photo = (im["x0"], im["top"], im["x1"] - im["x0"], im["bottom"] - im["top"])
    i = 0
    for p in paras:
        if p.kind == "bullet":
            if i >= len(chars) or chars[i][0] != "•":
                raise WordError(f"can't find the bullet {p.runs[0].text[:40]!r} in the PDF")
            p.marker_x = chars[i][3]
            i += 1
        printed = []                                      # (run, index, x0, x1, line) of every printed character
        for r in p.runs + p.right:
            fixed, k = [], 0
            while k < len(r.text):
                ch = r.text[k]
                if not ch.strip():
                    fixed.append(ch)
                    k += 1
                    continue
                if i >= len(chars):
                    raise WordError(f"the PDF ends before {r.text[:40]!r}")
                t, page, base, x0, x1 = chars[i]
                if t == "…" and r.text[k:k + 3] == "...":
                    k += 2
                elif SAME.get(t, t) != SAME.get(ch, ch):
                    raise WordError(f"the PDF has {t!r} where the CV has {ch!r} (near {r.text[:50]!r})")
                if not p.lines or (page, round(base, 1)) != (p.lines[-1][0], round(p.lines[-1][1], 1)):
                    p.lines.append((page, base, x0))
                elif p.right and r is p.right[0] and p.right_x is None and not fixed:
                    p.right_x = x0
                printed.append((r, len(fixed), x0, x1, len(p.lines)))
                fixed.append(t)                           # the printed character: curly quotes as in the PDF
                i, k = i + 1, k + 1
            r.text = "".join(fixed)
        if not p.right and p.kind not in ("name", "headline", "contact"):
            _same_breaks(printed, size[0] - MX)
    if i != len(chars):
        raise WordError(f"{len(chars) - i} character(s) of the PDF are not in the Word file, from {''.join(c[0] for c in chars[i:i + 30])!r}")
    for p in paras:
        if p.kind == "heading":
            page, base, _ = p.lines[0]
            p.rule = min((y - base for n, y in rules if n == page and 0 < y - base < 20), default=None)
    return {"size": size, "photo": photo}


SAFE = 0.8                                       # points a line may be off before Word would break it elsewhere


def _same_breaks(printed: list, right: float) -> None:
    """Where a line only just fits (or the next word only just doesn't), nudge the letter spacing by 1/20 pt, unseen by the eye,
    so Word breaks the line at the same word as the PDF."""
    lines: dict[int, list] = {}
    for c in printed:
        lines.setdefault(c[4], []).append(c)
    nums = sorted(lines)
    for a, b in zip(nums, [*nums[1:], None]):
        line = lines[a]
        error = word_size(line[0][0].size)[2] / line[0][0].size - 1
        room = right - line[-1][3] - (line[-1][3] - line[0][2]) * error           # space left at the end of this line
        if b is None:                                    # the last line only has to fit
            for c in line[:round((SAFE - room) * 20 + 0.5) if room < SAFE else 0]:
                c[0].adjust[c[1]] = -1
            break
        nxt = lines[b]
        (lr, li, *_), (nr, ni, *_) = line[-1], nxt[0]
        glued = lr is nr and ni == li + 1                # no space between: the PDF broke inside a word
        if glued and lr.text[li] not in "-–—":
            nr.breaks.add(ni)
            continue
        space = 0 if glued else 0.2 * lr.size
        word = [nxt[0]]                                  # what Word could pull up: the next word, or its part up to a hyphen
        for p, q in zip(nxt, nxt[1:]):
            if q[0] is not p[0] or q[1] != p[1] + 1:
                break
            word.append(q)
        hyphens = [c for c in word[:-1] if c[0].text[c[1]] == "-"]
        if any(c[3] - nxt[0][2] + space < room + SAFE for c in hyphens):
            for c in hyphens:
                c[0].solid.add(c[1])
            hyphens = []
        first = (hyphens[0] if hyphens else word[-1])[3] - nxt[0][2] + space
        steps = 0
        if room < SAFE:
            steps = -round((SAFE - room) * 20 + 0.5)
        elif first - room < SAFE:
            steps = min(round((SAFE - (first - room)) * 20 + 0.5), round((room - SAFE / 2) * 20))
        for c in line[:abs(steps)]:
            c[0].adjust[c[1]] = 1 if steps > 0 else -1


# ── writing the Word file ────────────────────────────────────────────────────
def _twips(pt: float) -> int:
    return round(pt * 20)


def word_size(size: float) -> tuple[float, int, float]:
    """Word knows half points only. 10.2 pt becomes 10 pt at 102% width, so every line is as long as in the PDF."""
    options = [(h / 2, w) for h in range(int(size * 2) - 1, int(size * 2) + 3) for w in range(95, 106)]
    h, w = min(options, key=lambda o: (round(abs(o[0] * o[1] / 100 / size - 1), 3), abs(o[1] - 100)))
    return h, w, h * w / 100


def above(height: float, size: float, font: str) -> float:
    """Distance from the top of a line of exact `height` to its baseline, as Word draws it."""
    asc, desc = METRICS.get(font, METRICS["Lato"])
    return height - desc * size - (height - (asc + desc) * size) * 0.2


def write(cv: dict, st: dict, pdf: Path, dest: Path, photo: Path | None = None) -> list[str]:
    """Write `dest`. Returns notes for the person (an empty list when all is as in the PDF)."""
    font, size, notes = st["font"], float(st["text_size"]), []
    paras = paragraphs(cv, st)
    geo = measure(pdf, paras)
    doc = Document()
    body = doc.element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)
    s = doc.sections[0]
    s.page_width, s.page_height = (Emu(round(x * 12700)) for x in geo["size"])
    s.left_margin = s.right_margin = Emu(round(MX * 12700))
    s.top_margin, s.bottom_margin = Emu(round(TOP * 12700)), Emu(round((1.4 * CM - 4) * 12700))
    s.header_distance = s.footer_distance = Emu(round(0.5 * CM * 12700))
    _styles(doc, font, size, st)
    num = _bullet_list(doc, font)

    prev = None                                          # (page, where the last paragraph's box ends)
    for k, p in enumerate(paras):
        page, first, _ = p.lines[0]
        tall = max(r.size for r in p.runs)
        same_page = [b for (n, b, _) in p.lines if n == page]
        height = (same_page[-1] - same_page[0]) / (len(same_page) - 1) if len(same_page) > 1 else tall * (1.0 if p.kind == "name" else 1.3365)
        new_page = prev is None or prev[0] != page
        top = TOP if new_page else prev[1]
        gap = first - above(height, tall, font) - top
        if new_page and k:                               # Word drops the space above the first line of a page: use a taller line
            height, gap = (first - top - 0.027 * tall) / 0.8, 0.0
        if gap < 0:                                      # lines closer than usual: make this one lower
            height = max(0.95 * tall, height + gap / 0.8)
            gap = max(0.0, first - above(height, tall, font) - top)
        par = doc.add_paragraph(style={"name": "Heading 1", "heading": "Heading 2", "bullet": "List Bullet"}.get(p.kind, "Normal"))
        f = par.paragraph_format
        f.line_spacing_rule, f.line_spacing = WD_LINE_SPACING.EXACTLY, Pt(_twips(height) / 20)
        f.space_before, f.space_after = Pt(_twips(gap) / 20), Pt(0)
        f.keep_with_next, f.keep_together, f.widow_control = p.keep, len({n for n, _, _ in p.lines}) == 1, False
        if new_page and k:
            f.page_break_before = True
        if p.kind in ("name", "headline", "contact"):
            f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if p.kind == "bullet":
            _list_item(par, num, p.lines[0][2] - MX, p.lines[0][2] - p.marker_x)
        if p.kind == "skill":
            f.left_indent, f.first_line_indent = Pt(size), Pt(-size)
        for r in p.runs:
            _run(par, r, font)
        if p.right:
            if p.right_x is None:
                par.add_run().add_break()
            else:                                        # tabs around the bar, so title and date stay two separate pieces for readers
                f.tab_stops.add_tab_stop(Pt(_twips(p.right_x - 0.4 * p.right[0].size - MX) / 20), WD_TAB_ALIGNMENT.CENTER)
                f.tab_stops.add_tab_stop(Pt(_twips(p.right_x - MX) / 20), WD_TAB_ALIGNMENT.LEFT)
                _run(par, Run("\t|\t", size=p.right[0].size, color=p.right[0].color), font)
            for r in p.right:
                _run(par, r, font)
        last_page, last, _ = p.lines[-1]
        end = last - above(height, tall, font) + height
        if p.kind == "heading" and p.rule is not None:
            end += _rule(par, st["accent"].lstrip("#"), last + p.rule - end)
        prev = (last_page, end)

    if geo["photo"] and photo:
        _photo(doc, photo, geo["photo"])
    core = doc.core_properties
    core.title, core.author = f"{cv['meta']['name']} — CV", str(cv["meta"]["name"])
    core.keywords = str(cv["meta"].get("pdf_keywords") or cv["meta"]["headline"])
    core.language, core.comments = ("en-US" if st.get("region") == "us" else "en-GB"), ""
    core.created = core.modified = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None, microsecond=0)
    for rid in [i for i, r in doc.part.package.rels.items() if r.reltype.endswith("/thumbnail")]:
        del doc.part.package.rels[rid]                   # the empty-page picture that comes with the library's blank file
    if font in FONT_FILES:
        _embed_fonts(doc, font, {(r.bold, r.italic) for p in paras for r in p.runs + p.right} | {(False, False), (True, False)})
        if font != "Lato":
            notes.append(f"Word may draw {font}'s bold text a little differently, so a line can break at another word. Lato matches the PDF exactly")
    else:
        notes.append(f"the font {font} can't be put inside the Word file: lines may break differently. For an exact match use Lato")
    dest.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(dest))
    return notes


def _styles(doc, font: str, size: float, st: dict) -> None:
    lang = "en-US" if st.get("region") == "us" else "en-GB"
    for name in ("Normal", "Heading 1", "Heading 2", "List Bullet"):
        style = doc.styles[name]
        style.font.name, style.font.size, style.font.italic = font, Pt(size), False
        style.font.bold = name.startswith("Heading")
        style.font.color.rgb = RGBColor.from_string(INK if not name.startswith("Heading") else st["accent"].lstrip("#"))
        rpr = style.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        for a in list(fonts.attrib):
            del fonts.attrib[a]
        for a in ("ascii", "hAnsi", "cs", "eastAsia"):
            fonts.set(qn(f"w:{a}"), font)
        for tag, val in (("w:kern", "2"), ("w:lang", lang)):     # kerning at every size, as in the PDF
            old = rpr.find(qn(tag))
            if old is not None:
                rpr.remove(old)
            el = OxmlElement(tag)
            el.set(qn("w:val"), val)
            _insert_rpr(rpr, el)
        ppr = style.element.get_or_add_pPr()
        for el in ppr.findall(qn("w:contextualSpacing")):        # it drops the space between two bullets
            ppr.remove(el)
        style.paragraph_format.space_before = style.paragraph_format.space_after = Pt(0)
    settings = doc.settings.element
    compat = settings.find(qn("w:compat"))
    if compat is None:
        compat = OxmlElement("w:compat")
        settings.append(compat)
    for el in compat.findall(qn("w:compatSetting")):
        compat.remove(el)
    compat.append(parse_xml(f'<w:compatSetting {nsdecls("w")} w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'))


RPR_ORDER = ["rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps", "smallCaps", "strike", "color", "spacing", "w", "kern", "position",
             "sz", "szCs", "highlight", "u", "lang"]


def _insert_rpr(rpr, el) -> None:
    """Word refuses files whose run properties are out of order."""
    rank = {qn(f"w:{t}"): i for i, t in enumerate(RPR_ORDER)}
    for i, child in enumerate(rpr):
        if rank.get(child.tag, 99) > rank[el.tag]:
            rpr.insert(i, el)
            return
    rpr.append(el)


def _pieces(r: Run):
    """The run cut where the letter spacing changes: (text, spacing, starts on a new line)."""
    start = 0
    for i in range(1, len(r.text) + 1):
        if i == len(r.text) or r.adjust.get(i, 0) != r.adjust.get(i - 1, 0) or i in r.breaks:
            yield start, r.text[start:i], r.adjust.get(start, 0), start in r.breaks
            start = i


def _run(par, r: Run, font: str) -> None:
    holder = par._p
    if r.link:
        holder = OxmlElement("w:hyperlink")
        holder.set(qn("r:id"), par.part.relate_to(r.link, RT.HYPERLINK, is_external=True))
        par._p.append(holder)
    half, scale, _ = word_size(r.size)
    for start, text, nudge, fresh in _pieces(r):
        run = par.add_run()
        holder.append(run._r)
        if fresh:
            run.add_break()
        part = ""
        for i, ch in enumerate(text, start):
            if i in r.solid:
                run.add_text(part)
                run._r.append(OxmlElement("w:noBreakHyphen"))
                part = ""
            else:
                part += ch
        if part:
            run.add_text(part)
        run.font.name, run.font.size, run.font.bold, run.font.italic = font, Pt(half), r.bold, r.italic
        run.font.color.rgb = RGBColor.from_string(r.color)
        if r.underline:
            run.font.underline = True
        wide = nudge + (_twips(0.06 * r.size) if par.style.name == "Heading 2" else 0)     # headings are spaced by 0.06 em
        for tag, val, default in (("w:w", scale, 100), ("w:spacing", wide, 0)):
            if val != default:
                el = OxmlElement(tag)
                el.set(qn("w:val"), str(val))
                _insert_rpr(run._r.get_or_add_rPr(), el)


def _rule(par, color: str, distance: float) -> float:
    """The line under a section heading. Returns the height it adds."""
    space = max(0, min(31, round(distance)))
    ppr = par._p.get_or_add_pPr()
    ppr.insert_element_before(parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="5" w:space="{space}" w:color="{color}"/></w:pBdr>'),
                              "w:shd", "w:tabs", "w:suppressAutoHyphens", "w:spacing", "w:ind", "w:jc", "w:outlineLvl", "w:rPr")
    return space + 0.6


def _bullet_list(doc, font: str) -> int:
    numbering = doc.part.numbering_part.element
    aid = max([int(a.get(qn("w:abstractNumId"))) for a in numbering.findall(qn("w:abstractNum"))], default=0) + 1
    nid = max([int(a.get(qn("w:numId"))) for a in numbering.findall(qn("w:num"))], default=0) + 1
    numbering.insert(0, parse_xml(
        f'<w:abstractNum {nsdecls("w")} w:abstractNumId="{aid}"><w:multiLevelType w:val="singleLevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/>'
        f'<w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}" '
        f'w:hint="default"/><w:b w:val="0"/><w:i w:val="0"/><w:color w:val="{INK}"/></w:rPr></w:lvl></w:abstractNum>'))
    numbering.append(parse_xml(f'<w:num {nsdecls("w")} w:numId="{nid}"><w:abstractNumId w:val="{aid}"/></w:num>'))
    return nid


def _list_item(par, num: int, left: float, hanging: float) -> None:
    ppr = par._p.get_or_add_pPr()
    n = ppr.get_or_add_numPr()
    n.get_or_add_ilvl().val, n.get_or_add_numId().val = 0, num
    par.paragraph_format.left_indent = Pt(_twips(left) / 20)
    par.paragraph_format.first_line_indent = Pt(-_twips(hanging) / 20)
    par.paragraph_format.tab_stops.add_tab_stop(Pt(_twips(left) / 20))


def _photo(doc, photo: Path, box: tuple) -> None:
    x, y, w, h = (Emu(round(v * 12700)) for v in box)
    run = doc.paragraphs[0].add_run()
    run.add_picture(str(photo), width=w, height=h)
    inline = run._r.find(".//" + qn("wp:inline"))
    anchor = parse_xml(
        f'<wp:anchor {nsdecls("wp")} distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="1" behindDoc="1" locked="0" layoutInCell="1" '
        f'allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>{x}</wp:posOffset></wp:positionH>'
        f'<wp:positionV relativeFrom="page"><wp:posOffset>{y}</wp:posOffset></wp:positionV><wp:extent cx="{w}" cy="{h}"/><wp:wrapNone/></wp:anchor>')
    for el in list(inline):
        if el.tag != qn("wp:extent"):
            anchor.append(el)
    inline.getparent().replace(inline, anchor)


def _latin_only(ttf: Path) -> bytes:
    """The font with the letters of European languages, so the file can still be edited but stays small: some application forms limit uploads to a few hundred KB."""
    from fontTools import subset
    opts = subset.Options(layout_features=["*"], name_IDs=["*"], notdef_outline=True, hinting=False, recalc_timestamp=False)
    f = subset.load_font(str(ttf), opts)
    s = subset.Subsetter(opts)
    s.populate(unicodes=[*range(0x20, 0x250), *range(0x2010, 0x2028), 0x2030, 0x20AC, 0x2122, 0x2190, 0x2192, 0x2212, 0x2248, 0x2264, 0x2265, 0x00AD, 0xFB01, 0xFB02])
    s.subset(f)
    out = io.BytesIO()
    f.save(out)
    return out.getvalue()


def _embed_fonts(doc, font: str, used: set[tuple[bool, bool]]) -> None:
    """Put the fonts in the file (as Word's own "Embed fonts" does), so it looks the same where they aren't installed."""
    pkg = doc.part.package
    table = next(r.target_part for r in doc.part.rels.values() if r.reltype == RT.FONT_TABLE)
    names = {(False, False): ("Regular", "embedRegular"), (True, False): ("Bold", "embedBold"), (False, True): ("Italic", "embedItalic"),
             (True, True): ("BoldItalic", "embedBoldItalic")}
    tags = ""
    for n, style in enumerate(sorted(used), 1):
        file, tag = names[style]
        body = bytearray(_latin_only(paths.ASSETS / "fonts" / f"{FONT_FILES[font]}-{file}.ttf"))
        guid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"cv-builder/{font}-{file}")).upper()
        mask = bytes.fromhex(guid.replace("-", ""))[::-1]
        for i in range(32):
            body[i] ^= mask[i % 16]
        part = Part(PackURI(f"/word/fonts/font{n}.odttf"), "application/vnd.openxmlformats-officedocument.obfuscatedFont", bytes(body), pkg)
        tags += f'<w:{tag} r:id="{table.relate_to(part, RT.FONT)}" w:fontKey="{{{guid}}}"/>'
    xml = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:fonts {nsdecls("w", "r")}><w:font w:name="{font}"><w:charset w:val="00"/>'
           f'<w:family w:val="swiss"/><w:pitch w:val="variable"/>{tags}</w:font></w:fonts>')
    table._blob = xml.encode("utf-8")
    el = OxmlElement("w:embedTrueTypeFonts")
    settings = doc.settings.element
    at = next((i for i, c in enumerate(settings) if c.tag not in (qn("w:writeProtection"), qn("w:view"), qn("w:zoom"), qn("w:removePersonalInformation"))),
              len(settings))
    settings.insert(at, el)


def plain_text(path: Path) -> str:
    """The Word file's text, paragraph by paragraph, as a parser reads it (links included)."""
    doc = Document(io.BytesIO(Path(path).read_bytes()))
    return "\n".join("".join(t.text or "" if t.tag == qn("w:t") else {qn("w:noBreakHyphen"): "-", qn("w:tab"): "\t"}.get(t.tag, " ") for t in
                             p._p.iter(qn("w:t"), qn("w:tab"), qn("w:br"), qn("w:noBreakHyphen")) if t.getparent().tag != qn("w:tabs"))
                     .replace("\t|\t", " ").replace("\t", " ")              # the bar between title and date is drawn in the PDF, not text
                     for p in doc.paragraphs)
