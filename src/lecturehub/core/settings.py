"""Per-user app settings and the data-folder resolver (release prep, 2026-11).

The data folder ("학기 폴더") used to be a literal path in five modules. Now there is one answer:
``LECTUREHUB_ROOT`` (environment) first, then ``data_root`` in ``%APPDATA%\\LectureHub\\settings.json``,
else ``None`` — callers show "setup needed" instead of guessing a folder.

Settings live outside the data folder so a new install never writes into someone else's library.
Keep this module free of sqlite3 / index imports (D-050: the recorder imports it).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ENV_ROOT = "LECTUREHUB_ROOT"
ENV_SETTINGS = "LECTUREHUB_SETTINGS"
NEEDS_SETUP = "학기 폴더가 아직 정해지지 않았습니다. 앱의 첫 실행 설정에서 고르거나 --root 로 지정하세요."


class NeedsSetup(RuntimeError):
    """No data folder is configured yet."""


def settings_path() -> Path:
    override = os.environ.get(ENV_SETTINGS)
    if override:
        return Path(override)
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / "LectureHub" / "settings.json"


def load() -> dict:
    """The settings dict; a missing or unreadable file is an empty dict (never raises)."""
    try:
        data = json.loads(settings_path().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(patch: dict) -> dict:
    """Merge ``patch`` into the settings file (atomic replace) and return the result.

    A ``None`` value removes the key.
    """
    data = load()
    for key, value in patch.items():
        if value is None:
            data.pop(key, None)
        else:
            data[key] = value
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.part")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)
    return data


def get(key: str, default=None):
    return load().get(key, default)


def data_root() -> Path | None:
    """The configured data folder, or ``None`` when setup has not happened."""
    value = os.environ.get(ENV_ROOT) or load().get("data_root")
    return Path(value).expanduser() if value else None


def parking_root() -> Path:
    """An app-private folder used only while no data folder is configured (keeps callers from writing to CWD)."""
    return settings_path().parent / "unconfigured"


def require_root(explicit: Path | str | None = None) -> Path:
    """``explicit`` if given, else the configured folder; raises :class:`NeedsSetup` when neither exists."""
    if explicit:
        return Path(explicit)
    root = data_root()
    if root is None:
        raise NeedsSetup(NEEDS_SETUP)
    return root


def root_option_callback(value: Path | None) -> Path:
    """Typer callback for every ``--root`` option: fills in the configured folder or fails clearly."""
    try:
        return require_root(value)
    except NeedsSetup as exc:
        import typer

        raise typer.BadParameter(str(exc)) from exc


def legacy_note_folders() -> frozenset[str]:
    """Extra folder names (spaces ignored) that older semesters used for lecture notes; read as 정리본.

    ``legacy_note_folders`` in settings.json, e.g. ``["수업정리html"]``. Empty on a new install.
    """
    names = load().get("legacy_note_folders") or []
    return frozenset(str(n).replace(" ", "") for n in names if str(n).strip()) if isinstance(names, list) else frozenset()


LABS = {"gsr": "그스룸 예약", "memorizer": "독일어 암기장", "clova": "Clova 가져오기"}  # optional features, off until switched on


def labs() -> dict[str, bool]:
    """Which optional features are on. A new install has them all off; the owner's settings.json turns them on."""
    stored = load().get("labs")
    stored = stored if isinstance(stored, dict) else {}
    return {name: bool(stored.get(name, False)) for name in LABS}


def set_lab(name: str, on: bool) -> dict[str, bool]:
    if name not in LABS:
        raise KeyError(name)
    current = labs()
    current[name] = bool(on)
    save({"labs": current})
    return current


def gsr_companions() -> list[list[str]]:
    """``[[name, student_no], ...]`` the owner typed in settings (kept on this PC only, never in the code)."""
    rows = (load().get("gsr") or {}).get("companions") if isinstance(load().get("gsr"), dict) else None
    out = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, (list, tuple)) and len(row) == 2 and str(row[0]).strip() and str(row[1]).strip().isdigit():
            out.append([str(row[0]).strip(), str(row[1]).strip()])
    return out


def parse_companions(text: str) -> list[list[str]]:
    """Lines like ``이름 20xx12345`` or ``이름,20xx12345`` → rows. Raises ValueError naming the bad line."""
    rows = []
    for number, line in enumerate((text or "").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        parts = [p for p in line.replace(",", " ").replace("\t", " ").split(" ") if p]
        if len(parts) < 2 or not parts[-1].isdigit() or not 6 <= len(parts[-1]) <= 12:
            raise ValueError(f"{number}번째 줄: '이름 학번' 모양으로 적어 주세요")
        rows.append([" ".join(parts[:-1]), parts[-1]])
    if len(rows) > 8:
        raise ValueError("동반 이용자는 8명까지 넣을 수 있습니다")
    return rows


def set_gsr_companions(text: str) -> list[list[str]]:
    rows = parse_companions(text)
    gsr = load().get("gsr")
    gsr = dict(gsr) if isinstance(gsr, dict) else {}
    gsr["companions"] = rows
    save({"gsr": gsr})
    return rows
