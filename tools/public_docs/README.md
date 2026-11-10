# Lecture Hub

수업을 녹음하고, 글로 바꾸고, 슬라이드와 이어서 **근거가 달린 강의 정리본**을 만드는 Windows 데스크톱 앱입니다.
서울대학교 학생이 자기 학기를 위해 만들었고, 다른 학생도 쓸 수 있게 다듬었습니다. (English: a Windows desktop app that records
lectures, transcribes them with several engines, links the slides and builds study notes where every claim points back to a
recording timestamp and a slide.)

## 무엇을 하나요

| 하는 일 | 어떻게 |
|---|---|
| 녹음 | 마이크와 PC 소리를 동시에. 앱이 꺼져도 녹음은 계속되고, 끊기면 복구합니다. 끝나면 MP3로 마무리하고 원본 소리는 무손실(FLAC)로 줄여 저장합니다. |
| 글로 바꾸기 | Gemini, Groq Whisper 등 여러 엔진을 나란히 돌리고, 엔진끼리 어긋나는 곳을 표시합니다. 보낼 때마다 **과목별 동의**를 확인합니다. |
| 강의 정리본 | 강의자료(슬라이드)를 뼈대로, 전사로 내용을 채웁니다. 전사에 없는 말은 쓰지 않고, 확정 못 한 곳은 "추정"으로 표시합니다. |
| 시험 준비 | 과목별 시험 일정, 수업 중 "시험에 나온다"고 한 말, 기출 파일 모음. |
| 학교 연동 | eTL(Canvas) 공지·과제·자료를 내 토큰으로 읽기만 합니다. |
| 선택 기능 | 실시간 자막, Clova 노트 가져오기, 그스룸 예약. 기본은 꺼져 있습니다(설정 → 실험실). |

## 설치와 첫 실행

[docs/INSTALL.md](docs/INSTALL.md)를 보세요. 처음 켜면 마법사가 (1) 녹음 전 확인사항 (2) 학기 폴더 (3) 시간표 (4) 필요한 프로그램 확인을
차례로 안내합니다. 이후 **설정** 화면에서 Gemini·Groq 키와 eTL 토큰을 버튼으로 연결하고 테스트합니다.

## 책임 있게 쓰기

- 녹음은 **교수님의 허락**이나 강의계획서의 허용을 확인한 수업에서만 합니다. 녹음과 전사는 개인 학습용이며 공유하지 않습니다.
- 소리와 글이 어디로 가는지는 [docs/PRIVACY.md](docs/PRIVACY.md)에, 쓰는 사람이 지킬 일은
  [docs/RESPONSIBLE_USE.md](docs/RESPONSIBLE_USE.md)에 적었습니다.
- 앱은 AI 결과에 항상 출처(녹음 시각, 슬라이드 쪽)를 붙이고, 출처가 없는 것은 버립니다.

## 개발

```
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[recorder,transcribe,materials,ui,dev]"
.venv\Scripts\python.exe -m pytest -q
.venv\Scripts\python.exe -m lecturehub.ui.app
```

작업 규칙은 [AGENTS.md](AGENTS.md), 구조는 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), 라이선스는 MIT입니다
([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) 참고).
