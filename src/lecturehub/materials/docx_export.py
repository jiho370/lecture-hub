"""A draft in simple Markdown → .docx (opens in 한글 and Word) and .html (paste into 한글), stdlib only.

For the assignment helper (user request 2026-09-29). Handles what drafts use: # / ## / ### headings,
paragraphs, "- " / "· " bullets, "1. " numbered lines, **bold**, a first-lines title block, and simple
| tables |. Page setup follows the caller's style (font, size, line spacing, margins in mm) so a
course's 작성요령 can be applied; anything finer is left to the user in 한글.
"""
from __future__ import annotations

import html
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.sax.saxutils import escape


@dataclass
class Style:
    font: str = "맑은 고딕"
    size_pt: float = 11
    line_pct: int = 160
    heading_pt: tuple[float, float, float] = (15, 13, 12)
    margins_mm: dict = field(default_factory=lambda: {"top": 22, "bottom": 22, "left": 22.5, "right": 22.5})
    page_mm: tuple[float, float] = (210, 297)


def blocks(markdown: str) -> list[tuple[str, object]]:
    out: list[tuple[str, object]] = []
    paragraph: list[str] = []
    table: list[list[str]] = []

    def flush():
        if paragraph:
            out.append(("p", " ".join(s.strip() for s in paragraph)))
            paragraph.clear()
        if table:
            out.append(("table", [row[:] for row in table]))
            table.clear()

    for raw in markdown.splitlines():
        line = raw.rstrip()
        if not line.strip():
            flush()
            continue
        if line.lstrip().startswith("<!--"):
            continue
        if line.startswith("|"):
            if paragraph:
                out.append(("p", " ".join(paragraph)))
                paragraph.clear()
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
                table.append(cells)
            continue
        if table:
            flush()
        if found := re.match(r"(#{1,3})\s+(.*)", line):
            flush()
            out.append((f"h{len(found[1])}", found[2].strip()))
        elif found := re.match(r"\s*[-·•*]\s+(.*)", line):
            flush()
            out.append(("li", found[1]))
        elif found := re.match(r"\s*(\d+[.)])\s+(.*)", line):
            flush()
            out.append(("ol", f"{found[1]} {found[2]}"))
        else:
            paragraph.append(line)
    flush()
    return out


def _runs(text: str, size_half: int, bold_all: bool = False) -> str:
    parts = re.split(r"(\*\*[^*]+\*\*)", text)
    runs = []
    for part in parts:
        if not part:
            continue
        bold = bold_all or (part.startswith("**") and part.endswith("**"))
        content = part[2:-2] if part.startswith("**") and part.endswith("**") else part
        props = f"<w:rPr>{'<w:b/>' if bold else ''}<w:sz w:val=\"{size_half}\"/><w:szCs w:val=\"{size_half}\"/></w:rPr>"
        runs.append(f"<w:r>{props}<w:t xml:space=\"preserve\">{escape(content)}</w:t></w:r>")
    return "".join(runs)


def _para(text: str, style: Style, *, size: float | None = None, bold: bool = False, center: bool = False,
          indent_twips: int = 0, space_after: int = 0) -> str:
    half = round((size or style.size_pt) * 2)
    line = int(240 * style.line_pct / 100)
    ppr = (f"<w:pPr><w:spacing w:after=\"{space_after}\" w:line=\"{line}\" w:lineRule=\"auto\"/>"
           + (f"<w:ind w:left=\"{indent_twips}\" w:hanging=\"{indent_twips // 2}\"/>" if indent_twips else "")
           + ("<w:jc w:val=\"center\"/>" if center else "<w:jc w:val=\"both\"/>") + "</w:pPr>")
    return f"<w:p>{ppr}{_runs(text, half, bold)}</w:p>"


def _table(rows: list[list[str]], style: Style) -> str:
    width = max(len(r) for r in rows)
    body = []
    for index, row in enumerate(rows):
        cells = "".join(
            f"<w:tc><w:tcPr><w:tcW w:w=\"0\" w:type=\"auto\"/></w:tcPr>{_para(c, style, bold=index == 0)}</w:tc>"
            for c in row + [""] * (width - len(row)))
        body.append(f"<w:tr>{cells}</w:tr>")
    borders = "".join(f"<w:{side} w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"000000\"/>"
                      for side in ("top", "left", "bottom", "right", "insideH", "insideV"))
    return (f"<w:tbl><w:tblPr><w:tblW w:w=\"5000\" w:type=\"pct\"/><w:tblBorders>{borders}</w:tblBorders></w:tblPr>"
            + "".join(body) + "</w:tbl>")


def to_docx(markdown: str, destination: Path, style: Style | None = None, title_lines: int = 0) -> Path:
    """``title_lines``: how many first paragraphs form the centered title block (제목, 과목·과제, 이름·학번)."""
    style = style or Style()
    xml = []
    items = blocks(markdown)
    for index, (kind, value) in enumerate(items):
        if index < title_lines and kind in ("p", "h1"):
            xml.append(_para(str(value), style, size=style.heading_pt[0] if index == 0 else 12, bold=True,
                             center=True, space_after=120 if index == title_lines - 1 else 0))
        elif kind in ("h1", "h2", "h3"):
            xml.append(_para(str(value), style, size=style.heading_pt[int(kind[1]) - 1], bold=True, space_after=60))
        elif kind == "li":
            xml.append(_para("· " + str(value), style, indent_twips=400))
        elif kind == "ol":
            xml.append(_para(str(value), style, indent_twips=400))
        elif kind == "table":
            xml.append(_table(value, style))  # type: ignore[arg-type]
            xml.append(_para("", style))
        else:
            xml.append(_para(str(value), style))
    twips = lambda mm: round(mm / 25.4 * 1440)
    m = style.margins_mm
    sect = (f"<w:sectPr><w:pgSz w:w=\"{twips(style.page_mm[0])}\" w:h=\"{twips(style.page_mm[1])}\"/>"
            f"<w:pgMar w:top=\"{twips(m['top'])}\" w:right=\"{twips(m['right'])}\" w:bottom=\"{twips(m['bottom'])}\" "
            f"w:left=\"{twips(m['left'])}\" w:header=\"680\" w:footer=\"680\" w:gutter=\"0\"/></w:sectPr>")
    document = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
                "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:body>"
                + "".join(xml) + sect + "</w:body></w:document>")
    font = escape(style.font)
    styles = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
              "<w:styles xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:docDefaults>"
              f"<w:rPrDefault><w:rPr><w:rFonts w:ascii=\"{font}\" w:hAnsi=\"{font}\" w:eastAsia=\"{font}\" w:cs=\"{font}\"/>"
              f"<w:sz w:val=\"{int(style.size_pt * 2)}\"/><w:lang w:eastAsia=\"ko-KR\"/></w:rPr></w:rPrDefault>"
              "</w:docDefaults></w:styles>")
    content_types = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
                     "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
                     "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
                     "<Default Extension=\"xml\" ContentType=\"application/xml\"/>"
                     "<Override PartName=\"/word/document.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml\"/>"
                     "<Override PartName=\"/word/styles.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml\"/>"
                     "</Types>")
    rels = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
            "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
            "<Relationship Id=\"rId1\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument\" Target=\"word/document.xml\"/>"
            "</Relationships>")
    doc_rels = ("<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
                "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
                "<Relationship Id=\"rId1\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles\" Target=\"styles.xml\"/>"
                "</Relationships>")
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".tmp")
    with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/_rels/document.xml.rels", doc_rels)
    temp.replace(destination)
    return destination


def to_html(markdown: str, destination: Path, style: Style | None = None, title_lines: int = 0) -> Path:
    style = style or Style()

    def inline(text: str) -> str:
        return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", html.escape(text))

    body = []
    for index, (kind, value) in enumerate(blocks(markdown)):
        if index < title_lines and kind in ("p", "h1"):
            size = style.heading_pt[0] if index == 0 else 12
            body.append(f"<p style=\"text-align:center;font-weight:bold;font-size:{size}pt\">{inline(str(value))}</p>")
        elif kind in ("h1", "h2", "h3"):
            body.append(f"<{kind} style=\"font-size:{style.heading_pt[int(kind[1]) - 1]}pt\">{inline(str(value))}</{kind}>")
        elif kind == "li":
            body.append(f"<p style=\"margin-left:2em;text-indent:-1em\">· {inline(str(value))}</p>")
        elif kind == "ol":
            body.append(f"<p style=\"margin-left:2em;text-indent:-1.3em\">{inline(str(value))}</p>")
        elif kind == "table":
            rows = "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inline(c)}</{'th' if i == 0 else 'td'}>" for c in row) + "</tr>"
                           for i, row in enumerate(value))  # type: ignore[union-attr]
            body.append(f"<table border=\"1\" cellspacing=\"0\" cellpadding=\"4\">{rows}</table>")
        else:
            body.append(f"<p>{inline(str(value))}</p>")
    page = (f"<!doctype html><html lang=\"ko\"><head><meta charset=\"utf-8\"><title>{html.escape(destination.stem if isinstance(destination, Path) else '')}</title>"
            f"<style>body{{font-family:'{style.font}',sans-serif;font-size:{style.size_pt}pt;line-height:{style.line_pct / 100};"
            "max-width:170mm;margin:20mm auto;text-align:justify}h1,h2,h3{margin:1em 0 .4em}table{border-collapse:collapse}</style>"
            "</head><body>" + "\n".join(body) + "</body></html>")
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    return destination
