#!/usr/bin/env python3
"""Turn each person's cv.txt into the file format they hand over: Word, PDF, text. Everyone here is invented."""
from __future__ import annotations

import tempfile
from pathlib import Path

import docx
import typst

HERE = Path(__file__).resolve().parent
FORMAT = {"grad": "docx", "switcher": "pdf", "veteran": "pdf", "chef": "txt", "arabic": "pdf", "zein": "docx"}


def to_pdf(text: str, dest: Path, arabic: bool) -> None:
    font = 'font: "Amiri", lang: "ar", dir: rtl' if arabic else 'font: "Libertinus Serif"'
    esc = "".join("\\" + c if c in "\\#$*_`<>@[]=~-/+'\"" else c for c in text)
    body = "\n\n".join(line for line in esc.splitlines())
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "a.typ").write_text(f"#set page(margin: 2cm)\n#set text({font}, size: 11pt)\n#set par(spacing: 7pt)\n{body}\n",
                                        encoding="utf-8")
        typst.compile(str(Path(td) / "a.typ"), output=str(dest), root=td, timestamp=1767225600,
                      font_paths=[str(HERE.parent / "tests" / "fixtures" / "fonts")])


def main() -> None:
    for who, fmt in FORMAT.items():
        d = HERE / "people" / who
        text = (d / "cv.txt").read_text(encoding="utf-8")
        if fmt == "pdf":
            to_pdf(text, d / "old-cv.pdf", who == "arabic")
        elif fmt == "docx":
            doc = docx.Document()
            for line in text.splitlines():
                doc.add_paragraph(line)
            doc.core_properties.author = ""
            doc.save(str(d / "old-cv.docx"))
        else:
            (d / "old-cv.txt").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
