"""Material page text prepared in the background for the AI app link (D-072).

The AI app link reads material text from MaterialPage only (the MCP process never parses a file). Before this,
MaterialPage was filled only by the command ``lecturehub materials extract``, so in normal use it stayed empty.
While the link is switched on, the app starts this module as a windowless, low-priority helper
(``<worker> -m lecturehub.materials.background --root <학기>``) when some material has no page text yet, never
while a recording runs, one at a time (ui/app.py ``Api._material_text_kick``).

A file that gave no text (a format without text such as HWP or binary .ppt, a file that could not be read, a file
changed or gone since indexing) is written down in ``_lecturehub\\cache\\material_text.json`` with its sha256, so
it is not tried again and again; a changed file is a new Material (new id) after re-indexing, and a newer
extractor version tries everything again. Uses pypdfium2 / python-pptx only: no PowerPoint, no network.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from .extract import EXTRACTOR_VERSION

RECORDING_REASON = "녹음 중"


def state_path(root: Path) -> Path:
    return Path(root) / "_lecturehub" / "cache" / "material_text.json"


def _tried(root: Path) -> dict:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) and data.get("version") == EXTRACTOR_VERSION else {}


def _given_up(connection: sqlite3.Connection, root: Path) -> set[str]:
    """Materials already tried without text whose file (sha256 in the database) is still the one tried."""
    tried = _tried(root).get("materials") or {}
    shas = dict(connection.execute("SELECT id, sha256 FROM Material"))
    return {mid for mid, entry in tried.items() if isinstance(entry, dict) and shas.get(mid) == entry.get("sha256")}


def pending(connection: sqlite3.Connection, root: Path) -> list[str]:
    """Material ids with no page text yet that are worth a try. One query and one small file: cheap to ask often.
    Works on a read-only connection."""
    missing = [row[0] for row in connection.execute(
        "SELECT m.id FROM Material m WHERE NOT EXISTS (SELECT 1 FROM MaterialPage p WHERE p.material_id = m.id) "
        "ORDER BY m.rowid")]
    if not missing:
        return []
    skip = _given_up(connection, root)
    return [mid for mid in missing if mid not in skip]


def _remember(root: Path, connection: sqlite3.Connection, report) -> int:
    """Write down what gave no text this time (not what a recording interrupted)."""
    shas = dict(connection.execute("SELECT id, sha256 FROM Material"))
    data = _tried(root)
    materials = dict(data.get("materials") or {})
    now = int(time.time() * 1000)
    added = 0
    for item in report.skipped:
        if item["reason"].startswith(RECORDING_REASON):
            continue
        materials[item["material_id"]] = {"sha256": shas.get(item["material_id"]), "reason": item["reason"][:200],
                                          "at": now}
        added += 1
    for item in report.extracted:
        if item["pages"] == 0:  # a document with no pages: nothing to store in MaterialPage either
            materials[item["material_id"]] = {"sha256": shas.get(item["material_id"]), "reason": "쪽 없음", "at": now}
            added += 1
    if added:
        path = state_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps({"version": EXTRACTOR_VERSION, "materials": materials}, ensure_ascii=False,
                                        indent=1), encoding="utf-8")
        os.replace(temporary, path)
    return added


def run(root: Path) -> dict:
    """Extract every pending material once; stops at the next file when a recording starts."""
    from lecturehub.core import db
    from lecturehub.core.paths import app_dir, database_path

    from .extract import extract

    root = Path(root)
    busy = lambda: db.recording_session(app_dir(root))  # asked again before each file
    if busy():
        return {"state": "recording"}
    with closing(db.connect(database_path(root))) as connection:
        skip = _given_up(connection, root)
        report = extract(connection, root, busy=busy, skip=skip)
        remembered = _remember(root, connection, report)
    stopped = any(item["reason"].startswith(RECORDING_REASON) for item in report.skipped)
    return {"state": "recording" if stopped else "done", "materials": len(report.extracted), "pages": report.pages,
            "no_text": remembered}


def main(argv: list[str] | None = None) -> int:
    import argparse

    from lecturehub.core import applog

    parser = argparse.ArgumentParser(prog="lecturehub.materials.background")
    parser.add_argument("--root", required=True)
    args = parser.parse_args(argv)
    applog.setup("worker")
    try:
        result = run(Path(args.root))
    except Exception:  # noqa: BLE001 - a background helper: the reason goes to the log, the app tries again later
        applog.LOG.error("자료 글 준비 실패", exc_info=True)
        return 1
    applog.LOG.info("자료 글 준비: %s", {k: v for k, v in result.items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
