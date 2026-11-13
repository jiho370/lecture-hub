# Lecture Hub: portability and first-run audit (contest worktree, 2026-11-09)

Scope: `src/`, `tools/`, `presets/`, `.claude/skills/`, and the runbooks that describe installation.
This was a read-only audit. Nothing was run against the real data root, the keyring or audio devices.
To keep personal data out of this report, the owner's semester folder appears below as
`<OWNER_ROOT>`, meaning a fixed absolute path under the owner's Windows profile ending in `\대학\<term>`.

## 1. Bottom line

Someone other than the owner who installs the app today **cannot get to a first recording without editing files by hand**:

1. Every root default falls back to `<OWNER_ROOT>`, and nothing in the app lets the user pick a data folder.
2. `recorder.toml` must be written by hand in `%APPDATA%`. The only example is in a runbook and uses the owner's paths and the owner's microphone name.
3. The Library, the ingest step after a recording, and the job sync all need a SQLite DB. Only `lecturehub index <root>` creates it, and that command needs a hand-written `시간표.csv` and a folder named like `26-2`.
4. Presets, skills and "open in Claude" all locate the repository through `Path(__file__).parents[3]`, so they only work from an editable source checkout.
5. The published skills (part of the contest submission) hard-code the owner's venv paths, the owner's data root and the owner's Downloads/Edge paths.
6. ffmpeg/ffprobe, Claude Code, Aside and gcloud are needed for whole features. Nothing detects them up front. The user finds out from errors (one of them in English).

Fixing this needs one **settings resolver**, a **first-run wizard**, and **auto-init of the DB/layout**. Section 4 lays these out file by file. Roughly 3–5 days of work in total.

## 2. Hard-coded paths, names and assumptions

| # | Where (repo-relative:line) | What is assumed | Effect for another user |
|---|---|---|---|
| A1 | `src/lecturehub/ui/backend.py:37` | `DEFAULT_ROOT` = env `LECTUREHUB_ROOT` or `<OWNER_ROOT>` | The app root points at a folder that does not exist. `start()` (≈1190) runs `out_dir.mkdir(parents=True)` under another user's profile path. This raises an uncaught PermissionError, or creates a stray tree if the path happens to be writable |
| A2 | `src/lecturehub/recorder/paths.py:4` | `SEMESTER_ROOT = <OWNER_ROOT>`. `ensure_writable()` guards only that folder | The AGENTS §2.1 write guard does nothing on any other PC. Used by recorder compact/finalize/heartbeat/recovery/segments/session |
| A3 | `src/lecturehub/transcription/cli.py:12` | Same owner fallback for `--root` | CLI transcription writes to, or fails on, the owner path |
| A4 | `src/lecturehub/booking/cli.py:16`, `src/lecturehub/index/clova_cli.py:15` | `DEFAULT_ROOT = <OWNER_ROOT>` with no env override | Same problem; cannot be overridden without `--root` |
| A5 | `src/lecturehub/index/cli.py:68-72`, `src/lecturehub/core/cli.py:33` | `--root` envvar `LECTUREHUB_ROOT`, default `.` (cwd) | Run from the wrong directory, this creates `_lecturehub/` in that directory (the four conventions are inconsistent; see A1/A3/A4) |
| A6 | `src/lecturehub/transcription/presets.py:8` | `PRESET_DIR = parents[3]/"presets"` | `pyproject` packages only `src/lecturehub`, so a wheel install has no presets and every transcription fails with "프리셋이 없습니다" |
| A7 | `src/lecturehub/ui/backend.py:709-717`, `src/lecturehub/ui/library.py:745,768` | `repo = parents[3]` is the cwd for `claude` (skills live in `<repo>/.claude/skills`) | Outside a source checkout, "정리본 만들기", the assignment helper and Q&A open Claude in a folder with no skills |
| A8 | `src/lecturehub/ui/backend.py:196-201`, `library.py:768`, `booking/claude_cli.py:26-36` | `claude` from env / PATH / `~/.local/bin/claude.exe` | Three copies of the lookup code. If none matches, the error appears only when a button is pressed |
| A9 | `booking/aside_cli.py:27-37`, `ui/backend.py:187` | Aside at `%LOCALAPPDATA%\Aside\CLI\current\aside.exe` | Acceptable detection, but nothing explains that Aside is optional |
| A10 | `index/ingest.py:40` | `_ABBR` maps the owner's five course names to short codes | Other courses get no short code (falls back silently; IDs become less readable) |
| A11 | `index/ingest.py:184,845`, `index/etl_sync.py` (term prefix) | Term from `re.search(r"\d{2,4}-[12]", root.name)` | A root named `2026 가을` or a summer/winter session fails ("학기를 폴더 이름에서 알 수 없습니다") |
| A12 | `index/holds.py:162` | `questions(..., year: int = 2026)` | Breaks in 2027 |
| A13 | `index/scanner.py` NOTE_FOLDERS, `organize.py:27` | The owner's old folder name for HTML notes | Harmless but owner-specific |
| A14 | `index/matching.py`, `materials_pick.py:28`, `note_pack.py:35,47` | Owner's file naming `yy.M.d 과목[ suffix]`, owner's `강의자료_매칭.md` format, owner course examples | Matching quality drops for other naming styles; no documentation |
| A15 | `core/timeutil.py:8`, `index/etl_sync.py:31`, `index/ingest.py:38`, archive_copy, media_range | KST fixed. Backend clock uses local `.astimezone()` | Times can mismatch when the PC is not set to KST (exchange students, travel). `quota.py` uses America/Los_Angeles and needs `tzdata` on Windows |
| A16 | `transcription/mai.py:31`, `index/clova_fetch.py:30`, `index/etl_files.py:85-86`, `index/import_audio.py:228-230`, `ui/app.py:311` | `%USERPROFILE%\Downloads` and `Documents\카카오톡 받은 파일` | A Downloads folder redirected to OneDrive or another drive is missed (import_audio already handles OneDrive and has an env override; the others do not) |
| A17 | `booking/store.py:26`, `ui/web/gsr_core.js:23-26`, `ui/web/index.html:47` | Owner's preferred GSR rooms (monitor rooms, end rooms, an excluded room) | These are owner preferences presented as fixed rules; the GSR button always shows. Only fits SNU library users anyway |
| A18 | `ui/memorizer_link.py:34`, `ui/web/german.js`, `ui/web/index.html:48`, `ui/web/app.js:1794,2506` | "독일어 암기장" button in the main rail; a personal claude.ai artifact | Owner-only feature shown to every user |
| A19 | `ui/web/app.js:2764` | Missing config shows only a toast | No route to fix it inside the app |
| A20 | `ui/app.py` | `min_size (1100,640)`, starts maximized, `private_mode` WebView2, Clova and notice threads at start | Small laptops (1280×720 at 150% scale is about 853×480 logical pixels) cannot fit the 1100×640 minimum window. The Clova auto-check starts network work unless `LECTUREHUB_CLOVA_AUTO=0` |
| A21 | `captions.py:62-76,103` | gcloud config from `%APPDATA%\gcloud`; bare `ffmpeg` | Chirp fails without gcloud ADC, with a weak message |
| A22 | `.claude/skills/lecture-note/SKILL.md:15-16,46,57,67` | PY = owner's stable clone venv, ROOT = `<OWNER_ROOT>`, owner Downloads, fixed Edge path; the example JSON looks like real class content | A published skill that does not run for anyone else, plus a privacy overlap |
| A23 | `.claude/skills/assignment/SKILL.md:3,18-19` | PY/ROOT owner paths; triggers include an owner course short name and a real eTL assignment id; depends on `docs/runbooks/assignment_playbook.md` and a third-party humanize plugin | Same, plus overlaps with ethics and licensing |
| A24 | `.claude/skills/mai-transcribe/SKILL.md:15-16,22,47` | PY/ROOT owner paths; consent `*` assumed; owner's Chrome policy note | Same |
| A25 | `.claude/skills/qa-pack/SKILL.md` | Examples and terms from the owner's own course project | Reads as owner-specific |
| A26 | `tools/ui_verify.py:30,32,147`, `tools/extract_mockup_css.py:9` | `C:\dev\_plan\…` mockup, owner root default, venv | Dev-only; not a blocker, but it leaks paths if the tools are published |
| A27 | `docs/runbooks/stable_release.md`, `docs/runbooks/recorder_quickstart.md:18-26` | Stable clone in a fixed `C:\dev` path, hand-made shortcuts, owner mic name | The only install docs describe the owner's machine |
| A28 | `src/lecturehub/cli.py` | Lists modules that do not exist (`lecturehub.ui.cli`, `lecturehub.canonical.cli`) and skips them silently | Masks a real import error in a broken install |
| A29 | whole UI | Korean only | Acceptable for an SNU contest. Say so in the submission; keep strings in one place if English is planned |

## 3. Fresh start, step by step (no config, empty folder, no keys or tools)

Traced from the code. Commands were not executed against any real profile.

1. **Install**: `pip install -e ".[recorder,transcribe,ui,materials]"` from a git clone is the only working path. A wheel loses the presets (A6). No shortcut is created; `tools/shortcut_app_id.py` only stamps an existing `.lnk`.
2. **Launch** (`pythonw -m lecturehub.ui.app`): `Backend.__init__` loads `recorder.toml`. The file is missing, so `config_error` is set, `root = DEFAULT_ROOT = <OWNER_ROOT>` and `out_dir = <OWNER_ROOT>/_lecturehub/recordings`. The UI shows one toast with the config path. **Stuck**: there is no settings screen (the gear icon in `index.html` is unused).
3. `find_running_session(out_dir)` gets a missing folder (OK). `resume_jobs` starts `sync-jobs`/`archive-copy`/`wav-cleanup`, which fail on the missing DB (logged, harmless). The Clova and notice threads start network calls.
4. **Courses**: empty (no `시간표.csv`). The Library shows "색인된 라이브러리가 없습니다. lecturehub index로 먼저 색인하세요." **Stuck**: there is no button to do it.
5. **Record**: `start()` runs `out_dir.mkdir(parents=True)` on `<OWNER_ROOT>`. This raises a **crash-level** PermissionError (another user's profile) or creates a stray `C:\Users\<owner>\…` tree. The recorder's write guard compares against the same hard-coded path (A2).
6. Suppose the user writes `recorder.toml` by hand (out_dir, timetable, device_name). The root is now `timetable.parent`, but `out_dir` is separate. If they differ, `app_ingest.py:154` (`root = session_dir.parent.parent.parent`) works out the wrong root.
7. **After recording**: `ingest-app` needs the DB ("색인된 DB가 없습니다…"). The recording stays unlinked until the user runs `lecturehub index <root>`, which needs a valid `시간표.csv` (폴더,과목,요일,시작,종료) and a root named `yy-N` (A11).
8. **Linking**: `index/media.py probe_media` needs **ffprobe**. Without it, linking fails with the English message "ffprobe unavailable". Finalize falls back to WAV (large files). Transcription gives a good Korean hint (`transcription/audio.py:35`).
9. **Transcription**: Gemini/Groq keys come only from env or keyring. Nothing in the app lets the user enter them (only the eTL token can be entered in-app). MAI needs Aside or Claude in Chrome. Chirp needs gcloud ADC plus a project. Consent dialogs work.
10. **Claude features** (notes, assignment, Q&A, GSR chat): need `claude` on PATH or in `~/.local/bin`, plus repo skills (A7). The skills then use the owner's PY/ROOT (A22–A24), because the app passes only an id.
11. **Personal-data exposure on first run**: none of the owner's data ships in the package. The owner's paths, the owner's room preferences and the owner's memorizer button do appear in the UI and the skills. The private artifact URL stays in the data root (good).

Crash/stuck list: step 2 (no setup), step 4 (no index button), step 5 (mkdir on the owner path), step 6 (root/out_dir divergence), step 7 (no DB), step 8 (ffprobe), step 9 (no key UI), step 10 (skills run against the owner's root).

## 4. Proposed setup design

### 4.1 Where settings live
- **Per user, per machine**: `%APPDATA%\LectureHub\settings.toml`, with `data_root`, `semester` (name, start/end dates, term code), `device_name`, `features` (memorizer, gsr, clova, captions), `tools` (detected paths for ffmpeg, claude, aside, gcloud), `timezone` (default `Asia/Seoul`), `skills_dir`. Migrate the existing `recorder.toml` into it on first launch, keeping the old path readable so the owner's setup does not break.
- **Secrets**: keyring only (existing service names), entered and tested in the wizard. Never written to the file.
- **Per semester (data folder)**: `<root>/_lecturehub/` as today, plus `시간표.csv` written by the wizard.
- Env overrides (`LECTUREHUB_ROOT`, `LECTUREHUB_RECORDER_CONFIG`, …) keep working and take precedence, which keeps tests stable.

### 4.2 First-run wizard (in the WebView, shown when settings are missing or invalid)
1. **Data folder**: pick or create (default `Documents\Lecture Hub\<YYYY-N>`); check that it is writable; create the layout (`녹음본/`, `전사본/`, `_lecturehub/`).
2. **Semester**: name, term (1/2/summer/winter), start/end dates. Stop parsing the term from the folder name.
3. **Courses and timetable**: an editable table (folder, course, day, start, end), optionally pre-filled from eTL (Canvas `/api/v1/courses?enrollment_state=active` after the token step). The wizard writes `시간표.csv` and runs `db init` plus `index` in the background.
4. **Microphone**: list devices, run a 3-second level test, save `device_name`.
5. **Tools**: detect ffmpeg/ffprobe, claude, aside and gcloud with one shared `core/tools.py`. Show found/missing with install hints (`winget install Gyan.FFmpeg`, etc.) and which features each enables.
6. **Engines and keys**: Gemini, Groq and eTL token entry, with a "test" button (a small, non-audio request) and storage in keyring. Optional; features without keys stay disabled with a clear label.
7. **Consent**: per provider, explained once (ConsentStore already exists).
8. **Optional features**: toggles for the German memorizer, GSR booking (SNU library), Clova, live captions. Off by default for new users.

Add a **Settings** screen (behind the existing gear icon) that reopens any step.

### 4.3 Code changes, file by file
- **new `src/lecturehub/core/settings.py`**: `load()/save()`, `data_root()` (env, then settings, then error; **never** an owner path), `semester()`, `features()`. A single source used everywhere.
- **new `src/lecturehub/core/tools.py`**: `find_ffmpeg/ffprobe/claude/aside/gcloud()` plus a `status()` dict. Replaces `ui/backend.py:196-201`, `library.py:768`, `booking/claude_cli.py`, `booking/aside_cli.py`, and the bare `ffmpeg` in `captions.py:103`.
- `ui/backend.py`: drop `DEFAULT_ROOT`; when settings are missing, return `needs_setup` from `init_info` and refuse `start()`. Always derive `out_dir` from `data_root` (or validate that it lies under it). Add wizard API methods (`setup_status`, `setup_save`, `test_key`, `mic_test`, `detect_tools`, `init_semester`).
- `recorder/paths.py`: `ensure_writable()` checks against `settings.data_root()`. Remove `SEMESTER_ROOT` (keep the test monkeypatch path working through the resolver).
- `transcription/cli.py`, `booking/cli.py`, `index/clova_cli.py`, `index/cli.py`, `core/cli.py`: one shared `RootOption` built on the resolver (envvar `LECTUREHUB_ROOT`; the default comes from settings, not cwd or the owner path).
- `index/ingest.py`: the term comes from settings (fall back to the folder regex; accept summer/winter). Make `_ABBR` data driven (settings or a derived ASCII slug). `lecture_cli` `_library`: auto `db init` when the DB is missing instead of failing.
- `index/holds.py:162`: `year` defaults to the semester year or today.
- `transcription/presets.py`: move `presets/` into `src/lecturehub/presets/` and load with `importlib.resources`; add package-data in `pyproject.toml`.
- Skills: the app passes `--root`, `LECTUREHUB_ROOT` and `LECTUREHUB_PY` (sys.executable) when it opens Claude. The SKILL.md files read `$LECTUREHUB_ROOT`/`$LECTUREHUB_PY`, with no literal paths. Remove the owner's Downloads/Edge paths (use `core/tools`), the real assignment id, owner course triggers and the realistic-looking examples. `skills_dir` comes from settings, so packaged installs can ship the skills under package data.
- `ui/web/index.html`, `app.js`, `german.js`, `gsr_core.js`, `booking/store.py`: hide the memorizer/GSR buttons behind `features`. Move room preferences into GSR settings (defaults empty or neutral).
- `index/media.py`: give the ffprobe-missing message in Korean with the install hint, and report it in `setup_status`.
- `core/timeutil.py` and the other `_KST` copies: one `APP_TZ` from settings (default Seoul). Make the Backend clock use it too. Add `tzdata` to the dependencies.
- Downloads lookups: one helper using `SHGetKnownFolderPath(FOLDERID_Downloads)` (handles OneDrive and redirection), plus the existing env override.
- `ui/app.py`: lower `min_size` (for example 960×600) or make the layout responsive; start the Clova/notice threads only when those features are enabled and configured.
- `cli.py`: remove the phantom module names, or log them.
- Install: add a `lecturehub setup-shortcut` command that creates a Start-menu `.lnk` with the AppUserModelID (reuse `tools/shortcut_app_id.py`). How the app is packaged for the contest (pip, zip with an embedded Python, PyInstaller, MSIX) is the owner's call (D-012 still says 미정).
- Docs: a new `docs/INSTALL.md` for general users. Keep `stable_release.md` as the owner's own workflow, marked as such.

### 4.4 Rough effort
settings + tools resolvers and root unification: M · wizard + settings screen: L · presets/skills packaging: M · DB auto-init and term/semester from settings: M · feature flags: S–M · small fixes (year, KST, Downloads, min size, messages): S each.

## 5. Overlaps with other auditors
- **privacy**: skill examples that look like real class content (A22); owner paths in published skills/tools (A22–A26); the GSR room preference script came from the owner's private folder.
- **licensing/packaging**: presets missing from the wheel (A6); third-party humanize plugin dependency in the assignment skill; packaging decision D-012.
- **engines**: key entry only through env/keyring; Chirp/gcloud detection; ffmpeg dependency.
- **security**: the write guard is a no-op off the owner's PC (A2); `cmd /c start … cmd /k claude <prompt>` in `_open_claude` builds a shell string.
- **ethics**: the assignment skill's humanizer step and real assignment trigger.
- **ux**: no settings screen, Korean-only, toast-only config error, minimum window size.
- **health**: phantom CLI modules (A28); background jobs failing silently on a missing DB.
- **contest**: the submission says skills are public, but they do not run outside the owner's machine.
