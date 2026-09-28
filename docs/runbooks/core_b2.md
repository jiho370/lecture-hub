# B-2 색인·검색·현황판 사용법

실행 위치는 `C:\dev\lh-b`이며 `.venv\Scripts\python.exe`를 직접 사용한다.
화면 조작, 외부 전사 API 호출, 파일 이동·이름 변경은 수행하지 않는다.

## 명령

```text
.venv\Scripts\python.exe -m lecturehub index "C:\학기 루트"
.venv\Scripts\python.exe -m lecturehub index "C:\학기 루트" --ffprobe "C:\도구\ffprobe.exe" --json
.venv\Scripts\python.exe -m lecturehub search "부력" --root "C:\학기 루트"
.venv\Scripts\python.exe -m lecturehub search "정수압" --root "C:\학기 루트" --json
.venv\Scripts\python.exe -m lecturehub status --root "C:\학기 루트" --as-of 2026-09-28 --html
.venv\Scripts\python.exe -m lecturehub status --root "C:\학기 루트" --backlog
```

`search`와 `status`의 루트는 `--root`, 환경변수 `LECTUREHUB_ROOT`, 현재 폴더 순으로 선택한다.
`status --from YYYY-MM-DD`로 시간표 기반 누락 확인 시작일을 지정할 수 있다.
HTML은 학기 루트의 `_lecturehub/status.html`에만 쓴다.
검색과 현황 명령은 DB가 없으면 색인을 먼저 실행하라는 안내를 표시한다.

## 스키마 0003과 사용자 확인 자료 재판정

0003은 사용자 승인 B-005에 따라 `Transcript.media_id`의 NOT NULL만 해제하는
데이터 보존 재구성이다. 기존 0001·0002는 변경하지 않는다. 기존 파일 DB는 적용 전에
`_lecturehub/backup/`에 SQLite backup API로 자동 백업한다. FK OFF는 트랜잭션 밖에서
실행하며 자식 행, 기존 원시 값, 인덱스·불변 트리거를 검증하고 커밋한다. 실패하면 전체
롤백하며 백업은 남는다. 종료 시 FK ON으로 되돌린다.

`no_media`는 `media_id IS NULL`에서 계산되는 읽기 전용 0/1 컬럼이다. INSERT 시에는
`media_id=NULL`을 넣고 `no_media`는 생략한다. `CHECK(media_id IS NOT NULL OR no_media=1)`도
명시한다. 이 플래그는 **등록된 원음 연결 없음**이며 실제 오디오 파일 부재를 뜻하지 않는다.
신규 무음원 전사는 사용자 확인 문서·이동 기록 또는 해당 Lecture의 기존 확인 Evidence로
강의 연결을 검증한 경우에만 등록한다. 검색 결과 JSON에 `no_media`가 포함되고 텍스트에도 표시한다.
기존 전사의 원시 값·media 연결을 UPDATE하는 것은 계속 차단한다.

`녹음본/_이동기록.csv`와 `강의자료_매칭.md` 근거에는 파일 해시·행 번호·해당 기록과
`decided_by=user`를 보존한다. 클로바 머리말 날짜와 파일명 날짜가 충돌하면 보류한다.
다글로·윈도우 녹음기라는 출처만으로 물리적 기기 종류를 추측하지 않는다.

적용·실데이터 전후 수치와 남은 파일은 `docs/runbooks/core_b2_followup.md`에 기록했다.

## 일정 예외 입력

```text
.venv\Scripts\python.exe -m lecturehub schedule except add --root "C:\학기 루트" --date 2026-09-24 --all-courses --kind 휴강 --note "사용자 확인: 추석 연휴 전 과목 휴강"
.venv\Scripts\python.exe -m lecturehub schedule except add --root "C:\학기 루트" --from 2026-09-30 --until 2026-12-21 --weekday 수 --course 그지계 --kind 대체 --note "사용자 확인: 학기 종료일까지 수요일 수업을 과제로 대체"
```

한 날짜에는 `--date`, 반복에는 `--from`, `--until`, `--weekday`를 함께 준다.
범위 양 끝 날짜를 포함하며 종료일을 생략해 추측하지 않는다. 과목 ID·폴더·코드·약어를
`--course`로 지정하거나 `--all-courses`를 사용한다. 보강·시간변경의 `--note`에는
`HH:MM-HH:MM`을 넣는다. 저장은 ScheduleException, 사용자 Evidence, Event가 함께 이루어지며
동일 입력은 중복 등록하지 않는다. 전 과목 휴강이 다른 과목별 예외보다 우선한다.

## 스키마 0002

기존 0001은 수정하지 않았다. `db init`과 `index`는 순차 마이그레이션을 적용한다.
0002는 기존 테이블·컬럼·복합키와 데이터를 보존하며 다음을 추가한다.

- ID가 없던 모든 도메인 테이블과 `schema_version`에 ULID `id`를 추가하고 기존 행을 백필한다.
  기존 `id` 값은 보존한다. 새 행을 INSERT할 때는 모든 트랙에서 `new_ulid()`를 명시적으로 넣는 방식을 권장한다.
  자동 ID 삽입은 호환용 트리거로도 지원하지만, 그 경우 SQLite `RETURNING`/`lastrowid`에 의존하지 않는다.
- `Bookmark`: `lecture_id`, `media_id`, `offset_ms`. 기존 `timestamp`는 호환용으로 보존한다.
- `AlignmentAnchor`: `start_ms`, `end_ms`, `transcript_id`, `seq`, `page`, `artifact_id`, `artifact_anchor`.
  기존 `lecture_id`, `material_id`, `provenance`와 함께 쓴다. `artifact_anchor`는 `#secN` 형식이다.
  구형 시간·쪽 컬럼은 호환용이며, 기존의 연결을 알 수 없는 행에 관계를 추측해 채우지 않는다.
- `QuizItem.external_blocks`: 기본값 `[]`인 JSON 배열.
  항목은 `text`, `confidence`(high/mid/low), `source_kind`(general/textbook/web), 선택 `source_ref`다.
- ChunkRun `started_at=NULL`은 미시작, `ended_at=NULL`은 진행 중 또는 미완료다.
- FTS5 `SearchIndex`: 원시 세그먼트·자료 쪽의 검색 사본이며 `id`는 원본 행의 ULID를 재사용한다.
  SQLite 내부 shadow 테이블은 도메인 엔티티가 아니다.

`core.db.connect()`는 자동 ID 생성용 SQLite 함수를 등록한다.
`Evidence(subject_type, subject_id)`는 해당 테이블 이름과 행의 ULID를 사용한다.
다형적 Evidence 대상 검증은 호출자가 수행한다.
기존 트리거의 원시 텍스트·해시 보호와 Event append-only 규칙은 유지한다.

## 색인의 판정 범위

원본 폴더는 읽기 전용이며 DB는 `_lecturehub/lecturehub.sqlite`에 둔다.
시간표·녹음·전사·자료·노트·기존 매칭표를 읽고, 명확한 관계만 저장한다.
소스 본문은 저장소의 테스트나 보고서로 복사하지 않는다.

- 엔진 꼬리표보다 파일 내용의 포맷 판별을 우선한다. 바이트가 같은 파일은 중복으로 처리한다.
- 같은 날의 `1`과 `1교시 축산`은 서로 다른 구간일 수 있으므로 이름을 보존하여 구분한다.
- ffprobe로 길이·코덱·샘플레이트·채널을 측정한다. 실패하면 가짜 메타데이터로 대체하지 않는다.
- 필수 녹음 메타데이터가 불명확하면 `IngestItem`에 보류 사유를 남긴다.
  전사는 원음 연결이 없어도 위의 0003 사용자 확인 조건을 충족하면 등록한다.
- `Material.page_count=0`은 쪽 수 **미추출**을 뜻한다. 빈 문서라고 판단한 값이 아니다.
  E 트랙이 실제 쪽 수와 `MaterialPage`를 채우면 검색에 자동 반영된다.
- 자료 매칭은 실제 파일을 유일하게 식별하고 쪽 범위가 명시된 경우만 `decided_by=user`로 시드한다.
  자료명만 있거나 여러 파일이 같은 이름에 대응하면 임의 쪽 범위를 만들지 않는다.
- 노트의 정확한 파일명과 `수리학_2강_…html` 같은 축약 참조는 후보가 하나인 경우만 연결한다.
  날짜도 연결 근거로 사용하며, 날짜·참조가 없는 강의 번호만으로 순서를 추측하지 않는다.
- 일정 예외는 날짜가 명시된 `ScheduleException`을 적용한다. 보강·시간변경은 note에
  `HH:MM-HH:MM` 시간이 있어야 한다. 자유 형식의 반복 대체 공지는 자동 확정하지 않는다.

색인 결과의 `matched`는 파일명 또는 명시된 참조를 Lecture에 연결한 수다.
필수 녹음 메타데이터가 불명확해서 등록이 보류되어도 이 수에는 포함될 수 있다.
`indexed`는 이번 실행에서 새로 저장한 수, `duplicate`는 같은 해시가 이미 저장된 수,
`held`는 확인이 필요한 수다. 재실행의 `duplicate`에는 이전 실행의 등록 파일도 포함된다.
보류 사유가 해소되어 등록되면 해당 IngestItem과 Event에도 해결 사실을 남긴다.

## 검색·현황 해석

3글자 이상 질의는 trigram, 1~2글자는 이스케이프한 LIKE로 검색한다.
검색어를 SQL이나 FTS 연산자로 실행하지 않고 문자 그대로 찾는다.
검색 결과에는 과목·날짜·엔진·시각 또는 쪽과 앞뒤 문맥이 포함된다.
`MaterialPage` INSERT/UPDATE/DELETE는 검색 사본에 동기화된다.

현황의 녹음 미확인 날짜는 시간표를 기준으로 한 **확인 후보**다.
등록되지 않은 휴강·대체일, 원음이 없는 전사, 메타데이터 보류 등이 원인일 수 있다.
원음 부재를 사용자가 명시적으로 확인한 강의는 `known_absences`로 따로 표시하여 재확인을
요구하지 않는다. 단순한 `no_media`나 등록 보류만으로 이 상태를 만들지는 않는다.
스캔한 실제 녹음과 부재 선언이 충돌하면 확정하지 않고 경고한다.
학기 시작일을 별도로 지정하지 않으면 가장 이른 등록 강의 날짜부터 확인한다.
따라서 과거 강의가 새로 등록되면 기본 확인 기간이 넓어진다. 전후 비교에는 같은 `--from`과
`--as-of`를 사용한다. 시작일은 미확인·부재 확정 목록에 적용하며 전체 강의 목록은 유지한다.
Google 백로그는 등록된 원본 녹음이 있고 `gemini_transcribe` 전사본이 없는 강의만 포함한다.
색인 보류 파일은 백로그에 포함되지 않을 수 있으므로 색인 결과의 확인 목록도 함께 본다.

테스트 임시 파일은 루트 `.gitignore`의 `/work/` 규칙으로 제외한다.
