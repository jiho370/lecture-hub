"""CLI for the assignment helper: list, pack (gather for Claude), consent, export (user request 2026-09-29)."""
from __future__ import annotations

import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path

import typer

from lecturehub.core.textio import read_text_any
from .cli import RootOption, _fail, _library


def _consent(root: Path):
    from lecturehub.transcription.consent import ConsentStore

    return ConsentStore(Path(root).resolve() / "_lecturehub" / "consent.json")


def register(app: typer.Typer) -> None:
    assignment_app = typer.Typer(no_args_is_help=True, help="과제 도우미: 과제 묶음 만들기·동의·제출본 내보내기")

    @assignment_app.command("list")
    def list_(root: RootOption = Path("."), all_: bool = typer.Option(False, "--all", help="마감 지난 과제도")) -> None:
        """달력의 과제(eTL·직접 입력)와 묶음 상태."""
        from . import assignment_pack

        try:
            with _library(root) as connection:
                items = assignment_pack.assignments(connection, datetime.now().astimezone().date())
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        store = _consent(root)
        for item in items:
            if item["d_day"] < 0 and not all_:
                continue
            pack = assignment_pack.pack_dir(root, item["source_ref"] or item["event_id"])
            dday = "D-day" if item["d_day"] == 0 else f"D-{item['d_day']}" if item["d_day"] > 0 else f"D+{-item['d_day']}"
            state = "묶음 있음" if (pack / "pack.json").is_file() else "묶음 없음"
            agreed = "" if item["course"] and store.granted(assignment_pack.PROVIDER, item["course"]) else " · 동의 전"
            typer.echo(f"{dday:>6}  {item['due']}  {item['course'] or '(과목 없음)'} · {item['title']}  "
                       f"[{item['source_ref'] or item['event_id']}] {state}{agreed}")

    @assignment_app.command("pack")
    def pack(key: str, root: RootOption = Path("."),
             kind: str = typer.Option("", "--type", help="과제 유형을 정한다(report·qa·calc·excel·lab·design·slides·code·language). "
                                                         "한 번 정하면 다시 만들어도 유지")) -> None:
        """과제 묶음을 만든다(다시 만들면 sources만 새로, inputs·drafts·submit은 그대로). 결과 폴더와 README 경로를 출력."""
        from . import assignment_pack

        try:
            with _library(root) as connection:
                manifest = assignment_pack.build(connection, root, key, consent=_consent(root), kind=kind or None)
        except assignment_pack.ConsentNeeded as exc:
            typer.echo(f"동의 필요: {exc}", err=True)
            typer.echo(f"동의 문구: {assignment_pack.CONSENT_NOTICE}", err=True)
            raise typer.Exit(code=3) from exc
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        files = manifest["files"]
        typer.echo(f"묶음: {manifest['pack']}")
        typer.echo(f"README: {Path(manifest['pack']) / 'README.md'}")
        typer.echo(f"과제 파일 {len(files['assignment'])} · 작성요령 {len(files['guide'])} · 강의계획서 {len(files['syllabus'])} · "
                   f"수업 {len(manifest['lectures'])}회 · AI 규정: {manifest['ai_policy']['summary']}")
        kind_info = manifest["type"]
        typer.echo(f"유형: {kind_info['type']} ({kind_info['label']}, "
                   f"{'사용자가 정함' if kind_info['source'] == 'user' else '추정 ' + kind_info['confidence']}) · "
                   f"과목 지침: {'있음' if manifest['course_guide'] else '없음'} · 추가 자료 {len(manifest['inputs'])} · "
                   f"문체 샘플 {len(manifest['style'])}")

    @assignment_app.command("consent")
    def consent(course: str = typer.Option(..., "--course", help="과목 폴더 이름"),
                by: str = typer.Option(..., "--by", help="누가 동의했는지(예: user-chat, user-app)"),
                root: RootOption = Path(".")) -> None:
        """사용자가 동의한 과목만 기록한다. 에이전트는 사용자에게 묻고 '예'를 받은 뒤에만 실행한다."""
        from . import assignment_pack

        try:
            _consent(root).grant(assignment_pack.PROVIDER, course, int(time.time() * 1000),
                                 assignment_pack.CONSENT_NOTICE, by=by)
        except (OSError, ValueError) as exc:
            _fail(exc)
        typer.echo(f"동의 기록: {course} ({by})")

    @assignment_app.command("export")
    def export(key: str, draft: Path, root: RootOption = Path("."),
               name: str = typer.Option("", "--name", help="제출 파일 이름(확장자 없이). 기본: 초안 이름"),
               font: str = typer.Option("", "--font", help="기본: 과목 지침의 '내보내기', 없으면 맑은 고딕"),
               size: float = typer.Option(0, "--size", help="기본: 과목 지침, 없으면 11"),
               line: int = typer.Option(0, "--line", help="줄간격 %. 기본: 과목 지침, 없으면 160"),
               margins: str = typer.Option("", "--margins", help="위,아래,왼쪽,오른쪽 mm. 기본: 과목 지침, 없으면 22,22,22.5,22.5"),
               title_lines: int = typer.Option(-1, "--title-lines", help="가운데 정렬할 첫 줄 수(제목·과목·이름). 기본: 과목 지침, 없으면 3")) -> None:
        """초안(마크다운)을 submit/에 .docx(한글·워드에서 열림)와 .html(한글에 붙여넣기)로 내보낸다.
        비워 둔 서식은 이번 학기 과목 지침의 '- 내보내기:' 줄에서 가져온다."""
        from lecturehub.materials import docx_export

        from . import assignment_guides, assignment_pack

        try:
            with _library(root) as connection:
                item = assignment_pack.find(connection, key)
            guide = assignment_guides.read(root, item["course"]) if item["course"] else None
            preset = assignment_guides.export_options((guide or {}).get("fields", {}).get("내보내기", ""))
            font = font or preset.get("font", "맑은 고딕")
            size = size or preset.get("size", 11)
            line = line or preset.get("line", 160)
            margins = margins or preset.get("margins", "22,22,22.5,22.5")
            title_lines = title_lines if title_lines >= 0 else preset.get("title_lines", 3)
            pack = assignment_pack.pack_dir(root, item["source_ref"] or item["event_id"])
            source = draft.resolve()
            if not source.is_relative_to(pack):
                raise ValueError("초안은 이 과제 묶음 폴더 안에 있어야 합니다.")
            top, bottom, left, right = (float(x) for x in margins.split(","))
            style = docx_export.Style(font=font, size_pt=size, line_pct=line,
                                      margins_mm={"top": top, "bottom": bottom, "left": left, "right": right})
            text = read_text_any(source)
            stem = name or source.stem
            docx = docx_export.to_docx(text, pack / "submit" / f"{stem}.docx", style, title_lines)
            page = docx_export.to_html(text, pack / "submit" / f"{stem}.html", style, title_lines)
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)
        typer.echo(json.dumps({"docx": str(docx), "html": str(page)}, ensure_ascii=False))

    @assignment_app.command("guides")
    def guides(root: RootOption = Path("."), init: bool = typer.Option(False, "--init", help="이번 학기 과목 중 지침이 없는 과목에 빈 틀을 만든다"),
               html: bool = typer.Option(False, "--html", help="학기별로 모아 보는 index.html을 만든다"),
               open_: bool = typer.Option(False, "--open", help="index.html을 만들어 연다")) -> None:
        """과목별 과제 지침(_lecturehub/assignments/guides/<학기>/<과목>.md)을 학기별로 보여 준다. 파일은 직접 고쳐도 된다."""
        from . import assignment_guides

        try:
            if init:
                with _library(root) as connection:
                    semester = assignment_guides.current_semester(root)
                    courses = [r[0] for r in connection.execute(
                        "SELECT folder_name FROM Course WHERE term = ? ORDER BY folder_name", (semester,))]
                    if not courses:
                        courses = [r[0] for r in connection.execute("SELECT folder_name FROM Course ORDER BY folder_name")]
                for path in assignment_guides.init(root, courses):
                    typer.echo(f"틀 만듦: {path}")
            for group in assignment_guides.listing(root):
                typer.echo(f"[{group['semester']}]{' (이번 학기 — 과제 묶음에 쓰임)' if group['current'] else ''}")
                for path in group["files"]:
                    typer.echo(f"  {path}")
            if html or open_:
                page = assignment_guides.to_html(root)
                typer.echo(f"보기: {page}")
                if open_:
                    import os

                    os.startfile(str(page))  # type: ignore[attr-defined]
        except (OSError, ValueError, sqlite3.Error) as exc:
            _fail(exc)

    app.add_typer(assignment_app, name="assignment")
