# 설치

Windows 10/11, Python 3.12가 필요합니다.

## 1. 앱 설치

```
git clone <이 저장소 주소> lecture-hub
cd lecture-hub
python -m venv .venv
.venv\Scripts\python.exe -m pip install -e ".[recorder,transcribe,materials,ui]"
```

## 2. 꼭 필요한 프로그램

- **ffmpeg / ffprobe**: 녹음 마무리와 전사 조각에 필요합니다. `winget install Gyan.FFmpeg` 후 앱을 다시 켭니다.

## 3. 선택 프로그램 (없어도 녹음과 전사는 됩니다)

| 프로그램 | 쓰임 |
|---|---|
| Codex CLI (ChatGPT 로그인) | 기본 정리본 엔진·HTML 도우미. Edu 여부는 계정에서 직접 확인 |
| Claude Code | 설정에서 선택할 수 있는 호환 엔진·그스룸 브라우저 대체 경로 |
| Google Cloud CLI | 실시간 자막(선택 기능) |
| Aside | Clova 가져오기·그스룸 예약. 그스룸만 Claude in Chrome 대체 경로를 제공 |

Codex는 Node.js 설치 후 `npm install -g @openai/codex`, `codex login`으로 본인의 ChatGPT 계정에 로그인합니다.
학교 Edu를 사용할 때는 해당 계정·작업 공간의 Codex 사용 권한을 확인하세요. Windows 앱은 `codex.cmd`를 찾습니다.

앱의 **설정 → 프로그램**에서 무엇이 있고 없는지, 설치 안내 링크가 어디인지 볼 수 있습니다.

## 4. 실행과 첫 설정

```
.venv\Scripts\python.exe -m lecturehub.ui.app
```

처음 켜면 마법사가 열립니다. 학기 폴더를 고르고 시간표를 적으면 끝입니다(나중에 `시간표.csv`를 직접 고쳐도 됩니다).
그다음 **설정**에서 키를 연결합니다.

- Gemini 키: Google AI Studio에서 만듭니다. 연결 버튼을 누르면 키가 맞는지 확인한 뒤 저장합니다.
- Groq 키: Groq 콘솔에서 만듭니다.
- eTL 토큰: eTL 계정 설정의 "새 액세스 토큰"에서 만듭니다.

키는 이 PC의 Windows 자격 증명 관리자에만 저장되고, 앱 화면이나 파일로 다시 나오지 않습니다.

설정의 **AI 엔진**에서 기본값과 정리본·그스룸 지시 해석별 값을 고릅니다(처음은 Codex).
프로그램 발견과 로그인은 별개이며, [프로그램 다시 찾기]에서 Codex 로그인 상태를 확인할 수 있습니다.
CLI 상태로 Edu 작업 공간인지 판별할 수는 없습니다. 제공자 동의창의 설명을 읽고 개인정보를 뺀 자료만 보내세요.
과목별 **녹음 허락**도 따로 표시하세요. 금지는 녹음·자막을 막고, 미확인은 시작 때 경고합니다.
