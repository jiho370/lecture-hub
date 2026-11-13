"""Build the installable Windows app from the PUBLIC edition (2026-11-13).

    python tools/build_app.py [--out FOLDER] [--no-ffmpeg]

1. exports the public edition into FOLDER/public (tools/export_public.py; personal-data scan must be clean). The scan
   also looks for the terms in LECTUREHUB_PRIVATE_TERMS (a local text file OUTSIDE the repository, one term per line)
   and the course names in the configured semester's 시간표.csv; it warns when it has neither,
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


ENV_TERMS = "LECTUREHUB_PRIVATE_TERMS"


def private_term_sources() -> list[Path]:
    """Files whose terms the public scan must not find: the private list in ``LECTUREHUB_PRIVATE_TERMS`` (one term
    per line, kept outside the repository: names, course names, anything personal) and the configured semester's
    시간표.csv. Never a file inside the repository. Prints a warning when there is none."""
    found: list[Path] = []
    value = os.environ.get(ENV_TERMS)
    if value:
        path = Path(value).expanduser().resolve()
        if path == REPO or REPO in path.parents:
            raise SystemExit(f"{ENV_TERMS} must point outside the repository (private terms never go into it)")
        if path.is_file():
            found.append(path)
        else:
            print(f"WARNING: {ENV_TERMS} is set but the file does not exist: {path}", file=sys.stderr)
    try:
        sys.path.insert(0, str(REPO / "src"))
        from lecturehub.core import settings, timetable

        root = settings.data_root()
        table = (root / timetable.FILE) if root else None
        if table and table.is_file() and REPO not in table.resolve().parents:
            found.append(table)
    except Exception as exc:  # noqa: BLE001 - a missing timetable only weakens the scan; the warning says so
        print(f"WARNING: could not read the configured timetable ({exc.__class__.__name__})", file=sys.stderr)
    if not found:
        print("WARNING: no private terms for the public scan (no timetable of the configured semester and no "
              f"{ENV_TERMS} file). Course names and personal names will NOT be checked. Set {ENV_TERMS} to a "
              "local text file outside the repository, one term per line.", file=sys.stderr)
    return found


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

    terms = []
    for source in private_term_sources():
        terms += ["--terms-from", str(source)]
    if export_public.main([str(public), *terms]) != 0:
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
