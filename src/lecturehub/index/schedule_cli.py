"""CLI for user-confirmed, explicitly dated schedule exceptions."""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Annotated

import typer

from .cli import RootOption, _fail, _library
from .schedule import add_exceptions, exception_dates, resolve_course


def _iso_date(value: str | None) -> date | None:
    if value is None:
        return None
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            raise ValueError
        return date.fromisoformat(value)
    except ValueError as exc:
        raise typer.BadParameter("날짜는 유효한 YYYY-MM-DD 형식이어야 합니다.") from exc


def _weekday(value: str | None) -> int | None:
    if value is None:
        return None
    day = value.strip().removesuffix("요일")
    if day not in tuple("월화수목금토일"):
        raise typer.BadParameter("--weekday는 월, 화, 수, 목, 금, 토, 일 중 하나입니다.")
    return "월화수목금토일".index(day)


def register(app: typer.Typer) -> None:
    """Attach ``lecturehub schedule except add`` to the main application."""
    schedule_app = typer.Typer(no_args_is_help=True, help="시간표와 사용자 확인 일정 예외")
    exception_app = typer.Typer(no_args_is_help=True, help="날짜가 명확한 휴강·대체·보강 등록")

    @exception_app.command("add")
    def add(
        kind: Annotated[str, typer.Option("--kind", help="휴강 / 대체 / 보강 / 시간변경")],
        note: Annotated[str, typer.Option("--note", help="사용자 확인 근거. 보강·시간변경은 HH:MM-HH:MM 포함")],
        root: RootOption = Path("."),
        on_date: Annotated[str | None, typer.Option("--date", help="한 날짜 YYYY-MM-DD")] = None,
        start: Annotated[str | None, typer.Option("--from", help="매주 반복 시작 YYYY-MM-DD")] = None,
        until: Annotated[str | None, typer.Option("--until", help="매주 반복 마지막 날짜 YYYY-MM-DD, 포함")] = None,
        weekday: Annotated[str | None, typer.Option("--weekday", help="반복 요일 월~일")] = None,
        course: Annotated[str | None, typer.Option("--course", help="과목 ID, 폴더 이름, 코드 또는 약어")] = None,
        all_courses: Annotated[bool, typer.Option("--all-courses", help="모든 과목에 적용")] = False,
        as_json: Annotated[bool, typer.Option("--json")] = False,
    ) -> None:
        """원본 시간표를 바꾸지 않고 DB에 사용자 예외와 근거·이벤트를 저장한다."""
        if (course is None) == (not all_courses):
            raise typer.BadParameter("--course 또는 --all-courses 중 하나만 지정하세요.")
        try:
            dates = exception_dates(on_date=_iso_date(on_date), start=_iso_date(start), until=_iso_date(until),
                                    weekday=_weekday(weekday))
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        try:
            with _library(root) as connection, connection:
                course_id = None if all_courses else resolve_course(connection, course)
                result = add_exceptions(connection, dates, course_id=course_id, kind=kind, note=note)
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        if as_json:
            typer.echo(json.dumps(asdict(result), ensure_ascii=False, indent=2))
            return
        scope = "전 과목" if all_courses else course
        typer.echo(f"일정 예외: {scope} · {kind} · {len(result.dates)}일")
        typer.echo(f"신규 {len(result.created)}건 · 기존 {len(result.existing)}건")
        typer.echo("날짜: " + ", ".join(result.dates))

    schedule_app.add_typer(exception_app, name="except")
    app.add_typer(schedule_app, name="schedule")
