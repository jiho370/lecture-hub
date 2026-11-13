# Lecture Hub — licensing, service terms and packaging audit

Auditor: licensing · Worktree `C:\dev\lecture-hub\.claude\worktrees\contest` (branch contest = main ea616ed) · 2026-11-09
Everything was checked read-only. Working files are in `scratchpad\audit\licensing\` (`installed.json`, `wheel\lecturehub-0.1.0-py3-none-any.whl`, scripts).

## 0. Summary

1. **There is no project license.** The repo has no `LICENSE`, and pyproject has no `license` field. Published as it is, the code is "all rights reserved", so other students may not legally use, change or share it. The contest asks for skills to be made public, which needs a license.
2. **PyMuPDF 2.1 is AGPL-3.0, and it is a heavy dependency.** pyproject asks for `pymupdf>=1.24`, which now installs 2.1. That version hard-requires onnxruntime, networkx, psutil, tabulate and the empty pymupdf4llm and pymupdf_layout packages. Together they take **176 MB of the 391 MB venv**. The app uses PyMuPDF only for four things: page count, plain text per page, the CreationDate metadata field, and rendering one page to PNG. These sit in 6 call sites, and pypdfium2 (Apache-2.0/BSD-3) covers all four. Replacing it lets the project use MIT or Apache-2.0 and makes the download about 170 MB smaller.
3. **Using a Claude subscription from inside the app breaks Anthropic's published rule.** The rule appears on code.claude.com's legal-and-compliance page, updated 2026-02-19: third parties may not "route requests through Free, Pro, or Max plan credentials on behalf of their users". The Q&A helper (`claude -p` with its own system prompt, streamed), the note executor and the GSR chat all use `claude -p` as a backend for the app. That is fine for the owner's own use, but a public app has to ask for an API key (or use Codex or ChatGPT Edu), or keep these features as "open Claude Code yourself" flows.
4. **Three features automate websites, and they should not ship enabled:**
   - The MAI playground through a browser agent, because a free demo is being used as a production speech-to-text backend.
   - The GSR booking, which calls the site's internal APIs, chains 3-hour blocks up to 12 h, and has a daily scheduled auto-book.
   - The Naver Clova Note scraping.
5. **Installing from a wheel breaks the app.** The wheel does contain all web assets, the font, icons, migrations and JS. However, `presets/` and `.claude/skills/` are outside the package, and 4 code paths look for them at `Path(__file__).parents[3]`. All transcription stops with "프리셋이 없습니다", and the Claude buttons open in `site-packages\..\Lib` with no skills found.
6. **Recommendations:**
   - License the project under **MIT**, after the PyMuPDF swap. If the owner won't do the swap, use AGPL-3.0-or-later.
   - Distribute it as a **zip containing an embedded Python** with a first-run setup step in Python, and offer `pipx`/`uv tool` as a second channel for developers. PyInstaller needs a refactor of the 13 `python -m lecturehub` spawns, so it can come later.

## 1. Dependency licenses

All installed versions come from the venv metadata (`installed.json`). Every one is fine for a free, source-available release, **except PyMuPDF**.

| Group | Package (installed) | License | Notes |
|---|---|---|---|
| core | typer 0.28, rich 15, click 8.5, shellingham, markdown-it-py, mdurl, Pygments | MIT / BSD / ISC | permissive |
| core | pyyaml 6.0.3, python-ulid 4.1 | MIT | |
| core | keyring 25.7 (+ jaraco.*, more-itertools, pywin32-ctypes) | MIT / BSD-3 | |
| recorder | numpy 2.5 | BSD-3 (+0BSD, MIT, Zlib, CC0; the wheel bundles OpenBLAS BSD-3 and the GCC runtime with its exception) | ship numpy's LICENSE.txt in a bundle |
| recorder | PyAudioWPatch 0.2.12.9 | Apache-2.0 (a fork of MIT PyAudio; PortAudio uses an MIT-style license) | include NOTICE/LICENSE in a bundle |
| transcribe | httpx, httpcore, h11, anyio, idna | BSD-3 / MIT | |
| transcribe | google-cloud-speech, google-api-core, google-auth, proto-plus, googleapis-common-protos, grpcio (bundles BoringSSL etc.), protobuf, requests, urllib3, charset-normalizer, pyasn1*, opentelemetry-api | Apache-2.0 / BSD / MIT | grpcio's LICENSE (31 KB) lists its bundled code |
| transcribe | cryptography 50 (bundles OpenSSL 3) | Apache-2.0 OR BSD-3 | |
| transcribe | certifi | **MPL-2.0** (file-level copyleft) | OK unmodified. Keep the license and a pointer to the source |
| transcribe | tzdata, websockets | Apache-2.0 / BSD-3 | |
| materials | **pymupdf 2.1** | **AGPL-3.0 or Artifex commercial** | see 1.1 |
| materials | pymupdf4llm 2.1, pymupdf_layout 2.1 | empty shim packages (no license field); the code now lives inside pymupdf (AGPL) | come only with pymupdf |
| materials | onnxruntime 1.31 (48 MB), networkx (16 MB), psutil, tabulate, flatbuffers | MIT / BSD / Apache | pulled in **only** by pymupdf 2.x |
| materials | python-pptx 1.0.2 (+ lxml BSD-3 bundling libxml2/libxslt MIT, Pillow MIT-CMU, XlsxWriter BSD-2) | MIT | |
| materials | olefile 0.47 | BSD-2 | |
| ui | fastapi, starlette, uvicorn, pydantic(-core), jinja2, markupsafe, annotated-* | MIT / BSD-3 | |
| ui | pywebview 6.2.1 (bundles `Microsoft.Web.WebView2.Core/WinForms.dll`, `WebView2Loader.dll`), pythonnet, clr_loader, bottle, proxy_tools | BSD-3 / MIT; WebView2 SDK DLLs are under Microsoft's BSD-style WebView2 SDK license and may be redistributed | uses the **Evergreen WebView2 Runtime**, which comes with Win10/11; don't bundle the runtime |
| whisper (not installed) | faster-whisper → ctranslate2 MIT, tokenizers/huggingface_hub Apache-2.0, onnxruntime MIT, **PyAV (bundles FFmpeg libs)** | MIT/Apache; PyAV's bundled FFmpeg should be checked before any bundle ships it | keep it optional, and leave it out of the student bundle (local Whisper is already forbidden during recording) |
| dev | pytest, ruff, iniconfig, pluggy, packaging | MIT / Apache-2.0 / BSD | not distributed |

Runtime: CPython is PSF-2.0, so an embedded Python zip just has to include Python's LICENSE.txt.

### 1.1 PyMuPDF: replace it with pypdfium2

These are the call sites. Every one is a simple read, and none edits a PDF:

| File:line | Use | pypdfium2 equivalent |
|---|---|---|
| `src/lecturehub/materials/opener.py:163-169` | render page N at width W → PNG | `pdf[i].render(scale=W/page.get_width()).to_pil().save(out)` (Pillow is already installed through python-pptx) |
| `src/lecturehub/materials/extract.py:56-60` | text of every page | `page.get_textpage().get_text_range()` |
| `src/lecturehub/materials/doc_text.py:68-77` | text of a page range + page count | same, plus `len(pdf)` |
| `src/lecturehub/transcription/qa_assist.py:131-135` | text per page | same |
| `src/lecturehub/index/etl_files.py:197-218` | `metadata["creationDate"]` (raw `D:...` string) | `pdf.get_metadata_dict()["CreationDate"]` (same raw format, so the existing regex still works) |
| `src/lecturehub/index/materials_pick.py:69-78` | page count | `len(pdf)` |

The tests and tools also use PyMuPDF to **create** synthetic PDFs, some with Korean text through the built-in `fontname="korea"`:
- `tests/test_assignment_pack.py:26`
- `tests/test_materials_extract.py:13,21`
- `tests/test_etl_files.py:179` (sets creationDate)
- `tests/test_materials_pick.py:132`
- `tools/ui_verify.py:442`
- `tools/ui_headless.py:87`

For these, use **reportlab** (BSD) as a dev-only dependency, with `UnicodeCIDFont('HYSMyeongJo-Medium')` for Korean text without embedding a font, and `canvas.setCreator`/creation-date control for the metadata test. The alternative is to keep pymupdf in the `dev` extra only. AGPL obligations apply when you distribute it, and a dev-only tool is not distributed, but making it dev-only means the app and the license no longer depend on it.

Risk: text-extraction output can differ slightly (spacing, line breaks, reading order). Add a comparison test on synthetic Korean PDFs and re-check the slide-matching tests. **Effort: M.**

Option B: keep PyMuPDF and license the app **AGPL-3.0-or-later**. That is allowed: all other dependencies are AGPL-compatible, and AGPL §13 does not bite because the app is a local UI on 127.0.0.1. The costs:
- the 176 MB stays
- the project becomes harder for others to reuse (SNU units, companies)
- any bundle must ship the AGPL text and an offer of PyMuPDF's exact source

Note that the `COPYING` file in the pymupdf 2.1 wheel is a single line, not the license text, so a bundle would have to add the full AGPL text itself.

### 1.2 Bundled assets

- **Pretendard** (`src/lecturehub/ui/web/fonts/PretendardVariable.woff2`, 2,057,688 B, plus `LICENSE.txt`): SIL OFL 1.1 with Reserved Font Name "Pretendard". This is fine. The file looks like the original, unmodified upstream file, judging by its size; it was added in 6df31de. Rules: never subset or modify it under the name "Pretendard", and keep `LICENSE.txt` next to it. The license already ships in the wheel.
- **App icon** (`src/lecturehub/ui/assets/app.ico/.png`, `tools/icon/*`): the owner's own drawing, made by `tools/icon/make_svgs.py` and exported through VectorCraft. No third-party content.
- **Inline UI icons** (`src/lecturehub/ui/web/index.html:10-36`, `mini.html:32`): 27 stroke icons in the Feather/Lucide style. Several are Feather icons with rounded numbers:
  - `i-gear` = Feather "settings"
  - `i-mini` = Feather "minimize-2" (same geometry)
  - `i-moon` = Feather "moon"

  `i-down`, `i-left` and `i-right` match Lucide chevrons exactly, though shapes that simple are hardly protectable. Feather is MIT and Lucide is ISC; both want their notice kept. **Fix:** add a line in THIRD_PARTY_NOTICES ("some icons adapted from Feather Icons, MIT, © Cole Bemis; Lucide, ISC"). Effort: S.
- **Vendored JS/CSS:** none. There are no CDN loads, and `index.html`/`mini.html` only load the local `app.css`, `german.js` and `app.js`. `app.js`, `app.css`, `german.js` and the injected scripts (`booking/assets/gsr_core.js`, `index/assets/clova_fetch.js`, `transcription/assets/mai_aside.js`, `.claude/skills/mai-transcribe/mai_helper.js`) are all first-party. No file in src/, tools/ or .claude/skills has a copyright or SPDX header from somewhere else.
- **docs/ui/*.png**: these are screenshots of the app. Whether they show real course material is a question for the privacy and ethics auditors, not a code-license question.

### 1.3 External binaries (not Python packages)

| Binary | Used in | License / terms | How a student gets it |
|---|---|---|---|
| ffmpeg / ffprobe | `recorder/finalize.py:41,160`, `recorder/compact.py:42`, `transcription/audio.py`, `live.py`, `captions.py:103`, `index/{join,import_audio,media,media_range}.py` | The owner's copy is the **winget Gyan.FFmpeg full build: `--enable-gpl --enable-version3` = GPL-3.0**. The app runs it as a separate process, so the app itself does not become GPL. | `winget install Gyan.FFmpeg` (do not bundle). If you bundle it, use an **LGPL** build (e.g. BtbN win64-lgpl), which has everything the app uses (libmp3lame, native aac/flac, pcm), and ship its license plus a source link. |
| claude (Claude Code) | `study/note_job.py:118`, `ui/library.py:746,769`, `ui/backend.py:199`, `transcription/qa_assist.py:246`, `booking/claude_cli.py:32`, `booking/chat.py` | Proprietary (Anthropic). Each user needs a paid plan or a Console API key. See §2 for subscription use. | the official installer or winget; it can't be bundled |
| aside (Aside browser CLI) | `booking/aside_cli.py:33-37`, `transcription/mai_aside.py`, `index/clova_fetch.py` | A third-party proprietary browser. I could not find redistribution terms. | the user installs it; don't bundle it. All three features that use it are ones I recommend turning off (§2) |
| gcloud (Google Cloud CLI) | `transcription/captions.py:63-67,193` (reads ADC/config only) | Google SDK terms (mostly Apache-2.0) | Google's installer. It is only needed for the opt-in Chirp captions |
| codex | not called by src (only `executor IN (...,'codex_cli',...)` in `core/migrations/0001_init.sql:263`) | Codex CLI is Apache-2.0 open source; the sign-in falls under OpenAI/ChatGPT Edu terms | `npm i -g @openai/codex` or winget. It is the natural engine for the contest (engines auditor) |
| PowerPoint (COM via `powershell`) | `materials/opener.py:68,105` | needs a Microsoft Office license; it is optional | the user's own Office. Without it the app falls back to text-only extraction, which is fine |
| WebView2 Runtime | pywebview | Microsoft, preinstalled on Win11 | nothing needed |

## 2. Service terms

| Service | How the app uses it | Rating | Notes / fix |
|---|---|---|---|
| Google Gemini API (`transcription/gemini.py`, `index/class_notices.py`) | the user's own API key (keyring/env) | **OK, user's own key** | On the **free tier, Google may use the content to improve its products, and humans may review it.** Sending a professor's lecture audio there raises privacy and copyright issues (ethics overlap). The consent screen should say "free tier = may be used for training; use a billed key to avoid it". The Gemini API terms also require users to be 18+. |
| Gemini Live (`captions.py`, websockets) | same key | **OK, user's own key** | same free-tier note |
| Google Cloud Speech / Chirp 3 (`captions.py:193`) | the user's gcloud ADC and project | **OK, user's own key** | billing is on the user's own project |
| Groq Whisper (`transcription/groq.py:30`) | the user's own key | **OK, user's own key** | the free-tier limits in `presets/whisper_groq.yaml` |
| SNU eTL (`index/etl_sync.py`, `etl_files.py`, `assignment_pack.py:564`) | the official **Canvas REST API** with a personal access token the user makes, read-only GETs, at most every 3 h | **OK** | This is the sanctioned route, not scraping. Mention in the docs that the school can turn tokens off, and that tokens must never be shared. |
| Microsoft MAI playground (`transcription/mai_aside.py`, `mai.py`, `assets/mai_aside.js`, skill `mai-transcribe`) | a browser agent uploads 30-min lecture chunks to a **free consumer demo**, logs in by clicking a saved account, retries after refusals, waits 20 s between chunks | **Likely violates** | I could not find the playground's own terms. Microsoft's AI terms generally ban automated extraction, and the playground is a demo. MAI-Transcribe is offered properly as an **Azure Speech API**. **Fix:** leave it out of the public build, or swap in Azure Speech with the user's own key. |
| Naver Clova Note (`index/clova_fetch.py`, `assets/clova_fetch.js`) | an Aside script sorts the list and downloads the user's **own** notes | **Grey** | It is the user's own data and only downloads. However, Naver's terms (unverified wording) and Korean case law go against macro access. **Fix:** off by default, or replace it with a manual "export from Clova Note → import" flow, which `import_audio` already supports. |
| SNU GSR booking, k-rsv.snu.ac.kr (`booking/*`, `assets/gsr_core.js`) | injects a script that calls the site's internal APIs (`getRoomList → roomForm → getUserCheck → setRoomBooking`), **chains 3-h blocks up to 12 h** (`gsr_core.js:7,198-239`), has a **daily scheduled auto-book** (`booking/store.py:140`), and logs in through SSO autofill | **Likely violates** (fairness / library rules) | The code itself says the site allows "한 번에 최대 3시간" and `booking/slots.py:41` says "하루 3시간". Chaining past that, plus scripted daily booking, gets around a shared-resource limit (ethics overlap). I could not find the official rule online, so the owner should check with the library. **Fix:** leave it out of the public release, or at least drop chaining and scheduled booking. |
| Claude Code subscription from the app (`qa_assist.py:251-256`, `note_job.py:116-125`, `booking/chat.py`, `booking/claude_cli.py:156`) | `claude -p` headless as the app's LLM backend, on the user's Pro/Max login | **Fine for the owner; likely violates for a public app** | The Anthropic Claude Code legal page (2026-02-19) says third parties may not "route requests through Free, Pro, or Max plan credentials on behalf of their users" and that products should use API keys. Two fixes:<br>• The buttons that just **open an interactive Claude Code console** with a project skill (`library.py:739-777`, `backend.py:709-717`) are the user's own use of Claude Code: OK.<br>• The **headless backends** (Q&A helper, note executor, GSR chat) should take an `ANTHROPIC_API_KEY`, or a Codex/OpenAI engine. |
| ChatGPT Edu / Codex (planned) | `codex exec` with the student's own SNU ChatGPT Edu login | **Grey to OK** | Codex CLI with ChatGPT sign-in is the official, supported route for a user's own use. Check whether SNU's Edu workspace has Codex turned on (contest auditor). Do not ship shared credentials. |

## 3. Packaging (wheel check)

I built `lecturehub-0.1.0-py3-none-any.whl` (2.68 MB, 157 entries) with hatchling.

**In the wheel:** all 134 .py files, `ui/web/{index.html, mini.html, app.css, app.js, german.js}`, `ui/web/fonts/{PretendardVariable.woff2, LICENSE.txt}`, `ui/assets/{app.ico, app.png}`, `core/migrations/0001…0007.sql`, `booking/assets/gsr_core.js`, `index/assets/clova_fetch.js`, `transcription/assets/mai_aside.js`. Nothing tracked under `src/lecturehub` is missing.

**Not in the wheel, but read at runtime:**

| What | Code | What happens after a wheel install |
|---|---|---|
| `presets/*.yaml` (4 files) | `src/lecturehub/transcription/presets.py:8` `PRESET_DIR = parents[3] / "presets"` | It resolves to `...\Lib\presets`, so `load_preset` raises "프리셋이 없습니다" for gemini, whisper and mai, and **all transcription fails** (`transcription/cli.py:192,282,341,481`, `ui/backend.py:373`). **Fix:** move the files to `src/lecturehub/transcription/presets/` and read them with `importlib.resources`. Effort: S. |
| `.claude/skills/{assignment, lecture-note, mai-transcribe, qa-pack}` | `ui/library.py:745,768` and `ui/backend.py:714` start Claude with `cwd=parents[3]` (the repo) so it finds the project skills and CLAUDE.md | cwd becomes `...\Lib`, so `/assignment`, `/lecture-note` and `/mai-transcribe` are unknown. The skills also hardcode the owner's paths (`assignment/SKILL.md:18-19`, `lecture-note/SKILL.md:15-16`, `mai-transcribe/SKILL.md:15-16`) and repo docs (`docs/runbooks/assignment_playbook.md`, `transcription_lessons.md`). **Fix:** ship the skills as package data. Run Claude in a per-user app folder (for example `%LOCALAPPDATA%\LectureHub\agent\`) into which the app copies `.claude/skills` and the playbook. Turn PY and ROOT into `lecturehub` and `lecturehub config root`. Also publish them as a Claude Code plugin marketplace in the repo (and as Codex skills for the contest). Effort: M. |
| `docs/runbooks/assignment_playbook.md` | referenced in `index/assignment_pack.py:18,54,622` and `assignment_guides.py:8` (text only) | only the message text names it, but the skill reads it. Ship it with the skills. |
| Owner default root `C:\Users\JH\Documents\대학\26-2` | `ui/backend.py:37`, `transcription/cli.py:12`, `recorder/paths.py:4`, `booking/cli.py:16`, `index/clova_cli.py:15` | portability auditor's lane: on another PC this points at a folder that doesn't exist, so a first-run root picker is needed |
| GUI entry point | no `[project.gui-scripts]`; the app starts with `pythonw -m lecturehub.ui.app` (`ui/app.py:3,864`) | pipx/uv users get no windowless launcher. Add `lecturehub-app = "lecturehub.ui.app:main"`. Effort: S. |
| Metadata | no `license`, `license-files`, `readme`, `authors`, `urls`, `classifiers`; no lockfile; open `>=` pins (so `pymupdf>=1.24` quietly jumped to the 2.x footprint) | add PEP 639 `license = "MIT"` + `license-files`. Ship a `uv.lock` or a hashed requirements file for the bundle. |

Notes on the spawn design, which matter for picking a format:
- The UI starts 13 child processes as `[python.exe next to sys.executable, "-m", "lecturehub", ...]` (`ui/backend.py:40-44, 492, 504, 524, 564, 670, 1074, 1123, 1465, 1506, 1588, 1678`).
- This works unchanged in a venv, pipx or embedded-Python layout.
- It **breaks under PyInstaller**, where there is no python.exe and no `-m`. Supporting it means one dispatch: a frozen console `lecturehub.exe` that takes the same argv, and `console_python()` returning `[exe]` without `-m lecturehub` when frozen.

## 4. Recommendations

### 4.1 Project license

**MIT** (or Apache-2.0 if the owner wants an explicit patent grant), **after replacing PyMuPDF**. Add:
- `LICENSE`
- `THIRD_PARTY_NOTICES.md` (Pretendard OFL, Feather/Lucide icons, and the dependency list from §1, which could be generated with `pip-licenses`)
- a section in the README on services the user must sign up for

If the owner keeps PyMuPDF, choose **AGPL-3.0-or-later**, so the license choice is the owner's call. Either way, don't publish the code without a license.

### 4.2 Replace or make optional

- PyMuPDF → pypdfium2 (M). Use reportlab as a dev-only replacement for the test PDF fixtures.
- Turn off in the public build (feature flags, off by default and hidden): MAI playground automation, GSR booking, Clova Note scraping.
- Claude headless backends → bring your own `ANTHROPIC_API_KEY` or a Codex/ChatGPT Edu engine. Keep "open Claude Code with skill X" as the subscription-friendly path.
- Make extras explicit: a `student` extra = core + recorder + transcribe + materials + ui; `whisper` and `dev` stay separate.

### 4.3 Distribution format for Windows students

AGENTS.md bans new PowerShell scripts, so setup logic lives in Python (or in an Inno Setup script, which is not PowerShell).

| Option | Pros | Cons | Verdict |
|---|---|---|---|
| **Zip with embedded Python** (python.org embeddable 3.12 + pre-installed site-packages + `Lecture Hub.exe` or a `.lnk` to `pythonw -m lecturehub.ui.app`), with an optional Inno Setup wrapper | no Python install, works on Korean usernames, keeps the `python -m` spawns unchanged, easy to rebuild, about 120 MB after the PyMuPDF swap | needs a build script (Python) and code signing to avoid SmartScreen; the embeddable Python needs `._pth` editing; updates mean downloading a new zip | **Recommended for students** |
| pipx / `uv tool install lecturehub[student]` | tiny, standard, easy updates, good for the contest judges and developers | the student must install Python or uv first, uses a terminal, and needs the presets/skills packaging fixes | **Second channel** (README) |
| PyInstaller one-folder | one exe, familiar to users | needs the spawn refactor (13 sites), pythonnet/WebView2 hooks and antivirus false positives; the bundle has to carry every license file | later, if wanted |
| winget manifest | `winget install LectureHub` is nice | needs a signed installer plus moderated review; still needs one of the formats above | after there is a stable installer |
| MSIX / Store | clean install and update | sandbox problems with the loopback recorder, subprocesses and `%LOCALAPPDATA%` writes | no |

Whatever the format: don't bundle ffmpeg, claude, aside, gcloud or codex. A first-run check screen should detect them and give the official install command (`winget install Gyan.FFmpeg`, etc.). If a bundle does include ffmpeg, use an LGPL build and add its license and a source link.
