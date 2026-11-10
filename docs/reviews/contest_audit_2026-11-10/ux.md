# UX audit — Lecture Hub (contest worktree, main ea616ed)

Auditor: ux. Scope: screens, flows, first run, accessibility, visual consistency, and the "major overhaul" plan.
Method: read `src/lecturehub/ui/web/{index.html,app.js,app.css,mini.html,german.js}` and `ui/app.py`, looked at the screenshots in `docs/ui`, then ran `tools/ui_headless.py serve --port 8791 --scratch <scratch>\ux\headless` (synthetic semester, fake engine, fake Gemini). I clicked through it with Playwright at 1440×900, 900×800 and in dark mode. My screenshots are in `scratchpad\audit\ux\screens\` (18 files). I deleted one screenshot because it showed real file names (see U-03). The server is stopped and the browser is closed. I wrote nothing in the repo.

## 1. Screen map (what a new student meets)

| Area | Where | Notes |
|---|---|---|
| Left rail (always visible) | `index.html:42-55` | 달력 · 강의 · 검색 · 시험 · 그스룸 · 암기장 · 확인 · (gap) · 가져오기 · 녹음 · 미니 · 테마. That is 11 destinations of equal weight. There is no 설정 and no 도움말. `i-gear` is defined at `index.html:12` but nothing uses it. |
| Top bar | `index.html:57-66` | Title/state chip, then on the right: 시험 D-day chip · 질의응답 · 자막 · engine chip ("Google 25/25 · Whisper 8.0시간 남음 · MAI 오늘 0조각"). |
| Home ("오늘") | `app.js:619-663` | Month calendar plus a "오늘 할 일" list (today's classes, deadlines within 3 weeks, 확인할 것). |
| Lecture view | `app.js:868-1045` | Center tabs 슬라이드/정리본/강의 노트/자료 plus memo. On the right: per-engine row (Google/Whisper/MAI with 실행 and a language select), player, transcript. |
| Record dock | `index.html:158-177`, `app.js:729-829` | Health line, big record button, "+PC 소리", course and source menus, pause/★/discard. |
| Overlays (all `.scrim`) | `app.js` | 확인함 (1449), 녹음 가져오기 (1319), 녹음 정리 (1147), 시험 대비 (1749), 달력/eTL (1874), 그스룸 (2034), 검색 (2250), 질의응답 setup (513), 자막 setup (337), dialogs (50). |
| Mini window | `mini.html` | 340×150, always on top. |
| Consent | `ui/app.py:160-199` | Native OS confirmation dialog for each provider and course. This part is good: page scripts cannot fake it. |

There is no settings screen, no first-run flow, no help, and no about/version/licence page.

## 2. What I saw in the synthetic run (confirmed issues)

- **900 px window: confirmed.** `.app{min-width:1100px}` (`app.css:39`) gives a page 1100 px wide with a horizontal scrollbar. The engine chip runs past the edge and the record button is cut in half (`screens/ux_17_900px.png`). The native window also has `min_size=(1100, 640)` (`ui/app.py:893`), so the app cannot be snapped to half of a 1920 px screen at 125–150 % scaling. That rules out having the slides or eTL open next to it in class.
- **Dark-theme scrim: confirmed, and worse than "weak".** I computed the contrast. The dialog panel `#221f1b` over the scrimmed background `#1c1915` is 1.07:1, so the modal has no visible edge (`screens/ux_19_exam_dark.png`). In light theme it is 1.83:1.
- **Dark record button: new finding.** `.recbtn{color:#fff}` sits on the dark accent `#7fb78b`, which is 2.32:1 (the stopped state on `#e27a6f` is 2.9:1). The 2026-11-05 "on-accent" fix lists many buttons (`app.css:664-665`) but leaves out `.recbtn` and `.cap-panel header .primary` (`app.css:695`). This is the most important button in the app (`screens/ux_18_home_dark.png`).
- **The rail shows two items as active at once.** On Home with the course list open, both 달력 and 강의 are highlighted (`app.js:135-136`).
- **Fresh files go straight to an unexplained inbox.** The synthetic semester's recording and transcript were not attached to the lecture. Both were waiting in 확인함 with a badge. The second card shows a raw English developer string as its "보류 이유": "no_media import requires user-confirmed lecture linkage; filename alone is insufficient" (`screens/ux_03_inbox_1440_light.png`). The transcript card offers only 나중에 / 학습 대상 아님, with no way to attach it to a lecture. Search for a word in that transcript finds nothing (`ux_09_search.png`).
- **Pressing record while looking at another course's lecture records the dock's course.** I was viewing 수리학 1강, the dock said 저수지, and pressing 녹음 시작 recorded 저수지 and moved the view there (`ux_14_recording.png`). The captions dialog in the same state said 수리학. One screen uses two course contexts.
- **Empty states point to developer tools.** 질의응답 says "Claude Code에서 /qa-pack으로 만드세요" (`ux_12_qa.png`). 시험 페이지 asks for "claude.ai 아티팩트 주소" (`ux_07_exam.png`). 강의 노트 says "노트를 만듭니다" but has no button (`ux_06_notes_tab.png`). The 자막 dialog asks the student to choose between "Gemini Live" and "Chirp 3 … Cloud 크레딧" and places [PC 소리] [취소] [마이크] in one row (`ux_13_captions.png`).
- **Jargon in status text.** Examples: "누락 0", "캡처 누락 · 경고", "MAI 오늘 0조각", "Google 25/25" (requests, not lectures), "확신도 중간", "unk_01".
- **GSR has a one-click real booking.** The 그스룸 panel defaults to a date with a primary "3시간 예약" button. Behind it, the owner's Aside browser books a room in one fixed building (관정관 4층 6인실) (`ux_08_gsr.png`, `app.js:2042`).

## 3. Findings (ranked)

### U-01 There is no first-run path. A new student lands on the owner's world or on a 1.8-second toast. *(blocker, L)*
`ui/backend.py:37` defaults the root to the owner's semester folder. With no `%APPDATA%\lecturehub\recorder.toml`, `load_config` raises (`recorder/classconfig.py:45-48`). The only thing the UI shows is `toast(ui.info.config_error)` (`app.js:2764`), which disappears after 1.8 s (`app.js:44`). Nothing in the UI creates the timetable (`시간표.csv`), picks the semester folder, sets API keys, or explains consent. Other students cannot install and use the app as it stands. A judge launching it sees an empty or broken screen.
**Fix:** add a first-run wizard (§5.2) that writes `recorder.toml` and `시간표.csv`, and replace the toast with a blocking "설정이 필요합니다" screen. Portability owns the root/config design; UX owns the screens.

### U-02 There is no settings screen. Engines, keys, consent, folders and theme are spread across chips, tooltips and env vars. *(high, M)*
Keys are found only through tooltips ("Groq API 키(GROQ_API_KEY)가 없습니다", `app.js:199`). The eTL token is entered in a dialog deep inside 달력 (`app.js:2004`). Stored per-course consents cannot be listed or revoked anywhere in the UI. The theme is not persisted (`app.js:2450-2454`, no storage), so it resets on every launch. The microphone is chosen only from the dock. The contest form asks about responsible-AI use, and a visible "내 동의 관리" page is the strongest evidence of it.
**Fix:** add a ⚙ 설정 entry at the bottom of the rail (use the unused `i-gear`) with sections: 학기·시간표 / 녹음 장치 / AI 엔진·키 / 동의 내역(철회) / 연결(eTL·Clova) / 화면(테마·글자 크기) / 정보(버전·라이선스·개인정보). Back it with new Api methods in `ui/app.py`, and keep secrets in the Windows Credential Manager as eTL already does.

### U-03 The demo/headless run lists the real user's Downloads and KakaoTalk files. *(high, S)*
Opening 가져오기 in a fully synthetic, scratch-root run still listed recent audio files from the real `Downloads` and `Documents\카카오톡 받은 파일` folders (`ui/library.py:318` import_recent; folders in `index/etl_files.py:86`). I did not keep that screenshot. In a judge demo, a screen recording or a contest attachment, this exposes the presenter's file names. It also surprises a new user that the app scans their KakaoTalk folder without asking.
**Fix:** make the scan opt-in (설정 → 가져오기 → "다운로드·카카오톡 폴더 살펴보기"), and turn it off when the root is synthetic or in demo mode. Privacy auditor overlap.

### U-04 The navigation is the owner's semester, not a product: 11 equal rail items, 3 of them personal. *(high, M, needs owner decision)*
그스룸 (one building, Aside automation, `index.html:47`) and 암기장 (a German-course claude.ai artifact, `index.html:48`, `german.js`) are personal tools. 녹음 정리 and 미니 are rare actions sitting next to core destinations. Rarely used panels (확인, 가져오기) look exactly like primary ones. The fixed `min-width:1100px` comes from this crowded three-column layout.
**Fix:** restructure as in §5.1. Hide 그스룸 and 암기장 behind a "실험실(개인 기능)" toggle that is off by default. Which features ship by default is the owner's call. Ethics and licensing overlap on GSR automation.

### U-05 The fixed 1100 px minimum breaks narrow and snapped windows. *(high, M)*
`app.css:39` `min-width:1100px`, `app.css:50` fixed 248 px / 420 px side columns, `ui/app.py:893` `min_size=(1100,640)`. At 900 px the record button is clipped (confirmed). The top chips (`.top .right`) never wrap or collapse.
**Fix:** remove the min-width. Below about 1200 px, auto-collapse the course list (the `noside` class already exists). Below about 960 px, turn the right column into a tab next to the center ("자료 | 전사"). Collapse the engine chip to a dot plus a short label, and move 질의응답/자막 into a "수업 도구 ▾" menu. Lower the native `min_size` to about 760×560.

### U-06 Dark-theme contrast failures. *(medium, S)*
Record button 2.32:1 (`app.css:130-132`, missing from the list at `app.css:664-665`). Captions header primary is `#fff` (`app.css:695`). The scrim leaves 1.07:1 between dialog and background (`app.css:182`, also `.drop-veil` at `app.css:579`). `--faint` is used for real text: 2.15:1 in light and 3.27:1 in dark (hints, `.none`, `.meta`, dates).
**Fix:** add `.recbtn,.cap-panel header .primary` to the on-accent list. Use a darker scrim in dark mode (`rgba(0,0,0,.55)`) and give dialogs a lighter surface (`--panel-2`) plus a 1 px `--line` border. Keep `--faint` for decoration only, and use `--sub` (light 3.6:1, still short of AA) or the `--ink-2` token (5.6:1, already defined at `app.css:698`) for text.

### U-07 Developer-facing strings and engine jargon in the student UI. *(medium, M)*
Examples: the English hold reason in 확인함, which comes from the backend reason field as-is. "/qa-pack" (Q&A empty state, `app.js` ~545). "Gemini Live / Chirp 3 / Cloud 크레딧" (captions dialog). "누락 0" (`app.js:751`). "MAI 조각", "unk_01", and "MAI 수동 · Aside CLI·Claude Code를 찾지 못해" (`app.js:202`).
**Fix:** map backend reason codes to Korean sentences in one table, for example "이 전사본이 어느 수업인지 골라 주세요" with a [회차 고르기] button. Rename engines by what they do: "빠른 전사(Google)", "정확도 보강(Whisper)", "추가 대조(MAI)". Put the engine names in 설정 → AI 엔진. Replace "/qa-pack" with a [발표 준비 만들기] button that starts the agent (see U-09).

### U-08 Inbox cards cannot resolve transcripts, and Search silently misses them. *(medium, M)*
The transcript-only card (`app.js:1459-1525`) has no "회차에 연결" action. Its words are not searchable until it is linked, and Search says only "결과가 없습니다". This is the import path a new user takes first: a Clova or phone transcript.
**Fix:** add a lecture picker to that card (course → date) and default it to the filename's date and course. In Search, add a line such as "확인함에 연결 안 된 전사 1건 — 연결하면 검색됩니다".

### U-09 AI features end in "go to Claude Code" with no in-app progress. This matters for the ChatGPT Edu entry. *(high, L, needs owner decision)*
정리본 만들기 (`note_claude`, `ui/app.py:729`), 과제 준비 (`assignment_claude`, `ui/app.py:726`), 시험 페이지 (paste a claude.ai artifact URL, `app.js:1767-1820`) and 발표 Q&A packs ("/qa-pack") all hand off to a Claude Code terminal or to claude.ai. A student with ChatGPT Edu, the population the contest targets, has neither. Judges will ask "where is ChatGPT Edu?".
**Fix:** add one "AI 작업" abstraction with an engine choice (§5.4). In the UI, every AI button opens the same job sheet: what is sent, which engine, progress, and a result link. Engine design itself belongs to the engines auditor.

### U-10 Keyboard and screen-reader basics are missing. *(medium, M)*
There is 1 `aria-` attribute across `index.html` and `app.js`, no `aria-modal`, no `aria-live`. Toasts carry real outcomes (save failed, consent result) and vanish after 1.8 s (`app.js:44`), and screen readers never hear them. Overlays do not trap focus, and focus does not return to the opener when a panel closes, except for menus. Rail and icon buttons rely on `title` only (`index.html:43-59`). The inbox card is turned into `role=button` and wraps a select, an input and a button (`app.js:22-33` keyable adds `.hcard`), so its accessible name is the whole card text and the controls are nested inside a button. 128 rules use font sizes of 12.5 px or less (15 at 11 px, 27 at 11.5 px, 52 at 12 px), and there is no text-size setting. Good parts: a focus-visible ring exists (`app.css:672`), menus support arrow keys, and danger dialogs focus the safe button.
**Fix:** use `role="dialog" aria-modal="true" aria-labelledby` on every scrim panel, add a focus trap, and restore focus on close. Add an `aria-live="polite"` toast that stays 4–6 s for errors and has a close button. Add `aria-label` to icon buttons. Drop `.hcard` from the CLICKABLE list. Add a 글자 크기 setting (100/112/125 %) that scales the base 14 px.

### U-11 Course context is ambiguous: the recording course and the viewed lecture differ. *(medium, S)*
`onRec` (`app.js:2346-2382`) records `ui.course`, the dock selection, even when the user is looking at another course's lecture. The view then jumps.
**Fix:** when a lecture of course X is open and the dock says Y, label the button "녹음 시작 · Y". On first press, ask "지금 보고 있는 X로 녹음할까요?" with the default following the timetable.

### U-12 One-click GSR booking and real-account actions are reachable in any build. *(medium, S, needs owner decision)*
The "3시간 예약" primary button and a free-text chat ("말로 지시하세요") drive a signed-in browser (`app.js:2042`, `booking/service.py`). eTL "지금 가져오기" and Clova checks use real accounts. In a public build, or when a judge clicks around, these act on the presenter's accounts.
**Fix:** put them behind 실험실 (U-04) and add a confirmation sheet ("Aside 브라우저로 관정관 G4xx를 11/10 15:00–18:00 예약합니다"). Disable them in demo mode. Ethics owns the fairness question.

### U-13 Visual consistency debt. *(low, S)*
- Three button vocabularies: `.ghost` pills, `.mini` chips and `.link` text actions. They are mixed in one panel, for example 확인함: 저장 is a pill, 나중에 and 학습 대상 아님 are green text.
- 14 font sizes, from 10 to 22 px.
- Mixed close affordances: ✕, 닫기 and Esc.
- The Clova row in 가져오기 squeezes its status into a narrow, wrapped column.
- The docs/ui screenshots are from older layouts (gear icon, pre-rail), so the README no longer matches the app.

**Fix:** define three button roles (primary / secondary / text), a 6-step type scale (12, 13, 14, 16, 18, 22), and one panel header component. Refresh `docs/ui` with synthetic screenshots of the final UI.

### U-14 Splitting app.js: not as a refactor before 11/30. *(low, M)*
`app.js` is 230 KB and 2,769 lines, with 261 functions in one IIFE that share `ui`/`api`. There is no build step and no JS tests. A full split before the deadline risks regressions in recording-critical code: dock, poll, onRec. **Recommendation:** freeze the core. Write all new UI (settings, wizard, demo banner, AI job sheet) as separate plain scripts on the existing `german.js` pattern (`window.LHSettings`, loaded with `<script>`, called from one line in `bind()`). Move self-contained panels that are already closures (`openRoom` 2034–2249, Q&A 365–568, captions 279–364) into `room.js` / `qa.js` only if the 실험실 toggle needs it. Do the real modular split (ES modules, about 8 files) after the contest.

## 4. What a judge or new student will like (keep these)
- One big record button, a pre-flight 5-second sound check, "수업이 끝난 것 같아요" auto-stop, and a mini always-on-top window. These are polished and specific to the problem.
- Honesty markers already in the UI: "확신도", "(추정)", "한 엔진만 / 엔진 2개 일치", "외부 지식은 따로 표시", candidates stay unconfirmed until the user confirms them. This fits the contest's responsible-AI category well.
- Native consent dialog for each course and provider, and "되살릴 수 있음" (Recycle Bin) on every destructive action.
- Warm, calm visual design; Korean copy is mostly plain and polite.

## 5. Overhaul proposal

### 5.1 Information architecture (5 + 1)
Rail, top to bottom:
1. **오늘**: today's classes, deadlines, things to check, and a "지금 녹음" card. This merges 달력 home, 확인 and the notice banner.
2. **강의**: course → lecture. Lecture view tabs: 자료 · 전사 · 정리본 · 메모.
3. **공부**: 시험 대비 + 과제 도우미 + 검색 (search also stays on Ctrl K).
4. **달력**: the month view and eTL.
5. **가져오기**: file drop, Clova, inbox resolution.
6. (bottom) **⚙ 설정**, **? 도움말**, theme.

The record dock stays docked on every screen as a bottom-right floating control, so the right column is no longer reserved for it. Q&A and captions go under a "수업 도구" menu next to the dock. 그스룸, 암기장 and MAI go under 설정 → 실험실 (off by default).

### 5.2 First-run wizard (5 steps, can be skipped, can be reopened from 설정)
1. **환영 · 무엇을 하는 앱인지.** Three cards: 녹음 → 전사 → 정리/시험. Include the legal and etiquette line on recording (ethics owns the wording).
2. **학기 폴더.** Pick or create a folder. Explain that the app reads it and only adds files under `_lecturehub`.
3. **시간표.** Paste from SNU 수강편람 or the eTL course list, or add rows (폴더 · 과목 · 요일 · 시작 · 종료). This writes `시간표.csv`.
4. **녹음 장치.** Pick a microphone with a live level meter (reuse the probe), plus an optional PC-sound check.
5. **AI 엔진과 동의.** Choose ChatGPT Edu (Codex) / Claude / 사용 안 함, add keys for transcription (Google/Groq) with a [키 받는 법] link, and note that nothing is sent without the per-course native consent. Finish with the option "샘플 학기로 둘러보기" (§5.5).

Files: new `ui/web/setup.js` + `setup.css`, `ui/app.py` (Api: `setup_status`, `setup_save`, `pick_folder`), and `recorder/classconfig.py` writer (portability owns the config side).

### 5.3 Settings screen
Same sections as U-02. The 동의 내역 table has columns 과목 × 제공자 (Google 전사 · Whisper · 실시간 자막 · 질의응답 · 과제 도우미), each with a date and a [철회] button. Each engine card shows a key status dot, today's quota, and a [테스트] button that sends a 2-second synthetic tone or a text ping, never lecture audio.

### 5.4 Engine choice (UX side)
Add one setting, **"정리·과제·시험에 쓸 AI"**, with three options:
- **ChatGPT Edu (Codex CLI)**: signs in with the SNU ChatGPT Edu account, and the skills are ported as Codex prompts and AGENTS-style instructions.
- **Claude Code**: the current behaviour.
- **사용 안 함**: hides the AI buttons.

Every AI button (정리본 만들기, 과제 준비, 시험 페이지 만들기, 발표 Q&A 준비) opens the same **AI 작업 시트**. It shows what will be sent (file list, with a privacy preview), the engine, live progress (tail of the agent log), and the result, which opens in-app in the 정리본 tab instead of a claude.ai URL. This makes ChatGPT Edu visible in the UI, which the contest form needs as "어떻게 활용했나요". Implementation belongs to the engines auditor.

### 5.5 Demo mode for judges
Command `python -m lecturehub demo`, or an "샘플 학기로 둘러보기" button. It reuses `tools/ui_headless.py:build_root` but goes further. Recordings and transcripts are pre-linked, so the inbox is not the first thing a judge sees. It includes a two-engine transcript with an "엔진 2개 일치" notice, a sample 정리본 HTML, an exam page, a calendar with deadlines, and one class notice. It runs with the fake engine and fake AI. Real-account features (import folder scan, eTL, Clova, GSR, memorizer) are hard-disabled. A permanent banner reads "샘플 데이터 — 실제 강의 아님 · [내 학기로 시작]". This doubles as the source of clean, privacy-safe contest screenshots and video.

### 5.6 The 8 highest-impact UI changes before 11/30

| # | Change | Files | Effort |
|---|---|---|---|
| 1 | First-run wizard plus blocking "설정 필요" state instead of the toast | new `ui/web/setup.js`, `index.html`, `ui/app.py`, `ui/backend.py:37,266-272` | L |
| 2 | Demo mode with pre-linked synthetic semester and real-account features off | `tools/ui_headless.py` → `src/lecturehub/demo.py`, `cli.py`, `app.js:2741` (banner) | M |
| 3 | 설정 screen (engines/keys/consent revoke/theme persist/text size/실험실) | new `ui/web/settings.js`, `index.html` rail, `ui/app.py` | M |
| 4 | AI 작업 시트 + engine choice (Codex/ChatGPT Edu or Claude) on all AI buttons | `app.js` noteAction/prepareAssignment/openExam/openQaSetup, `ui/library.py` note_claude/assignment_claude | L |
| 5 | Responsive layout: drop `min-width:1100px`, auto-collapse side, chips into a menu, native `min_size` ~760 | `app.css:39,50,168`, `index.html:60-65`, `ui/app.py:893` | M |
| 6 | Rail restructure (5+1) and 실험실 toggle hiding 그스룸/암기장/MAI | `index.html:42-55`, `app.js:2444-2506` | M |
| 7 | Plain-language pass: reason-code table, engine renames, Q&A/exam empty states with buttons, inbox transcript linking | `app.js` 1459-1525, 545, 1767, 751; backend reason strings | M |
| 8 | Accessibility and dark fixes: on-accent for `.recbtn`, dark scrim, `--faint` text, aria-modal/live, focus trap, longer error toasts | `app.css:130,182,579,664,695`, `app.js:44,50-87` and each `open*` | S–M |

Items 1, 2, 5 and 8 also serve the release check. Items 2, 4 and 7 serve the contest story directly.

## 6. Overlaps flagged to other auditors
- privacy: import scan of Downloads/KakaoTalk (U-03); `docs/ui/*.png` show real course names, timetable, material file names and a real-looking class quote (for example `s1_lecture_light.png`, `notices_banner_*`, `exam_board_*`). The quotes are labelled (합성) but sit next to real course structure. Review before publishing.
- portability: `DEFAULT_ROOT` owner path (`ui/backend.py:37`); config only through `%APPDATA%` TOML.
- engines: Claude-only handoffs (U-09).
- ethics: GSR one-click booking (U-12); no recording-etiquette notice before 녹음 시작.
- security: free-text GSR chat drives a signed-in browser.
