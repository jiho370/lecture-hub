# Lecture Hub — 현실화 계획 v3

> **이 문서의 위치**
> - v2(`reference/Lecture_Hub_Project_Handoff_v2.md`)는 제품 철학과 녹음 요구사항을 정리한 문서다.
> - v3는 26-2학기(9/1~9/28)에 실제로 돌린 파이프라인의 실측 결과를 반영해 v2를 **구체화하고, 충돌하는 부분은 덮어쓴다.**
>   근거 문서는 `reference/pipeline_lessons_2026-2.md`(구조·시행착오), `reference/lecture_material_matching_2026-2.md`(녹음↔자료 매칭 실례)다.
> - v2와 v3가 다르면 **v3를 따른다.** v3에 언급이 없는 v2 항목(DRM 비목표, UI 원칙, 화면녹화 후순위, 개인정보, 성능 원칙)은 그대로 유효하다.
> - 표기: **[결정]** 실측으로 확정 · **[권고]** 근거 있는 추천(PoC로 확인 후 확정) · **[미정]** 검증 전 결정 금지
>
> 작성: 2026-09-28

---

## 0. 한 페이지 요약

v2는 "녹음기를 잘 만드는 것"에서 출발했다. 하지만 한 달 동안 파이프라인을 돌려 보니 **시간을 가장 많이 잡아먹은 건 녹음 이후 단계**였다.
녹음 분류, 조각 내기, 여러 엔진으로 전사하기, 전사본끼리 대조하기, 자료 매칭, 노트 QA가 그 단계다.
녹음도 앱 하나에서만 나오지 않는다. 노트북 녹음기, 휴대폰 다글로, 카톡으로 받은 휴대폰 녹음, 클로바노트가 섞여 있다.

그래서 v3의 핵심 방향 전환은 다음 다섯 가지다.

1. **"녹음 앱"이 아니라 "강의 처리 허브".** 녹음 파일이 어디서 왔든 받아들이는 **Ingest(수집·분류)**가 MVP의 첫 기능이다. 앱 자체 녹음은 여러 입력원 중 하나가 된다.
2. **전사는 단일 엔진이 아니라 다중 엔진 오케스트레이션.** 역할은 이렇게 나눈다.
   - Gemini 3.5 Transcribe(자동)는 **시간축**을 담당한다.
   - MAI-Transcribe-2(반수동)는 **내용**을 담당한다.
   - 다글로와 클로바노트는 **가져오기 전용**이다.

   이 역할 분담은 실측으로 확정된 사실이다.
3. **Smart Split은 추상적인 기능이 아니라 제공자별 프리셋이다.** 실제 수치가 이미 있다.
   - MAI: 10 MB 제한 → 30분 · 40 kbps · 16 kHz · 모노 mp3
   - Transcribe: 20분 조각, 하루 25회
4. **기존 26-2 폴더를 옮기지 않고 그 자리에서 색인한다(index-in-place).** 이미 약 25개 강의의 녹음·전사본·노트가 있다. 첫 버전은 이것을 읽기만 해도 검색·현황판으로 바로 쓸모가 생긴다.
5. **CLI 우선 코어, GUI는 그 위에.** 지금 파이프라인은 Claude 세션이 스크립트를 부르는 방식으로 돈다. 앱 기능이 CLI로도 노출돼야 Claude Code나 Codex가 계속 운전할 수 있다.

녹음 신뢰성(v2의 1순위)은 버리지 않는다. 다만 **녹음 PoC를 병렬 스파이크로 돌리고**, 사용 가치는 Ingest·전사·검색에서 먼저 낸다.

---

## 1. 현재 파이프라인 (As-Is) 요약

```
[녹음] 노트북 Windows 녹음기(.m4a) · 휴대폰 다글로 · 카톡으로 받은 휴대폰 녹음 · 클로바노트
   │  sort_recordings.ps1 (시간표.csv 기준 분류) / 다글로 원본 수동 다운로드
   ▼
녹음본\<과목>\yy.M.d 과목.m4a  (+ _이동기록.csv)
   │
   ├─ 자동: transcribe.ps1 -All → Gemini 3.5 Transcribe(무료 API), 20분 조각, dynaudnorm
   │        → 전사본\<과목>\yy.M.d 과목.txt
   └─ 수동: MAI playground(Claude in Chrome로 반자동), 30분·40kbps·16kHz·모노 mp3 조각
            → _mai조각\<녹음명> #n.txt → 병합 → yy.M.d 과목 (MAI).txt
   │
[자료 매칭] etl_수집.js(Canvas API) 업로드 시각 + 강의계획서 진도 + 전사 핵심어 빈도 + 쪽 대조
            → 강의자료_매칭.md (쪽 범위 + 확신도 ◎○△ + 근거)
   │
[강의노트] Transcribe로 섹션 시각 → MAI로 내용 대조·보강 → num_check 등 검사 → Playwright QA
            → <과목>\...강의노트.html (빌드스크립트\build_<약어>_<MMDD>.py, 백업\)
```

### 실측 수치 (설계 입력값)

| 항목 | 값 | 출처 |
|---|---|---|
| 엔진 오류율(6세트 평균, 쌍별 불일치 최소제곱 추정) | MAI 5.8% · 다글로 10.4% · Transcribe 11.7% | 시행착오 §4 |
| Transcribe 한도 | 하루 25회(20분 조각 ≈ 8.3시간), 분당 1만 토큰 | §3-1 |
| Transcribe 속도 | 64.7분 → 약 4.4분 | §4 |
| MAI 업로드 제한 | 1회 10 MB → 30분·40 kbps·16 kHz·모노(약 8.8 MB) | §3-3 |
| MAI 처리량 | 조각당 20~25초, 하루 30조각(11시간 40분)까지 막힘 없음 | §3-3 |
| MAI 비결정성 | 같은 음성도 돌릴 때마다 5~7% 다름 | §3-3 |
| 무음에 가까운 구간 | -47 dB 구간 → Transcribe 빈 결과 → dynaudnorm으로 해결 | §3-2 |
| 통째 전송의 실패 | Gemini 3.1 Pro 64분 통째 → 뒤 약 4분 누락, 오류 31.8% | §3-1, §4 |
| 누적 규모(9/1~9/28) | 6과목, 녹음 약 25건, `_mai조각` 약 80개 | 매칭표, §2 |

---

## 2. v2 가정 → 실측 → v3 판단

| # | v2의 가정 | 실제로 드러난 것 | v3 판단 |
|---|---|---|---|
| 1 | 앱이 녹음의 주 입력원 | 녹음은 노트북 녹음기·다글로·카톡·클로바에서 들어온다. 휴대폰 녹음은 앞으로도 계속된다 | **[결정]** Ingest가 MVP 1번이다. 앱 녹음은 입력원 중 하나 |
| 2 | 파일명·날짜는 쉽게 얻는다 | 수정 시각은 자정을 넘기면 하루 밀린다. 다글로 m4a에는 녹음 시각 태그가 없다. 카톡 파일명은 「서울대학교 26.m4a」처럼 정보가 없다 | **[결정]** 날짜·과목은 여러 근거로 **추정**한 뒤 확신도를 붙인다. 애매하면 "확인 대기함"에 보류한다 |
| 3 | MP3 64/96/128 kbps 중 기본값을 벤치마크 | 최고 정확도(MAI 5.8%)가 **40 kbps·16 kHz·모노**에서 나왔다 | **[결정]** 마스터와 **제공자별 파생본을 분리**한다. **[미정]** 마스터 비트레이트는 32~96 kbps 범위로 재벤치마크 |
| 4 | Smart Split은 무음 지점 찾기 중심 | 실제 제약은 제공자별로 다르다. 크기(MAI 10 MB)와 품질(Transcribe는 20분을 넘기면 뒤가 빠짐) 모두 문제였다 | **[결정]** 제공자 프리셋에 크기·길이·코덱을 둔다. 무음 경계는 그 안의 부가 최적화 |
| 5 | 전사 엔진 하나를 붙이면 됨 | 엔진마다 틀리는 방식이 다르다. 시간축은 Transcribe, 내용은 MAI를 기준으로 쓰는 게 확정됐다 | **[결정]** Transcript에 엔진·역할을 기록한다. 한 강의에 여러 전사본이 있는 게 기본 상태 |
| 6 | 전사 결과는 믿을 만함 | 조각 하나의 타임스탬프 붕괴, 끝부분 반복 루프, MAI 조기 종료(27분 녹음이 23분에서 끝남), 대화·작은 소리 누락이 모두 있었다 | **[결정]** 전사 QA(커버리지·단조성·반복·밀도 검사)를 자동으로 돌린다. 재시도는 조각 단위 |
| 7 | 기존 파이프라인 인터페이스는 추후 확인 | 인터페이스가 이미 있다. 파일명 규칙 `yy.M.d 과목`, 엔진 꼬리표 `(MAI)`, 4가지 전사 포맷, CSV 로그 | **[결정]** 기존 규칙을 읽고 쓰는 **호환 계층**을 둔다. 내부 진실은 DB에 둔다 |
| 8 | 자료 연결은 AI 정렬 기능(후순위) | 매칭표는 이미 손으로 돌리고 있다. 근거는 eTL 업로드 시각·계획서·핵심어·쪽 대조이고, 결과는 쪽 범위와 확신도다 | **[결정]** 자료 매칭 보조를 MVP 후반에 넣는다. LLM 없이 어휘 매칭으로 충분하다 |
| 9 | 노트 생성은 기존 파이프라인에 넘김 | 노트는 Claude가 규칙(`lecture-notes-html` 스킬)과 빌드 스크립트로 만든다. "이미 만든 노트 재생성 금지", 백업, `[MAI 대조]` 덧붙임 규칙이 있다 | **[결정]** 앱은 **노트 작업 묶음(Note Job)**을 만들어 CLI 에이전트에 넘긴다. 결과 버전 관리와 QA는 앱이 맡는다 |
| 10 | 브라우저 자동화로 제공자 연결 | MAI 자동화가 가장 취약했다. 탭이 화면 뒤에 있으면 실패했고, 업로드 실패 시 그 자리를 눌러 마이크 녹음이 켜진 적도 있다 | **[결정]** MVP의 MAI는 **반수동 보조**(조각 준비 + 붙여넣기/다운로드 감시)로 한다. 완전 자동화는 앱 범위 밖 |
| 11 | 기술 스택 Tauri/Rust 후보 | 기존 도구가 전부 Python·PowerShell·JS다. 개발은 AI 에이전트가 한다 | **[권고]** Python 코어 + WebView2 UI. 녹음 PoC 결과로 확정(§6) |
| 12 | 강의 자동 감지는 먼 미래 | `시간표.csv`(폴더,과목,요일,시작,종료)가 이미 있다. 휴강·일정 변경도 실제로 생겼다(추석 휴강, 그지계 수요일 대체) | **[결정]** Course·Schedule을 DB에 두고 녹음 분류·"빠진 녹음" 감지에 바로 쓴다 |
| 13 | PowerShell 스크립트 재사용 | BOM 누락, `[int]` 반올림 버그가 결과를 조용히 망쳤다 | **[결정]** `.ps1`은 Python으로 이식하고 버그를 회귀 테스트로 박제한다. Python 도구는 먼저 감싸서(wrap) 쓴다 |

---

## 3. 제품 범위와 우선순위 (v2 §0 핵심 우선순위 대체)

1. **Ingest**: 어떤 출처의 녹음이든 받아 과목·날짜·교시를 추정하고, 확인을 받은 뒤 강의에 연결한다
2. **기존 학기 색인**: 26-2 폴더의 녹음·전사본·자료·노트·매칭표를 읽어 Lecture 단위로 묶는다
3. **전사 오케스트레이션**: 제공자 프리셋별 조각 생성, Transcribe 자동 큐(한도 관리), MAI 반수동 보조, 가져오기 전용 엔진, 전사 QA
4. **검색과 현황판**: 전사본 전문 검색(타임스탬프로 이동), 강의별 상태(녹음/전사/매칭/노트), 빠진 녹음 표시
5. **녹음 신뢰성**: 마이크·WASAPI loopback, 사전 점검, 진행 중 감시, 복구 가능한 저장 (v2 §4 그대로). 병렬 PoC로 시작
6. **자료 수집·매칭 보조**: eTL 자료 수집, 쪽 범위 매칭 제안과 근거
7. **노트 작업 묶음 + QA**: 에이전트 CLI에 넘길 묶음 생성, 결과 버전 관리, 자동 QA
8. 학습 작업공간(재생·전사·슬라이드 동기화), 북마크 보강, AI Q&A
9. 화면 녹화 (v2와 같이 최후순위)

---

## 4. 도메인 모델 (v2 §17 구체화)

모든 ID는 내부 안정 ID(ULID 등)로 둔다. 파일명은 메타데이터의 출처가 아니라 **표시·호환용**이다.

```text
Course          id, code(수리학/저수지/생환공/그지계/회계원리/독일어), folder_name, abbr(su/rw/sh/gj/de), term("26-2")
Schedule        course_id, weekday, start, end, location?          ← 시간표.csv
ScheduleException course_id?, date, kind(휴강/보강/대체/시간변경), note   ← 추석 휴강, 그지계 수요일 대체
Lecture         id, course_id, date, session_index(1교시/2교시 또는 1,2), title?, status_flags
                  예) 2026-09-10 생환공 1교시(축산) / 1(CFD 개론) / 2(실습) → 같은 날 Lecture 3개

MediaAsset      id, lecture_id?, path, sha256, duration_ms, codec, sample_rate, channels, bytes
                origin(app_mic | app_loopback | win_recorder | daglo | kakao_phone | clova | other)
                device_hint(laptop | phone), is_master, derived_from?, preset_id?
                recorded_start(시각), recorded_start_confidence(exact|high|medium|low), start_evidence(텍스트)
                partial(도중 시작/도중 끝 여부), loudness_profile(분당 LUFS/RMS 요약)
IngestItem      id, source_path, suggested_course/date/session, confidence, evidence[], state(pending|confirmed|held|rejected)
MoveLog         from_path, to_path, at, estimated_start, estimated_end   ← _이동기록.csv 호환 (되돌리기)

ChunkPlan       id, media_id, preset_id, chunks[]: {index, start_ms, end_ms, path, bytes}
Transcript      id, lecture_id, media_id, engine(gemini_transcribe|mai|daglo|clova|whisper|manual),
                engine_version?, role(timeline|content|reference), chunk_plan_id?, status, source_file?, created_at
TranscriptChunkRun  transcript_id, chunk_index, attempt, status, error?, raw_output_path, qa_flags[]
TranscriptSegment   transcript_id, start_ms, end_ms?, speaker?, text, chunk_index
TranscriptQA    transcript_id, kind(coverage|monotonic|repetition|density_gap|empty_chunk), detail, severity

Material        id, course_id, path, sha256, kind(pdf|pptx|hwp|xlsx|zip|...), title,
                etl_file_id?, etl_uploaded_at?, etl_module?, page_count
MaterialPage    material_id, page_no, text, image_path?          ← 쪽 단위 검색·매칭용
MaterialMatch   lecture_id, material_id, page_from, page_to, confidence(◎|○|△|—),
                evidence[](etl_upload|syllabus_week|term_overlap|keyword_freq|existing_note|user), provenance(user|heuristic|ai)
Syllabus        course_id, week, topic, planned_date?

StudyArtifact   id, lecture_ids[], path, kind(lecture_note|lab_note|summary), version, parent_version?,
                build_script_path?, mode(new|append_mai_check), created_by(user|claude|codex), qa_status
ProcessingJob   id, kind, lecture_id?, state(queued|running|waiting_user|done|failed), attempts, log_path
QuotaLedger     provider, date, requests, audio_seconds, tokens?   ← _전사기록.csv 호환
Bookmark        lecture_id, media_id, offset_ms, label?          (v2 §9 그대로)
AlignmentAnchor (v2 §11 그대로. provenance 필드는 MaterialMatch와 같은 체계)
```

**핵심 불변식**
- 원본 녹음(`is_master=true`, 가져온 원본 포함)은 **절대 재인코딩하거나 덮어쓰지 않는다.** 음량 보정·조각은 전부 파생본에만 한다.
- 모든 시각은 **정수 밀리초**로 저장한다. 조각 오프셋은 `chunk.start_ms`에서만 온다. 표시용 포맷팅은 내림(floor)이며 반올림하지 않는다.
- 같은 sha256의 파일은 한 번만 등록한다(다글로 파일과 바이트까지 같았던 중복 전사본 사례).

---

## 5. 모듈별 설계

### 5.1 Ingest (수집·분류) — `sort_recordings.ps1` 대체

**입력 감시 폴더**(설정 가능)
- `Documents\소리 녹음`(Windows 녹음기)
- 다운로드 폴더(다글로 원본, 카톡 PC 저장)
- 수동 드래그앤드롭

**날짜·과목 추정 규칙** (각 근거에 가중치를 주고 확신도를 계산)

| 근거 | 비고 |
|---|---|
| 앱 녹음 메타데이터 | exact. 앱으로 녹음하면 시작 시각을 직접 기록하므로 추정 문제가 사라진다 |
| 파일 **생성** 시각 + 길이 → 시간표 겹침 | 수정 시각은 쓰지 않는다(자정 넘김 문제) |
| 다글로 제목 / 파일명 속 날짜 | `26.9.9 독일어`처럼 파일명과 시간대가 충돌하면 **보류** |
| 길이 vs 수업 시간 | 도중 시작·도중 끝 녹음은 partial로 표시 |
| (전사 후) 전사본 내용 단서 | 예: "지난주하고 요번 주", 대피훈련 안내방송. 사용자 확인용 근거로만 쓴다 |

**흐름**: 감지 → 해시 중복 검사 → 추정 → **확인 대기함**(근거와 함께 제안) → 사용자 확인 → 이동/복사 + MoveLog → Lecture 연결.
확신도가 높고 규칙이 명확한 경우만 자동 확정 옵션을 둔다(기본값은 끔).

**빠진 녹음 감지**: Schedule − ScheduleException으로 "수업이 있었던 날"을 만든다. 여기에 녹음이 없으면 현황판에 표시한다(예: 9/21 그지계).

### 5.2 녹음 (v2 §2~§4 유지, 구체화)

- **저장 구조 [권고]**: 캡처는 장치 네이티브(보통 48 kHz)로 받는다.
  - 1분 단위 WAV 세그먼트로 저장한다(모노 16-bit 기준 약 346 MB/시간, 임시).
  - 정상 종료 시 이어 붙여 마스터로 인코딩하고, 길이를 검증한 뒤 세그먼트를 삭제한다.
  - 비정상 종료 시 다음 실행에서 세그먼트로 복구를 제안한다.
- **녹음 프로세스 분리**: UI가 죽어도 녹음은 계속되게 녹음기를 별도 프로세스로 둔다. UI와는 로컬 IPC로 레벨·상태만 주고받는다.
- **메타데이터**: 시작 시각(로컬+UTC), 장치명, loopback 여부, 선택된 Course/Lecture를 녹음 시작 순간에 DB와 사이드카 JSON에 동시에 기록한다.
- **건강 점검 임계값 [미정, 초기 보정값 있음]**: 실측 데이터 한 점이 있다. -47 dB 수준 구간에서 Transcribe가 빈 결과를 냈다.
  초기 경고선은 "지속 RMS가 이 근처" 정도로 두고, 실제 강의실 녹음 5건 이상의 분당 레벨 분포로 확정한다.
  단위 기준(dBFS, LUFS, ffmpeg mean_volume)을 먼저 통일할 것.
- **가져온 녹음에도 사후 점검**: 분당 음량 프로파일을 계산해 조용한 구간을 타임라인에 표시한다. 조각을 만들 때는 dynaudnorm을 **파생본에만** 적용한다.
- **휴대폰 녹음은 계속된다**: 앱 녹음과 휴대폰 녹음이 **같은 수업에 둘 다** 있을 수 있다. 한 Lecture에 MediaAsset 여러 개를 허용하고, 사용자가 주 음원을 고른다.
- 참고 관찰: 노트북 녹음 세트에서 Transcribe가 5~7%, 휴대폰(다글로) 녹음 세트에서 13~18%였다. 수업·기기가 섞여 있어 인과로 단정할 수는 없다. 앱 녹음과 휴대폰 녹음을 같은 수업에서 비교할 기회가 생기면 측정한다.

### 5.3 미디어 · 제공자 프리셋 (v2 §5~§8 구체화)

프리셋은 코드가 아니라 설정 파일(YAML)이다. 한도는 바뀌므로 `verified_at`을 둔다.

```yaml
gemini_transcribe:
  mode: automatic            # API
  chunk_max_duration: 20m    # 통째 전송 시 뒷부분 누락 실측 → 조각 필수
  split: silence_aware(window=±30s)   # 새로 도입. 기존은 고정 길이
  preprocess: [dynaudnorm]
  quota: {requests_per_day: 25, tokens_per_minute: 10000}
  on_429: wait_advised_then_retry
  post_checks: [monotonic_timestamps, coverage, tail_repetition(lines=40), empty_chunk]
  verified_at: 2026-09-25

mai_playground:
  mode: semi_manual          # 사용자가 브라우저에 업로드
  format: mp3
  bitrate: 40k
  sample_rate: 16000
  channels: 1
  max_file_bytes: 10_000_000 # 30분 ≈ 9.0 MB(10^6 기준). 여유 약 10%
  chunk_max_duration: 30m
  post_checks: [coverage(early_stop), speaker_label_strip, monotonic_timestamps]
  notes: "같은 음성도 실행마다 5~7% 다름. 확정이 필요한 대목은 교차 확인"
  verified_at: 2026-09-28

daglo:  {mode: import_only, formats: [m4a, txt]}
clova:  {mode: import_only, formats: [txt], has_speaker: true}
whisper_local: {mode: automatic, status: candidate}   # 오프라인 대비. 정확도 미측정
```

- **크기 추정**: CBR은 `bitrate × duration / 8`로 계산한다. 조각 생성 후 실제 크기로 검증하고, 초과하면 길이를 줄여 다시 자른다(v2 §8.2 그대로).
- **조각 경계**: 명목 경계 ±30초 안에서 가장 긴 무음을 고른다. 무음이 없으면 명목 경계에서 자른다. 오프셋은 **실제 경계 ms**로 기록한다. 기존 `n × 1800초` 가정은 고정 길이일 때만 성립하므로 앱에서는 쓰지 않는다.
- **마스터 형식 [미정]**: v2의 "MP3 기본"은 유지한다. 비트레이트는 벤치마크(§9 BENCH-001)로 정한다. 가져온 원본(m4a 등)은 그대로 마스터로 둔다.

### 5.4 전사 오케스트레이터 — `transcribe.ps1` 대체

- **작업 큐**: 조각 단위 작업. QuotaLedger로 하루 한도를 넘기지 않는다. 한도를 넘으면 다음 날로 넘기고 상태를 보여 준다.
- **재시도**: 실패하거나 QA에서 걸린 **조각만** 다시 돌린다(9/28 첫 20분 타임스탬프 붕괴 사례). 부분 결과는 버리지 않고 `raw_output_path`에 남긴다(기존 `_실패_*.txt`와 같은 역할).
- **전사 QA 검사** (전부 자동, 결과는 TranscriptQA에 저장)

| 검사 | 잡아내는 실제 사례 |
|---|---|
| 커버리지: 마지막 타임스탬프 vs 조각 길이 | MAI 27분 녹음이 23분에서 끝남 |
| 단조성: 조각 안 타임스탬프가 증가하는지, 조각 길이 안인지 | `00:47 / 16:50 / 33:40` 붕괴 |
| 끝부분 반복: 마지막 40줄의 반복 비율 | Gemini 반복 루프 |
| 밀도: 분당 음절 수가 다른 전사본이나 같은 강의 평균보다 크게 낮은 구간 | 실습 9/17 Transcribe 98 vs MAI 148 음절/분 (대화 누락) |
| 빈 조각 | -47 dB 구간 |

- **역할 자동 지정**: 한 강의에 전사본이 여러 개면 아래처럼 기본값을 준다. 사용자가 바꿀 수 있다.
  - timeline: 타임스탬프가 가장 고른 것(Transcribe → 다글로 순)
  - content: 오류율 추정이 가장 낮은 것(MAI)
- **호환 출력**: DB가 진실이다. 기존 폴더 규칙대로 `전사본\<과목>\yy.M.d 과목 (MAI).txt` 같은 파일도 내보낸다. 기존 도구와 사람이 계속 읽을 수 있게 하기 위해서다.

### 5.5 MAI 반수동 보조 — `save_chunk_file.ps1` + Claude in Chrome 흐름 대체

MVP 화면:

```
9/22 수리학 — MAI 전사 (조각 3개)
 #1  00:00–29:48  8.9 MB  [파일 위치 열기] [결과 붙여넣기]  ✓ 가져옴 (커버리지 OK)
 #2  29:48–59:31  8.9 MB  [파일 위치 열기] [결과 붙여넣기]  ⚠ 커버리지 26:10/29:43 — 재전사 권장
 #3  59:31–68:12  2.6 MB  [파일 위치 열기] [결과 붙여넣기]  ○ 대기
[MAI playground 열기]            다운로드 폴더 감시: mai_*.txt 자동 가져오기 ON
```

- 결과를 넣는 경로는 두 가지다: 클립보드 붙여넣기, 또는 다운로드 폴더에 생긴 `mai_<조각>.txt` 자동 감지. 어느 쪽이든 조각 오프셋을 자동으로 더한다.
- `Speaker N` 라벨을 먼저 지운 뒤 시각을 파싱한다("10:01" 오인 사례).
- 이 흐름은 CLI로도 노출한다(`lecturehub mai import --lecture ... --chunk 2 --file ...`). Claude in Chrome으로 반자동을 계속 쓰고 싶으면 Claude가 이 CLI를 부르면 된다.
- 브라우저 자동화를 앱에 내장하지 않는다. 필요하면 에이전트 측 스킬로 두고, 규칙은 시행착오 §3-3을 따른다: 탭이 앞에 있는지 확인, 파일 칩 확인 후 전송, 마이크 버튼 오클릭 방지.
- **[미정]** MAI 정식 API: Azure for Students는 한국 리전만 지원해 MAI를 쓸 수 없었다. 지원 리전의 다른 구독으로 가능한지, 비용이 얼마인지 검증하는 항목으로 남긴다.

### 5.6 전사본 비교·대조 — `stt_compare.py`, `mai_gaps.py`, `mai_range.py`, `num_check.py` 흡수

- **전사본 정렬**: 공백·문장부호·군말을 뺀 음절열에서 12자 고유 앵커로 구간을 맞춘다(기존 방법 그대로).
  timeline 전사본의 시각을 content 전사본 구간에 **옮겨 붙인다**. MAI의 성긴 타임스탬프(한 덩어리 8~16분) 문제가 여기서 해결된다.
- **차이 보기**: 같은 구간을 엔진별로 나란히 보여 준다. "한쪽에만 있는 대목"(mai_gaps)을 강조한다.
- **엔진 오류율 추정**: 쌍별 불일치율 d_AB ≈ e_A + e_B를 최소제곱으로 푼다. 강의별·기기별로 누적해 프리셋 추천에 쓴다. **절대값보다 순위**로 표시한다(엔진들이 같은 곳을 함께 틀리면 과소추정되기 때문).
- **숫자·고유명사 검사**: 노트에 있는 숫자가 어느 전사본에도 없으면 경고한다(num_check). 고유명사가 엔진끼리 갈리면 경고한다. 원칙은 "이름은 빼기"다.

### 5.7 자료 수집·매칭 — `etl_수집.js`, `match_materials.py` 대체

- **수집 [미정 → 검증 순서]**
  1. Canvas 개인 액세스 토큰(Account → Settings)이 SNU eTL에서 허용되는지 확인한다. 허용되면 앱이 직접 `/api/v1/courses/:id/modules`, `/files`, `/announcements`를 부른다.
  2. 허용되지 않으면 지금처럼 브라우저 세션 안에서 `etl_수집.js`를 돌린다. 결과 JSON을 앱이 가져온다(응답 앞 `while(1);` 제거).
  3. 큰 파일은 크기를 먼저 보여 주고 사용자 선택으로 받는다(`GIS 자료.zip` 1.9 GB 사례).
- **수업 전 자료 미리 받기**(남은 과제 §6): Schedule을 보고 수업 N시간 전에 해당 과목의 새 업로드를 확인해 받아 둔다.
- **쪽 단위 텍스트 추출**
  - PDF: PyMuPDF
  - PPTX: python-pptx(이미지는 `shape.image.blob`)
  - HWP: **[미정]** hwp5txt 계열은 품질이 제한적이다. 강의계획서처럼 필요한 것만 쓰고, 실패하면 수동 입력으로 처리한다.
- **매칭 제안** (확신도와 근거 문자열을 함께 저장, 사용자 확인 전까지 `provenance=heuristic`)

| 신호 | 계산 |
|---|---|
| eTL 업로드 시각 | 수업 시작 전 24시간 안 업로드면 강한 신호(저수지 9/9 09:41 업로드 → 10:25 수업) |
| 강의계획서 주차 | 날짜 → 주차 → 계획 주제 |
| 쪽 대조 | 전사본 5분 창마다 MaterialPage와 BM25 → 쪽 범위 추출(예: Week 3 21–22쪽 + Week 4 2–13쪽) |
| 핵심어 빈도 | 과목 전체 대비 이 강의에서 튀는 용어("부력" 55회) |
| 기존 노트 | 노트 HTML에 이미 적힌 자료명 |

- 업로드가 한꺼번에 몰린 과목(수리학 8/31)은 업로드 시각 신호를 자동으로 약화한다. 한 과목에서 같은 날 업로드된 파일이 여러 주차에 걸치면 그렇게 판단한다.
- 표·수치는 PDF 텍스트 순서만 믿지 않는다. 쪽 이미지를 같이 보여 준다('목재 종이' 행이 밀릴 뻔한 사례).
- **호환 출력**: `강의자료_매칭.md`를 DB에서 다시 생성할 수 있어야 한다. 사람이 보는 표는 유지한다.

### 5.8 노트 작업 묶음(Note Job) + QA — `note_lib.py`, 빌드 스크립트, `qa_shot.py`

앱이 노트를 직접 쓰지 않는다. **에이전트가 쓰기 좋은 작업 폴더**를 만들어 넘긴다.

```
_jobs\2026-09-22_수리학_6강\
├── JOB.md                  목적, 규칙 요약, 산출물 경로, "이미 노트가 있으면 append 모드" 지시
├── transcript_timeline.txt Transcribe(시각 기준)
├── transcript_content.txt  MAI(내용 기준) — 시각은 5.6 정렬로 보강된 버전
├── transcript_diff.md      엔진 간 불일치 구간 목록
├── materials\              매칭된 쪽 범위 텍스트 + 쪽 이미지
├── qa_flags.json           전사 QA 경고(커버리지·누락 의심 구간)
└── existing_note.html?     있으면 (append 모드)
```

- **실행**: `claude -p` 또는 `codex exec`를 AIProvider 어댑터로 부른다(v2 §13). 노트 규칙의 원본은 `lecture-notes-html` 스킬과 시행착오 §3-5 표이고, JOB.md는 그것을 가리키기만 한다(규칙을 복제하지 않는다). CLI가 없거나 한도가 떨어졌으면 작업 폴더만 만들고 "수동 실행 대기"로 둔다.
- **재생성 금지·버전 관리**
  - StudyArtifact가 있으면 기본 모드는 append(`[MAI 대조]` 덧붙임)다.
  - 새로 만들려면 사용자가 명시적으로 새 버전을 골라야 한다.
  - 어떤 수정이든 적용 전에 이전 버전을 자동 보관한다(`_노트도구\백업\` 역할).
- **자동 QA** (노트가 들어오면 실행)

| 검사 | 기존 사례 |
|---|---|
| base64 이미지 src 길이(수천 자 미만이면 실패) | f-string placeholder 버그 |
| `{IMG_…}` 같은 치환 안 된 placeholder 문자열 | 같은 버그 |
| 노트 숫자 중 어느 전사본·자료에도 없는 것 | num_check |
| 템플릿에 없는 CSS 클래스 사용 | 수식 박스 스타일 누락 |
| Playwright 데스크톱(1000×1200)·모바일(390×900) 전체 스크린샷, `reduced_motion` | 애니메이션 때문에 "element to be stable"에서 멈춤 |

- 노트 위치 두 곳(과목 폴더 / `수업 정리 html`)은 색인할 때 모두 읽는다. 앱 기준 "노트 있음" 판단은 StudyArtifact 하나로 통일한다.

### 5.9 라이브러리 · 검색 · 현황판

- **검색**: SQLite FTS5 `trigram` 토크나이저로 전사본·자료 쪽·노트 본문을 색인한다.
  - 주의: trigram은 **3글자 미만 질의("부력", "환지")를 가속하지 못한다.** 2글자 질의는 `LIKE` 전체 스캔으로 대체한다(한 학기 규모면 충분히 빠르다).
- 검색 결과에는 **타임스탬프 → 해당 시점 재생**, 매칭된 자료 쪽, 노트 섹션(`#secN`) 링크를 붙인다.
- **현황판** (매칭표의 앱 버전)

```
수리학 6강 (9/22 화)  녹음 ✓ 휴대폰(다글로)  전사 ✓Transcribe ✓MAI ✓다글로  자료 ◎ Week4 12–20, Week5 2–5  노트 ✓ v2(MAI 보강)
그지계 (9/21 월)      녹음 ✕ 없음                                                   ← 빠진 녹음
생환공 9/17 1교시    녹음 ✓ 카톡(시각 추정: 대피훈련 방송)  전사 ✓MAI ✓Transcribe  노트 ✓
```

- 일정 보조: eTL 공지·계획서의 마감·시험(예: 그지계 과제 #2 9/30, 수리학 중간고사 10월 말)을 현황판 상단에 표시한다(읽기 전용).

---

## 6. 기술 스택 [권고 — Phase R PoC 후 확정]

| 층 | 권고 | 이유 | 대안 / 전환 조건 |
|---|---|---|---|
| 코어·CLI | **Python 3.12** | 기존 도구(note_lib, stt_compare, match_materials, Playwright QA)를 그대로 감싸 쓸 수 있다. 에이전트가 가장 안정적으로 다루는 언어다 | — |
| 녹음 | **PyAudioWPatch**(WASAPI loopback 지원 PyAudio 포크) 또는 `soundcard`, 별도 프로세스 | loopback이 검증된 라이브러리. 프로세스를 분리해 GIL·UI 영향을 격리한다 | 90분 테스트에서 드롭아웃·메모리 증가가 나면 **Rust `cpal` 사이드카**로 녹음기만 교체(IPC 인터페이스는 동일) |
| UI | **pywebview(WebView2)** + 가벼운 웹 프런트 | Tauri와 같은 WebView2를 써서 메모리 차이가 작다. Python 코어를 직접 호출할 수 있다 | Tauri는 녹음기를 Rust로 바꾸게 되면 재검토 |
| 미디어 | **FFmpeg**(번들) | dynaudnorm, 조각, 인코딩, 음량 측정(ebur128) | — |
| 저장 | SQLite(WAL) + 파일시스템 | v2 그대로. FTS5 trigram | — |
| 비밀값 | Windows 자격 증명 관리자(`keyring`) | Gemini API 키 | .env는 쓰지 않는다 |
| 패키징 | PyInstaller(one-folder) **[미정]** | — | **한글 경로에서 실행 테스트 필수**(아래) |

**Windows·한글 환경 필수 규칙** (이 저장소와 파이프라인에서 실제로 겪은 문제)
- `uv run` 트램폴린은 한글 경로(`내 문서`, `대학\26-2`)에서 실패한다. 개발 중에는 venv 파이썬을 직접 호출하고, 배포본은 한글 경로에서 실행 테스트를 한다.
- 콘솔 출력은 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`로 처리한다(cp949 오류).
- 앱이 **쓰는** 텍스트 파일은 UTF-8로 쓴다. 기존 도구 호환이 필요하면 BOM을 붙인다. 앱이 **읽는** 파일은 BOM 유무와 CRLF/LF를 모두 허용한다.
- PowerShell 스크립트를 새로 만들지 않는다(BOM·반올림 버그 재발 방지). 불가피하면 UTF-8 BOM으로 저장한다.

---

## 7. 저장 전략 — 제자리 색인(index-in-place)

v2 §17의 `library/<course>/<lecture-id>/` 구조는 **채택하지 않는다(당분간).**

- 학기 루트(`C:\Users\JH\Documents\대학\26-2\`)를 "라이브러리 루트"로 등록한다. 기존 폴더 구조와 이름 규칙(`녹음본\<과목>\yy.M.d 과목.m4a`, `전사본\…`, `(MAI)` 꼬리표)을 **그대로 읽고, 새 파일도 같은 규칙으로 쓴다.**
- 앱 전용 데이터(DB, 조각, 작업 폴더, 버전 보관)는 `<학기 루트>\_lecturehub\`에 둔다. 학기 폴더를 통째로 옮기거나 백업해도 같이 따라가게 하기 위해서다.
- 이렇게 하면 앱을 도입해도 기존 방식(Claude 세션이 폴더를 직접 다루는 방식)이 깨지지 않는다. 앱이 망가져도 폴더는 그대로 쓸 수 있다.
- **첫 색인은 읽기 전용이다.** 파일 이동·이름 변경은 사용자 확인 후, MoveLog를 남긴 상태에서만 한다.
- 기존 전사 파일의 엔진은 포맷으로 판별한다(시행착오 §3-4). 판별이 애매하면 `engine=unknown`으로 두고 사용자에게 묻는다.

| 엔진 | 판별 규칙 |
|---|---|
| 다글로 | BOM 없음, `MM:SS ` 뒤 공백 |
| 클로바 | BOM + 제목/날짜/길이 머리말, `참석자 N` |
| Transcribe | BOM + CRLF |
| MAI | `MM:SS` 다음 줄에 `[S1]` |

- 다음 학기(26-겨울/27-1)부터는 새 학기 루트를 추가 등록한다. 학기 간 검색은 여러 루트를 한 DB 뷰로 묶는다.

---

## 8. 로드맵 (v2 §22 대체)

학기 일정에 맞춘다. **중간고사(10월 말) 전에 검색·현황판이 쓸 만해야 한다**는 것이 첫 목표다. 날짜는 제안이다.

| 단계 | 목표 시점 | 내용 | 완료 기준 |
|---|---|---|---|
| **M0 기반** | ~10/5 | 저장소, `docs/` 정본(아래 §11), 테스트 픽스처(익명화한 전사 발췌 4종 포맷), 포맷 파서, 시간 연산 유틸 | 4개 엔진 포맷 파서 + 시간 테스트 통과 |
| **M1 색인·검색** | ~10/12 | 26-2 폴더 읽기 전용 색인 → Lecture 묶기, FTS 검색 CLI(`lecturehub search "베르누이"`), 현황판(텍스트/HTML) | 매칭표의 모든 행이 Lecture로 잡힘. 검색 결과에 과목·날짜·시각 표시 |
| **Phase R 녹음 PoC (병렬)** | ~10/12 → 실제 수업 | v2 §28 그대로(장치 열거, 레벨, 10분 → 90분, 헤드폰 loopback, 무음 감지). 실제 수업 3회 이상 병행 녹음 | 90분 드롭아웃 0, 메모리 증가 없음, 휴대폰 녹음과 길이 일치 |
| **M2 Ingest + 전사** | ~10/26 | 확인 대기함, 분류 이식, Transcribe 큐·한도·조각 재시도·전사 QA, MAI 반수동 보조, 호환 파일 출력 | 새 녹음 1건이 "드롭 → 확인 → Transcribe 자동 → MAI 보조 → QA 통과"까지 CLI로 끝남 |
| **M3 GUI v1** | ~11/9 | pywebview 셸: 현황판, 확인 대기함, 검색 + 재생(타임스탬프 이동), MAI 조각 화면 | 수업 직후 흐름을 GUI만으로 처리 |
| **M4 녹음 통합** | ~11/23 | PoC 녹음기를 앱에 연결, 사전 점검 UI, 북마크 단축키, 복구 | v2 AUDIO-001~007 통과 |
| **M5 자료·노트** | 학기 말 | eTL 수집, 매칭 제안, Note Job + 에이전트 실행 + 자동 QA + 버전 관리 | 한 강의를 매칭 제안 → Note Job → QA 통과 노트까지 |
| 이후 | 방학 | 전사본 정렬 기반 학습 작업공간, 북마크 보강, AI Q&A(검색 후 생성), 화면 녹화 | v2 §26 |

**원칙**: 각 단계 결과물은 바로 실사용한다. 다음 단계는 실사용에서 나온 문제로 우선순위를 조정한다.

---

## 9. 테스트 명세 추가 (v2 §23에 덧붙임)

v2의 AUDIO/MEDIA/PIPE 테스트는 유지한다. 아래는 **실제로 난 버그를 회귀 테스트로 박제**한 것이다.

| ID | 내용 | 기대 결과 |
|---|---|---|
| TIME-001 | 조각 오프셋 + 조각 내 시각 → 전체 시각 | 1:29:59.9 이후 표시가 `1:30:xx`(반올림으로 2:xx가 되면 실패) |
| TIME-002 | 무음 경계로 자른 조각(비정수 분) 오프셋 | 실제 경계 ms 기준으로 정확 |
| TIME-003 | `Speaker 1` 라벨 + 시각이 붙은 MAI 헤더 | "10:01"로 오인하지 않음 |
| PARSE-001~004 | 다글로/클로바/Transcribe/MAI 포맷 픽스처 | 엔진 판별 정확, 세그먼트 수·시각 일치 |
| PARSE-005 | BOM 유무, CRLF/LF, cp949로 잘못 저장된 파일 | 앞 둘은 정상, cp949는 명확한 오류(깨진 글자로 조용히 저장하지 않음) |
| DEDUP-001 | 이름만 다르고 바이트가 같은 전사본 | 하나로 인식, 경고 |
| INGEST-001 | 자정 넘겨 저장된 녹음(수정 시각이 다음 날) | 생성 시각 + 시간표로 올바른 날짜 |
| INGEST-002 | 파일명 과목과 시간표 과목이 충돌 | 자동 이동하지 않고 보류 |
| INGEST-003 | 정보 없는 파일명(카톡) | 확인 대기함으로, 근거 목록과 함께 |
| INGEST-004 | 이동 후 되돌리기 | MoveLog로 원위치 복구 |
| INGEST-005 | 한글·공백·괄호가 든 경로(`내 문서\대학\26-2\…(MAI).txt`) | 전 기능 정상 |
| TQA-001 | 조기 종료 전사(27분 조각, 결과 23분) | 커버리지 경고 |
| TQA-002 | 타임스탬프 붕괴(`00:47/16:50/33:40`) | 단조성 경고, 해당 조각만 재시도 대상 |
| TQA-003 | 끝부분 반복 | 반복 경고, 반복 꼬리 표시 |
| TQA-004 | 한쪽 엔진만 대화 구간 누락 | 밀도 경고 구간 표시 |
| SPLIT-001 | 68분 녹음 → MAI 프리셋 | 모든 조각 ≤ 10 MB, 각 조각 ≤ 30분, 오프셋 합 = 전체 길이 |
| QUOTA-001 | 하루 25회 초과 요청 | 26번째는 다음 날로 넘어감, 상태 표시 |
| NOTE-001 | 치환 안 된 이미지 placeholder가 든 HTML | QA 실패 |
| NOTE-002 | 노트가 있는 강의에 새 Note Job | 기본 append 모드, 이전 버전 보관 |
| NOTE-003 | 노트 숫자 중 전사본에 없는 수 | 경고 목록 |
| BENCH-001 | 같은 강의 3건(노트북 교수 단독, 휴대폰, 대화 많은 실습) × 마스터 32/48/64/96 kbps → 40 kbps 파생 → MAI·Transcribe | 쌍별 불일치 추정 순위가 비트레이트에 따라 달라지는지. 달라지지 않는 최저값을 마스터 기본으로 |

**픽스처 원칙**: 실제 강의 녹음·전사 전문을 저장소에 넣지 않는다. 포맷 테스트는 짧은 발췌·합성 텍스트로 하고, 오디오는 합성 신호(무음, -47 dB 사인파, 클리핑)로 만든다.

---

## 10. 결정 기록 초안 (`docs/DECISIONS.md` 시드)

| ID | 결정 | 상태 | 근거 / 검증 방법 |
|---|---|---|---|
| D-001 | Ingest를 MVP 1번으로. 앱 녹음은 입력원 중 하나 | 결정 | 입력원 4종 실사용 |
| D-002 | 전사는 다중 엔진. timeline/content 역할 분리 | 결정 | 6세트 실측 |
| D-003 | MAI는 반수동 보조. 브라우저 자동화는 앱에 넣지 않음 | 결정 | §3-3 실패 사례 |
| D-004 | 제자리 색인. 기존 이름 규칙 호환 | 결정 | 기존 흐름 보존 |
| D-005 | 원본 불변, 파생본만 가공 | 결정 | — |
| D-006 | 시간은 정수 ms, 표시는 floor | 결정 | TIME-001 버그 |
| D-007 | Python 코어 + WebView2 UI | 권고 | Phase R 90분 테스트 통과 시 확정. 실패 시 Rust 녹음 사이드카 |
| D-008 | 마스터 비트레이트 | 미정 | BENCH-001 |
| D-009 | 건강 점검 임계값 | 미정 | 실제 녹음 5건 이상의 레벨 분포 + -47 dB 사례 |
| D-010 | eTL 수집 방식(토큰 vs 브라우저 세션) | 미정 | SNU eTL 토큰 발급 가능 여부 |
| D-011 | MAI 정식 API 사용 | 미정 | 지원 리전 구독·비용 확인 |
| D-012 | 패키징 방식 | 미정 | 한글 경로 실행 테스트 |
| D-013 | 녹음 세그먼트 형식(WAV 1분) | 권고 | Phase R 강제 종료 복구 테스트 |

---

## 11. 위험 요소와 정책

- **무료 API의 데이터 이용 조건**: Gemini API 무료 티어는 제출한 콘텐츠를 제품 개선에 쓸 수 있다는 조건이 붙어 있다(약관 확인 필요). 강의 녹음을 올리기 전에 UI에 "외부 전송: Google(무료 티어)"를 표시한다(v2 §19 강화). 과목별로 "외부 전송 금지"를 설정할 수 있게 한다.
- **강의 녹음 정책**: 녹음과 외부 전사가 수업·학교 방침에 맞는지는 사용자 책임이다. 앱은 과목 설정에 메모 칸만 둔다.
- **제공자 한도·UI 변경**: 한도와 플레이그라운드 화면은 예고 없이 바뀐다. 프리셋에 `verified_at`을 두고, 실패 패턴(429, 업로드 거부)을 만나면 프리셋 재검증 안내를 띄운다.
- **클로바노트**: Claude in Chrome 접근이 차단된다. 원본 음성을 직접 받아 MAI로 재전사하는 경로만 지원한다.
- **디스크**: `_mai조각`은 계속 쌓인다(현재 약 80개). 병합·QA를 통과한 전사본이 있으면 조각 mp3는 N일 뒤 정리를 제안한다. 조각 txt(시각 보정 전 원본)는 남긴다.
- **개발 연속성**: Claude Code와 Codex를 번갈아 쓴다(v2 §14). 정본 문서와 테스트가 기준이다. 이 문서의 [미정] 항목을 에이전트가 조용히 결정하지 못하게 한다.

---

## 12. 기존 도구 → 앱 모듈 대응

| 기존 | 앱 모듈 | 방식 |
|---|---|---|
| `시간표.csv` | Course/Schedule | 가져오기 + 편집 |
| `sort_recordings.ps1`, `_이동기록.csv` | ingest | **Python 이식** + MoveLog |
| `transcribe.ps1`, `_전사기록.csv` | transcription.gemini, QuotaLedger | **Python 이식** |
| `save_chunk_file.ps1`, `_mai조각\` | transcription.mai_assist | Python 이식 |
| `etl_수집.js` | materials.etl | 결과 JSON 가져오기 → 이후 토큰 방식 검토 |
| `match_materials.py` | matching | 감싸기(wrap) → 점진 이식 |
| `stt_compare.py`, `stt_passages.py`, `stt_samples.py` | compare | 감싸기 |
| `mai_gaps.py`, `mai_range.py`, `grep_many.py`, `num_check.py` | compare / search / notes.qa | 감싸기 → 검색은 FTS로 대체 |
| `note_lib.py`, `빌드스크립트\build_*.py` | notes (Note Job) | 그대로 사용. 에이전트가 계속 씀 |
| `qa_shot.py` | notes.qa | 감싸기 + 자동 검사 추가 |
| `강의자료_매칭.md` | 현황판 + 내보내기 | DB에서 재생성 |
| `lecture-notes-html` 스킬 | Note Job 규칙 | 참조(복제 금지) |

---

## 13. 에이전트 첫 작업 지시 (v2 §29 대체)

```text
이 저장소의 docs/lecture-hub/Lecture_Hub_Plan_v3.md를 먼저 읽는다.
v2(reference/)와 충돌하면 v3를 따른다. [미정] 항목은 임의로 결정하지 않고 DECISIONS.md에 제안으로 남긴다.

첫 작업(M0):
1. 새 저장소 lecture-hub의 뼈대를 만든다: pyproject, src/lecturehub/, tests/, docs/(PRODUCT_SPEC, ARCHITECTURE,
   AUDIO_SPEC, DATA_MODEL, TEST_SPEC, DECISIONS — 내용은 v3에서 옮기고 v3는 링크로 남김).
2. 시간 유틸(정수 ms, floor 표시)과 TIME-001~003 테스트.
3. 4개 전사 포맷 파서(다글로/클로바/Transcribe/MAI)와 PARSE-001~005 테스트(합성·발췌 픽스처만).
4. 읽기 전용 색인 CLI: `lecturehub index <학기 루트>` → SQLite, `lecturehub search <질의>`.
   파일을 옮기거나 쓰지 않는다(_lecturehub\ 폴더 제외).
5. 한글 경로에서 테스트를 돌린다.

녹음 PoC(Phase R)는 별도 브랜치에서 v2 §28 절차로 진행한다.
완료 선언 전에 관련 테스트를 실행하고 결과를 보고한다.
```
