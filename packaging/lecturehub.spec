# PyInstaller spec: one folder with LectureHub.exe (window) and LectureHubWorker.exe (background jobs).
# Built by tools/build_app.py from the PUBLIC export (its src comes first on the path: SRC env var).
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

SRC = os.environ["LECTUREHUB_BUILD_SRC"]
HERE = Path(SPECPATH)
ICON = str(Path(SRC) / "lecturehub" / "ui" / "assets" / "app.ico")

# Walk the PUBLIC export itself: collect_submodules/collect_data_files("lecturehub") would ask the package installed
# in the building venv (the full, private tree in a dev checkout) instead.
PKG = Path(SRC) / "lecturehub"
SKIP = {"__pycache__"}


def _public_modules():
    for path in PKG.rglob("*.py"):
        if SKIP & set(path.parts):
            continue
        parts = path.relative_to(SRC).with_suffix("").parts
        yield ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _public_data():
    for path in PKG.rglob("*"):
        if path.is_file() and path.suffix not in {".py", ".pyc"} and not SKIP & set(path.parts):
            yield str(path), str(path.parent.relative_to(SRC))


hidden = sorted(_public_modules()) + collect_submodules("webview") + ["clr"]
datas = list(_public_data()) + collect_data_files("webview")


def analysis(script):
    return Analysis([str(HERE / script)], pathex=[SRC], datas=datas, hiddenimports=hidden,
                    excludes=["tkinter", "matplotlib", "IPython", "pytest"], noarchive=False)


app = analysis("launcher_app.py")
worker = analysis("launcher_worker.py")

app_exe = EXE(PYZ(app.pure), app.scripts, [], exclude_binaries=True, name="LectureHub", console=False, icon=ICON)
worker_exe = EXE(PYZ(worker.pure), worker.scripts, [], exclude_binaries=True, name="LectureHubWorker",
                 console=True, icon=ICON)

COLLECT(app_exe, app.binaries, app.datas, worker_exe, worker.binaries, worker.datas, name="LectureHub")
