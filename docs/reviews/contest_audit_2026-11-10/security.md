# Lecture Hub: security audit (contest / public-release lane)

Worktree: `C:\dev\lecture-hub\.claude\worktrees\contest` (branch `contest` = main ea616ed). Read-only review, 2026-11-09.
No personal data is quoted here. Locations are given as file:line.

## Summary

The app is in better shape than most desktop hobby projects. The 2026-11-05 review is visible in the code:
- the note iframe is sandboxed and gets a CSP;
- `javascript:` links are blocked;
- `open_path` has a blocklist;
- consent uses one-time native-dialog tokens;
- the eTL token stays on its own host;
- downloads are https-only;
- zip extraction is capped;
- subprocess calls almost always use argument lists;
- headless Claude runs with `--tools ""` and the prompt on stdin.

I swept all ~120 `innerHTML` sites in `ui/web/app.js` with a scanner and found no XSS sink for eTL notices, file names, transcripts or notes.

There are **no blockers**. The main issues before a public release:
1. The "never run programs" rule is applied in only one of the four "open" paths. The rule is a blocklist where an allowlist is needed.
2. Files downloaded from eTL, and files unpacked from zips, get no Mark-of-the-Web.
3. Claude is launched through `cmd /c start … cmd /k claude "<prompt>"`, and the booking chat passes `-p <prompt>`. With an npm `claude.cmd` this opens cmd.exe re-parsing (the BatBadBut class).
4. Some js_api methods take raw paths from page JS (`master`, `folder`). Consent for Whisper/MAI can be passed as `consent=true` with no token.
5. There is no CSP on the main window, so any future XSS gets the whole js_api (open/exec files).

| ID | Title | Severity | Effort |
|---|---|---|---|
| SEC-01 | Three open paths bypass the "never run programs" rule | medium | S |
| SEC-02 | `open_path` blocklist is incomplete; needs an allowlist | medium | S |
| SEC-03 | No Mark-of-the-Web on eTL downloads / zip extracts; any file type accepted | medium | S |
| SEC-04 | Claude launched via `cmd /c start` and `-p <prompt>` argument (BatBadBut, newline truncation) | medium | M |
| SEC-05 | js_api accepts arbitrary `master` / `folder` paths; tokenless consent for blank course | medium | S–M |
| SEC-06 | No CSP on the main window; one unescaped booking attribute; NOTE_CSP allows remote images | low | S |
| SEC-07 | PATH / current-directory hijack of ffmpeg, claude, aside, browser | low | S |
| SEC-08 | `transcript_save` writes to any folder from JS | low | S |
| SEC-09 | Gemini Live API key in the WebSocket URL query | low | S |
| SEC-10 | Informational / hardening items | low | S |

---

## SEC-01: three open paths bypass the "never run programs" rule (medium, S)

**Where**
- `src/lecturehub/materials/opener.py`, lines ~125, 133, 141, 143: `os.startfile(path)` runs for any suffix.
- `src/lecturehub/ui/library.py` ~545: `open_material` checks the path is under the root only. It does not apply `BLOCKED_OPEN_SUFFIXES`.
- `src/lecturehub/ui/backend.py` ~1717: `open_folder` checks the path is under root/`_lecturehub`, then calls `os.startfile`. It never checks that the path is a directory.
- Assignment-pack open paths that hand files under `_lecturehub/assignments/<slug>/sources` to the same opener.

**What is wrong.** `Api.open_path` (`ui/app.py`) refuses .exe/.bat/.lnk/... (test SEC_004). The other three ways of opening a file call `os.startfile` directly. Today the UI passes them only scanner-indexed documents (`index/scanner.py` MATERIAL_EXTENSIONS), or folders. But each one is a js_api method that takes a path.

**Exploit.**
1. A classmate shares an assignment zip. It contains `제출양식.pdf.bat`, or a `.lnk` whose target runs PowerShell.
2. `assignment_pack.unzip` extracts it under `_lecturehub/assignments/.../sources`. This is inside the allowed area.
3. Either path leads to execution:
   - Any page-JS bug (or the user clicking a source in a list built from that folder) calls `open_folder`/`open_material` with that path.
   - A future UI change lists `sources` files through these methods.
4. `os.startfile` runs it.

The same applies to an eTL-downloaded `.exe` in a course folder (see SEC-03).

**Fix.** Add one helper, e.g. `core/safe_open.py: open_document(path, root)`:
- resolve the path, require `is_relative_to(root)`;
- require that the suffix is in an **allowlist** (pdf, ppt/pptx/pps/ppsx, hwp/hwpx, doc/docx, xls/xlsx/csv, txt/md, html (opened in the app, not the shell), png/jpg/gif/webp, mp3/m4a/wav/flac/mp4);
- refuse everything else with the existing "열지 않습니다" message.

For `open_folder`, require `path.is_dir()`, or open the parent with `explorer /select,`.

Route `opener.open_material`, `library.open_material`, `backend.open_folder`, the assignment open and `Api.open_path` through the helper. Extend test SEC_004 to all four entry points.

## SEC-02: the `open_path` blocklist is incomplete (medium, S)

**Where.** `src/lecturehub/ui/app.py`, `BLOCKED_OPEN_SUFFIXES`.

**What is wrong.** The list covers exe/bat/cmd/lnk/url/hta/js/vbs/ps1/msi/scr and similar. It misses other types that Windows runs or that lead straight to code execution:
- scripts and executables: `.py .pyw` (Python is installed on this machine), `.chm`, `.msc`, `.cpl`, `.xll`, `.wsc .sct`, `.jnlp`, `.xbap`, `.application`, `.appref-ms`;
- web archives and links: `.mht .mhtml`, `.website`;
- installers, packages, shells and settings: `.rdp`, `.diagcab`, `.appx .msix .appinstaller`, `.wsb`, `.library-ms .search-ms .searchConnector-ms .settingcontent-ms`, `.theme .themepack`;
- disk images that auto-mount: `.iso .img .vhd .vhdx`;
- macro documents: `.docm .xlsm .pptm .dotm`.

A blocklist cannot keep up.

**Exploit.** A course folder (or a zip, or an eTL attachment) holds `notes.chm` or `slides.pyw`. The UI's "열기" on that file calls `open_path`. The file is not on the list, so `os.startfile` runs it.

**Fix.** Replace the blocklist with the allowlist from SEC-01. The test should assert that an unknown suffix is refused.

## SEC-03: no Mark-of-the-Web on downloaded files; any type accepted (medium, S)

**Where**
- `src/lecturehub/index/etl_files.py`: download to `.part`, then a no-clobber move into the course folder.
- `src/lecturehub/index/assignment_pack.py`, `unzip`.

**What is wrong.** Files fetched with urllib, and files extracted with zipfile, have no `Zone.Identifier` alternate data stream. So Windows SmartScreen, Office Protected View and the "this file came from the Internet" prompt never apply.

The checks that exist are sound: `_safe_name` rejects separators, `..`, control characters and a trailing dot, and paths are resolved inside the course folder. But they accept any extension. They also do not reject reserved device names (`CON`, `NUL`, `COM1`, `LPT1`, …), which cause odd failures rather than an exploit.

**Exploit.**
1. A compromised TA account, or a course page with student uploads, attaches `과제양식.docm` (macro), or a `.exe` with a document icon.
2. eTL sync drops it into the course's 강의자료 folder with no MotW.
3. The user opens it from Explorer. Office opens it as a trusted local file with no Protected View, so macro-blocking-for-internet-files does not apply. A .exe gets no SmartScreen check.

**Fix**
- After every eTL download and zip extraction, write `<file>:Zone.Identifier` with this content (a few lines of code, no dependency):
  ```
  [ZoneTransfer]
  ZoneId=3
  ReferrerUrl=<eTL course URL>
  HostUrl=<file URL>
  ```
  Extracted zip members inherit the zip's zone.
- Keep executable and macro types out of course folders, or put them in a `_격리` subfolder and show a notice. A suffix list is enough here because it only decides "warn", not "allow".
- Add reserved-name rejection to `_safe_name`.

## SEC-04: Claude launch goes through cmd.exe re-parsing (medium, M)

**Where**
- `src/lecturehub/ui/backend.py` ~715 `_open_claude`: `subprocess.Popen(["cmd","/c","start",title,"cmd","/k",claude,prompt])`.
- `src/lecturehub/ui/library.py` ~739–777 `assignment_claude`, `note_claude`: same pattern with `"/assignment {ref}"` and `"/lecture-note {lecture_id}"`.
- `src/lecturehub/booking/claude_cli.py` and `booking/chat.py`: `claude -p <prompt>`, where the prompt holds user chat text, booking-site rows and history.
- `_claude_exe()` = `LECTUREHUB_CLAUDE_EXE` or `shutil.which("claude")` or `~/.local/bin/claude.exe`.

**What is wrong.** An argument list does not protect you once cmd.exe is in the chain:
- `cmd /c start … cmd /k <args>` hands the rebuilt command line to cmd.exe, which re-parses `& | < > ^ %`.
- If `claude` resolves to an npm shim (`claude.cmd`, common on Windows installs), CreateProcess runs it through cmd.exe. Python's `list2cmdline` does not escape for cmd, so the same re-parsing applies. This is the BatBadBut class (CVE-2024-24576 family).

Newlines in a `-p` argument also cut the prompt short at the shim.

Today `job_id`, `ref` and `lecture_id` come from the app's own DB, so the `/c start` paths are not exploitable yet. But they depend on that holding. The booking chat path does put untrusted text in the arguments:
- the user's own message;
- rows scraped from the booking website;
- Claude's own earlier replies.

**Exploit.** Claude is installed via npm, so `claude.cmd` is found first. The booking site, or a prompt-injected earlier answer, returns a room name containing `" & powershell -enc … & "`. `chat.py` puts it into the `-p` argument. cmd.exe runs the injected command with the user's rights. Even without an attacker, a multi-line chat message is silently cut at its first line.

**Fix**
- Booking: send the prompt on **stdin**, as `study/note_job.py` and `transcription/qa_assist.py` already do (`-p` with input=..., `--tools ""`, `--strict-mcp-config`, `--setting-sources ""`).
- Interactive launches: drop `cmd /c start`. Use `subprocess.Popen([claude_exe, prompt], creationflags=subprocess.CREATE_NEW_CONSOLE)`.
- Resolve `claude` to a real `.exe`. If only a `.cmd` shim exists, run `node <cli.js>` directly, or refuse and explain.
- Validate `job_id`, `ref` and `lecture_id` against a strict regex (`^[A-Za-z0-9:_-]{1,64}$`) before building the prompt.
- Add a test that a `ref` containing `&` is refused.

## SEC-05: js_api trusts raw paths and tokenless consent (medium, S–M)

**Where**
- `src/lecturehub/ui/backend.py` `engine_start(engine, master, course, consent, language)`, `transcription_check` / `transcription_start` (`master`).
- `qa_start(folder, …)`.
- `src/lecturehub/ui/app.py`, the wrappers.

**What is wrong**
- `master` can be any path. Nothing checks that it lies under the root's recordings or imports folders.
- For a named course, the stored consent for that course is reused, whatever file is sent.
- For a **blank course** (asked each time), Whisper/MAI start with `consent=true` from page JS and no native-dialog token. Only the google path checks the token (test SEC_006 covers google and gemini only).
- `qa_start` passes any `folder` to the Q&A helper as `--folder`.

Consent here means "I agree this recording's audio is sent to an external STT provider" (Groq, Google, Microsoft MAI). That is exactly what the token system was built for.

**Exploit.** One small XSS, or a hostile note that escapes the sandbox later, calls `pywebview.api.engine_start("whisper", "C:\\Users\\<u>\\Documents\\private.m4a", "", true, "ko")`. Any audio file on disk is uploaded to Groq, with no dialog. The same can be done with a course that already has stored consent.

**Fix**
- Resolve `master` and require it under `root/recordings`, the import folder, or a path the user picked in the native file dialog this session (keep a set of picked paths in `Api`).
- Require the `consent_confirm` token for every once-only (blank-course) start, for all engines.
- Limit `qa_start` `folder` to under the root.
- Extend SEC_006 to whisper/mai/qa.

## SEC-06: main-window CSP, one unescaped attribute, NOTE_CSP gaps (low, S)

**Where**
- `src/lecturehub/ui/web/index.html` and `mini.html`: no `Content-Security-Policy`.
- `ui/web/app.js` ~2162: `data-alt-start="${hm(a.start)}"`. `hm()` returns any value that is not 4 characters long unchanged.
- `src/lecturehub/booking/service.py`: the runner result (`alternatives`) is stored in job state without validation.
- `app.js` `NOTE_CSP`: has `script-src 'none'` etc., but no `default-src` / `img-src` / `style-src`.

**What is wrong / why it matters.** The js_api is very broad (open files, start uploads, write files, launch Claude), so any XSS in the main window is close to code execution. `esc()` is used consistently. The one gap is the booking alternatives attribute, whose value comes from Claude-in-Chrome scraping a website. `gsr_core.js` normally produces numeric `toHHMM` values. But a prompt-injected or malformed runner result with `start: '"><img src=x onerror=…>'` would reach that attribute.

The note iframe has no scripts, but notes can still load remote `<img>` and CSS. A note HTML from an untrusted source can ping an external server whenever it is opened (tracking or IP leak).

**Fix**
- Wrap the attribute: `esc(hm(a.start))`.
- In `service.py`, check that alternatives are `HH:MM` strings matching `^\d{2}:\d{2}$`.
- Add `<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data: http://127.0.0.1:*; media-src http://127.0.0.1:*; object-src 'none'; base-uri 'none'; frame-src 'self'">` to index.html and mini.html. Check this against pywebview's loopback origin and the media server port. Move any inline handlers to listeners first.
- Add `default-src 'none'; img-src data: 'self'; style-src 'unsafe-inline' 'self'; font-src 'self' data:` to `NOTE_CSP`.

## SEC-07: PATH / current-directory hijack (low, S)

**Where**
- `src/lecturehub/transcription/captions.py:103`: bare `"ffmpeg"`.
- `shutil.which("claude")` (backend, `qa_assist.py:246`, booking).
- `which` for aside (`booking/aside_cli.py`) and msedge/chrome (`ui/exam_pages.py`, `ui/memorizer_link.py`).
- Other ffmpeg call sites.

**What is wrong.** On Windows:
- `shutil.which` and CreateProcess search the **current directory** first, unless `NoDefaultCurrentDirectoryInExePath` is set.
- `which` also accepts `.cmd`/`.bat` through PATHEXT, which feeds SEC-04.

If the app is started from a folder an attacker can write to (a Downloads folder holding an extracted zip, or a shared course folder), a planted `ffmpeg.exe` or `claude.cmd` runs.

**Fix**
- At startup, set `os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"` and `os.chdir` to the app's folder.
- Resolve tools once to absolute paths and record them in settings.
- Prefer `.exe` over `.cmd`/`.bat`.
- Show the resolved paths on the setup screen.

## SEC-08: `transcript_save` writes to any folder (low, S)

**Where.** `src/lecturehub/ui/app.py`, `transcript_save(…, folder)`, followed by `explorer /select`.

**What is wrong.** The target folder comes from page JS. Only `.txt` is written, so the impact is limited. Still, one XSS could fill the Startup folder with junk text or overwrite a user's `.txt` file.

**Fix.** Ignore `folder`, always save to Downloads (or the root), and keep the no-clobber naming.

## SEC-09: Gemini Live API key in the WebSocket URL (low, S)

**Where.** `src/lecturehub/transcription/captions.py:47-48` (`…BidiGenerateContent?key={key}`), used at ~251. Errors are shown as `str(exc)[:160]` at ~273.

**What is wrong.** Keys in URLs end up in:
- exception text (websockets URI and handshake errors can include the URI);
- the captions error line in the UI or logs;
- any proxy logs.

The rest of the app sends keys in headers (`x-goog-api-key` in `gemini.py:117` and `class_notices.py:109`, Bearer in `groq.py:111`). Keys are kept in keyring, which is good.

**Fix.** Use `connect(url_without_key, additional_headers={"x-goog-api-key": key}, …)`. Also mask anything that looks like a key in `on_error` text.

## SEC-10: informational / hardening (low, S)

- `LECTUREHUB_UI_CDP_PORT` (`ui/app.py`) turns on WebView2 remote debugging. Anyone on the machine who can reach the port can drive the js_api. Say clearly in the README that it is for development only. Never set it in shipped launchers, and refuse it unless `--dev` is also given.
- `LECTUREHUB_ETL_TOKEN` and the `GEMINI_API_KEY` / `GROQ_API_KEY` env fallbacks (including reading HKCU\Environment) are acceptable. Recommend keyring as the documented path, and describe a "토큰 지우기" function.
- `pyproject.toml` declares `fastapi`, `uvicorn`, `jinja2`, but no use was found under `src/`. Remove them to shrink the dependency and attack surface (overlaps licensing/health).
- `index/exam_prep.py` `import_cues`: `"at": Infinity` raises an `OverflowError` that is not caught. This is a robustness issue, not a security one.
- `ui/media_server.py`: loopback only, random port, `secrets.token_urlsafe(12)` per file, strict path regex, correct Range handling. **OK.** A `Host` header check (127.0.0.1 or localhost only) would add defence against DNS rebinding at almost no cost.
- pywebview: `private_mode=True`, `ALLOW_DOWNLOADS=False`, external links open in the browser. **OK.**

## Positives worth keeping (and mentioning in the contest write-up)

- The note iframe is sandboxed without scripts, has a CSP, and its link handler blocks `javascript:` / `data:` / `vbscript:` (SEC_001–003).
- Consent for cloud processing goes through native dialogs, one-time tokens tied to (purpose, course), with a 300 s TTL (SEC_005–006).
- The eTL token is kept to its host, including on redirects and `Link: next` pages. File downloads are https-only and stay on the eTL host. Names are sanitized and kept inside the course folder. Moves never overwrite.
- Zip extraction caps the count, the size of each file and the total, does not trust size headers, and checks `is_relative_to`.
- Deletes go to the Recycle Bin, with the nuke warning on and verification.
- API keys are kept in keyring and sent in headers (except SEC-09).
- Headless Claude jobs (`note_job.py`, `qa_assist.py`) run with `--tools ""`, `--strict-mcp-config`, `--setting-sources ""` and the prompt on stdin.
- Exam and memorizer links use an exact claude.ai artifact URL allowlist and launch the browser with an argument list.
- `esc()` is used for every eTL, file, transcript and note string in `app.js`.

## Overlaps with other lanes (brief)

- **portability**: `DEFAULT_ROOT` is hardcoded to the owner's profile path in `ui/backend.py` and `transcription/cli.py:12`. `library.py` uses `parents[3]` for the repo path, which breaks in a wheel install.
- **privacy**: SEC-05 (uploads without a dialog) and the NOTE_CSP remote images.
- **engines**: SEC-04 and SEC-07 (how Claude, ffmpeg and aside are resolved).
- **licensing/health**: unused fastapi/uvicorn/jinja2.
