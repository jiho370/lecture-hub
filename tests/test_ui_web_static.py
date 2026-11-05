"""Static checks of the app screen files (cloud loop r02: a doubled quote in an attribute broke a click)."""
import re
from pathlib import Path

WEB = Path(__file__).resolve().parents[1] / "src" / "lecturehub" / "ui" / "web"


def test_no_doubled_quote_before_an_attribute_value():
    for name in ("app.js", "index.html", "mini.html"):
        text = (WEB / name).read_text(encoding="utf-8")
        bad = [m.group(0) for m in re.finditer(r'\b(?:data-[\w-]+|id|class|title|href)=""\$\{', text)]
        assert not bad, f"{name}: {bad}"
