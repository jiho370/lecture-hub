# Engines audit — feature inventory, AI engines, ChatGPT Edu (Codex) integration

Auditor key: **engines** · Repo: `C:\dev\lecture-hub\.claude\worktrees\contest` (branch `contest` = main `ea616ed`) · Date 2026-11-09
Read-only on the repo. Working files are in `scratchpad\audit\engines\` (CLI tree script, empty folder used for the two Codex calls).

---

## 0. Summary (read this first)

- The app does **all of its "thinking" AI work through Claude Code**, in **7 call sites** using 4 call shapes: (a) one-shot text/JSON (`claude -p`), (b) one-shot with an enforced JSON schema, (c) a warm **stream-json session** with token streaming (live Q&A), (d) an **interactive console running a skill** (`claude "/lecture-note <id>"`, `/assignment`, `/mai-transcribe`). One legacy path also uses Claude's browser control (`claude -p --chrome` for the group-study-room booking).
- Speech and text work that is *not* Claude goes to **Google** (Gemini batch transcription, Gemini Live + Chirp 3 captions, Gemini text for "class notices"), **Groq** (Whisper), **Microsoft MAI playground** and **Naver Clova Note** (both driven through the **Aside** browser CLI with deterministic JS, no AI).
- **ChatGPT Edu / Codex is not used anywhere at runtime today.** But the original spec already planned it: `docs/Lecture_Hub_Plan.md:840` ("`claude -p` / `codex exec` 어댑터(`ProcessingJob.executor`)"), `:950` ("AIProvider(Claude CLI 기본, Codex 대체 가능)"), `:1158`, and the DB schema already accepts `executor = 'codex_cli'` (`src/lecturehub/core/migrations/0001_init.sql:263`). The first tracks were built by Codex (`docs/codex_prompts.md`). So "add a Codex engine" is finishing the original design, which is a strong contest story.
- **Codex CLI 0.162.1 on this PC has everything the non-live features need**: `codex exec` with `--output-schema`, `--json` (JSONL events), `-o`, `--ephemeral`, `--ignore-user-config`, `--sandbox read-only`, `-C`, `-i` (images), `exec resume`. Measured: a trivial call takes **8.6 s cold** (16.5k input tokens of agent overhead) and **5.9 s** with `--output-schema` and low reasoning effort. `codex exec --json` gave **no text deltas** (only `item.completed`), so live token streaming needs the **experimental `app-server`**.
- Recommendation: build a small **engine layer** (`src/lecturehub/ai/`) with `claude` and `codex` backends, move the 4 non-live features onto it (simple note, GSR chat parsing, lecture-note skill, assignment skill, qa-pack skill), keep the **live Q&A helper Claude-only for now** (Codex as "experimental" later via app-server), and keep browser automation **AI-free (Aside)**. Make skills engine-neutral by moving them to **`.agents/skills/`** (Codex's repo skill path) and generating the `.claude/skills/` copies.
- For the contest, the strongest **no-install** entry is a **public custom GPT "강의 정리본 도우미"** (transcript + slides → evidence-cited study note), derived from `.claude/skills/lecture-note/SKILL.md` and `src/lecturehub/study/note_job.py` rules. A draft of its instructions is in §5.
- Blocking unknown for the owner: **is Codex Local enabled in SNU's ChatGPT Edu workspace, and is this PC signed in with the SNU Edu account** (it says "Logged in using ChatGPT", which does not say which workspace)? Every Codex claim in the entry depends on this.

---

## 1. Feature inventory

Legend — **Cost**: what a student pays. **Who**: G = useful to other SNU students as is; G* = useful after removing owner-only assumptions; P = personal to the owner (should be off by default or removed from the public build). Consent column names the `ProviderConsent` key checked (`src/lecturehub/transcription/consent.py`), or "none".

| # | Feature | UI entry point | CLI | Module(s) | External service / engine | Credential | Cost | Consent check | Who |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Record lecture (mic, PC loopback, both; pause, ★ bookmark, class-over and next-class prompts, mini window) | Record bar `recBtn`, `srcBtn`, `pauseBtn`, `starBtn`, `miniBtn` | `recorder record/class/finalize/recover/compact/restore-wav/devices` | `recorder/*`, `ui/backend.py` | none (local WASAPI) | none | free | n/a (local). Recording law → ethics auditor | G |
| 2 | Link recordings to lectures, timetable, pending inbox, join, cut range, discard to Recycle Bin | Sidebar `sideBtn`, `inboxBtn`, `sessionsBtn`, lecture view | `lecture ingest-app/confirm-pending/join/...`, `schedule ...`, `index` | `index/ingest.py`, `index/join.py`, `index/media_range.py`, `index/discard.py` | none | none | free | n/a | G* (timetable CSV is owner's; `DEFAULT_ROOT` hard-coded, see §2 overlaps) |
| 3 | Import outside recordings (phone, KakaoTalk file), drag-drop | `importBtn` | `lecture import-audio` | `index/import_audio.py` | none (ffmpeg local) | none | free | n/a | G |
| 4 | Google transcription (Gemini API batch, 20-min chunks, live during recording D-059) | Lecture view engine chip "전사" → [실행] Google | `transcribe run/live/resume/...` | `transcription/gemini.py`, `job.py`, `live.py` | Google Gemini API (free tier) | Gemini API key (keyring `lecturehub/gemini` or `GEMINI_API_KEY`) | free tier (data may be used to improve Google products) | `gemini_transcribe` per course; native dialog token (`ui/app.py:160`) | G (each student needs own key) |
| 5 | Whisper transcription | engine chip → Whisper | `transcribe run --provider whisper` | `transcription/groq.py` | Groq Whisper large-v3 | Groq key (`GROQ_API_KEY`/keyring) | free tier (2 h/h, 8 h/day) | `whisper_groq` per course; blank course = once only | G |
| 6 | MAI transcription | engine chip → MAI | `mai prepare/run/import/finish` | `transcription/mai.py`, `mai_aside.py`, `assets/mai_aside.js`; fallback skill `.claude/skills/mai-transcribe` | Microsoft MAI playground via **Aside CLI** (deterministic JS); fallback **Claude in Chrome** console | Microsoft account signed in in Aside; Aside CLI installed | free (playground terms unknown) | `mai_playground`; job refuses unless `confirmed_by_user` (`mai_aside.py:128`) | P (depends on a playground UI and on Aside; ToS risk → licensing/ethics) |
| 7 | Clova Note fetch (weekly + button) | Import dialog "클로바노트 확인" | `clova sync/status` | `index/clova_fetch.py` | Naver Clova Note via Aside | Naver login in Aside | free | none (pulls the user's own notes) | P/G* |
| 8 | Transcript view, corrections, search, export .txt | Lecture view, `searchBtn` | `search`, `parse` | `index/search.py`, `study/corrections.py`, `ui/library.py` | none | none | free | n/a | G |
| 9 | Slides/materials: pick for the class, preview, open at page | Lecture view material tab | `materials extract` | `index/materials_pick.py`, `materials/*` | PowerPoint COM (local) | none | free (needs Office for pptx) | n/a | G |
| 10 | Course folder sorting, undo | Course files view | `organize show/apply/undo/relocate` | `index/organize.py` | none | none | free | n/a | G* (category names are owner's convention) |
| 11 | **Simple evidence note** ("간단 노트 만들기") | Lecture view, note tab | `note make/import` | `study/note_job.py`, `study/notes.py` | **Claude Code** `claude -p --json-schema --tools ""` | Claude subscription login | Claude Pro/Max (≈ USD 20+/month) | **none** — "button press is the request" (`note_job.py:3`) | G (best Codex candidate) |
| 12 | **Lecture note HTML** ("정리본 만들기/고치기") | Lecture view, note tab | (console) `lecture note-pack`, `lecture attach-note` | `ui/library.py:757`, `index/note_pack.py`, skill `.claude/skills/lecture-note` | **Claude Code interactive console** running `/lecture-note <id>` (file reading, PDF render, writes HTML, runs CLI) | Claude subscription | Claude plan | **none** | G* (skill hard-codes owner paths) |
| 13 | **Assignment helper** ("과제 준비" → Claude Code) | Calendar → assignment row "과제 준비" | `assignment list/pack/consent/export/guides` | `index/assignment_pack.py`, `ui/library.py:739`, skill `.claude/skills/assignment`, `docs/runbooks/assignment_playbook.md` | **Claude Code interactive console** running `/assignment <ref>`; also uses third-party `humanize-korean` skills | Claude subscription | Claude plan | `claude_assignment` per course (native dialog token, `ui/app.py:718`) | G* but **academic-integrity sensitive** (humanize step) → ethics auditor |
| 14 | **Presentation Q&A helper** ("질의응답") | Top chip `qaBtn` | `qa start/ask/stop` | `transcription/qa_assist.py`, `qa_packs.py`; packs made by skill `.claude/skills/qa-pack` | **Claude Code warm stream-json session** (+ side session for class remarks) + Google live captions | Claude subscription + Gemini key (+ gcloud for Chirp) | Claude plan + free tiers | `claude_qa` **and** `google_live` per course | G* (useful; low-latency need) |
| 15 | Live captions | Top chip `capBtn` | `captions start/stop/status` | `transcription/captions.py` | Gemini 3.5 Transcribe Live (Live API); optional Chirp 3 (Cloud STT v2) | Gemini key; gcloud ADC + project for Chirp | free tier; Chirp 60 min/month free then credit | `google_live` per course | G |
| 16 | Class notices from transcripts (휴강·보강·시험 dates) + banner/toast | automatic (startup + every 10 min), banner | (inside `index`/app) | `index/class_notices.py`, `ui/library.py:842` | **Google Gemini text** (`gemini-flash-latest`) | Gemini key | free tier | reuses `gemini_transcribe` consent (same provider) | G |
| 17 | Calendar, eTL sync (assignments, notices, file list, file download) | `homeBtn` calendar, eTL panel | (app) | `index/calendar_events.py`, `index/etl_sync.py`, `index/etl_files.py` | SNU eTL (Canvas API, GET only) | Canvas personal access token (keyring `lecturehub/etl-canvas`) | free | n/a (user's own data) | G (very useful to SNU students) |
| 18 | Exam board: dates, class cues, exam page links, quiz banks | `examBtn` | `quiz check/import/cues/stats` | `index/exam_prep.py`, `ui/exam_pages.py` | banks/cues written by Claude in skills; pages = claude.ai artifacts or local HTML | none in app | free | n/a | G* |
| 19 | GSR (group study room) booking, auto-return, chat commands | `roomBtn` | `gsr run/due/rules-for` | `booking/service.py`, `browser.py`, `aside_cli.py`, `claude_cli.py`, `chat.py`, `assets/gsr_core.js` | site actions: **Aside CLI** (default, no AI) or **`claude -p --chrome`** (legacy); chat parsing: **`claude -p --tools ""`** (sonnet) | SNU SSO saved in Aside/Chrome password manager | free (Aside) / Claude plan | none (no lecture data; booking text goes to Anthropic in chat mode) | P — automation fairness risk (→ ethics) |
| 20 | German memorizer window | `memBtn` | — | `ui/memorizer_link.py`, `ui/web/german.js` | claude.ai artifact URL in external browser | claude.ai login | free/plan | n/a | P |
| 21 | Theme, notifications, taskbar flash | `themeBtn` | — | `ui/notify.py`, `ui/app.py` | none | none | free | n/a | G |

Notes on the inventory:
- **Consent gap (AI text, not audio):** features 11 and 12 send transcript text and slide text to Anthropic with **no ProviderConsent**; 18 (banks/cues) and the `qa-pack` skill too. AGENTS §2.6 is written for audio, but the app already treats text as consent-worthy for 13, 14 and 16. For a public release with a choice of engine, every AI text feature should ask once per engine × course (see §4.3). Overlaps privacy/ethics.
- Features whose AI part could run on Codex: **11, 12, 13, 14 (pack making via qa-pack skill), 18 (bank/cue writing), 19-chat**. Feature 16 could also run on Codex (it is Gemini today; leave it, it is free and works).

---

## 2. Every Claude Code invocation and what it needs from the engine

| ID | Where | Command shape | Needs | Engine-neutral? |
|---|---|---|---|---|
| C1 | `src/lecturehub/study/note_job.py:116-136` (`claude_executor`), called from `ui/library.py:178` and `study/cli.py:16` | `claude -p --output-format json --json-schema <SCHEMA> --tools "" --strict-mcp-config --no-session-persistence`, prompt on stdin, timeout 900 s; reads `structured_output`, `modelUsage`, `total_cost_usd` | one-shot, **structured output**, no tools, no file access | **Yes** — already has an `executor` parameter (`run(..., executor=claude_executor)`, line 199) and a hand-run fallback (`JOB.md`, `note import`) |
| C2 | `src/lecturehub/booking/chat.py:69-84` | `claude -p <prompt> --tools "" --output-format json --no-session-persistence --model sonnet` (env `LECTUREHUB_GSR_CHAT_MODEL`), parses first JSON object | one-shot text → JSON (would be better with a schema), low latency nice (90 s timeout) | Yes |
| C3 | `src/lecturehub/booking/claude_cli.py:148-168` (selected by `booking/browser.py` when `LECTUREHUB_GSR_BROWSER=chrome` or Aside missing) | `claude -p <prompt> --chrome --allowedTools mcp__claude-in-chrome Read ToolSearch --output-format json [--model]` | **browser control** of the user's Chrome + Read tool; result line `RESULT: {json}` | No (Claude in Chrome specific). The default Aside path needs no AI |
| C4 | `src/lecturehub/transcription/qa_assist.py:251-256` (`claude_args`) + `:434-438` (`remark_args`), `ClaudeSession` `:272-341` | `claude -p --model sonnet --effort low --input-format stream-json --output-format stream-json --verbose --include-partial-messages --system-prompt SYSTEM --tools "" --strict-mcp-config --setting-sources "" --no-session-persistence`; two warm processes (answer + remarks) | **warm multi-turn session, token streaming** (first words 1.2–1.6 s, full answer 5–7 s measured 2026-11-07), 180k-char first turn, auto-restart on stuck turn | Only with a persistent-session engine (Codex app-server) |
| C5 | `src/lecturehub/ui/library.py:756-777` (`note_claude`) | `cmd /c start "Lecture Hub 정리본" cmd /k <claude> "/lecture-note <id>"`, cwd = repo (`Path(__file__).parents[3]`) | interactive agent: **skill**, file reading (pptx/pdf/transcripts), shell (runs `python -m lecturehub ...`, PyMuPDF, headless Edge screenshots), writes an HTML into the semester folder | Yes if the skill is engine-neutral (Codex has skills, shell, file edits) |
| C6 | `src/lecturehub/ui/library.py:738-754` (`assignment_claude`) | `... <claude> "/assignment <ref>"`, cwd = repo | interactive agent, skill, AskUserQuestion, sub-agents, **third-party skills** `humanize-korean:*`, eTL GET via Claude in Chrome, docx export via CLI | Mostly; the humanize-korean dependency and Claude-in-Chrome eTL fetch are Claude-only |
| C7 | `src/lecturehub/ui/backend.py:709-717` (`_open_claude`), used by `_mai_start` `:518` when Aside is missing | `... <claude> "/mai-transcribe <job>"` | browser control (Claude in Chrome), file upload | No (and not needed: Aside path) |
| (skill only) | `.claude/skills/qa-pack/SKILL.md` | started by the user in Claude Code | file reading, xlsx/pptx parsing, writing `digest.md`/`questions.json` | Yes |

Executable discovery is duplicated four times with slightly different rules: `booking/claude_cli.py:26` (honours `LECTUREHUB_CLAUDE_EXE`, disabled under pytest), `ui/backend.py:196`, `transcription/qa_assist.py:245`, and `ui/library.py:746/769` + `study/note_job.py:118` (**ignore `LECTUREHUB_CLAUDE_EXE`**, only `shutil.which`/`~/.local/bin`). One `find_engine()` should replace all of them.

Other Claude-specific coupling to clean up for a release:
- `ui/library.py:745,768` and `ui/backend.py:714` set cwd to `Path(__file__).resolve().parents[3]` ("the repository"), so skills are found only when the app runs **from a source checkout**. From a wheel install, `parents[3]` is inside `site-packages`' parent and there is no `.claude/skills`. (Overlap: portability.)
- The skills hard-code the owner's machine: `.claude/skills/lecture-note/SKILL.md:15-16` (repo path `C:\dev\lecture-hub-stable`, semester root), `:46` (owner's Downloads and KakaoTalk folders), `.claude/skills/assignment/SKILL.md:18-19`, `.claude/skills/mai-transcribe/SKILL.md:15-16`, `:47` (a registry policy the owner set). `lecture-note` step 2 calls the owner's personal `lecture-notes-html` skill, which is not in the repo. (Overlap: portability/privacy.)
- UI strings say "Claude" everywhere (`ui/web/app.js:438-462, 971, 1870`, `index.html:qaBtn`, consent texts), and `exam_prep.py:29` labels AI questions "Claude가 만든 문제". These must become engine-labelled.

---

## 3. Codex CLI on this machine and in the docs

### 3.1 Local probe (Codex CLI 0.162.1, `%APPDATA%\npm\codex.ps1`, `codex login status` → "Logged in using ChatGPT")
- Top-level commands present: `exec` (alias `e`), `review`, `login`/`logout`, `mcp` (manage external servers; **no `mcp-server` subcommand in this version**), `app-server` (**experimental**; `--listen stdio://` default, also `ws://`), `resume`, `fork`, `queue`, `cloud` (experimental), `features`, `doctor`, `sandbox`.
- `codex exec` flags relevant to the app: `-m/--model`, `-c key=value` (e.g. `-c model_reasoning_effort="low"`), `-p/--profile`, `-s/--sandbox read-only|workspace-write|danger-full-access`, `--approve-for-me`, `-C/--cd`, `--add-dir`, `-i/--image`, `--skip-git-repo-check`, `--ephemeral` (≈ Claude's `--no-session-persistence`), `--ignore-user-config` (≈ `--setting-sources ""`), `--ignore-rules`, `--output-schema FILE` (≈ `--json-schema`), `--json` (JSONL events), `-o/--output-last-message FILE`. Prompt from argument or stdin (`-`).
- **No `--ask-for-approval` and no `--full-auto` on `exec`** (`-a` exists only on the interactive CLI; docs: "`--full-auto` is no longer supported", exec is read-only by default).
- `codex exec resume [SESSION_ID|--last] [PROMPT]` exists with `--json`, `--output-schema`, `-o`, but **no `--sandbox`** (inherits the session's).
- Feature flags show `browser_use`, `computer_use`, `skill_search`, `hooks`, `plugins` as stable — Codex can control a browser, but the app does not need that (§4.6).

### 3.2 Two live calls (empty folder, no repo or personal content; prompt "Reply with exactly: OK")
| Call | Flags | Wall time | Output |
|---|---|---|---|
| 1 | `exec --skip-git-repo-check --sandbox read-only --ephemeral --ignore-user-config --json -` | **8.6 s** | events `thread.started` → `turn.started` → `item.completed {type: agent_message, text: "OK"}` → `turn.completed {usage: input_tokens 16528, output_tokens 5}` |
| 2 | same without `--json`, plus `-c model_reasoning_effort="low" --output-schema schema.json` | **5.9 s** | `{"answer":"OK"}` on stdout |

Findings: (1) every exec call pays a **~16.5k-token agent preamble** — fine for notes, wasteful for many tiny calls (GSR chat); (2) `exec --json` streamed **no partial text** — the UI cannot show an answer growing; (3) structured output works and is the natural replacement for `--json-schema`; (4) cold start 6–9 s vs Claude's measured 12.5 s cold — Codex is fine for every one-shot feature.

### 3.3 Official docs (checked 2026-11-09; developers.openai.com/codex now redirects to learn.chatgpt.com/docs)
- **Skills** (learn.chatgpt.com/docs/build-skills): a skill is a folder with `SKILL.md` whose frontmatter **must have `name` and `description`**; optional `scripts/`, `references/`, `assets/`, `agents/openai.yaml` (UI metadata, `allow_implicit_invocation`, tool dependencies). Discovery: **repo `.agents/skills` in every directory from cwd up to the repo root**, user `$HOME/.agents/skills`, admin `/etc/codex/skills`, bundled system skills. Invocation: `$skill` mention or `/skills` in the CLI, or implicit by description. Only name+description are loaded until the skill is chosen. → The repo's `.claude/skills/*/SKILL.md` already have `name`+`description`; Claude-only frontmatter (`argument-hint`) is harmless extra YAML, but the **folder is wrong for Codex**.
- **Non-interactive** (learn.chatgpt.com/docs/non-interactive-mode): progress on stderr, final message on stdout; `--json` events `thread.started`, `turn.started`, `turn.completed`, `turn.failed`, `item.*`, `error`; `--output-schema`; `-o`; `exec resume --last|<id>`; read-only by default; must run in a Git repo unless `--skip-git-repo-check`; reuses saved CLI auth; `auth.json` is a secret.
- **AGENTS.md**: the doc page URL I tried 404'd; per the Codex repo/docs I know, Codex reads `~/.codex/AGENTS.md` then `AGENTS.md` files from the repo root down to cwd (closer files win, with an `AGENTS.override.md` variant and a size cap). The repo already has a root `AGENTS.md` (shared Codex/Claude rules, and `CLAUDE.md` points to it) — good. **Confirm the current rules on the docs before relying on nested files.**
- **Plans and limits** (learn.chatgpt.com/docs/pricing): Codex is included in Free, Go, Plus, Pro, Business, **Edu** and Enterprise. "Enterprise/Edu users with flexible pricing have no fixed rate limits"; Edu **without** flexible pricing has per-seat limits similar to Plus (Plus ≈ 15–160 messages per 5 h on the top model, more on smaller models, weekly caps possible).
- **Edu sign-in**: an Edu workspace owner must enable **Codex Local** (and "device code for CLI" for `codex login --device-auth`) in workspace permissions; some universities enable local only (OpenAI Academy higher-ed guide, help.openai.com/en/articles/11369540, MSU KB). **Whether SNU enabled Codex Local is unknown → owner decision/verification (finding E-01).**

---

## 4. Engine layer design

### 4.1 Shape
New package `src/lecturehub/ai/` (track B-owned or a new track "AI"; AGENTS §1 must name an owner):

```
ai/
  __init__.py
  engines.py     # Engine protocol + registry + settings
  claude.py      # ClaudeEngine  (claude -p …)
  codex.py       # CodexEngine   (codex exec …)
  consent.py     # per-engine notices, keys "<feature>:<engine>"
  console.py     # open an interactive agent console with a skill (Claude or Codex)
```

```python
class Engine(Protocol):
    name: str                     # "claude" | "codex"
    label: str                    # "Claude Code (Anthropic)" | "Codex (ChatGPT Edu, OpenAI)"
    def available(self) -> EngineStatus: ...           # exe found, logged in (codex login status / claude auth), plan hint
    def run_json(self, prompt: str, schema: dict, *, model: str | None = None,
                 effort: str = "medium", timeout: float = 900, cwd: Path | None = None,
                 images: list[Path] = ()) -> JsonResult: ...   # {data, model, usage, cost_usd|None, raw}
    def run_text(self, prompt: str, *, model=None, effort="low", timeout=120) -> TextResult: ...
    def open_console(self, skill: str, args: str, *, cwd: Path, title: str) -> bool: ...
    def session(self, system: str, *, model=None, effort="low") -> ChatSession | None: ...  # None = unsupported
```

- `CodexEngine.run_json`: write `schema.json` into the job folder (already exists for notes), run
  `codex exec --skip-git-repo-check --ephemeral --ignore-user-config --sandbox read-only -C <job dir> --output-schema schema.json -o last.json -c model_reasoning_effort="<effort>" [-m <model>] -` with the prompt on stdin, `CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY`, kill the process tree on timeout/stop (reuse `booking/claude_cli._kill_tree`). Parse `last.json`; with `--json` also read `turn.completed.usage` for the usage display (no USD cost on a ChatGPT plan — show tokens or "plan quota").
  - Note: `--output-schema` (OpenAI structured outputs) generally requires `additionalProperties: false` and all properties `required` at each object level. `note_job.SCHEMA` has optional fields (`cites`, `ext`, sub-fields) — make a Codex-compatible variant (nullable fields, all required) and keep the deterministic validator (`notes.validate`) as the real gate. Verify with one synthetic run.
- `CodexEngine.open_console`: `cmd /c start "<title>" cmd /k codex -C <workspace> "$<skill> <args>"` (interactive TUI; `-s workspace-write` so it can write the note; `--add-dir <semester root>`; approvals on-request). Skill mention syntax per docs is `$name`.
- `ClaudeEngine`: move the existing argument lists from C1/C2/C4/C5/C6 unchanged.
- Settings: `_lecturehub/ui_prefs.json` (already exists, `ui/backend.py:321`) gains `"ai_engine": {"default": "codex"|"claude", "per_feature": {...}}`; env override `LECTUREHUB_AI_ENGINE`. Settings screen: engine picker with a live status line from `available()` ("Codex: ChatGPT 로그인됨 · Edu 워크스페이스 여부는 ChatGPT 설정에서 확인" / "Claude Code: 설치 안 됨").
- Record the engine: `ProcessingJob.executor` already allows `codex_cli`; `note_job.py:165,169,193` hard-code `"claude_cli"` → pass `engine.executor`. `notes.replace_blocks(created_by=...)` likewise. `exam_prep.ORIGINS` "claude" → add "ai" with the engine name in the bank file.

### 4.2 File-level change list
| File | Change | Effort |
|---|---|---|
| `src/lecturehub/ai/*` (new) | engines, discovery (one `find_exe(name)` honouring `LECTUREHUB_CLAUDE_EXE` / `LECTUREHUB_CODEX_EXE`, PATH, npm shims `codex.cmd`), settings, consent notices | M |
| `src/lecturehub/study/note_job.py` | `claude_executor` → `ai.get("note").run_json`; executor name from engine; JOB.md shows both hand-run commands | S |
| `src/lecturehub/study/cli.py` | `note make --engine`, `note import` accepts Codex `last.json` | S |
| `src/lecturehub/booking/chat.py` | use `run_json` with a plan schema (removes the "first `{`" parsing); default engine per settings | S |
| `src/lecturehub/ui/library.py` (`note_claude`, `assignment_claude`) | rename `note_agent`/`assignment_agent`; `engine.open_console(skill, ref, cwd=<workspace>)`; workspace = a folder that contains the skills, not `parents[3]` | M |
| `src/lecturehub/ui/backend.py` (`_claude_exe`, `_open_claude`, `_mai_uploader`) | use `ai` discovery; MAI fallback stays Claude-in-Chrome or manual (no Codex) | S |
| `src/lecturehub/transcription/qa_assist.py` | depend on `Engine.session()`; Claude implementation = current `ClaudeSession`; Codex returns None (feature shows "Claude Code 필요") until 4.5 is done | S |
| `src/lecturehub/ui/app.py` (`CONSENT_TITLES`, `_consent_notice`), `ui/web/app.js`, `index.html` | engine-aware consent keys/titles and labels ("Claude가 고름" → "AI가 고름 (Codex)") | M |
| `src/lecturehub/transcription/consent.py` | per-engine notices (4.3) | S |
| `.agents/skills/*` (new canonical), `.claude/skills/*` (generated) | 4.4 | M |
| `tests/` | fake engine (like `FakeText`), schema-compat test for both engines, skills-in-sync test | M |

### 4.3 Per-engine consent text
Keys: keep existing keys for Claude (`claude_qa`, `claude_assignment`) for backward compatibility and add `codex_qa`, `codex_assignment`, `codex_note`, `claude_note` (notes currently have none). Drafts (verify each vendor's current terms before release; overlap: ethics/privacy):

- **Codex (OpenAI, ChatGPT Edu)** — "이 과목의 전사 글과 강의자료 글을 Codex(OpenAI)로 보내 노트를 만듭니다. 로그인한 ChatGPT 계정의 작업 공간 정책을 따릅니다: 학교 ChatGPT Edu 계정이면 기본적으로 모델 학습에 쓰이지 않습니다(OpenAI Edu 약관). 개인 ChatGPT 계정이면 그 계정의 '모델 개선' 설정을 따릅니다. 소리는 보내지 않습니다. 결과는 _lecturehub 안에만 저장합니다."
- **Claude Code (Anthropic)** — "이 과목의 전사 글과 강의자료 글을 Claude Code(Anthropic, 사용자 개인 구독)로 보냅니다. 개인 구독은 Anthropic 소비자 약관과 계정의 학습 허용 설정을 따릅니다. 소리는 보내지 않습니다."
- The dialog must show **which account** is signed in where the CLI can tell (`codex login status` shows only "ChatGPT", not the workspace — say so honestly).

### 4.4 Engine-neutral skills
- Make **`.agents/skills/<name>/SKILL.md` canonical** (Codex reads it from the repo; Claude Code reads `.claude/skills`). Generate `.claude/skills/<name>/SKILL.md` from it with a tiny `tools/sync_skills.py` (copy + keep Claude-only frontmatter like `argument-hint`), plus a pytest that fails when they drift. Windows symlinks need Developer Mode, so copying is safer for students.
- Inside each SKILL.md, separate **engine-neutral procedure** from **engine hints**: write "ask the user" instead of "AskUserQuestion", "run a sub-task" instead of "sub-agent", "screenshot with headless Edge" (works in both). Put Claude-only steps (humanize-korean skills, Claude in Chrome eTL fetch) in an "If you are Claude Code" box with a neutral fallback ("eTL 설명이 없으면 사용자에게 붙여 넣어 달라고 한다").
- Replace hard-coded paths with values from the pack JSON: `note-pack` already returns paths; add `python` (sys.executable), `root`, `cli` to the pack so the skill never names `C:\Users\…` or `lecture-hub-stable`.
- `AGENTS.md` stays the shared rules file for both engines (already the case; `CLAUDE.md` defers to it). Add a short "Engines" section: which features may use which engine, and that skills live in `.agents/skills`.
- Skill workspace for installed users: the app copies the skills to `%LOCALAPPDATA%\LectureHub\agent-workspace\.agents\skills` (+ `.claude\skills`, + `AGENTS.md` with the user-facing rules only) and opens consoles there with `--add-dir <semester root>`; it must be a git repo or use `--skip-git-repo-check` (interactive `codex` also warns outside git — `git init` the workspace).

### 4.5 Live Q&A helper on Codex?
- Needs: first words ≈ 1–2 s, answer 5–7 s, one 180k-char context loaded once, repeated turns, streaming.
- `codex exec` per question: 6–9 s cold + no streaming + resending the 180k-char pack each time (or `exec resume`, which is a new process each turn and still cold-starts) → **too slow and wasteful**.
- `codex app-server --listen stdio://` keeps a thread warm and emits streaming item deltas (JSON-RPC; `generate-json-schema`/`generate-ts` print the protocol). It is labelled **experimental** and its protocol changed across versions.
- **Recommendation: keep Q&A Claude-only for the release** (say so in the UI), and add an experimental `CodexAppServerSession` behind a flag later, with a recorded latency benchmark (L-0xx entry in `docs/runbooks/transcription_lessons.md`) before turning it on. The prepared-answer matching (`qa_packs.match`, instant, local) works with either engine and is the part that matters most in front of a professor. Pack making (`qa-pack` skill) can move to Codex now.
- Effort for the experiment: L (protocol client, restart logic mirrored from `qa_assist.restart`, tests with a fake server).

### 4.6 Browser-agent features (GSR, MAI via Aside, Clova)
- They already run **without AI** through Aside's deterministic REPL JS (`booking/aside_cli.py`, `transcription/mai_aside.py`, `index/clova_fetch.py`). Do **not** move them to Codex browser use: AI browsing costs quota, is slower, and makes the automation look agent-driven to the site.
- Remove or hide the AI fallbacks in a public build: `booking/claude_cli.py` (`claude -p --chrome`) and the `/mai-transcribe` console (C3, C7). Keep them behind an "owner/dev" setting.
- GSR booking automation and MAI playground scraping are **owner-only** features with fairness/ToS questions (overlap: ethics, licensing). Recommend shipping them disabled by default (or out of the public build), not porting them.
- GSR chat parsing (C2) is just text → JSON and can use either engine (or a local rule parser; it needs no LLM for most inputs).

### 4.7 Risks
1. **SNU workspace may not allow Codex Local** or a student may be logged into a personal account → feature looks broken; status line must check `codex login status` and explain.
2. **Edu quota**: without flexible pricing, per-seat limits are Plus-like; a note run with a 30–60k-character transcript plus 16.5k preamble is fine, but bulk regeneration is not. Keep `waiting_user` + hand-run fallback (already in `note_job`).
3. **Schema dialect** differences (`--output-schema` strictness) → validate both engines in tests with a fake and one manual synthetic run.
4. **Codex CLI churn** (flags removed between versions: `--full-auto`, `mcp-server`): pin a minimum version, detect flags with `codex exec --help` at startup, and fail with a clear message.
5. **Windows shims**: `codex` is an npm `.ps1`/`.cmd` shim; `subprocess` must call `codex.cmd` (or `node …/codex.js`), not the `.ps1`. Test on a clean machine.
6. **Sandbox**: one-shot calls must use `--sandbox read-only` and an empty job folder as `-C`, so a prompt-injected transcript cannot make Codex write files; consoles that write notes use `workspace-write` limited to the workspace + the target folder only (overlap: security).
7. Honesty rules (AGENTS §2.8) must stay engine-independent: the deterministic validators (`notes.validate`, quote checks in `class_notices`, `quiz cues` matching) are the real gate — keep them in front of every engine.

---

## 5. ChatGPT Edu uses that need no app (contest "make your skill/GPT public")

### 5.1 Public custom GPT — "강의 정리본 도우미 (Lecture Hub)"
- **Knowledge files** (all synthetic or owner-written, no real lecture data): `note_rules.md` (rules below, expanded), `example_transcript.txt` (a 10-minute **synthetic** transcript with timestamps), `example_slides.pdf` (3 synthetic slides), `example_note.html` (the expected output), `style.css` (the note design system), `cues_format.md` (exam-cue JSON for students who use the app).
- **Capabilities**: Code Interpreter ON (to read PDF/PPTX, render slide pages, write the HTML file), Web browsing OFF by default (external knowledge must be labelled anyway), Image generation OFF.
- **Conversation starters**: "전사본(txt)과 슬라이드(pdf)를 올릴게요 — 정리본 만들어 주세요", "이 정리본에서 시험에 나온다고 한 부분만 모아 주세요", "전사 두 개(클로바·Whisper)를 대조해서 정리해 주세요", "이 회차 복습 퀴즈 10문제 (근거 시각 포함)".
- Source of rules: `.claude/skills/lecture-note/SKILL.md` (rules 2, 3, 5; steps 3–5, 7) and `src/lecturehub/study/note_job.py:49-59` (RULES).

**Draft instructions** (Korean, paste into the GPT builder; ~5,500 chars, under the 8,000 limit):

```
너는 대학 강의 복습 노트를 만드는 도우미다. 사용자가 올린 "녹음 전사"와 "강의자료(슬라이드·PDF)"만이 1차 출처다.

[입력 확인]
1. 먼저 받은 파일을 목록으로 보여 준다: 전사 파일(엔진 이름을 알면 함께), 슬라이드 파일과 쪽 수. 전사에 시각([mm:ss] 또는 [h:mm:ss])이 있는지 본다.
2. 전사가 없으면 만들지 않고 전사를 올려 달라고 한다. 슬라이드가 없으면 "이번 정리는 녹음만으로 만듭니다"라고 머리말에 밝히고 진행한다.
3. 전사가 둘 이상이면(예: 클로바노트·Whisper·Google) 나란히 대조한다. 시각이 어긋나면 사용자가 고른 기준 전사(없으면 가장 긴 전사)의 시각을 쓴다.

[쓰는 법]
4. 슬라이드를 뼈대로, 교수가 말한 순서(시간순)대로 절을 만든다. 절 제목에 대략의 시각과 슬라이드 쪽을 붙인다(예: "2. 베르누이 식 — 12:40 · p.5~7").
5. 모든 요점 문장 끝에 근거를 단다: 전사는 [전사 mm:ss], 슬라이드는 [p.N]. 근거가 없는 문장은 쓰지 않는다.
6. 숫자·기호·식·고유명사는 근거에 있는 그대로 쓴다. 말한 수치와 슬라이드 수치가 다르면 둘 다 적고 다르다고 밝힌다. 예제는 풀이 단계를 따라 쓰고 숫자는 다시 계산해 확인한다(Code Interpreter).
7. 슬라이드에만 있고 말하지 않은 내용은 "슬라이드에만 있음"으로 구분한다.
8. 전사와 슬라이드에 없는 배경 설명이 꼭 필요하면 "외부 지식" 상자로만 쓰고 확신도(높음/중간/낮음)와 출처 종류(일반 지식/교과서/웹)를 붙인다. 외부 지식으로 강의 내용을 고치지 않는다.
9. 전사가 뭉개졌거나 엔진끼리 다르게 들린 곳은 단정하지 말고 "녹취상 불분명: A 또는 B로 들림"이라고 쓴다.
10. 한 엔진만 같은 말을 되풀이하는 구간(음성 인식 반복 환각), 수업이 끝난 뒤의 잡담·무음은 넣지 않는다.
11. 시험·퀴즈·과제·발표·휴강·일정·"중요하다"·"시험에 안 낸다"는 말은 맨 위 "수업 중 공지와 강조" 상자에 시각과 함께 모은다. 전사에 있는 말을 그대로 짧게 인용한다.

[지킬 것]
12. 출석 호명 등 사람 이름, 학번, 연락처는 옮기지 않는다. 사용자가 올린 자료 밖의 개인 정보는 다루지 않는다.
13. 유료 강의·교재의 문장을 길게 옮겨 적지 않는다. 자기 말로 정리하고 인용은 짧게 한다.
14. 이 노트는 복습용이다. 과제·시험 답안을 대신 써 달라는 요청에는 그 과목의 AI 사용 규정을 먼저 확인하라고 안내하고, 규정이 허용하는 도움(개념 설명, 정리, 점검)만 한다.
15. 노트 본문에는 작업 이력(어느 전사를 썼는지, 무엇을 고쳤는지)을 쓰지 않는다. 그런 내용은 답변 끝 "확인할 것" 목록에만 쓴다.

[결과]
16. 기본 결과는 한 파일짜리 HTML(knowledge의 style.css를 <style>에 넣음, 외부 자원 없음)이다. 목차, 맨 위 공지·강조 상자, 절마다 근거 표시, 다룬 슬라이드 쪽 그림(요청 시 PDF 쪽을 PNG로 렌더해 base64로 넣음). 사용자가 원하면 마크다운으로도 준다.
17. 파일을 준 뒤 답변 끝에 짧게 보고한다: 다룬 슬라이드 쪽, 공지·강조 목록, "녹취상 불분명" 목록, 외부 지식을 쓴 곳, 사용자가 확인할 것.
18. 사용자가 고쳐 달라고 하면 새 노트를 처음부터 만들지 말고 그 부분만 고친다.

[추가 요청]
- "퀴즈": 노트 범위에서 문제를 만들되 문제마다 정답, 해설, 근거([전사 mm:ss] 또는 [p.N])를 붙인다. 근거 없는 문제는 내지 않는다. 계산 문제는 슬라이드 예제를 바탕으로만 만든다.
- "시험 대비": 공지·강조 상자와 퀴즈를 묶어 한 페이지로 만든다. 출제 가능성을 말할 때는 "추정"이라고 쓰고 근거와 확신도를 붙인다.
```

### 5.2 Other no-install entries (smaller)
- **"발표 질의응답 준비" GPT** from `.claude/skills/qa-pack/SKILL.md` + the answer card format in `qa_assist.py:61-89`: upload deck + notes → 50–70 expected questions with 2-sentence answers, basis per slide, "약점 인정 + 고칠 방향" rule. Good contest material (education + responsible AI: no invented numbers).
- **Public skill pack on GitHub**: `.agents/skills/lecture-note`, `qa-pack` (de-personalised) usable by any SNU student's Codex (Edu) **and** Claude Code — this directly answers "본인이 제작한 skill … 공개".
- **Prompt card** (one page) for ChatGPT Edu chat users: the five honesty rules (근거 시각·쪽, 외부 지식 표시, 불분명 표시, 이름 빼기, 숫자 그대로) as a copy-paste prompt — fits "작은 프롬프트 하나도 훌륭한 사례".

---

## 6. Findings list

| ID | Severity | Title | Effort | Owner decision? |
|---|---|---|---|---|
| E-01 | blocker | ChatGPT Edu/Codex is not used at runtime; contest claim depends on SNU workspace allowing Codex Local and on which account is signed in | S (verify) | yes |
| E-02 | high | No engine abstraction: 7 Claude call sites, 4 duplicated exe finders | M | no |
| E-03 | high | `note_job` is the ideal first Codex feature (executor seam, schema, fallback already exist) | S | no |
| E-04 | high | Skills are Claude-only in location and owner-only in content | M | no |
| E-05 | high | Agent consoles run from `parents[3]` = source checkout only | M | no |
| E-06 | high | AI text features 11/12 (and skills) have no ProviderConsent; consent texts are Anthropic-only | S | partly |
| E-07 | medium | Live Q&A cannot move to Codex exec (no streaming, 6–9 s cold); keep Claude-only, app-server experiment later | S now / L later | yes |
| E-08 | medium | Browser-agent fallbacks (`claude -p --chrome`, `/mai-transcribe`) should not ship; keep Aside AI-free; GSR/MAI owner-only | S | yes |
| E-09 | medium | Codex CLI version/flag churn and Windows npm shim | S | no |
| E-10 | medium | Engine identity not recorded (`executor="claude_cli"`, "Claude가 만든 문제" hard-coded) | S | no |
| E-11 | medium | Contest deliverable: public custom GPT + public skill pack (draft in §5) | M | yes |
| E-12 | low | GSR chat parse uses free text + first-brace JSON; use schema (or rules) | S | no |
