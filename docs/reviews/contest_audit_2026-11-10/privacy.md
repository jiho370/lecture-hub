# Privacy and secrets audit: Lecture Hub (worktree `contest` = main ea616ed)

Auditor: privacy. Read-only. Personal values are never quoted below. Each finding gives the file:line and the kind of data.
Working scripts are in `scratchpad/audit/privacy/`. `terms.py` reads the owner literals at runtime and never stores them. `sweep.py` writes `hits.tsv`/`summary.tsv` with values redacted. `history.py` scans the history.

## 0. Verdict

* **Secrets: clean.** None of the key/token patterns match anywhere: Google `AIza…`, Groq `gsk_…`, `sk-…`, GitHub `ghp_…`/`github_pat_`, Slack `xox…`, Bearer, JWT, private keys, GCP service-account JSON, OAuth client IDs/secrets, Google refresh/access tokens, Canvas `NNNN~…` tokens, AWS keys, `client_secret=`/`refresh_token=` assignments, session cookies. I checked three places: the 372 tracked files, every commit on all 67 refs (`git log --all -p`, including commit messages), and the 3 unreachable commits. The code keeps credentials in `keyring` or env vars, not in files.
* **Owner's real name and student number: not found** in the tree or in any reachable commit. The 2026-11-06 `filter-repo` rewrite worked, and the pre-rewrite objects are gone from the local object store.
* **The real problem is personal context, not secrets.** It is spread across docs, screenshots, skills, tests and some source files:
  * the owner's exact timetable (6 course short names plus full names)
  * real course-material file names
  * real professor utterances (lecture quotes)
  * the owner's own chat requests, quoted verbatim
  * real booking IDs and booking dates and times
  * the Windows profile path
  * the owner's other GitHub repository
  * a real claude.ai artifact link
  * two personal email addresses in commit metadata
* **Export method: build a fresh repository from a curated allowlist with one initial commit**, under a neutral author identity. Do **not** flip the existing GitHub repo `origin` to public. It has 300+ commits of internal record, it carries the two personal addresses as author emails, and GitHub keeps force-pushed-away commits reachable by SHA.

## 1. Search-term list (categories only)

Sources:
* `_lecturehub/extra_courses.json`, `ui_prefs.json`, `consent.json`. These were the only private files read. I did not open the timetable CSV, which sits outside `_lecturehub`.
* Top-level folders in `docs/plans/folder_organize_2026-10-01.json`.
* The repo's own docs and tests.
* git metadata.
* The user-level skill description, read at runtime only.

| Category | What was searched | Result in current tree |
|---|---|---|
| Owner Korean name, department, student no. | runtime literals + `(19|20)\d{2}-\d{5}` | 0 real; only the fake values used by the rewrite and tests |
| Owner emails / handle | 2 author emails from `git log`, GitHub handle | 1 file (`docs/codex_prompts.md:14`) |
| Phone numbers | KR mobile/landline | 0 |
| Windows profile / dev / semester paths | `C:\Users\JH`, `C:\dev\lecture-hub`, `대학\26-2` | 22 + 12 + 22 files |
| Course names | 6 short names + full names + 2 "수업 외" topics | 1,258 short-name hits in 101 files (many synthetic test fixtures) |
| Course-material file names | Hangul names with document/audio extensions, `M.D_주제_강의노트` | 52 files |
| eTL IDs/URLs | `myetl.snu.ac.kr…`, `courses/N`, `etl:N` | 7 files (a probably-real assignment id) |
| GSR room codes / bookings | `G[2-4]\d\d`, booking ids | 8 files |
| Personal service URLs | claude.ai artifact, Clova Note, MAI, GitHub | 1 real artifact link, 1 own-repo link |
| Lecture quotes | `교수` context, quoted utterances | DECISIONS, Plan.html, tests (see F-5) |
| Other people's names | professors/TAs/classmates/team | no names found as text. DECISIONS.md:97 notes that real transcripts put **student names before utterances**, which is one more reason transcripts must never ship |
| PNG metadata | tEXt/iTXt/zTXt chunks | only icon titles (harmless) |

## 2. Findings

### F-1 (high) The existing GitHub repo and its history must not be made public
* `origin` = the owner's GitHub repo, holding 17 remote branches (`hub-opt/*`, `cloud-loop`, …).
* Commit metadata on 307 commits carries an SNU email (whose local part spells the owner's name) and a personal Gmail address.
* The history adds the internal record (DECISIONS, reviews, screenshots, the real file-name plan) in every version, plus blobs that are gone from the tree: `docs/reviews/loop_kit/tour.json`, `docs/ui/exam_quiz_wrong_light.png`, and older screenshot versions (107 PNG blobs, 74 paths).
* Force-pushed-away commits stay reachable by SHA on GitHub until GitHub runs garbage collection.
* **Fix:** keep `origin` private. Publish a new repository (section 4) whose single commit's author and committer are a chosen public identity, such as a GitHub noreply address. Effort S.

### F-2 (high) All 72 screenshots in `docs/ui/*.png` show real data
* I opened `real_after_light`, `s1_library_light`, `s1_lecture_light`, `compare_s1_lecture_light`, `cal_month_light` and `notices_banner_light`.
* They show:
  * the owner's real 6-course timetable, with full course titles in the comparison shot
  * lecture counts and dates
  * a real slide file name
  * real weekly material titles
  * recording names
  * a near-verbatim professor utterance in the notices banner
* Transcript bodies are masked, but the rest is not.
* `docs/ui/mockup_main.html` also carries course names.
* **Fix:** EXCLUDE `docs/ui/` entirely. Make new screenshots from the synthetic semester (`tools/ui_headless.py` / `ui_verify.py` scratch roots), with neutral course names. Effort M (overlaps ux).

### F-3 (high) Most of `docs/` is internal record or personal context
See the classification in section 3. The worst files:
* `docs/plans/folder_organize_2026-10-01.json`/`.md`: 73 real course-material file names.
* `docs/reference/lecture_material_matching_2026-2.md`: the real recording-to-slide matching table.
* `docs/reference/pipeline_lessons_2026-2.md`: per-lecture stats.
* `docs/DECISIONS.md`: lecture quotes at :97 and :150, user chat quotes, booking times at :125.
* `docs/runbooks/gsr_booking.md:40-66` and `stable_release.md:93-105`: the owner's real booking dates, times and rooms, and a fragment of the artifact ID.
* `docs/runbooks/history_rewrite_2026-11-06.md`: names the files where the real name and student number used to be.
* `docs/plans/german_study.md`: a personal study plan.
* **Fix:** export only the allowlisted docs. Write a fresh public README and architecture overview. Effort S to exclude, M to rewrite.

### F-4 (medium) Hard-coded owner path and course list in source
* `DEFAULT_ROOT`/`SEMESTER_ROOT` = `C:\Users\<owner>\Documents\대학\26-2` appears in:
  * `src/lecturehub/booking/cli.py:16`
  * `src/lecturehub/index/clova_cli.py:15`
  * `src/lecturehub/recorder/paths.py:4`
  * `src/lecturehub/transcription/cli.py:12`
  * `src/lecturehub/ui/backend.py:37`
  * `tools/ui_verify.py:147`
* Owner course list:
  * `src/lecturehub/index/ingest.py:40` (`_ABBR` maps the 6 real course short names)
  * `src/lecturehub/ui/memorizer_link.py:34` (`DEFAULT_COURSE` = the language course)
  * docstrings: `index/etl_sync.py:9` (full real eTL course title with section), `index/class_notices.py:3` (real course + dates of a real announcement), `index/note_pack.py:35,47`, `index/archive_copy.py:4,78`, `index/organize.py:27`, `index/materials_pick.py:28`, `index/tidy.py:4`, `index/discard.py:149`, `ui/web/app.js:1639`, `ui/app.py:771`
* Together with the department name (in a user skill, not the repo), the timetable narrows identification to a small cohort.
* **Fix:** read the root from config, env or `%USERPROFILE%\Documents\LectureHub`. Derive abbreviations from the timetable. Reword docstrings with neutral examples (e.g. "수리학" → "과목A", a real eTL title → "2026-2 예시과목 (001)"). Effort M (overlaps portability).

### F-5 (medium) Real lecture quotes and real event data in tests and tools
* `tests/test_class_notices.py:16,28,65,82` and `tools/ui_verify.py:929,939`: a professor's closure announcement, near-verbatim. It has one STT error kept and is suffixed "(합성)", but it is a real utterance (compare DECISIONS.md:150).
* `tests/test_calendar.py:46,57`: another real closure utterance, paraphrased (compare DECISIONS.md:97).
* `tests/test_booking.py:95-110,326-330,882-887`: a booking id and room/time that match a real booking (DECISIONS.md:125). Many other test bookings use real dates.
* `tools/ui_verify.py:307,512`: a real lecture ULID from the owner's DB, with a real date and course in the comment.
* Real lecture-note titles: `tests/test_assignment_pack.py:203` (real assignment topic and course title), `tests/test_note_attach.py` and `tests/test_assignment_pack.py` (real `M.D_주제_강의노트` names).
* **Fix:** replace them with invented sentences, IDs, dates and topics. Keep the "misheard word" structure the tests need. Effort S.

### F-6 (medium) Project skills carry owner paths and the owner's own chat quotes
* `.claude/skills/assignment/SKILL.md:3-4,18-19`: real-looking eTL assignment id `etl:N` in the triggers, a real course name, owner paths.
* `.claude/skills/lecture-note/SKILL.md:15-16,21,46`: owner paths, plus the owner's Downloads and KakaoTalk folders.
* `.claude/skills/mai-transcribe/SKILL.md:15-16`: owner paths.
* `.claude/skills/qa-pack/SKILL.md:9-10,26,30,80`: verbatim user requests and real presentation details (course, question number, counts).
* The contest asks entrants to make their skills public, so these files will be read closely.
* **Fix:** parameterize `ROOT`/`PY` (use the app-provided env var or `lecturehub paths`). Replace triggers and examples with generic ones. Drop the dated user quotes. Effort S.

### F-7 (medium) A personal claude.ai artifact link and the owner's other repo
* `docs/reviews/cloud_loop_2026-11-05.md:22` has the full URL of the owner's real memorizer artifact. Anyone with the link may be able to open it if it was ever shared. `docs/runbooks/stable_release.md:105` has a fragment.
* `docs/codex_prompts.md:14` has a clone command for another of the owner's GitHub repos (handle visible), from which the plan docs came. That repo's branch probably holds the same plan docs with personal paths.
* **Fix:** EXCLUDE the review doc. In the sanitized codex_prompts, drop the step-0 clone block. Check the visibility of the other repo and the artifact's sharing state. Effort S. Needs the owner to check, not a product decision.

### F-8 (low) Owner identifiers in `AGENTS.md` and `CLAUDE.md`
* `AGENTS.md:25,39` hold the real data path and dev path. The file also cites the internal spec section numbers (§…).
* `CLAUDE.md` points to D3 gate and track-C history that will not exist in the public repo.
* **Fix:** write public versions with generic paths ("the semester folder you choose"). Keep the rules: read-only data folder, never commit recordings. Effort S.

### F-9 (low) `.gitignore` is not enough protection for a public repo that other students will clone and use
* It covers audio, sqlite and `_lecturehub/`.
* It does not cover `*.m4a` variants such as `.aac`/`.ogg`/`.webm`/`.opus`, transcripts (`전사본/`, `*.srt`/`*.vtt`), `*.pdf`/`*.pptx`/`*.hwp*`/`*.docx` placed by mistake, `.env.*`, `*.json` credential files (`client_secret*.json`, `service-account*.json`), `recorder.toml`, `quota.json`/`consent.json`, `*.log`, or `captions/`/`qa/`.
* **Fix:** add these patterns. Add a pre-commit secret scan (e.g. `gitleaks` or a small `tools/privacy_check.py` built from this audit's `terms.py` minus the owner literals) and run it in CI. Effort S.

### F-10 (low) Synthetic examples that look real
* `tests/test_booking.py:821` and `tests/test_clova_fetch.py:44` use example.com addresses. Fine.
* `src/lecturehub/index/assignment_pack.py:122` docstring and `tests/test_assignment_pack.py` (20 hits) use `etl:380150`, probably a real assignment id. It is not personal on its own, but swap it for `etl:123456`. Effort S.
* GSR room numbers in `booking/store.py:26` and `assets/gsr_core.js:17-26` are public facility codes. They are not personal, but the comments call them the owner's preferences ("사용자 지정"). Whether GSR booking ships at all is for the ethics/licensing auditors.

### Notes for other lanes (brief)
* portability: F-4 hard-coded roots.
* ethics: DECISIONS.md:97 confirms that real transcripts include classmates' names. No transcript, caption or QA-pack data may ever be bundled.
* security: none of the credential storage paths put values in files.
* contest: write attachments from synthetic data only.

## 3. Classification of `docs/`

| Path | Class | Reason |
|---|---|---|
| docs/README.md | EXPORT-AFTER-SANITIZING | Index. Rewrite for the public file set (drops `starter/` and `reference/`). |
| docs/codex_prompts.md | EXPORT-AFTER-SANITIZING | Valuable contest evidence (how Codex built the app). Remove the step-0 clone of the owner's other repo, `C:\dev`/profile paths, semester path and course name. |
| docs/runbooks/recorder_quickstart.md | EXPORT-AFTER-SANITIZING | User guide. Replace the 3 owner paths and 4 course names. |
| docs/Lecture_Hub_Plan.md | EXCLUDE (derive a public ARCHITECTURE.md) | Internal spec. Has real paths, course names, dates and owner workflow. Too large to sanitize line by line. |
| docs/Lecture_Hub_Plan.html | EXCLUDE | Summary of the above, with a lecture quote (:469), course names and "사용자님" voice. |
| docs/DECISIONS.md | EXCLUDE | Lecture quotes, user chat quotes, booking times, real dates, consent decisions. |
| docs/BACKLOG.md | EXCLUDE | Internal (can be re-created as public issues). |
| docs/handoff/Lecture_Hub_Handoff_2026-09-28.md | EXCLUDE | Internal handoff with paths. |
| docs/plans/folder_organize_2026-10-01.json/.md | EXCLUDE | 73 real course-material file names. |
| docs/plans/german_study.md | EXCLUDE | Personal study plan. |
| docs/prompt_v3.3_lecture_slice.md | EXCLUDE | Internal prompt with paths and course. |
| docs/reference/* (8 files) | EXCLUDE | Superseded plans/handoffs, real matching table, real per-lecture stats, legacy inventory with paths. |
| docs/reports/* (10 files) | EXCLUDE | Dev reports with course names and real data counts. |
| docs/reviews/* (8 files) | EXCLUDE | Review/scoring records. One has the artifact URL. |
| docs/runbooks/assignment_playbook.md | EXCLUDE for v1 (or sanitize if the assignment skill ships) | Course-specific memos and professor feedback. Whether the assignment helper ships at all is an ethics/owner call. |
| docs/runbooks/core_b1.md, core_b2.md, core_b2_followup.md, recorder_a1_report.md, transcribe_ps1_port_notes.md | EXCLUDE | Internal track records with real paths and course data. |
| docs/runbooks/gsr_booking.md | EXCLUDE | The owner's real booking history. |
| docs/runbooks/stable_release.md | EXCLUDE | Owner's release log, real data applies, artifact ID fragment. |
| docs/runbooks/history_rewrite_2026-11-06.md | EXCLUDE | Says where the real name and student number used to be. |
| docs/runbooks/transcription_lessons.md | EXCLUDE | Trial-and-error log on real lectures (22 course hits). It is modified uncommitted in the main checkout too. |
| docs/ui/*.png (72), docs/ui/mockup_main.html, docs/ui/README.md | EXCLUDE | Real timetable and data (F-2). Re-shoot from synthetic data. |

## 4. Export plan

**Method:** a fresh repository with one initial commit.
1. Script it (`tools/export_public.py`, M) so the export can be repeated each month for the contest's monthly rounds. The script:
   * copies the allowlist into an empty folder
   * applies the sanitizing edits
   * runs the secret/PII scan, with these runtime-only terms: owner literals, course list, profile path, artifact ID
   * fails on any hit
2. `git init` and commit with a neutral identity.
3. Push to a new public repo.

Rewriting the existing history with `filter-repo` is not recommended. It would still publish 350 commits of internal record, and every doc would need sanitizing in every version.

**Allowlist (after the edits below):**
* `src/**`. Excluded: nothing. Edit the files listed in F-4.
* `tests/**`. Edit the files listed in F-5 and F-10. `tests/fixtures/**` is already synthetic.
* `presets/*.yaml`
* `tools/cdp.py`, `tools/extract_mockup_css.py`, `tools/make_icon.py`, `tools/shortcut_app_id.py`, `tools/icon/**`, `tools/ui_headless.py`, `tools/ui_verify.py` (F-4/F-5 edits)
* `.claude/skills/**` (F-6 edits). These are the skills the contest wants public.
* `pyproject.toml`. It has no author field. Add `authors` with the chosen public identity, a `license`, and a `readme`.
* `.gitignore` (F-9 additions)
* `AGENTS.md` and `CLAUDE.md`: public rewrite (F-8)
* `docs/README.md`, `docs/codex_prompts.md`, `docs/runbooks/recorder_quickstart.md` (sanitized)
* New files: `README.md`, `ARCHITECTURE.md`, `PRIVACY.md` (what leaves the PC and to which service), `LICENSE`, `docs/screenshots/*` (synthetic)

**Denylist:**
* every `docs/` file not allowlisted above, including `docs/ui/**` and `docs/plans/**`
* `.git/` history
* `.venv/`, `_lecturehub/`, `work/`, `local/`, `.env*`, `*.sqlite`, all audio, transcripts and captions
* `docs/reviews/loop_kit/**` (deleted already, but never re-add it)
* any `recorder.toml`, `consent.json`, `quota.json`, `ui_prefs.json`, `extra_courses.json`, `transcribe_languages.json`, `qa/` review folders

**Sanitizing edits checklist:**
* Neutral course examples everywhere: replace the 6 real short names, the full titles and the two extras ("AI 외부 강의", "회계원리 영강") with e.g. 과목A/과목B or invented subjects.
* Generic paths: replace `C:\Users\<owner>`, `C:\dev\lecture-hub(-stable)` and `대학\26-2` with config/env/`%USERPROFILE%`-based defaults.
* Remove the real dates of real classes, closures and bookings from comments and tests.
* Replace the real professor quotes, the real lecture ULID, the booking id and the eTL assignment id.
* Remove verbatim user chat quotes from skills and docstrings, e.g. `transcription/qa_assist.py:1`, `index/etl_sync.py:3` and the `qa-pack` skill.
* In the screenshot-replacement pass, re-check the UI strings in `ui/web/app.js:1087,1348,2559,2721` (example "AI 외부 강의") and `german.js`/`index.html` (the language-course feature is the owner's own). Each is harmless alone; the problem is the set together.
* Final gate: run the scan on the export folder. Expect 0 hits for the owner literals, emails, profile path, artifact ID, the 6 course names and the real IDs.

**Owner decisions needed:**
* The public author identity and display name (the GitHub handle contains the owner's given name).
* Whether to keep the GSR, assignment-helper and memorizer features in the public build (they affect which docs and skills ship).
