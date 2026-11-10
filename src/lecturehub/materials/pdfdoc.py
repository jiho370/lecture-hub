"""Read PDFs through pypdfium2 (BSD/Apache) — the only place the app touches a PDF library.

PyMuPDF (AGPL) used to do this; keeping the surface this small makes the library replaceable.
Page numbers here are 0-based like the library; callers that show 1-based pages convert themselves.
"""
from __future__ import annotations

import re
from pathlib import Path

_PDF_DATE = re.compile(r"D:\d{4}")


class PdfDoc:
    """``with PdfDoc(path) as pdf``: ``page_count``, ``text(i)``, ``size(i)``, ``render_png(i, width, out)``, ``created``."""

    def __init__(self, path):
        import pypdfium2 as pdfium

        self._pdfium = pdfium
        self._doc = pdfium.PdfDocument(str(path))

    def __enter__(self) -> PdfDoc:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        self._doc.close()

    @property
    def page_count(self) -> int:
        return len(self._doc)

    def text(self, index: int) -> str:
        page = self._doc[index]
        try:
            textpage = page.get_textpage()
            try:
                return textpage.get_text_range().replace("\r\n", "\n").replace("\r", "\n")
            finally:
                textpage.close()
        finally:
            page.close()

    def texts(self) -> list[str]:
        return [self.text(i) for i in range(self.page_count)]

    def size(self, index: int) -> tuple[float, float]:
        page = self._doc[index]
        try:
            return page.get_size()
        finally:
            page.close()

    def render_png(self, index: int, width: int, out: Path) -> None:
        """Draw one page ``width`` pixels wide (aspect kept) into ``out`` as PNG."""
        page = self._doc[index]
        try:
            page_width, _ = page.get_size()
            image = page.render(scale=width / page_width).to_pil().convert("RGB")
        finally:
            page.close()
        image.save(out, format="PNG")

    @property
    def created(self) -> str:
        """The document's CreationDate string ('D:YYYYMMDDHHmmSS…') or ''."""
        try:
            value = self._doc.get_metadata_dict().get("CreationDate") or ""
        except Exception:  # noqa: BLE001 - unreadable metadata means unknown
            return ""
        return value if _PDF_DATE.match(value) else ""
