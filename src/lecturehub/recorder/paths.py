"""Recorder output boundary for the existing semester library."""
from pathlib import Path

SEMESTER_ROOT = Path(r"C:\Users\JH\Documents\대학\26-2")


def ensure_writable(path: Path) -> Path:
    target = Path(path).expanduser().resolve()
    root = SEMESTER_ROOT.resolve()
    if target.is_relative_to(root) and not target.is_relative_to(root / "_lecturehub"):
        raise ValueError("실제 학기 폴더에는 _lecturehub 안에만 쓸 수 있습니다.")
    return target
