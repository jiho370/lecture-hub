"""Assignment packs: everything Claude needs for one assignment, gathered in ``_lecturehub\\assignments\\<id>``.

User request 2026-09-29: put the assignment files into Claude, ask when needed, and blend in the organized
notes and transcripts of the classes, so an assignment can be drafted (writing polished with im-not-ai).
Lecture Hub only gathers; the drafting happens in a Claude Code session (skill ``.claude/skills/assignment``).

- Source of assignments: CalendarEvent rows of kind ``assignment`` (eTL imports and ones the user typed).
- Files: the course folder's files for that assignment (number in the name: ``assmt02``, ``assignment_02``,
  ``과제 #2``, ``2주차 … 과제``; without a number any ``과제`` file) and writing guides (작성요령·예시·양식·규정).
  Zips are unpacked into the pack. Originals are only read (AGENTS §2.1).
- Classes: every lecture of the course up to the due date, ranked by how many of the assignment's words
  appear in its note and slides; each with its note text, slide pages and transcript paths (not copied).
- Syllabus: text plus what it says about AI use and cheating ("명시 없음" when nothing is found).
- Consent: the pack is what goes to Claude (Anthropic), so it is built only for a course the user agreed to
  (ConsentStore provider ``claude_assignment``; AGENTS §2.6).
Rebuilding replaces ``sources`` only; ``inputs``, ``drafts`` and ``submit`` (the user's work) are never touched.

Playbook (user request 2026-09-29, ``docs/runbooks/assignment_playbook.md``): the pack also guesses the assignment
type (overridable, kept in ``settings.json``), reads the course guide of this semester
(``assignments\\guides\\<학기>\\<과목>.md``), the files put into ``inputs\\`` (board forms, an eTL description copy),
the user's earlier submissions as style samples (writing types), AI-use remarks made in class (notes and
transcripts — a syllabus can be silent while the professor states the rule), the sheet's submission-rule sentences,
and a schedule by type counted back from the due date.
"""
from __future__ import annotations

import json
import re
import shutil
import time
import zipfile
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

from lecturehub.core.paths import app_dir
from lecturehub.core.textio import read_text_any
from lecturehub.materials.doc_text import extract, pdf_pages

PROVIDER = "claude_assignment"
from lecturehub.transcription.consent import NOTICES

CONSENT_NOTICE = NOTICES[PROVIDER]
SKIP_DIRS = {"_lecturehub", "녹음본", "전사본"}
GUIDE = re.compile(r"작성\s*요령|작성\s*예시|양식|규정|template|guide", re.IGNORECASE)
SYLLABUS = re.compile(r"강의\s*계획|syllabus", re.IGNORECASE)
# "AI를": a Korean particle is a word character, so \bAI\b would miss it
AI_WORDS = re.compile(r"인공\s*지능|생성형|챗\s*GPT|ChatGPT|GPT|LLM|(?<![A-Za-z])AI(?![A-Za-z])|Claude|클로드|제미나이|Gemini",
                      re.IGNORECASE)
CHEATING = re.compile(r"부정\s*행위|표절|대리")
READABLE = {".pdf", ".hwp", ".hwpx", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".csv", ".html", ".htm"}
STOPWORDS = frozenset(
    ["대하여", "대해", "설명하시오", "설명", "정리하시오", "정리", "다음", "무엇인가", "있는지", "어떤", "위치", "그리고", "등을", "등의", "에서", "으로", "이란", "것을", "것이", "하는", "있는", "위한", "대한", "과제", "제출", "하시오", "에서의", "각각", "간단히", "개념", "문제", "읽고"])

# assignment types and the playbook section for each (docs/runbooks/assignment_playbook.md §3)
TYPES = {"report": ("레포트·소논문·에세이", "3.1"), "qa": ("문항형 서술", "3.2"), "calc": ("계산 풀이", "3.3"),
         "excel": ("엑셀 계산·그래프", "3.4"), "lab": ("실험·실습 보고서", "3.5"), "design": ("설계 과제", "3.6"),
         "slides": ("발표자료", "3.7"), "code": ("코드·CAD·해석 파일", "3.8"), "language": ("외국어 작문", "3.9")}
WRITING = {"report", "qa", "lab", "design"}  # prose worth polishing with humanize-korean (the prose parts)
TITLE_SIGNALS = {
    "report": r"소논문|레포트|리포트|에세이|essay|감상문|독후감|논증|소고|\breport\b|중간\s*보고서|기말\s*보고서",
    "lab": r"실험|결과\s*보고서|예비\s*보고서|랩\s*노트|lab",
    "design": r"설계|design|프로젝트",
    "excel": r"엑셀|excel",
    "slides": r"발표|presentation|\bppt",
    "code": r"코드|코딩|프로그램|\bcode\b|CAD|모델링|ANSYS|CFD",
    "calc": r"\bHW\b|숙제|homework|problem|문제\s*풀이",
    "language": r"작문|Aufsatz|Schreiben|composition|독(?:일)?어|Deutsch",
}
TEXT_SIGNALS = {
    "qa": r"(설명|정리|서술|기술|논|비교)하(시오|라)|무엇인가|이란\s*무엇",
    "calc": r"(구|계산|산정|유도|증명)하(시오|라)|풀이하|단위를|유효\s*숫자",
    "report": r"분량|참고\s*문헌|서론|본론|결론|A4\s*\d|쪽\s*(이상|이내|내외)|매\s*(이상|이내|내외)",
    "lab": r"측정|실험\s*(결과|방법|장치)|오차|고찰",
    "design": r"설계\s*(조건|기준|과정)|타당성|B/C|IRR|NPV|용수\s*계획|양식",
    "excel": r"엑셀|excel|시트|sheet|그래프를?\s*(그리|작성)",
    "slides": r"발표\s*(자료|시간)|슬라이드|분\s*발표",
    "code": r"코드|소스|\.c\b|컴파일|프로그램을|\.dwg|\.scdoc|\.msh",
    "language": r"auf Deutsch|schreiben Sie|in German|독(?:일)?어로",
}
EXT_SIGNALS = {"xlsx": "excel", "xls": "excel", "pptx": "slides", "ppt": "slides", "c": "code", "py": "code", "dwg": "code",
               "scdoc": "code", "msh": "code", "zip": None, "hwp": None, "pdf": None}
SUBMIT_RULE = re.compile(r"파일\s*(명|이름)|file\s*name|제출\s*(형식|방법|파일)|분량|A4|\d+\s*(쪽|매|장|페이지|page)|"
                         r"\.(pdf|hwp|hwpx|docx|xlsx|zip)\b|pdf로|hwp로|마감|지각|감점", re.IGNORECASE)
POLICY_WORDS = re.compile(r"옵션|금지|허용|사용|쓰지|쓰되|명시|표기|밝히|제시|과제|레포트|리포트|감점|0점|부정")
STUDENT_ID = re.compile(r"(?<!\d)(?:19|20)\d{2}-\d{5}(?!\d)")
STYLE_EXT = {".pdf", ".hwp", ".hwpx", ".docx"}


class ConsentNeeded(ValueError):
    def __init__(self, course: str):
        super().__init__(f"'{course}' 과목은 아직 과제 도우미(Claude)로 보내는 데 동의하지 않았습니다.")
        self.course = course


# ---------- which assignments exist
def assignments(connection, today: date) -> list[dict]:
    rows = connection.execute(
        "SELECT e.id, e.title, e.date, e.start_ms, e.source, e.source_ref, e.note, c.folder_name "
        "FROM CalendarEvent e LEFT JOIN Course c ON c.id = e.course_id "
        "WHERE e.kind = 'assignment' AND e.status != 'cancelled' ORDER BY e.date, e.title").fetchall()
    out = []
    for r in rows:
        out.append({"event_id": r[0], "title": r[1], "due": r[2], "due_ms": r[3], "source": r[4],
                    "source_ref": r[5], "note": r[6], "course": r[7], "slug": slug(r[5] or r[0]),
                    "d_day": (date.fromisoformat(r[2]) - today).days})
    return out


def slug(ref: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣_-]+", "-", ref).strip("-")


def pack_dir(root: Path, ref: str) -> Path:
    base = app_dir(Path(root)).resolve()
    target = (base / "assignments" / slug(ref)).resolve()
    if not target.is_relative_to(base):
        raise ValueError("과제 폴더가 _lecturehub 밖을 가리킵니다.")
    return target


def find(connection, key: str, today: date | None = None) -> dict:
    """An assignment by calendar event id, eTL ref (``etl:123456``) or slug (``etl-123456``)."""
    for item in assignments(connection, today or datetime.now().astimezone().date()):
        if key in (item["event_id"], item["source_ref"], item["slug"]):
            return item
    raise ValueError(f"과제를 찾지 못했습니다: {key}")


# ---------- files of one assignment
def number_of(title: str) -> tuple[int | None, bool]:
    """(assignment number, is_week): '#2' / '과제 2' → (2, False); '3주차 과제' → (3, True)."""
    if found := re.search(r"(\d+)\s*주\s*차", title):
        return int(found[1]), True
    if found := re.search(r"#\s*(\d+)|과제\s*(\d+)|(?:assignment|hw)\s*(\d+)", title, re.IGNORECASE):
        return int(next(g for g in found.groups() if g)), False
    return None, False


def _is_for(name: str, number: int | None, week: bool) -> bool:
    if number is None:
        return re.search(r"과제|assignment|assmt|homework|\bhw", name, re.IGNORECASE) is not None
    n = rf"0*{number}(?!\d)"
    if week:
        return re.search(rf"(?<!\d){number}\s*주\s*차", name) is not None and re.search(r"과제|assignment|hw", name, re.IGNORECASE) is not None
    return re.search(rf"(?:assmt|assignment|homework|\bhw|과제)[\s_#.-]*{n}", name, re.IGNORECASE) is not None


def course_files(course_dir: Path) -> list[Path]:
    out = []
    for path in sorted(Path(course_dir).rglob("*")):
        rel = path.relative_to(course_dir)
        if path.is_file() and not any(part in SKIP_DIRS for part in rel.parts) and not path.name.startswith("~$"):
            out.append(path)
    return out


def match_files(course_dir: Path, title: str) -> dict[str, list[Path]]:
    number, week = number_of(title)
    found: dict[str, list[Path]] = {"assignment": [], "guide": [], "syllabus": []}
    for path in course_files(course_dir):
        rel = str(path.relative_to(course_dir).with_suffix(""))  # ".hwp" must not read as "hw"
        if SYLLABUS.search(path.name):
            found["syllabus"].append(path)
        elif GUIDE.search(path.name):
            found["guide"].append(path)  # a guide stays a guide even with the assignment number in its name
        elif _is_for(rel, number, week):
            found["assignment"].append(path)
    return found


def _zip_name(info: zipfile.ZipInfo) -> str:
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return info.filename


ZIP_MAX_TOTAL = 200 * 1024 * 1024  # bytes unpacked from one zip
ZIP_MAX_FILE = 50 * 1024 * 1024    # bytes per member
ZIP_MAX_ENTRIES = 500


def unzip(path: Path, destination: Path, *, max_total: int = ZIP_MAX_TOTAL, max_file: int = ZIP_MAX_FILE,
          max_entries: int = ZIP_MAX_ENTRIES) -> list[Path]:
    """Unpack safely (no absolute paths or ..), Korean names from Windows zips decoded as cp949.

    Zip bombs (security review 2026-11-05): at most ``max_entries`` members, ``max_file`` bytes each
    and ``max_total`` in all. Sizes are counted while streaming, not taken from the header (which can
    lie, and a damaged member is skipped); a member that runs over is removed and skipped, and unpacking stops at the total cap."""
    out = []
    destination = destination.resolve()
    total = 0
    with zipfile.ZipFile(path) as archive:
        members = [info for info in archive.infolist() if not info.is_dir()][:max_entries]
        for info in members:
            if info.file_size > max_file or total + info.file_size > max_total:
                continue
            target = (destination / _zip_name(info)).resolve()
            if not target.is_relative_to(destination):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            budget = min(max_file, max_total - total)
            written = 0
            try:
                with archive.open(info) as source, target.open("wb") as sink:
                    while chunk := source.read(1024 * 1024):
                        written += len(chunk)
                        if written > budget:
                            break
                        sink.write(chunk)
            except zipfile.BadZipFile:  # damaged member, or a header that lies about its size
                written = budget + 1
            if written > budget:
                target.unlink(missing_ok=True)
                continue
            total += written
            out.append(target)
    return out


# ---------- relevance and policy
def keywords(text: str, limit: int = 40) -> list[str]:
    words = [w for w in re.findall(r"[가-힣A-Za-z]{2,}", text) if w not in STOPWORDS]
    stems = Counter(re.sub(r"(은|는|이|가|을|를|의|에|과|와|로|으로|에서|이란|이며)$", "", w) for w in words)
    return [w for w, _ in stems.most_common(limit) if len(w) >= 2]


def relevance(words: list[str], text: str) -> int:
    """How often the task's words occur in a lecture's note and slides (each word counts at most 5 times)."""
    return sum(min(text.count(w), 5) for w in words)


def ai_policy(texts: dict[str, str]) -> dict:
    ai, cheating = [], []
    for name, text in texts.items():
        for line in re.split(r"[\n。.]", text):
            line = line.strip()
            if AI_WORDS.search(line) and len(line) < 300:
                ai.append({"file": name, "line": line})
            elif CHEATING.search(line) and len(line) < 300:
                cheating.append({"file": name, "line": line})
    return {"ai": ai[:8], "cheating": cheating[:4],
            "summary": ("강의계획서에 AI 관련 문장이 있습니다 — 확인하세요." if ai else
                        "강의계획서에 AI 사용 규정이 명시돼 있지 않습니다." if texts else "강의계획서를 찾지 못했습니다.")}


def class_ai_remarks(sources: dict[str, str], limit: int = 6) -> list[dict]:
    """What was said in class about AI use: lines with an AI word and a rule word (옵션·금지·쓰되·명시…), with the next
    three lines (the rule itself often follows: "세 가지 옵션… 쓰되 어떤 방법으로… 명확히 제시할 것")."""
    out, seen = [], set()
    for name, text in sources.items():
        lines = text.splitlines()
        for number, line in enumerate(lines):
            if not (AI_WORDS.search(line) and POLICY_WORDS.search(line)):
                continue
            excerpt = " / ".join(x.strip()[:220] for x in lines[number:number + 4] if x.strip())
            if excerpt[:80] in seen:
                continue
            seen.add(excerpt[:80])
            out.append({"file": name, "line": number + 1, "text": excerpt})
            if len(out) >= limit:
                return out
    return out


def classify(title: str, sheets: list[str], extensions: list[str], course_types: list[str] | None = None) -> dict:
    """Guess the assignment type from its title (strong), the question sheet (one point per hit, at most 5),
    the allowed/attached file extensions and the course guide's types (weak). Always a guess: README says so and
    ``pack --type`` fixes it."""
    scores: Counter = Counter()
    reasons: list[str] = []
    for kind, pattern in TITLE_SIGNALS.items():
        if found := re.search(pattern, title, re.IGNORECASE):
            scores[kind] += 4
            reasons.append(f"제목 '{found[0]}' → {kind}")
    text = "\n".join(sheets)
    for kind, pattern in TEXT_SIGNALS.items():
        hits = re.findall(pattern, text, re.IGNORECASE)
        if hits:
            scores[kind] += min(len(hits), 5)
            reasons.append(f"과제지 {kind} 신호 {len(hits)}회")
    for ext in extensions:
        if kind := EXT_SIGNALS.get(ext.lower().lstrip(".")):
            scores[kind] += 3
            reasons.append(f"확장자 .{ext.lstrip('.')} → {kind}")
    for kind in course_types or []:
        scores[kind] += 1
    if not scores:
        return {"type": "report", "label": TYPES["report"][0], "section": TYPES["report"][1], "confidence": "낮음",
                "reasons": ["신호 없음 — 기본값(report). 과제지를 읽고 확정할 것"], "source": "auto", "scores": {}}
    ranked = scores.most_common()
    best, top = ranked[0]
    second = ranked[1][1] if len(ranked) > 1 else 0
    confidence = "높음" if top >= 5 and top >= 2 * max(second, 1) else "중간" if top > second else "낮음"
    return {"type": best, "label": TYPES[best][0], "section": TYPES[best][1], "confidence": confidence,
            "reasons": reasons[:8], "source": "auto", "scores": dict(ranked)}


def submit_rules(texts: dict[str, str], limit: int = 10) -> list[dict]:
    """Sentences of the question sheet / eTL description / inputs about file name, format, length, lateness."""
    out, seen = [], set()
    for name, text in texts.items():
        for line in re.split(r"\n|(?<=[.다])\s+(?=[가-힣A-Z(])", text):
            line = line.strip(" -·•\t")
            if 4 <= len(line) <= 200 and SUBMIT_RULE.search(line) and line not in seen:
                seen.add(line)
                out.append({"file": name, "line": line})
                if len(out) >= limit:
                    return out
    return out


def style_samples(root: Path, course: str, limit: int = 3) -> list[Path]:
    """The user's own earlier submissions in this semester (a student number in the file name: ``…_2020-12345_…``),
    this course first, newest first. Read only; they show the user's own style and format."""
    root = Path(root)
    found = []
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in SKIP_DIRS and not p.name.startswith((".", "_"))):
        for path in folder.rglob("*"):
            rel = path.relative_to(folder)
            if (path.is_file() and path.suffix.lower() in STYLE_EXT and STUDENT_ID.search(path.stem)
                    and not any(part in SKIP_DIRS for part in rel.parts) and not path.name.startswith("~$")):
                found.append((folder.name != course, -path.stat().st_mtime, path))
    return [p for *_key, p in sorted(found)[:limit]]


def schedule(due: str, today: date, kind: str) -> list[dict]:
    """Steps counted back from the due date (playbook §1). A step whose day has passed is moved to today and marked."""
    steps = ([(4, "재료 카드(문항별 근거 위치)"), (3, "초안 + 근거 + 점검"), (2, "AI 티 줄이기(humanize-scan → 정밀 모드 → 보존 대조)"),
              (1, "사용자 검토·수정, 내보내기"), (0, "제출 전 점검표 → 사용자가 제출")] if kind in WRITING else
             [(3, "재료 카드(예제·식·양식)"), (2, "풀이·계산·파일 작업 + 검산"), (1, "사용자 검토, 파일 이름·형식 맞추기"),
              (0, "제출 전 점검표 → 사용자가 제출")])
    end = date.fromisoformat(due[:10])
    out = [{"date": today.isoformat(), "step": "묶음·유형·AI 규정 확인, drafts/계획.md(문항·형식·질문)", "late": False}]
    for days, step in steps:
        day = end - timedelta(days=days)
        out.append({"date": max(day, today).isoformat(), "step": step, "late": day < today})
    return out


# ---------- build
def _text_of(path: Path, text_dir: Path, label: str) -> dict:
    result = extract(path)
    entry = {"path": str(path), "name": path.name, "kind": label, "note": result.note, "pages": result.pages}
    if result.text:
        out = text_dir / f"{label}__{path.stem}.txt"
        out.write_text(result.text, encoding="utf-8")
        entry["text"] = str(out)
        entry["chars"] = len(result.text)
    return entry


def _lectures(connection, course: str, due: str) -> list[dict]:
    rows = connection.execute(
        "SELECT l.id, l.date, l.title FROM Lecture l JOIN Course c ON c.id = l.course_id "
        "WHERE c.folder_name = ? AND l.date <= ? ORDER BY l.date, l.session_index", (course, due)).fetchall()
    out = []
    for lecture_id, day, title in rows:
        notes = [r[0] for r in connection.execute("SELECT path, lecture_ids FROM StudyArtifact WHERE kind != 'lecture_note'")
                 if lecture_id in (json.loads(r[1] or "[]") if r[1] else [])]
        slides = [{"path": r[0], "from": r[1], "to": r[2]} for r in connection.execute(
            "SELECT m.path, mm.page_from, mm.page_to FROM MaterialMatch mm JOIN Material m ON m.id = mm.material_id "
            "WHERE mm.lecture_id = ? ORDER BY m.path, mm.page_from", (lecture_id,))]
        transcripts = [{"engine": r[0], "role": r[1], "path": r[2]} for r in connection.execute(
            "SELECT engine, role, source_file FROM Transcript WHERE lecture_id = ? AND source_file IS NOT NULL "
            "ORDER BY CASE role WHEN 'content' THEN 0 WHEN 'timeline' THEN 1 ELSE 2 END, engine", (lecture_id,))]
        out.append({"lecture_id": lecture_id, "date": day, "title": title, "notes": notes, "slides": slides,
                    "transcripts": transcripts})
    return out


def build(connection, root: Path, key: str, *, consent, now_ms: int | None = None, today: date | None = None,
          fetch_etl=None, kind: str | None = None) -> dict:
    """``fetch_etl``: None → read the eTL description with the user's token when connected; False → skip;
    a callable → used instead of the network (tests). ``kind``: fix the assignment type (kept for later rebuilds)."""
    from lecturehub.index import assignment_guides

    fixed_type = kind  # ("kind" is reused below for file groups)
    if fixed_type is not None and fixed_type not in TYPES:
        raise ValueError(f"모르는 과제 유형입니다: {fixed_type} (가능: {', '.join(TYPES)})")
    root = Path(root)
    item = find(connection, key, today)
    if not item["course"]:
        raise ValueError("과목이 정해지지 않은 과제입니다. 달력에서 과목을 넣어 주세요.")
    if not consent.granted(PROVIDER, item["course"]):
        raise ConsentNeeded(item["course"])
    course_dir = root / item["course"]
    if not course_dir.is_dir():
        raise ValueError(f"과목 폴더가 없습니다: {course_dir}")

    pack = pack_dir(root, item["source_ref"] or item["event_id"])
    sources = pack / "sources"
    if sources.exists():
        shutil.rmtree(sources)  # generated only; drafts/ and submit/ stay
    (files_dir := sources / "files").mkdir(parents=True)
    (text_dir := sources / "text").mkdir()
    (pack / "drafts").mkdir(exist_ok=True)
    (pack / "inputs").mkdir(exist_ok=True)
    (pack / "submit").mkdir(exist_ok=True)

    matched = match_files(course_dir, item["title"])
    entries: dict[str, list[dict]] = {"assignment": [], "guide": [], "syllabus": []}
    for label, paths in matched.items():
        for path in paths:
            if path.suffix.lower() == ".zip":
                for member in unzip(path, files_dir / path.stem):
                    if member.suffix.lower() in READABLE:
                        kind = "guide" if label == "assignment" and GUIDE.search(member.name) else label
                        entry = _text_of(member, text_dir, kind)
                        entry["from_zip"] = str(path)
                        entries[kind].append(entry)
                continue
            copy = files_dir / path.name
            if not copy.exists():
                shutil.copy2(path, copy)
            entries[label].append(_text_of(path, text_dir, label) | {"copy": str(copy)})
    # the same file can come loose and inside the zip: keep one of each name per group
    for label, group in entries.items():
        seen, unique = set(), []
        for e in group:
            if e["name"] not in seen:
                seen.add(e["name"])
                unique.append(e)
        entries[label] = unique

    def read(entry):
        return Path(entry["text"]).read_text(encoding="utf-8") if entry.get("text") else ""

    etl = etl_description(_etl_url(root, item["source_ref"]), fetch=fetch_etl) if fetch_etl is not False else None
    if etl and etl.get("text"):
        out = text_dir / "assignment__eTL_과제설명.txt"
        out.write_text(etl["text"], encoding="utf-8")
        entries["assignment"].insert(0, {"path": etl["api"], "name": "eTL 과제 설명", "kind": "assignment", "note": "",
                                         "pages": None, "text": str(out), "chars": len(etl["text"])})
    inputs = _inputs(pack / "inputs", files_dir / "inputs", text_dir)
    # the question sheet decides relevance; long readings (a paper to summarize) would drown it
    sheets = [read(e) for e in entries["assignment"] if 0 < e.get("chars", 0) <= 6000]
    sheets += [read(e) for e in inputs if 0 < e.get("chars", 0) <= 6000]
    task_text = item["title"] + "\n" + "\n".join(sheets or [read(e) for e in entries["assignment"]])
    words = keywords(task_text, limit=25)
    policy = ai_policy({e["name"]: read(e) for e in entries["syllabus"]})

    lectures = _lectures(connection, item["course"], item["due"])
    for lecture in lectures:
        texts = []
        for note in lecture["notes"]:
            result = extract(Path(note))
            if result.text:
                out = text_dir / f"note__{lecture['date']}__{Path(note).stem}.txt"
                out.write_text(result.text, encoding="utf-8")
                lecture.setdefault("note_texts", []).append(str(out))
                texts.append(result.text)
        for slide in lecture["slides"]:
            if Path(slide["path"]).suffix.lower() == ".pdf" and Path(slide["path"]).is_file():
                result = pdf_pages(Path(slide["path"]), slide["from"], slide["to"])
                if result.text:
                    out = text_dir / f"slides__{lecture['date']}__{Path(slide['path']).stem}_p{slide['from']}-{slide['to']}.txt"
                    out.write_text(result.text, encoding="utf-8")
                    slide["text"] = str(out)
                    texts.append(result.text)
        lecture["score"] = relevance(words, "\n".join(texts))
        lecture["has_text"] = bool(texts)
    lectures = [x for x in lectures if x["has_text"] or x["transcripts"]]  # e.g. an empty lecture made today
    ranked = sorted(lectures, key=lambda x: (-x["score"], x["date"]))

    # AI rules said in class (earliest lectures first: the first class usually walks through the syllabus)
    spoken: dict[str, str] = {}
    for lecture in lectures:
        for path in lecture.get("note_texts", []) + [t["path"] for t in lecture["transcripts"]]:
            if Path(path).is_file():
                try:
                    spoken[f"{lecture['date']} {Path(path).name}"] = read_text_any(Path(path))
                except (OSError, UnicodeDecodeError, ValueError):
                    continue
    policy["class"] = class_ai_remarks(spoken)
    if policy["class"] and not policy["ai"]:
        policy["summary"] = "강의계획서에는 AI 규정이 없지만 수업 중 AI 사용 관련 발언이 있습니다 — 확인하세요."

    guide = assignment_guides.read(root, item["course"])
    if guide:
        out = text_dir / f"course_guide__{Path(guide['path']).stem}.txt"
        out.write_text(guide["text"], encoding="utf-8")
        guide = {"path": guide["path"], "text": str(out), "fields": guide["fields"]}
    settings_path = pack / "settings.json"
    settings = _json(settings_path)
    if fixed_type:
        settings.update({"type": fixed_type, "type_set_at": now_ms or int(time.time() * 1000)})
        settings_path.write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")
    extensions = [str(x) for x in ((etl or {}).get("allowed_extensions") or [])]
    extensions += [Path(e["name"]).suffix for e in inputs if Path(e["name"]).suffix.lower() in (".xlsx", ".xls", ".pptx")]
    guessed = classify(item["title"], sheets, extensions,
                       assignment_guides.types_of((guide or {}).get("fields", {}).get("유형", "")))
    if settings.get("type") in TYPES:
        chosen = settings["type"]
        guessed |= {"type": chosen, "label": TYPES[chosen][0], "section": TYPES[chosen][1], "source": "user"}

    style = []
    if guessed["type"] in WRITING | {"language"}:
        for path in style_samples(root, item["course"]):
            try:
                style.append(_text_of(path, text_dir, "style"))
            except Exception as exc:  # noqa: BLE001 — a damaged old submission must not stop the pack
                style.append({"path": str(path), "name": path.name, "kind": "style", "pages": None,
                              "note": f"글자를 읽지 못함({type(exc).__name__})"})
    rules = submit_rules({e["name"]: read(e) for e in entries["assignment"] + inputs if 0 < e.get("chars", 0) <= 6000})

    manifest = {
        "version": 2, "built_at": now_ms or int(time.time() * 1000),
        "assignment": {k: item[k] for k in ("event_id", "source_ref", "slug", "course", "title", "due", "due_ms", "note")},
        "url": _etl_url(root, item["source_ref"]),
        "etl": {k: v for k, v in (etl or {}).items() if k != "text"} or None,
        "files": entries, "keywords": words[:20], "ai_policy": policy,
        "lectures": ranked, "pack": str(pack), "drafts": str(pack / "drafts"), "submit": str(pack / "submit"),
        "type": guessed, "course_guide": guide, "inputs": inputs, "style": style, "submit_rules": rules,
        "schedule": schedule(item["due"], today or datetime.now().astimezone().date(), guessed["type"]),
        "inputs_dir": str(pack / "inputs"),
    }
    (pack / "pack.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    (pack / "README.md").write_text(readme(manifest), encoding="utf-8")
    return manifest


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _inputs(folder: Path, unzip_to: Path, text_dir: Path) -> list[dict]:
    """Files the user (or Claude, when asked) put into ``inputs``: kept across rebuilds, read like assignment files."""
    out = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.name.startswith("~$"):
            continue
        if path.suffix.lower() == ".zip":
            for member in unzip(path, unzip_to / path.stem):
                if member.suffix.lower() in READABLE:
                    out.append(_text_of(member, text_dir, "input") | {"from_zip": str(path)})
        elif path.suffix.lower() in READABLE | {".xls", ".hwp"}:
            out.append(_text_of(path, text_dir, "input"))
        else:
            out.append({"path": str(path), "name": path.name, "kind": "input", "note": "글자로 읽지 않는 형식", "pages": None})
    return out


def etl_description(url: str | None, *, fetch=None, token: str | None = None) -> dict | None:
    """The assignment's own page on eTL (description, points, submission types), read-only with the user's
    Canvas token (never logged). None when not connected or no eTL link; {"error": ...} when eTL fails."""
    import urllib.error

    from lecturehub.core import etl_site
    from lecturehub.index import etl_sync
    from lecturehub.materials.doc_text import html_text

    found = re.search(r"/courses/(\d+)/assignments/(\d+)", url or "")
    if not found:
        return None
    token = token or etl_sync.load_token()
    if not token:
        return None
    api = f"{etl_site.base()}/api/v1/courses/{found[1]}/assignments/{found[2]}"
    try:
        data, _next = (fetch or etl_sync._http)(api, token)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        return {"api": api, "error": f"eTL 과제 설명을 읽지 못했습니다({type(exc).__name__})"}
    description = str(data.get("description") or "")
    links = re.findall(r'href="([^"]+)"', description)
    extra = [f"배점: {data['points_possible']}" if data.get("points_possible") is not None else "",
             f"제출 방식: {', '.join(data.get('submission_types') or [])}" if data.get("submission_types") else "",
             f"허용 확장자: {', '.join(data.get('allowed_extensions') or [])}" if data.get("allowed_extensions") else ""]
    text = "\n".join([str(data.get("name") or ""), *[e for e in extra if e], "", html_text(description),
                      *(["", "첨부·링크:", *links] if links else [])]).strip()
    return {"api": api, "text": text, "links": links, "points": data.get("points_possible"),
            "submission_types": data.get("submission_types"), "allowed_extensions": data.get("allowed_extensions")}


def _etl_url(root: Path, ref: str | None) -> str | None:
    if not ref:
        return None
    try:
        items = json.loads((app_dir(root) / "etl" / "assignments.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return next((i.get("url") for i in items if isinstance(i, dict) and i.get("id") == ref), None)


def _rel(path: str, pack: str) -> str:
    try:
        return str(Path(path).relative_to(pack))
    except ValueError:
        return path


def readme(m: dict) -> str:
    a = m["assignment"]
    pack = m["pack"]
    lines = [f"# {a['course']} · {a['title']}", "",
             f"- 마감: {a['due']}" + (f" (eTL: {m['url']})" if m.get("url") else ""),
             f"- 만든 때: {time.strftime('%Y-%m-%d %H:%M', time.localtime(m['built_at'] / 1000))}",
             f"- AI 사용 규정: {m['ai_policy']['summary']}"]
    for hit in m["ai_policy"]["ai"]:
        lines.append(f"  - {hit['file']}: {hit['line']}")
    for hit in m["ai_policy"]["cheating"]:
        lines.append(f"  - (부정행위) {hit['file']}: {hit['line']}")
    for hit in m["ai_policy"].get("class", []):
        lines.append(f"  - (수업 중) {hit['file']} {hit['line']}줄: {hit['text']}")
    etl = m.get("etl") or {}
    if etl.get("error"):
        lines.append(f"- eTL 과제 설명: {etl['error']}")
    elif not etl:
        lines.append("- eTL 과제 설명: 가져오지 않음(eTL 연결 전이거나 직접 입력한 과제) — Chrome에서 읽어 inputs 폴더에 `eTL_과제설명.txt`로 넣거나 사용자에게 확인")
    kind = m.get("type") or {}
    guide = m.get("course_guide") or {}
    fields = guide.get("fields", {})
    if kind:
        how = "사용자가 정함" if kind.get("source") == "user" else f"추정 · 확신도 {kind.get('confidence')}"
        lines += ["", "## 유형과 절차", "",
                  (f"- 유형: **{kind['type']}** ({kind['label']}) — {how}. 절차: 플레이북 §{kind['section']} "
                   f"(`docs/runbooks/assignment_playbook.md`). 틀리면 `assignment pack <과제> --type <유형>`"),
                  *(f"  - {r}" for r in kind.get("reasons", []) if kind.get("source") != "user"),
                  f"- 다듬기(humanize-korean 정밀 모드): {'서술 부분에 적용' if kind['type'] in WRITING else '하지 않음'}"]
    lines += ["", "## 과목 지침 (이번 학기)", ""]
    if guide:
        lines.append(f"- 파일: `{guide['path']}` → 글자: `{_rel(guide['text'], pack)}` (사용자가 고칠 수 있음, 전부 읽을 것)")
        lines += [f"- {k}: {v}" for k, v in fields.items()]
    else:
        lines.append("- (없음) — `lecturehub assignment guides --init`으로 틀을 만들고 채운다")
    if m.get("submit_rules"):
        lines += ["", "## 제출 규칙 (과제지·eTL·inputs 문장 그대로)", ""]
        lines += [f"- {r['line']} ({r['file']})" for r in m["submit_rules"]]
    if m.get("schedule"):
        lines += ["", "## 일정 제안 (마감에서 거꾸로)", "", "| 날짜 | 할 일 |", "|---|---|"]
        lines += [f"| {s['date']}{' (늦음)' if s['late'] else ''} | {s['step']} |" for s in m["schedule"]]
    names = {"assignment": "과제 파일", "guide": "작성요령·예시·양식", "syllabus": "강의계획서",
             "inputs": "추가 자료 (inputs 폴더 — 게시판 양식·eTL 설명 사본 등, 다시 만들어도 유지)",
             "style": "사용자 이전 제출물 (문체·형식 기준, 읽기만)"}
    groups = {**m["files"], "inputs": m.get("inputs", []), "style": m.get("style", [])}
    for label, title in names.items():
        if label == "style" and not groups[label] and (m.get("type") or {}).get("type") not in WRITING:
            continue
        lines += ["", f"## {title}"]
        if not groups[label]:
            lines.append("- (없음)" if label in ("inputs", "style") else "- (찾지 못함)")
        for e in groups[label]:
            text = f" → 글자: `{_rel(e['text'], pack)}`" if e.get("text") else ""
            note = f" · {e['note']}" if e.get("note") else ""
            zipped = f" (압축 {Path(e['from_zip']).name} 안)" if e.get("from_zip") else ""
            lines.append(f"- {e['name']}{zipped}{text}{note}")
    lines += ["", "## 관련 수업 (과제 낱말이 많이 나오는 순)", "", "| 날짜 | 점수 | 노트 | 슬라이드 | 전사 |", "|---|---|---|---|---|"]
    for lec in m["lectures"]:
        notes = "<br>".join(f"`{_rel(p, pack)}`" for p in lec.get("note_texts", [])) or "—"
        slides = "<br>".join(f"`{_rel(s['text'], pack)}`" for s in lec["slides"] if s.get("text")) or "—"
        trans = "<br>".join(f"{t['engine']}({t['role']}): `{t['path']}`" for t in lec["transcripts"]) or "—"
        lines.append(f"| {lec['date']} | {lec['score']} | {notes} | {slides} | {trans} |")
    lines += ["", f"과제 낱말: {', '.join(m['keywords'])}", "",
              ("글자 파일 경로는 이 폴더 기준이다. 초안은 `drafts/`, 제출본은 `submit/`에 둔다(다시 만들어도 지워지지 않음). "
               "원본 과목 폴더와 전사 파일은 읽기만 한다.")]
    return "\n".join(lines) + "\n"
