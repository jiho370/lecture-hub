"""Per provider × course consent before any audio leaves the machine (CONSENT-001, D-019)."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .store import read_json, write_json

NOTICES = {
    "gemini_transcribe": (
        "이 과목의 녹음을 Google(Gemini API 무료 티어)로 보내 전사합니다.\n"
        "무료 티어에서는 보낸 데이터가 Google 제품 개선에 쓰일 수 있습니다(Gemini API 약관).\n"
        "업로드한 파일은 전사 후 삭제를 요청합니다."
    ),
}


class ConsentStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def granted(self, provider: str, course: str) -> bool:
        return course in (read_json(self.path, {}) or {}).get(provider, {})

    def grant(self, provider: str, course: str, at_ms: int, notice: str, by: str = "user") -> None:
        data = read_json(self.path, {}) or {}
        data.setdefault(provider, {})[course] = {"granted_at": at_ms, "granted_by": by, "notice": notice}
        write_json(self.path, data)


def ensure_consent(store: ConsentStore, provider: str, course: str, confirm: Callable[[str], bool],
                   now_ms: int) -> bool:
    """Show the notice and ask once per provider×course. Nothing is uploaded before a yes."""
    if store.granted(provider, course):
        return True
    notice = NOTICES.get(provider, f"{provider}로 오디오를 보냅니다.")
    if not confirm(f"{notice}\n과목: {course or '(미지정)'} — 보내도 됩니까?"):
        return False
    store.grant(provider, course, now_ms, notice)
    return True
