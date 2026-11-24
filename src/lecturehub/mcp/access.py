"""The one gate of the AI app link (D-072): which courses an AI app may read, decided fresh on every tool call.

A course is visible only when BOTH hold, read again for each call so that turning either off applies at once:
- the master switch ``ai_link.enabled`` in settings.json (``core.settings.ai_link``, off on a new install), and
- a per-course consent for provider ``ai_app_link`` in ``<root>/_lecturehub/consent.json``, stored by the app's
  native confirmation dialog only (``ui/app.py`` ``ai_link_allow``). There is no standing all-courses consent for
  this provider (``consent.PER_COURSE_ONLY``).

The course key is ``Course.folder_name``, as for the other providers. "미분류" and blank names are never courses
(``consent.named``). Items without a course are never visible. Nothing here writes: a broken consent.json reads as
"no consent" without the copy ``transcription.store.read_json`` would leave next to it.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from lecturehub.core import settings
from lecturehub.transcription.consent import ConsentStore, named

PROVIDER = "ai_app_link"
OFF = ("Lecture Hub의 AI 앱 연결이 꺼져 있습니다. Lecture Hub 앱의 설정 → 'AI 앱 연결'에서 켜고, "
       "보여 줄 과목을 고르세요.")
NO_ROOT = "Lecture Hub의 학기 폴더가 아직 정해지지 않았습니다. Lecture Hub 앱에서 첫 설정을 마쳐 주세요."
NO_DATABASE = "Lecture Hub의 수업 목록이 아직 없습니다. Lecture Hub 앱을 한 번 열어 수업 목록을 만들어 주세요."
# One answer for "does not exist" and "exists in a course that is not allowed": the reply never confirms existence.
NOT_FOUND = "찾을 수 없습니다. 없는 항목이거나, Lecture Hub 앱에서 AI 앱 연결을 허용하지 않은 과목입니다."


class Refused(Exception):
    """The call cannot be answered (switch off, no data folder, nothing to read); ``str()`` is the user message."""


class _ReadOnlyConsent(ConsentStore):
    """ConsentStore's rules over a read that never writes (no .corrupt copy, no repair)."""

    def entries(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}


def enabled() -> bool:
    return settings.ai_link()["enabled"]


def data_root() -> Path:
    """The data folder of this install; raises Refused when the switch is off or no folder is set up."""
    if not enabled():
        raise Refused(OFF)
    root = settings.data_root()
    if root is None:
        raise Refused(NO_ROOT)
    return root


def consent_path(root: Path) -> Path:
    return Path(root) / "_lecturehub" / "consent.json"


def course_allowed(root: Path, folder_name: str | None) -> bool:
    """One course by its folder name. False for blank, "미분류" and every course while the switch is off."""
    return enabled() and named(folder_name) and _ReadOnlyConsent(consent_path(root)).granted(PROVIDER, folder_name)


@dataclass(frozen=True)
class Gate:
    """What one tool call may see. Built per call by ``open_gate``; handlers never decide visibility themselves."""

    root: Path
    courses: dict[str, str]  # allowed Course.id -> folder_name

    def allows(self, course_id: str | None) -> bool:
        return course_id is not None and course_id in self.courses

    def name(self, course_id: str) -> str:
        return self.courses[course_id]

    def course_id(self, name: str | None) -> str | None:
        """An allowed course by the name an AI app typed (spaces ignored), else None (not found or not allowed)."""
        wanted = "".join(str(name or "").split())
        if not wanted:
            return None
        return next((cid for cid, folder in self.courses.items() if "".join(folder.split()) == wanted), None)

    def ids(self) -> tuple[str, ...]:
        return tuple(sorted(self.courses))


def open_gate(connection: sqlite3.Connection, root: Path) -> Gate:
    """Read the switch and consent.json now and keep only the allowed courses of this database."""
    if not enabled():
        raise Refused(OFF)
    store = _ReadOnlyConsent(consent_path(root))
    allowed = {row[0]: row[1] for row in connection.execute("SELECT id, folder_name FROM Course")
               if named(row[1]) and store.granted(PROVIDER, row[1])}
    return Gate(Path(root), allowed)
