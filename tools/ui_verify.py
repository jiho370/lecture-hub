"""Verify the desktop app against the mockup and the recorder contract (dev tool).

  visual  mockup vs app screenshots at 1440x900 (before/recording/after × light/dark) → docs/ui/
  real    20 s real-microphone recording → ★ bookmark → stop → summary (real config)
  kill    force-kill the UI process while recording → engine keeps going → reopen → stop
  lecture / s2 / s3  S1 lecture view, S2 record→link→transcribe, S3 material pick and override
  imports  a recording made outside the app: drop on the window / received-files list → lecture (P-024)
  exam     the exam screen: dates, what was said in class, prep files, practice with wrong-only rounds (P-031)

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
# a worktree has no .venv of its own: LH_VERIFY_VENV names one, and the worktree's src goes first on the path
VENV = Path(os.environ.get("LH_VERIFY_VENV") or REPO / ".venv")
PYTHONW = VENV / "Scripts" / "pythonw.exe"
MOCKUP = Path(r"C:\dev\_plan\docs\lecture-hub\ui\mockup_main.html")
FONT = REPO / "src" / "lecturehub" / "ui" / "web" / "fonts" / "PretendardVariable.woff2"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
W, H = 1440, 900
APP_PORT, EDGE_PORT = 9223, 9333


def log(*args):
    print(*args, flush=True)


def launch_app(env_extra: dict) -> subprocess.Popen:
    env = {**os.environ, "LECTUREHUB_UI_CDP_PORT": str(APP_PORT), "PYTHONPATH": str(REPO / "src"), **env_extra}
    if env.get("LECTUREHUB_UI_FAKE_ENGINE"):  # a synthetic run never sends anything to Google
        env["LECTUREHUB_FAKE_GEMINI"] = "1"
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


def expand_courses(page: Page) -> None:
    """The sidebar is a course tree collapsed by default: open every course so lecture rows exist."""
    page.wait_for("document.querySelectorAll('#courseList [data-toggle]').length > 0", 30)
    for _ in range(40):
        if not page.eval("(() => { const c = document.querySelector('#courseList .item.crs:not(.open)'); "
                         "if (c) c.click(); return !!c; })()"):
            break
        time.sleep(0.1)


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
    """Synthetic recorder config. LH_VERIFY_ROOT points the app at another library root (e.g. a migrated copy
    of the real DB in a scratch folder, so a dev build never migrates the real DB)."""
    timetable = Path(os.environ.get("LH_VERIFY_ROOT", r"C:\Users\JH\Documents\대학\26-2")) / "시간표.csv"
    config = scratch / "fake.toml"
    config.write_text("\n".join([
        "[recorder]", f"out_dir = '{scratch / 'rec'}'", 'device_name = "FakeSource"', 'mode = "mic"',
        f"timetable = '{timetable}'", "course_lead_minutes = 15",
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
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_UI_MASK": "1"})  # real transcript hidden
    try:
        page = app_page()
        page.viewport(W, H)
        expand_courses(page)
        wait_probe(page)
        shoot_both(page, "s1_library")
        click(page, f"#courseList [data-lecture='{lecture_id}']")
        page.wait_for("document.querySelectorAll('#lvList .seg-row').length > 0", 30)
        time.sleep(0.5)
        log("title:", page.eval("document.getElementById('title').innerText + ' | ' + document.getElementById('lstate').innerText"))
        log("badges:", page.eval("document.getElementById('lvHead').innerText"))
        log("rows:", page.eval("document.querySelectorAll('#lvList .seg-row').length"),
            "| player:", page.eval("document.getElementById('player').className + ' ' + document.getElementById('playTime').innerText"))
        page.eval("document.querySelector('.seg[data-group=\"c\"] button[data-t=\"c-files\"]').click(); 1")
        shoot_both(page, "s1_lecture")
        target = page.eval("+document.querySelectorAll('#lvList [data-seek]')[5].dataset.seek")
        page.eval("document.querySelectorAll('#lvList [data-seek]')[5].click(); 1")
        time.sleep(2.5)
        played = page.eval("(() => { const a = document.getElementById('audio'); "
                           "return {t: a.currentTime, paused: a.paused, ready: a.readyState, err: a.error && a.error.code}; })()")
        log(f"clicked {target} ms → audio", played)
        page.screenshot(DOCS / "s1_lecture_playing_light.png")
        page.eval("document.getElementById('audio').pause(); 1")
        click(page, "#searchBtn")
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


def s2_root(scratch: Path) -> tuple[Path, Path]:
    """A synthetic semester: timetable with 수리학 now and 저수지 later today, consent for 수리학 only."""
    from datetime import datetime, timedelta

    root = scratch / "학기 (합성 S2)"
    (root / "_lecturehub").mkdir(parents=True, exist_ok=True)
    now = datetime.now().astimezone()
    day = "월화수목금토일"[now.weekday()]
    start, end = (now - timedelta(minutes=10)).strftime("%H:%M"), (now + timedelta(hours=2)).strftime("%H:%M")
    later_s, later_e = (now + timedelta(hours=3)).strftime("%H:%M"), (now + timedelta(hours=4)).strftime("%H:%M")
    if later_s < start:  # near midnight: keep 저수지 on the same day, before 수리학
        later_s, later_e = "00:00", "00:30"
    (root / "시간표.csv").write_text(
        "\ufeff폴더,과목,요일,시작,종료\n"
        f"수리학,수리학 및 실험(합성),{day},{start},{end}\n저수지,지역수자원(합성),{day},{later_s},{later_e}\n",
        encoding="utf-8")
    subprocess.run([str(VENV / "Scripts" / "python.exe"), "-m", "lecturehub", "index", str(root)],
                   check=True, capture_output=True,
                   env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(REPO / "src")})
    (root / "_lecturehub" / "synthetic_root").write_text("synthetic S2 verification library", encoding="utf-8")
    (root / "_lecturehub" / "consent.json").write_text(json.dumps({"gemini_transcribe": {"수리학": {
        "granted_at": 0, "granted_by": "verification_fixture", "authority": "confirmed_by_user",
        "notice": "synthetic S2 verification"}}}, ensure_ascii=False), encoding="utf-8")
    config = scratch / "s2.toml"
    config.write_text("\n".join([
        "[recorder]", f"out_dir = '{root / '_lecturehub' / 'recordings'}'", 'device_name = "FakeSource"',
        'mode = "mic"', f"timetable = '{root / '시간표.csv'}'", "course_lead_minutes = 15"]), encoding="utf-8")
    return root, config


def s2(scratch: Path) -> None:
    """S2: record → auto link → automatic (mock) Google transcription → shown on the lecture screen.

    Synthetic timetable, synthetic audio (FakeSource) and a mock Gemini transport: nothing is sent anywhere.
    """
    root, config = s2_root(scratch)
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_FAKE_GEMINI": "1",
                      "LECTUREHUB_RECORDER_CONFIG": str(config), "LECTUREHUB_UI_SIZE": "1280x760"})
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        for course, expect in (("수리학", "linked"), ("저수지", "pending")):
            pick_course(page, course)
            click(page, "#recBtn")
            page.wait_for("window.pywebview.api.state().then(s => s.phase === 'recording' && s.status.elapsed_ms > 6000)", 30)
            if course == "수리학":
                shoot_both(page, "s2_recording")
            stop_via_dialog(page)
            page.wait_for("window.pywebview.api.state().then(s => s.phase === 'done' && s.link && "
                          "['linked','pending','error'].includes(s.link.state) && "
                          "(s.link.master || '').startsWith(s.summary.session_dir))", 90)
            link = state(page)["link"]
            log(f"[{course}] link:", link["state"], "|", link.get("reason"))
            assert link["state"] == expect, link
            if expect == "pending":
                time.sleep(0.5)
                page.screenshot(DOCS / "s2_pending_light.png")
                page.eval("document.querySelector('[data-act=\"confirm-pending\"]').click(); 1")
                page.wait_for("!!document.getElementById('menu')", 5)
                time.sleep(0.3)
                page.screenshot(DOCS / "s2_pending_menu_light.png")
                page.eval("document.querySelector('#menu .mi[data-v=\"수리학\"]').click(); 1")
                page.wait_for("window.pywebview.api.state().then(s => s.link.state === 'linked')", 60)
                log(f"[{course}] confirmed →", state(page)["link"]["state"])
            page.wait_for("window.pywebview.api.state().then(s => s.transcription && ['done','qa_warning','failed'].includes(s.transcription.state))", 180)
            log(f"[{course}] transcription:", state(page)["transcription"]["state"], "auto:", state(page)["transcription"].get("auto"))
            page.wait_for("document.getElementById('lvList').offsetParent !== null && "
                          "document.querySelectorAll('#lvList .seg-row').length > 0 && "
                          "document.getElementById('lvHead').innerText.includes('Google') && "
                          "document.getElementById('title').innerText.includes('강')", 60)
            time.sleep(0.8)
            log(f"[{course}] lecture:", page.eval("document.getElementById('title').innerText + ' | ' + "
                                                 "document.getElementById('lstate').innerText + ' | ' + "
                                                 "document.getElementById('lvHead').innerText.replace(/\\n/g, ' ')"),
                "| rows:", page.eval("document.querySelectorAll('#lvList .seg-row').length"))
            shoot_both(page, f"s2_lecture_{'auto' if expect == 'linked' else 'confirmed'}")
        page.close()
    finally:
        app.terminate()
    listing = subprocess.run([str(REPO / ".venv" / "Scripts" / "python.exe"), "-m", "lecturehub", "status", "--root",
                              str(root)], capture_output=True, text=True, encoding="utf-8", check=False,
                             env={**os.environ, "PYTHONIOENCODING": "utf-8"}).stdout
    log("status:", listing.strip().splitlines()[-3:])


def s3_root(scratch: Path) -> tuple[Path, Path]:
    """A synthetic semester for the override flow: 수리학 slides (generated PDFs) and one earlier lecture."""
    import pymupdf

    root = scratch / "학기 (합성 S3)"
    folder = root / "수리학"
    folder.mkdir(parents=True, exist_ok=True)
    (root / "_lecturehub").mkdir(exist_ok=True)
    (root / "시간표.csv").write_text("﻿폴더,과목,요일,시작,종료\n수리학,수리학 및 실험(합성),화,10:00,11:50\n",
                                   encoding="utf-8")
    for week, topic, count in ((4, "Viscous flow", 20), (5, "Pipe friction", 24), (6, "Pipe system", 18)):
        document = pymupdf.open()
        for n in range(1, count + 1):
            page = document.new_page(width=960, height=540)
            page.insert_text((60, 90), f"Week {week} · {topic} (synthetic)", fontsize=34)
            page.insert_text((60, 150), f"page {n} / {count}", fontsize=22, color=(0.4, 0.4, 0.4))
            page.draw_rect(pymupdf.Rect(60, 190, 900, 480), color=(0.8, 0.78, 0.74), width=1.5, dashes="[6] 0")
        document.save(folder / f"Week {week} Hydraulics - {topic}.pdf")
        document.close()
    py = str(REPO / ".venv" / "Scripts" / "python.exe")
    subprocess.run([py, "-m", "lecturehub", "index", str(root)], check=True, capture_output=True,
                   env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    sys.path.insert(0, str(REPO / "src"))
    from contextlib import closing

    from lecturehub.core import db
    from lecturehub.core.paths import database_path

    with closing(db.connect(database_path(root))) as connection, connection:
        course = connection.execute("SELECT id FROM Course WHERE folder_name='수리학'").fetchone()[0]
        w4, w5 = (connection.execute("SELECT id FROM Material WHERE title LIKE ?", (f"Week {n} %",)).fetchone()[0]
                  for n in (4, 5))
        connection.execute("INSERT INTO Lecture VALUES ('LSYNTH0922', ?, '2026-09-22', 1, NULL, NULL)", (course,))
        for material, a, b in ((w4, 12, 20), (w5, 2, 5)):
            connection.execute("INSERT INTO MaterialMatch (lecture_id,material_id,page_from,page_to,confidence_class,"
                               "decided_by) VALUES ('LSYNTH0922',?,?,?,'medium','heuristic')", (material, a, b))
    (root / "_lecturehub" / "synthetic_root").write_text("synthetic S3 verification library", encoding="utf-8")
    config = scratch / "s3.toml"
    config.write_text("\n".join([
        "[recorder]", f"out_dir = '{root / '_lecturehub' / 'recordings'}'", 'device_name = "FakeSource"',
        'mode = "mic"', f"timetable = '{root / '시간표.csv'}'"]), encoding="utf-8")
    return root, config


def material_state(page: Page) -> str:
    return page.eval("['pickChip','pickNum','pickWhy','pickOpen'].map(i => document.getElementById(i).innerText).join(' | ')")


def s3(scratch: Path) -> None:
    """S3: this class's material picked with a reason; override is recorded and continued next time.

    Part 1 reads the real library (writes only page previews under _lecturehub/cache). Part 2 uses a
    synthetic library for the override, and opens one synthetic PDF in the default PDF program once.
    """
    now = os.environ.get("LH_VERIFY_NOW", "2026-09-29T09:40:00")
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(fake_config(scratch)),
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_UI_NOW": now,
                      "LECTUREHUB_UI_MASK": "1"})  # real slides/transcript hidden in screenshots
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        page.wait_for("!document.getElementById('pickViewer').hidden && !document.getElementById('pickImg').hidden", 60)
        time.sleep(0.5)
        log("[real] auto:", material_state(page))
        shoot_both(page, "s3_auto")
        click(page, "#pickMore")
        page.wait_for("!!document.getElementById('menu')", 5)
        time.sleep(0.3)
        page.screenshot(DOCS / "s3_menu_light.png")
        log("[real] menu:", page.eval("document.getElementById('menu').innerText.replace(/\\n/g, ' / ')"))
        page.eval("document.body.click(); 1")
        lecture_id = os.environ.get("LH_VERIFY_LECTURE", "01M3M6C2B9X4A1SANYW1G46QMY")  # 9/22 수리학
        expand_courses(page)
        click(page, f"#courseList [data-lecture='{lecture_id}']")
        page.wait_for("document.getElementById('pickChip').innerText.includes('회차') && "
                      "!document.getElementById('pickImg').hidden", 60)
        time.sleep(0.5)
        log("[real] lecture 9/22:", material_state(page))
        shoot_both(page, "s3_lecture")
        page.close()
    finally:
        app.terminate()
    time.sleep(1.5)

    _root, config = s3_root(scratch)
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_UI_NOW": now})
    try:
        page = app_page()
        page.viewport(W, H)
        page.wait_for("!document.getElementById('pickViewer').hidden && !document.getElementById('pickImg').hidden", 60)
        log("[synthetic] auto:", material_state(page))
        click(page, "#pickNext")
        page.wait_for("document.getElementById('pickNum').innerText.includes('7 /')", 10)
        log("[synthetic] turned:", material_state(page))
        click(page, "#pickMore")
        page.wait_for("!!document.getElementById('menu')", 5)
        page.eval("[...document.querySelectorAll('#menu .mi')].find(e => e.innerText.includes('Week 6')).click(); 1")
        page.wait_for("document.getElementById('pickChip').innerText.includes('내가 고른') && "
                      "!document.getElementById('pickImg').hidden && document.getElementById('pickNum').innerText.includes('Week 6')", 20)
        time.sleep(0.5)
        log("[synthetic] chosen:", material_state(page))
        shoot_both(page, "s3_user")
        course = page.eval("window.pywebview.api.material().then(r => r.class.course_id)")
        nxt = page.eval(f"window.pywebview.api.material({json.dumps(course)}, '2026-10-06').then(r => r.pick)")
        log("[synthetic] next week 10/6:", nxt["title"], nxt["page"], nxt["rule"], "|", nxt["reason"])
        if not os.environ.get("LH_VERIFY_NO_OPEN"):  # launches the real default PDF program once
            opened = page.eval("window.pywebview.api.open_material(document.getElementById('pickNum').title, 3)")
            log("[synthetic] open in default PDF program:", opened)
        page.close()
    finally:
        app.terminate()


def extras(scratch: Path) -> None:
    """Calendar (month + upcoming + a spoken-date candidate), recording pause, masked transcript — synthetic library."""
    root, config = s3_root(scratch)
    sys.path.insert(0, str(REPO / "src"))
    from contextlib import closing

    from lecturehub.core import db
    from lecturehub.core.paths import database_path
    from lecturehub.index import calendar_events as cal

    with closing(db.connect(database_path(root))) as connection, connection:
        course = connection.execute("SELECT id FROM Course WHERE folder_name='수리학'").fetchone()[0]
        cal.add(connection, kind="exam", title="중간고사(합성)", day="2026-10-20", course_id=course, start="10:00",
                note="범위: Week 1~7(합성)")
        cal.add(connection, kind="assignment", title="관수로 과제(합성)", day="2026-10-06", course_id=course,
                start="23:59", note="eTL 과제", source="etl", source_ref="synthetic-1")
        cal.add(connection, kind="personal", title="스터디(합성)", day="2026-10-02", start="19:00")
        lecture = connection.execute("SELECT id FROM Lecture LIMIT 1").fetchone()[0]
        connection.execute("INSERT INTO Transcript (id,lecture_id,media_id,engine,role,role_decided_by,status,"
                           "source_file,sha256) VALUES ('TSYNTH',?,NULL,'mai','timeline','policy','done','t','t')",
                           (lecture,))
        for seq, text in enumerate(["오늘은 관수로 마찰 손실을 봅니다(합성).",
                                    "퀴즈는 10월 13일에 봅니다. 범위는 Week 5까지(합성).",
                                    "다음 시간에는 관망 해석(합성)."]):
            connection.execute("INSERT INTO TranscriptSegment (transcript_id,seq,start_ms,text,chunk_index) "
                               "VALUES ('TSYNTH',?,?,?,0)", (seq, seq * 60000, text))
        cal.scan_transcripts(connection)
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_UI_NOW": "2026-09-29T12:10:00"})
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        page.wait_for("!document.getElementById('examChip').hidden", 20)
        log("exam chip:", page.eval("document.getElementById('examChip').innerText"))
        click(page, "#homeBtn")  # the start screen is the month calendar (the rail's 달력 duplicate is gone)
        page.wait_for("document.querySelectorAll('#homeGrid .day').length > 0", 20)
        click(page, "#homeNext")
        page.wait_for("document.getElementById('homeTitle').innerText.includes('10월')", 10)
        shoot_both(page, "home_month")
        page.eval("document.querySelector('#todo [data-cands]').click(); 1")
        page.wait_for("!!document.querySelector('.cal-side .cand')", 20)
        time.sleep(0.4)
        log("calendar:", page.eval("document.getElementById('calSide').innerText.slice(0, 300)"))
        shoot_both(page, "cal_month")
        page.eval("document.querySelector('.cal-head [data-c=\"add\"]').click(); 1")
        time.sleep(0.3)
        page.screenshot(DOCS / "cal_add_light.png")
        page.eval("document.querySelector('.cal-scrim').click(); 1")
        page.wait_for("!document.querySelector('.cal-scrim')", 5)
        pick_course(page, "수리학")
        click(page, "#recBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'recording' && s.status.elapsed_ms > 3000)", 20)
        click(page, "#pauseBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.status && s.status.paused)", 10)
        time.sleep(1.0)
        log("paused:", page.eval("document.getElementById('timer').innerText + ' | ' + document.getElementById('health').innerText"))
        shoot_both(page, "rec_paused")
        click(page, "#pauseBtn")
        page.wait_for("window.pywebview.api.state().then(s => s.status && !s.status.paused)", 10)
        stop_via_dialog(page)
        page.wait_for("window.pywebview.api.state().then(s => s.phase === 'done')", 60)
        summary = state(page)["summary"]
        log("summary:", {k: summary.get(k) for k in ("total_ms", "paused_ms", "partial")})
        expand_courses(page)
        click(page, "#courseList [data-lecture]")
        page.wait_for("!!document.querySelector('#lvList .mask-bar')", 20)
        time.sleep(0.4)
        shoot_both(page, "masked_lecture")
        page.close()
    finally:
        app.terminate()


def imports(scratch: Path) -> None:
    """P-024: a recording made outside the app — dropped on the window, or taken from the received-files list.

    Synthetic library, synthetic sine files in a scratch "카카오톡 받은 파일" folder, mock Gemini: nothing real is read
    or sent. The drop is a DevTools drag event carrying the file path (no screen control).
    """
    import hashlib
    from datetime import datetime, timedelta

    root, config = s2_root(scratch)
    inbox = scratch / "카카오톡 받은 파일"
    inbox.mkdir(exist_ok=True)
    started = datetime.now().astimezone() - timedelta(minutes=5)
    phone = inbox / f"음성 {started:%y%m%d_%H%M%S}.m4a"
    call = inbox / "통화 녹음 (합성).amr"
    for target, extra in ((phone, ["-t", "70", "-c:a", "aac"]),
                          (call, ["-t", "65", "-ar", "8000", "-ac", "1", "-c:a", "libopencore_amrnb"])):
        subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440",
                        *extra, str(target)], check=True)
    before = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in (phone, call)}
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_IMPORT_FOLDERS": str(inbox)})
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)

        def drag(kind: str, path: Path) -> None:
            page.send("Input.dispatchDragEvent", type=kind, x=700, y=420,
                      data={"items": [], "files": [str(path)], "dragOperationsMask": 1})

        rows = "document.querySelectorAll('#impList .irow').length === 1"
        drag("dragEnter", phone)
        drag("dragOver", phone)
        page.wait_for("!document.querySelector('.drop-veil').hidden", 5)
        time.sleep(0.3)
        page.screenshot(DOCS / "import_drop_veil_light.png")
        drag("drop", phone)
        try:
            page.wait_for(rows, 15)
            log("drop: the dropped file's full path reached the app")
        except TimeoutError:
            log("drop: NO PATH from the DevTools drag event — falling back to the received-files list:",
                page.eval("document.getElementById('toast').innerText"))
            if not page.eval("!!document.querySelector('.import-scrim')"):
                click(page, "#importBtn")
            page.wait_for("document.querySelectorAll('#impRecent [data-iadd]').length === 2", 15)
            page.eval("[...document.querySelectorAll('#impRecent [data-iadd]')].find(e => e.dataset.iadd === "
                      f"{json.dumps(str(phone))}).click(); 1")
            page.wait_for(rows, 15)
        page.wait_for("document.querySelectorAll('#impRecent .srow').length === 2", 15)
        filled = page.eval("(() => { const r = document.querySelector('#impList .irow'); return {"
                           "course: r.querySelector('[data-f=course]').value, date: r.querySelector('[data-f=date]').value,"
                           "time: r.querySelector('[data-f=time]').value, device: r.querySelector('[data-f=device]').value,"
                           "note: r.querySelector('.hform + .nsub').innerText, go: document.getElementById('impGo').innerText,"
                           "off: document.getElementById('impGo').disabled}; })()")
        log("pre-filled:", filled)
        assert filled["course"] == "수리학" and filled["date"] == f"{started:%Y-%m-%d}", filled
        assert filled["time"] == f"{started:%H:%M}" and not filled["off"] and "추정" in filled["note"], filled
        shoot_both(page, "import_ready")
        click(page, "#impGo")
        page.wait_for("!document.querySelector('.import-scrim') && "
                      "document.getElementById('title').innerText.includes('수리학')", 60)
        page.wait_for("document.getElementById('lvEngines').innerText.includes('가져온 녹음')", 30)
        page.wait_for("document.querySelectorAll('#lvList .seg-row').length > 0 && "
                      "document.getElementById('lvHead').innerText.includes('Google')", 180)  # mock transport
        time.sleep(0.8)
        log("lecture:", page.eval("document.getElementById('title').innerText + ' | ' + "
                                  "document.getElementById('lvEngines').innerText.split(String.fromCharCode(10)).join(' ')"))
        shoot_both(page, "import_lecture")
        # the second file: from the received-files list, another course by hand, a format that needs an MP3
        click(page, "#importBtn")
        page.wait_for("document.querySelectorAll('#impRecent .srow').length === 2", 15)
        log("received list:", page.eval("[...document.querySelectorAll('#impRecent .srow')].map(r => "
                                        "r.innerText.split(String.fromCharCode(10)).join(' ')).join(' / ')"))
        assert page.eval("document.querySelector('#impRecent .srow.discarded').innerText.includes('가져옴')")
        page.eval("document.querySelector('#impRecent [data-iadd]').click(); 1")
        page.wait_for(rows, 15)
        assert "MP3로 바꿔서 보관" in page.eval("document.querySelector('#impList .ihead').innerText")
        page.eval("(() => { const s = document.querySelector('#impList [data-f=course]'); s.value = '저수지'; "
                  "s.dispatchEvent(new Event('change', { bubbles: true })); return 1; })()")
        time.sleep(0.3)
        page.screenshot(DOCS / "import_convert_light.png")
        click(page, "#impGo")
        page.wait_for("!document.querySelector('.import-scrim') && "
                      "document.getElementById('title').innerText.includes('저수지')", 90)
        masters = page.eval("window.pywebview.api.sidebar().then(async s => { const out = []; for (const g of s.groups) "
                            "for (const it of g.items) { const L = (await window.pywebview.api.lecture(it.id)).lecture; "
                            "out.push([L.course, L.recordings.map(r => r.path.split(String.fromCharCode(92)).pop()), "
                            "L.transcripts.length]); } return out; })")
        log("lectures:", masters)
        assert any(c == "저수지" and paths and paths[0].endswith(".mp3") for c, paths, _n in masters), masters
        click(page, "#sessionsBtn")
        page.wait_for("document.querySelectorAll('#slist .srow').length >= 2", 15)
        log("녹음 정리:", page.eval("[...document.querySelectorAll('#slist .srow')].map(r => "
                                 "r.innerText.split(String.fromCharCode(10)).join(' ')).join(' / ')"))
        time.sleep(0.3)
        page.screenshot(DOCS / "import_sessions_light.png")
        page.close()
    finally:
        app.terminate()
    assert {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in (phone, call)} == before, "a source file changed"
    log("sources untouched:", [f.name for f in before])
    log("imports folder:", sorted(str(f.relative_to(root)) for f in (root / "_lecturehub" / "imports").rglob("*")
                                  if f.is_file()))


def notelink(scratch: Path) -> None:
    """An organized HTML note with a table of contents: "#section" links scroll inside the note.

    2026-10-01: the note is shown as srcdoc, whose base address is the app's own page, so such a link loaded the
    app itself inside the frame. Synthetic library and a synthetic note; nothing real is read.
    """
    root, config = s2_root(scratch)
    sys.path.insert(0, str(REPO / "src"))
    from contextlib import closing

    from lecturehub.core import db
    from lecturehub.core.paths import database_path

    note = root / "수리학" / "정리본 (합성).html"
    note.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(f'<h2 id="s{i}">{i}. 합성 절</h2>' + "<p>합성 문단</p>" * 40 for i in range(1, 6))
    note.write_text('<!doctype html><meta charset="utf-8"><title>합성 정리본</title><nav>'
                    + "".join(f'<a href="#s{i}">{i}절</a> ' for i in range(1, 6))
                    + '<a id="out" href="https://example.invalid/">바깥</a></nav>' + body, encoding="utf-8")
    with closing(db.connect(database_path(root))) as connection, connection:
        course = connection.execute("SELECT id FROM Course WHERE folder_name='수리학'").fetchone()[0]
        connection.execute("INSERT INTO Lecture (id, course_id, date, session_index, title, lecture_type) "
                           "VALUES ('LNOTE', ?, '2026-09-22', 1, NULL, NULL)", (course,))
        connection.execute(
            "INSERT INTO StudyArtifact (id, lecture_ids, path, kind, version, parent_version, build_script_path, mode, "
            "inputs, created_by, qa_status) VALUES ('ANOTE', '[\"LNOTE\"]', ?, 'note', 1, NULL, NULL, 'new', '{}', "
            "'verification', 'ok')", (str(note),))
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760"})
    frame = "document.getElementById('htmlFrame')"
    inside = (f"(() => {{ const w = {frame}.contentWindow; return {{href: w.location.href, y: Math.round(w.scrollY), "
              f"title: w.document.title, app: !!w.document.getElementById('recBtn')}}; }})()")
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        expand_courses(page)
        click(page, "#courseList [data-lecture='LNOTE']")
        page.wait_for(f"{frame}.contentDocument && {frame}.contentDocument.title === '합성 정리본'", 30)
        time.sleep(0.5)
        log("opened:", page.eval(inside))
        page.eval(f"{frame}.contentDocument.querySelector('a[href=\"#s4\"]').click(); 1")
        time.sleep(1.0)
        after = page.eval(inside)
        log("after the #s4 link:", after)
        assert after["href"] == "about:srcdoc" and after["title"] == "합성 정리본" and not after["app"], after
        assert after["y"] > 500, after
        page.screenshot(DOCS / "note_link_light.png")
        page.eval(f"{frame}.contentDocument.getElementById('out').click(); 1")
        time.sleep(0.8)
        out = page.eval(inside)
        log("after an outside link:", out, "| toast:", page.eval("document.getElementById('toast').innerText"))
        assert out["href"] == "about:srcdoc" and out["title"] == "합성 정리본", out
        # why it happened: inside srcdoc a "#…" address is the app's own page
        resolved = page.eval(f"new URL('#s4', {frame}.contentDocument.baseURI).href")
        log("'#s4' inside the note resolves to:", resolved.rsplit("/", 1)[-1])
        assert resolved.endswith("index.html#s4"), resolved
        # the frame left the note some other way (a script in the note, a form): it is put back, from the top
        page.eval(f"{frame}.contentWindow.location.href = '#s2'; 1")
        time.sleep(2.5)
        back = page.eval(inside)
        log("put back after leaving:", back)
        assert back["href"] == "about:srcdoc" and back["title"] == "합성 정리본" and back["y"] == 0, back
        page.close()
    finally:
        app.terminate()


def exam(scratch: Path) -> None:
    """The exam screen on a synthetic library: a confirmed quiz date, a date heard in class, one cue, one prep
    file and a bank of four questions. Answers one wrong, then does the wrong-only round."""
    from datetime import datetime, timedelta

    root, config = s2_root(scratch)
    sys.path.insert(0, str(REPO / "src"))
    from contextlib import closing

    from lecturehub.core import db
    from lecturehub.core.paths import database_path
    from lecturehub.index import calendar_events

    today = datetime.now().astimezone().date()
    notes = root / "수리학" / "정리본"
    notes.mkdir(parents=True, exist_ok=True)
    (notes / "수리학_중간고사_대비 (합성).html").write_text("<!doctype html><meta charset=utf-8><p>합성</p>", encoding="utf-8")
    bank = root / "_lecturehub" / "quiz" / "수리학" / "합성.json"
    bank.parent.mkdir(parents=True, exist_ok=True)
    bank.write_text(json.dumps({"version": 1, "course": "수리학", "bank": "중간고사 대비(합성)", "generator": "synthetic", "items": [
        {"type": "ox", "question": "정수압은 깊이에 비례한다(합성).", "answer": "O", "topic": "정수압", "explanation": "p = γh (합성)",
         "sources": ["합성 2강 p.3"]},
        {"type": "mcq", "question": "베르누이 식에 없는 항은(합성)?", "choices": ["압력수두", "속도수두", "위치수두", "온도수두"],
         "answer": "온도수두", "topic": "베르누이", "origin": "class_example"},
        {"type": "calc", "question": "γ = 9.81 kN/m³, h = 2 m일 때 압력은(합성)?", "answer": "19.62 kPa", "topic": "정수압",
         "explanation": "p = γh = 9.81 × 2 = 19.62 kPa"},
        {"type": "essay", "question": "동수경사선과 에너지경사선의 차이를 쓰시오(합성).", "answer": "속도수두만큼 차이(합성)",
         "topic": "베르누이", "origin": "textbook"}]}, ensure_ascii=False), encoding="utf-8")
    with closing(db.connect(database_path(root))) as connection, connection:
        course = connection.execute("SELECT id FROM Course WHERE folder_name='수리학'").fetchone()[0]
        calendar_events.add(connection, kind="quiz", title="퀴즈 1(합성)", day=(today + timedelta(days=5)).isoformat(),
                            course_id=course, start="16:15", note="범위: 1~3장(합성)")
        calendar_events.add(connection, kind="exam", title="시험 — 수업 중 언급(합성)", day=(today + timedelta(days=19)).isoformat(),
                            course_id=course, source="transcript", source_ref="synthetic#1", status="candidate",
                            date_text="합성")
        connection.execute("INSERT INTO Lecture (id, course_id, date, session_index, title, lecture_type) "
                           "VALUES ('LEXAM', ?, ?, 1, NULL, NULL)", (course, (today - timedelta(days=7)).isoformat()))
        connection.execute("INSERT INTO ExamCue (id, lecture_id, at_ms, kind, quote, context_before, context_after, material_page, "
                           "engines_agree, source, confidence_class, decided_by) VALUES ('CEXAM','LEXAM',754000,'exam_mention',"
                           "'이건 그릴 수 있어야 합니다(합성)','','',NULL,1,'synthetic','low','rule')")
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760"})
    text = "document.querySelector('.exam-panel').innerText"
    stat = "[...document.querySelectorAll('.exstat b')].map((b) => +b.innerText)"
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        chip = page.eval("document.getElementById('examChip').innerText")
        log("top chip:", chip)
        assert "D-5" in chip, chip
        click(page, "#examBtn")
        page.wait_for("!!document.querySelector('.exam-panel .exstat')", 30)
        shown = page.eval(text)
        for needle in ("퀴즈 1(합성)", "D-5", "16:15", "범위: 1~3장(합성)", "수업 중 들린 날짜", "수리학_중간고사_대비 (합성)",
                       "이건 그릴 수 있어야 합니다(합성)", "12:34", "저수지", "일정 미정"):
            assert needle in shown, (needle, shown)
        assert page.eval(stat) == [4, 4, 0, 0], page.eval(stat)
        page.screenshot(DOCS / "exam_board_light.png")
        click(page, ".exam-panel [data-quiz='mix']")
        page.wait_for("!!document.querySelector('.quiz .qtext')", 10)
        seen = []
        for _ in range(4):
            question = page.eval("document.querySelector('.quiz .qtext').innerText")
            seen.append(question)
            if "정수압은" in question:      # OX: answered wrong on purpose
                click(page, ".quiz [data-ox='X']")
                page.wait_for("!!document.querySelector('.qans.wrong')", 10)
                assert "p = γh (합성)" in page.eval(text) and "합성 2강 p.3" in page.eval(text)
                page.screenshot(DOCS / "exam_quiz_wrong_light.png")
            elif "베르누이 식에" in question:  # multiple choice: right
                assert "수업 예제" in page.eval(text)
                page.eval("[...document.querySelectorAll('.quiz [data-pick]')].find((b) => b.innerText.includes('온도수두')).click()")
                page.wait_for("!!document.querySelector('.qans.right')", 10)
            else:                            # shown the answer, marked by the user
                assert not page.eval("!!document.querySelector('.qans')")
                page.eval("document.getElementById('qInput').value = '합성 답'; 1")
                click(page, ".quiz [data-show]")
                page.wait_for("!!document.querySelector('.qans')", 10)
                click(page, ".quiz [data-mark='1']")
                page.wait_for("!!document.querySelector('.qans.right')", 10)
            click(page, ".quiz [data-next]")
            time.sleep(0.3)
        assert len(set(seen)) == 4, seen
        done = page.eval(text)
        log("round 1:", done.splitlines()[-4:])
        assert "4문제 중 3문제 맞았습니다" in done, done
        click(page, ".quiz [data-quiz='wrong']")  # only the one that went wrong comes back
        page.wait_for("!!document.querySelector('.quiz .qtext')", 10)
        again = page.eval(text)
        assert "1 / 1" in again and "정수압은" in again and "지난번에 틀림" in again, again
        click(page, ".quiz [data-ox='O']")
        page.wait_for("!!document.querySelector('.qans.right')", 10)
        click(page, ".quiz [data-next]")
        time.sleep(0.3)
        click(page, ".quiz [data-back]")
        page.wait_for("!!document.querySelector('.exam-panel .exstat')", 10)
        log("after both rounds (전체, 안 푼 것, 틀린 것, 익힌 것):", page.eval(stat))
        assert page.eval(stat) == [4, 0, 1, 3], page.eval(stat)  # right once after a mistake: still to be reviewed
        shoot_both(page, "exam_board_after")
        # the cue leads to its lecture
        click(page, ".exam-panel .exrow.cue")
        page.wait_for("!document.querySelector('.exam-panel')", 10)
        time.sleep(0.5)
        log("after the cue:", page.eval("({view: !!document.querySelector('#title').innerText, title: document.querySelector('#title').innerText})"))
        page.close()
    finally:
        app.terminate()
    with closing(db.connect(database_path(root))) as connection:
        attempts = connection.execute("SELECT correct, review_state FROM QuizAttempt ORDER BY at, rowid").fetchall()
        log("attempts:", [tuple(a) for a in attempts])
        assert len(attempts) == 5 and [tuple(a) for a in attempts].count((0, "wrong")) == 1
        assert tuple(attempts[-1]) == (1, "reviewing")


def notices(scratch: Path) -> None:
    """Schedule notices heard in class (2026-10-30): a banner from the inbox, and a confirmed closure today marks
    the class 휴강 on the home list. Synthetic library; the AI reading is the mock (LECTUREHUB_FAKE_GEMINI)."""
    from datetime import datetime, timedelta

    root, config = s2_root(scratch)
    sys.path.insert(0, str(REPO / "src"))
    from contextlib import closing

    from lecturehub.core import db
    from lecturehub.core.paths import database_path
    from lecturehub.index import calendar_events

    today = datetime.now().astimezone().date()
    soon = today + timedelta(days=4)
    with closing(db.connect(database_path(root))) as connection, connection:
        course = connection.execute("SELECT id FROM Course WHERE folder_name='수리학'").fetchone()[0]
        calendar_events.add(connection, kind="closure", title="휴강(합성)", day=today.isoformat(), course_id=course)
        event = calendar_events.add(connection, kind="closure", title="학회로 휴강, 11월에 다시 수업(합성)",
                                    day=soon.isoformat(), course_id=course, source="transcript",
                                    source_ref="ai:LSYN:closure:x", status="candidate", date_text="그 주 금요일")
    inbox = root / "_lecturehub" / "notices" / "inbox.json"
    inbox.parent.mkdir(parents=True, exist_ok=True)
    inbox.write_text(json.dumps([{
        "key": "ai:LSYN:closure:x", "event_id": event, "course": "수리학", "course_id": course, "lecture_id": "LSYN",
        "lecture_date": (today - timedelta(days=14)).isoformat(), "kind": "closure", "kind_label": "휴강",
        "date": soon.isoformat(), "date_precision": "day", "date_text": "그 주 금요일",
        "date_reasoning": "시험 주 금요일(합성)", "summary": "학회로 휴강, 11월에 다시 수업(합성)", "certainty": "medium",
        "certainty_label": "중간", "stt_note": "'학기'는 맥락상 '학회'로 추정(합성)", "speaker": "professor",
        "quote": "그 주 금요일도 제가 학기가 있어서(합성)", "engine": "MAI", "at_ms": 61000, "engines": ["Google", "MAI"],
        "model": "fake", "found_at": 1, "seen": False}], ensure_ascii=False), encoding="utf-8")
    app = launch_app({"LECTUREHUB_UI_FAKE_ENGINE": "1", "LECTUREHUB_RECORDER_CONFIG": str(config),
                      "LECTUREHUB_UI_SIZE": "1280x760", "LECTUREHUB_UI_MASK": "0"})
    try:
        page = app_page()
        page.viewport(W, H)
        wait_probe(page)
        page.wait_for("!document.getElementById('noticeBar').hidden", 30)
        shown = page.eval("document.getElementById('noticeBar').innerText")
        for needle in ("수업 중 공지 1건", "수리학", "휴강", "확신도 중간", "학회로 휴강", "그 주 금요일도 제가 학기가 있어서",
                       "1분경", "날짜 근거", "잘못 들렸을 수 있음", "달력에서 확정"):
            assert needle in shown, (needle, shown)
        page.wait_for("document.getElementById('todo').innerText.includes('휴강')", 30)
        log("todo:", page.eval("document.getElementById('todo').innerText").replace(chr(10), " | ")[:200])
        shoot_both(page, "notices_banner")
        click(page, "#noticeBar [data-nb-seen]")
        page.wait_for("document.getElementById('noticeBar').hidden", 10)
        assert json.loads(inbox.read_text(encoding="utf-8"))[0]["seen"] is True
        log("banner gone after 확인함; inbox marked seen")
    finally:
        app.terminate()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["visual", "real", "kill", "compose", "lecture", "s2", "s3", "extras", "imports", "notelink", "exam", "notices"])
    parser.add_argument("--scratch", default=tempfile.mkdtemp(prefix="lh-ui-"))
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    DOCS.mkdir(parents=True, exist_ok=True)
    {"visual": lambda: visual(Path(args.scratch)), "real": real, "kill": kill, "compose": compose,
     "lecture": lambda: lecture(Path(args.scratch)), "s2": lambda: s2(Path(args.scratch)),
     "s3": lambda: s3(Path(args.scratch)), "extras": lambda: extras(Path(args.scratch)),
     "imports": lambda: imports(Path(args.scratch)), "notelink": lambda: notelink(Path(args.scratch)),
     "exam": lambda: exam(Path(args.scratch)), "notices": lambda: notices(Path(args.scratch))}[args.scenario]()


if __name__ == "__main__":
    main()
