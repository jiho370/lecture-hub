"""Trial semester: built in a scratch folder, the real pipeline runs and throws out the made-up sentence."""
import shutil
from contextlib import closing
from datetime import datetime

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
