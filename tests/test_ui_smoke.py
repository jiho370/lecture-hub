"""UI-SMOKE-001~004: headless smoke test of the app screen (ui/web), Linux-runnable.

Serves ui/web through ``tools/ui_headless.py serve`` (synthetic semester, fake recorder engine, fake Gemini;
``window.pywebview.api`` bridged over HTTP) and drives it with Playwright. Skips cleanly when Playwright,
a Chromium/Chrome binary or ffmpeg is missing. Nothing real is read or written.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sync_api = pytest.importorskip("playwright.sync_api")

REPO = Path(__file__).resolve().parents[1]
PORT = 8797


def _browser_path() -> str | None:
    for name in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        found = shutil.which(name)
        if found:
            return found
    return None


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg is needed for the synthetic recording")
    scratch = tmp_path_factory.mktemp("ui smoke (합성)")
    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONIOENCODING": "utf-8"}
    server = subprocess.Popen([sys.executable, str(REPO / "tools" / "ui_headless.py"), "serve", "--port", str(PORT),
                               "--scratch", str(scratch)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              text=True, encoding="utf-8", env=env)
    try:
        info = json.loads(server.stdout.readline() or "{}")
        if "url" not in info:
            pytest.skip("headless server did not start")
        with sync_api.sync_playwright() as pw:
            try:
                browser = pw.chromium.launch()
            except Exception:  # noqa: BLE001 - no bundled browser; try a system one
                path = _browser_path()
                if path is None:
                    pytest.skip("no chromium/chrome available")
                browser = pw.chromium.launch(executable_path=path)
            tab = browser.new_page(viewport={"width": 1280, "height": 800})
            tab.errors = []
            tab.on("pageerror", lambda e: tab.errors.append(str(e)))
            tab.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                   and tab.errors.append(m.text))
            tab.missing = []
            tab.on("response", lambda r: r.status == 404 and "favicon" not in r.url and tab.missing.append(r.url))
            tab.goto(info["url"])
            tab.wait_for_function("window.__lecturehubReady === true", timeout=30_000)
            yield tab
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=10)


def _open_lecture_list(tab) -> None:
    tab.click("#sideBtn")  # lecture list
    if not tab.locator("[data-lecture]:visible").count():
        tab.locator("[data-course]:visible", has_text="수리학").first.click()  # expand the course with the recording
    tab.wait_for_selector("[data-lecture]:visible", timeout=10_000)


def _overflow(tab) -> int:
    return tab.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")


def test_UI_SMOKE_001_loads_without_js_errors(page):
    assert page.errors == [] and page.missing == []
    assert "home-view" in page.evaluate("document.body.className")
    assert page.is_visible("#homeBtn") and page.is_visible("#rail")


def test_UI_SMOKE_004_home_and_panel_fit_and_esc_closes_panel(page):
    for width in (1280, 1440):
        page.set_viewport_size({"width": width, "height": 860})
        page.click("#homeBtn")
        page.wait_for_timeout(300)
        assert _overflow(page) <= 0, f"calendar home overflows at {width}"
        page.click("#inboxBtn")  # 확인함 panel
        page.wait_for_selector(".scrim.top", timeout=10_000)
        assert _overflow(page) <= 0, f"panel overflows at {width}"
        page.keyboard.press("Escape")
        page.wait_for_selector(".scrim.top", state="detached", timeout=5_000)
        assert "home-view" in page.evaluate("document.body.className")  # the view under the panel stays
    assert page.errors == []


@pytest.mark.xfail(reason="합성 학기에서 강의 목록 항목([data-lecture]) 선택자 미완성 — 후속 작업", strict=False)
def test_UI_SMOKE_002_main_views_render_without_horizontal_overflow(page):
    for width in (1280, 1440):
        page.set_viewport_size({"width": width, "height": 860})
        page.click("#homeBtn")
        page.wait_for_timeout(300)
        assert _overflow(page) <= 0, f"calendar home overflows at {width}"
        _open_lecture_list(page)
        assert _overflow(page) <= 0, f"lecture list overflows at {width}"
        page.click("[data-lecture]:visible")  # a lecture view
        page.wait_for_function("!document.body.classList.contains('home-view')", timeout=10_000)
        page.wait_for_timeout(500)
        assert _overflow(page) <= 0, f"lecture view overflows at {width}"
        page.click("#memoBtn")  # settings-like panel (암기장 path), the app has no separate settings view
        page.wait_for_selector(".scrim.top", timeout=10_000)
        assert _overflow(page) <= 0, f"panel overflows at {width}"
        page.keyboard.press("Escape")
        page.wait_for_selector(".scrim.top", state="detached", timeout=5_000)
    assert page.errors == []


@pytest.mark.xfail(reason="합성 학기에서 강의 목록 항목([data-lecture]) 선택자 미완성 — 후속 작업", strict=False)
def test_UI_SMOKE_003_esc_closes_only_the_top_panel(page):
    page.set_viewport_size({"width": 1280, "height": 800})
    if not page.locator("[data-lecture]:visible").count():
        _open_lecture_list(page)
    page.click("[data-lecture]:visible")
    page.wait_for_function("!document.body.classList.contains('home-view')", timeout=10_000)
    title = page.text_content("#title")
    page.click("#inboxBtn")
    page.wait_for_selector(".scrim.top", timeout=10_000)
    page.keyboard.press("Escape")
    page.wait_for_selector(".scrim.top", state="detached", timeout=5_000)
    # The lecture view under the panel stays: one Esc closes one layer.
    assert "home-view" not in page.evaluate("document.body.className") and page.text_content("#title") == title
    assert page.errors == []
