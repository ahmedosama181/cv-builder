"""PDF reading helpers (pdfplumber / pypdfium2, both permissively licensed)."""
from __future__ import annotations

import re
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium


# *bold* marks a phrase. A star anywhere else is a star: "4* and 5* hotels", an A* grade.
BOLD = re.compile(r"(?<![\w*])\*(?=[^\s*])([^*\n]*?[^\s*])\*(?!\*)")


def norm(s: str) -> str:
    s = BOLD.sub(r"\1", s)
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), (" ", " "), ("…", "..."),
                 ("−", "-"), ("­", ""), ("ﬁ", "fi"), ("ﬂ", "fl")):
        s = s.replace(a, b)
    s = re.sub(r"\\(.)", r"\1", s)            # markup escapes from cv.yaml text
    return re.sub(r"\s+", " ", s).strip()


def reading_text(pdf: Path) -> str:
    """Layout-aware text, roughly what a human copy-paste gives."""
    with pdfplumber.open(str(pdf)) as doc:
        return "\n".join(p.extract_text() or "" for p in doc.pages)


def content_text(pdf: Path) -> str:
    """Text in content-stream order: what most ATS parsers read."""
    return "\n".join(page_texts(pdf))


def page_texts(pdf: Path) -> list[str]:
    doc = pdfium.PdfDocument(str(pdf))
    try:
        out = []
        for page in doc:
            tp = page.get_textpage()
            out.append(tp.get_text_range())
            tp.close()
            page.close()
        return out
    finally:
        doc.close()


def info(pdf: Path) -> dict:
    """Pages, size, words with boxes, links, images, fonts (embedded or not), metadata."""
    res = {"pages": 0, "sizes": [], "words": [], "links": [], "images": 0, "fonts": {}, "meta": {}}
    with pdfplumber.open(str(pdf)) as doc:
        res["pages"] = len(doc.pages)
        res["meta"] = dict(doc.metadata or {})
        for p in doc.pages:
            res["sizes"].append((round(float(p.width), 1), round(float(p.height), 1)))
            for w in p.extract_words():
                res["words"].append((p.page_number, w["x0"], w["top"], w["x1"], w["bottom"],
                                     w["text"], float(p.width), float(p.height)))
            res["links"] += [h.get("uri") for h in p.hyperlinks if h.get("uri")]
            res["images"] += len(p.images)
        from pdfminer.pdftypes import resolve1
        # fonts: walk every page's /Font resources
        for p in doc.pages:
            fonts = resolve1((resolve1(p.page_obj.resources) or {}).get("Font") or {})
            for _, ref in (fonts or {}).items():
                f = resolve1(ref)
                name = str(resolve1(f.get("BaseFont"))).strip("/'").split("+")[-1]
                desc = None
                if f.get("DescendantFonts"):
                    df = resolve1(resolve1(f["DescendantFonts"])[0])
                    desc = resolve1(df.get("FontDescriptor"))
                else:
                    desc = resolve1(f.get("FontDescriptor"))
                embedded = bool(desc) and any(k in desc for k in ("FontFile", "FontFile2", "FontFile3"))
                res["fonts"][name] = res["fonts"].get(name, True) and embedded
    return res


def render_pages(pdf: Path, out_dir: Path, stem: str, dpi: int = 110, only: list[int] | None = None) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pdfium.PdfDocument(str(pdf))
    files = []
    try:
        for i, page in enumerate(doc, 1):
            if only is not None and i - 1 not in only:
                continue
            img = page.render(scale=dpi / 72).to_pil()
            f = out_dir / f"{stem}-{i}.png"
            img.save(f)
            files.append(f)
            page.close()
    finally:
        doc.close()
    return files
