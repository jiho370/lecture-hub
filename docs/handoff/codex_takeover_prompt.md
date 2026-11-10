# Codex에게 붙여 넣을 프롬프트 (인수인계)

아래 코드 블록 전체를 Codex(작업 폴더 `C:\dev\lecture-hub\.claude\worktrees\contest`)에 붙여 넣는다.
`codex -C C:\dev\lecture-hub\.claude\worktrees\contest` 로 열고, 파일을 쓰는 작업이므로 `workspace-write` 권한이 필요하다.

```
너는 Lecture Hub(서울대 학생이 만든 Windows 수업 녹음·전사·정리 앱)의 공모전 제출용 개편을 이어받는다.
이 폴더(브랜치 contest)가 작업 공간이고 .venv가 있다. 한국어로 답한다. 쉬운 말로 짧게 보고한다.

[먼저 읽는다, 이 순서로]
1. docs/handoff/Lecture_Hub_contest_handoff_2026-11-10.md — 상태, 사용자 결정, 남은 일(§3), 규칙(§4), Codex 엔진 설계(§5). 정본이다.
2. AGENTS.md — 저장소 규칙.
3. docs/reviews/contest_audit_2026-11-10/engines.md §3~§4, ethics.md §2·§5, contest.md.
인수인계 파일과 이 프롬프트가 다르면 인수인계 파일을 따른다. 사용자 결정(§1)은 다시 묻지 않는다.

[목표]
SNU "ChatGPT Edu 활용 상시 공모전"(11월 접수 11/30 마감)에 낼 수 있는 공개판. 다른 학생이 설치해서 쓰고, 개인 정보가 없어야 한다.
이 PC의 Codex는 사용자의 SNU ChatGPT Edu 계정으로 동작한다고 사용자가 확인했다("codex 됨"). 그래서 이번에 앱이 Codex를 AI 엔진으로 쓰게 만든다.

[할 일, 이 순서로 — 한 번에 하나씩 끝내고 테스트한 뒤 커밋한다]
A. 깨끗한 기준선: 전체 pytest(955 통과가 기준)와, tools/export_public.py로 내보낸 공개판의 pytest. 깨지면 고친다.
B. 인수인계 §3의 3~6번: 그스룸 공개 규칙(자동 예약·3시간 초과 체인 끄기, 예약 확인 시트), 동의 문구 일반화(제공자별, 상시 동의 금지), 과목별 녹음 허락 상태, UX 마무리(min-width 1100px, 어두운 테마).
C. Codex 엔진(§5): src/lecturehub/ai/ 를 만들고 Engine 프로토콜, ClaudeEngine(기존 호출을 그대로 옮김), CodexEngine. 먼저 [정리본 만들기](study/note_job.py)에 붙이고, 도우미 콘솔(ui/library.py note_claude)과 설정 화면의 엔진 선택·상태 표시를 붙인다.
   - Codex 호출은 `codex.cmd`로, exec 옵션은 §5에 적힌 것만 쓴다. 일회성 호출은 read-only 샌드박스와 빈 작업 폴더.
   - notes.validate 같은 결정적 검증기가 엔진과 상관없이 진짜 관문이다.
   - 가짜 엔진으로 테스트하고, 실제 Codex 호출은 합성 입력으로 한 번만 확인한다. 실제 강의 내용은 절대 보내지 않는다.
D. 공개 문서의 ChatGPT Edu/Codex 설명(tools/public_docs/README.md, docs/PRIVACY.md)을 실제로 만든 것에 맞게 고친다. 만들지 않은 것은 쓰지 않는다.
E. 다시 내보내기 + 스캔 + 공개판 테스트. 푸시나 공개는 하지 않는다.

[지킬 것 — 어기면 안 되는 것]
- 실제 학기 폴더 C:\Users\JH\Documents\대학\26-2\ 는 읽기 전용. 실제 강의 내용·이름·학번·키를 저장소나 보고서에 쓰지 않는다. 합성 데이터만.
- 녹음 중에는 무거운 일을 하지 않는다. 같은 명령에서 C:\Users\JH\Documents\대학\26-2\_lecturehub\recordings 와 imports 아래에 stop.json 없는 .recording.lock 이 있는지 보고, 있으면 멈춘다. pytest는 항상 낮은 우선순위(BelowNormal).
- 실제 DB는 건드리지 않는다. 스키마를 바꾸지 않는다. UI 확인은 tools/ui_headless.py(합성 루트)로만.
- 테스트가 도는 동안에는 소스를 고치지 않는다. 새 PowerShell 스크립트를 만들지 않는다. 한글·공백 경로를 처리한다. 텍스트는 UTF-8.
- 비밀(API 키·토큰·~/.codex/auth.json)을 읽거나 출력하지 않는다.
- 푸시, 공개, 설정 파일 덮어쓰기, 휴지통 비우기는 하지 않는다. 사용자가 할 일은 보고에 적는다.
- 에이전트를 여러 개 띄우는 큰 병렬 작업은 하지 않는다(사용자가 토큰을 아끼라고 했다).
- main, stable(C:\dev\lecture-hub-stable), 다른 작업 폴더는 건드리지 않는다.

[끝났다고 말하려면]
각 단계마다 관련 테스트와 전체 pytest가 통과하고, 변경은 작은 커밋(메시지 끝에 공동 저자 줄)으로 남아 있어야 한다.
마지막 보고는 AGENTS.md §5 형식(한 일 / 테스트 결과 / 명세와 다르게 한 것 / 다른 트랙에 요청할 것 / DECISIONS에 남긴 제안 / 사용자가 확인할 것)으로 쓴다.
막히면 추측하지 말고, 무엇을 시도했고 무엇이 필요한지 적고 멈춘다.
```
