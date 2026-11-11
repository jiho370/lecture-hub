"""Release regression: retain synthetic parser evidence while sanitizing exports."""
import codecs
import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("export_public", Path(__file__).parents[1] / "tools/export_public.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


@pytest.mark.parametrize("raw", [
    codecs.BOM_UTF8 + "합성 전사\r\n00:01\r\n합성 문장\r\n".encode(),
    "합성 문서\n다음 줄\n".encode(),
    codecs.BOM_UTF16_LE + "합성 전사\r\n".encode("utf-16-le"),
])
def test_PARSE_001_export_preserves_encoding_and_line_endings(tmp_path, monkeypatch, raw):
    source = tmp_path / "source"
    rel = Path("tests/fixtures/transcripts/synthetic.txt")
    (source / rel).parent.mkdir(parents=True)
    (source / rel).write_bytes(raw)
    monkeypatch.setattr(export, "REPO", source)
    monkeypatch.setattr(export, "tracked", lambda paths: [rel])
    out = tmp_path / "public"
    export.copy_tree(out)
    assert (out / rel).read_bytes() == raw
