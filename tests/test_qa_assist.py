"""Track C: presentation Q&A helper (QA-001~005, user request 2026-11-07). Synthetic files and a fake Claude only."""
import io
import json
import threading
import time
import zipfile

import numpy as np
import pytest

from lecturehub.transcription import captions, qa_assist


def test_QA_013_a_busy_stop_marker_does_not_turn_a_completed_shutdown_into_an_error(tmp_path, monkeypatch):
    from pathlib import Path

    folder = tmp_path / "합성 자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본", encoding="utf-8")
    closed = []

    class Session:
        def ask(self, text, on_text=None, timeout=0):
            return {"ok": True, "text": "준비됨"}

        def close(self):
            closed.append(True)

    real_unlink = Path.unlink

    def unlink(path, *args, **kwargs):
        if path.name == "stop" and closed:
            raise PermissionError("synthetic Windows sharing violation")
        return real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", unlink)
    result = qa_assist.run(tmp_path, "합성 과목", folder, session_factory=Session, live_reader=dict,
                           stop=threading.Event(), poll_s=0.01, max_hours=0)
    assert result["ok"] and closed and qa_assist.status(tmp_path)["state"] == "stopped"


def make_pptx(path, slides):
    from pptx import Presentation
    from pptx.util import Inches

    deck = Presentation()
    for title, body, notes in slides:
        slide = deck.slides.add_slide(deck.slide_layouts[5])
        slide.shapes.title.text = title
        slide.shapes.add_textbox(Inches(1), Inches(2), Inches(6), Inches(1)).text_frame.text = body
        if notes:
            slide.notes_slide.notes_text_frame.text = notes
    deck.save(str(path))


def make_docx(path, paragraphs):
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f'<w:document xmlns:w="w"><w:body>{body}</w:body></w:document>')


def make_xlsx(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", '<workbook><sheets><sheet name="경제성" sheetId="1"/></sheets></workbook>')
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>B/C</t></si><si><t>합성안</t></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml",
                   '<worksheet><sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
                   '<row r="2"><c r="A2"><v>0.38</v></c></row></sheetData></worksheet>')


def test_QA_001_pack_reads_each_kind_once_with_labels_and_notes_first(tmp_path):
    folder = tmp_path / "합성 발표"
    (folder / "옛 시안").mkdir(parents=True)
    make_pptx(folder / "합성덱.pptx", [("합성 사업 개요", "총사업비 100억", "발표자 메모: 천천히"), ("경제성", "B/C 0.38", "")])
    (folder / "합성덱.pdf").write_bytes(b"%PDF-1.4 not read: the pptx of the same name is")
    (folder / "질문대비.md").write_text("Q. 왜 이 위치인가\nA. 합성 답", encoding="utf-8")
    (folder / "질문대비 복사본.md").write_text("Q. 왜 이 위치인가\nA. 합성 답", encoding="utf-8")  # same bytes
    make_docx(folder / "설명서.docx", ["합성 설명 문단 하나", "합성 설명 문단 둘"])
    make_xlsx(folder / "계산.xlsx")
    make_pptx(folder / "옛 시안" / "옛덱.pptx", [("옛 시안", "총사업비 120억", "")])
    pack = qa_assist.build_pack(folder)
    files = [s["file"] for s in pack["sources"]]
    assert files[0].endswith((".md", ".docx")) and files[-1].startswith("옛 시안")  # notes first, subfolder last
    assert files.index("합성덱.pptx") > max(files.index(f) for f in files if f.endswith((".md", ".docx")))
    assert "합성덱.pdf" not in files and sum(f.endswith(".md") for f in files) == 1
    text = pack["text"]
    assert "[합성덱.pptx · 슬라이드 2]\n경제성" in text and "(발표자 노트) 발표자 메모: 천천히" in text
    assert "합성 설명 문단 둘" in text and "B/C\t합성안" in text and "[계산.xlsx · 시트 경제성]" in text
    assert pack["chars"] <= qa_assist.PACK_CHARS


def test_QA_001_pack_stops_at_the_limit_and_says_which_files_were_cut(tmp_path):
    folder = tmp_path / "합성"
    folder.mkdir()
    (folder / "a.md").write_text("가" * 3000, encoding="utf-8")
    (folder / "b.md").write_text("나" * 3000, encoding="utf-8")
    pack = qa_assist.build_pack(folder, limit=4000)
    assert pack["chars"] <= 4000
    assert [s.get("skipped") for s in pack["sources"]].count("자리 없음") == 1


def test_QA_002_question_text_comes_from_gemini_lines_since_the_last_press():
    live = {"elapsed_s": 180.0, "lines": [{"at": 10, "text": "Chirp 확정 줄"}],
            "quick": [{"at": 60, "text": "오래된 말"}, {"at": 100, "text": "앞 질문"}, {"at": 150, "text": "두 번째 질문 앞부분"}],
            "interim": "그리고 끝부분"}
    text, now = qa_assist.transcript_since(live, None)
    assert text == "앞 질문\n두 번째 질문 앞부분\n그리고 끝부분" and now == 180  # first press: the last 90 s
    text, _ = qa_assist.transcript_since(live, 120)
    assert text == "두 번째 질문 앞부분\n그리고 끝부분"
    text, _ = qa_assist.transcript_since({"elapsed_s": 60, "lines": [{"at": 30, "text": "Chirp만"}]}, None)
    assert text == "Chirp만"  # Chirp alone: its lines are used


class FakeSession:
    def __init__(self):
        self.sent = []

    def ask(self, text, on_text=None, timeout=0):
        self.sent.append(text)
        if text.startswith("[발표 자료]"):
            return {"ok": True, "text": "준비됨"}
        answer = "질문: 합성 질문\n답: 합성 답입니다.\n근거:\n- 합성 근거 [합성덱.pptx · 슬라이드 2]"
        for i in range(0, len(answer), 10):
            on_text and on_text(answer[:i + 10])
        return {"ok": True, "text": answer, "first_s": 0.1, "total_s": 0.3}

    def close(self):
        pass


def test_QA_003_run_loads_materials_and_class_transcript_then_answers_each_press(tmp_path):
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본: B/C 0.38", encoding="utf-8")
    class_file = tmp_path / "수업.txt"
    class_file.write_text("# 실시간 자막\n[00:10] 앞 조 발표에 대한 합성 코멘트\n", encoding="utf-8-sig")
    live = {"elapsed_s": 300.0, "file": str(class_file), "engines": {"confirmed": "chirp_3@us", "quick": "live"},
            "lines": [{"at": 10, "text": "앞 조 발표에 대한 합성 코멘트"}],
            "quick": [], "interim": ""}
    session = FakeSession()
    stop = threading.Event()
    done = {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "합성 과목", folder,
                                                                   session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)),
                          daemon=True)
    th.start()
    deadline = time.monotonic() + 30  # upper bound only (BelowNormal full runs are slow)
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    assert "합성 대본: B/C 0.38" in session.sent[0] and "앞 조 발표에 대한 합성 코멘트" in session.sent[0]
    qa_assist.request_answer(tmp_path)  # nothing heard yet
    while len(qa_assist.status(tmp_path).get("cards", [])) < 1 and time.monotonic() < deadline:
        time.sleep(0.02)
    live["elapsed_s"] = 400.0
    live["lines"].append({"at": 250, "text": "확정 줄 새로"})  # Chirp, behind, before the question window
    with class_file.open("a", encoding="utf-8") as out:  # the helper reads new class lines from the captions file
        out.write("[04:10] 확정 줄 새로\n[06:39] 질문 창 안의 확정 줄\n")
    live["quick"] = [{"at": 395, "text": "B/C가 왜 낮죠"}]
    qa_assist.request_answer(tmp_path)
    while not ((qa_assist.status(tmp_path).get("cards") or [{}, {}]) + [{}, {}])[1].get("done") and time.monotonic() < deadline:
        time.sleep(0.02)
    cards = qa_assist.status(tmp_path)["cards"]
    assert "말이 없습니다" in cards[0]["error"]
    assert cards[1]["answer"].startswith("질문: 합성 질문") and cards[1]["transcript"] == "B/C가 왜 낮죠"
    assert "B/C가 왜 낮죠" in session.sent[-1] and "확정 줄 새로" in session.sent[-1]  # Chirp lines that came since
    assert "질문 창 안의 확정 줄" not in session.sent[-1]  # inside the question window: kept for later
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"] and qa_assist.status(tmp_path)["state"] == "stopped"


def test_QA_003_empty_folder_never_starts_claude(tmp_path):
    (tmp_path / "빈 폴더").mkdir()
    result = qa_assist.run(tmp_path, "합성", tmp_path / "빈 폴더", session_factory=lambda: pytest.fail("no Claude"),
                           live_reader=lambda: {})
    assert not result["ok"] and "자료" in result["error"]


class FakeProc:
    def __init__(self, lines):
        self.stdin = io.StringIO()
        self.stdout = iter(lines)

    def wait(self, timeout=None):
        return 0


def test_QA_004_session_streams_text_deltas_and_ends_on_result():
    def ev(text):
        return json.dumps({"type": "stream_event", "event": {"type": "content_block_delta",
                                                             "delta": {"type": "text_delta", "text": text}}}) + "\n"

    lines = [json.dumps({"type": "system"}) + "\n", ev("질문: "), ev("합성"),
             json.dumps({"type": "result", "result": "질문: 합성", "is_error": False}) + "\n"]
    session = qa_assist.ClaudeSession(["claude"], cwd=".", popen=lambda *a, **k: FakeProc(lines))
    seen = []
    result = session.ask("합성 질문", on_text=seen.append, timeout=5)
    assert result["ok"] and result["text"] == "질문: 합성" and seen[-1] == "질문: 합성"
    assert json.loads(session.process.stdin.getvalue())["message"]["content"] == "합성 질문"


def test_QA_005_claude_runs_without_tools_settings_or_mcp():
    args = qa_assist.claude_args("claude.exe")
    assert args[args.index("--tools") + 1] == "" and "--strict-mcp-config" in args
    assert args[args.index("--setting-sources") + 1] == "" and "--no-session-persistence" in args
    assert args[args.index("--system-prompt") + 1] == qa_assist.SYSTEM and "자료에 없음" in qa_assist.SYSTEM
    assert args[args.index("--input-format") + 1] == "stream-json"


class CountingQuick:
    made = []

    def __init__(self, key, on_event, on_error):
        self.on_event = on_event
        self.thread = threading.Thread(target=lambda: None)
        CountingQuick.made.append(self)

    def start(self):
        self.thread.start()

    def feed(self, piece):
        if piece is None:
            self.on_event("final", "질의응답 질문")


def test_CAP_009_gemini_live_can_be_switched_on_while_chirp_runs(tmp_path):
    """User 2026-11-07: Chirp through the class, Gemini Live added for the Q&A."""
    CountingQuick.made = []
    tone = (8000 * np.sin(2 * np.pi * 220 * np.arange(int(6 * captions.RATE)) / captions.RATE)).astype(np.int16)
    data = tone.tobytes()

    def source(out, stop):
        for i in range(0, len(data), captions.PIECE * 2):
            if i == captions.PIECE * 2 * 10:
                captions.request_quick(tmp_path, True)
            out(data[i:i + captions.PIECE * 2])
            time.sleep(0.01)

    result = captions.run(tmp_path, "합성 과목", source=source, recognize=lambda c: "합성 확정", gemini_key="k",
                          quick_factory=CountingQuick, quick_on=False)
    assert len(CountingQuick.made) == 1 and result["lines"] == 1
    live = json.loads((tmp_path / "_lecturehub" / "captions" / "live.json").read_text(encoding="utf-8"))
    assert live["engines"]["quick"] and [q["text"] for q in live["quick"]] == ["질의응답 질문"]
    assert live["lines"][0]["text"] == "합성 확정"  # Chirp lines stay the captions


def test_QA_006_a_press_whose_file_is_still_open_is_answered_on_the_next_round(tmp_path, monkeypatch):
    """Windows: the request file can be held a moment (being written, virus scan); the helper must not die (WinError 32)."""
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본", encoding="utf-8")
    live = {"elapsed_s": 300.0, "engines": {"quick": "live"}, "lines": [],
            "quick": [{"at": 295, "text": "합성 질문 하나"}], "interim": ""}
    real_unlink, held = type(tmp_path).unlink, {"n": 0}

    def unlink(self, missing_ok=False):
        if self.parent.name == "ask" and self.suffix == ".json" and self.is_relative_to(tmp_path) and held["n"] < 2:
            held["n"] += 1
            raise PermissionError(32, "다른 프로세스가 파일을 사용 중")
        return real_unlink(self, missing_ok=missing_ok)

    session, stop, done = FakeSession(), threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "합성 과목", folder,
                                                                   session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)),
                          daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    monkeypatch.setattr(type(tmp_path), "unlink", unlink)
    qa_assist.request_answer(tmp_path)
    while not ((qa_assist.status(tmp_path).get("cards") or [{}])[0].get("done")) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert held["n"] == 2 and th.is_alive()
    assert qa_assist.status(tmp_path)["cards"][0]["transcript"] == "합성 질문 하나"
    assert not list((tmp_path / "_lecturehub" / "qa" / "ask").glob("*"))  # no request or temp file left
    monkeypatch.undo()
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"]


def test_QA_007_status_waits_out_a_moment_when_the_file_is_being_replaced(tmp_path, monkeypatch):
    """Windows: qa.json can be unreadable for a moment (os.replace); the screen must not see "off" with no cards."""
    folder = tmp_path / "_lecturehub" / "qa"
    folder.mkdir(parents=True)
    (folder / "qa.json").write_text('{"state": "stopped", "cards": [{"answer": "합성"}]}', encoding="utf-8")
    real, failures = type(tmp_path).read_text, {"n": 0}

    def read_text(self, *a, **k):
        if self.name == "qa.json" and failures["n"] < 3:
            failures["n"] += 1
            raise PermissionError(32, "다른 프로세스가 파일을 사용 중")
        return real(self, *a, **k)

    monkeypatch.setattr(type(tmp_path), "read_text", read_text)
    assert qa_assist.status(tmp_path)["cards"] == [{"answer": "합성"}] and failures["n"] == 3
    failures["n"] = -100  # unreadable the whole time
    assert qa_assist.status(tmp_path) == {"state": "unknown"}
    monkeypatch.undo()
    (folder / "qa.json").unlink()
    assert qa_assist.status(tmp_path) == {"state": "none"}  # no helper: said at once


def test_QA_009_a_typed_question_is_answered_without_the_captions(tmp_path):
    """P-050 (user 2026-11-07: 내가 타이핑도 칠 수 있고): the typed words are the question; captions are not read."""
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본", encoding="utf-8")
    reads = []
    live = {"elapsed_s": 300.0, "engines": {"quick": "live"}, "lines": [], "quick": [{"at": 295, "text": "자막 속 말"}],
            "interim": ""}
    session, stop, done = FakeSession(), threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "합성 과목", folder, session_factory=lambda: session,
                                                                   live_reader=lambda: reads.append(1) or live, stop=stop,
                                                                   poll_s=0.02)), daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    before = len(reads)
    qa_assist.request_answer(tmp_path, "  환경용수는 법적 의무인가요?  ")
    while not (qa_assist.status(tmp_path).get("cards") and qa_assist.status(tmp_path)["cards"][0].get("done")) \
            and time.monotonic() < deadline:
        time.sleep(0.02)
    card = qa_assist.status(tmp_path)["cards"][0]
    assert card["typed"] and card["transcript"] == "환경용수는 법적 의무인가요?" and card["answer"].startswith("질문:")
    assert "[발표자가 직접 입력한 질문]\n환경용수는 법적 의무인가요?" in session.sent[-1] and "자막 속 말" not in session.sent[-1]
    assert len(reads) == before  # the captions were not read for a typed question
    qa_assist.request_answer(tmp_path)  # HELP still reads the captions
    while (len(qa_assist.status(tmp_path).get("cards") or []) < 2 or not qa_assist.status(tmp_path)["cards"][1].get("done")) \
            and time.monotonic() < deadline:
        time.sleep(0.02)
    assert "자막 속 말" in session.sent[-1] and not qa_assist.status(tmp_path)["cards"][1].get("typed")
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"]


def test_QA_010_the_presenter_chooses_where_the_question_starts(tmp_path):
    """P-051 (user 2026-11-07: 질문 녹음 시작 지점 — 어디서부터 녹음 시작할지): [질문 시작] or a clicked line."""
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본", encoding="utf-8")
    live = {"elapsed_s": 300.0, "engines": {"quick": "live"}, "lines": [], "interim": "",
            "quick": [{"at": 150, "text": "발표자 마무리 말"}, {"at": 210, "text": "교수 질문 앞부분"}, {"at": 230, "text": "교수 질문 뒷부분"}]}
    session, stop, done = FakeSession(), threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "합성 과목", folder, session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)), daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    qa_assist.request_answer(tmp_path, start=210)
    while True:
        cards = qa_assist.status(tmp_path).get("cards") or []
        if (cards and cards[0].get("done")) or time.monotonic() > deadline:
            break
        time.sleep(0.02)
    assert cards[0]["transcript"] == "교수 질문 앞부분\n교수 질문 뒷부분"  # from the chosen line, not the last 90 s
    qa_assist.request_answer(tmp_path, start=290)  # nothing said after the start yet: say so, no 90-s fallback
    while True:
        cards = qa_assist.status(tmp_path).get("cards") or []
        if len(cards) > 1 or time.monotonic() > deadline:
            break
        time.sleep(0.02)
    assert "질문 시작(04:50) 뒤로" in cards[1]["error"] and len(session.sent) == 2  # materials, one answer
    from lecturehub.transcription import captions as caps
    assert caps.Board.clock(6978.2) == "1:56:18"  # the same clock past an hour
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"]
    ask = tmp_path / "_lecturehub" / "qa" / "ask"
    qa_assist.request_answer(tmp_path, "직접 친 질문", start=10)  # typed: the start does not apply
    assert [json.loads(p.read_text(encoding="utf-8")) for p in ask.glob("*.json")] == [{"text": "직접 친 질문"}]


def test_QA_011_class_file_lines_are_read_once_whole_and_before_the_window(tmp_path):
    path = tmp_path / "자막.txt"
    path.write_text("# 실시간 자막 · 합성\n[00:10] 첫 줄\n# 일시중단 00:20\n[1:00:05] 한 시간 뒤\n[1:00:30] 쓰는 중", encoding="utf-8-sig")
    text, offset = qa_assist.class_file_new(str(path), 0)
    assert text == "[00:10] 첫 줄\n[1:00:05] 한 시간 뒤"  # "#" notes skipped, the unfinished line left
    assert qa_assist.class_file_new(str(path), offset) == ("", offset)
    with path.open("a", encoding="utf-8") as out:
        out.write("\n[1:01:00] 다음\n")
    text, offset2 = qa_assist.class_file_new(str(path), offset, before_s=3630)  # 1:00:30 is inside the window
    assert text == "" and offset2 == offset
    assert qa_assist.class_file_new(str(path), offset)[0] == "[1:00:30] 쓰는 중\n[1:01:00] 다음"
    assert qa_assist.class_file_new(str(tmp_path / "없음.txt"), 5) == ("", 5)


def test_QA_011_new_class_lines_go_in_while_nobody_asks(tmp_path, monkeypatch):
    """P-051 (user 2026-11-07: 강의녹음은 따로 반영하고 chirp으로. 그것도 최적화해서): Chirp lines of the class reach Claude
    in their own turns while idle, so a press carries only what came after."""
    monkeypatch.setattr(qa_assist, "CLASS_FEED_CHECK_S", 0.0)
    monkeypatch.setattr(qa_assist, "CLASS_FEED_MIN_CHARS", 20)
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("합성 대본", encoding="utf-8")
    class_file = tmp_path / "수업.txt"
    class_file.write_text("# 실시간 자막\n[00:10] 시작 전 합성 코멘트\n", encoding="utf-8-sig")
    live = {"elapsed_s": 900.0, "file": str(class_file), "engines": {"confirmed": "chirp_3@us", "quick": "live"},
            "lines": [], "quick": [{"at": 890, "text": "합성 질문 말"}], "interim": ""}
    session, stop, done = FakeSession(), threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "합성 과목", folder, session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)), daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    with class_file.open("a", encoding="utf-8") as out:
        out.write("[05:00] 짧은 줄\n")  # under the minimum: waits
    time.sleep(0.3)
    assert len(session.sent) == 1
    with class_file.open("a", encoding="utf-8") as out:
        out.write("[05:20] 다른 조 발표에 대한 피드백이 이어지는 합성 문장\n")
    while len(session.sent) < 2 and time.monotonic() < deadline:
        time.sleep(0.02)
    fed = session.sent[1]
    assert fed.startswith("[수업 전사 추가") and "[05:00] 짧은 줄\n[05:20] 다른 조" in fed and "시작 전 합성 코멘트" not in fed
    while not qa_assist.status(tmp_path).get("class_fed") and time.monotonic() < deadline:
        time.sleep(0.02)
    qa_assist.request_answer(tmp_path)
    while True:
        cards = qa_assist.status(tmp_path).get("cards") or []
        if (cards and cards[0].get("done")) or time.monotonic() > deadline:
            break
        time.sleep(0.02)
    assert "합성 질문 말" in session.sent[-1] and "다른 조 발표" not in session.sent[-1]  # already in, not sent again
    with class_file.open("a", encoding="utf-8") as out:
        out.write("[06:00] 질문 직후에 온 줄도 충분히 긴 합성 문장입니다\n")
    time.sleep(0.3)
    assert len(session.sent) == 3  # no background turn right after a press (the Q&A is going on)
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"]


class StuckOnceSession(FakeSession):
    """Answers the materials, then never answers anything else (the CLI got stuck)."""

    def ask(self, text, on_text=None, timeout=0):
        if self.sent:
            self.sent.append(text)
            return {"ok": False, "error": "Claude 응답 시간 초과"}
        return super().ask(text, on_text, timeout)


def test_QA_012_a_stuck_answer_starts_a_fresh_session_with_the_same_class(tmp_path):
    """L-026 (loop round 0, 2026-11-08): one answer that never came made every later answer time out. Now the helper
    starts a new session with the materials and the class lines given so far, and the next press is answered."""
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("synthetic script", encoding="utf-8")
    class_file = tmp_path / "class.txt"
    class_file.write_text("# captions\n[00:10] synthetic class comment\n", encoding="utf-8-sig")
    live = {"elapsed_s": 300.0, "file": str(class_file), "engines": {"confirmed": "chirp_3@us", "quick": "live"},
            "lines": [], "quick": [{"at": 290, "text": "first synthetic question"}], "interim": ""}
    first, second = StuckOnceSession(), FakeSession()
    made = iter([first, second])
    stop, done = threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "synthetic course", folder,
                                                                   session_factory=lambda: next(made), live_reader=lambda: live,
                                                                   stop=stop, poll_s=0.02)), daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while qa_assist.status(tmp_path).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    qa_assist.request_answer(tmp_path)
    while not (qa_assist.status(tmp_path).get("restarts") and qa_assist.status(tmp_path).get("state") == "ready") \
            and time.monotonic() < deadline:
        time.sleep(0.02)
    cards = qa_assist.status(tmp_path)["cards"]
    assert "다시 연결" in cards[0]["error"] and "다시 눌러" in cards[0]["error"]
    assert second.sent and "synthetic class comment" in second.sent[0] and "synthetic script" in second.sent[0]
    live["quick"].append({"at": 320, "text": "second synthetic question"})
    live["elapsed_s"] = 330.0
    qa_assist.request_answer(tmp_path)
    while not ((qa_assist.status(tmp_path).get("cards") or []) + [{}, {}])[1].get("done") and time.monotonic() < deadline:
        time.sleep(0.02)
    cards = qa_assist.status(tmp_path)["cards"]
    assert cards[1]["answer"].startswith("질문: 합성 질문") and not cards[1].get("error")
    assert "second synthetic question" in second.sent[-1]
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"] and qa_assist.status(tmp_path)["restarts"] == 1


def test_QA_013_class_remarks_are_listed_once_and_matched_to_the_question():
    """Loop round 3 (user 2026-11-08: 수업 맥락이 정말 중요): the ready turn lists today's class remarks; a press
    carries the ones that share rare words with the question, or the closest ones after a cue word like '아까'."""
    reply = ("[20:00] 앞 조 — 첨두유량이 곧 배수관 지름이냐고 물음\n"
             "- [1:30:10] 앞 조 — 조위가 다시 올라오니 Horton식으로 다시 그려 보라\n"
             "[05:00] 3조 — 지도에 스케일바와 방위표를 넣으라\n준비됨")
    remarks = qa_assist.remark_lines(reply)
    assert remarks == ["[20:00] 앞 조 — 첨두유량이 곧 배수관 지름이냐고 물음",
                       "[1:30:10] 앞 조 — 조위가 다시 올라오니 Horton식으로 다시 그려 보라",
                       "[05:00] 3조 — 지도에 스케일바와 방위표를 넣으라"]
    like = qa_assist.remarks_like("발표 끝났습니다\n첨두유량이 어떻게 배수관 지름이 돼요", remarks)
    assert like and like[0].startswith("[20:00]") and not any("스케일바" in r for r in like)
    assert qa_assist.remarks_like("물넘이 폭은 왜 오십 미터예요", remarks) == []           # unrelated: nothing
    assert qa_assist.remarks_like("아까 얘기한 Horton 그거 다시 그려 봤어요", remarks)[0].startswith("[1:30:10]")
    msg = qa_assist.question_message("첨두유량이 지름이 돼요", "", None, remarks=like)
    assert "[오늘 수업에서 나온 비슷한 지적" in msg and "[20:00] 앞 조" in msg
    assert "[오늘 수업에서 나온" not in qa_assist.question_message("물넘이 폭", "", None, remarks=[])
    # the answering session only says '준비됨' (a long list in its own history made every answer think first, 9 s)
    ready = qa_assist.context_message({"text": ""}, "합성", "[00:10] 합성 수업 말", "[요약본]\n합성")
    assert ready.endswith("'준비됨'만 답한다.") and qa_assist.REMARKS_ASK not in ready
    assert qa_assist.class_feed_message("[06:00] 합성").endswith("'확인'만 답한다.")
    first, more = qa_assist.remarks_message("[00:10] 합성", True), qa_assist.remarks_message("[06:00] 합성", False)
    assert first.endswith(qa_assist.REMARKS_ASK) and "[06:00] 합성" in more and "이 추가분" in more


class RemarkSession(FakeSession):
    """The side session: lists one remark of the class it is given."""

    def ask(self, text, on_text=None, timeout=0):
        self.sent.append(text)
        return {"ok": True, "text": "[00:10] 앞 조 — 합성 첨두유량이 곧 배수관 지름이냐고 물음" if "[00:10]" in text else "없음"}


def test_QA_014_a_side_session_lists_class_remarks_and_a_press_carries_the_matching_ones(tmp_path):
    folder = tmp_path / "자료"
    folder.mkdir()
    (folder / "대본.md").write_text("synthetic script", encoding="utf-8")
    class_file = tmp_path / "class.txt"
    class_file.write_text("# captions\n[00:10] synthetic class comment\n", encoding="utf-8-sig")
    live = {"elapsed_s": 300.0, "file": str(class_file), "engines": {"confirmed": "chirp_3@us", "quick": "live"},
            "lines": [], "quick": [{"at": 290, "text": "아까 그 첨두유량이 어떻게 배수관 지름이 돼요"}], "interim": ""}
    main, side = FakeSession(), RemarkSession()
    stop, done = threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(tmp_path, "synthetic course", folder,
                                                                   session_factory=lambda: main, remark_factory=lambda: side,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)), daemon=True)
    th.start()
    deadline = time.monotonic() + 30
    while not qa_assist.status(tmp_path).get("remarks") and time.monotonic() < deadline:
        time.sleep(0.02)
    assert "synthetic class comment" in side.sent[0] and side.sent[0].endswith(qa_assist.REMARKS_ASK)
    assert main.sent[0].endswith("'준비됨'만 답한다.")
    qa_assist.request_answer(tmp_path)
    while not ((qa_assist.status(tmp_path).get("cards") or [{}])[0].get("done")) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert "[오늘 수업에서 나온 비슷한 지적" in main.sent[-1] and "[00:10] 앞 조 — 합성 첨두유량" in main.sent[-1]
    qa_assist.request_stop(tmp_path)
    th.join(timeout=5)
    assert done["ok"]
