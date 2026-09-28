# Lecture Hub — 통합 계획 v3.1 (정본)

> **에이전트용 안내 — 이 문서를 먼저 읽는다**
> - 이 문서는 Lecture Hub의 **단일 정본(canonical spec)**이다. 아래 세 문서를 하나로 합쳤고, 서로 충돌하는 부분은 이 문서에서 해소했다.
>   - `reference/Lecture_Hub_Plan_v3.md`: 파이프라인 실측 반영 계획
>   - `reference/Lecture_Hub_v3_Addendum_Canonical_Adaptive_Transcription.md`: 추가 요구사항(통합 전사본·적응형 통계·Progressive Disclosure)
>   - 두 문서에 대한 검토 결과(§4)
>   - 사용자 추가 요구(2026-09-28): 앱 녹음 중단 원인 분석(§8.2a)
> - 참고 문서는 **근거 확인용**이다. 참고 문서와 이 문서가 다르면 이 문서를 따른다.
>   - `reference/Lecture_Hub_Project_Handoff_v2.md`: 제품 철학, 녹음 요구사항, DRM 비목표
>   - `reference/pipeline_lessons_2026-2.md`: 기존 파이프라인 구조와 시행착오
>   - `reference/lecture_material_matching_2026-2.md`: 녹음↔자료 매칭 실례
> - v2 항목 중 이 문서에 언급이 없는 것은 그대로 유효하다: DRM 비목표(§16A), UI 원칙(§25), 화면녹화 후순위, 개인정보(§19), 성능 원칙(§18).
> - 표기: **[결정]** 확정 · **[권고]** 근거 있는 추천(PoC 후 확정) · **[미정]** 검증 전 결정 금지. `[미정]` 항목은 사용자 승인 없이 확정하지 않는다. 제안은 `docs/DECISIONS.md`에 남긴다.
>
> 작성: 2026-09-28 · 버전: v3.1

---

## 1. 한 페이지 요약

**Lecture Hub는 녹음기도, 단일 STT 프런트엔드도 아니다.** 강의 하나를 중심으로 다음 흐름을 관리하는 **강의 처리 허브**다.

```
녹음·수집 → 여러 독립 전사본 → QA·비교 → 강의자료 근거 연결 → 통합 전사본(Canonical) → 학습 HTML · 검색 · AI
```

그리고 쓰면 쓸수록 "어떤 녹음 방식·엔진·전처리·설정이 이 사용자의 강의 환경에서 잘 되는가"에 대한 실측 데이터를 쌓아 추천을 갱신한다.

**핵심 원칙 10가지**

1. **Ingest 우선**: 녹음이 어디서 왔든(노트북 녹음기·다글로·카톡·클로바·앱 녹음) 받아 분류한다. 앱 녹음은 여러 입력원 중 하나다.
2. **제자리 색인**: 26-2 폴더를 옮기지 않는다. 기존 이름 규칙을 읽고 쓴다.
3. **CLI 우선**: 모든 기능은 CLI로 먼저 만든다. GUI는 그 위에 얹는다. Claude Code나 Codex가 앱을 운전할 수 있어야 한다.
4. **원본 불변**: 원본 녹음과 원시 전사본(raw transcript)은 절대 덮어쓰지 않는다. 가공 결과는 전부 재생성할 수 있는 파생본이다.
5. **다중 엔진 전사**: Google Transcribe는 **시간축**을 담당하고 버튼 한 번으로 자동 실행된다. MAI는 **내용**을 담당하고 반수동이다. 다글로와 클로바는 **참고용**으로 가져오기만 한다.
6. **Canonical Transcript**: 원시 전사본은 증거다. 통합 전사본은 그 증거들과 강의자료를 결합한 파생본이다. 학습 HTML은 가능하면 통합 전사본을 입력으로 쓴다.
7. **근거(provenance) 기록**: 자동 판단(분류·역할 선택·교정·매칭·추천)에는 "왜 그렇게 판단했는가"를 남긴다. 사용자 확정이 가장 강한 근거다.
8. **통계는 상수가 아니다**: 엔진 성능은 DB에 쌓이는 관측값에서 계산한다. 정답 기반 오류율과 상대 추정치를 섞지 않는다. 표본 수를 항상 같이 보여 준다.
9. **Progressive Disclosure**: 기본 화면은 단순하게 두고, 근거와 전문 정보는 원할 때 단계적으로 연다. *Simple by default, deep on demand.*
10. **외부 도구가 멈춰도 핵심은 돈다**: AI, 브라우저 자동화, API 한도가 실패해도 녹음·색인·검색·수동 MAI 작업은 계속 작동한다.

---

## 2. 현재 파이프라인 (As-Is)과 실측

```
[녹음] 노트북 Windows 녹음기(.m4a) · 휴대폰 다글로 · 카톡으로 받은 휴대폰 녹음 · 클로바노트
   │  sort_recordings.ps1 (시간표.csv 기준 분류) / 다글로 원본 수동 다운로드
   ▼
녹음본\<과목>\yy.M.d 과목.m4a  (+ _이동기록.csv)
   ├─ 자동: transcribe.ps1 -All → Gemini 3.5 Transcribe(무료 API), 20분 조각, dynaudnorm
   │        → 전사본\<과목>\yy.M.d 과목.txt
   └─ 수동: MAI playground(Claude in Chrome 반자동), 30분·40kbps·16kHz·모노 mp3 조각
            → _mai조각\<녹음명> #n.txt → 병합 → yy.M.d 과목 (MAI).txt
[자료 매칭] etl_수집.js(Canvas API) + 계획서 진도 + 전사 핵심어 + 쪽 대조 → 강의자료_매칭.md (쪽 범위 + ◎○△ + 근거)
[강의노트] Transcribe로 섹션 시각 → MAI로 내용 대조·보강 → num_check 등 → Playwright QA
           → <과목>\...강의노트.html (빌드스크립트\build_<약어>_<MMDD>.py, 백업\)
```

### 초기 관측값 (2026-09 기준, 상수 아님 — §8.9의 시드 데이터로만 쓴다)

| 항목 | 값 | 성격 |
|---|---|---|
| 엔진별 **상대 불일치 추정치**(6개 비교 세트) | MAI 5.8% · 다글로 10.4% · Transcribe 11.7% | 쌍별 불일치 최소제곱 추정. **정답 기반 WER/CER 아님**. 절대값보다 순위가 의미 있음 |
| 직접 센 명백한 오인식(16구간) | 추정 순위와 일치 | 수작업 관측 |
| Transcribe 한도 | 하루 25회(20분 조각 ≈ 8.3시간), 분당 1만 토큰 | 제공자 제한(2026-09-25 확인) |
| Transcribe 속도 | 64.7분 → 약 4.4분 | 운영 관측 |
| MAI 업로드 제한 | 1회 10 MB → 30분·40 kbps·16 kHz·모노(약 9 MB) | 제공자 제한(2026-09-28 확인) |
| MAI 처리량·변동 | 조각당 20~25초, 하루 30조각까지 막힘 없음, 같은 음성도 실행마다 5~7% 다름 | 운영 관측 |
| 품질 문제 사례 | -47 dB 구간 빈 결과, 타임스탬프 붕괴, 끝부분 반복, MAI 조기 종료(27분 → 23분), Transcribe 대화 누락(분당 98 vs 148음절) | QA 설계 근거 |
| 통째 전송 | Gemini 3.1 Pro 64분 통째 → 뒤 약 4분 누락 | 조각 필수의 근거 |

---

## 3. v2 → v3 판단 (유지)

| # | v2 가정 | 실측 | 판단 |
|---|---|---|---|
| 1 | 앱이 녹음 주 입력원 | 입력원 4종 이상, 휴대폰 녹음 지속 | **[결정]** Ingest가 MVP 1번 |
| 2 | 날짜·과목은 쉽게 얻음 | 수정 시각 자정 문제, 다글로 태그 없음, 카톡 파일명 무의미 | **[결정]** 근거 기반 추정 + 확인 대기함 |
| 3 | MP3 64/96/128 벤치마크 | 최고 결과가 40 kbps·16 kHz·모노 파생본에서 나옴 | **[결정]** 마스터와 제공자 파생본 분리. **[미정]** 마스터 비트레이트 |
| 4 | Smart Split = 무음 찾기 | 제약은 제공자별 크기·길이 | **[결정]** 제공자 프리셋 |
| 5 | 엔진 하나 | 엔진별로 틀리는 방식이 다름 | **[결정]** 다중 전사본 + 역할 |
| 6 | 전사 결과 신뢰 | 붕괴·반복·조기 종료·누락 | **[결정]** 자동 전사 QA + 조각 재시도 |
| 7 | 기존 인터페이스 미확인 | 이름 규칙·꼬리표·4개 포맷·CSV 로그가 있음 | **[결정]** 호환 계층, 내부 진실은 DB |
| 8 | 자료 연결은 후순위 | 매칭표를 이미 손으로 운영 | **[결정]** 매칭 보조(어휘 기반) |
| 9 | 노트는 기존 파이프라인에 넘김 | Claude + 스킬 + 빌드 스크립트, 재생성 금지 | **[결정]** Note Job + 버전 관리 + 자동 QA |
| 10 | 브라우저 자동화 | MAI 자동화가 가장 취약 | **[결정]** 코어에 넣지 않음(외부 에이전트 어댑터로만) |
| 11 | Tauri/Rust | 기존 도구가 전부 Python | **[권고]** Python + WebView2 |
| 12 | 강의 자동 감지는 미래 | `시간표.csv`와 휴강·대체 일정이 이미 있음 | **[결정]** Course·Schedule·Exception |
| 13 | PowerShell 재사용 | BOM·반올림 버그 | **[결정]** Python 이식 + 회귀 테스트 |

---

## 4. Addendum 검토 결과

### 4.1 A/B/C/D 분류

**A. v3에 이미 충족된 요구**
- 다중 엔진 역할 분리(timeline/content/reference)
- 조각 단위 재시도(`TranscriptChunkRun`)와 전사 QA
- MAI 반수동 구조, 브라우저 자동화를 코어에 넣지 않는 원칙
- 원본 오디오 불변
- 매칭의 근거·확신도(`MaterialMatch.evidence`)
- AI·CLI 없이도 핵심 기능이 동작하는 원칙(v2 §13.3)
- Transcribe 자동 큐와 한도 관리(v3 §5.4). "원클릭"은 이것의 UI 표현이다.
- 엔진 간 정렬(v3 §5.6: timeline 시각을 content 텍스트에 옮겨 붙이기). **이것이 Canonical Transcript의 0단계다.**

**B. v3를 수정해야 하는 요구**
- "오류율" 명칭 → **상대 불일치 추정치**. v3의 실측 표와 역할 선택 규칙에서 수치를 상수처럼 쓴 부분을 고친다(§2, §8.9).
- **원시 전사본 불변**을 오디오와 같은 수준의 불변식으로 격상한다(§6).
- 작업 상태 모델 확장: `rate_limited`, `waiting_for_quota`, `retrying`, `qa_warning` 추가(§6.3).
- Note Job 입력: 원시 전사본 2종 → **Canonical Transcript + 불확실 표시**(없으면 원시 전사본으로 대체)(§8.11).
- 역할 자동 지정: 고정 규칙 → **관측 통계 기반 추천 + 근거 표시**. 데이터가 부족하면 "기본 정책"으로 표시(§8.9).
- 근거 필드: 모델마다 흩어진 `evidence[]` → **공통 Evidence 테이블**(§6.2).

**C. 새로 추가하는 요구**
- CanonicalTranscript / CanonicalSegment / Correction(§6.1, §8.8)
- EngineMetricObservation과 집계(§6.4, §8.9)
- 목적별 추천(§8.9)
- Progressive Disclosure 4단계 UX(§9)
- 엔진 비교 화면(§9.5)
- Claude 에이전트 MAI 작업(외부 어댑터)(§8.6)
- Append-only 이벤트 로그(§6.5)

**D. 지금 구현하지 않고 뒤로 미루는 요구** (구조만 막지 않는다)
- Canonical 생성 전체 → M5
- AI 기반 교정 제안(C3) → 방학
- 동적 추천의 조건별 비교(기기·과목·강의 유형) → 데이터가 쌓인 뒤
- Claude MAI 자동화 → PoC 통과 후
- 고급 통계 대시보드 → 방학
- 목적 중 "비용 우선"·"오프라인 우선" → 해당 데이터가 생길 때까지 숨김

### 4.2 검토에서 발견한 문제와 보정 (이 문서에 반영됨)

| # | 문제 | 보정 |
|---|---|---|
| R1 | **엔진 2개만으로는 엔진별 추정치를 구할 수 없다.** 쌍별 방법(d_AB ≈ e_A + e_B)은 같은 음성에 엔진이 **3개 이상** 있어야 풀린다. 앞으로 노트북 녹음은 Transcribe + MAI 2개만 도는 경우가 많아서, 이대로면 엔진별 통계가 갱신되지 않는다 | 관측을 **쌍 단위**(`engine_a, engine_b, 불일치율`)로 저장한다. 엔진별 추정은 3엔진 세트에서만 계산한다. 보완 경로 두 가지를 둔다(§8.9): ① 가끔 세 번째 엔진을 돌리는 **보정 세트**, ② 사용자가 무작위 발췌를 끝까지 검수한 **정답 발췌** |
| R2 | **사용자 교정을 정답으로 쓰면 편향된다.** 교정은 엔진끼리 다툰 곳에 몰리기 때문이다 | 불확실 구간 교정은 `correction`으로만 저장하고 정답 지표에는 넣지 않는다. 정답 CER은 **무작위로 고른 발췌를 전부 검수**한 경우에만 기록한다 |
| R3 | **숫자는 강의자료로 교정하면 안 된다.** 파이프라인 규칙상 "말한 수치 ≠ 슬라이드 수치"는 오류가 아니라 정보이고, 둘 다 적는다 | 자료 근거 교정은 **용어**에만 적용한다. 숫자 불일치는 교정하지 않고 `numeric_mismatch` 플래그로 병기한다. 사람 이름은 교정하지 않고 `proper_noun_uncertain` 플래그로 남긴다(원칙: 이름은 빼기) |
| R4 | **재생성할 때 사용자 교정을 보존하기 어렵다.** Canonical 세그먼트 ID는 재생성하면 바뀐다 | 교정의 기준점을 **원시 전사본의 문자 범위 + 앞뒤 문맥 해시 + 시각**으로 잡는다. 재생성 후 다시 찾아 적용하고, 못 찾으면 "떠 있는 교정" 목록으로 사용자에게 보인다 |
| R5 | **MAI 텍스트를 무조건 기준으로 삼으면 위험하다.** MAI는 비결정적(5~7%)이고 조기 종료가 있으며, 뜻이 통하게 틀린다(수문→"소문") | 기본은 content 전사본 텍스트다. 교체 조건은 **다른 엔진 ≥1개 + 자료 용어가 함께 지지**할 때다. 약한 엔진 둘이 합의한 것만으로는 바꾸지 않고 불확실로 표시한다. MAI가 빠진 구간은 timeline 전사본으로 채우되 `single_source` 플래그를 단다 |
| R6 | **원클릭 전사가 외부 전송 고지를 건너뛸 위험이 있다.** v2 §19는 외부 전송을 명확히 알리라고 한다. Gemini 무료 티어는 데이터 이용 조건이 있다(약관 확인 필요) | 제공자·과목별 **1회 동의**(ProviderConsent)가 있어야 원클릭이 활성화된다. 동의가 없으면 첫 클릭에 고지를 띄운다 |
| R7 | **Claude MAI 자동화는 "무인"이 아니다.** MAI 탭이 화면 앞에 있어야 해서 사용자가 자리에 있어야 한다. `claude -p`(비대화 모드)에서 Chrome 연동이 되는지도 확인되지 않았다 | "보조 자동화(사용자 있음)"로 표기한다. PoC 관문을 둔다. 앱은 에이전트의 성공 보고를 믿지 않고 **결과 파일 QA로만** 완료를 판정한다 |
| R8 | **이벤트 로그를 나중에 붙이기 어렵다.** 처리 시간·재시도율·수동 개입률 같은 운영 지표가 이벤트에서 나온다 | 최소 이벤트 테이블을 **M0부터** 만든다(비용 작음). 화면은 나중에 |
| R9 | **AgentJob 테이블은 중복이다** (Addendum §17 자체 지침과도 일치) | `ProcessingJob`에 `kind=agent_task`, `executor` 필드를 추가한다. 새 테이블은 만들지 않는다 |
| R10 | **통계 단위가 모호하다.** 조각 단위로 세면 같은 강의가 여러 번 세진다 | 표본 단위는 **비교 세트(강의 × 음원)**다. n은 세트 수로 센다 |
| R11 | **Aggregate 테이블은 정합성 부담이 있다** | 관측값에서 조회할 때마다 계산하는 것을 기본으로 한다. 느려지면 캐시 테이블(`EngineMetricAggregate`)을 쓴다 |

---

## 5. 범위와 우선순위

1. **Ingest**: 출처 무관 녹음 수집, 과목·날짜·교시 추정, 확인, 강의 연결
2. **기존 학기 색인**: 26-2의 녹음·전사본·자료·노트·매칭표를 Lecture 단위로 묶기(읽기 전용)
3. **전사 오케스트레이션**: Google 원클릭 자동 전사, 제공자 프리셋, 한도, 조각 재시도, 전사 QA, MAI 반수동 보조, 가져오기 전용 엔진, 관측값 축적
4. **검색·현황판**: 전문 검색(타임스탬프 이동), 강의별 상태, 빠진 녹음
5. **녹음 신뢰성**(v2 §4) **+ 앱 녹음 중단 원인 분석**(§8.2a): 병렬 PoC로 시작해서 앱에 통합
6. **GUI(Progressive Disclosure)**: 현황판, 확인 대기함, 검색·재생, 전사 상태·상세
7. **자료 수집·매칭 → Canonical Transcript → Note Job**
8. 적응형 추천, 에이전트 MAI 자동화, 학습 작업공간, AI Q&A
9. 화면 녹화

---

## 6. 도메인 모델 (정본)

모든 ID는 내부 안정 ID(ULID)를 쓴다. 파일명은 표시·호환용이다. 시각은 **정수 ms**로 저장한다.

```text
── 학기·일정 ──
Course            id, code, folder_name, abbr(su/rw/sh/gj/de), term("26-2")
Schedule          course_id, weekday, start, end
ScheduleException course_id?, date, kind(휴강|보강|대체|시간변경), note
Lecture           id, course_id, date, session_index, title?, lecture_type?(교수단독|실습·대화|외국어|기타)
                  ※ lecture_type은 통계의 조건 축. 사용자가 지정하고 기본값은 과목 설정을 따른다

── 음원·수집 ──
MediaAsset        id, lecture_id?, path, sha256, duration_ms, codec, sample_rate, channels, bytes,
                  origin(app_mic|app_loopback|win_recorder|daglo|kakao_phone|clova|other),
                  device_type(laptop|phone|external_mic), is_master, derived_from?, preset_id?,
                  recorded_start, partial, loudness_profile, decided_by, confidence_class
RecordingSession  id, lecture_id?, media_id?, mode(mic|loopback), device_name, started_at, ended_at?,
                  heartbeat_path, segments[], gaps[{from_ms, to_ms, reason}]
StopReport        session_id, cause(user_stop|scheduled_stop|device_lost|default_device_changed|
                  system_sleep|system_shutdown|battery_critical|disk_full|write_error|app_crash|process_killed|unknown),
                  certainty(confirmed|estimated|unknown), at_ms, recovered(bool)   ← 근거는 Evidence 테이블
RecordingAnomaly  session_id, kind(source_silent|playback_stopped|network_drop_suspected|dropout|clipping),
                  from_ms, to_ms?, certainty
IngestItem        id, source_path, suggestion{course,date,session}, state(pending|confirmed|held|rejected)
MoveLog           from_path, to_path, at, estimated_start, estimated_end

── 전사 (원시 = 증거, 불변) ──
ChunkPlan         id, media_id, preset_id, chunks[{index, start_ms, end_ms, path, bytes}]
Transcript        id, lecture_id, media_id, engine, engine_version?, role(timeline|content|reference),
                  role_decided_by(user|policy|recommendation), chunk_plan_id?, status, source_file?, sha256
                  ※ 등록 후 텍스트·세그먼트 수정 불가. 다시 돌리면 새 Transcript 또는 새 ChunkRun이 된다
TranscriptChunkRun transcript_id, chunk_index, attempt, state, error?, raw_output_path, started_at, ended_at
TranscriptSegment transcript_id, seq, start_ms, end_ms?, speaker?, text, chunk_index
TranscriptQA      transcript_id, chunk_index?, kind(coverage|monotonic|repetition|density_gap|empty_chunk|early_stop),
                  detail, severity

── 통합 전사 (파생, 재생성 가능) ──
CanonicalTranscript id, lecture_id, version, parent_version?, created_at, created_by(pipeline|user|ai),
                  inputs[{transcript_id, role}], material_ids[], stage_reached(C0|C1|C2|C3), status
CanonicalSegment  canonical_id, seq, start_ms, end_ms, time_precision(anchored|interpolated|single_source),
                  text, confidence_class(high|medium|low|unresolved),
                  flags[](engine_disagreement|numeric_mismatch|proper_noun_uncertain|single_source|coverage_gap|
                           ai_proposal_pending),
                  source_spans[{transcript_id, seg_seq, char_from, char_to}]
Correction        id, lecture_id, anchor{transcript_id, char_from, char_to, context_hash, approx_ms},
                  before, after, kind(term|number|name|other), status(active|orphaned|rejected),
                  decided_by(user|material_rule|engine_agreement|ai), created_at
                  ※ 사용자 교정이 최우선. 재생성하면 anchor로 다시 찾아 적용하고, 못 찾으면 orphaned

── 자료 ──
Material          id, course_id, path, sha256, kind, title, etl_file_id?, etl_uploaded_at?, etl_module?, page_count
MaterialPage      material_id, page_no, text, image_path?, terms[]      ← 용어 사전의 원천
MaterialMatch     lecture_id, material_id, page_from, page_to, confidence_class, decided_by
Syllabus          course_id, week, topic, planned_date?

── 산출물·작업 ──
StudyArtifact     id, lecture_ids[], path, kind, version, parent_version?, build_script_path?,
                  mode(new|append_mai_check), inputs{canonical_id?|transcript_ids[]}, created_by, qa_status
ProcessingJob     id, kind(transcribe|chunk|canonical|match|note|agent_task|...), executor(app|claude_cli|codex_cli|manual),
                  lecture_id?, state, attempts, manifest_path?, log_path, next_eligible_at?
ProviderConsent   provider, course_id?(null=전체), granted_at, note
QuotaLedger       provider, date, requests, audio_seconds, tokens?
Bookmark / AlignmentAnchor   (v2 §9, §11)
```

### 6.1 불변식

1. 원본 녹음(`is_master`)과 **원시 전사본(Transcript·TranscriptSegment)**은 등록 후 수정하지 않는다. 모든 가공은 파생본(ChunkPlan 파생 오디오, CanonicalTranscript, Correction)으로 한다.
2. CanonicalTranscript는 언제든 `inputs + material_ids + Correction(active)`에서 재생성할 수 있어야 한다.
3. 시각 표시는 floor로 한다(반올림 금지). 조각 오프셋은 `chunk.start_ms`에서만 온다.
4. 같은 sha256은 한 번만 등록한다.

### 6.2 근거(Provenance) — 공통 테이블

```text
Evidence   id, subject_type, subject_id, field?, kind, detail, weight?, source, created_at
           kind 예: timetable_overlap, filename_keyword, creation_time, transcript_keyword, etl_upload_time,
                    syllabus_week, page_term_overlap, engine_agreement, material_term, qa_metric, metric_aggregate, user
           source: user | metadata | heuristic | engine | material | ai | agent
Subject 공통 필드: decided_by, confirmed_by?, confidence_class
```

- 근거 우선순위: `user` > `metadata`(앱 녹음 시각 등 정확한 값) > `engine + material` 합의 > 단일 엔진 > `ai`.
- 확신도 표기 통일: 기존 매칭표의 ◎/○/△/— 는 high/medium/low/none에 대응한다. `exact`는 사용자 확정·정확한 메타데이터용이다.
- 적용 대상: Ingest 추정, Transcript 역할, Correction, MaterialMatch, AlignmentAnchor, 엔진 추천, AI 산출물.

### 6.3 작업 상태 모델

| 대상 | 상태 |
|---|---|
| `TranscriptChunkRun.state` | queued → running → done / rate_limited → retrying → … / qa_warning / failed |
| `ProcessingJob.state` | queued · running · waiting_for_quota · waiting_user · retrying · done · qa_warning · failed · cancelled |
| 화면 표시(Level 1) | 준비됨 · 처리 중(n/m) · 한도 대기 · 검토 필요 · 완료 · 실패 |

- 한도 소진은 **오류가 아니다.** `waiting_for_quota`로 두고 남은 조각 수와 `next_eligible_at`(추정이면 "추정" 표시)을 보여 준다. 작업은 잃지 않는다.

### 6.4 관측 통계

```text
EngineMetricObservation
  id, metric_kind(estimate|observed_qa|operational|ground_truth), metric_name,
  engine, engine_b?(쌍 지표일 때), engine_version?,
  comparison_set_id(= lecture_id + media_id), device_type, course_id, lecture_type,
  value, sample_size(비교 음절 수 등), method, window_start?, created_at
EngineMetricAggregate (선택적 캐시)  engine, metric_name, scope, scope_value, value, range_lo?, range_hi?, n, method, calculated_at
```

| metric_kind | metric_name 예 |
|---|---|
| estimate | `pairwise_disagreement`(쌍), `relative_disagreement_estimate`(엔진별, 3엔진 세트에서만) |
| observed_qa | `coverage_ratio`, `timestamp_monotonic_failure`, `empty_chunk`, `early_stop`, `tail_repetition`, `density_gap_minutes` |
| operational | `processing_seconds_per_audio_minute`, `retry_count`, `manual_intervention`, `provider_rejection`, `cost_per_audio_hour` |
| ground_truth | `cer`, `wer`, `numeric_accuracy`, `proper_noun_accuracy` (전부 검수한 무작위 발췌에서만) |

**서로 다른 `metric_kind`를 한 숫자로 합치거나 같은 이름으로 표시하지 않는다.**

### 6.5 이벤트 로그 (M0부터)

```text
Event  id, at, type, subject_type, subject_id, payload_json      (append-only, 수정·삭제 없음)
type 예: INGEST_DETECTED, COURSE_SUGGESTED, USER_CONFIRMED, MEDIA_REGISTERED, CHUNK_PLAN_CREATED,
        TRANSCRIPTION_QUEUED, CHUNK_DONE, CHUNK_RATE_LIMITED, QUOTA_EXHAUSTED, TRANSCRIPT_QA_WARNING,
        CANONICAL_BUILT, CORRECTION_ADDED, CORRECTION_ORPHANED, AGENT_JOB_STARTED, AGENT_JOB_RESULT_IMPORTED
```

용도: 상태 추적("왜 이렇게 됐나"), 작업 복구, 운영 지표 계산, 에이전트 디버깅.

---

## 7. 전체 전사 흐름

```
                       MASTER AUDIO (불변)
                            │  제공자 프리셋별 파생본 + Smart Split
          ┌─────────────────┼──────────────────┐
          ▼                 ▼                  ▼
   Google Transcribe       MAI             다글로 / 클로바
   자동(원클릭)          반수동/에이전트        가져오기
   TIMELINE              CONTENT            REFERENCE
          └─────────────────┼──────────────────┘
                            ▼
                 Transcript QA (조각 단위) ──→ 관측값 기록
                            ▼
                 C0 엔진 간 정렬 (앵커)
                 C1 불일치·누락 표시 ──────────→ 쌍 불일치 관측값 기록
                            ▼
      강의자료(MaterialPage 용어) + 계획서 ─→ C2 용어 교정 (숫자·이름 제외)
                            ▼
                 [C3 AI 제안 — 적용은 사용자 승인]
                            ▼
                 + 사용자 Correction (최우선)
                            ▼
                 CANONICAL TRANSCRIPT vN
               ┌────────────┼─────────────┐
               ▼            ▼             ▼
            검색         Note Job        AI Q&A
```

---

## 8. 모듈 설계

### 8.1 Ingest — `sort_recordings.ps1` 대체

- **감시 폴더**(설정 가능): `Documents\소리 녹음`, 다운로드 폴더(다글로·카톡 PC 저장), 드래그앤드롭.
- **추정 근거**: 각 근거는 Evidence로 저장하고 가중치로 확신도를 계산한다.
  - 앱 녹음 메타데이터(exact)
  - 파일 **생성** 시각 + 길이와 시간표의 겹침. 수정 시각은 쓰지 않는다.
  - 다글로 제목이나 파일명 속 날짜. 시간표와 충돌하면 **보류**한다.
  - 길이 vs 수업 시간(partial 판정)
  - 전사 후 내용 단서(사용자 확인용 근거로만)
- **흐름**: 감지 → 해시 중복 검사 → 추정 → **확인 대기함**(근거 표시) → 확인 → 이동 + MoveLog → Lecture 연결. 자동 확정은 옵션이고 기본값은 끈다.
- **빠진 녹음**: (Schedule − Exception)에 녹음이 없으면 현황판에 표시한다.

### 8.2 녹음 (v2 §2~§4 + 구체화)

- **[권고]** 네이티브 레이트로 캡처하고 1분 WAV 세그먼트로 저장한다(모노 16-bit 약 346 MB/시간, 임시). 종료 시 병합 → 마스터 인코딩 → 길이 검증 → 세그먼트 삭제. 비정상 종료 시 복구를 제안한다.
- 녹음기는 **별도 프로세스**로 두고, UI와는 IPC로 레벨·상태만 주고받는다.
- 시작 순간에 시작 시각·장치·loopback 여부·Course/Lecture를 DB와 사이드카 JSON에 기록한다.
- **[미정]** 건강 점검 임계값: 초기 보정점은 -47 dB 수준(Transcribe 빈 결과). 실제 강의 5건 이상의 분당 레벨 분포로 확정하고, 단위(dBFS/LUFS/mean_volume)를 먼저 통일한다.
- 가져온 녹음도 분당 음량 프로파일을 계산한다. dynaudnorm은 파생본에만 적용한다.
- 한 Lecture에 MediaAsset 여러 개(앱 + 휴대폰)를 허용하고 주 음원을 선택한다. 같은 수업의 두 기기 녹음은 `device_type` 비교 관측값으로 쓴다.

### 8.2a 앱 녹음 중단 원인 분석 (사용자 추가 요구)

**범위**: **Lecture Hub 앱으로 녹음할 때**만 다룬다(마이크 녹음, PC 소리 녹음). 휴대폰 등에서 가져온 녹음은 대상이 아니다.

**목표**: 녹음이 멈추거나 끊겼을 때 **왜 멈췄는지** 알려 준다. 특히 "내가 멈춘 것"과 "시스템·장치·사이트 문제로 멈춘 것"을 구분한다. 원인마다 **확정 / 추정 / 불명**을 붙이고 근거(Evidence)를 남긴다. 추정을 확정처럼 말하지 않는다.

**구분할 수 있는 정도**

| 상황 | 구분 가능성 | 이유 |
|---|---|---|
| 내가 멈춤 vs 시스템·장치가 멈춤 | **확정** | 정지 버튼·단축키, OS 전원 알림, 장치 알림을 앱이 직접 받는다. 사용자가 누르지 않았는데 멈췄으면 그 자체로 "수동 정지가 아님"이 확정된다 |
| 앱이 강제로 죽음 | 대부분 확정, 일부 추정 | 다음 실행 때 heartbeat·크래시 로그·Windows 이벤트 로그를 대조한다 |
| 온라인 강의 **사이트·서버 문제** (PC 소리 녹음) | **추정까지만** | 사이트가 멈춰도 녹음은 계속되고 무음만 들어온다. "브라우저 재생이 멈췄다", "같은 시각에 네트워크가 끊겼다"는 알 수 있다. 하지만 사용자가 영상을 일시정지한 건지 사이트가 버퍼링하거나 끊긴 건지는 오디오만으로 확정할 수 없다 |

**중단 원인 분류**(`StopReport.cause`)

| 원인 | 판정 신호 | 확신 |
|---|---|---|
| `user_stop` | 정지 버튼·단축키 이벤트(누가, 어디서 눌렀는지 Event에 기록) | 확정 |
| `scheduled_stop` | 예약 종료(수업 종료 시각 자동 정지 등) | 확정 |
| `device_lost` | 장치 제거·무효화 알림(마이크·USB·블루투스 분리) | 확정 |
| `default_device_changed` | 기본 출력 장치 변경(이어폰 뽑음 → PC 소리 녹음 대상이 바뀜) | 확정 |
| `system_sleep` / `system_shutdown` | 녹음 중 전원 알림 수신. 못 받았으면 다음 실행 때 Windows 시스템 이벤트 로그(절전·종료·비정상 종료)와 마지막 heartbeat 시각을 대조 | 확정 또는 추정 |
| `battery_critical` | 전원 상태 알림 | 확정 |
| `disk_full` / `write_error` | 쓰기 오류 코드 | 확정 |
| `app_crash` | 크래시 로그 있음 + 정상 종료 표시 없음 | 확정 |
| `process_killed` / `unknown` | 정상 종료 표시·크래시 로그·OS 이벤트가 모두 없음 | 추정 / 불명 |

**멈추진 않았지만 소리가 끊긴 경우**(`RecordingAnomaly`, 녹음 파일은 계속 기록됨)

| 이상 | 판정 | 표시 예 |
|---|---|---|
| `source_silent` | 레벨이 기준 아래로 N초 이상 | "14:32부터 소리가 거의 없음" |
| `playback_stopped` | (PC 소리) 브라우저 등 앱별 오디오 세션이 비활성으로 바뀜 | "브라우저 재생이 멈춤 — 일시정지 또는 사이트 문제(구분 불가)" |
| `network_drop_suspected` | (PC 소리) 같은 시각에 Windows 네트워크 연결 상태가 끊김으로 바뀜 | "같은 시각 네트워크 끊김 → 사이트 재생 중단 가능성 높음(추정)" |
| `dropout` | 캡처 버퍼 누락 | "버퍼 누락 3회(총 0.4초)" |
| `clipping` | 피크 포화 | v2 §4 |

소리가 끊기면 **녹음 중에 바로 알린다**(작은 알림). 수업이 끝난 뒤에야 발견하는 일을 막기 위해서다. v2 §4.2와 같은 원칙이다.

**구현 방식**

- **예방**
  - 녹음 중에는 시스템 유휴 절전을 막는다(Windows 실행 상태 요청).
  - 시작할 때 "덮개 닫기 = 절전" 설정이면 "덮개를 닫으면 녹음이 멈춥니다"라고 알린다.
  - 디스크 여유가 예상 녹음 크기보다 적으면 미리 경고한다.
- **heartbeat**: 녹음 세션 폴더에 5초마다 마지막 생존 시각과 세그먼트 번호를 쓴다. 정상 종료 때는 `stop.json`(원인 포함)을 쓴다. 다음 실행 때 `stop.json`이 없는 세션을 찾아 원인 분석 → 세그먼트 복구 제안 → 보고서를 만든다. 마지막 WAV 세그먼트의 헤더가 깨져 있으면 데이터 길이로 복구한다.
- **장치 끊김 자동 이어 녹음**: 장치가 끊기면 같은 장치가 돌아오거나 새 기본 장치가 잡힐 때 새 세그먼트로 이어서 녹음한다. 끊긴 구간은 세션 타임라인에 **공백(gap)**으로 기록한다.

**보고 (Progressive Disclosure)**

```text
L1  녹음 ⚠
L2  14:32:10에 멈춤 — 원인: 절전 모드 진입(확정) · 14:32–14:47 공백 15분 · 녹음된 부분은 복구됨
L3  근거: 전원 알림 수신 14:32:09 · 마지막 heartbeat 14:32:10 · 재개 14:47:02(새 세그먼트)
    [공백 구간 보기] [다른 녹음으로 메우기] [상세]
L4  Event 원문, Windows 이벤트 로그 발췌, 세그먼트 목록
```

```text
(PC 소리 녹음 예)
L2  녹음은 계속됐지만 21:05–21:09 소리 없음 — 브라우저 재생 멈춤 · 같은 시각 네트워크 끊김 → 사이트 재생 중단 가능성 높음(추정)
```

- **공백 메우기**: 같은 수업에 휴대폰 녹음처럼 다른 녹음이 있으면, 공백 구간만 그 녹음으로 채우자고 제안한다. 채운 구간은 출처를 표시한다.
- **작업 중단도 같은 틀로**: 전사 작업이 멈춘 경우도 같은 "중단 원인" 카드로 보여 준다. 원인은 사용자 취소 / 한도 대기 / 429 / API 오류 / 에이전트 실패 / QA 실패로 구분한다(§6.3 상태 모델과 같은 원천).

### 8.3 제공자 프리셋 (설정 파일, `verified_at` 필수)

```yaml
gemini_transcribe:
  mode: automatic
  chunk_max_duration: 20m
  split: silence_aware(window=±30s)
  preprocess: [dynaudnorm]
  quota: {requests_per_day: 25, tokens_per_minute: 10000}
  on_429: use_retry_delay_from_response_else_backoff
  auto_retry: {transient_errors: 2, qa_monotonic_fail: 1}
  post_checks: [monotonic_timestamps, coverage, tail_repetition(lines=40), empty_chunk]
  requires_consent: true
  verified_at: 2026-09-25

mai_playground:
  mode: semi_manual            # 또는 agent_assisted(§8.6, PoC 후)
  format: mp3
  bitrate: 40k
  sample_rate: 16000
  channels: 1
  max_file_bytes: 10_000_000
  chunk_max_duration: 30m
  post_checks: [coverage(early_stop), speaker_label_strip, monotonic_timestamps]
  requires_consent: true
  verified_at: 2026-09-28

daglo: {mode: import_only}
clova: {mode: import_only, has_speaker: true}
whisper_local: {mode: automatic, status: candidate}   # 오프라인·보정 세트용 후보. 미측정
```

- 조각 경계는 명목 경계 ±30초 안의 가장 긴 무음으로 잡는다. 무음이 없으면 명목 경계를 쓴다. 오프셋은 **실제 경계 ms**로 기록한다.
- 크기: CBR은 `bitrate × duration / 8`로 추정한다. 생성 후 실측하고, 초과하면 줄여서 다시 자른다.
- **[미정]** 마스터 비트레이트(BENCH-001). 가져온 원본은 그대로 마스터가 된다.

### 8.4 Google Transcribe 원클릭 — `transcribe.ps1` 대체

**흐름**: `[Google Transcribe 실행]`(CLI: `lecturehub transcribe <lecture> --provider gemini`)
→ 동의 확인(R6)
→ 프리셋 확인
→ 파생 오디오 생성
→ Smart Split
→ 한도 확인(QuotaLedger)
→ 작업 큐
→ 조각별 전사
→ 재시도/QA
→ 병합
→ Transcript 등록(role 기본값 timeline)
→ 관측값 기록

사용자는 조각 파일이나 API를 직접 다루지 않는다.

**재시도 정책**
- 429: 응답의 재시도 대기 시간을 따른다. 없으면 지수 백오프(`rate_limited` → `retrying`).
- 일일 한도 소진: `waiting_for_quota`로 두고, 다음 가능 시점을 추정해 "추정"으로 표시한다. **[미정]** 리셋 시각 규칙은 확인이 필요하다.
- 일시 오류: 2회까지 자동 재시도하고, 그래도 안 되면 `failed`. 해당 조각만 다시 돌릴 수 있다.
- QA 단조성 실패(타임스탬프 붕괴): 자동 1회 재실행하고, 그래도 실패하면 `qa_warning`.
- 부분 결과는 항상 `raw_output_path`에 남긴다.

**전사 QA 검사**

| 검사 | 실제 사례 |
|---|---|
| 커버리지 / 조기 종료 | MAI 27분 → 23분 |
| 단조성 | `00:47 / 16:50 / 33:40` |
| 끝부분 반복(마지막 40줄) | Gemini 반복 루프 |
| 밀도 공백(분당 음절이 다른 전사본보다 크게 낮은 구간) | 실습 9/17 98 vs 148 |
| 빈 조각 | -47 dB 구간 |

**호환 출력**: `전사본\<과목>\yy.M.d 과목.txt`(Transcribe), `… (MAI).txt` 등 기존 규칙으로도 내보낸다.

### 8.5 MAI 반수동 보조 — `save_chunk_file.ps1` 대체

- 조각을 준비하고, 조각별로 [파일 위치 열기] / [결과 붙여넣기]를 제공한다. 다운로드 폴더의 `mai_<조각>.txt`를 자동으로 가져온다. 오프셋은 자동으로 더한다.
- `Speaker N` 라벨을 먼저 지운 뒤 시각을 파싱한다.
- CLI: `lecturehub mai prepare|import|status`
- **[미정]** MAI 정식 API: Azure for Students는 한국 리전만 지원한다. 다른 구독·리전·비용을 확인해야 한다.

### 8.6 에이전트 보조 MAI (외부 어댑터, PoC 후)

```
[Claude로 MAI 시작] → ProcessingJob(kind=agent_task, executor=claude_cli, manifest_path=…)
  → manifest: 조각 목록·경로·기대 결과 파일명·저장 폴더·안전 규칙(탭 앞 확인, 파일 칩 확인 후 전송, 마이크 버튼 금지)
  → Claude(브라우저 자동화) → 결과 txt를 감시 폴더에 저장
  → 앱이 가져오기 + 오프셋 + QA → 완료 판정은 앱이 한다
```

- 앱은 에이전트의 "완료" 보고가 아니라 **결과 파일과 QA**로만 완료를 판정한다.
- 어댑터는 별도 프로세스로 돌리고 타임아웃을 둔다. 실패하면 job을 `failed`로 두고 [수동으로 진행]을 바로 제공한다. 코어에는 영향이 없다.
- 표기는 "보조 자동화(사용자 자리에 있어야 함)"다. MAI 탭이 화면 앞에 있어야 하기 때문이다.
- **PoC 관문**: ① 비대화 모드(`claude -p`)에서 Chrome 연동이 되는지 ② 조각 3개 연속 성공 ③ 업로드 실패 시 마이크 버튼을 누르지 않는지.

### 8.7 전사본 비교·정렬 — `stt_compare.py`, `mai_gaps.py`, `mai_range.py`, `num_check.py` 흡수

- 공백·문장부호·군말을 뺀 음절열에서 **12자 고유 앵커**로 전사본끼리 구간을 맞춘다.
- 같은 구간을 엔진별로 나란히 보여 주고, 한쪽에만 있는 대목을 강조한다.
- 전사본이 2개 이상인 강의는 쌍 불일치 관측값을, 3개 이상이면 엔진별 추정 관측값을 자동으로 기록한다(§8.9).
- 숫자 검사: 노트·Canonical의 숫자가 어느 원시 전사본·자료에도 없으면 경고한다.

### 8.8 Canonical Transcript 생성 (M5)

| 단계 | 내용 | LLM |
|---|---|---|
| **C0 정렬** | timeline 전사본의 시각을 앵커로 content 텍스트에 옮긴다. 세그먼트 단위는 content 전사본의 문장이다(약 1분 창 안). 시각이 앵커에서 오면 `anchored`, 사이를 채우면 `interpolated` | 없음 |
| **C1 불일치 표시** | 세그먼트별 엔진 합의도를 계산한다. 강한 불일치는 `engine_disagreement`. content에 빠진 구간은 timeline으로 채우고 `single_source`, 둘 다 없으면 `coverage_gap` | 없음 |
| **C2 자료 용어 교정** | 매칭된 MaterialPage에서 용어 사전을 만든다. 엔진 변형이 사전 용어와 편집거리 안에 있고 **다른 엔진 ≥1개가 사전 형태를 그대로 냈을 때만** 교정한다(Evidence: engine_agreement + material_term). 어느 엔진도 사전 형태를 내지 않았으면 교정하지 않고 제안만 남긴다. **숫자·사람 이름은 교정하지 않는다**(R3) | 없음 |
| **C3 AI 제안** (방학) | 불확실 세그먼트에 대해 LLM이 해석안과 근거를 제안한다. `ai_proposal_pending`으로 두고, 사용자 승인 전까지 적용하지 않는다 | 있음 |
| **사용자 교정** | Correction(anchor 기반, R4). 최우선으로 적용한다 | — |

**우선순위**: 사용자 교정 > (엔진 합의 ∧ 자료 용어) > content 기본 텍스트 > timeline 텍스트 > reference.

**예시**

```text
00:37:21–00:37:28  "레이놀즈 수가 증가하면..."   confidence: high
  source: MAI "레이놀즈 수가 증가하면" · Transcribe "레이놀스수가 증가하면" · 다글로 "레이놀즈수가 증가하면"
  material: Week4.pdf p.17 "Reynolds number / 레이놀즈 수"
  correction: (MAI 텍스트 유지 — 교정 불필요, 합의 + 자료로 확신도 상승)
```

**내보내기 형식**(Note Job·사람용 `canonical.txt`)

```text
[00:37:21] 레이놀즈 수가 증가하면 ...
[00:41:05] 이 구간 유량은 {?숫자 불일치 말:"3.5" | 자료 p.19:"35"} 이고 ...
[00:52:10] {?불확실 MAI:"소문" | TR:"수문" — 자료 근거 없음} 을 열면 ...
```

### 8.9 관측 통계와 추천

**수집**: 전사·QA·정렬·작업이 끝날 때마다 `EngineMetricObservation`을 자동으로 기록한다. 표본 단위는 비교 세트(강의 × 음원)다.

**시드**: 26-2의 6개 비교 세트(기존 `STT_엔진비교.md`, 사용자 PC에 있음)를 `method=pairwise_lsq_2026-09`, `metric_kind=estimate` 관측값으로 가져온다. 코드에 상수로 넣지 않는다.

**엔진 2개만 도는 문제(R1) 보완**
- **보정 세트**: 강의 유형별로 가끔 세 번째 엔진을 돌린다(휴대폰 녹음이 있으면 다글로, 없으면 whisper_local 후보). 주기는 **[미정]**이고, 제안은 "유형별 월 1회"다.
- **정답 발췌**: 사용자가 무작위 3~5분 발췌를 끝까지 검수하면 `ground_truth` CER을 기록한다. 불확실 구간 교정(R2)은 여기에 넣지 않는다.

**표시 규칙**
- 모든 수치에 `value · n(비교 세트) · 기간 · 범위(scope) · 방법 · 갱신일`을 함께 둔다.
- `estimate`에는 "정답 기반 오류율 아님" 문구를 붙인다.
- n < 5(설정 가능)이면 숫자보다 **"데이터 부족"**을 먼저 보여 주고, 순위·우열 표현을 하지 않는다.
- n ≥ 5이면 값과 범위(최소~최대 또는 부트스트랩 구간)를 함께 보여 준다.

**추천**
- 목적 선택: 내용 정확성 우선 · 시간축 우선 · 완전 자동화 우선. 처리속도·비용·오프라인 목적은 데이터가 생길 때까지 숨긴다.
- 출력: 추천 워크플로 + 이유 목록(각 이유는 지표·n에 연결). 데이터가 부족하면 **"기본 정책"**(Transcribe → timeline, MAI → content)이라고 표시하고 "추천"이라고 부르지 않는다.
- 추천은 결정을 대신하지 않는다. 역할 변경은 사용자가 확정한다(`role_decided_by`).
- 조건별 비교(기기·과목·강의 유형)는 해당 조건의 n이 기준을 넘을 때만 보여 준다.

### 8.10 자료 수집·매칭 — `etl_수집.js`, `match_materials.py` 대체

- **수집 [미정]**: ① Canvas 개인 토큰이 SNU eTL에서 허용되면 API를 직접 부른다. ② 허용되지 않으면 브라우저 세션에서 `etl_수집.js`를 돌리고 결과 JSON을 가져온다(`while(1);` 제거). ③ 큰 파일은 크기를 먼저 보여 준다(GIS 1.9 GB 사례).
- 수업 N시간 전에 새 업로드를 확인해 미리 받아 둔다.
- 쪽 단위 추출: PDF는 PyMuPDF, PPTX는 python-pptx. **[미정]** HWP(hwp5txt 계열, 품질 제한).
- **매칭 신호**(모두 Evidence로 저장)

| 신호 | 계산 |
|---|---|
| eTL 업로드 시각 | 수업 전 24시간 안이면 강함. 한 날 여러 주차가 몰려 올라온 과목은 자동으로 약화 |
| 계획서 주차 | 날짜 → 주차 → 주제 |
| 쪽 대조 | 전사 5분 창 × MaterialPage BM25 → 쪽 범위 |
| 핵심어 빈도 | 과목 전체 대비 이 강의에서 튀는 용어 |
| 기존 노트 | 노트에 적힌 자료명 |

- 표·수치는 쪽 이미지와 함께 보여 준다(PDF 텍스트 순서 불신).
- `강의자료_매칭.md`를 DB에서 다시 생성할 수 있어야 한다.

### 8.11 Note Job + QA

```
_lecturehub\jobs\2026-09-22_수리학_6강\
├── JOB.md                 목적, 산출물 경로, 모드(new / append), 규칙 참조(lecture-notes-html 스킬 — 복제 금지)
├── canonical.txt          통합 전사본(불확실 표시 인라인) — 있으면 주 입력
├── canonical_flags.json   불확실 세그먼트 목록(시각·종류·후보·근거)
├── transcripts\           원시 전사본(timeline/content/reference) — 근거 확인용
├── materials\             매칭된 쪽 텍스트 + 쪽 이미지
├── qa_flags.json          전사 QA 경고
└── existing_note.html?    있으면 append 모드
```

- Canonical이 없으면 원시 전사본 + `transcript_diff.md`로 대체한다(v3 방식).
- **불확실 표시를 노트 규칙에 연결**한다. 파이프라인 규칙과 1:1로 맞물린다.
  - `numeric_mismatch` → "말한 수치와 슬라이드 수치를 병기"
  - `proper_noun_uncertain` → "이름은 빼기"
  - `engine_disagreement` / `coverage_gap` → "녹취상 명확하지 않다고 표시"
- **실행**: `claude -p` / `codex exec` 어댑터(`ProcessingJob.executor`). CLI가 없거나 한도가 떨어졌으면 작업 폴더만 만들고 `waiting_user`로 둔다.
- **재생성 금지**: 노트가 있으면 append가 기본이고, 새로 만들려면 명시적으로 새 버전을 골라야 한다. 적용 전에 이전 버전을 자동 보관한다.
- **자동 QA**
  - base64 src 길이
  - 치환 안 된 placeholder
  - 전사본·자료에 없는 숫자
  - 템플릿에 없는 CSS 클래스
  - Playwright 1000×1200 / 390×900 전체 스크린샷, `reduced_motion`
  - **Canonical의 불확실 구간을 노트가 단정문으로 확정했는지**(해당 시각 섹션의 표시 여부 확인)

### 8.12 라이브러리·검색·현황판

- SQLite FTS5 `trigram`으로 원시 전사본·Canonical·자료 쪽·노트를 색인한다. **3글자 미만 질의("부력")는 trigram이 가속하지 못하므로 `LIKE`로 대체한다.**
- 검색 결과는 기본으로 **Canonical 텍스트**를 보여 주고, 원시 전사본 결과는 펼쳐서 볼 수 있게 한다. 결과마다 타임스탬프 재생, 자료 쪽, 노트 섹션으로 가는 링크를 둔다.
- 현황판은 매칭표의 앱 버전이다. 녹음/전사/자료/통합 전사/노트 상태, 빠진 녹음, eTL 마감·시험(읽기 전용)을 보여 준다.

---

## 9. UX 원칙 — Progressive Disclosure

> **Simple by default, deep on demand.** 기본 화면에는 상태와 다음 행동만 둔다. 근거·수치·로그는 사용자가 요청할 때 단계적으로 연다.

### 9.1 단계

| 단계 | 여는 방법 | 보여 주는 것 |
|---|---|---|
| **L1 기본** | 항상 | 강의별 ✓/●/⚠/○ 상태(녹음·전사·자료·통합 전사·노트)와 주 행동 버튼 하나([학습하기] / [전사 시작] / [검토하기]) |
| **L2 요약** | hover **또는 클릭·포커스**(키보드·터치 대응) | 엔진 목록, QA 결과, 역할, 한 줄 장단점, 대표 지표 하나(+n) |
| **L3 상세 패널** | [상세] | 엔진별 역할·QA, [엔진 비교] [차이 보기] [통합 전사본] [불확실 구간 검토] |
| **L4 전문가** | 설정에서 켜기 또는 [원자료] | ChunkPlan, 커버리지·단조성·밀도, 재시도 이력, 원시 출력, 프리셋, 처리 로그(Event), 지표의 n·방법·계산 시각, Evidence |

### 9.2 규칙

- L1에는 **숫자 지표를 두지 않는다**(UX-001). 상태 기호와 행동만 둔다.
- 경고는 L1에 ⚠ 하나로만 표시하고, 원인은 L2 이상에서 보여 준다. 한도 대기는 경고가 아니라 "대기 중"으로 표시한다.
- 지표가 나오는 모든 곳(L2 이상)에 n과 성격 문구를 같이 둔다. n이 적으면 "데이터 부족"을 먼저 보여 준다.
- 수업 중 화면(녹음 중)은 v2 §25 그대로다. 과목·음원·경과 시간·레벨·상태·북마크·정지만 둔다.

### 9.3 화면 예시

```text
L1  수리학 6강 · 9/22            녹음 ✓  전사 ✓  자료 ✓  통합 전사 ⚠  노트 ✓     [검토하기]

L2  (전사 ✓ 위)  Google Transcribe · MAI · 다글로 — 3개 엔진, QA 통과
    (MAI 위)     역할: 내용 · 강점: 현재 데이터에서 내용 확인에 강함 · 약점: 반수동, 실행별 변동
                 상대 불일치 추정 5.8% (비교 세트 n=6, 2026-09, 정답 기반 아님)   [상세]

L3  통합 전사본 v1 — 불확실 7 · 자료 근거 연결 42 · 엔진 불일치 13
    [전사본 보기] [불확실 구간 검토] [엔진 비교] [상세]
```

### 9.4 작업 상태 카드 (Google Transcribe / MAI)

```text
준비됨 [전사 시작] → ● 처리 중 3/4 조각 [상세] → ✓ 완료 · QA 통과 [보기]
⚠ 3번 조각 재검토 필요 (커버리지/타임스탬프) [해당 조각 다시 실행] [상세]
⏸ 오늘 자동 전사 한도에 도달 — 남은 조각 2 · 다음 가능 약 17:00(추정) [대기열 유지]

MAI  ✓ #1 00:00–29:48  ● #2 29:48–59:31  ○ #3 59:31–68:12   [Claude로 시작] [수동으로 진행]
     ⚠ #2 커버리지 26:10 / 29:43 [다시 실행] [결과 확인]
```

### 9.5 엔진 비교 화면 (L3에서 [엔진 비교])

| 항목 | MAI | Google Transcribe | 다글로 |
|---|---|---|---|
| 현재 역할 | 내용 | 시간축 | 참고 |
| 자동화 | 반수동 / 보조 자동화 | 자동 API | 가져오기 |
| 상대 불일치 추정 | 값 · 범위 · n | 값 · 범위 · n | 값 · 범위 · n |
| 커버리지 경고율 | 동적 | 동적 | 동적 |
| 타임스탬프 품질 | 관측 | 관측 | 관측 |
| 처리 속도(분/음원시간) | 동적 | 동적 | — |
| 제공자 제한 | 프리셋 | 프리셋 | — |
| 표본 수 / 마지막 갱신 | n · 날짜 | n · 날짜 | n · 날짜 |

필터: 기간(이번 학기 / 최근 90일 / 전체), 기기, 과목, 강의 유형. 필터 조건의 n이 기준 미만이면 "데이터 부족"으로 표시한다.

---

## 10. 기술 스택 [권고 — Phase R PoC 후 확정]

| 층 | 권고 | 이유 | 전환 조건 |
|---|---|---|---|
| 코어·CLI | Python 3.12 | 기존 도구 재사용, 에이전트 친화 | — |
| 녹음 | PyAudioWPatch(WASAPI loopback) 또는 `soundcard`, 별도 프로세스 | 검증된 loopback, 격리 | 90분 테스트 실패 시 Rust `cpal` 사이드카(IPC 동일) |
| UI | pywebview(WebView2) + 가벼운 웹 프런트 | Tauri와 같은 WebView2, Python 직접 호출 | 녹음기를 Rust로 바꾸면 Tauri 재검토 |
| 미디어 | FFmpeg(번들) | dynaudnorm·조각·인코딩·ebur128 | — |
| 저장 | SQLite(WAL) + 파일시스템, FTS5 trigram | — | — |
| 에이전트 어댑터 | 별도 프로세스(`claude -p`, `codex exec`) | 코어 격리 | — |
| 비밀값 | Windows 자격 증명 관리자(`keyring`) | Gemini API 키 | .env 금지 |
| 패키징 | **[미정]** PyInstaller one-folder | — | 한글 경로 실행 테스트 필수 |

**Windows·한글 필수 규칙**
- `uv run` 트램폴린은 한글 경로에서 실패한다. venv 파이썬을 직접 호출한다.
- 콘솔은 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`로 설정한다.
- 쓰기는 UTF-8(호환이 필요하면 BOM)로 하고, 읽기는 BOM 유무와 CRLF/LF를 모두 허용한다.
- 새 PowerShell 스크립트는 만들지 않는다.

---

## 11. 저장 전략 — 제자리 색인

- 학기 루트(`C:\Users\JH\Documents\대학\26-2\`)를 라이브러리 루트로 등록한다. 기존 폴더·이름 규칙을 그대로 읽고, 새 파일도 같은 규칙으로 쓴다.
- 앱 전용 데이터(DB, 조각, jobs, 버전 보관, Canonical 내보내기)는 `<학기 루트>\_lecturehub\`에 둔다.
- **첫 색인은 읽기 전용이다.** 이동·이름 변경은 확인 + MoveLog를 거친 뒤에만 한다.
- 기존 전사 파일의 엔진은 포맷으로 판별한다. 애매하면 `unknown`으로 두고 사용자에게 묻는다.

| 엔진 | 판별 규칙 |
|---|---|
| 다글로 | BOM 없음, `MM:SS ` 뒤 공백 |
| 클로바 | BOM + 제목/날짜/길이 머리말, `참석자 N` |
| Transcribe | BOM + CRLF |
| MAI | `MM:SS` 다음 줄에 `[S1]` |

- 다음 학기부터는 루트를 추가 등록하고, 학기 간 검색은 한 DB 뷰로 묶는다. 통계는 학기를 넘어 누적한다.

---

## 12. 로드맵 (날짜는 제안)

목표: **중간고사(10월 말) 전에 검색·현황판과 Google 원클릭 전사를 쓸 수 있게 한다.**

| 단계 | 시점 | 내용 | 완료 기준 |
|---|---|---|---|
| **M0 기반** | ~10/5 | 저장소, `docs/` 정본 분할, **스키마 전체 골격**(Canonical·Metric·Evidence·Event 테이블 포함, 화면 없음), 시간 유틸, 4개 포맷 파서, 합성 픽스처 | TIME·PARSE·EVENT-001 통과 |
| **M1 색인·검색** | ~10/12 | 26-2 읽기 전용 색인, FTS 검색 CLI, 현황판(텍스트/HTML), **6개 비교 세트 시드 관측값 가져오기** | 매칭표 모든 행 = Lecture. `lecturehub metrics`가 n·방법과 함께 출력 |
| **Phase R 녹음 PoC** (병렬) | ~10/12 → 실제 수업 | v2 §28 절차 + **heartbeat·stop.json·전원/장치 알림 기록**(§8.2a), 실제 수업 3회 이상 병행 녹음 | 90분 드롭아웃 0, 메모리 증가 없음, STOP-001~004 |
| **M2 Ingest + 원클릭 전사** | ~10/26 | 확인 대기함, 분류 이식, **Google 원클릭**(동의·프리셋·Split·한도·큐·재시도·QA·병합), 작업 상태 모델, MAI 반수동 보조, 관측값 자동 축적(QA·운영·쌍 불일치), 호환 출력 | AUTO-STT-001~004, JOB-001, CONSENT-001 통과. 새 녹음 1건이 CLI로 끝까지 처리됨 |
| **M3 GUI v1** | ~11/9 | pywebview 셸, **Progressive Disclosure L1~L3**(L4는 원자료 JSON 뷰), 작업 상태 카드, 엔진 비교 기본 표, 확인 대기함, 검색 + 재생 | UX-001~002, METRIC-002 통과 |
| **M4 녹음 통합** | ~11/23 | 녹음기 연결, 사전 점검 UI, 북마크, 복구, **중단 원인 보고서·장치 끊김 자동 이어 녹음·PC 소리 재생 중단/네트워크 추정·공백 메우기 제안** | v2 AUDIO-001~007, STOP-001~008 |
| **M5 자료·통합 전사·노트** | 학기 말 | eTL 수집, 매칭 제안, **Canonical C0~C2 + Correction**, Note Job(Canonical 입력) + 자동 QA + 버전 | CANON-001~008, NOTE-001~004 |
| **방학** | 12~2월 | C3 AI 제안, 에이전트 MAI(PoC 관문 후), 조건별 추천·통계 대시보드, 보정 세트·정답 발췌 도구, 학습 작업공간, AI Q&A | AGENT-001~003, METRIC-001~006 |
| 이후 | — | 화면 녹화 | v2 §16 |

**원칙**
- 각 단계 결과물은 바로 실사용한다.
- Addendum 기능 때문에 M0/M1을 늦추지 않는다. M0/M1에서는 스키마 자리만 만든다.

---

## 13. 테스트 명세 (v2 §23 유지 + 아래)

| ID | 내용 | 기대 결과 |
|---|---|---|
| TIME-001 | 조각 오프셋 + 조각 내 시각 | 1:29:59.9 이후 `1:30:xx`(반올림 실패 방지) |
| TIME-002 | 무음 경계(비정수 분) 조각 오프셋 | 실제 경계 ms 기준으로 정확 |
| TIME-003 | `Speaker 1` + 시각 헤더 | "10:01" 오인 없음 |
| PARSE-001~004 | 다글로/클로바/Transcribe/MAI 픽스처 | 엔진 판별, 세그먼트 수·시각 일치 |
| PARSE-005 | BOM/CRLF/cp949 | 앞 둘 정상, cp949는 명확한 오류 |
| DEDUP-001 | 바이트가 같은 전사본 | 하나로 인식 + 경고 |
| INGEST-001~005 | 자정 넘김 / 과목 충돌 보류 / 무의미한 파일명 → 대기함 / MoveLog 되돌리기 / 한글·괄호 경로 | 각각 올바르게 처리 |
| TQA-001~004 | 조기 종료 / 타임스탬프 붕괴 / 끝 반복 / 대화 누락 | 각 경고 발생 |
| SPLIT-001 | 68분 → MAI 프리셋 | 조각 ≤ 10 MB·≤ 30분, 오프셋 합 = 전체 길이 |
| QUOTA-001 | 하루 25회 초과 | 26번째는 `waiting_for_quota`로 넘어가고 작업 손실 없음 |
| **STOP-001** | 정지 버튼·단축키로 종료 | `user_stop`, 확정, `stop.json` 존재 |
| **STOP-002** | 녹음 프로세스 강제 종료 | 다음 실행 때 비정상 종료 감지, 세그먼트 복구, `process_killed`/`unknown`(확정으로 표시하지 않음) |
| **STOP-003** | 녹음 중 장치 제거(모의) | `device_lost` 확정, 자동 이어 녹음, 공백 구간 기록 |
| **STOP-004** | 녹음 중 절전 진입 | `system_sleep`, 전원 알림 또는 OS 이벤트 로그 근거 |
| **STOP-005** | PC 소리 녹음 중 브라우저 재생 정지 | 녹음 중단이 아니라 `playback_stopped` 이상. "일시정지 또는 사이트 문제(구분 불가)"로 표시 |
| **STOP-006** | 강제 종료로 마지막 WAV 세그먼트 헤더가 깨짐 | 데이터 길이로 복구, 복구 전후 샘플 수 일치 |
| **STOP-007** | PC 소리 녹음 중 네트워크 끊김(모의) + 무음 | `network_drop_suspected` 추정, 녹음 중 알림 표시 |
| **STOP-008** | 디스크 여유 < 예상 녹음 크기 | 시작 전 경고 |
| **AUTO-STT-001** | 원클릭 → 프리셋 → 조각 → API → 병합 | 사용자 파일 조작 없이 Transcript 등록 |
| **AUTO-STT-002** | 조각 하나 API 실패 | 그 조각만 재시도 |
| **AUTO-STT-003** | 한도 초과 | `waiting_for_quota`, 작업 손실 없음, 한도 회복 후 이어서 진행 |
| **AUTO-STT-004** | 단조성 QA 실패 | 자동 1회 재실행, 그래도 실패하면 `qa_warning` |
| **JOB-001** | 상태 전이 | 허용되지 않은 전이 거부(예: done → running) |
| **CONSENT-001** | 동의 없는 과목에서 원클릭 | 고지 표시 전까지 업로드 0건 |
| **EVENT-001** | 이벤트 로그 | 수정·삭제 불가, 상태 변화마다 1건 이상 |
| **METRIC-001** | 새 비교 세트 추가 | 집계 n 증가, 값 재계산 |
| **METRIC-002** | n < 기준 | UI·CLI에 우열·순위 표현 없음, "데이터 부족" 표시 |
| **METRIC-003** | ground_truth와 estimate | 다른 kind로 저장·표시되고 섞이지 않음 |
| **METRIC-004** | 엔진 2개만 있는 세트 | 쌍 관측값만 생기고 엔진별 추정은 생기지 않음 |
| **METRIC-005** | 시드 가져오기 | 6개 세트가 method·기간과 함께 관측값으로 저장되고, 코드에 상수가 없음 |
| **METRIC-006** | 불확실 구간 교정 | ground_truth 지표에 반영되지 않음 |
| **CANON-001** | Canonical 생성 전후 | 원시 Transcript 파일·DB 불변(sha256 동일) |
| **CANON-002** | timeline 시각 + content 텍스트 결합 | 앵커 구간 시각 오차가 허용치 이내, `time_precision` 기록 |
| **CANON-003** | 자료로 교정한 용어 | Evidence에 material + engine_agreement |
| **CANON-004** | 강한 엔진 불일치 | 임의 확정 없이 `engine_disagreement` |
| **CANON-005** | 사용자 교정 → 재생성 | 교정 보존 |
| **CANON-006** | 말한 수치 ≠ 자료 수치 | 교정하지 않고 `numeric_mismatch`, 둘 다 내보냄 |
| **CANON-007** | 입력 전사본이 바뀌어 교정 위치를 못 찾음 | `orphaned` 목록에 표시, 조용히 버리지 않음 |
| **CANON-008** | MAI 조기 종료 구간 | timeline으로 채우고 `single_source` |
| **AGENT-001** | Claude CLI 없음·한도 소진 | MAI 수동 흐름이 그대로 동작 |
| **AGENT-002** | 브라우저 자동화 실패·타임아웃 | 코어 프로세스 영향 없음, job `failed` + 수동 전환 |
| **AGENT-003** | 에이전트가 "완료" 보고, 결과 파일은 부족 | 앱은 완료로 판정하지 않음(QA 기준) |
| **UX-001** | L1 화면 | 숫자 지표 없음 |
| **UX-002** | L3/L4 | 원 지표·방법·n·갱신일에 접근 가능 |
| NOTE-001~003 | placeholder / append 기본 + 이전 버전 보관 / 전사본에 없는 숫자 | v3와 동일 |
| **NOTE-004** | Canonical 불확실 구간을 노트가 단정문으로 씀 | QA 경고 |
| BENCH-001 | 강의 3유형 × 마스터 32/48/64/96 kbps → 파생 → MAI·Transcribe | 쌍 불일치 순위가 유지되는 최저 비트레이트 |

**픽스처 원칙**: 실제 강의 녹음·전사 전문은 저장소에 넣지 않는다. 짧은 발췌·합성 텍스트·합성 신호(무음, -47 dB 사인파, 클리핑)만 쓴다.

---

## 14. 결정 기록 (`docs/DECISIONS.md` 시드)

| ID | 결정 | 상태 | 근거 / 검증 |
|---|---|---|---|
| D-001 | Ingest 우선, 앱 녹음은 입력원 중 하나 | 결정 | 입력원 4종 |
| D-002 | 다중 엔진 전사, 역할 분리 | 결정 | 6세트 관측 |
| D-003 | 브라우저 자동화는 코어 밖(외부 어댑터) | 결정 | §3-3 실패 사례 |
| D-004 | 제자리 색인 + 이름 규칙 호환 | 결정 | 기존 흐름 보존 |
| D-005 | 원본 오디오 **+ 원시 전사본** 불변, 가공은 파생본 | 결정 | Addendum §4.2 |
| D-006 | 정수 ms, floor 표시 | 결정 | TIME-001 버그 |
| D-007 | Python 코어 + WebView2 | 권고 | Phase R 결과 |
| D-008 | 마스터 비트레이트 | 미정 | BENCH-001 |
| D-009 | 건강 점검 임계값 | 미정 | 실제 녹음 5건 이상 |
| D-010 | eTL 수집 방식 | 미정 | 토큰 허용 여부 |
| D-011 | MAI 정식 API | 미정 | 리전·비용 |
| D-012 | 패키징 | 미정 | 한글 경로 테스트 |
| D-013 | 녹음 세그먼트(WAV 1분) | 권고 | 강제 종료 복구 테스트 |
| D-014 | Canonical Transcript를 Note Job의 주 입력으로 | 결정 | Addendum §14 |
| D-015 | 엔진 성능은 DB 관측값에서 계산, 상수 금지. estimate/ground_truth 분리 | 결정 | Addendum §6 |
| D-016 | 관측 단위 = 비교 세트, 엔진별 추정은 3엔진 세트에서만 | 결정 | R1, R10 |
| D-017 | 자료 교정은 용어만, 숫자·이름은 교정하지 않음 | 결정 | R3, 파이프라인 규칙 |
| D-018 | 교정 앵커는 원시 전사본 범위 + 문맥 해시 | 권고 | CANON-005/007 |
| D-019 | 원클릭 외부 전사 전 제공자·과목별 1회 동의 | 결정 | R6, v2 §19 |
| D-020 | AgentJob 테이블 없이 ProcessingJob 확장 | 결정 | R9 |
| D-021 | 이벤트 로그는 M0부터 | 결정 | R8 |
| D-022 | 표시 기준 n(기본 5) | 권고 | METRIC-002, 사용 후 조정 |
| D-023 | 보정 세트 주기 | 미정 | 제안: 강의 유형별 월 1회 |
| D-024 | Gemini 일일 한도 리셋 시각 규칙 | 미정 | 제공자 문서 확인 |
| D-025 | 에이전트 MAI 자동화 도입 | 미정 | §8.6 PoC 관문 |
| D-026 | Progressive Disclosure 4단계를 UI 정식 원칙으로 | 결정 | Addendum §9 |
| D-027 | 앱 녹음 중단 원인 분석: 확정/추정/불명 구분, 사이트 문제는 추정까지만 | 결정 | 사용자 요구(2026-09-28), §8.2a |
| D-028 | 녹음 중 시스템 절전 방지 요청 | 권고 | Phase R에서 배터리 영향 확인 |

---

## 15. 위험 요소와 정책

- **외부 전송**: Gemini 무료 티어는 데이터 이용 조건이 있다(약관 확인 필요). 원클릭 전 동의(D-019)를 받는다. 과목별로 외부 전송 금지를 설정할 수 있다.
- **강의 녹음 정책**: 수업·학교 방침은 사용자 책임이다. 과목 설정에 메모 칸을 둔다.
- **제공자 변경**: 한도·UI는 예고 없이 바뀐다. 프리셋에 `verified_at`을 두고, 실패 패턴을 만나면 재검증 안내를 띄운다. 관측 통계에도 `engine_version`·기간을 남겨 버전 변화를 구분한다.
- **통계의 과신**: 작은 표본은 "데이터 부족"으로 표시하고, 추정치임을 명시한다(§8.9). 추천은 결정이 아니라 근거 제공이다.
- **범위 팽창**: Addendum 기능은 스키마 자리만 먼저 만든다. 구현은 로드맵 순서를 지킨다.
- **클로바노트**: 원본 음성을 직접 받는 경로만 지원한다.
- **디스크**: `_mai조각`처럼 쌓이는 파생본은 QA 통과 후 N일이 지나면 정리를 제안한다. 원시 출력 txt는 남긴다.
- **개발 연속성**: Claude Code와 Codex를 번갈아 쓴다. 정본 문서와 테스트가 기준이다.

---

## 16. 기존 도구 → 앱 모듈

| 기존 | 앱 모듈 | 방식 |
|---|---|---|
| `시간표.csv` | Course/Schedule | 가져오기 + 편집 |
| `sort_recordings.ps1`, `_이동기록.csv` | ingest | Python 이식 + MoveLog |
| `transcribe.ps1`, `_전사기록.csv` | transcription.gemini, QuotaLedger | Python 이식 |
| `save_chunk_file.ps1`, `_mai조각\` | transcription.mai_assist | Python 이식 |
| `etl_수집.js` | materials.etl | 결과 JSON 가져오기 → 토큰 방식 검토 |
| `match_materials.py` | matching | 감싸기 → 점진 이식 |
| `stt_compare.py` 외 비교 도구 | compare + metrics(시드·관측) | 감싸기 |
| `mai_gaps.py`, `mai_range.py`, `grep_many.py`, `num_check.py` | compare / search / notes.qa / canonical C1 | 감싸기 → 이식 |
| `note_lib.py`, `빌드스크립트\build_*.py` | notes (Note Job) | 그대로(에이전트 사용) |
| `qa_shot.py` | notes.qa | 감싸기 + 검사 추가 |
| `강의자료_매칭.md` | 현황판 + 내보내기 | DB에서 재생성 |
| `STT_엔진비교.md` | metrics 시드 | 관측값으로 가져오기 |
| `lecture-notes-html` 스킬 | Note Job 규칙 | 참조(복제 금지) |

---

## 17. 에이전트 첫 작업 지시

```text
docs/lecture-hub/Lecture_Hub_Plan_v3.1.md를 먼저 읽는다(정본). reference/는 근거 확인용.
[미정] 항목은 확정하지 않고 DECISIONS.md에 제안으로 남긴다.

M0:
1. 새 저장소 lecture-hub 뼈대: pyproject, src/lecturehub/, tests/, docs/(PRODUCT_SPEC, ARCHITECTURE, AUDIO_SPEC,
   DATA_MODEL, TEST_SPEC, DECISIONS, UX_PRINCIPLES — v3.1에서 분할, v3.1은 링크로 남김).
2. SQLite 스키마 골격(§6 전체, 마이그레이션 도구 포함). Canonical·Metric·Evidence·Event는 테이블만.
3. 시간 유틸 + TIME-001~003, 4개 포맷 파서 + PARSE-001~005(합성·발췌 픽스처만), EVENT-001.
4. 읽기 전용 색인 CLI: `lecturehub index <학기 루트>`, `lecturehub search <질의>`.
   파일을 옮기거나 쓰지 않는다(_lecturehub\ 제외).
5. 한글 경로에서 테스트를 돌린다.

Phase R(녹음 PoC)은 별도 브랜치에서 v2 §28 절차로.
완료 선언 전에 관련 테스트를 실행하고 결과를 보고한다.
```
