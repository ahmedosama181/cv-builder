"""Read a person's files the way a person sees them: every visible word, in reading order, and a note about everything that couldn't be read.

Each reader returns a Read: the text, the links behind the words, text nobody can see (kept apart: it proves nothing), and notes.
"""
from __future__ import annotations

import html
import html.parser
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

SCANNER_STAMP = re.compile(r"scanned (?:with|by) \w+|camscanner|adobe scan|genius scan|\bpage \d+(?: of \d+)?\b", re.I)


@dataclass
class Read:
    text: str = ""
    links: list[tuple[str, str]] = field(default_factory=list)      # (the words, the address behind them)
    hidden: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    look: list[int] = field(default_factory=list)                   # pages to read from the picture (0-based)
    pictures: list[tuple[str, bytes]] = field(default_factory=list)


def _bare(s: str) -> str:
    return re.sub(r"\W+", "", s).casefold()


# ── text files ───────────────────────────────────────────────────────────────
def decode(b: bytes, declared: str | None = None) -> tuple[str, str]:
    """(text, encoding). Old Windows files are not UTF-8: read as if they were, "£18,000" and "José" lose letters without a word."""
    for bom, enc in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if b.startswith(bom):
            return b.decode(enc, errors="replace"), enc
    if b[:200].count(b"\0") > 20:                                             # UTF-16 without its mark
        enc = "utf-16-le" if b[1:2] == b"\0" else "utf-16-be"
        return b.decode(enc, errors="replace"), enc
    for enc in ("utf-8", declared):
        try:
            if enc:
                return b.decode(enc), enc
        except (UnicodeDecodeError, LookupError):
            pass
    arabic = b.decode("cp1256", errors="replace")
    if len("".join(re.findall(r"[\u0621-\u064a]{3,}", arabic))) > 0.3 * len(re.findall(r"[^\W\d_]", arabic)):
        return arabic, "windows-1256"
    from charset_normalizer import from_bytes
    best = from_bytes(b).best()
    if best is not None and (a := set(best.alphabets)) & {"Cyrillic", "Greek and Coptic", "Hebrew", "CJK Unified Ideographs", "Hangul Syllables", "Hiragana"}:
        if sum(1 for c in str(best) if ord(c) > 0x300) > 0.2 * len(str(best)) and a:
            return str(best), best.encoding
    return b.decode("cp1252", errors="replace"), "windows-1252"


def text_file(p: Path) -> Read:
    t, enc = decode(p.read_bytes())
    r = Read(t)
    if not enc.startswith("utf-8"):
        r.notes.append(f"Read as {enc}. If a letter, £ or dash looks wrong, ask for the file as PDF or Word")
    if "\ufffd" in t:
        r.notes.append(f"⚠ {t.count(chr(0xFFFD))} character(s) couldn't be read (shown as \ufffd): check them with the person")
    return r


# ── web pages ────────────────────────────────────────────────────────────────
class _Html(html.parser.HTMLParser):
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "tr", "br", "ul", "ol", "header", "footer", "dt", "dd"}
    VOID = {"br", "img", "meta", "link", "input", "hr", "source", "wbr", "col", "area", "base", "embed", "track", "param"}
    HIDE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*[01](?:px|pt|em|%)?\s*(?:;|$)|opacity\s*:\s*0(?:\.0+)?\s*(?:;|$)|"
                      r"(?<![-\w])color\s*:\s*(?:white|#fff(?:fff)?|rgb\(255,\s*255,\s*255\))\s*(?:;|$)", re.I)

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.hid, self.stack, self.links, self.a = [], [], [], [], None

    def handle_starttag(self, tag, attrs):
        at = {k: v or "" for k, v in attrs}
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("td", "th"):
            self.out.append(" ")
        if tag == "a" and at.get("href", "").startswith(("http", "www")):
            self.a = [at["href"], []]
        if tag not in self.VOID:
            state = "skip" if tag in ("script", "style", "noscript", "template", "title") else "hide" if (
                "hidden" in at or at.get("aria-hidden") == "false-never" or (self.HIDE.search(at.get("style", "")) and "background" not in at.get("style", ""))) else ""
            self.stack.append((tag, state))

    def handle_endtag(self, tag):
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag == "a" and self.a:
            self.links.append(("".join(self.a[1]).strip(), self.a[0]))
            self.a = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, d):
        states = {s for _, s in self.stack}
        if "skip" in states:
            return
        (self.hid if "hide" in states else self.out).append(d)
        if self.a and "hide" not in states:
            self.a[1].append(d)


def web_page(p: Path) -> Read:
    b = p.read_bytes()
    m = re.search(rb"charset\s*=\s*[\"']?([\w-]+)", b[:3000], re.I)
    t, _ = decode(b, m.group(1).decode() if m else None)
    h = _Html()
    h.feed(t)
    text = re.sub(r"[ \t\u00a0]+", " ", "".join(h.out))
    return Read(re.sub(r" ?\n[\s]*\n+", "\n\n", text).strip(), h.links, [x.strip() for x in h.hid if x.strip()])


# ── Word ─────────────────────────────────────────────────────────────────────
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def _fill(el) -> bool:
    """Does it stand on a coloured background? White letters are readable there."""
    while el is not None:
        for pr in ("tcPr", "pPr", "rPr"):
            shd = el.find(f"{W}{pr}/{W}shd")
            if shd is not None and (shd.get(f"{W}fill") or "auto").upper() not in ("AUTO", "FFFFFF"):
                return True
        if el.tag.endswith(("}txbxContent", "}wsp")):
            return True                                                      # a text box may have its own colour: give it the benefit of the doubt
        el = el.getparent()
    return False


def word_file(p: Path) -> Read:
    from lxml import etree
    r, deleted = Read(), 0
    with zipfile.ZipFile(p) as z:
        names = set(z.namelist())
        safe = etree.XMLParser(resolve_entities=False, no_network=True, huge_tree=False)

        def part(n):
            b = z.read(n)                                                     # "Strict" Word files use other names for the same things
            for a, c in ((b"http://purl.oclc.org/ooxml/wordprocessingml/main", W[1:-1].encode()), (b"http://purl.oclc.org/ooxml/officeDocument/relationships", R_ID[1:-1].encode())):
                b = b.replace(a, c)
            return etree.fromstring(b, safe)

        def rels(n):
            f = f"word/_rels/{n.rsplit('/', 1)[-1]}.rels"
            return {x.get("Id"): (x.get("Target") or "", x.get("TargetMode")) for x in part(f)} if f in names else {}

        def run_hidden(run) -> bool:
            pr = run.find(f"{W}rPr")
            if pr is None:
                return False
            v = pr.find(f"{W}vanish")
            if v is not None and v.get(f"{W}val") not in ("0", "false"):
                return True
            size, colour = pr.find(f"{W}sz"), pr.find(f"{W}color")
            if size is not None and (size.get(f"{W}val") or "20").isdigit() and int(size.get(f"{W}val") or 20) <= 6:       # half points: 3 pt and less
                return True
            return colour is not None and (colour.get(f"{W}val") or "").upper() in ("FFFFFF", "FEFEFE", "FDFDFD") and not _fill(run)

        def paragraph(el, rel) -> list[str]:

            line, boxes = [], []

            def walk(x, link=None):
                nonlocal deleted
                for c in x:
                    tag = etree.QName(c).localname if isinstance(c.tag, str) else ""
                    if tag in ("del", "moveFrom"):
                        deleted += 1
                    elif tag == "Fallback":                                   # an older copy of the same text box
                        continue
                    elif tag == "txbxContent":
                        boxes.extend(blocks(c, rel))
                    elif tag == "hyperlink":
                        start = len(line)
                        walk(c)
                        url, mode = rel.get(c.get(f"{R_ID}id"), ("", None))
                        if mode == "External" and url:
                            r.links.append(("".join(line[start:]).strip(), url))
                    elif tag == "r":
                        text = "".join({"t": n.text or "", "tab": "\t", "br": "\n", "cr": "\n", "noBreakHyphen": "-"}.get(etree.QName(n).localname, "")
                                       for n in c if isinstance(n.tag, str))
                        if text.strip() and run_hidden(c):
                            r.hidden.append(text.strip())
                        else:
                            line.append(text)
                        for n in c:
                            if isinstance(n.tag, str) and etree.QName(n).localname not in ("t", "rPr"):
                                walk(n)
                    elif tag == "blip":
                        t = rel.get(c.get(f"{R_ID}embed"), ("", None))[0]
                        f = "word/" + t.lstrip("/").removeprefix("word/")
                        if f in names and f not in [n for n, _ in r.pictures]:
                            r.pictures.append((f, z.read(f)))
                    elif tag not in ("pPr", "rPr", "instrText"):
                        walk(c)
            walk(el)
            return [x for x in ["".join(line).strip()] if x] + boxes

        def blocks(el, rel) -> list[str]:
            out = []
            for c in el:
                tag = etree.QName(c).localname if isinstance(c.tag, str) else ""
                if tag == "p":
                    out += paragraph(c, rel) or [""]
                elif tag == "tbl":
                    for row in c.iter(f"{W}tr"):
                        if next(row.iterancestors(f"{W}tbl")) is not c:       # a row of a table inside this one: its cell prints it
                            continue
                        cells = [" / ".join(x for x in blocks(tc, rel) if x) if len(row.findall(f"{W}tc")) > 1 else "\n".join(blocks(tc, rel))
                                 for tc in row.iter(f"{W}tc") if next(tc.iterancestors(f"{W}tr")) is row]
                        out.append(" | ".join(x for x in cells if x.strip()))
                elif tag in ("sdt", "sdtContent", "ins", "moveTo", "customXml", "smartTag"):
                    out += blocks(c, rel)
            return out

        order = [n for n in sorted(names) if re.fullmatch(r"word/header\d*\.xml", n)] + ["word/document.xml"] + \
                [n for n in sorted(names) if re.fullmatch(r"word/(?:footer\d*|footnotes|endnotes)\.xml", n)]
        out = []
        for n in order:
            root = part(n)
            tops = [root.find(f"{W}body")] if n.endswith("document.xml") else [root] if "note" not in n else [
                x for x in root if x.get(f"{W}type") not in ("separator", "continuationSeparator", "continuationNotice")]
            got = [t for top in tops if top is not None for t in blocks(top, rels(n))]
            if any(got):
                out += got + [""]
        if "word/comments.xml" in names:
            r.notes.append("The file has comments: they were left out (they may be someone else's words)")
    if deleted:
        r.notes.append("The file has tracked changes: added words are read, deleted words are left out")
    r.text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()
    return r


# ── PDF ──────────────────────────────────────────────────────────────────────
def _seen(pic, box) -> bool:
    """Is there any ink inside this box on the drawn page? White, 1-point, covered or off-page text leaves none."""
    x0, y0, x1, y1 = (round(v) for v in box)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(max(x1, x0 + 1), pic.width), min(max(y1, y0 + 1), pic.height)
    if x1 <= x0 or y1 <= y0:
        return False
    lo, hi = pic.crop((x0, y0, x1, y1)).getextrema()
    return hi - lo > 24


def pdf_file(p: Path) -> Read:
    import pdfplumber
    import pypdfium2 as pdfium
    r, texts, k = Read(), [], 2.0
    pdf = pdfium.PdfDocument(str(p))
    try:
        with pdfplumber.open(str(p)) as doc:
            for n, page in enumerate(doc.pages):
                pg = pdf[n]
                pic = pg.render(scale=k).to_pil().convert("L")
                tp, h, turned = pg.get_textpage(), float(page.height), pg.get_rotation() != 0
                shown, hid = [], []
                for i in range(tp.count_chars()):
                    c = tp.get_text_range(i, 1)
                    if not c.strip():
                        (shown if not hid or hid[-1] == " " else hid).append(c)
                        if hid and hid[-1] != " ":
                            hid.append(" ")
                        continue
                    a, b, x, y = tp.get_charbox(i)
                    tiny = not turned and (y - b) < 1.6                         # 1- and 2-point letters: ink, but nobody can read it
                    vis = turned or (_seen(pic, (a * k, (h - y) * k, x * k, (h - b) * k)) and not tiny) or (y - b < 1.6 and c in "-–—.,'’·•_|:;~=\"“”…")
                    (shown if vis else hid).append(c)
                tp.close()
                stream = "".join(shown).replace("\r\n", "\n").replace("\r", "\n")
                if len(_bare("".join(hid))) >= 6:
                    r.hidden.append(" ".join("".join(hid).split()))
                layout = "" if turned else _layout(page, pic, k)
                text = stream if turned or not layout else layout
                if layout and _columns(layout, stream):
                    text = stream
                    r.notes.append(f"Page {n + 1} has columns: they were read one after the other. Compare the text with the page picture")
                    r.look.append(n)
                letters = re.findall(r"[^\W\d_]", text)
                big = sum((im["x1"] - im["x0"]) * (im["bottom"] - im["top"]) for im in page.images) > 0.4 * float(page.width) * h
                if len(_bare(SCANNER_STAMP.sub("", text))) < 80 and (big or not letters):
                    r.notes.append(f"SCANNED: page {n + 1} is a picture with {'almost ' if letters else ''}no text layer")
                    r.look.append(n)
                elif text.count("(cid:") > 3 or text.count("\ufffd") + len(re.findall(r"[\ue000-\uf8ff]", text)) > 0.05 * max(len(text), 1):
                    r.notes.append(f"⚠ The letters of page {n + 1} can't be read reliably (the file doesn't say which character is which)")
                    r.look.append(n)
                elif turned or sum(1 for c in page.chars if not c.get("upright", True)) > 0.5 * max(len(page.chars), 1):
                    r.notes.append(f"Page {n + 1} is turned: check its text against the picture")
                    r.look.append(n)
                elif letters and sum(1 for c in letters if ord(c) > 0x24F) > 0.3 * len(letters):
                    kind = "ARABIC: PDF text extraction can reverse Arabic word order" if re.search(r"[\u0600-\u06ff]", text) else "This page isn't in Latin letters, and PDFs often mix up their order"
                    r.notes.append(f"{kind}. Read page {n + 1} from the picture")
                    r.look.append(n)
                texts.append(text.strip())
                for a in page.hyperlinks:
                    if (u := a.get("uri")) and not str(u).startswith("mailto:"):
                        box = (max(a["x0"] - 1, 0), max(a["top"] - 1, 0), min(a["x1"] + 1, page.width), min(a["bottom"] + 1, page.height))
                        words = " ".join((page.within_bbox(box).extract_text() or "").split()) if box[2] > box[0] and box[3] > box[1] else ""
                        r.links.append((words, u.decode() if isinstance(u, bytes) else str(u)))
                answers = _form(page)
                if answers:
                    texts.append("Answers typed into this form:\n" + "\n".join(f"{a}: {b}" for a, b in answers))
                pg.close()
    finally:
        pdf.close()
    r.text = "\n\n".join(t for t in texts if t)
    return r


def _layout(page, pic, k: float) -> str:
    """The page line by line, visible letters only."""
    keep = page.filter(lambda o: o.get("object_type") != "char" or not o["text"].strip() or o["text"] in "-–—.,'’·•_|:;~=\"“”…"
                       or (o["size"] > 2.5 and _seen(pic, (o["x0"] * k, o["top"] * k, o["x1"] * k, o["bottom"] * k))))
    return keep.extract_text() or ""


def _columns(layout: str, stream: str) -> bool:
    """Lines that run across two columns don't exist in the order the file was written in."""
    hay = _bare(stream)
    lines = [b for ln in layout.splitlines() if len(b := _bare(ln)) >= 12]
    broken = sum(1 for b in lines if b not in hay)
    return broken >= 3 and broken >= 0.12 * len(lines)


def _form(page) -> list[tuple[str, str]]:
    from pdfminer.pdftypes import resolve1

    def s(x) -> str:
        x = resolve1(x)
        if isinstance(x, bytes):
            return x.decode("utf-16", "replace") if x[:2] in (b"\xfe\xff", b"\xff\xfe") else x.decode("latin-1")
        return str(getattr(x, "name", x) or "")
    out = []
    for a in page.annots or []:
        d = a.get("data") or {}
        parent = resolve1(d.get("Parent")) or {}
        v = d.get("V", parent.get("V"))
        if v is not None and (val := s(v).strip()) and val != "Off":
            out.append((s(d.get("TU") or d.get("T") or parent.get("T") or "answer").strip(), val))
    return out
