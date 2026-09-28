# B-1 코어 사용법

실행 위치는 `C:\dev\lh-b`, Python은 `.venv\Scripts\python.exe`다.
DB는 학기 루트의 `_lecturehub\lecturehub.sqlite`에 생성한다.

```text
.venv\Scripts\python.exe -m lecturehub db init --root "C:\경로\학기 자료 (26-2)"
.venv\Scripts\python.exe -m lecturehub parse "C:\경로\전사본.txt"
```

`parse`는 엔진, 세그먼트 수, 첫/마지막 세그먼트의 **시작 시각**을 출력한다.
마지막 시작 시각은 전체 녹음 길이나 전사 종료 시각이 아니다.
엔진은 파일 내용의 형식으로 판별하며, 애매한 형식은 `unknown`과 확인 안내를 반환한다.
파일명 꼬리표만으로 엔진을 확정하지 않는다.

## 다른 트랙에서 쓰는 API

```python
from contextlib import closing

from lecturehub.core.db import connect, init_db
from lecturehub.core.events import EventStore
from lecturehub.core.ids import new_ulid
from lecturehub.core.paths import database_path
from lecturehub.parsers import parse_file, parse_files

db_path = database_path(semester_root)
init_db(db_path)  # 디렉터리 생성 + 연결 설정 + 마이그레이션 + 연결 종료
with closing(connect(db_path)) as connection:
    with connection:
        # 도메인 상태 변경과 이벤트를 같은 트랜잭션에 넣는다.
        EventStore(connection).append(
            "TRANSCRIPTION_QUEUED", "Transcript", new_ulid(), {"state": "queued"}
        )

result = parse_file(transcript_path)
print(result.engine)
for segment in result.segments:
    # start_ms, end_ms, speaker, text
    pass

results = parse_files(paths)  # 같은 sha256의 파일은 첫 경로만 유지하고 경고
```

- `EventStore.append(...)`와 `events.append(connection, ...)`는 ULID를 반환한다. 자체 commit하지 않는다.
- `db.migrate(connection)`는 이번에 적용한 버전 번호 목록을 반환한다. 적용 완료된 마이그레이션은 반복하지 않는다.
- DB 테이블명은 정본의 `Course`, `Transcript`, `Event` 등 PascalCase를 따른다.
- 목록·객체는 JSON 문자열로 저장한다. 시각은 정수 ms다.
- `timeutil.parse_timestamp(text)`, `format_timestamp(ms)`, `add_chunk_offset(ms, offset_ms)`를 공용으로 사용한다.
- `add_chunk_offset`에는 `ChunkPlan`에 기록한 실제 `start_ms`를 넣는다. 조각 번호로 경계를 추정하지 않는다.
- 원시 파일에 종료 시각이 없으면 파서는 `end_ms=None`을 유지한다.
- `read_text_any(path)`는 BOM을 처리하고 줄바꿈을 LF로 정규화한다. cp949 의심 입력은 `EncodingSuspectError`로 거부한다.
- DB 연결은 `connect()`를 통해 열어 foreign keys 등 연결별 설정을 적용한다.

## v0 이후 스키마 변경

B-001~004는 사용자 승인으로 결정되었고, B-2의 추가 마이그레이션 `0002`에 반영했다.
Bookmark/AlignmentAnchor 참조, 모든 행의 ULID, QuizItem 외부 지식 블록, ChunkRun 시각 NULL 의미는
`docs/runbooks/core_b2.md`의 스키마 설명을 따른다. `0001`과 기존 데이터는 보존한다.
공통 `confirmed_by` 등 승인 범위를 벗어난 메타데이터 컬럼은 추가하지 않았다.
다른 트랙은 필요한 변경을 B 트랙에 요청하고, 이후 스키마도 추가 마이그레이션으로 확장한다.
