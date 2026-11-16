"""The main window's Content-Security-Policy against a real browser engine (release review 2026-11-16).

The app's window is WebView2, the same engine as Edge. A window that was never shown does not load sound at all, so
the build's hidden-window walk cannot show that the policy lets a recording play; a windowless Edge page counts as
visible and can. Three pages with the same <audio> from the app's media server (another loopback port):

- no policy: the sound must load (otherwise this machine cannot run the test: skipped, with the reason),
- the app's policy, taken from index.html: the sound must load and nothing may be reported as blocked,
- the app's policy with ``media-src 'self'`` only: the sound must be blocked AND reported, which shows that a block
  would not go unnoticed in the case above.
"""
from __future__ import annotations

import functools
import http.server
import json
import math
import os
import re
import struct
import subprocess
import sys
import threading
import wave
from pathlib import Path

import pytest

from lecturehub.ui.app import WEB
from lecturehub.ui.media_server import MediaServer

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="the app's window engine is Windows-only")

PAGE_JS = """
var out = {blocked: [], events: []};
function show() { document.getElementById('out').textContent = JSON.stringify(out); }
document.addEventListener('securitypolicyviolation', function (e) {
  out.blocked.push(e.violatedDirective + ' ' + e.blockedURI); show();
});
window.addEventListener('DOMContentLoaded', function () {
  var a = document.getElementById('a'), i = document.getElementById('i');
  ['loadedmetadata', 'error'].forEach(function (n) {
    a.addEventListener(n, function () { out.events.push(n); out.ready = a.readyState; show(); });
  });
  i.addEventListener('load', function () { out.image = i.naturalWidth; show(); });
  i.addEventListener('error', function () { out.image = 0; show(); });
  out.visible = document.visibilityState; show();
});
"""


def _edge() -> str | None:
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        path = Path(base or "") / "Microsoft" / "Edge" / "Application" / "msedge.exe"
        if base and path.is_file():
            return str(path)
    return None


def _policy() -> str:
    found = re.search(r'<meta http-equiv="Content-Security-Policy" content="[^"]+">',
                      (WEB / "index.html").read_text(encoding="utf-8"))
    assert found, "index.html has no Content-Security-Policy"
    return found.group(0)


def _tone(path: Path) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(n / 3.0))) for n in range(8000)))


def _dot(path: Path) -> None:  # a 1x1 GIF
    path.write_bytes(bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b"))


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def _open(edge: str, profile: Path, url: str) -> dict:
    done = subprocess.run(
        [edge, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
         f"--user-data-dir={profile}", "--virtual-time-budget=8000", "--dump-dom", url],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False)
    found = re.search(r'<pre id="out">(.*?)</pre>', done.stdout, re.S)
    try:
        return json.loads(found.group(1).replace("&quot;", '"').replace("&amp;", "&")) if found else {}
    except ValueError:
        return {}


def test_the_window_policy_lets_recordings_and_pictures_load_from_the_media_server(tmp_path):
    edge = _edge()
    if not edge:
        pytest.skip("Edge is not installed: the policy cannot be tried against the engine here")
    tone, dot = tmp_path / "tone.wav", tmp_path / "dot.gif"
    _tone(tone)
    _dot(dot)
    media = MediaServer()
    policy = _policy()
    allowed = "media-src 'self' file: blob: http://127.0.0.1:*"
    assert allowed in policy  # the control below is made by narrowing exactly this
    site = tmp_path / "site"
    site.mkdir()
    (site / "page.js").write_text(PAGE_JS, encoding="utf-8")
    for name, meta in (("none", ""), ("app", policy), ("narrow", policy.replace(allowed, "media-src 'self'"))):
        (site / f"{name}.html").write_text(
            f'<!doctype html><html><head><meta charset="utf-8">{meta}<script src="page.js"></script></head><body>'
            f'<audio id="a" preload="metadata" src="{media.url_for(tone)}"></audio>'
            f'<img id="i" src="{media.url_for(dot)}"><pre id="out"></pre></body></html>', encoding="utf-8")
    pages = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(site)))
    threading.Thread(target=pages.serve_forever, daemon=True).start()
    try:
        origin = f"http://127.0.0.1:{pages.server_address[1]}"  # like the app: a loopback page, media on another port
        seen = {name: _open(edge, tmp_path / "profile", f"{origin}/{name}.html") for name in ("none", "app", "narrow")}
    finally:
        pages.shutdown()
        media.close()
    if "loadedmetadata" not in seen["none"].get("events", []):
        pytest.skip(f"windowless Edge did not load sound even without a policy on this machine: {seen['none']}")
    assert seen["app"].get("events") == ["loadedmetadata"] and seen["app"]["blocked"] == [], seen["app"]
    assert seen["app"].get("image") == 1, seen["app"]
    assert seen["narrow"].get("events") == ["error"], seen["narrow"]
    assert any(line.startswith("media-src ") for line in seen["narrow"]["blocked"]), seen["narrow"]
