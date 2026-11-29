# Lecture Hub 인수인계 (Claude → GPT)

작성: 2026-11-29. 대상: 이 PC에서 Lecture Hub를 이어받는 GPT(Codex).
이 문서는 개인 저장소 전용이다. `docs/`는 공개 저장소로 내보내지 않는다(`tools/export_public.py`의 `KEEP`).

## 1. 지금 상태

| 항목 | 상태 |
|---|---|
| 버전 | 1.1.3 (`src/lecturehub/__init__.py`의 `__version__`이 유일한 위치) |
| 공개 저장소 | `jiho370/lecturehub`, 태그 `v1.1.3`(커밋 `4a5d8cb`), GitHub 릴리스 있음(2026-11-29) |
| Microsoft Store | 1.1.2 게시됨 (제품 ID `9NSZ9V0H0FBR`). 1.1.3은 제출 5(2026-11-29): MSIX는 사용자가 올렸고, "새로운 기능"(한·영)과 트레일러·16:9 대표 그림(한국어 목록만)을 넣어 저장함. 이후 사용자가 제출함(2026-11-29 확인 시 "사전 처리 중") |
| 개인 저장소 | `jiho370/lecture-hub`, `main` |
| 사용자가 쓰는 앱(stable) | `C:\dev\lecture-hub-stable`, `5d81003`(1.1.3 이전). 갱신은 사용자가 말할 때. 기록은 `docs/runbooks/stable_release.md`의 마지막 줄 |
| DB 스키마 | 9 |
| 전체 테스트 | 2026-11-29(1.1.3): 1,922 통과, 5 건너뜀. 내보낸 공개 트리: 1,743 통과, 29 건너뜀. 공개 저장소 CI의 test·build 통과 |
| 공개판 내보내기·개인정보 검사 | 2026-11-29 통과(scan clean) |
| 웹 둘러보기 | `jiho370/lecture-hub-demo`를 1.1.3 화면으로 갱신(`871ca36`) |
| 소개 영상 | 1.1.3 기준으로 다시 만듦(§10) |
| 개인 저장소 CI | **멈춤**(GitHub Actions 결제 문제. 결제는 사용자만 다룸) |
| 공개 저장소 CI | 동작함(무료) |
| 공모전 | 마감 **2026-11-30** |

1.1.3에서 공개판에 들어간 것: 전사 교정(과목별 동의, D-090), 홈 주간 시간표 개편(강의실·교수 표시, D-089), "휴강일 수 있음" 표시, 일요일 시작 월간 달력. Store에서 게시가 확인된 것은 1.1.2다.

주간 시간표 글씨 크기는 칸 높이를 따른다. 창이 낮으면(예: 1440×720) 75분 수업 칸은 글씨가 줄고 3시간 수업 칸만 크게 남는다(1920×1080에서는 모두 크다). 사용자는 모두 큰 화면을 훨씬 좋게 봤다. 앱 코드는 고치지 않았다.

## 2. 남은 일

### 마감 전(11/30)
- [ ] 신청서: 이름·소속·개발 과정 작성, 요약문 선택(현재 1안), 제출 — **사용자 몫**
- [ ] 신청서의 버전 문장을 GitHub 1.1.3 · Store 1.1.2 기준으로 고치기. 사용자가 한글 파일을 직접 고쳤는지 먼저 물어볼 것(다시 만들면 직접 고친 내용이 빠짐)
- [ ] 개발 동기에 넣을 문단 초안(화면만 보면 알 수 있게 미리 갖춘다 → 수업 정보 재정리 → MCP로 쓰던 ChatGPT가 같은 기록을 읽음)을 보냈고 답을 기다리는 중. 사용자 동의 전에는 신청서를 고치지 않는다
- [ ] Codex 데스크톱 앱에서 MCP 질문이 되는지 확인(§6.11). 사용자가 앱에서 직접 한 번 물어보면 됨
- [ ] Codex 데스크톱 앱 시연 녹화(사용자 몫, 순서는 `C:\dev\contest\codex_녹화순서.txt`). 예시 폴더 `C:\dev\lecturehub-example`을 Codex 앱에서 열고 신뢰하면 예시 학기에만 연결된다(자료는 `C:\dev\lecturehub-example-data`, CLI로만 확인함). 녹화를 받으면 화면에 개인정보가 없는지 확인하고, 대기 시간을 잘라 영상의 Codex 장면과 바꾼다

### 다음 공개 버전을 내기 전에
- [ ] `CHANGELOG.md`에 다음 버전 항목 쓰기
- [ ] 개인 저장소 CI가 멈춰 있으므로, 로컬에서 전체 테스트와 공개 트리 테스트를 돌릴 것
- [ ] 설치판 수동 설치 확인(1.1.3은 CI 자체 점검만 통과, 손으로 설치해 보지는 않음)

### 급하지 않은 것
- Mac 버전(11/30 이후, 마이크 녹음 먼저. 실제 Mac이 있어야 시험 가능)
- ffmpeg 크기 줄이기(사용자: "나중에")
- ChatGPT 데스크톱·Claude 데스크톱에서 AI 앱 연결 확인(확인한 것은 Codex CLI와 Claude Code뿐)
- 남아 있는 작업 폴더(worktree) 정리. 삭제 전에 사용자 확인
- 이력 재작성 때 만든 백업 삭제. 삭제 전에 사용자 확인
- `C:\dev\lecture-hub`는 옛 브랜치 `gsr-hours`에 있고 `docs/runbooks/transcription_lessons.md`에 커밋 안 한 수정이 있음. 내용을 확인하기 전에 버리지 말 것

## 3. 반드시 지킬 것

### 보안·데이터 (사용자가 정한 문장 그대로)
- "화면 조작(Computer Use)은 쓰지 말고 파일·터미널로만 작업한다."
- "26-2 폴더는 _lecturehub\ 밖에 쓰지 않는다. 원시 녹음·원시 전사는 수정하지 않는다." (`AGENTS.md` §2의 D-055·D-066·D-067 예외만 허용)
- "실제 강의 녹음은 사용자가 앱에서 동의한 과목만 외부로 보낸다."
- "원음 캡처는 어떤 실패에도 막히지 않는다(D-050)."
- "stable 갱신은 테스트 통과한 커밋으로만."
- "API 키·로그인 세션·토큰 값이 보이면 절대 옮기거나 기록하지 않는다." (Codex 인증 파일 복사 금지. 실제 Codex 시험은 평소 `CODEX_HOME`에 `-c mcp_servers.lecturehub.*` 덮어쓰기)
- "실제 녹음·전사 내용을 저장소에 복사하지 않는다."

### 개인정보
- 사용자와 동기의 실명·학번은 코드, 주석, 테스트, 커밋, 출력 어디에도 넣지 않는다. 예시로도 안 된다.
- 예시 과목은 **수문학, 토질역학, 관개배수공학**만 쓴다. 사용자의 실제 과목명은 예시로 쓰지 않는다.
- 공개판에는 제작자 이름 외의 개인정보가 없어야 한다. 검사 목록: `<학기 폴더>\_lecturehub\private_terms.txt`와 `<학기 폴더>\시간표.csv`. 검사 결과에는 용어를 출력하지 말고 줄 번호만 출력한다(`C:\dev\contest\handoff_tools\pii_commit.py`).
- 다른 세션이 stable에 직접 커밋한 것은 검사한 뒤 main에 올린다.

### 사용자 확인이 필요한 것
- 계정·비밀번호·결제 설정은 건드리지 않는다.
- 영구 삭제, 다운로드, 약관 동의, 최종 제출은 사용자에게 먼저 묻는다.
- Store: MSIX는 **사용자가** Partner Center에 올린다. "인증을 위해 제출"은 사용자의 지시를 받고 누른다.
- 공개 저장소는 force-push 금지, 태그 이동 금지. 새 버전은 새 커밋 + 새 태그.

### 작업 방식
- 실제 DB에 쓰는 작업은 백업한 뒤 **stable 코드로만** 한다. 개발 확인은 DB 복사본이나 임시 폴더로 한다.
- 무거운 작업(전체 테스트, 빌드) 전에는 **같은 명령 안에서** 녹음 중인지 확인한다(§8).
- 테스트는 창 없이, 낮은 우선순위(BelowNormal)로 돌린다. 보이는 콘솔 창을 띄우지 않는다.
- 가짜 녹음 엔진이나 화면 확인은 실제 학기 폴더에서 하지 않는다. 임시 폴더를 쓴다.
- 작은 변경은 관련 테스트와 CI만. 전체 테스트는 큰 병합 때만.
- 새 PowerShell 스크립트를 저장소에 만들지 않는다.
- 다른 세션·에이전트가 작업 중일 수 있으니 stable 클론의 커밋 안 된 변경을 먼저 확인한다.
- 앱은 Store 승인이나 공모전 문구에서 "ChatGPT Edu로 만들었다"고 주장하지 않는다(앱이 ChatGPT Edu를 **활용**하는 것).

## 4. 사용자 선호

- 답변은 한국어로, **짧고 평이한 교과서 문체**. AI 같은 문체를 싫어한다("좀 교과서적으로 말해").
- 기능을 설명할 때는 기본으로 **공개판(Store판)** 기준.
- 앱·소개 문구는 실제 유명 앱의 도움말 문구를 참고한다. 구호·과장 금지. "체험"이라는 말 대신 "예시 학기".
- 요청하지 않은 "한계", "주의" 절을 넣지 않는다.
- "나간다"고 하면 노트북을 끄는 것이다. 걸리는 시간을 먼저 말하고, 중간 상태를 커밋해 둔다.
- 미정인 것은 미정으로 둔다. 임의로 확정하지 않는다.
- 문구·로고·신청서 초안은 GPT가 맡는다는 것이 사용자의 뜻이다.
- 하지 않기로 한 것: 로고 교체, 실제 창 확인·앱 재시작 요청, GitHub Actions 결제.
- 영상은 가볍게(1600x900, 20MB 아래). 해상도를 올리지 않는다.

## 5. 저장소와 폴더

| 위치 | 내용 |
|---|---|
| `C:\dev\lh-main-tmp` | **개인 저장소 main 작업 폴더. 코드 수정은 여기서** |
| `C:\dev\lecture-hub-stable` | 사용자가 실행하는 앱. 여기서 코드를 고치지 않는다(다른 세션이 고친 적은 있음) |
| `C:\dev\lecture-hub` | 원래 클론. 옛 브랜치에 있으므로 작업하지 않는다 |
| `C:\dev\lh-*`, `C:\dev\lecture-hub\.claude\worktrees\*` | 지난 작업의 worktree |
| `C:\dev\contest` | 공모전 자료, 배포 파일(`release_1.1.x`), 보조 스크립트(`handoff_tools`) |
| `%USERPROFILE%\Documents\대학\26-2` | 실제 학기 폴더(읽기 전용 취급) |
| `%USERPROFILE%\Documents\대학\26-2\_lecturehub` | 앱 데이터 |
| `%APPDATA%\LectureHub\settings.json` | 앱 설정 |
| `%LOCALAPPDATA%\LectureHub\logs` | 앱 기록 |

- 바탕화면·시작 메뉴의 "수업 녹음 (새 앱)"이 stable의 `pythonw.exe -m lecturehub.ui.app`을 실행한다.
- API 키와 eTL 토큰은 Windows 자격 증명 관리자에 있다. 읽거나 옮기지 않는다.
- 공개 저장소의 로컬 클론은 임시 폴더에만 있었다. 다음 배포 때는 새로 clone 한다.
- 웹 둘러보기: `jiho370/lecture-hub-demo`(GitHub Pages). 1.1.3 화면 기준. 만드는 순서는 `tools/web_trial`의 prepare.py → record.py → record2.py → build.py → qa.py(공개 내보내기의 화면 폴더를 인자로).
- 영상 키트: `C:\dev\demo-video-kit\v113`, 영상용 브랜치 `video-113`(`C:\dev\lh-video`, push 안 함).

`_lecturehub` 주요 내용: `lecturehub.sqlite`(DB), `recordings\`, `jobs\`·`jobs_whisper\`·`jobs_mai\`·`jobs_correct\`(전사 작업), `etl\`(받아 둔 eTL 목록), `notices\inbox.json`(공지 알림), `consent.json`(전송 동의), `recording_permissions.json`(과목별 녹음 허락), `quota.json`, `reminders_sent.json`, `backups\`, `ai_link\changes.jsonl`(AI 앱이 바꾼 기록), `gsr\`(예약), `logs\`.

## 6. 앱 기능

Windows 10·11용 데스크톱 앱(Python + pywebview, 화면은 `src/lecturehub/ui/web`). 수업 녹음 → 전사 → 강의자료 연결 → 근거 달린 정리본 → 일정·알림까지. 서울대 학생 대상, 화면은 한국어만.

### 6.1 두 판
- **공개판**(GitHub 릴리스, Microsoft Store): `tools/export_public.py`로 만든다.
- **소유자판**(stable): 공개판에 없는 기능 포함. `core/edition.py`의 `PUBLIC_OFF`: `mai`(MAI 전사 자동화), `qa`(발표 질의응답 도우미), `gsr`·`gsr_prefs`(그룹스터디룸 예약), `captions`(별도 [자막] 버튼. 녹음 중 실시간 전사는 공개판에도 있음), `etl_board`(LearningX 게시판 읽기).
- 과제 도우미는 모든 판에서 뺐다(D-071).

### 6.2 처음 설정
마법사 순서: 녹음 전 확인 → 학기 폴더 → 폴더 구성 → ChatGPT(Codex) 연결(건너뛰기 가능) → 시간표(직접 입력, 사진을 Codex로, "Codex로 처음 설정하기") → 필요한 프로그램 확인. [예시 학기로 둘러보기]는 키·녹음 없이 수문학 등 세 과목의 12주 자료를 연다.

### 6.3 홈
- 왼쪽: [주간 | 월간]. 주간 시간표가 기본(월~금, 일정이 있는 주말만 추가), 과목 색, 휴강 취소선, 보강·변경, 현재 시각 선, 마감·시험 칩. 월간 달력은 일요일 시작.
- 오른쪽: 오늘 할 일(수업, 24시간 안 미제출 마감, 7일 안 시험·퀴즈 D-day). 녹음 중에는 실시간 전사가 이 칸을 쓴다.
- 확인 전 일정은 "확인할 일정 후보 N건"으로 모은다. 휴강 후보는 해당 수업에 "휴강일 수 있음"을 붙인다.
- 수업 칸은 과목 이름, 강의실·교수, 시각을 가운데에 보여 준다(D-089). 강의실·교수는 비워 둘 수 있고, AI 앱 연결에는 교수 이름을 보내지 않는다.

### 6.4 녹음
- 마이크와 PC 소리를 함께 녹음. 앱이 꺼져도 녹음은 계속되고 복구한다. 장치가 끊기면 다시 열어 이어 쓰고 구간을 기록한다. 끝나면 확인한 MP3가 본체(FLAC 무손실 사본은 선택).
- 거의 무음이 15분 이어지면 자동 정지(D-065). 녹음 중 창을 닫으면 최소화. 작은 창은 알림이 있을 때만 뜬다.
- 과목별 녹음 허락(교수 허락·강의계획서)을 설정에서 확인한다.

### 6.5 전사
- 수업이 끝나면 Google(Gemini)로 자동 전사. Whisper(Groq)는 Google로 보낼 수 없거나 실패했을 때만 자동(D-088). 동의한 과목은 녹음 중에도 20분 조각을 보낼 수 있다(D-059).
- 여러 엔진 전사를 나란히 두고 어긋난 곳을 표시. 회차마다 "사용본" 하나(우선순위: 사용자 > 통합본 > 교정본 > MAI > …, `index/lectures.py`의 `ENGINE_RANK`).
- 전사 교정(1.1.3, 공개판 포함, D-090): Google 전사가 등록되면 설정 → 녹음·전사 → 전사 교정에서 그 과목을 허용했을 때(`claude_correct`) Claude Sonnet(Claude Code CLI 또는 Anthropic API)이 슬라이드와 대조해 `(교정)` 사본을 만든다. 원본은 그대로. 애매한 곳은 파일 끝 "교정 주석"에 남긴다. `transcription/correct.py`, `index/correct_job.py`, 명령 `lecturehub lecture correct --transcript <id>`.
- 실시간 자막: Gemini Live 기본, Chirp는 선택(키·SDK 필요).

### 6.6 회차·자료·검색
- 녹음·전사·자료를 회차(Lecture)에 연결. 애매하면 사용자가 확인(확인함). 다른 곳에서 녹음한 파일 가져오기, 녹음 합치기·옮기기·버리기.
- 강의자료: PDF·PPTX·HWP·HWPX·DOCX의 글을 쪽(구간) 단위로 뽑는다. HWP·DOCX는 앱이 직접 읽는다(D-078).
- 전사와 자료를 함께 검색. 과목 폴더 정리(분류 폴더로 이동, 되돌리기, D-066).

### 6.7 정리본·시험 준비
- 정리본: 기본 Codex(빈 폴더, 읽기 전용). 앱이 인용 ID·녹음 시각·자료 쪽을 검사하고 근거 없는 본문은 버린다. HTML 도우미(`$lecture-note`)도 열 수 있다.
- 과목별 평가 일정, 수업 중 강조한 내용, 연습 문제 묶음(quiz), 과목별 시험 대비 페이지 링크.

### 6.8 일정 찾기·달력
- 수업 중 공지 찾기: 전사에서 휴강·시험·과제 공지를 ChatGPT(Codex) 또는 Gemini로 찾아 **후보**로 넣는다. 인용이 전사에 그대로 있을 때만. 과목별 동의 `codex_notices`. 앱이 10분마다 실행, 녹음 중 시작하지 않음.
- eTL 공지에서 일정 찾기: 별도 동의 `codex_etl_notices`.
- 달력: 확정 / 후보 / 취소. 종류: 시험, 퀴즈, 과제, 보고서, 발표, 휴강, 기타. 출처: 전사, eTL, 사용자, AI 앱.

### 6.9 알림
- 마감 24시간·3시간 전, 시험·퀴즈 전날 21시·1시간 전, 오전 7시 이후 오늘 일정. 과목별·종류별 끄기. 모두 PC 안에서 계산.
- 창을 닫아도 알림 영역에 남기(D-084), Windows와 함께 시작(기본 꺼짐).

### 6.10 eTL(Canvas)
- 내 토큰으로 읽기만: 공지, 과제(제출·누락·늦음 상태, 점수는 저장 안 함), 자료. 새 과제·마감 변경·새 자료 알림. 자료 받기는 새 파일 추가만. 다른 학교 Canvas도 주소로 연결.

### 6.11 AI 앱 연결 (로컬 MCP)

**쓰는 방식.** 사용자는 Codex(또는 Claude) 앱에서 묻고, 답도 그 앱에서 받는다. AI 앱이 MCP로 Lecture Hub의 기록을 읽어 온다. Lecture Hub는 답을 만들지 않고, 앱 안에 대화 창도 없다. Lecture Hub 창을 열어 두지 않아도 된다. 사용자가 원하는 방식도 이것이다(2026-11-29).

처음 한 번:
1. Lecture Hub 설정 → AI → AI 앱 연결 켜기
2. "보여 줄 과목"에서 과목 고르기
3. "AI 앱에 연결"의 [Codex에 연결](확인 창에 보이는 Lecture Hub 항목만 `.codex\config.toml`에 넣음)
4. Codex 앱 다시 켜기

그다음 예: "수문학 지난 수업에서 과제 안내한 거 있어?" Codex는 `list_courses`, `list_lectures`, `get_transcript`, `list_assignments` 등을 차례로 부르고 날짜·시각을 달아 답한다. 읽은 글은 답을 만들기 위해 OpenAI로 간다. 처음 설정 마법사의 [Codex에 연결]은 연결과 쓰기 스위치를 켜지만 과목 읽기 허용은 켜지 않는다.

**확인한 범위.** Codex CLI 0.162.1과 Claude Code에서 확인했다. Codex 데스크톱 앱 화면에서는 확인하지 않았다(이 PC에는 Codex 앱이 설치되어 있고 설정 파일에 Lecture Hub 항목이 있다).

**영상.** 'Codex · 묻기'와 'Codex · 바꾸기' 장면의 창은 실제 Codex CLI 실행에서 받은 도구 호출과 답을 그려 넣은 것이다(`C:\dev\demo-video-kit\v113\ask_mcp.py`, 예시 학기 사본 사용). Codex 앱 화면을 녹화한 것이 아니다.

**구조.**
- AI 앱이 `-m lecturehub.mcp`를 직접 실행해 표준 입출력으로 대화. 인터넷 서버 없음. 기본 꺼짐, 과목별 허용(`ai_app_link`). 도우미는 네트워크·토큰·키를 쓰지 않는다. 범위 판정은 `mcp/access.py` 한 곳.
- 읽기 도구 13개: `list_courses`, `list_lectures`, `search`, `get_transcript`, `get_note`, `get_material`, `list_calendar`, `list_announcements`, `list_assignments`, `get_app_status`, `get_timetable`, `get_lecture_status`, `list_ai_changes`.
- 쓰기 도구 9개(두 번째 스위치, 종류마다 처음엔 확인 창, D-080): `add_calendar_event`, `update_calendar_event`, `delete_calendar_event`, `resolve_candidate`, `save_note`, `set_timetable`, `add_schedule_change`, `set_reminder_settings`, `request_notice_rescan`. 변경은 기록하고 되돌릴 수 있다.
- [Codex에 연결], [Claude 데스크톱에 연결], [ChatGPT(Codex)로 열기].
- 스킬(`src/lecturehub/agent_skills`): `week-brief`, `review-plan`, `note-from-lecture`, `lecture-note`, `check-notices`, `app-checkup`, `first-setup`, `timetable-from-photo`.

### 6.12 그 밖
- 설정 메뉴: 기본 · 녹음·전사 · AI · 연결 · 동의 · 선택 기능 · 앱 정보.
- 문제 보고 파일(내용·키 제외), 새 버전 알림(버전 번호만 읽음, Store판은 꺼짐).
- 실험실: Clova Note 가져오기(기본 꺼짐).
- 소유자판: 그룹스터디룸 예약(`docs/runbooks/gsr_booking.md`), MAI 전사(`.claude/skills/mai-transcribe/SKILL.md`, `docs/runbooks/transcription_lessons.md`), 발표 질의응답 도우미.

## 7. 코드 구조

```
src/lecturehub/
  recorder/       녹음, 복구, 마무리
  transcription/  전사 엔진, 조각, 동의(consent.py), 한도, 실시간 자막, 교정(correct.py)
  index/          SQLite 색인, 회차, 달력, eTL, 공지 찾기(class_notices.py), 알림, 예시 학기(demo*.py)
  materials/      PDF·PPTX·HWP·DOCX 글 추출
  parsers/        전사본 형식 읽기
  core/           설정, 연결(키), DB·마이그레이션(core/migrations), 판 구분(edition.py), 자체 점검
  ui/             app.py(화면이 부르는 API), backend.py, library.py(조회), setup.py, tray.py, web/(app.js, app.css)
  mcp/            AI 앱 연결
  ai/             Codex·Claude 호출
  study/          정리본 생성·검증
  booking/        그룹스터디룸 예약(공개판 제외, DB 안 씀)
  agent_skills/   AI 도우미 스킬
tools/            export_public.py, build_app.py, build_msix.py, fetch_tools.py, ui_headless.py, web_trial/, public_docs/
packaging/        PyInstaller spec, installer.iss, AppxManifest.xml
tests/            pytest (합성 자료만)
```

- 문서: `AGENTS.md`(작업 규칙), `docs/Lecture_Hub_Plan.md`(명세), `docs/DECISIONS.md`(결정 D-·P-·B-), `CHANGELOG.md`, `tools/public_docs/`(공개 README·PRIVACY·INSTALL·ARCHITECTURE — 기능이 바뀌면 같이 고칠 것), `docs/runbooks/`.
- DB 변경은 **추가만 하는 마이그레이션**. `Event` 테이블은 추가만. 시간은 정수 ms, 표시는 floor.
- 명령: `python -m lecturehub --help` (index, search, status, db, schedule, lecture, recorder, transcribe, captions, note, materials, mcp, selfcheck 등).

## 8. 개발과 테스트

녹음 중 확인(무거운 작업 앞에 붙인다. `stop.json` 없는 `.recording.lock`이 있으면 녹음 중):

```powershell
$R="$env:USERPROFILE\Documents\대학\26-2\_lecturehub\recordings"; if (-not (Test-Path $R)) { throw '녹음 폴더 없음' }; Get-ChildItem $R -Recurse -Force -Filter .recording.lock | Where-Object { -not (Test-Path (Join-Path $_.DirectoryName 'stop.json')) }
```

`lh-main-tmp`에는 venv가 없다. stable의 파이썬에 `PYTHONPATH`를 준다.

```powershell
$env:PYTHONPATH='C:\dev\lh-main-tmp\src'; $p=Start-Process C:\dev\lecture-hub-stable\.venv\Scripts\python.exe -ArgumentList '-m','pytest','-q' -WorkingDirectory C:\dev\lh-main-tmp -WindowStyle Hidden -PassThru -RedirectStandardOutput "$env:TEMP\lh_test.txt" -RedirectStandardError "$env:TEMP\lh_test.err"; $p.PriorityClass='BelowNormal'; $p.WaitForExit(); Get-Content "$env:TEMP\lh_test.txt" -Tail 20
```

- 전체 테스트는 10분이 넘게 걸린다. 명령 제한 시간을 넉넉히 둔다.
- `python -m pytest`에 빈 파일 목록을 넘기면 전체 테스트가 돈다.
- 린트: `python -m ruff check src tests tools packaging --select E9,F`
- 화면 확인: `python tools/ui_headless.py serve --demo --scratch <빈 폴더>` (가상 과목)
- 커밋 메시지는 `-F 파일`로 넘기고 BOM 없이 저장한다(PowerShell의 `Out-File -Encoding utf8`은 BOM을 붙인다).

## 9. 배포 절차

### 9.1 stable 갱신
`docs/runbooks/stable_release.md`를 따른다. 요약:
1. 녹음 중이 아닌지 확인
2. stable 클론의 커밋·변경 확인(main에 없는 커밋이 있으면 먼저 검사해서 main에 올림)
3. `git fetch origin` → `git checkout -B stable <main 커밋>` → `pip install -e ".[dev,recorder,transcribe,ui,materials]"`
4. 기록 표에 한 줄 추가(main에 커밋)

`handoff_tools\stable_move.ps1 -Commit <sha>`가 1~3을 한다. stable의 `origin`은 `C:\dev\lecture-hub`이므로 fetch 전에 그 저장소에 커밋이 있어야 한다(`lh-main-tmp`는 같은 저장소의 worktree라 바로 보인다). 앱은 다시 켜야 새 코드가 적용된다.

### 9.2 공개판 (GitHub)
1. `__version__`, `CHANGELOG.md` 갱신
2. `python tools/export_public.py <빈 폴더> --terms-from <학기 폴더>\시간표.csv --terms-from <학기 폴더>\_lecturehub\private_terms.txt` — "scan clean"이어야 함(검사에 걸리면 용어가 화면에 찍히므로 가리고 볼 것)
3. 내보낸 폴더에서 테스트
4. `jiho370/lecturehub`를 새로 clone → 내용을 내보낸 것으로 바꿔 커밋 → 새 태그 `vX.Y.Z` → push (**사용자 확인 후**)
5. 태그 빌드(GitHub Actions)의 setup.exe·zip·SHA256SUMS를 확인하고 릴리스 생성

빌드의 자체 점검은 예시 학기를 돌기 때문에 요일에 따라 실패한 적이 있다(1.1.1). 실패한 태그는 옮기지 말고 다음 버전 번호를 쓴다.

### 9.3 Microsoft Store
- 공개 저장소에 변수 `MSIX_NAME`, `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY`가 설정되어 있어 태그 빌드가 `LectureHub-store` 산출물(MSIX)을 만든다. MSIX 버전은 `X.Y.Z.0`.
- 사용자가 Partner Center에 MSIX를 올림 → "새로운 기능"(ko/en) 저장 → 지시를 받고 "인증을 위해 제출". 인증 중에는 새 제출을 만들 수 없다. 인증은 몇 시간~3영업일.
- 앱 패키지 규칙: Application 하나, 실행 별칭 하나(`LectureHubWorker.exe`).

## 10. 공모전

- 소개 영상: `C:\dev\contest\소개영상_1129_113_3차.mp4`(1.1.3 기준, 자막만, 3분 42초). '전사 교정'(Claude) 장면을 빼고, 3시간 수업 칸 글씨를 다른 칸에 맞춘 판(다시 녹화하지 않고 `patch_week_font.py`로 화면만 바꿈). 이전 판은 그대로 둠.
- Store용 트레일러: `C:\dev\contest\release_1.1.3\store_trailer_1.1.3.mp4`(59.9초, 1920×1080), 같은 폴더에 섬네일·16:9 대표 그림·"새로운 기능" 글. 만드는 법은 영상 키트의 `store_trailer.py`. 다시 만들 때: `ask_mcp.py`(필요할 때만) → `record.py 3`(고정 시계 `LH_VIDEO_NOW=2026-11-26T05:08:00+09:00`) → `compose.py` → `sheet.py` → `verify.py`
- 서울대 ChatGPT Edu 활용 공모전(3차 접수 11/1~11/30, 비교과시스템 extra.snu.ac.kr). 권장 5쪽, 개인정보를 쓰지 않음. 세 문항: 문제 / ChatGPT Edu를 어떻게 활용 / 효과. 첨부는 선택. 같은 달 여러 건 제출 가능.
- 파일: `C:\dev\contest\신청서_문체수정_1126.md`(원고) → `신청서_1126.hwpx`·`신청서_1126.pdf`(4쪽).
- 한글 파일 다시 만들기: `python handoff_tools\hwpx_fill.py "%USERPROFILE%\Downloads\붙임 공모전 참가신청서 (1).hwpx" <원고.md> <출력.hwpx>` (`python-hwpx` 필요. PDF 변환은 한글 프로그램 필요)
- 사용자 동기 2명이 실제로 써 보고 있다(신청서에 반영됨. 이름은 쓰지 않음).
- 공모전 목표는 9월 수상작보다 분명히 낫게 만드는 것. 효과 수치는 넣지 않기로 했다.

## 11. 알아 둘 함정

- `%APPDATA%` 쓰기: Store(MSIX)로 실행한 프로세스의 쓰기는 별도 위치로 간다. 실제 설정을 바꿀 때 확인할 것.
- `Library.week_view(now, ...)`의 `now`는 시간대가 있는 값이어야 한다.
- 앱이 아는 것보다 새 DB는 앱이 거부한다. 개발 코드로 실제 DB를 먼저 올리지 않는다.
- Windows 콘솔은 Ctrl+C를 무시하는 경우가 있다(conhost).
- 화면 테스트 중 일부는 부하가 크면 시간 초과로 실패한 적이 있다. 해당 테스트만 다시 돌려 확인한다.
- 날짜·요일에 의존하는 테스트가 있었다(예시 월, 오늘 수업). 화면 규칙을 바꾸면 `tests/test_release_window.py`도 확인한다.
