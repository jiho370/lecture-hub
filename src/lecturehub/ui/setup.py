"""First-run setup: choose the data folder, enter the timetable, write the recorder settings (release prep, 2026-11).

Pure file work, no window code, so it can be tested. The app calls it from ``Backend.setup_apply`` and then asks the
user to reopen the app (the library and media objects are built from the folder chosen at start).
Writes only: the settings file in %APPDATA%\\LectureHub, recorder.toml in %APPDATA%\\lecturehub, and inside the chosen
folder (course folders, 시간표.csv, _lecturehub). An existing 시간표.csv or recorder.toml is never overwritten.
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from lecturehub.core import settings, timetable, tools
from lecturehub.core.timetable import DAYS, TimetableError as SetupError  # noqa: F401 - DAYS kept for callers

_TERM = re.compile(r"^[0-9A-Za-z가-힣 ._-]{1,24}$")


def suggested_term(today: date | None = None) -> str:
    """'26-1' (Mar-Aug) or '26-2' (Sep-Dec; Jan-Feb belongs to the previous year's second term)."""
    today = today or date.today()
    year, half = (today.year, 1) if 3 <= today.month <= 8 else (today.year if today.month >= 9 else today.year - 1, 2)
    return f"{year % 100:02d}-{half}"


def suggested_parent() -> Path:
    return Path.home() / "Documents" / "LectureHub"


folder_name = timetable.folder_name
timetable_csv = timetable.to_csv


def clean_courses(courses: list[dict]) -> list[dict]:
    """Validate rows from the wizard: ``{name, slots: [{day, start, end}]}`` → same shape with a folder name."""
    return timetable.clean([{"name": row.get("name", ""), "slots": row.get("slots")} for row in courses or []])


def recorder_toml(out_dir: Path, timetable: Path | None) -> str:
    lines = ["[recorder]", f"out_dir = '{out_dir}'", 'mode = "mic"']
    if timetable:
        lines.append(f"timetable = '{timetable}'")
    return "\n".join(lines) + "\n"


def info() -> dict:
    root = settings.data_root()
    return {"needs_setup": root is None, "trial": bool(settings.get("trial")), "root": str(root) if root else "",
            "term": suggested_term(),
            "parent": str(suggested_parent()), "tools": tools.status(check_login=False)}


def layout_preview(term: str, courses: list[str], style: str) -> dict:
    """The folder tree the wizard shows beside the layout choice. Category folders appear on first use only."""
    if style not in settings.LAYOUTS:
        raise SetupError("폴더 방식을 고르세요")
    names = [n for n in (str(c).strip() for c in courses or []) if n][:4] or ["과목 이름"]
    cats = " · ".join(settings.LAYOUTS[style])
    lines = [f"{term or '학기'}\\"]
    if style == "existing":
        lines += ["  (고른 폴더를 그대로 읽습니다. 옮기지 않고, 정리는 제안 → 확인 → 되돌리기로만 합니다)"]
    else:
        lines += [f"  {name}\\   {cats}" for name in names]  # short lines: the wizard's preview box is narrow
        if style == "detailed":
            lines += ["  녹음본\\과목\\   보관용 복사본", "  전사본\\과목\\"]
    lines += ["  시간표.csv", "  _lecturehub\\   앱이 쓰는 폴더"]
    if style != "existing":
        lines += ["", "과목 안 폴더는 파일이 생길 때 만듭니다."]
    return {"style": style, "label": settings.LAYOUT_NAMES[style], "lines": lines}


def apply(parent: str, term: str, courses: list[dict], term_start: str = "", term_end: str = "",
          layout: str = "") -> dict:
    """Create ``<parent>/<term>``, its course folders and 시간표.csv, write recorder.toml and remember the folder."""
    term = (term or "").strip()
    if not _TERM.match(term):
        raise SetupError("학기 이름은 '26-2'처럼 짧게 적어 주세요.")
    if not parent or not str(parent).strip():
        raise SetupError("학기 폴더를 고르세요.")
    base = Path(parent).expanduser()
    if not base.is_absolute():
        raise SetupError("폴더는 전체 경로여야 합니다.")
    rows = clean_courses(courses)
    if layout and layout not in settings.LAYOUTS:
        raise SetupError("폴더 방식을 고르세요")
    existing = layout == "existing"  # the picked folder *is* the semester folder; only _lecturehub is added
    if existing and not base.is_dir():
        raise SetupError("이미 쓰는 학기 폴더를 고르세요.")
    root = base if existing else base / term
    try:
        (root / "_lecturehub" / "recordings").mkdir(parents=True, exist_ok=True)
        if (term_start or "").strip() or (term_end or "").strip():
            timetable.save_term(root, term_start, term_end)
        if not existing:
            for course in rows:
                (root / course["folder"]).mkdir(exist_ok=True)
        table = root / "시간표.csv"
        if rows and not table.exists():
            table.write_text(timetable_csv(rows), encoding="utf-8-sig", newline="")
        # a config written for the trial semester points at the trial folder: leaving the trial replaces it
        write_recorder_config(root, table if table.exists() else None, replace=bool(settings.get("trial")))
    except OSError as exc:
        raise SetupError(f"폴더를 만들 수 없습니다: {exc}") from exc
    settings.save({"data_root": str(root), "term": term, "trial": None})  # leaving the trial semester
    if layout:
        settings.set_folder_layout(layout)
    return {"ok": True, "root": str(root), "courses": [c["folder"] for c in rows], "restart": True}


def write_recorder_config(root: Path, table: Path | None, *, replace: bool = False) -> Path:
    """recorder.toml for this semester folder (recordings under its _lecturehub). Kept if present unless ``replace``."""
    config = _recorder_config_path()
    if replace or not config.exists():
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(recorder_toml(Path(root) / "_lecturehub" / "recordings", table), encoding="utf-8")
    return config


def _recorder_config_path() -> Path:
    from lecturehub.recorder.classconfig import default_config_path

    return default_config_path()
