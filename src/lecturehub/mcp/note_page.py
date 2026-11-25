"""A note an AI app sends through ``save_note`` (D-076) → one self-contained, inert HTML page.

The text comes from an AI app and may carry anything a transcript or an eTL notice planted in it, so nothing of it
is trusted: Markdown is turned into a few plain tags with every character escaped, and HTML goes through an
allow-list (``clean_html``) that keeps text and simple structure only — no script, style, form, frame, image,
media or SVG, no event handler or ``style`` attribute, no link that leaves the page (only ``#anchor`` links stay).
The page itself also carries ``Content-Security-Policy: default-src 'none'`` so even a mistake here cannot load or
run anything. Size is capped before and after conversion.
"""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from typing import ClassVar

MAX_INPUT = 200_000  # characters the AI app may send
MAX_PAGE = 1_000_000  # bytes of the written page (UTF-8)
GENERATOR = "lecturehub-ai-app"

KEEP: frozenset[str] = frozenset({
    "p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "li", "strong", "b", "em", "i", "u", "s", "code", "pre",
    "blockquote", "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption", "br", "hr", "sup", "sub", "span",
    "div", "section", "article", "dl", "dt", "dd", "mark", "small", "a", "figcaption"})
VOID: frozenset[str] = frozenset({"br", "hr"})
# whose content is dropped with the tag (code, styles, embedded documents, form controls, media)
SKIP: frozenset[str] = frozenset({
    "script", "style", "iframe", "object", "embed", "svg", "math", "template", "noscript", "title", "textarea",
    "select", "button", "video", "audio", "canvas", "frameset", "noembed", "noframes", "xmp", "head", "applet"})
_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,63}$")
_NUM = re.compile(r"^[1-9][0-9]?$")


class _Cleaner(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []
        self.skip = 0

    def _attrs(self, tag: str, attrs) -> str:
        kept = []
        for name, value in attrs:
            name, value = (name or "").lower(), value or ""
            if name == "id" and _ID.match(value):
                kept.append(f' id="{value}"')
            elif name in ("colspan", "rowspan") and tag in ("td", "th") and _NUM.match(value):
                kept.append(f' {name}="{value}"')
            elif name == "href" and tag == "a" and value.startswith("#") and _ID.match(value[1:]):
                kept.append(f' href="{value}"')
        return "".join(kept)

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in SKIP:
            self.skip += 1
            return
        if self.skip or tag not in KEEP:
            return
        self.out.append(f"<{tag}{self._attrs(tag, attrs)}>")
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag in SKIP:
            return  # <script/> has no content to skip
        if not self.skip and tag in VOID:
            self.out.append(f"<{tag}>")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
            return
        if self.skip or tag not in KEEP or tag in VOID or tag not in self.stack:
            return
        while self.stack:
            top = self.stack.pop()
            self.out.append(f"</{top}>")
            if top == tag:
                break

    def handle_data(self, data: str) -> None:
        if not self.skip:
            self.out.append(html.escape(data, quote=False))

    def result(self) -> str:
        self.close()
        return "".join(self.out) + "".join(f"</{t}>" for t in reversed(self.stack))


def clean_html(text: str) -> str:
    """The body of an HTML note with only allowed tags and attributes; all text escaped."""
    cleaner = _Cleaner()
    cleaner.feed(text or "")
    return cleaner.result()


# ------------------------------------------------------------------ Markdown (a small, strict subset)
_FENCE = re.compile(r"^\s*(```|~~~)")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_BULLET = re.compile(r"^\s*[-*+]\s+(.*)$")
_NUMBERED = re.compile(r"^\s*\d{1,3}[.)]\s+(.*)$")
_QUOTE = re.compile(r"^\s*>\s?(.*)$")
_RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_TABLE_SEP = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def _inline(text: str) -> str:
    """Escape, then a few inline marks. A link keeps its words; an outside address is shown as text, never linked."""
    out = html.escape(text, quote=False)
    codes: list[str] = []

    def keep_code(match: re.Match) -> str:
        codes.append(f"<code>{match.group(1)}</code>")
        return f"\x00{len(codes) - 1}\x00"

    out = re.sub(r"`([^`]+)`", keep_code, out)

    def link(match: re.Match) -> str:
        words, target = match.group(1), match.group(2).strip()
        if target.startswith("#") and _ID.match(target[1:]):
            return f'<a href="{target}">{words}</a>'
        return f"{words} ({target})" if target else words

    out = re.sub(r"!?\[([^\]]*)\]\(([^)\s]*)\)", link, out)
    out = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: f"<strong>{m.group(1) or m.group(2)}</strong>", out)
    out = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", out)
    out = re.sub(r"~~(.+?)~~", r"<s>\1</s>", out)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], out)


def _cells(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def markdown_html(text: str) -> str:
    lines = (text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    para: list[str] = []
    lists: list[str] = []  # "ul"/"ol" currently open (one level: nesting is flattened)
    i = 0

    def flush_para() -> None:
        if para:
            out.append("<p>" + "<br>".join(_inline(p) for p in para) + "</p>")
            para.clear()

    def close_lists() -> None:
        while lists:
            out.append(f"</{lists.pop()}>")

    while i < len(lines):
        line = lines[i]
        if _FENCE.match(line):
            flush_para()
            close_lists()
            fence = _FENCE.match(line).group(1)
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            out.append("<pre><code>" + html.escape("\n".join(body), quote=False) + "</code></pre>")
            i += 1
            continue
        if not line.strip():
            flush_para()
            close_lists()
            i += 1
            continue
        if "|" in line and i + 1 < len(lines) and _TABLE_SEP.match(lines[i + 1]):
            flush_para()
            close_lists()
            head = _cells(line)
            rows = []
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(_cells(lines[i]))
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in row) + "</tr>" for row in rows)
                       + "</tbody></table>")
            continue
        heading = _HEADING.match(line)
        if heading:
            flush_para()
            close_lists()
            level = len(heading.group(1))
            out.append(f"<h{level}>{_inline(heading.group(2))}</h{level}>")
            i += 1
            continue
        if _RULE.match(line):
            flush_para()
            close_lists()
            out.append("<hr>")
            i += 1
            continue
        quote = _QUOTE.match(line)
        if quote:
            flush_para()
            close_lists()
            body = []
            while i < len(lines) and _QUOTE.match(lines[i]):
                body.append(_QUOTE.match(lines[i]).group(1))
                i += 1
            out.append("<blockquote>" + markdown_html("\n".join(body)) + "</blockquote>")
            continue
        bullet, numbered = _BULLET.match(line), _NUMBERED.match(line)
        if bullet or numbered:
            flush_para()
            kind = "ul" if bullet else "ol"
            if lists and lists[-1] != kind:
                close_lists()
            if not lists:
                out.append(f"<{kind}>")
                lists.append(kind)
            out.append(f"<li>{_inline((bullet or numbered).group(1))}</li>")
            i += 1
            continue
        close_lists()
        para.append(line.strip())
        i += 1
    flush_para()
    close_lists()
    return "".join(out)


STYLE_EXTRA = (".by{display:inline-block;background:var(--aside);border:1px solid var(--line);border-radius:6px;"
               "padding:0 6px;color:var(--fg);font-size:.85rem}table{border-collapse:collapse;margin:0 0 14px}"
               "th,td{border:1px solid var(--line);padding:4px 8px;text-align:left}pre{background:var(--aside);"
               "padding:10px;overflow:auto}blockquote{border-left:3px solid var(--line);margin:0 0 14px;padding-left:12px;"
               "color:var(--muted)}")


def page(body_text: str, fmt: str, *, title: str, subtitle: str, written_by: str, change_id: str) -> str:
    """The whole page. ``fmt`` is "markdown" or "html"; either way the body ends up allow-listed."""
    from lecturehub.study.note_html import STYLE

    body = clean_html(markdown_html(body_text) if fmt == "markdown" else body_text)
    same = re.match(r"\s*<h1>(.*?)</h1>", body, re.S)
    if same and same.group(1).strip() == html.escape(title).strip():  # the text opens with the title: not twice
        body = body[same.end():]
    if not re.sub(r"<[^>]*>", "", body).strip():
        raise ValueError("저장할 내용이 없습니다(글이 비어 있거나 허용하지 않는 태그뿐입니다).")
    return ("<!doctype html>\n<html lang=\"ko\"><head><meta charset=\"utf-8\">"
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; style-src 'unsafe-inline'\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<meta name=\"generator\" content=\"{GENERATOR}\"><meta name=\"lecturehub-change\" content=\"{html.escape(change_id)}\">"
            f"<title>{html.escape(title)}</title><style>{STYLE}{STYLE_EXTRA}</style></head><body><main><header>"
            f"<h1>{html.escape(title)}</h1><p><span class=\"by\">{html.escape(written_by)}</span> {html.escape(subtitle)}</p>"
            f"</header>{body}</main></body></html>\n")
