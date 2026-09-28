"""Desktop app backend: timetable, engine link, re-attach, consent gate (no webview needed)."""
import codecs
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

from lecturehub.ui import backend as backend_module
from lecturehub.ui.backend import Backend, find_running_session, load_courses, today_slots

TIMETABLE = "폴더,과목,요일,시작,종료\r\n수리학,수리학 및 실험,화,10:00,11:50\r\n저수지,지역수자원시스템설계,화,14:00,17:50\r\n" \
            "독일어,초급독일어 1,월,14:00,15:15\r\n"


@pytest.fixture
def semester(tmp_path, monkeypatch):
    root = tmp_path / "대학" / "26-2 (합성)"
    (root / "녹음본" / "수리학").mkdir(parents=True)
    for name in ("26.9.1 수리학.m4a", "26.9.8 수리학.m4a", "메모.txt"):
        (root / "녹음본" / "수리학" / name).write_bytes(b"x")
    (root / "시간표.csv").write_bytes(codecs.BOM_UTF8 + TIMETABLE.encode("utf-8"))
    config = tmp_path / "recorder.toml"
    config.write_text("\n".join([
        "[recorder]", f"out_dir = '{root / '_lecturehub' / 'recordings'}'", 'device_name = "Fake"',
        f"timetable = '{root / '시간표.csv'}'"]), encoding="utf-8")
    monkeypatch.setenv("LECTUREHUB_RECORDER_CONFIG", str(config))
    return root


def tuesday():
    return datetime(2026, 9, 29, 10, 5).astimezone()


def wait_phase(app, *phases, timeout=30):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        state = app.state()
        if state["phase"] in phases:
            return state
        time.sleep(0.05)
    raise TimeoutError(f"{phases}: {app.state()}")


def test_courses_and_today_from_timetable(semester):
    courses = load_courses(semester / "시간표.csv", semester)
    assert [c.folder for c in courses] == ["수리학", "저수지", "독일어"]
    assert courses[0].recordings == 2 and courses[1].recordings == 0  # counts audio only, reads only
    assert [s["folder"] for s in today_slots(courses, tuesday())] == ["수리학", "저수지"]
    info = Backend(clock=tuesday, fake_engine=True).init_info()
    assert info["course"] == "수리학" and info["date"] == "9/29(화)"
    assert info["devices"]["mic"][0]["name"].startswith("FakeSource")


def test_record_bookmark_stop_summary(semester):
    app = Backend(clock=tuesday, fake_engine=True)
    assert app.start("수리학")["ok"]
    assert not app.start("수리학")["ok"]  # one recording at a time
    wait_phase(app, "recording")
    time.sleep(0.6)
    assert app.bookmark()["ok"]
    time.sleep(0.6)
    assert app.recording and app.stop()["ok"]
    state = wait_phase(app, "done", timeout=60)
    summary = state["summary"]
    assert summary["cause"] == "user_stop" and summary["dropped_samples"] == 0 and summary["bookmarks"] == 1
    assert Path(summary["master"]).exists() and len(state["bookmarks"]) == 1
    assert Path(summary["session_dir"]).parent == semester / "_lecturehub" / "recordings"


def test_reopened_app_reattaches_and_stops(semester):
    out = semester / "_lecturehub" / "recordings"
    engine = subprocess.Popen([sys.executable, "-m", "lecturehub.recorder.service", "--fake", "--course", "수리학",
                               "--out", str(out)], stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    try:
        end = time.monotonic() + 20
        while not find_running_session(out) and time.monotonic() < end:
            time.sleep(0.1)
        app = Backend(clock=tuesday, fake_engine=True)  # a new app instance
        state = app.state()
        assert state["attached"] and state["phase"] == "recording" and state["status"]["course"] == "수리학"
        end = time.monotonic() + 20  # live.json is refreshed once a second; slow under a busy test run
        while (app.state()["status"] or {}).get("elapsed_ms", 0) <= 0 and time.monotonic() < end:
            time.sleep(0.1)
        assert app.state()["status"]["elapsed_ms"] > 0
        assert app.stop()["ok"]
        state = wait_phase(app, "done", timeout=60)
        assert engine.wait(30) == 0
        stop = json.loads((Path(state["summary"]["session_dir"]) / "stop.json").read_text(encoding="utf-8"))
        assert stop["trigger"] == "app_stop_file"
    finally:
        if engine.poll() is None:
            engine.kill()


def test_CONSENT_001_transcription_needs_consent_before_any_upload(semester, monkeypatch):
    """CONSENT-001 (app path): declining uploads nothing and records no consent."""
    spawned = []
    monkeypatch.setattr(backend_module, "spawn", lambda args, **kw: spawned.append(args) or subprocess.Popen(
        [sys.executable, "-c", "pass"]))
    app = Backend(clock=tuesday, fake_engine=True)
    master = semester / "_lecturehub" / "recordings" / "s" / "master.m4a"
    master.parent.mkdir(parents=True)
    master.write_bytes(b"x")
    app._state.update(phase="done", summary={"master": str(master)}, status={"course": "수리학"})
    check = app.transcription_check()
    assert check["needs_consent"] and "Google" in check["notice"]
    assert not app.transcription_start(consent=False)["ok"] and spawned == []
    assert not (semester / "_lecturehub" / "consent.json").exists()
    assert app.transcription_start(consent=True)["ok"]
    assert spawned and spawned[0][2:5] == ["lecturehub", "transcribe", "run"] and "--course" in spawned[0]
    consent = json.loads((semester / "_lecturehub" / "consent.json").read_text(encoding="utf-8"))
    assert consent["gemini_transcribe"]["수리학"]["granted_by"] == "user_app_dialog"
    assert not app.transcription_check()["needs_consent"]


def test_open_folder_only_inside_lecturehub(semester):
    app = Backend(clock=tuesday, fake_engine=True)
    assert app.open_folder(str(semester / "녹음본"))["ok"] is False


def test_closing_the_window_while_recording_asks_first():
    from lecturehub.ui.app import Api

    class FakeBackend:
        recording = True

    class FakeWindow:
        def __init__(self, answer):
            self.answer, self.asked = answer, []

        def create_confirmation_dialog(self, title, message):
            self.asked.append(message)
            return self.answer

    api = Api(FakeBackend())
    api._main = FakeWindow(False)
    assert api._on_main_closing() is False and "녹음은 계속" in api._main.asked[0]
    api._main = FakeWindow(True)
    assert api._on_main_closing() is True
    FakeBackend.recording = False
    api._main = FakeWindow(False)
    assert api._on_main_closing() is True and api._main.asked == []


def test_blank_course_transcription_asks_each_time_and_passes_consent_once(semester, monkeypatch):
    spawned = []
    monkeypatch.setattr(backend_module, "spawn", lambda args, **kw: spawned.append(args) or subprocess.Popen(
        [sys.executable, "-c", "pass"]))
    app = Backend(clock=tuesday, fake_engine=True)
    master = semester / "_lecturehub" / "recordings" / "s" / "master.m4a"
    master.parent.mkdir(parents=True)
    master.write_bytes(b"x")
    app._state.update(phase="done", summary={"master": str(master)}, status={"course": ""})
    assert app.transcription_check()["needs_consent"] and app.transcription_check()["once_only"]
    assert app.transcription_start(consent=True)["ok"]
    assert "--consent-once" in spawned[0]
    assert not (semester / "_lecturehub" / "consent.json").exists()
    assert app.transcription_check()["needs_consent"]  # still asked next time
