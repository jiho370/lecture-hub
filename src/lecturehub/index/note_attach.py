"""Attach a finished HTML note to a lecture, and let the user name a lecture (user request 2026-10-02).

Notes made outside the app (the organized HTML notes) are found by indexing only when they sit in a
timetable course folder and their file name carries the date. A note of an outside-class talk, or one
the user simply points at, is attached here instead: the file stays where it is, and a StudyArtifact
row links it to the lecture so the lecture view opens it. Attaching the same file again after it was
rebuilt keeps one row and records the new content hash.

A lecture's own name ("무료 특강 1강") is an Evidence ``user_title`` (source user). A named lecture shows
its name instead of "n강" and does not take a number, so the other lectures of the course still count
1강, 2강, … without a gap.
"""
from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path

from lecturehub.core.events import append
from lecturehub.core.ids import new_ulid
from lecturehub.parsers.dedupe import sha256_file

TITLE = "user_title"
HTML = (".html", ".htm")


def _now() -> int:
    return time.time_ns() // 1_000_000


def _evidence(connection: sqlite3.Connection, subject_type: str, subject_id: str, kind: str, detail: dict,
              field: str | None = None) -> None:
    connection.execute(
        "INSERT INTO Evidence(id,subject_type,subject_id,field,kind,detail,source,created_at) VALUES (?,?,?,?,?,?,?,?)",
        (new_ulid(), subject_type, subject_id, field, kind, json.dumps(detail, ensure_ascii=False), "user", _now()))


def attach(connection: sqlite3.Connection, root: Path, lecture_id: str, path: str | Path) -> dict:
    """Link an HTML note file inside the semester folder to a lecture. Caller commits."""
    root, note = Path(root).resolve(), Path(path).resolve()
    if connection.execute("SELECT 1 FROM Lecture WHERE id = ?", (lecture_id,)).fetchone() is None:
        raise ValueError("없는 회차입니다.")
    if not note.is_file() or note.suffix.lower() not in HTML:
        raise ValueError("HTML 노트 파일이 아닙니다.")
    if not note.is_relative_to(root) or "_lecturehub" in (p.lower() for p in note.relative_to(root).parts):
        raise ValueError("학기 폴더 안(앱 폴더 밖)의 노트만 연결합니다.")
    digest = sha256_file(note)
    row = connection.execute("SELECT id, lecture_ids, inputs FROM StudyArtifact WHERE path = ? AND kind = 'note'",
                             (str(note),)).fetchone()
    if row is None:
        row = connection.execute(
            "SELECT id, lecture_ids, inputs FROM StudyArtifact WHERE kind = 'note' AND "
            "json_extract(inputs,'$.source_sha256') = ?", (digest,)).fetchone()
    if row is not None:
        artifact_id, lectures, inputs = row[0], json.loads(row[1]), json.loads(row[2])
        changed = inputs.get("source_sha256") != digest
        added = lecture_id not in lectures
        if added:
            lectures = sorted({*lectures, lecture_id})
        if changed or added:
            connection.execute("UPDATE StudyArtifact SET lecture_ids = ?, inputs = ?, path = ? WHERE id = ?",
                               (json.dumps(lectures), json.dumps({**inputs, "source_sha256": digest}), str(note),
                                artifact_id))
            _evidence(connection, "StudyArtifact", artifact_id, "user_attached",
                      {"lecture_id": lecture_id, "sha256": digest, "content_changed": changed})
        return {"artifact_id": artifact_id, "state": "updated" if changed else "linked" if added else "already",
                "lecture_ids": lectures}
    artifact_id = new_ulid()
    connection.execute(
        "INSERT INTO StudyArtifact (id, lecture_ids, path, kind, version, parent_version, build_script_path, mode, "
        "inputs, created_by, qa_status) VALUES (?,?,?,'note',1,NULL,NULL,'new',?,'user_attach','unverified')",
        (artifact_id, json.dumps([lecture_id]), str(note), json.dumps({"source_sha256": digest})))
    _evidence(connection, "StudyArtifact", artifact_id, "user_attached", {"lecture_id": lecture_id, "sha256": digest})
    append(connection, "STUDY_ARTIFACT_INDEXED", "StudyArtifact", artifact_id, {"lecture_ids": [lecture_id], "by": "attach"})
    return {"artifact_id": artifact_id, "state": "attached", "lecture_ids": [lecture_id]}


def set_title(connection: sqlite3.Connection, lecture_id: str, title: str) -> dict:
    """Name a lecture (empty = back to its number). Caller commits."""
    if connection.execute("SELECT 1 FROM Lecture WHERE id = ?", (lecture_id,)).fetchone() is None:
        raise ValueError("없는 회차입니다.")
    title = " ".join(str(title or "").split())
    if len(title) > 40:
        raise ValueError("회차 이름은 40자까지입니다.")
    _evidence(connection, "Lecture", lecture_id, TITLE, {"title": title}, field="title")
    return {"lecture_id": lecture_id, "title": title or None}


def titles(connection: sqlite3.Connection) -> dict[str, str]:
    """Lecture id → the name the user gave it (the latest; an empty name removes it)."""
    named: dict[str, str] = {}
    for lecture_id, detail in connection.execute(
            "SELECT subject_id, detail FROM Evidence WHERE subject_type = 'Lecture' AND kind = ? AND source = 'user' "
            "ORDER BY created_at, id", (TITLE,)):
        title = json.loads(detail).get("title") or ""
        if title:
            named[lecture_id] = title
        else:
            named.pop(lecture_id, None)
    return named
