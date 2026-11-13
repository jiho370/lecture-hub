# Lecture Hub release audit: health (tests, lint, packaging, code health)

Auditor key: `health`. Target: worktree `C:\dev\lecture-hub\.claude\worktrees\contest` (branch `contest`, = main `ea616ed`), read only.
Date: 2026-11-09. All working files are in `scratchpad\audit\health\` (scripts listed in the appendix).
No personal data is quoted in this report; file:line references point to where such data lives.

## 0. Verdict in five lines

1. **The test suite is healthy:** 959 collected, **955 passed, 4 skipped, 0 failed, 0 errors** in 6 min 7 s at BelowNormal. Good evidence for the contest entry: an app built mostly by AI coding agents (Codex, then Claude Code) with spec-ID-named tests that all pass.
2. **Tests are mostly hermetic**, with three leaks: 9 tests read the real Windows Credential Manager, 2 tests list the real Downloads and KakaoTalk folders, and 1 test writes temp files through relative paths under the working directory. They make **no non-loopback network calls** and **never touch the real Recycle Bin**.
3. **Lint is clean** (32 findings with ruff 0.17.4 defaults, 21 auto-fixable, none a correctness bug). The `line-length = 110` setting is not enforced: 2,285 lines are longer.
4. **The wheel builds and installs, but the installed app is not release-ready:** provider presets and Claude skills live outside the package, so transcription and the note/assignment buttons break outside a source checkout. The data root is hard-coded to the owner's folder in 5 modules. The `ui` and `whisper` extras pull heavy dependencies the code never imports.
5. **Code health is good for a one-person project** (0 TODO/FIXME, no dead modules, little module-level state). The debt sits in a few god objects, error handling that swallows exceptions with no logging at all, duplicated helpers, and agent-engine calls spread over 6 places, which is exactly where a Claude/Codex engine abstraction has to go.

---

## 1. Test suite

### 1.1 How it was run
- Runner `scratchpad\audit\health\run_tests.py`, modelled on `scratchpad\run_tests_idx.py`. In the same process it first checks `…\26-2\_lecturehub\recordings` and `…\imports` for a `.recording.lock` without `stop.json`, then prints the newest folders. The run printed 43 recording folders (newest mtime 2026-11-09 15:25) and 6 import folders, and found no active session. Only after that does it start pytest with `creationflags=0x00004000` (BELOW_NORMAL), using the worktree venv with cwd at the worktree.
- Flags: `-p no:cacheprovider`, `--junitxml`, `--durations=40`. Bytecode writing was off: the agent shell passes `PYTHONDONTWRITEBYTECODE=1`, and `PYTHONPYCACHEPREFIX` pointed to scratch as a second guard. Every process therefore compiled from source, so the timings are slightly pessimistic. Afterwards, `git status --ignored` on the worktree shows only `.venv/`, so no `__pycache__`, `.pytest_cache` or stray files were left behind.
- **Observation layer (scratch only):** a `sitecustomize.py` loaded through `PYTHONPATH` into the pytest process and every child Python it starts installs a `sys.addaudithook` observer. It logs per test, and only observes, never blocks:
  - non-loopback `socket.connect`, `getaddrinfo` and `bind`;
  - file events under the user's home outside TEMP and the Python install;
  - writes into the repo and any `$Recycle.Bin` path;
  - lookups of `SHFileOperationW`, `ShellExecuteW` and `MessageBoxW`;
  - `subprocess.Popen`, `os.startfile`, `webbrowser.open` and registry writes.

  A small pytest plugin also wraps the real keyring Windows backend (calls go through unchanged). Self-tests confirmed that the socket events and the `ctypes.dlsym` route fire. `ctypes.call_function` does **not** fire for windll calls on Python 3.12, so Recycle Bin detection relies on the `SHFileOperationW` lookup plus `$Recycle.Bin` path events. Both cover every process the suite starts.
- Limits of the observer: `os.stat`/`exists()` are not audited, and native sockets (grpc C-core, WebView2) bypass Python's socket layer. No test builds a real gRPC or WebView2 client: the Chirp test only builds a config object.

### 1.2 Results
| | |
|---|---|
| Collected | 959 |
| Passed / Skipped / Failed / Errors | **955 / 4 / 0 / 0** |
| pytest time / wall | 367.3 s / 373.4 s (BelowNormal, observer on) |
| Skips | 3 × `tests/test_media_range.py:151` (time.tzset is POSIX only); 1 × `tests/test_ui_security.py:47` (headless Chromium check, Linux only) |
| Tests ≥ 1 s | 59 tests take 164.7 s of the 345 s summed test time (48 %) |

**Slowest tests** (call phase):
| s | test | why |
|---|---|---|
| 7.38 | `test_captions.py::test_CAP_011_chirp_gets_the_course_words_as_phrase_hints` | first import of `google.cloud.speech_v2` (protobuf), no network |
| 6.12 | `test_recorder_class.py::test_STOP_001_real_console_ctrl_c_even_when_started_ignoring_it` | real console + Ctrl+C child |
| 5.80 | `test_recorder_service.py::test_engine_keeps_recording_when_the_app_goes_away` | real engine child process |
| 5.42 | `test_mai_aside.py::test_MAI_ASIDE_002_refusal_is_recorded_retried_once_and_two_stop` | retry/back-off timing |
| 5.10 | `test_recorder_service.py::test_STOP_001_engine_protocol_bookmark_stop_finalize` | engine child + ffmpeg finalize |
| 4.98 | `test_recorder_compact.py::test_another_recording_defers_everything_and_the_next_run_picks_it_up` | real ffmpeg FLAC round trip |
| 4.76 / 4.74 | `test_ui_backend.py::test_record_bookmark_stop_summary` / `::test_reopened_app_reattaches_and_stops` | engine child + finalize |
| 4.47 | `test_media_range.py::test_D057_real_ffmpeg_copy_cut` | real ffmpeg |
| 4.25 | `test_app_ingest.py::test_review_S2_2b_only_a_user_pick_links_high` | real ffprobe/ffmpeg per test |

**Slowest files:** `test_app_ingest.py` 41.0 s (18 tests: each finalizes and probes a real synthetic MP3), `test_recorder_compact.py` 24.9 s, `test_recorder_service.py` 24.0 s, `test_ui_backend.py` 22.8 s (53 tests), `test_migration_v2.py` 17.2 s (52 tests), `test_recorder_class.py` 14.4 s, `test_migration_v3.py` 13.1 s.

### 1.3 What the tests touch outside their tmp dirs
| Kind | Result | Tests / place |
|---|---|---|
| Network (non-loopback, Python sockets, incl. child processes) | **none** | — |
| Real Recycle Bin | **none**: no `SHFileOperationW` lookup in any process, no access to `C:\$Recycle.Bin`. The only `$Recycle.Bin` paths were a synthetic bin under `tmp_path` (`test_discard.py::test_D058_recycle_bin_records_are_read_and_put_back`). `tests/conftest.py:7` (`LECTUREHUB_NO_AUTO_COMPACT=1`) works. | — |
| Real Windows Credential Manager (keyring service `lecturehub`, **read**) | **9 tests** | `test_captions.py::test_CAP_006_cli_runs_a_synthetic_file_in_a_synthetic_root`; `test_ui_backend.py`: `test_courses_and_today_from_timetable`, `test_D061_whisper_after_class_only_with_groq_consent_and_key`, `test_review_A2_course_is_taken_when_recording_starts_not_when_the_app_opened`, `test_engines_overview_counts_whisper_audio_and_mai_chunks`, `test_recording_engines_say_why_a_button_is_off`, `test_engine_start_whisper_blank_course_needs_the_users_yes`, `test_MAI_ASIDE_006_mai_button_uploads_through_aside_without_claude`, `test_source_is_remembered_per_course_from_real_starts` |
| Real home folders (read: directory listing) | **2 tests** list the user's real Downloads and `Documents\카카오톡 받은 파일` | `test_etl_files.py::test_lists_are_fetched_and_each_file_is_told_apart`, `::test_keeping_my_copy_is_remembered_until_etl_changes_again`. Cause: `index/etl_files.py:443` calls `compare(root)` without `look_in`, so `places()` (`etl_files.py:83-86`) falls back to `Path.home()` |
| Owner's real semester path (stat only, found by reading) | 1 assertion | `tests/test_app_ingest.py:168` calls `is_synthetic_root()` on the owner's real path, i.e. `is_file()` on its marker |
| Writes relative to the working directory (repo root) | 1 test (nothing left behind) | `test_ui_backend.py::test_pc_sound_failure_falls_back_to_transcribing_the_mic` tries to write `.pair.json` temp files into `.\m\` and `.\p\`. The folders did not exist, so the write failed as the test expects, but the test would write into the repo if they did |
| External programs | ffmpeg/ffprobe in ≈43 tests (skip-guarded when missing); Node.js (`node --check`, `gsr_core.js` runs) in 13 tests (guarded); Python child processes (recorder engine, probes) in ≈18 tests. **No** `claude`, `aside`, Chrome, PowerShell, `os.startfile`, `webbrowser` or registry writes | — |

Why it matters for a public release: on another student's PC (or in CI), the keyring and Downloads reads make results depend on that machine's secrets and files. Each run also reads the owner's stored API keys into memory. → Finding H-05.

---

## 2. Ruff

`ruff 0.17.4` (from the venv), `ruff check src tests --no-cache`. pyproject sets only `line-length = 110` and no rule selection, so the result depends on ruff's default rule set, which changed between versions (0.17 defaults now include pyflakes, bugbear, pyupgrade, simplify, RUF and FURB rules).

| Rule | n | Where | Note |
|---|---|---|---|
| I001 unsorted imports | 6 | `booking/service.py:7`, `index/assignment_cli.py:2`, `index/calendar_events.py:11`, `index/organize_cli.py:2`, `tests/test_disk_cleanup.py:5`, `tests/test_mai_aside.py:5` | autofix |
| RUF100 unused noqa | 5 | `transcription/mai_aside.py:62`, `transcription/qa_assist.py:620,621`, `tests/test_booking.py:816`, `tests/test_import_audio.py:299` | autofix |
| PIE807 lambda → dict/list | 5 | tests only | autofix |
| FURB167 `re.S` alias | 4 | `transcription/qa_assist.py:95,149,158,160` | autofix |
| RUF012 mutable class default | 3 | tests only | |
| SIM115 `open()` without `with` | 3 | `tests/test_captions.py:93,194,253` | on Windows an unclosed handle can block tmp cleanup |
| SIM102, UP034, PLW1510, S110, TRY004, RUF046 | 1 each | `transcription/cli.py:707`, `tests/test_qa_packs.py:283`, `tests/test_mai_aside.py:155`, `transcription/qa_assist.py:634` (the only silent `except/pass` without a noqa reason), `transcription/qa_packs.py:246`, `transcription/captions.py:88` | |
| **Total** | **32** (15 src, 17 tests), 21 auto-fixable | | |

Extra checks (not in the default set): E501 > 110 chars: **2,285 lines**; E741 ×8, E731 ×4, E402 ×2; bugbear B905 (zip without strict) ×4, B007 ×2; mccabe C901 > 25 in 5 functions (see §4.1). `ruff format --check` would reformat **173 of 199 files**: the code was never formatted with a formatter.
There are no undefined names, unused imports or unused variables, no bare `except:`, and **no TODO/FIXME/XXX/HACK markers anywhere** (src, web, tests, tools).

---

## 3. Packaging smoke test

### 3.1 How it was run
`pkg_smoke.py` runs these steps in one process:
1. The same recording check as the test runner; no active session was found.
2. `git archive HEAD` into scratch, giving 411 files: a clean checkout, not the working folder.
3. `pip wheel --no-deps`, an isolated hatchling build.
4. Two throwaway venvs from the worktree's Python 3.12.10.
5. Every command runs from an empty temp cwd without `PYTHONPATH`; pip cache and TEMP are inside scratch; everything runs at BelowNormal.

The GUI was never started and no audio device was opened. Both venvs, the pip cache and the temp folders were deleted afterwards; the wheel is kept.

### 3.2 Results
| Step | Result |
|---|---|
| Wheel build | OK, 26 s: `lecturehub-0.1.0-py3-none-any.whl`, **2.68 MB**, 157 files (2.06 MB of it is the Pretendard font) |
| Wheel contents | **Present:** web UI (`index.html`, `mini.html`, `app.js`, `app.css`, `german.js`), the font and its `LICENSE.txt`, `app.ico`/`app.png`, 7 SQL migrations, the 3 JS assets. Tests and docs are correctly excluded. **Missing:** `presets/*.yaml` (4 files) and `.claude/skills/*` (4 skills). `lecturehub/ui/__init__.py` does not exist (it works as a namespace package, but is inconsistent) |
| Metadata | Only Name, Version 0.1.0, Summary and Requires-Python ≥3.12. No License, Author, Project-URL, README or classifiers. Entry points: the console script `lecturehub` only, **no GUI script** |
| Base install (no extras) | 15 s; `python -m lecturehub --help` exits 0, because lazy imports keep every optional dependency out of the CLI path |
| Full install `[ui,transcribe,materials,recorder]` | Exit 0 in **261.5 s** (cold cache, ≈130 MB downloaded, BelowNormal). The venv grows from 11.5 to 349.3 MB (**+338 MB, 75 distributions**); `pip check` is clean |
| CLI | 21 top-level commands/groups and 97 command paths. `--help` for each path plus the top level: **99 of 99 exit 0**, 1.8–2.3 s each (≈2 s of imports; typer/rich help rendering alone is ≈0.5 s). `lecturehub.exe --help` works; `version` prints 0.1.0 |
| Package data through the installed package | Web files, font and licence, icons, JS assets and migrations are all reachable through `importlib.resources` and through `ui.app.WEB`/`ui.app.ICON` |
| Fresh root | `db init --root "<tmp>\학기 루트 (합성)"` creates `_lecturehub\lecturehub.sqlite`, so Korean, spaces and parentheses work. `status --root` on the empty root exits 0 |
| **Presets** | `transcription/presets.py:8` resolves `Path(__file__).parents[3] / "presets"` to `<venv>\Lib\presets`, which does not exist, so `load_preset("gemini")` raises **`ValueError: 프리셋이 없습니다`**. `transcribe run` (Google and Whisper), `mai prepare` and the app's quota chip (`ui/backend.py:373-375`) all go through `load_preset`, so **transcription is broken in any non-editable install** |
| **Skills and agent workspace** | `ui/library.py:745,768` and `ui/backend.py:714` treat `parents[3]` as "the repository". In an installed build that is `<venv>\Lib`, which has no `.claude\skills`. As a result, [정리본 만들기], [과제 도우미] and MAI-via-Claude open Claude Code in a folder without their skills |
| **Data root** | `ui/backend.DEFAULT_ROOT` is the owner's path whenever `LECTUREHUB_ROOT` is unset (H-03) |

### 3.3 Where the 349 MB go (sizes from each distribution's RECORD)
| MB | What | Note |
|---|---|---|
| 105.7 | pymupdf 2.1 | `pymupdf>=1.24` has no upper bound. PyMuPDF is AGPL-3.0 (licensing lane) |
| 62.6 | Pulled in **only** by PyMuPDF 2.x: onnxruntime 45.7, networkx 15.6, pymupdf-layout, pymupdf4llm, psutil, tabulate, flatbuffers | Lecture Hub imports none of them |
| 51.7 | numpy | Recorder levels, captions |
| 40.2 | google-cloud-speech stack (grpcio, protobuf, google-auth with cryptography, requests…) | Only used for the opt-in Chirp caption line |
| 28.5 | python-pptx stack (lxml, pillow, xlsxwriter) | |
| 14.1 | fastapi, starlette, pydantic and pydantic-core, uvicorn, jinja2, markupsafe and helpers | **Never imported** |
| 4.0 | pywebview stack (pythonnet, clr-loader, bottle, proxy-tools) | |
| 5.6 | lecturehub itself | |

Dropping the unused web stack and the PyMuPDF 2.x add-ons cuts ≈77 MB (22 %). Moving Chirp into its own extra takes another ≈40 MB out of the default install.

### 3.4 Not covered by a wheel (portability lane)
ffmpeg/ffprobe on PATH (finalize, chunking, silence detection), the WebView2 runtime, Claude Code, Aside, and a Start-menu shortcut. The app currently starts only through the owner's own shortcut (`docs/runbooks/stable_release.md:4`).

---

## 4. Code health ahead of the overhaul

### 4.1 Size and complexity
- `src/lecturehub`: 134 Python files, **25,593 lines**; web UI 4,428 lines; tests 63 files / 15,040 lines (test:code ≈ 0.59); `tools/` 1,505 lines. 1,500 functions, 9 over 100 lines, 80 Typer commands in 15 modules (`transcription/cli.py` alone has 24).
- Lines per package: index 9,636 · transcription 5,088 · ui 4,118 · recorder 2,635 · booking 1,140 · core 1,031 · materials 774 · study 666 · parsers 423.
- Largest files: `ui/web/app.js` 2,769 lines (230 KB, one file, re-renders from `api.state()` polled every 250 ms) · `ui/backend.py` 1,730 · `index/ingest.py` 1,081 · `ui/library.py` 917 · `ui/app.py` 907 · `transcription/qa_assist.py` 854 · `ui/web/app.css` 803 · `transcription/cli.py` 751 · `index/assignment_pack.py` 661 · `transcription/captions.py` 628.
- God objects: `ui/backend.py:258 Backend` (1,465 lines, 95 methods); `ui/app.py:79 Api` (783 lines, **121 public methods exposed to JavaScript** as `window.pywebview.api.*`); `ui/library.py:31 Library` (856 lines, 73 methods).
- Longest/most complex functions:

| Lines | McCabe | Function |
|---|---|---|
| 266 | 39 | `index/lecture_cli.py:12 register` (nested Typer commands) |
| 235 | 49 | `transcription/qa_assist.py:573 run` |
| 218 | **55** | `index/ingest.py:827 _run_index` |
| 149 | 34 | `index/assignment_pack.py:374 build` |
| 136 | – | `index/assignment_cli.py:22 register` |
| 131 | 36 | `transcription/captions.py:411 run` |
| 110 / 106 | – | `index/cli.py:91 register`, `index/schedule_cli.py:40 register` |
| 101 / 100 | – | `index/import_audio.py:353 commit`, `recorder/finalize.py:98 finalize_session` |

### 4.2 Dead code
- **No unreachable modules:** every module is imported by another src module, except the two entry points (`ui/app.py`, run as `pythonw -m lecturehub.ui.app`, and `__main__.py`).
- **Dead CLI registry entries:** `src/lecturehub/cli.py:25-26` lists `lecturehub.canonical.cli` and `lecturehub.ui.cli`. Neither exists, and `_register_all` (`cli.py:40`) skips them silently. The same silence would hide a module accidentally left out of a wheel.
- **Dead dependency groups:** the `ui` extra declares `fastapi`, `uvicorn` and `jinja2`, which are imported nowhere (the media server is stdlib `http.server`). The `whisper` extra (`faster-whisper`) and `presets/whisper_local.yaml` are unused, and local Whisper is forbidden by AGENTS.md rule 7.
- **Superseded adapters still shipped:** `booking/claude_cli.py` (`claude -p --chrome`, kept as fallback since Aside became default, D-069) next to `booking/aside_cli.py`; `transcription/mai.py` (Claude-in-Chrome path) next to `transcription/mai_aside.py`; `index/wav_cleanup.py:37-48` re-exports the recycle-bin functions "for existing callers".
- Modules with no direct test reference: only CLI wrappers (`index/lecture_cli.py`, `assignment_cli.py`, `organize_cli.py`, `quiz_cli.py`, `clova_cli.py`), `parsers/revalidate.py` and `parsers/models.py`. Some of these may be exercised indirectly through the CLI runner.

### 4.3 Duplicated helpers
| Helper | Copies | Places |
|---|---|---|
| "is a recording running?" (`.recording.lock` without `stop.json`) | **7, with different semantics**: 6 briefly take the recorder's own session lock to probe it (the race fixed in `b79705d`, "recorder: start retries the brand-new session lock", came from such a probe); `index/note_pack.py:104` trusts the files alone; `ui/backend.py:238` ignores `stop.json`; `recorder/compact.py:151` also swallows OSError | `recorder/compact.py:151`, `ui/backend.py:238`, `transcription/cli.py:73`, `core/db.py:309`, `index/cli.py:82`, `index/discard.py:68`, `index/note_pack.py:104` |
| Claude Code executable discovery | **6** | `booking/claude_cli.py:26`, `transcription/qa_assist.py:246`, `ui/backend.py:196`, `ui/library.py:746`, `ui/library.py:769`, `study/note_job.py:118` (the last one ignores `LECTUREHUB_CLAUDE_EXE` and `~/.local/bin`) |
| Owner data-root default | **5, three behaviours** | `booking/cli.py:16`, `index/clova_cli.py:15` (hard-coded), `transcription/cli.py:12`, `ui/backend.py:37` (env, else hard-coded), `recorder/paths.py:4` (hard-coded write guard); `core/cli.py:33` and `index/cli.py:70` use env, else the current folder |
| `_sha256(path)` | 11 (two spellings, all streaming) | `index/{app_ingest,archive_copy,clova_fetch,discard,etl_files,import_audio,join,media_range,wav_cleanup}.py`, `materials/extract.py`, `transcription/job.py` |
| `_evidence(...)` | 7 (slightly different) | `index/{app_ingest,discard,holds,ingest,join,media_range,note_attach}.py` |
| `_inside` / `_clock` / `_now_ms` / `_read_json` | 5 / 5 / 4 / 3 | `_inside`: e.g. `index/discard.py:60` = `index/import_audio.py:57` (identical body). `_read_json`: `booking/store.py:41` = `index/class_notices.py:161` (identical body) |
| Console launch of Claude Code with a skill | 3 | `ui/backend.py:709 _open_claude`, `ui/library.py:739 assignment_claude`, `ui/library.py:757 note_claude` |

### 4.4 Modules that only make sense for the owner
Overlaps with the portability and ethics lanes; listed here as code to put behind feature flags or move out of the public build:
- Owner paths: the five data-root defaults above; `tools/ui_verify.py:147`; `tests/test_app_ingest.py:168`.
- Owner-specific features:
  - `ui/memorizer_link.py` + `ui/web/german.js`: the owner's German vocabulary artifact on claude.ai.
  - `ui/exam_pages.py`: links to the owner's claude.ai exam pages; app.js has another hard-coded claude.ai link at `ui/web/app.js:1773`.
  - `booking/*` (~1,140 lines): SNU 관정관 group-study-room booking through browser automation. `RoomService.auto_loop` starts with every app launch (`ui/app.py:883-884`).
  - `index/clova_*`: Naver Clova Note fetch through Aside. The weekly loop is **on by default**: `ui/app.py:633` reads `LECTUREHUB_CLOVA_AUTO` with default `"1"`.
  - `transcription/mai*.py` + `.claude/skills/mai-transcribe`: MAI playground through a browser.
  - The legacy importers for the owner's earlier tools and folder layout (`index/ingest.py` Markdown match tables, `parsers/daglo.py`, `parsers/gemini_transcribe.py`, `index/archive_copy.py` with its `녹음본\<과목>\yy.M.d 과목.mp3` convention).
- Generic and worth keeping for all SNU students: eTL sync (`index/etl_*`), timetable-based recording, transcription with consent, notes and exam prep, the assignment helper, the Q&A helper and live captions.

### 4.5 Risky global state
- Module-level mutable state is small: four locks (`ui/exam_pages.py:35`, `ui/library.py:17-18`, `ui/memorizer_link.py:39`), the CLI registry set (`cli.py:29`) and `__all__` lists. No `global` statements.
- Import-time side effects: `lecturehub/__init__.py:6-7` sets `OPENBLAS_NUM_THREADS`/`OMP_NUM_THREADS` for any process that imports the package. `DEFAULT_ROOT` is evaluated at import from `LECTUREHUB_ROOT` in `ui/backend.py:37` and `transcription/cli.py:12`.
- The recorder's write guard `recorder/paths.py:4-12` (`ensure_writable`) protects only the owner's own path. On any other PC it protects nothing, so AGENTS.md rule 1 ("real semester folder is read-only except `_lecturehub`") is **not enforced** for other users' roots.
- Production code checks for tests: `booking/aside_cli.py:31` and `booking/claude_cli.py:30` return "not found" when `PYTEST_CURRENT_TEST` is set. Other agent call sites (`qa_assist`, `note_job`, `ui/library`) have no such guard; the tests mock them instead.
- Test and verification seams read from the environment in production: `LECTUREHUB_UI_FAKE_ENGINE`, `LECTUREHUB_FAKE_GEMINI`, `LECTUREHUB_UI_NOW`, `LECTUREHUB_UI_MASK`, `LECTUREHUB_UI_SIZE` and `LECTUREHUB_UI_CDP_PORT`. The last one (`ui/app.py:885-887`) opens the WebView2 DevTools port; that is the security lane's call.
- Errors disappear: **61** `except Exception` handlers (60 with `noqa: BLE001`), **20** of which `pass`/`continue` silently, including all four background loops in `ui/app.py:561-641` and `booking/service.py:293-299`. There is **no `logging` use anywhere** (0 imports) and no log file, so a student who hits a bug has nothing to send.
- Concurrency: 38 `threading.Thread` starts and 24 subprocess call sites. Processes coordinate through JSON control files in `_lecturehub` (atomic writes via `core/fileio.py`). That is reasonable, but it is why the 7 different "recording active?" checks matter.

### 4.6 Where a Claude/Codex engine abstraction plugs in
All AI-agent use goes through the Claude Code CLI in four shapes. Gemini adds a fifth JSON call:

| Shape | Call sites | Fits interface |
|---|---|---|
| One-shot JSON | `booking/chat.py:72-76` (`claude -p … --tools "" --output-format json --no-session-persistence --model`), `study/note_job.py:118-125` (`--json-schema`), `index/class_notices.py:86-110` (Gemini `generateContent` with `responseSchema`) | `engine.complete_json(prompt, schema, model)` |
| Streaming session | `transcription/qa_assist.py:246-256`, `:272 ClaudeSession`, `:436` (`--input-format stream-json --output-format stream-json --include-partial-messages`) | `engine.session(system_prompt, model, effort)` |
| Browser agent | `booking/claude_cli.py:148-160` (`claude -p --chrome --allowedTools …`) | optional capability (Aside covers it without an LLM) |
| Interactive skill console | `ui/backend.py:709-717`, `ui/library.py:739-754` (`/assignment`), `ui/library.py:757-777` (`/lecture-note`), started with `cmd /c start … cmd /k claude "<prompt>"` and `cwd = Path(__file__).parents[3]` (the repo) | `engine.open_console(skill, args, workspace)` |
| Skills | `.claude/skills/{assignment,lecture-note,mai-transcribe,qa-pack}/SKILL.md` (outside the package) | engine-neutral skill files shipped as package data and installed into the chosen engine's skill folder |
| Engine availability / model names | `ui/backend.py:193` (`agent` vs `manual` mode), `ui/backend.py:671` (`sonnet/opus/haiku`), `booking/chat.py` `DEFAULT_MODEL`, env `LECTUREHUB_CLAUDE_EXE`, `LECTUREHUB_GSR_MODEL` | `engine.available()`, model alias table per engine |

A `lecturehub/engines/` package (protocol + `ClaudeCode` implementation, later `Codex`), selected in one settings file, would replace the 6 discovery copies and 3 console launchers, and make a ChatGPT Edu / Codex variant a contained change. That is what the contest pitch needs. The engines lane decides what the Codex side looks like; this is only where it attaches.

### 4.7 Refactors: do before the public release vs. skip

**Do before the release (in this order):**
1. Package data: presets and skills inside the package; one resolver for the "agent workspace" (H-01, H-02). *S + M*
2. One root/config resolver; recorder guard relative to the configured root (H-03). *M*
3. Remove dead extras and registry entries; add the GUI entry point, `ui/__init__.py` and an `app` meta-extra (H-04, H-06). *S*
4. Hermetic test fixtures (keyring, env keys, home folders, relative paths) (H-05). *S*
5. `lecturehub/engines` facade over the 4 Claude call shapes (H-09). *M*
6. One helper each for "recording active?", `sha256_file`, `now_ms` and JSON read (H-11). *S*
7. Minimal file logging plus logging in the silent handlers (H-07). *M*
8. CI on windows-latest with ruff, pytest and this wheel smoke test; constraints file (H-08). *S–M*
9. Feature flags for the owner-only features, defaults chosen by the owner (H-10). *M*

**Skip before the release** (high regression risk, no user-visible gain for the contest):
- splitting `app.js`, `Backend`, `Api` and `Library`;
- restructuring `ingest._run_index`, `qa_assist.run`, `captions.run` and the long `register()` functions (complex but well tested);
- a repo-wide `ruff format` (173 files: do it once after the contest, in a single commit);
- replacing the file-based IPC;
- converting nested Typer commands.

---

## 5. Findings

Severity: blocker = the released app does not work for other students; high = a core flow breaks or a safety rule silently stops applying; medium = release quality, maintainability or install cost; low = clean-up. Effort: S < 2 h, M < 1 day, L more.

### H-01 · blocker · Provider presets are not packaged, so transcription fails in any installed build (S)
- **Files:**
  - `src/lecturehub/transcription/presets.py:8`, `presets/*.yaml`, `pyproject.toml:51-52`
  - callers: `src/lecturehub/transcription/cli.py:192-202, 282-291, 341-344, 481-493`, `src/lecturehub/ui/backend.py:373-375`
- **What:** `PRESET_DIR = Path(__file__).resolve().parents[3] / "presets"` assumes a source checkout, but hatch only packages `src/lecturehub`. The smoke test confirmed it: `load_preset("gemini")` raises `ValueError: 프리셋이 없습니다 …\Lib\presets\gemini_transcribe.yaml`.
- **Why it matters:** Google and Whisper transcription, MAI prepare and the quota chip all need presets. A student who installs the wheel, or any frozen build, loses the core feature. Tests miss it because pytest runs from the checkout.
- **Fix:**
  1. Move `presets/` to `src/lecturehub/transcription/presets/` and load it with `importlib.resources.files(__package__) / "presets"`.
  2. Delete `whisper_local.yaml`.
  3. Add a test that loads every preset through `importlib.resources`.
  4. Run the wheel smoke test (`pkg_smoke.py`) in CI.

### H-02 · high · Skills and the "repository" working folder exist only in the owner's checkout, and the skills carry owner paths (M)
- **Files:**
  - `src/lecturehub/ui/library.py:745-753, 768-776`, `src/lecturehub/ui/backend.py:709-717`
  - `.claude/skills/assignment/SKILL.md:18-19`, `.claude/skills/lecture-note/SKILL.md:15-21,46`, `.claude/skills/mai-transcribe/SKILL.md:15-16`
- **What:** The app opens Claude Code with `cwd = Path(__file__).parents[3]` so that `.claude/skills` is found. In an installed build that folder is `<venv>\Lib`, with no skills (verified). The skill files hard-code:
  - the interpreter path in the owner's repo `.venv`;
  - the owner's stable checkout and semester root;
  - in one skill, the owner's Downloads and KakaoTalk folders.
- **Why it matters:** [정리본 만들기], [과제 도우미 → Claude] and MAI-via-Claude break for everyone else. The contest also asks entrants to publish their skills for SNU members, and as written they work only on the owner's PC.
- **Fix:**
  1. Ship the skills as package data, e.g. `lecturehub/agent/skills/…`.
  2. On first run, create an agent workspace (e.g. `<root>\_lecturehub\agent\.claude\skills`, refreshed when the version changes) and launch the console there.
  3. Pass the interpreter and the root to the skills through arguments or environment variables (`LECTUREHUB_PY`, `LECTUREHUB_ROOT`) instead of hard-coding them.
  4. Route this through the engine facade (H-09) so a Codex variant can reuse the same files.

### H-03 · high · The data root is hard-coded to the owner's folder in 5 modules, and the recorder's write guard protects only that folder (M)
- **Files:** `src/lecturehub/ui/backend.py:37`, `src/lecturehub/transcription/cli.py:12`, `src/lecturehub/booking/cli.py:16`, `src/lecturehub/index/clova_cli.py:15`, `src/lecturehub/recorder/paths.py:4-12`; compare `src/lecturehub/core/cli.py:33`, `src/lecturehub/index/cli.py:70`.
- **What:** There are three different fallback behaviours: hard-coded path; env variable, else hard-coded path; env variable, else current folder. `ensure_writable` refuses writes inside the semester folder outside `_lecturehub`, but only under the owner's own path.
- **Why it matters:** On another PC the app and several CLIs default to a path that does not exist. The AGENTS.md rule-1 guard (the real semester folder is read-only) silently stops applying to every other user's data.
- **Fix:**
  1. Add one resolver in `core/paths.py`: `--root` > `LECTUREHUB_ROOT` > a settings file written by a first-run folder picker (e.g. `%APPDATA%\LectureHub\settings.json`). Use it for every CLI default and for the UI.
  2. Change the guard to `ensure_writable(path, root)`, checked against the resolved root.
  3. Add a test that runs the guard against a tmp root.

  The first-run screen belongs to the ux/portability lanes.

### H-04 · medium · Unused and oversized dependencies: ≈77 MB of a 349 MB install (S)
- **Files:** `pyproject.toml:25-37`, `presets/whisper_local.yaml`
- **What:**
  - The `ui` extra installs fastapi, uvicorn and jinja2 (plus starlette, pydantic and pydantic-core: 14.1 MB) that no module imports.
  - The `whisper` extra (`faster-whisper`) is unused, and local Whisper is forbidden by AGENTS.md rule 7.
  - `pymupdf>=1.24` resolves to PyMuPDF 2.1, which now requires onnxruntime, networkx, pymupdf-layout, pymupdf4llm, psutil and tabulate (62.6 MB, none of them used) on top of its own 105.7 MB.
  - google-cloud-speech (≈40 MB) serves only the opt-in Chirp caption line.
- **Why it matters:** Every student pays the install time (261 s from a cold cache) and the disk space, and the licence and supply-chain surface grows (PyMuPDF is AGPL-3.0, see the licensing lane).
- **Fix:**
  1. Delete fastapi/uvicorn/jinja2, the `whisper` extra and its preset.
  2. Bound or replace PyMuPDF. PyMuPDF 1.x had no Python dependencies (verify before pinning); a permissive alternative is the licensing lane's call.
  3. Move google-cloud-speech to a `captions-chirp` extra.
  4. Add an `app` meta-extra = `ui` + `transcribe` + `materials` + `recorder`.

### H-05 · medium · Tests read the real credential store and home folders, and one writes through relative paths (S)
- **Files:** `tests/conftest.py`; the 9 keyring tests listed in §1.3 (`tests/test_ui_backend.py` ×8, `tests/test_captions.py` ×1); `tests/test_etl_files.py:49,137` via `src/lecturehub/index/etl_files.py:83-86,443`; `tests/test_ui_backend.py::test_pc_sound_failure_falls_back_to_transcribing_the_mic`; `tests/test_app_ingest.py:168`
- **What:**
  - 9 tests read the real Windows Credential Manager (keyring service `lecturehub`).
  - 2 tests list the user's real Downloads and KakaoTalk folders.
  - 1 test writes temp files into `.\m\` and `.\p\` under the working directory.
  - 1 test asserts on the owner's real path.
- **Why it matters:** Results depend on each machine's stored keys and files, so a contributor or CI sees different behaviour. Every run also loads the owner's API keys into the test process, and a test can write into the repo.
- **Fix:** add autouse fixtures in `tests/conftest.py`:
  - an in-memory keyring backend (`keyring.set_keyring(...)`);
  - `monkeypatch.delenv` for `GEMINI_API_KEY`, `GROQ_API_KEY`, `LECTUREHUB_ETL_TOKEN`, `LECTUREHUB_ROOT` and `LECTUREHUB_CLAUDE_EXE`;
  - stub `etl_files.places` and the `import_audio` default folders;
  - point `USERPROFILE`/`HOME` at tmp.

  Then use `tmp_path` instead of the relative `m`/`p`, and drop the real path from `test_app_ingest.py:168`. This audit's observer (`plugin/`) can become an optional CI job.

### H-06 · medium · Package metadata and entry points are incomplete, and missing CLI modules are skipped silently (S)
- **Files:** `pyproject.toml:1-11,44-52`, `src/lecturehub/cli.py:16-43`, `src/lecturehub/ui/` (no `__init__.py`)
- **What:**
  - No README/long description, authors, URLs or classifiers.
  - No GUI entry point: the app starts only through the owner's shortcut to `pythonw -m lecturehub.ui.app`.
  - `ui/__init__.py` is missing.
  - `_TRACK_CLI_MODULES` lists two modules that do not exist (`lecturehub.canonical.cli`, `lecturehub.ui.cli`), and `_register_all` skips any missing module silently.
- **Why it matters:** Students cannot find out how to start the app, and a packaging mistake would remove commands silently instead of failing.
- **Fix:**
  1. Add `[project.gui-scripts] lecturehub-app = "lecturehub.ui.app:main"`; pip then creates a console-less `lecturehub-app.exe`.
  2. Add `readme`, `authors`, `urls` and `classifiers` (Windows, Python 3.12).
  3. Add `ui/__init__.py`.
  4. Remove the dead entries and raise on a listed module that is missing, with a test that imports every listed module.

  The licence field is the owner's choice (licensing lane).

### H-07 · medium · No logging, and 20 silent exception handlers, including every background loop (M)
- **Files:** `src/lecturehub/ui/app.py:561-641`, `src/lecturehub/booking/service.py:293-299`, `src/lecturehub/ui/backend.py:705`, `src/lecturehub/transcription/qa_assist.py:634`, plus the other `except Exception` sites (61 in total, 60 marked `noqa: BLE001`)
- **What:** There are zero `logging` imports. Failures in prewarm, the notice scan, the Clova loop, GSR auto-return and the helpers are swallowed.
- **Why it matters:** Once other students use the app, the only possible bug report is "it didn't work". Failing loops can also keep retrying (or keep calling paid services) without anyone noticing.
- **Fix:**
  1. Add `core/log.py` with a rotating file in `<root>\_lecturehub\logs\` (or `%LOCALAPPDATA%\LectureHub\logs` before a root exists).
  2. Call `logger.exception(...)` in each silent handler, without secrets or transcript text.
  3. Add a "로그 폴더 열기" menu item for bug reports.

### H-08 · medium · No CI, no constraints file, open-ended versions, and an implicit ruff rule set (S–M)
- **Files:** `pyproject.toml` (lower bounds only; `requires-python = ">=3.12"`; `ruff>=0.5`; `[tool.ruff]` without `lint.select`); there is no `.github/` folder
- **What:** The dev venv already runs new majors (numpy 2.5, PyMuPDF 2.1, protobuf 7, pywebview 6.2, typer 0.28). ruff's default rule set has changed under the project, and nothing checks a clean install.
- **Why it matters:** A student installing next month can get a different, untested dependency set, and packaging regressions like H-01 go unnoticed.
- **Fix:**
  1. Add GitHub Actions on `windows-latest` with Python 3.12: `pip install -e .[dev,app]`, `ruff check`, `pytest -q` and the wheel smoke test.
  2. Generate `constraints.txt` from a verified venv.
  3. Pin ruff and set `[tool.ruff.lint] select`.
  4. Bound `requires-python` until Python 3.13 is verified.
  5. Optionally add a `slow` marker: 59 tests take 48 % of the 6-minute run.

### H-09 · medium · Agent-engine calls are spread over 6 discovery copies and 4 call shapes, with no single place to add Codex/ChatGPT Edu (M)
- **Files:**
  - `src/lecturehub/booking/claude_cli.py:26-36,148-160`, `src/lecturehub/booking/chat.py:72-76`, `src/lecturehub/study/note_job.py:118-125`
  - `src/lecturehub/transcription/qa_assist.py:246-256,272,436`
  - `src/lecturehub/ui/backend.py:193-200,671,709-717`, `src/lecturehub/ui/library.py:739-777`, `src/lecturehub/index/class_notices.py:86-110`
- **What:** See the table in §4.6.
- **Why it matters:** The contest is about ChatGPT Edu and Codex, and today every feature would need its own Codex branch. Claude discovery also differs per call site: `study/note_job.py` ignores `LECTUREHUB_CLAUDE_EXE` and the default install location.
- **Fix:**
  1. Create `lecturehub/engines/` with `available()`, `complete_json(prompt, schema, model)`, `session(system, model, effort)` and `open_console(skill, args, workspace)`.
  2. Add a `ClaudeCode` implementation that reproduces today's flags, plus a model alias table and one setting (`engine = claude|codex`).
  3. Route every call site through it, and test with a fake engine.

  The Codex implementation itself is the engines lane's design.

### H-10 · medium · Owner-only features run by default in the public build (M, needs the owner's decision)
- **Files:** `src/lecturehub/ui/app.py:627-641` (`LECTUREHUB_CLOVA_AUTO` defaults to "1"), `src/lecturehub/ui/app.py:883-884` with `booking/*`, `src/lecturehub/ui/memorizer_link.py` with `src/lecturehub/ui/web/german.js`, `src/lecturehub/ui/exam_pages.py`, `src/lecturehub/ui/web/app.js:1773`, `src/lecturehub/transcription/mai*.py`, the legacy importers in `src/lecturehub/index/ingest.py`, `src/lecturehub/parsers/daglo.py`, `src/lecturehub/parsers/gemini_transcribe.py`
- **What:**
  - The weekly Clova Note browser check and the GSR auto-return loop start with every launch.
  - Screens link to the owner's claude.ai artifacts.
  - MAI and Clova browser automation, and importers for the owner's earlier tools, are always present.
- **Why it matters:** For other students these features do nothing useful, may drive a browser or a site unexpectedly, and widen the ethics and licensing surface.
- **Fix:** Add a feature-flag section to the settings file (H-03), off by default for new users, and hide disabled features in the UI; or move them into an optional `contrib` package. Which features ship, and which are on by default, is the owner's product choice (ux/ethics lanes).

### H-11 · low · Duplicated helpers, including 7 different "is a recording running?" checks (S)
- **Files:** see §4.3. The recording checks are at `src/lecturehub/recorder/compact.py:151`, `src/lecturehub/ui/backend.py:238`, `src/lecturehub/transcription/cli.py:73`, `src/lecturehub/core/db.py:309`, `src/lecturehub/index/cli.py:82`, `src/lecturehub/index/discard.py:68` and `src/lecturehub/index/note_pack.py:104`. Other duplicates: `_sha256` ×11, `_evidence` ×7, Claude discovery ×6, `_inside` ×5, `_clock` ×5, `_now_ms` ×4, `_read_json` ×3.
- **What and why it matters:** AGENTS rule 7 (no heavy work during a recording) rests on the recording check. Six copies briefly take the recorder's own lock to probe it; the start-up race fixed in `b79705d` came from such a probe. The copies also differ in edge cases: stale lock, `stop.json`, OSError. The other duplicates are harmless but make the overhaul noisier.
- **Fix:** Add `recorder/heartbeat.active_session(root) -> str | None` (one probe policy, one test) and use it everywhere. Add `core/fileio.sha256_file`, `core/fileio.read_json` and `core/timeutil.now_ms`.

### H-12 · low · Lint: 32 default-rule findings, an unenforced line length, unformatted code (S)
- **Files:** the list in §2 (`health/ruff_default.txt`); `pyproject.toml:59-60`
- **What:**
  - 32 findings, 21 auto-fixable, none a correctness bug.
  - E501 is not enabled although `line-length = 110`; 2,285 lines are longer.
  - `ruff format` would change 173 of 199 files.
  - 3 tests open files without `with` (`tests/test_captions.py:93,194,253`).
- **Fix:**
  1. Run `ruff check --fix` with safe fixes only.
  2. Fix the 3 SIM115 cases and the unexplained S110 at `qa_assist.py:634`.
  3. Set `[tool.ruff.lint] select`, and either enable E501 at a realistic width (e.g. 130) or drop `line-length`.
  4. Postpone a repo-wide `ruff format` until after the contest, as one isolated commit.

### H-13 · low · Test seams in production code (S)
- **Files:**
  - `src/lecturehub/booking/aside_cli.py:31`, `src/lecturehub/booking/claude_cli.py:30` (`PYTEST_CURRENT_TEST`)
  - `src/lecturehub/ui/app.py:4-7,872,885-889` (`LECTUREHUB_UI_FAKE_ENGINE`, `_NOW`, `_MASK`, `_SIZE`, `_CDP_PORT`)
  - `LECTUREHUB_FAKE_GEMINI` in `src/lecturehub/transcription/cli.py` and `src/lecturehub/ui/backend.py`
- **What and why it matters:** Production behaviour depends on test-only environment variables. The CDP one opens the WebView2 DevTools port (security lane). This is harmless for the owner but surprising in a public build.
- **Fix:**
  1. Move the pytest guard into `tests/conftest.py`: an autouse fixture that sets `LECTUREHUB_ASIDE_EXE`/`LECTUREHUB_CLAUDE_EXE` to a sentinel.
  2. Gate the UI verification variables behind one `LECTUREHUB_DEV=1` switch.
  3. Open the CDP port only when that switch is set.

### H-14 · low · Complexity hotspots and god objects: skip before the release (L)
- **Files:** `src/lecturehub/index/ingest.py:827`, `src/lecturehub/transcription/qa_assist.py:573`, `src/lecturehub/index/lecture_cli.py:12`, `src/lecturehub/transcription/captions.py:411`, `src/lecturehub/index/assignment_pack.py:374`, `src/lecturehub/ui/backend.py:258`, `src/lecturehub/ui/app.py:79`, `src/lecturehub/ui/library.py:31`, `src/lecturehub/ui/web/app.js`
- **What:** See §4.1.
- **Why it matters:** These slow down every agent and reviewer. But they are well covered by tests, and splitting them now risks regressions right before the contest.
- **Fix:** Leave them for the November entry. Afterwards, split:
  - `Backend` into recorder link, engines and helpers;
  - `Api`, grouping the 121 js_api methods by screen;
  - `app.js` into ES modules per screen.

  Use the existing tests as the safety net.

---

## Appendix: reproduce
- `scratchpad\audit\health\run_tests.py`: recording check + BelowNormal pytest + observer (`plugin\sitecustomize.py`, `plugin\health_audit_plugin.py`). Output: `pytest_out.txt`, `junit.xml`, `audit_logs\*.jsonl`. Summary: `analyze.py` → `analyze_out.txt`.
- `metrics.py`, `classes.py`, `imports_check.py`, `cli_import_chain.py`, `untested.py`, `docstrings.py`: static metrics. `ruff_default.txt`: the 32 findings.
- `pkg_smoke.py`: recording check → `git archive HEAD` → `pip wheel` → base venv and full venv → help, package-data probe, `db init` → `pkg_report.json`. The throwaway venvs, pip cache and temp folders were deleted afterwards; the wheel is kept in `pkg\dist\`.
