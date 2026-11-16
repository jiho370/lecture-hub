"""Self-check of a built app, without showing anything (release review 2026-11-16).

``LectureHubWorker.exe selfcheck`` (or ``lecturehub selfcheck`` from source) walks what a brand-new user's first
minutes need, in a temporary folder and with its own temporary settings, and says which step failed. The
automatic build runs it on a clean Windows machine; a build that fails it is not released.

It never touches the real settings, the real semester folder or the network, and it opens no window unless
``window=True`` (then one hidden window: does the page load in WebView2?).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

REQUIRED_MODULES = ("webview", "keyring", "keyring.backends.Windows", "pyaudiowpatch", "httpx", "pypdfium2", "PIL",
                    "numpy", "typer", "truststore")
FORBIDDEN_MODULES = ("pymupdf", "fitz")  # AGPL: dev-only, must not be in an app that ships


def _step(results: list, name: str, run) -> bool:
    started = time.monotonic()
    try:
        detail = run()
        results.append({"step": name, "ok": True, "detail": detail, "seconds": round(time.monotonic() - started, 2)})
        return True
    except Exception as exc:  # noqa: BLE001 - every failure is a result line
        import traceback

        results.append({"step": name, "ok": False, "detail": f"{type(exc).__name__}: {exc}",
                        "trace": traceback.format_exc(limit=6), "seconds": round(time.monotonic() - started, 2)})
        return False


def run(*, window: bool = False, keep: bool = False) -> dict:
    """Run every step and return ``{"ok": bool, "steps": [...]}``. Environment changes are undone afterwards."""
    results: list[dict] = []
    scratch = Path(tempfile.mkdtemp(prefix="lecturehub-selfcheck-"))
    saved = {name: os.environ.get(name) for name in ("LECTUREHUB_SETTINGS", "LECTUREHUB_RECORDER_CONFIG",
                                                     "LECTUREHUB_ROOT", "LECTUREHUB_AGENT_WORKSPACE",
                                                     "LECTUREHUB_NO_AUTO_COMPACT")}
    os.environ["LECTUREHUB_SETTINGS"] = str(scratch / "appdata" / "settings.json")
    os.environ["LECTUREHUB_RECORDER_CONFIG"] = str(scratch / "appdata" / "recorder.toml")
    os.environ["LECTUREHUB_AGENT_WORKSPACE"] = str(scratch / "agent-workspace")
    os.environ["LECTUREHUB_NO_AUTO_COMPACT"] = "1"  # nothing of the check goes to the real Recycle Bin
    os.environ.pop("LECTUREHUB_ROOT", None)
    try:
        _step(results, "앱 정보", _about)
        _step(results, "필요한 부품 불러오기", _imports)
        _step(results, "들어가면 안 되는 부품 없음", _forbidden)
        _step(results, "ffmpeg·ffprobe 실행", _ffmpeg)
        _step(results, "WebView2 런타임", _webview2)
        _step(results, "도우미 프로그램 실행", _worker)
        root_holder: dict = {}
        if _step(results, "첫 설정 → 수업 목록 만들기", lambda: _first_run(scratch, root_holder)):
            _step(results, "수업 목록 읽기", lambda: _sidebar(root_holder["root"]))
        _step(results, "체험 학기 만들기(녹음·전사·정리본 흐름)", lambda: _trial(scratch))
        _step(results, "도우미 작업 폴더", _agent_workspace)
        _step(results, "문제 보고 파일", lambda: _report(scratch, root_holder.get("root")))
        if window:
            _step(results, "창 화면 불러오기(숨김)", _window)
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        if not keep:
            shutil.rmtree(scratch, ignore_errors=True)
    return {"ok": all(row["ok"] for row in results), "steps": results}


def _about() -> str:
    from . import applog

    return applog.describe()


def _imports() -> str:
    import importlib

    for name in REQUIRED_MODULES:
        importlib.import_module(name)
    return f"{len(REQUIRED_MODULES)}개"


def _forbidden() -> str:
    import importlib.util

    if not getattr(sys, "frozen", False):
        return "소스 실행: 확인 대상 아님(개발용 부품이 있을 수 있음)"
    found = [name for name in FORBIDDEN_MODULES if importlib.util.find_spec(name) is not None]
    if found:
        raise RuntimeError(f"배포하면 안 되는 부품이 들어 있습니다: {found}")
    return "없음"


def _ffmpeg() -> str:
    from . import proc, tools

    lines = []
    for name in ("ffmpeg", "ffprobe"):
        path = tools.find(name)
        if not path:
            raise RuntimeError(f"{name}를 찾을 수 없습니다")
        done = subprocess.run([path, "-version"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=30, creationflags=proc.NO_WINDOW)
        if done.returncode:
            raise RuntimeError(f"{name} 실행 실패({done.returncode})")
        bundled = getattr(sys, "frozen", False) and Path(path).parent == Path(sys.executable).parent / "bin"
        lines.append(f"{name}: {(done.stdout.splitlines() or ['?'])[0][:60]}{' (앱에 든 것)' if bundled else ''}")
    return " / ".join(lines)


def _webview2() -> str:
    from . import webview2

    found = webview2.version()
    if not found:
        raise RuntimeError("WebView2 런타임이 없습니다")
    return found


def _worker() -> str:
    from lecturehub import __version__

    from . import proc

    done = subprocess.run([proc.console_python(), "-m", "lecturehub", "version"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120, creationflags=proc.NO_WINDOW)
    if done.returncode or __version__ not in done.stdout:
        raise RuntimeError(f"도우미가 버전을 답하지 않았습니다({done.returncode}): {done.stdout[-200:]}{done.stderr[-300:]}")
    return Path(proc.console_python()).name


def _first_run(scratch: Path, holder: dict) -> str:
    from lecturehub.ui import setup

    from .paths import database_path

    result = setup.apply(str(scratch / "문서 폴더"), "26-2", [
        {"name": "합성 과목", "slots": [{"day": "월", "start": "09:00", "end": "10:15"}]}, {"name": "시간 없는 과목", "slots": []}])
    root = Path(result["root"])
    holder["root"] = root
    if not database_path(root).is_file():
        raise RuntimeError("설정을 마쳤는데 수업 목록 DB가 없습니다")
    from lecturehub.recorder.classconfig import load_config

    config = load_config()
    if Path(config.out_dir) != root / "_lecturehub" / "recordings":
        raise RuntimeError("녹음 저장 위치가 새 학기 폴더를 가리키지 않습니다")
    if result.get("extra") != ["시간 없는 과목"]:
        raise RuntimeError("수업 시간이 없는 과목이 '수업 외'로 들어가지 않았습니다")
    return "DB·시간표·녹음 설정 생성, 시간 없는 과목은 '수업 외'"


def _sidebar(root: Path) -> str:
    from lecturehub.ui.library import Library

    shown = Library(root).sidebar(date.today())
    if not shown.get("ok"):
        raise RuntimeError(shown.get("error") or "수업 목록을 읽지 못했습니다")
    return f"과목 {len(shown['courses'])}개"


def _trial(scratch: Path) -> str:
    from lecturehub.index import demo

    made = demo.make(scratch / "체험 학기")
    if made.get("state") not in ("made", "ready"):
        raise RuntimeError(f"체험 학기 상태: {made.get('state')}")
    return str(made.get("state"))


def _agent_workspace() -> str:
    from . import agent_workspace, proc

    folder = agent_workspace.ensure()
    env = agent_workspace.launch_env(folder)
    if env["LECTUREHUB_PY"] != proc.console_python():
        raise RuntimeError("도우미에게 알려 주는 실행 파일이 잘못되었습니다")
    return f"스킬 {len(agent_workspace.skill_names())}개"


def _report(scratch: Path, root: Path | None) -> str:
    import zipfile

    from . import diagnostics

    target = diagnostics.make(root, dest=scratch / "reports")
    with zipfile.ZipFile(target) as archive:
        names = archive.namelist()
        json.loads(archive.read("info.json").decode("utf-8"))
    return f"파일 {len(names)}개"


def _window() -> str:
    """One hidden window: does WebView2 load the app's page and run its script?"""
    import threading

    import webview

    from lecturehub.ui.app import WEB

    seen: dict = {}
    window = webview.create_window("Lecture Hub self-check", url=str(WEB / "index.html"), hidden=True)

    def probe():
        try:
            if window.events.loaded.wait(60):
                seen["title"] = window.evaluate_js("document.title")
                seen["script"] = window.evaluate_js("typeof document.querySelector === 'function'")
        except Exception as exc:  # noqa: BLE001
            seen["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            window.destroy()

    threading.Thread(target=probe, daemon=True).start()
    webview.start(private_mode=True)
    if seen.get("error") or not seen.get("script"):
        raise RuntimeError(seen.get("error") or "화면이 60초 안에 뜨지 않았습니다")
    return f"제목: {seen.get('title')}"
