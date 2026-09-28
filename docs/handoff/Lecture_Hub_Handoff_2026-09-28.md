# Lecture Hub — 인수인계 · 독립 검토 요청 (2026-09-28 밤 기준)

> **검토자에게 — 먼저 읽을 것**
> - 지금까지의 작업은 **한 대화의 흐름 안에서** 계획·구현·자체 검토가 이어졌다. 그래서 같은 가정이 계속 이어졌을 수 있다. 이 문서는 그 흐름 **밖의 독립적인 시선**으로 검토받기 위한 것이다.
> - 아래 "보고된 결과"는 작업한 에이전트들의 **주장**이다. **그대로 믿지 말고 직접 다시 돌려서 확인**하라. 확인한 것과 반박된 것을 구분해서 보고한다.
> - 이 문서의 계획 자체(정본)도 검토 대상이다. 구현을 보다가 설계가 틀렸다고 판단되면 그렇게 말하라.

---

## 0. 검토 규칙 (반드시 지킬 것)

1. **읽기 전용 검토.** 브랜치·worktree·커밋을 수정하지 않는다. 코드 수정·커밋·병합을 하지 않는다. 수정 제안은 보고서에 쓴다.
2. **실제 데이터 폴더 `C:\Users\JH\Documents\대학\26-2\`는 절대 쓰지 않는다**(`_lecturehub\` 포함). DB를 살펴볼 때는 **임시 폴더에 복사본을 만들어** 그것만 연다.
3. **외부 API를 호출하지 않는다**(Google 일일 한도 보호). 네트워크가 필요한 테스트는 건너뛰고 그렇다고 적는다.
4. 실제 마이크 녹음 시험은 필요하면 **10초 이내**로 하고, 출력은 26-2 폴더 밖의 임시 폴더에 둔다.
5. 화면 조작(Computer Use) 기능은 쓰지 않는다. 파일·터미널만 쓴다.
6. 실제 녹음·전사 내용을 보고서에 인용하지 않는다(파일명·개수·지표만).
7. 검토 결과는 **`C:\dev\review\2026-09-28\`**(저장소 밖)에 파일로 쓴다.

---

## 1. 프로젝트 한 줄 요약

Windows 노트북용 **강의 처리·학습 허브**를 만든다. 흐름은 녹음·수집 → 다중 엔진 전사(Google·MAI·Whisper) → QA·비교 → 강의자료 대조 → 통합 전사본 → 시험 언급·퀴즈·기출·노트·검색이다. **이번 주(9/28~10/4) 안에 v1**을 목표로 Codex와 Claude Code를 트랙별로 병렬 운영 중이다. 대상 사용자는 대학생 1명이고, 26-2 학기 실제 수업에 바로 쓴다.

## 2. 문서 위치

| 문서 | 위치 | 용도 |
|---|---|---|
| **정본 명세** | `C:\dev\lecture-hub\docs\Lecture_Hub_Plan.md` | 요구사항·데이터 모델(§6)·불변식(§6.1)·테스트 ID(§13)·결정 기록(§14) |
| 에이전트 규칙 | `C:\dev\lecture-hub\AGENTS.md`, `CLAUDE.md` | 모듈 소유권, 절대 규칙, Windows·한글 규칙 |
| 세션 프롬프트 | `C:\dev\lecture-hub\docs\codex_prompts.md` | 각 트랙에 준 지시(요구사항 원문) |
| 결정 기록 | `C:\dev\lecture-hub\docs\DECISIONS.md` (브랜치마다 다를 수 있음) | D-001~047, B-001~005, C-001~003 |
| 1차 재검토(Claude) | `C:\dev\lecture-hub\docs\reviews\D3_gate_B1_A1.md` | B-1·A-1 검토 결과와 남은 이슈 목록 |
| 트랙 보고서·사용법 | `C:\dev\lh-b\docs\reports\B-1.md`, `B-2.md`, `docs\runbooks\core_b1.md`, `core_b2.md`, `core_b2_followup.md`, 녹음기 `docs\runbooks\recorder_quickstart.md`, 전사 `docs\runbooks\transcribe_ps1_port_notes.md`, `transcription_lessons.md`, `track_c_handoff.md` | 각 트랙이 남긴 기록 |
| 근거 자료 | `C:\dev\lecture-hub\docs\reference\` | 기존 파이프라인 시행착오(`pipeline_lessons_2026-2.md`), 매칭표 |
| 계획 원본 저장소 | `C:\dev\_plan` (브랜치 `claude/lecture-material-app-plan-w1n5wg`) | 이 문서 포함 |

## 3. 저장소·브랜치 상태 (보고 기준 — 검증할 것)

| 위치 | 브랜치 | 상태(보고) |
|---|---|---|
| `C:\dev\lecture-hub` | `main` | B-1 + A-1 + A 수정(Claude) + C-1(Claude) 병합. **테스트 195개 통과**. 원격 저장소 없음 |
| `C:\dev\lh-a` | `track-a` | A-1(Codex) + Claude 수정 커밋(b814fe2 이후 Ctrl+C 수정 포함) — main에 병합됨 |
| `C:\dev\lh-b` | `track-b` | B-1(병합됨) + **B-2·B-2 후속(미병합, 미검토)**: `fc79923`, `f4eed8d`, `6461c72`, `64aedbe`, `a5a800f`, `7cf2e10`. **테스트 265개 통과**(보고). 작업 트리 깨끗 |
| `C:\dev\lh-c` | `track-c` | C-1(Claude) — main에 병합됨 |
| track-d, track-e | — | 아직 없음 |
| 실제 DB | `C:\Users\JH\Documents\대학\26-2\_lecturehub\lecturehub.sqlite` | **track-b의 0003 마이그레이션이 이미 적용됨**(main 코드는 0002까지만 앎). 적용 전 백업: `_lecturehub\backup\` |
| 앱 설정 | `%APPDATA%\lecturehub\recorder.toml` | 녹음 저장 위치·장치 이름 |
| 바탕화면 | "수업 녹음" 바로가기(.lnk → conhost → `main\.venv\Scripts\python.exe -m lecturehub recorder class --pause`) | 내일(9/29 화) 10:05 수업부터 실사용 |

## 4. 진행 경과 (누가 무엇을)

| 순서 | 작업자 | 내용 |
|---|---|---|
| 1 | Codex | 저장소 준비: 스타터 키트 + 계획 문서, venv(3.12.10), worktree 3개 |
| 2 | Codex | **B-1**: 스키마 v0(0001, 43개 테이블), 코어(ULID·ms 시간·경로·인코딩·Event append-only), 파서 4종·판별·중복 제거, `db init`/`parse` CLI. 후속으로 원시 필드 UPDATE 차단 테스트 보강 |
| 3 | Codex | **A-1**: 녹음 CLI(`devices`/`record`/`recover`/`finalize`), WASAPI 공유 모드, 1분 WAV 세그먼트, heartbeat/stop.json, 레벨 미터, 복구·병합. 실기기로 윈도우 녹음기 동시 녹음, AirPods loopback, 10분 녹음 확인 |
| 4 | Claude | 병합(B-1·A-1, DECISIONS.md 충돌 해결) → **재검토 관문**(B-1·A-1) → A 차단 문제 수정: ① 콘솔 창 X로 닫으면 stop.json 없이 종료 ② conhost 실행 시 Ctrl+C 무시 ③ 큐 2.7초 → 약 43초. 위상 상쇄 실측 없음(L/R 상관 0.997) |
| 5 | Claude | **원클릭 녹음**: `--device-name`, `%APPDATA%` 설정 파일, 시간표 기반 과목 자동 입력, conhost .lnk 바로가기, 한글 폭 레벨 줄. 바로가기로 실녹음 → Ctrl+C → stop.json(`user_stop/confirmed`) → m4a 병합(길이 차 0 ms) |
| 6 | Claude | **C-1**: `transcribe.ps1` Python 이식(조각·dynaudnorm·재시도·429·한도 원장·QA·동의·병합·호환 출력), MAI 조각 준비. **합성 한국어 TTS 1분**으로 실제 API 1회 드라이런 → 응답 구조 오해 버그 발견·수정 → `transcribe reparse`로 저장된 응답 재처리 |
| 7 | Codex | **B-2**: 0002(B-001~004), `index`/`search`/`status`, HTML 현황판, Google 백로그(0건). 실제 학기 폴더 색인 |
| 8 | Codex | **B-2 후속**: 이동 기록·매칭표를 `decided_by=user` 근거로 재판정, **0003 데이터 보존 재구성**(Transcript.media_id NULL 허용 + `no_media` 계산 컬럼 + CHECK), ScheduleException CLI와 휴강 등록 |

## 5. 보고된 결과 (검증 대상 주장)

**B-1**
- 테이블 43개 + schema_version. 마이그레이션 재실행 멱등.
- Event UPDATE/DELETE 차단. `TranscriptSegment.text`, `Transcript.sha256` UPDATE 차단(IntegrityError, 원래 값 유지).
- 실제 파일 판별: `26.9.10 생환공 1.txt` → daglo, `26.9.5 수리학.txt` → clova 등. 실행 전후 SHA256 동일.

**A-1 + Claude 수정**
- 10분 녹음: 누락 0, 큐 최대 6/128, CPU 평균 3.67%(코어 1개 기준), 메모리 +0.86 MiB.
- 윈도우 녹음기와 동시 캡처 성공(공유 모드).
- 창 닫기 → `user_stop/estimated/trigger=console_close`. Ctrl+C → `user_stop/confirmed/trigger=ctrl_c`.
- 조용할 때 −107 dBFS, 샘플 97%가 0값 → 드라이버 잡음 억제 때문이라고 판단.

**C-1**
- 합성 60초 전사 성공, BOM+CRLF 출력, B 파서가 `gemini_transcribe`로 판별, 한도 원장 1회.
- "수두"→"수도" 오인식 1건 관찰.

**B-2 + 후속**

| 항목 | 값 |
|---|---|
| 녹음 | 26개 발견 · 등록 19 · 보류 7 |
| 전사 | 66개 발견 · 등록 41 → **58**(17개 `no_media`) · 보류 24 → **8** |
| 노트 | 보류 3 → 0 |
| 전체 보류 | 34 → **15** |
| 녹음 확인 후보(9/2~9/28) | 25 → 16 |
| Google 백로그 | 0건(등록 녹음은 모두 기존 Transcribe 있음) |

- 0003: 합성 DB → 실제 DB 복사본 → 실제 DB 순서로 적용. 전사 41·세그먼트 2,868 보존, 테이블 49개·인덱스/트리거/뷰 256개 일치, `foreign_key_check=[]`, `integrity_check=ok`, 종료 후 `foreign_keys=ON`.
- 재색인 멱등. 원본 171개 해시 보존. 테스트 265개.
- 등록한 ScheduleException: 휴강 9/24·9/25·10/5·10/9, 그지계 수요일 과제 대체 9/30~12/16(12회), 학기 종료일 2026-12-21.

## 6. 알려진 문제·미해결 (이미 알고 있는 것)

| # | 내용 | 출처 |
|---|---|---|
| K1 | **파서 오분할(B1)**: 본문 줄 "10:30 에 다시 모입니다"가 시각으로 인식되어 세그먼트가 잘리고 시간이 역행(1초→630초→5초). 재현됨, **미수정**(track-b에 요청함) | D3_gate 문서 |
| K2 | B2, B3, B5(`_lecturehub` 밖 쓰기 검사를 core 공통으로), 녹음기 A5~A7 — 미수정 | D3_gate 문서 |
| K3 | **실제 DB가 0003(track-b)으로 올라갔지만 main 코드는 0002까지만 앎.** track-b 병합 전에 main에서 DB 명령을 실행하면 어떻게 되는지 미확인 | 이번 인수인계에서 발견 |
| K4 | `no_media`가 "원음이 실제로 없음"과 "원음 파일은 있으나 메타데이터 부족으로 등록 보류"를 **구분하지 않음** | B-2 후속 보고 |
| K5 | 휴강·학기 종료일은 **달력 기반 추정**이다(추석 9/24~26, 대체공휴일 10/5, 한글날 10/9, 종강 12/21). 사용자가 명시적으로 확인한 값은 아님 | 이 대화 |
| K6 | 녹음 중 절전 방지 미구현(A-2 예정). 덮개 닫으면 녹음이 멈춤 | 계획 |
| K7 | 드라이버 잡음 억제 → **먼 거리 강의 음성까지 억제될 가능성** 미검증(내일 윈도우 녹음기와 A/B 비교 예정) | Claude 보고 |
| K8 | `consent.json`에 "합성 드라이런" 과목 동의를 Claude가 대신 기록. `quota.json` 1회 사용 | C-1 보고 |
| K9 | 시험 녹음 세션 2개가 `_lecturehub\recordings`에 남아 있음(삭제 금지 규칙 때문에 남김) | Claude 보고 |
| K10 | Codex는 B-1·A-1까지 Claude의 재검토를 받았지만, **B-2·B-2 후속은 아직 아무도 검토하지 않음.** C-1과 A 수정은 Claude가 만들고 Claude가 검토함(자기 검토) | 경과 |

---

## 7. 검토 요청 — 우선순위 순

### P0. 내일 수업 녹음이 안전한가 (가장 먼저)

1. main에서 녹음기 테스트 전체를 돌린다.
2. `recorder class` 경로의 코드를 읽는다. 바로가기 → conhost → 설정 파일 → 장치 이름 → 과목 자동 입력 → 녹음 루프 → Ctrl+C / 창 닫기 → stop.json → finalize.
3. 실패 시나리오를 따져 본다. 코드로 판단하고, 가능하면 FakeSource 테스트로 재현한다.
   - 바로가기를 **두 번** 눌렀을 때(세션 잠금, 같은 장치 동시 캡처)
   - 설정한 장치 이름을 **못 찾을 때**(조용히 기본 장치로 가는가, 명확히 멈추는가 — 어느 쪽이 수업 현장에 맞는가)
   - 과목 자동 입력이 틀렸을 때(시각 경계, 휴강일, 로컬 시간대)
   - 디스크 부족, USB·블루투스 장치 변경 시 동작(A-2 전 현재 상태)
   - Ctrl+C를 **두 번 빠르게** 누를 때 병합이 중단되거나 파일이 손상되는가
   - `finalize` 도중 창을 닫을 때
4. 녹음이 **26-2 폴더의 `_lecturehub\` 안에만** 쓰이는지 확인한다.
5. 결론: **"내일 써도 된다 / 조건부 / 쓰지 말 것"**과 이유. 윈도우 녹음기를 동시에 켜는 백업이 있다는 점을 감안한다.

### P1. 데이터 무결성 (불변식 §6.1)

1. 원시 불변: Transcript·TranscriptSegment의 원시 필드가 **모든 경로**(ORM·헬퍼·마이그레이션 0003 재구성 포함)에서 수정 불가인가. 0003 이후에도 트리거가 살아 있는가.
2. **26-2 폴더 쓰기 경계**: 모든 쓰기 경로를 전수 조사한다(`open(..., 'w')`, `write_text`, `shutil`, `sqlite` 경로, ffmpeg 출력, 백업, `status.html`). `_lecturehub\` 밖으로 쓰는 코드가 있는가.
3. **0003 재구성**: `track-b`의 마이그레이션 코드를 읽고 판단한다.
   - FK 끄기가 실제로 트랜잭션 밖에서 실행되는가
   - DROP 시 자식 행이 지워질 가능성
   - 실패 중간 상태에서 롤백되는가
   - 백업 파일이 복원 가능한가
   - **실제 DB 복사본으로** `integrity_check`, `foreign_key_check`, 트리거 목록을 직접 확인한다
4. **K3 확인**: 실제 DB 복사본(버전 3)에 main 코드(0002까지)의 `db init`/`parse` 등을 실행하면 어떻게 되는가(오류? 무시? 역마이그레이션?). 사용자에게 필요한 주의 사항을 적는다.
5. Event append-only가 우회되는 경로가 있는가(예: 테이블 재구성, VACUUM, 다른 연결 설정).

### P1. C-1 전사 로직 (Claude가 만들고 Claude가 검토한 부분 — 독립 검토 필요)

1. 조각 오프셋과 시간 계산: 무음 경계 조각에서 ms 정수·floor 규칙, 조각 합 = 전체 길이, 경계 근처 중복·누락.
2. 429·한도 처리
   - 응답의 재시도 시간 사용
   - 일일 한도를 로컬 날짜로 세는 것(C-001 제안)이 맞는가
   - 한도 도달 시 작업이 사라지지 않는가
3. QA 임계값: 특히 **밀도(분당 글자 수) 검사**. 테스트 데이터 때문에 조정한 흔적이 있으니, 실제 강의에서 오탐이 많을지 판단한다.
4. **API 키 노출**: 코드·로그·`jobs\`·`raw` 출력·보고서 어디에도 키가 남지 않는가(패턴 검색으로 확인).
5. 동의 게이트: 동의 없는 과목에서 업로드가 0건인가. 동의 범위(과목별 / 전체)가 명세(D-019)와 맞는가.
6. `reparse`가 원시 응답을 덮어쓰지 않는가(원시 불변).
7. 출력: 기존 전사본 폴더에 쓰지 않고 `_lecturehub\out\`에만 쓰는가.

### P2. B-2 색인 (미검토)

1. 보류 판정 로직이 "추측 금지"를 지키는가. 반대로 **확실한데도 보류한 경우**가 많은가.
2. `decided_by=user` 근거 사용이 적절한가. 사용자 확인표에 없는 내용까지 user로 표시하지 않았는가.
3. **K4 `no_media` 의미 분리**가 필요한지 판단하고, 필요하면 최소 변경안을 제시한다.
4. 검색: 2글자 LIKE 대체, trigram, `no_media` 전사 포함 여부, 결과의 시각 표시(floor).
5. ScheduleException: 반복 규칙(수요일 12회) 생성의 경계. 12/16이 마지막이고 12/21이 종강이라는 전제를 확인한다.
6. 재색인 멱등성과, 파일이 **이동·이름 변경된 경우**의 동작.

### P2. 파서

1. K1 외에 비슷한 오분할 패턴이 있는가: "1:30 정도", 목록 번호, 시각이 들어간 본문, 빈 줄, 화자 라벨 변형.
2. 꼬리표 없는 파일의 엔진 판별 오류 가능성: 다글로 ↔ Transcribe ↔ 클로바.
3. 인코딩: cp949 파일을 조용히 깨뜨리지 않고 명확한 오류를 내는가.

### P2. 테스트 품질

1. 테스트가 **실제로 그 성질을 검증**하는가(형식적 통과, 모의 객체가 핵심을 가리는 경우).
2. 명세 §13의 "반드시" 범위 테스트 ID 중 없는 것, 이름만 있고 내용이 약한 것.
3. 한글·공백·괄호 경로 테스트가 실제로 그 경로를 쓰는가.

### P3. 계획·규칙 수준

1. `DECISIONS.md`에서 `[미정]` 항목이 에이전트에 의해 **조용히 확정**된 것이 있는가. 브랜치별 DECISIONS.md가 서로 어긋나는가.
2. 모듈 소유권 위반이 있는가(다른 트랙 모듈 수정).
3. 이번 주 계획(정본 §12) 대비 실제 진행을 보고, 일정·범위에서 가장 위험한 부분이 어디인가.

---

## 8. 검토 방법 (권장 명령)

```powershell
# 상태 확인 (수정하지 않음)
cd C:\dev\lecture-hub; git log --oneline --graph --all -n 40; git worktree list; git status
cd C:\dev\lh-b; git status; git log --oneline main..track-b

# main 테스트
cd C:\dev\lecture-hub; .venv\Scripts\python.exe -m pytest -q; .venv\Scripts\python.exe -m ruff check src tests

# track-b 테스트 (lh-b의 venv 사용, 작업 트리를 바꾸지 않음)
cd C:\dev\lh-b; .venv\Scripts\python.exe -m pytest -q

# DB는 복사본으로만
mkdir C:\dev\review\2026-09-28\db
copy "C:\Users\JH\Documents\대학\26-2\_lecturehub\lecturehub.sqlite" C:\dev\review\2026-09-28\db\
# -wal/-shm 파일이 있으면 같이 복사하거나, 복사본에서 열기 전에 체크포인트 상태를 확인
```

- pytest 임시 폴더는 `--basetemp C:\dev\review\2026-09-28\pytest`처럼 **저장소 밖**으로 지정한다(저장소 안에 파일을 만들지 않기 위해).
- 네트워크가 필요한 테스트가 있으면 건너뛰고 표시한다.

---

## 9. 출력 형식

`C:\dev\review\2026-09-28\REVIEW.md`에 쓰고, 대화에는 요약만 보고한다.

```
# 독립 검토 결과 (2026-09-28)

## 결론
- 내일 수업 녹음: 써도 된다 / 조건부(조건) / 쓰지 말 것 — 이유
- track-b(B-2·후속) main 병합: 가능 / 수정 후 가능 / 불가 — 이유
- 가장 위험한 3가지

## 주장 검증표
| 주장(§5) | 결과: 확인됨 / 반박됨 / 확인 불가 | 근거(명령·출력 요약) |

## 발견 사항
| 심각도(차단/중요/사소) | 영역 | 파일:줄 | 문제 | 재현·근거 | 제안 수정 | 담당 트랙 |

## 알려진 문제(§6) 재평가
| K# | 심각도 재평가 | 코멘트 |

## 설계·계획에 대한 의견
## 검토하지 못한 것과 이유
```
