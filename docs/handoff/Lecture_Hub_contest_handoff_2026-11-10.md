# Lecture Hub — 공모전 제출용 개편 인수인계 (2026-11-10)

> **2026-11-12 진행 갱신:** 이번 요청 A–E와 §3의 1–6·9는 구현·검증을 마쳤다. 최신 결과는 §10을 먼저 참고한다. §1의 사용자 결정은 유지한다. 공개 GPT·신청서 제출과 main/stable 병합은 별도다.

받는 사람: Codex(또는 다음 세션). 이 파일은 **비공개 저장소 전용**이다. 공개 내보내기(`tools/export_public.py`)는 `docs/`를 복사하지 않는다.

## 0. 한 줄 목표
서울대 "ChatGPT Edu 활용 상시 공모전"(11월 접수 **11/30 마감**)에 낼 수 있게, 다른 학생이 설치해서 쓸 수 있고 개인 정보가 없는 공개판을 만든다.
핵심 약점은 **앱의 AI 작업이 Claude Code로만 돌고 ChatGPT Edu(Codex)가 없다는 것**이다 → Codex 엔진을 넣는다(§5, 마지막 작업).

## 1. 상태
- 작업 폴더: `C:\dev\lecture-hub\.claude\worktrees\contest` (브랜치 `contest`, 기준 main `ea616ed`, 자기 `.venv` 있음).
- 커밋 3개(전부 `contest`): `075bc98` 설정·마법사·연결 화면·pypdfium2·패키지 프리셋, `824adc6` 그스룸 동반자를 설정으로, `d297d7d` 에디션 스위치·내보내기 도구·공개 문서.
- **main과 stable(`C:\dev\lecture-hub-stable`)에는 아직 합치지 않았다.** 사용자는 매일 이 앱을 쓴다. 합치기와 stable 갱신은 별도 병합 세션이 한다(§7).
- 점검 보고서 9개: `docs/reviews/contest_audit_2026-11-10/*.md` (privacy, portability, licensing, engines, security, ethics, ux, health, contest). **먼저 engines.md §4, ethics.md §2·§5, contest.md를 읽는다.**

### 사용자 결정 (2026-11-10, 다시 묻지 않는다)
1. AI 엔진은 **Codex(ChatGPT Edu)를 추가**하고 설정에서 고른다. Claude Code는 유지. 세부는 나중에(§5).
2. **공개판에서 뺀다**: 과제 도우미, MAI 전사(자동화), 질의응답 도우미(실시간·예상질문 모두), 독일어 암기장 링크. 사용자 앱(풀 에디션)에는 그대로 둔다.
3. **유지**: 녹음, 전사(Gemini·Groq), eTL, 정리본, 시험 게시판, 실시간 자막(선택), 그스룸 예약(동반자 이름·학번은 설정에 입력, 자동 예약·3시간 상한 우회 없음, 예약마다 사용자 확인), Clova(기본 꺼짐 + 안내문).
4. 공개 방법: **새 공개 저장소, 커밋 1개**. 지금 저장소는 비공개 유지. 라이선스 **MIT**(PyMuPDF→pypdfium2 완료).
5. Aside가 없으면 **Claude in Chrome(`claude --chrome`)**으로 대체, 둘 다 없으면 기능을 흐리게 하고 안내(구현됨: `booking/browser.py`, `core/connections.features()`).
6. 그 외: 폴더 정리 시스템 일반화(완료), API 계정 연결 버튼(완료), 토큰을 아낀다(에이전트 팬아웃 금지, 직접 작업).

## 2. 이미 한 일 (파일 지도)
| 영역 | 파일 |
|---|---|
| 학기 폴더 한 곳에서 결정 | `core/settings.py` (`LECTUREHUB_ROOT` → `%APPDATA%\LectureHub\settings.json`의 `data_root`, 없으면 `None`+`parking_root()`), `recorder/paths.py`(쓰기 보호), 4개 CLI의 `--root` 콜백 |
| 첫 실행 마법사 | `ui/setup.py`(파일 쓰기, 검증), `ui/backend.py`(`setup_info/apply`, `needs_setup`), `ui/app.py`(`setup_*`), `ui/web/app.js`(`runSetup`) |
| 설정·연결 화면 | `core/connections.py`(키 테스트·저장·기능 상태), `core/tools.py`(ffmpeg/codex/claude/aside/gcloud 찾기), `ui/web/app.js`(`openSettings`, `applyLabs`) |
| 선택 기능 스위치 | `core/settings.labs()` — gsr·memorizer·clova, 새 설치는 전부 꺼짐 |
| 에디션 | `core/edition.py` — 공개판이면 assignment·mai·qa·memorizer 숨김, CLI 등록도 막음. `edition.json`은 내보내기가 만든다 |
| 폴더 정리 일반화 | `index/organize.py`(영어 키워드, 옛 노트 폴더명은 설정 `legacy_note_folders`), `index/scanner.py` |
| PDF | `materials/pdfdoc.py` 하나만 PDF 라이브러리를 만진다. 테스트·도구의 합성 PDF는 dev 전용 PyMuPDF |
| 프리셋·스킬 | `src/lecturehub/presets/`(패키지 안), `src/lecturehub/agent_skills/lecture-note/`, `core/agent_workspace.py`(사용자 폴더에 스킬 복사 후 거기서 도우미를 연다) |
| 그스룸 | `booking/assets/gsr_core.js`는 `req.companions`만 쓴다(코드에 개인 정보 없음), `booking/browser.py`가 설정에서 넣어 준다 |
| 내보내기 | `tools/export_public.py`, 공개 문서 `tools/public_docs/**`, 데모 프로필 `tools/ui_headless.py --demo` / `--first-run` |
| 테스트 | `tests/test_first_run_setup.py`, `test_connections.py`, `test_organize_general.py`, `conftest.py`(모든 테스트가 자기 settings 파일을 쓴다) |

## 3. 남은 일 (이 순서로)
1. **테스트 한 번 깨끗하게**: contest 전체(`pytest -q`)와 내보낸 공개판 전체. 지난 시도는 ① 녹음 중이라 거부 ② 도중에 프리셋을 옮겨 22개가 우연히 실패(재실행하면 통과). 기준선은 955 통과.
2. **공개판 테스트**: `python tools/export_public.py <새 폴더> --terms-from <시간표.csv>` → 스캔이 깨끗해야 하고, 내보낸 폴더에서 `PYTHONPATH=src pytest -q`. 삭제한 모듈을 부르는 테스트나 코드가 있으면 내보내기의 `DROP`/게이트를 고친다(코드에서 삭제 모듈은 **지연 import + `edition.has()`** 로만 부른다).
3. **GSR 공개 규칙**: `booking/`의 자동 예약(정기 규칙·`due` 명령)과 3시간 넘는 체인 예약을 공개판에서 끈다. 예약 전 확인 시트(방·시각 표시) 추가. 근거: ethics.md E-03.
4. **동의 문구 일반화**: `transcription/consent.py`, `ui/app.py`(`CONSENT_TITLES`)를 제공자별 문구로(ethics.md §5.3 초안). 상시 동의("*")는 공개판에서 금지.
5. **녹음 허락 상태**(과목별 허락함/강의계획서 허용/아직 확인 안 함/금지)와 첫 실행 5개 확인(이미 마법사 1단계에 문구 있음) — 과목별 상태와 녹음 시작 시 경고는 미구현(ethics.md E-04).
6. **UX 마무리**: 상단 칩 `min-width:1100px`와 어두운 테마 scrim(ux.md), 좁은 창, 설정의 글자 크기·테마 저장.
7. **데모와 캡처**: `ui_headless.py --demo`(가상 과목)를 창 크기 1440×900 이상으로 캡처 → `docs/images/`(공개 문서용). **실제 화면(`docs/ui/*.png` 72장)은 쓰지 않는다**(실제 시간표·데이터).
8. **제출물**: 공개 GPT(§6), 5쪽 이내 신청서(한 줄 요약 100자 이하), 측정 근거 작은 평가(contest.md: 인용 근거율, 지어낸 주장 수, 엔진 교차검증 후 어려운 용어 오류율, 수업당 분 절감).
9. **Codex 엔진** (§5) — 마지막. 끝낸 뒤 공개 README의 ChatGPT Edu 문장을 사실대로 고친다.
10. 병합 준비(§7).

## 4. 작업 규칙 (이 저장소의 AGENTS.md가 정본, 아래는 이번에 특히 중요한 것)
- 실제 학기 폴더 `C:\Users\JH\Documents\대학\26-2\`는 **읽기 전용**(쓰기는 `_lecturehub`만). 실제 강의 내용·이름·학번·키를 저장소·보고서에 쓰지 않는다. 합성 데이터만.
- **녹음 중에는 무거운 일을 하지 않는다.** 같은 명령 안에서 `_lecturehub\recordings`·`imports`에 `stop.json` 없는 `.recording.lock`이 있는지 보고, 있으면 멈춘다. pytest는 항상 BelowNormal(`creationflags=0x4000`). 이 세션의 러너: `scratchpad\run_contest_tests.py`, `run_export_tests.py`(경로는 세션마다 다르니 같은 모양으로 다시 만든다).
- 실제 DB 쓰기는 stable 코드로, 백업 먼저. 이 작업의 코드는 **스키마를 바꾸지 않는다**.
- UI 확인은 합성 루트로만(`tools/ui_headless.py`). 가짜 엔진이 실제 26-2 루트를 가리키면 안 된다.
- 새 PowerShell 스크립트를 만들지 않는다. 한글·공백·괄호 경로를 처리한다. 텍스트는 UTF-8.
- 에이전트를 여러 개 띄우는 큰 워크플로는 쓰지 않는다(사용자 요청 "아껴"). 필요하면 먼저 묻는다.
- 커밋은 작게, 메시지 끝에 공동 저자 줄. **푸시·공개는 사용자 승인 후에만.**

## 5. Codex 엔진 설계 (engines.md §3·§4의 요약, 실제로 확인한 사실만)
- 이 PC: Codex CLI 0.162.1, `codex login status` = "Logged in using ChatGPT". `exec` 플래그: `--skip-git-repo-check --ephemeral --ignore-user-config --sandbox read-only -C <폴더> --output-schema FILE -o FILE -c model_reasoning_effort="low" --json -`(프롬프트는 stdin). `--full-auto`·`--ask-for-approval`은 `exec`에 없다. 호출 1회 6~9초, 매번 약 1.65만 토큰의 서문. `exec --json`은 **부분 텍스트를 스트리밍하지 않는다**. Windows에서는 `codex.cmd`를 불러야 한다(`.ps1` 아님).
- 구조: `src/lecturehub/ai/` 신설 — `Engine` 프로토콜(`available`, `run_json`, `run_text`, `open_console`, `session`), `ClaudeEngine`(기존 인자 목록을 그대로 옮김), `CodexEngine`. 설정은 `settings.json`의 `ai_engine`(기본/기능별), 환경변수 `LECTUREHUB_AI_ENGINE`. `core/tools.py`가 이미 exe를 찾는다(`LECTUREHUB_CODEX_EXE` 지원).
- 먼저 붙일 기능: **[정리본 만들기]**(`study/note_job.py`의 `claude_executor` → `Engine.run_json`; 실행기 이름은 DB가 이미 허용하는 `codex_cli`). `--output-schema`는 모든 속성이 required + `additionalProperties:false`여야 하므로 Codex용 스키마 변형(nullable)을 만들고 `notes.validate`를 진짜 관문으로 유지한다.
- 도우미 콘솔: `ui/library.py`의 `note_claude`(이미 `agent_workspace` 사용) → `Engine.open_console`. Codex는 `cmd /c start ... cmd /k codex -C <workspace> --add-dir <학기 폴더> "$lecture-note <id>"`, 스킬은 `.agents/skills`(이미 `agent_workspace.ensure()`가 `.claude/skills`와 함께 복사). 워크스페이스는 git 폴더여야 한다(`git init` 이미 함).
- 동의: 제공자별 키 `codex_note` 등을 추가하고 문구에 OpenAI Edu 작업 공간 정책을 쓴다(engines.md §4.3). `codex login status`는 작업 공간(Edu 여부)을 알려 주지 않으므로 **정직하게 그렇게 표시**한다. **사용자가 2026-11-10에 "codex 됨"이라고 확인했다**(이 PC의 Codex가 SNU ChatGPT Edu 계정으로 동작). 다만 CLI는 작업 공간 종류를 알려 주지 않으므로 앱은 그 점을 정직하게 표시한다. 공모전 서술에는 사용자가 확인한 사실만 쓴다.
- Q&A 도우미는 공개판에 없으므로 Codex 대상이 아니다. GSR 채팅 파싱(`booking/chat.py`)은 어느 엔진이든 `run_json`으로 바꿀 수 있다(선택).
- 샌드박스: 일회성 호출은 `read-only` + 빈 작업 폴더(`-C`). 콘솔만 `workspace-write`.
- 테스트: 가짜 엔진(FakeText 방식), 두 엔진의 스키마 호환 테스트, 스킬 복사본 동기 테스트. 실제 호출은 합성 입력으로 1회만 수동 확인.

## 6. 공개 GPT (앱 설치 없이 낼 수 있는 제출물) — 붙여 넣을 글은 `tools/public_docs/docs/gpt/lecture_note_gpt.md`(공개 저장소에도 들어감), 프롬프트 카드는 `prompt_card.md`. Codex에게 줄 프롬프트는 `docs/handoff/codex_takeover_prompt.md`.
engines.md §5.1에 지침 초안이 있다: `lecture-note` 스킬을 바탕으로 "전사 + 슬라이드를 올리면 근거 달린 정리본 HTML". 지식 파일은 **합성 전사·슬라이드·노트만**, 코드 해석 켜고 웹 브라우징 끄기. SNU 작업 공간에서 조직 공개로 공유(사용자가 직접 만든다 — 이 PC에서 계정 설정을 대신하지 않는다).

## 7. 합칠 때 (병합 세션 몫)
- 사용자 앱이 `contest`를 받으면 학기 폴더 설정이 필요하다. **사용자의 `settings.json`을 미리 만든다**: `data_root` = 26-2 폴더, `labs` = {gsr, memorizer, clova: true}, `legacy_note_folders` = ["수업정리html"]. 녹음기 `recorder.toml`은 이미 있다.
- `LECTUREHUB_EDITION`은 풀 에디션에서 비워 둔다(공개판만 `edition.json`).
- stable 갱신 절차는 `docs/runbooks/stable_release.md`. 앱 재시작은 녹음이 끝난 뒤.
- **공개 내보내기와 푸시는 사용자 승인 후.** `--git`은 내보낸 폴더에 커밋 1개만 만든다(푸시 안 함).

## 8. 알려진 함정
- 이 PC의 Bash 도구는 출력이 비는 경우가 있다 → PowerShell을 쓴다. PowerShell 5.1은 `&&`·`2>&1` 주의.
- 콘솔 출력이 한글을 깨뜨려 보여도(`?숆린`) 파일은 UTF-8로 정상이다. 한글이 든 파이썬 편집은 `python 스크립트`로 하고 `Set-Content -Encoding utf8`을 쓴다.
- 작업 폴더 파일이 CRLF라 git이 "LF will be replaced by CRLF" 경고를 낸다. 무시해도 된다.
- 전체 테스트는 약 6.5분. 중간에 파일을 옮기거나 지우면 하위 프로세스가 새 코드를 읽어 우연히 실패한다 → 테스트 도중에는 소스를 고치지 않는다.
- `pytest-of-JH` 임시 폴더가 쌓인다(`tmp_path_retention_policy = "failed"` 설정됨). 오래된 것은 휴지통(`core/recycle_bin.py`), 영구 삭제 금지.
- 휴지통을 비우는 것은 영구 삭제이므로 사용자가 직접 한다.

## 9. 제출 정보 (contest.md 요약)
접수: 비교과시스템 "ChatGPT Edu 활용 상시 공모전(11월)". 양식 3문항: ① 무엇을 해결했나 ② ChatGPT Edu를 어떻게 활용했나 ③ 효과. 권장 5쪽 이하·한 줄 요약 100자 이하. 첨부에 개인·비공개 정보 금지. 9월 대상은 eTL 학기 도우미라 **주제가 겹친다** → "모든 주장에 녹음 시각·슬라이드 쪽 근거, 엔진 교차검증, 정직한 '추정' 표시, 복구되는 녹음"을 앞세운다. 다음 달 개선판 재신청 가능. 정직하게: 앱은 대부분 Claude Code로 만들었고(Codex는 초기 트랙), 이번에 Codex 엔진을 넣는다.


## 10. 구현·검증 완료 기록 (2026-11-12)

- 검증한 앱 소스 커밋: `06c357c` (`contest`). 작업 변경은 작은 커밋으로 남겼고 모두 Codex 공동 저자 줄이 있다.
- A: 원본·공개판 기준선 오류를 수정했다. 공개판의 공통 브라우저 도구 분리, 제외 모듈 게이트, BOM·줄바꿈 보존, 합성 테스트의 설정·키·도우미 작업 폴더 격리, 독립 마이그레이션 픽스처 복사 등을 포함한다.
- B: 공개판 자동·정기 예약과 3시간 초과 체인을 막고 방·날짜·시간의 네이티브 확인창을 넣었다. 제공자별 안내·상시 동의 금지, JSON 기반 과목별 녹음 허락(금지 시 녹음·자막 차단), 760px 창·어두운 scrim·테마/본문 크기 저장을 구현했다.
- C: `ai/`의 Engine 프로토콜·CodexEngine·ClaudeEngine을 붙였다. 기본 Codex이며 설정·기능별 선택과 환경 변수로 바꾼다. 자동 노트·HTML 도우미·그스룸 지시 해석이 이 엔진을 쓴다. Claude는 호환 선택지로 유지한다. 자동 노트는 제공자·과목별 동의와 `notes.validate`를 거친다. Codex 콘솔은 Windows 새 창 옵션으로 열며 한글·공백·괄호 경로를 가짜 명령으로 시험했다.
- Codex 일회성 호출: 지정된 exec 옵션만, `codex.cmd`, 빈 작업 폴더·읽기 전용·ephemeral. 부분 답변 스트리밍이나 warm session은 제공하지 않는다. 로그인으로 Edu 작업 공간을 판별한다고 표시하지 않는다.
- 실제 Codex 확인은 **합성 입력 1회만** 했다. 11.23초, 근거 검증 통과 블록 1개·거절 0개. 재확인을 위해 실제 호출을 추가하지 않는다. 실제 강의는 전송하지 않았다.
- D: 공개 README·PRIVACY·INSTALL·ARCHITECTURE를 실제 구현에 맞췄다. 동의 철회 전용 화면은 미구현이라고 명시한다. 자동 노트와 쓰기 가능한 HTML 콘솔의 권한·검증 범위를 구분한다.
- E: 제거 기능의 직접 API/Python 호출도 import 전에 거절한다. 최신 공개판을 내보내고 개인정보 패턴·시간표 용어 스캔을 통과했다. 로컬 공개용 저장소는 `public` 브랜치의 **첫 커밋 1개**, 원격 없음이다. Git 이후 픽스처 바이트도 유지하도록 공개 `.gitattributes`를 넣었다.
- 최종 전체 pytest: **원본 1080 passed, 4 skipped** / **공개판 972 passed, 18 skipped**. Windows에서 POSIX tzset 3건·Linux 브라우저 검증 1건을 건너뛴다. 공개판은 제외 기능 14건을 추가로 건너뛴다. 모든 pytest는 BelowNormal로 실행했다.
- 가상 화면: 760×700·1440×900에서 가로 넘침 없음, 어두운 scrim, 재실행 후 테마/크기 유지, 노트 문단·목록·외부 지식 본문의 16px 적용을 확인했다. 개발용 `ui_headless.py`는 가상 프로필·키·AI 작업 폴더를 격리하고 외부 작업을 차단한다.
- 전달물: 이 Codex 채팅의 `outputs/lecture-hub-public-2026-11-12/`, 같은 이름 ZIP, `validation-2026-11-12.json`(최종 답변 링크). ZIP은 Git 메타데이터·캐시를 포함하지 않는다. 공개용 로컬 저장소는 Git 메타데이터를 가진 폴더 쪽이다.
- 실제 DB·스키마·사용자 설정·main·stable은 바꾸지 않았고 푸시·공개도 하지 않았다. 녹음 잠금 점검은 읽기 전용으로 OS 잠금까지 확인한다. 종료된 작업의 잠금 파일이 남는 것을 녹음 중으로 오판한 초기 안내는 바로잡았다.
- 남은 별도 작업: 공개 GPT 생성·공유, 신청서·효과 평가와 제출, 배포 승인·원격 저장소 게시, main/stable 병합. 합성 화면을 `docs/images` 제출 이미지로 따로 남기지는 않았다. 사용자 결정은 다시 묻지 않는다.
