"""Release review 2026-11-16: recordings that used to become worthless without a word.

- the device stops giving sound (sleep/resume, unplugged and plugged back): the engine opens it again and carries on;
- Windows keeps apps from the microphone: the sound check says so instead of "normal in a quiet room";
- the disk is nearly full: said before the start and while recording.
None of these ever refuses or stops a healthy recording (D-050).
"""
from __future__ import annotations

import json
import time
from types import SimpleNamespace

import pytest

from lecturehub.recorder import preflight, service
from lecturehub.recorder.capture import FakeSource
from lecturehub.recorder.session import RecordingSession


class Device(FakeSource):
    """A synthetic source that behaves like a real device: it may come back (``recoverable``)."""

    recoverable = True

    def __init__(self, **kwargs):
        super().__init__(sample_rate=16000, duration_seconds=None, realtime=True, **kwargs)
        self.device_name = "합성 마이크"


def _wait(condition, seconds=5.0):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


def _events():
    seen = []
    return seen, lambda kind, **payload: seen.append({"type": kind, **payload})


# ---------- the session carries on with a newly opened device
def test_session_continues_in_the_same_recording_after_the_device_is_opened_again(tmp_path):
    first = Device(interrupt_after_seconds=0.3)
    session = RecordingSession(first, tmp_path / "recordings", course="합성 과목", course_source="user_pick")
    folder = session.start()
    assert _wait(lambda: first.error is not None)
    before = session.writer.total_samples
    session.swap_source(Device())
    assert _wait(lambda: session.writer.total_samples > before + 1600)
    gap = session.note_gap(1234, "source_lost")
    report = session.stop()
    assert report["cause"] == "user_stop" and report["error"] is None
    assert report["gaps"] == [gap] and gap["lost_ms"] == 1234 and gap["audio_ms"] >= before * 1000 // 16000
    assert report["partial"] is True  # a recording with a hole says so
    assert json.loads((folder / "gaps.json").read_text(encoding="utf-8"))["gaps"] == [gap]


def test_a_device_with_another_sample_rate_is_not_mixed_into_the_recording(tmp_path):
    session = RecordingSession(Device(), tmp_path / "recordings")
    session.start()
    other = FakeSource(sample_rate=48000, duration_seconds=None, realtime=True)
    with pytest.raises(ValueError, match="샘플레이트"):
        session.swap_source(other)
    assert session.source is not other
    session.stop()


def test_a_pause_is_not_a_stalled_device(tmp_path):
    session = RecordingSession(Device(), tmp_path / "recordings")
    session.start()
    assert _wait(lambda: session.writer.total_samples > 0)
    session.set_paused(True)
    time.sleep(0.3)
    assert session.idle_seconds() == 0.0
    session.set_paused(False)
    assert session.idle_seconds() < 0.2  # the silence of the pause is not counted after resuming
    session.stop()


# ---------- the engine's recovery loop
def _recovery(session, mode="mic", make=None, clock=time.monotonic):
    seen, emit = _events()
    recovery = service.Recovery(session, SimpleNamespace(mode=mode), emit, make=make, clock=clock)
    return recovery, seen


def test_recovery_reopens_a_lost_device_and_records_the_gap(tmp_path):
    first = Device(interrupt_after_seconds=0.2)
    session = RecordingSession(first, tmp_path / "recordings")
    session.start()
    assert _wait(lambda: first.error is not None)
    recovery, seen = _recovery(session, make=lambda args: Device())
    reason = recovery.reason()
    assert reason == "source_lost"
    assert recovery.step(reason) == "recovered" and recovery.count == 1 and not recovery.stalled
    assert [e["type"] for e in seen] == ["stalled", "recovered"] and seen[1]["reason"] == "source_lost"
    assert _wait(lambda: recovery.reason() is None)
    assert len(session.stop()["gaps"]) == 1


def test_recovery_keeps_trying_then_gives_up_after_the_limit(tmp_path):
    first = Device(interrupt_after_seconds=0.2)
    session = RecordingSession(first, tmp_path / "recordings")
    session.start()
    assert _wait(lambda: first.error is not None)
    now = [1000.0]
    tries = []

    def gone(args):
        tries.append(now[0])
        raise RuntimeError("장치 없음")

    recovery, seen = _recovery(session, make=gone, clock=lambda: now[0])
    assert recovery.step("source_lost") == "waiting" and recovery.stalled
    now[0] += 1.0
    assert recovery.step("source_lost") == "waiting" and len(tries) == 1  # not before RETRY_EVERY_S
    now[0] += service.RETRY_EVERY_S
    assert recovery.step("source_lost") == "waiting" and len(tries) == 2
    now[0] += service.RECOVER_LIMIT_S
    assert recovery.step("source_lost") == "give_up"
    assert [e["type"] for e in seen] == ["stalled"]
    report = session.stop("source_lost", "confirmed", "source_lost")
    assert report["cause"] == "source_lost" and report["error"] is None  # saved as far as it got, a known ending


def test_silence_counts_as_stalled_for_the_microphone_only(tmp_path):
    session = RecordingSession(Device(), tmp_path / "recordings")
    session.start()
    assert _wait(lambda: session.writer.total_samples > 0)
    session._last_pcm_at = time.monotonic() - service.STALL_SECONDS - 1  # as if nothing arrived for a while
    session._accepting = False  # and nothing arrives now
    mic, _ = _recovery(session, mode="mic")
    pc_sound, _ = _recovery(session, mode="loopback")
    assert mic.reason() == "no_data"
    assert pc_sound.reason() is None  # PC sound is silent by design while nothing plays
    session._accepting = True
    session.stop()


def test_engine_run_recovers_and_saves_one_recording(tmp_path, monkeypatch):
    """The whole engine loop: the first device dies after 0.4 s, the second is opened, the user stops."""
    made = []

    def make(args):
        made.append(1)
        return Device(interrupt_after_seconds=0.4) if len(made) == 1 else Device()

    monkeypatch.setattr(service, "_make_source", make)
    monkeypatch.setattr(service, "RETRY_EVERY_S", 0.1)
    seen, emit = _events()
    args = service.parse_args(["--out", str(tmp_path / "recordings"), "--duration", "1.6", "--no-finalize"])
    assert service.record(args, emit) == 0
    kinds = [e["type"] for e in seen]
    assert "stalled" in kinds and "recovered" in kinds and kinds.index("stalled") < kinds.index("recovered")
    stopped = next(e for e in seen if e["type"] == "stopped")
    assert stopped["report"]["cause"] == "scheduled_stop" and len(stopped["report"]["gaps"]) == 1
    assert stopped["report"]["total_ms"] > 600 and len(made) == 2
    last = [e for e in seen if e["type"] == "status"][-1]
    assert last["stalled"] is False and last["recoveries"] == 1


def test_a_synthetic_source_that_ends_still_just_ends(tmp_path, monkeypatch):
    monkeypatch.setattr(service, "_make_source", lambda args: FakeSource(sample_rate=16000, duration_seconds=0.3))
    seen, emit = _events()
    args = service.parse_args(["--out", str(tmp_path / "recordings"), "--no-finalize"])
    assert service.record(args, emit) == 0
    assert "stalled" not in [e["type"] for e in seen]


# ---------- Windows microphone privacy
def _registry(values):
    return lambda hive, key: values.get((hive, key.rsplit("\\", 1)[-1] if key.endswith("NonPackaged") else "microphone"))


def test_microphone_access_reads_the_three_switches():
    allow = {("HKLM", "microphone"): "Allow", ("HKCU", "microphone"): "Allow", ("HKCU", "NonPackaged"): "Allow"}
    assert preflight.microphone_access(_registry(allow)) == {"allowed": True, "blocked_by": None}
    for blocked, key in (("device", ("HKLM", "microphone")), ("user", ("HKCU", "microphone")),
                         ("desktop_apps", ("HKCU", "NonPackaged"))):
        assert preflight.microphone_access(_registry({**allow, key: "Deny"})) == {"allowed": False, "blocked_by": blocked}
        assert "Windows" in preflight.BLOCKED_TEXT[blocked] or "PC" in preflight.BLOCKED_TEXT[blocked]
    assert preflight.microphone_access(_registry({})) == {"allowed": None, "blocked_by": None}  # cannot tell: say nothing


def test_sound_check_names_the_privacy_switch_instead_of_calling_silence_normal(tmp_path, monkeypatch):
    from lecturehub.ui.backend import Backend

    fake = SimpleNamespace(_state={"probe": {}}, _lock=__import__("threading").RLock(), _probe_mode="mic", fake_engine=False)
    fake._mic_blocked = lambda: Backend._mic_blocked(fake)
    monkeypatch.setattr(preflight, "microphone_access", lambda read=None: {"allowed": False, "blocked_by": "desktop_apps"})
    Backend._on_probe(fake, {"type": "probe_done", "verdict": "silent", "peak": -90.0})
    assert "데스크톱 앱" in fake._state["probe"]["mic_blocked"]
    monkeypatch.setattr(preflight, "microphone_access", lambda read=None: {"allowed": True, "blocked_by": None})
    Backend._on_probe(fake, {"type": "probe_done", "verdict": "silent", "peak": -90.0})
    assert fake._state["probe"]["mic_blocked"] is None  # a quiet room is still just a quiet room
    Backend._on_probe(fake, {"type": "probe_done", "verdict": "ok", "peak": -30.0})
    assert fake._state["probe"]["mic_blocked"] is None


# ---------- disk space
def test_disk_space_warns_before_the_start_only_when_little_is_left(tmp_path):
    def usage(free):
        return lambda path: SimpleNamespace(free=free)

    plenty = preflight.disk_space(tmp_path / "없는 폴더" / "recordings", usage(200 * 2**30))
    assert plenty["low"] is False and plenty["hours"] > 500
    assert preflight.disk_warning(tmp_path, usage(200 * 2**30)) is None
    text = preflight.disk_warning(tmp_path, usage(int(0.5 * 2**30)))
    assert "0.5 GB" in text and "시간" in text

    def broken(path):
        raise OSError("드라이브 없음")

    assert preflight.disk_space(tmp_path, broken) == {"free_bytes": None, "hours": None, "low": False}
    assert preflight.disk_warning(tmp_path, broken) is None  # a drive that cannot be asked never blocks or nags


def test_status_says_when_the_disk_runs_low_while_recording(tmp_path, monkeypatch):
    monkeypatch.setattr(preflight, "disk_space", lambda folder: {"free_bytes": 100 * 2**20, "hours": 0.3, "low": True})
    state = service._disk_state(tmp_path)
    assert state["disk_low"] is True and 15 <= state["disk_minutes"] <= 20
    monkeypatch.setattr(preflight, "disk_space", lambda folder: {"free_bytes": None, "hours": None, "low": False})
    assert service._disk_state(tmp_path) == {}
