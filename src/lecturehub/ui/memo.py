"""독일어 암기장(german-memorizer) inside the app (cloud loop 2026-11-05, user pick "암기장을 앱 안에 넣기").

The memorizer page holds textbook sentences, so it is never copied into this repository (AGENTS §2.3):
the user picks the built page (e.g. ``C:\\dev\\german-memorizer\\local.html``) and the app opens it in its
own window. The app runs WebView2 with ``private_mode=True``, so the page's localStorage is gone after
the app closes; the page therefore saves its progress through ``window.pywebview.api.mem_load/mem_save``
into ``_lecturehub\\memo\\progress.json`` (atomic replace, previous version kept as ``progress.bak.json``).
The page merges what it loads with its own ``merge()`` rules; this module only stores what it is given.
Only files under ``_lecturehub\\memo\\`` are written. No DB, no index import.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
from datetime import datetime
from pathlib import Path

from lecturehub.core.textio import EncodingSuspectError, read_text_any

MAX_BYTES = 20 * 1024 * 1024  # a year of reviews is well under 1 MB; anything this big is not progress
PAGE_SUFFIXES = (".html", ".htm")
_WRITE_LOCK = threading.Lock()  # pywebview runs each JS call on its own thread: one write at a time


def _clean_path(raw) -> str:
    text = str(raw or "").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":  # pasted from Explorer "Copy as path"
        text = text[1:-1].strip()
    return text


def _valid_progress(data) -> bool:
    return isinstance(data, dict) and data.get("v") == 1 and isinstance(data.get("c"), dict)


class MemoStore:
    def __init__(self, root, clock=lambda: datetime.now().astimezone()):
        self.root = Path(root)
        self.clock = clock
        self.folder = self.root / "_lecturehub" / "memo"
        self.settings_path = self.folder / "settings.json"
        self.progress_path = self.folder / "progress.json"
        self.backup_path = self.folder / "progress.bak.json"

    # ---------- settings: which page, which course
    def settings(self) -> dict:
        try:
            data = json.loads(read_text_any(self.settings_path))
        except (FileNotFoundError, ValueError, EncodingSuspectError, OSError):
            data = {}
        data = data if isinstance(data, dict) else {}
        course = data.get("course")  # None: never chosen (guess from the folder names); "": chosen "연결 안 함"
        return {"path": str(data.get("path") or ""), "course": None if course is None else str(course)}

    def _write_settings(self, values: dict) -> None:
        with _WRITE_LOCK:
                self._atomic_write(self.settings_path, json.dumps(values, ensure_ascii=False, indent=1), keep_backup=False)

    def set_path(self, raw) -> dict:
        text = _clean_path(raw)
        if not text:
            return {"ok": False, "error": "파일 경로가 비어 있습니다."}
        page = Path(text).expanduser()
        if not page.is_absolute():
            return {"ok": False, "error": "전체 경로를 넣어 주세요 (예: C:\\dev\\german-memorizer\\local.html)."}
        if page.suffix.lower() not in PAGE_SUFFIXES:
            return {"ok": False, "error": f"암기장은 .html 파일입니다. 고른 파일: {page.name}"}
        if not page.is_file():
            return {"ok": False, "error": f"파일이 없습니다: {page}"}
        values = self.settings()
        values["path"] = str(page)
        self._write_settings(values)
        return {"ok": True, **self.status()}

    def set_course(self, course) -> dict:
        values = self.settings()
        values["course"] = str(course or "").strip()
        self._write_settings(values)
        return {"ok": True, **self.status()}

    def guess_course(self, folders) -> str:
        """The course the page belongs to: the saved one, else the only folder whose name says 독일어."""
        saved = self.settings()["course"]
        if saved is not None:
            return saved
        hits = [f for f in folders or [] if "독일어" in str(f)]
        return hits[0] if len(hits) == 1 else ""

    # ---------- what the panel shows
    def status(self) -> dict:
        values = self.settings()
        path = values["path"]
        info = {"ok": True, "path": path, "course": values["course"] or "", "store": str(self.progress_path),
                "saved": self._saved_summary()}
        if not path:
            info.update(state="unset", message="암기장 파일을 아직 고르지 않았습니다.",
                        hint="german-memorizer 폴더에서 python build.py를 실행하면 생기는 local.html을 "
                             "[파일 고르기]로 지정하세요.")
        elif not Path(path).is_file():
            info.update(state="missing", message=f"지정한 암기장 파일이 없습니다: {path}",
                        hint="파일을 옮기거나 지웠다면 [파일 고르기]로 다시 지정하세요. "
                             "german-memorizer 폴더에서 python build.py를 다시 실행하면 같은 자리에 생깁니다.")
        else:
            info.update(state="ready", message="", hint="")
        return info

    def _saved_summary(self):
        try:
            data = json.loads(read_text_any(self.progress_path))
        except FileNotFoundError:
            return None
        except (ValueError, EncodingSuspectError, OSError):
            return {"broken": True}
        if not _valid_progress(data):
            return {"broken": True}
        cards = data["c"]
        seen = sum(1 for c in cards.values() if isinstance(c, dict) and (c.get("seen") or 0) > 0)
        return {"cards": len(cards), "seen": seen, "at": int(self.progress_path.stat().st_mtime * 1000)}

    # ---------- the page's storage (window.pywebview.api.mem_load / mem_save)
    def load(self) -> dict:
        """Saved progress, or ``data: None`` the first time. A broken file is never overwritten silently:
        the previous version is used (and the broken one copied aside); with no usable version the page
        is told it cannot save here."""
        try:
            data = json.loads(read_text_any(self.progress_path))
            if _valid_progress(data):
                return {"ok": True, "data": data}
            problem = "형식이 다릅니다"
        except FileNotFoundError:
            if not self.backup_path.exists():
                return {"ok": True, "data": None}
            problem = "파일이 없습니다"
        except (ValueError, EncodingSuspectError, OSError) as exc:
            problem = str(exc) or "읽을 수 없습니다"
        try:
            backup = json.loads(read_text_any(self.backup_path))
        except (FileNotFoundError, ValueError, EncodingSuspectError, OSError):
            backup = None
        if self.progress_path.exists():
            aside = self.folder / f"progress.broken-{self.clock():%Y%m%d-%H%M%S}.json"
            try:
                shutil.copy2(self.progress_path, aside)
            except OSError:
                pass
        if _valid_progress(backup):
            return {"ok": True, "data": backup, "recovered": True,
                    "note": f"기록 파일({problem})을 읽지 못해 이전 판으로 이어 갑니다."}
        return {"ok": False, "error": f"암기장 기록 파일을 읽지 못했습니다({problem}): {self.progress_path}. "
                                      "기록을 지키려고 이 파일에 저장하지 않습니다."}

    def save(self, data) -> dict:
        if isinstance(data, str):
            try:
                data = json.loads(data)
            except ValueError:
                return {"ok": False, "error": "암기장 기록 형식이 아닙니다."}
        if not _valid_progress(data):
            return {"ok": False, "error": "암기장 기록 형식이 아닙니다(v:1이 아님)."}
        text = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        if len(text.encode("utf-8")) > MAX_BYTES:
            return {"ok": False, "error": "암기장 기록이 너무 큽니다."}
        try:
            with _WRITE_LOCK:
                self._atomic_write(self.progress_path, text, keep_backup=True)
        except OSError as exc:
            return {"ok": False, "error": f"암기장 기록을 저장하지 못했습니다: {exc}"}
        return {"ok": True}

    def _atomic_write(self, path: Path, text: str, *, keep_backup: bool) -> None:
        """temp file → fsync → replace; with keep_backup the version being replaced becomes *.bak.json."""
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        if keep_backup and path.exists():
            try:
                if _valid_progress(json.loads(read_text_any(path))):  # never let a broken file replace a good backup
                    bak_tmp = self.backup_path.with_name(self.backup_path.name + ".tmp")
                    shutil.copy2(path, bak_tmp)
                    os.replace(bak_tmp, self.backup_path)
            except (ValueError, EncodingSuspectError):
                pass
        os.replace(tmp, path)


class MemoBridge:
    """``js_api`` of the memorizer window: only the page's storage, nothing of the recorder or library."""

    def __init__(self, store: MemoStore):
        self._store = store

    def mem_load(self):
        return self._store.load()

    def mem_save(self, data):
        return self._store.save(data)
