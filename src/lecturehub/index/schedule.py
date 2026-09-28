"""Evaluate regular class times and explicit, dated schedule exceptions."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timedelta

_TIME_RANGE = re.compile(
    r"(?<![0-9])(?P<sh>[0-2]?[0-9]):(?P<sm>[0-5][0-9])\s*[-–—~〜～]\s*"
    r"(?P<eh>[0-2]?[0-9]):(?P<em>[0-5][0-9])(?![0-9])"
)


@dataclass(frozen=True)
class ScheduledClass:
    course_id: str
    course: str
    date: str
    start_ms: int
    end_ms: int
    kind: str = "정규"
    note: str = ""


@dataclass(frozen=True)
class TodaySchedule:
    at: str
    current: list[ScheduledClass]
    next: ScheduledClass | None
    classes: list[ScheduledClass]
    warnings: list[str]


def _clock_range(note: str) -> tuple[int, int] | None:
    matches = list(_TIME_RANGE.finditer(note))
    if len(matches) != 1:
        return None
    match = matches[0]
    sh, sm, eh, em = (int(match[key]) for key in ("sh", "sm", "eh", "em"))
    if sh > 23 or eh > 23:
        return None
    start, end = (sh * 60 + sm) * 60_000, (eh * 60 + em) * 60_000
    return (start, end) if end > start else None


def _day(connection: sqlite3.Connection, day: date) -> tuple[list[ScheduledClass], list[str]]:
    rows = connection.execute(
        "SELECT c.id, c.folder_name, s.start, s.end FROM Schedule s "
        "JOIN Course c ON c.id = s.course_id WHERE s.weekday = ? ORDER BY s.start, c.folder_name",
        (day.weekday(),),
    ).fetchall()
    classes = [ScheduledClass(row[0], row[1], day.isoformat(), row[2], row[3]) for row in rows]
    exceptions = connection.execute(
        "SELECT e.course_id, c.folder_name, e.kind, e.note FROM ScheduleException e "
        "LEFT JOIN Course c ON c.id = e.course_id WHERE e.date = ? ORDER BY e.id",
        (day.isoformat(),),
    ).fetchall()
    warnings = []
    # Removing the regular occurrences first makes a cancellation plus an
    # explicit make-up session deterministic, independent of insertion order.
    for course_id, _course, kind, _note in exceptions:
        if kind in {"휴강", "대체", "시간변경"}:
            classes = [item for item in classes if course_id is not None and item.course_id != course_id]
    for course_id, course, kind, note in exceptions:
        if kind == "휴강":
            continue
        times = _clock_range(note)
        if times is None or course_id is None:
            if kind != "대체" or times is not None or course_id is None:
                warnings.append(
                    f"{day.isoformat()} {course or '전체 과목'} {kind}: 과목과 명시적 HH:MM-HH:MM 시간이 필요합니다."
                )
            # A dated replacement with no new time cancels its original
            # occurrence; a replacement slot is never guessed from prose.
            continue
        classes.append(ScheduledClass(course_id, course, day.isoformat(), *times, kind=kind, note=note))
    unique = {(item.course_id, item.start_ms, item.end_ms): item for item in classes}
    return sorted(unique.values(), key=lambda item: (item.start_ms, item.course, item.course_id)), warnings


def daily_schedule(connection: sqlite3.Connection, day: date) -> list[ScheduledClass]:
    """Return that date's class occurrences after all registered exceptions.

    Weekdays use Python's Monday=0 convention, and clock times are milliseconds
    after midnight. Explicit HH:MM-HH:MM ranges in exception notes supply
    make-up/replacement times. Recurrence is never inferred from free prose.
    """
    return _day(connection, day)[0]


def today(connection: sqlite3.Connection, now: datetime, *, horizon_days: int = 7) -> TodaySchedule:
    """Return current and next classes in the supplied local wall-clock time.

    Before a class starts it appears as ``next`` (including TODAY-001 at 10:00
    for a 10:05 class). At an exact end time it is no longer current.
    """
    if horizon_days < 0:
        raise ValueError("horizon_days must not be negative")
    classes, warnings = _day(connection, now.date())
    now_ms = ((now.hour * 60 + now.minute) * 60 + now.second) * 1000 + now.microsecond // 1000
    current = [item for item in classes if item.start_ms <= now_ms < item.end_ms]
    upcoming = [item for item in classes if item.start_ms > now_ms]
    for offset in range(1, horizon_days + 1):
        future, notes = _day(connection, now.date() + timedelta(days=offset))
        warnings.extend(notes)
        upcoming.extend(future)
        if upcoming:
            break
    return TodaySchedule(now.isoformat(), current, upcoming[0] if upcoming else None, classes, warnings)
