---
name: mai-transcribe
description: Lecture Hub MAI 전사 보조. `lecturehub mai prepare`가 만든 manifest의 30분 조각을 사용자 Chrome(Claude in Chrome)으로 MAI playground(MAI-Transcribe-2, Verbatim)에 올리고, 결과를 mai_<tag>_<NN>_r<run>.txt로 내려받은 뒤 `lecturehub mai import`로 가져온다. 트리거 — "/mai-transcribe", "MAI 돌려줘", "MAI 보강", "mai 작업 <job_id>".
argument-hint: "[MAI 작업 id 또는 manifest.json 경로] (없으면 대기 중인 작업을 찾음)"
---

# /mai-transcribe — MAI playground 전사 (명세 §8.5, §8.6, §8.6a)

> **2026-11-06부터 앱의 [MAI 실행]은 이 스킬 대신 Aside로 직접 올린다**(`lecturehub mai run <job>`, P-042). 이 스킬은 Aside CLI가 없거나 `LECTUREHUB_MAI_BROWSER=chrome`일 때, 또는 사용자가 Chrome으로 하라고 할 때만 쓴다. Claude가 손으로 돌릴 때도 Aside가 있으면 `mai run`을 먼저 쓴다. 페이지 쪽 코드는 `src/lecturehub/transcription/assets/mai_aside.js`에 따로 있다(이 폴더의 `mai_helper.js`와 같은 판정) — 화면이 바뀌면 둘 다 고친다.

앱(파이썬)이 **조각·동의·가져오기·QA·완료 판정**을 하고, 이 스킬은 **브라우저 업로드와 결과 저장만** 한다.
완료는 앱이 결과 파일과 QA로 판정한다(AGENT-003). "다 됐다"고 말하기 전에 반드시 `mai import` 출력으로 확인한다.

```
PY   = C:\dev\lecture-hub\.venv\Scripts\python.exe   (stable로 열렸으면 그 저장소의 .venv)
ROOT = C:\Users\JH\Documents\대학\26-2
%PY% -m lecturehub mai <prepare|import|finish|status> ... --root "%ROOT%"
```

## 지킬 것 (먼저 읽기)
1. **동의는 사용자만 한다.** `mai prepare`의 동의 질문에 대신 답하지 않는다(입력 파이프·`y` 전달 금지).
   사용자가 이름 있는 모든 과목에 미리 동의해 두었다(D-062, `consent.json`의 `"*"`) — 그래서 보통은 묻지 않는다.
   과목 미지정 녹음만 그 녹음마다 묻는다. manifest의 `consent.authority`가 `confirmed_by_user` 또는
   `once_for_this_recording`이 아니면 멈춘다.
2. **manifest에 있는 조각 파일만** 올린다. 원본 녹음·다른 파일은 올리지 않는다.
3. 로그인은 **사용자 Chrome에 저장된 세션만** 쓴다. 비밀번호를 입력하거나 읽지 않는다. 로그인이 필요하면 사용자에게 부탁한다.
4. **녹음 중에도 이 스킬 자체는 가볍다**(브라우저만). 다만 `mai prepare`(ffmpeg)는 녹음 중에 앱이 거절한다.
5. 업로드가 조용히 실패했을 때 전송 자리를 누르면 **마이크 녹음("Start recording")**이 켜진다(9/28). 전송 전 확인 절차(아래 3-4)를 건너뛰지 않는다.
6. 결과 텍스트는 **고치지 않고** 그대로 저장한다(원시 전사 불변). 시각 오프셋은 앱이 더한다.
7. 결과 파일 이름은 manifest의 `expected_results` 그대로 쓴다. 같은 이름이 이미 있으면 새로 받지 않는다.
8. 시행착오는 `docs/runbooks/transcription_lessons.md`에 증상/원인/해결/전후 수치로 남긴다.

## 절차

### 1. 작업 확인
- 인자가 없으면 `%ROOT%\_lecturehub\jobs_mai\*\manifest.json` 중 `waiting_agent`인 것을 찾는다.
- 조각당 실행은 **1회**가 기본이다(D-064: 같은 파일은 바이트까지 같은 결과). 조기 종료는 앱이 Google·Whisper 결과와 비교해 잡는다.
- `mai status <job>`으로 남은 조각×실행을 본다. `done_runs`에 있는 것은 건너뛴다.
- 동의 확인(규칙 1). 조각 파일이 모두 있고 10 MB 이하인지 본다.

### 2. 브라우저 준비
- `tabs_context_mcp`(createIfEmpty) → 그 탭에서 `https://playground.microsoft.ai/chat?model=mai-transcribe-2` 열기, 3초 대기.
- JS로 확인(한 번에): `document.visibilityState`, `window.outerWidth`, `Log in` 버튼 유무.
  - `visibilityState`가 `hidden`이면 **먼저 스스로 되살린다**: `%PY% -m lecturehub mai window` (최소화된 MAI 창을 포커스를 뺏지 않고
    다른 창 뒤에 다시 띄운다, L-013) → 2초 뒤 다시 확인. 그래도 `hidden`이면 멈추고 부탁한다: `outerWidth == 0`이면 **창이 최소화**된 것 →
    "작업표시줄에서 그 Chrome 창을 복원해 주세요". 그 밖이면 "Claude 탭 그룹 창을 앞으로". 숨은 탭에 넣으면 "Couldn't read this audio"가 나거나 **칩 없이 조용히 실패**한다(L-004, L-005).
  - 이 PC는 Chrome 정책 `WindowOcclusionEnabled=0`(HKCU, 사용자가 2026-09-29 설정)이라 **다른 창에 가려져도 `visible`**이다. 최소화는 여전히 안 된다.
  - `Log in`이 보이면 사용자에게 로그인을 부탁한다(비밀번호 입력 금지). Chrome을 재시작하면 로그인이 풀린다.
  - 설치한 **MAI 앱 창(PWA)은 쓰지 않는다** — Claude in Chrome은 자기 탭 그룹 밖을 다룰 수 없다. 앱 창이 탭 그룹 창을 덮으면 숨김이 될 수 있다.
- `mai_helper.js`(이 폴더)를 `javascript_tool`로 한 번 넣는다(`window.__mai`). 같은 탭에서는 새 대화로 넘어가도 남아 있다.
- 모드 라디오 `verbatim`이 checked인지 본다(Clean은 말을 다듬는다 — 쓰지 않는다).

### 3. 조각마다 (조각 i, 실행 r) — 조각당 약 20~25초
1. 새 대화: `window.__mai.newChat()` → **3초 대기** → `find "hidden file input accepting .mp3,.wav"`로 ref를 **새로** 얻는다.
2. `file_upload(ref, [조각 경로])` → 2초 대기. 파일 입력·`Attach audio` 버튼은 **클릭하지 않는다**(OS 파일 창).
3. `window.__mai.submit('<chunk_NN.mp3>')`: 칩(`chunk_NN.mp3`)과 `aria-label="Submit audio"` 버튼이 **둘 다** 있을 때만 누른다.
   파일이 없으면 그 자리 버튼은 `Start recording`(마이크)이다. `ok:false`면 전송하지 않고 1로 돌아간다(최대 2번).
4. `await window.__mai.wait(38000)` → `{blocks, s}`이면 `window.__mai.save('<expected_results[r-1]>')`.
   - `{err:'refused'}`: "The transcription service refused this request … configuration problem on our side". **60초 쉬고 새 대화에서 1번만** 다시.
     거절마다 `mai reject <job> --chunk <N>`으로 기록한다(앱의 MAI 사용량 표시에 나온다). 두 번 연속이면 멈춘다. 2026-09-29에는 8번 중 2번 거절, 60초 뒤 재시도는 모두 성공.
   - `{timeout}`: 스크린샷 1장으로 상태를 본다(결과가 아직이면 `wait`를 한 번 더).
5. 다음 조각 전 **20초 간격**을 둔다(연속 전송이 거절을 부르는 것으로 보임, 추정).
6. **첫 실행 때만**: Chrome이 "이 사이트에서 여러 파일을 다운로드하려고 합니다"를 묻는다 → 사용자에게 **허용**을 부탁한다.
   허용은 playground.microsoft.ai에 저장되어 다음부터는 묻지 않는다(허용 전 파일은 대기했다가 허용 순간 한꺼번에 받아짐).

토큰 절약(§8.6a): 스크린샷은 처음 상태 확인과 예외(timeout)에만. 나머지는 `__mai` 결과 JSON과 `find`로 본다.

### 4. 가져오기
- `mai import <job>` (다운로드 폴더와 작업의 `inbox`에서 찾음). 출력의 `결과 n/runs`와 QA를 확인한다.
- 모든 실행이 모이면 앱이 `(MAI).txt`, `(MAI 2).txt`를 만든다. 똑같은 실행 결과는 등록 때 하나로 합쳐진다(sha256).
  앱을 다시 켜거나 `lecture sync-jobs`를 돌리면 회차 전사본이 된다.
- 일부 실행만 끝났고 더 돌릴 수 없으면 `mai finish <job> --partial`(사용자에게 먼저 묻는다).
- 다운로드 폴더의 `mai_*.txt`는 지우지 않는다(원본 보존, 사용자 판단).

### 5. 기록
- `transcription_lessons.md`에 이번 실행을 한 줄로: 조각 수, 성공/거절/재시도, 수동 개입, 조각당 시간, QA 경고.

## 화면 구조 메모 (2026-09-29 실전 확인, 바뀌면 고친다)
- 첫 화면: 왼쪽 모델 목록(MAI-Image-2.6 / **MAI-Transcribe-2** / MAI-Voice-2 / MAI-Thinking-1), 가운데 입력칸
  "Start recording or attach an audio (.mp3, .wav) to transcribe", 버튼 `Attach audio file (.mp3, .wav)`,
  라디오 `verbatim`/`clean`(sr-only input), 오른쪽 끝 `Start recording`(마이크). 새 대화 버튼 `aria-label="New Transcribe Chat"`.
- 숨은 파일 입력은 하나(`accept=".mp3,.wav"`, `multiple=false`). 파일을 넣으면 칩 `chunk_NN.mp3 ×`가 생기고 오른쪽 버튼이
  `Submit audio`(↗)로 바뀐다.
- 전송 후 URL이 `/chat?rid=<uuid>&model=mai-transcribe-2`가 된다. 결과 카드: 오디오 플레이어("0:00 / 22:04"), 블록마다
  머리글 div(`Speaker N` + 시각 span `M:SS`) + 본문, 접혀 있으면 `Show full transcript · N more` 버튼.
- 22분 조각 결과는 10~21초 만에 나왔다. 같은 파일을 다시 보내면 **바이트까지 같은 결과**(3개 조각 모두, L-006).
