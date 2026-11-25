"""Build the public edition of Lecture Hub into a new, empty folder (release prep, 2026-11).

    python tools/export_public.py OUT_DIR [--terms-from 시간표.csv|terms.txt ...] [--git]

``--terms-from`` may be repeated: a ``.csv`` is a timetable (its 과목/폴더 columns), any other file is a private list
with one term per line (``#`` starts a comment). Keep such a list OUTSIDE the repository.

What it does:
  1. copies the tracked files of an allowlist (src, tests, tools, pyproject, LICENSE, notices, .gitignore) - never the
     owner's docs, skills, runbooks, screenshots or history;
  2. deletes the modules and tests of the features the public edition does not have (MAI automation,
     live Q&A helper, the owner's 암기장 link, the eTL course-board reader, room booking) and writes ``edition.json`` so the app hides their buttons;
  3. replaces the few course names that identify one person's timetable with neutral ones;
  4. adds the public docs from tools/public_docs (README, AGENTS.md, install, privacy, responsible use) and the skills pack;
  5. scans the result for personal data (paths, e-mails, student numbers, ids, the course names in ``--terms-from``)
     and exits 1 when anything is found;
  6. with ``--git``: makes ONE commit in OUT_DIR (no history, no push).

Nothing is written outside OUT_DIR. Run the tests of the export afterwards (the script prints the command).
"""
from __future__ import annotations

import argparse
import codecs
import csv
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

KEEP = ["src", "tests", "tools", "packaging", "pyproject.toml", "LICENSE", "THIRD_PARTY_NOTICES.md", ".gitignore",
        ".github", "CHANGELOG.md", "requirements"]  # .github: the public repository builds its own releases (workflows)
TEXT = {".py", ".js", ".html", ".css", ".md", ".txt", ".toml", ".yaml", ".yml", ".json", ".csv", ".svg", ".sql", ".spec",
        ".ps1", ".bat", ".cmd", ".ini", ".cfg", ".xml", ".tsv"}

# Removed from the public edition (user decision 2026-11-10). Patterns are repo-relative globs.
DROP = [
    "src/lecturehub/transcription/mai_aside.py", "src/lecturehub/transcription/qa_assist.py",
    "src/lecturehub/transcription/qa_packs.py",
    "src/lecturehub/index/etl_board.py", "tests/test_etl_board.py",  # LearningX board via its unpublished API (2026-11-21)
    "src/lecturehub/ui/memorizer_link.py", "src/lecturehub/ui/web/german.js",
    "tests/test_mai_aside.py", "tests/test_qa_*.py", "tests/test_memorizer_link.py",
    "tools/ui_verify.py", "tools/shortcut_app_id.py", "tools/export_public.py",
    "src/lecturehub/booking/**",  # D-087: package, adapters and site assets
    "tests/test_booking*.py",
]

# Course names that point at one person's timetable become neutral (longest first). Generic subject words stay.
NEUTRAL = [
    ("지역수자원시스템설계", "시스템설계"), ("지역수자원시스템공학", "시스템공학"), ("생물환경조절공학 및 실험", "환경공학 및 실험"),
    ("그린지역계획론", "지역계획론"), ("수리학 및 실험", "수리학실험"), ("초급독일어 1", "초급외국어 1"),
    ("그지계", "지계"), ("생환공", "환경공"),
]

PATTERNS = {
    "user path": r"Users[\\/]+JH|[\\/]JH\b",
    "claude.ai link": r"claude\.ai/(?:code/)?(?:artifact|public/artifacts|chat)/[A-Za-z0-9-]{20,}",
    # the owner's login must not appear, except as the address of the public repository itself (core/update.py
    # asks it for the latest version; the address is public by definition)
    # ... and as the address of the public page where the app can be looked at in a browser (README, 1.1.0)
    "owner github": r"jiho370(?!/lecturehub(?![\w-]))(?!\.github\.io/lecture-hub-demo(?![\w-]))",
    "e-mail": r"[A-Za-z0-9._%+-]+@(?:gmail|snu|naver|daum)\.[a-z.]+",
    "student number": r"\b20\d{2}-?\d{5}\b",
    "phone number": r"\b01[016789]-?\d{3,4}-?\d{4}\b",
    "eTL course id": r"myetl\.snu\.ac\.kr/courses/\d+",
    "owner folder": r"대학[\\/]+26-2",
    "secret-looking key": r"\b(?:AIza[0-9A-Za-z_-]{30,}|gsk_[0-9A-Za-z]{30,}|sk-[0-9A-Za-z]{30,}|ghp_[0-9A-Za-z]{30,})\b",
}


def tracked(paths: list[str]) -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z", *paths], cwd=REPO, capture_output=True, check=True).stdout
    return [Path(p.decode("utf-8")) for p in out.split(b"\0") if p]


def dropped(rel: Path) -> bool:
    text = rel.as_posix()
    return any((pattern.endswith("/**") and text.startswith(pattern[:-2])) or Path(text).match(pattern)
               for pattern in DROP)


REGEX_SUBS = [  # the owner's folder in the one test that checks "this is not a synthetic root"
    (re.compile(r"C:\\Users\\JH\\Documents\\대학\\26-2"), r"C:\\Users\\student\\Documents\\학기\\26-2"),
]


def sanitize(text: str) -> str:
    for old, new in NEUTRAL:
        text = text.replace(old, new)
    for pattern, new in REGEX_SUBS:
        text = pattern.sub(lambda _m, new=new: new, text)
    return text


def copy_tree(out: Path) -> list[str]:
    copied = []
    for rel in tracked(KEEP):
        if dropped(rel) or (REPO / rel).is_dir():
            continue
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        source = REPO / rel
        if source.suffix.lower() in TEXT:
            try:
                # The parsers identify formats by BOM/CRLF. Sanitize content without
                # erasing those bytes, including in the synthetic test fixtures.
                raw = source.read_bytes()
                encoded = sanitize(raw.decode("utf-8-sig")).encode("utf-8")
                dest.write_bytes((codecs.BOM_UTF8 if raw.startswith(codecs.BOM_UTF8) else b"") + encoded)
                copied.append(rel.as_posix())
                continue
            except UnicodeDecodeError:
                pass
        shutil.copyfile(source, dest)
        copied.append(rel.as_posix())
    return copied


def add_public_files(out: Path) -> None:
    docs = REPO / "tools" / "public_docs"
    if docs.is_dir():
        for source in docs.rglob("*"):
            if source.is_file():
                rel = source.relative_to(docs)
                dest = out / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, dest)
    shutil.rmtree(out / "tools" / "public_docs", ignore_errors=True)
    skills = REPO / "src" / "lecturehub" / "agent_skills"
    for skill in skills.glob("*/SKILL.md"):  # the pack people can use without the app (Codex and Claude read both folders)
        for base in ("skills",):
            target = out / base / skill.parent.name
            target.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(skill, target / "SKILL.md")
    page = out / "src" / "lecturehub" / "ui" / "web" / "index.html"  # the page must not ask for a script that was removed
    if page.is_file() and not (page.parent / "german.js").exists():
        text = page.read_bytes()
        for ending in (b"\r\n", b"\n", b""):
            text = text.replace(b'<script src="german.js"></script>' + ending, b"")
        page.write_bytes(text)
    if not (out / "src/lecturehub/booking").exists():
        # Like the absent german.js script above, owner-only page code must not ship. The marked spans keep
        # source behaviour intact while removing the room screen, settings controls and CSS from public files.
        for path in (page, page.with_name("app.js"), page.with_name("app.css")):
            if not path.is_file():
                continue
            text = path.read_bytes().decode("utf-8")
            text = re.sub(r"/\* owner-room:start \*/.*?/\* owner-room:end \*/|"
                          r"<!-- owner-room:start -->.*?<!-- owner-room:end -->", "", text, flags=re.S)
            if path == page:
                text = re.sub(r'^[ \t]*<button[^>]*id="roomBtn"[^>]*>.*?</button>[^\S\r\n]*\r?\n?',
                              "", text, flags=re.M)
            path.write_bytes(text.encode("utf-8"))
    (out / "src" / "lecturehub" / "core" / "edition.json").write_text(
        json.dumps({"edition": "public"}, ensure_ascii=False) + "\n", encoding="utf-8")


def course_terms(paths) -> list[str]:
    """Terms that must not remain in the export: course names of a timetable ``.csv``, or every line of a private
    list (any other file). ``paths`` is one path, a list of paths, or ``None``."""
    if not paths:
        return []
    if isinstance(paths, (str, Path)):
        paths = [paths]
    names, private = set(), set()
    for path in map(Path, paths):
        text = path.read_text(encoding="utf-8-sig")
        if path.suffix.lower() != ".csv":
            private |= {line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")}
            continue
        for row in csv.DictReader(io.StringIO(text)):
            for key in ("과목", "폴더"):
                if row.get(key) and row[key].strip():
                    names.add(row[key].strip())
    old = {o for o, _ in NEUTRAL}
    return sorted({n for n in names if n in old or n not in GENERIC} | private)


GENERIC = {"수리학", "저수지", "회계원리", "독일어"}  # subject words that may appear alone, but not in a dated file name


def dated_courses(paths) -> list[str]:
    """The timetable's generic course names (allowed alone). Next to a date (``26.10.16 수리학``) they name one
    person's real lecture, so the scan looks for that form."""
    names = set()
    for path in map(Path, [paths] if isinstance(paths, (str, Path)) else (paths or [])):
        if path.suffix.lower() == ".csv":
            for row in csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))):
                names |= {row[k].strip() for k in ("과목", "폴더") if row.get(k) and row[k].strip() in GENERIC}
    return sorted(names)


def scan(out: Path, terms: list[str], dated: list[str] = ()) -> list[str]:
    found = []
    dated_pattern = (re.compile(r"\d{2}\.\d{1,2}\.\d{1,2}[ _]?(?:" + "|".join(map(re.escape, dated)) + ")")
                     if dated else None)
    for path in sorted(out.rglob("*")):
        if not path.is_file() or ".git" in path.parts or (path.suffix.lower() not in TEXT and path.suffix):
            continue  # extensionless files (.gitignore, LICENSE) are scanned too; undecodable ones are skipped below
        try:
            text = path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(out).as_posix()
        if (rel.startswith("src/lecturehub/ui/web/") or path.suffix.lower() == ".md"):
            for number, line in enumerate(text.splitlines(), 1):
                if re.search(r"gsr|그스룸|그룹스터디룸", line, re.I):
                    if rel == "CHANGELOG.md" and "더 이상 포함되지 않습니다" in line:
                        continue
                    found.append(f"{rel}:{number}: removed room-booking feature")
        for label, pattern in PATTERNS.items():
            for match in re.finditer(pattern, text):
                found.append(f"{rel}:{text.count(chr(10), 0, match.start()) + 1}: {label}")
        for term in terms:
            if term in text:
                found.append(f"{rel}: private term from --terms-from ({term!r})")
        if dated_pattern:
            for match in dated_pattern.finditer(text):
                found.append(f"{rel}:{text.count(chr(10), 0, match.start()) + 1}: real lecture file name (date + course)")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--terms-from", type=Path, action="append", default=[],
                        help="시간표.csv (course names) or a private term list (one per line); repeatable")
    parser.add_argument("--git", action="store_true", help="make a single commit in OUT_DIR")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    if out.exists() and any(out.iterdir()):
        print(f"{out} is not empty; give a new folder.", file=sys.stderr)
        return 2
    if out == REPO or (REPO in out.parents and not out.is_relative_to(REPO / "work")):
        print("OUT_DIR must be outside the repository or in its work folder.", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    copied = copy_tree(out)
    add_public_files(out)
    if not args.terms_from:
        print("WARNING: no --terms-from supplied; private course names are not checked.", file=sys.stderr)
    problems = scan(out, course_terms(args.terms_from), dated_courses(args.terms_from))
    print(f"copied {len(copied)} files to {out}")
    if problems:
        print(f"{len(problems)} possible personal-data hits:")
        for line in problems[:60]:
            print("  " + line)
        return 1
    print("scan clean")
    if args.git:
        for command in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"],
                        ["git", "-c", "user.name=Lecture Hub", "-c", "user.email=noreply@example.invalid",
                         "commit", "-q", "-m", "Lecture Hub: public edition"]):
            subprocess.run(command, cwd=out, check=True)
        print("one commit made (nothing pushed)")
    print(f"next: cd {out} && set PYTHONPATH=src && python -m pytest -q")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
