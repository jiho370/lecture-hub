"""UIPERF_001-004: the main/mini window poll stays cheap (headless Chromium, stubbed pywebview api).

Runs tools/ui_perf_check.js when node + playwright are installed; skipped otherwise (e.g. on a plain Windows box).
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _playwright() -> bool:
    node = shutil.which("node")
    if not node:
        return False
    r = subprocess.run([node, "-e", "require('playwright')"], cwd=ROOT, capture_output=True, check=False)
    return r.returncode == 0


@pytest.mark.skipif(not _playwright(), reason="node + playwright not installed")
def test_UIPERF_001_004_poll_writes_little_and_keeps_scroll():
    r = subprocess.run(["node", str(ROOT / "tools" / "ui_perf_check.js")], cwd=ROOT, capture_output=True,
                       text=True, encoding="utf-8", timeout=180, check=False)
    out = json.loads(r.stdout)
    assert out["fails"] == [], out
    assert r.returncode == 0
