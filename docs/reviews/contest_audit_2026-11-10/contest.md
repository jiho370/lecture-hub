# Contest audit — SNU "ChatGPT Edu 활용 상시 공모전" and Lecture Hub positioning

Auditor key: **contest** · Date: 2026-11-09 · Repo: `C:\dev\lecture-hub\.claude\worktrees\contest` (branch `contest` = main ea616ed), read-only.
Working files: `...\scratchpad\audit\contest\` (fetch scripts, saved public pages, extracted PDF text).

---

## 0. Bottom line

1. **The contest wants ChatGPT Edu, and Lecture Hub barely uses it.** Nothing in the app calls ChatGPT or Codex at runtime. The only matches for openai/chatgpt/codex under `src/` are 4 incidental mentions in 3 files. In git, about 13 non-merge commits from 9/28–9/29 (tracks A/B: recorder, schema, parsers) carry no AI trailer and match the Codex prompts in `docs/codex_prompts.md`. About 296 of 336 commits are co-authored by Claude. If the entry is pitched as "an app built with Codex", it rests on the smallest part of the history. The entry needs a **real ChatGPT Edu component built before 11/30** (an in-app Codex engine and/or a public custom GPT shared in the SNU workspace), and a story that says plainly how the work was split.
2. **The topic is crowded.** The September winners (published 10/16) already include:
   - the grand prize (대상): an eTL semester assistant
   - a TA-side "eTL+"
   - a Codex skill that drives myetl in natural language
   - a workflow that turns class notes, slides and recordings into notes and mock exams with Codex
   - "course name + week → verified lecture notes from ETL slides and transcripts"
   - a lecture/notes/textbook workspace
   - a "Codex-built academic app shared as Mac/Windows editions"

   Lecture Hub needs a sharper angle: **notes where every sentence traces back to a recording timestamp, transcripts checked across several engines, and an honest "추정" (uncertain) marking**. Its eTL sync and notes are not new on their own.
3. **The winning pattern is clear.** The grand prize won on four things:
   - a quantified problem (3 events on the calendar vs 39 hidden in notices and PDFs)
   - a public custom GPT anyone at SNU can use
   - a hand-made answer key with measured results (recall 94%, 0 invented events)
   - one memorable story (a schedule clash found 76 days early) and a frank list of misses and privacy handling

   Lecture Hub's entry should follow the same shape.

---

## 1. Contest facts (primary sources)

### 1.1 Rules (contest page, notice, FAQ)
- **Who:** current students and staff with ChatGPT Edu access (FAQ Q12: students on leave and unregistered research students cannot enter).
- **Rounds:** monthly. Round 1: 9/7–9/30. Round 2: 10/1–10/31. **Round 3: 11/1–11/30 (open now)**. Round 4: 12/1–12/31. Round 5: 2027-01-01–01-31. Entries are filed in the SNU 비교과 system by searching "ChatGPT Edu 활용 상시 공모전(11월)".
- **Judging:** early the following month. The FAQ page says winners come out "around the 8th"; the notice and the FAQ header say "mid-month". September results were posted 10/16. **October results were not yet published on 11/09**, and the results page still shows only September.
- **Prizes per month:**

  | Prize | Award | Winners |
  |---|---|---|
  | 대상 | 1,000,000 KRW | 1 |
  | 최우수상 | 300,000 KRW | 3 |
  | 우수상 | 100,000 KRW | 5 |
  | 장려상 | 50,000 KRW in goods | 20 |
  | 활용상 | 10,000 KRW in goods | 100 |

  No certificate is issued.
- **Scope:** any topic, any form of use. Codex use cases are explicitly allowed. **"Skills or GPTs you built should be made public so SNU members can share and use them."** Ideas, pilot results and failure/improvement stories are also accepted.
- **Form** (from the official hwpx template, seen in the published winning PDFs):
  1. Entrant info (not published)
  2. Field: multiple choice among 교육·학습 / 연구 / 행정·업무 혁신 / 서비스·콘텐츠 개발 / AI 활용문화 / 자유주제
  3. Submission type: 활용 사례 / 아이디어 / 서비스·콘텐츠 / 기고·에세이 / 기타
  4. **One-line summary, 100 characters or fewer**
  5. Main content in three parts: 가. 무엇을 해결하고자 했나요? 나. 어떻게 활용했거나 활용할 계획인가요? 다. 어떤 효과가 있었거나 기대되나요?
  6. Attachments (optional), with the warning that they must contain no personal, sensitive or non-public information

  **FAQ: write 5 pages or fewer.**
- **Notable FAQ answers:**
  - Q1/Q1-1: the same work may also go to the 2nd SNU Generative AI Contest or to other contests; prior awards must be listed on the form.
  - Q6: resubmission next month with improvements is allowed; winners are asked to enter a different topic next time.
  - Q6-1/6-2: there is no limit on entries; to add a topic, cancel the existing application and re-apply with all topics.
  - **Q9: no personal or confidential work data; mask anything identifying.**
  - **Q11: good entries may be published in case books and teaching material, winners or not, so check that everything submitted can be made public.**
- **No scoring rubric is published** for this contest. The sister contest (2nd SNU Generative AI Contest, contest.snu.ac.kr) judges "아이디어의 창의성, AI 활용도, 실현 가능성, 파급효과". Assume similar taste. UGA's AI competition judged creativity, community impact, innovative AI use and **documentation of the development process**.

### 1.2 What won in September (round 1) — 129 winners
Names are masked on the site and omitted here.

- **대상 (1):** a student semester assistant. A read-only bookmarklet collects eTL notices, assignments, calendar and syllabus PDF excerpts. A **public custom GPT** extracts dated items, each with a source ID and an original quote, conflicts and "확인 필요" items. A dashboard shows them and exports .ics files. The 3-page form plus a 17-page attachment (5-page detail and screenshots) shows:
  - the problem in numbers (3 vs 39 events)
  - the method, with the GPT's rules ("no dates that are not in the source; every item cites its source; counts are computed with code; other students' names are not copied")
  - **validation against a 53-item human answer key over 2 runs: recall 94%, 0 unsupported events**
  - the clash story, the misses listed one by one, and a privacy paragraph
  - a GPT link and an install link. Notably, the dashboard installer was a **claude.ai artifact**, so using a non-OpenAI tool alongside Edu did not disqualify it.
- **최우수상 (3):**
  - a PDF e-signature web service hosted on an snu.ac.kr subdomain: before/after table, 55 automated tests, screenshots
  - an exchange-student report atlas: prompts shown in full, attached HTML
  - a public "notice monitor" agent: public GitHub repo, Streamlit sign-up app, before/after screenshots, the prompts used

  All are 4–5 pages: short text, a comparison table, a live link or repo.
- **우수상 (5):** 4 of the 5 are explicitly **Codex** projects: a Chrome extension; a security-check skill; a research agent with paper and open source; the indicator portal. The fifth is **a learning workspace (web, server, iPad) linking lectures, notes and textbook problem solving, with Codex implementing and the student planning and reviewing.** That last one is the closest analogue to Lecture Hub at a prize level.
- **장려상 (20)** and **활용상 (100):** many Codex and agent projects. Entries overlapping Lecture Hub:
  - 장려상:
    - Codex + myetl skill
    - eTL+ for TAs
    - **class notes (MD), slides (PPT) and recordings combined with Codex into course notes and mock exams**
    - the HTML lecture-material skill and slide editor (faculty)
  - 활용상:
    - "course name + week → verified lecture notes from ETL slides and transcripts, stored in Notion"
    - an eTL hidden-deadline planner site
    - a custom skill linking slides, lecture content and summaries
    - **an academic app built with Edu and Codex, shared as a Mac public build and a Windows academic build**
    - lecture and transcript material structured into a Notion knowledge DB
    - several "AI as a thinking coach, not an answer generator" teaching models

**What this says about the judges:**
- (a) Codex apps win often, so "built with Codex" is not rare. **Measured effect and sharing are what separate the top prizes.**
- (b) The top prizes went to tools other members can use today: a GPT link, a hosted service, a repo.
- (c) Responsible-AI design (source quotes, "확인 필요", no invented facts, privacy paragraph) is part of every top entry.
- (d) Personal productivity apps are common at the 활용상 and 장려상 levels.

---

## 2. What ChatGPT Edu at SNU provides (as stated by SNU)

- **Service:** June 2026 – August 2027 (15 months), free to current members. Log in at chatgpt.com with the SNU account. The Edu workspace is separate from personal accounts. The ID is revoked after 3 months without login.
- **Features in the SNU manual:** Chat, Projects, Deep Research, Agent, GPTs (create; Knowledge files; web, image and data-analysis tools; **share as private / link / within the organization / public**; a GPT Store inside the workspace), Codex (tasks, GitHub integration, change review), MS Office connection. The workspace supports sharing and collaboration among members.
- **Models and limits (FAQ §6–7):**
  - Since 2026-08-01 each user gets **7,000 credits per month**. They reset on the 1st and do not carry over. No top-ups.
  - Defaults: Chat uses GPT-5.6 Sol / Instant (**Instant uses no credits**). Work and Codex use GPT-5.6 **Terra**, medium reasoning, standard speed. Users can switch to Sol or Luna, or to Fast.
  - Pro and new models (e.g. "Astra") are granted on application for up to 1 month at aiapp.snu.ac.kr.
  - **Plugins are off by default**; ask ITSC to enable one.
- **Data:** inputs and outputs are **not used for OpenAI model training**. The usage rules still say data "may be stored for service improvement" and the user is responsible.
- **Usage rules judges will expect entries to respect (SNU 이용수칙):**
  - No personal data (resident ID, student number, address, contact details) and no confidential research in prompts.
  - De-identify files before upload.
  - **Verify outputs and cite real sources.**
  - Disclose AI use in official documents.
  - **Do not input others' copyrighted works without permission, and do not submit AI output as your own.**
  - Use your own account only, never share it.
  - The manual's student example adds: "check you have the right to upload lecture material and papers".
- **Policy context:**
  - The SNU AI Guideline was enacted in January 2026 (full text posted 2026-03-18). Course-level AI use is left to each professor; cheating is penalized.
  - In July 2026 one department gave zero points and D- grades for AI misuse (press).
  - **Any feature that looks like ghost-writing or evading detection is a reputational risk in an SNU-judged contest.**
- **Related:** the 2nd SNU Generative AI Contest (finals late November, results in December). The same work may be entered there too (FAQ Q1).

---

## 3. Comparable programs (calibration)

- **SNU 1st Generative AI Contest (2025):** grand prize to a personalized notice aggregator (NotiSNU). Other winners: an IRB knowledge assistant, graduation audit and rules search, a course-registration and timetable helper. Criteria: creativity, AI use, feasibility, impact, plus "real usability and completeness as a web service or app". **Notice aggregation has now won twice at SNU.**
- **Penn × OpenAI awards (May 2026):** $10,000 each to three student projects (Audemy, CaseLink, BioReason). **OpenAI "ChatGPT Futures Class of 2026"** profiles students who built working tools. The common thread is a working tool with users, framed as a public-good story.
- **Virginia Tech "ChatGPT Edu Beneficial Use Cases" report:** institutional showcases favor reusable workflows (GPTs, Projects) with a stated benefit and stated guardrails.
- **UGA Generative AI Competition:** judges weighed creativity, community impact, innovative AI use, and documentation of the development process.

Takeaway: a **reusable, shareable artifact plus measured benefit plus guardrails** beats feature count. Lecture Hub's breadth (recording, five transcription engines, eTL, Q&A, captions, assignments, room booking) can read as sprawl unless the entry centers one problem.

---

## 4. Positioning for Lecture Hub

### 4.1 Problem worth telling (pick one, with numbers)
**"Lecture content disappears."**
- Recordings fail silently.
- A single speech-to-text engine mishears names and terms (the owner's own runbook documents German I/E letter swaps).
- Slide decks and spoken explanations live apart.
- AI summaries invent things the professor never said.

Lecture Hub records reliably (mic + loopback, recovery). It transcribes with several engines and cross-checks them. It aligns transcripts to slides. Then the note step writes notes where **every claim carries a recording timestamp and a slide number, and anything not in the source is marked 추정**.

The eTL sync, Q&A and captions are supporting features, not the headline. The eTL calendar angle has already won the 대상.

### 4.2 Category and type
- **Fields:** [V] 교육·학습 · [V] 서비스·콘텐츠 개발 · optionally [V] AI 활용문화 (for the honesty rules: no invented content, 추정 marks, cross-engine checks).
- **Types:** [V] 활용 사례 · [V] 서비스·콘텐츠.

### 4.3 Title / one-line ideas (100 characters or fewer)
- 「녹음 시각이 달린 강의노트」 — 수업 녹음·여러 전사·슬라이드를 잇고, ChatGPT Edu(Codex)가 근거 없는 문장은 '추정'으로 표시하는 학생용 수업 기록 앱
- 「다시 들을 수 있는 한 학기」 — Codex로 만든 수업 녹음·전사·정리 허브와, 서울대 구성원이 바로 쓰는 공개 강의노트 GPT
- 「AI가 지어내지 않는 강의노트」 — 전사 엔진끼리 교차검증하고 모든 문장에 출처를 남기는 ChatGPT Edu 강의 정리 워크플로

(Count characters in the final form; the limit is 100.)

### 4.4 The "ChatGPT Edu를 어떻게 활용했나요" story — keep it honest
Three layers, in this order:
1. **Built with Codex (Edu login).** Say what Codex built: the recorder, schema, parsers and first tracks, from the written spec in `docs/codex_prompts.md` and the spec/decision process in `docs/Lecture_Hub_Plan.md` and `docs/DECISIONS.md`. Say that other coding agents did later work. Hiding that is a misrepresentation risk: the repo is public evidence and the contest asks for honesty. **The owner must confirm Codex ran on the SNU Edu account**, with a screenshot of Codex settings showing the Edu workspace. If it ran on a personal plan, say so.
2. **ChatGPT Edu inside the app (to build, see §5 F1).** Either or both:
   - (a) Codex as an in-app engine. The "정리본 만들기" button runs the note skill through `codex exec` on the user's own Edu login: no API key, no extra cost to students, default Terra model.
   - (b) A **public custom GPT shared in the SNU workspace**, e.g. 「강의노트 근거 검사기」. It takes the app's exported lecture pack (transcripts from several engines plus slide text) and returns notes with timestamp and slide citations, a list of 추정 items, and review questions. A student without the desktop app can still use it. This also meets "make your GPT/skill public".
3. **Publish the skills in a Codex-readable form.** Use SKILL.md format: Codex also reads skills, but verify on the Edu build. Strip owner paths. Link them from the repo.

### 4.5 Evidence to collect (before/after; mirror the 대상 rigor)
Use **synthetic or openly licensed lectures** for anything that will be published. Use real classes only for private numbers, never quotes.
- **Note faithfulness:**
  - Hand-check N lectures; for each, sample claims in the generated note.
  - Report the % of claims supported at the cited timestamp, invented claims (target 0), and the 추정 items that turned out right or wrong.
  - Compare a "single engine + plain prompt" baseline against "multiple engines + rules".
- **Transcript quality:**
  - Pick hard terms and proper nouns from a public or own-voice sample.
  - Report the error rate per engine vs. after cross-check. The runbook already records letter-name confusions, which makes a good concrete example.
- **Time:** minutes per lecture to produce review notes, before (manual) and after. Exam-prep hours if logged.
- **Reliability:**
  - Recordings captured vs. scheduled.
  - Silent failures caught by recovery (e.g., device change) and data saved.
- **Credits:** Edu credits used per lecture note on the default model. Shows that a student can live within 7,000 credits a month.
- **Adoption** (if any): how many students installed it or used the public GPT during the trial.

### 4.6 Attachments
- A 5-page form (hwpx → PDF) plus one combined PDF attachment: problem in numbers, flow diagram, validation table, Edu/Codex screenshots, full GPT instructions, limits.
- **Screenshots and demo built on a scratch root with synthetic courses.** No real course names, professors, classmates, student number, or lecture quotes. Name the source of any openly licensed sample lecture.
- **A 60–90 s demo video**: record → transcripts side by side → note with clickable timestamps → 추정 items → public GPT.
- **A public repo link** (README, LICENSE, install guide, what is excluded). A **GitHub release**, and/or a small web page with synthetic data for judges who will not install a Windows app. Every 최우수상 had a clickable link.
- The **public GPT link** (organization-wide sharing) and the published skills.
- A short **responsible-use paragraph**:
  - Record only where allowed and with the professor's consent. Notes are for personal study.
  - Slides and recordings are not uploaded publicly.
  - The Edu environment is not used for training, but no personal data goes in.
  - AI output is checked against the source.

### 4.7 Pitfalls that could disqualify or weaken the entry
1. **ChatGPT Edu is a footnote.** If Claude Code, Gemini and Groq do the visible AI work, judges score "AI 활용도 (Edu)" low. See F1.
2. **Personal or non-public data in attachments or the repo** (FAQ Q9, Q11). Real course and professor names, lecture quotes, DECISIONS/handoff docs with the owner's schedule, screenshots of the real root. This is the privacy auditor's lane, but it decides the contest as well.
3. **Copyright and recording consent.** Uploading recordings and slides to AI services conflicts on its face with the SNU rule against inputting others' works without permission. Show the consent and personal-use stance; do not attach lecture content (ethics lane).
4. **Academic-integrity optics.**
   - The assignment helper's "humanize / remove AI traces" step (im-not-ai / humanize-korean) and the exam answer pages could read as ghost-writing or detection evasion. That is a serious risk at SNU after the July 2026 case.
   - The GSR auto-booking could read as unfair automation.
   - Leave all of these out of the contest build and the narrative, or disable them by default (ethics/ux lanes).
5. **Third-party automation.** The MAI playground driven through a browser agent, the Clova Note fetch, eTL scraping. Show only the official or own-account paths (licensing/security lanes).
6. **Overlap with winners.** Pitching "eTL assistant" or "lecture notes from transcripts" without the traceability angle looks derivative. Name what is new.
7. **Overclaiming.** Numbers without a method, or "Codex built it" when most commits are Claude's. The repo makes this checkable.
8. **Too long or too broad.** Keep to 5 pages. One problem, one flow, one table.
9. **Timing.** The November round closes 11/30. If the Edu engine is not ready, enter in November as "시범 적용 + 계획" and resubmit an improved version in December (allowed). Winners are asked to change topic next time, so save the strongest version for the round you enter.

---

## 5. Findings

| ID | Severity | Title | Effort |
|---|---|---|---|
| F1 | blocker | No ChatGPT Edu/Codex in the runtime; the build history is mostly Claude | L |
| F2 | high | Topic overlaps several September winners; needs a distinct angle | S |
| F3 | high | No measured evidence yet; winners are judged on validation | M |
| F4 | high | Shareable artifact missing: skills are Claude-only with owner paths; no public GPT, README or LICENSE | M |
| F5 | high | Attachments and repo must be publishable (FAQ Q9/Q11) | M |
| F6 | medium | Integrity-sensitive features (humanize step, exam pages, GSR auto-booking, MAI automation) in the contest narrative or build | S |
| F7 | medium | Form and calendar constraints (≤100-char line, ≤5 pages, 11/30, resubmission rules, prior-award disclosure) | S |
| F8 | medium | Credit budget (7,000/month) and plugins-off defaults shape the in-app Codex engine design | M |
| F9 | low | Proof of Edu use: Codex-on-Edu screenshots and disclosure of other tools | S |
| F10 | low | Judges need a no-install demo path | S |

Details:

- **F1:** `src/` has no OpenAI/Codex engine (matches only in `src/lecturehub/index/assignment_pack.py`, `src/lecturehub/transcription/groq.py`, `src/lecturehub/core/migrations/0001_init.sql`). Note building runs through Claude Code skills (`.claude/skills/lecture-note`, `qa-pack`, `assignment`). Git: about 13 non-merge commits without an AI trailer (tracks A/B, 9/28–9/29) against about 296 Claude co-authored commits. The fix is to add a Codex engine for the note and Q&A skills (`codex exec` with the user's Edu login), behind the same skill contract, plus a public custom GPT that takes an exported lecture pack. Then rewrite the story honestly. **Needs owner decision** on which engine becomes the default and how Claude-built work is disclosed.
- **F2:** Lead with traceable notes, multi-engine transcript cross-check, recording reliability and 추정 honesty. Keep eTL sync and Q&A as supporting features.
- **F3:** Build a small evaluation on synthetic or openly licensed lectures: claim support at the cited timestamp, invented claims, transcript term errors per engine vs. cross-check, minutes per lecture, credits per note.
- **F4:** Publish SKILL.md versions without paths in the four skills (`.claude/skills/*/SKILL.md` contain owner-specific paths). Create and share the custom GPT within the SNU workspace. Add README and LICENSE (overlaps portability and licensing).
- **F5:** Strip or replace real course, professor and student data in `docs/` (handoff, DECISIONS, reports with real schedules and counts). Produce screenshots and video only from a synthetic scratch root. Attach no lecture content (privacy lane leads).
- **F6:** Exclude or disable these features by default in the public and contest build, and leave them out of the form. **Needs owner decision** on what ships.
- **F7:** Plan November as the core entry (or pilot + plan) and December as the improved resubmission.
- **F8:** Default the engine to Terra or a cheaper model with medium reasoning. Show estimated credits before a run. Chunk long lectures. Fall back gracefully when the monthly limit is hit. Do not depend on plugins that are disabled by default.
- **F9:** Screenshot Codex settings showing the SNU Edu workspace, and record credit usage per run. State plainly where Claude, Gemini or Groq are used. The 대상 itself used a claude.ai artifact, so mixed tools are acceptable if disclosed.
- **F10:** Provide a 60–90 s video, a GitHub release, and a static demo page with synthetic data. Optionally host the GPT link as the main "try it" path.

---

## 6. Sources
- Contest notice, Oct round (IST news board, post 16466): https://ist.snu.ac.kr/category/board-186-gn-tnqrnsi7-20230904142222/ (board_mode=VIEW, bid=16466)
- Contest board ("ChatGPT Edu 활용 공모전"), Sept results post 16498: https://ist.snu.ac.kr/category/board-186-GN-t5NOy3I3-20260521102037/
- September results page: https://aiplugin.snu.ac.kr/chatgpteducontest/
- Grand-prize form and attachment: https://aiplugin.snu.ac.kr/chatgpteducontest/1-046/1-1-046.pdf · https://aiplugin.snu.ac.kr/chatgpteducontest/1-046/1-1-046-1.pdf
- 최우수상 forms: https://aiplugin.snu.ac.kr/chatgpteducontest/2-1-002/2-1-002.pdf · https://aiplugin.snu.ac.kr/chatgpteducontest/2-2-064/2-2-1-064.pdf · https://aiplugin.snu.ac.kr/chatgpteducontest/2-3-078/2-3-1-078.pdf
- Contest page with FAQ (Dooray): https://snu.gov-dooray.com/share/pages/WftnFOTpQRyzX6Sy2EOstQ/4413403222341749414
- ChatGPT Edu manual, usage rules and FAQ (Dooray tree): https://snu.gov-dooray.com/share/pages/WftnFOTpQRyzX6Sy2EOstQ
- 비교과 program entry (login required): https://extra.snu.ac.kr/ptfol/pgm/view.do?dataSeq=PGM012002238
- SNU ChatGPT Edu service notice: https://cse.snu.ac.kr/en/community/notice/25201
- SNU press release "AI Native Campus": https://www.snu.ac.kr/snunow/press?md=v&bbsidx=170942
- SNU AI Guideline (full text post): https://www.snu.ac.kr/about/downloads?md=v&bbsidx=166508
- Press on the guideline and AI misconduct: https://www.hankyung.com/article/2026040377821 · https://www.segye.com/newsView/20260730515902
- 2nd SNU Generative AI Contest notice (post 16470) and contest site with criteria and 1st-round winners: https://contest.snu.ac.kr
- Penn × OpenAI awards: https://www.thedp.com/article/2026/05/penn-students-openai-award-chatgpt-futures-audemy-caselink-bioreason
- OpenAI ChatGPT Futures coverage: https://developmentstoday.com/ai-robotics/openai-chatgpt-futures-class-of-2026
- Virginia Tech ChatGPT Edu Beneficial Use Cases report: https://ai.vt.edu/content/dam/ai_vt_edu/ChatGPT-Edu-Beneficial-Use-Cases-Report.pdf
- UGA AI Competition: https://news.uga.edu/?p=102447
- Codex and ChatGPT rate cards (linked from the SNU FAQ): https://help.openai.com/ko-kr/articles/20001106-codex-rate-card · https://help.openai.com/ko-kr/articles/11481834-chatgpt-rate-card-business-enterpriseedu
