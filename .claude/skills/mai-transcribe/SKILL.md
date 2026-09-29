---
name: mai-transcribe
description: Lecture Hub MAI 전사 보조. `lecturehub mai prepare`가 만든 manifest의 30분 조각을 사용자 Chrome(Claude in Chrome)으로 MAI playground(MAI-Transcribe-2, Verbatim)에 올리고, 결과를 mai_<tag>_<NN>_r<run>.txt로 내려받은 뒤 `lecturehub mai import`로 가져온다. 트리거 — "/mai-transcribe", "MAI 돌려줘", "MAI 보강", "mai 작업 <job_id>".
argument-hint: "[MAI 작업 id 또는 manifest.json 경로] (없으면 대기 중인 작업을 찾음)"
---

# /mai-transcribe — MAI playground 전사 (명세 §8.5, §8.6, §8.6a)

앱(파이썬)이 **조각·동의·가져오기·QA·완료 판정**을 하고, 이 스킬은 **브라우저 업로드와 결과 저장만** 한다.
완료는 앱이 결과 파일과 QA로 판정한다(AGENT-003). "다 됐다"고 말하기 전에 반드시 `mai import` 출력으로 확인한다.

```
PY   = C:\dev\lecture-hub\.venv\Scripts\python.exe   (stable로 열렸으면 그 저장소의 .venv)
ROOT = C:\Users\JH\Documents\대학\26-2
%PY% -m lecturehub mai <prepare|import|finish|status> ... --root "%ROOT%"
```

## 지킬 것 (먼저 읽기)
1. **동의는 사용자만 한다.** `mai prepare`의 동의 질문에 대신 답하지 않는다(입력 파이프·`y` 전달 금지).
   manifest의 `consent.authority`가 `confirmed_by_user` 또는 `once_for_this_recording`이 아니면 멈춘다.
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
- `mai status <job>`으로 남은 조각×실행을 본다. `done_runs`에 있는 것은 건너뛴다.
- 동의 확인(규칙 1). 조각 파일이 모두 있고 10 MB 이하인지 본다.

### 2. 브라우저 준비
- `tabs_context_mcp` → 새 탭에서 `https://playground.microsoft.ai` 열기.
- JS로 확인: `document.visibilityState`가 `"visible"`이 아니면 **멈추고** 사용자에게
  "Claude 탭 그룹 창을 앞으로 가져와 주세요(최소화하지 말 것)"라고 부탁한다. 탭이 뒤에 있으면 MAI가 "Couldn't read this audio"를 낸다.
- 오른쪽 아래 `Log in` 버튼이 보이면 로그인 없이 되는지 첫 조각에서 확인하고, 막히면 사용자에게 로그인을 부탁한다.
- 왼쪽에서 **MAI-Transcribe-2**, 모드는 **Verbatim**(`radio "verbatim"`)인지 확인한다(Clean은 말을 다듬는다 — 쓰지 않는다).

### 3. 조각마다 (조각 i, 실행 r)
1. 새 전사 대화: `New Transcribe Chat` 버튼 → **3초 기다린 뒤** 파일 입력을 새로 찾는다(이전 입력 참조 재사용 금지).
2. 파일 입력: `input[type=file][accept*=".mp3"]`(숨김). `find`/`read_page`로 ref를 얻어 `file_upload`에 조각 경로를 넣는다.
   파일 입력이나 `Attach audio` 버튼을 **클릭하지 않는다**(OS 파일 창이 열린다).
3. 확인(확대 캡처 1장): 입력칸에 `<조각 파일명>.mp3 ×` 칩이 있고, 오른쪽 버튼이 전송 화살표(↗)로 바뀌었는지.
   칩이 없으면 전송하지 않고 2로 돌아간다(최대 2번). 세 번째도 실패하면 멈추고 기록한다.
4. 전송 버튼 클릭 → 시각 기록.
5. 결과 기다리기: **짧은 JS 폴링**(한 번에 40초 미만, 45초 CDP 제한). 전사 본문이 나타나고 더 늘지 않으면(10초 간격 두 번 같음) 끝.
   "Couldn't read this audio"가 보이면 탭 가시성부터 다시 확인한다.
6. 추출·저장: 결과 본문을 JS로 모아 `MM:SS` 시각 줄과 `[S1]` 화자 줄을 **화면 순서 그대로** 텍스트로 만든다.
   Blob을 만들어 `<a download="<expected_results[r-1]>">`로 내려받는다(클립보드는 포커스 문제로 쓰지 않는다).
   Chrome이 "여러 파일 다운로드 허용"을 물으면 사용자에게 허용을 부탁한다.
7. 조각당 걸린 시간·재시도·특이사항을 메모해 둔다(개선 지표: 조각당 시간, 수동 개입 수).

토큰 절약(§8.6a): 매번 전체 스크린샷을 찍지 않는다. 확인 지점(칩·전송 버튼·결과 끝)만 확대 캡처하고, 나머지는 JS/`find`로 본다.

### 4. 가져오기
- `mai import <job>` (다운로드 폴더와 작업의 `inbox`에서 찾음). 출력의 `결과 n/runs`와 QA를 확인한다.
- 모든 실행이 모이면 앱이 `(MAI).txt`, `(MAI 2).txt`를 만들고, 앱을 다시 켜거나 `lecture sync-jobs`를 돌리면 회차 전사본이 된다.
- 일부 실행만 끝났고 더 돌릴 수 없으면 `mai finish <job> --partial`(사용자에게 먼저 묻는다).
- 다운로드 폴더의 `mai_*.txt`는 지우지 않는다(원본 보존, 사용자 판단).

### 5. 기록
- `transcription_lessons.md`에 이번 실행을 한 줄로: 조각 수, 성공/재시도, 수동 개입, 조각당 시간, QA 경고.

## 화면 구조 메모 (2026-09-29 관찰, 바뀌면 고친다)
- 첫 화면: 왼쪽 모델 목록(MAI-Image-2.6 / **MAI-Transcribe-2** / MAI-Voice-2 / MAI-Thinking-1), 가운데 입력칸
  "Start recording or attach an audio (.mp3, .wav) to transcribe", 버튼 `Attach audio file (.mp3, .wav)`,
  라디오 `verbatim`/`clean`, 오른쪽 끝 `Start recording`(마이크).
- 숨은 파일 입력은 하나(`accept=".mp3,.wav"`, `multiple=false`).
- 결과 화면·전송 버튼 이름·결과 본문 선택자: **첫 실전 실행 후 여기에 적는다.**
