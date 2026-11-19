"""MAI playground through Aside, without Claude (사용자 요청 2026-11-06: "앱 MAI 버튼도 Aside로 돌게 바꿔줘").

The app's [MAI 실행] used to open a Claude Code console that drove the user's Chrome (mai-transcribe skill). Here the app
itself runs ``aside repl`` (Playwright-style JS, no AI, no cost) once per chunk — the same runner as the 그스룸 booking and
the 클로바노트 fetch (``booking/aside_cli``, import only). Aside tabs stay visible, so the minimized-window failure of the
Chrome path (L-004, L-005, L-013) does not happen. Measured by hand on 2026-11-06 (L-016): 5 chunks, 0 refusals,
21.8–29.2 s each.

Aside's ``fs``/``setInputFiles`` refuse files outside its session folder, so each chunk is served once from 127.0.0.1 on a
random port and path (that one file, GET only) and the script copies it into its session folder before attaching it.

Kept from the skill (§8.6): only manifest chunks are uploaded; consent must already be the user's (``confirmed_by_user``
or ``once_for_this_recording``); the send button is pressed only when the file chip and "Submit audio" are both there
(else the slot is the microphone); Verbatim only; results are saved unchanged under ``expected_results`` names in the
job's ``inbox`` (an existing file is never replaced); a refusal is recorded (``provider_rejection``), retried once after
60 s, and two in a row stop the run; 20 s between chunks. Login: when the page shows "Log in", the script clicks it and
then the one saved account on the Microsoft account picker — clicks only, never typing (user 2026-11-06: "메뉴버튼 누르고
로그인버튼 누르고 계정 누르고 기다리면 로그인되는데"). A password field, several accounts or any other page stops the
run with ``login_required``. Completion is decided by ``import_results`` from the files (AGENT-003).
"""
from __future__ import annotations

import json
import secrets
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

from .consent import CONFIRMED
from .job import Deps, Job, _now_ms
from .mai import import_results, result_name
from .store import ensure_inside

TIMEOUT_S = 150          # aside repl stops a run at 120 s
GAP_S = 20               # between chunks (back-to-back sends seemed to draw refusals, skill §3-5)
REFUSED_WAIT_S = 60      # a refusal is retried once after this (2026-09-29: every retry after 60 s worked)
SOURCE = Path(__file__).resolve().parent / "assets" / "mai_aside.js"
ACCEPTED_AUTHORITY = (CONFIRMED, "once_for_this_recording")
# signin: the session lapsed while the account still looked signed in (L-017) — the next run logs in again first.
# not_ready: the page had not drawn its Verbatim box yet (L-027).
RETRY_ONCE = ("couldnt_read", "submit_check", "timeout", "empty", "signin", "not_ready")
LOGIN_MESSAGE = ("Aside에서 MAI 로그인 필요 — Aside 창에서 playground.microsoft.ai에 로그인한 뒤 [다시]를 누르세요"
                 "(저장된 계정 클릭만으로 안 되는 경우)")


def build(name: str, fetch_url: str) -> str:
    """One REPL line (the REPL runs each line on its own), then ``exit``."""
    lines = [ln.strip() for ln in SOURCE.read_text(encoding="utf-8").splitlines()]
    body = " ".join(ln for ln in lines if ln and not ln.startswith("//"))
    return body.replace("__NAME__", json.dumps(name, ensure_ascii=False)).replace("__FETCH__", json.dumps(fetch_url)) + "\nexit\n"


@contextmanager
def serve(path: Path) -> Iterator[str]:
    """Serve this one file on 127.0.0.1 (random port, random path, GET only) while the browser script runs."""
    data = Path(path).read_bytes()
    route = f"/{secrets.token_urlsafe(16)}/{quote(Path(path).name)}"

    class OneFile(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - http.server naming
            if self.path != route:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # keep the console quiet
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), OneFile)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}{route}"
    finally:
        server.shutdown()
        server.server_close()


def _send(path: Path, *, execute: Callable | None, exe: str | None, stop) -> dict:
    """One chunk through one browser run → the script's RESULT (or an error dict)."""
    from lecturehub.booking import aside_cli

    with serve(path) as url:
        script = build(path.name, url)
        out = execute(script) if execute is not None else aside_cli.execute([exe, "repl"], script, timeout=TIMEOUT_S, stop=stop)
    if isinstance(out, dict):
        return out
    stdout = out[0] if isinstance(out, tuple) else out
    result = aside_cli.parse_output(stdout)
    if not result.get("ok") and "finish starting" in str(result.get("error", "")).lower():
        result["err"] = "starting"  # Aside was still opening: nothing was sent yet
    return result


def _save(path: Path, text: str) -> bool:
    """The result exactly as the page showed it; an existing file is kept (never replaced)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with path.open("x", encoding="utf-8", newline="\n") as out:
            out.write(text)
    except FileExistsError:
        return False
    return True


def pending(job: Job) -> list[tuple[dict, int]]:
    inbox = job.dir / "inbox"
    return [(entry, run) for entry in job.state["chunks"] for run in range(1, int(job.state["runs"]) + 1)
            if str(run) not in entry.get("results", {}) and not (inbox / result_name(job, entry["index"], run)).is_file()]


def run(job: Job, deps: Deps, *, execute: Callable | None = None, stop=None,
        sleep: Callable[[float], None] = time.sleep, say: Callable[[str], None] | None = None) -> dict:
    """Upload every chunk × run still missing, save the results in the inbox, then import them.

    Safe to run again: chunks with a result (imported or in the inbox) are skipped. ``execute`` stands in for the
    browser in tests (script → stdout or error dict)."""
    from lecturehub.booking import aside_cli

    say = say or (lambda text: None)
    consent = job.state.get("consent") or {}
    if consent.get("authority") not in ACCEPTED_AUTHORITY:
        raise PermissionError("이 작업의 동의가 사용자 동의가 아니라 MAI에 올리지 않습니다.")
    exe = None
    if execute is None:
        exe = aside_cli.find_aside()
        if not exe:
            return _stop(job, deps, None, "Aside CLI(aside.exe)를 찾지 못했습니다. Aside 설정 > Developers에서 설치하세요")
    todo = pending(job)
    if job.state.get("state") == "failed":  # [다시]/CLI on a stopped run picks up where it stopped
        job.state["state"] = "waiting_agent"
    for entry in job.state["chunks"]:
        entry.pop("error", None)
    job.state["uploader"] = {"via": "aside", "started_at": _now_ms(deps), "total": len(todo), "done": 0}
    job.event("mai_aside_started", _now_ms(deps), pending=len(todo))
    job.save()
    limit = int(job.state["preset"].get("max_file_bytes") or 0)
    inbox = ensure_inside(job.dir / "inbox", job.root)
    for number, (entry, run_no) in enumerate(todo):
        label = f"조각 {entry['index'] + 1}"
        if stop is not None and stop.is_set():
            return _stop(job, deps, entry, "사용자가 중지했습니다")
        path = Path(entry["path"])
        if not path.is_file() or (limit and path.stat().st_size > limit):
            return _stop(job, deps, entry, f"{label} 파일이 없거나 한도({limit} B)를 넘습니다")
        if number:
            sleep(GAP_S)
        refused = tries = 0
        while True:
            tries += 1
            say(f"{label}/{len(job.state['chunks'])} 올리는 중")
            result = _send(path, execute=execute, exe=exe, stop=stop)
            if result.get("logged_in") == "clicked":
                job.event("mai_aside_login", _now_ms(deps), how="saved_account_click")
            if result.get("ok") and result.get("text"):
                name = result_name(job, entry["index"], run_no)
                _save(inbox / name, result["text"])
                job.event("mai_aside_result", _now_ms(deps), chunk=entry["index"], run=run_no,
                          seconds=result.get("secs"), blocks=result.get("blocks"))
                say(f"{label} 받음: {result.get('blocks')}블록, {result.get('secs')}초")
                break
            err = result.get("err")
            if err == "refused":
                refused += 1
                job.event("provider_rejection", _now_ms(deps), chunk=entry["index"], message="service refused this request",
                          via="aside")
                job.save()
                if refused >= 2:
                    return _stop(job, deps, entry, f"{label}: MAI가 두 번 연속 거절했습니다(잠시 뒤 [다시])")
                say(f"{label} 거절됨 — {REFUSED_WAIT_S}초 뒤 한 번 더")
                sleep(REFUSED_WAIT_S)
                continue
            if (err in RETRY_ONCE or err == "starting") and tries < 2 and not (stop is not None and stop.is_set()):
                sleep(5)
                continue
            if result.get("login_required") or err == "signin":
                return _stop(job, deps, entry, LOGIN_MESSAGE, login_required=True)
            return _stop(job, deps, entry, f"{label}: {result.get('error') or err or '알 수 없는 오류'}")
        job.state["uploader"]["done"] = number + 1
        job.save()
    imported = import_results(job, deps)
    job.state["uploader"]["finished_at"] = _now_ms(deps)
    job.save()
    return {"ok": True, "job_id": job.id, "sent": len(todo), **imported}


def _stop(job: Job, deps: Deps, entry: dict | None, message: str, *, login_required: bool = False) -> dict:
    """Keep what came back (import it), then mark the job failed with the reason so [다시] can start it again."""
    imported = import_results(job, deps) if job.state.get("chunks") else {"imported": 0}
    if job.state.get("state") not in ("done", "qa_warning"):
        job.state["state"] = "failed"
        if entry is not None:
            entry["error"] = message
    job.state.setdefault("uploader", {"via": "aside"}).update(error=message, login_required=login_required,
                                                              finished_at=_now_ms(deps))
    job.event("mai_aside_stopped", _now_ms(deps), message=message[:200])
    job.save()
    return {"ok": False, "job_id": job.id, "error": message, "login_required": login_required,
            "imported": imported.get("imported", 0), "state": job.state.get("state")}
