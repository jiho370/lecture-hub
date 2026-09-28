"""Database commands owned by track B."""

import sqlite3
from pathlib import Path
from typing import Annotated

import typer

from lecturehub.core.db import init_db
from lecturehub.core.paths import database_path


def register(app: typer.Typer) -> None:
    db_app = typer.Typer(no_args_is_help=True, help="학기별 데이터베이스 관리")

    @db_app.command("init")
    def initialize(
        root: Annotated[
            Path,
            typer.Option("--root", exists=True, file_okay=False, readable=True, help="학기 루트 폴더"),
        ],
    ) -> None:
        """학기 루트의 _lecturehub/lecturehub.sqlite를 초기화한다."""
        try:
            destination = database_path(root)
            init_db(destination)
        except (OSError, sqlite3.Error, ValueError) as exc:
            typer.echo(f"DB 초기화 실패: {exc}", err=True)
            raise typer.Exit(code=1) from exc
        typer.echo(f"DB 준비 완료: {destination}")

    app.add_typer(db_app, name="db")
