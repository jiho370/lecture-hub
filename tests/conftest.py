"""Shared test settings."""
import os

# P-053: after finalize the recorder compacts the session and sends WAVs to the Windows Recycle Bin.
# Tests that record and finalize (also in child processes) must never put files into the real bin;
# tests of compaction itself switch this off and pass a fake bin.
os.environ["LECTUREHUB_NO_AUTO_COMPACT"] = "1"
