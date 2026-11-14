"""Track C: the app uploads MAI chunks through Aside itself (MAI-ASIDE-001~006, user request 2026-11-06).

Synthetic chunks and text only; no browser runs (``execute`` stands in for ``aside repl``) and nothing leaves the PC.
"""
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from lecturehub.transcription import mai, mai_aside, usage
from lecturehub.transcription.job import Job

from test_mai import deps, make_job, result_text, semester  # noqa: F401 - pytest fixture


def no_sleep(seconds):
    no_sleep.calls.append(seconds)


def browser(answers, seen):
    """Fake ``aside repl``: fetches the served chunk like the script does, then answers with the next result."""
    def execute(script):
        name = json.loads(re.search(r"const maName = (\"[^\"]*\");", script).group(1))
        url = json.loads(re.search(r"await fetch\((\"[^\"]+\")\)", script).group(1))
        data = urllib.request.urlopen(url, timeout=5).read()
        seen.append({"name": name, "url": url, "bytes": data})
        answer = answers.pop(0)
        return ("✔︎ Opened a new tab\nRESULT: " + json.dumps(answer, ensure_ascii=False) + "\n", "", 0)
    return execute


def ok(minutes=((0, 0), (10, 0))):
    return {"ok": True, "secs": 24.5, "blocks": len(minutes), "text": result_text(list(minutes))}


@pytest.fixture(autouse=True)
def _reset_sleep():
    no_sleep.calls = []


def test_MAI_ASIDE_001_each_chunk_once_saved_unchanged_then_imported(semester):  # noqa: F811
    """AGENT-003: the app decides completion from the saved files; the served URL gives only that chunk."""
    root, source = semester
    job = make_job(root, source, runs=1)
    seen = []
    answers = [ok(), ok(((0, 5), (12, 0))), ok(((0, 0), (16, 40)))]
    texts = [a["text"] for a in answers]
    chunk_bytes = [Path(entry["path"]).read_bytes() for entry in job.state["chunks"]]
    result = mai_aside.run(job, deps(), execute=browser(answers, seen), sleep=no_sleep)
    assert result["ok"] and result["state"] == "done" and result["sent"] == 3
    assert [s["name"] for s in seen] == ["chunk_01.mp3", "chunk_02.mp3", "chunk_03.mp3"]
    for s, data in zip(seen, chunk_bytes):  # (the chunk files are pruned once every run is in, 2026-11-09)
        assert s["url"].startswith("http://127.0.0.1:") and s["bytes"] == data
    inbox = job.dir / "inbox"
    for index, text in enumerate(texts):  # the page's text, byte for byte
        assert (inbox / mai.result_name(job, index, 1)).read_text(encoding="utf-8") == text
    assert job.state["outputs"] and job.state["uploader"]["done"] == 3
    assert no_sleep.calls == [mai_aside.GAP_S, mai_aside.GAP_S]  # 20 s between chunks, none before the first
    again = mai_aside.run(Job(job.dir, root), deps(), execute=browser([], seen), sleep=no_sleep)
    assert again["ok"] and again["sent"] == 0 and len(seen) == 3  # nothing sent twice


def test_MAI_ASIDE_001_served_url_refuses_other_paths(tmp_path):
    chunk = tmp_path / "chunk_01.mp3"
    chunk.write_bytes(b"ID3 synthetic")
    (tmp_path / "secret.txt").write_text("x", encoding="utf-8")
    with mai_aside.serve(chunk) as url:
        assert urllib.request.urlopen(url, timeout=5).read() == b"ID3 synthetic"
        base = url.rsplit("/", 2)[0]
        for wrong in (base + "/chunk_01.mp3", base + "/secret.txt", url.rsplit("/", 1)[0] + "/secret.txt"):
            with pytest.raises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(wrong, timeout=5)
            assert err.value.code == 404


def test_MAI_ASIDE_002_refusal_is_recorded_retried_once_and_two_stop(semester):  # noqa: F811
    """§8.6a: every refusal is recorded; one retry after 60 s; two in a row stop; [다시] sends only what is missing."""
    root, source = semester
    job = make_job(root, source, runs=1)
    seen = []
    refused = {"ok": False, "err": "refused", "error": "MAI가 요청을 거절했습니다"}
    result = mai_aside.run(job, deps(), execute=browser([ok(), refused, ok(), ok()], seen), sleep=no_sleep)
    assert result["ok"] and mai_aside.REFUSED_WAIT_S in no_sleep.calls
    assert sum(e["type"] == "provider_rejection" for e in job.state["events"]) == 1

    other = semester[0] / "녹음본" / "그지계" / "26.10.5 그지계.m4a"
    other.write_bytes(b"other synthetic audio")
    job = make_job(root, other, runs=1)
    stopped = mai_aside.run(job, deps(), execute=browser([ok(), refused, refused], seen), sleep=no_sleep)
    assert not stopped["ok"] and "두 번 연속 거절" in stopped["error"] and job.state["state"] == "failed"
    assert job.state["chunks"][0].get("results") and job.state["chunks"][1]["error"]
    assert usage.job_summary(job.state)["error"] == job.state["chunks"][1]["error"]
    sent_before = len(seen)
    resumed = mai_aside.run(Job(job.dir, root), deps(), execute=browser([ok(), ok()], seen), sleep=no_sleep)
    assert resumed["ok"] and resumed["state"] == "done"
    assert [s["name"] for s in seen[sent_before:]] == ["chunk_02.mp3", "chunk_03.mp3"]


def test_MAI_ASIDE_003_logged_out_stops_with_login_required(semester):  # noqa: F811
    root, source = semester
    job = make_job(root, source, runs=1)
    seen = []
    answer = {"ok": False, "login_required": True, "logged_in": "tried", "error": "Aside에서 MAI 로그인 필요(비밀번호 칸이 나옴)"}
    result = mai_aside.run(job, deps(), execute=browser([answer], seen), sleep=no_sleep)
    assert not result["ok"] and result["login_required"] and len(seen) == 1
    summary = usage.job_summary(job.state)
    assert summary["state"] == "failed" and summary["login_required"] and "로그인" in summary["error"]
    assert summary["via"] == "aside"


def test_MAI_ASIDE_003_upload_in_progress_shows_aside_label(semester):  # noqa: F811
    root, source = semester
    job = make_job(root, source, runs=1)
    job.state["uploader"] = {"via": "aside", "total": 3, "done": 1}
    summary = usage.job_summary(job.state)
    assert summary["label"] == "Aside 업로드 중" and summary["chunks_done"] == 1 and summary["chunks_total"] == 3


def test_MAI_ASIDE_004_needs_the_users_consent_and_sends_nothing_without_it(semester):  # noqa: F811
    root, source = semester
    job = make_job(root, source, runs=1)
    job.state["consent"]["authority"] = "agent_guess"
    seen = []
    with pytest.raises(PermissionError):
        mai_aside.run(job, deps(), execute=browser([ok()], seen), sleep=no_sleep)
    assert seen == []


def test_MAI_ASIDE_005_script_only_clicks_and_guards_the_send_button():
    """The browser script never types, never presses the microphone, sends only with chip + 'Submit audio', Verbatim."""
    script = mai_aside.build("chunk_01.mp3", "http://127.0.0.1:1/t/chunk_01.mp3")
    body, tail = script.split("\n", 1)
    assert tail == "exit\n" and "//" not in body.replace("https://", "").replace("http://", "")
    assert '"chunk_01.mp3"' in body and '"http://127.0.0.1:1/t/chunk_01.mp3"' in body
    for banned in (".fill(", ".type(", "keyboard", "pressSequentially", "input[type=password]').fill", "Clean"):
        assert banned not in body
    assert "'Start recording'" not in body and "Submit audio" in body and "if (!chip || !btn || bad)" in body
    assert "input[value=verbatim]" in body and "tiles.length !== 1" in body  # one saved account, else stop
    assert "login_required: true" in body and "console.log('RESULT: '" in body


def test_MAI_ASIDE_005_script_is_valid_javascript(tmp_path):
    import shutil
    import subprocess

    node = shutil.which("node")
    if not node:
        pytest.skip("node가 없음")
    script = mai_aside.build("chunk_01.mp3", "http://127.0.0.1:1/t/chunk_01.mp3").split("\n", 1)[0]
    path = tmp_path / "check.js"
    path.write_text("(async () => { " + script + " });\n", encoding="utf-8")
    assert subprocess.run([node, "--check", str(path)], capture_output=True).returncode == 0


def test_MAI_ASIDE_006_script_waits_for_the_page_instead_of_a_fixed_pause():
    """L-027: 3.5 s was not always enough — 'input[value=verbatim]' was not there yet and the run failed."""
    body = mai_aside.build("chunk_01.mp3", "http://127.0.0.1:1/t/chunk_01.mp3").split("\n", 1)[0]
    assert "const maReady" in body and "await sleep(3500)" not in body
    assert body.count("await maReady()") == 2  # after opening the tab and after logging in again
    assert "if (!maS.verbatim && maS.vb)" in body and "'not_ready'" in body


def test_MAI_ASIDE_007_lapsed_session_runs_once_more_then_asks_for_login(semester):  # noqa: F811
    """L-017: 'Please sign in to transcribe' after sending while the account still looked signed in."""
    root, source = semester
    body = mai_aside.build("chunk_01.mp3", "http://127.0.0.1:1/t/chunk_01.mp3")
    assert "/Please sign in/i" in body and "err: 'signin'" in body
    lapsed = {"ok": False, "err": "signin", "error": "MAI 로그인이 풀렸습니다(Please sign in)"}
    job = make_job(root, source, runs=1)
    seen = []
    assert mai_aside.run(job, deps(), execute=browser([lapsed, ok(), ok(), ok()], seen), sleep=no_sleep)["ok"]
    assert [x["name"] for x in seen] == ["chunk_01.mp3", "chunk_01.mp3", "chunk_02.mp3", "chunk_03.mp3"]
    other = root / "녹음본" / "그지계" / "26.10.5 그지계.m4a"
    other.write_bytes(b"other synthetic audio")
    job2 = make_job(root, other, runs=1)
    seen2 = []
    result = mai_aside.run(job2, deps(), execute=browser([lapsed, lapsed], seen2), sleep=no_sleep)
    assert not result["ok"] and result["login_required"] and len(seen2) == 2
