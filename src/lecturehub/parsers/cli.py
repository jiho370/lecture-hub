"""Transcript summary CLI; deliberately does not print transcript content."""

from pathlib import Path
from typing import Annotated

import typer

from lecturehub.core.textio import EncodingSuspectError
from lecturehub.core.timeutil import format_timestamp

from . import TranscriptParseError, parse_file


def register(app: typer.Typer) -> None:
    @app.command("parse")
    def parse_command(
        path: Annotated[Path, typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True)],
    ) -> None:
        """Print the detected engine, segment count and first/last start time."""
        try:
            result = parse_file(path)
        except (OSError, EncodingSuspectError, TranscriptParseError) as exc:
            typer.echo(f"Error: {exc}", err=True)
            raise typer.Exit(1) from exc
        first = format_timestamp(result.segments[0].start_ms) if result.segments else "-"
        last = format_timestamp(result.segments[-1].start_ms) if result.segments else "-"
        typer.echo(f"engine: {result.engine}")
        typer.echo(f"segments: {len(result.segments)}")
        typer.echo(f"first: {first}")
        typer.echo(f"last: {last}")
        if result.engine == "unknown":
            typer.echo("Warning: unknown transcript format; engine needs confirmation", err=True)
