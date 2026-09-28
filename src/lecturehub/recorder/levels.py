"""PCM16 dBFS (RMS amplitude relative to full scale, not sine peak)."""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


def mono_pcm(data: bytes, channels: int) -> bytes:
    samples = np.frombuffer(data, dtype="<i2")
    if channels == 1:
        return data
    return np.rint(samples.reshape(-1, channels).mean(axis=1)).astype("<i2").tobytes()


def measure_dbfs(data: bytes) -> tuple[float, float]:
    values = np.frombuffer(data, dtype="<i2").astype(np.float64) / 32768.0
    if not len(values):
        return -math.inf, -math.inf
    peak = float(np.max(np.abs(values)))
    rms = float(np.sqrt(np.mean(values * values)))
    return (20 * math.log10(peak) if peak else -math.inf,
            20 * math.log10(rms) if rms else -math.inf)


@dataclass
class QuietTracker:
    threshold_dbfs: float = -50.0  # D-009: temporary proposal, configurable.
    warning_seconds: float = 30.0
    quiet_samples: int = 0

    def update(self, rms: float, samples: int, sample_rate: int) -> bool:
        self.quiet_samples = self.quiet_samples + samples if rms < self.threshold_dbfs else 0
        return self.quiet_samples >= self.warning_seconds * sample_rate
