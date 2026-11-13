"""eTL course names fill the timetable (user 2026-11-14: 시간표도 eTL 연동해서 추가)."""
import urllib.error
from pathlib import Path

from lecturehub.index import etl_sync

APP_JS = Path(__file__).resolve().parents[1] / "src" / "lecturehub" / "ui" / "web" / "app.js"


def fake(pages):
    def fetch(url, token):
        assert token == "tok"
        return pages, None
    return fetch


def test_term_courses_keeps_this_term_names_without_section():
    pages = [{"name": "2026-2 유체역학 (001)"}, {"name": "2026-2 유체역학 (002)"}, {"name": "2026-1 공학수학 (001)"},
             {"name": "2026-2 과학과 글쓰기 (010)"}, {"name": None}]
    assert etl_sync.term_courses("2026-2", "tok", fake(pages)) == ["유체역학", "과학과 글쓰기"]


def test_backend_etl_courses_saves_a_pasted_token_only_when_accepted(tmp_path, monkeypatch):
    from lecturehub.ui.backend import Backend

    saved = []
    monkeypatch.setattr(etl_sync, "save_token", saved.append)
    monkeypatch.setattr(etl_sync, "load_token", lambda: None)
    backend = Backend(config_path=tmp_path / "missing.toml", fake_engine=True)
    assert backend.etl_courses("26-2", "")["ok"] is False  # no token anywhere
    r = backend.etl_courses("26-2", " tok ", fetch=fake([{"name": "2026-2 유체역학 (001)"}]))
    assert r == {"ok": True, "courses": ["유체역학"], "term": "2026-2", "saved": True} and saved == ["tok"]

    def refused(url, token):
        raise urllib.error.HTTPError(url, 401, "no", {}, None)
    r = backend.etl_courses("26-2", "bad", fetch=refused)
    assert r["ok"] is False and "토큰" in r["error"] and saved == ["tok"]
    assert backend.etl_courses("봄학기", "tok", fetch=fake([]))["ok"] is False


def test_setup_and_timetable_editor_offer_etl_course_import():
    js = APP_JS.read_text(encoding="utf-8")
    assert 'data-act="etlpull"' in js and 'data-tt="etl"' in js and "api.etl_courses(st.term, token)" in js
    assert "요일·시간은 불러온 뒤 고치세요" in js
