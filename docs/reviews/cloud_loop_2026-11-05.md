# 클라우드 루프 (2026-11-05): Lecture Hub 개선 + 독일어 암기장 통합

사용자 요청(2026-11-05): "녹음앱도 최적화하게 같이 올리자. 독일어 그거랑 통합" → 통합 방식은 사용자가 "암기장을 앱 안에 넣기"로 골랐다.
이 세션에는 저장소 두 개가 있다: `lecture-hub`(이 저장소, 브랜치 `cloud-loop`)와 `german-memorizer`(독일어 암기장, Claude 아티팩트 원본).

## 먼저 읽을 것
1. `AGENTS.md`(정본 작업 규칙), `CLAUDE.md`. 여기 적힌 절대 규칙이 이 문서보다 우선이다.
2. `docs/DECISIONS.md`, `docs/README.md`, `src/lecturehub/ui/`(pywebview 화면: `ui/app.py`, `ui/backend.py`, `ui/web/`).
3. `german-memorizer`의 `CLAUDE.md`(기록 보존 규칙), `build.py`, `engine.js`의 상태·동기화 부분(`LS`, `merge()`, `initRemote()`).

## 목표와 종료
- A. **암기장 통합** — 아래 "통합 합격 조건"을 모두 만족한다.
- B. **앱 개선** — `docs/reviews/cloud_rubric_2026-11-05.md`(10/02 고정 기준표 그대로)로 새 평가자가 채점해 90점 초과를 서로 다른 평가자 두 명이 확인.
- A를 먼저 끝내고, 그다음 B 라운드를 돈다. 최대 5라운드. 끝나면 `docs/reviews/cloud_loop_REPORT.md`를 쓴다.

## 통합 설계 (지켜야 할 제약)
- **AGENTS 규칙 3: 교재 문장이 든 암기장 데이터(`data.js`)와 빌드 결과를 lecture-hub 저장소에 커밋하지 않는다.** 앱은 저장소 밖 파일을 연다: 사용자가 지정한 암기장 HTML(예: `C:\dev\german-memorizer\local.html`) 경로를 `_lecturehub` 설정에 저장하고, 과목(독일어)에 연결한다. 테스트는 짧은 합성 암기장 페이지를 쓴다.
- 앱은 `webview.start(private_mode=True)`라서 페이지의 `localStorage`가 앱을 끄면 사라진다. 암기장 기록은 백엔드 API로 `_lecturehub` 아래 JSON 파일에 저장·불러온다. 원자적 쓰기(임시 파일 → 교체), 이전 판 하나 보관.
- 암기장 쪽에는 **저장소 어댑터만 추가**한다: `window.pywebview.api`(또는 앱이 주입한 함수)가 있으면 그걸로, 없으면 지금처럼 `localStorage` + 아티팩트 db. 기존 카드 id, 저장 키 `dmem-v1`, 형식 `v:1`, `merge()` 규칙은 바꾸지 않는다.
- 폰(아티팩트)과 앱 사이에 기록을 옮길 수 있게 암기장에 **기록 내보내기/가져오기**(JSON 복사·붙여넣기 또는 파일)를 넣는다. 가져오기는 `merge()`로 합친다(덮어쓰기 아님).
- german-memorizer 수정은 `integrate` 브랜치에만 push한다. 그 저장소의 `loop` 브랜치는 다른 클라우드 세션이 지금 고치고 있으니 건드리지 않는다. 변경은 작고 덧붙이는 식으로(나중에 loop와 합치기 쉽게).
- 원본 아티팩트 https://claude.ai/artifact/HyFxxeiCU4qPYjjhJgqKrU 에는 publish하지 않는다.
- `ui/app.py`, `ui/backend.py`는 `lecturehub.index`를 import하지 않는다(기존 규칙).

### 통합 합격 조건
1. 앱에서 독일어 과목(또는 왼쪽 레일의 진입점)으로 암기장을 열 수 있다. 경로 미지정·파일 없음이면 무엇을 하면 되는지 알려 준다.
2. 앱 안에서 푼 기록이 앱을 껐다 켜도 남는다(백엔드 JSON). 자동 테스트로 확인.
3. 내보내기 → 가져오기로 기록이 합쳐진다(테스트: 두 기록을 합쳐 최신 값이 남는다).
4. 아티팩트(앱 밖)에서 암기장이 이전과 똑같이 동작한다: `node --check`, `python build.py`, 헤드리스 390px 한 판 완주, 콘솔 오류 없음.
5. 전체 pytest 통과(리눅스에서 돌 수 없는 Windows 전용 테스트는 이유와 함께 목록으로).

## B 라운드 (앱 개선)
1. **평가**: 새 서브에이전트에게 기준표, 저장소, 실행 방법만 준다(이전 점수·수정 목록 금지). 리눅스라 실제 녹음 장치·pywebview 창은 못 띄운다 → `ui/web`를 헤드리스 chromium에 띄우고 `window.pywebview.api`를 합성 루트를 쓰는 실제 `backend`(또는 가짜)로 연결해 화면을 돌린다. 직접 확인 못 한 것은 기준표 규칙 3대로 "확인 못 함"(감점 없음). 결과 `docs/reviews/cloud_rNN_score.md`.
2. **수정 계획**: 맞는 지적만 고른다. 틀린 지적·사용자가 이미 정한 것은 `cloud_rNN_rejected.md`에 이유와 함께.
3. **수정**: 테스트와 함께. 커밋 메시지 `트랙: 내용`.
4. **점검**: 전체 pytest, ruff(있으면), 화면 헤드리스 확인.
5. **기록**: `cloud_rNN_changes.md`, commit, `cloud-loop` 브랜치에 push.

## 하지 말 것
- `main` 브랜치에 push 금지. 합치기와 stable 갱신은 사용자 PC의 병합 세션만 한다.
- `AGENTS.md` 수정 금지(규칙 변경은 사용자 승인 필요). 제안은 REPORT에.
- 실제 강의 데이터·녹음·전사·강의자료를 만들거나 커밋하지 않는다. 합성 픽스처만.
- 콘솔 "수업 녹음" 바로가기 동작 변경 금지. 녹음 안전 규칙(녹음 중 무거운 작업 금지, 동의 확인, 버리기는 휴지통)을 약하게 하지 않는다.
- 새 PowerShell 스크립트 금지. 외부 전송(이메일·eTL 등) 금지.

## REPORT 형식 (`docs/reviews/cloud_loop_REPORT.md`)
1. 결론 한 줄: 통합 합격 여부, 최종 점수(평가자 2명), 몇 라운드.
2. 라운드별 점수 표.
3. 바꾼 것(사용자 눈에 보이는 것 위주), 커밋 목록.
4. 사용자가 PC에서 할 일: 브랜치 합치기(병합 세션에 맡김), 암기장 경로 지정, Windows에서만 확인할 것.
5. 일부러 안 바꾼 것과 이유, 사용자가 정할 것.
