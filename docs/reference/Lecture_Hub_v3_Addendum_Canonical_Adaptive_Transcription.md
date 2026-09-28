# Lecture Hub v3 --- 추가 요구사항 및 설계 변경안

## Canonical Transcript · 자동 전사 · 적응형 성능 통계 · Progressive Disclosure UX

> **문서 목적**
>
> 이 문서는 `Lecture_Hub_Plan_v3.md`를 대체하지 않는다. v3를 정본으로
> 유지하면서, 이후 대화에서 추가로 확정·검토된 요구사항을 Claude Code /
> Codex가 반영할 수 있도록 정리한 **delta specification(추가·변경
> 명세)** 이다.
>
> 구현 에이전트는 먼저 v3 전체를 읽고, 이 문서를 그 위에 적용해야 한다.
> 충돌이 있으면 이 문서에서 명시적으로 변경한 항목만 이 문서를 우선한다.
>
> 원칙: - 기존 v3의 Ingest-first, index-in-place, CLI-first,
> multi-engine transcription, 원본 불변 원칙을 유지한다. - 이 문서의
> 아이디어 때문에 M0/M1을 불필요하게 지연시키지 않는다. - 아래의
> 통계값은 현재 표본에 기반한 초기 관찰값이지 영구 상수가 아니다.

------------------------------------------------------------------------

# 1. 핵심 변경 요약

추가로 명확히 할 핵심은 다음과 같다.

1.  **Google/Gemini Transcribe는 버튼 한 번으로 자동 API 실행 가능해야
    한다.**
2.  MAI, Transcribe, Daglo, Clova 등 여러 Raw Transcript를 최종 산출물로
    직접 쓰지 않고, 이들을 강의자료와 함께 대조해 **Canonical
    Transcript(통합 전사본)** 를 생성한다.
3.  Study HTML은 가능하면 Canonical Transcript를 주요 전사 입력으로
    사용한다.
4.  엔진별 성능 수치는 고정값이 아니라 **Lecture Hub가 실제 사용
    데이터를 축적하면서 계속 갱신하는 통계**로 관리한다.
5.  통계는 ground-truth가 없는 경우 "오류율"이라고 단정하지 않는다.
    **상대 불일치 추정치 / 관찰된 QA 지표 / 실제 검증값**을 구분한다.
6.  UI는 복잡한 정보를 처음부터 모두 노출하지 않고 **Progressive
    Disclosure**를 핵심 원칙으로 사용한다.
7.  MAI는 v3의 반수동 구조를 유지하되, 앱에서 Claude agent에게 작업을
    넘기는 action을 제공할 수 있다.
8.  AI/브라우저 자동화가 실패해도 녹음·색인·검색·수동 MAI 작업 등 핵심
    기능은 계속 작동해야 한다.

------------------------------------------------------------------------

# 2. 전체 전사 파이프라인 재정의

기존 v3의 multi-engine 역할 분담을 유지하면서 최종 통합 단계를 명시한다.

``` text
                         MASTER AUDIO
                              │
              ┌───────────────┼────────────────┐
              │               │                │
              ▼               ▼                ▼
       Google/Gemini         MAI          Daglo / Clova
         Transcribe
         TIMELINE          CONTENT           REFERENCE
              │               │                │
              └───────────────┼────────────────┘
                              ▼
                       Transcript QA
                              │
                              ▼
                     Cross-engine Alignment
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
             Lecture Materials       Syllabus /
             PDF · PPTX · etc.        metadata
                    │                   │
                    └─────────┬─────────┘
                              ▼
                    CANONICAL TRANSCRIPT
                              │
                  ┌───────────┼────────────┐
                  ▼           ▼            ▼
                Search     Study HTML     AI Q&A
```

핵심 개념:

-   Raw Transcript는 증거다.
-   Canonical Transcript는 여러 증거를 결합한 **파생 산출물**이다.
-   Study HTML은 가능하면 Canonical Transcript를 사용한다.
-   Raw Transcript는 절대 Canonical Transcript로 덮어쓰지 않는다.

------------------------------------------------------------------------

# 3. Google/Gemini Transcribe --- One-click API Workflow

## 3.1 목표

사용자가 Lecture 화면에서 다음과 같은 action을 사용할 수 있어야 한다.

``` text
[ Google Transcribe 실행 ]
```

버튼을 누르면 앱이 자동으로:

``` text
Lecture / Master Audio
        ↓
provider preset 확인
        ↓
필요한 파생 오디오 생성
        ↓
Smart Split
        ↓
Quota 확인
        ↓
API 작업 큐
        ↓
chunk별 전사
        ↓
retry / QA
        ↓
병합
        ↓
Transcript 등록
```

까지 처리한다.

사용자는 API 호출이나 조각 파일을 직접 관리할 필요가 없어야 한다.

------------------------------------------------------------------------

## 3.2 작업 상태 UI

기본 상태:

``` text
Google Transcribe

준비됨

[ 전사 시작 ]
```

실행 중:

``` text
Google Transcribe

● 처리 중
3 / 4 조각 완료

예상 진행률 75%

[ 상세 ]
```

완료:

``` text
Google Transcribe

✓ 완료
Timeline transcript

QA: 통과

[ 보기 ]
[ 상세 ]
```

문제 발생:

``` text
Google Transcribe

⚠ 3번 조각 재검토 필요

Coverage / timestamp QA 실패

[ 해당 조각 다시 실행 ]
[ 상세 ]
```

------------------------------------------------------------------------

## 3.3 API 실패 처리

전체 강의를 처음부터 다시 돌리지 않는다.

작업 단위:

``` text
Transcript
└── TranscriptChunkRun
```

실패한 chunk만 재시도한다.

다음 상태를 구분한다.

``` text
queued
running
rate_limited
waiting_for_quota
retrying
done
qa_warning
failed
```

Provider quota가 끝나면 오류처럼 보이지 않게:

``` text
오늘 자동 전사 한도에 도달했습니다.

남은 조각: 2
다음 실행 가능 시점: <known/estimated if available>

[대기열 유지]
```

처럼 표시한다.

------------------------------------------------------------------------

# 4. Canonical Transcript

## 4.1 정의

Canonical Transcript는 단일 STT 엔진의 결과가 아니다.

다음 입력을 결합해 만드는 최종 학습용 전사본이다.

``` text
MAI                 → 내용
Google Transcribe   → 시간축
Daglo               → reference
Clova               → reference
Lecture materials   → 전문용어 / 숫자 / 문맥
Syllabus            → 주제 문맥
User corrections    → 최우선 확정 근거
```

목적:

-   타임스탬프 보강
-   누락 탐지
-   전문용어 교정
-   숫자 대조
-   엔진 간 불일치 표시
-   강의자료 근거 연결
-   HTML 생성에 안정적인 입력 제공

------------------------------------------------------------------------

## 4.2 원본 불변

다음은 절대 하지 않는다.

``` text
MAI raw transcript
        ↓ overwrite
corrected transcript
```

대신:

``` text
Raw Transcript A ─┐
Raw Transcript B ─┼→ Canonical Transcript
Raw Transcript C ─┘
```

Canonical Transcript는 언제든 재생성 가능한 파생본이어야 한다.

------------------------------------------------------------------------

## 4.3 CanonicalSegment 후보 모델

``` text
CanonicalTranscript
- id
- lecture_id
- version
- created_at
- created_by
- status
- parent_version?

CanonicalSegment
- canonical_transcript_id
- start_ms
- end_ms
- text
- confidence_class
- uncertainty_flags[]
- source_segments[]
- material_evidence[]
- corrections[]
```

예:

``` text
CanonicalSegment

00:37:21–00:37:28

text:
"레이놀즈 수가 증가하면..."

source evidence:
- MAI: "레이놀즈 수가 증가하면..."
- Transcribe: "레이놀스수가 증가하면..."
- Daglo: "레이놀즈수가 증가하면..."

material evidence:
- Week4.pdf p.17
- "Reynolds number"

confidence:
high

correction:
"레이놀스수" → "레이놀즈 수"

reason:
cross_engine_agreement + lecture_material
```

------------------------------------------------------------------------

# 5. Provenance 원칙

Canonical Transcript뿐 아니라 시스템 전반에서 자동 판단에는 가능하면
**근거(provenance)** 를 남긴다.

적용 대상:

-   Ingest 과목/날짜 추정
-   Transcript role 선택
-   Canonical Transcript 교정
-   MaterialMatch
-   AlignmentAnchor
-   엔진 추천
-   AI 생성 결과

예:

``` text
suggested_course: 수리학
confidence: high

evidence:
- timetable_overlap
- filename_keyword
- transcript_keyword

confirmed_by:
user
```

목표는 앱이 단순히 "이게 맞다"고 말하는 것이 아니라 필요할 때:

> 왜 이렇게 판단했는가?

를 추적할 수 있게 하는 것이다.

------------------------------------------------------------------------

# 6. 전사 엔진 성능 데이터 --- 고정값 금지

## 6.1 현재 수치의 성격

현재 v3에는 예를 들어 다음과 같은 초기 관찰값이 있다.

``` text
MAI          5.8%
Daglo       10.4%
Transcribe  11.7%
```

이 값은 **ground-truth WER/CER가 아니다.**

여러 엔진의 쌍별 불일치로부터 추정한 상대적 값이므로 UI와 코드에서
단순히:

``` text
오류율 5.8%
```

이라고 표시하지 않는다.

대신:

``` text
상대 불일치 추정치
Cross-engine relative error estimate
```

등 정확한 명칭을 사용한다.

------------------------------------------------------------------------

## 6.2 동적 통계

현재 수치를 코드 상수로 박아두지 않는다.

Lecture Hub를 실제로 사용하면서 데이터가 추가될 때마다 통계를 갱신할 수
있어야 한다.

예:

``` text
현재 학기
최근 30개 강의
최근 90일
기기별
과목별
강의 유형별
전체 누적
```

------------------------------------------------------------------------

## 6.3 Metric 데이터 모델 후보

``` text
EngineMetricObservation
- id
- engine
- engine_version?
- lecture_id
- media_id
- device_type
- course_id?
- lecture_type?
- metric_name
- metric_value
- sample_size?
- method
- created_at

EngineMetricAggregate
- engine
- metric_name
- scope
- scope_value
- value
- n
- calculated_at
```

가능한 metric:

``` text
relative_disagreement_estimate
coverage_ratio
timestamp_monotonic_failure_rate
empty_chunk_rate
early_stop_rate
retry_rate
processing_seconds_per_audio_minute
manual_intervention_rate
provider_rejection_rate
cost_per_audio_hour (if known)
```

ground-truth가 있는 benchmark에서는 별도로:

``` text
CER
WER
numeric_accuracy
proper_noun_accuracy
```

등을 저장할 수 있다.

**추정 metric과 ground-truth metric을 같은 필드 의미로 섞지 않는다.**

------------------------------------------------------------------------

# 7. 통계가 쌓일수록 추천도 갱신

초기에는:

``` text
MAI
내용 강점

Transcribe
시간축 강점
```

정도로 표시한다.

향후 충분한 데이터가 쌓이면 조건별로 비교할 수 있다.

예:

``` text
현장강의 / 노트북 마이크 / 최근 20개

MAI
상대 불일치 추정: 6.1%
Coverage warning: 3.2%
평균 처리: 0.8 min / audio hour
자동화: 반수동

Transcribe
상대 불일치 추정: 10.2%
Coverage warning: 1.1%
평균 처리: 4.3 min / audio hour
자동화: 자동
```

단, 표본이 적으면 반드시 표시한다.

``` text
표본 n=3
⚠ 데이터가 적어 비교 신뢰도가 낮음
```

------------------------------------------------------------------------

# 8. 추천 시스템의 원칙

앱이 특정 엔진이나 workflow를 추천할 수는 있지만, 추천 근거를 숨기지
않는다.

사용자가 목적을 선택할 수 있다.

``` text
전사 목적

● 최종 내용 정확성 우선
○ 시간축 정확성 우선
○ 완전 자동화 우선
○ 처리속도 우선
○ 비용 우선
○ 오프라인 우선
```

그에 따라:

``` text
추천 workflow

Google Transcribe → Timeline
MAI → Content
Cross Alignment
Canonical Transcript

추천 이유:
- Timeline QA가 현재 Google 쪽에서 안정적
- Content 상대 불일치 추정치는 MAI가 현재 가장 낮음
- 표본 n=...
```

처럼 보여준다.

추천은 **결정 대신 근거 제공** 역할을 한다.

------------------------------------------------------------------------

# 9. Progressive Disclosure UX

Lecture Hub는 내부적으로 복잡해질 가능성이 매우 높다.

따라서 UX의 정식 원칙으로:

> **기본 화면은 단순하게, 근거와 전문 정보는 사용자가 원할 때 단계적으로
> 공개한다.**

를 채택한다.

------------------------------------------------------------------------

## 9.1 Level 1 --- 기본 화면

``` text
수리학 · 9/22

녹음        ✓
전사        ✓
자료        ✓
통합 전사   ✓
노트        ✓

[ 학습하기 ]
```

------------------------------------------------------------------------

## 9.2 Level 2 --- Hover / Tooltip

전사 항목에 마우스를 올리면:

``` text
전사 ✓

Google Transcribe
MAI
Daglo

3개 엔진
QA 통과
```

MAI에 hover:

``` text
MAI

역할: Content
장점: 현재 데이터에서 내용 정확성에 강점
단점: 반수동 처리, 실행별 변동 관찰

상대 불일치 추정치: 5.8%
표본: n=6

[상세]
```

수치는 실제 DB 최신값으로 대체한다.

------------------------------------------------------------------------

## 9.3 Level 3 --- 상세 패널

``` text
전사 상세

MAI
Content
✓ QA

Google Transcribe
Timeline
✓ QA

Daglo
Reference
✓

[엔진 비교]
[차이 보기]
[Canonical Transcript]
```

------------------------------------------------------------------------

## 9.4 Level 4 --- Expert View

필요한 사용자에게만:

``` text
Chunk plan
Coverage
Timestamp monotonicity
Density
Retry history
Raw outputs
Provider preset
Processing log
Relative disagreement
Metric sample size
Metric calculation method
```

를 노출한다.

------------------------------------------------------------------------

# 10. Engine Comparison UI

전사 엔진 비교 화면 후보:

  항목               MAI           Google Transcribe   Daglo
  ------------------ ------------- ------------------- ---------------
  현재 역할          Content       Timeline            Reference
  자동화             반수동        자동 API            Import
  상대 불일치 추정   동적          동적                동적
  Coverage QA        동적          동적                동적
  Timestamp          관찰 데이터   관찰 데이터         관찰 데이터
  처리속도           동적          동적                가능하면 동적
  Provider limit     preset        preset              import
  표본 수            n             n                   n
  마지막 갱신        date          date                date

이 표는 메인 화면에 항상 보이지 않는다.

`[전사 엔진 비교]`를 눌렀을 때 표시한다.

------------------------------------------------------------------------

# 11. MAI + Claude Agent Workflow

v3의 결정 유지:

> Lecture Hub 자체에 취약한 브라우저 자동화를 강결합하지 않는다.

그러나 사용자 편의를 위해 다음 action을 제공하는 것을 검토한다.

``` text
[ Claude로 MAI 전사 시작 ]
```

구조:

``` text
Lecture Hub
     ↓
MAI provider preset
     ↓
Smart Split
     ↓
MAI Job 생성
     ↓
Claude CLI / Agent Adapter
     ↓
Claude-side browser automation
     ↓
MAI Playground
     ↓
결과 다운로드 / clipboard
     ↓
Lecture Hub watcher/import
     ↓
Offset correction
     ↓
Transcript QA
```

중요:

-   Claude가 없어도 수동 MAI workflow는 가능해야 한다.
-   Claude quota가 끝나도 Lecture Hub가 멈추면 안 된다.
-   browser automation 실패가 core application failure가 되어서는 안
    된다.
-   자동화는 외부 agent adapter로 취급한다.

------------------------------------------------------------------------

# 12. MAI 작업 UI

기본:

``` text
9/22 수리학 — MAI

3개 조각 준비됨

[ Claude로 시작 ]
[ 수동으로 진행 ]
```

진행 중:

``` text
MAI

✓ #1 00:00–29:48
● #2 29:48–59:31
○ #3 59:31–68:12

Claude Agent: 연결됨

[상세]
```

QA 문제:

``` text
⚠ #2 Coverage warning

결과: 26:10
원본 조각: 29:43

[다시 실행]
[결과 확인]
```

------------------------------------------------------------------------

# 13. Canonical Transcript 생성 UX

전사들이 준비되면:

``` text
통합 전사본

사용 가능:
✓ Google Timeline
✓ MAI Content
✓ Daglo Reference
✓ Lecture PDF

[ 통합 전사본 생성 ]
```

생성 후:

``` text
Canonical Transcript v1

✓ 생성 완료

불확실 구간: 7
자료 근거 연결: 42
엔진 불일치: 13

[ 전사본 보기 ]
[ 불확실 구간 검토 ]
[ 상세 ]
```

사용자가 직접 교정한 부분은 가장 높은 provenance를 갖는다.

Canonical Transcript 재생성 시 사용자 확정 수정은 가능한 한 보존해야
한다.

------------------------------------------------------------------------

# 14. Canonical Transcript → Study HTML

기존:

``` text
Transcribe / MAI
       ↓
Study HTML
```

보다 다음을 목표로 한다.

``` text
Raw Transcripts
       +
Lecture Materials
       ↓
Canonical Transcript
       ↓
Study HTML
```

Study HTML generator에는 가능하면:

-   Canonical Transcript
-   source timestamps
-   matched material pages
-   uncertainty flags
-   transcript disagreements
-   existing note/version

을 제공한다.

AI가 불확실한 내용을 임의로 확정하지 않도록 `uncertainty_flags`를 Note
Job에도 전달한다.

------------------------------------------------------------------------

# 15. 데이터가 충분하지 않을 때의 UI 원칙

통계를 보여주는 것 자체가 과도한 확신을 만들 수 있다.

따라서 모든 metric에는 가능한 경우 다음을 함께 저장/표시한다.

``` text
value
n
time_window
scope
method
last_updated
```

예:

``` text
상대 불일치 추정
5.8%

표본: 6개 비교 세트
범위: 2026-09
방법: pairwise disagreement least-squares estimate

⚠ Ground-truth WER이 아닙니다.
```

데이터가 매우 적으면 숫자보다 먼저:

``` text
데이터 부족
```

을 표시할 수 있다.

------------------------------------------------------------------------

# 16. 장기적으로 기대하는 적응형 시스템

Lecture Hub를 오래 사용할수록 앱은 사용자의 실제 환경 데이터를 갖게
된다.

예:

``` text
노트북 마이크
휴대폰 녹음
대화 많은 실습
교수 단독 강의
과목별 전문용어
엔진별 결과
provider version
```

이를 이용해:

-   어떤 녹음 방식이 전사에 유리했는지
-   어떤 엔진이 어떤 강의 유형에서 강했는지
-   어느 bitrate 아래에서 품질이 떨어졌는지
-   어느 provider에서 early-stop이 잦았는지
-   어떤 preprocessing이 도움이 됐는지

를 실측 기반으로 업데이트한다.

중요:

> 앱은 처음부터 "정답인 전사 엔진"을 알고 있다고 가정하지 않는다.

데이터가 쌓이면 recommendation이 바뀔 수 있어야 한다.

------------------------------------------------------------------------

# 17. 기존 v3 Domain Model에 추가 검토할 객체

추가 후보:

``` text
CanonicalTranscript
CanonicalSegment

EngineMetricObservation
EngineMetricAggregate

AgentJob
AgentJobRun

ProvenanceEvidence
```

기존 객체와 중복이 있다면 새 테이블을 무조건 만들지 말고 기존 구조
확장을 우선 검토한다.

특히:

``` text
ProcessingJob
TranscriptChunkRun
TranscriptQA
```

는 이미 많은 요구를 수용할 수 있으므로 중복 모델을 만들지 않는다.

------------------------------------------------------------------------

# 18. Event Log 검토

복잡한 pipeline의 디버깅을 위해 append-only event log를 검토한다.

예:

``` text
20:31:02 INGEST_DETECTED
20:31:03 COURSE_SUGGESTED confidence=.91
20:31:09 USER_CONFIRMED
20:31:10 MEDIA_REGISTERED
20:31:11 CHUNK_PLAN_CREATED provider=mai
20:31:15 TRANSCRIPTION_QUEUED provider=google
20:35:22 TRANSCRIPTION_CHUNK_DONE chunk=1
20:39:10 TRANSCRIPT_QA_WARNING kind=coverage
```

목적:

-   "왜 이 상태가 되었는가?" 추적
-   에이전트 디버깅
-   작업 복구
-   통계 생성

M0/M1을 지연시키지 않는 선에서 구조만 열어 둔다.

------------------------------------------------------------------------

# 19. UI의 목표

Lecture Hub UI는 다음 두 요구를 동시에 만족해야 한다.

### 처음 사용하는 순간

간단해야 한다.

``` text
수리학 9/22

녹음 ✓
전사 ✓
자료 ✓
노트 ✓

[학습하기]
```

### 알고 싶은 사용자가 클릭했을 때

매우 깊은 정보를 제공할 수 있어야 한다.

``` text
Provider
Engine version
Preset
Chunks
Retries
Coverage
Timestamp QA
Cross-engine disagreement
Processing time
Sample count
Metric method
Raw transcript
Provenance
```

즉:

> **Simple by default, deep on demand.**

------------------------------------------------------------------------

# 20. 구현 우선순위에 미치는 영향

이 문서의 기능을 모두 지금 구현하지 않는다.

## 지금 구조에 반영해야 함

-   Canonical Transcript를 막지 않는 데이터 모델
-   metric이 고정 상수가 아니라 DB 기반이라는 원칙
-   Google Transcribe one-click API workflow
-   provider job 상태 모델
-   Progressive Disclosure UI 원칙
-   provenance 확장 가능성

## M0/M1에서 필요한 것

-   기존 v3 계획 그대로 우선
-   parser
-   time utilities
-   read-only index
-   search
-   기본 Lecture 구조
-   metric 저장을 막지 않는 schema

## M2에서 중요

-   Google Transcribe 자동 API workflow
-   provider preset
-   quota
-   chunk retry
-   Transcript QA
-   metric observation 축적
-   MAI assist

## M3 GUI에서 중요

-   Progressive Disclosure
-   provider 상태
-   tooltip/detail panel
-   engine comparison 기본 UI

## 이후

-   Canonical Transcript 생성
-   material-assisted correction
-   동적 recommendation
-   Claude MAI agent automation
-   advanced metric dashboard

------------------------------------------------------------------------

# 21. Claude / Codex에게 요구하는 검토 방식

이 문서를 읽은 에이전트는 바로 전체 코드를 재설계하지 않는다.

먼저 다음 네 범주로 답한다.

``` text
A. v3에 이미 충족된 요구
B. 기존 v3를 수정해야 하는 요구
C. 새로 추가해야 하는 요구
D. 지금 구현하지 않고 이후 milestone으로 미룰 요구
```

그 다음:

1.  Domain model diff
2.  Architecture diff
3.  Roadmap diff
4.  Test-spec diff
5.  UI/UX principles diff

를 제안한다.

사용자 승인 또는 명시적 작업 지시 없이 `[미정]` 항목을 조용히 확정하지
않는다.

------------------------------------------------------------------------

# 22. 추가 테스트 후보

``` text
AUTO-STT-001
Google Transcribe 버튼 → provider preset → chunk → API → merge까지 사용자 파일 조작 없이 완료

AUTO-STT-002
한 chunk API 실패 → 해당 chunk만 retry

AUTO-STT-003
quota 초과 → 작업 손실 없이 waiting_for_quota

METRIC-001
새 비교 데이터 추가 → aggregate n 증가 및 값 재계산

METRIC-002
표본 부족 → UI가 확정적 우열 표현을 하지 않음

METRIC-003
ground-truth metric과 relative estimate를 구분

CANON-001
Canonical 생성 후 Raw Transcript 파일/DB 내용 불변

CANON-002
timeline source의 timestamp + content source의 text 결합

CANON-003
강의자료로 교정한 전문용어에 material provenance 저장

CANON-004
엔진 간 강한 disagreement → 임의 확정 대신 uncertainty flag

CANON-005
사용자 확정 correction → 재생성 후 보존

AGENT-001
Claude quota/CLI unavailable → MAI manual workflow 사용 가능

AGENT-002
browser automation 실패 → Lecture Hub core process 영향 없음

UX-001
기본 Lecture 화면에는 전문 metric을 과다 노출하지 않음

UX-002
상세 action을 통해 raw metric/method/n/updated_at 접근 가능
```

------------------------------------------------------------------------

# 23. 현재 설계의 최종 핵심 문장

Lecture Hub는 단순한 녹음기나 단일 STT 프런트엔드가 아니다.

``` text
Capture / Ingest
      ↓
Multiple independent transcripts
      ↓
QA + comparison
      ↓
Lecture-material grounding
      ↓
Canonical Transcript
      ↓
Study HTML / Search / AI
```

를 관리하는 **강의 처리 허브**다.

그리고 이 시스템은 사용하면서 점점 더 많은 실측 데이터를 축적해:

> 어떤 녹음 방식, 전사 엔진, preprocessing, provider 설정이 실제
> 사용자의 대학 강의 환경에서 잘 작동하는가

를 계속 갱신한다.

초기 수치는 출발점일 뿐이며, 제품은 **고정된 가정이 아니라 누적된 실제
데이터에 의해 개선되는 구조**를 지향한다.
