"""Shared test settings."""
import json
import os

import pytest

# P-053: after finalize the recorder compacts the session and sends WAVs to the Windows Recycle Bin.
# Tests that record and finalize (also in child processes) must never put files into the real bin;
# tests of compaction itself switch this off and pass a fake bin.
os.environ["LECTUREHUB_NO_AUTO_COMPACT"] = "1"


@pytest.fixture(autouse=True)
def _isolated_user_settings(tmp_path_factory, monkeypatch):
    """Every test reads its own settings file, never the real %APPDATA%\\LectureHub\\settings.json.

    It carries the one older-semester convention the existing fixtures use (a notes folder called 수업정리html).
    Child processes inherit the variable.
    """
    path = tmp_path_factory.mktemp("settings") / "settings.json"
    path.write_text(json.dumps({"legacy_note_folders": ["수업정리html"]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("LECTUREHUB_SETTINGS", str(path))
    monkeypatch.delenv("LECTUREHUB_ROOT", raising=False)
