"""Assignment helper (user request 2026-09-29): packs for Claude, document text, docx export. Synthetic data only."""
import json
import struct
import zipfile
import zlib
from contextlib import closing
from datetime import date
from pathlib import Path

import pytest

from lecturehub.core import db
from lecturehub.index import assignment_pack as ap
from lecturehub.index import calendar_events as cal
from lecturehub.materials import doc_text, docx_export


class Consent:
    def __init__(self, *courses):
        self.courses = set(courses)

    def granted(self, provider, course):
        return provider == ap.PROVIDER and course in self.courses


def _pdf(path, text):
    import pymupdf

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text, fontname="korea")
    document.save(path)
    document.close()


@pytest.fixture
def semester(tmp_path):
    root = tmp_path / "26-2 (합성)"
    course = root / "그지계"
    course.mkdir(parents=True)
    _pdf(course / "2026_assmt02.pdf", "과제 #2 토지적성구분 개념 환지 설명")
    with zipfile.ZipFile(course / "assignment_02.zip", "w") as archive:
        archive.writestr("읽기자료.txt", "토지적성평가 합성 읽기자료")
        archive.writestr("../밖으로.txt", "zip slip")  # must not escape the pack
    docx_export.to_docx("과제 작성요령\n\n글자체 : 합성체 11포인트", course / "과제작성요령.docx")
    _pdf(course / "강의계획2026.pdf", "평가 AI 도구 사용 시 출처 표기")
    (course / "9.14_토지이용계획_강의노트.html").write_text(
        "<html><body><h1>토지이용계획</h1><p>토지적성구분과 환지 이야기(합성)</p></body></html>", encoding="utf-8")
    (course / "9.21_기타_강의노트.html").write_text("<p>마을 축제(합성)</p>", encoding="utf-8")
    _pdf(course / "슬라이드_03.pdf", "환지 토지적성구분 슬라이드")
    (course / "과제1_소논문.hwp").write_bytes(b"not an ole file")  # another assignment's file stays out

    (root / "_lecturehub").mkdir()
    with closing(db.connect(root / "_lecturehub" / "lecturehub.sqlite")) as connection:
        db.migrate(connection)
        connection.execute("INSERT INTO Course VALUES ('gj','GJ','그지계','gj','26-2')")
        for lid, day in (("l1", "2026-09-14"), ("l2", "2026-09-21"), ("l3", "2026-10-05")):
            connection.execute("INSERT INTO Lecture VALUES (?, 'gj', ?, 1, NULL, NULL)", (lid, day))
        for lid, name in (("l1", "9.14_토지이용계획_강의노트.html"), ("l2", "9.21_기타_강의노트.html")):
            connection.execute("INSERT INTO StudyArtifact (lecture_ids,path,kind,version,mode,inputs,created_by,qa_status) "
                               "VALUES (?,?,'note',1,'new','{}','test','ok')", (json.dumps([lid]), str(course / name)))
        connection.execute("INSERT INTO Material (id,course_id,path,sha256,kind,title,page_count) "
                           "VALUES ('m1','gj',?, 'sha-m1','pdf','슬라이드_03',1)", (str(course / "슬라이드_03.pdf"),))
        connection.execute("INSERT INTO MaterialMatch (lecture_id,material_id,page_from,page_to,confidence_class,decided_by) "
                           "VALUES ('l1','m1',1,1,'high','user')")
        cal.add(connection, kind="assignment", title="그린지역계획론 과제 #2", day="2026-09-30", course_id="gj",
                source="etl", source_ref="etl:380150")
        connection.commit()
    (root / "_lecturehub" / "etl").mkdir()
    (root / "_lecturehub" / "etl" / "assignments.json").write_text(json.dumps(
        [{"id": "etl:380150", "url": "https://myetl.snu.ac.kr/courses/9/assignments/380150"}]), encoding="utf-8")
    return root


def _open(root):
    return closing(db.connect(root / "_lecturehub" / "lecturehub.sqlite"))


def test_assign_001_numbers_and_file_matching():
    assert ap.number_of("그린지역계획론 과제 #2") == (2, False)
    assert ap.number_of("생물환경조절공학 3주차 과제") == (3, True)
    assert ap.number_of("(관개) 과제제출") == (None, False)
    assert ap._is_for("assignment_02", 2, False) and ap._is_for("2026_assmt02", 2, False)
    assert not ap._is_for("2026_assmt01_작성요령", 2, False) and not ap._is_for("assignment_12", 2, False)
    assert ap._is_for(r"3주차 자료\과제 양식", 3, True) and not ap._is_for("13주차 과제", 3, True)
    # without a number: "과제" files, but a ".hwp" extension is not "hw"
    assert ap._is_for("(과제) 유역특성", None, False) and not ap._is_for(r"매뉴얼\신청 매뉴얼", None, False)


def test_assign_002_consent_is_required(semester):
    with _open(semester) as connection, pytest.raises(ap.ConsentNeeded) as caught:
        ap.build(connection, semester, "etl:380150", consent=Consent(), fetch_etl=False)
    assert caught.value.course == "그지계"
    assert not (semester / "_lecturehub" / "assignments").exists()


def test_assign_003_pack_gathers_files_notes_slides_and_policy(semester):
    with _open(semester) as connection:
        m = ap.build(connection, semester, "etl-380150", consent=Consent("그지계"), fetch_etl=False,
                     today=date(2026, 9, 29))
    pack = semester / "_lecturehub" / "assignments" / "etl-380150"
    assert m["pack"] == str(pack.resolve()) and (pack / "README.md").is_file() and (pack / "pack.json").is_file()
    names = {label: sorted(e["name"] for e in m["files"][label]) for label in m["files"]}
    assert names == {"assignment": ["2026_assmt02.pdf", "읽기자료.txt"], "guide": ["과제작성요령.docx"],
                     "syllabus": ["강의계획2026.pdf"]}
    assert not (pack / "sources" / "files" / "밖으로.txt").exists()
    assert not any(p.name == "밖으로.txt" for p in semester.rglob("*") if "sources" not in p.parts)
    guide = next(e for e in m["files"]["guide"])
    assert "합성체" in Path(guide["text"]).read_text(encoding="utf-8")
    # lectures up to the due date only, the related one first, with note text and its slide pages
    assert [x["date"] for x in m["lectures"]] == ["2026-09-14", "2026-09-21"]
    first = m["lectures"][0]
    assert first["score"] > m["lectures"][1]["score"]
    assert "환지" in Path(first["note_texts"][0]).read_text(encoding="utf-8")
    assert "[p.1]" in Path(first["slides"][0]["text"]).read_text(encoding="utf-8")
    assert m["ai_policy"]["ai"] and "AI" in m["ai_policy"]["ai"][0]["line"]
    assert m["url"].endswith("/assignments/380150")
    # the course folder is only read
    assert sorted(p.name for p in (semester / "그지계").iterdir()) == sorted([
        "2026_assmt02.pdf", "assignment_02.zip", "과제작성요령.docx", "강의계획2026.pdf", "9.14_토지이용계획_강의노트.html",
        "9.21_기타_강의노트.html", "슬라이드_03.pdf", "과제1_소논문.hwp"])


def test_assign_004_rebuild_keeps_the_users_drafts(semester):
    with _open(semester) as connection:
        m = ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=False)
        draft = semester / "_lecturehub" / "assignments" / "etl-380150" / "drafts" / "v1.md"
        draft.write_text("내 초안(합성)", encoding="utf-8")
        stale = semester / "_lecturehub" / "assignments" / "etl-380150" / "sources" / "text" / "old.txt"
        stale.write_text("x", encoding="utf-8")
        ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=False)
    assert draft.read_text(encoding="utf-8") == "내 초안(합성)" and not stale.exists() and m["drafts"].endswith("drafts")


def test_assign_005_etl_description_with_fake_fetch(semester, monkeypatch):
    calls = []

    def fetch(url, token):
        calls.append((url, token))
        return {"name": "과제 #2", "points_possible": 10, "submission_types": ["online_upload"],
                "allowed_extensions": ["hwp", "pdf"],
                "description": '<p>논문을 읽고 <b>정리</b>하시오(합성)</p><a href="https://x/files/1">첨부</a>'}, None

    info = ap.etl_description("https://myetl.snu.ac.kr/courses/9/assignments/380150", fetch=fetch, token="t-synthetic")
    assert calls == [("https://myetl.snu.ac.kr/api/v1/courses/9/assignments/380150", "t-synthetic")]
    assert "정리하시오" in info["text"].replace(" ", "") and "허용 확장자: hwp, pdf" in info["text"]
    assert info["links"] == ["https://x/files/1"]
    assert ap.etl_description("https://example.com/no-assignment", fetch=fetch, token="t") is None

    def broken(url, token):
        raise OSError("offline")

    assert "읽지 못했습니다" in ap.etl_description("https://myetl.snu.ac.kr/courses/9/assignments/1", fetch=broken,
                                                 token="t")["error"]
    from lecturehub.index import etl_sync

    monkeypatch.setattr(etl_sync, "load_token", lambda: None)
    with _open(semester) as connection:  # not connected: nothing fetched, the README says so instead of guessing
        m = ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=fetch)
    readme = semester / "_lecturehub" / "assignments" / "etl-380150" / "README.md"
    assert m["etl"] is None and "가져오지 않음" in readme.read_text(encoding="utf-8")
    monkeypatch.setattr(etl_sync, "load_token", lambda: "t-synthetic")
    with _open(semester) as connection:
        m = ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=fetch)
    first = m["files"]["assignment"][0]
    assert first["name"] == "eTL 과제 설명" and "정리" in Path(first["text"]).read_text(encoding="utf-8")
    assert m["etl"]["points"] == 10 and "가져오지 않음" not in readme.read_text(encoding="utf-8")


def _record(tag, payload):
    size = len(payload)
    if size >= 0xFFF:
        return struct.pack("<II", tag | (0xFFF << 20), size) + payload
    return struct.pack("<I", tag | (size << 20)) + payload


def test_assign_006_hwp_record_text():
    wide = struct.pack("<8H", 11, 0, 0, 0, 0, 0, 0, 11)  # an extended control (table/shape) takes 8 WCHARs
    text = "토지".encode("utf-16-le") + wide + "적성 😀".encode("utf-16-le") + struct.pack("<H", 13)
    long_text = ("가" * 3000).encode("utf-16-le")
    stream = _record(66, b"\x00" * 4) + _record(doc_text.HWPTAG_PARA_TEXT, text) + \
        _record(doc_text.HWPTAG_PARA_TEXT, long_text)
    raw = zlib.compress(stream)[2:-4]  # HWP stores raw deflate
    out = doc_text.hwp_section_text(raw, compressed=True)
    assert out.splitlines()[0] == "토지적성 😀" and out.splitlines()[1] == "가" * 3000


def test_assign_007_zip_xml_formats(tmp_path):
    xlsx = tmp_path / "양식.xlsx"
    with zipfile.ZipFile(xlsx, "w") as archive:
        archive.writestr("xl/workbook.xml", '<workbook xmlns="x"><sheets><sheet name="유역특성"/></sheets></workbook>')
        archive.writestr("xl/sharedStrings.xml", '<sst xmlns="x"><si><t>유역면적</t></si></sst>')
        archive.writestr("xl/worksheets/sheet1.xml", '<worksheet xmlns="x"><sheetData><row r="1">'
                         '<c r="A1" t="s"><v>0</v></c><c r="B1"><f>2*3</f><v>6</v></c></row></sheetData></worksheet>')
    assert doc_text.extract(xlsx).text == "[시트 유역특성]\nA1: 유역면적\tB1: 6 (=2*3)"
    assert doc_text.extract(tmp_path / "없는.bin").note.startswith("글자를 뽑지 않는 형식")
    broken = tmp_path / "깨짐.docx"
    broken.write_bytes(b"not a zip")
    assert doc_text.extract(broken).note.startswith("읽지 못함")


def test_assign_008_docx_and_html_export(tmp_path):
    draft = ("토지적성평가와 토지이용계획\n\n그린지역계획론 과제 #2\n\n홍길동 (합성) 2026-00000\n\n"
             "# 1. 토지적성평가\n\n첫 문단은 **굵게** 시작한다.\n둘째 줄은 이어진다.\n\n- 물리적 평가법\n1. 목적\n\n"
             "| 구분 | 내용 |\n|---|---|\n| LE | 토양 |\n")
    kinds = [k for k, _ in docx_export.blocks(draft)]
    assert kinds == ["p", "p", "p", "h1", "p", "li", "ol", "table"]
    style = docx_export.Style(font="합성체", size_pt=11, line_pct=160)
    out = docx_export.to_docx(draft, tmp_path / "submit" / "과제2.docx", style, title_lines=3)
    with zipfile.ZipFile(out) as archive:
        document = archive.read("word/document.xml").decode("utf-8")
        assert "합성체" in archive.read("word/styles.xml").decode("utf-8")
    assert "<w:jc w:val=\"center\"/>" in document and "w:line=\"384\"" in document and "<w:tbl>" in document
    assert doc_text.extract(out).text.startswith("토지적성평가와 토지이용계획")
    page = docx_export.to_html(draft, tmp_path / "submit" / "과제2.html", style, title_lines=3).read_text(encoding="utf-8")
    assert "<b>굵게</b>" in page and "<table" in page and "text-align:center" in page


def test_assign_009_library_prepare_consent_and_claude(semester, monkeypatch):
    from lecturehub.ui.library import Library

    library = Library(semester)
    first = library.assignment_prepare("etl:380150")
    assert first["ok"] and first["need_consent"] == "그지계" and "Claude" in first["notice"]
    assert library.assignment_claude("etl:380150")["ok"] is False  # no pack yet
    assert library.assignment_consent("그지계")["ok"]
    consent = json.loads((semester / "_lecturehub" / "consent.json").read_text(encoding="utf-8"))
    assert consent[ap.PROVIDER]["그지계"]["granted_by"] == "user-app"
    monkeypatch.setattr(ap, "etl_description", lambda url, fetch=None, token=None: None)  # no network in tests
    ready = library.assignment_prepare("etl:380150")
    assert ready["ok"] and ready["counts"] == {"assignment": 2, "guide": 1, "syllabus": 1} and ready["lectures"] == 2
    launched, opened = [], []
    result = library.assignment_claude("etl:380150", launcher=lambda command, repo: launched.append((command, repo)))
    assert result["ok"] and launched[0][0][-1] == "/assignment etl:380150" and (launched[0][1] / "pyproject.toml").is_file()
    assert library.assignment_open("etl:380150", opener=opened.append)["ok"] and opened[0].endswith("etl-380150")


# ---------- playbook (user request 2026-09-29: 과목별·유형별 과제 준비 체계화)
def test_assign_010_classify_types_from_title_sheet_and_extensions():
    qa = ap.classify("그린지역계획론 과제 #2", ["토지이용계획의 목적에 대하여 설명하시오.\n환지란 무엇인가 정리하시오."], [])
    assert qa["type"] == "qa" and qa["section"] == "3.2" and qa["source"] == "auto"
    assert ap.classify("소논문 제출", [], [])["type"] == "report"
    assert ap.classify("화학실험 결과보고서", ["측정값과 오차를 고찰하라"], [])["type"] == "lab"
    assert ap.classify("HW #3", ["다음 보의 처짐을 구하시오. 단위를 쓰시오."], [])["type"] == "calc"
    assert ap.classify("[실습 6주차]", ["매개변수 보정"], ["xlsx"])["type"] == "excel"
    assert ap.classify("(관개) 과제제출", ["assignment01 양식 작성, B/C와 IRR"], [], ["design"])["type"] == "design"
    assert ap.classify("3주차 과제", ["File → export → .msh로 저장"], ["zip"])["type"] == "code"
    unknown = ap.classify("과제", [], [])
    assert unknown["type"] == "report" and unknown["confidence"] == "낮음"


def test_assign_011_class_remarks_catch_an_ai_rule_said_in_class():
    transcript = ("오늘은 계획 이야기\n강의 계획서 보면 AI를 이 과목은 가운데 옵션이에요.\n"
                  "하나는 절대 쓰지 말 것 두 번째는 쓰되 방법과 결과를 명확히 제시할 것.\n"
                  "AI 시대의 농촌 이야기(내용 언급, 규정 아님)\n")
    hits = ap.class_ai_remarks({"9.7 합성.txt": transcript})
    assert len(hits) == 1 and hits[0]["line"] == 2 and "명확히 제시" in hits[0]["text"]


def test_assign_012_submit_rules_and_schedule():
    rules = ap.submit_rules({"eTL": "과제 설명\n제출 파일명: 과제02_2020-12345_홍길동.pdf\n분량은 A4 3쪽 이내"})
    assert [r["line"] for r in rules] == ["제출 파일명: 과제02_2020-12345_홍길동.pdf", "분량은 A4 3쪽 이내"]
    steps = ap.schedule("2026-10-11", date(2026, 9, 29), "design")
    assert steps[0]["date"] == "2026-09-29" and steps[-1]["date"] == "2026-10-11"
    assert any("정밀 모드" in s["step"] for s in steps) and not any(s["late"] for s in steps)
    late = ap.schedule("2026-09-30", date(2026, 9, 29), "calc")
    assert all(s["date"] >= "2026-09-29" for s in late) and any(s["late"] for s in late)
    assert not any("정밀 모드" in s["step"] for s in late)


def test_assign_013_pack_reads_guide_inputs_style_and_keeps_type(semester):
    from lecturehub.index import assignment_guides as ag

    guide = ag.guide_path(semester, "그지계")
    assert guide.parent.name == semester.name  # current semester = the root folder's own name
    guide.parent.mkdir(parents=True)
    guide.write_text("# 그지계 — 그린지역계획론 (합성)\n\n- 유형: qa, report\n- AI 규정: 조건부: 사용 방법 명시(합성)\n"
                     "- 내보내기: --font \"합성 바탕\" --size 10.5 --line 170\n\n## 메모\n- 합성 메모\n", encoding="utf-8")
    _pdf(semester / "그지계" / "소논문_2020-12345_합성.pdf", "이전 제출물 합성 문장이다")
    (semester / "수리학").mkdir()
    (semester / "수리학" / "HW1_2020-12345_합성.pdf").write_bytes(b"%PDF-1.4 damaged")  # unreadable: noted, not fatal
    (semester / "그지계" / "강의노트_합성.txt").write_text("학번 없는 파일", encoding="utf-8")
    pack = semester / "_lecturehub" / "assignments" / "etl-380150"
    (pack / "inputs").mkdir(parents=True)
    (pack / "inputs" / "eTL_과제설명.txt").write_text("제출 파일명: 과제02_학번_이름.pdf\n환지에 대하여 설명하시오.", encoding="utf-8")
    with _open(semester) as connection:
        m = ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=False,
                     today=date(2026, 9, 29), kind="qa")
        assert m["type"]["type"] == "qa" and m["type"]["source"] == "user"
        assert m["course_guide"]["fields"]["AI 규정"].startswith("조건부")
        assert [e["name"] for e in m["inputs"]] == ["eTL_과제설명.txt"]
        assert [Path(e["path"]).name for e in m["style"]] == ["소논문_2020-12345_합성.pdf", "HW1_2020-12345_합성.pdf"]
        assert "합성 문장" in Path(m["style"][0]["text"]).read_text(encoding="utf-8") and "읽지 못함" in m["style"][1]["note"]
        assert any("과제02_" in r["line"] for r in m["submit_rules"])
        again = ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=False)
        with pytest.raises(ValueError):
            ap.build(connection, semester, "etl:380150", consent=Consent("그지계"), fetch_etl=False, kind="novel")
    assert again["type"]["source"] == "user" and (pack / "inputs" / "eTL_과제설명.txt").is_file()
    readme = (pack / "README.md").read_text(encoding="utf-8")
    assert "## 유형과 절차" in readme and "플레이북 §3.2" in readme and "## 일정 제안" in readme
    assert "AI 규정: 조건부" in readme and "소논문_2020-12345_합성.pdf" in readme
    assert ag.export_options(m["course_guide"]["fields"]["내보내기"]) == {"font": "합성 바탕", "size": 10.5, "line": 170}


def test_assign_014_guides_by_semester_template_and_html(semester):
    from lecturehub.index import assignment_guides as ag

    made = ag.init(semester, ["그지계", "저수지"])
    assert [p.name for p in made] == ["그지계.md", "저수지.md"]
    made[0].write_text(made[0].read_text(encoding="utf-8").replace("- 유형: (report", "- 유형: qa (report"), encoding="utf-8")
    assert ag.init(semester, ["그지계"]) == []  # never overwritten
    assert ag.fields(made[0].read_text(encoding="utf-8")) == {"유형": "qa (report · qa · calc · excel · lab · design · slides · code · language 중에서)"}
    assert ag.fields(made[1].read_text(encoding="utf-8")) == {}  # placeholders are not values
    old = ag.guide_path(semester, "재료역학", "2025-2")
    old.parent.mkdir(parents=True)
    old.write_text("# 재료역학 (합성)\n\n- 유형: calc\n", encoding="utf-8")
    groups = ag.listing(semester)
    assert [g["semester"] for g in groups] == [semester.name, "2025-2"] and groups[0]["current"]
    page = ag.to_html(semester).read_text(encoding="utf-8")
    assert "과목별 과제 지침" in page and "2025-2" in page and "재료역학 (합성)" in page
    with pytest.raises(ValueError):
        ag.guide_path(semester, "..", "..")
