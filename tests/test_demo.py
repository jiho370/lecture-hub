"""Trial semester: built in a scratch folder, the real pipeline runs and throws out the made-up sentence."""
import shutil
from contextlib import closing
from datetime import datetime, timedelta

import pytest

from lecturehub.core import db
from lecturehub.index import demo

pytestmark = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg required")


def test_trial_semester_has_a_recording_transcript_slides_and_a_checked_note(tmp_path):
    dest = tmp_path / "체험 학기"
    result = demo.make(dest, now=datetime(2026, 11, 13, 14, 0).astimezone())
    assert result["state"] == "made" and result["rejected"] == 1  # the made-up sentence (b06) is thrown out
    note = open(result["note"], encoding="utf-8").read()
    assert "레이놀즈 수를 항상 4000" not in note and "약 4.08 m" in note and '<li id="fn' in note
    with closing(db.connect(dest / "_lecturehub" / "lecturehub.sqlite")) as c:
        assert c.execute("SELECT count(*) FROM MediaAsset WHERE origin='app_mic'").fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM Transcript").fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM Material").fetchone()[0] == 1
        assert c.execute("SELECT count(*) FROM StudyArtifact WHERE kind='note'").fetchone()[0] == 1
    assert demo.make(dest)["state"] == "ready"  # second run reuses it


def test_trial_writes_a_recorder_config_and_leaving_it_replaces_that_config(tmp_path, monkeypatch):
    from lecturehub.core import settings
    from lecturehub.ui import setup
    from lecturehub.ui.library import Library

    monkeypatch.setenv("LECTUREHUB_SETTINGS", str(tmp_path / "app" / "settings.json"))
    monkeypatch.setenv("LECTUREHUB_RECORDER_CONFIG", str(tmp_path / "app" / "recorder.toml"))
    monkeypatch.delenv("LECTUREHUB_ROOT", raising=False)
    made = Library.make_trial()
    assert made["ok"] and settings.get("trial")
    config = (tmp_path / "app" / "recorder.toml").read_text(encoding="utf-8")
    assert "recordings" in config and str(made["root"]).replace("\\", "/") in config.replace("\\\\", "/").replace("\\", "/")
    real = tmp_path / "real"
    real.mkdir()
    done = setup.apply(str(real), "26-2", [{"name": "구조역학", "slots": [{"day": "월", "start": "09:00", "end": "10:15"}]}])
    assert done["ok"] and not settings.get("trial")
    config = (tmp_path / "app" / "recorder.toml").read_text(encoding="utf-8")
    assert "체험" not in config and str(real / "26-2").replace("\\", "/") in config.replace("\\\\", "/").replace("\\", "/")


def test_trial_110_showcase_has_quotes_submissions_week_and_real_undo(tmp_path):
    """D-077, D-079, WEEK-001: synthetic examples feed the real read models."""
    from lecturehub.index import etl_submissions
    from lecturehub.mcp import changes
    from lecturehub.ui.library import Library

    now = datetime(2026, 11, 26, 10, 0).astimezone()
    dest = tmp_path / "한글 공백 (체험)"
    demo.make(dest, now=now)
    lib = Library(dest)
    week = lib.week_view(now)
    classes = [c for d in week["days"] for c in d["classes"]]
    assert {"휴강", "보강"} <= {c["kind"] for c in classes}
    assert len({c["course"] for c in classes}) == 3
    today = lib.today_briefing(now)
    assert today["ok"]
    calendar = lib.calendar(now.year, now.month, now.date())
    assert len(calendar["submitted"]) == 2
    assert len(calendar["candidates"]) >= 2
    assert {c["source"] for c in calendar["candidates"]} == {"transcript", "etl"}
    assert all(c["evidence"]["quote"] for c in calendar["candidates"])
    items = etl_submissions.items(dest)
    assert sum(etl_submissions.state(i["submission"]) == "submitted" for i in items) == 2
    assert datetime.fromisoformat(items[0]["due"]) - now.replace(tzinfo=None) == timedelta(hours=12)
    rows = changes.recent(dest)
    assert len(rows) == 3 and all(r["undoable"] for r in rows)
    assert changes.undo(dest, rows[0]["id"])["ok"]
    assert changes.recent(dest)[0]["undone"]
    assert demo.make(dest, now=now)["state"] == "ready"
    assert len(changes.recent(dest)) == 3
