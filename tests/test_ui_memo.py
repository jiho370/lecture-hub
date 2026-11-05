"""독일어 암기장 inside the app (cloud loop 2026-11-05): settings, progress that survives a restart, window.

The memorizer page itself (textbook sentences) is never in this repository; tests use a synthetic page.
Merging of two records happens in the page's own merge() (german-memorizer tools/check_integrate.js);
here the app only has to store what the page gives it, safely.
"""
import json
import sys
import types
from pathlib import Path

import pytest

from lecturehub.ui.app import Api
from lecturehub.ui.memo import MemoBridge, MemoStore


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / "대학" / "26-2 (합성 암기장)"
    (folder / "_lecturehub").mkdir(parents=True)
    return folder


@pytest.fixture
def page(tmp_path):
    target = tmp_path / "암기장 (합성) 폴더" / "local.html"
    target.parent.mkdir(parents=True)
    target.write_text("<!doctype html><title>합성 암기장</title>", encoding="utf-8")
    return target


def progress(**cards):
    return {"v": 1, "c": {k: {"lv": v, "seen": 1, "t": 1000 + v} for k, v in cards.items()},
            "set": {"mode": "type"}, "day": {}, "t": 5, "resetAt": 0}


def test_memo_status_tells_what_to_do_when_unset_or_missing(root, page):
    store = MemoStore(root)
    unset = store.status()
    assert unset["state"] == "unset" and "local.html" in unset["hint"] and "build.py" in unset["hint"]
    assert store.set_path(page)["state"] == "ready"
    page.unlink()
    missing = store.status()
    assert missing["state"] == "missing" and str(page) in missing["message"] and "다시 지정" in missing["hint"]


def test_memo_set_path_accepts_quoted_korean_space_paths_and_rejects_bad_ones(root, page, tmp_path):
    store = MemoStore(root)
    assert store.set_path(f'"{page}"')["path"] == str(page)  # Explorer "경로로 복사" adds quotes
    assert "파일이 없습니다" in store.set_path(tmp_path / "없음.html")["error"]
    other = tmp_path / "노트.txt"
    other.write_text("x", encoding="utf-8")
    assert ".html" in store.set_path(other)["error"]
    assert "전체 경로" in store.set_path("local.html")["error"]
    assert not store.set_path("  ")["ok"]
    assert store.settings()["path"] == str(page)  # a rejected path leaves the saved one alone


def test_memo_course_guess_and_explicit_none(root):
    store = MemoStore(root)
    assert store.guess_course(["수리학", "독일어", "저수지"]) == "독일어"
    assert store.guess_course(["독일어", "독일어 회화"]) == ""  # two candidates: do not guess
    store.set_course("")  # the user chose "연결 안 함": no guessing after that
    assert store.guess_course(["독일어"]) == ""
    store.set_course("독일어 회화")
    assert store.guess_course(["독일어", "독일어 회화"]) == "독일어 회화"


def test_memo_progress_survives_restart_through_backend_json(root):
    """통합 합격 조건 2: what was answered in the app is still there after the app is closed and reopened."""
    first = MemoBridge(MemoStore(root))
    assert first.mem_load() == {"ok": True, "data": None}
    assert first.mem_save(progress(**{"w:m:Urlaub": 2}))["ok"]
    reopened = MemoBridge(MemoStore(root))  # new process, page localStorage gone (private_mode=True)
    assert reopened.mem_load()["data"]["c"]["w:m:Urlaub"]["lv"] == 2
    saved = MemoStore(root).status()["saved"]
    assert saved["cards"] == 1 and saved["seen"] == 1 and saved["at"] > 0
    files = sorted(p.name for p in (root / "_lecturehub" / "memo").iterdir())
    assert files == ["progress.json"]  # no temp file left; the first save has no previous version


def test_memo_save_is_atomic_and_keeps_one_previous_version(root):
    store = MemoStore(root)
    store.save(progress(a=1))
    store.save(progress(a=2))
    store.save(progress(a=3))
    folder = root / "_lecturehub" / "memo"
    assert json.loads((folder / "progress.json").read_text(encoding="utf-8"))["c"]["a"]["lv"] == 3
    assert json.loads((folder / "progress.bak.json").read_text(encoding="utf-8"))["c"]["a"]["lv"] == 2
    assert sorted(p.name for p in folder.iterdir()) == ["progress.bak.json", "progress.json"]


def test_memo_save_rejects_what_is_not_progress(root):
    store = MemoStore(root)
    store.save(progress(a=1))
    for bad in ({"v": 2, "c": {}}, {"v": 1}, [], "not json", None):
        assert not store.save(bad)["ok"]
    assert store.load()["data"]["c"]["a"]["lv"] == 1
    assert store.save(json.dumps(progress(a=4)))["ok"]  # a JSON string from the bridge is fine


def test_memo_broken_file_falls_back_to_previous_version_and_is_kept_aside(root):
    store = MemoStore(root)
    store.save(progress(a=1))
    store.save(progress(a=2))
    store.progress_path.write_bytes(b"{broken")
    loaded = store.load()
    assert loaded["ok"] and loaded["recovered"] and loaded["data"]["c"]["a"]["lv"] == 1
    aside = list(store.folder.glob("progress.broken-*.json"))
    assert len(aside) == 1 and aside[0].read_bytes() == b"{broken"
    store.save(progress(a=3))  # the broken file must not become the "previous version"
    assert json.loads(store.backup_path.read_text(encoding="utf-8"))["c"]["a"]["lv"] == 1


def test_memo_unreadable_without_backup_refuses_so_the_page_does_not_overwrite(root):
    store = MemoStore(root)
    store.folder.mkdir(parents=True)
    store.progress_path.write_bytes("한글".encode("cp949"))
    loaded = store.load()
    assert not loaded["ok"] and "저장하지 않습니다" in loaded["error"]
    assert store.status()["saved"] == {"broken": True}


class FakeBackend:
    def __init__(self, root):
        self.root = root
        self.courses = [types.SimpleNamespace(folder=f) for f in ("수리학", "독일어")]

    def open_folder(self, path):
        return {"ok": Path(path).is_dir(), "path": path}


def test_memo_api_status_set_and_open_window(root, page, monkeypatch):
    created = []

    class Window:
        def __init__(self, **kwargs):
            self.kwargs = kwargs
            self.events = types.SimpleNamespace(closed=Hook())
            self.shown = 0

        def restore(self):
            pass

        def show(self):
            self.shown += 1

        def destroy(self):
            self.destroyed = True

    class Hook(list):
        def __iadd__(self, fn):
            self.append(fn)
            return self

    def create_window(title, **kwargs):
        created.append(Window(title=title, **kwargs))
        return created[-1]

    monkeypatch.setitem(sys.modules, "webview", types.SimpleNamespace(create_window=create_window))
    api = Api(FakeBackend(root))
    info = api.memo()
    assert info["state"] == "unset" and info["course"] == "독일어" and info["courses"] == ["수리학", "독일어"]
    refused = api.memo_open()
    assert not refused["ok"] and "local.html" in refused["hint"] and not created
    assert api.memo_set(path=str(page))["state"] == "ready"
    assert api.memo_set(course="")["course"] == ""
    assert api.memo_open()["ok"]
    window = created[0]
    assert window.kwargs["url"] == page.as_uri() and window.kwargs["url"].startswith("file://")
    assert isinstance(window.kwargs["js_api"], MemoBridge)  # the page gets its storage, not the recorder API
    assert [name for name in dir(window.kwargs["js_api"]) if not name.startswith("_")] == ["mem_load", "mem_save"]
    assert api.memo()["open"] is True
    again = api.memo_open()
    assert again == {"ok": True, "again": True} and len(created) == 1 and window.shown == 1
    window.events.closed[0]()  # the user closed the memorizer window
    assert api.memo()["open"] is False
    api.memo_open()
    assert len(created) == 2
    api._mini = None
    api._on_main_closed()  # closing the app closes the memorizer window too
    assert created[1].destroyed
    assert api.memo_folder()["ok"]


def test_memo_parallel_saves_do_not_collide(root):
    """pywebview calls mem_save on a new thread each time; overlapping writes must not break the file."""
    import threading

    store = MemoStore(root)
    errors = []

    def save(n):
        result = store.save(progress(a=n))
        if not result["ok"]:
            errors.append(result)

    threads = [threading.Thread(target=save, args=(n,)) for n in range(1, 30)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert not errors
    assert store.load()["data"]["c"]["a"]["lv"] in range(1, 30)
    assert sorted(p.name for p in store.folder.iterdir()) == ["progress.bak.json", "progress.json"]


def test_bookmarks_pressed_while_recording_show_in_the_lecture(tmp_path):
    """Cloud loop r01: ★ marks lived only in the session's bookmarks.jsonl and were lost once linked."""
    from lecturehub.ui.library import _bookmarks_for

    session = tmp_path / "_lecturehub" / "recordings" / "2026-11-03 수리학 (합성)"
    session.mkdir(parents=True)
    master = session / "master.mp3"
    master.write_bytes(b"x")
    (session / "bookmarks.jsonl").write_text(
        '{"n": 2, "at_ms": 905000, "label": "★"}\n\n{"n": 1, "at_ms": 61000, "label": "★"}\nnot json\n', encoding="utf-8")
    copy = tmp_path / "녹음본" / "수리학" / "26.11.3 수리학.mp3"  # the D-055 copy that the lecture plays
    copy.parent.mkdir(parents=True)
    copy.write_bytes(b"x")
    media = {"path": str(copy), "duration_ms": 6_000_000}
    recordings = [{"path": str(copy), "duration_ms": 6_000_000}, {"path": str(master), "duration_ms": 6_000_500}]
    assert _bookmarks_for(media, recordings) == [{"n": 1, "at_ms": 61000}, {"n": 2, "at_ms": 905000}]
    other = [{"path": str(master), "duration_ms": 120_000}]  # a different recording: not its marks
    assert _bookmarks_for(media, other) == []
    assert _bookmarks_for(None, recordings) == []
