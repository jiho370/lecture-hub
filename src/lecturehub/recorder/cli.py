"""A-1 recorder commands, registered without modifying the core CLI."""
from __future__ import annotations

import json
import signal
import time
from enum import Enum
from pathlib import Path
from typing import Annotated

import typer

recorder_app = typer.Typer(no_args_is_help=True, help="WASAPI 공유 모드 녹음·복구")


class Mode(str, Enum):
    mic = "mic"
    loopback = "loopback"


def register(app: typer.Typer) -> None:
    app.add_typer(recorder_app, name="recorder")


@recorder_app.command()
def devices():
    """WASAPI 입력과 loopback의 현재 장치 ID를 표시한다."""
    from .devices import list_devices
    try:
        found = list_devices()
    except (OSError, RuntimeError, ValueError) as exc:
        typer.echo(f"장치 조회 실패: {exc}", err=True)
        raise typer.Exit(1) from exc
    typer.echo("ID  mode      native Hz  channels  default  device")
    for device in found:
        mode = "loopback" if device.is_loopback else "mic"
        typer.echo(f"{device.index:<3} {mode:<9} {device.sample_rate:<10} {device.channels:<9} "
                   f"{'*' if device.is_default else '-':<8} {device.name}")


@recorder_app.command()
def record(
    mode: Annotated[Mode, typer.Option(help="mic 또는 loopback")] = Mode.mic,
    device: Annotated[int | None, typer.Option(help="devices에 표시된 ID")] = None,
    out: Annotated[Path, typer.Option(help="세션 폴더를 만들 위치")] = Path("_lecturehub/recordings"),
    course: Annotated[str, typer.Option(help="과목명")] = "",
    quiet_dbfs: Annotated[float, typer.Option(min=-120, max=0, help="D-009 임시 RMS dBFS 기준")] = -50,
    duration: Annotated[float | None, typer.Option(min=0.1, help="시험용 자동 종료(초)")] = None,
):
    """녹음한다. Ctrl+C로 안전하게 종료하고 WAV 세그먼트를 남긴다."""
    from .capture import WasapiSource
    from .session import RecordingSession

    stopped = False

    def request_stop(signum, frame):
        nonlocal stopped
        stopped = True

    previous = signal.signal(signal.SIGINT, request_stop)
    break_previous = None
    if hasattr(signal, "SIGBREAK"):
        break_previous = signal.signal(signal.SIGBREAK, request_stop)
    session = None
    started = False
    report = None
    try:
        source = WasapiSource(mode.value, device)
        session = RecordingSession(source, out, mode=mode.value, course=course, quiet_dbfs=quiet_dbfs)
        path = session.start()
        started = True
        typer.echo(f"세션: {path}\n공유 모드 · {source.sample_rate} Hz · Ctrl+C로 종료")
        begin = time.monotonic()
        next_meter = begin
        cause, certainty = "unknown", "unknown"
        while True:
            now = time.monotonic()
            if stopped:
                cause, certainty = "user_stop", "confirmed"
                break
            if session.error or source.error or not source.active:
                break
            if duration is not None and now - begin >= duration:
                cause, certainty = "scheduled_stop", "confirmed"
                break
            if now >= next_meter:
                peak, rms, quiet_warning = session.level_snapshot()
                warning = " | 소리 매우 작음/오디오 데이터 없음 (30초 이상)" if quiet_warning else ""
                if session.dropped_samples or session.status_count:
                    warning += f" | 캡처 누락/상태 경고: {session.dropped_samples} samples/{session.status_count}"
                typer.echo(f"\r{int(now - begin):>5}s peak {peak:6.1f} / "
                           f"RMS {rms:6.1f} dBFS{warning}".ljust(130), nl=False)
                next_meter = now + 0.5
            time.sleep(0.05)
        report = session.stop(cause, certainty)
        started = False
        typer.echo("\n" + json.dumps(report, ensure_ascii=False))
    except (OSError, RuntimeError, ValueError) as exc:
        typer.echo(f"\n녹음 오류: {exc}", err=True)
        raise typer.Exit(1) from exc
    finally:
        if started:
            session.stop("unknown", "unknown")
        signal.signal(signal.SIGINT, previous)
        if break_previous is not None:
            signal.signal(signal.SIGBREAK, break_previous)
    if report and (report["partial"] or report["cause"] == "unknown"):
        raise typer.Exit(1)


@recorder_app.command()
def recover(session_folder: Path):
    """비정상 종료 세션의 마지막 WAV를 복구하고 추정 원인을 보고한다."""
    from .recovery import recover_session
    try:
        typer.echo(json.dumps(recover_session(session_folder), ensure_ascii=False, indent=2, default=str))
    except (OSError, RuntimeError, ValueError) as exc:
        typer.echo(f"복구 실패: {exc}", err=True)
        raise typer.Exit(1) from exc


@recorder_app.command()
def finalize(session_folder: Path):
    """세그먼트를 보존하면서 병합하고 길이를 확인한다."""
    from .finalize import finalize_session
    try:
        typer.echo(json.dumps(finalize_session(session_folder), ensure_ascii=False, indent=2, default=str))
    except (OSError, RuntimeError, ValueError) as exc:
        typer.echo(f"병합 실패: {exc}", err=True)
        raise typer.Exit(1) from exc
