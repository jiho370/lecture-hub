"""D-055: copy a linked app recording into 26-2\\녹음본\\<과목>\\ (add-only).

The recording stays under _lecturehub\\recordings (D-050); this adds a copy
with the September naming ("26.9.29 수리학.mp3" — the master's own extension; a
second one that day " 2"). Existing files are never overwritten, moved or deleted: a name that is
taken by a different file moves on to the next number, and a name that already
holds the same bytes is simply registered. The copy is checked by sha256 and
registered as a path alias of the same MediaAsset. Only linked recordings are
copied; a pending ("미확정") one waits for the user's confirmation. A failure
here never affects the recording and is retried at the next app start.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import time
from datetime import date
from pathlib import Path

from lecturehub.core.events import EventStore
from lecturehub.core.ids import new_ulid

ARCHIVE = "녹음본"
APP_ORIGINS = ("app_mic", "app_loopback")
ALIAS_KIND = "source_alias"
ROLE = "archive_copy_D055"


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive_name(day: date, course: str, n: int = 1, suffix: str = ".m4a") -> str:
    return f"{day.year % 100}.{day.month}.{day.day} {course}{f' {n}' if n > 1 else ''}{suffix}"


def copied_path(connection: sqlite3.Connection, media_id: str) -> str | None:
    for (detail,) in connection.execute(
            "SELECT detail FROM Evidence WHERE subject_type='MediaAsset' AND subject_id=? AND kind=? "
            "ORDER BY created_at DESC, id DESC",
            (media_id, ALIAS_KIND)):
        data = json.loads(detail)
        if data.get("role") == ROLE:
            return data["path"]
    return None


def _register(connection, media_id: str, dest: Path, digest: str) -> None:
    connection.execute(
        "INSERT INTO Evidence(id,subject_type,subject_id,kind,detail,source,created_at) VALUES (?,?,?,?,?,?,?)",
        (new_ulid(), "MediaAsset", media_id, ALIAS_KIND,
         json.dumps({"path": str(dest), "role": ROLE, "sha256": digest}, ensure_ascii=False, sort_keys=True),
         "metadata", time.time_ns() // 1_000_000))
    EventStore(connection).append("ARCHIVE_COPIED", "MediaAsset", media_id, {"path": str(dest)})


def copy_media(connection: sqlite3.Connection, root: Path, media_id: str) -> dict:
    """Copy one linked app recording; the caller commits."""
    row = connection.execute(
        "SELECT m.path, m.sha256, m.origin, l.date, c.folder_name FROM MediaAsset m "
        "JOIN Lecture l ON l.id = m.lecture_id JOIN Course c ON c.id = l.course_id WHERE m.id = ?",
        (media_id,)).fetchone()
    if row is None:
        return {"state": "skipped", "reason": "회차에 연결되지 않은 녹음은 복사하지 않습니다(미확정)"}
    source, digest, origin, day, course = Path(row[0]), row[1], row[2], date.fromisoformat(row[3]), row[4]
    if origin not in APP_ORIGINS:
        return {"state": "skipped", "reason": "앱 녹음만 복사합니다"}
    done = copied_path(connection, media_id)
    if done and Path(done).is_file():
        return {"state": "already", "path": done}
    if not source.is_file():
        return {"state": "failed", "reason": f"원본 녹음이 없습니다: {source}"}
    folder = Path(root) / ARCHIVE / course
    folder.mkdir(parents=True, exist_ok=True)
    for n in range(1, 100):
        dest = folder / archive_name(day, course, n, source.suffix.lower() or ".m4a")
        if dest.exists():
            if dest.is_file() and dest.stat().st_size == source.stat().st_size and _sha256(dest) == digest:
                _register(connection, media_id, dest, digest)  # the same recording is already there
                return {"state": "already", "path": str(dest)}
            continue  # someone else's file: never overwrite
        try:
            out = dest.open("xb")  # exclusive create: add-only
        except FileExistsError:
            continue
        try:
            with source.open("rb") as src, out:
                shutil.copyfileobj(src, out, 1024 * 1024)
                out.flush()
                os.fsync(out.fileno())
        except OSError as exc:
            dest.unlink(missing_ok=True)  # our own incomplete copy, created just above
            return {"state": "failed", "reason": f"복사 실패(다음 실행 때 다시 시도): {exc}"}
        if _sha256(dest) != digest:
            dest.unlink()  # our own incomplete copy, created just above
            return {"state": "failed", "reason": "복사본 해시가 원본과 다릅니다(다음 실행 때 다시 시도)"}
        _register(connection, media_id, dest, digest)
        return {"state": "copied", "path": str(dest)}
    return {"state": "failed", "reason": "같은 날 이름이 모두 사용 중입니다"}


def pending(connection: sqlite3.Connection) -> list[str]:
    """Linked app recordings without an archive copy yet."""
    rows = connection.execute(
        "SELECT id FROM MediaAsset WHERE lecture_id IS NOT NULL AND origin IN (?, ?) ORDER BY recorded_start",
        APP_ORIGINS).fetchall()
    return [r[0] for r in rows if copied_path(connection, r[0]) is None]
