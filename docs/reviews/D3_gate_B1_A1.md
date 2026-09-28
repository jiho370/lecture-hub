# D3 재검토 관문 — B-1(코어·파서), A-1(녹음기)

- 검토: Claude, 2026-09-28 밤(내일 10:05 수리학 수업 전). 기준: 명세 §6.1 불변식, §13 테스트, §8.14C/§8.18 정직성, codex_prompts §6.
- 대상: main `75d6b68`(track-b `45b61ed` + track-a `78f1c69`).
- 심각도: **차단**(내일 수업을 막음) / **중요** / **사소**. 차단 항목은 track-a에서 바로 고쳤다(`b814fe2`).

## A-1 녹음기

### 우선 확인 항목 결론

| 항목 | 결론 | 근거 |
|---|---|---|
| 콜백 블로킹 | 문제 없음 | `session.py` `_callback`은 `put_nowait`와 카운터만 쓴다. 파일 IO·numpy·출력이 없다. `qsize()`의 짧은 뮤텍스는 무시할 수준이다. |
| 큐 초과 시 동작 | 누락 샘플을 세고 `partial=true`로 표시한다(정직). 큐가 작았다 → **고침**(A2). 누락 위치 기록은 남은 과제다(A5). | `test_queue_bounded_and_drop_count_explicit` |
| 공유 모드 | 문제 없음 | 배타 모드 플래그나 host-specific stream info를 쓰지 않는다. A-1 실기기에서 Windows 녹음기와 동시 캡처를 확인했다. |
| Ctrl+C 시 stop.json | Ctrl+C·Ctrl+Break는 보장된다. **창 닫기는 보장되지 않았다** → **고침**(A1) | 아래 A1 |
| 세그먼트 복구 | 마지막 세그먼트 길이 필드만 고친다. 원본 PCM은 보존하고 stop.json을 만들어 내지 않는다(정직). 좁은 예외 하나가 있다(A7). | STOP-002/006 테스트 |
| 2채널 → 모노 위상 상쇄 | **이 장치에서는 위험 없음**(실측) | 실제 "마이크 배열" 8초 캡처를 메모리에서만 분석했다. L/R 상관 +0.997, 최대 상관 지연 0, 표본 61% 동일, 모노 대 채널 에너지 −0.01 dB(대역별 −0.2 dB 이내). 드라이버가 처리된 같은 신호를 두 채널에 보낸다. 다른 장치를 대비해 `stereo_mix_loss_db` 감시를 추가했다(A3b). |

### 지적 목록

| # | 심각도 | 파일:줄(검토 시점) | 문제 | 재현/근거 | 조치 |
|---|---|---|---|---|---|
| A1 | **차단 → 고침** | `recorder/cli.py:54` | 콘솔 창을 닫거나(X) 로그오프하면 stop.json 없이 프로세스가 죽는다. CRT는 CTRL_CLOSE를 SIGBREAK로 바꾸지만, 핸들러가 반환되는 즉시 Windows가 프로세스를 끝낸다. 그래서 Python 쪽 처리가 돌 기회가 없다. 원클릭 사용자는 창을 닫기 쉽다. | 원리: SetConsoleCtrlHandler 계약 | `console.CloseGuard`가 정지를 요청하고, stop.json이 쓰일 때까지 핸들러에서 최대 4.5초 기다린다. `user_stop / estimated / trigger=console_close`로 기록한다. **실측**: conhost 창에 WM_CLOSE → 0.19초 만에 종료, stop.json 정상. 테스트 `test_console_close_writes_stop_json_before_handler_returns`. |
| A2 | 중요 → 고침 | `recorder/session.py:21` | 큐 128블록은 48 kHz·1024프레임 기준 약 2.7초다. fsync 지연이나 백신 검사가 이보다 길면 소리가 빠진다. | 계산 | 2048블록(약 43초, 스테레오 약 8 MiB)으로 늘렸다. |
| A3 | 중요 → 고침 | `recorder/devices.py` | 장치 ID가 바뀐다(A-1 때 12, 오늘 밤 9). AirPods를 연결하면 기본 입력이 핸즈프리 마이크로 바뀔 수 있다. | `recorder devices` 출력 | `record --device-name`(부분 일치, 대소문자 무시)을 추가했다. 일치가 여럿이면 거부하고 추측하지 않는다. |
| A3b | 사소 → 추가 | `recorder/levels.py` | 모노로 합칠 때 위상 상쇄를 감지하지 못한다. | — | `MixMonitor`를 추가했다. −60 dBFS 이상 구간만 heartbeat/stop.json의 `stereo_mix_loss_db`에 기록한다(0≈같은 신호, −3≈무상관, ≪−6≈상쇄). |
| A4 | 사소 → 고침 | `recorder/cli.py:91` | 레벨 줄을 `ljust(130)`로 채워 conhost 기본 120칸에서 줄바꿈된다. | — | 창 폭에 맞춰 자르고 한글을 2칸으로 센다. |
| A5 | 중요 | `recorder/session.py:_callback` | 큐가 넘쳐 버린 블록의 **위치**가 기록되지 않는다. 뒤쪽 소리가 앞당겨져 Windows 녹음본과 시각이 어긋난다. 총 개수만 남는다. | 코드 | 제안: 버린 길이만큼 무음을 넣어 시간축을 유지하고 RecordingAnomaly(from_ms,to_ms)로 기록한다. "무음 삽입"과 "생략" 중 무엇을 할지 **결정 필요** → A-2. |
| A6 | 중요 | `recorder/cli.py` 루프 | 장치가 제거·무효화되면 PortAudio가 `is_active=True`인 채 콜백만 멈출 수 있다. 그러면 원인 기록 없이 무음이 이어진다. 30초 뒤 "오디오 데이터 없음" 경고만 뜬다. | 코드 | A-2(장치 알림 → `device_lost`, 자동 재연결) 범위. 내일은 Windows 녹음기가 백업한다. |
| A7 | 사소 | `recorder/segments.py:_open_segment` | 새 세그먼트 파일을 만든 뒤 헤더 44바이트를 쓰기 전에 죽으면 마지막 파일이 44바이트 미만이 된다. 그러면 `recover` 전체가 "불완전한 WAV 헤더"로 실패한다. 창은 분당 마이크로초 수준이다. | 코드 | 제안: stop.json이 없고 마지막 세그먼트가 44바이트 미만이면 빈 세그먼트로 보고 헤더를 다시 쓴다(PCM 손실 없음). |
| A8 | 사소 | `recorder/session.py:stop` | PortAudio 상태 플래그가 한 번만 떠도 세션 전체가 `partial`이 되고 종료 코드가 1이 된다. 정직하지만 원클릭 화면에는 "불완전"으로만 보인다. | 코드 | 개수를 함께 보여 준다(현재 레벨 줄에 표시됨). 분류는 A-2에서 한다. |
| A9 | 참고 | — | 절전·덮개 닫기는 처리하지 않는다(A-2). 녹음 중에는 덮개를 열어 둔다. | — | quickstart에 적었다. |

정직성 점검: recover는 `process_killed/estimated` 또는 `unknown`만 쓰고 확정으로 표시하지 않는다(OK). finalize는 `input_partial`을 이어받는다(OK). 창 닫기는 누가 닫았는지 증명할 수 없어 `estimated`로 기록했다.

## B-1 코어·파서

| # | 심각도 | 파일:줄 | 문제 | 재현/근거 | 제안 수정 |
|---|---|---|---|---|---|
| B1 | 중요 | `parsers/_blocks.py:10` | `TIME_LINE`이 본문 줄이라도 "MM:SS␠텍스트"로 시작하면 새 세그먼트로 자른다. 시각이 거꾸로 가는 세그먼트가 생겨 QA(monotonic)와 Canonical 정렬을 깬다. | `daglo.parse("00:01 \n합성.\n10:30 에 다시 모입니다.\n00:05 \n다음.\n")` → start_ms 1000, **630000**, 5000 | 엔진별로 타임스탬프 줄 형식을 좁힌다(다글로·Transcribe·MAI는 시각만 있는 줄). 또는 직전보다 크게 뒤로 가거나 앞으로 튀는 시각을 본문으로 되돌리고 경고한다. 26-2 실제 파일로 회귀를 확인한다. |
| B2 | 사소 | `parsers/_blocks.py:9` | `\[?…\]?`가 짝이 안 맞는 `[00:01`을 받아들인다. 그 뒤 `parse_timestamp`가 거부해서 **파일 전체**가 TranscriptParseError로 실패한다. | `mai.parse("[00:01\n[S1] 합성\n")` → 오류 | 정규식에서 괄호 짝을 강제한다(`\[…\]` 또는 괄호 없음). |
| B3 | 사소 | `parsers/detect.py:128` | Transcribe 판별이 "UTF-8 BOM + CRLF + 시각"뿐이다. 메모장 등으로 다시 저장한 다글로 파일(BOM 추가)이 `gemini_transcribe`로 잘못 판별될 수 있다. | 코드 | 판별 근거를 결과에 남기고, 약한 근거면 `unknown` + 사용자 확인으로 둔다. |
| B4 | 확인(OK) | `migrations/0001_init.sql:575-632` | Event UPDATE/DELETE/REPLACE 차단, Transcript·TranscriptSegment·MediaAsset(master) 불변 트리거, sha256 UNIQUE, 시각 INTEGER ms, 표시 floor(TIME-001) | 테스트 108개 | — |
| B5 | 사소 | `recorder/paths.py` ↔ `core/paths.py` | 26-2 쓰기 경계(`_lecturehub` 밖 금지) 검사가 recorder에만 하드코딩돼 있다. core에는 검사가 없다. 트랙마다 따로 만들면 누락이 생긴다. | 코드 | B가 `core.paths.ensure_writable(root)`를 제공하고 모든 트랙이 쓰도록 요청. |
| B6 | 참고 | 테스트 | 컷라인 "반드시" 가운데 녹음기 STOP-003~005/008(A-2), 전사 AUTO-STT·QUOTA·TQA·CONSENT(C-1), CUE·PROB·QUIZ(D-1)는 해당 트랙이 아직 병합되지 않아 없다. | `grep` 결과: CANON-001 DEDUP-001 EVENT-001 INGEST-005 PARSE-001~005 REC-AB-001 SLIDE-001 STOP-001/002/003/006 TIME-001~003 | 각 트랙 병합 때 확인. |

B-1 형식 점검: 파서 CLI는 내용을 출력하지 않는다(OK). 픽스처는 합성 문장이다(OK). 파서는 원본을 읽기만 한다(OK).

## 다음 조치
- A5·A6·A7 → A-2에서 처리(A5는 결정 필요, DECISIONS에 제안으로 올릴 것).
- B1·B2·B3·B5 → track-b에 요청(B-2 진행 중이라 이번에는 고치지 않음).
