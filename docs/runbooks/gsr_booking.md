# 그스룸 예약 운영 (D-060, P-019)

관정관 4층 그룹스터디룸 6인실을 **3시간 블록**(기본 3시간, 이어서 12시간까지), 신청인 + 동반 3명으로 예약·반납한다.
브라우저 조작은 Claude Code CLI(`claude -p --chrome`)가 사용자 Chrome에서 한다. 앱과 CLI는 결과 파일만 다룬다.

## 구성

| 무엇 | 어디 | 비고 |
|---|---|---|
| 사이트에 넣는 코어 | `src/lecturehub/booking/assets/gsr_core.js` | `GSR.act({action:'list'|'book'|'return'})` 한 번 + 최신 예약 목록(짧은 행) |
| Claude 실행 | `booking/claude_cli.py` | 1분 안팎, `RESULT: {json}` 한 줄을 읽는다. pytest 안에서는 실제 claude를 찾지 않는다 |
| 앱 화면 | 사이드바 문 아이콘 → `openRoom()` (app.js) → `Api.room*` → `booking/service.py` | 앱이 켜져 있으면 끝나기 7분 전 자동반납 |
| CLI | `lecturehub gsr run list/book/return`, `gsr due`, `gsr rules-for` | Claude 데스크톱 예약 작업이 부른다 |
| 파일 | `26-2\_lecturehub\gsr\rules.json` · `status.json` · `log.jsonl` | 규칙·마지막 목록·기록(추가만). DB 없음 |

## Claude 데스크톱 예약 작업 (Claude 앱이 켜져 있어야 돈다)

| 작업 | 언제 | 하는 일 |
|---|---|---|
| `gsr-return-sweep` | 매일 9·13·17·20시 | `gsr run list --by task` → `gsr due` → 목록의 예약마다 `gsr-return-<id>` 1회 작업(끝나기 5분 전)이 없으면 만든다 |
| `gsr-weekly-book` | 매일 00:05·09:05 | `gsr rules-for` → 켜진 규칙이 있고 그날 예약이 없으면 `gsr run book --by task` → 성공하면 반납 작업을 만든다 |
| `gsr-return-<id>` | 끝나기 5분 전 1회 | `gsr run return --id <id> --by task --skip-if-done` (앱이 이미 반납했으면 Claude를 부르지 않음) |

명령은 **stable**의 venv로 부른다: `C:\dev\lecture-hub-stable\.venv\Scripts\python.exe -m lecturehub gsr ...`
(main 작업 트리는 다른 세션이 파일을 고치는 중일 수 있어, 새벽 작업이 반쯤 고친 코드를 불러올 수 있다. 코어 JS도 stable 것을 쓴다.)

## 안전 규칙
- 반납은 **예약취소와 같은 API**(`/json/setCancelBooking`)다. 코어의 `returnBooking`만 쓰고, 상태가 사용중(3)이고 반납 가능일 때만 보낸다. 직접 호출 금지.
- 페이지 함수(`seatBooking`·`cancleBooking`·`returnBooking`)는 confirm 창을 띄워 브라우저를 멈추게 하므로 부르지 않는다.
- 로그인: `LibLogin2.jsp`로 들어간다. 풀려 있으면 nsso 아이디 로그인 화면에서 Chrome 자동입력 상태로 **로그인 버튼만** 누른다. 값을 입력하지 않는다. 2단계 인증이면 멈추고 `login_required`로 보고한다. `SSOService.do?pname=spLogin`은 http 폼 경고에 막히므로 쓰지 않는다.
- 반복 조회(폴링)·예약 오픈 시각 맞춰 연타하지 않는다. 예약은 한 번에 요청 5~6개(수동과 같음).

## 알려진 것 / 미확인
- 예약이 3일 전 **몇 시에** 열리는지 모른다(`getRoomList`는 안 열린 날도 빈 방을 준다). 정기 예약이 00:05에 실패하면 log.jsonl의 서버 메시지로 판단해 09:05로만 바꾼다.
- 2층 G201(최소 11명)·G203(최소 7명)은 4명으로 예약 불가. 4층 14101(402·403·423·425) 최소 인원은 미확인.
- 후보 방(2026-10-01): 4층 14103(roomNo 141) 우선, 2층 12103(roomNo 121: G204·G205·G206·G211, 최소 4명)이 보조. 2층 12101 G201(11명)·12102 G203/207/208(7명)은 제외. 순서: 4층 3시간 → 2층 3시간 → 4층 가장 긴 시간 → 2층 가장 긴 시간(같은 시작 시각, 최소 30분). 결과에 `shortened`·`minutes`.
- 연속 예약(2026-10-03): `--hours 6|9|12`(앱은 길이 선택, 규칙은 `hours`). 사이트는 한 번에 3시간까지라 3시간 블록을 이어서 예약한다 — 전체가 비는 한 방 우선, 없으면 블록마다 빈 방(앞 블록 방 우선). 모든 블록에 3시간 빈 방이 있을 때만 시작(줄여 잡지 않음). 사이트가 중간 블록을 거절하면 거기서 멈추고 `partial`·`blocks`([방, 시작, 끝, id])·`why`(사이트 메시지)를 돌려준다. 같은 날 예약을 미리 여러 개 들고 있을 수 있다(2026-10-03 확인: 10/5 G416 10~13·13~16·16~19 세 건을 3시간 예약 세 번으로 잡음). `--hours` 연속 경로 자체는 실제 사이트에서 아직 안 돌려 봄. 반납은 블록(예약)마다 따로.
- 입실하지 않은 예약(예약완료)은 반납하지 않는다(취소가 되기 때문). 예약부도 제재는 도서관 규정대로.
