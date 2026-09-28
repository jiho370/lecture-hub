"""Read-only source indexing into the existing Lecture Hub domain tables."""

from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
import time
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path, PureWindowsPath

from lecturehub.core.db import connect, init_db
from lecturehub.core.events import EventStore
from lecturehub.core.ids import new_ulid
from lecturehub.core.paths import database_path
from lecturehub.core.textio import read_text_any
from lecturehub.parsers import parse_file
from lecturehub.parsers.dedupe import sha256_file

from .matching import (
    LectureName,
    find_note_paths,
    material_ranges,
    parse_lecture_name,
    read_match_rows,
    row_matches_name,
)
from .media import MediaProbeError, probe_media
from .scanner import SourceFile, scan_sources

_KST = timezone(timedelta(hours=9))
_WEEKDAYS = {day: index for index, day in enumerate("월화수목금토일")}
_ABBR = {"수리학": "su", "저수지": "rw", "생환공": "sh", "그지계": "gj", "독일어": "de"}


@dataclass(frozen=True)
class IndexFailure:
    kind: str
    filename: str
    reason: str


@dataclass
class IndexReport:
    """Per-kind total includes duplicates; matched is independent of registration.

    For media/transcript, matched counts filenames resolved to a Lecture even
    when audio metadata prevents registration. indexed counts new rows only.
    For material, matched means a known course; for note, known lecture links.
    """
    root: str
    stats: dict[str, dict[str, int]] = field(default_factory=lambda: {
        kind: dict.fromkeys(("total", "indexed", "matched", "duplicate", "held"), 0)
        for kind in ("media", "transcript", "material", "note")
    })
    failures: list[IndexFailure] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    source_hashes: dict[str, str] = field(default_factory=dict)
    courses: int = 0
    schedules: int = 0
    material_matches: int = 0

    @property
    def recording_match_rate(self) -> float | None:
        stats = self.stats["media"]
        return stats["matched"] / stats["total"] if stats["total"] else None

    @property
    def transcript_match_rate(self) -> float | None:
        stats = self.stats["transcript"]
        return stats["matched"] / stats["total"] if stats["total"] else None

    def as_dict(self) -> dict:
        return asdict(self) | {
            "recording_match_rate": self.recording_match_rate,
            "transcript_match_rate": self.transcript_match_rate,
        }


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _insert(connection, table: str, values: dict) -> None:
    columns = ",".join(f'"{name}"' for name in values)
    connection.execute(
        f'INSERT INTO "{table}" ({columns}) VALUES ({",".join("?" for _ in values)})', tuple(values.values())
    )


def _evidence(connection, subject_type, subject_id, kind, detail, source="metadata", field_name=None) -> None:
    encoded = _json(detail)
    if connection.execute(
        "SELECT 1 FROM Evidence WHERE subject_type=? AND subject_id=? AND kind=? AND detail=?",
        (subject_type, subject_id, kind, encoded),
    ).fetchone():
        return
    _insert(connection, "Evidence", {
        "id": new_ulid(), "subject_type": subject_type, "subject_id": subject_id,
        "field": field_name, "kind": kind, "detail": encoded, "weight": None,
        "source": source, "created_at": time.time_ns() // 1_000_000,
    })


def _held(connection, report, source: SourceFile, reason: str, digest: str | None = None) -> None:
    report.stats[source.kind]["held"] += 1
    report.failures.append(IndexFailure(source.kind, source.path.name, reason))
    suggestion = _json({"reason": reason, "sha256": digest, "kind": source.kind})
    existing = connection.execute("SELECT id FROM IngestItem WHERE source_path=?", (str(source.path),)).fetchone()
    if not existing:
        item_id = new_ulid()
        _insert(connection, "IngestItem", {
            "id": item_id, "source_path": str(source.path), "suggestion": suggestion, "state": "held",
        })
        EventStore(connection).append("INGEST_DETECTED", "IngestItem", item_id, {"state": "held", "reason": reason})


def _registered(connection, source: SourceFile, subject_type: str, subject_id: str) -> None:
    """Resolve a prior technical hold after its evidence becomes sufficient."""
    item = connection.execute(
        "SELECT id,suggestion FROM IngestItem WHERE source_path=? AND state='held'", (str(source.path),),
    ).fetchone()
    if item:
        suggestion = json.loads(item["suggestion"])
        suggestion["resolution"] = {"registered_type": subject_type, "registered_id": subject_id,
                                    "decided_by": "index_evidence"}
        connection.execute("UPDATE IngestItem SET state='confirmed',suggestion=? WHERE id=?",
                           (_json(suggestion), item["id"]))
        EventStore(connection).append("INGEST_RESOLVED", "IngestItem", item["id"], suggestion["resolution"])


def _clock_ms(value: str) -> int:
    hour, minute = map(int, value.strip().split(":"))
    if not 0 <= hour < 24 or not 0 <= minute < 60:
        raise ValueError("invalid schedule time")
    return (hour * 60 + minute) * 60000


def _load_schedule(root: Path, connection, report) -> dict[str, str]:
    path = root / "시간표.csv"
    text = read_text_any(path)
    report.source_hashes[str(path.relative_to(root))] = sha256_file(path)
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or not {"폴더", "과목", "요일", "시작", "종료"}.issubset(rows[0]):
        raise ValueError("시간표.csv: required columns are 폴더,과목,요일,시작,종료")
    term_match = re.search(r"\d{2,4}-[12]", root.name)
    term = term_match[0] if term_match else root.name
    courses = {}
    for row in rows:
        folder = row["폴더"].strip()
        if not folder or Path(folder).name != folder or folder.startswith("_") or folder in {".", ".."}:
            raise ValueError("시간표.csv: invalid course folder")
        day = _WEEKDAYS.get(row["요일"].strip().removesuffix("요일"))
        start, end = _clock_ms(row["시작"]), _clock_ms(row["종료"])
        if day is None or end < start:
            raise ValueError("시간표.csv: invalid weekday or time range")
        if folder not in courses:
            found = connection.execute(
                "SELECT id FROM Course WHERE folder_name=? AND term=?", (folder, term),
            ).fetchall()
            if len(found) > 1:
                raise ValueError("시간표.csv: ambiguous existing Course rows")
            course_id = found[0][0] if found else new_ulid()
            if not found:
                _insert(connection, "Course", {
                    "id": course_id, "code": folder, "folder_name": folder,
                    "abbr": _ABBR.get(folder, folder), "term": term,
                })
            courses[folder] = course_id
        course_id = courses[folder]
        _evidence(connection, "Course", course_id, "timetable", {
            "name": row["과목"].strip(), "weekday": day, "start_ms": start, "end_ms": end,
        }, source="user")
        exists = connection.execute(
            "SELECT 1 FROM Schedule WHERE course_id=? AND weekday=? AND start=? AND end=?",
            (course_id, day, start, end),
        ).fetchone()
        if not exists:
            # Do not silently overwrite a user-edited conflicting schedule.
            conflict = connection.execute(
                "SELECT 1 FROM Schedule WHERE course_id=? AND weekday=? AND start=?", (course_id, day, start),
            ).fetchone()
            if conflict:
                report.failures.append(IndexFailure("schedule", "시간표.csv", "conflicting schedule requires confirmation"))
                continue
            _insert(connection, "Schedule", {"course_id": course_id, "weekday": day, "start": start, "end": end})
        report.schedules += 1
    report.courses = len(courses)
    return courses


def _lecture(connection, name: LectureName, course_id: str) -> str:
    candidates = connection.execute(
        "SELECT id,title FROM Lecture WHERE course_id=? AND date=?", (course_id, name.date),
    ).fetchall()
    found = [row for row in candidates if row["title"] == name.title or (
        (parsed := parse_lecture_name(row["title"] or "", name.folder)) and parsed.session_label == name.session_label
    )]
    if len(found) > 1:
        raise ValueError("ambiguous existing lecture")
    if found:
        return found[0][0]
    # Exact source labels retain identity; suffix 1 and '1교시' must never collapse.
    desired = int(name.session_label) if name.session_label.isdecimal() else 1
    used = {row[0] for row in connection.execute(
        "SELECT session_index FROM Lecture WHERE course_id=? AND date=?", (course_id, name.date),
    )}
    session_index = desired if desired not in used else max(used) + 1
    lecture_id = new_ulid()
    _insert(connection, "Lecture", {
        "id": lecture_id, "course_id": course_id, "date": name.date, "session_index": session_index,
        "title": name.title, "lecture_type": None,
    })
    _evidence(connection, "Lecture", lecture_id, "filename_keyword", {
        "title": name.title, "session_label": name.session_label,
        "session_index_policy": "stable identity ordinal, not inferred chronological order",
    }, source="heuristic")
    return lecture_id


def _move_records(root, report) -> dict:
    path = root / "녹음본" / "_이동기록.csv"
    if not path.is_file():
        return {}
    report.source_hashes[str(path.relative_to(root))] = sha256_file(path)
    result = {}
    for row in csv.DictReader(io.StringIO(read_text_any(path))):
        if row.get("이동후"):
            key = (row.get("과목", "").strip(), PureWindowsPath(row["이동후"]).name)
            result[key] = row
    return result


def _media_context(source, name, metadata, rows, moves):
    device = origin = recorded_start = None
    evidence = {}
    move = moves.get((source.folder, source.path.name))
    if move:
        if "소리 녹음" in move.get("원본", ""):
            device, origin = "laptop", "win_recorder"
        try:
            recorded_start = int(datetime.fromisoformat(move["녹음시작"]).replace(tzinfo=_KST).timestamp() * 1000)
        except (KeyError, ValueError):
            pass
        evidence["move_log"] = {key: move.get(key) for key in ("과목", "녹음시작", "녹음종료")}
    matches = [row for row in rows if row_matches_name(row, name)]
    partial = 0
    if len(matches) == 1:
        row = matches[0]
        description = row.clock + " " + row.evidence
        if "카톡" in description:
            device, origin = "phone", "kakao_phone"
        elif "다글로 원본" in description:
            device, origin = "phone", "daglo"
        elif "노트북 녹음" in description:
            device, origin = "laptop", "win_recorder"
        clocks = re.findall(r"\d{1,2}:\d{2}", row.clock)
        if recorded_start is None and clocks:
            index = 0
            if "·" in row.recording and name.session_label.isdecimal():
                index = (int(name.session_label) - 1) * 2
            if index < len(clocks):
                recorded_start = int(datetime.fromisoformat(name.date).replace(tzinfo=_KST).timestamp() * 1000)
                recorded_start += _clock_ms(clocks[index])
        partial = int("도중" in description)
        evidence["match_table"] = {"recording": row.recording, "clock": row.clock, "evidence": row.evidence}
    if recorded_start is None and metadata.recorded_start is not None:
        recorded_start = metadata.recorded_start
        evidence["creation_time_tag"] = recorded_start
    return device, origin, recorded_start, partial, evidence


def _source_digest(root, source, report):
    digest = sha256_file(source.path)
    report.source_hashes[str(source.path.relative_to(root))] = digest
    return digest


def _index_media(root, connection, report, source, name, lecture_id, rows, moves, ffprobe):
    digest = _source_digest(root, source, report)
    existing = connection.execute("SELECT id,lecture_id FROM MediaAsset WHERE sha256=?", (digest,)).fetchone()
    if existing:
        if existing["lecture_id"] != lecture_id:
            _held(connection, report, source, "same audio hash has a different lecture identity", digest)
            return
        report.stats["media"]["duplicate"] += 1
        _evidence(connection, "MediaAsset", existing["id"], "source_alias", {"path": str(source.path)})
        _registered(connection, source, "MediaAsset", existing["id"])
        return
    if connection.execute("SELECT 1 FROM MediaAsset WHERE path=?", (str(source.path),)).fetchone():
        _held(connection, report, source, "registered source bytes changed; original record preserved", digest)
        return
    metadata = probe_media(source.path, ffprobe)
    device, origin, recorded, partial, details = _media_context(source, name, metadata, rows, moves)
    if device is None or recorded is None:
        _held(connection, report, source, "recording device or start time is unconfirmed", digest)
        return
    if datetime.fromtimestamp(recorded / 1000, _KST).date().isoformat() != name.date:
        report.stats["media"]["matched"] -= 1
        _held(connection, report, source, "filename date conflicts with recording start evidence", digest)
        return
    media_id = new_ulid()
    _insert(connection, "MediaAsset", {
        "id": media_id, "lecture_id": lecture_id, "path": str(source.path), "sha256": digest,
        "duration_ms": metadata.duration_ms, "codec": metadata.codec, "sample_rate": metadata.sample_rate,
        "channels": metadata.channels, "bytes": source.path.stat().st_size, "origin": origin or "other",
        "device_type": device, "is_master": 1, "derived_from": None, "preset_id": None,
        "recorded_start": recorded, "partial": partial, "loudness_profile": "{}",
        "decided_by": "metadata", "confidence_class": "medium",
    })
    _evidence(connection, "MediaAsset", media_id, "source_metadata", details)
    _evidence(connection, "MediaAsset", media_id, "source_alias", {"path": str(source.path)})
    EventStore(connection).append("MEDIA_REGISTERED", "MediaAsset", media_id, {"lecture_id": lecture_id})
    _registered(connection, source, "MediaAsset", media_id)
    report.stats["media"]["indexed"] += 1


def _index_transcript(root, connection, report, source, lecture_id):
    digest = _source_digest(root, source, report)
    existing = connection.execute("SELECT id,lecture_id FROM Transcript WHERE sha256=?", (digest,)).fetchone()
    if existing:
        if existing["lecture_id"] != lecture_id:
            _held(connection, report, source, "same transcript hash has a different lecture identity", digest)
            return
        report.stats["transcript"]["duplicate"] += 1
        _evidence(connection, "Transcript", existing["id"], "source_alias", {"path": str(source.path)})
        report.warnings.append(f"duplicate transcript bytes: {source.path.name}")
        _registered(connection, source, "Transcript", existing["id"])
        return
    if connection.execute("SELECT 1 FROM Transcript WHERE source_file=?", (str(source.path),)).fetchone():
        _held(connection, report, source, "registered transcript bytes changed; original record preserved", digest)
        return
    parsed = parse_file(source.path)
    if parsed.engine == "unknown":
        _held(connection, report, source, "transcript engine is unknown", digest)
        return
    media = connection.execute("SELECT id FROM MediaAsset WHERE lecture_id=? AND is_master=1", (lecture_id,)).fetchall()
    if len(media) != 1:
        _held(connection, report, source, "original audio is missing or ambiguous", digest)
        return
    transcript_id = new_ulid()
    role = "content" if parsed.engine == "mai" else "timeline" if parsed.engine == "gemini_transcribe" else "reference"
    _insert(connection, "Transcript", {
        "id": transcript_id, "lecture_id": lecture_id, "media_id": media[0][0], "engine": parsed.engine,
        "engine_version": None, "role": role, "role_decided_by": "policy", "chunk_plan_id": None,
        "status": "done", "source_file": str(source.path), "sha256": digest,
    })
    for sequence, segment in enumerate(parsed.segments):
        _insert(connection, "TranscriptSegment", {
            "transcript_id": transcript_id, "seq": sequence, "start_ms": segment.start_ms,
            "end_ms": segment.end_ms, "speaker": segment.speaker, "text": segment.text, "chunk_index": 0,
        })
    _evidence(connection, "Transcript", transcript_id, "import_policy", {
        "role": role, "label": "default policy, not a measured recommendation",
        "chunk_index": "0 denotes the imported file; original chunk boundaries unavailable",
    }, source="heuristic")
    _evidence(connection, "Transcript", transcript_id, "source_alias", {"path": str(source.path)})
    EventStore(connection).append("TRANSCRIPT_IMPORTED", "Transcript", transcript_id, {"lecture_id": lecture_id})
    _registered(connection, source, "Transcript", transcript_id)
    report.stats["transcript"]["indexed"] += 1


def _index_material(root, connection, report, source, course_id):
    digest = _source_digest(root, source, report)
    existing = connection.execute("SELECT id,course_id FROM Material WHERE sha256=?", (digest,)).fetchone()
    if existing:
        if existing["course_id"] != course_id:
            _held(connection, report, source, "same material hash belongs to another course", digest)
            return None
        report.stats["material"]["duplicate"] += 1
        _evidence(connection, "Material", existing["id"], "source_alias", {"path": str(source.path)})
        _registered(connection, source, "Material", existing["id"])
        return existing["id"]
    if connection.execute("SELECT 1 FROM Material WHERE path=?", (str(source.path),)).fetchone():
        _held(connection, report, source, "registered material bytes changed; source review required", digest)
        return None
    material_id = new_ulid()
    _insert(connection, "Material", {
        "id": material_id, "course_id": course_id, "path": str(source.path), "sha256": digest,
        "kind": source.path.suffix.lower().lstrip("."), "title": source.path.stem,
        "etl_file_id": None, "etl_uploaded_at": None, "etl_module": None, "page_count": 0,
    })
    _evidence(connection, "Material", material_id, "import_policy", {"page_count": "0 = not yet extracted"})
    _evidence(connection, "Material", material_id, "source_alias", {"path": str(source.path)})
    EventStore(connection).append("MATERIAL_REGISTERED", "Material", material_id, {"course_id": course_id})
    _registered(connection, source, "Material", material_id)
    report.stats["material"]["indexed"] += 1
    return material_id


def _note_dates(path: Path, year: int) -> list[str]:
    full = re.search(r"(?<!\d)(\d{2}|\d{4})[.-](\d{1,2})[.-](\d{1,2})(?!\d)", path.stem)
    if full:
        numbers = [tuple(map(int, full.groups()))]
    else:
        short = re.search(r"(?<!\d)(\d{1,2})\.(\d{1,2})(?!\d)", path.stem)
        compact = re.search(r"_(\d{2})(\d{2})(?:-(\d{2})(\d{2}))?(?:_|$)", path.stem)
        numbers = [(year, int(short[1]), int(short[2]))] if short else []
        if compact:
            numbers = [(year, int(compact[1]), int(compact[2]))]
            if compact[3]:
                numbers.append((year, int(compact[3]), int(compact[4])))
    result = []
    for y, month, day in numbers:
        try:
            result.append(date(y + 2000 if y < 100 else y, month, day).isoformat())
        except ValueError:
            pass
    return result


def _index_note(root, connection, report, source, lecture_ids):
    digest = _source_digest(root, source, report)
    if not lecture_ids:
        _held(connection, report, source, "note lecture is unconfirmed", digest)
        return
    existing = connection.execute(
        "SELECT id,lecture_ids FROM StudyArtifact WHERE json_extract(inputs,'$.source_sha256')=?", (digest,),
    ).fetchone()
    if existing:
        if set(json.loads(existing["lecture_ids"])) != set(lecture_ids):
            _held(connection, report, source, "same note hash has different lecture links", digest)
            return
        report.stats["note"]["duplicate"] += 1
        _registered(connection, source, "StudyArtifact", existing["id"])
        return
    if connection.execute("SELECT 1 FROM StudyArtifact WHERE path=?", (str(source.path),)).fetchone():
        _held(connection, report, source, "registered note bytes changed; version review required", digest)
        return
    artifact_id = new_ulid()
    _insert(connection, "StudyArtifact", {
        "id": artifact_id, "lecture_ids": _json(sorted(lecture_ids)), "path": str(source.path),
        "kind": "note", "version": 1, "parent_version": None, "build_script_path": None,
        "mode": "new", "inputs": _json({"source_sha256": digest}), "created_by": "import",
        "qa_status": "unverified",
    })
    EventStore(connection).append("STUDY_ARTIFACT_INDEXED", "StudyArtifact", artifact_id, {"lecture_ids": sorted(lecture_ids)})
    _registered(connection, source, "StudyArtifact", artifact_id)
    report.stats["note"]["indexed"] += 1


def _run_index(root, connection, ffprobe):
    report = IndexReport(str(root))
    courses = _load_schedule(root, connection, report)
    sources = scan_sources(root, list(courses))
    matching_path = root / "강의자료_매칭.md"
    rows = []
    if matching_path.is_file():
        match_text = read_text_any(matching_path)
        rows = read_match_rows(match_text)
        if re.search(r"(?:앞으로|매주)[^\n]*(?:휴강|대체|시간변경)", match_text):
            report.warnings.append("강의자료_매칭.md: recurring schedule change needs a confirmed date range")
        report.source_hashes[str(matching_path.relative_to(root))] = sha256_file(matching_path)
    moves = _move_records(root, report)
    names: dict[Path, LectureName] = {}
    lecture_ids: dict[Path, str] = {}
    named_lectures: dict[str, tuple[LectureName, str]] = {}
    for source in sources:
        report.stats[source.kind]["total"] += 1
        if source.kind not in {"media", "transcript"}:
            continue
        name = parse_lecture_name(source.path.name, source.folder)
        if name and source.folder in courses:
            names[source.path] = name
            lecture_id = _lecture(connection, name, courses[source.folder])
            lecture_ids[source.path] = lecture_id
            named_lectures[lecture_id] = (name, lecture_id)
            report.stats[source.kind]["matched"] += 1

    materials: dict[Path, str] = {}
    for kind in ("media", "transcript", "material"):
        for source in (item for item in sources if item.kind == kind):
            try:
                if kind in {"media", "transcript"} and source.path not in lecture_ids:
                    _held(connection, report, source, "filename course/date/session is unconfirmed",
                          _source_digest(root, source, report))
                elif kind == "media":
                    _index_media(root, connection, report, source, names[source.path], lecture_ids[source.path],
                                 rows, moves, ffprobe)
                elif kind == "transcript":
                    _index_transcript(root, connection, report, source, lecture_ids[source.path])
                else:
                    report.stats[kind]["matched"] += 1
                    material_id = _index_material(root, connection, report, source, courses[source.folder])
                    if material_id:
                        materials[source.path] = material_id
            except (OSError, ValueError, MediaProbeError) as exc:
                # File contents and exception strings can contain private text; report a class/code only.
                reason = str(exc) if isinstance(exc, MediaProbeError) else f"source read/parse failed ({type(exc).__name__})"
                _held(connection, report, source, reason)

    note_links: dict[Path, set[str]] = defaultdict(set)
    previous_notes: dict[str, list[Path]] = {}
    for row in rows:
        candidates = [item for item in named_lectures.values() if row_matches_name(row, item[0])]
        if not candidates:
            report.failures.append(IndexFailure("material_match", "강의자료_매칭.md",
                                                "recording label has no confirmed lecture"))
        for name, lecture_id in candidates:
            course_notes = [s.path for s in sources if s.kind == "note" and s.folder == name.folder]
            linked = find_note_paths(row.note, course_notes)
            if not linked and "위와 같은 노트" in row.note:
                linked = previous_notes.get(name.folder, [])
            if linked:
                previous_notes[name.folder] = linked
            for path in linked:
                note_links[path].add(lecture_id)
            course_materials = [p for p in materials if p.parent == root / name.folder]
            ranges = material_ranges(row.material, course_materials)
            for path, first, last in ranges:
                material_id = materials[path]
                if not connection.execute(
                    "SELECT 1 FROM MaterialMatch WHERE lecture_id=? AND material_id=? AND page_from=? AND page_to=?",
                    (lecture_id, material_id, first, last),
                ).fetchone():
                    _insert(connection, "MaterialMatch", {
                        "lecture_id": lecture_id, "material_id": material_id, "page_from": first, "page_to": last,
                        "confidence_class": {"◎": "high", "○": "medium", "△": "low"}.get(row.confidence, "none"),
                        "decided_by": "user",
                    })
                    _evidence(connection, "Lecture", lecture_id, "material_match_seed", {
                        "source": "강의자료_매칭.md", "material_id": material_id,
                        "page_from": first, "page_to": last, "evidence": row.evidence,
                    }, source="user")
                report.material_matches += 1
            if not ranges and "자료 없음" not in row.material:
                report.failures.append(IndexFailure("material_match", "강의자료_매칭.md",
                                                    "material file or explicit page range needs confirmation"))

    year_match = re.search(r"(\d{2,4})-[12]", root.name)
    year = int(year_match[1]) if year_match else None
    if year is not None and year < 100:
        year += 2000
    for source in (item for item in sources if item.kind == "note"):
        links = note_links[source.path]
        if not links and year is not None:
            for lecture_date in _note_dates(source.path, year):
                found = connection.execute(
                    "SELECT id,title FROM Lecture WHERE course_id=? AND date=?", (courses[source.folder], lecture_date),
                ).fetchall()
                period = re.search(r"(\d+교시)", source.path.name)
                if period:
                    found = [row for row in found if period[1] in (row["title"] or "")]
                if not found and not period:
                    day = date.fromisoformat(lecture_date)
                    name = parse_lecture_name(f"{day.year % 100}.{day.month}.{day.day} {source.folder}", source.folder)
                    found = [{"id": _lecture(connection, name, courses[source.folder])}]
                links.update(row["id"] for row in found)
        if links:
            report.stats["note"]["matched"] += 1
        try:
            _index_note(root, connection, report, source, links)
        except (OSError, ValueError) as exc:
            _held(connection, report, source, f"source read failed ({type(exc).__name__})")
    return report


def index_root(root: str | Path, connection: sqlite3.Connection | None = None, *, ffprobe: str | None = None) -> IndexReport:
    """Index an existing semester; only the application database is written.

    An explicit connection must be idle and is committed on success. Unknown
    metadata and ambiguous source links remain held IngestItems. ``indexed``
    counts new registrations, while ``matched`` counts resolved source labels.
    """
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError("semester root must be an existing directory")
    app_path = root / "_lecturehub"
    if app_path.is_symlink() or (app_path.exists() and app_path.resolve() != app_path):
        raise ValueError("_lecturehub must not be a symlink or junction")
    if not app_path.resolve().is_relative_to(root):
        raise ValueError("_lecturehub must remain inside the semester root")
    destination = database_path(root)
    if destination.is_symlink() or destination.resolve() != destination:
        raise ValueError("database path must not be a symlink or junction")
    owned = connection is None
    if owned:
        init_db(destination)
        connection = connect(destination)
    assert connection is not None
    if connection.in_transaction:
        if owned:
            connection.close()
        raise ValueError("index_root requires an idle database connection")
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            return _run_index(root, connection, ffprobe)
    finally:
        if owned:
            connection.close()
