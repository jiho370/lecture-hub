"""Which build this is: the owner's full app or the public edition (release prep, 2026-11).

The public export writes ``edition.json`` next to this file and deletes the modules of the removed features
(assignment helper, MAI automation, live Q&A helper, the owner's 암기장 link). The window hides their buttons, so nothing calls a deleted
module. ``LECTUREHUB_EDITION=public`` (or ``full``) overrides the file for tests.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

MARKER = Path(__file__).with_name("edition.json")
PUBLIC_OFF = ("assignment", "mai", "qa", "memorizer", "gsr_prefs", "captions")  # features the public edition does not have (gsr_prefs: saved companions + room order)


def name() -> str:
    forced = (os.environ.get("LECTUREHUB_EDITION") or "").strip().lower()
    if forced in ("public", "full"):
        return forced
    try:
        return "public" if json.loads(MARKER.read_text(encoding="utf-8")).get("edition") == "public" else "full"
    except (OSError, ValueError, AttributeError):
        return "full"


def has(feature: str) -> bool:
    return not (name() == "public" and feature in PUBLIC_OFF)


def flags() -> dict[str, bool]:
    return {feature: has(feature) for feature in PUBLIC_OFF}
