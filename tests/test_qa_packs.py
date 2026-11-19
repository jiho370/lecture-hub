"""Presentation packs for the Q&A helper (P-046, user request 2026-11-07). Synthetic files and a fake Claude only."""
import json
import threading
import time
from pathlib import Path

import pytest

from lecturehub.transcription import qa_assist, qa_packs

QUESTIONS = {"version": 1, "questions": [
    {"id": "Q01", "topic": "경제성", "priority": 1, "asked": "2026-11-04 실제 질문", "q": "B/C가 1보다 작은데 왜 추진하나요?",
     "also": ["경제성이 안 나오는데 왜 하나요", "비용 편익비가 낮은데 타당한가"], "answer": "합성 답: 연계 사업까지 보면 0.89입니다.",
     "basis": ["합성덱.pptx · 슬라이드 38"], "caution": ""},
    {"id": "Q02", "topic": "설계", "priority": 2, "q": "설계빈도를 200년으로 잡은 근거는 무엇인가요?",
     "also": ["왜 200년 빈도", "설계 홍수 빈도 기준"], "answer": "합성 답: 댐 설계기준의 규모별 기준을 따랐습니다.",
     "basis": ["합성덱.pptx · 슬라이드 20"], "caution": "기준 판 확인 필요"},
    {"id": "Q03", "topic": "환경", "q": "환경용수는 어떻게 정했나요?", "also": ["왜요"], "answer": "합성 답: 하천유지유량 기준."},
    {"id": "bad", "q": "", "answer": "질문이 없음"},
    "junk",
]}


@pytest.fixture
def root(tmp_path):
    path = tmp_path / "26-2 (합성)"
    (path / "토질역학" / "과제" / "최종발표").mkdir(parents=True)
    (path / "토질역학" / "과제" / "최종발표" / "대본.md").write_text("합성 대본: 총사업비 454.5억", encoding="utf-8")
    (path / "토질역학" / "과제" / "다음발표").mkdir()
    (path / "구조역학").mkdir()
    (path / "_lecturehub").mkdir()
    return path


def make_pack(root, digest="# 합성 요약\n총사업비 454.5억 [합성덱.pptx · 슬라이드 3]", questions=QUESTIONS):
    made = qa_packs.create(root, "토질역학 2조 발표", root / "토질역학" / "과제" / "최종발표")
    base = Path(made["path"])
    if digest is not None:
        (base / "digest.md").write_text(digest, encoding="utf-8")
    if questions is not None:
        (base / "questions.json").write_text(json.dumps(questions, ensure_ascii=False), encoding="utf-8-sig")
    return made


def test_PACK_001_a_pack_takes_its_course_from_the_materials_folder(root, tmp_path):
    made = make_pack(root, digest=None, questions=None)
    assert made["ok"] and made["course"] == "토질역학" and made["folder"] == "토질역학/과제/최종발표" and made["id"] == "토질역학_2조_발표"
    assert made["folder_ok"] and made["questions"] == 0 and made["digest_chars"] == 0
    stored = json.loads((root / "_lecturehub" / "qa" / "packs" / "토질역학_2조_발표" / "pack.json").read_text(encoding="utf-8"))
    assert stored["course"] == "토질역학" and stored["version"] == 1
    assert qa_packs.create(root, "토질역학 2조 발표", root / "토질역학")["id"] == "토질역학_2조_발표_2"  # same title, new id
    outside = tmp_path / "밖"
    outside.mkdir()
    assert not qa_packs.create(root, "x", root / "없는 폴더")["ok"]
    for loose in (outside, root / "_lecturehub"):  # outside the course folders: a course-less pack
        assert qa_packs.create(root, "x", loose)["course"] == qa_packs.NO_COURSE, loose
    # the next presentation: a newer folder of the same course, never another course
    assert qa_packs.set_folder(root, made["id"], root / "토질역학" / "과제" / "다음발표")["folder"] == "토질역학/과제/다음발표"
    assert "토질역학 과목" in qa_packs.set_folder(root, made["id"], root / "구조역학")["error"]
    assert not qa_packs.set_folder(root, "../밖", root / "구조역학")["ok"]
    assert {p["id"] for p in qa_packs.list_packs(root)} == {"토질역학_2조_발표", "토질역학_2조_발표_2", "x", "x_2"}


def test_PACK_002_questions_are_cleaned_and_files_stay_inside_the_pack(root):
    made = make_pack(root)
    pack = qa_packs.load(root, made["id"])
    assert [q["id"] for q in pack["question_list"]] == ["Q01", "Q02", "Q03"] and pack["dropped"] == 2
    assert pack["question_list"][2]["priority"] == 2 and pack["digest"].startswith("# 합성 요약")
    assert pack["folder_path"] == root / "토질역학" / "과제" / "최종발표"
    base = Path(made["path"])
    meta = json.loads((base / "pack.json").read_text(encoding="utf-8"))
    (root / "비밀.md").write_text("밖의 파일", encoding="utf-8")
    meta["digest"] = "../../../../비밀.md"
    (base / "pack.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    assert qa_packs.load(root, made["id"])["digest"] == ""  # a name pointing outside the pack is not read
    for bad in ("..", "../x", "a/b", "", "a\\b"):
        with pytest.raises(ValueError):
            qa_packs.load(root, bad)
    text = qa_packs.context_text(pack)
    assert "[요약본" in text and "Q01 (경제성, 실제로 받은 질문) B/C가 1보다" in text and "주의: 기준 판 확인 필요" in text


@pytest.mark.parametrize("spoken, expected", [
    ("네 발표 잘 들었고요 그 B/C가 1보다 작게 나왔는데 이걸 왜 추진해야 되는지", "Q01"),
    ("음 경제성이 안 나오는데 왜 하는 건지 설명해 보세요", "Q01"),
    ("설계빈도를 200년으로 잡았던데 그 근거가 뭐예요", "Q02"),
])
def test_PACK_003_spoken_questions_find_the_prepared_answer_at_once(spoken, expected):
    questions, _ = qa_packs.clean_questions(QUESTIONS)
    found = qa_packs.match("앞 조 발표 끝나고 넘어갈게요.\n" + spoken, questions)
    assert found and found[0]["id"] == expected and found[0]["score"] >= qa_packs.MATCH_MIN


def test_PACK_003_unrelated_or_short_words_match_nothing():
    questions, _ = qa_packs.clean_questions(QUESTIONS)
    assert qa_packs.match("오늘 점심은 학식에서 먹었습니다 날씨가 좋네요", questions) == []
    assert qa_packs.match("왜요", questions) == []  # Q03's "왜요" is too short to match on its own
    assert qa_packs.match("", questions) == []


def test_PACK_003_the_presenters_last_words_do_not_pick_the_question():
    """L-023: the presenter's closing sentence (환경용수, B/C) is still in the window when the question comes."""
    questions, _ = qa_packs.clean_questions(QUESTIONS)
    # (a closing that repeats a prepared question almost word for word still matches it — that is the question)
    closing = "따라서 환경용수 운영안 B1을 최종안으로 선정하였고 B/C는 0.89로 나타났습니다 이상으로 발표를 마치겠습니다 "
    found = qa_packs.match(closing + "설계빈도를 200년으로 잡았던데 그 근거가 뭐예요", questions)
    assert found and found[0]["id"] == "Q02"
    assert qa_packs.match(closing + "네 수고하셨습니다 다음 조 발표해 주세요 자 질문 있는 사람", questions) == []


def test_PACK_003_endings_shared_by_many_questions_count_little():
    many = [{"id": f"Q{n:02d}", "q": f"항목{chr(0xAC00 + n * 37)}{chr(0xB098 + n * 11)}은 어떻게 정했나요?", "answer": "합성"}
            for n in range(1, 21)]
    many.append({"id": "Q99", "q": "퇴사량을 포함한 값을 유효저수량이라고 부르나요?", "answer": "합성"})
    questions, _ = qa_packs.clean_questions(many)
    assert qa_packs.match("음 그건 어떻게 정했나요", questions) == []  # only the ending everyone shares
    assert qa_packs.match("유효저수량이라고 하셨는데 거기에 퇴사량도 들어가 있는 거예요", questions)[0]["id"] == "Q99"


class FakeSession:
    def __init__(self, root):
        self.root, self.sent, self.cards_at_ask = root, [], []

    def ask(self, text, on_text=None, timeout=0):
        self.sent.append(text)
        if text.startswith("[발표 자료]"):
            return {"ok": True, "text": "준비됨"}
        self.cards_at_ask.append(qa_assist.status(self.root)["cards"][-1])  # what was on screen before Claude wrote
        answer = "질문: B/C 낮은 이유 (Q01)\n답: 합성 답입니다."
        on_text and on_text(answer)
        return {"ok": True, "text": answer, "first_s": 0.1, "total_s": 0.2}

    def close(self):
        pass


def test_PACK_004_run_with_a_pack_puts_digest_and_questions_first_and_shows_prepared_answers(root):
    made = make_pack(root)
    live = {"elapsed_s": 300.0, "engines": {"quick": "live"}, "lines": [],
            "quick": [{"at": 290, "text": "그 B/C가 1보다 작은데 왜 추진해야 되는지 궁금합니다"}], "interim": ""}
    session = FakeSession(root)
    stop, done = threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(root, "", None, pack_id=made["id"],
                                                                   session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)),
                          daemon=True)
    th.start()
    deadline = time.monotonic() + 30  # upper bound only; slow under a BelowNormal full run
    while qa_assist.status(root).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    first = session.sent[0]
    assert "발표: 토질역학 2조 발표 · 과목: 토질역학" in first
    assert first.index("[요약본") < first.index("[예상 질문과 준비한 답]") < first.index("[원자료]") < first.index("합성 대본: 총사업비 454.5억")
    state = qa_assist.status(root)
    assert state["course"] == "토질역학" and state["pack"] == {"id": made["id"], "title": "토질역학 2조 발표", "questions": 3,
                                                           "digest_chars": len("# 합성 요약\n총사업비 454.5억 [합성덱.pptx · 슬라이드 3]"),
                                                           "deck": ""}
    qa_assist.request_answer(root)
    while not ((qa_assist.status(root).get("cards") or [{}])[0].get("done")) and time.monotonic() < deadline:
        time.sleep(0.02)  # one read per check: the file is replaced while the answer streams
    assert session.cards_at_ask[0]["prepared"][0]["id"] == "Q01" and session.cards_at_ask[0]["answer"] == ""
    assert "[글자가 비슷한 예상 질문 — 뜻이 같을 때만 그 답을 바탕으로, 다르면 무시] Q01 B/C가 1보다" in session.sent[-1]
    qa_assist.request_stop(root)
    th.join(timeout=5)
    assert done["ok"]


def test_PACK_004_a_pack_with_only_questions_still_starts_and_a_missing_pack_never_starts_claude(root):
    made = make_pack(root, digest=None)
    (root / "토질역학" / "과제" / "최종발표" / "대본.md").unlink()
    (root / "토질역학" / "과제" / "최종발표").rmdir()  # the folder moved away: questions alone are enough
    assert not qa_packs.load(root, made["id"])["folder_ok"]
    session = FakeSession(root)
    stop = threading.Event()
    stop.set()
    assert qa_assist.run(root, "", None, pack_id=made["id"], session_factory=lambda: session, live_reader=dict,
                         stop=stop)["ok"]
    assert "Q01" in session.sent[0] and "[원자료]" not in session.sent[0]
    result = qa_assist.run(root, "", None, pack_id="없는_묶음", session_factory=lambda: pytest.fail("no Claude"),
                           live_reader=dict)
    assert not result["ok"] and "찾지 못했습니다" in result["error"]


def test_PACK_006_pack_only_reading_skips_the_folder_and_reads_extra_files(root):
    """2026-11-07 user: the digest holds the notes, so read only the pack's files (digest, 덱색인.md, questions)."""
    made = make_pack(root)
    base = Path(made["path"])
    (base / "덱색인.md").write_text("# 합성 덱 색인\n슬라이드 12 · 물수지 표", encoding="utf-8")
    (root / "밖.md").write_text("밖의 파일", encoding="utf-8")
    meta = json.loads((base / "pack.json").read_text(encoding="utf-8"))
    meta.update(read_folder=False, extra=["덱색인.md", "없는.md", "../../../../밖.md"])
    (base / "pack.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    pack = qa_packs.load(root, made["id"])
    assert pack["read_folder"] is False and pack["folder_ok"]  # the folder stays for the course and [폴더]
    assert [x["name"] for x in pack["extras"]] == ["덱색인.md"] and pack["extra_chars"] == len("# 합성 덱 색인\n슬라이드 12 · 물수지 표")
    session = FakeSession(root)
    stop = threading.Event()
    stop.set()
    assert qa_assist.run(root, "", None, pack_id=made["id"], session_factory=lambda: session, live_reader=dict,
                         stop=stop)["ok"]
    first = session.sent[0]
    assert first.index("[요약본") < first.index("[참고 — 덱색인.md]") < first.index("[예상 질문과 준비한 답]")
    assert "[원자료]" not in first and "합성 대본" not in first and "밖의 파일" not in first
    assert qa_packs.list_packs(root)[0]["read_folder"] is False


def test_PACK_007_claudes_first_line_names_the_prepared_question():
    questions, _ = qa_packs.clean_questions(QUESTIONS)
    named = qa_assist.named_questions
    assert named("질문: 설계 빈도 근거", questions) is None                       # first line still coming
    assert named("질문: 설계 빈도 근거 (Q0", questions) is None                   # tag not closed yet
    assert [q["id"] for q in named("질문: 설계 빈도 근거 (Q02)", questions)] == ["Q02"]
    assert [q["id"] for q in named("질문: 둘 다 (Q03, Q01)\n답: …", questions)] == ["Q03", "Q01"]
    assert named("질문: 자료에 없는 질문\n답: 자료 범위 밖", questions) == []        # line done, no prepared question
    assert named("질문: 없는 번호 (Q77)\n", questions) == []
    assert named("질문: x\n답: 근거 (Q02)", questions) == []                       # only the first line counts


class StreamingSession(FakeSession):
    """Claude streams its answer; the first line names Q02 although the spoken words share few letters with it."""

    def ask(self, text, on_text=None, timeout=0):
        self.sent.append(text)
        if text.startswith("[발표 자료]"):
            return {"ok": True, "text": "준비됨"}
        answer = ""
        for piece in ("질문: 홍수 규모 기준이 ", "왜 그런지 (Q02)", "\n답: 합성 답", "입니다."):
            answer += piece
            on_text(answer)
            self.cards_at_ask.append(dict(qa_assist.status(self.root)["cards"][-1]))
        return {"ok": True, "text": answer, "first_s": 0.1, "total_s": 0.2}


def test_PACK_007_the_prepared_answer_claude_picked_goes_on_screen_before_the_answer_ends(root):
    made = make_pack(root)
    live = {"elapsed_s": 300.0, "engines": {"quick": "live"}, "lines": [],
            "quick": [{"at": 290, "text": "그 홍수 규모를 그렇게 큰 걸로 고른 까닭이 뭔지 궁금합니다"}], "interim": ""}
    session = StreamingSession(root)
    stop, done = threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(root, "", None, pack_id=made["id"],
                                                                   session_factory=lambda: session,
                                                                   live_reader=lambda: live, stop=stop, poll_s=0.02)),
                          daemon=True)
    th.start()
    deadline = time.monotonic() + 30  # upper bound only; slow under a BelowNormal full run
    while qa_assist.status(root).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    qa_assist.request_answer(root)
    while not ((qa_assist.status(root).get("cards") or [{}])[0].get("done")) and time.monotonic() < deadline:
        time.sleep(0.02)  # one read per check: the file is replaced while the answer streams
    seen = session.cards_at_ask
    assert seen[0]["prepared"] == []                                       # the words alone found nothing
    assert [(p["id"], p["via"]) for p in seen[1]["prepared"]] == [("Q02", "claude")] and not seen[1].get("done")
    assert qa_assist.status(root)["cards"][0]["prepared"][0]["id"] == "Q02"
    qa_assist.request_stop(root)
    th.join(timeout=5)
    assert done["ok"]


def test_PACK_011_a_follow_up_question_leans_on_the_question_before(root):
    """User 2026-11-17: "왜 그렇게 설계했는데?" after "감세공이 뭐야?" got '질문을 못 찾음' — Claude gets the question it
    answered last, and the instant match reads the short follow-up together with it."""
    assert qa_assist.question_of("질문: 감세공이 무엇인가요? (오기: 강세공)\n답: …") == "감세공이 무엇인가요?"
    assert qa_assist.question_of("질문: 설계 빈도 근거 (Q02)") == "설계 빈도 근거"
    assert qa_assist.question_of("질문: (질문을 못 찾음)") == "" and qa_assist.question_of("") == ""
    assert "[직전 질문" not in qa_assist.question_message("물넘이 폭", "", None)
    assert "[직전 질문" in qa_assist.question_message("왜 그렇게 했어요", "", None, previous="설계빈도 근거")
    assert "대상이 빠진 이어지는 질문" in qa_assist.SYSTEM

    class FollowUp(FakeSession):
        def ask(self, text, on_text=None, timeout=0):
            self.sent.append(text)
            if text.startswith("[발표 자료]"):
                return {"ok": True, "text": "준비됨"}
            self.cards_at_ask.append(qa_assist.status(self.root)["cards"][-1])
            answer = "질문: 설계빈도를 200년으로 잡은 근거 (Q02)\n답: 합성 답입니다."
            return {"ok": True, "text": answer, "first_s": 0.1, "total_s": 0.2}

    made = make_pack(root)
    session = FollowUp(root)
    stop, done = threading.Event(), {}
    th = threading.Thread(target=lambda: done.update(qa_assist.run(root, "", None, pack_id=made["id"],
                                                                   session_factory=lambda: session,
                                                                   live_reader=dict, stop=stop, poll_s=0.02)),
                          daemon=True)
    th.start()
    deadline = time.monotonic() + 30  # upper bound only; slow under a BelowNormal full run
    while qa_assist.status(root).get("state") != "ready" and time.monotonic() < deadline:
        time.sleep(0.02)
    for n, text in enumerate(("설계빈도를 200년으로 잡은 근거가 뭐예요", "그건 기준이 뭐예요")):
        qa_assist.request_answer(root, text)
        while len([c for c in qa_assist.status(root).get("cards") or [] if c.get("done")]) <= n and time.monotonic() < deadline:
            time.sleep(0.02)
    assert "[직전 질문" not in session.sent[1]
    assert "[직전 질문 — " in session.sent[2] and "설계빈도를 200년으로 잡은 근거" in session.sent[2]
    assert session.cards_at_ask[1]["prepared"][0]["id"] == "Q02"  # "그건 기준이 뭐예요" alone shares little with Q02
    qa_assist.request_stop(root)
    th.join(timeout=5)
    assert done["ok"]


def test_PACK_005_ui_picks_a_presentation_and_skill_describes_the_format():
    repo = Path(__file__).resolve().parents[1]
    app = (repo / "src" / "lecturehub" / "ui" / "web" / "app.js").read_text(encoding="utf-8")
    body = app[app.index("async function onQa()"):app.index("const hm = (ms)")]
    assert "과목을 먼저 고르세요" not in body and "openQaSetup()" in body
    for call in ("api.qa_packs()", "api.captions_status()", 'api.qa_start(p.course, "", tokenQa, tokenLive, "sonnet", p.id)'):
        assert call in body, call
    # P-049: packs are made and edited in Claude Code; the dialog only starts one and says whether the class is captioned
    for gone in ("data-qprep", "data-qfolder", "data-qopen", "data-qnew", "api.qa_pack_", "api.qa_pick_folder", "준비하기"):
        assert gone not in body, gone
    assert "/qa-pack" in body and "Chirp" in body
    assert "function qaPrepared(" in app and "준비한 답 · " in app
    skill = (repo / ".claude" / "skills" / "qa-pack" / "SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\nname: qa-pack\n") and '"also"' in skill
    assert f"{round(qa_packs.MATCH_MIN * 100)} %" in skill  # the skill tells the writer the app's threshold


def test_PACK_008_the_deck_to_flip_through_in_the_panel(root):
    """P-050 (user 2026-11-07: 발표 ppt 내가 넘겨가며 보면서 아래에 답변): the pack names the slides the panel shows."""
    made = make_pack(root)
    folder = root / "토질역학" / "과제" / "최종발표"
    assert qa_packs.load(root, made["id"])["deck"] == ""  # no deck in the folder
    (folder / "옛판.pptx").write_bytes(b"x")
    (folder / "~$잠금.pptx").write_bytes(b"x")
    assert qa_packs.load(root, made["id"])["deck"] == str(folder / "옛판.pptx")  # the folder's deck, not a lock file
    base = Path(made["path"])
    meta = json.loads((base / "pack.json").read_text(encoding="utf-8"))
    (folder / "최종.pdf").write_bytes(b"%PDF")
    meta["deck"] = "토질역학/과제/최종발표/최종.pdf"
    (base / "pack.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    assert qa_packs.load(root, made["id"])["deck"] == str((folder / "최종.pdf").resolve())
    (root.parent / "밖.pptx").write_bytes(b"x")
    for bad in ("../밖.pptx", "토질역학/과제/최종발표/대본.md", "없는.pptx"):
        meta["deck"] = bad
        (base / "pack.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        assert qa_packs.load(root, made["id"])["deck"] == "", bad


def test_PACK_009_pack_terms_become_chirp_hints_for_the_course(root):
    """P-051: words the class speech recognition gets wrong (L-025) — "terms" in pack.json, all packs of a course."""
    made = make_pack(root)
    base = Path(made["path"])
    meta = json.loads((base / "pack.json").read_text(encoding="utf-8"))
    meta["terms"] = ["유효저수량", " 사수위 ", "유효저수량", "", "가" * 41, 7]
    (base / "pack.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    assert qa_packs.load(root, made["id"])["terms"] == ["유효저수량", "사수위", "7"]
    other = qa_packs.create(root, "토질역학 3조 발표", root / "토질역학" / "과제" / "최종발표")
    meta2 = json.loads((Path(other["path"]) / "pack.json").read_text(encoding="utf-8"))
    meta2["terms"] = ["사수위", "필지용수량"]
    (Path(other["path"]) / "pack.json").write_text(json.dumps(meta2, ensure_ascii=False), encoding="utf-8")
    assert set(qa_packs.terms_for(root, "토질역학")) == {"유효저수량", "사수위", "7", "필지용수량"}
    assert len(qa_packs.terms_for(root, "토질역학")) == 4  # no repeats across packs
    assert qa_packs.terms_for(root, "다른 과목") == [] and qa_packs.terms_for(root, "") == []


def test_PACK_010_a_presentation_without_a_course(root, tmp_path):
    """2026-11-10 user: "질의응답 과목 없이도 되게" — no folder, or one outside the course folders."""
    bare = qa_packs.create(root, "동아리 발표", None)
    assert bare["ok"] and bare["course"] == qa_packs.NO_COURSE and bare["folder"] == "" and not bare["folder_ok"]
    assert not qa_packs.create(root, "", None)["ok"]  # no folder and no title: nothing to name it by
    (Path(bare["path"]) / "questions.json").write_text(json.dumps(QUESTIONS, ensure_ascii=False), encoding="utf-8")
    loaded = qa_packs.load(root, bare["id"])
    assert loaded["course"] == qa_packs.NO_COURSE and loaded["folder_path"] is None and loaded["questions"] == 3
    # a folder anywhere on the computer is kept as an absolute path and read
    deck = tmp_path / "면접 자료"
    deck.mkdir()
    away = qa_packs.create(root, "", deck)
    assert away["title"] == "면접 자료" and away["course"] == qa_packs.NO_COURSE and away["folder_ok"]
    assert qa_packs.load(root, away["id"])["folder_path"] == deck.resolve()
    # it stays course-less: a course folder is refused, another loose folder is fine
    assert "과목이 없는 발표" in qa_packs.set_folder(root, away["id"], root / "구조역학")["error"]
    other = tmp_path / "면접 자료 2"
    other.mkdir()
    assert qa_packs.set_folder(root, away["id"], other)["folder_ok"]
    # an old pack.json with no course reads as course-less instead of refusing to start
    old = Path(bare["path"]) / "pack.json"
    meta = json.loads(old.read_text(encoding="utf-8"))
    meta["course"] = ""
    old.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    assert qa_packs.load(root, bare["id"])["course"] == qa_packs.NO_COURSE
    # the helper starts with it; the shared course-less name is a real consent unit
    session = FakeSession(root)
    stop = threading.Event()
    stop.set()
    assert qa_assist.run(root, "", None, pack_id=bare["id"], session_factory=lambda: session, live_reader=dict,
                         stop=stop)["ok"]
    assert "Q01" in session.sent[0]
    from lecturehub.transcription.consent import named
    assert named(qa_packs.NO_COURSE)
