# Lecture Hub: law, ethics, academic-integrity and contest-rule audit

- Auditor key: **ethics**. Date: 2026-11-09.
- Repo: `C:\dev\lecture-hub\.claude\worktrees\contest` (branch `contest` = main `ea616ed`). I reviewed it read-only and did web research.
- Overlaps with other auditors are marked **[privacy]**, **[security]**, **[engines]**, **[licensing]**, **[ux]** and **[contest]**.

> **Caveats.** This is not legal advice. Korean law is summarised from public sources: statutes, Supreme Court decisions as reported, and ministry guidance.
> - I could not download the SNU AI guideline PDF (the download endpoint gave the fetch tool a 404). Its content here comes from three news reports and SNU's own download page.
> - The library's group-study-room rules and Microsoft's MAI playground terms were not publicly readable.
> - Items marked *(verify)* need the owner to check them before submitting.
> - I quote no personal data. Where the repo contains names, student numbers, real lecture quotes or professors' in-class statements, I give the file and line and describe the kind of data.

---

## 1. Verdict

The core of Lecture Hub is defensible: record your own classes, transcribe them, link the slides, build personal study notes, and keep strict provenance. It fits the contest's 교육·학습 and "AI 활용문화 및 책임 있는 활용" categories, on two conditions:
- the app tells users the rules: recording permission, private use only, and classmates' voices;
- it keeps third-party data away from AI tiers that train on it.

Three things in the current build are not compatible with a public SNU entry:

1. **The assignment helper writes graded work that is ready to submit, and has an explicit AI-detection-evasion stage.**
   - It humanises the text, scans detector signals before and after, and copies the style of the student's past submissions.
   - The recorded requirement is "AI 티 안 나야 함 — im-not-ai 적극 활용".
   - See E-01 and E-02. This is a blocker.
2. **The group-study-room (GSR) booking bot has three classmates' names and student numbers hard-coded, and books a scarce campus resource automatically every day.**
   - It also chains bookings past the site's 3-hour limit.
   - See E-03. This is a blocker.
3. **Nothing in the app tells the user about lecture copyright, recording permission, or the classmates whose voices are sent to Google, Groq, Microsoft and Anthropic.**
   - The default free Gemini tier explicitly forbids sending personal information.
   - See E-04 and E-05.

There is also a contest-honesty issue. ChatGPT Edu appears nowhere in the runtime, and 296 of 336 commits carry a Claude co-author trailer. The entry must describe this truthfully, and the overhaul should make ChatGPT Edu genuinely central (E-12, **[engines]**, **[contest]**).

**Strengths worth showing in the entry, as the responsible-AI story:**
- **Per provider × course consent** (`transcription/consent.py`):
  - an agreement for a recording with no course is never stored;
  - consent can only be saved through a native confirmation-window token;
  - synthetic-test consents never count as real ones.
- **AI honesty rules** (`AGENTS.md:32-36`): quotes stay verbatim, output without evidence is discarded, and outside knowledge is flagged with a confidence level.
- **Quotes are checked against the transcript:**
  - class notices are kept only when their quote is found in the transcript (`index/class_notices.py`);
  - in-class cues are checked against every transcript within ±4 minutes (`.claude/skills/lecture-note/SKILL.md:63`).
- **AI-made quiz questions are labelled** "Claude가 만든 문제(교수 출제 아님)" (`index/exam_prep.py:29`).
- **Original data is protected:**
  - DRM bypass is an explicit non-goal (`docs/reference/Lecture_Hub_Project_Handoff_v2.md:1008-1114`);
  - original recordings and data are read-only (`AGENTS.md:25-26`);
  - real recordings, transcripts, materials and past exams are never committed (`AGENTS.md:27`).
- **eTL is read through the official Canvas API** with the student's own token, which is kept in Windows Credential Manager (`index/etl_sync.py`).
- **Recording stops itself** after long silence (`ui/backend.py:767-843`).

---

## 2. Public-build decision matrix

| Feature | Public build | Contest entry | Finding |
|---|---|---|---|
| Recording (mic / PC loopback) | **Keep.** Add first-run legal notice, per-course "녹음 허락" state and break/away reminders | Show it, including the notices | E-04 |
| Remote transcription (Gemini, Groq Whisper, Chirp) | **Keep.** Per-course consent only (no standing "*" consent), rewritten notices, no-training defaults | Show with synthetic audio | E-05 |
| MAI playground via Aside browser automation | **Remove.** Keep only the parser for files the user transcribed by hand, or use the official Azure API | Do not show | E-09 |
| Clova Note fetch via Aside | **Opt-in experimental**, off by default and unscheduled. Manual export plus import stays | Do not show | E-10 |
| eTL sync (Canvas personal token) | **Keep.** Token path only, documented, respects locked files | Show with fictional data | E-11 |
| Lecture notes (Claude, or Codex/ChatGPT Edu) | **Keep.** Add consent for text flows and a "개인 학습용·공유 금지" footer | Show with synthetic data | E-05, E-08 |
| Class notices from transcripts (Gemini text) | **Keep** under consent | Show | E-05 |
| Exam board, past exams, exam pages | **Keep local-only.** Add copyright footer and no publish feature | Synthetic exam only | E-08 |
| Live captions | **Opt-in.** Notice names instructor and classmates. Pause during discussions. Frame as accessibility | Optional, synthetic speech | E-07 |
| Q&A helper, live in-class mode | **Rehearsal mode by default.** Live mode behind a course-policy confirmation | Show rehearsal mode only | E-06 |
| qa-pack (expected questions) | **Keep** as presentation rehearsal | Can show | E-06 |
| Assignment helper (/assignment, playbook, pack, [과제 준비]) | **Remove** the drafting and humanise steps. Optionally re-scope into "policy check + tutor + disclosure" | Do not show the drafting | E-01, E-02 |
| GSR booking (`booking/`, room UI, scheduled tasks) | **Remove** | Do not show | E-03 |
| Skills to publish | Cleaned lecture-note and qa-pack only, plus a Codex/ChatGPT version | Publish these | E-14 |

---

## 3. Legal and policy background

### 3.1 Recording lectures: copyright

- **A lecture is a copyrighted work.** 저작권법 §4①1 lists 강연 as an 어문저작물.
- **Private copying (§30).** A student may copy a *published* work for non-commercial personal use.
  - "공표" means public disclosure (§2 no.25), and "공중" includes 특정 다수인 (§2 no.32). A class lecture is therefore plausibly 공표, but no court has decided this directly.
  - §36 lets a §30 user also adapt the work. That covers private transcripts and notes.
  - Sharing goes beyond private use.
  - Sources: [저작권법 (law.go.kr)](https://www.law.go.kr/법령/저작권법), [korea.legal §2 commentary](https://korea.legal/wiki/%ec%a0%80%ec%9e%91%ea%b6%8c%eb%b2%95-%ec%a0%9c2%ec%a1%b0/).
- **Ministry of Culture (MCST) student copyright guide, 2024-04-16** (「대학생이 반드시 지켜야 할 저작권 상식」, made with 한국저작권보호원), as reported:
  - recording or filming a lecture without the instructor's permission can infringe the reproduction right, except when it is only for the student's own reference;
  - posting lecture content online or on SNS is infringement even without profit;
  - filming can also infringe portrait and personal-data rights;
  - students should get permission in advance and use the recording only within that permission.
  - Sources: [MCST press release](https://www.mcst.go.kr/site/s_notice/press/pressView.jsp?pSeq=21001), [Hankyung Magazine summary](https://magazine.hankyung.com/business/article/202404163741b).
- **SNU 교무처 online-class copyright notice** (via search): course materials must not be made accessible to third parties, for example through shared IDs. The eTL 저작권보호게시판 lets instructors restrict files to view or print only. Source: [gsis.snu.ac.kr notice PDF](https://gsis.snu.ac.kr/webdata/boards/notice/dc12dbd1809efa4125a8cc4646f929c5.pdf) *(verify: PDF not readable by the fetch tool)*.
- **Technical protection measures.** Bypassing them is separately prohibited (저작권법 §104의2). The app already makes DRM bypass a non-goal; it should say so to users.

### 3.2 통신비밀보호법 (Protection of Communications Secrets Act)

- **Only participants may record a conversation.**
  - §3① and §16① (1–10 years' imprisonment) forbid recording 공개되지 아니한 타인간의 대화.
  - A participant who records is not recording "타인간의" conversation: 대법원 2006. 10. 12. 선고 2006도4981 ([summary](https://www.nepla.ai/case/%eb%8c%80%eb%b2%95%ec%9b%90/2006%eb%8f%844981)).
- **Classroom speech counts as non-public.**
  - 대법원 2024. 1. 11. 선고 2020도1538: a teacher's speech to about 30 enrolled pupils was *not* a public conversation.
  - A parent who planted a recorder was a third party, so the recording was illegal and inadmissible.
  - Sources: [법률신문 case note](https://www.lawtimes.co.kr/Case-curation/194894), [decision PDF](https://www.scourt.go.kr/sjudge/1705406803035_210643.pdf).
- **What this means for Lecture Hub:**
  - A student recording a class they attend is a participant, so the Act very likely does not apply.
  - A recorder left running while the student is away captures other people's non-public conversation. That includes breaks, stepping out, or forgetting to stop after class.
  - The same applies to a classmate's private side conversation. This is the realistic criminal risk, and the app must warn about it.

### 3.3 Voice rights and personal data

- **Voice rights (음성권) are part of personality rights.**
  - Unauthorised recording is weighed case by case: the method, any secondary use such as broadcasting or distribution, the interests pursued and the harm.
  - 대법원 2025. 10. 16. 선고 2025다204730 rejected a claim where the recording was used only in a legal dispute ([경기일보 report](https://kyeonggi.com/article/20251218580244)).
  - Distribution is what tips the balance. A 2021 Seoul Central District Court case awarded damages for broadcasting a secretly recorded call ([율촌 legal update](https://www.yulchon.com/ko/resources/publications/legal-update-view/42236/page.do)).
- **개인정보 보호법.** It binds a "개인정보처리자" who processes data *for business* (§2 no.5), so a student's purely personal use is largely outside it ([개인정보 보호법](https://www.law.go.kr/법령/개인정보보호법)).
- **Provider terms still apply.** The binding constraints in practice are the AI providers' own terms (3.6).

### 3.4 SNU rules

- **「서울대학교 AI 가이드라인」**
  - Enacted January 2026; full text posted on 2026-03-18. It covers education, research and administration ([SNU download page](https://www.snu.ac.kr/about/downloads?md=v&bbsidx=166508)).
  - As reported ([서울경제 2026-01-08](https://www.sedaily.com/article/14167941), [교육언론창 2026-01-07](https://www.educhang.co.kr/news/articleView.html?idxno=8096), [머니투데이 2026-03-03](https://www.mt.co.kr/policy/2026/03/03/2026030313051850252)):
    - students may use AI only within the scope the instructor allows;
    - students must report AI use in the prescribed way;
    - students bear final responsibility for what they submit;
    - prohibited use can be penalised as a learning-ethics violation;
    - instructors should state their policy in the syllabus and watch for unfair advantage through improper AI use;
    - everyone must keep verifying AI output;
    - researchers must prevent sensitive information leaking through AI.
- **ChatGPT Edu is conditional on the guideline.** SNU's ChatGPT Edu (2026-06 to 2027-08) is offered on condition of complying with this guideline. The service includes Codex ([CSE notice](https://cse.snu.ac.kr/ko/community/notice/25201)).
- **Recent SNU AI-misuse cases:**
  - 2026-1, a CSE major course: 36 of 62 students had used AI on assignments. Those who self-reported got 0 on the assignment; those caught got a D− ([세계일보 2026-07-30](https://www.segye.com/newsView/20260730515902)).
  - 2025-2: AI cheating on a 통계학실험 in-person exam ([세계일보 2025-11-12](https://www.segye.com/newsView/20251112515442)).
  - Further coverage: [supple](https://supple.kr/news/cmsd54umk005ttkjinjy11d99).
- **Disability support.** The 장애학생지원센터 sends accommodation notices to instructors ([SNU 장애학생 지원](https://www.snu.ac.kr/campuslife/aid/disabled)). This is the formal route when a student needs to record as an accommodation.
- **Library regulations** ([도서관 규정](https://lib.snu.ac.kr/about/libraries/central-library/c-policy/)):
  - Art. 16①2 forbids lending or borrowing student IDs or membership cards;
  - Art. 16② lets the director restrict use.
  - The detailed rules for group study rooms (daily maximum, companions, no-show penalties) sit inside the booking system *(verify with the library help desk)*.

### 3.5 Slides, notes and exams

- **Slides and exam questions are works.**
  - 대법원 2024. 7. 11. 선고 2021다272001 held that even the national exam agency's free public posting of past exam papers was **not** fair use. It also did not fall under the exam-reproduction (§32) or quotation (§28) exceptions ([법률신문](https://www.lawtimes.co.kr/news/200283), [한경 생글](https://sgsg.hankyung.com/article/2024080930691)).
- **What this means for Lecture Hub:**
  - Private study copies are fine.
  - Publishing, sharing or uploading notes that embed slides, exam pages built from past exams, or "variants" of past questions is not fine.
  - That includes uploading them as contest attachments.

### 3.6 External AI providers: what happens to lecture audio and transcripts

| Provider (app key) | What the app sends | Training on content | Retention / review | Personal-data rule | App notice today |
|---|---|---|---|---|---|
| Google Gemini API, unpaid tier (`gemini_transcribe`; `class_notices`; live-caption quick line) | Lecture audio, whole transcripts (text), live mic audio | **Yes**: content is used "to provide, improve" products and ML | Human reviewers "may read, annotate, and process" inputs and outputs | **"Do not submit sensitive, confidential, or personal information to the Unpaid Services."** Users must be 18+ | Says the free tier "may be used for product improvement". Does not mention that the audio contains *other people* ([terms](https://aistudio.google.com/docs/terms)) |
| Google Cloud Speech-to-Text, Chirp 3 (confirmed caption line) | Live audio pieces | Cloud default: no training unless data logging is opted in *(verify)* | Under Cloud terms | — | Mentions cost only |
| Groq Whisper (`whisper_groq`) | Lecture audio | Not used for training (Groq docs / app notice) | None by default, or up to 30 days for abuse checks; Zero Data Retention available | — | Accurate ([Groq: Your Data](https://console.groq.com/docs/your-data)) |
| Microsoft MAI playground (`mai_playground`) | 30-minute chunks, uploaded by browser automation | Unknown | Unknown | Terms for this demo site not found ([Office Watch](https://office-watch.com/2026/microsoft-ai-playground/)) | Says the terms are unconfirmed (`consent.py:35-39`) |
| Anthropic, Claude Code on a consumer subscription (notes, assignment pack, Q&A helper) | Transcripts, slide text, assignment files, live Q&A text | **Yes, if "Help improve Claude" is on** (consumer terms since 2025-09) | 5 years when on, 30 days when off | — | Notes flow has no consent (S4-P2). Assignment and Q&A notices do not mention training ([Anthropic](https://www.anthropic.com/news/updates-to-our-consumer-terms)) |
| OpenAI ChatGPT Edu (not used today) | — | **Not used for training by default** (Edu / Enterprise) | Under SNU's institutional agreement | Use is conditional on the SNU AI guideline | — ([OpenAI business data](https://openai.com/business-data/)) |

**Conclusion from the table.** A student cannot license a professor's lecture, or classmates' voices and names (heard during roll call), for a provider's model training.
- Defaults should avoid tiers that train on content.
- ChatGPT Edu is the one route where an SNU contract rules out training. That is the most responsible design, and the honest reason to put ChatGPT Edu at the centre of the overhaul **[engines]**.

### 3.7 Automation terms

- **Naver.** Naver's terms and policies prohibit collecting content with automated programs (macros, robots, scrapers) without permission, as reported in [국민일보/쿠키뉴스 2024-11-27](https://www.kukinews.com/article/view/kuk202411270196) and the [이노포레스트 report](https://www.innoforest.co.kr/report/NS00000366/). I could not open policy.naver.com with the fetch tool *(verify)*.
- **Microsoft MAI playground.** It is a free demo behind a Microsoft login. The documented programmatic route is Azure Speech's MAI-Transcribe ([Microsoft Learn](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe)).
- **eTL.** The Canvas REST API with the user's own personal access token is the sanctioned interface. Scraping, or driving the logged-in browser session, is not.

---

## 4. Findings

Severity has two parts: **C** = contest/release severity, **L** = legal/academic exposure. Effort: S < 2 h, M < 1 day, L more.

### E-01: The assignment helper is built to evade AI detection — C: **blocker**, L: academic misconduct facilitation

**What.** `/assignment` and its playbook exist to make AI-written coursework look human-written and look like the student's own work.

**Evidence: the skill** (`.claude/skills/assignment/SKILL.md`)
- `:10` states the goal: "AI 티가 나면 안 된다".
- `:3` lists "im-not-ai(humanize-korean) 정밀 모드 다듬기" as a pipeline stage.
- `:77-89`:
  - run `humanize-scan`;
  - rewrite in strict mode;
  - scan again to check that the signals dropped;
  - match the ending style of earlier submissions.

**Evidence: the playbook** (`docs/runbooks/assignment_playbook.md`)
- `:4` records the requirement: "AI 티 안 나야 함 — im-not-ai 적극 활용".
- `:27-28` states the aim of producing text that reads as 사람이 쓴 글.
- `:53` uses earlier submissions as "AI 티 줄이기의 기준점".
- `:69` and `:79` make humanising 필수 for reports and question-type answers.
- `:132-150` (§4):
  - check the detectors' "판별력 상위 6개 신호" before and after;
  - rewrite;
  - check that the signals drop;
  - match the student's sentence-ending and length distribution.
- `:128-129` keeps foreign-language writing at beginner level, because better phrasing would itself give the AI away.
- `:86-87`: when a course demands handwritten homework, the helper still produces the solution for the student to copy out by hand.

**Evidence: code and decision log**
- `src/lecturehub/index/assignment_pack.py`:
  - `:4` (docstring);
  - `:58` (`WRITING` types are humanised);
  - `:315-326` (`style_samples` finds the student's past submissions by a student-number pattern in file names);
  - `:331` (the schedule step "AI 티 줄이기");
  - `:624` (README line).
- `docs/DECISIONS.md:126` (P-020).
- The third-party plugin it calls (humanize-korean from im-not-ai, installed in the owner's environment, not in the repo) lists "AI detector bypass 한글" among its own trigger phrases ([project intro](https://discuss.pytorch.kr/t/im-not-ai-ai-claude-code/10666)).

**Why the built-in guard does not fix it.** The guard says not to help hide AI use in "conditional" courses (`SKILL.md:28-29`, playbook `:17`).
- Humanising is still mandatory when the policy is silent.
- When AI use is properly disclosed, there is nothing to gain from lowering detector signals.

**Why it matters**
- **Contest:** 정보화본부 runs the contest, and its ChatGPT Edu service requires compliance with the SNU AI guideline. Given SNU's 2025–2026 AI-cheating cases (3.4), a public entry that ships a detection-evasion pipeline would be disqualifying and reputationally damaging.
- **Academic:**
  - Making AI text read as human, in the student's own style, is the core of misrepresenting authorship.
  - Under the guideline, unauthorised or undisclosed use is a learning-ethics violation.
  - For degree theses, the Supreme Court has held that writing a thesis for someone (대작) can be obstruction of business: 대법원 2023. 9. 14. 선고 2021도13708 ([decision](https://www.scourt.go.kr/sjudge/1695277959277_153239.pdf)).

**Fix (public build and contest).**
- Delete from the skill: §5, the "AI 티" avoidance list (`SKILL.md:68-69`) and the style-matching rule (`:67`).
- Delete from the playbook: §4, the humanise steps in §1 and §3, and the beginner-level tuning and handwritten-homework workaround (`:86-87`, `:128-129`). When a course requires handwriting, stop.
- In code: remove `style_samples` and the `style__*` inputs; remove the humanise lines from `schedule()` and `readme()`.
- Do **not** publish this skill or this playbook.
- Keep the AI-policy finder (`ai_policy`, `class_ai_remarks`). It is honest and useful.

**Effort:** S.

### E-02: The assignment helper drafts submit-ready graded work and goes ahead when the policy is silent — C: **high**, L: medium (owner decision)

**What the evidence shows**

The trigger phrases include "과제 해줘" (`.claude/skills/assignment/SKILL.md:3`).

The helper produces a submittable file:
- `SKILL.md:60-69` drafts v1 with a title block including name and student number, at a "잘 쓴 학부생" level.
- `SKILL.md:51` looks up the name and student number.
- `SKILL.md:96-104` exports docx and html into `submit\` using the course's file-name rule.

The playbook follows the full grading path:
- `:32-40` runs from draft at D-3 to export at D-1, after which the user submits.
- §3.3 writes calculation solutions.
- §3.4 builds Excel sheets with live formulas because "채점자가 수식을 본다".
- §3.6 drafts design reports.

The app frames it the same way:
- The consent notice says the purpose is "과제 초안을 만듭니다" (`assignment_pack.py:41-42`).
- The calendar's [과제 준비] button says it "Claude Code로 과제를 시작합니다" (`src/lecturehub/ui/web/app.js:656`, `:1966`).
- When the syllabus says nothing, it goes ahead after a one-line note (`SKILL.md:30`, playbook `:19`).

**Why it matters**
- The SNU guideline puts the scope on the instructor and requires the student to report AI use.
- A tool that drafts full answers by default when the policy is silent pushes users into violations.
- In an entry about responsible AI it reads as a ghost-writer.

**Options (owner decision).**
- **(A) Remove it** from the public build and from the entry: the skill, the playbook, `assignment_*` CLI and pack code, and the [과제 준비] button. Effort S. **This is my recommendation for the November round.**
- **(B) Re-scope it into a "과제 준비 도우미"** that never writes the submission. Effort M. It would:
  - collect requirements, rubric, due date and file-name rules;
  - find the AI policy in the syllabus, eTL description and in-class remarks;
  - turn a silent policy into "ask the instructor", with a permission-email draft;
  - under a prohibited policy, help only with what the policy allows;
  - explain concepts by citing the student's own lecture notes;
  - give feedback on the student's own draft, not rewrite it;
  - always produce an "AI 활용 내역" disclosure block;
  - have no `submit\` export, no name or student-number title block, and no style imitation.

### E-03: GSR booking automation — third parties' identities, scheduled auto-booking, chaining past the cap — C: **blocker**, L: medium

**Evidence: the core script** (`src/lecturehub/booking/assets/gsr_core.js`)
- `:12-16` hard-code **three third parties' names and student numbers** as fixed companions **[privacy]**.
- `:167-185` check each companion with `getUserCheck` and send them with *every* booking, to meet the "최소 4명" rule.
- `:7` and `:27` show the site caps one booking at 3 hours, and the core chains blocks up to 12 hours.

**Evidence: the runbook** (`docs/runbooks/gsr_booking.md`)
- `:3` and `:43`: applicant plus 3 fixed companions, chained 3-hour blocks.
- `:20-22`: Claude Desktop scheduled tasks auto-book 3 days ahead at 00:05 and 09:05 every day.
- `:63`: the opening time is unknown.
- `:66`: several same-day bookings are held at once (confirmed 10/3).

**Evidence: elsewhere**
- `docs/DECISIONS.md:124` (D-060: "항상 3시간", companions fixed in the core).
- `src/lecturehub/booking/store.py:140`.
- `src/lecturehub/ui/web/app.js:2155`, `:2171` (UI text about the scheduled booking).

**Why it matters**
1. **Personal data.** Classmates' personal data sit in the repo and its history. The contest forbids this.
2. **Fairness.** GSR rooms are scarce.
   - A bot that books as soon as a day opens, extends past the per-booking cap and reuses the same companions puts automation users ahead of students who book by hand.
   - If the companions are not actually there, it also games the minimum-occupancy rule.
   - The library can restrict use (Art. 16②) and forbids lending IDs (Art. 16①2).
   - The detailed room rules are not public *(verify)*.
3. **Optics.** A "campus-room macro" in an SNU contest invites the same reaction as course-registration macros.

**Fix.**
- Leave out of the public build and the entry: `src/lecturehub/booking/`, the room UI (`openRoom`/`room*` in `ui/`), `docs/runbooks/gsr_booking.md` and `tests/test_booking.py`.
- Scrub the history **[privacy]**.
- If the owner keeps it privately:
  - no scheduled auto-booking;
  - each block beyond the site's cap needs manual confirmation;
  - companions are typed in per booking and stored outside the code;
  - only book when they will really come.

**Effort:** M.

### E-04: No notice about recording permission, copyright or third parties before recording — C: **high**, L: medium

**What is missing**
- Nothing in `src` or `docs` mentions 저작권, recording permission or 통신비밀보호법.
- There is no first-run screen. The only first-run hint is the German memoriser's.
- The consent notices are only about what providers do with data (`src/lecturehub/transcription/consent.py:24-51`).
- `AGENTS.md:30` covers external sending only.

**What already helps**
- The class-over prompts and auto-stop after long silence (`src/lecturehub/ui/backend.py:767-843`) partly mitigate the risk.
- DRM bypass is an internal non-goal (handoff v2 §16A), but users are never told.

**Why it matters**
- **Legal:**
  - private study copies fit §30 and §36;
  - MCST tells students to get permission first, and says sharing is infringement;
  - unattended recording can fall under 통신비밀보호법 §16 (3.1–3.2).
- **Contest:** judges will look for exactly this in a responsible-AI entry.

**Fix.**
1. A first-run acknowledgement: draft §5.1, stored locally.
2. A per-course "녹음 허락" field with four values (draft §5.2): 교수님이 허락함, 강의계획서 허용, 아직 확인 안 함, 금지.
   - **금지** turns off recording and live captions for that course.
   - **아직 확인 안 함** shows a reminder and a permission-email draft when recording starts.
3. While recording, a hint on the mini window: "자리를 비우면 멈추세요". Add a break reminder.
4. In PC-audio mode, one line: the same rules apply to online classes and VOD, and the app never bypasses DRM or technical protection (§104의2).
5. A README section **[ux]** for the screens.

**Effort:** M.

### E-05: Classmates' voices and the professor's lecture go to external AI without a proper notice; the default tier forbids personal data — C: **high**, L: medium (owner decision on default engines)

**Evidence**
- The notices describe what the provider may do with the user's own data. They never say the audio contains the professor and classmates, including roll-call names (`consent.py:24-51`).
- Standing consent for every named course across Google, Groq and MAI is on record (`consent.py:86-92`; `docs/DECISIONS.md:129`, D-062, recorded from the owner's instruction to treat everything as agreed).
- Transcripts go to Claude without per-course consent (`docs/reports/S4.md:22`, S4-P2; `src/lecturehub/study/note_job.py:1-4`).
- Whole transcripts go to Gemini under the audio consent (`src/lecturehub/index/class_notices.py:15-16`, `:34`).
- The assignment and Q&A notices do not mention Anthropic's consumer training setting (`src/lecturehub/index/assignment_pack.py:41-42`; consent.py `claude_qa`).
- The MAI notice admits data use is unknown (`consent.py:35-39`).

**Why it matters**
- The default engine sends lectures full of classmates' voices to Gemini's unpaid tier, which bars personal information and allows human review (3.6).
- On consumer accounts, Anthropic trains on content when the setting is on.
- Without real per-course consent, every new user's first click sends third parties' data.

**Fix**
1. **Per-course consent only** in the public build. Ship no "*" entries. Keep `grant-all` as an explicit advanced command at most.
2. **Rewrite the notices** (draft §5.3). Each should name:
   - the third parties in the audio;
   - whether the provider trains on it;
   - how long it is kept;
   - a link to the terms.
3. **Choose no-training defaults:**
   - a paid Gemini key or Chirp through the user's Cloud project;
   - Groq with Zero Data Retention;
   - **ChatGPT Edu / Codex for text tasks** **[engines]**.
   - Show a clear warning when a free Gemini key is used.
4. **Ask consent for text flows** too: notes, class notices, Q&A and assignment, per provider and course. For Anthropic, mention the "Help improve Claude" setting.
5. **Data hygiene:** an audio-retention setting (for example, delete compressed audio after the semester), and a "trim start" option to skip roll call before sending.

**Owner decision:** default engine policy. Paid or no-training tiers cost money; free tiers conflict with provider terms.

**Effort:** M.

### E-06: The live Q&A helper is designed as a hidden real-time prompter during graded presentations — C: **high**, L: academic integrity (owner decision)

**Evidence**
- The stated purpose (`src/lecturehub/transcription/qa_assist.py:1-2`): transcribe the professor's questions live during the presentation Q&A, and have Claude supply answers.
- `docs/DECISIONS.md:160` (P-044):
  - cards contain a "그대로 말할 답", an answer to read out as-is;
  - the presenter should use extended display mode so the cards **do not appear on the projector**.
- `docs/DECISIONS.md:165` (P-049): feedback given to other groups is captured from the captions and reused.
- `.claude/skills/qa-pack/SKILL.md`:
  - `:40-44` mine the live captions of earlier groups' Q&A;
  - `:64` "그대로 말할 답 2~4문장".

**Why it matters**
- The Q&A part of an assessed presentation tests the presenter's own understanding.
- Under the SNU guideline, AI help there is allowed only if the instructor permits it, and must be reported.
- Keeping the cards off the projector shows it is meant to go unseen.
- Recording other groups' Q&A also captures classmates.
- As a contest feature it would be judged as close to cheating.

**Fix.**
- Keep qa-pack preparation (digest, expected questions, practice list) as a **rehearsal** tool. This is legitimate and useful.
- Make the live panel a "연습 모드" by default, answering questions the user types or speaks.
- Put the in-class live mode behind a per-course switch (draft §5.5) that:
  - asks the user to confirm the course policy allows it;
  - suggests telling the instructor.
- Do not feature live mode in the entry.

**Owner decision:** keep live mode at all, or drop it.

**Effort:** M.

### E-07: Live captions stream the whole room to Google — C: **medium**, L: low–medium

**Evidence**
- The module streams room audio to Gemini Live (free tier) and Chirp 3 (`src/lecturehub/transcription/captions.py:1-30`).
- Consent is `google_live` per course (`:20`, `:41`).
- The notice (`consent.py:40-45`) does not mention the instructor or classmates.

**Why it matters**
- Captions are valuable for accessibility and for non-native speakers, but they send everyone's speech out in real time.
- Discussion sections and small seminars are more private.
- The Gemini unpaid-tier rule from 3.6 applies.

**Fix.**
- Notice draft §5.4, mentioning the instructor and classmates.
- A pause hint during discussions.
- Prefer Chirp (Cloud) over free Gemini.
- Present the feature as an accessibility aid, and point to 장애학생지원센터 for formal accommodations.

**Effort:** S.

### E-08: Slides, notes and past exams — copyright and sharing — C: **medium**, L: medium if shared

**Evidence**
- Notes embed rendered slide pages as images (`.claude/skills/lecture-note/SKILL.md:45`).
- Good existing rule (`:32`): do not copy paid lectures at length, and do not copy roll-call names.
- Past exams and "기출 변형(Claude가 숫자·조건을 바꿈)" are ranked first in exam prep (`src/lecturehub/index/exam_prep.py:29-32`).
- Exam pages are claude.ai artifact links (`src/lecturehub/ui/exam_pages.py:1-14`).
- Good existing rules: past exams stay local (`docs/Lecture_Hub_Plan.md:978`) and are never committed (`AGENTS.md:27`).

**Why it matters**
- Private study is fine (§30, §36).
- Notes with embedded slides and pages built from past exams are easy to share through KakaoTalk or public artifact links.
- Even the national exam agency's public posting of exam papers was not fair use (2021다272001).
- Past exams obtained informally (족보) may break course rules.
- Contest award materials are published on SNU sites.

**Fix.**
- Add a footer to every generated note and exam page (draft §5.6).
- Add no publish or share feature.
- Tell users in the docs to keep artifact links private.
- Use only synthetic slides and exams in the contest demo.

**Effort:** S.

### E-09: MAI playground driven by browser automation — C: **high**, L: medium (terms and data)

**Evidence**
- `src/lecturehub/transcription/mai_aside.py:1-25`:
  - uploads each 30-minute chunk automatically through `aside repl`;
  - records a refusal, retries once after 60 seconds, and waits 20 seconds between chunks (pacing because back-to-back sends seemed to draw refusals);
  - logs in by clicking the saved Microsoft account.
- The same rules are in `.claude/skills/mai-transcribe/SKILL.md:59-62`.
- The notice says data use is unknown (`consent.py:35-39`).
- `docs/DECISIONS.md:158` (P-042).

**Why it matters**
- The playground is a free demo, and I found no terms that allow scripted bulk use.
- Pacing requests to avoid refusals works around the service's limits.
- Uploading third parties' voices where retention is unknown is hard to justify.
- It depends on a niche AI browser for login **[security]**.

**Fix.**
- Remove it from the public build and the entry.
- Keep the MAI parser for files the user transcribed by hand.
- If MAI quality is wanted, use the documented Azure Speech MAI-Transcribe API under Azure terms **[engines]**, **[licensing]**.

**Effort:** S.

### E-10: Clova Note fetch automates Naver's web UI — C: **medium**, L: low (terms)

**Evidence**
- An Aside script lists notes and downloads audio and transcripts. It never deletes or shares, and stops at the login screen (`src/lecturehub/index/clova_fetch.py:1-12`).
- It runs on a weekly schedule (`src/lecturehub/index/clova_cli.py:1`).
- Background runs are documented in `docs/reports/B_clova_fetch_2026-11-06.md:12`, `:30`.

**Why it matters**
- Naver's terms reportedly ban automated programs (3.7).
- The data is the user's own and the frequency is low, so the legal risk is small. The account-suspension risk and the browser-agent dependency remain.

**Fix.**
- Public build: manual export from Clova Note plus the existing import (P-024), *or* an opt-in "experimental" switch with a terms warning, off by default and never scheduled.

**Effort:** S.

### E-11: eTL — keep the official API path only — C: **low**, L: low

**Evidence: the good path**
- `src/lecturehub/index/etl_sync.py`:
  - `:1-10` and `:28-33`: Canvas REST API, personal token in Credential Manager, read-only, at most once every 3 hours;
  - `:61-81`: the token never leaves eTL's host.
- `src/lecturehub/index/etl_files.py:140-146`: courses that keep their file list closed are skipped.

**Evidence: the paths to drop**
- The skill fetches the API through Claude in Chrome using the browser session (`.claude/skills/assignment/SKILL.md:38`, `:45`).
- A one-off agent harvest pulled 36 courses and 187 assignments from 2022-2 to 2026-2 (`docs/runbooks/assignment_playbook.md:8`).

**Why it matters**
- The token path is good practice and worth showing.
- Browser-session fetching and bulk historical harvesting fall outside what a product should normally touch.
- Announcements and files are course content, which is copyrighted and private.

**Fix.**
- Public build: token path only.
- Document that it is "unofficial, read-only, rate-limited, not affiliated with SNU, and only fetches files you can already download".
- Skip files that are locked or have no download URL.
- Never bypass the view-only or print-only settings of the eTL 저작권보호게시판.
- Remove the Chrome fallback from the skills.

**Effort:** S.

### E-12: Contest honesty — ChatGPT Edu is not in the runtime; most work is credited to Claude — C: **high** (owner decision)

**Evidence**
- `git grep` finds no OpenAI, ChatGPT or Codex integration in `src`. The only hits are an executor enum value (`core/migrations/0001_init.sql:263`) and Groq's OpenAI-compatible URL.
- History: 336 commits, 296 with a "Co-Authored-By: Claude" trailer, none mentioning Codex.
- Codex built the first tracks (D1–D2) "because it was the tool available" (`docs/codex_prompts.md:1-5`).

**Why it matters**
- The form asks how ChatGPT Edu was used, and the entry may be published.
- Implying ChatGPT Edu built or powers an app that runs on Claude, Gemini, Groq and MAI would be misrepresentation.
- Codex use is allowed, but it counts only if it ran on the SNU ChatGPT Edu workspace. Edu includes Codex and has run since 2026-06-05.

**Fix.**
- The owner confirms which account ran Codex.
- The entry states the tools truthfully. For example: first tracks with Codex on ChatGPT Edu; later work with Claude Code; the v2 overhaul moves text tasks to Codex / ChatGPT Edu because of SNU's no-training agreement.
- Make ChatGPT Edu a first-class engine **[engines]**, **[contest]**.

**Owner decision:** what to claim, and whether to switch engines before 11/30.

**Effort:** M (documentation S; engine work L, owned by **[engines]**).

### E-13: Contest attachments and public repo contain non-public information — C: **high**

**Evidence**
- `docs/ui/*.png` show real course names. `docs/ui/notices_banner_light.png` shows a class-notice card whose "(합성)" text mirrors a real professor's remark **[privacy]**.
- `src/lecturehub/index/class_notices.py:3-4` contains a real lecture quote in the docstring.
- `docs/runbooks/assignment_playbook.md:13-16` and `:164-168` contain:
  - real courses' AI policies;
  - a professor's in-class statement about AI, with its date;
  - past-semester course details.
- `docs/DECISIONS.md:126`, `:160` and `:165` repeat that statement and describe presentation tactics.
- `.claude/skills/qa-pack/SKILL.md:9-10`, `:29-30` and `:80` contain details of a real team project.

**Why it matters**
- The contest forbids personal, sensitive or non-public information in attachments, and will publish award materials.
- Professors' in-class statements and course policies are non-public.
- Classmates' voices are personal data.

**Fix.**
- Build a fully fictional demo semester for every screenshot and video: fictional courses, TTS-generated lecture audio, invented slides and exam.
- Never show real recordings, eTL screens or GSR pages.
- Scrub the docs before making the repo public, and publish with a fresh squashed history **[privacy]**.

**Effort:** M.

### E-14: Skills to publish must be cleaned; some must never be published — C: **medium**

**Evidence**
- The contest asks entrants to make their skills and GPTs public.
- The repo skills each have a problem:
  - `assignment` contains the evasion steps (E-01), a hard-coded owner data path (`SKILL.md:18-20`), and a course nickname plus an eTL assignment id in the trigger list (`:3`);
  - `mai-transcribe` automates a demo site (E-09);
  - `lecture-note` has a hard-coded owner path (`:15-16`) and searches the Downloads and KakaoTalk folders (`:46`) **[privacy]**;
  - `qa-pack` contains a real project (E-13).
- **Outside the repo**, the owner's Claude profile holds:
  - two user-level ghost-writing skills (report/essay "AI 티 없이 본인이 쓴 것처럼"), whose descriptions include the owner's name and student number;
  - the third-party humanize plugin.

**Fix.**
- Publish only cleaned `lecture-note` and `qa-pack` (rehearsal) skills, plus a Codex/ChatGPT version (AGENTS-style skill or custom GPT) **[engines]**.
- Leave out `assignment` and `mai-transcribe`.
- Never publish or bundle the user-level ghost-writing skills or the humanize plugin.
- Remove paths and course names.

**Effort:** S.

### E-15: No responsible-AI documentation or disclaimers for users — C: **medium**

**Evidence**
- There is no user-facing README at the repo root. `docs/README.md` is an index of internal planning documents.
- There is no ethics or AI-use page.
- The strengths listed in §1 are not explained anywhere a user would see them.

**Fix.**
- Add `docs/ETHICS.md` (Korean) and an in-app "AI 활용 원칙" page covering:
  - a summary of the SNU AI guideline (the instructor decides; disclose; verify; privacy);
  - what leaves the PC, to whom, and under which terms (the table in 3.6);
  - the copyright and private-use rules;
  - "unofficial — not affiliated with or endorsed by SNU; uses eTL's Canvas API with your own token";
  - "not legal advice".
- Use no SNU emblem.
- Feature the provenance rules in the entry as the responsible-AI story **[contest]**.

**Effort:** S.

---

## 5. Draft notice texts (Korean)

### 5.1 첫 실행: "녹음하기 전에 확인해 주세요" (5 checkboxes, then [동의하고 시작])

1. 강의는 교수님의 저작물입니다. Lecture Hub로 만든 녹음·전사·정리본은 내가 듣는 수업을 혼자 복습하는 데만 씁니다. 다른 사람에게 보내거나 커뮤니티·SNS·공유 링크로 올리지 않습니다.
2. 교수님이나 강의계획서가 녹음을 금지하면 녹음하지 않습니다. 따로 정한 바가 없으면 먼저 허락을 구하는 것이 안전합니다. 장애 등으로 녹음이 꼭 필요하면 장애학생지원센터를 통해 요청할 수 있습니다.
3. 녹음에는 다른 학생의 목소리와 이름도 담깁니다. 내가 그 자리에 없는 대화를 녹음하면 안 됩니다(통신비밀보호법). 자리를 비우거나 쉬는 시간에는 녹음을 멈춰 주세요.
4. 전사·자막·정리본처럼 외부 AI로 보내는 기능은 과목마다 따로 묻습니다. 무료 요금제는 보낸 내용을 서비스 개선에 쓸 수 있습니다.
5. 과제·시험에서 AI를 쓰는 범위는 과목 정책을 따르고, 쓴 경우 정해진 방식으로 밝힙니다(서울대학교 AI 가이드라인).

> 이 안내는 법률 자문이 아닙니다. Lecture Hub는 서울대학교의 공식 앱이 아닙니다.

### 5.2 과목 설정: 녹음 허락

`이 과목 녹음 허락: ( ) 교수님이 허락함  ( ) 강의계획서에서 허용  ( ) 아직 확인 안 함  ( ) 금지`

- **금지** → "이 과목은 녹음과 실시간 자막을 끕니다."
- **아직 확인 안 함** → 녹음을 시작할 때 한 줄: "이 과목은 녹음 허락을 아직 확인하지 않았습니다. [허락 요청 메일 초안]"

허락 요청 메일 초안:
> 교수님, 안녕하세요. ○○ 수업을 듣는 ○○○입니다. 복습을 위해 수업을 녹음해도 될지 여쭙고 싶습니다. 녹음은 저 혼자 복습하는 데만 쓰고, 다른 사람과 공유하거나 온라인에 올리지 않겠습니다. 받아쓰기에 외부 AI 서비스(○○)를 쓸 수 있는데, 원치 않으시면 쓰지 않겠습니다. 감사합니다.

### 5.3 외부 전송 동의 (template for every provider)

> {과목} 녹음을 {제공자}({요금제})로 보내 전사합니다.
> - 이 녹음에는 교수님의 강의와 다른 학생의 목소리·이름이 들어 있습니다.
> - {제공자}는 보낸 내용을 {모델 학습에 씁니다 / 쓰지 않습니다}. 보관: {기간}. 약관: {링크}
> - (Gemini 무료 키일 때) Google 약관은 무료 요금제에 개인정보를 보내지 말라고 합니다. 유료 키나 다른 엔진을 권합니다.
>
> 이 과목에서 {제공자}로 보내도 될까요?  [이 과목만 허용]  [이번 한 번만]  [보내지 않음]

Text flows get the same template, with "녹음" replaced by "전사본·자료 글". For Anthropic, add one line: "Claude 설정의 'Help improve Claude'가 켜져 있으면 보낸 내용이 모델 학습에 쓰일 수 있습니다."

### 5.4 실시간 자막

> 수업 소리를 실시간으로 {Google Chirp / Gemini}에 보내 글로 적습니다. 소리 파일은 남기지 않고 글만 저장합니다. 토론·발표처럼 다른 학생이 오래 말하는 시간에는 [일시중단]을 눌러 주세요. 이 과목 녹음 허락: {상태}

### 5.5 질의응답 도우미

- **연습 모드 (default):** "발표 연습용입니다. 내가 입력하거나 말한 질문에 준비한 자료로 답을 제안합니다."
- **Before switching on live mode:** "실제 발표(평가) 중 AI 도움은 과목 정책이 허용할 때만 쓸 수 있고, 쓴 사실을 밝혀야 합니다(서울대학교 AI 가이드라인). 이 과목에서 허용됐나요?  [허용됨 — 교수님께 알리기]  [연습 모드로]"

### 5.6 정리본·시험 페이지 꼬리말

> 개인 학습용 · 강의자료와 강의 내용의 저작권은 교수님께 있습니다 · 공유·게시 금지 · AI가 녹음과 자료로 만든 글이라 틀릴 수 있습니다(근거 표시를 확인하세요).

### 5.7 Assignment helper start screen (only if re-scoped, E-02 option B)

> 이 도구는 제출물을 대신 쓰지 않습니다. 과목의 AI 정책을 먼저 확인하고, 허용되지 않으면 자료 정리와 개념 설명만 합니다. AI를 쓴 과제에는 아래 'AI 활용 내역'을 붙이세요.

---

## 6. Contest-entry checklist (ethics side)

- [ ] The submitted build and repo have no assignment drafting or humanise steps, no GSR, and no MAI or Clova automation (E-01, E-02, E-03, E-09, E-10).
- [ ] Every screenshot and video uses a fictional demo semester: no real voices, names, eTL screens, slides or exams (E-13).
- [ ] The public repo has a fresh squashed history and no third-party personal data **[privacy]**.
- [ ] Tool attribution is truthful, the Codex account is confirmed, and Claude Code's role is stated (E-12).
- [ ] Only cleaned skills are published, plus a ChatGPT/Codex version. User-level ghost-writing skills are never published (E-14).
- [ ] The consent screens, recording-permission state and ethics page are visible in the demo. This is the responsible-AI story (E-04, E-05, E-15).
- [ ] The entry says "unofficial, not endorsed by SNU" and uses no SNU emblem.
- [ ] Eligibility: the owner is enrolled, not on leave, and a ChatGPT Edu user (contest notice).

---

## 7. Sources

**Statutes and court decisions**
- 저작권법: https://www.law.go.kr/법령/저작권법 · §2 commentary: https://korea.legal/wiki/%ec%a0%80%ec%9e%91%ea%b6%8c%eb%b2%95-%ec%a0%9c2%ec%a1%b0/
- 개인정보 보호법: https://www.law.go.kr/법령/개인정보보호법
- 대법원 2024. 1. 11. 2020도1538: https://www.lawtimes.co.kr/Case-curation/194894 · https://www.scourt.go.kr/sjudge/1705406803035_210643.pdf
- 대법원 2006. 10. 12. 2006도4981: https://www.nepla.ai/case/%eb%8c%80%eb%b2%95%ec%9b%90/2006%eb%8f%844981
- 대법원 2025. 10. 16. 2025다204730 (voice rights): https://kyeonggi.com/article/20251218580244 · 2021 Seoul Central District Court voice-rights case: https://www.yulchon.com/ko/resources/publications/legal-update-view/42236/page.do
- 대법원 2024. 7. 11. 2021다272001 (posting exam papers): https://www.lawtimes.co.kr/news/200283 · https://sgsg.hankyung.com/article/2024080930691
- 대법원 2023. 9. 14. 2021도13708 (thesis ghost-writing as obstruction of business): https://www.scourt.go.kr/sjudge/1695277959277_153239.pdf

**Government and SNU**
- MCST 2024-04-16 student copyright guide: https://www.mcst.go.kr/site/s_notice/press/pressView.jsp?pSeq=21001 · https://magazine.hankyung.com/business/article/202404163741b
- SNU AI guideline (download page): https://www.snu.ac.kr/about/downloads?md=v&bbsidx=166508 · reports: https://www.sedaily.com/article/14167941 · https://www.educhang.co.kr/news/articleView.html?idxno=8096 · https://www.mt.co.kr/policy/2026/03/03/2026030313051850252
- SNU ChatGPT Edu notice (guideline compliance, includes Codex): https://cse.snu.ac.kr/ko/community/notice/25201
- SNU AI-misuse cases: https://www.segye.com/newsView/20260730515902 · https://www.segye.com/newsView/20251112515442 · https://supple.kr/news/cmsd54umk005ttkjinjy11d99
- SNU disability support: https://www.snu.ac.kr/campuslife/aid/disabled
- SNU online-class copyright notice: https://gsis.snu.ac.kr/webdata/boards/notice/dc12dbd1809efa4125a8cc4646f929c5.pdf
- SNU library regulations: https://lib.snu.ac.kr/about/libraries/central-library/c-policy/ · facilities: https://www.snu.ac.kr/campuslife/facilities/library

**AI providers**
- Gemini API terms: https://aistudio.google.com/docs/terms (redirect from https://ai.google.dev/gemini-api/terms)
- Anthropic consumer-terms update: https://www.anthropic.com/news/updates-to-our-consumer-terms
- OpenAI business data (Edu not trained on by default): https://openai.com/business-data/
- Groq data controls: https://console.groq.com/docs/your-data
- MAI playground: https://office-watch.com/2026/microsoft-ai-playground/ · Azure MAI-Transcribe: https://learn.microsoft.com/en-us/azure/ai-services/speech-service/mai-transcribe

**Automation terms and the humanise plugin**
- Naver automated-collection terms (secondary sources): https://www.kukinews.com/article/view/kuk202411270196 · https://www.innoforest.co.kr/report/NS00000366/
- im-not-ai / humanize-korean: https://discuss.pytorch.kr/t/im-not-ai-ai-claude-code/10666
