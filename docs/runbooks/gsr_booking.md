# 그스룸 예약 운영 (D-060, P-019)

관정관 4층 그룹스터디룸 6인실을 **3시간 블록**(기본 3시간, 이어서 12시간까지), 신청인 + 동반 3명으로 예약·반납한다.
브라우저 조작은 Claude Code CLI(`claude -p --chrome`)가 사용자 Chrome에서 한다. 앱과 CLI는 결과 파일만 다룬다.

## 구성

| 무엇 | 어디 | 비고 |
|---|---|---|
| 사이트에 넣는 코어 | `src/lecturehub/booking/assets/gsr_core.js` | `GSR.act({action:'list'|'book'|'return'})` 한 번 + 최신 예약 목록(짧은 행) |
| Claude 실행 | `booking/claude_cli.py` | 1분 안팎, `RESULT: {json}` 한 줄을 읽는다. pytest 안에서는 실제 claude를 찾지 않는다 |
| 앱 화면 | 사이드바 문 아이콘 → `openRoom()` (app.js) → `Api.room*` → `booking/service.py` | 앱이 켜져 있으면 끝나기 7분 전 자동반납 |
| CLI | `lecturehub gsr run list/book/return/cancel`, `gsr due`, `gsr rules-for` | Claude 데스크톱 예약 작업이 부른다 |
| 파일 | `26-2\_lecturehub\gsr\rules.json` · `status.json` · `log.jsonl` | 규칙·마지막 목록·기록(추가만). DB 없음 |

## Claude 데스크톱 예약 작업 (Claude 앱이 켜져 있어야 돈다)

| 작업 | 언제 | 하는 일 |
|---|---|---|
| `gsr-return-sweep` | 매일 9·13·17·20시 | `gsr run list --by task` → `gsr due` → 목록의 예약마다 `gsr-return-<id>` 1회 작업(끝나기 5분 전)이 없으면 만든다 |
| `gsr-weekly-book` | 매일 00:05·09:05 | `gsr rules-for` → 켜진 규칙이 있고 그날 예약이 없으면 `gsr run book --by task` → 성공하면 반납 작업을 만든다 |
| `gsr-return-<id>` | 끝나기 5분 전 1회 | `gsr run return --id <id> --by task --skip-if-done` (앱이 이미 반납했으면 Claude를 부르지 않음) |

명령은 **stable**의 venv로 부른다: `C:\dev\lecture-hub-stable\.venv\Scripts\python.exe -m lecturehub gsr ...`
(main 작업 트리는 다른 세션이 파일을 고치는 중일 수 있어, 새벽 작업이 반쯤 고친 코드를 불러올 수 있다. 코어 JS도 stable 것을 쓴다.)

## 예약 취소와 중지 (2026-10-17)
- **예약 취소**: 앱 그스룸 창의 [예약 취소](예약완료 상태만). 이어서 잡은 블록(앞 끝 = 뒤 시작)은 첫 줄에 [이어진 N건 취소](Claude 한 번으로 모두)와 [이 블록만 취소]가 같이 나온다. CLI: `lecturehub gsr run cancel --id 111,222 --by task`.
  코어 `cancelBookings`는 목록을 새로 받아 **예약완료(2)일 때만** `setCancelBooking`을 보낸다(사용중이면 반납을 쓰라고 안내, 그 밖은 건드리지 않음). 한 건이 막히면 거기서 멈추고 `cancelled`에 앞 건을 돌려준다.
  취소한 예약은 로그(`kind: cancel`, `cancelled` 행)에 남고, ① 그 예약의 자동반납(앱 7분 전·데스크톱 5분 전)은 건너뛰며 ② `gsr rules-for`는 사용자가 취소한 날을 `existing`에 `status 0`으로 넣어 정기 예약이 같은 날을 다시 잡지 않게 한다.
  **실제 사이트에서 예약완료 상태 취소는 아직 안 돌려 봄**(반납과 같은 API라는 점에 근거). 첫 취소는 결과 메시지와 [예약 목록 확인]으로 본다.
- **중지**: Claude가 돌고 있는 동안 배너의 [중지]. `claude_cli.run(stop=Event)`가 `taskkill /T`로 claude와 그 아래(node·MCP 도우미)를 끝낸다. 작업은 `stopped`로 남고 로그에 `stopped: true`.
  **이미 사이트에 요청이 나간 뒤면 되돌려지지 않는다**(Claude가 보낸 `setRoomBooking`·`setCancelBooking`은 페이지에서 계속 돈다). 화면이 [예약 목록 확인]을 안내한다. 연속 예약 중간에 멈추면 앞 블록은 남을 수 있다(`partial`과 같음). 열려 있던 예약 탭은 직접 닫는다.

## 말로 지시 · 모니터 방 우선 (2026-10-17)
- **말로 지시**: 그스룸 창 위쪽 입력칸에 "내일 2시부터 6시간 예약", "수요일 거 취소"처럼 쓴다. `booking/chat.py`가 `claude -p --tools ""`(도구·Chrome 없음, 창 없음, BelowNormal, 모델 sonnet — `LECTUREHUB_GSR_CHAT_MODEL`로 바꿈)로 문장을 `{intent, date, start, hours, use, room, ids}` 하나로 해석한다. 해석에 수 초.
  **해석 결과를 믿지 않는다**: 날짜·시각·길이는 `service.book`의 기존 검사를, 취소·반납 번호는 지금 목록(예약완료/사용중)을 다시 통과해야 하고, 사용자에게 보이는 요약도 코드가 만든다. 용도·방 이름이 이상하면 버린다.
  예약·목록 확인은 바로 시작하고(돌아가는 동안 [중지]), **취소·반납은 말 아래 [예약 취소]/[반납] 버튼을 한 번 더 눌러야** 한다. 모르거나 빠진 것이 있으면 되묻는다(직전 대화 4줄을 다음 해석에 넣는다). 기록에는 `kind: chat`.
  실제 사이트 조작은 지금까지와 같은 Claude in Chrome 실행이다 — 해석 단계는 Chrome을 건드리지 않는다.
- **모니터 방 우선**: 4층 6인실에서 TV 모니터가 있는 G405·G407·G411·G413을 먼저 본다(그 안에서는 복도 가운데에 가까운 순, 다음 모니터 없는 4층 방, 그다음 2층). `store.MONITOR_ROOMS` = `gsr_core.js`의 `CFG.monitorRooms`(테스트가 같은지 비교).
  **근거는 사용자가 예전에 쓰던 스크립트(`26-2\그스룸예약\gsr.js`의 `tvRooms`)뿐이고 사이트 방 정보로 확인하지 못했다.** 2층 방의 모니터는 모른다(순서를 바꾸지 않음). 앱의 예약 줄에 [모니터] 표시, 예약 결과에 "모니터 있음/없는 방". 틀리면 두 곳의 목록만 고친다.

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
