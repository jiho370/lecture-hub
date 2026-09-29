"""Course guides for the assignment helper: one Markdown file per course, per semester (user request 2026-09-29:
"과목 별 지침도 수정할 수 있게 하고, 학기별로 나눠서도 볼 수 있게").

``_lecturehub\\assignments\\guides\\<학기>\\<과목>.md`` — written and edited by the user (and by Claude when asked).
Only the current semester's guide feeds a pack; older semesters are for reading. The head lines
``- 유형: …``, ``- AI 규정: …``, ``- 파일명 규칙: …``, ``- 제출 형식: …``, ``- 내보내기: --font … --size …`` are read
as fields; everything else is free text that the /assignment skill reads as it is.
The general steps per assignment type live in the repository: ``docs/runbooks/assignment_playbook.md``.
"""
from __future__ import annotations

import html
import itertools
import re
import shlex
from pathlib import Path

from lecturehub.core.paths import app_dir

FIELDS = ("유형", "AI 규정", "파일명 규칙", "제출 형식", "과제 비중", "내보내기")
TEMPLATE = """# {course} — (정식 과목명) ({semester})

- 유형: (report · qa · calc · excel · lab · design · slides · code · language 중에서)
- AI 규정: (금지 | 조건부: 조건 | 허용 | 명시 없음 | 확인 필요) — (근거와 출처)
- 파일명 규칙: (교수 규칙 원문, 없으면 "규칙 없음")
- 제출 형식: (확장자·개수·종이)
- 과제 비중: (강의계획서 평가 비율)
- 내보내기: (예: --font "KoPub바탕체 Light" --size 11 --line 160 --margins 22,22,22.5,22.5)

## 형식 규칙

## 과제 목록
| 과제 | 마감 | 유형 | 요구 요약 | 제출 파일 |
|---|---|---|---|---|

## 넣을 자료

## 교수 피드백·주의

## 메모
-
"""


def guides_dir(root: Path) -> Path:
    return app_dir(Path(root)) / "assignments" / "guides"


def current_semester(root: Path) -> str:
    """The semester root's own folder name (``…\\26-2`` → ``26-2``)."""
    return Path(root).resolve().name


def _safe_name(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "", name).strip().strip(".")
    if not cleaned:
        raise ValueError(f"지침 파일 이름으로 쓸 수 없습니다: {name!r}")
    return cleaned


def guide_path(root: Path, course: str, semester: str | None = None) -> Path:
    base = guides_dir(root).resolve()
    target = (base / _safe_name(semester or current_semester(root)) / f"{_safe_name(course)}.md").resolve()
    if not target.is_relative_to(base):
        raise ValueError("지침 파일이 guides 폴더 밖을 가리킵니다.")
    return target


def fields(text: str) -> dict[str, str]:
    """The ``- 이름: 값`` head lines (before the first ``##``). Placeholder values in parentheses count as empty."""
    out: dict[str, str] = {}
    for line in text.split("\n## ", 1)[0].splitlines():
        if found := re.match(r"\s*-\s*([^:：]+?)\s*[:：]\s*(.*)$", line):
            key, value = found[1].strip(), found[2].strip()
            if key in FIELDS and value and not (value.startswith("(") and value.endswith(")")):
                out[key] = value
    return out


def types_of(value: str) -> list[str]:
    from lecturehub.index.assignment_pack import TYPES

    return [t for t in re.findall(r"[a-z]+", value or "") if t in TYPES]


def export_options(value: str) -> dict:
    """``--font "KoPub바탕체 Light" --size 11 --line 160 --margins 22,22,22.5,22.5 --title-lines 4`` → export keyword values."""
    out: dict = {}
    try:
        words = shlex.split(value or "")
    except ValueError:
        return out
    names = {"--font": ("font", str), "--size": ("size", float), "--line": ("line", int),
             "--margins": ("margins", str), "--title-lines": ("title_lines", int)}
    for flag, raw in itertools.pairwise(words):
        if flag in names:
            key, cast = names[flag]
            try:
                out[key] = cast(raw)
            except ValueError:
                continue
    return out


def read(root: Path, course: str, semester: str | None = None) -> dict | None:
    path = guide_path(root, course, semester)
    if not path.is_file():
        return None
    from lecturehub.core.textio import read_text_any as read_text

    text = read_text(path)
    return {"path": str(path), "text": text, "fields": fields(text)}


def init(root: Path, courses: list[str], semester: str | None = None) -> list[Path]:
    """Create an empty template for each course that has no guide yet. Existing guides are never overwritten."""
    made = []
    semester = semester or current_semester(root)
    for course in courses:
        path = guide_path(root, course, semester)
        if path.exists():
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(TEMPLATE.format(course=course, semester=semester), encoding="utf-8")
        made.append(path)
    return made


def listing(root: Path) -> list[dict]:
    """Semesters newest first (current semester on top), each with its guide files (``_학기.md`` first)."""
    base = guides_dir(root)
    current = current_semester(root)
    if not base.is_dir():
        return []
    semesters = [d for d in base.iterdir() if d.is_dir()]
    semesters.sort(key=lambda d: (d.name != current, _semester_key(d.name)), reverse=False)
    out = []
    for d in semesters:
        files = sorted(d.glob("*.md"), key=lambda p: (not p.name.startswith("_"), p.name))
        out.append({"semester": d.name, "current": d.name == current, "files": files})
    return out


def _semester_key(name: str) -> tuple:
    """'26-2' / '2025-1' / '2025-여름' → sortable, newest first."""
    found = re.match(r"(\d{2,4})-?(.*)", name)
    if not found:
        return (1, name)
    year = int(found[1]) % 100
    order = {"1": 1, "여름": 2, "2": 3, "겨울": 4}.get(found[2], 0)
    return (0, -year, -order)


def to_html(root: Path, destination: Path | None = None) -> Path:
    """One page to read every guide, grouped by semester (current semester open). The Markdown files stay the source."""
    from lecturehub.core.textio import read_text_any as read_text
    from lecturehub.materials.docx_export import blocks

    def inline(text: str) -> str:
        text = html.escape(text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
        return re.sub(r"`([^`]+)`", r"<code>\1</code>", text)

    def render(markdown: str) -> str:
        parts = []
        for kind, value in blocks(markdown):
            if kind in ("h1", "h2", "h3"):
                level = {"h1": "h3", "h2": "h4", "h3": "h5"}[kind]
                parts.append(f"<{level}>{inline(str(value))}</{level}>")
            elif kind in ("li", "ol"):
                parts.append(f"<p class=li>{'· ' if kind == 'li' else ''}{inline(str(value))}</p>")
            elif kind == "table":
                rows = "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inline(c)}</{'th' if i == 0 else 'td'}>" for c in row)
                               + "</tr>" for i, row in enumerate(value))  # type: ignore[arg-type]
                parts.append(f"<div class=tw><table>{rows}</table></div>")
            else:
                parts.append(f"<p>{inline(str(value))}</p>")
        return "\n".join(parts)

    sections = []
    for group in listing(root):
        items = []
        for path in group["files"]:
            text = read_text(path)
            title = path.stem if path.name.startswith("_") else (text.splitlines()[0].lstrip("# ").strip() if text.strip() else path.stem)
            items.append(f"<details class=guide{' open' if group['current'] and path.name.startswith('_') else ''}>"
                         f"<summary>{inline(title)}</summary><div class=path>{inline(str(path))}</div>{render(text)}</details>")
        mark = " (이번 학기)" if group["current"] else ""
        sections.append(f"<details class=sem{' open' if group['current'] else ''}><summary>{inline(group['semester'])}{mark}"
                        f" · {len(group['files'])}개</summary>{''.join(items) or '<p>(지침 없음)</p>'}</details>")
    page = ("<!doctype html><html lang=ko><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>과목별 과제 지침</title><style>"
            ":root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#6b6a64;--line:#dedbd2;--card:#fff}"
            "@media (prefers-color-scheme:dark){:root{--bg:#1b1b19;--fg:#ecebe6;--muted:#a5a39b;--line:#3a3935;--card:#242422}}"
            "body{background:var(--bg);color:var(--fg);font-family:'Malgun Gothic',sans-serif;max-width:980px;margin:24px auto;padding:0 16px;line-height:1.6}"
            "summary{cursor:pointer;font-weight:600;padding:6px 0}details.sem{border-top:1px solid var(--line);padding:6px 0}"
            "details.sem>summary{font-size:1.15em}details.guide{background:var(--card);border:1px solid var(--line);border-radius:8px;"
            "padding:4px 14px;margin:8px 0}.path{color:var(--muted);font-size:.8em;word-break:break-all}.li{margin:2px 0 2px 1.2em}"
            ".tw{overflow-x:auto}table{border-collapse:collapse;font-size:.9em}td,th{border:1px solid var(--line);padding:3px 6px;vertical-align:top}"
            "code{font-size:.9em}</style></head><body><h2>과목별 과제 지침</h2>"
            "<p style='color:var(--muted)'>원본은 각 .md 파일이다(직접 고쳐도 된다). 다시 보려면 <code>lecturehub assignment guides --html</code>.</p>"
            + "".join(sections) + "</body></html>")
    destination = Path(destination or guides_dir(root) / "index.html")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    return destination
