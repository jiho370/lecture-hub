"""기초어학 암기장 아티팩트 창(P-037 제안): 주소 허용 목록, 원자적 저장, 브라우저 찾는 순서, 쓰기 범위, Api 연결.

실제 브라우저는 열지 않는다(popen·which·isfile·open_default를 가짜로 바꾼다).
주소는 합성 값이다. 사용자의 실제 아티팩트 주소는 저장소에 두지 않는다.
"""
import json
from pathlib import Path

import pytest

from lecturehub.ui import memorizer_link as ml
from lecturehub.ui.app import Api
from lecturehub.ui.memorizer_link import MemorizerLink, is_allowed_url

GOOD = "https://claude.ai/artifact/TestOnly_abc-123"
WIN_ENV = {"ProgramFiles(x86)": r"C:\Program Files (x86)", "ProgramFiles": r"C:\Program Files",
           "LOCALAPPDATA": r"C:\Users\학생 (합성)\AppData\Local"}
EDGE = str(Path(WIN_ENV["ProgramFiles(x86)"]).joinpath("Microsoft", "Edge", "Application", "msedge.exe"))
CHROME = str(Path(WIN_ENV["LOCALAPPDATA"]).joinpath("Google", "Chrome", "Application", "chrome.exe"))


@pytest.fixture
def root(tmp_path):
    path = tmp_path / "대학" / "26-2 (합성) 폴더"
    path.mkdir(parents=True)
    return path


class Popen:
    def __init__(self):
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))


def make(root, files=(), which=None, default_ok=True):
    popen, opened = Popen(), []

    def open_default(url):
        opened.append(url)
        return default_ok

    link = MemorizerLink(root, env=WIN_ENV, which=which or (lambda name: None), isfile=lambda p: p in files,
                         popen=popen, open_default=open_default, now_ms=lambda: 1_790_000_000_123)
    return link, popen, opened


@pytest.mark.parametrize("url", [GOOD, "https://claude.ai/code/artifact/0b1c2d3e-aaaa-bbbb"])
def test_MEM_001_allowed_urls(url):
    assert is_allowed_url(url)


@pytest.mark.parametrize("url", [
    "http://claude.ai/artifact/abc",                      # not https
    "javascript:alert(1)",
    "https://evil.example/artifact/abc",                  # other host
    "https://claude.ai.evil.example/artifact/abc",
    "https://claude.ai@evil.example/artifact/abc",
    "https://claude.ai/chat/abc",                         # other path
    "https://claude.ai/artifact/abc?x=1",
    "https://claude.ai/artifact/abc/../../x",
    "--foo",                                              # argument injection
    "--app=https://evil.example https://claude.ai/artifact/abc",
    "https://claude.ai/artifact/abc --remote-debugging-port=9222",
    " https://claude.ai/artifact/abc",                    # whitespace
    "https://claude.ai/artifact/abc\n",                   # `$` would let this through; fullmatch does not
    "https://claude.ai/artifact/a b",
    "https://claude.ai/artifact/",
    "file:///C:/x.html", "", None, 123,
    "https://claude.ai/artifact/" + "a" * 300,
])
def test_MEM_002_denied_urls(url):
    assert not is_allowed_url(url)


def test_MEM_003_config_rejects_bad_url_and_keeps_old(root):
    link, _, _ = make(root)
    assert link.configure(url=GOOD)["ok"]
    for bad in ("--foo", "javascript:alert(1)", "http://claude.ai/artifact/x", "https://claude.ai/artifact/a b"):
        r = link.configure(url=bad)
        assert not r["ok"] and "claude.ai" in r["error"]
    assert link.settings()["url"] == GOOD
    assert link.configure(url="  " + GOOD + "\r\n")["ok"]          # outer spaces from a paste are trimmed
    assert not link.configure(browser="lynx")["ok"]
    assert link.configure(browser="chrome-app", course="  기초어학  ")["ok"]
    data = json.loads((root / "_lecturehub" / "german" / "memorizer.json").read_text(encoding="utf-8"))
    assert data == {"url": GOOD, "course": "기초어학", "browser": "chrome-app"}


def test_MEM_004_atomic_write_leaves_old_file_on_failure(root, monkeypatch):
    link, _, _ = make(root)
    assert link.configure(url=GOOD)["ok"]
    folder = root / "_lecturehub" / "german"
    before = (folder / "memorizer.json").read_bytes()

    def boom(src, dst):
        raise OSError("disk full (synthetic)")

    monkeypatch.setattr(ml.os, "replace", boom)
    r = link.configure(browser="default")
    assert not r["ok"] and "저장하지 못했습니다" in r["error"]
    assert (folder / "memorizer.json").read_bytes() == before        # old settings intact
    assert sorted(p.name for p in folder.iterdir()) == ["memorizer.json"]  # temp file cleaned up


def test_MEM_005_reads_bom_and_ignores_hand_edited_bad_url(root):
    folder = root / "_lecturehub" / "german"
    folder.mkdir(parents=True)
    (folder / "memorizer.json").write_bytes(b"\xef\xbb\xbf" + json.dumps(
        {"url": "javascript:alert(1)", "browser": "x", "course": "기초어학 1"}, ensure_ascii=False).encode("utf-8"))
    link, popen, opened = make(root, files={EDGE})
    s = link.status()
    assert s["url"] == "" and not s["configured"] and s["browser"] == "edge-app" and s["course"] == "기초어학 1"
    r = link.open()
    assert not r["ok"] and popen.calls == [] and opened == []


def test_MEM_006_browser_order_edge_chrome_default(root):
    both = {EDGE, CHROME}
    assert make(root, files=both)[0].find_browser("edge-app") == ("edge", EDGE)
    assert make(root, files={CHROME})[0].find_browser("edge-app") == ("chrome", CHROME)
    assert make(root, files=both)[0].find_browser("chrome-app") == ("chrome", CHROME)
    assert make(root, files={EDGE})[0].find_browser("chrome-app") == ("edge", EDGE)
    assert make(root, files=both)[0].find_browser("default") == ("default", None)
    assert make(root)[0].find_browser("edge-app") == ("default", None)
    on_path = make(root, which=lambda n: "/usr/bin/google-chrome" if n == "google-chrome" else None)[0]
    assert on_path.find_browser("edge-app") == ("chrome", "/usr/bin/google-chrome")


def test_MEM_007_open_uses_argument_list_with_app_flag(root):
    link, popen, opened = make(root, files={EDGE})
    assert not link.open()["ok"] and popen.calls == []              # no URL yet
    link.configure(url=GOOD)
    assert link.status()["first_run"]
    r = link.open()
    assert r["ok"] and r["browser_found"] == "edge" and r["first_run"] and "같은 claude.ai 계정" in r["hint"]
    (args, kwargs), = popen.calls
    assert args == [EDGE, f"--app={GOOD}"] and "shell" not in kwargs and opened == []
    assert link.settings()["opened_ms"] == 1_790_000_000_123 and not link.status()["first_run"]
    assert link.open()["first_run"] is False


def test_MEM_008_default_browser_fallback(root):
    link, popen, opened = make(root)
    link.configure(url=GOOD)
    assert link.open()["ok"] and opened == [GOOD] and popen.calls == []
    link2, _, _ = make(root, default_ok=False)
    assert not link2.open()["ok"]


def test_MEM_009_open_rechecks_url_before_launch(root, monkeypatch):
    link, popen, _ = make(root, files={EDGE})
    link.configure(url=GOOD)
    monkeypatch.setattr(link, "settings", lambda: {"url": "--foo", "course": "기초어학", "browser": "edge-app", "opened_ms": None})
    assert not link.open()["ok"] and popen.calls == []


def snapshot(base: Path):
    return {str(p.relative_to(base)) for p in base.rglob("*")}


def test_MEM_010_writes_only_inside_lecturehub_german(root):
    (root / "기초어학").mkdir()
    (root / "기초어학" / "자료.txt").write_text("합성", encoding="utf-8")
    before = snapshot(root.parent)
    link, _, _ = make(root, files={EDGE})
    link.configure(url=GOOD, browser="edge-app")
    link.open()
    link.status()
    added = snapshot(root.parent) - before
    german = Path(root.name) / "_lecturehub" / "german"
    assert added and all(Path(a) in (Path(root.name) / "_lecturehub", german) or Path(a).parent == german for a in added)
    assert {Path(a).name for a in added if Path(a).parent == german} == {"memorizer.json"}


def test_MEM_011_api_delegates(root, monkeypatch):
    class FakeBackend:
        recording = False

    FakeBackend.root = root
    calls = []
    monkeypatch.setattr(ml.subprocess, "Popen", lambda args, **kw: calls.append(args))
    monkeypatch.setattr(ml.shutil, "which", lambda n: None)
    monkeypatch.setattr(ml.os.path, "isfile", lambda p: p == EDGE)
    monkeypatch.setattr(ml.os, "environ", dict(WIN_ENV))
    api = Api(FakeBackend())
    s = api.memorizer_status()
    assert s["ok"] and not s["configured"] and s["course"] == ""  # no built-in course
    assert not api.memorizer_config(url="javascript:alert(1)")["ok"]
    assert api.memorizer_config(url=GOOD)["configured"]
    assert api.memorizer_open()["ok"] and calls == [[EDGE, f"--app={GOOD}"]]
    assert not hasattr(api, "memorizer_link")  # no handle to the external window is kept or exposed


def test_rail_has_a_memorizer_button_that_opens_it_directly():
    web = Path(__file__).resolve().parents[1] / "src" / "lecturehub" / "ui" / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    assert 'id="memBtn"' in html and 'href="#i-cards"' in html and 'symbol id="i-cards"' in html
    app = (web / "app.js").read_text(encoding="utf-8")
    assert '$("memBtn").onclick' in app and "openFromRail" in app
    german = (web / "german.js").read_text(encoding="utf-8")
    assert "window.LHGerman = { mountExam, openFromRail }" in german
    body = german[german.index("async function openFromRail"):]
    # not configured → point to the exam screen; configured → the same memorizer_open the exam button uses
    assert body.index("s.configured") < body.index("memorizer_open")
