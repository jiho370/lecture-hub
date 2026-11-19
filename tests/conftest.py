"""Shared test settings."""
import os

# P-053: after finalize the recorder compacts the session and sends WAVs to the Windows Recycle Bin.
# Tests that record and finalize (also in child processes) must never put files into the real bin;
# tests of compaction itself switch this off and pass a fake bin.
os.environ["LECTUREHUB_NO_AUTO_COMPACT"] = "1"


def pytest_configure(config):
    # 녹음본 copies are off in the app (user decision 2026-11-14); the older tests of the copy itself keep it on.
    from lecturehub.index import archive_copy

    archive_copy.ENABLED = True
