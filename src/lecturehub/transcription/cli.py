"""Track C commands: lecturehub transcribe run|resume|status|plan."""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Annotated

import typer

DEFAULT_ROOT = Path(os.environ.get("LECTUREHUB_ROOT", r"C:\Users\JH\Documents\대학\26-2"))
transcribe_app = typer.Typer(no_args_is_help=True, help="전사(Google 원클릭, MAI 조각 준비)")
RootOption = Annotated[Path, typer.Option("--root", help="학기 루트(쓰기는 _lecturehub 안에만)")]


def register(app: typer.Typer) -> None:
    app.add_typer(transcribe_app, name="transcribe")


def _course_for(audio: Path, course: str | None) -> str:
    if course is not None:
        return course
    if audio.parent.parent.name == "녹음본":
        return audio.parent.name
    session = audio.parent / "session.json"
    if session.is_file():
        try:
            return str(json.loads(session.read_text(encoding="utf-8")).get("course") or "")
        except (OSError, ValueError):
            return ""
    return ""


SYNTHETIC_MARKER = "synthetic_root"


def is_synthetic_root(root: Path) -> bool:
    """Only a library that declares itself synthetic (_lecturehub/synthetic_root) may use mock transcription."""
    return (Path(root) / "_lecturehub" / SYNTHETIC_MARKER).is_file()


def _recording_in_progress(root: Path) -> str | None:
    """AGENTS §2.7: no heavy work while a recorder session holds its lock."""
    from lecturehub.recorder.heartbeat import SessionLock

    recordings = root / "_lecturehub" / "recordings"
    if not recordings.is_dir():
        return None
    for folder in recordings.iterdir():
        if (folder / ".recording.lock").exists() and not (folder / "stop.json").exists():
            try:
                with SessionLock(folder):
                    pass
            except RuntimeError:
                return folder.name
    return None


def _deps():
    from .gemini import GeminiClient, load_api_key
    from .job import Deps

    if os.environ.get("LECTUREHUB_FAKE_GEMINI"):  # verification only: nothing leaves the machine
        from .fake import FakeGeminiClient

        return Deps(client_factory=FakeGeminiClient, confirm=lambda text: typer.confirm(text, default=False),
                    log=typer.echo)
    return Deps(
        client_factory=lambda: GeminiClient(load_api_key()),
        confirm=lambda text: typer.confirm(text, default=False),
        log=typer.echo,
    )


def _report(state: dict) -> None:
    from .job import level1

    typer.echo(f"작업 {state['job_id']}: {level1(state)} [{state['state']}]")
    for chunk in state.get("chunks", []):
        qa = ", ".join(issue["check"] for issue in chunk["qa"]) or "-"
        typer.echo(f"  조각 {chunk['index'] + 1}: {chunk['start_ms'] // 1000}s~{chunk['end_ms'] // 1000}s "
                   f"{chunk['state']} 요청 {chunk['requests']} QA {qa}" + (f" 오류 {chunk['error']}" if chunk["error"] else ""))
    if state.get("next_eligible_at"):
        at = datetime.fromtimestamp(state["next_eligible_at"] / 1000).astimezone()
        basis = {"provider_pt_midnight": "Gemini 일일 한도, 태평양 시간 자정 기준(D-054)",
                 "personal_local_midnight": "개인 일일 예산, 자정 기준"}.get(state.get("next_eligible_basis"), "추정")
        typer.echo(f"  다음 가능 시점: {at:%Y-%m-%d %H:%M} ({basis})")
        typer.echo(f"  이어서 하기: lecturehub transcribe resume {state['job_id']}")
    if state.get("output"):
        typer.echo(f"  결과: {state['output']}")


@transcribe_app.command()
def run(
    audio: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="녹음 파일(읽기만 한다)")],
    provider: Annotated[str, typer.Option(help="gemini")] = "gemini",
    course: Annotated[str | None, typer.Option(help="과목(동의 단위). 없으면 폴더로 추정")] = None,
    dry_run_1min: Annotated[bool, typer.Option("--dry-run-1min", help="앞 1분만 한 조각으로 시험")] = False,
    root: RootOption = DEFAULT_ROOT,
    force: Annotated[bool, typer.Option(help="녹음 중이어도 실행")] = False,
    consent_once: Annotated[bool, typer.Option("--consent-once", hidden=True,
                                               help="앱이 이 녹음에 한해 동의를 받았음(저장 안 함)")] = False,
):
    """Google Transcribe 원클릭: 동의 → 조각 → API → QA → 병합 → _lecturehub\\out\\*.txt"""
    from .gemini import GeminiError
    from .job import Job
    from .job import run as run_job
    from .presets import load_preset

    busy = _recording_in_progress(root)
    if busy and not force:
        typer.echo(f"녹음 중인 세션이 있습니다({busy}). 녹음이 끝난 뒤 실행하세요(--force로 무시).", err=True)
        raise typer.Exit(1)
    try:
        preset = load_preset(provider)
        if preset.get("mode") != "automatic":
            raise ValueError(f"{preset['provider']}는 자동 전사 제공자가 아닙니다. 'transcribe plan'을 쓰세요.")
        mock = bool(os.environ.get("LECTUREHUB_FAKE_GEMINI"))
        if mock and not is_synthetic_root(root):
            raise ValueError("모의 전사(LECTUREHUB_FAKE_GEMINI)는 합성 표지(_lecturehub\\synthetic_root)가 있는 "
                             "폴더에서만 쓸 수 있습니다. 실제 학기 폴더에서는 쓰지 않습니다.")
        deps = _deps()
        job = Job.create(audio, root, preset["provider"], preset, course=_course_for(audio.resolve(), course),
                         dry_run_1min=dry_run_1min, now_ms=int(deps.clock().timestamp() * 1000),
                         consent_once=consent_once, mock=mock)
        typer.echo(f"작업 {job.id} 시작: {audio.name}")
        state = run_job(job, deps)
    except (OSError, ValueError, RuntimeError, GeminiError) as exc:
        typer.echo(f"전사 오류: {exc}", err=True)
        raise typer.Exit(1) from exc
    _report(state)
    if state["state"] in ("failed", "waiting_user"):
        raise typer.Exit(1)


@transcribe_app.command()
def resume(job_id: str, root: RootOption = DEFAULT_ROOT):
    """한도 대기·실패 조각을 이어서 처리한다(끝난 조각은 다시 보내지 않는다)."""
    from .gemini import GeminiError
    from .job import Job
    from .job import run as run_job

    job = Job(root / "_lecturehub" / "jobs" / job_id, root)
    if not job.state:
        typer.echo(f"작업이 없습니다: {job_id}", err=True)
        raise typer.Exit(1)
    job.state["metrics"]["manual_interventions"] += 1
    try:
        if job.state.get("live") and not job.state.get("audio") and job.state["state"] != "cancelled":
            # a live job (review L1/L2): continue from the parts already sent, then attach the master
            from .live import run_live

            state = run_live(job, _deps())
        else:
            state = run_job(job, _deps())
    except (OSError, ValueError, RuntimeError, GeminiError) as exc:
        typer.echo(f"전사 오류: {exc}", err=True)
        raise typer.Exit(1) from exc
    _report(state)
    if state["state"] in ("failed", "waiting_user"):
        raise typer.Exit(1)


@transcribe_app.command()
def live(
    session_dir: Annotated[Path, typer.Argument(exists=True, file_okay=False, help="녹음 중인 세션 폴더")],
    course: Annotated[str, typer.Option(help="과목(동의한 과목만)")] = "",
    root: RootOption = DEFAULT_ROOT,
):
    """녹음 중 전사(D-059): 20분 조각이 찰 때마다 보내고, 녹음이 끝나면 마저 보내 작업을 마친다."""
    from .consent import ConsentStore
    from .gemini import GeminiError
    from .live import create, run_live
    from .presets import load_preset
    from .store import app_dir

    if not course.strip() or not ConsentStore(app_dir(root) / "consent.json").granted("gemini_transcribe", course):
        typer.echo("녹음 중 전사는 사용자가 동의한 과목만 합니다.", err=True)
        raise typer.Exit(1)
    try:
        preset = load_preset("gemini")
        mock = bool(os.environ.get("LECTUREHUB_FAKE_GEMINI"))
        if mock and not is_synthetic_root(root):
            raise ValueError("모의 전사는 합성 표지가 있는 폴더에서만 쓸 수 있습니다.")
        deps = _deps()
        job = create(root, session_dir.resolve(), course, preset, now_ms=int(deps.clock().timestamp() * 1000),
                     mock=mock)
        typer.echo(f"녹음 중 전사 {job.id} 시작: {session_dir.name}")
        state = run_live(job, deps)
    except (OSError, ValueError, RuntimeError, GeminiError) as exc:
        typer.echo(f"녹음 중 전사 오류: {exc}", err=True)
        raise typer.Exit(1) from exc
    _report(state)


@transcribe_app.command()
def cancel(job_id: str, reason: Annotated[str, typer.Option("--reason", help="취소 이유")] = "사용자 취소",
           root: RootOption = DEFAULT_ROOT):
    """작업을 취소한다. 끝난 조각과 원시 응답은 그대로 두고, 다시 보내지 않는다(이어하기·자동 재시작 제외)."""
    import time

    from .job import Job

    job = Job(root / "_lecturehub" / "jobs" / job_id, root)
    if not job.state:
        typer.echo(f"작업이 없습니다: {job_id}", err=True)
        raise typer.Exit(1)
    if job.state["state"] in ("done", "qa_warning"):
        typer.echo("이미 끝난 작업입니다.", err=True)
        raise typer.Exit(1)
    for chunk in job.state.get("chunks", []):
        if chunk.get("state") == "running":
            chunk["state"] = "queued"  # the process was stopped mid-request; nothing will resume it
    job.state["state"] = "cancelled"
    job.event("cancelled", int(time.time() * 1000), reason=reason)
    job.save()
    typer.echo(f"취소함: {job_id}")


@transcribe_app.command()
def status(job_id: str, root: RootOption = DEFAULT_ROOT):
    """작업 상태를 보여 준다."""
    from .store import read_json

    state = read_json(root / "_lecturehub" / "jobs" / job_id / "state.json")
    if not state:
        typer.echo(f"작업이 없습니다: {job_id}", err=True)
        raise typer.Exit(1)
    _report(state)


@transcribe_app.command()
def plan(
    audio: Annotated[Path, typer.Argument(exists=True, dir_okay=False)],
    provider: Annotated[str, typer.Option(help="mai")] = "mai",
    root: RootOption = DEFAULT_ROOT,
):
    """조각만 만든다(업로드 없음). MAI 수동/에이전트 업로드용 manifest.json을 남긴다."""
    from . import audio as audio_tools
    from .chunking import estimated_bytes, parse_bitrate, plan_chunks
    from .presets import load_preset
    from .store import app_dir, ensure_inside, write_json

    preset = load_preset(provider)
    name = preset["provider"]
    source = audio.resolve()
    try:
        total = audio_tools.duration_ms(source)
        max_ms = int(preset["chunk_max_duration_s"]) * 1000
        limit = int(preset.get("max_file_bytes") or 0)
        if limit:  # never plan a chunk whose CBR estimate already exceeds the size limit
            max_ms = min(max_ms, limit * 8000 // parse_bitrate(preset.get("bitrate", "64k")) - 1000)
        window_ms = int(preset.get("split", {}).get("window_s", 30)) * 1000
        chunk_plan = plan_chunks(total, max_ms, window_ms,
                                 lambda lo, hi: audio_tools.detect_silences(source, lo, hi))
        out_dir = ensure_inside(app_dir(root) / "mai" / f"{source.stem}_{datetime.now().astimezone():%Y%m%d_%H%M%S}", root)
        chunks = []
        for chunk in chunk_plan.chunks:
            out = audio_tools.make_chunk(source, out_dir / f"{source.stem} {chunk.index + 1:02d}.mp3",
                                         chunk.start_ms, chunk.end_ms, name)
            size = out.stat().st_size
            if limit and size > limit:
                raise RuntimeError(f"조각 {chunk.index + 1}이 {size} B로 한도 {limit} B를 넘습니다.")
            chunks.append({"index": chunk.index, "path": str(out), "offset_ms": chunk.start_ms,
                           "end_ms": chunk.end_ms, "bytes": size,
                           "estimated_bytes": estimated_bytes(chunk.duration_ms, parse_bitrate(preset["bitrate"])),
                           "expected_result": f"{source.stem} {chunk.index + 1:02d} (MAI).txt"})
        write_json(out_dir / "manifest.json", {
            "audio": str(source), "provider": name, "plan": chunk_plan.as_dict(), "chunks": chunks,
            "runs_per_chunk": preset.get("runs_per_chunk", {}),
        })
    except (OSError, ValueError, RuntimeError) as exc:
        typer.echo(f"조각 준비 오류: {exc}", err=True)
        raise typer.Exit(1) from exc
    typer.echo(f"조각 {len(chunks)}개 → {out_dir}")
    for chunk in chunks:
        typer.echo(f"  {Path(chunk['path']).name}: {chunk['offset_ms'] // 1000}s~, {chunk['bytes']} B")


@transcribe_app.command()
def reparse(job_id: str, root: RootOption = DEFAULT_ROOT):
    """저장된 원시 응답으로 파싱·QA·병합을 다시 한다(API 호출 없음, 한도 소모 없음)."""
    from .job import Job
    from .job import reparse as reparse_job

    job = Job(root / "_lecturehub" / "jobs" / job_id, root)
    if not job.state:
        typer.echo(f"작업이 없습니다: {job_id}", err=True)
        raise typer.Exit(1)
    from .job import Deps

    state = reparse_job(job, Deps(client_factory=lambda: None, confirm=lambda text: False))
    _report(state)


consent_app = typer.Typer(no_args_is_help=True, help="외부 전송 동의(제공자 × 과목)")
transcribe_app.add_typer(consent_app, name="consent")


@consent_app.command("list")
def consent_list(root: RootOption = DEFAULT_ROOT):
    """저장된 동의와 권한(confirmed_by_user / synthetic_test / invalid)을 보여 준다."""
    from .consent import ConsentStore, authority_of

    store = ConsentStore(root / "_lecturehub" / "consent.json")
    for provider, courses in store.entries().items():
        for course, entry in courses.items():
            typer.echo(f"{provider} · {course or '(과목 미지정)'} · {authority_of(course, entry)} · "
                       f"{entry.get('granted_by')}")


@consent_app.command("audit")
def consent_audit(root: RootOption = DEFAULT_ROOT,
                  apply: Annotated[bool, typer.Option(help="표시를 실제로 덧붙인다(삭제 없음)")] = False):
    """실제 과목 동의로 취급하면 안 되는 옛 항목(과목 미지정, 합성 시험)을 찾아 표시한다."""
    import time

    from .consent import ConsentStore

    changes = ConsentStore(root / "_lecturehub" / "consent.json").audit(int(time.time() * 1000), apply=apply)
    for change in changes:
        typer.echo(f"{change['provider']} · {change['course'] or '(과목 미지정)'} → {change['authority']} "
                   f"({change['reason']})")
    typer.echo(("표시함" if apply else "표시할 항목") + f" {len(changes)}건")
