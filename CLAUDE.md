# CLAUDE.md

이 저장소의 작업 규칙은 **`AGENTS.md`**가 정본이다. 먼저 읽고 그대로 따른다.

Claude 전용 추가 사항:
- D3 **재검토 관문**(명세 §12.1): Codex가 만든 D1~D2 결과를 명세의 불변식(§6.1), 테스트 명세(§13), 정직성 규칙(§8.14C, §8.18) 기준으로 검토한다. 지적 사항은 목록으로 남긴다.
- 트랙 C(전사 자동화)는 재검토 관문 통과 후 Claude가 소유한다. MAI 브라우저 절차는 `.claude/skills/mai-transcribe/SKILL.md`에 두고, 시행착오는 `docs/runbooks/transcription_lessons.md`에 기록한다(명세 §8.4a, §8.6).
