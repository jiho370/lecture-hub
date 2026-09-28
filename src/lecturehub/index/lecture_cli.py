"""CLI for lecture-centred views and the transcript-in-use pointer (D-049)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import typer

from .cli import RootOption, _fail, _library


def register(app: typer.Typer) -> None:
    lecture_app = typer.Typer(no_args_is_help=True, help="회차(Lecture) 단위 보기와 사용본")

    @lecture_app.command("refresh-in-use")
    def refresh_in_use(root: RootOption = Path(".")) -> None:
        """사용자가 고르지 않은 회차의 사용본을 우선순위 규칙으로 기록한다(추가만, 사용자 선택은 유지)."""
        from . import lectures

        try:
            with _library(root) as connection, connection:
                ids = [row[0] for row in connection.execute("SELECT id FROM Lecture ORDER BY date, id")]
                changed = [lecture_id for lecture_id in ids if lectures.refresh_policy(connection, lecture_id)]
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        typer.echo(f"회차 {len(ids)}개 중 사용본 기록 {len(changed)}건")

    @lecture_app.command("show")
    def show(lecture_id: str, root: RootOption = Path(".")) -> None:
        """회차의 녹음·전사(엔진)·자료·사용본·상태를 보여 준다(전사 본문은 출력하지 않음)."""
        from . import lectures

        try:
            with _library(root) as connection:
                detail = lectures.lecture_detail(connection, lecture_id)
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        typer.echo(f"{detail['course']} {detail['n']}강 · {detail['date']}({detail['weekday']}) · {detail['state']['label']}")
        for t in detail["transcripts"]:
            typer.echo(f"  전사 {t['label']}: {t['segments']}문단{' · 사용본' if t['in_use'] else ''}"
                       f"{'' if t['media_id'] else ' · 연결된 원음 없음'}")
        typer.echo(f"  녹음 {len(detail['recordings'])} · 자료 {len(detail['materials'])} · 노트 {len(detail['notes'])}")
        for step in detail["history"]:
            typer.echo(f"  사용본 기록: {step['from']} → {step['to']} ({step['decided_by']}: {step['reason']})")

    app.add_typer(lecture_app, name="lecture")
