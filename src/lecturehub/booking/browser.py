"""그스룸 작업을 어느 브라우저 어댑터로 돌릴지 고른다(시험 중, 2026-11-05).

``LECTUREHUB_GSR_BROWSER=aside``이면 Aside CLI(``aside_cli``), 그 밖(없음·``chrome``)은 지금 방식인
``claude -p --chrome``(``claude_cli``). 부를 때마다 환경변수를 다시 읽는다. 결과에 ``browser``와 걸린 초 ``seconds``를 붙인다.
"""
from __future__ import annotations

import os
import time

from . import aside_cli, claude_cli

ENV = "LECTUREHUB_GSR_BROWSER"
CHOICES = ("chrome", "aside")


def choice() -> str:
    value = (os.environ.get(ENV) or "").strip().lower()
    return value if value in CHOICES else "chrome"


def run(action: dict, *, stop=None, which: str | None = None) -> dict:
    name = which or choice()
    module = aside_cli if name == "aside" else claude_cli
    started = time.monotonic()
    result = module.run(action, stop=stop)
    result["browser"] = name
    result["seconds"] = round(time.monotonic() - started, 1)
    return result
