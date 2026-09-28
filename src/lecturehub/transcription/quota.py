"""Daily request ledger (_lecturehub/quota.json), QUOTA-001.

When the provider's daily limit resets is undecided (D-024). Until it is,
days are counted in local time and ``next_eligible_at`` is always marked
estimated.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from .store import write_json


class QuotaWait(Exception):
    """No requests left today; the job should wait (not fail)."""

    def __init__(self, next_eligible_at: int, remaining_chunks: int | None = None):
        super().__init__("일일 요청 한도에 도달했습니다.")
        self.next_eligible_at = next_eligible_at
        self.estimated = True
        self.remaining_chunks = remaining_chunks


class QuotaLedger:
    def __init__(self, path: Path, provider: str, requests_per_day: int,
                 clock: Callable[[], datetime] = lambda: datetime.now().astimezone()):
        self.path, self.provider, self.limit, self.clock = Path(path), provider, requests_per_day, clock

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            return {}

    def _today(self) -> str:
        return self.clock().date().isoformat()

    def used(self) -> int:
        return int(self._load().get(self.provider, {}).get(self._today(), 0))

    def remaining(self) -> int:
        return max(0, self.limit - self.used())

    def next_eligible_at(self) -> int:
        """Next local midnight, in epoch ms (estimated: D-024 undecided)."""
        now = self.clock()
        midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=now.tzinfo)
        return int(midnight.timestamp() * 1000)

    def check(self) -> None:
        if self.remaining() <= 0:
            raise QuotaWait(self.next_eligible_at())

    def record(self, count: int = 1) -> None:
        data = self._load()
        days = data.setdefault(self.provider, {})
        today = self._today()
        days[today] = int(days.get(today, 0)) + count
        write_json(self.path, data)

    def mark_exhausted(self) -> None:
        """The provider said the day is used up, whatever our count says."""
        data = self._load()
        data.setdefault(self.provider, {})[self._today()] = max(self.limit, self.used())
        write_json(self.path, data)
