"""그스룸 예약(P-019): 규칙·상태·기록 파일, Claude CLI 결과 해석, 공강 추천, 작업·자동반납, Api 연결.

실제 Claude·Chrome·예약 사이트는 부르지 않는다(runner를 가짜로 바꾼다).
"""
import json
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from lecturehub.booking import claude_cli, service, slots, store
from lecturehub.booking.service import RoomService
from lecturehub.ui.app import Api
from lecturehub.ui.backend import Course


@pytest.fixture
def root(tmp_path):
    path = tmp_path / "대학" / "26-2 (합성)"
    path.mkdir(parents=True)
    return path


def at(hour, minute=0, day=29):
    return datetime(2026, 9, day, hour, minute).astimezone()


def booking(bid, start, end, status=2, returnable=False, seat="G415"):
    return {"id": bid, "seat": seat, "start": start, "end": end, "status": status,
            "statusName": {2: "예약완료", 3: "사용중", 4: "좌석미반납", 5: "본인반납"}[status], "returnable": returnable}


class Runner:
    """claude_cli.run 대신: 받은 작업을 기록하고 정해 둔 결과를 돌려준다."""

    def __init__(self, result):
        self.result, self.calls = result, []

    def __call__(self, action):
        self.calls.append(action)
        return dict(self.result)


def make(root, result=None, now=None, courses=()):
    now = now or at(17, 50)
    runner = Runner(result or {"ok": True, "bookings": []})
    svc = RoomService(root, lambda: list(courses), lambda: now, runner, start_thread=lambda fn: fn())
    return svc, runner


# ---------------------------------------------------------------- files (AGENTS rule 1)
def test_GSR_001_rules_are_validated_and_saved_under_lecturehub(root):
    saved = store.save_settings(root, [{"weekday": "화", "start": "15:00", "use": "과제"}], auto_return=False)
    assert saved["rules"][0] == {"weekday": "화", "start": "15:00", "use": "과제", "hours": 3, "enabled": True, "memo": ""}
    assert (root / "_lecturehub" / "gsr" / "rules.json").is_file()
    assert store.load_settings(root) == {"rules": saved["rules"], "auto_return": False}
    assert sorted(p.name for p in root.iterdir()) == ["_lecturehub"]  # nothing outside _lecturehub
    for bad in ({"weekday": "화요일", "start": "15:00"}, {"weekday": "화", "start": "20:30"},
                {"weekday": "화", "start": "15:10"}, {"weekday": "화", "start": "08:30"},
                {"weekday": "화", "start": "15:00", "use": "놀기"}):
        with pytest.raises(ValueError):
            store.clean_rule(bad)
    with pytest.raises(ValueError):
        store.save_settings(root, [{"weekday": "화", "start": "15:00"}] * 2, True)


def test_GSR_001_missing_or_broken_files_read_as_empty(root):
    assert store.load_settings(root) == {"rules": [], "auto_return": True}
    assert store.load_status(root)["bookings"] == []
    (root / "_lecturehub" / "gsr").mkdir(parents=True)
    (root / "_lecturehub" / "gsr" / "log.jsonl").write_text('{"kind":"list","ok":true}\n깨진 줄\n', encoding="utf-8")
    assert store.read_log(root) == [{"kind": "list", "ok": True}]


def test_GSR_002_return_attempt_is_shared_through_the_log(root):
    store.append_log(root, {"kind": "return", "id": "5", "ok": False, "detail": "네트워크"})
    assert not store.return_attempted(root, "5")  # a failure does not block a retry by the other side
    store.append_log(root, {"kind": "return", "id": "5", "ok": False, "skipped": True, "by": "task"})
    assert store.return_attempted(root, "5")


# ---------------------------------------------------------------- Claude CLI adapter
def cli_json(result_text, **extra):
    return json.dumps({"type": "result", "is_error": False, "result": result_text, "total_cost_usd": 0.3, **extra})


def test_GSR_003_result_line_is_parsed_even_with_trailing_text():
    out = cli_json('작업 끝.\nRESULT: {"ok":true,"action":"list","bookings":[]}\n```')
    assert claude_cli.parse_output("로그 줄\n" + out) == {"ok": True, "action": "list", "bookings": [], "cost_usd": 0.3}


def test_GSR_003_compact_booking_rows_are_expanded():
    out = cli_json('RESULT: {"ok":true,"bookings":[["5389811","G415","2026-09-30 15:00","2026-09-30 18:00",2,0,"예약완료"]]}')
    assert claude_cli.parse_output(out)["bookings"] == [
        {"id": "5389811", "seat": "G415", "start": "2026-09-30 15:00:00", "end": "2026-09-30 18:00:00",
         "status": 2, "returnable": False, "statusName": "예약완료"}]


def test_GSR_003_missing_or_broken_result_is_an_error():
    assert "결과를 돌려주지" in claude_cli.parse_output(cli_json("탭을 열지 못했습니다"))["error"]
    assert "깨졌" in claude_cli.parse_output(cli_json('RESULT: {"ok": tru'))["error"]
    assert "실행 오류" in claude_cli.parse_output(cli_json("rate limit", is_error=True))["error"]
    assert not claude_cli.parse_output("")["ok"]


def test_GSR_004_prompt_keeps_the_safety_rules():
    prompt = claude_cli.build_prompt({"action": "return", "id": "5389811"})
    assert str(claude_cli.CORE_JS) in prompt and 'GSR.act({"action": "return", "id": "5389811"})' in prompt
    assert "LibLogin2.jsp" in prompt and "SSOService.do?pname=spLogin 주소는 쓰지 않는다" in prompt
    assert "setCancelBooking 직접 호출 금지" in prompt and "비밀번호를 입력하지 않는다" in prompt
    assert "RESULT: " in prompt


def test_GSR_004_core_script_exists_and_only_returns_in_use_bookings():
    core = claude_cli.CORE_JS.read_text(encoding="utf-8")
    assert "window.GSR" in core and "async function act" in core
    begin = core.index("async function returnBooking")
    guard = core[begin:core.index("setCancelBooking", begin)]
    assert "b.status !== 3 || !b.returnable" in guard  # the cancel API is never sent for a future booking
    if shutil.which("node"):
        assert subprocess.run(["node", "--check", str(claude_cli.CORE_JS)], capture_output=True, check=False).returncode == 0


def test_GSR_004_run_reports_missing_claude(monkeypatch):
    monkeypatch.setattr(claude_cli, "find_claude", lambda: None)
    assert "claude.exe" in claude_cli.run({"action": "list"})["error"]


def test_GSR_004_real_claude_is_never_found_under_pytest(monkeypatch):
    monkeypatch.delenv("LECTUREHUB_CLAUDE_EXE", raising=False)
    assert claude_cli.find_claude() is None  # a forgotten fake can never book or return for real


def test_GSR_004_run_passes_chrome_flags(monkeypatch):
    seen = {}

    def fake_run(args, **kwargs):
        seen["args"], seen["kwargs"] = args, kwargs
        return subprocess.CompletedProcess(args, 0, cli_json('RESULT: {"ok":true,"bookings":[]}'), "")

    monkeypatch.setattr(claude_cli, "find_claude", lambda: "claude.exe")
    monkeypatch.setattr(claude_cli.subprocess, "run", fake_run)
    assert claude_cli.run({"action": "list"})["ok"]
    args = seen["args"]
    assert args[:2] == ["claude.exe", "-p"] and "--chrome" in args and "mcp__claude-in-chrome" in args
    assert seen["kwargs"]["timeout"] == claude_cli.TIMEOUT_S


# ---------------------------------------------------------------- free-slot suggestions
def test_GSR_005_free_windows_avoid_classes_with_a_buffer():
    busy = [(slots.to_min("10:00"), slots.to_min("11:50")), (slots.to_min("14:00"), slots.to_min("17:50"))]
    assert slots.free_starts(busy) == [{"start": "18:00", "end": "21:00", "gap": "18:00~23:00"}]
    assert slots.free_starts([]) == [{"start": "09:00", "end": "12:00", "gap": "09:00~23:00"}]


def test_GSR_005_suggestions_skip_past_times_and_booked_days():
    days = [date(2026, 9, 29) + timedelta(days=i) for i in range(4)]
    tue_classes = {1: [("10:00", "11:50"), ("14:00", "17:50")]}
    out = slots.suggestions(days, tue_classes, at(20, 10), booked_days={date(2026, 9, 30)})
    assert [s["date"] for s in out] == ["2026-10-01", "2026-10-02"]  # today 20:30+3h > 23:00, 9/30 booked
    out = slots.suggestions(days[:1], tue_classes, at(16, 0), set())
    assert out == [{"date": "2026-09-29", "start": "18:00", "end": "21:00", "gap": "18:00~23:00"}]


# ---------------------------------------------------------------- service
def test_GSR_006_book_runs_claude_and_records_status_and_log(root):
    result = {"ok": True, "action": "book", "room": "G415", "date": "20260930", "start": "1500", "end": "1800",
              "id": "5389811", "cost_usd": 0.4, "bookings": [booking("5389811", "2026-09-30 15:00:00", "2026-09-30 18:00:00")]}
    svc, runner = make(root, result)
    assert svc.book("2026-09-30", "15:00", "과제") == {"ok": True}
    assert runner.calls == [{"action": "book", "date": "20260930", "start": "1500", "useDesc": "과제"}]
    assert store.load_status(root)["bookings"][0]["id"] == "5389811"
    entry = store.read_log(root)[-1]
    assert entry["kind"] == "book" and entry["ok"] and entry["room"] == "G415" and entry["by"] == "app"
    state = svc.state()
    assert state["job"]["state"] == "done" and state["active"][0]["when"] == "9/30(수) 15:00~18:00"
    assert state["active"][0]["auto_at"] == "17:53 자동반납"


def test_GSR_006_book_input_is_checked_before_claude_runs(root):
    svc, runner = make(root)
    assert "3일 뒤" in svc.book("2026-10-03", "15:00")["error"]
    assert "30분 단위" in svc.book("2026-09-30", "20:30")["error"]
    assert "지난 시각" in svc.book("2026-09-29", "15:00")["error"]
    assert "용도" in svc.book("2026-09-30", "15:00", "놀기")["error"]
    assert runner.calls == []


def test_GSR_011_long_booking_is_sent_as_chained_three_hour_blocks(root):
    result = {"ok": True, "action": "book", "room": "G416", "date": "20260930", "start": "0900", "end": "1500",
              "hours": 6, "blocks": [["G416", "0900", "1200", "1"], ["G416", "1200", "1500", "2"]], "bookings": []}
    svc, runner = make(root, result)
    assert svc.book("2026-09-30", "09:00", "과제", hours=6) == {"ok": True}
    assert runner.calls == [{"action": "book", "date": "20260930", "start": "0900", "useDesc": "과제", "hours": 6}]
    assert store.read_log(root)[-1]["hours"] == 6 and svc.state()["hours"] == [3, 6, 9, 12]
    assert "23:00" in svc.book("2026-09-30", "18:00", hours=6)["error"]
    assert "시간 중 하나" in svc.book("2026-09-30", "09:00", hours=5)["error"]
    assert len(runner.calls) == 1
    saved = store.save_settings(root, [{"weekday": "수", "start": "09:00", "hours": 12}, {"weekday": "목", "start": "13:00"}], True)
    assert [r["hours"] for r in saved["rules"]] == [12, 3]
    with pytest.raises(ValueError, match="23:00"):
        store.clean_rule({"weekday": "수", "start": "15:00", "hours": 9})
    core = claude_cli.CORE_JS.read_text(encoding="utf-8")
    assert "runChain" in core and "예약하지 않음" in core  # 모든 블록에 빈 방이 있을 때만 시작한다


def test_GSR_006_one_claude_job_at_a_time(root):
    pending = []
    svc = RoomService(root, list, lambda: at(12), Runner({"ok": True}), start_thread=pending.append)
    assert svc.refresh() == {"ok": True}
    assert "다른 그스룸 작업" in svc.book("2026-09-30", "15:00")["error"]
    pending[0]()
    assert svc.state()["job"]["state"] == "done"


def test_GSR_006_failed_booking_keeps_alternatives_for_the_screen(root):
    alts = [{"room": "G412", "start": "1530", "end": "1830"}]
    svc, _ = make(root, {"ok": False, "why": "그 시각에 3시간 빈 방이 없습니다", "alternatives": alts, "bookings": []})
    svc.book("2026-09-30", "15:00")
    job = svc.state()["job"]
    assert job["state"] == "failed" and job["result"]["alternatives"] == alts
    assert store.read_log(root)[-1]["detail"] == "그 시각에 3시간 빈 방이 없습니다"


def test_GSR_007_auto_return_fires_once_inside_the_window(root):
    store.save_status(root, [booking("1", "2026-09-29 15:00:00", "2026-09-29 18:00:00", status=3, returnable=True),
                             booking("2", "2026-09-29 15:00:00", "2026-09-29 18:00:00", status=5)], "app", at(15))
    now = {"t": at(17, 50)}
    runner = Runner({"ok": True, "id": "1", "room": "G415", "bookings": []})
    svc = RoomService(root, list, lambda: now["t"], runner, start_thread=lambda fn: fn())
    assert svc.tick() is None  # 17:50 < 18:00 - 7 min
    now["t"] = at(17, 53)
    assert svc.tick() == {"ok": True}
    assert runner.calls == [{"action": "return", "id": "1"}]
    assert store.read_log(root)[-1]["by"] == "app-auto"
    assert svc.tick() is None and len(runner.calls) == 1  # not twice


def test_GSR_007_auto_return_skips_when_off_or_already_done_elsewhere(root):
    store.save_status(root, [booking("1", "2026-09-29 15:00:00", "2026-09-29 18:00:00", status=3, returnable=True)],
                      "task", at(15))
    svc, runner = make(root, now=at(17, 55))
    store.save_settings(root, [], auto_return=False)
    assert svc.tick() is None
    store.save_settings(root, [], auto_return=True)
    store.append_log(root, {"kind": "return", "id": "1", "ok": True, "by": "task"})
    assert svc.tick() is None and runner.calls == []


def test_GSR_008_state_lists_days_starts_and_suggestions(root):
    courses = [Course("수리학", "수리학", [("화", "10:00", "11:50")])]
    svc, _ = make(root, now=at(8, 0), courses=courses)
    state = svc.state()
    assert [d["label"] for d in state["days"]] == ["9/29(화)", "9/30(수)", "10/1(목)", "10/2(금)"]
    assert state["starts"][0] == "09:00" and state["starts"][-1] == "20:00"
    assert state["suggest"][0] == {"date": "2026-09-29", "start": "12:00", "end": "15:00", "gap": "12:00~23:00"}


# ---------------------------------------------------------------- CLI for Claude desktop tasks
def test_GSR_010_due_and_rules_for_read_the_shared_files(root):
    store.save_status(root, [booking("1", "2026-09-29 18:00:00", "2026-09-29 19:30:00", status=3, returnable=True),
                             booking("2", "2026-09-30 15:00:00", "2026-09-30 18:00:00"),
                             booking("3", "2026-09-29 11:00:00", "2026-09-29 14:00:00", status=4)], "app", at(12))
    store.append_log(root, {"kind": "return", "id": "2", "ok": True})
    svc, _ = make(root, now=at(19, 10))
    assert svc.due_returns() == [{"id": "1", "seat": "G415", "start": "2026-09-29 18:00:00",
                                  "end": "2026-09-29 19:30:00", "return_at": at(19, 25).isoformat(timespec="seconds")}]
    assert make(root, now=at(19, 25))[0].due_returns() == []  # too late to schedule
    store.save_settings(root, [{"weekday": "수", "start": "15:00"}, {"weekday": "수", "start": "19:00", "enabled": False},
                               {"weekday": "목", "start": "13:00"}], True)
    plan = svc.rules_for(date(2026, 9, 30))
    assert [r["start"] for r in plan["rules"]] == ["15:00"] and [b["id"] for b in plan["existing"]] == ["2"]


def test_GSR_010_return_skips_claude_when_already_attempted(root):
    store.append_log(root, {"kind": "return", "id": "7", "ok": True, "by": "app-auto"})
    svc, runner = make(root)
    assert svc.return_now("7", "task", skip_if_done=True)["skipped"] and runner.calls == []


def test_GSR_010_cli_run_prints_one_json_line(root, monkeypatch):
    from typer.testing import CliRunner

    from lecturehub.cli import _register_all, app

    tomorrow = (datetime.now().astimezone() + timedelta(days=1)).date()  # the CLI uses the real clock: a fixed date expires
    monkeypatch.setattr(claude_cli, "run", lambda action: {"ok": True, "action": action["action"],
                                                           "bookings": [booking("9", f"{tomorrow} 09:00:00", f"{tomorrow} 12:00:00")]})
    _register_all()
    result = CliRunner().invoke(app, ["gsr", "run", "list", "--root", str(root), "--by", "task"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.output.strip().splitlines()[-1]) == {"ok": True, "action": "list"}  # no cost: fake
    assert store.load_status(root)["by"] == "task" and store.read_log(root)[-1]["by"] == "task"
    result = CliRunner().invoke(app, ["gsr", "due", "--root", str(root)])
    assert json.loads(result.output)[0]["id"] == "9"


# ---------------------------------------------------------------- Api
def test_GSR_009_api_delegates_and_survives_without_the_service(root):
    class FakeBackend:
        recording = False

    svc, runner = make(root)
    api = Api(FakeBackend(), room=svc)
    assert api.room()["ok"] and api.room_refresh() == {"ok": True} and runner.calls == [{"action": "list"}]
    assert api.room_rules([{"weekday": "금", "start": "13:00", "use": "과제"}], False)["ok"]
    assert store.load_settings(root)["auto_return"] is False
    assert "3일 뒤" in api.room_book("2026-12-01", "15:00")["error"]
    bare = Api(FakeBackend())
    assert not bare.room()["ok"] and not bare.room_book("2026-09-30", "15:00")["ok"]


def test_GSR_009_service_module_has_no_ui_dependency():
    source = Path(service.__file__).read_text(encoding="utf-8")
    assert "lecturehub.ui" not in source and "webview" not in source
