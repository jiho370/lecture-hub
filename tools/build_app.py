"""Build the installable Windows app from the PUBLIC edition (2026-11-13).

    python tools/build_app.py [--out FOLDER] [--no-ffmpeg]

1. exports the public edition into FOLDER/public (tools/export_public.py; personal-data scan must be clean),
2. runs PyInstaller (packaging/lecturehub.spec) on that export: FOLDER/dist/LectureHub with LectureHub.exe and
   LectureHubWorker.exe,
3. copies ffmpeg.exe / ffprobe.exe found on this PC into LectureHub/bin with their license notice (GPL builds:
   the notice and the source link travel with the binaries),
4. zips the folder: FOLDER/LectureHub-<version>-win64.zip.
Nothing is written into the repository. Needs PyInstaller in the running Python.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FFMPEG_NOTICE = """ffmpeg / ffprobe

These programs are FFmpeg (https://ffmpeg.org), copied unchanged from a public Windows build.
They are licensed under the GNU General Public License (version 3 or later for most builds; see the
license file next to this notice). Lecture Hub runs them as separate programs; its own code stays under MIT.

Source code of FFmpeg: https://ffmpeg.org/download.html#get-sources
Build used: {build}
"""


def _real(path: str) -> Path:
    found = Path(path).resolve()
    if found.suffix.lower() != ".exe":  # WinGet links resolve to the real exe; anything else: keep the given one
        found = Path(path)
    return found


def copy_ffmpeg(target: Path) -> list[str]:
    target.mkdir(parents=True, exist_ok=True)
    copied, build = [], ""
    for name in ("ffmpeg", "ffprobe"):
        where = shutil.which(name)
        if not where:
            raise SystemExit(f"{name} not found on PATH; install it or pass --no-ffmpeg")
        exe = _real(where)
        shutil.copy2(exe, target / f"{name}.exe")
        copied.append(str(exe))
        for folder in (exe.parent, exe.parent.parent):
            for license_file in [*folder.glob("LICENSE*"), *folder.glob("COPYING*")]:
                if license_file.is_file():
                    shutil.copy2(license_file, target / f"FFMPEG_{license_file.name}")
        build = build or str(exe.parent.parent.name)
    version = subprocess.run([str(target / "ffmpeg.exe"), "-version"], capture_output=True, text=True).stdout.splitlines()
    (target / "FFMPEG_NOTICE.txt").write_text(FFMPEG_NOTICE.format(build=(version[0] if version else build)),
                                              encoding="utf-8")
    return copied


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--no-ffmpeg", action="store_true")
    args = parser.parse_args(argv)
    out = (args.out or Path(tempfile.gettempdir()) / f"lecturehub-build-{datetime.now():%Y%m%d_%H%M%S}").resolve()
    if REPO in out.parents or out == REPO:
        raise SystemExit("--out must be outside the repository")
    public = out / "public"
    sys.path.insert(0, str(REPO / "tools"))
    import export_public  # noqa: E402

    if export_public.main([str(public)]) != 0:
        raise SystemExit("public export failed (see the scan above)")
    version = tomllib.loads((public / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    env = {**os.environ, "LECTUREHUB_BUILD_SRC": str(public / "src")}
    subprocess.run([sys.executable, "-m", "PyInstaller", str(public / "packaging" / "lecturehub.spec"), "--noconfirm",
                    "--distpath", str(out / "dist"), "--workpath", str(out / "work")], env=env, check=True)
    app = out / "dist" / "LectureHub"
    if not (app / "_internal" / "lecturehub" / "core" / "edition.json").is_file():
        raise SystemExit("the build does not carry the public edition marker; refusing to package it")
    if not args.no_ffmpeg:
        copy_ffmpeg(app / "bin")
    shutil.copy2(public / "LICENSE", app / "LICENSE.txt")
    if (public / "THIRD_PARTY_NOTICES.md").is_file():
        shutil.copy2(public / "THIRD_PARTY_NOTICES.md", app / "THIRD_PARTY_NOTICES.md")
    archive = shutil.make_archive(str(out / f"LectureHub-{version}-win64"), "zip", out / "dist", "LectureHub")
    size = Path(archive).stat().st_size / 1e6
    print(f"app folder: {app}\nzip: {archive} ({size:.0f} MB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
