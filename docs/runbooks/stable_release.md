# stable 갱신 절차 (녹음용 실행 경로 고정, §0.6)

- **stable** = `C:\dev\lecture-hub-stable`. main 저장소(`C:\dev\lecture-hub`)를 원격으로 둔 별도 클론이고, 자기 `.venv`를 가진다.
- 바탕화면 **"수업 녹음 (새 앱)"** → `C:\dev\lecture-hub-stable\.venv\Scripts\pythonw.exe -m lecturehub.ui.app`(아이콘 `src\lecturehub\ui\assets\app.ico`).
  이 바로가기(바탕화면·시작 메뉴)에는 AppUserModelID `LectureHub.App`이 붙어 있어야 작업 표시줄에 앱 아이콘이 뜨고 고정된다. 바로가기를 새로 만들면 `.venv\Scripts\python.exe tools\shortcut_app_id.py "<바로가기.lnk>"`(`--read`로 확인)로 다시 붙인다(앱 쪽 id는 `ui/app.py`의 `APP_ID`).
- 콘솔 **"수업 녹음"**(conhost → `C:\dev\lecture-hub\.venv`)은 사용자가 바꾸라고 할 때까지 그대로 둔다. 이 바로가기는 개발 중인 main을 실행하므로, main의 모든 커밋은 `recorder class --help`가 import되는 상태여야 한다.
- **stable 갱신은 한 세션("LectureHub 병합·재검토·원클릭 녹음")만 한다.** 다른 세션은 커밋 ID와 테스트 결과를 보내 요청한다(2026-09-29: 두 세션이 몇 분 차이로 갱신해 기능 하나가 빠졌던 일).
- 갱신은 **테스트가 통과한 main 커밋으로만** 한다. 수업 중에는 갱신하지 않는다(녹음 엔진이 stable 코드를 쓴다).
- **실제 DB 마이그레이션은 stable 갱신 단계에서 stable 코드로만 한다.** 개발·검증은 DB 복사본(임시 폴더)으로 한다. 앱이 아는 것보다 새 DB는 앱이 거부하므로(D-051), 개발 main으로 실제 DB를 먼저 올리면 stable의 DB 명령이 멈춘다(녹음은 영향 없음).

## 절차

```
# 1) main에서: 전체 테스트가 통과한 커밋인지 확인
cd C:\dev\lecture-hub
.venv\Scripts\python.exe -m pytest -q
git log --oneline -1                       # 이 커밋 ID를 쓴다

# 2) 녹음 중이 아닌지 확인(녹음 중이면 멈춤)
#    _lecturehub\recordings\ 에 stop.json 없는 세션의 잠금이 잡혀 있으면 녹음 중이다.

# 3) stable을 그 커밋으로
cd C:\dev\lecture-hub-stable
git fetch origin
git checkout -B stable <커밋ID>
.venv\Scripts\python.exe -m pip install -e ".[dev,recorder,transcribe,ui,materials]"

# 4) stable의 venv로 다시 전체 테스트(실제 쓰는 조합: 고정 코드 + 설치된 의존성)
.venv\Scripts\python.exe -m pytest -q

# 5) DB 버전 확인: 앱이 아는 버전 ≥ 실제 DB 버전(D-051). 앱보다 새 DB면 앱이 첫 쓰기 전에 거부한다.
.venv\Scripts\python.exe -c "from lecturehub.core import db; print(db.known_schema_version())"
```

- 4)가 실패하면 `git checkout -B stable <이전 커밋>`으로 되돌리고 원인을 main에서 고친다.
- 되돌리기 쉽도록 갱신할 때마다 아래 기록 표에 한 줄 남긴다.

## 기록

| 날짜 | 커밋 | stable venv 테스트 | 스키마(앱/실제 DB) | 비고 |
|---|---|---|---|---|
| 2026-09-29 01:1x | 6df31de (ui-app) | (dev 미설치, 실행만 확인) | 1 / 3 | 첫 "새 앱" 바로가기 |
| 2026-09-29 | ff39a8f (main) | 397 passed | 3 / 3 | S0: track-b·ui-app 병합, D-051, K1, D-052 |
| 2026-09-29 06:40 | (갱신 없음) | — | **3 / 4, 일시 불일치** | S1 작업 중 개발 main으로 실제 DB에 0004를 먼저 적용했다(백업 후). stable의 `status`·`search`는 SchemaTooNewError로 멈춘다. 위 규칙 위반이라 다음부터 지킨다. S2 커밋으로 stable을 올려 해소한다 |
| 2026-09-29 | 3421689 (main) | 427 passed | 4 / 4 | S1·S2 + 검토 반영. 위 불일치 해소 |
| 2026-09-29 | 5cb1876 (main) | 446 passed | 4 / 4 | S3 자료 자동 선택 + 검토 반영. stable venv에 `materials`(PyMuPDF) 추가 |
| 2026-09-29 | d24fdb8 (main) | 448 passed | 4 / 4 | Google 남은 한도 표시, 휴강 "원격·동영상 대체 미정" 표시 |
| 2026-09-29 13:30 | d00bef9 (main) | 509 passed | 6 / 6 | 실제 DB 4→6(0005 노트, 0006 달력)을 stable로 마이그레이션, 백업 `backup\lecturehub_before_0005_0006_20260929_132044.sqlite`, integrity ok. 일시정지·MP3·녹음본 복사·가림·달력·S4/S5·자르기. 켜져 있던 새 앱은 재시작 필요 |
| 2026-09-29 13:40 | ad60211 (main) | 510 passed | 6 / 6 | 같은 녹음 중복 전사 방지(시작·재시작 때), transcribe cancel. 9/29 중복 작업 01M3NHCK… 취소. 앱 재시작 불필요(다음 시작부터 적용) |
| 2026-09-29 15:55 | ed2fd7d (main) | 527 passed | 6 / 6 | 잠자기 방지, 수업 끝 알림, 마이크+PC 소리 동시 녹음(실제 10초 시험 OK), 녹음 버리기(D-058), 테스트의 실제 루트 사용 제거. 새 앱 재시작 필요 |
| 2026-09-29 16:40 | 0a2f9c3 (main) | 540 passed | 6 / 6 | 수업 외 녹음·옮기기(extra), 녹음 중 전사(D-059, 동의 과목·낮은 우선순위·압력 시 멈춤), 1분 미만 제외. 새 앱 재시작 필요 |
| 2026-09-29 17:12 | e9184c0 (main) | 543 passed | 7 / 7 | 실제 DB 6→7(0007 전사 옮기기) 마이그레이션, 백업 `backup\lecturehub_before_0007_20260929_171157.sqlite`, integrity ok. 정리본 HTML 전체화면(Esc 축소)·넓게·보통, 가림 기본 끔, 수업 전 회차=슬라이드+녹음. 새 앱 재시작 필요 |
| 2026-09-29 17:48 | bc2700a (main) | 543 passed | 7 / 7 | 새 앱 아이콘(소리→글)·작업 표시줄 AppUserModelID. 아이콘 캐시 새로 고침(ie4uinit -show). 새 앱 재시작 필요(녹음 끝난 뒤) |
| 2026-09-29 18:0x | 89467df (main) | 546 passed | 7 / 7 | 녹음 중 버리기(휴지통), 아이콘 도구 Python화. 새 앱 재시작 필요 |
| 2026-09-29 18:59 | f4ef13a (main) | 550 passed | 7 / 7 | eTL 과제 자동 가져오기(Canvas 개인 토큰은 Windows 자격 증명 관리자, 읽기 전용, 3시간마다). 새 앱 재시작 필요 |
| 2026-09-29 19:24 | 5a31664 (main) | 559 passed | 7 / 7 | 과제 도우미(P-018): 달력 [과제 준비] → 과제 묶음 → Claude Code `/assignment`. stable venv에 `olefile` 추가. 새 앱 재시작 필요 |
| 2026-09-29 19:45 | fc86070 (main) | 584 passed | 7 / 7 | 그스룸 예약(D-060, P-019): 사이드바 문 아이콘 → 예약·반납·정기 규칙, 앱이 켜져 있으면 끝나기 7분 전 자동반납. 스키마 변화 없음. 새 앱 재시작 필요 |
| 2026-09-29 20:1x | f7892d7 (main) | 584 passed | 7 / 7 | 그스룸 정기 예약 전용 창(사이드바 반복 아이콘: 규칙 편집·다음 예약 시도 시각·예약 기록). 새 앱 재시작 필요 |
| 2026-09-29 20:05 | 8673118 (main) | 585 passed | 7 / 7 | 마이크·PC 소리 스위치 분리(PC 소리만 녹음 가능), 수업 외 마이크+PC 짝은 한 회차, 달력 "전사로 가기"·녹음 중에는 정리본을 창 전체로 띄우지 않음. 그스룸 포함. 새 앱 재시작 필요 |
| 2026-09-29 20:16 | be4c987 (main) | 587 passed | 7 / 7 | 녹음 이어 붙이기(회차 자료 목록의 [이어 붙이기], CLI lecture join): 원본 그대로, 전사도 시간 맞춰 이어 붙임, 조각은 숨김. 새 앱 재시작 필요 |
| 2026-09-29 20:27 | f4c03f0 (main) | 587 passed | 7 / 7 | UI 간편화 1차(왼쪽 레일, 과목 트리 기본 접힘, 시작 화면 = 월 달력 + 오늘 할 일, 준비 중 버튼 제거). 서버 코드 변화 없음. 새 앱 재시작 필요 |
| 2026-09-29 20:47 | ab9bd97 (main) | 592 passed | 7 / 7 | 과제 준비 체계화(P-020): 유형 추정·과목별 지침(학기별)·inputs·문체 샘플·수업 중 AI 규정 발언·제출 규칙·플레이북. 스키마·UI·의존성 변화 없음. 새 앱 재시작 필요(켠 뒤 [과제 준비]를 이미 눌렀다면 옛 코드가 메모리에 남음) |
| 2026-09-29 21:06 | 6e73556 (main) | 594 passed | 7 / 7 | 버리기 안전장치: [되살리기]가 휴지통에서 자동으로 꺼냄, 위험한 확인 창은 Enter=취소·기본 초점 안전 쪽, 짝 버리기에 전사 수 경고, 녹음 정리에 회차·전사 문단 표시. 오늘 잘못 버린 AI 외부 강의 3개(PC 소리·전사) 복구. 새 앱 재시작 필요 |
| 2026-09-29 21:20 | 48320d9 (main) | 597 passed | 7 / 7 | 녹음 중 작은 버튼으로 나머지 소스(PC 소리/마이크)를 따로 시작·정지(따로 저장·따로 전사), 합성 엔진은 실제 라이브러리에 연결·전송 안 함. 새 앱 재시작 필요 |
| 2026-09-29 21:32 | 53781d5 (main) | 621 passed | 7 / 7 | 트랙 C: MAI 끝까지 검증·Whisper(Groq, D-061, 과목별 동의 whisper_groq) 수업 뒤 자동 실행, 작업 폴더 엔진별(jobs·jobs_whisper·jobs_mai). 새 앱 첫 시작 때 sync-jobs가 9/28 그지계 Whisper 1개·MAI 1개를 등록하고 그 회차 사용본이 새 MAI로 바뀜(정책, 사용자 선택 아님). 새 앱 재시작 필요 |
| 2026-09-29 21:37 | 24a9cf1 (main, ui-dock 62838ff 포함) | 621 passed | 7 / 7 | UI 2차: [녹음할 소리 ▾] 메뉴 하나(마이크/PC 소리/둘 다 + 장치), 일시정지·중요·버리기는 녹음 중에만, 달력 날짜 칸. 작은 [+ 소스] 버튼 유지. 새 앱 재시작 필요 |
| 2026-09-29 21:48 | 03f32c7 (main) | 622 passed | 7 / 7 | 합성 엔진 out_dir 가드(표지 없는 라이브러리 아래면 녹음 거부), 과제 파일 ruff 정리. 새 앱 재시작 필요 |
| 2026-09-29 21:54 | 7f46ee5 (main) | 626 passed | 7 / 7 | 트랙 C 후속: 원격 전사 동의 전 과목("*", D-062), 녹음 중 Whisper(D-063), MAI 조각당 1회(D-064). 몇 분 앞서 다른 세션이 올린 1877bdb를 되돌려 버림 → 바로 아래 줄에서 바로잡음 |
| 2026-09-29 22:01 | 1877bdb (main) | 628 passed | 7 / 7 | [이 회차 버리기](헤더 휴지통·정리본 바·사이드바 우클릭), 회차 번호 한 곳에서 계산(lectures.ordinal). 7f46ee5 포함. 새 앱 재시작 필요 |
| 2026-09-30 03:57 | b4e82eb (main) | 632 passed | 7 / 7 | 전사 엔진 화면: 상단 칩에 Google·Whisper·MAI 한도(누르면 자세히), 회차의 녹음별 엔진 줄과 [실행]/[다시], MAI 대화상자 새 흐름. 트랙 C API(c6ea229) 포함. 새 앱 재시작 필요 |
| 2026-09-30 04:08 | c7da535 (main, rec-ux 병합) | 639 passed | 7 / 7 | 녹음 개선(D-065, P-022): 녹음 중 [버리기]가 따로 붙인 소스도 버림, 모든 소스가 15분 조용하면 자동 정지·저장(5분 알림에 시각 표시), 다른 과목 다음 수업 10분 전 전환 제안, 일시정지 10분 알림, 알림 소리·작업 표시줄 깜빡임·미니 창 버튼, 큰 창을 닫으면 미니 창, 녹음마다 [자르기], 달력 하나로. 새 앱 재시작 필요 |
