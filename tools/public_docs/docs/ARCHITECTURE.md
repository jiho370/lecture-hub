# 구조

```
src/lecturehub/
  recorder/       녹음(마이크·PC 소리), 이어 쓰기 복구, 마무리(MP3), 원본 소리 압축(FLAC)
  transcription/  전사 엔진(Gemini, Groq Whisper, 실시간 자막), 조각 나누기, 동의, 한도 관리
  index/          학기 폴더 색인(SQLite), 회차 연결, 강의자료 연결, eTL, 시험 준비, 폴더 정리
  materials/      PDF·슬라이드 글 뽑기와 쪽 이미지(pypdfium2)
  parsers/        엔진별 전사본 형식 읽기
  core/           설정(학기 폴더, 선택 기능), 연결(키 테스트), 프로그램 찾기, DB와 마이그레이션
  ui/             창(pywebview) + 화면(ui/web) + 첫 실행 마법사 + 설정 화면
  booking/        그스룸 예약(선택 기능)
  agent_skills/   AI 도우미용 스킬(강의 정리본)
  presets/        전사 엔진 설정
```

- **데이터 폴더**: 사용자가 첫 실행에서 고른 학기 폴더. 앱이 쓰는 곳은 그 안의 `_lecturehub\`(DB, 녹음, 전사, 설정 기록).
- **설정**: `%APPDATA%\LectureHub\settings.json`(학기 폴더, 선택 기능 스위치). 키는 자격 증명 관리자.
- **AI 도우미**: 앱은 자료를 모으고 연결만 합니다. 읽고 쓰는 일은 Codex나 Claude Code가 스킬 절차대로 합니다.
  앱은 스킬을 `%LOCALAPPDATA%\LectureHub\agent-workspace`로 복사한 뒤 거기서 도우미를 엽니다.
- **원칙**: 원본은 고치지 않는다 · 시간은 정수 ms · 근거 없는 AI 결과는 버린다 · 외부 전송은 과목별 동의 후에만.

개발용 화면 확인: `python tools/ui_headless.py serve --scratch <빈 폴더>`는 합성 학기로 화면을 브라우저에 띄웁니다
(`--first-run`은 첫 실행 마법사). 실제 데이터는 건드리지 않습니다.
