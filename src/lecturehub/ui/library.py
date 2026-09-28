"""The app's read/write access to the lecture library (DB), isolated from recording.

Every method returns {"ok": False, "error": ...} instead of raising, so a
missing, broken or too-new database (D-051) never blocks the window or the
recorder (D-050). Connections are short-lived.
"""
from __future__ import annotations

from contextlib import closing
from datetime import date
from pathlib import Path

from lecturehub.core import db
from lecturehub.core.paths import database_path


def _safe(method):
    def wrapper(self, *args, **kwargs):
        try:
            return {"ok": True, **method(self, *args, **kwargs)}
        except Exception as exc:  # noqa: BLE001 - the window shows the reason and keeps working
            return {"ok": False, "error": str(exc)}
    wrapper.__name__ = method.__name__
    return wrapper


class Library:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.path = database_path(self.root)

    def _open(self):
        if not self.path.is_file():
            raise FileNotFoundError("색인된 라이브러리가 없습니다. lecturehub index로 먼저 색인하세요.")
        return closing(db.connect(self.path))

    @_safe
    def sidebar(self, today: date) -> dict:
        from lecturehub.index import lectures

        with self._open() as connection:
            items = lectures.lecture_list(connection)
            courses = [{"id": r[0], "folder": r[1], "count": r[2]} for r in connection.execute(
                "SELECT c.id, c.folder_name, count(l.id) FROM Course c LEFT JOIN Lecture l ON l.course_id = c.id "
                "GROUP BY c.id ORDER BY c.rowid")]
            reviewable = {r[0] for r in connection.execute(
                "SELECT DISTINCT lecture_id FROM Transcript t WHERE EXISTS "
                "(SELECT 1 FROM TranscriptSegment s WHERE s.transcript_id = t.id)")}
        groups: list[dict] = []
        for item in items:
            item["reviewable"] = item["id"] in reviewable
            label = lectures.group_label(item["date"], today)
            if not groups or groups[-1]["label"] != label:
                groups.append({"label": label, "items": []})
            groups[-1]["items"].append(item)
        return {"courses": courses, "groups": groups}

    @_safe
    def lecture(self, lecture_id: str) -> dict:
        from lecturehub.index import lectures

        with self._open() as connection:
            detail = lectures.lecture_detail(connection, lecture_id)
            pointer = detail["in_use"]
            if pointer:
                detail["segments"] = lectures.segments(connection, pointer["transcript_id"])
                detail["media"] = lectures.media_for_transcript(connection, pointer["transcript_id"])
            elif detail["recordings"]:  # no transcript yet: the lecture's own recording can still be played
                first = detail["recordings"][0]
                detail["media"] = {"id": first["id"], "path": first["path"], "duration_ms": first["duration_ms"],
                                   "exists": first["exists"]}
        return {"lecture": detail}

    @_safe
    def transcript(self, transcript_id: str) -> dict:
        from lecturehub.index import lectures

        with self._open() as connection:
            return {"segments": lectures.segments(connection, transcript_id),
                    "media": lectures.media_for_transcript(connection, transcript_id)}

    @_safe
    def choose(self, lecture_id: str, transcript_id: str) -> dict:
        from lecturehub.index import lectures

        with self._open() as connection, connection:
            lectures.choose_in_use(connection, lecture_id, transcript_id, decided_by="user",
                                   reason="앱에서 사용자가 사용본으로 선택")
        return {}

    @_safe
    def search(self, query: str) -> dict:
        from lecturehub.index import lectures
        from lecturehub.index.search import search

        query = query.strip()
        if not query:
            return {"results": []}
        with self._open() as connection:
            ordinal = {item["id"]: item["n"] for item in lectures.lecture_list(connection)}
            results = [{
                "kind": r.source_kind, "lecture_id": r.lecture_id, "course": r.course, "date": r.date,
                "n": ordinal.get(r.lecture_id), "start_ms": r.start_ms,
                "engine": lectures.engine_label(r.engine) if r.engine else None,
                "text": r.text, "before": r.context_before, "after": r.context_after, "page": r.page_no,
                "no_media": r.no_media,
            } for r in search(connection, query, limit=40)]
            like = "%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
            for row in connection.execute(
                    "SELECT m.title, m.path, c.folder_name, mm.lecture_id, l.date, mm.page_from FROM Material m "
                    "JOIN Course c ON c.id = m.course_id LEFT JOIN MaterialMatch mm ON mm.material_id = m.id "
                    "LEFT JOIN Lecture l ON l.id = mm.lecture_id WHERE m.title LIKE ? ESCAPE '\\' LIMIT 10", (like,)):
                results.append({"kind": "material_title", "lecture_id": row[3], "course": row[2], "date": row[4],
                                "n": ordinal.get(row[3]), "start_ms": None, "engine": None, "text": row[0],
                                "before": "", "after": "", "page": row[5], "path": row[1], "no_media": True})
        return {"results": results}
