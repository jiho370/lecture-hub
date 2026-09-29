"""Move a recording to another lecture — another class day or a '수업 외' topic (user fix of a wrong link).

MediaAsset.lecture_id is linkage, not audio fact, so it may change (the audio columns stay locked).
Transcripts are different: their lecture is part of their immutable identity, so a recording that
already has transcripts is not moved (throw it away and re-link, or keep it where it is).
A wrong 녹음본 copy (D-055) goes to the Recycle Bin when its bytes still match what was copied,
and the next archive run copies it into the right folder.
"""
from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable
from datetime import date
from pathlib import Path

from lecturehub.core import extra_courses
from lecturehub.core.events import append
from lecturehub.core.ids import new_ulid


def move(connection: sqlite3.Connection, root: Path, media_id: str, course: str, day: str, *,
         trash: Callable[[list[Path]], None] | None = None) -> dict:
    """Relink a master recording (and its derived cuts). Caller commits."""
    from .archive_copy import copied_path
    from .discard import _sha256, discarded_ids
    from .wav_cleanup import to_recycle_bin

    row = connection.execute("SELECT lecture_id FROM MediaAsset WHERE id = ? AND is_master = 1", (media_id,)).fetchone()
    if row is None or media_id in discarded_ids(connection):
        raise ValueError("옮길 녹음을 찾지 못했습니다")
    date.fromisoformat(day)
    if connection.execute("SELECT 1 FROM Transcript WHERE media_id = ? OR media_id IN "
                          "(SELECT id FROM MediaAsset WHERE derived_from = ?)", (media_id, media_id)).fetchone():
        raise ValueError("전사가 이미 있는 녹음은 옮길 수 없습니다(전사의 회차는 바꾸지 않습니다)")
    if extra_courses.is_extra(root, course):
        from .extra import ensure_course, new_lecture

        target = new_lecture(connection, ensure_course(connection, course), day)
    else:
        course_row = connection.execute("SELECT id FROM Course WHERE folder_name = ?", (course,)).fetchone()
        if course_row is None:
            raise ValueError(f"없는 과목: {course}")
        from .app_ingest import _lecture_for

        target = _lecture_for(connection, course_row[0], day)
    if target == row[0]:
        return {"lecture_id": target, "moved": False}
    connection.execute("UPDATE MediaAsset SET lecture_id = ? WHERE id = ? OR derived_from = ?", (target, media_id, media_id))
    trashed = None
    old_copy = copied_path(connection, media_id)
    if old_copy and Path(old_copy).is_file():
        recorded = None
        for (detail,) in connection.execute("SELECT detail FROM Evidence WHERE subject_type='MediaAsset' AND "
                                            "subject_id=? AND kind='source_alias'", (media_id,)):
            data = json.loads(detail)
            if data.get("path") == old_copy:
                recorded = data.get("sha256")
        if recorded and _sha256(Path(old_copy)) == recorded:
            (trash or to_recycle_bin)([Path(old_copy)])
            trashed = old_copy
    connection.execute(
        "INSERT INTO Evidence (id, subject_type, subject_id, field, kind, detail, weight, source, created_at) "
        "VALUES (?, 'MediaAsset', ?, 'lecture_id', 'user_relink', ?, NULL, 'user', ?)",
        (new_ulid(), media_id, json.dumps({"from": row[0], "to": target, "course": course, "date": day,
                                           "recycled_copy": trashed}, ensure_ascii=False), time.time_ns() // 1_000_000))
    append(connection, "MEDIA_RELINKED", "MediaAsset", media_id, {"from": row[0], "to": target, "recycled_copy": trashed})
    return {"lecture_id": target, "moved": True, "recycled_copy": trashed}
