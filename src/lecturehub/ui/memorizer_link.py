"""단어 암기장 아티팩트를 바깥 브라우저 창으로 연다 ("artifact-window", DECISIONS P-037 제안).

The memorizer is a claude.ai artifact. Its progress syncs between the phone and the PC through the
artifact's own db, which needs the user's claude.ai login. The app's WebView2 runs with
``private_mode=True`` (no login survives) and claude.ai forbids being framed (frame-ancestors), so the
app does not show the page itself: it starts Edge (or Chrome) as an app window ``--app=<url>`` with the
user's normal browser profile, falling back to the default browser.

Rules kept here:
- The artifact URL is personal: it lives only in ``_lecturehub\\german\\memorizer.json`` under the data
  root, never in the repository. Only ``https://claude.ai/artifact/<id>`` or
  ``https://claude.ai/code/artifact/<id>`` is accepted (full match, no whitespace, no other host).
- The browser is started with an argument list (never a shell string), and the external window gets no
  ``js_api``: it cannot call back into the app.
- Only files under ``_lecturehub\\german\\`` are written (atomic replace). No DB.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

from lecturehub.core.textio import EncodingSuspectError, read_text_any

FOLDER = ("_lecturehub", "german")
FILE = "memorizer.json"
DEFAULT_COURSE = ""  # no built-in course: the first save from a course's exam page names it
BROWSERS = ("edge-app", "chrome-app", "default")
URL_RE = re.compile(r"https://claude\.ai/(artifact|code/artifact)/[A-Za-z0-9_-]+")
MAX_URL = 200
HINT = "폰과 같은 claude.ai 계정으로 열어야 기록이 이어져요. 처음 열면 진행 카드 수가 폰과 같은지 확인하세요."
_LOCK = threading.Lock()


def is_allowed_url(url) -> bool:
    """Exact allowlist: the whole string must match (``re.fullmatch``, so a trailing newline fails too)."""
    return isinstance(url, str) and len(url) <= MAX_URL and URL_RE.fullmatch(url) is not None


def _candidates(kind: str, env) -> tuple[list[str], tuple[str, ...]]:
    """Usual install places on Windows (per-machine and per-user), plus PATH names for other systems."""
    if kind == "edge":
        rel, names = ("Microsoft", "Edge", "Application", "msedge.exe"), ("msedge", "microsoft-edge")
    else:
        rel, names = ("Google", "Chrome", "Application", "chrome.exe"), ("chrome", "google-chrome")
    places = []
    for var in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        base = env.get(var)
        if base:
            places.append(str(Path(base).joinpath(*rel)))
    return places, names


class MemorizerLink:
    def __init__(self, root, *, env=None, which=None, isfile=None, popen=None, open_default=None, now_ms=None):
        self.root = Path(root)
        self._env = os.environ if env is None else env
        self._which = which or shutil.which
        self._isfile = isfile or os.path.isfile
        self._popen = popen or subprocess.Popen
        self._open_default = open_default or webbrowser.open
        self._now_ms = now_ms or (lambda: int(time.time() * 1000))

    @property
    def folder(self) -> Path:
        return self.root.joinpath(*FOLDER)

    @property
    def path(self) -> Path:
        return self.folder / FILE

    # settings
    def settings(self) -> dict:
        data = {}
        try:
            loaded = json.loads(read_text_any(self.path))
            if isinstance(loaded, dict):
                data = loaded
        except (OSError, ValueError, EncodingSuspectError):
            pass
        url = data.get("url") if is_allowed_url(data.get("url")) else ""  # a hand-edited bad URL is ignored
        browser = data.get("browser") if data.get("browser") in BROWSERS else "edge-app"
        course = data.get("course") if isinstance(data.get("course"), str) and data.get("course").strip() else DEFAULT_COURSE
        opened = data.get("opened_ms") if isinstance(data.get("opened_ms"), int) else None
        return {"url": url, "course": course, "browser": browser, "opened_ms": opened}

    def _write(self, data: dict) -> None:
        folder = self.folder
        folder.mkdir(parents=True, exist_ok=True)
        text = json.dumps(data, ensure_ascii=False, indent=1)
        with _LOCK:
            fd, tmp = tempfile.mkstemp(prefix=".memorizer-", suffix=".tmp", dir=folder)
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp, self.path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise

    def configure(self, url=None, browser=None, course=None) -> dict:
        current = self.settings()
        if url is not None:
            text = str(url).strip()  # pasted from the address bar: outer spaces/newline only
            if text and not is_allowed_url(text):
                return {"ok": False, "error": "claude.ai 아티팩트 주소만 넣을 수 있어요 (https://claude.ai/artifact/…)"}
            current["url"] = text
        if browser is not None:
            if browser not in BROWSERS:
                return {"ok": False, "error": "브라우저는 edge-app·chrome-app·default 중 하나입니다"}
            current["browser"] = browser
        if course is not None:
            name = " ".join(str(course).split())
            if not name or len(name) > 40:
                return {"ok": False, "error": "과목 이름을 40자까지 적어 주세요"}
            current["course"] = name
        stored = {k: current[k] for k in ("url", "course", "browser")}
        if current.get("opened_ms") is not None:
            stored["opened_ms"] = current["opened_ms"]
        try:
            self._write(stored)
        except OSError as exc:
            return {"ok": False, "error": f"설정을 저장하지 못했습니다: {exc}"}
        return {"ok": True, **self.status()}

    # browser
    def find_browser(self, preference: str = "edge-app"):
        """(kind, exe) in the order Edge → Chrome → default; ``chrome-app`` tries Chrome first."""
        if preference == "default":
            return ("default", None)
        order = ("chrome", "edge") if preference == "chrome-app" else ("edge", "chrome")
        for kind in order:
            places, names = _candidates(kind, self._env)
            for place in places:
                if self._isfile(place):
                    return (kind, place)
            for name in names:
                found = self._which(name)
                if found:
                    return (kind, found)
        return ("default", None)

    def status(self) -> dict:
        s = self.settings()
        kind, _exe = self.find_browser(s["browser"])
        return {"ok": True, "configured": bool(s["url"]), "url": s["url"], "course": s["course"],
                "browser": s["browser"], "browser_found": kind, "first_run": s["opened_ms"] is None, "hint": HINT}

    def open(self) -> dict:
        s = self.settings()
        url = s["url"]
        if not is_allowed_url(url):  # checked again right before launch
            return {**self.status(), "ok": False, "error": "먼저 암기장 주소(https://claude.ai/artifact/…)를 넣어 주세요"}
        kind, exe = self.find_browser(s["browser"])
        try:
            if exe:
                kwargs = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL,
                          "close_fds": True}
                if os.name == "nt":
                    kwargs["creationflags"] = getattr(subprocess, "DETACHED_PROCESS", 0)
                self._popen([exe, f"--app={url}"], **kwargs)  # argument list, no shell
            elif not self._open_default(url):
                return {"ok": False, "error": "기본 브라우저를 열지 못했습니다"}
        except OSError as exc:
            return {"ok": False, "error": f"브라우저를 열지 못했습니다: {exc}"}
        first = s["opened_ms"] is None
        if first:
            stored = {k: s[k] for k in ("url", "course", "browser")}
            stored["opened_ms"] = int(self._now_ms())
            try:
                self._write(stored)
            except OSError:
                pass  # the window opened; remembering the first run is only for the hint
        return {"ok": True, "browser_found": kind, "first_run": first, "hint": HINT}
