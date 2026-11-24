# AGENTS.md — Lecture Hub 작업 규칙 (Codex · Claude 공통)

## 0. 먼저 읽을 것
- **정본 명세: `docs/Lecture_Hub_Plan.md`** — 요구사항·데이터 모델·테스트 ID·결정 기록이 전부 여기 있다.
- `docs/reference/`는 근거 확인용이다. 정본과 다르면 정본을 따른다.
- 명세의 `[미정]` 항목은 **임의로 확정하지 않는다.** 제안은 `docs/DECISIONS.md`에 "제안" 상태로 남긴다.

## 1. 트랙과 모듈 소유권 (자기 트랙 모듈만 수정)

| 트랙 | 모듈 | 비고 |
|---|---|---|
| A 녹음기 | `src/lecturehub/recorder/` | |
| B 코어·UI | `src/lecturehub/{core,parsers,index,ui,ai,mcp}/`(`mcp`: AI 앱 연결, `-m lecturehub.mcp`·`lecturehub mcp serve\|config`), `src/lecturehub/cli.py`, `pyproject.toml`의 공통 의존성, `src/lecturehub/core/migrations/` | **DB 스키마 소유** |
| C 전사 | `src/lecturehub/transcription/`, `presets/` | D3부터 Claude 소유(재검토 관문 후) |
| D 학습 | `src/lecturehub/study/` | |
| E 통합 | `src/lecturehub/{materials,canonical}/` | |
| F 그스룸 예약 | `src/lecturehub/booking/` | Claude 소유(P-019). DB 안 씀, `_lecturehub\gsr\`만. 화면 연결(`ui/`의 `room*`·`openRoom`)은 사용자 지시로 같이 작업 |

- 다른 트랙 모듈이 필요하면 **import만** 하고, 수정이 필요하면 보고서에 요청으로 적는다.
- 의존성은 `pyproject.toml`의 **자기 트랙 optional 그룹**에만 추가한다.
- DB 스키마 변경은 B만 한다. 다른 트랙은 필요한 컬럼·테이블을 보고서에 요청한다. 스키마는 **추가만 하는 마이그레이션**으로 바꾼다.
- 각 트랙 CLI는 자기 패키지의 `cli.py`에 `register(app: typer.Typer)`로 붙인다.

## 2. 절대 규칙
1. **실제 강의 데이터 폴더(`C:\Users\JH\Documents\대학\26-2\`)는 읽기 전용.** 쓰기는 그 안의 `_lecturehub\` 폴더에만 한다. 파일 이동·이름 변경·삭제는 금지(Ingest의 사용자 확인 흐름 제외). 예외(D-055, 사용자 결정 2026-09-29): 회차에 연결된 앱 녹음(MP3/M4A)을 `녹음본\<과목>\yy.M.d 과목.mp3`로 **새 파일 추가만** 한다(덮어쓰기·이동·삭제 금지, sha256 확인, `index/archive_copy.py`). 예외(D-066, 사용자 결정 2026-10-01): 과목 폴더 안의 자료는 **사용자가 확인한 목록대로**(또는 앱에서 사용자가 한 건씩 고를 때) 같은 과목 폴더 안의 분류 폴더(`강의자료·실습자료·과제·정리본·참고자료·교재`)로 옮길 수 있다 — `index/organize.py`만 쓴다(이름 바꾸기 방식, 덮어쓰기·삭제 없음, MoveLog 기록, 되돌리기 가능). 전사 원본·녹음 파일, `녹음본\`, `전사본\`은 옮기지 않는다. 예외(D-067, 사용자 결정 2026-10-11): eTL에 올라온 과목 자료를 사용자가 앱에서 누를 때 과목 폴더에 **새 파일로 추가만** 한다 — `index/etl_files.py`만 쓴다(다운로드 폴더에 있으면 옮기고, 없으면 받는다. 덮어쓰기·삭제 없음, 크기 확인, 이름이 같고 크기가 다른 파일은 사용자가 정함).
2. **원본 녹음과 원시 전사본은 절대 수정하지 않는다.** 가공은 파생본으로만 한다.
3. **실제 녹음·전사 전문·강의자료·기출을 저장소에 커밋하지 않는다.** 테스트는 합성 픽스처나 짧은 합성 텍스트만 쓴다.
4. 시간은 **정수 ms**로 저장한다. 표시는 **floor**(반올림 금지).
5. Event 테이블은 append-only(수정·삭제 금지).
6. 외부 API로 녹음을 보내기 전에 **제공자·과목별 동의(ProviderConsent)**를 확인한다.
7. **녹음 중에는 PC 안에서 도는 무거운 작업(Whisper·PowerPoint 변환·대량 색인·로컬 LLM)을 돌리지 않는다.** 개발용 전체 테스트는 낮은 우선순위(BelowNormal)로 허용한다(사용자 결정 2026-09-29). 녹음 중인 마이크·PC 소리 장치를 여는 실제 캡처 시험은 녹음 중에 하지 않는다. 예외(D-059, 사용자 결정 2026-09-29): 동의한 과목의 **원격 전사(Google)** 는 녹음 중에도 20분 조각이 찰 때마다 보낼 수 있다 — 낮은 우선순위(BELOW_NORMAL)·ffmpeg 1스레드로 돌고, 녹음기에 압력(대기열·누락·캡처 경고)이 보이면 자동으로 멈춘다(`transcription/live.py`). 예외(D-063, 사용자 결정 2026-09-29): 동의한 과목의 **Whisper(Groq) 원격 전사**도 녹음 중에 보낼 수 있다 — **이미 끝난 녹음**만 보내고(지금 녹음 중인 그 녹음은 아님), 낮은 우선순위(BELOW_NORMAL)·ffmpeg 1스레드로 돈다(`transcribe run --provider whisper`). Google의 녹음 중 전사처럼 녹음기 압력을 보고 자동으로 멈추는 장치는 없다. **로컬 Whisper는 계속 금지.**
8. AI 산출물 정직성
   - 인용은 원문 그대로 둔다.
   - 근거(인용 ID) 없는 산출물은 버린다.
   - 외부 지식은 표시하고 확신도를 붙인다(명세 §8.18).
   - 확률은 구간 + 추정 + 근거 + 확신도로 표시한다(명세 §8.14C).

## 3. Windows · 한글 환경
- 저장소는 ASCII 경로(`C:\dev\lecture-hub`)에 둔다. 데이터 경로는 한글이다. **코드와 테스트는 한글·공백·괄호 경로를 반드시 처리한다.**
- 실행은 venv 파이썬으로 직접 한다: `.venv\Scripts\python.exe -m pytest`, `.venv\Scripts\python.exe -m lecturehub ...`. `uv run`은 쓰지 않는다(한글 경로 트램폴린 오류 이력).
- 새 스크립트의 콘솔 출력은 UTF-8로 재설정한다(`cli.main()` 참고).
- 텍스트 파일 쓰기는 UTF-8로 한다(기존 도구 호환이 필요할 때만 BOM). 읽기는 BOM 유무와 CRLF/LF를 모두 허용한다. cp949로 깨진 파일은 명확한 오류를 낸다.
- PowerShell 스크립트를 새로 만들지 않는다.

## 4. 작업 방식
- 테스트 먼저 또는 함께 작성한다. 명세의 테스트 ID(예: `TIME-001`)를 테스트 이름이나 docstring에 넣는다.
- 완료 선언 전에 `.venv\Scripts\python.exe -m pytest -q`를 실행하고 결과를 보고서에 붙인다. **실패가 있으면 완료가 아니다.**
- 커밋은 작은 단위로 한다. 메시지는 `트랙: 내용`(예: `B: add time utils (TIME-001~003)`).

## 5. 작업 끝 보고 형식
```
## 한 일
## 테스트 결과 (pytest 출력 요약)
## 명세와 다르게 한 것 / 이유
## 다른 트랙에 요청할 것 (스키마·의존성 등)
## DECISIONS.md에 남긴 제안
## 사용자가 확인해야 할 것
```
