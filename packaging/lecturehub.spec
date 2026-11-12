# PyInstaller spec: one folder with LectureHub.exe (window) and LectureHubWorker.exe (background jobs).
# Built by tools/build_app.py from the PUBLIC export (its src comes first on the path: SRC env var).
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

SRC = os.environ["LECTUREHUB_BUILD_SRC"]
HERE = Path(SPECPATH)
ICON = str(Path(SRC) / "lecturehub" / "ui" / "assets" / "app.ico")

hidden = collect_submodules("lecturehub") + collect_submodules("webview") + ["clr"]
datas = collect_data_files("lecturehub", include_py_files=False) + collect_data_files("webview")


def analysis(script):
    return Analysis([str(HERE / script)], pathex=[SRC], datas=datas, hiddenimports=hidden,
                    excludes=["tkinter", "matplotlib", "IPython", "pytest"], noarchive=False)


app = analysis("launcher_app.py")
worker = analysis("launcher_worker.py")

app_exe = EXE(PYZ(app.pure), app.scripts, [], exclude_binaries=True, name="LectureHub", console=False, icon=ICON)
worker_exe = EXE(PYZ(worker.pure), worker.scripts, [], exclude_binaries=True, name="LectureHubWorker",
                 console=True, icon=ICON)

COLLECT(app_exe, app.binaries, app.datas, worker_exe, worker.binaries, worker.datas, name="LectureHub")
