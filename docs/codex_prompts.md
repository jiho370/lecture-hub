# Codex 프롬프트 모음 — Lecture Hub 이번 주 제작

> 정본: `Lecture_Hub_Plan.md` · 새 저장소 뼈대: `starter/`
> 초반(D1~D2)은 **지금 쓸 수 있는 도구가 Codex라서** Codex 중심으로 한다. D3 오전에 Claude가 전부 재검토한다(§6 프롬프트).

---

## 0. 시작 전 준비 (사용자, 약 15분)

PowerShell에서 실행한다. 저장소는 **ASCII 경로**(`C:\dev\...`)에 둔다. 데이터 폴더(`...\대학\26-2`)는 그대로 둔다.

```powershell
# 1) 계획 문서 받기
git clone -b claude/lecture-material-app-plan-w1n5wg https://github.com/jiho370/youtube-subscription-digest C:\dev\_plan

# 2) 새 저장소 = 스타터 키트 + 계획 문서
robocopy C:\dev\_plan\docs\lecture-hub\starter C:\dev\lecture-hub /E
robocopy C:\dev\_plan\docs\lecture-hub C:\dev\lecture-hub\docs /E /XD starter
cd C:\dev\lecture-hub
git init -b main
git add -A
git commit -m "chore: starter kit + plan docs"

# 3) 동작 확인 (Python 3.12)
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[dev]"
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m lecturehub version

# 4) 트랙별 작업 폴더(worktree). main은 병합 전용으로 비워 둔다
git worktree add ..\lh-b -b track-b
git worktree add ..\lh-a -b track-a
git worktree add ..\lh-c -b track-c

# 5) (클라우드 작업용) GitHub에 비공개 저장소 lecture-hub를 만든 뒤
git remote add origin https://github.com/<계정>/lecture-hub.git
git push -u origin main
```

- robocopy는 성공해도 종료 코드 1을 낸다. 정상이다.
- Codex 클라우드 작업(§3)을 쓰려면 5)의 GitHub 저장소를 Codex에 연결해야 한다.

## 1. 세션 운영 순서 (오늘 밤)

동시에 감독할 세션은 **2~3개까지만** 연다(병목 ⑪).

| 순서 | 어디서 | 세션 | 이유 |
|---|---|---|---|
| 1 | 노트북 로컬 `C:\dev\lh-b` | **B-1 코어** | 모든 트랙이 기대는 스키마·파서. 오늘 밤 main에 올려야 한다 |
| 1 | 노트북 로컬 `C:\dev\lh-a` | **A-1 녹음기** | 내일 10:05 수업에서 윈도우 녹음기와 동시 녹음(A/B) |
| 2 | 노트북 로컬 `C:\dev\lh-c` | **C-1 Google 전사 이식** | 내일 수업 녹음을 바로 돌리기 위해. B나 A 중 하나가 끝나면 시작 |
| 아무 때 | Codex 클라우드 | **D-1a 시험 언급·출제 가능성**, **D-1b 퀴즈 검증기** | 순수 로직이라 노트북이 필요 없다. 던져 두고 내일 결과(PR)만 본다. 두 작업은 서로 다른 파일만 만든다(`study/cues·emphasis·likelihood` vs `study/quiz/`), `study/cli.py`는 D-1a만 만든다 |

잠들기 전에 §5의 병합 프롬프트로 main을 합친다.

---

## 2. 공통 머리말 (모든 Codex 세션 첫머리에 붙인다)

```text
이 저장소는 Lecture Hub다. 시작 전에 AGENTS.md와 docs/Lecture_Hub_Plan.md(정본)를 읽어라.
- AGENTS.md의 모듈 소유권을 지켜라. 네 트랙 모듈만 수정한다.
- 명세의 [미정] 항목은 확정하지 말고 docs/DECISIONS.md에 "제안"으로 남겨라.
- 실제 데이터 폴더 C:\Users\JH\Documents\대학\26-2\ 는 읽기 전용이다. 쓰기는 그 안의 _lecturehub\ 에만.
- 실제 녹음·전사 전문·강의자료를 커밋하지 마라. 테스트는 합성 픽스처만.
- 실행은 .venv\Scripts\python.exe 로 직접 한다(uv run 금지).
- 명세의 테스트 ID를 테스트에 표시하고, 끝나기 전에 pytest 전체를 돌려 결과를 붙여라. 실패가 있으면 완료가 아니다.
- 끝나면 AGENTS.md §5 형식으로 보고하라.
```

---

## 3. D1 (월 밤) 프롬프트

### B-1 코어 기반 — 로컬 `C:\dev\lh-b` (브랜치 track-b)

```text
[공통 머리말]

너는 트랙 B(코어)다. 오늘 밤 목표는 다른 트랙이 쓸 기반을 만드는 것이다. 최우선은 스키마 v0다.
관련 명세: §6(도메인 모델 전체), §6.1 불변식, §6.5 이벤트, §11(엔진 판별 규칙), §13.
형식 근거: docs/reference/pipeline_lessons_2026-2.md §2, §3-4.

0) py -3.12 -m venv .venv ; .venv\Scripts\python.exe -m pip install -e ".[dev]"

1) src/lecturehub/core/db.py
   - SQLite 연결(WAL, foreign_keys=ON)
   - 마이그레이션 러너: src/lecturehub/core/migrations/NNNN_*.sql(패키지 안, 배포 시 포함)을 순서대로 적용하고 schema_version 테이블에 기록한다. 재실행해도 멱등이어야 한다.

2) src/lecturehub/core/migrations/0001_init.sql — 명세 §6의 엔티티를 전부 테이블로 만든다.
   - 학기·일정, 음원·수집, RecordingSession/StopReport/RecordingAnomaly
   - 전사, Canonical, Correction, 자료, 산출물·작업
   - Evidence, EngineMetricObservation, Event
   - 학습(ExamCue, EmphasisItem, TopicExamLikelihood, ExamOutcome, Quiz*, PastExam*, TopicLink, SlideViewEvent)
   규칙:
   - id는 TEXT(ULID), 시각은 INTEGER ms, 목록·객체 필드는 TEXT(JSON)
   - Event는 UPDATE/DELETE를 막는 트리거를 둔다
   - 외래키와 시각 컬럼에 인덱스를 둔다
   - 명세에 없는 컬럼은 만들지 말고, 필요하면 보고서에 적는다

3) src/lecturehub/core/
   - ids.py: ULID 생성
   - events.py: append(type, subject_type, subject_id, payload)
   - timeutil.py: "MM:SS" / "H:MM:SS" / "[MM:SS]" 파싱 → ms, ms → 표시 문자열(floor), 조각 오프셋 더하기
   - paths.py: 학기 루트 → _lecturehub 경로. 한글·공백·괄호 경로를 안전하게 처리
   - textio.py: read_text_any() — BOM 감지, CRLF/LF 허용, UTF-8 우선. cp949로 보이면 EncodingSuspectError(조용히 깨진 글자로 읽지 않는다)

4) src/lecturehub/parsers/
   - daglo.py, clova.py, gemini_transcribe.py, mai.py, detect.py(엔진 판별), dedupe.py(sha256)
   - 공통 출력: TranscriptSegment(start_ms, end_ms|None, speaker|None, text)
   - MAI는 "Speaker N" 라벨을 먼저 지운 뒤 시각을 파싱한다(TIME-003).
   - 실제 형식은 C:\Users\JH\Documents\대학\26-2\전사본\ 의 파일 몇 개를 **읽기만** 해서 확인한다.
   - 픽스처(tests/fixtures/transcripts/)는 그 형식만 흉내 낸 **합성 텍스트**로 만든다. 실제 문장은 복사하지 않는다.

5) CLI(각 패키지의 cli.py에 register(app))
   - lecturehub db init --root <학기 루트>  → <루트>\_lecturehub\lecturehub.sqlite
   - lecturehub parse <파일>  → 판별 엔진, 세그먼트 수, 첫·마지막 시각

6) docs/DECISIONS.md: 명세 §14 표를 옮겨 시드한다.

테스트
- TIME-001~003, PARSE-001~005, DEDUP-001, EVENT-001
- 마이그레이션 재실행 멱등성
- 한글·공백·괄호가 든 임시 폴더에서 db init
- 실제 파일 몇 개로 `lecturehub parse`를 돌려 판별 결과를 보고서에 적는다(내용 인용 금지, 파일명·엔진·세그먼트 수만)

하지 말 것: 26-2 폴더 전체 색인(D2), UI, 다른 트랙 폴더 수정.
끝나면 track-b에 커밋하고 보고한다.
```

### A-1 녹음기 시험판 — 로컬 `C:\dev\lh-a` (브랜치 track-a)

```text
[공통 머리말]

너는 트랙 A(녹음기)다. 관련 명세: §8.2, §8.2a, §8.2b.
목표: 내일(화) 10:05 수리학 수업에서 **윈도우 녹음기와 동시에 켜서** 쓸 녹음 CLI를 오늘 밤 안에 만든다. 최소 기능이 우선이다.
DB는 아직 쓰지 않는다. 세션 폴더의 JSON 파일로만 기록한다(D2에 B 스키마와 연결).

0) py -3.12 -m venv .venv ; .venv\Scripts\python.exe -m pip install -e ".[dev,recorder]"

1) recorder/devices.py: PyAudioWPatch로 WASAPI 입력 장치와 기본 출력의 loopback 장치를 열거한다.
   명령: lecturehub recorder devices

2) recorder/capture.py
   - 캡처 백엔드 인터페이스 AudioSource
   - WasapiSource: **공유 모드**. 장치 네이티브 샘플레이트 사용. 배타 모드 금지 — 윈도우 녹음기와 동시에 써야 한다
   - FakeSource: 테스트용. 사인파·무음·지정 dB·중간 끊김을 만든다
   - 콜백에서는 제한 크기 큐에 넣기만 한다. 파일 쓰기는 별도 스레드

3) recorder/segments.py
   - 1분 단위 WAV 세그먼트(모노 16-bit, 네이티브 레이트)로 돌려 쓴다
   - 세션 폴더: <out>\YYYYMMDD_HHMMSS_<mic|loopback>\

4) recorder/heartbeat.py
   - 5초마다 heartbeat.json: 마지막 생존 시각, 세그먼트 번호, 누적 샘플
   - 정상 종료 시 stop.json: {cause, at, total_ms}. Ctrl+C면 cause=user_stop
   - 시작 시 session.json: 시작 시각(로컬+UTC), 장치명, 모드, 샘플레이트, --course

5) 콘솔 레벨 미터
   - 0.5초마다 peak/RMS dBFS를 한 줄로 갱신한다
   - "소리 매우 작음" 경고: RMS가 기준 아래로 30초 이상 이어질 때. 기준값은 [미정](D-009)이므로 설정값으로 빼고 임시로 -50 dBFS를 쓴다

6) 명령: lecturehub recorder record --mode mic|loopback [--device ID] [--out 폴더] [--course 과목]

7) 명령: lecturehub recorder recover <세션폴더>
   - stop.json이 없는 세션을 찾는다
   - 마지막 WAV 헤더를 실제 데이터 길이로 고친다(STOP-006)
   - 세그먼트 목록과 추정 원인(process_killed/unknown — 확정으로 표시하지 않음)을 보고한다

8) 명령: lecturehub recorder finalize <세션폴더>
   - 세그먼트를 이어 붙인다
   - ffmpeg가 있으면 m4a(AAC)로, 없으면 WAV로 둔다
   - 길이를 검증한다(세그먼트 합과 ±100 ms)
   - 이번 주는 세그먼트를 지우지 않는다

9) docs/runbooks/recorder_quickstart.md: 내일 아침 사용법. 윈도우 녹음기를 먼저 켜고 앱을 켜는 순서, 끝낼 때 순서, 문제가 생겼을 때 대처를 적는다.

테스트(FakeSource)
- STOP-001, STOP-002(서브프로세스 강제 종료 → recover), STOP-006
- 세그먼트 회전과 길이 합
- -47 dB 사인파 레벨이 ±0.5 dB 안에 나오는지
- 큐가 무한히 커지지 않는지

노트북에서 직접 실행하고 결과를 보고서에 적는다
- devices 출력
- 마이크 30초 녹음 → 재생 가능 여부
- **윈도우 녹음기를 켠 상태에서 동시에 녹음되는지**(REC-AB-001 사전 확인)
- 이어폰을 꽂고 loopback 30초(유튜브 등 재생)
- 10분 녹음 중 CPU·메모리 대략값

하지 말 것: OS 전원·장치 알림(D2~D3), GUI, DB 연동.
```

### C-1 Google 전사 이식 — 로컬 `C:\dev\lh-c` (브랜치 track-c)

```text
[공통 머리말]

너는 트랙 C(전사)다. D1~D2는 Codex가 만들고, D3 재검토 후 Claude가 넘겨받는다. 인수인계 문서를 꼼꼼히 남겨라.
관련 명세: §8.3, §8.4, §8.4a, §6.3(상태 모델). 근거: docs/reference/pipeline_lessons_2026-2.md §3-1, §3-2.
DB는 아직 쓰지 않는다. 작업 폴더의 JSON으로 상태를 기록한다(D2에 연결).

0) py -3.12 -m venv .venv ; .venv\Scripts\python.exe -m pip install -e ".[dev,transcribe]"
   ffmpeg가 PATH에 있는지 확인하고, 없으면 보고한다.

1) C:\Users\JH\Documents\대학\26-2\transcribe.ps1 을 **읽기만** 하고 docs/runbooks/transcribe_ps1_port_notes.md에 정리한다.
   정리할 것: API 엔드포인트, 모델명, 프롬프트, 조각 방식, 재시도, 검사 로직, 출력 형식.
   **API 키 값은 절대 기록하지 않는다.**

2) transcription/chunking.py
   - 프리셋(presets/*.yaml)으로 ChunkPlan을 만든다
   - 무음 경계: 명목 경계 ±30초 안(ffmpeg silencedetect). 실제 경계를 ms로 기록한다
   - 제공자용 파생 오디오 생성(Google: dynaudnorm, MAI: 40k/16k/모노 mp3)
   - 크기를 검증하고, 넘으면 다시 자른다
   - SPLIT-001, TIME-002

3) transcription/gemini.py
   - ps1과 같은 API 호출을 httpx로 구현한다
   - 키: keyring(서비스 "lecturehub", 이름 "gemini"), 없으면 환경변수 GEMINI_API_KEY
   - 429: 응답의 재시도 대기 시간을 따르고, 없으면 지수 백오프
   - 일시 오류: 2회까지 재시도

4) transcription/quota.py
   - 하루 요청 원장(_lecturehub\quota.json)
   - 25회를 넘으면 waiting_for_quota(QUOTA-001)

5) transcription/qa.py
   - monotonic, coverage(마지막 시각 vs 조각 길이), tail_repetition(마지막 40줄), empty_chunk
   - 단조성 실패 시 자동 1회 재실행
   - TQA-001~003, AUTO-STT-004

6) 병합
   - 조각 오프셋을 적용해 세그먼트를 합친다
   - 기존 Transcribe 형식(UTF-8 BOM + CRLF) txt를 **<학기 루트>\_lecturehub\out\ 에만** 쓴다. 기존 전사본 폴더에는 쓰지 않는다
   - 조각별 원시 출력을 보존한다

7) 조각 상태(queued/running/rate_limited/retrying/done/qa_warning/failed)를 _lecturehub\jobs\<id>\state.json 에 기록한다.

8) CLI
   - lecturehub transcribe run <오디오> --provider gemini [--dry-run-1min]
   - lecturehub transcribe status <job>
   - lecturehub transcribe plan <오디오> --provider mai   (조각만 만든다. D2~D3 MAI용)

9) 외부 전송 동의: 첫 실행 때 "Google(무료 티어)로 오디오를 보냅니다" 고지 + y/N 확인. _lecturehub\consent.json에 기록한다(CONSENT-001).

10) docs/runbooks/transcription_lessons.md 생성
   - 형식: 증상 / 원인 / 해결 / 전후 수치
   - 회귀 표본 선정 기준을 적는다(교수 단독 20분, 대화 많은 실습 20분, 작은 소리 20분, 1분 드라이런)

테스트(API는 모의 클라이언트): AUTO-STT-001~004, QUOTA-001, SPLIT-001, TIME-002, TQA-001~003, CONSENT-001.
실제 API 호출은 **1분 드라이런 1회만**(한도 보호). 결과를 보고서에 적는다.
하지 말 것: MAI 브라우저 자동화(Claude 몫), Whisper(D2), DB 연동(D2), 기존 전사본 덮어쓰기.
```

### D-1a 시험 언급 · 강조 · 출제 가능성 — **Codex 클라우드**(main 기반)

```text
[공통 머리말]

너는 트랙 D(학습)다. 이번 작업은 순수 로직이다. 실제 데이터에 접근하지 않고 합성 데이터로만 만든다.
관련 명세: §8.14 A·B·C, §6(ExamCue, EmphasisItem, TopicExamLikelihood, ExamOutcome), §13(CUE-001~003, PROB-001~004).
결과는 dataclass로 반환한다. DB 저장은 D2에 B 스키마와 연결한다.

1) study/cue_patterns.yaml + study/cues.py
   - 명세 §8.14 표의 패턴(exam_mention / exam_exclusion / emphasis / assignment)
   - **부정 표현을 먼저 판정**한다. 예: "시험에 안 나와요", "범위 아니에요", "중요하진 않은데"
   - 입력: 엔진별 세그먼트 목록(start_ms, text)
   - 출력: 후보(kind, quote = 원문 부분 문자열 그대로, 앞뒤 2문장, at_ms, engines_agree, confidence_class)
   - engines_agree: 같은 ±30초 창에서 같은 kind 후보를 낸 엔진 수. 한 엔진에만 있으면 확신도 low("실험" 오인식 대비)

2) study/emphasis.py
   - 과목 대비 강의별 용어 TF-IDF, 반복 등장 강의 수, 예제 표현("예제", "풀어보면") 탐지
   - score_components로 반환한다
   - 한국어 토큰은 단순 규칙(2~6자 한글 명사 후보 + 영문 단어)으로 시작하고, 불용어 파일을 둔다

3) study/likelihood.py + study/likelihood_v1.yaml(가중치)
   - 명세 §8.14C 방법 v1
     - 기저율 (k+1)/(n+2)
     - 로그오즈 가산(시험 언급, 강조, 예제, 범위 안/밖, 제외 발언)
     - 구간 폭은 기출 n과 신호 수가 적을수록 넓게
     - 범위 밖 공지는 상한으로 누른다
   - Brier 점수와 구간 적중률 계산(PROB-004)
   - format_likelihood(): "약 70–85% (높음) · 확신도 중간" + 근거 줄 + "방법 v1(규칙 기반 추정, 보정 전) · 기출 n=4"
     **확률 숫자만 따로 내놓는 공개 API는 만들지 않는다**(PROB-001)

4) study/cli.py: lecturehub study cues <txt...>  (lecturehub.parsers가 있으면 쓰고, 없으면 "MM:SS 텍스트" 줄 형식을 읽는다)

테스트: CUE-001~003, PROB-001~004, 경계 사례("시험 범위 아니에요", "중요하진 않은데", "실험 시간에", "기말에 나올 수도").
```

### D-1b 퀴즈 스키마 · 검증기 · 선택기 — **Codex 클라우드**(main 기반)

```text
[공통 머리말]

너는 트랙 D(학습)다. 이번 작업은 순수 로직이다(실제 AI 호출·실데이터 없음).
관련 명세: §8.15, §8.18(외부 지식 표시), §8.19 ROI 표 ④⑤, §13(QUIZ-001, 002, 004, AI-005, SRC-001).

1) study/quiz/schema.py
   - QuizItem(type, question, choices?, answer, explanation, sources[], quoted_evidence, difficulty, flags[], external_blocks[])
   - 출처 형식: {lecture_id, at_ms} 또는 {material_id, page}
   - external_blocks: [{text, confidence: high|mid|low, source_kind: general|textbook|web, source_ref?}]
   - JSON 입출력과 스키마 검증 함수

2) study/quiz/validate.py
   - SourceStore 인터페이스(출처 → 원문 텍스트)
   - 폐기 규칙
     - 출처가 없다
     - quoted_evidence가 원문의 부분 문자열이 아니다(공백 정규화 후 비교)
     - Canonical 불확실 구간을 근거로 한다
     - 외부 지식 블록에 확신도나 출처 종류가 없다
   - 표시 규칙: 정답·해설의 숫자가 원문·자료에 없으면 flag, 계산 문제는 calc_unverified

3) study/quiz/select.py — 2배 과생성 결과에서 고른다
   - 순서: 검증 통과 → 중복 제거(정규화 유사도) → 근거 다양성(같은 출처 쏠림 방지) → 난이도 분포 → 요청 수
   - 탈락 사유를 모두 기록한다(AI-005)

4) study/quiz/prompt.py: 생성 프롬프트 템플릿(한국어)
   - 문제와 정답은 녹음·자료만으로 만든다
   - 해설의 외부 지식은 블록 + 확신도로 쓴다
   - JSON만 출력한다
   - 요청 수의 2배를 생성하도록 지시한다
   AI 호출은 study/quiz/provider.py에 인터페이스(Protocol)만 둔다. 구현은 D3.

테스트: QUIZ-001, 002, 004, AI-005, SRC-001(퀴즈 해설 버전) + 픽스처 SourceStore.
```

---

## 4. D2 (화) 프롬프트 — D1 결과를 main에 병합한 뒤

### B-2 26-2 색인 · 검색 · 현황판 — 로컬 `lh-b`

```text
[공통 머리말]
트랙 B. 관련 명세: §8.1(Ingest 추정 규칙), §8.12, §11(제자리 색인), §12.6 병목 ④⑨.

1) lecturehub index <학기 루트> — **읽기 전용** 스캔. DB에만 쓴다.
   - 시간표.csv → Course/Schedule
   - 녹음본\<과목>\ → MediaAsset(sha256·길이·ffprobe). 이름 규칙 yy.M.d 과목 [n]
   - 전사본\<과목>\ → Transcript(파서로 엔진 판별, 꼬리표 (MAI)/(다글로)/(Transcribe))
   - <과목>\ 의 PDF·PPT·HWP → Material, 노트 HTML(두 위치 모두) → StudyArtifact
   - 강의자료_매칭.md → MaterialMatch 시드(decided_by=user)
   - 전부 Lecture 단위로 묶는다. 매칭 실패는 목록으로 보고한다
2) FTS5 trigram 색인(전사 세그먼트·자료 쪽 텍스트는 E가 채우면 추가) + 2글자 질의는 LIKE로 대체
   lecturehub search "<질의>" → 과목·날짜·시각·엔진·앞뒤 문맥
3) lecturehub status → 강의별 녹음/전사(엔진별)/자료/노트 상태 + 빠진 녹음. HTML로도 출력한다(강의노트 디자인 토큰 사용)
4) Google 전사 백로그 목록: Transcribe 전사본이 이미 있는 강의는 제외하고, 없는 강의만 출력한다
5) A·C·D·E 트랙이 요청한 스키마 추가를 마이그레이션 0002로 반영한다(추가만)
테스트: INGEST-005, TODAY-001(Schedule·Exception 판정 함수), 검색(2글자·3글자 이상).
보고서: 매칭률(녹음↔Lecture, 전사↔Lecture), 매칭 실패 목록(파일명만).
```

### A-2 동시 녹음 비교 · 기존 녹음 음량 분석 · 알림 — 로컬 `lh-a`

```text
[공통 머리말]
트랙 A. 관련 명세: §8.2a, §8.2b(E1, E4, E5).
1) lecturehub recorder compare <앱 녹음> <윈도우 녹음>  (E1, REC-AB-001)
   - 교차상관으로 시작 오프셋을 맞춘다
   - 길이 차, 분당 음량 곡선(ffmpeg ebur128) 상관, 드롭아웃 의심 구간을 보고한다
2) lecturehub recorder loudness-survey <학기 루트>  (E5)
   - 기존 노트북 녹음 전부의 분당 음량 분포
   - Transcribe 빈 결과·누락 구간과 대조한다(전사본 파서 사용)
   - 경고 기준값 후보를 DECISIONS.md에 "제안"으로 남긴다(D-009는 확정하지 않는다)
3) Windows 전원 알림(절전·재개·배터리)과 장치 알림(제거·기본 장치 변경)을 받아 StopReport·RecordingAnomaly로 기록한다
   장치가 끊기면 자동으로 이어 녹음하고 공백을 기록한다
4) 녹음 중 시스템 유휴 절전 방지 요청. 시작 시 "덮개 닫기 = 절전" 설정이면 경고한다
5) DB 연동: session.json → RecordingSession 등 B 스키마
테스트: STOP-003~005(모의 알림), STOP-008.
오늘 수업 두 개의 compare 결과를 보고서에 적는다.
```

### C-2 수업 녹음 실전 · Whisper · MAI 준비 — 로컬 `lh-c`

```text
[공통 머리말]
트랙 C(D2까지 Codex). 관련 명세: §8.3, §8.4, §8.5, §8.6a, §8.9.
1) DB 연동: Transcript / TranscriptChunkRun / TranscriptQA / QuotaLedger / ProviderConsent / EngineMetricObservation(operational)
2) 오늘 수업 녹음(윈도우 녹음기 파일) → lecturehub transcribe run 실전. 실패와 수정 내역을 transcription_lessons.md에 기록한다
3) transcription/whisper_worker.py
   - faster-whisper(CUDA면 float16, 없으면 int8)
   - 녹음 세션이 진행 중이면 대기한다(WHISPER-001)
   - 낮은 우선순위로 실행한다
   - 10분 조각으로 large-v3-turbo와 medium의 속도(음원 1분당 처리 초)를 재서 보고한다. 모델 선택은 [미정] — 제안만 한다
4) MAI 준비·가져오기(수동 경로)
   - lecturehub mai prepare <강의> → 조각 + manifest.json(조각·경로·오프셋·기대 결과 파일명, runs_per_chunk)
   - lecturehub mai import <강의> [--file | --clipboard | --watch 다운로드폴더]
     오프셋을 적용하고, Speaker 라벨을 제거하고, 실행 회차별로 별도 Transcript로 저장한다(MAI-N-001)
5) D3 인수인계 문서: docs/runbooks/track_c_handoff.md — 구조, 남은 문제, 지표 기록 위치, Claude가 먼저 볼 곳
테스트: WHISPER-001, MAI-N-001, MAI-N-002, LOOP-001.
```

### D-2 실데이터 시험 언급 추출 · 검토용 HTML — 로컬 (새 worktree `git worktree add ..\lh-d -b track-d`, main 병합 후)

```text
[공통 머리말]
트랙 D. 관련 명세: §8.14, §8.17.
1) D-1a 로직을 26-2 전체 전사본(DB의 Transcript)에 돌려 ExamCue·EmphasisItem을 저장한다
2) 과목별 검토용 HTML(강의노트 디자인 토큰): 시험 관련 언급(★ / ✕ / 범위 공지), 자주 강조한 개념, 각 항목의 인용·시각·엔진 일치 수
   → <학기 루트>\_lecturehub\review\ 에 쓴다
3) 오탐·누락 의심 사례를 보고서에 과목별로 5개씩 적는다. 패턴 조정은 사용자 확인 뒤에 한다
출제 가능성은 기출이 없으면 확신도 "낮음"으로 계산만 하고, 화면 연결은 D3 이후에 한다.
```

### E-2 자료 쪽 추출 · 용어 사전 — 로컬 (새 worktree `..\lh-e -b track-e`)

```text
[공통 머리말]
트랙 E. 관련 명세: §8.9(material_term_accuracy), §8.10, §6(Material, MaterialPage).
1) materials/extract.py: PDF(PyMuPDF), PPTX(python-pptx) → MaterialPage(text, 쪽 이미지는 요청 시 생성). HWP는 목록만 두고 텍스트는 [미정]
2) materials/lexicon.py: 쪽별 전문용어 사전(한국어 용어, 영문 용어, 식·법칙 이름)
3) materials/term_accuracy.py
   - 매칭된 쪽 ↔ 전사 시간 창에서 용어를 찾아 정확 일치 / 근접 불일치(편집거리 1~2) / 등장 안 함으로 나눈다
   - material_term_accuracy 관측값을 기록한다(METRIC-007, 008)
   - 시드 매칭(강의자료_매칭.md)만 쓴다
4) 26-2 전체에 돌려 엔진별·강의별 적중률 표를 보고서에 적는다
```

---

## 5. 병합 프롬프트 (매일 밤) — 로컬 `C:\dev\lecture-hub`(main)

```text
[공통 머리말]
너는 통합 담당이다. main에 오늘의 트랙 브랜치를 병합한다.
1) 순서: track-b → track-a → track-c → Codex 클라우드 PR(D-1a, D-1b) → track-d → track-e (있는 것만)
2) 충돌은 AGENTS.md 소유권 기준으로 해결한다. 판단이 필요한 충돌은 멈추고 보고한다
3) 각 병합 후 .venv\Scripts\python.exe -m pip install -e ".[dev,recorder,transcribe]" 와 pytest 전체를 돌린다. 실패하면 그 병합은 되돌리고 보고한다
4) 성공하면 main을 push하고, 각 트랙 worktree에 "main을 병합하라"는 안내를 보고서에 적는다
5) 오늘 반영된 테스트 ID 목록과 아직 없는 필수 테스트 ID 목록(정본 §12.3 "반드시")을 보고서에 적는다
```

---

## 6. (참고) D3 오전 Claude 재검토 프롬프트 — Claude Code, 로컬 main

```text
AGENTS.md, CLAUDE.md, docs/Lecture_Hub_Plan.md를 읽어라. 너는 D3 재검토 관문 담당이다(명세 §12.1).
D1~D2에 Codex가 만든 main 전체를 검토한다. 코드를 고치기 전에 먼저 지적 목록을 만든다.

검토 기준
1) 불변식 §6.1: 원본·원시 전사본 불변, 정수 ms + floor, sha256 중복, Event append-only
2) 26-2 폴더 쓰기 금지 위반 여부(_lecturehub\ 외 쓰기 경로 전수 확인)
3) 테스트 명세 §13: 필수 ID 누락, 테스트가 실제로 그 성질을 검증하는지(형식적 테스트 여부)
4) 정직성: 인용 원문 일치(CUE-003), 확률 표시 규칙(PROB-001), 외부 지식 표시(SRC-001), 추정을 확정으로 표시하는 곳(StopReport 등)
5) 전사 모듈(인수 대상): 429·한도·재시도·QA 로직의 경계 조건, 조각 오프셋, 한글 경로, 키 노출 여부
6) 녹음기: 콜백 블로킹, 큐 크기, 공유 모드, 세그먼트 복구

출력: 심각도(차단/중요/사소) · 파일:줄 · 문제 · 재현/근거 · 제안 수정.
차단·중요 항목은 D4 전에 고친다. 전사 모듈은 통과 후 소유권을 넘겨받고, mai-transcribe 스킬(§8.6)과 개선 루프(§8.4a)를 시작한다.
```
