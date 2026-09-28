# transcribe.ps1 이식 노트 (C-1)

원본: `C:\Users\JH\Documents\대학\26-2\transcribe.ps1`(읽기만 함). 이식 대상: `src/lecturehub/transcription/`.
API 키 값은 스크립트에도, 이 문서에도 없다. 키는 keyring(`lecturehub`/`gemini`) → 환경변수 `GEMINI_API_KEY`(프로세스 → Windows 사용자 범위) 순서로 읽는다.

## ps1 동작 정리

| 항목 | transcribe.ps1 | 이식(`transcription/`) |
|---|---|---|
| 엔드포인트 | `https://generativelanguage.googleapis.com` `POST /upload/v1beta/files`(resumable start) → 업로드 URL에 `upload, finalize` → `GET /v1beta/files/<id>`로 PROCESSING 대기 → `POST /v1beta/interactions` → `DELETE /v1beta/files/<id>` | 같음(`gemini.py`). httpx 사용. 삭제는 실패해도 무시(ps1과 같음) |
| 모델 | `gemini-3.5-transcribe`(기본), agy 엔진은 `gemini-3.1-pro-high` | `gemini-3.5-transcribe`만 이식. agy(구독 CLI) 경로는 이식하지 않음 |
| 요청 본문 | `input=[{type:audio, uri, mime_type}]`, `generation_config.transcription_config={language_codes:["ko-KR"], mode:{type:verbatim, timestamp_granularities:["word"]}}` | 같음. 프롬프트 문장은 없다(transcribe 모델은 설정으로만 동작) |
| 응답 | `steps[].content`에서 text가 있는 첫 항목, `annotations[type=word_info]`의 `start_offset`("12.3s"), `start_index`(UTF-8 **바이트** 위치) | 같음. **`content`는 배열**이다(아래 교훈 L-001) |
| 문단 | 단어 시각 기준 ≥60초이고 직전 단어가 `.?!`로 끝나면, 또는 ≥90초면 새 문단. 바이트 위치로 원문을 잘라 문장부호 보존 | 같음(`paragraphs()`) |
| 조각 | ffmpeg `-f segment -segment_time 1200`(고정 20분), `-af dynaudnorm=f=150:g=15 -ac 1 -b:a 64k` mp3. 짧은 녹음도 transcribe 엔진이면 전처리 | 무음 인식 조각(§8.3): 균등 명목 경계 ±30초 안의 가장 긴 무음 가운데. 조각 최대 길이는 넘지 않도록 탐색 범위를 줄인다. 전처리 필터는 같다 |
| 오프셋 | 조각 번호 × 20분(명목) | **실제 경계 ms**(`add_chunk_offset`), TIME-002 |
| 시각 표시 | `Format-Clock`: `[math]::Floor` 초, 1시간부터 `HH:MM:SS` | `clock_text()` 같은 규칙(floor) |
| 429 | 본문에 "per minute"이면 "retry in Ns"+5초(없으면 65초) 대기, 최대 10회. 그 외 429는 `QUOTA:`로 중단 | 분당: `retry in`/`retryDelay`/Retry-After + 5초, 없으면 65초부터 지수(최대 600초), 최대 10회. 일일: `waiting_for_quota`(작업 보존, `resume`으로 이어서) |
| 5xx | 15·30·45초 후 재시도(최대 3회) | 프리셋 `auto_retry.transient_errors`=2: 15·30초 후 재시도, 그다음 그 조각만 `failed`. `resume`은 실패 조각만 다시 보낸다(AUTO-STT-002) |
| 검사 | 분당 <100자(≥3분) 잘림 경고, 끝 40문장 중 2종 이상 반복 경고, 20자 미만 빈 결과 | 같은 규칙 + 단조성(역행·조각 길이 초과) + 커버리지(마지막 문단 시작이 끝보다 3분 넘게 앞). 단조성 실패는 자동 1회 재실행(AUTO-STT-004) |
| 빈 조각 | `[이 구간은 전사 결과 없음 — 소리가 작거나 말이 없음]` 줄 | 같음 |
| 출력 | `전사본\<과목>\<녹음 이름>.txt`, `Out-File -Encoding utf8`(PS 5.1: BOM, 본문 LF, 끝 CRLF) | `_lecturehub\out\<녹음 이름>.txt`(BOM + 전부 CRLF). **기존 전사본 폴더에는 쓰지 않는다**. 같은 이름이 있으면 ` (2)` |
| 실패 보존 | `전사본\_실패_<이름>.txt`(부분 결과) | 조각별 원시 응답 전부(`jobs\<id>\raw\chunk_NN_tryK.json`, 거부된 재실행 포함) |
| 기록 | `전사본\_전사기록.csv` | `jobs\<id>\state.json`(상태·이벤트·지표). DB 연결은 C-2 |

## 추가한 것 (ps1에 없음)
- 제공자×과목 동의(CONSENT-001, `_lecturehub\consent.json`). 동의 전에는 업로드 0건.
- 하루 요청 원장(`_lecturehub\quota.json`, QUOTA-001). 리셋 시각은 [미정] D-024라서 로컬 날짜로 세고, 다음 가능 시점은 항상 "추정"으로 표시한다.
- 녹음 중이면 실행을 거부한다(AGENTS §2.7, `--force`로 무시).
- `transcribe reparse <job>`: 저장된 원시 응답으로 파싱·QA·병합을 다시 한다(API 호출 없음).
- `transcribe plan <audio> --provider mai`: MAI용 40k/16k/모노 mp3 조각과 `manifest.json`(업로드 없음).

## 명령
```
.venv\Scripts\python.exe -m lecturehub transcribe run "<녹음>" [--course 과목] [--dry-run-1min]
.venv\Scripts\python.exe -m lecturehub transcribe status <job>
.venv\Scripts\python.exe -m lecturehub transcribe resume <job>
.venv\Scripts\python.exe -m lecturehub transcribe reparse <job>
.venv\Scripts\python.exe -m lecturehub transcribe plan "<녹음>" --provider mai
```
