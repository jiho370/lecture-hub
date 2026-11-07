"""Per provider × course consent before any audio leaves the machine (CONSENT-001, D-019, D-052).

Each entry carries an ``authority``:
- ``confirmed_by_user``: the user said yes to the notice (CLI prompt or app dialog).
- ``synthetic_test``: recorded by an agent for synthetic test audio; never counts
  as consent for a real course.
- ``invalid``: kept for the record but never honoured (e.g. a blank course).

A blank course ("과목 미지정") is never a course: a yes there applies to that one
job only and is not stored, so unmatched real lectures are never sent silently.
Entries are annotated, never deleted.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from .store import read_json, write_json

CONFIRMED, SYNTHETIC, INVALID = "confirmed_by_user", "synthetic_test", "invalid"
UNSORTED = "미분류"  # core.extra_courses.UNSORTED: a recording without a course, shown under this name
ALL_COURSES = "*"  # D-062: a provider-wide entry; a blank course is still asked per recording

NOTICES = {
    "gemini_transcribe": (
        "이 과목의 녹음을 Google(Gemini API 무료 티어)로 보내 전사합니다.\n"
        "무료 티어에서는 보낸 데이터가 Google 제품 개선에 쓰일 수 있습니다(Gemini API 약관).\n"
        "업로드한 파일은 전사 후 삭제를 요청합니다."
    ),
    "whisper_groq": (
        "이 과목의 녹음을 Groq(Whisper large-v3, 무료 티어)로 보내 전사합니다.\n"
        "Groq 약관상 보낸 데이터는 모델 학습에 쓰이지 않고 기본적으로 보관되지 않습니다. 다만 오류·남용 조사 때는\n"
        "최대 30일 로그가 남을 수 있습니다(Groq 설정의 Zero Data Retention을 켜면 남기지 않음)."
    ),
    "mai_playground": (
        "이 과목의 녹음 조각(30분, 40 kbps)을 Microsoft MAI playground(playground.microsoft.ai)에 올려 전사합니다.\n"
        "사용자 브라우저(Aside 또는 Chrome)에 로그인된 세션으로 앱(또는 Claude)이 올립니다. playground의 데이터 보관·활용 조건은\n"
        "확인되지 않았습니다(Microsoft 정책을 따름)."
    ),
    "google_live": (
        "실시간 자막: 이 과목 수업 중 마이크(또는 PC 소리)를 실시간으로 Google에 보내 글로 적습니다.\n"
        "기본은 Gemini API(Gemini 3.5 Transcribe Live, 기존 Gemini 키 — 무료 티어면 Google 제품 개선에 쓰일 수 있음)로 갑니다.\n"
        "[Chirp 3 확정 줄]을 켜면 Google Cloud Speech-to-Text(gcloud 로그인 프로젝트, 월 60분 무료 뒤 크레딧)로도 갑니다.\n"
        "소리 파일은 남기지 않고 글만 _lecturehub\\captions에 저장합니다."
    ),
    "claude_qa": (
        "발표 질의응답 도우미: 고른 폴더의 발표 자료 글, 그날 수업 실시간 자막(전사), 질의응답 동안 받아 적은 말을\n"
        "Claude Code(Anthropic, 사용자 구독 계정)로 보내 답할 거리를 받습니다. 소리는 보내지 않습니다(소리는 실시간 자막 동의).\n"
        "보낸 전사와 받은 답은 _lecturehub\\qa에만 저장합니다."
    ),
}


def named(course: str | None) -> bool:
    """A real course name. Blank and "미분류" are not: a yes there is for one recording and is never stored."""
    name = (course or "").strip()
    return bool(name) and name != UNSORTED and name[0] not in "\u0000\ufffd"  # a menu marker is not a name


def authority_of(course: str, entry: dict) -> str:
    """Explicit authority wins; legacy entries are judged conservatively."""
    if not named(course):
        return INVALID
    if entry.get("authority") in (CONFIRMED, SYNTHETIC, INVALID):
        return entry["authority"]
    return CONFIRMED if str(entry.get("granted_by", "")).startswith("user") else INVALID


class ConsentStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def entries(self) -> dict:
        return read_json(self.path, {}) or {}

    def granted(self, provider: str, course: str, *, allow_synthetic: bool = False) -> bool:
        courses = self.entries().get(provider, {})
        entry = courses.get(course)
        if entry is None:
            # D-062: the user's standing consent for every named course. Never covers a blank course.
            every = courses.get(ALL_COURSES)
            return bool(named(course)) and every is not None and every.get("authority") == CONFIRMED
        authority = authority_of(course, entry)
        return authority == CONFIRMED or (allow_synthetic and authority == SYNTHETIC)

    def grant_all(self, provider: str, at_ms: int, by: str, reason: str) -> None:
        """Standing consent for every named course of this provider (user decision D-062)."""
        data = self.entries()
        data.setdefault(provider, {})[ALL_COURSES] = {
            "granted_at": at_ms, "granted_by": by, "notice": NOTICES.get(provider, provider),
            "authority": CONFIRMED, "scope": "all_named_courses", "reason": reason}
        write_json(self.path, data)

    def grant(self, provider: str, course: str, at_ms: int, notice: str, by: str = "user",
              authority: str = CONFIRMED) -> None:
        if not named(course):
            raise ValueError("과목 미지정 녹음에는 동의를 저장하지 않습니다(그 작업에만 적용).")
        if authority not in (CONFIRMED, SYNTHETIC):
            raise ValueError("authority must be confirmed_by_user or synthetic_test")
        data = self.entries()
        data.setdefault(provider, {})[course] = {"granted_at": at_ms, "granted_by": by, "notice": notice,
                                                 "authority": authority}
        write_json(self.path, data)

    def audit(self, at_ms: int, *, apply: bool = False) -> list[dict]:
        """Annotate legacy entries that must not count as real course consent (append fields only)."""
        data = self.entries()
        changes = []
        for provider, courses in data.items():
            for course, entry in courses.items():
                if "authority" in entry:
                    continue
                if not named(course):
                    verdict, reason = INVALID, "과목 미지정 동의는 과목 동의가 아님(D-052)"
                elif "합성" in course:
                    verdict, reason = SYNTHETIC, "합성 음성 드라이런을 위해 에이전트가 대리 기록(D-052)"
                else:
                    continue
                changes.append({"provider": provider, "course": course, "authority": verdict, "reason": reason})
                if apply:
                    entry.update(authority=verdict, audited_at=at_ms, audit_reason=reason)
        if apply and changes:
            write_json(self.path, data)
        return changes


def ensure_consent(store: ConsentStore, provider: str, course: str, confirm: Callable[[str], bool],
                   now_ms: int) -> bool:
    """Show the notice and ask once per provider×course. Nothing is uploaded before a yes.

    A blank course is asked every time and never stored.
    """
    if named(course) and store.granted(provider, course):
        return True
    notice = NOTICES.get(provider, f"{provider}로 오디오를 보냅니다.")
    scope = f"과목: {course}" if named(course) else "과목 미지정 — 이번 녹음에만 적용됩니다"
    if not confirm(f"{notice}\n{scope} — 보내도 됩니까?"):
        return False
    if named(course):
        store.grant(provider, course, now_ms, notice)
    return True
