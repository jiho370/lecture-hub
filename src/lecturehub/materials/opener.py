"""Open lecture materials in the user's own programs (D-056) and render page previews.

- PDF: the default PDF program at a page. Chrome/Edge take ``file:///…pdf#page=N``.
  Other programs open the file; the page may not be applied (reported back).
- PPTX/PPSX/PPT: converted to PDF with PowerPoint when installed, cached under
  _lecturehub\\cache\\pdf, then opened like a PDF. Without PowerPoint: default program.
- HWP and anything else: the default program.
Originals in the course folders are only read.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

SLIDES = {".pptx", ".ppsx", ".ppt"}
CREATE_NO_WINDOW = 0x08000000


def _cache(root: Path, kind: str) -> Path:
    folder = Path(root) / "_lecturehub" / "cache" / kind
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _key(path: Path) -> str:
    stat = path.stat()
    return hashlib.sha256(f"{path.resolve()}|{stat.st_size}|{stat.st_mtime_ns}".encode()).hexdigest()[:20]


def default_pdf_program() -> tuple[str | None, str | None]:
    """(ProgId, executable) of the user's default .pdf handler."""
    if os.name != "nt":
        return None, None
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\.pdf\UserChoice") as key:
            prog_id = winreg.QueryValueEx(key, "ProgId")[0]
    except OSError:
        return None, None
    try:
        with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, rf"{prog_id}\shell\open\command") as key:
            command = winreg.QueryValueEx(key, "")[0]
    except OSError:
        return prog_id, None
    exe = command.split('"')[1] if command.startswith('"') else command.split()[0]
    return prog_id, exe


def program_label() -> str:
    """What the open button names: the user's default PDF program."""
    prog_id, _ = default_pdf_program()
    for key, label in (("Chrome", "Chrome"), ("MSEdge", "Edge"), ("Acro", "Acrobat"), ("Hwp", "한글")):
        if prog_id and key.lower() in prog_id.lower():
            return label
    return "PDF 프로그램"


def powerpoint_available() -> bool:
    if os.name != "nt":
        return False
    import winreg

    try:
        winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, r"PowerPoint.Application").Close()
        return True
    except OSError:
        return False


def slides_to_pdf(path: Path, root: Path, timeout: float = 180) -> Path:
    """PowerPoint export (ppSaveAsPDF = 32), cached by path/size/mtime; the original is only read."""
    out = _cache(root, "pdf") / f"{_key(path)}.pdf"
    if out.is_file():
        return out
    quote = lambda p: str(p).replace("'", "''")
    command = (f"$app = New-Object -ComObject PowerPoint.Application; "
               f"$doc = $app.Presentations.Open('{quote(path)}', $true, $false, $false); "
               f"$doc.SaveAs('{quote(out)}', 32); $doc.Close(); $app.Quit()")
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                            capture_output=True, text=True, timeout=timeout, check=False,
                            creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
    if result.returncode or not out.is_file():
        raise RuntimeError("PowerPoint로 PDF 변환에 실패했습니다: " + (result.stderr or result.stdout).strip()[-200:])
    return out


def open_material(path: str | Path, page: int, root: Path) -> dict:
    """Open with the user's program; say what actually happened (page applied or not)."""
    path = Path(path)
    if not path.is_file():
        return {"ok": False, "error": f"파일이 없습니다: {path.name}"}
    suffix = path.suffix.lower()
    if suffix in SLIDES and powerpoint_available():
        try:
            path, suffix = slides_to_pdf(path, root), ".pdf"
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
            os.startfile(str(path))
            return {"ok": True, "program": "default", "page_applied": False, "note": str(exc)}
    if suffix == ".pdf":
        prog_id, exe = default_pdf_program()
        if exe and prog_id and ("Chrome" in prog_id or "MSEdge" in prog_id) and Path(exe).is_file():
            url = Path(path).resolve().as_uri() + f"#page={max(1, int(page))}"
            subprocess.Popen([exe, url], creationflags=CREATE_NO_WINDOW if os.name == "nt" else 0)
            return {"ok": True, "program": prog_id, "page_applied": True, "opened": str(path)}
        os.startfile(str(path))
        return {"ok": True, "program": prog_id or "default", "page_applied": False, "opened": str(path)}
    os.startfile(str(path))
    return {"ok": True, "program": "default", "page_applied": False, "opened": str(path)}


def render_page(path: str | Path, page: int, root: Path, width: int = 1280) -> Path | None:
    """PNG preview of one page (PDF, or slides converted with PowerPoint). None when not possible."""
    path = Path(path)
    if path.suffix.lower() in SLIDES:
        if not powerpoint_available():
            return None
        path = slides_to_pdf(path, root)
    if path.suffix.lower() != ".pdf" or not path.is_file():
        return None
    out = _cache(root, "pages") / f"{_key(path)}_{int(page)}_{width}.png"
    if out.is_file():
        return out
    import pymupdf

    with pymupdf.open(path) as document:
        index = max(0, min(int(page), document.page_count) - 1)
        target = document[index]
        zoom = width / target.rect.width
        target.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).save(out)
    return out
