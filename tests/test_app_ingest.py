"""S2: app recording → lecture link (or pending), one-click confirm, Google job → in-use transcript."""
import codecs
import json
import shutil
from contextlib import closing

import pytest

from lecturehub.core import db
from lecturehub.core.ids import new_ulid
from lecturehub.index import app_ingest, lectures
from lecturehub.recorder.capture import FakeSource
from lecturehub.recorder.finalize import finalize_session
from lecturehub.recorder.session import RecordingSession

pytestmark = pytest.mark.skipif(not shutil.which("ffprobe"), reason="ffprobe required")
H = 3_600_000


@pytest.fixture
def library(tmp_path):
    with closing(db.connect(tmp_path / "lecturehub.sqlite")) as connection:
        db.migrate(connection)
        connection.execute("INSERT INTO Course VALUES ('su','SU','수리학','su','26-2')")
        connection.execute("INSERT INTO Course VALUES ('rw','RW','저수지','rw','26-2')")
        connection.execute("INSERT INTO Schedule (course_id,weekday,start,end,id) VALUES ('su',1,?,?,?)",
                           (10 * H, 11 * H + 50 * 60_000, new_ulid()))
        connection.execute("INSERT INTO Schedule (course_id,weekday,start,end,id) VALUES ('rw',1,?,?,?)",
                           (14 * H, 17 * H + 50 * 60_000, new_ulid()))
        connection.commit()
        yield connection


def make_session(tmp_path, course: str, started_local: str):
    """A real (synthetic) recording, finalized to m4a, with the start time set for the test."""
    source = FakeSource(sample_rate=16000, duration_seconds=1.0)
    session = RecordingSession(source, tmp_path / "녹음 (합성)", course=course)
    folder = session.start()
    while source.active:
        pass
    session.stop()
    meta = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    from datetime import datetime
    meta.update(started_local=started_local, started_at=int(datetime.fromisoformat(started_local).timestamp() * 1000))
    (folder / "session.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    finalize_session(folder)
    return folder


def test_S2_selected_course_matching_the_timetable_links_the_lecture(library, tmp_path):
    folder = make_session(tmp_path, "수리학", "2026-09-29T10:05:00+09:00")
    result = app_ingest.link_recording(library, folder)
    library.commit()
    assert (result["state"], result["course"], result["confidence"]) == ("linked", "수리학", "high")
    media = library.execute("SELECT origin, is_master, recorded_start, lecture_id FROM MediaAsset").fetchone()
    assert media[0] == "app_mic" and media[1] == 1 and media[3] == result["lecture_id"]
    assert library.execute("SELECT date FROM Lecture WHERE id=?", (result["lecture_id"],)).fetchone()[0] == "2026-09-29"
    assert app_ingest.link_recording(library, folder)["already"] is True  # idempotent


def test_S2_no_course_but_one_class_is_inferred(library, tmp_path):
    folder = make_session(tmp_path, "", "2026-09-29T09:50:00+09:00")  # 10 min before class
    result = app_ingest.link_recording(library, folder)
    assert (result["state"], result["course"], result["confidence"], result["decided_by"]) == (
        "linked", "수리학", "medium", "policy")


@pytest.mark.parametrize(("course", "when", "reason"), [
    ("", "2026-09-29T12:30:00+09:00", "시간표 수업이 없음"),
    ("저수지", "2026-09-29T10:05:00+09:00", "다름"),
])
def test_S2_uncertain_recordings_are_kept_pending_and_confirmed_with_one_click(library, tmp_path, course, when, reason):
    folder = make_session(tmp_path, course, when)
    result = app_ingest.link_recording(library, folder)
    library.commit()
    assert result["state"] == "pending" and reason in result["reason"]
    assert library.execute("SELECT count(*) FROM MediaAsset").fetchone()[0] == 0
    assert [p["ingest_id"] for p in app_ingest.pending_items(library)] == [result["ingest_id"]]
    linked = app_ingest.confirm_pending(library, result["ingest_id"], "수리학")
    library.commit()
    assert linked["state"] == "linked"
    assert tuple(library.execute("SELECT decided_by, confidence_class FROM MediaAsset").fetchone()) == ("user", "exact")
    assert app_ingest.pending_items(library) == []


def test_S2_inferred_closure_day_keeps_the_recording_pending(library, tmp_path):
    library.execute("INSERT INTO ScheduleException (id,course_id,date,kind,note) VALUES (?,NULL,'2026-10-06','휴강','합성')",
                    (new_ulid(),))
    folder = make_session(tmp_path, "수리학", "2026-10-06T10:05:00+09:00")
    assert app_ingest.link_recording(library, folder)["state"] == "pending"


def _job_output(tmp_path, name="26.9.29 수리학.txt"):
    out = tmp_path / "out" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    text = "00:00 \r\n합성 전사 첫 문단입니다.\r\n\r\n01:02 \r\n합성 전사 둘째 문단입니다.\r\n"
    out.write_bytes(codecs.BOM_UTF8 + text.encode("utf-8"))
    return out


def test_S2_finished_job_becomes_the_lectures_transcript_in_use(library, tmp_path):
    folder = make_session(tmp_path, "수리학", "2026-09-29T10:05:00+09:00")
    linked = app_ingest.link_recording(library, folder)
    job = {"job_id": "job1", "state": "qa_warning", "audio": linked["master"], "output": str(_job_output(tmp_path)),
           "preset": {"verified_at": "2026-09-25"}, "chunks": [{"qa": [{"check": "density", "detail": "합성"}]}]}
    result = app_ingest.register_job_transcript(library, job)
    library.commit()
    assert result["state"] == "registered" and result["in_use_changed"] and result["qa"] == ["density"]
    pointer = lectures.in_use(library, linked["lecture_id"])
    assert pointer["transcript_id"] == result["transcript_id"] and pointer["recorded"]
    detail = lectures.lecture_detail(library, linked["lecture_id"])
    assert detail["state"]["key"] == "reviewable" and detail["transcripts"][0]["label"] == "Google"
    assert app_ingest.register_job_transcript(library, job)["already"] is True


def test_S2_job_for_a_pending_recording_waits_for_the_link(library, tmp_path):
    folder = make_session(tmp_path, "", "2026-09-29T12:30:00+09:00")
    pending = app_ingest.link_recording(library, folder)
    job = {"job_id": "job2", "state": "done", "audio": pending["master"], "output": str(_job_output(tmp_path, "b.txt"))}
    assert app_ingest.register_job_transcript(library, job)["state"] == "waiting_link"
    app_ingest.confirm_pending(library, pending["ingest_id"], "수리학")
    assert app_ingest.register_job_transcript(library, job)["state"] == "registered"


def test_S2_rough_google_transcript_with_qa_warning_suggests_mai(library, tmp_path):
    folder = make_session(tmp_path, "수리학", "2026-09-29T10:05:00+09:00")
    linked = app_ingest.link_recording(library, folder)
    job = {"job_id": "j", "state": "qa_warning", "audio": linked["master"], "output": str(_job_output(tmp_path)),
           "chunks": [{"qa": [{"check": "density", "detail": "합성"}]}]}
    app_ingest.register_job_transcript(library, job)
    state = lectures.lecture_detail(library, linked["lecture_id"])["state"]
    assert (state["action"], state["action_label"], state["why"]) == ("mai_prepare", "MAI 보강 권장", "전사 밀도·길이 경고")


def test_S2_fake_gemini_transcribes_offline_in_the_real_response_shape(tmp_path):
    from lecturehub.transcription.fake import FakeGeminiClient
    from lecturehub.transcription.gemini import paragraphs

    folder = make_session(tmp_path, "수리학", "2026-09-29T10:05:00+09:00")
    master = next(folder.glob("master_*.m4a"))
    result = FakeGeminiClient().transcribe(master)
    assert result.raw["mock"] is True and paragraphs(result)[0][0] == 0
