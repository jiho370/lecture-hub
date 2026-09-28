"""Verify the desktop app against the mockup and the recorder contract (dev tool).

  visual  mockup vs app screenshots at 1440x900 (before/recording/after × light/dark) → docs/ui/
  real    20 s real-microphone recording → ★ bookmark → stop → summary (real config)
  kill    force-kill the UI process while recording → engine keeps going → reopen → stop

Drives the real pywebview window over the WebView2 DevTools port (no screen control).
Usage: .venv\\Scripts\\python.exe tools\\ui_verify.py visual|real|kill [--scratch DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp import Page

REPO = Path(__file__).resolve().parents[1]
DOCS = REPO / "docs" / "ui"
PYTHONW = REPO / ".venv" / "Scripts" / "pythonw.exe"
MOCKUP = Path(r"C:\dev\_plan\docs\lecture-hub\ui\mockup_main.html")
FONT = REPO / "src" / "lecturehub" / "ui" / "web" / "fonts" / "PretendardVariable.woff2"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
W, H = 1440, 900
APP_PORT, EDGE_PORT = 9223, 9333


def log(*args):
    print(*args, flush=True)


def launch_app(env_extra: dict) -> subprocess.Popen:
    env = {**os.environ, "LECTUREHUB_UI_CDP_PORT": str(APP_PORT), **env_extra}
    return subprocess.Popen([str(PYTHONW), "-m", "lecturehub.ui.app"], env=env, cwd=str(REPO))


def processes() -> list[dict]:
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
                           "Where-Object { $_.Name -like 'python*' } | "
                           "Select-Object ProcessId,ParentProcessId,Name,CommandLine | ConvertTo-Json")],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    data = json.loads(out or "[]")
    return data if isinstance(data, list) else [data]


def app_page() -> Page:
    page = Page.find(APP_PORT, "index.html", 60)
    page.wait_for("!!window.__lecturehubReady", 60)
    return page


def wait_probe(page: Page) -> None:
    page.wait_for("(() => { const t = document.getElementById('health').innerText; "
                  "return t.includes('다시 점검') || t.includes('열 수 없음'); })()", 30)


def click(page: Page, selector: str) -> None:
    page.eval(f"document.querySelector({json.dumps(selector)}).click()")


def pick_course(page: Page, folder: str) -> None:
    click(page, "#courseBtn")
    page.wait_for("!!document.getElementById('menu')", 5)
    page.eval(f"document.querySelector('#menu .mi[data-v={json.dumps(folder)}]').click()")


def state(page: Page) -> dict:
    return page.eval("window.pywebview.api.state()")


def shoot_both(page: Page, name: str) -> None:
    for dark in (False, True):
        page.scheme(dark)
        time.sleep(0.4)
        path = page.screenshot(DOCS / f"{name}_{'dark' if dark else 'light'}.png")
        log("  ", path.name)
    page.scheme(False)


def stop_via_dialog(page: Page, shot: str | None = None) -> None:
    click(page, "#recBtn")
    page.wait_for("!!document.querySelector('.scrim .dialog')", 5)
    if shot:
        time.sleep(0.3)
        page.screenshot(DOCS / shot)
        log("  ", shot)
    click(page, ".scrim .danger")


# ------------------------------------------------------------------ mockup
def mockup_shots() -> None:
    profile = tempfile.mkdtemp(prefix="lh-edge-")
    edge = subprocess.Popen([str(EDGE), "--headless=new", f"--remote-debugging-port={EDGE_PORT}",
                             f"--user-data-dir={profile}", "--allow-file-access-from-files",
                             "--hide-scrollbars", f"--window-size={W},{H}", MOCKUP.as_uri()])
    try:
        page = Page.find(EDGE_PORT, "mockup_main.html", 30)
        page.viewport(W, H)
        # The mockup names Pretendard first; give it the same bundled font the app uses.
        page.eval("(() => { const s = document.createElement('style'); s.textContent = "
                  f"'@font-face{{font-family:\"Pretendard\";src:url(\"{FONT.as_uri()}\") format(\"woff2\");"
                  "font-weight:45 920}'; document.head.appendChild(s); return document.fonts.ready.then(() => 1); })()")
        page.eval("window.confirm = () => true; 1")
        time.sleep(0.5)
        shoot_both(page, "mockup_before")
        click(page, "#recBtn")
        time.sleep(3.2)
        page.eval("document.getElementById('starBtn').click(); 1")
        time.sleep(0.5)
        shoot_both(page, "mockup_recording")
        click(page, "#recBtn")
        time.sleep(0.5)
        shoot_both(page, "mockup_after")
        page.close()
    finally:
        edge.terminate()


# ------------------------------------------------------------------ app scenarios
def fake_config(scratch: Path) -> Path:
    config = scratch / "fake.toml"
    config.write_text("\n".join([
        "[recorder]", f"out_dir = '{scratch / 'rec'}'", 'device_name = "FakeSource"', 'mode = "mic"',
        r"timetable = 'C:\Users\JH\Documents\대학\26-2\시간표.csv'", "course_lead_minutes = 15",
        "quiet_dbfs = -50"]), encoding="utf-8")
    return config


def visual(scratch: Path) -> None:
    log("mockup:")
    mockup_shots()
    log("app (synthetic source, temporary output folder):")
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(fake_config(scratch)),
                      "LECTUREHUB_UI_SIZE": "1280x760"})
    try:
        page = app_page()
        page.viewport(W, H)
        pick_course(page, "수리학")
        wait_probe(page)
        time.sleep(0.3)
        shoot_both(page, "app_before")
        click(page, "#recBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'recording' && s.status.elapsed_ms > 3000)", 20)
        click(page, "#starBtn")
        time.sleep(1.0)
        shoot_both(page, "app_recording")
        click(page, "#miniBtn")
        mini = Page.find(APP_PORT, "mini.html", 20)
        time.sleep(1.0)
        mini.screenshot(DOCS / "app_mini_recording_light.png")
        mini.scheme(True)
        time.sleep(0.3)
        mini.screenshot(DOCS / "app_mini_recording_dark.png")
        mini.scheme(False)
        log("   app_mini_recording_light/dark.png")
        mini.eval("document.getElementById('bigBtn').click(); 1")
        mini.close()
        time.sleep(1.0)
        stop_via_dialog(page, "app_dialog_stop_light.png")
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'done')", 60)
        time.sleep(0.5)
        shoot_both(page, "app_after")
        page.close()
    finally:
        app.terminate()
    compose()


def compose() -> None:
    """Side-by-side sheets: mockup (left) vs app (right)."""
    from PIL import Image, ImageDraw

    for stage in ("before", "recording", "after"):
        for theme in ("light", "dark"):
            left, right = DOCS / f"mockup_{stage}_{theme}.png", DOCS / f"app_{stage}_{theme}.png"
            if not (left.exists() and right.exists()):
                continue
            a, b = Image.open(left).convert("RGB"), Image.open(right).convert("RGB")
            sheet = Image.new("RGB", (a.width + b.width + 24, max(a.height, b.height) + 40), (40, 36, 32))
            sheet.paste(a, (0, 40))
            sheet.paste(b, (a.width + 24, 40))
            draw = ImageDraw.Draw(sheet)
            draw.text((12, 12), f"MOCKUP  {stage} / {theme}", fill=(240, 235, 225))
            draw.text((a.width + 36, 12), f"APP  {stage} / {theme}", fill=(240, 235, 225))
            sheet.resize((sheet.width // 2, sheet.height // 2)).save(DOCS / f"compare_{stage}_{theme}.png")
    log("   compare_*.png")


def real() -> None:
    """20 s with the real microphone and the real settings file."""
    app = launch_app({})
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        log("probe:", page.eval("document.getElementById('health').innerText").replace("\n", " "))
        click(page, "#recBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'recording')", 20)
        t0 = time.monotonic()
        page.wait_for("window.pywebview.api.state().then(s => s.status.elapsed_ms >= 10000)", 20)
        click(page, "#starBtn")
        log("bookmark at ~10 s")
        page.wait_for("window.pywebview.api.state().then(s => s.status.elapsed_ms >= 20000)", 20)
        page.screenshot(DOCS / "real_recording_light.png")
        stop_via_dialog(page)
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'done')", 90)
        wall = time.monotonic() - t0
        time.sleep(0.5)
        page.screenshot(DOCS / "real_after_light.png")
        st = state(page)
        summary = st["summary"]
        log("summary line:", page.eval("document.getElementById('health').innerText").replace("\n", " "))
        folder = Path(summary["session_dir"])
        stop = json.loads((folder / "stop.json").read_text(encoding="utf-8"))
        marks = [json.loads(x) for x in (folder / "bookmarks.jsonl").read_text(encoding="utf-8").splitlines() if x]
        final = [json.loads(p.read_text(encoding="utf-8")) for p in folder.glob("finalize_*.json")]
        log(json.dumps({"session": folder.name, "wall_s": round(wall, 1), "stop": {k: stop[k] for k in (
            "cause", "certainty", "trigger", "total_ms", "dropped_samples", "partial")},
            "bookmarks": marks, "master": Path(final[0]["master"]).name if final else None,
            "duration_difference_ms": final[0]["duration_difference_ms"] if final else None,
            "summary": summary}, ensure_ascii=False, indent=1))
        page.close()
    finally:
        app.terminate()


def kill() -> None:
    app = launch_app({})
    try:
        page = app_page()
        wait_probe(page)
        click(page, "#recBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'recording' && s.status.elapsed_ms > 3000)", 20)
        folder = Path(state(page)["status"]["session_dir"])
        page.close()
        procs = processes()
        ui_ids = {app.pid} | {p["ProcessId"] for p in procs if p["ParentProcessId"] == app.pid}
        engine = [p for p in procs if "lecturehub.recorder.service" in (p.get("CommandLine") or "")
                  and "--probe" not in (p.get("CommandLine") or "")]
        if not engine or len(ui_ids) < 2:
            raise RuntimeError(f"process discovery failed: ui={ui_ids} engine={engine}")
        log("engine parents:", [p["ParentProcessId"] for p in engine])
        log("UI pids:", sorted(ui_ids), "engine pids:", [p["ProcessId"] for p in engine])
        before = json.loads((folder / "live.json").read_text(encoding="utf-8"))["elapsed_ms"]
        for pid in sorted(ui_ids, reverse=True):
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True, check=False)  # no /T: the UI only
        log(f"killed UI at elapsed {before} ms; waiting 8 s")
        time.sleep(8)
        alive = {p["ProcessId"] for p in processes()}
        after = json.loads((folder / "live.json").read_text(encoding="utf-8"))["elapsed_ms"]
        log("UI alive:", bool(ui_ids & alive), "| engine alive:", all(p["ProcessId"] in alive for p in engine),
            f"| elapsed {before} → {after} ms", "| stop.json:", (folder / "stop.json").exists())
    finally:
        if app.poll() is None:
            app.terminate()
    app = launch_app({})
    try:
        page = app_page()
        page.viewport(W, H)
        page.wait_for("window.pywebview.api.state().then(s => s.attached && s.phase === 'recording' && s.status.elapsed_ms > 0)", 20)
        time.sleep(1.0)
        page.screenshot(DOCS / "kill_reattached_light.png")
        log("reopened: re-attached", page.eval("document.getElementById('health').innerText").replace("\n", " "))
        stop_via_dialog(page)
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'done')", 90)
        stop = json.loads((folder / "stop.json").read_text(encoding="utf-8"))
        log(json.dumps({k: stop[k] for k in ("cause", "certainty", "trigger", "total_ms", "dropped_samples",
                                             "partial")}, ensure_ascii=False))
        log("finalized:", [p.name for p in folder.glob("master_*.m4a")])
        page.close()
    finally:
        app.terminate()


def lecture(scratch: Path) -> None:
    """S1: open an existing 26-2 lecture, read its transcript, play from a time, search and jump.

    Uses the real library read-only (no in-use change is written here) and a synthetic recorder.
    """
    lecture_id = os.environ.get("LH_VERIFY_LECTURE", "01M3M6C2B9X4A1SANYW1G46QMY")  # 9/22 수리학
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(fake_config(scratch)),
                      "LECTUREHUB_UI_SIZE": "1280x760"})
    try:
        page = app_page()
        page.viewport(W, H)
        page.wait_for("document.querySelectorAll('#lectureGroups [data-lecture]').length > 0", 30)
        wait_probe(page)
        shoot_both(page, "s1_library")
        click(page, f"#lectureGroups [data-lecture='{lecture_id}']")
        page.wait_for("document.querySelectorAll('#lvList .seg-row').length > 0", 30)
        time.sleep(0.5)
        log("title:", page.eval("document.getElementById('title').innerText + ' | ' + document.getElementById('lstate').innerText"))
        log("badges:", page.eval("document.getElementById('lvHead').innerText"))
        log("rows:", page.eval("document.querySelectorAll('#lvList .seg-row').length"),
            "| player:", page.eval("document.getElementById('player').className + ' ' + document.getElementById('playTime').innerText"))
        shoot_both(page, "s1_lecture")
        target = page.eval("+document.querySelectorAll('#lvList [data-seek]')[5].dataset.seek")
        page.eval("document.querySelectorAll('#lvList [data-seek]')[5].click(); 1")
        time.sleep(2.5)
        played = page.eval("(() => { const a = document.getElementById('audio'); "
                           "return {t: a.currentTime, paused: a.paused, ready: a.readyState, err: a.error && a.error.code}; })()")
        log(f"clicked {target} ms → audio", played)
        page.screenshot(DOCS / "s1_lecture_playing_light.png")
        page.eval("document.getElementById('audio').pause(); 1")
        click(page, "#searchBox")
        page.wait_for("!!document.getElementById('q')", 5)
        page.eval("(() => { const q = document.getElementById('q'); q.value = '베르누이'; "
                  "q.dispatchEvent(new Event('input')); return 1; })()")
        page.wait_for("document.querySelectorAll('#qr .r').length > 0", 15)
        time.sleep(0.3)
        page.screenshot(DOCS / "s1_search_light.png")
        log("search results:", page.eval("document.querySelectorAll('#qr .r').length"),
            "| first:", page.eval("document.querySelector('#qr .r .h').innerText"))
        page.eval("document.querySelector('#qr .r').click(); 1")
        page.wait_for("!!document.querySelector('#lvList .seg-row.playing')", 20)
        time.sleep(0.8)
        log("jumped to:", page.eval("document.getElementById('title').innerText"), "|",
            page.eval("document.querySelector('#lvList .seg-row.playing .t').innerText"),
            "| highlighted:", page.eval("!!document.querySelector('#lvList mark')"))
        shoot_both(page, "s1_search_jump")
        page.close()
    finally:
        app.terminate()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["visual", "real", "kill", "compose", "lecture"])
    parser.add_argument("--scratch", default=tempfile.mkdtemp(prefix="lh-ui-"))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    {"visual": lambda: visual(Path(args.scratch)), "real": real, "kill": kill, "compose": compose,
     "lecture": lambda: lecture(Path(args.scratch))}[args.scenario]()


if __name__ == "__main__":
    main()
