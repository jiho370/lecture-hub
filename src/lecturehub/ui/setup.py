"""First-run setup: choose the data folder, enter the timetable, write the recorder settings (release prep, 2026-11).

Pure file work, no window code, so it can be tested. The app calls it from ``Backend.setup_apply`` and then asks the
user to reopen the app (the library and media objects are built from the folder chosen at start).
Writes only: the settings file in %APPDATA%\\LectureHub, recorder.toml in %APPDATA%\\lecturehub, and inside the chosen
folder (course folders, 시간표.csv, _lecturehub). An existing 시간표.csv or recorder.toml is never overwritten.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import date
from pathlib import Path

from lecturehub.core import settings, tools

DAYS = "월화수목금토일"
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_TIME = re.compile(r"^([01]?\d|2[0-3]):[0-5]\d$")
_TERM = re.compile(r"^[0-9A-Za-z가-힣 ._-]{1,24}$")


class SetupError(ValueError):
    """The entered setup values are not usable; the message is shown to the user."""


def suggested_term(today: date | None = None) -> str:
    """'26-1' (Mar-Aug) or '26-2' (Sep-Dec; Jan-Feb belongs to the previous year's second term)."""
    today = today or date.today()
    year, half = (today.year, 1) if 3 <= today.month <= 8 else (today.year if today.month >= 9 else today.year - 1, 2)
    return f"{year % 100:02d}-{half}"


def suggested_parent() -> Path:
    return Path.home() / "Documents" / "LectureHub"


def folder_name(name: str) -> str:
    cleaned = _BAD.sub(" ", name or "").strip().rstrip(". ")
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned or cleaned in {".", ".."} or cleaned.startswith("_"):
        raise SetupError(f"과목 이름을 쓸 수 없습니다: {name!r}")
    return cleaned


def clean_courses(courses: list[dict]) -> list[dict]:
    """Validate rows from the wizard: ``{name, slots: [{day, start, end}]}`` → same shape with a folder name."""
    out, seen = [], set()
    for row in courses or []:
        folder = folder_name(str(row.get("name", "")))
        if folder in seen:
            raise SetupError(f"같은 과목이 두 번 있습니다: {folder}")
        seen.add(folder)
        slots = []
        for slot in row.get("slots") or []:
            day, start, end = str(slot.get("day", "")).strip(), str(slot.get("start", "")).strip(), str(slot.get("end", "")).strip()
            if day not in tuple(DAYS) or not _TIME.match(start) or not _TIME.match(end) or start.zfill(5) >= end.zfill(5):
                raise SetupError(f"{folder}: 시간표 칸이 올바르지 않습니다(요일 {day!r}, {start!r}~{end!r})")
            slots.append({"day": day, "start": start.zfill(5), "end": end.zfill(5)})
        out.append({"name": str(row.get("name", "")).strip(), "folder": folder, "slots": slots})
    return out


def timetable_csv(courses: list[dict]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["폴더", "과목", "요일", "시작", "종료"])
    for course in courses:
        for slot in course["slots"]:
            writer.writerow([course["folder"], course["name"], slot["day"], slot["start"], slot["end"]])
    return buf.getvalue()


def recorder_toml(out_dir: Path, timetable: Path | None) -> str:
    lines = ["[recorder]", f"out_dir = '{out_dir}'", 'mode = "mic"']
    if timetable:
        lines.append(f"timetable = '{timetable}'")
    return "\n".join(lines) + "\n"


def info() -> dict:
    root = settings.data_root()
    return {"needs_setup": root is None, "root": str(root) if root else "", "term": suggested_term(),
            "parent": str(suggested_parent()), "tools": tools.status(check_login=False)}


def apply(parent: str, term: str, courses: list[dict]) -> dict:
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
    root = base / term
    try:
        (root / "_lecturehub" / "recordings").mkdir(parents=True, exist_ok=True)
        for course in rows:
            (root / course["folder"]).mkdir(exist_ok=True)
        timetable = root / "시간표.csv"
        if rows and not timetable.exists():
            timetable.write_text(timetable_csv(rows), encoding="utf-8-sig", newline="")
        config = _recorder_config_path()
        if not config.exists():
            config.parent.mkdir(parents=True, exist_ok=True)
            config.write_text(recorder_toml(root / "_lecturehub" / "recordings", timetable if timetable.exists() else None),
                              encoding="utf-8")
    except OSError as exc:
        raise SetupError(f"폴더를 만들 수 없습니다: {exc}") from exc
    settings.save({"data_root": str(root), "term": term})
    return {"ok": True, "root": str(root), "courses": [c["folder"] for c in rows], "restart": True}


def _recorder_config_path() -> Path:
    from lecturehub.recorder.classconfig import default_config_path

    return default_config_path()
