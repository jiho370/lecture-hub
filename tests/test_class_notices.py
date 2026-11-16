"""Schedule notices heard in class, read by AI from the whole transcript (user request 2026-10-30).

All text is synthetic; the AI is a fake that returns a prepared answer and sends nothing anywhere.
"""
import json
from contextlib import closing
from datetime import date, datetime, timedelta, timezone

import pytest

from lecturehub.core import db
from lecturehub.index import calendar_events as cal
from lecturehub.index import class_notices as cn
from lecturehub.index import schedule

SAID = "이 시험을 보죠. 그쵸? 그리고 그 주 금요일도 제가 학기가 있어서 11월에 보게 될 거예요.(합성)"
SAID_GOOGLE = "그리고 보도 금요일도 제가 확인해 있어서 11월에 보게 될 거예요(합성)"


class Consent:
    def __init__(self, ok=True):
        self.ok = ok

    def granted(self, provider, course):
        return self.ok and provider == "gemini_transcribe"


def closure_answer(line="E1#0", text="그 주 금요일도 제가 학기가 있어서", day="2026-10-30"):
    return {"notices": [{
        "kind": "closure", "date": day, "date_precision": "day", "date_text": "그 주 금요일",
        "date_reasoning": "시험 주(10/26~) 금요일 = 10/30", "summary": "학회로 10/30(금) 휴강, 11월에 다시 수업",
        "speaker": "professor", "certainty": "medium", "stt_note": "E1 '학기'는 맥락상 '학회'로 추정",
        "already_known": False, "quotes": [{"line": line, "text": text}]}]}


@pytest.fixture
def library(tmp_path):
    with closing(db.connect(tmp_path / "lecturehub.sqlite")) as connection:
        db.migrate(connection)
        connection.execute("INSERT INTO Course VALUES ('sr','SR','구조역학','sr','26-2')")
        connection.execute("INSERT INTO Schedule (course_id, weekday, start, end) VALUES ('sr', 1, 37800000, 42300000)")  # Tue 10:30–11:45
        connection.execute("INSERT INTO Schedule (course_id, weekday, start, end) VALUES ('sr', 4, 37800000, 42300000)")  # Fri
        connection.execute("INSERT INTO Lecture VALUES ('l16','sr','2026-10-16',1,NULL,NULL)")
        for tid, engine, text in (("t1", "mai", SAID), ("t2", "gemini_transcribe", SAID_GOOGLE)):
            connection.execute("INSERT INTO Transcript (id,lecture_id,media_id,engine,role,role_decided_by,status,"
                               "source_file,sha256) VALUES (?, 'l16', NULL, ?, 'timeline', 'policy', 'done', ?, ?)",
                               (tid, engine, tid, tid))
            connection.execute("INSERT INTO TranscriptSegment (transcript_id,seq,start_ms,text,chunk_index) "
                               "VALUES (?,0,0,?,0)", (tid, text))
        connection.commit()
        yield connection


def test_notice_without_the_word_closure_becomes_candidate_and_inbox_entry(library, tmp_path):
    """NOTICE-001: no '휴강' word and a misheard 학회 — the AI reading of the context still yields a candidate."""
    ai = cn.FakeText(closure_answer())
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    library.commit()
    assert result["read"] == 1 and len(result["added"]) == 1
    item = result["added"][0]
    assert item["date"] == "2026-10-30" and item["kind"] == "closure" and not item["seen"]
    candidate = cal.candidates(library)[0]
    assert candidate["kind"] == "closure" and candidate["status"] == "candidate" and candidate["source"] == "transcript"
    assert "확인 필요" in candidate["note"] and "학회" in candidate["note"]
    assert candidate["evidence"]["quote"] == "그 주 금요일도 제가 학기가 있어서"  # the transcript's own text
    reading = json.loads(library.execute("SELECT detail FROM Evidence WHERE kind='ai_reading'").fetchone()[0])
    assert reading["certainty"] == "medium" and reading["date_reasoning"]
    assert [i["key"] for i in cn.inbox(tmp_path, unseen_only=True)] == [item["key"]]
    # both engines and the timetable go to the AI, with the lecture's weekday
    prompt = ai.prompts[0]
    assert "2026-10-16(금)" in prompt and "화 10:30–11:45" in prompt and "[E1#0 00:00]" in prompt and "[E2#0" in prompt


def test_same_transcripts_are_not_read_twice_and_a_new_engine_is(library, tmp_path):
    ai = cn.FakeText(closure_answer())
    cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    assert len(ai.prompts) == 1
    library.execute("INSERT INTO Transcript (id,lecture_id,media_id,engine,role,role_decided_by,status,source_file,sha256)"
                    " VALUES ('t3','l16',NULL,'whisper','timeline','policy','done','t3','t3')")
    library.execute("INSERT INTO TranscriptSegment (transcript_id,seq,start_ms,text,chunk_index) VALUES "
                    "('t3',0,0,'그 주 금요일도 제가 학회가 있어서(합성)',0)")
    again = cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    assert len(ai.prompts) == 2 and again["added"] == []  # read again, but the same notice is not added twice
    assert len(cal.candidates(library)) == 1


def test_quote_not_in_transcript_is_thrown_away(library, tmp_path):
    """AGENTS 8: no quote, no output."""
    ai = cn.FakeText(closure_answer(text="다음 주는 휴강입니다"))
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    assert result["added"] == [] and cal.candidates(library) == []
    state = json.loads((tmp_path / "_lecturehub" / "notices" / "state.json").read_text(encoding="utf-8"))
    assert state["l16"]["dropped_without_quote"] == 1


def test_quote_with_other_spacing_or_wrong_line_is_found_as_written(library, tmp_path):
    ai = cn.FakeText(closure_answer(line="E2#7", text="보도 금요일도 제가, 확인해있어서"))
    cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent())
    assert cal.candidates(library)[0]["evidence"]["quote"] == "보도 금요일도 제가 확인해 있어서"


def test_no_consent_sends_nothing(library, tmp_path):
    ai = cn.FakeText(closure_answer())
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=ai, consent=Consent(ok=False))
    assert ai.prompts == [] and result["skipped"] and result["read"] == 0


def test_what_the_calendar_already_has_is_not_added_or_announced(library, tmp_path):
    cal.add(library, kind="closure", title="구조역학 휴강", day="2026-10-30", course_id="sr")
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=cn.FakeText(closure_answer()), consent=Consent())
    assert result["added"] == [] and cal.candidates(library) == []


def test_past_notice_is_kept_but_not_announced_and_far_or_earlier_dates_have_no_day(library, tmp_path):
    result = cn.scan(library, tmp_path, date(2026, 11, 2), client=cn.FakeText(closure_answer()), consent=Consent())
    assert result["added"][0]["seen"] is True  # 10/30 is past on 11/2
    assert cn.inbox(tmp_path, unseen_only=True) == []


def test_undated_notice_goes_to_inbox_only(library, tmp_path):
    answer = closure_answer(day=None)
    answer["notices"][0]["date_precision"] = "unknown"
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=cn.FakeText(answer), consent=Consent())
    assert result["added"][0]["date"] is None and result["added"][0]["event_id"] is None
    assert cal.candidates(library) == []


def test_failed_reading_is_tried_again_later(library, tmp_path):
    class Down:
        model = "x"

        def generate_json(self, prompt, schema):
            raise cn.NoticeError("일일 한도(429)")

    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=Down(), consent=Consent())
    assert result["errors"] and result["read"] == 0
    assert not (tmp_path / "_lecturehub" / "notices" / "state.json").exists()
    later = cn.scan(library, tmp_path, date(2026, 10, 20), client=cn.FakeText(closure_answer()), consent=Consent())
    assert len(later["added"]) == 1


def test_mark_seen(library, tmp_path):
    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=cn.FakeText(closure_answer()), consent=Consent())
    assert cn.mark_seen(tmp_path, [result["added"][0]["key"]]) == 1
    assert cn.inbox(tmp_path, unseen_only=True) == [] and len(cn.inbox(tmp_path)) == 1


def test_confirmed_calendar_closure_cancels_that_days_class(library):
    """TODAY: a whole-day closure the user confirmed removes the class; an approximate one or a candidate does not."""
    friday = date(2026, 10, 30)
    assert [c.course for c in schedule.daily_schedule(library, friday)] == ["구조역학"]
    approx = cal.add(library, kind="closure", title="학회 주", day="2026-10-30", course_id="sr", date_precision="approx",
                     date_text="10월 말")
    cal.add(library, kind="closure", title="후보", day="2026-10-30", course_id="sr", source="transcript",
            source_ref="r1", status="candidate")
    assert [c.course for c in schedule.daily_schedule(library, friday)] == ["구조역학"]
    cal.set_status(library, approx, "cancelled")
    cal.add(library, kind="closure", title="휴강", day="2026-10-30", course_id="sr")
    assert schedule.daily_schedule(library, friday) == []
    today = schedule.today(library, datetime(2026, 10, 30, 9, 0, tzinfo=timezone(timedelta(hours=9))))
    assert any("달력에서 확정" in w for w in today.warnings)


def test_NOTICE_LOCK_001_network_wait_does_not_hold_the_write_lock(library, tmp_path):
    """Review #1: while Gemini reads lecture 2, another connection (ingest-app) can still write."""
    library.execute("INSERT INTO Lecture VALUES ('l13','sr','2026-10-13',1,NULL,NULL)")
    library.execute("INSERT INTO Transcript (id,lecture_id,media_id,engine,role,role_decided_by,status,"
                    "source_file,sha256) VALUES ('t3','l13',NULL,'mai','timeline','policy','done','t3','t3')")
    library.execute("INSERT INTO TranscriptSegment (transcript_id,seq,start_ms,text,chunk_index) "
                    "VALUES ('t3',0,0,?,0)", (SAID,))
    library.commit()
    seen = []

    def answer(prompt):
        # by the second reading, the first lecture's candidate is already stored; a second writer must not wait
        with closing(db.connect(tmp_path / "lecturehub.sqlite")) as other:
            other.execute("PRAGMA busy_timeout = 200")
            other.execute("BEGIN IMMEDIATE")  # raises 'database is locked' if scan still holds the lock
            other.execute("INSERT INTO Lecture VALUES (?,'sr','2026-10-09',1,NULL,NULL)", (f"x{len(seen)}",))
            other.commit()
        seen.append(prompt)
        return closure_answer(day="2026-10-30" if len(seen) == 1 else "2026-11-03")

    result = cn.scan(library, tmp_path, date(2026, 10, 20), client=cn.FakeText(answer), consent=Consent())
    assert result["read"] == 2 and len(seen) == 2 and not result["errors"]
    assert not library.in_transaction  # nothing left uncommitted for the caller
    with closing(db.connect(tmp_path / "lecturehub.sqlite")) as other:
        assert other.execute("SELECT COUNT(*) FROM CalendarEvent WHERE source='transcript'").fetchone()[0] >= 1
        assert other.execute("SELECT COUNT(*) FROM Lecture WHERE id LIKE 'x%'").fetchone()[0] == 2


def test_background_reading_can_be_switched_off_and_its_use_is_counted(library, tmp_path):
    """Release review 2026-11-16: the reading uses the user's Gemini key, so it has a switch and a visible count."""
    today = date(2026, 10, 20)
    cn.set_enabled(False)
    ai = cn.FakeText(closure_answer())
    off = cn.scan(library, tmp_path, today, client=ai, consent=Consent())
    assert off["disabled"] is True and off["read"] == 0 and cn.usage(tmp_path, today)["readings"] == 0
    asked = cn.scan(library, tmp_path, today, client=ai, consent=Consent(), force=True)  # the user asked for it
    assert asked["read"] == 1
    cn.set_enabled(True)
    use = cn.usage(tmp_path, today)
    assert use == {"month": "2026-10", "readings": 1, "characters": use["characters"]} and use["characters"] > 100
    assert cn.usage(tmp_path, date(2026, 11, 1))["readings"] == 0  # a new month starts at zero
