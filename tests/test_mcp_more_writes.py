"""D-083 (MCP-MORE): more things an AI app can operate — the timetable, schedule changes, reminder settings and a
request to read a lecture's class notices again. Each is a D-080 kind (asked first unless automatic), behind the
write switch, the course gate, the caps, the change log and undo. Synthetic semester only (test_mcp_access); the
native dialog is replaced in-process (conftest / test_mcp_approve.answer), never shown.
"""
from __future__ import annotations

import json
from contextlib import closing

import pytest
from test_mcp_access import ALLOWED, HIDDEN, build_library
from test_mcp_approve import answer
from test_mcp_write import call, rows

from lecturehub.core import db, settings, timetable
from lecturehub.mcp import access, approve, changes, more_writes, writes

TABLE = ("폴더,과목,요일,시작,종료\n"
         f"{ALLOWED},{ALLOWED},월,09:00,10:15\n"
         f"{ALLOWED},{ALLOWED},수,09:00,10:15\n"
         f"{HIDDEN},{HIDDEN},화,13:00,14:15\n")
NEW = "합성과목 다"


@pytest.fixture
def library(tmp_path, monkeypatch):
    root = tmp_path / "학기 (합성) 26-2"
    build_library(root)
    (root / "시간표.csv").write_text(TABLE, encoding="utf-8-sig")
    monkeypatch.setenv("LECTUREHUB_ROOT", str(root))
    monkeypatch.setenv("LECTUREHUB_EDITION", "full")
    settings.set_ai_link(True)
    settings.set_ai_link_write(True)
    return root


def table(root) -> dict:
    return {c["folder"]: [f"{s['day']} {s['start']}~{s['end']}" for s in c["slots"]] for c in timetable.read(root)}


def schedule(root, course_id: str) -> list:
    return rows(root, "SELECT weekday, start, end FROM Schedule WHERE course_id = ? ORDER BY weekday, start", (course_id,))


MERGE = {"mode": "merge", "classes": [{"course": ALLOWED, "days": ["월"], "start": "10:00", "end": "11:15"},
                                      {"course": NEW, "days": ["금"], "start": "10:00", "end": "11:15", "room": "합성관 101"}]}


# ------------------------------------------------------------------ set_timetable
def test_MCP_MORE_001_set_timetable_merge_asks_shows_the_diff_and_writes_through_core_timetable(library, monkeypatch):
    fake = answer(monkeypatch, approve.ONCE)
    before = (library / "시간표.csv").read_bytes()
    payload, is_error, _ = call("set_timetable", MERGE)
    assert not is_error, payload
    body = fake.shown[0]["body"]
    assert fake.shown[0]["instruction"] == "시간표 바꾸기 — 허용할까요?"
    assert f"시간 바꿈: {ALLOWED}: 월 09:00~10:15, 수 09:00~10:15 → 월 10:00~11:15" in body.splitlines()
    assert f"넣음: {NEW}: 금 10:00~11:15 — 새 과목(폴더를 새로 만듦)" in body.splitlines()
    assert "강의실: 시간표 파일에 칸이 없어 저장하지 않음" in body and HIDDEN not in body
    assert table(library) == {ALLOWED: ["월 10:00~11:15"], HIDDEN: ["화 13:00~14:15"], NEW: ["금 10:00~11:15"]}
    assert (library / NEW).is_dir()  # timetable.write adds the folder; nothing is renamed or removed
    backups = list((library / "_lecturehub" / "backups").glob("시간표_*.csv"))
    assert backups and backups[0].read_bytes() == before
    assert schedule(library, "ca") == [(0, 36_000_000, 40_500_000)]  # the library's weekly slots follow (sync_schedule)
    assert payload["new_courses"] == [NEW] and "보여 줄 과목" in payload["message"]
    assert more_writes.ROOM_NOTE in payload["message"]
    # a brand-new course is NOT allowed for the AI app: consent stays the user's
    assert not access.course_allowed(library, NEW)
    assert call("list_courses")[0]["count"] == 1
    assert changes.recent(library)[0]["tool"] == "set_timetable" and changes.recent(library)[0]["undoable"]
    assert changes.signature(library) is not None  # the running app is told (marker)


def test_MCP_MORE_002_replace_keeps_courses_the_ai_app_cannot_see_and_a_new_course_stays_out_of_reach(library, monkeypatch):
    settings.set_ai_link_auto("set_timetable", True)
    monkeypatch.setattr(approve, "dialog", lambda *a: pytest.fail("an automatic kind was asked about"))
    payload, is_error, _ = call("set_timetable", {"mode": "replace", "classes": [
        {"course": ALLOWED, "days": ["화", "목"], "start": "15:30", "end": "16:45"},
        {"course": NEW, "days": ["금"], "start": "09:00", "end": "10:15"}]})
    assert not is_error, payload
    assert table(library) == {ALLOWED: ["화 15:30~16:45", "목 15:30~16:45"], HIDDEN: ["화 13:00~14:15"],
                              NEW: ["금 09:00~10:15"]}
    # the new course is not allowed: a later replace leaves it alone, naming it answers like a hidden course
    payload, is_error, _ = call("set_timetable", {"mode": "replace", "classes": [
        {"course": ALLOWED, "days": ["월"], "start": "09:00", "end": "10:15"}]})
    assert not is_error and NEW in table(library)
    for name in (NEW, HIDDEN, "미분류"):
        refused, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [
            {"course": name, "days": ["토"], "start": "09:00", "end": "10:00"}]})
        assert is_error and refused == {"error": more_writes.NOT_FOR_AI.format(name=name)}
    gone, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [], "remove_courses": [HIDDEN]})
    assert is_error and gone == {"error": access.NOT_FOUND}
    missing, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [], "remove_courses": ["없는 과목"]})
    assert is_error and missing == gone  # not allowed answers exactly like not there


def test_MCP_MORE_003_overlap_with_a_hidden_course_does_not_name_it(library, monkeypatch):
    settings.set_ai_link_auto("set_timetable", True)
    refused, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [
        {"course": ALLOWED, "days": ["화"], "start": "13:30", "end": "14:00"}]})
    assert is_error and refused == {"error": more_writes.OVERLAP_HIDDEN} and HIDDEN not in json.dumps(refused, ensure_ascii=False)
    bad, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [
        {"course": ALLOWED, "days": ["월"], "start": "11:00", "end": "10:00"}]})
    assert is_error and "start가 end보다 앞" in bad["error"]
    bad, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [{"course": ALLOWED, "days": ["X"],
                                                                             "start": "09:00", "end": "10:00"}]})
    assert is_error and "월·화" in bad["error"]
    assert table(library)[ALLOWED] == ["월 09:00~10:15", "수 09:00~10:15"]


@pytest.mark.parametrize("given,message", [(approve.REJECT, approve.REJECTED), (approve.TIMEOUT, approve.NO_ANSWER),
                                           (approve.FAILED, approve.NO_DIALOG)], ids=["reject", "timeout", "failed"])
def test_MCP_MORE_004_reject_or_timeout_changes_nothing(library, monkeypatch, given, message):
    answer(monkeypatch, given)
    before = (library / "시간표.csv").read_bytes()
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": message}
    assert (library / "시간표.csv").read_bytes() == before and not (library / NEW).exists()
    assert not (library / "_lecturehub" / "backups").exists() and changes.recent(library) == []
    assert schedule(library, "ca") == []


def test_MCP_MORE_005_the_timetable_changed_while_the_dialog_was_open(library, monkeypatch):
    def user_edits():
        (library / "시간표.csv").write_text(TABLE + f"{ALLOWED},{ALLOWED},금,15:00,16:00\n", encoding="utf-8-sig")

    answer(monkeypatch, approve.ONCE, during=user_edits)
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": approve.CHANGED}
    assert "금 15:00~16:00" in table(library)[ALLOWED] and not (library / NEW).exists()


def test_MCP_MORE_006_nothing_to_change_needs_no_dialog(library, monkeypatch):
    monkeypatch.setattr(approve, "dialog", lambda *a: pytest.fail("asked about a change that changes nothing"))
    same, is_error, _ = call("set_timetable", {"mode": "merge", "classes": [
        {"course": ALLOWED, "days": ["월", "수"], "start": "09:00", "end": "10:15"}]})
    assert not is_error and "그대로" in same["message"] and changes.recent(library) == []


def test_MCP_MORE_007_refused_while_recording_and_the_recording_is_not_touched(library, monkeypatch):
    from lecturehub.recorder.heartbeat import SessionLock

    session = library / "_lecturehub" / "recordings" / "20261125_090000"
    session.mkdir(parents=True)
    monkeypatch.setattr(approve, "dialog", lambda *a: pytest.fail("asked while recording"))
    with SessionLock(session):
        payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": more_writes.RECORDING}
    assert table(library)[ALLOWED] == ["월 09:00~10:15", "수 09:00~10:15"]

    def recording_starts():  # a recording that starts while the dialog is open: checked again under the lock
        monkeypatch.setattr(more_writes, "recording_now", lambda root: True)

    answer(monkeypatch, approve.ONCE, during=recording_starts)
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": more_writes.RECORDING} and not (library / NEW).exists()


def test_MCP_MORE_008_undo_restores_the_previous_timetable_and_the_weekly_slots(library, monkeypatch):
    settings.set_ai_link_auto("set_timetable", True)
    before = (library / "시간표.csv").read_bytes()
    payload, is_error, _ = call("set_timetable", {**MERGE, "term_start": "2026-09-01", "term_end": "2026-12-20"})
    assert not is_error and timetable.load_term(library) == {"start": "2026-09-01", "end": "2026-12-20"}
    result = changes.undo(library, payload["change_id"])
    assert result["ok"] and "되돌렸습니다" in result["message"]
    assert (library / "시간표.csv").read_bytes() == before and timetable.load_term(library) == {}
    assert schedule(library, "ca") == [(0, 32_400_000, 36_900_000), (2, 32_400_000, 36_900_000)]
    assert (library / NEW).is_dir()  # a folder is never removed
    # changed since by the user: left alone
    # (the new course has a library row now and is not allowed: only the allowed one can be changed again)
    again, is_error, _ = call("set_timetable", {"mode": "merge", "classes": MERGE["classes"][:1]})
    assert not is_error, again
    (library / "시간표.csv").write_text(TABLE, encoding="utf-8-sig")
    with pytest.raises(changes.WriteRefused, match="그 뒤에 바뀐"):
        changes.undo(library, again["change_id"])


def test_MCP_MORE_009_caps_and_the_write_switch(library, monkeypatch):
    settings.set_ai_link_auto("set_timetable", True)
    monkeypatch.setattr(writes, "DAILY", 0)
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": writes.TOO_MANY_TODAY}
    monkeypatch.setattr(writes, "DAILY", 200)
    settings.set_ai_link_write(False)
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and payload == {"error": access.WRITE_OFF}
    assert table(library)[ALLOWED] == ["월 09:00~10:15", "수 09:00~10:15"]


def test_MCP_MORE_010_a_failed_library_sync_puts_the_file_back(library, monkeypatch):
    from lecturehub.index import ingest

    settings.set_ai_link_auto("set_timetable", True)
    before = (library / "시간표.csv").read_bytes()

    def broken(root, connection):
        raise RuntimeError("합성 실패")

    monkeypatch.setattr(ingest, "sync_schedule", broken)
    payload, is_error, _ = call("set_timetable", MERGE)
    assert is_error and "아무것도 바꾸지 않았습니다" in payload["error"]
    assert (library / "시간표.csv").read_bytes() == before and not (library / NEW).exists()
    assert changes.recent(library) == []


def test_MCP_MORE_011_the_running_app_reloads_its_courses_after_an_ai_change(library, monkeypatch):
    from types import SimpleNamespace

    from lecturehub.ui.backend import Backend

    fake = SimpleNamespace(root=library, needs_setup=False, timetable_path=library / "시간표.csv", courses=[],
                           _lock=__import__("threading").Lock(), _state={"library_version": 0})
    for name in ("_ai_changes_check", "_timetable_check", "_bump_library"):
        setattr(fake, name, getattr(Backend, name).__get__(fake))
    fake._ai_changes_check()  # first look: remembers the marker
    settings.set_ai_link_auto("set_timetable", True)
    assert not call("set_timetable", MERGE)[1]
    fake._ai_seen_at = 0.0
    fake._ai_changes_check()
    assert fake._state["library_version"] == 1 and fake._state["timetable_version"] == 1
    assert NEW in [c.folder for c in fake.courses]
