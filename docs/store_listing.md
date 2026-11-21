# Microsoft Store 등록 내용 (초안)

Partner Center의 "스토어 목록"에 붙여 넣을 글이다. 한국어를 기본으로, 영어를 두 번째 언어로 둔다. 제출 전에 사용자가 읽고 고친다.

## 제품 정보

| 칸 | 값 |
|---|---|
| 앱 이름(예약) | Lecture Hub (이미 있으면 "Lecture Hub - 강의 녹음·정리") |
| 범주 | 교육 (하위: 학습 도구) |
| 개인정보 처리방침 URL | https://github.com/jiho370/lecturehub/blob/main/docs/PRIVACY.md |
| 웹사이트 | https://github.com/jiho370/lecturehub |
| 지원 연락처 | https://github.com/jiho370/lecturehub/issues |
| 가격 | 무료, 앱 내 구매 없음 |
| 시장 | 대한민국만 (eTL·그스룸이 서울대 전용이고, 화면이 한국어뿐이므로). 넓히는 것은 나중에 |
| 연령 등급 설문 | 폭력·성적 내용·도박 없음. 사용자 간 소통 없음. 인터넷을 쓰고(전사 서비스, 사용자가 동의한 경우), 마이크를 쓴다. 개인 정보를 수집하지 않음(앱 개발자에게 보내는 것 없음) |
| 제한된 기능(runFullTrust) 사유 | 데스크톱 앱(PyInstaller + WebView2)이라 전체 신뢰 실행이 필요하다. 녹음(WASAPI), 사용자가 고른 학기 폴더의 파일 읽기·쓰기, ffmpeg로 소리 변환을 한다 |

## 설명 (한국어)

수업을 녹음하고, 글로 바꾸고, 슬라이드와 이어서 근거가 달린 강의 정리본을 만드는 앱입니다.

- 녹음: 마이크와 PC 소리(온라인 강의)를 함께 녹음합니다. 절전이나 이어폰을 뺐다 꽂아도 이어서 녹음하고, 끊긴 구간을 기록합니다.
- 전사: Google Gemini, Groq(Whisper) 중 고른 서비스로 녹음을 글로 바꿉니다. 과목마다 처음 한 번 동의를 묻고, 동의한 과목만 보냅니다. 키는 Windows 자격 증명 관리자에 저장합니다.
- 정리본: Codex CLI 또는 Claude Code로 전사와 슬라이드를 함께 읽어 강의 노트를 만듭니다. 문장마다 전사의 시각을 근거로 답니다.
- 체험 학기: 녹음 없이도 만들어 둔 예시 학기로 전체 흐름을 둘러볼 수 있습니다.
- 내 PC 우선: 녹음과 노트는 사용자가 고른 폴더에만 저장됩니다. 앱 개발자에게 보내는 정보는 없습니다.

수업 녹음은 교수님의 허락을 받은 수업에서만 하세요. eTL 과제 연동과 그룹스터디룸 예약 기능은 서울대학교 전용입니다.

## Description (English)

Record lectures, turn them into text, and build lecture notes that cite the transcript, together with the slides.

- Records the microphone and PC sound together, and keeps going after sleep or a headset unplug.
- Transcribes with a service you choose (Google Gemini or Groq Whisper), only for courses you consented to.
- Builds notes with Codex CLI or Claude Code; every statement links to a time in the transcript.
- Local first: recordings and notes stay in the folder you pick. Nothing is sent to the developer.

The interface is in Korean. Some features (eTL, study-room booking) work only at Seoul National University.

## 스크린샷 (최소 1장, 1366×768 이상)

체험 학기 화면으로 만든다(실제 수업 내용이 보이면 안 됨). `docs/store_screenshots/`에 1920×1080 네 장이 있다: 녹음과 실시간 자막, 근거가 달린 정리본, 회차와 전사, 정리본 전체 화면. 웹 체험판(tools/web_trial)을 그 버전의 화면으로 다시 빌드해 headless Edge로 찍는다. 지금 있는 네 장은 1.0.2 화면이다(2026-11-21: 다듬은 화면, 아이콘, 왼쪽 [미니] 버튼 없음).

## 새로운 기능 (1.0.2, Store에서는 1.0.0 다음 버전)

Store에는 1.0.1을 올리지 않았으므로 1.0.1에서 바뀐 것도 함께 적는다.

한국어:

- 서울대 eTL 말고 다른 학교의 Canvas도 연결할 수 있습니다(설정 → 계정 연결 → 다른 학교 Canvas).
- 시작 화면 달력이 이번 주부터 5주를 보여 줍니다.
- 화면을 다듬었습니다. 글자 크기와 간격을 고르게 맞추고, 글자 기호를 아이콘으로 바꿨습니다.
- 앱 아이콘이 노트와 음파 그림으로 바뀌었습니다.
- 왼쪽의 [미니] 버튼을 없앴습니다. 작은 녹음 창은 창을 내려 둔 동안 알림이 올 때만 뜨고, 녹음 중에 창을 닫으면 작업 표시줄로 내려갑니다.
- 설치 크기가 줄었고, 쉬는 동안 CPU를 덜 씁니다.

English:

- Connect a Canvas site of another school, not only SNU eTL (Settings → Accounts → Other school's Canvas).
- The start calendar shows five weeks from this week.
- Polished interface: even type sizes and spacing, icons instead of text symbols.
- New app icon (a note page with a sound wave).
- The [Mini] button is gone. The small recording window appears only for a notice while the main window is minimized; closing the window during a recording sends it to the taskbar.
- Smaller install and less CPU use while idle.

## 제출 메모(인증 담당자에게)

"This is a desktop app packaged with runFullTrust. To try it without an account or a recording, choose '체험 학기로 둘러보기' on the first screen: it builds a sample semester with a recording, a transcript and a note. Transcription needs the user's own API key and is optional."
