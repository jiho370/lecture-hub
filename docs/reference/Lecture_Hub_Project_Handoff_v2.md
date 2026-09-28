# Lecture Hub --- Project Handoff & Product/Engineering Specification

> **Purpose of this document**\
> This is the source-of-context handoff document for Codex, Claude Code,
> or another coding agent.\
> Read this document before proposing architecture or writing code. Do
> not assume that every idea below is already implemented. Items are
> explicitly separated into **requirements**, **current design
> direction**, **future ideas**, and **open validation items**.

------------------------------------------------------------------------

## 0. Executive Summary

**Lecture Hub** is a lightweight Windows-first personal university study
application.

It is **not primarily an audio editor** and should not attempt to
recreate Audacity, OBS, FFmpeg, or transcription engines from scratch.

Its purpose is to connect the user's existing study pipeline:

**Lecture capture → transcription → lecture-material + transcript
processing → study HTML → retrieval/review/AI assistance**

into one coherent workflow organized around a **Lecture**, rather than
around unrelated files.

The user already has a pipeline that roughly does the following:

1.  Attend/consume a lecture.
2.  Record the lecture.
3.  Transcribe the recording, currently often using Google transcription
    tools and/or Microsoft AI tools/playgrounds.
4.  Combine the transcript with lecture materials.
5.  Process them into an HTML study artifact that is easier to
    understand.
6.  Study from that generated material.

Lecture Hub should make the beginning, orchestration, file management,
and later study/retrieval stages much easier.

### Core priorities

1.  **In-person lecture microphone recording**
2.  **Windows system-audio recording while headphones/earphones are in
    use**
3.  **Recording-health checks that prevent silent/near-silent failed
    recordings**
4.  **MP3-first interoperability**
5.  **Format conversion, size estimation, and intelligent file
    splitting**
6.  **Lecture-centric library and existing pipeline integration**
7.  **Transcript/audio/material synchronization and search**
8.  **Provider-independent AI integration**
9.  **Screen recording later, not in the initial MVP**

------------------------------------------------------------------------

# 1. Product Philosophy

## 1.1 Lecture-centric, not file-centric

Do not design the product around a folder containing unrelated files
such as:

``` text
recording.mp3
slides.pdf
transcript.txt
study.html
```

The primary domain object is a **Lecture**.

Conceptually:

``` text
Lecture
├── id
├── course
├── date
├── week/session
├── recording(s)
├── lecture_material(s)
├── transcript
├── bookmarks
├── segments
├── processing_status
├── study_artifact(s)
└── metadata
```

A user should open one lecture and immediately access its recording,
slides/PDF, transcript, bookmarks, generated HTML, processing status,
and later AI/search features.

------------------------------------------------------------------------

## 1.2 Reliability before feature breadth

The first version must solve a concrete failure mode already experienced
by the user:

> A long Audacity recording appeared to record, but the captured signal
> was extremely quiet and almost unusable.

The application must therefore prioritize **recording correctness and
observability** over visual polish.

The app should try to detect problems **before or during recording**,
rather than letting the user discover a failed 60--90 minute recording
afterward.

------------------------------------------------------------------------

## 1.3 Use proven media engines

Do **not** implement codecs, resamplers, or sophisticated media
containers from scratch unless absolutely necessary.

Preferred philosophy:

-   Windows audio capture → Windows audio APIs / WASAPI
-   Media conversion / muxing / splitting → proven libraries/tools such
    as FFmpeg where appropriate
-   Persistent metadata → SQLite or similarly reliable local storage
-   AI → replaceable provider adapters
-   UI/workflow → custom Lecture Hub code

The value of Lecture Hub is its workflow, automation, safeguards, and
study integration---not a proprietary MP3 encoder.

------------------------------------------------------------------------

## 1.4 Keep the app light

The app should remain lightweight enough to run during university
classes without meaningfully interfering with note-taking or other
normal laptop work.

During recording, avoid running transcription or LLM workloads unless
explicitly requested.

Conceptual separation:

``` text
DURING CLASS
Capture
→ Meter / Health monitoring
→ Encoding / storage
→ Bookmarks

AFTER CLASS
Transcription
→ Alignment
→ Study artifact generation
→ AI processing
```

------------------------------------------------------------------------

# 2. Primary User Scenarios

## 2.1 Scenario A --- In-person university lecture (highest priority)

The professor is speaking physically in the classroom.

Input:

-   Laptop built-in microphone, or
-   External microphone if selected.

Desired workflow:

``` text
Select course / create lecture
→ verify microphone
→ pre-recording health check
→ record
→ optional bookmarks during lecture
→ stop
→ MP3 available
→ transcription
→ attach/use lecture materials
→ existing processing pipeline
→ study HTML
```

Important characteristics:

-   Long sessions, often around an hour or more.
-   Speech intelligibility matters more than music-grade fidelity.
-   CPU/battery overhead should be low.
-   Failure detection is critical.

------------------------------------------------------------------------

## 2.2 Scenario B --- Online lecture / video / content on the laptop

The user wants to record sound produced by the laptop while listening
through headphones/earphones.

Requirement:

> Recording must work even when audio is being sent to headphones rather
> than laptop speakers.

Preferred technical direction:

-   Windows WASAPI loopback / appropriate Windows system-audio capture
    mechanism.
-   Capture the digital output stream rather than re-recording speaker
    output through a microphone.

Future enhancement:

-   Whole-system audio capture.
-   Optional per-application capture (for example Chrome only) if
    Windows APIs and implementation complexity justify it.

------------------------------------------------------------------------

## 2.3 Scenario C --- Screen recording (lower priority)

The user occasionally wants screen recording.

Possible later modes:

-   Screen + system audio
-   Screen + microphone
-   Screen + system audio + microphone

Requirements when implemented:

-   Prefer hardware encoding where available.
-   Avoid unnecessary 60 FPS defaults.
-   Provide sensible presets such as low-load / standard / high-quality
    / custom.
-   Potentially preserve microphone and system audio as separate tracks.

This is explicitly **not an initial MVP priority**.

------------------------------------------------------------------------

# 3. Capture Modes & UI

The initial landing experience should remain simple even if the
application becomes powerful.

Example:

``` text
What do you want to record?

[ 🎤 Classroom Recording ]
  Microphone

[ 🔊 PC Audio Recording ]
  Works with headphones

[ ▣ Screen Recording ]
  Screen + audio
```

Screen recording can be disabled/marked experimental until implemented.

Advanced settings should not dominate the first screen.

------------------------------------------------------------------------

# 4. Recording Health & Failure Prevention

This is a defining feature.

## 4.1 Pre-recording health check

Before a long recording begins, inspect the active source for a short
period.

Possible signals:

-   device exists
-   stream successfully opened
-   samples are arriving
-   peak level
-   RMS level
-   clipping
-   prolonged near-silence
-   sample format / sample rate
-   channel configuration

Example UI:

``` text
Input device: Microphone Array (Realtek)
Sample rate: 48 kHz
Peak: -9.3 dBFS
RMS: -23.4 dBFS
Clipping: none
Stream: healthy

✓ Recording input looks healthy
```

Problem state:

``` text
⚠ Audio signal is extremely low

Current level: ~ -70 dBFS

Possible causes:
- wrong input/output endpoint
- muted or very low source
- wrong loopback device
- application-specific volume
- driver/device issue

[ Diagnose ]
[ Change device ]
[ Record anyway ]
```

Exact thresholds must be validated empirically. Do not hard-code
arbitrary thresholds without tests.

------------------------------------------------------------------------

## 4.2 During-recording monitoring

Monitor at minimum:

-   elapsed duration
-   current/rolling level
-   peak/clipping
-   stream health
-   dropouts/buffer overruns if observable
-   active device
-   free disk space
-   estimated output size

If the source becomes disconnected or effectively silent for an unusual
period, notify the user without automatically destroying the session.

------------------------------------------------------------------------

## 4.3 Recoverability

Do not design the system so that one crash at minute 74 destroys the
entire recording.

Explore a recoverable recording architecture, for example:

``` text
audio capture
→ PCM/buffered chunks
→ recoverable temporary representation
→ encoder/output
```

On clean completion:

-   finalize output
-   verify duration/file integrity
-   clean temporary recovery data

On crash/restart:

-   offer recovery where technically possible.

The exact implementation is an engineering decision and should be tested
before finalizing.

------------------------------------------------------------------------

# 5. Audio Format Strategy

## 5.1 Default user-facing format: MP3

Current design decision:

> **MP3 should be the default final audio format.**

Reason:

The user's workflow depends heavily on uploading recordings to external
AI/transcription tools. Compatibility is more important than achieving
the best theoretical compression efficiency.

The user specifically encountered a Microsoft AI playground/workflow in
which M4A could not be attached, while MP3 was supported.

Do not assume that every Microsoft service has identical format support.
Provider/endpoint capabilities can differ.

Therefore:

-   MP3 = safest default interoperability choice
-   Other formats remain available
-   Provider presets should eventually encode actual provider
    restrictions

------------------------------------------------------------------------

## 5.2 Candidate default quality

Do **not** permanently lock the product to a bitrate without testing.

Candidate speech-oriented MP3 settings to benchmark:

-   64 kbps
-   96 kbps
-   128 kbps

Likely initial candidate:

-   mono for classroom speech where appropriate
-   96 or 128 kbps MP3
-   capture internally at a sensible native/sample rate such as 48 kHz
    when appropriate

But this must be validated using actual Korean university lecture
recordings and actual transcription services.

### Required benchmark

For the same representative lecture sample:

1.  Produce equivalent files at 64 / 96 / 128 kbps.
2.  Submit them to the transcription workflows the user actually uses.
3.  Compare:
    -   transcription quality
    -   proper nouns/technical terms
    -   missing words
    -   timestamps if applicable
    -   file size
4.  Choose the default based on measured results.

------------------------------------------------------------------------

## 5.3 Approximate MP3 sizes

For CBR, theoretical payload size is easy to estimate.

Approximate:

  Bitrate       1 hour     90 min    3 hours
  ---------- --------- ---------- ----------
  64 kbps      28.8 MB    43.2 MB    86.4 MB
  96 kbps      43.2 MB    64.8 MB   129.6 MB
  128 kbps     57.6 MB    86.4 MB   172.8 MB
  192 kbps     86.4 MB   129.6 MB   259.2 MB

Actual file size may differ slightly because of metadata/container
overhead and encoding mode.

------------------------------------------------------------------------

## 5.4 Other supported output/conversion formats

Potential choices:

-   MP3 --- default / compatibility
-   WAV --- uncompressed/lossless diagnostic/master option
-   FLAC --- lossless compressed
-   AAC/M4A --- efficient but provider compatibility varies
-   Opus --- efficient, but not ideal as universal upload default

Expose a simple preset UI first:

``` text
Audio format
● MP3 — Recommended
○ WAV — Lossless
○ FLAC — Lossless compressed
○ AAC/M4A — Efficient
○ Opus — Efficient

Quality
● Standard
○ High
○ Custom
```

Advanced mode may expose:

-   bitrate
-   VBR/CBR where applicable
-   sample rate
-   channels
-   codec-specific settings

------------------------------------------------------------------------

# 6. Conversion & File-Size UX

The user wants to convert recordings after they are saved.

Example:

``` text
lecture.wav
Duration: 1:21:43
Size: 754 MB

Convert to:

MP3 128 kbps
Estimated size: ~78 MB

MP3 96 kbps
Estimated size: ~59 MB

FLAC
Estimated size: range / measured estimate

[ Convert ]
```

Requirements:

-   Conversion should be one-click for common presets.
-   Show estimated output size before conversion when feasible.
-   For deterministic bitrate formats, calculate a close estimate.
-   For variable/lossless compression, label estimates as
    ranges/estimates rather than exact.
-   Preserve the source unless the user explicitly chooses
    replacement/deletion.

------------------------------------------------------------------------

# 7. Provider Presets

Future/medium-priority feature.

Because transcription providers differ in:

-   accepted formats
-   maximum upload size
-   duration limits
-   channel/sample requirements

create provider presets instead of hard-coding one global rule.

Concept:

``` text
Target
● General
○ Microsoft AI
○ Google
○ OpenAI
○ Custom
```

A preset can define:

``` text
accepted_formats
preferred_format
max_file_bytes
max_duration
preferred_bitrate
channel_policy
notes
```

Provider limits change over time, so they should be
configurable/updateable rather than deeply embedded in application
logic.

------------------------------------------------------------------------

# 8. Smart Split

This is an important workflow feature.

Problem:

A transcription playground/service may reject files larger than its
upload limit.

The app should be able to split a recording into acceptable pieces.

## 8.1 Requirements

-   User can specify a maximum size.
-   Provider preset can provide the maximum size automatically.
-   App estimates candidate split points.
-   Do not blindly cut at exactly 30:00 / 60:00 if speech is occurring.
-   Prefer natural pauses.
-   If a transcript exists, prefer semantic/sentence boundaries as well.

------------------------------------------------------------------------

## 8.2 Candidate algorithm

``` text
1. Determine target max size.
2. Estimate maximum duration from bitrate / measured bitrate.
3. Pick nominal boundary.
4. Search ±N seconds around nominal boundary.
5. Detect silence / low-energy pause candidates.
6. If transcript exists:
      score sentence/utterance boundaries too.
7. Select the best valid boundary.
8. Split.
9. Verify each output is under provider limit.
10. If not, adjust and retry.
```

Example:

``` text
Nominal split: 28:42
Search window: 28:12–29:12
Natural pause found: 28:51.7
→ split at 28:51.7
```

Later enhancement:

Combine:

-   silence duration
-   signal energy
-   ASR sentence boundary
-   punctuation
-   speaker-turn boundary
-   distance from target file size

into a split score.

------------------------------------------------------------------------

# 9. Bookmarks During Class

The user should be able to mark an important moment without typing notes
and missing the lecture.

Example shortcut:

``` text
Ctrl + Shift + B
```

During recording this stores only something like:

``` text
Bookmark
timestamp = 00:47:13
optional_label = null
```

After transcription/alignment, enrich it:

``` text
★ 47:13

Professor:
"This part is important for ..."

Related slide: 27

[ Play audio ]
[ Open transcript ]
[ Open study explanation ]
```

The exact shortcut must be configurable to avoid conflicts.

------------------------------------------------------------------------

# 10. Existing Study Pipeline Integration

The user already has a working or partially working pipeline.

Do not replace it unnecessarily.

Target integration:

``` text
Recording
   ↓
Transcription
   ↓
Transcript
   +
Lecture materials (PDF/PPT/etc.)
   ↓
Existing processing pipeline
   ↓
Study HTML
```

Lecture Hub should orchestrate and expose status.

Possible statuses:

``` text
Recording      complete
Slides         attached
Transcription  pending / running / complete / failed
Alignment      pending / complete
Study HTML     pending / complete
```

The existing pipeline's exact interfaces/input/output formats need to be
inspected before implementation.

------------------------------------------------------------------------

# 11. Transcript / Audio / Slide Alignment

Long-term high-value feature.

Goal:

``` text
Audio timestamp 38:21
       ↕
Transcript segment
       ↕
Slide 19
       ↕
Study HTML section 3.4
```

Clicking one representation should allow navigation to related
representations.

Possible data model:

``` text
AlignmentAnchor
- lecture_id
- start_time_ms
- end_time_ms
- transcript_segment_id
- material_id
- page_or_slide
- study_artifact_anchor
- confidence / provenance
```

Do not fabricate high confidence. Store whether links are:

-   exact/manual
-   timestamp-derived
-   heuristic
-   AI-derived

------------------------------------------------------------------------

# 12. Integrated Search

Desired later experience:

User searches:

> "Where did the professor explain Manning's equation with the river
> example?"

Result:

``` text
Hydrology
Week 6
42:13–46:51

Related slides: 22–24

[ Play ]
[ Transcript ]
[ Slides ]
[ Study HTML ]
```

Search should eventually cover:

-   transcript text
-   generated HTML
-   slide/PDF text
-   bookmarks
-   course/date metadata

Semantic search can be added later, but basic deterministic text search
should remain available.

------------------------------------------------------------------------

# 13. AI Integration

## 13.1 Provider-independent design

Do not bind the app to Claude or OpenAI.

Conceptual interface:

``` text
AIProvider
├── ClaudeCLIProvider
├── CodexCLIProvider
├── AnthropicAPIProvider
├── OpenAIAPIProvider
└── LocalProvider (future)
```

Possible operations:

``` text
answer_question(context, query)
summarize(context)
explain(context)
generate_study_artifact(...)
review_output(...)
```

Exact interfaces should remain narrow and testable.

------------------------------------------------------------------------

## 13.2 Retrieval before generation

Do not send an entire 60--90 minute transcript to an LLM for every
question.

Preferred flow:

``` text
User question
→ identify lecture/course scope
→ retrieve relevant transcript/material/HTML segments
→ construct compact grounded context
→ call selected AI provider
→ show answer with links back to source locations
```

Benefits:

-   lower token consumption
-   lower latency
-   better grounding
-   easier provider switching

------------------------------------------------------------------------

## 13.3 CLI integration

The user is interested in connecting external coding/AI CLIs such as
Claude Code or Codex where useful.

Keep CLI integration behind adapters.

Do not make core recording functionality dependent on:

-   internet connectivity
-   an AI subscription
-   a specific CLI being installed
-   an active AI quota

Recording must remain fully local and reliable.

------------------------------------------------------------------------

# 14. AI-Assisted Development Strategy

The user may alternate between Codex and Claude Code depending on
quota/availability.

This must **not** destabilize the project.

## 14.1 Repository is the memory

Do not rely on a chat session as the authoritative project state.

Suggested repository:

``` text
lecture-hub/
├── README.md
├── AGENTS.md
├── CLAUDE.md
│
├── docs/
│   ├── PRODUCT_SPEC.md
│   ├── ARCHITECTURE.md
│   ├── AUDIO_SPEC.md
│   ├── DATA_MODEL.md
│   ├── TEST_SPEC.md
│   └── DECISIONS.md
│
├── src/
├── tests/
└── ...
```

`AGENTS.md` / `CLAUDE.md` should point agents toward the same canonical
documentation instead of duplicating conflicting requirements.

Example instruction:

``` text
Before modifying architecture, read:
- docs/PRODUCT_SPEC.md
- docs/ARCHITECTURE.md
- docs/DECISIONS.md

Do not silently change product requirements.
Record important architectural decisions in DECISIONS.md.
Run the relevant tests before declaring work complete.
```

------------------------------------------------------------------------

## 14.2 Cross-model review

A useful workflow:

``` text
Codex implements
→ Claude reviews/red-teams
→ issues recorded
→ available agent fixes
→ tests decide acceptance
```

or the reverse.

The goal is to make **tests and repository documentation**, not model
identity, determine correctness.

------------------------------------------------------------------------

# 15. Technical Architecture --- Current Direction

This is a design direction, not an immutable decision.

Possible architecture:

``` text
┌─────────────────────────────────────────────┐
│               Desktop UI                    │
│       Tauri + Web frontend candidate        │
├─────────────────────────────────────────────┤
│               Native Core                   │
│              Rust candidate                 │
├──────────────┬──────────────┬───────────────┤
│ Audio        │ Media        │ Storage       │
│ WASAPI/Mic   │ FFmpeg/etc.  │ SQLite        │
│ Meter/Health │ Encode/Split │ Lecture DB    │
├──────────────┴──────────────┴───────────────┤
│          Existing Study Pipeline            │
│ Transcription → Alignment → Study HTML      │
├─────────────────────────────────────────────┤
│             AI Provider Layer               │
│ Claude · Codex · APIs · future local model  │
└─────────────────────────────────────────────┘
```

Why Tauri/Rust is being considered:

-   lightweight desktop target
-   web-based UI flexibility
-   native system integration
-   potentially lower idle footprint than bundling a full browser
    runtime

However, **do not commit to Tauri/Rust solely because this document
mentions it**.

Before locking the stack, prototype the hardest requirement:

> reliable Windows microphone + system-loopback capture with level
> monitoring and long-session stability.

If another stack provides substantially safer Windows audio integration
with acceptable footprint, document the tradeoff and propose it.

------------------------------------------------------------------------

# 16. Screen Recording Architecture --- Later

Do not prioritize this before audio core stability.

When implemented, evaluate:

-   Windows screen capture APIs
-   hardware H.264/H.265/AV1 encoders where appropriate
-   FFmpeg/media framework integration
-   multi-track audio
-   low-load presets
-   crash-safe recording containers

Potential default:

``` text
1080p
15–30 fps
hardware encoding when available
```

Do not assume 60 FPS is needed for lecture content.

------------------------------------------------------------------------

# 16A. Protected / DRM Media Compatibility

This requirement extends the normal recording-health system to protected
or DRM-controlled playback environments.

The objective is **not to bypass, defeat, decrypt, or disable DRM or
protected media paths**. The objective is to determine whether normal
OS-supported capture is available before the user commits to a long
recording, and to provide safe fallbacks when it is not.

## 16A.1 Required behavior

For PC-audio or screen capture:

1.  Attempt the normal supported capture path first.
2.  Run a short capture-compatibility test before the full recording.
3.  Verify that meaningful audio samples / video frames are actually
    arriving.
4.  If playback appears active but the captured stream is silent,
    near-silent, unavailable, black, or otherwise invalid, warn the user
    before recording.
5.  Allow testing another legitimate output/capture endpoint where
    applicable.
6.  For audio, offer microphone recording as a fallback when digital
    loopback capture is unavailable.
7.  Never report a protected/DRM diagnosis as certain solely from a
    silent stream; other device, driver, routing, or application-volume
    problems can produce similar symptoms.

Example state:

``` text
Capture Compatibility Test

System audio
██████████████  -12.4 dBFS
✓ Normal capture available

Screen
✓ Frames detected

[ Start recording ]
```

Possible restricted/problem state:

``` text
Capture Compatibility Test

Playback appears active, but the selected
loopback capture path has no meaningful signal.

⚠ Capture may be restricted by the content/player,
or the current device/routing configuration may be incorrect.

[ Test another output device ]
[ Switch to microphone recording ]
[ Cancel ]
```

## 16A.2 Screen-capture validation

When screen recording is implemented, include basic validation for cases
such as:

-   persistent black/blank frames
-   capture API returning no frames
-   protected surface behavior
-   capture source disappearing

Do not attempt to defeat protected-video mechanisms.

## 16A.3 Relationship to Recording Health Check

Protected-media compatibility is not a separate recorder.

It is an extension of the existing:

``` text
Pre-recording Health Check
        ↓
Device / stream validation
        ↓
Signal / frame validation
        ↓
Compatibility warning if abnormal
        ↓
Alternative legitimate capture path or fallback
```

This is specifically intended to prevent a user from discovering after a
long session that the recording contains silence or blank video.

## 16A.4 Explicit non-goal

Initial and future implementations must not include functionality whose
purpose is to:

-   decrypt DRM-protected media,
-   remove DRM,
-   defeat protected media paths,
-   circumvent capture restrictions,
-   extract protected source streams by bypassing the protection
    mechanism.

Normal OS-supported capture and ordinary microphone fallback remain in
scope.

# 17. Local Storage & Data

Candidate:

-   SQLite for metadata
-   filesystem for media and artifacts

Conceptual layout:

``` text
library/
└── <course>/
    └── <lecture-id>/
        ├── audio/
        ├── materials/
        ├── transcript/
        ├── artifacts/
        └── metadata/
```

Do not make filenames the sole source of metadata.

Use stable IDs internally.

Important metadata:

``` text
Lecture
Course
Recording
RecordingSource
MediaAsset
Material
Transcript
TranscriptSegment
Bookmark
ProcessingJob
StudyArtifact
AlignmentAnchor
ProviderPreset
```

------------------------------------------------------------------------

# 18. Performance Principles

During audio-only recording:

-   no continuous LLM processing
-   no unnecessary GPU work
-   no transcription unless explicitly enabled
-   no excessive waveform history retained in RAM
-   bounded buffers
-   efficient disk writes
-   avoid blocking the capture callback/thread

Monitor resource usage during long-session tests.

The target is not merely "works for 30 seconds."

Test realistic university lecture durations.

------------------------------------------------------------------------

# 19. Privacy / Offline Behavior

Recording should work offline.

Core lecture data should remain local unless the user explicitly invokes
an external transcription/AI service.

The UI should make clear when a file is about to be sent to an external
provider.

Do not silently upload recordings.

------------------------------------------------------------------------

# 20. MVP Definition

The first genuinely useful MVP should include:

## Must have

-   Create/select a Lecture
-   Microphone recording
-   Windows system-audio recording
-   Headphone-compatible loopback capture
-   Device selection
-   Pre-recording health check
-   Live level meter
-   Low-level warning
-   Clipping indication
-   Long-session stable recording
-   MP3 output
-   Duration and estimated size
-   Basic conversion
-   Smart Split by max size
-   Lecture-level file organization
-   Attach lecture material
-   Trigger/hand off to the existing transcription/HTML pipeline
-   Basic processing status

## Nice but can wait

-   rich transcript/audio synchronization
-   semantic search
-   AI Q&A
-   automatic slide alignment
-   screen recording
-   per-app system-audio capture
-   advanced study analytics

------------------------------------------------------------------------

# 21. Explicitly Out of Scope for Initial MVP

Do not spend early development time on:

-   recreating Audacity's editor
-   multitrack DAW functionality
-   music mastering
-   custom audio codec implementation
-   sophisticated video editing
-   60 FPS screen capture optimization
-   a full note-taking platform
-   an LLM running continuously during class
-   elaborate animations before audio reliability is proven

------------------------------------------------------------------------

# 22. Development Phases

## Phase 0 --- Specification

Produce/maintain:

-   PRODUCT_SPEC.md
-   ARCHITECTURE.md
-   AUDIO_SPEC.md
-   DATA_MODEL.md
-   TEST_SPEC.md
-   DECISIONS.md

Before writing a large amount of UI code.

------------------------------------------------------------------------

## Phase 1 --- Audio Core

Implement and validate:

-   microphone capture
-   Windows system-audio loopback
-   device enumeration/selection
-   level meter
-   low-level detection
-   clipping detection
-   dropout/stream-health monitoring where possible
-   recoverability strategy
-   MP3 final output
-   long-duration test

This phase is the most important technical milestone.

------------------------------------------------------------------------

## Phase 2 --- Media Utility

Implement:

-   MP3 / WAV / FLAC / AAC/M4A / Opus conversion as appropriate
-   bitrate/quality presets
-   estimated file size
-   provider presets
-   max-size splitting
-   silence-aware Smart Split
-   output verification

------------------------------------------------------------------------

## Phase 3 --- Lecture Library

Implement:

-   courses
-   lectures
-   dates/weeks
-   recordings
-   materials
-   transcript attachment
-   study artifact attachment
-   bookmarks
-   processing status

------------------------------------------------------------------------

## Phase 4 --- Existing Pipeline Integration

Connect:

``` text
recording
→ current transcription workflow
→ transcript
→ lecture material + transcript processing
→ existing HTML generation
```

Do not rewrite working pipeline components without a reason.

------------------------------------------------------------------------

## Phase 5 --- Study Workspace

Implement:

-   audio player
-   transcript viewer
-   material/PDF viewer
-   generated HTML viewer
-   timestamps
-   bookmark enrichment
-   basic alignment
-   integrated search

------------------------------------------------------------------------

## Phase 6 --- AI Integration

Implement:

-   AIProvider abstraction
-   Claude/Codex/API adapters as appropriate
-   retrieval before generation
-   grounded lecture Q&A
-   source navigation

------------------------------------------------------------------------

## Phase 7 --- Screen Recording

Only after audio and study workflow prove useful.

Implement:

-   screen capture
-   system audio
-   microphone
-   hardware encoding
-   presets
-   potentially separate audio tracks

------------------------------------------------------------------------

# 23. Testing Strategy

AI-written code must not be accepted because it "looks correct."

Tests and measurable behavior are the acceptance mechanism.

## 23.1 Audio tests

Examples:

### AUDIO-001 --- Microphone capture

Expected: - valid samples captured - correct duration - playable output

### AUDIO-002 --- WASAPI/system audio

Expected: - laptop playback captured while headphones are connected - no
dependency on microphone picking up speaker sound

### AUDIO-003 --- Near-silent source

Expected: - health check warns - user is not given a false "everything
is normal" state

### AUDIO-004 --- Clipping

Expected: - clipping condition detected/displayed

### AUDIO-005 --- Device disconnect

Expected: - recording state handles failure gracefully - existing
recording remains recoverable if possible

### AUDIO-006 --- Long recording

Test realistic duration, e.g. 90+ minutes. Expected: - no runaway memory
growth - no unexplained truncation - no corrupted output - duration
approximately correct

------------------------------------------------------------------------

### AUDIO-007 --- Protected/restricted capture compatibility

Expected: - pre-recording test verifies that meaningful samples are
actually arriving - silent/near-silent capture is not presented as
healthy - warning does not falsely assert DRM as the only possible
cause - user can test another legitimate endpoint or switch to
microphone fallback

### VIDEO-001 --- Protected/invalid screen-capture signal (when screen recording exists)

Expected: - persistent blank/black/no-frame capture is detected where
technically feasible - user receives a warning before committing to a
long recording - no DRM-bypass behavior is attempted

## 23.2 Media tests

### MEDIA-001 --- Conversion

WAV → MP3 Expected: - duration preserved within tolerance - output
playable - output settings match requested preset

### MEDIA-002 --- Size estimate

Expected: - CBR MP3 estimate close to actual result

### MEDIA-003 --- Maximum-size split

Expected: - every output ≤ requested limit with safety margin

### MEDIA-004 --- Smart boundary

Expected: - prefer detected pause near target boundary - avoid obvious
mid-word cuts where possible

------------------------------------------------------------------------

## 23.3 Pipeline tests

### PIPE-001

Recording can be associated with one Lecture.

### PIPE-002

Lecture material can be attached.

### PIPE-003

Existing transcription pipeline receives correct input.

### PIPE-004

Generated transcript/artifact returns to correct Lecture.

### PIPE-005

Failure states are visible and retryable.

------------------------------------------------------------------------

# 24. Benchmark Required Before Freezing Audio Defaults

Create a representative Korean university lecture test corpus.

At minimum compare:

``` text
MP3 64 kbps
MP3 96 kbps
MP3 128 kbps
optional lossless reference
```

Measure:

-   file size
-   subjective intelligibility
-   transcription output
-   technical terminology
-   names/numbers
-   provider acceptance
-   processing/upload time

Do not choose a larger default merely because "higher bitrate sounds
safer."

Do not choose a smaller default merely because "speech compresses well."

Use the actual workflow.

------------------------------------------------------------------------

# 25. UI Principles

The product can be technically powerful while visually simple.

## First screen

Prefer three obvious actions:

``` text
[ Classroom Recording ]
[ PC Audio Recording ]
[ Screen Recording ]
```

Do not expose codec/container terminology unless the user opens advanced
settings.

------------------------------------------------------------------------

## During recording

Prioritize:

``` text
Course / Lecture
Active source
Elapsed time
Level
Health status
Bookmark
Stop
```

Avoid distracting UI.

------------------------------------------------------------------------

## After recording

Example:

``` text
Environmental Ecology — 2026-09-28

✓ Recording        1:14:21
✓ Lecture material attached
○ Transcription    ready
○ Study HTML       not generated

[ Play ]
[ Transcribe ]
[ Convert ]
[ Split ]
[ Attach material ]
```

------------------------------------------------------------------------

# 26. Future Study Features

These are desirable but should not distract from the MVP.

## 26.1 Enriched bookmarks

Bookmark → transcript → slide → HTML section.

## 26.2 Lecture emphasis indicators

Potential factual indicators:

-   time spent on concept
-   repeated mentions
-   explicit phrases such as "important"
-   examples solved
-   slide dwell time

Avoid presenting fabricated probabilities such as "90% chance this
appears on the exam" unless there is a defensible model/data source.

## 26.3 Review state

Potential:

``` text
Concept A  ✓
Concept B  ✓
Concept C  △
Concept D  ✕
```

Could later connect quiz mistakes back to:

-   professor audio
-   transcript
-   slides
-   generated explanation

## 26.4 Cross-lecture search

Search across semester/course history.

------------------------------------------------------------------------

# 27. Open Questions / Decisions Not Yet Final

The coding agent should not silently decide these without documenting
them.

1.  Final desktop stack:
    -   Tauri/Rust?
    -   another native Windows-friendly stack?
2.  Exact Windows audio capture library/API wrapper.
3.  MP3 encoder integration strategy.
4.  Whether recording uses a temporary lossless/recoverable
    representation before final MP3.
5.  Exact health-check thresholds.
6.  Default bitrate: 96 vs 128 kbps or adaptive preset.
7.  Mono/stereo defaults for different capture modes.
8.  Exact interface to the user's current transcription pipeline.
9.  Exact interface to the current HTML generation pipeline.
10. How provider presets are updated.
11. Whether per-app Windows audio capture belongs before or after Study
    Workspace.
12. Screen recording implementation and container.
13. Packaging/update mechanism.
14. Global bookmark shortcut.
15. Whether the app should automatically detect scheduled courses in a
    later version.

Record important decisions in `docs/DECISIONS.md`.

------------------------------------------------------------------------

# 28. Recommended First Engineering Task

Do **not** begin by building the entire UI.

Build a small Windows audio proof of concept that can:

1.  Enumerate microphone devices.
2.  Enumerate/identify system-output capture path.
3.  Select:
    -   microphone, or
    -   system audio.
4.  Display live:
    -   peak
    -   RMS
    -   stream status.
5.  Record for at least 10 minutes.
6.  Save a valid output.
7.  Test headphone system-audio capture.
8.  Detect an intentionally near-silent/wrong-source case.
9.  Log dropouts/errors.
10. Verify resource usage.

Then run a longer 90-minute test.

Only after this works should the project commit heavily to UI and
pipeline integration.

------------------------------------------------------------------------

# 29. Recommended Agent Handoff Prompt

A new Codex/Claude Code session can be started with something close to:

``` text
Read this repository before changing anything.

Treat the project documentation as the source of truth, especially:
- docs/PRODUCT_SPEC.md
- docs/ARCHITECTURE.md
- docs/AUDIO_SPEC.md
- docs/DATA_MODEL.md
- docs/TEST_SPEC.md
- docs/DECISIONS.md

The product is Lecture Hub: a lightweight Windows-first university lecture capture and study workflow application.

Reliability of microphone and Windows system-audio capture is the first technical priority. Do not begin by implementing screen recording, elaborate AI features, or a large UI.

First:
1. inspect the current repository,
2. compare implementation to the documented requirements,
3. identify unresolved architectural decisions,
4. propose the smallest testable next step,
5. do not silently change requirements,
6. add tests for any behavior you implement.

When uncertain, distinguish:
- documented requirement,
- current design direction,
- your recommendation.
```

------------------------------------------------------------------------

# 30. Definition of Success

The project is successful when the user can sit down in a university
lecture and:

1.  select the course,
2.  press one obvious recording button,
3.  immediately know that audio is actually being captured at a healthy
    level,
4.  record the entire class with low system overhead,
5.  stop and obtain a broadly compatible MP3,
6.  automatically adapt/split it for the chosen transcription workflow,
7.  connect it to the lecture materials,
8.  run the existing transcript → study HTML pipeline,
9.  later search or ask questions across the lecture,
10. jump from an answer back to the professor's actual
    explanation/material.

The core product idea is:

> **Capture once. Preserve context. Process automatically. Study from
> one connected Lecture.**
