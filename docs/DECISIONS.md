# DECISIONS — Lecture Hub

정본: docs/Lecture_Hub_Plan.md §14. 아래 시드는 원문의 상태를 그대로 보존한다.
B 트랙의 추가 사항은 아래에 기록한다. B-001~004는 사용자 승인에 따라 결정으로 전환했다.
그 밖의 미정 항목은 그대로 유지한다.

| ID | 결정 | 상태 | 근거 / 검증 |
|---|---|---|---|
| D-001 | Ingest 우선, 앱 녹음은 입력원 중 하나 | 결정 | 입력원 4종 |
| D-002 | 다중 엔진 전사, 역할 분리 | 결정 | 6세트 관측 |
| D-003 | 브라우저 자동화는 코어 밖(외부 어댑터) | 결정 | §3-3 실패 사례 |
| D-004 | 제자리 색인 + 이름 규칙 호환 | 결정 | 기존 흐름 보존 |
| D-005 | 원본 오디오 **+ 원시 전사본** 불변, 가공은 파생본 | 결정 | Addendum §4.2 |
| D-006 | 정수 ms, floor 표시 | 결정 | TIME-001 버그 |
| D-007 | Python 코어 + FastAPI/WebView2 UI | 결정 | 이번 주 일정. 녹음기만 Rust 전환 경로 유지 |
| D-008 | 마스터 비트레이트 | 미정 | BENCH-001 |
| D-009 | 건강 점검 임계값 | 미정 | 실제 녹음 5건 이상 |
| D-010 | eTL 수집 방식 | 미정 | 토큰 허용 여부 |
| D-011 | MAI 정식 API | 미정 | 리전·비용 |
| D-012 | 패키징 | 미정 | 이번 주는 소스 실행. 다음 주 한글 경로 테스트 후 |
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
| D-023 | 보정 세트 | 폐기 | Whisper 상시 실행(D-029)으로 대체 |
| D-024 | Gemini 일일 한도 리셋 시각 규칙 | 미정 | 제공자 문서 확인 |
| D-025 | MAI 자동화: 이번 주 도입, Claude + Claude in Chrome, 사용자 있는 상태 | 결정 | 사용자 지정(2026-09-28) |
| D-026 | Progressive Disclosure 4단계를 UI 정식 원칙으로 | 결정 | Addendum §9 |
| D-027 | 앱 녹음 중단 원인 분석: 확정/추정/불명 구분, 사이트 문제는 추정까지만 | 결정 | 사용자 요구(2026-09-28), §8.2a |
| D-028 | 녹음 중 시스템 절전 방지 요청 | 권고 | D2~D4 실사용에서 배터리 영향 확인 |
| D-029 | Whisper 로컬을 세 번째 엔진으로 수업 후 자동 실행 | 결정 | 사용자 제안. 모델은 D2에 결정(미정) |
| D-030 | 강의자료 대조 지표 `material_term_accuracy`(별도 kind) | 결정 | 사용자 제안. 엔진 1개로 계산 가능 |
| D-031 | 트랙 배정: D1~D2는 Codex 중심(**가용성 때문**), D3 오전 Claude 재검토 관문 → Claude가 MAI 브라우저·전사 개선 루프 소유, 학습 기능 프롬프트 조정 | 결정 | 사용자 지정(2026-09-28, 2·3차) |
| D-032 | 앱 녹음 3회 연속 성공 전까지 **윈도우 녹음기 동시 녹음**(휴대폰은 선택) | 결정 | 사용자 지적: 윈도우 녹음기는 이미 검증된 경로 |
| D-033 | 출제 가능성은 **확률 표현 사용**(구간·추정 표기·근거 분해·확신도·사후 검증). 근거 없는 AI 산출물은 폐기 | 결정 | 사용자 요청으로 v2 §26.2 변경 |
| D-034 | 기출 스캔본 추출 방식(Windows OCR vs Claude 멀티모달) | 미정 | D5 한 과목 비교 |
| D-035 | 앱에서 Claude Code 실행 방식(대화형 vs -p) | 미정 | D3 확인 |
| D-036 | 녹음 중 PDF 쪽 전환 기록(SlideViewEvent) | 결정 | exact 정렬 앵커 |
| D-037 | 정리본·학습자료: 녹음·자료가 1차 출처, 외부 지식은 `.ext` 블록 + 확신도 + 출처 종류 필수 | 결정 | 사용자 요청(§8.18) |
| D-038 | 출제 가능성 방법 v1 가중치 초기값 | 미정 | 설정 파일. 첫 시험 후 ExamOutcome으로 보정 |
| D-039 | `lecture-notes-html` 스킬에 외부 지식 규칙 반영 | 미정 | 사용자가 계정 스킬 수정(§8.18 수정안) |
| D-040 | AI 파이프라인: RAG → (Best-of-N) → CoVe → 결정적 검증기 | 결정 | §8.19 |
| D-041 | 임베딩 하이브리드 검색 도입 | 미정 | BM25로 부족한 질의가 확인되면 |
| D-042 | AI 기법 ROI 순위(§8.19): 검증기·RAG·다중 소스는 항상, 퀴즈는 2배 과생성 + 정답 CoVe, 정리본은 표적 CoVe, 분류 다수결·노트 전체 Best-of-N은 안 함 | 결정 | 사용자 요청(ROI 고려). 배수는 운영 지표로 다음 주 재조정 |
| D-043 | 생성·검증 교차 모델 | 권고 | 두 도구가 모두 가용할 때 |
| D-044 | D3 오전 Claude 재검토 관문 | 결정 | 사용자 요청(초반 Codex는 가용성 때문) |
| D-045 | 녹음기 실험 최소화(E1~E5), 녹음기는 크리티컬 패스에서 제외 | 결정 | 윈도우 녹음기가 검증된 경로(§8.2b) |
| D-046 | MAI 조각당 기본 2회, 경고·중요 강의 3회 | 결정 | 한도 넉넉(§8.6a). M1 실험 결과로 조정 |

## B 트랙 결정 — B-001~004 사용자 승인

| ID | 결정 | 상태 | 근거 / 현재 처리 |
|---|---|---|---|
| B-001 | Bookmark = lecture_id + media_id + offset_ms. AlignmentAnchor = lecture_id, start_ms/end_ms, 전사 세그먼트(transcript_id + seq), 자료(material_id + page), 노트 섹션(artifact_id + #secN), provenance | 결정 | 사용자 승인. 0002에서 신규 연결 필드를 추가하고 기존 컬럼·데이터는 보존한다. 노트 섹션 필드명은 artifact_anchor이며 값은 #secN 형식이다. |
| B-002 | 모든 테이블의 행에 ULID id를 부여하여 Evidence가 subject_type + subject_id로 어떤 행이든 참조할 수 있게 한다 | 결정 | 사용자 승인. 0002에서 id가 없던 테이블에 추가·백필하고 기존 기본키/복합키를 유지한다. 기존 id는 변경하지 않는다. FTS 검색 사본의 id는 원본 행의 ULID를 사용하며 SQLite 내부 shadow 테이블은 엔진 관리 구조다. 공통 confirmed_by 등의 추가는 이번 승인에 포함하지 않는다. |
| B-003 | QuizItem.external_blocks를 JSON 배열 컬럼으로 둔다. 항목은 text, confidence, source_kind, source_ref를 담는다 | 결정 | 사용자 승인. 0002에서 기본값 []로 추가한다. 외부 지식 확신도와 출처 종류는 기존 §8.18 및 D-1b 계약을 따른다. |
| B-004 | started_at NULL = 아직 시작 안 함. ended_at NULL = 진행 중 또는 미완료 | 결정 | 사용자 승인. 시각을 임의 생성하지 않으며 0002에서 이 의미와 시간 순서를 검증한다. |

## B-2 후속 결정

| ID | 결정 | 상태 | 근거 / 검증 조건 |
|---|---|---|---|
| B-005 | 0003은 Transcript.media_id의 NOT NULL 해제를 위한 데이터 보존 재구성이며, '추가만' 원칙의 예외다 | 결정 | 사용자 명시 승인. 0001/0002는 그대로 유지한다. SQLite 공식 12단계 절차, 트랜잭션 밖 FK OFF, COMMIT 전 foreign_key_check·integrity_check, 종료 후 FK ON, 자식 행·Transcript ID/sha256·인덱스/불변 트리거 보존, 실제 적용 전 _lecturehub/backup 자동 백업을 요구한다. 테스트 DB → 실제 DB 복사본 → 실제 DB 순서로 검증한다. no_media는 media_id IS NULL에서 계산하며 CHECK(media_id IS NOT NULL OR no_media = 1)을 둔다. |

후속 사용자 입력: 2026-2학기 종료일은 **2026-12-21**이다. 그지계 수요일 대체는
2026-09-30부터 그 날짜까지 적용한다. 2026-09-24·09-25·10-05·10-09는 전 과목 휴강으로 등록한다.
이 일정은 사용자 지시를 근거로 하며, 기존 자유 형식 공지에서 적용 범위를 추측한 값이 아니다.

## A-1 구현 중 확인한 제안 (아직 미확정)

| ID | 상태 | 제안 | 근거 / 다음 검증 |
|---|---|---|---|
| D-009 | **제안 (미정 유지)** | 작은 소리 경고의 단위를 RMS dBFS(PCM full scale=32768)로 통일하고 A-1에서는 -50 dBFS 미만이 30초 이어질 때 경고한다. `record --quiet-dbfs`로 변경 가능하며 session.json에 값과 임시 상태를 남긴다. | -47 dBFS 합성 사인파 ±0.5 dB 검증. 최종값은 A-2의 실제 녹음 5건 이상 분포와 빈 전사 구간 대조 후 결정한다. LUFS와 혼용하지 않는다. |
| D-008 | **제안 (미정 유지)** | A-1의 finalize는 ffmpeg가 있으면 AAC M4A를 만들되 비트레이트는 인코더 기본값을 임시로 사용한다. 손실 없는 병합 WAV와 모든 1분 WAV 세그먼트를 함께 보존한다. | finalize 보고서의 `bitrate_policy=encoder_default_provisional`. 실제 강의 BENCH-001 전에는 비트레이트를 확정하지 않는다. |
| D-013 | **제안 (정본 권고 유지)** | A-1은 네이티브 레이트·모노 PCM16 60초 세그먼트와 5초 heartbeat를 사용한다. 이번 주에는 병합 후에도 세그먼트를 삭제하지 않는다. | STOP-002/STOP-006의 실제 서브프로세스 강제 종료와 샘플 수 보존 시험. 자동 삭제는 A-1 범위 밖이다. |

## C-1 구현 중 확인한 제안 (아직 미확정)

| ID | 상태 | 제안 | 근거 / 현재 처리 |
|---|---|---|---|
| C-001 | **제안 (D-024 미정 유지)** | Gemini 일일 한도 리셋 규칙이 확인될 때까지 하루 요청 원장은 **로컬 날짜**로 세고, `next_eligible_at`(다음 로컬 자정)은 항상 "추정"으로 표시한다. 제공자가 일일 429를 주면 그날 원장을 한도까지 채운다. | `transcription/quota.py`. 리셋 규칙을 확인하면 이 함수 하나만 바꾼다. |
| C-002 | 제안 | 조각 명목 경계는 `총 길이 × k / n`(n = ceil(총 길이 / 최대 길이))으로 균등하게 둔다. §8.3의 "±30초 안 가장 긴 무음"을 따르되, 어느 조각도 `chunk_max_duration`을 넘지 않도록 탐색 범위를 줄인다(SPLIT-001의 "≤ 30분"과 양립). | ps1은 고정 20분 + 짧은 꼬리 조각. 균등 분할은 꼬리 조각이 1~2분으로 짧아지는 것을 막는다. `transcription/chunking.py` |
| C-003 | 제안 | MAI 조각 계획은 `max_file_bytes`와 `bitrate`로 계산한 최대 길이(CBR 추정)도 넘지 않게 하고, 만든 뒤 실측해 초과하면 오류로 멈춘다(자동 재분할은 C-2). | 40 kbps × 30분 = 9.0 MB < 10 MB라서 현재 프리셋에서는 길이 제한이 먼저 걸린다. |

## S0(v3.3) 구현 중 확인한 제안 (아직 미확정)

| ID | 상태 | 제안 | 근거 / 현재 처리 |
|---|---|---|---|
| P-001 | 제안 | 파서 수정이 기존 결과를 바꿀 때는 `TranscriptParse`(id, transcript_id, parser_version, created_at, supersedes_id) 같은 **추가 전용 버전 테이블**에 새 세그먼트 묶음을 만들고 이전 묶음과의 교체 관계를 남긴다. 원시 Transcript와 기존 TranscriptSegment는 그대로 둔다. | K1(시각 줄은 시각만 있는 줄) 수정 후 `lecturehub parse-check`로 실제 DB 전사 58건을 다시 읽은 결과 **바뀐 것 0건**(2026-09-29, Event `parser_revalidated` parser v2). 그래서 이번에는 새 버전을 만들지 않았다. 차이가 나오는 첫 수정에서 이 테이블을 추가 전용 마이그레이션으로 넣는다. |
| P-002 | 사용자 확인 대기 | 일정 예외 16건(9/24·9/25·10/5·10/9 전 과목 휴강, 그지계 수요일 대체 9/30~12/16)은 D-052에 따라 **inferred**로 둔다. 원래 행은 그대로이고, 2026-09-29 Evidence `confirmation=inferred` 16건을 추가했다. 확인은 `lecturehub schedule except confirm <ID>`(또는 S5 화면)로 한다. | 사용자 답(옆 세션 전달, 2026-09-29): 종강일 12/21만 확인했고 휴강·그지계 대체는 미확정이다. 종강일은 예외 행이 아니다. |
| P-003 | 후보(미등록) | 전사 근거(옆 세션이 DB 전사를 읽기 전용으로 검색): ① 9/23(수) 그지계 — 3엔진이 일치하는 교수 발언("아마" 다음 주부터 수요일 수업은 과제 등으로 대체). 수요일 12행을 **뒷받침하지만 확정은 아니다**(확신도 중간). ② 9/7(월) 그지계 — 추석과 무관, 월요일 대체공휴일 1회, **10월 중순 학회로 1주 휴강**. 10/5 그지계 휴강을 뒷받침한다. 학회 주는 날짜를 몰라 행을 만들지 않고 확인 대기로 둔다. | Evidence로 넣을 때는 kind=transcript_statement, source=engine, transcript_id·seq만 기록한다(본문 복사 금지. 발언 앞에 수강생 이름이 있다). |
| P-004 | 후보(미등록) | eTL 공지(옆 세션이 읽기 전용으로 확인, source=metadata 성격): 회계원리 10/2·10/9·10/23~25는 **사전 촬영 영상강의(온라인 대체)**다. 10/9 "전 과목 휴강" 추정과 충돌한다. 회계원리 10/2·10/9·10/23을 `대체(온라인)` 예외 후보로 둔다. 이날은 강의실 녹음 대상이 아니고, 필요하면 영상 소리를 PC 소리(loopback)로 녹음한다. | 에이전트가 공지를 직접 보지 않았으므로 DB에는 넣지 않았다. 사용자 확인 후 등록한다. |
| P-005 | 구현(결정 불필요) | 동의에 권한 표시(`authority`)를 둔다. 과목 미지정 동의는 저장하지도 인정하지도 않고 그 녹음에만 적용한다(`--consent-once`). 합성 시험 동의는 `synthetic_test`로 실제 과목 동의에서 뺀다. 기존 2건은 삭제하지 않고 표시만 덧붙였다. | D-052, 옆 세션 검토 R2·R3 |
| P-006 | 구현(스키마 추가, D-049) | 마이그레이션 0004 `TranscriptInUse`(id, lecture_id, transcript_id, previous_transcript_id, decided_by user/policy, reason, created_at): 회차별 사용본 결정 이력. 추가만 허용(UPDATE/DELETE/REPLACE 차단), 같은 회차의 전사본만 가리킬 수 있다. 가장 최근 행이 현재 사용본이다. 기록이 없으면 우선순위 규칙(사용자 > 통합본 > MAI > Google > 다글로·클로바 > Whisper)으로 계산해서 보여 준다. 사용자 선택은 규칙이 덮어쓰지 않는다. | 실제 DB에 2026-09-29 적용(적용 전 백업 `backup\lecturehub_before_0004_*.sqlite`). `lecturehub lecture refresh-in-use`로 31회차 중 27건에 규칙 기록(전사 없는 4회차 제외). |
| P-007 | 구현(D-054) | Gemini 한도 원장 v2: 공급자 한도는 태평양 시간 날짜(America/Los_Angeles, 프로젝트 단위)로, 개인 예산은 로컬 날짜로 따로 센다. 둘 다 여유가 있어야 요청한다. 일일 429는 그 공급자 날을 소진으로 표시한다. 다음 가능 시점은 공급자 기준이면 태평양 자정(D-054 결정 규칙), 개인 예산이면 로컬 자정이다. v1 원장(로컬 날짜)은 개인 예산 쪽으로 읽는다. Windows에는 IANA 시간대가 없어 `tzdata`를 transcribe 의존성에 추가했다. | 개인 예산 기본값은 공급자 한도와 같다(프리셋 `quota.personal_requests_per_day`로 바꿀 수 있음). 이 값은 사용자가 정한 적이 없다. |

## S3(v3.3) 구현 중 확인한 제안 (아직 미확정)

| ID | 상태 | 제안 | 근거 / 현재 처리 |
|---|---|---|---|
| P-008 | 구현(추정 기준) | 이번 수업 자료 고르기 순서: 그날 사용자 선택 > (회차를 열었을 때) 그 회차의 MaterialMatch > 수업 전 24시간 안에 새로 들어온 파일 > 지난 시간 본 쪽 다음(끝까지 봤으면 다음 자료) > 기록이 없으면 가장 최근에 따로 받은 자료 > 순서상 첫 자료. 파일 생성 시각이 2분 안에 3개 이상 몰린 묶음은 일괄 내려받기로 보고 "새 업로드" 근거에서 뺀다. 계획서 주차 규칙은 Syllabus 데이터가 생기면 넣는다. | 실제 폴더에서 9/28 16:09에 여러 과목 파일이 동시에 생김(예: 생환공 9/3 자료가 "새 업로드"로 잘못 뽑힘) → 묶음 기준 추가. `index/materials_pick.py` |
| P-009 | 구현(D-056) | 사용자가 자료를 바꾸면 Evidence(subject=Course, kind=material_choice, source=user, detail={date, material_id, page})를 추가로 남긴다. 새 표를 만들지 않았다. 다음 수업은 이 기록을 "그 쪽부터 봄"으로 읽는다(끝 쪽을 모르므로 +1 하지 않음). | SlideViewEvent는 D-056에 따라 쓰지 않는다. |

## 2026-09-29 사용자 결정과 구현 제안 (S3 이후)

| ID | 상태 | 내용 | 근거 / 처리 |
|---|---|---|---|
| P-010 | 사용자 결정 | 녹음 마스터는 **MP3 96 kbps 모노**(업로드 프로필 64k보다 높게). MP3 인코딩이 실패하면 AAC M4A로 한 번 더 시도하고 보고서에 `fallback`을 남긴다. D-008(비트레이트 미정)을 이것으로 대체한다 | 사용자: "문제없다면 기본 mp3 녹음… 64kbps보다 좋으면". `recorder/finalize.py` |
| P-011 | 사용자 결정 | WAV(1분 조각·병합본)는 **휴지통으로**(영구 삭제 아님). 조건: 압축 마스터 검증 + 녹음본 복사본 sha256 일치 + 그 회차의 **완성 전사본**(3엔진 통합 → 강의자료 검증 → 문맥 정리 = CanonicalTranscript C3, 완료 상태). D-013("이번 주 조각 삭제 안 함")과 "원시 녹음 수정 금지"의 사용자 예외 | `index/wav_cleanup.py`. 완성 전사본 기능 전까지는 실제로 옮겨지지 않는다 |
| P-012 | 사용자 결정 | 앱의 전사 문장·검색 문장·슬라이드 미리보기는 **기본으로 가린다**. [전사 보기]를 누르면 그 실행 동안 보인다. 검증 스크린샷도 가린 상태로 찍는다 | `LECTUREHUB_UI_MASK=0`으로 끔 |
| P-013 | 제안(사용자 요청 구현) | 달력 `CalendarEvent`(마이그레이션 **0006**, s4의 0005 병합 뒤에 활성화): 출처 user / etl / transcript. 수업 발언에서 찾은 날짜는 **후보**로만 들어가고(트리거로 강제, D-052) 사용자가 [확정]해야 일정이 된다. 시험·과제 발언은 ExamCue(decided_by=rule, 인용 원문은 DB에만)도 남긴다. 삭제 없이 cancelled, 변경은 Event | `index/calendar_events.py`, 사이드바 달력 버튼, 상단 다음 시험 D-day |
| P-014 | 제안 | eTL 과제 마감은 `_lecturehub\etl\assignments.json`을 **가져오기만** 한다(앱은 브라우저를 조작하지 않음). 상태는 confirmed, 출처 `etl`로 표시해 사용자 입력과 구분한다(공식 시스템 값이라 후보로 두지 않음). 확인 필요로 바꾸려면 이 줄을 고친다 | 형식: `[{"id","course","title","due":"YYYY-MM-DD[THH:MM]","url"}]` |
| P-015 | 기록 | 회계원리 10/2·10/9·10/23 온라인 영상강의 대체 행을 실제 DB에 추가(eTL 공지 09-25, source=metadata, 확인 상태 inferred). 9/24·9/25·10/5·10/9 전 과목 휴강은 사용자 확인 + "원격·동영상 대체 가능(미정)". 그지계 수요일 대체 12행·학회 주에 전사 근거(transcript id·seq만) | 사용자 답(채팅), 옆 세션 확인 |
| P-016 | 사용자 요청 구현 | 녹음 **일시정지**: 앱(큰 창·미니 창)의 [일시정지]가 세션 폴더에 `control.pause`를 만들고, 엔진은 장치를 연 채로 그동안 들어온 소리를 저장하지 않는다. 멈춘 구간은 `pauses.json`과 stop.json의 `pauses`(벽시계 시각 + 멈춘 지점의 음원 위치), `paused_ms`로 남는다. 음원 시각은 멈춘 시간을 빼고 이어지므로 벽시계와 맞출 때는 이 기록을 쓴다. 멈춘 동안에는 "소리 없음" 경고를 내지 않고, 멈춘 채 종료하면 그 멈춤을 닫는다. 콘솔 "수업 녹음"에는 아직 없다 | `recorder/session.py`, `recorder/service.py` |
| P-017 | 사용자 요청 구현 | 녹음 중 잠자기 방지(K6, SetThreadExecutionState), "수업이 끝난 것 같아요" 알림(시간표 종료+5분 또는 5분 무음, 자동 정지 없음), 마이크+PC 소리 동시 녹음(두 파일, pair.json, 전사는 PC 소리 한쪽), 1분 미만 녹음은 자동 전사·녹음본 복사 제외 | 실제 장치 10초 동시 캡처 확인 |
| D-059 | 사용자 결정(2026-09-29) | **녹음 중 원격 전사 허용**: 동의한 과목은 녹음하는 동안 20분 조각이 찰 때마다 Google로 보낸다. 전사 프로세스·ffmpeg는 BELOW_NORMAL·1스레드, 녹음기 상태(대기열 256 이상, 새 누락, 캡처 경고)에서 압력이 보이면 60초씩 멈춘다. 녹음이 끝나면 마지막 조각을 보내고 마스터를 붙여 보통 작업처럼 사용본이 된다. 로컬 무거운 작업은 계속 금지(AGENTS 규칙 7 개정). 끄기: recorder.toml `live_transcription = false` | `transcription/live.py`, `transcribe live` |
| P-018 | 사용자 요청 구현 | **과제 도우미**: Lecture Hub는 과제 묶음만 만든다(`_lecturehub\assignments\<id>\`: 과제 파일·zip 풀기·작성요령·강의계획서 글자, 마감 전 수업의 정리 노트·슬라이드 쪽 글자, 전사 파일 경로, AI 사용 규정 문장, 연결돼 있으면 eTL 과제 설명). 초안·점검·im-not-ai 정밀 모드 다듬기·docx/html 내보내기는 Claude Code 스킬 `/assignment`가 한다. 묶음은 Claude(Anthropic)로 가므로 과목별 동의(ConsentStore `claude_assignment`)가 있어야 만든다. 앱 달력의 [과제 준비]가 동의를 묻고, 묶음을 만든 뒤 Claude Code 창을 연다. 녹음 중에는 묶음을 만들지 않는다. 원본 폴더는 읽기만 하고, 다시 만들어도 `drafts\`·`submit\`은 지우지 않는다. HWP 5 글자 읽기에 `olefile`(materials 그룹)을 추가했다 | 사용자: "과제 관련 파일 전부 클로드에 넣고 필요할 경우 물어서 해당 수업 전사본 정리한 거까지 버무려서 과제". `index/assignment_pack.py`, `materials/doc_text.py`, `materials/docx_export.py`, `.claude/skills/assignment/SKILL.md` |
| D-060 | 사용자 결정(2026-09-29) | **그스룸(관정관 4층 6인실) 예약을 앱에 통합, 브라우저 조작은 Claude가**: 예약·반납은 Claude Code CLI(`claude -p --chrome`)가 사용자 Chrome에서 하고(저장된 SNU 로그인 사용, 앱은 비밀번호를 다루지 않음), 앱은 결과만 보여 준다(D-003 외부 어댑터). **항상 3시간**, 인원은 신청인+동반 3명(코어에 고정), 빈 방이 여럿이면 **복도 가운데(416~417)에 가까운 방**. 로그인이 풀려 있으면 nsso 아이디 로그인 화면에서 Chrome이 **자동입력한 상태로 로그인 버튼만** 누르고 `LibLogin2.jsp`로 들어간다(값 입력 금지, 2단계 인증이면 멈춤). 자동반납·정기 예약(스케줄러)을 둔다. 화면까지 Claude가 작업 | 사용자(채팅): "클로드 연동해서 해주는 거로", "예약할 때는 항상 3시간 풀로", "중간 위치 우선", 로그인 절차 지시, "화면까지 너가 해" |
| P-019 | 구현(D-060) | `booking/`(트랙 F): `assets/gsr_core.js`(사이트가 수동 예약 때 부르는 요청 순서 그대로 getRoomList→roomForm→getUserCheck→setRoomBooking; **반납은 예약취소와 같은 API**라 목록을 새로 받아 사용중(3)·반납 가능일 때만), `claude_cli.py`(프롬프트·실행·`RESULT:` 해석, JS 도구가 약 1.5천 자에서 자르므로 예약 목록은 짧은 행으로), `service.py`(작업 하나씩, 앱이 켜져 있으면 **끝나기 7분 전 자동반납**), `slots.py`(시간표 3시간 공강 추천), `cli.py`(`lecturehub gsr run/due/rules-for` — Claude 데스크톱 예약 작업이 앱과 같은 코드·기록을 쓴다). 파일은 `_lecturehub\gsr\{rules.json,status.json,log.jsonl}`만(DB 없음). 두 자동반납(앱 7분 전, 데스크톱 작업 5분 전)은 log.jsonl로 서로 건너뛴다. 네트워크 작업이라 **녹음 중에도 허용**(BELOW_NORMAL). 한 번에 1분 안팎·약 $0.4(Sonnet 기준 목록 비용) | 실제 확인: CLI 목록 조회 100초 성공, 9/30 G415 실예약(코어 이전 버전), 17:56 G417 자동반납 ok. `tests/test_booking.py`(GSR-001~010). 운영: `docs/runbooks/gsr_booking.md` |
| P-020 | 사용자 요청 구현 | **과제 준비 체계화(플레이북)**: 유형 9개(report·qa·calc·excel·lab·design·slides·code·language)별 단계·자료·시점·스킬·결과물·점검표를 `docs/runbooks/assignment_playbook.md`에 둔다(정본). **과목별 지침은 데이터 폴더** `_lecturehub\assignments\guides\<학기>\<과목>.md`(사용자가 고침, 학기별, 개인 정보가 있어 저장소 밖; 이번 학기 = 학기 루트 폴더 이름의 지침만 묶음에 들어감). 묶음은 유형을 추정하고(`pack --type`으로 고정, `settings.json`), `inputs\`(다시 만들어도 유지), 이번 학기 `학번` 파일명 제출물을 문체 샘플로, **수업 중 AI 규정 발언**(노트·전사), 과제지 제출 규칙 문장, 유형별 일정 제안을 README에 넣는다. 조건부 AI 규정 과목에서는 사용 사실을 감추도록 돕지 않고 밝히는 방식을 사용자에게 묻는다. `export`는 과목 지침의 `- 내보내기:` 줄을 기본 서식으로 쓴다 | 사용자: "과목별/타입별로 구분해서 정리하고 그 방식대로", "ai 티 안나야함 — im-not-ai 적극 활용", "과목 별 지침도 수정할 수 있게, 학기별로 나눠서도 볼 수 있게", "이번 학기에는 26-2학기 과목만". 근거 조사: eTL 36과목·과제 187개(GET만), 과목 폴더 25-1~26-2. 그지계 9/7 수업 "AI… 가운데 옵션… 쓰되 방법과 결과를 명확히 제시"는 강의계획서 글자에 없어서 전사 검색을 넣음. `index/assignment_pack.py`, `index/assignment_guides.py`, `index/assignment_cli.py`(`guides`), `.claude/skills/assignment/SKILL.md`, ASSIGN-010~014 |
| D-061 | 사용자 결정(2026-09-29) | **Whisper(세 번째 기준 엔진)는 로컬이 아니라 Groq API로 돈다**(§8.3 `whisper_local` 대체). 이유: 노트북 부하 0(로컬 CPU int8은 75분 강의에 수십 분·팬·배터리, 녹음 중 금지로 밀림), 무료 티어가 매일 오디오 8시간(28,800초)·시간당 2시간이라 비용 0, 같은 모델(large-v3)이라 R1의 3엔진 통계 역할은 같다. 대가: 녹음이 외부로 나가므로 **과목별 동의(ConsentStore `whisper_groq`)**가 필요하고, API 키는 사용자가 발급해 `GROQ_API_KEY`(사용자 환경변수) 또는 keyring(lecturehub/groq)에 둔다(Zero Data Retention 권장). 비교한 다른 무료 선택지: Cloudflare Workers AI(같은 모델, 하루 약 4시간), Deepgram·AssemblyAI(1회성 크레딧, Whisper 아님 — 4번째 엔진 후보) | 사용자(채팅): 외부 API 가능 여부 → 비용·부하·시간 비교 → "더 나은 거 없다면 groq". 로컬 워커(faster-whisper)는 만들지 않았다. 녹음 중 실행은 아직 허용하지 않는다(D-059 예외는 Google만) |
| P-021 | 구현(D-061, §8.5·§8.6) | 전사 작업을 엔진별로 나눴다(`transcription/providers.py`): Google은 그대로 `_lecturehub\jobs`, Whisper는 `jobs_whisper`, MAI는 `jobs_mai` — 앱의 "이미 전사 중" 판단(`jobs`만 봄)이 다른 엔진 작업에 막히지 않게. `transcribe run --provider whisper`(30분·48 kbps·16 kHz 조각, verbose_json 세그먼트, Whisper가 스스로 무음으로 판정한 구간만 본문에서 빼고 원시 응답은 그대로, 흔한 무음 환각 문구·압축률 2.4 초과는 QA 경고), 15분 넘는 대기(시간·일 오디오 한도)는 `waiting_for_quota`로 멈춤. `lecturehub mai prepare|import|finish|status`(동의는 명령이 묻고 에이전트는 답하지 않음, 조각당 실행 2회 = Transcript 2개, 같은 조각 실행끼리 글자 수 85% 미만이면 조기 종료 의심). 등록(`register_job_transcript`)은 엔진·역할을 작업에서 가져온다(whisper=reference, mai=content), 녹음본 복사본으로 돌린 작업은 sha256으로 원본 MediaAsset을 찾는다. `lecture sync-jobs`는 세 폴더를 모두 본다. 같은 녹음을 같은 엔진으로 두 번 보내지 않는다(`--again`으로만). MAI 파서는 K1 한 줄 형식(`12:34 [S1] 본문`)도 읽는다(실제 전사 117개 재파싱 변경 0) | `tests/test_whisper_groq.py`, `tests/test_mai.py`, `.claude/skills/mai-transcribe/SKILL.md` |
| D-062 | 사용자 결정(2026-09-29) | **원격 전사 동의를 모든 과목에 미리 준다**: Google(gemini_transcribe)·Groq(whisper_groq)·MAI(mai_playground) 세 제공자에 대해 이름 있는 모든 과목(수업 외 항목 포함)을 동의한 것으로 본다. `consent.json`의 제공자별 `"*"` 항목(authority confirmed_by_user, granted_by user_chat, scope all_named_courses)으로 기록하고, 과목별 항목이 있으면 그것이 우선한다. **과목 미지정 녹음은 예외**로 계속 그 녹음마다 묻는다(D-052 유지, 실수로 켠 개인 녹음 보호 — 사용자가 원하면 바꾼다). 과제 도우미(`claude_assignment`)는 이 결정의 범위가 아니다 | 사용자(채팅): "그냥 무조건 동의로 해". 명령 `transcribe consent grant-all --by user_…`(에이전트 이름으로는 거부) |
| D-063 | 사용자 결정(2026-09-29) | **녹음 중에도 Whisper(Groq)를 보낸다**(AGENTS 규칙 7의 원격 예외를 Google(D-059)에서 Groq까지 넓힘). 다른 녹음이 돌고 있으면 `transcribe run --provider whisper`가 거절하지 않고 스스로 BELOW_NORMAL로 낮추고 ffmpeg를 1스레드로 돌린다. 한도 대기 작업 재개도 녹음 중에 한다. 같은 녹음을 녹음하는 동안 조각마다 보내는 live 방식(D-059 같은)은 아직 없다(끝난 녹음만) | 사용자(채팅): 녹음 중 Whisper 보낼까 → "ㅇㅇ" |
| D-064 | 사용자 결정(2026-09-29) | **MAI는 조각당 1회**(§8.6a "조각당 2회" 대체). 근거 L-006: 9/28 그지계 3조각 모두 2회 결과가 바이트 동일. 조기 종료는 실행끼리 비교 대신 같은 녹음의 Google·Whisper 결과와 조각 창별 한글 음절 수를 비교해 85% 미만이면 `coverage` 경고 | 사용자(채팅): "ㅇㅋ". `presets/mai_playground.yaml` runs_per_chunk default 1 |
