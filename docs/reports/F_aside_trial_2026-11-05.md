# 트랙 F — 그스룸 예약 Aside 브라우저 시험 (2026-11-05, P-038)

## 한 일
- Aside CLI 조사(공식 문서 docs.aside.com/help/developers·changelog, 설치된 CLI 1.26.1104.1843의 `--help`·`aside guide repl`):
  - Windows 설치는 Aside 앱 설정 > Developers > Install(경로 `%LOCALAPPDATA%\Aside\CLI\current\aside.exe`).
  - 부르는 방법 셋: `aside exec "<할 일>"`(Aside AI가 수행), `aside mcp`(stdio MCP 서버 — 다른 에이전트가 브라우저 도구로 쓸 수 있음), `aside repl "<JS>"`(Playwright 방식 JS, AI 없음, 한 번 120초 제한).
  - CLI 세션은 Aside에 가져온 프로필(Profile 0)의 로그인을 쓴다(구글 로그인 상태 확인).
- `booking/aside_cli.py`: `aside repl`로 탭 열기 → `gsr_core.js`를 `page.evaluate`로 넣기 → `GSR.act(...)` → 탭 닫기 → `RESULT: {json}`. **AI 단계가 없다.** 스크립트는 stdin으로 넘긴다(코어가 커서 명령줄 길이 제한 회피). 중지·시간 초과는 기존 프로세스 트리 종료를 그대로 쓴다.
- 로그인 자동화(사용자 요청): 목록 화면 → `LibLogin2.jsp` → nsso 아이디 칸을 **눌러** Aside 비밀번호 관리자가 채우게 하고, 두 칸이 채워졌을 때만 로그인 버튼. 값을 입력하거나 읽지 않는다(D-060과 같은 규칙). 추가 인증 화면이면 `login_required`.
- `booking/browser.py`: `LECTUREHUB_GSR_BROWSER=aside|chrome`으로 고름. **기본은 Aside**(D-069, 사용자 결정) — `chrome`이거나 Aside CLI가 없으면 chrome. `service.py`의 기본 runner가 이것을 부르고, log.jsonl과 `gsr run` 출력에 `browser`·`seconds`가 붙는다.
- 기존 `claude_cli.py`(Chrome 방식)는 바꾸지 않았다.

## 두 방식 비교 (실제 사이트, 예약 목록 조회만 — 아무것도 바꾸지 않음)

| | Chrome 방식 (`claude -p --chrome`) | Aside 방식 (`aside repl`) |
|---|---|---|
| 걸린 시간 | **293.0초** (1회) | **2.0 / 2.0 / 1.8초** (3회) |
| 성공률 | 1/1 (시간 제한 300초 직전) | 3/3 |
| 결과 | 예약 5건, 운영 09:00~23:00 | 같음(5건, 09:00~23:00) |
| 비용 | $1.08 | $0 (AI 안 씀) |
| 로그인 풀렸을 때 | Claude가 자동입력 상태에서 로그인 버튼 | 스크립트가 아이디 칸 클릭 → 자동입력 → 로그인 버튼 (손으로 같은 순서 확인: 추가 인증 없이 통과, 약 13초) |
| 로그아웃 판정 | — | 3.2초 |
| 화면 | 사용자 Chrome에 탭이 잠깐 열림 | Aside 창에 탭이 잠깐 열림 |

참고: Chrome 방식의 이전 기록은 약 100초(P-019). 이번 293초에는 Chrome 쪽 재로그인이 들어갔을 가능성이 있다(확인 못 함).

## 테스트 결과 (pytest 출력 요약)
- 전체: `748 passed in 182.52s` (로그인 단계 추가 뒤, BelowNormal). 그스룸 테스트 `68 passed`.
- 새 테스트 GSR-017(9개): 브라우저 선택(기본 Aside, 없으면 chrome), 결과에 browser·seconds, 서비스 기본 runner가 선택을 따름, Aside 출력 해석(색 코드·안내 줄·오류 줄), 스크립트가 한 줄이고 코어를 그대로 넣는지·로그인은 클릭만 하고 값을 넣지 않는지·`node --check` 문법 검사, pytest 안에서는 실제 aside를 찾지 않음, stdin 전달, 중지·시간 초과. 모두 가짜 프로세스로, 실제 사이트 안 부름.

## 명세와 다르게 한 것 / 이유
- D-060은 "브라우저 조작은 Claude(claude -p --chrome)"였는데, D-069로 기본이 Aside가 됐다(사용자 결정). Chrome 방식은 `LECTUREHUB_GSR_BROWSER=chrome`으로 남아 있다.
- `gsr run` 출력에 `browser`·`seconds` 키가 늘었다(Claude 데스크톱 예약 작업은 `ok` 등 기존 키만 보므로 영향 없음 — 해당 작업 프롬프트는 확인 못 함).

## 다른 트랙에 요청할 것
- 없음(DB·의존성 변경 없음). 화면에서 브라우저를 고르는 설정을 넣으려면 `ui/`의 그스룸 화면 작업이 필요(사용자 지시가 있을 때).

## DECISIONS.md에 남긴 제안
- P-038(구현, 시험): Aside 어댑터와 선택 환경변수, 실측값.

## 사용자가 확인해야 할 것
1. 기본값은 Aside로 바꿨다(D-069). 앱에 반영되려면 main 합치기 → stable 갱신이 필요하다(이 작업에서는 하지 않음).
2. 미확인:
   - 스크립트 안의 로그인 단계를 **세션이 풀린 상태에서** 끝까지 돌려 보지 않았다(손으로 같은 순서는 성공). 세션이 풀리면 처음 실행 때 확인된다.
   - Aside로 **예약·취소·반납**은 실제 사이트에서 안 돌려 봄(코어는 같으니 같은 동작이 예상되지만, 허락받은 뒤에만).
   - Aside 앱이 꺼져 있을 때 `aside repl`이 앱을 띄우는지, 오류를 내는지.
   - `aside repl`은 오류가 나도 종료 코드가 0이라 `RESULT:` 줄로만 판단한다.
3. Aside에서 SNU 로그인 없이 예약 사이트 입구로 가면 "안전하지 않은 양식(http)" 경고가 뜬다. 스크립트는 이 경고를 누르지 않고, nsso에 먼저 로그인해서 피한다.

## 일반화(앞으로 웹 자동화 기능)
- 사이트 조작 순서가 이미 코드(JS)로 굳어 있으면 `aside repl`로 AI 없이 돌리는 것이 가장 빠르고 싸다(이번 경우).
- 순서가 매번 달라 판단이 필요한 일은 `aside exec`(Aside AI) 또는 `aside mcp`를 Claude에 붙이는 방식이 후보 — 이번에는 시험 안 함.
