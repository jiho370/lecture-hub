"""Move a finished lecture's WAV files to the Recycle Bin (user decision 2026-09-29).

A recording session keeps two uncompressed copies: 1-minute segments written
during capture (crash safety) and the merged master WAV (~630 MB each per
110 minutes). They go to the Recycle Bin — never deleted outright — only when
all of these hold:

1. the compressed master (MP3/M4A) was verified by finalize (length within 100 ms);
2. its range is decided when it ran long (D-057), and its D-055 copy in 녹음본\\<과목>\\ exists
   (same sha256 as the recording that was copied);
3. the lecture has a *finished* transcript: CanonicalTranscript at stage C3
   (three engines merged → material check → context cleanup) with a final status.

Session metadata (session.json, stop.json, finalize_*.json) and the compressed
master stay. Nothing runs while a recording is in progress (the caller checks).
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from pathlib import Path

from lecturehub.core.events import EventStore

from .archive_copy import APP_ORIGINS, copied_path, range_hold

FINISHED_STAGE = "C3"
FINISHED_STATUS = ("done", "final", "approved")


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


FO_DELETE = 3
FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 0x4, 0x10, 0x40, 0x400
FOF_WANTNUKEWARNING = 0x4000  # overrides NOCONFIRMATION when an item would be deleted outright
RECYCLE_FLAGS = FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI | FOF_WANTNUKEWARNING


def _in_recycle_bin(paths: list[Path], entries=None) -> list[Path]:
    """The paths that are NOT found in their drive's Recycle Bin (by original path, case-insensitive)."""
    entries = entries or recycle_bin_entries
    missing, by_drive = [], {}
    for path in paths:
        anchor = path.anchor or Path.home().anchor
        if anchor not in by_drive:
            try:
                by_drive[anchor] = {str(e["original"]).casefold() for e in entries(Path(anchor))}
            except OSError:
                by_drive[anchor] = set()
        if str(path).casefold() not in by_drive[anchor]:
            missing.append(path)
    return missing


def to_recycle_bin(paths: list[Path], shell=None, entries=None) -> None:
    """Windows Recycle Bin (undo possible) via SHFileOperationW with FOF_ALLOWUNDO.

    Security review 2026-11-05: with NOCONFIRMATION alone, items that cannot be recycled (bigger
    than the bin, bin off, no bin on that volume, path too long) are deleted outright and 0 comes
    back. FOF_WANTNUKEWARNING makes Windows ask first, and afterwards every item must still be gone
    from its place *and* be in the Recycle Bin, or this raises instead of reporting success.
    ``shell``/``entries`` are test seams (SHFileOperationW, recycle_bin_entries)."""
    if os.name != "nt" and shell is None:
        raise OSError("휴지통 이동은 Windows에서만 지원합니다")
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]

    resolved = [Path(p).resolve() for p in paths]
    listing = "\0".join(str(p) for p in resolved) + "\0\0"
    operation = SHFILEOPSTRUCTW(None, FO_DELETE, listing, None, RECYCLE_FLAGS, False, None, None)
    result = (shell or ctypes.windll.shell32.SHFileOperationW)(ctypes.byref(operation))
    if result or operation.fAnyOperationsAborted:
        raise OSError(f"휴지통으로 옮기지 못했습니다(코드 {result})")
    left = [p for p in resolved if p.exists()]
    if left:
        raise OSError(f"휴지통으로 옮기지 못한 항목이 있습니다: {left[0].name} 외 {len(left) - 1}개")
    gone = _in_recycle_bin(resolved, entries)
    if gone:
        raise OSError(f"휴지통에서 찾을 수 없습니다(영구 삭제되었을 수 있음): {gone[0].name} 외 {len(gone) - 1}개")


def recycle_bin_entries(drive_root: Path | None = None) -> list[dict]:
    """This user's Recycle Bin items on a drive: {"original", "deleted_ms", "item", "info"} (newest first).

    Reads the ``$I…`` records in ``<drive>\\$Recycle.Bin\\<SID>`` (version 1 and 2); folders the user
    cannot read (other accounts) are skipped."""
    import struct

    base = Path(drive_root or Path.home().anchor) / "$Recycle.Bin"
    out = []
    for sid in (p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
        try:
            infos = [p for p in sid.iterdir() if p.name.startswith("$I")]
        except OSError:
            continue
        for info in infos:
            try:
                raw = info.read_bytes()
                version, _size, filetime = struct.unpack_from("<qqq", raw, 0)
                if version == 2:
                    length = struct.unpack_from("<i", raw, 24)[0]
                    original = raw[28:28 + length * 2].decode("utf-16-le").rstrip("\0")
                else:
                    original = raw[24:24 + 520].decode("utf-16-le").split("\0")[0]
            except (OSError, struct.error, UnicodeDecodeError):
                continue
            item = info.with_name("$R" + info.name[2:])
            if item.exists():
                out.append({"original": original, "deleted_ms": filetime // 10_000 - 11_644_473_600_000,
                            "item": item, "info": info})
    return sorted(out, key=lambda e: -e["deleted_ms"])


def from_recycle_bin(originals: list[Path], *, not_before_ms: int = 0, entries: list[dict] | None = None) -> list[Path]:
    """Put items back where they were (what Explorer's "복원" does): the newest Recycle Bin item for each
    original path, deleted at or after ``not_before_ms``. A path that exists again is left alone.
    Returns the paths restored."""
    import shutil

    entries = recycle_bin_entries() if entries is None else entries
    restored = []
    for original in originals:
        target = Path(original)
        if target.exists():
            continue
        found = next((e for e in entries if Path(e["original"]) == target and e["deleted_ms"] >= not_before_ms), None)
        if found is None:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(found["item"]), str(target))
        found["info"].unlink(missing_ok=True)
        restored.append(target)
    return restored


def _finished(connection, lecture_id: str) -> bool:
    marks = ",".join("?" * len(FINISHED_STATUS))
    return connection.execute(
        f"SELECT 1 FROM CanonicalTranscript WHERE lecture_id=? AND stage_reached=? AND status IN ({marks})",
        (lecture_id, FINISHED_STAGE, *FINISHED_STATUS)).fetchone() is not None


def candidates(connection: sqlite3.Connection) -> list[dict]:
    """Sessions whose WAV files may go to the Recycle Bin, with the reason each one is (not) ready."""
    out = []
    for media_id, path, lecture_id, sha in connection.execute(
            "SELECT id, path, lecture_id, sha256 FROM MediaAsset WHERE lecture_id IS NOT NULL AND is_master = 1 "
            "AND origin IN (?, ?)",
            APP_ORIGINS):
        master = Path(path)
        session = master.parent
        wavs = sorted(session.glob("segment_*.wav")) + sorted(session.glob("master_*.wav"))
        if not wavs:
            continue
        item = {"media_id": media_id, "session_dir": str(session), "wav": [str(p) for p in wavs],
                "bytes": sum(p.stat().st_size for p in wavs), "ready": False}
        reports = [json.loads(p.read_text(encoding="utf-8")) for p in session.glob("finalize_*.json")]
        if not any(r.get("verified") and Path(r.get("master", "")) == master for r in reports):
            item["reason"] = "압축 마스터 검증 기록 없음"
        elif (hold := range_hold(connection, media_id))[0]:
            item["reason"] = "녹음 범위(끝 지점) 결정 전"
        elif not (copy := copied_path(connection, media_id)) or not Path(copy).is_file() or (
                hold[1] == media_id and _sha256(Path(copy)) != sha):
            item["reason"] = "녹음본 복사본이 없거나 원본과 다름"
        elif not _finished(connection, lecture_id):
            item["reason"] = "완성 전사본(3엔진 통합 → 자료 검증 → 문맥 정리) 전"
        else:
            item.update(ready=True, reason="조건 충족")
        out.append(item)
    return out


def clean(connection: sqlite3.Connection, trash=to_recycle_bin) -> list[dict]:
    """Recycle the WAV files of ready sessions; the caller commits (events only)."""
    done = []
    for item in candidates(connection):
        if not item["ready"]:
            continue
        trash([Path(p) for p in item["wav"]])
        EventStore(connection).append("WAV_RECYCLED", "MediaAsset", item["media_id"],
                                      {"files": len(item["wav"]), "bytes": item["bytes"]})
        done.append(item)
    return done
