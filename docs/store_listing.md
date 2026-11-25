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
- 마감·시험 알림: 앱이 실행 중이면 창을 숨겨도 미리 알려 줍니다. '창을 닫아도 알림 받기'와 Windows 시작 앱 설정으로 로그인 뒤에도 받을 수 있습니다. 앱 종료·PC 꺼짐·절전 중에는 알림이 오지 않습니다.
- 수업 중 공지 찾기: 전사 글에서 휴강·시험·과제 마감 공지를 ChatGPT(이 PC의 Codex, 로그인한 ChatGPT 계정)로 찾아 달력 후보로 넣습니다. 보낼 과목은 하나씩 허용하고, 설정에서 Google Gemini로 바꾸거나 끌 수 있습니다.
- AI 앱 연결(선택, 기본 꺼짐): 이 PC의 AI 앱(ChatGPT 데스크톱·Codex, Claude 데스크톱, Claude Code)이 내가 허용한 과목의 전사와 정리본을 볼 수 있게 합니다. Codex는 버튼 한 번으로 연결합니다. 따로 켜면 AI 앱에 말해서 일정을 넣거나 정리본을 새로 저장할 수 있고, 바뀐 것은 앱에서 되돌립니다. 소리 파일은 건네지 않습니다.

수업 녹음은 교수님의 허락을 받은 수업에서만 하세요. eTL 과제 연동과 그룹스터디룸 예약 기능은 서울대학교 전용입니다.

## Description (English)

Record lectures, turn them into text, and build lecture notes that cite the transcript, together with the slides.

- Records the microphone and PC sound together, and keeps going after sleep or a headset unplug.
- Transcribes with a service you choose (Google Gemini or Groq Whisper), only for courses you consented to.
- Builds notes with Codex CLI or Claude Code; every statement links to a time in the transcript.
- Local first: recordings and notes stay in the folder you pick. Nothing is sent to the developer.
- Deadline and exam reminders keep working while the app runs, including with its window hidden. Choose to keep it running on close, and opt into launch at login in Windows Startup apps. Reminders cannot arrive while the app is quit or the PC is off or asleep.
- Finds schedule notices spoken in class (cancelled classes, exams, deadlines) with ChatGPT through the Codex CLI on this PC and your ChatGPT login, and adds them to the calendar as candidates. You allow each course; you can switch to Google Gemini or turn it off in Settings.
- Optional and off by default: let an AI app on this PC (ChatGPT desktop/Codex, Claude desktop, Claude Code) read the courses you allow, read-only, without an internet server in between.

The interface is in Korean. Some features (eTL, study-room booking) work only at Seoul National University.

## 스크린샷 (최소 1장, 1366×768 이상)

체험 학기 화면으로 만든다(실제 수업 내용이 보이면 안 됨). `docs/store_screenshots/`에 1920×1080 네 장이 있다: 녹음과 실시간 자막, 근거가 달린 정리본, 회차와 전사, 정리본 전체 화면. 웹 체험판(tools/web_trial)을 그 버전의 화면으로 다시 빌드해 headless Edge로 찍는다. 지금 있는 네 장은 1.0.2 화면이다(2026-11-21: 다듬은 화면, 아이콘, 왼쪽 [미니] 버튼 없음).

## 새로운 기능 (1.1.0)

한국어:

- 홈에서 주·월·일 일정을 함께 봅니다. 왼쪽 위 주간 시간표는 월~금 5열을 기본으로 일정 있는 주말만 더하고, 아래 월 달력에서 일정을 넣거나 후보를 확인합니다. 과목별 색, 휴강·보강 표시, 현재 시각과 마감·시험 칩을 유지합니다. 오른쪽에는 오늘 수업의 시작–종료, 24시간 안 미제출 마감과 남은 시간, 7일 안 시험·퀴즈와 D-day를 보여 줍니다. 수업은 과목 화면, 마감·시험은 그날 달력으로 연결됩니다. 녹음·실시간 전사 중에는 전사가 같은 자리를 쓰고 녹음 버튼과 입력 선택은 그대로입니다. 좁은 창에서는 오늘·주간·월 달력 순으로 쌓입니다.
- 창을 닫아도 알림 받기: 처음 닫을 때 계속 받을지 한 번 묻고 선택을 기억합니다. 계속 받으면 알림 영역에 남고(아이콘을 만들 수 없으면 작업 표시줄로 최소화), 아이콘 클릭이나 앱 재실행으로 기존 창을 엽니다. 오른쪽 클릭 → 끝내기 또는 설정의 [Lecture Hub 끝내기]로 종료합니다. 녹음 중 닫기는 기존처럼 최소화합니다. Windows와 함께 시작은 기본 꺼짐이며, Store판은 설정 › 기본 › 알림 · 업데이트의 [Windows 시작 앱 설정 열기]에서 직접 켜거나 끕니다. 로그인할 때 창을 숨겨 시작합니다. 앱 종료·PC 꺼짐·절전 중에는 알림이 오지 않습니다.
- 놓치지 않게: 앱이 켜져 있을 때 미제출 과제 마감을 24시간·3시간 전에, 시험·퀴즈를 전날 21시와 시작 1시간 전에 알려 줍니다(시각 미정이면 당일 8시). 오전 7시 이후 하루 한 번 오늘 수업·마감·시험을 알려 주고, 홈의 '오늘' 카드에서 수업·24시간 안 마감·7일 안 시험을 봅니다. 종류별 스위치와 과목별 '알림 끄기'(모두 선택·해제)를 지원합니다. 모두 이 PC에서만 계산하고 밖으로 보내지 않습니다.
- AI 앱 연결: 쓰던 AI 앱(ChatGPT 데스크톱·Codex, Claude 데스크톱, Claude Code)이 내가 허용한 과목의 전사, 정리본, 강의자료 글, 일정, 공지를 물어볼 수 있습니다. 기본은 꺼져 있고(설정 → AI → AI 앱 연결), 과목마다 허용하며, 소리 파일은 건네지 않습니다. [Codex에 연결] 버튼 한 번으로 연결하고(확인 창에서 넣을 내용을 보여 줌), [ChatGPT(Codex)로 열기]로 바로 열 수 있습니다. 확인한 것은 Codex 명령줄 도구와 Claude Code입니다.
- AI 앱이 고칠 수 있게(기본 꺼짐): 켜면 AI 앱에 말해서 일정을 넣고, AI 앱이 넣은 일정만 고치거나 취소하고, 후보를 확정하고, 정리본을 새 판으로 저장합니다. 기존 정리본과 eTL 일정은 건드리지 않고, 바뀐 것은 "AI가 바꾼 것"에서 되돌립니다.
- AI 앱에 말해서 시간표를 넣거나 바꾸고(시간표 사진을 고르면 내 Codex 로그인으로 읽어 넣기까지), 보강·시간 변경을 넣고, 알림 설정을 바꾸고, 지난 수업의 공지를 다시 찾게 할 수 있습니다. 종류마다 처음엔 확인 창으로 묻고, 바뀐 것은 이 PC의 파일뿐이며 되돌릴 수 있습니다.
- AI 앱용 스킬: 이번 주 수업 브리핑(week-brief), 복습 계획(review-plan), 회차 정리본(note-from-lecture). 줄마다 출처(과목, 날짜, 녹음 시각이나 자료 쪽)를 붙입니다.
- 수업 중 공지 찾기를 ChatGPT(Codex)로 합니다. 과목마다 허용하고, 과목 없는 일정과 소리는 보내지 않으며, 녹음 중에는 쉽니다. Codex가 없으면 보내지 않고 설정에 그렇게 나옵니다. 설정에서 Google Gemini로 바꾸거나 끌 수 있습니다.
- 연결을 켜 두면 강의자료(PDF·PPTX)의 글을 앱이 뒤에서 미리 뽑아 둡니다(녹음 중에는 쉽니다).
- 확인함: 이미 등록된 같은 파일처럼 규칙으로 정할 수 있는 것은 앱이 먼저 정리하고, [되돌리기]로 다시 꺼낼 수 있습니다. 어느 수업에 연결할지는 추천만 합니다.
- 그스룸: 시작 시간 목록을 펼쳐 둔 동안 닫히던 문제를 고쳤고, 자동반납은 끝나기 10분 전에 합니다.

English:

- Weekly timetable: the home Today card now shows classes at their actual times, with course colours, cancelled and rescheduled classes, a today highlight, a current-time line, and daily deadline and exam chips. Weekends appear when they have classes or items. Open a course from a class or that day's calendar from a chip, browse adjacent weeks, or switch back to the compact Today list. Your view choice is remembered.
- Keep reminders running when you close the window: choose once on first close, and change the choice later in Settings. Open the existing window from the notification-area icon or by starting the app again; use Exit in the icon menu or Settings to quit. If the icon is unavailable, the app minimizes to the taskbar. Launch at Windows login is off by default; in the Store build, enable Lecture Hub in Windows Startup apps using the settings link. It starts hidden. Closing during recording still minimizes the window. No reminders arrive while the app is quit or the PC is off or asleep.
- Stay on top of deadlines: while the app is open, get reminders 24 and 3 hours before unsubmitted assignment deadlines, and at 21:00 the evening before an exam or quiz and 1 hour before it starts (08:00 that day when no start time is known). A daily briefing after 07:00 and a Today card show classes, deadlines within 24 hours and exams within 7 days. Turn reminders off by type or mute individual courses, with select-all controls. Everything is computed locally; nothing is sent outside this PC.
- AI app link: an AI app on this PC (ChatGPT desktop/Codex, Claude desktop, Claude Code) can read the transcripts, notes, slide text, schedule and announcements of the courses you allow. Off by default (Settings → AI app link), allowed course by course, and no audio files are handed over. Connect Codex with one button (a confirmation shows exactly what is added), or open Codex with the link for one run. Checked with the Codex CLI and Claude Code.
- Let AI apps make changes (off by default): ask your AI app to add an event, change or cancel the events it added, confirm a candidate, or save a lecture note as a new version. Existing notes and eTL events are never touched, and every change can be undone in the app.
- Your AI app can also set up or change your timetable (or read it from a photo with your own Codex login), add a make-up class or a time change, change reminder settings, and ask the app to look for class notices in a past lecture again. Each kind asks first; only files on this PC change, and every change can be undone.
- Skills for AI apps: a weekly class brief (week-brief), a review plan (review-plan) and a lecture note (note-from-lecture). Every line names its source (course, date, recording time or slide page).
- Class notices are now found with ChatGPT (Codex). You allow each course; calendar entries without a course and audio are not sent, and nothing runs during a recording. Without Codex nothing is sent and Settings says so. You can switch to Google Gemini or turn it off.
- While the link is on, the app prepares the text of your PDF and PPTX slides in the background (not during a recording).
- Inbox: the app now sorts out what plain rules can decide, such as a file that is already registered, and you can bring any of it back with Undo. Which lecture a file belongs to is only recommended, never decided for you.
- Room booking (SNU only): the start-time list no longer closes while it is open, and auto-return now happens 10 minutes before the end.

## 새로운 기능 (1.0.2, Store에서는 1.0.0 다음 버전)

Store에는 1.0.1을 올리지 않았으므로 1.0.1에서 바뀐 것도 함께 적는다.

한국어:

- 서울대 eTL 말고 다른 학교의 Canvas도 연결할 수 있습니다(설정 → 연결 → 계정 연결 → 다른 학교 Canvas).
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
