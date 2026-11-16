"""Two things that make a recording silently worthless on someone else's PC (release review 2026-11-16).

- **Windows microphone privacy**: with "let desktop apps access your microphone" off, the device still opens and
  delivers pure silence. The sound check then read "almost no input — normal in a quiet room". ``microphone_access``
  reads the same switches Windows Settings shows, so the app can say what is wrong and where to turn it on.
- **Disk space**: uncompressed audio is written while recording (about 5.8 MB a minute at 48 kHz mono) and the
  MP3 is made at the end. A full disk used to be noticed only after the fact. ``disk_space`` says before the
  start how many hours fit, and the recorder warns while it runs low.

Neither ever refuses a recording (D-050): the registry can be read wrongly on some editions of Windows and a
drive can report odd numbers; a wrong "no" here would be worse than a warning.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

SETTINGS_URI = "ms-settings:privacy-microphone"
_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"
BYTES_PER_HOUR = 48000 * 2 * 3600          # segments: 16-bit mono at 48 kHz (the common device rate)
WARN_BELOW_HOURS = 3.0                      # say so before the start
LOW_BELOW_BYTES = 500 * 1024 * 1024         # while recording: about 85 minutes of audio left


def microphone_access(read=None) -> dict:
    """``{"allowed": True|False|None, "blocked_by": "device"|"user"|"desktop_apps"|None}``.

    ``None`` means it could not be told (not Windows, or the keys are not there). ``read(hive, key)`` returns the
    ``Value`` string ("Allow"/"Deny") or ``None``; it is a test seam.
    """
    if os.name != "nt" and read is None:
        return {"allowed": None, "blocked_by": None}
    read = read or _read
    checks = (("device", "HKLM", _KEY), ("user", "HKCU", _KEY), ("desktop_apps", "HKCU", _KEY + r"\NonPackaged"))
    seen = False
    for name, hive, key in checks:
        value = read(hive, key)
        if value is None:
            continue
        seen = True
        if str(value).strip().lower() == "deny":
            return {"allowed": False, "blocked_by": name}
    return {"allowed": True if seen else None, "blocked_by": None}


def _read(hive: str, key: str) -> str | None:
    import winreg

    root = winreg.HKEY_LOCAL_MACHINE if hive == "HKLM" else winreg.HKEY_CURRENT_USER
    try:
        with winreg.OpenKey(root, key) as handle:
            value, _kind = winreg.QueryValueEx(handle, "Value")
    except OSError:
        return None
    return str(value) if value else None


BLOCKED_TEXT = {
    "device": "이 PC에서 마이크 접근이 꺼져 있습니다(Windows 설정 > 개인 정보 및 보안 > 마이크 > 마이크 액세스).",
    "user": "Windows 설정에서 앱의 마이크 접근이 꺼져 있습니다(개인 정보 및 보안 > 마이크 > 앱에서 마이크에 액세스하도록 허용).",
    "desktop_apps": "Windows 설정에서 데스크톱 앱의 마이크 접근이 꺼져 있습니다(개인 정보 및 보안 > 마이크 > 데스크톱 앱이 마이크에 액세스하도록 허용).",
}


def disk_space(folder: Path, usage=shutil.disk_usage) -> dict:
    """Free space where recordings go: ``{"free_bytes", "hours", "low"}`` (``None`` values when it cannot be read)."""
    probe = Path(folder)
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    try:
        free = int(usage(probe).free)
    except OSError:
        return {"free_bytes": None, "hours": None, "low": False}
    hours = free / BYTES_PER_HOUR
    return {"free_bytes": free, "hours": round(hours, 1), "low": hours < WARN_BELOW_HOURS}


def disk_warning(folder: Path, usage=shutil.disk_usage) -> str | None:
    """The sentence shown before a recording starts when little room is left, else ``None``."""
    space = disk_space(folder, usage)
    if not space["low"]:
        return None
    gigabytes = space["free_bytes"] / 2**30
    return (f"녹음을 저장할 디스크에 {gigabytes:.1f} GB만 남았습니다. 약 {space['hours']:.1f}시간 분량입니다. "
            "공간이 다 차면 녹음이 멈춥니다. 필요 없는 파일을 지우거나 다른 드라이브의 학기 폴더를 쓰세요.")
