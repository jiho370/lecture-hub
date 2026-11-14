"""발표 묶음 (사용자 요청 2026-11-07, DECISIONS P-046): 질의응답 도우미를 과목이 아니라 발표 하나에 맞춘다.

A pack is a folder ``_lecturehub\\qa\\packs\\<id>\\`` with
- ``pack.json``: ``{"version": 1, "title", "course", "folder", "digest", "questions", "made"}``. ``course`` comes from
  the materials folder (its first part under the semester root), so consent is asked once per course and the user
  never picks a course; ``folder`` is the raw materials folder, relative to the root (or absolute when it is outside).
  A presentation that belongs to no course (2026-11-10 user: "과목 없이도") has no folder or one outside the course
  folders; its course is ``NO_COURSE``, so all such packs share one consent and one set of phrase hints.
- ``digest.md``: the raw materials condensed (numbers with sources, assumptions, weak spots), written beforehand by a
  Claude Code session (skill ``qa-pack``) from the folder and the files the user hands over.
- ``questions.json``: expected questions with prepared answers
  (``{"version": 1, "questions": [{"id", "topic", "priority", "asked", "q", "also", "answer", "basis", "caution"}]}``).

When the user presses [HELP], ``match`` finds the closest prepared questions in the spoken words at once (no model
call), so a prepared answer is on screen before Claude's own answer starts. Only files under
``_lecturehub\\qa\\packs`` are written here.
"""
from __future__ import annotations

import json
import math
import os
import re
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

PACKS = ("_lecturehub", "qa", "packs")
MAX_TITLE = 60
MAX_DIGEST = 60_000
MAX_QUESTIONS = 200
DECKS = (".pptx", ".ppsx", ".ppt", ".pdf")
MAX_TERMS = 200        # words per pack that speech recognition gets wrong (P-051): Chirp phrase hints
MAX_TERM_CHARS = 40
MAX_HINTS = 500        # all packs of a course together
MAX_EXTRA_FILES = 5    # more text files in the pack folder (e.g. 덱색인.md: slide numbers, titles, tables)
MATCH_MIN = 0.35       # weighted share of a prepared phrasing heard in the last words (L-023)
MATCH_WINDOW = 320     # letters of the transcript (newest) compared
MATCH_DECAY = 120      # a word this many letters before the end counts e^-1 (≈ 37 %): the question is the newest part
NO_COURSE = "발표(과목 없음)"
_ID = re.compile(r"[0-9A-Za-z가-힣][0-9A-Za-z가-힣_.-]{0,59}")


def packs_dir(root: Path) -> Path:
    return Path(root).joinpath(*PACKS)


def _pack_dir(root: Path, pack_id: str) -> Path | None:
    if not isinstance(pack_id, str) or not _ID.fullmatch(pack_id) or ".." in pack_id:
        return None
    return packs_dir(root) / pack_id


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".pack-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(data, ensure_ascii=False, indent=1))
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _inside(base: Path, name) -> Path | None:
    """A file named in pack.json, kept inside the pack folder."""
    if not isinstance(name, str) or not name.strip():
        return None
    target = (base / name).resolve()
    return target if target.is_relative_to(base.resolve()) else None


def course_of(root: Path, folder) -> str | None:
    """The course a materials folder belongs to: its first part under the root (not _lecturehub or a dot folder)."""
    try:
        rel = Path(folder).resolve().relative_to(Path(root).resolve())
    except (OSError, ValueError):
        return None
    if not rel.parts or rel.parts[0].startswith(("_", ".")):
        return None
    return rel.parts[0]


def _folder_path(root: Path, folder_rel: str) -> Path | None:
    if not folder_rel:
        return None
    folder = Path(folder_rel)
    return folder if folder.is_absolute() else Path(root) / folder


def _folder_rel(root: Path, target: Path) -> str:
    """Relative to the root when inside it, else absolute (a course-less presentation's folder can be anywhere)."""
    resolved = target.resolve()
    try:
        return resolved.relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return resolved.as_posix()


# ---------------------------------------------------------------- questions
def clean_questions(data) -> tuple[list[dict], int]:
    """Usable questions (a question and an answer at least) and how many entries were dropped."""
    items = data.get("questions") if isinstance(data, dict) else data if isinstance(data, list) else []
    kept, dropped = [], 0
    for n, item in enumerate(items if isinstance(items, list) else []):
        if not isinstance(item, dict) or not str(item.get("q") or "").strip() or not str(item.get("answer") or "").strip():
            dropped += 1
            continue
        also = [str(x).strip() for x in item.get("also") or [] if str(x).strip()] if isinstance(item.get("also"), list) else []
        basis = [str(x).strip() for x in item.get("basis") or [] if str(x).strip()] if isinstance(item.get("basis"), list) else []
        priority = item.get("priority") if item.get("priority") in (1, 2, 3) else 2
        kept.append({"id": str(item.get("id") or f"Q{n + 1:02d}")[:12], "topic": str(item.get("topic") or "")[:30],
                     "priority": priority, "asked": str(item.get("asked") or "")[:80], "q": str(item["q"]).strip()[:300],
                     "also": also[:6], "answer": str(item["answer"]).strip()[:1200], "basis": basis[:5],
                     "caution": str(item.get("caution") or "").strip()[:400]})
        if len(kept) >= MAX_QUESTIONS:
            break
    return kept, dropped


def _words(text: str) -> list[str]:
    return re.findall(r"[0-9a-z가-힣]+", str(text).casefold())


def _word_pairs(word: str) -> set[str]:
    return {word[i:i + 2] for i in range(len(word) - 1)} if len(word) > 1 else {word}


def _pairs(text: str) -> set[str]:
    """Letter pairs inside each word (pairs across a space change with the wording, so they are left out)."""
    return set().union(*map(_word_pairs, _words(text))) if text else set()


def _heard(transcript: str) -> dict[str, float]:
    """Letter pairs of the newest words with a weight that fades with distance from the end, so the presenter's
    last sentence before the question counts less than the question itself."""
    heard, dist = {}, 0
    for word in reversed(_words(transcript)):
        if dist > MATCH_WINDOW:
            break
        weight = math.exp(-dist / MATCH_DECAY)
        for pair in _word_pairs(word):
            heard[pair] = max(heard.get(pair, 0.0), weight)
        dist += len(word)
    return heard


def match(transcript: str, questions: list[dict], top: int = 2, minimum: float = MATCH_MIN) -> list[dict]:
    """Prepared questions whose wording (the question or one of its other phrasings) is heard in the newest part of
    the transcript. Score = the phrasing's letter pairs found there, each weighted by how rare it is among this
    pack's questions (common endings like 나요·인가 count little, 퇴사·담수심 a lot) and by how recently it was
    heard. Short phrasings (< 3 pairs) never match on their own. Measured on spoken probes in L-023."""
    heard = _heard(transcript)
    if not heard:
        return []
    phrasings = [[p for p in (_pairs(t) for t in [item.get("q", ""), *item.get("also", [])]) if len(p) >= 3]
                 for item in questions]
    seen = Counter(pair for group in phrasings for pair in set().union(*group))
    rare = {pair: math.log((len(questions) + 1) / (n + 0.5)) for pair, n in seen.items()}
    scored = []
    for item, group in zip(questions, phrasings):
        best = 0.0
        for pairs in group:
            total = sum(rare[p] for p in pairs)
            if total > 0:
                best = max(best, sum(rare[p] * heard.get(p, 0.0) for p in pairs) / total)
        if best >= minimum:
            scored.append((best, -int(item.get("priority") or 2), item))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [{**item, "score": round(score, 2)} for score, _p, item in scored[:top]]


# ---------------------------------------------------------------- packs
def _text(path: Path | None) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")[:MAX_DIGEST] if path and path.is_file() else ""


def _extras(base: Path, meta: dict) -> list[dict]:
    """``"extra": ["덱색인.md", …]`` in pack.json: more text the helper reads after the digest (inside the pack only)."""
    names = meta.get("extra") if isinstance(meta.get("extra"), list) else []
    found = []
    for name in names[:MAX_EXTRA_FILES]:
        text = _text(_inside(base, name))
        if text.strip():
            found.append({"name": Path(str(name)).name, "text": text})
    return found


def _deck(root: Path, meta: dict, folder: Path | None) -> str:
    """The slides to show in the helper (P-050): ``"deck"`` in pack.json (relative to the root), else the newest
    deck directly in the materials folder. Empty when there is none or it lies outside the semester root."""
    named = str(meta.get("deck") or "")
    if named:
        target = (Path(root) / named).resolve()
        ok = target.is_relative_to(Path(root).resolve()) and target.is_file() and target.suffix.lower() in DECKS
        return str(target) if ok else ""
    if folder and folder.is_dir():
        decks = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in DECKS and not p.name.startswith("~$")]
        if decks:
            return str(max(decks, key=lambda p: (p.suffix.lower() != ".pdf", p.stat().st_mtime)))
    return ""


def clean_terms(raw) -> list[str]:
    """``"terms"`` in pack.json: short words, no repeats, in order."""
    out: list[str] = []
    for item in raw if isinstance(raw, list) else []:
        word = " ".join(str(item or "").split())
        if word and len(word) <= MAX_TERM_CHARS and word not in out:
            out.append(word)
    return out[:MAX_TERMS]


def terms_for(root: Path, course: str) -> list[str]:
    """The ``terms`` of every pack of ``course`` (newest pack first) — given to Chirp as phrase hints when the
    class captions start (P-051, L-025: 유해저수량→유효저수량, 사수일→사수위, 펜트연수랑→필지용수량)."""
    out: list[str] = []
    for pack in list_packs(root) if course else []:
        if pack["course"] == course:
            out += [w for w in pack["terms"] if w not in out]
    return out[:MAX_HINTS]


def _summary(root: Path, base: Path, meta: dict) -> dict:
    """``"read_folder": false`` in pack.json: the helper reads only the pack's own files, not the materials folder
    (2026-11-07 user: the digest already holds the notes, so leave out the deck and the overlapping notes)."""
    folder_rel = str(meta.get("folder") or "")
    folder = _folder_path(root, folder_rel)
    digest = _inside(base, meta.get("digest") or "digest.md")
    questions_file = _inside(base, meta.get("questions") or "questions.json")
    questions, dropped = clean_questions(_read_json(questions_file)) if questions_file and questions_file.is_file() else ([], 0)
    return {"id": base.name, "title": str(meta.get("title") or base.name)[:MAX_TITLE], "course": str(meta.get("course") or "") or NO_COURSE,
            "folder": folder_rel, "folder_ok": bool(folder and folder.is_dir()),
            "read_folder": meta.get("read_folder") is not False, "deck": _deck(root, meta, folder),
            "digest_chars": len(_text(digest)), "extra_chars": sum(len(x["text"]) for x in _extras(base, meta)),
            "terms": clean_terms(meta.get("terms")),
            "questions": len(questions), "dropped": dropped, "made": str(meta.get("made") or ""), "path": str(base)}


def list_packs(root: Path) -> list[dict]:
    found = []
    base = packs_dir(root)
    for folder in sorted(base.iterdir()) if base.is_dir() else []:
        meta = _read_json(folder / "pack.json") if folder.is_dir() and _ID.fullmatch(folder.name) else None
        if isinstance(meta, dict):
            found.append(_summary(root, folder, meta))
    found.sort(key=lambda p: p["made"], reverse=True)
    return found


def load(root: Path, pack_id: str) -> dict:
    """Everything the helper needs: summary, digest text, questions, absolute materials folder (or None)."""
    base = _pack_dir(root, pack_id)
    meta = _read_json(base / "pack.json") if base else None
    if not isinstance(meta, dict):
        raise ValueError("발표 묶음을 찾지 못했습니다")
    info = _summary(root, base, meta)
    digest = _text(_inside(base, meta.get("digest") or "digest.md"))
    questions_path = _inside(base, meta.get("questions") or "questions.json")
    questions = clean_questions(_read_json(questions_path))[0] if questions_path and questions_path.is_file() else []
    folder = _folder_path(root, info["folder"]) if info["folder_ok"] else None
    return {**info, "digest": digest, "extras": _extras(base, meta), "question_list": questions, "folder_path": folder}


def _new_id(root: Path, title: str) -> str:
    stem = re.sub(r"[^0-9A-Za-z가-힣_.-]", "", re.sub(r"\s+", "_", title.strip()))[:40].strip("._-") or "발표"
    pack_id, n = stem, 2
    while (packs_dir(root) / pack_id).exists():
        pack_id, n = f"{stem}_{n}", n + 1
    return pack_id


def create(root: Path, title: str, folder=None) -> dict:
    """A new pack. The course is taken from the materials folder; a folder outside the course folders, or none at
    all (only the digest and questions the skill writes), makes a course-less pack (``NO_COURSE``)."""
    name = " ".join(str(title or "").split())[:MAX_TITLE]
    target = Path(str(folder)).expanduser() if str(folder or "").strip() else None
    if target is not None and not target.is_dir():
        return {"ok": False, "error": "자료 폴더를 찾지 못했습니다"}
    if target is None and not name:
        return {"ok": False, "error": "자료 폴더가 없으면 발표 제목을 적어 주세요"}
    course = (course_of(root, target) if target is not None else None) or NO_COURSE
    name = name or target.name
    pack_id = _new_id(root, name)
    meta = {"version": 1, "title": name, "course": course,
            "folder": _folder_rel(root, target) if target is not None else "",
            "digest": "digest.md", "questions": "questions.json", "made": date.today().isoformat()}
    _write_json(packs_dir(root) / pack_id / "pack.json", meta)
    return {"ok": True, **_summary(root, packs_dir(root) / pack_id, meta)}


def set_folder(root: Path, pack_id: str, folder) -> dict:
    """Point a pack at a newer materials folder (the next presentation's deck); the course must stay the same."""
    base = _pack_dir(root, pack_id)
    meta = _read_json(base / "pack.json") if base else None
    if not isinstance(meta, dict):
        return {"ok": False, "error": "발표 묶음을 찾지 못했습니다"}
    target = Path(str(folder or "")).expanduser()
    if not str(folder or "").strip() or not target.is_dir():
        return {"ok": False, "error": "자료 폴더를 찾지 못했습니다"}
    course, had = course_of(root, target) or NO_COURSE, str(meta.get("course") or "") or NO_COURSE
    if course != had:
        what = "과목이 없는 발표" if had == NO_COURSE else f"{had} 과목 발표"
        return {"ok": False, "error": f"이 발표는 {what}입니다 — 같은 쪽의 폴더를 골라 주세요"}
    meta["folder"] = _folder_rel(root, target)
    _write_json(base / "pack.json", meta)
    return {"ok": True, **_summary(root, base, meta)}


def context_text(pack: dict) -> str:
    """The digest and the prepared questions, as the first part of the helper's context."""
    parts = []
    if pack.get("digest", "").strip():
        parts.append(f"[요약본 — 원자료를 미리 정리한 것, 출처 표기는 그대로 쓴다]\n{pack['digest'].strip()}\n[요약본 끝]")
    for extra in pack.get("extras") or []:
        parts.append(f"[참고 — {extra['name']}]\n{extra['text'].strip()}\n[참고 끝]")
    questions = pack.get("question_list") or []
    if questions:
        rows = []
        for item in questions:
            rows.append("\n".join(filter(None, [
                f"{item['id']} ({item['topic'] or '기타'}{', 실제로 받은 질문' if item['asked'] else ''}) {item['q']}",
                f"  다른 표현: {' / '.join(item['also'])}" if item["also"] else "",
                f"  준비한 답: {item['answer']}",
                f"  근거: {'; '.join(item['basis'])}" if item["basis"] else "",
                f"  주의: {item['caution']}" if item["caution"] else ""])))
        parts.append("[예상 질문과 준비한 답]\n" + "\n\n".join(rows) + "\n[예상 질문 끝]")
    return "\n\n".join(parts)

