"""Release review 2026-11-16, second bundle: folders, drives and networks that differ from the developer's PC."""
from __future__ import annotations

from pathlib import Path

import pytest

from lecturehub.core import net, recycle_bin, selfcheck
from lecturehub.ui import setup


# ---------- where the semester folder goes
def test_cloud_synced_removable_and_long_folders_get_advice_but_are_not_refused(tmp_path, monkeypatch):
    for name in setup.CLOUD_ENV:
        monkeypatch.delenv(name, raising=False)
    plain = tmp_path / "수업"
    assert setup.folder_notes(str(plain), drive_kind=lambda anchor: 3) == []
    synced = tmp_path / "OneDrive - 합성대학교" / "문서" / "수업"
    assert any("동기화" in note for note in setup.folder_notes(str(synced), drive_kind=lambda anchor: 3))
    assert any("이동식" in note for note in setup.folder_notes(str(plain), drive_kind=lambda anchor: 2))
    assert any("네트워크" in note for note in setup.folder_notes(str(plain), drive_kind=lambda anchor: 4))
    long = tmp_path.joinpath(*["아주 긴 폴더 이름 합성"] * 12)
    assert any("깁니다" in note for note in setup.folder_notes(str(long), drive_kind=lambda anchor: 3))
    assert setup.folder_notes("") == []


def test_onedrive_environment_marks_its_folders_as_synced(tmp_path, monkeypatch):
    base = tmp_path / "클라우드"
    (base / "수업").mkdir(parents=True)
    monkeypatch.setenv("OneDrive", str(base))
    assert any("동기화" in note for note in setup.folder_notes(str(base / "수업"), drive_kind=lambda anchor: 3))


def test_suggested_folder_avoids_a_documents_folder_that_onedrive_took_over(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "Documents").mkdir(parents=True)
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    for name in setup.CLOUD_ENV:
        monkeypatch.delenv(name, raising=False)
    assert setup.suggested_parent() == home / "Documents" / "LectureHub"
    (home / "Documents").rmdir()
    cloud = tmp_path / "OneDrive"
    (cloud / "문서").mkdir(parents=True)
    monkeypatch.setenv("OneDrive", str(cloud))
    assert setup.suggested_parent() == home / "LectureHub"  # Documents now lives inside OneDrive


# ---------- drives without a Recycle Bin
def test_usb_and_network_drives_have_no_bin_and_unknown_is_treated_as_a_normal_disk(tmp_path):
    assert recycle_bin.has_recycle_bin(tmp_path, drive_type=lambda anchor: 3) is True
    assert recycle_bin.has_recycle_bin(tmp_path, drive_type=lambda anchor: 2) is False
    assert recycle_bin.has_recycle_bin(tmp_path, drive_type=lambda anchor: 4) is False

    def cannot(anchor):
        raise OSError("알 수 없음")

    assert recycle_bin.has_recycle_bin(tmp_path, drive_type=cannot) is True


def test_nothing_is_deleted_and_no_window_is_asked_for_on_a_drive_without_a_bin(tmp_path, monkeypatch):
    victim = tmp_path / "지우면 안 되는 합성 파일.wav"
    victim.write_bytes(b"x")
    monkeypatch.setattr(recycle_bin, "has_recycle_bin", lambda path, drive_type=None: False)
    with pytest.raises(OSError, match="휴지통이 없어"):
        recycle_bin.to_recycle_bin([victim])
    assert victim.is_file()


# ---------- school and company networks
def test_https_is_checked_against_the_windows_certificate_store(monkeypatch):
    import ssl

    monkeypatch.setattr(net, "_done", False)
    assert net.use_system_certificates() is True
    assert "truststore" in type(ssl.create_default_context()).__module__
    assert net.use_system_certificates() is True  # second call: nothing to do


def test_a_missing_truststore_keeps_the_app_working_with_the_bundled_list(monkeypatch):
    import builtins

    real = builtins.__import__

    def without(name, *args, **kwargs):
        if name == "truststore":
            raise ImportError("합성: 없음")
        return real(name, *args, **kwargs)

    monkeypatch.setattr(net, "_done", False)
    monkeypatch.setattr(builtins, "__import__", without)
    assert net.use_system_certificates() is False  # said in the log, never raised


def test_self_check_requires_what_a_release_needs():
    assert "truststore" in selfcheck.REQUIRED_MODULES and "pymupdf" in selfcheck.FORBIDDEN_MODULES


def test_the_hidden_window_walk_names_things_the_page_really_has():
    """The self-check walks the real page by element id. A renamed element must fail here, on every machine, and
    not only in the build's hidden-window step."""
    import re
    from pathlib import Path

    web = Path(selfcheck.__file__).resolve().parents[1] / "ui" / "web"
    page, script = (web / "index.html").read_text(encoding="utf-8"), (web / "app.js").read_text(encoding="utf-8")
    walked = " ".join(step["do"] + " " + step["wait"] for step in selfcheck._WALK)
    ids = set(re.findall(r"getElementById\('([A-Za-z0-9_]+)'\)", walked)) | {"courseList"}
    assert ids >= {"lvList", "audio", "htmlTab", "htmlFrame", "settingsBtn"}
    for name in ids:
        assert f'id="{name}"' in page, name
    assert "window.__lecturehubReady = true" in script  # what the walk waits for first
    assert "data-lecture=" in script and "securitypolicyviolation" in script  # what it clicks, what reports a block
    assert 'report(`csp: ' in script  # the prefix the walk treats as a failure
    assert "앱 정보" in script  # the settings screen's last section, which the walk waits for


def test_the_page_policy_blocks_inline_script_and_talks_to_no_network():
    """The page's own security policy, as written. Whether WebView2 enforces it without breaking the window is
    checked by the hidden-window walk of the self-check (build step); this guards the text."""
    import re
    from pathlib import Path

    page = (Path(selfcheck.__file__).resolve().parents[1] / "ui" / "web" / "index.html").read_text(encoding="utf-8")
    found = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', page)
    assert found
    policy = {part.split()[0]: part.split()[1:] for part in found.group(1).split(";") if part.strip()}
    assert policy["default-src"] == ["'none'"] and policy["connect-src"] == ["'none'"]
    assert "'unsafe-inline'" not in policy["script-src"] and "'unsafe-eval'" not in policy["script-src"]
    assert not any(source.startswith("http") for source in policy["script-src"])
    assert policy["object-src"] == ["'none'"] and policy["base-uri"] == ["'none'"]
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", page)  # no inline script in the page itself
    assert not re.search(r"\son[a-z]+\s*=\s*[\"']", page)  # no inline event handler either
