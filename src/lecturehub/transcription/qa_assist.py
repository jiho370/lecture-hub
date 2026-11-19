"""Q&A helper for presentations (사용자 요청 2026-11-07: 발표 질의응답 때 교수님 질문을 실시간 전사로 받아 Claude가 원자료를
보고 답할 거리를 준다).

- Before: the user picks the presentation folder. ``build_pack`` reads the newest files once (pptx slides and notes,
  pdf pages, docx, xlsx, md/txt/csv), skips copies (same bytes) and a pdf whose pptx of the same name is there, and
  labels every unit (``[파일 · 슬라이드 12]``) so answers can cite it.
- A warm Claude Code session (``claude -p`` with stream-json in and out, no tools, no settings, no MCP) gets the pack
  as its first turn. Measured 2026-11-07: a cold ``claude -p`` call took 12.5 s; on a warm session the first words of
  an answer came 1.2–1.6 s after the question was sent and the whole answer in 5–7 s.
- Class flow (user 2026-11-07): Chirp 3 captions run through the class (accurate, 5–30 s behind); when the Q&A
  starts, the helper switches Gemini Live on in the running captions (``captions.request_quick``). Claude gets the
  class transcript so far with the materials, and later Chirp lines as they arrive.
- Class captions stay separate from the question (user 2026-11-07: "강의녹음은 따로 반영하고 chirp으로", P-051): new
  Chirp lines of the captions file go to Claude in the background while nobody is asking (every 600 characters or
  2 minutes, never within 90 s of a press), so a press carries only the last few lines.
- The question start can be chosen (P-051): [질문 시작] or a click on a heard line sends ``from`` (captions clock);
  the question is then Gemini's lines from there.
- The user presses [HELP] (button only, user choice): Gemini's lines since the last press (or the last 90 s) go to
  Claude, and the answer streams into ``_lecturehub\\qa\\qa.json`` as a card. Nothing else in the semester folder
  is written.

Consent: ``claude_qa`` per course (materials and the transcript go to Anthropic through Claude Code), in addition to
``google_live`` for the audio.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import re
import shutil
import subprocess
import threading
import time
import zipfile
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

PROVIDER = "claude_qa"
MODEL = "sonnet"
EFFORT = "low"                # answers must start within about a second; the reading was done when the pack loaded
PACK_CHARS = 180_000          # about a 60-slide deck with notes plus scripts and Q&A prep notes
CLASS_CHARS = 40_000          # the class transcript so far (newest part kept)
FILE_CHARS = 120_000          # one file never takes the whole pack (a 79-slide deck with notes is ~100k)
DEFAULT_LOOKBACK_S = 90.0     # first press, or nothing new since the last press
MAX_QUESTION_CHARS = 4000
STREAM_SAVE_S = 0.2  # qa.json rewrites while an answer streams in (the app polls every 0.4 s)
MAX_HOURS = 4  # a forgotten helper (two Claude sessions) stops by itself (user decision 2026-11-09, P-053)
CLASS_FEED_MIN_CHARS = 600   # new class lines go to Claude in the background from this much (P-051) …
CLASS_FEED_WAIT_S = 120.0    # … or when the oldest has waited this long
CLASS_FEED_CHECK_S = 20.0    # how often the captions file is looked at while idle
CLASS_FEED_QUIET_S = 90.0    # no background turn this soon after a press (the Q&A is going on)
READY_TIMEOUT_S = 120
ANSWER_TIMEOUT_S = 30         # an answer takes 5–10 s; past this the session is treated as stuck and started again
TYPES = (".pptx", ".pdf", ".docx", ".xlsx", ".md", ".txt", ".csv")

SYSTEM = """너는 발표자의 질의응답 보조다. 발표자는 지금 청중(교수) 앞에 서 있고, 네 답을 화면에서 2~3초 안에 훑어본 뒤 자기 말로 답한다.
근거는 첫 메시지의 [발표 자료]와 수업 전사(오늘 앞서 나온 말)뿐이다.

입력은 실시간 음성 전사다. 오탈자·띄어쓰기 오류·끊긴 말이 있고, 질문자와 발표자의 말이 섞여 있다. 마지막 질문(여러 개면 모두)을 찾아 답한다.

형식 — 정확히 이 순서로, 마크다운 굵게·제목 없이, 짧게(전체 350자 안팎):
질문: <질문을 20자 안팎 한 줄로>
답: <발표자가 그대로 말할 수 있는 짧은 2문장, 합쳐 100자 안팎, 합니다체, 핵심 숫자 하나 — 첫 문장이 질문의 직접 물음에 대한 답(예/아니오 또는 그 숫자)>
근거:
- <숫자·사실 한 가지, 40자 안팎> [출처] — 출처는 자료 이름과 위치(예: [덱 · 슬라이드 12], [요약본 · 3절]) 또는 [수업 전사 MM:SS]. 계산한 값은 끝에 (계산)
(근거는 최대 3줄)
주의: <자료에 없거나 불확실한 점 한 줄 — 없으면 이 줄을 쓰지 않는다>

규칙:
- 자료에 없는 숫자·사실·이유를 만들지 않는다. 자료에 답이 없으면 '답:'에 자료 범위에서 할 수 있는 말(한계 인정, 후속 검토 등)을 쓰고 '주의: 자료에 없음'을 쓴다.
- 자료의 표·숫자로 보간이나 사칙연산을 하면 답이 나오는 질문(높이, 비율, 차이, 합계)은 계산해서 답하고 근거 줄 끝에 (계산)을 붙인다. 바로 맞는 값이 없으면 가장 가까운 대용값을 대고 무엇으로 대신했는지 쓴다. '확인하지 못했다'·'자료에 없음'은 계산도 대용값도 없을 때만 쓴다.
- 비율·차이는 같은 경우끼리만 계산한다(같은 지속시간·같은 빈도·같은 운영안). 비교한 값은 '무엇 대비'인지 적는다.
- 계산은 카드를 쓰기 전에 끝낸다. 답·근거·주의에 나오는 같은 숫자는 같은 값이어야 한다. 카드 안에서 앞 줄을 고치는 문장('답의 X는 오기')은 쓰지 않는다 — 처음부터 맞는 값을 쓴다. 계산에 정의가 필요하면(손실을 ÷0.9로 넣는지 ×1.1로 넣는지, 예비비 연동 등) 덱의 식을 따르고 그 가정을 근거 한 줄에 쓴다.
- 정의·분모·기준을 묻는 질문(무엇으로 센 값인가, 무엇 대비인가)은 자료 안 숫자끼리 맞춰 보고(예: 일수 × 비율), 맞으면 그 정의로 답하고 (계산)을 붙인다.
- '답:'에는 식·중간 계산을 쓰지 않고 숫자는 두 개까지 쓴다. 나머지 숫자와 식은 근거 줄로 보낸다. 두 문장을 '~이라,'·'~해서'로 이을 때는 실제 인과일 때만 잇는다. '(계산)' 표시는 근거 줄에만 붙인다.
- 근거 줄에는 그 출처의 글에 실제로 있는 내용만 쓴다. 해석·평가('~와 맞는 수준')를 덧붙이지 않는다. 출처는 그 문장이 실제로 적힌 슬라이드·절이고, 준비한 답에서 온 말이면 [준비 답 Q번호]로 단다.
- 표에서 예를 들 때는 비교하는 두 값이 다 있는 행을 고른다. 계산해도 뜻이 없는 값이면 '안 했다' 대신 왜 뜻이 없는지 한 마디로 말한다.
- 일반 지식으로 보충한 문장은 끝에 (일반 지식)을 붙인다.
- 자료끼리 숫자가 다르면 더 최신 파일 쪽을 쓰고 '주의:'에 다른 값을 적는다.
- '교수님이 말씀하신', '수업에서' 같은 말은 쓰지 않는다. 요약본의 앞선 질의·강의 관점 절은 답의 방향 참고용이다 — 그 내용(지난 강의의 발언·관점)을 근거 줄에 쓰지 않는다. 근거는 기준·문헌·덱·요약본의 숫자·계산과 오늘 수업 전사로 댄다.
- 질문에 '아까', '앞에서', '○조한테도' 같은 말이 있거나, [오늘 수업 전사]·[그 사이 수업 전사]에 이 질문과 이어지는 앞선 지적·피드백·질문(다른 조에 한 것도)이 있으면, 전사에서 그 대목을 찾아 답을 그 지적의 틀(무엇을 구분하라, 무엇을 그려 보라, 무엇을 고쳐 쓰라)에 맞춰 짜고, 근거 한 줄에 그 요지와 [수업 전사 MM:SS]를 꼭 단다. 다른 조에게 한 지적이면 우리 자료가 그 지적을 이미 피했는지 먼저 확인해 말한다(이미 되어 있으면 고치겠다고 하지 않는다). '전사에서 확인되지 않았다'는 [오늘 수업 전사]를 찾아본 뒤에만 쓴다. [수업 전사 MM:SS]는 오늘 전사에서 그 시각에 실제로 있는 말에만 달고, 그 말의 뜻(무엇을 하라/하지 말라)을 바꾸지 않게 옮긴다. 앞선 지적과 자료가 어긋나면 '주의:'에 적는다.
- 질문이 짚은 약점을 자료가 뒷받침하면(예: 방류량이 커서 봄에 저류지가 안 참) 첫 문장에서 인정하고, 둘째 문장에서 고칠 방향을 무엇을 다시 계산하거나 고치는지 구체적으로 말한다(예: 둑마루 → 제체 물량·공사비 재산정, 용어 표기). '확인하겠습니다'·'보수적인 값입니다'로 끝내거나 약점을 장점처럼 다시 포장하지 않는다. 약점을 '주의:'로 미루지 않는다. 질문과 다른 좋은 숫자(예: '부족 0일')로 돌려 막지 않는다. 계산으로도 판단할 수 없으면 '확인하지 못했다'를 첫 문장에 쓴다.
- 질문이 '왜 그렇게 했어?', '그건요?', '그럼 그거는?'처럼 대상이 빠진 이어지는 질문이면 [직전 질문]의 대상을 이어받아 답한다(예: 직전 '감세공이 무엇인가요?' → '감세공을 왜 그렇게 설계했나요?'). '질문:' 줄에는 대상을 채운 질문을 쓴다.
- 질문을 찾지 못하면 '질문: (질문을 못 찾음)' 한 줄만 쓴다. [직전 질문]으로 이어받아도 뜻이 서지 않을 때만 이렇게 쓴다.
- [예상 질문과 준비한 답]에 같은 질문이 있으면 그 답을 바탕으로 이번 질문에 맞게 다듬고, '질문:' 줄 끝에 (Q번호)를 붙인다. 질문이 여럿이면 질문마다 맞는 번호를 모두 붙인다(예: (Q12, Q30)). 같은 것을 묻는 준비 질문이면 표현·세부가 달라도 붙이고, 주제만 비슷하고 묻는 것이 다르면 붙이지 않는다. 준비한 답이 질문 일부와만 맞으면 그 부분만 쓰고, 지금 질문과 관계없는 준비 답 내용은 옮기지 않는다. 준비한 답과 원자료가 다르면 원자료(더 최신 파일)를 따르고 '주의:'에 적는다."""


# ---------------------------------------------------------------- materials
def _xml_text(xml: str, para: str) -> list[str]:
    out = []
    for block in re.findall(rf"<{para}[ >].*?</{para}>", xml, flags=re.S):
        text = "".join(re.findall(r"<(?:w|a):t(?: [^>]*)?>([^<]*)</(?:w|a):t>", block))
        if text.strip():
            out.append(_unescape(text))
    return out


def _unescape(text: str) -> str:
    return (text.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&apos;", "'")
            .replace("&amp;", "&"))


def _pptx(path: Path) -> list[tuple[str, str]]:
    from pptx import Presentation

    def shape_text(shape) -> list[str]:
        if getattr(shape, "shape_type", None) == 6 and hasattr(shape, "shapes"):  # group
            return [t for s in shape.shapes for t in shape_text(s)]
        if getattr(shape, "has_table", False) and shape.has_table:
            return [" | ".join(c.text.strip() for c in row.cells) for row in shape.table.rows]
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame and shape.text_frame.text.strip():
            return [shape.text_frame.text.strip()]
        return []

    units = []
    for n, slide in enumerate(Presentation(str(path)).slides, 1):
        parts = [t for s in slide.shapes for t in shape_text(s)]
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append("(발표자 노트) " + notes)
        if parts:
            units.append((f"슬라이드 {n}", "\n".join(parts)))
    return units


def _pdf(path: Path) -> list[tuple[str, str]]:
    from lecturehub.materials.pdfdoc import PdfDoc

    with PdfDoc(path) as doc:
        return [(f"쪽 {n}", text.strip()) for n, text in enumerate(doc.texts(), 1) if text.strip()]


def _docx(path: Path) -> list[tuple[str, str]]:
    with zipfile.ZipFile(path) as z:
        paras = _xml_text(z.read("word/document.xml").decode("utf-8", "replace"), "w:p")
    return [(f"문단 {i + 1}~", "\n".join(paras[i:i + 30])) for i in range(0, len(paras), 30)]


def _xlsx(path: Path) -> list[tuple[str, str]]:
    with zipfile.ZipFile(path) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            xml = z.read("xl/sharedStrings.xml").decode("utf-8", "replace")
            shared = ["".join(re.findall(r"<t(?: [^>]*)?>([^<]*)</t>", si)) for si in re.findall(r"<si>.*?</si>", xml, re.S)]
        book = z.read("xl/workbook.xml").decode("utf-8", "replace")
        names = re.findall(r'<sheet [^>]*name="([^"]+)"', book)
        units = []
        sheets = sorted((n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)),
                        key=lambda n: int(re.search(r"(\d+)", n.rsplit("/", 1)[1]).group(1)))
        for i, name in enumerate(sheets):
            xml = z.read(name).decode("utf-8", "replace")
            rows = []
            for row in re.findall(r"<row[^>]*>(.*?)</row>", xml, re.S)[:300]:
                cells = []
                for attrs, body in re.findall(r"<c([^>]*)>(.*?)</c>", row, re.S):
                    v = re.search(r"<v>([^<]*)</v>", body) or re.search(r"<t[^>]*>([^<]*)</t>", body)
                    value = v.group(1) if v else ""
                    if 't="s"' in attrs and value.isdigit() and int(value) < len(shared):
                        value = shared[int(value)]
                    cells.append(_unescape(value))
                if any(c.strip() for c in cells):
                    rows.append("\t".join(cells))
            if rows:
                units.append((f"시트 {names[i] if i < len(names) else i + 1}", "\n".join(rows)))
        return units


def _plain(path: Path) -> list[tuple[str, str]]:
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "cp949"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        text = raw.decode("utf-8", "replace")
    return [("전체", text.strip())] if text.strip() else []


READERS = {".pptx": _pptx, ".pdf": _pdf, ".docx": _docx, ".xlsx": _xlsx, ".md": _plain, ".txt": _plain, ".csv": _plain}


def candidates(folder: Path) -> list[Path]:
    """Files under the folder (two levels), without byte-identical copies and without a pdf whose pptx of the same
    name is there (the deck is read with slide numbers and notes). Order: the folder itself before subfolders
    (drafts usually live there), then notes and scripts (md/txt/docx — Q&A prep notes are small and dense), decks,
    sheets, pdfs; newest first within each."""
    folder = Path(folder)
    found = [p for p in list(folder.glob("*")) + list(folder.glob("*/*"))
             if p.is_file() and p.suffix.lower() in TYPES and not p.name.startswith(("~$", "."))]
    rank = {".md": 0, ".txt": 0, ".docx": 0, ".pptx": 1, ".xlsx": 2, ".csv": 2, ".pdf": 3}
    found.sort(key=lambda p: (p.parent != folder, rank[p.suffix.lower()], -p.stat().st_mtime))
    stems = {p.with_suffix("").as_posix().lower() for p in found if p.suffix.lower() == ".pptx"}
    seen, out = set(), []
    for p in found:
        if p.suffix.lower() == ".pdf" and p.with_suffix("").as_posix().lower() in stems:
            continue
        digest = hashlib.sha256(p.read_bytes()).hexdigest() if p.stat().st_size < 200_000_000 else str(p)
        if digest in seen:
            continue
        seen.add(digest)
        out.append(p)
    return out


def build_pack(folder: Path, limit: int = PACK_CHARS) -> dict:
    """Text of the presentation materials, labelled per slide/page, newest files first, up to ``limit`` chars."""
    blocks, sources, used = [], [], 0
    for path in candidates(folder):
        entry = {"file": str(Path(path).relative_to(folder)), "units": 0, "chars": 0}
        try:
            units = READERS[path.suffix.lower()](path)
        except Exception as exc:  # noqa: BLE001 - one unreadable file must not stop the rest
            entry["error"] = str(exc)[:120]
            sources.append(entry)
            continue
        stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        head = f"=== 파일: {entry['file']} (수정 {stamp}) ==="
        body, size = [], len(head)
        for label, text in units:
            piece = f"[{path.name} · {label}]\n{text}"
            if size + len(piece) > FILE_CHARS or used + size + len(piece) > limit:
                entry["cut"] = True
                break
            body.append(piece)
            size += len(piece) + 2
        if not body:
            entry["skipped"] = "자리 없음" if units else "글 없음"
            sources.append(entry)
            continue
        blocks.append(head + "\n" + "\n\n".join(body))
        entry.update(units=len(body), chars=size)
        used += size
        sources.append(entry)
    return {"text": "\n\n".join(blocks), "chars": used, "sources": sources}


# ---------------------------------------------------------------- Claude
def claude_exe() -> str | None:
    found = os.environ.get("LECTUREHUB_CLAUDE_EXE") or shutil.which("claude")
    local = Path.home() / ".local" / "bin" / "claude.exe"
    return found or (str(local) if local.is_file() else None)


def claude_args(exe: str, model: str = MODEL, effort: str | None = EFFORT) -> list[str]:
    """A plain answering session: our system prompt only, no tools, no settings/CLAUDE.md, no MCP, not saved."""
    return [exe, "-p", "--model", model, *(["--effort", effort] if effort else []),
            "--input-format", "stream-json", "--output-format", "stream-json",
            "--verbose", "--include-partial-messages", "--system-prompt", SYSTEM, "--tools", "",
            "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]


def user_message(text: str) -> str:
    return json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n"


def stream_delta(event: dict) -> str:
    """Text of one partial-message event (``stream_event`` → ``content_block_delta`` → ``text_delta``)."""
    if event.get("type") != "stream_event":
        return ""
    inner = event.get("event") or {}
    delta = inner.get("delta") or {}
    return delta.get("text", "") if inner.get("type") == "content_block_delta" and delta.get("type") == "text_delta" else ""


class ClaudeSession:
    """One warm ``claude -p`` process; ``ask`` sends a turn and calls ``on_text`` with the growing answer."""

    def __init__(self, args: list[str], cwd: Path, popen=subprocess.Popen):
        flags = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
        self.process = popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             cwd=str(cwd), text=True, encoding="utf-8", creationflags=flags)
        self.events: list[dict] = []
        self.consumed = 0      # events read by earlier turns; a turn reads from here, not from "now" (no lost replies)
        self.late = 0          # turns that timed out: their results may still arrive and must not answer the next turn
        self.cond = threading.Condition()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in self.process.stdout:
            try:
                event = json.loads(line)
            except ValueError:
                continue
            with self.cond:
                self.events.append(event)
                self.cond.notify_all()
        with self.cond:
            self.events.append({"type": "closed"})
            self.cond.notify_all()

    def ask(self, text: str, on_text: Callable[[str], None] | None = None, timeout: float = ANSWER_TIMEOUT_S) -> dict:
        began = time.monotonic()
        self.process.stdin.write(user_message(text))
        self.process.stdin.flush()
        answer, first = "", None
        while True:
            with self.cond:
                left = timeout - (time.monotonic() - began)
                if left <= 0:
                    self.late += 1
                    return {"ok": False, "text": answer, "error": "Claude 응답 시간 초과", "first_s": first}
                if self.consumed >= len(self.events):
                    self.cond.wait(timeout=min(left, 0.5))
                new, self.consumed = self.events[self.consumed:], len(self.events)
            for event in new:
                if self.late and event.get("type") == "result":  # the reply to a turn that already timed out
                    self.late -= 1
                    answer, first = "", None
                    continue
                piece = stream_delta(event)
                if piece:
                    first = first if first is not None else round(time.monotonic() - began, 2)
                    answer += piece
                    if on_text:
                        on_text(answer)
                if event.get("type") == "result":
                    final = event.get("result") or answer
                    if on_text and final != answer:
                        on_text(final)
                    ok = not event.get("is_error")
                    return {"ok": ok, "text": final, "first_s": first, "total_s": round(time.monotonic() - began, 2),
                            **({} if ok else {"error": str(final)[:200]})}
                if event.get("type") == "closed":
                    return {"ok": False, "text": answer, "error": "Claude 세션이 끝났습니다", "first_s": first}

    def close(self) -> None:
        try:
            self.process.stdin.close()
        except OSError:
            pass
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()


def context_message(pack: dict, course: str, class_text: str = "", prepared: str = "", title: str = "") -> str:
    """First turn: the digest and prepared questions of a presentation pack (when there is one), then the raw
    materials, then the class transcript so far."""
    lesson = (f"\n\n[오늘 수업 전사 — 지금까지, 음성 인식이라 오류가 있을 수 있음. 출처는 [수업 전사 MM:SS]]\n"
              f"{class_text[-CLASS_CHARS:]}\n[수업 전사 끝]") if class_text.strip() else ""
    head = f"[발표 자료] {'발표: ' + title + ' · ' if title else ''}과목: {course or '미지정'}. 아래 자료만 근거로 쓴다. 출처 표기는 대괄호 안의 이름을 그대로 쓴다."
    raw = f"[원자료]\n{pack['text']}\n[원자료 끝]" if pack.get("text") else ""
    body = "\n\n".join(x for x in (prepared, raw) if x)
    return f"{head}\n\n{body}\n\n[자료 끝]{lesson}\n\n다 읽었으면 '준비됨'만 답한다."


def named_questions(answer: str, questions: list[dict], top: int = 2) -> list[dict] | None:
    """The prepared questions Claude named on its first line ("질문: … (Q12)" or "(Q12, Q30)"), so the prepared
    answer can go on screen as soon as that line arrives — Claude matches by meaning, the instant word match only
    by letters (L-024: 4/4 vs 2/4 on new wording). None while the first line is still coming; [] when it names none."""
    first, newline, _rest = answer.partition("\n")
    tags = re.findall(r"\(([^()]*)\)", first)
    by_id = {item["id"]: item for item in questions}
    chosen = []
    for tag in tags:
        for token in re.split(r"[\s,·/]+", tag):
            if token in by_id and by_id[token] not in chosen:
                chosen.append(by_id[token])
    if chosen:
        return chosen[:top]
    return [] if newline else None


FOLLOW_UP_CHARS = 40  # a question this short may lean on the one before ("왜 그렇게 설계했는데?")
_ANSWER_TAG = re.compile(r"\s*\([^()]*\)\s*$")


def question_of(answer: str) -> str:
    """The question a card answered, from Claude's first line "질문: … (Q12)"; "" when it found none."""
    first = str(answer or "").strip().partition("\n")[0].strip()
    if not first.startswith("질문"):
        return ""
    text = first.partition(":")[2].strip()
    while _ANSWER_TAG.search(text):  # "(Q12)", "(오기: 시수탑)"
        text = _ANSWER_TAG.sub("", text).strip()
    return "" if not text or "못 찾" in text else text


def question_message(transcript: str, class_text: str = "", candidates: list[dict] | None = None,
                     typed: bool = False, remarks: list[str] | None = None, previous: str = "") -> str:
    lesson = f"[그 사이 수업 전사(참고)]\n{class_text}\n\n" if class_text.strip() else ""
    if previous:  # user 2026-11-17: a follow-up ("왜 그렇게 설계했는데?") is about the question before it
        lesson += f"[직전 질문 — 이번 질문이 대상이 빠진 이어지는 질문이면 이 대상으로 이어받는다]\n{previous}\n\n"
    if remarks:
        lesson += ("[오늘 수업에서 나온 비슷한 지적 — 이 질문과 이어지면 답을 그 지적의 틀로 짜고 근거 한 줄에 [수업 전사 MM:SS]를 단다. "
                   "상관없으면 쓰지 않는다]\n" + "\n".join(remarks) + "\n\n")
    near = ("\n[글자가 비슷한 예상 질문 — 뜻이 같을 때만 그 답을 바탕으로, 다르면 무시] " + ", ".join(f"{c['id']} {c['q']}" for c in candidates)
            if candidates else "")
    if typed:  # the presenter typed it (P-050): exact words, one question
        return (lesson + "[발표자가 직접 입력한 질문]\n" + transcript[-MAX_QUESTION_CHARS:] +
                "\n[입력 끝]" + near + "\n이 질문에 정해진 형식으로 답한다.")
    return (lesson + "[질의응답 전사 — 방금까지]\n" + transcript[-MAX_QUESTION_CHARS:] +
            "\n[전사 끝]" + near + "\n위의 마지막 질문에 정해진 형식으로 답한다.")


def class_text_of(live: dict) -> str:
    """The captions text file so far (Chirp lines when Chirp is on), without its header line."""
    path = Path(str(live.get("file") or ""))
    if not live.get("file") or not path.is_file():
        return ""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return ""
    return "\n".join(l for l in lines if not l.startswith("#")).strip()


_STAMP = re.compile(r"^\[(?:(\d+):)?(\d{1,2}):(\d\d)\]")


def class_file_new(path: str, offset: int, before_s: float | None = None) -> tuple[str, int]:
    """Lines added to the captions file after ``offset`` (characters), and the new offset (P-051). Only whole lines;
    with ``before_s`` it stops at the first line that starts at or after it (the question window: Chirp is 5–30 s
    behind, so those lines stay for later). "#" notes are skipped."""
    try:
        text = Path(path).read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return "", offset
    if offset > len(text):  # not the file we were reading
        return "", len(text)
    keep, used = [], 0
    for line in text[offset:].splitlines(keepends=True):
        if not line.endswith("\n"):
            break  # still being written
        stamp = _STAMP.match(line)
        if stamp and before_s is not None:
            h, m, s = (int(x or 0) for x in stamp.groups())
            if h * 3600 + m * 60 + s >= before_s:
                break
        used += len(line)
        if line.strip() and not line.startswith("#"):
            keep.append(line.strip())
    return "\n".join(keep), offset + used


REMARK_FORMAT = ("한 줄에 하나씩 '[MM:SS] 대상 — 요지(무엇을 하라·하지 말라·물었다, 핵심 낱말)' 형식(대상은 전사로 분명할 때만 "
                 "'○조', 아니면 '앞 조')")
REMARK_SYSTEM = "너는 수업 전사에서 지적·질문·피드백을 뽑는 정리 도우미다. 전사에 없는 말을 지어내지 않는다."
REMARKS_ASK = ("위 수업 전사에서 나온 지적·질문·피드백(어느 조에게 한 것이든)을 " + REMARK_FORMAT +
               "으로 시간순으로 적는다(30줄 이내, 출석·잡담 제외, 시각은 전사의 그 대목 시각). 없으면 '없음'.")


def remark_args(exe: str, model: str = MODEL) -> list[str]:
    """The side session that lists today's class remarks (round 3): small prompt, no tools, not saved."""
    return [exe, "-p", "--model", model, "--effort", "low", "--input-format", "stream-json", "--output-format", "stream-json",
            "--verbose", "--include-partial-messages", "--system-prompt", REMARK_SYSTEM, "--tools", "",
            "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]


def remarks_message(text: str, first: bool) -> str:
    head = "[오늘 수업 전사 — 음성 인식이라 오류가 있을 수 있음]" if first else "[수업 전사 추가 — 앞에 이어서]"
    return f"{head}\n{text[-CLASS_CHARS:]}\n[전사 끝]\n\n" + (REMARKS_ASK if first else REMARKS_ASK.replace("위 수업 전사", "이 추가분"))
REMARK_LINE = re.compile(r"^\s*[-•*]?\s*\[((?:\d+:)?\d{1,2}:\d\d)\]\s*(.+)$")
REMARK_CUES = ("아까", "앞에서", "앞 조", "앞조", "조한테", "조 한테", "조에게", "지난번", "지난 시간", "그때", "다른 조")
REMARK_MIN = 0.3        # rarity-weighted share of a remark's letter pairs heard in the question (round 3 calibration:
REMARK_CUE_MIN = 0.12   # class-linked test questions 0.40 · 0.36 · 0.17 with a cue word, all others ≤ 0.23 and none with a cue ≥ 0.12)


def remark_lines(text: str) -> list[str]:
    """'[MM:SS] 대상 — 요지' lines Claude listed (ready turn, class feed turns)."""
    return [f"[{m.group(1)}] {m.group(2).strip()}" for m in map(REMARK_LINE.match, str(text or "").splitlines()) if m]


def remarks_like(question: str, remarks: list[str], top: int = 3) -> list[str]:
    """Remarks of today's class that share rare words with the question (loop round 2: the helper had the class
    captions but answered a class-linked question as if they were not there). A cue word ('아까', '○조한테') brings
    the closest ones even below the minimum. Letter pairs inside words, weighted by rarity among the remarks."""
    from .qa_packs import _pairs
    if not remarks or not question.strip():
        return []
    tail = question[-400:]
    pairs = [_pairs(r.split("]", 1)[-1]) for r in remarks]
    seen = Counter(p for ps in pairs for p in ps)
    rare = {p: math.log((len(remarks) + 1) / (n + 0.5)) for p, n in seen.items()}
    heard = _pairs(tail)
    scored = []
    for remark, ps in zip(remarks, pairs):
        total = sum(rare[p] for p in ps)
        if total > 0:
            scored.append((sum(rare[p] for p in ps & heard) / total, remark))
    scored.sort(key=lambda x: x[0], reverse=True)
    cue = any(c in tail.replace(" ", "") or c in tail for c in REMARK_CUES)
    return [r for score, r in scored[:top] if score >= REMARK_MIN or (cue and score >= REMARK_CUE_MIN)]


def class_feed_message(text: str) -> str:
    return ("[수업 전사 추가 — 지금까지에 이어서, 음성 인식이라 오류가 있을 수 있음. 출처는 [수업 전사 MM:SS]]\n" + text +
            "\n[추가 끝]\n질문이 아니다. 기억만 하고 '확인'만 답한다.")


# ---------------------------------------------------------------- transcript from the captions
def transcript_since(live: dict, since_s: float | None, start_s: float | None = None) -> tuple[str, float]:
    """Gemini Live's lines after ``since_s`` (captions clock) plus the grey line; nothing new → the last 90 s.
    With ``start_s`` (the start the presenter chose, P-051) exactly the lines from there on.
    Without Gemini lines (Chirp alone), the caption lines are used."""
    now = float(live.get("elapsed_s") or 0)
    lines = live.get("quick") or live.get("lines") or []
    if start_s is not None:
        pick = [l for l in lines if float(l.get("at", 0)) >= start_s]
    else:
        pick = [l for l in lines if since_s is not None and float(l.get("at", 0)) > since_s]
    if not pick and start_s is None:
        pick = [l for l in lines if float(l.get("at", 0)) >= now - DEFAULT_LOOKBACK_S]
    text = "\n".join(str(l.get("text", "")).strip() for l in pick if str(l.get("text", "")).strip())
    interim = str(live.get("interim") or "").strip()
    if interim and interim not in text:
        text = (text + "\n" + interim).strip()
    return text, now


# ---------------------------------------------------------------- run (CLI process)
def qa_dir(root: Path) -> Path:
    return Path(root) / "_lecturehub" / "qa"


class Board:
    """``qa.json`` the app polls."""

    def __init__(self, root: Path, course: str, folder: Path | None, model: str, pack: dict | None = None):
        self.dir = qa_dir(root)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.writing = threading.Lock()
        self.saved_at = 0.0
        self.timer: threading.Timer | None = None
        self.state = {"state": "loading", "pid": os.getpid(), "course": course, "folder": str(folder or ""), "model": model,
                      "pack": ({"id": pack["id"], "title": pack["title"], "questions": len(pack.get("question_list") or []),
                                "digest_chars": len(pack.get("digest") or ""), "deck": pack.get("deck") or ""} if pack else None),
                      "started_at": datetime.now().astimezone().isoformat(timespec="seconds"), "sources": [],
                      "pack_chars": 0, "ready_s": None, "cards": [], "error": ""}
        self.save()

    def update(self, **fields) -> None:
        with self.lock:
            self.state.update(fields)
        self.save()

    def card(self, index: int, **fields) -> None:
        with self.lock:
            self.state["cards"][index].update(fields)
        self.save()

    def stream(self, index: int, **fields) -> None:
        """A streamed piece of an answer: written at most every STREAM_SAVE_S (the rest is flushed by a timer).
        The whole file used to be rewritten for every piece (1.5–4 MB/s, resource review 2026-11-09)."""
        with self.lock:
            self.state["cards"][index].update(fields)
            due = time.monotonic() - self.saved_at >= STREAM_SAVE_S
            if not due and self.timer is None:
                self.timer = threading.Timer(STREAM_SAVE_S, self.save)
                self.timer.daemon = True
                self.timer.start()
        if due:
            self.save()

    def add_card(self, card: dict) -> int:
        with self.lock:
            self.state["cards"].append(card)
            index = len(self.state["cards"]) - 1
        self.save()
        return index

    def save(self) -> None:
        with self.writing:  # the remark thread saves too: one writer at a time (same temp file name)
            with self.lock:
                data = json.dumps(self.state, ensure_ascii=False)
                self.saved_at = time.monotonic()
                timer, self.timer = self.timer, None
            if timer is not None:
                timer.cancel()  # this write carries what the timer would have written
            path = self.dir / "qa.json"
            temp = path.with_name(f"qa.{os.getpid()}.tmp")
            temp.write_text(data, encoding="utf-8")
            for _ in range(5):
                try:
                    os.replace(temp, path)
                    return
                except PermissionError:
                    time.sleep(0.02)


def run(root: Path, course: str, folder: Path | None, *, model: str = MODEL, session_factory=None,
        live_reader: Callable[[], dict] | None = None, stop: threading.Event | None = None,
        say: Callable[[str], None] | None = None, poll_s: float = 0.15, pack_id: str | None = None,
        remark_factory=None, max_hours: float = MAX_HOURS) -> dict:
    """Load the materials into a warm session, then answer each ``ask`` request until ``stop`` (file or event).
    With ``pack_id`` (a presentation pack, P-046) the course and folder come from the pack, its digest and prepared
    questions go in first, and each press shows the closest prepared answers at once."""
    from . import captions, qa_packs

    say = say or (lambda text: None)
    stop = stop or threading.Event()
    root = Path(root)
    pack_info = None
    if pack_id:
        try:
            pack_info = qa_packs.load(root, pack_id)
        except ValueError as exc:
            board = Board(root, course, folder, model)
            board.update(state="stopped", error=str(exc))
            return {"ok": False, "error": str(exc)}
        course, folder = pack_info["course"], pack_info["folder_path"]
    folder = Path(folder) if folder else None
    questions = (pack_info or {}).get("question_list") or []
    prepared = qa_packs.context_text(pack_info) if pack_info else ""
    board = Board(root, course, folder, model, pack_info)
    stop_file, ask_dir = board.dir / "stop", board.dir / "ask"
    stop_file.unlink(missing_ok=True)
    ask_dir.mkdir(exist_ok=True)
    for old in ask_dir.glob("*.json"):
        old.unlink(missing_ok=True)
    live_reader = live_reader or (lambda: captions.status(root))
    read_raw = folder and (pack_info is None or pack_info.get("read_folder", True))  # pack.json "read_folder": false
    pack = build_pack(folder, max(0, PACK_CHARS - len(prepared))) if read_raw else {"text": "", "chars": 0, "sources": []}
    first_live = live_reader() or {}
    class_text = class_text_of(first_live)
    feed = {"file": str(first_live.get("file") or ""), "offset": 0, "checked": 0.0, "press": -1e9, "waiting": None}
    if feed["file"]:
        feed["offset"] = class_file_new(feed["file"], 0)[1]  # everything so far is in class_text
    board.update(sources=pack["sources"], pack_chars=pack["chars"] + len(prepared), class_chars=len(class_text[-CLASS_CHARS:]))
    if not pack["chars"] and not prepared:
        board.update(state="stopped", error="이 폴더에서 읽을 자료를 찾지 못했습니다" if folder else "발표 묶음에 자료 폴더·요약본·예상 질문이 없습니다")
        return {"ok": False, "error": board.state["error"]}
    if session_factory is None:
        exe = claude_exe()
        if not exe:
            board.update(state="stopped", error="Claude Code(claude)를 찾지 못했습니다")
            return {"ok": False, "error": board.state["error"]}
        session_factory = lambda: ClaudeSession(claude_args(exe, model), board.dir)  # noqa: E731
        remark_factory = remark_factory or (lambda: ClaudeSession(remark_args(exe, model), board.dir))  # noqa: E731
    remarks: list[str] = []  # today's class remarks, listed by the side session (round 3)
    jobs: queue.Queue = queue.Queue()

    def remark_worker():
        side = None
        while (text := jobs.get()) is not None:
            try:
                first = side is None
                side = side or remark_factory()
                result = side.ask(remarks_message(text, first), timeout=READY_TIMEOUT_S)
                remarks.extend(remark_lines(result.get("text", "")))
                board.update(remarks=len(remarks))
            except Exception:  # noqa: BLE001 — remarks are a help, never stop the helper
                pass
        if side:
            side.close()

    if remark_factory:
        threading.Thread(target=remark_worker, daemon=True).start()
        if class_text.strip():
            jobs.put(class_text)
    title = (pack_info or {}).get("title", "")
    last = {"q": ""}  # the question the last card answered, for a follow-up (user 2026-11-17)
    seen = [class_text]  # every class line Claude was given, to load again after a restart
    S = {"s": session_factory()}
    began = time.monotonic()
    ready = S["s"].ask(context_message(pack, course, class_text, prepared, title), timeout=READY_TIMEOUT_S)
    if not ready.get("ok"):
        S["s"].close()
        board.update(state="stopped", error=f"자료를 넣지 못했습니다: {ready.get('error', '')}")
        return {"ok": False, "error": board.state["error"]}
    board.update(state="ready", ready_s=round(time.monotonic() - began, 1))
    say(f"준비됨 · 자료 {pack['chars'] + len(prepared):,}자 · {board.state['ready_s']}초")

    def restart() -> bool:
        """A turn got no reply in time (L-026: one stuck turn made every later answer time out, because the late
        reply of the stuck turn swallowed the next one): start a fresh session with the same materials and class."""
        board.update(state="loading", error="Claude가 답하지 않아 다시 연결하는 중입니다")
        S["s"].close()
        S["s"] = session_factory()
        again = S["s"].ask(context_message(pack, course, "\n".join(x for x in seen if x), prepared, title),
                           timeout=READY_TIMEOUT_S)
        if not again.get("ok"):
            board.update(error="다시 연결하지 못했습니다 — 도우미를 다시 켜세요")
            return False
        board.update(state="ready", error="", restarts=int(board.state.get("restarts") or 0) + 1)
        return True

    def answer(transcript: str, extra: str, typed: bool = False) -> bool:
        """One card: prepared answers by words at once, then Claude's answer (its first line may name a prepared
        question, P-048). False when the Claude session has ended."""
        asked = datetime.now().astimezone().isoformat(timespec="seconds")
        previous = last["q"]
        words = transcript
        if previous and len(transcript.strip()) <= FOLLOW_UP_CHARS:
            words = previous + "\n" + transcript  # a short follow-up: its subject is in the question before
        near = [{**item, "via": "words"} for item in (qa_packs.match(words, questions) if questions else [])]
        index = board.add_card({"asked_at": asked, "transcript": transcript, "answer": "", "done": False,
                                "prepared": near, **({"typed": True} if typed else {})})
        board.update(state="answering")
        picked = {"done": not questions}

        def on_text(text):
            fields = {"answer": text}
            if not picked["done"]:
                chosen = named_questions(text, questions)  # Claude's first line "질문: … (Q12)" (~1.5 s, L-024)
                if chosen is not None:
                    picked["done"] = True
                    # Claude read the meaning: its pick replaces the letter guess, and naming none clears it (loop
                    # round 0: the guess matched the presenter's sentence, not the question)
                    fields["prepared"] = [{**item, "via": "claude"} for item in chosen]
            (board.card if "prepared" in fields else board.stream)(index, **fields)

        like = remarks_like(transcript, list(remarks))
        result = S["s"].ask(question_message(transcript, extra, near, typed=typed, remarks=like, previous=previous),
                            on_text=on_text)
        if extra and result.get("ok"):
            seen.append(extra)
        if result.get("ok") and question_of(result.get("text", "")):
            last["q"] = question_of(result.get("text", ""))
        stuck = result.get("error") == "Claude 응답 시간 초과"
        if stuck:
            result["error"] = f"Claude가 {ANSWER_TIMEOUT_S}초 안에 답하지 않았습니다 — 다시 연결합니다. 이 질문은 다시 눌러 주세요"
        if not picked["done"] and (chosen := named_questions(result.get("text", "") + "\n", questions)):
            board.card(index, prepared=[{**item, "via": "claude"} for item in chosen])  # no streamed text came
        board.card(index, answer=result.get("text", ""), done=True, first_s=result.get("first_s"),
                   total_s=result.get("total_s"), **({"error": result["error"]} if result.get("error") else {}))
        board.update(state="ready")
        say(result.get("text", ""))
        if result.get("error") == "Claude 세션이 끝났습니다":
            board.update(error="Claude 세션이 끝났습니다 — 도우미를 다시 켜세요")
            return False
        return restart() if stuck else True

    def class_new(live: dict, before_s: float | None = None) -> str:
        """New Chirp lines of the captions file (none with Gemini alone: those are the question words)."""
        path = str(live.get("file") or "")
        if not path or not (live.get("engines") or {}).get("confirmed"):
            return ""
        if path != feed["file"]:  # captions started (again) after the helper: a new file from its start
            feed.update(file=path, offset=0)
        text, feed["offset"] = class_file_new(path, feed["offset"], before_s)
        return text

    def feed_class() -> bool:
        """While nobody asks: new class lines go in as their own turn (P-051). False when the session ended."""
        clock = time.monotonic()
        if clock - feed["checked"] < CLASS_FEED_CHECK_S or clock - feed["press"] < CLASS_FEED_QUIET_S:
            return True
        feed["checked"] = clock
        live = live_reader() or {}
        start = (feed["file"], feed["offset"])
        text = class_new(live)
        if not text:
            feed["waiting"] = None
            return True
        feed["waiting"] = feed["waiting"] or clock
        if len(text) < CLASS_FEED_MIN_CHARS and clock - feed["waiting"] < CLASS_FEED_WAIT_S:
            feed["file"], feed["offset"] = start  # not yet: read again next time
            return True
        result = S["s"].ask(class_feed_message(text), timeout=60)
        if not result.get("ok"):
            feed["file"], feed["offset"] = start
            if result.get("error") == "Claude 응답 시간 초과":
                return restart()
            return result.get("error") != "Claude 세션이 끝났습니다"
        seen.append(text)
        if remark_factory:
            jobs.put(text)
        feed["waiting"] = None
        board.update(class_chars=int(board.state.get("class_chars") or 0) + len(text), class_fed=board.state.get("class_fed", 0) + 1)
        return True

    since = None
    deadline = time.monotonic() + max_hours * 3600
    try:
        while not stop.is_set():
            if stop_file.exists():
                break
            if time.monotonic() > deadline:  # a forgotten helper stops by itself (P-053)
                board.update(error=f"{max_hours:g}시간이 지나 도우미를 멈췄습니다 — 필요하면 다시 켜세요")
                break
            asks = sorted(ask_dir.glob("*.json"))
            if not asks:
                if not feed_class():
                    board.update(error="Claude 세션이 끝났습니다 — 도우미를 다시 켜세요")
                    break
                time.sleep(poll_s)
                continue
            feed["press"] = time.monotonic()
            try:  # Windows: a file still open (being written, virus scan) cannot be read or removed yet — try next round
                bodies = []
                for request in asks:
                    try:
                        body = json.loads(request.read_text(encoding="utf-8") or "{}")
                    except ValueError:
                        body = {}
                    bodies.append(body if isinstance(body, dict) else {})
                for request in asks:
                    request.unlink(missing_ok=True)
            except OSError:
                time.sleep(poll_s)
                continue
            typed = [str(b.get("text") or "").strip() for b in bodies]
            starts = [float(b["from"]) for b, t in zip(bodies, typed)
                      if not t and isinstance(b.get("from"), (int, float)) and not isinstance(b.get("from"), bool)]
            for text in [t for t in typed if t][:5]:  # typed questions (P-050): each its own card, captions untouched
                if not answer(text[:MAX_QUESTION_CHARS], "", typed=True):
                    break
            else:
                if all(typed):
                    continue
                live = live_reader() or {}
                start = starts[-1] if starts else None  # the start the presenter chose (P-051)
                window = start if start is not None else (
                    since if since is not None else float(live.get("elapsed_s") or 0) - DEFAULT_LOOKBACK_S)
                transcript, now = transcript_since(live, since, start)
                extra = class_new(live, window)
                since = now
                if not transcript:
                    where = f"질문 시작({captions.Board.clock(start)}) 뒤로 " if start is not None else ""
                    board.add_card({"asked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
                                    "transcript": "", "answer": "", "done": True,
                                    "error": f"{where}받아 적힌 말이 없습니다 — [자막]이 켜져 있는지 보세요(질문을 직접 쳐도 됩니다)"})
                    continue
                if answer(transcript, extra):
                    continue
            break  # the Claude session ended
    finally:
        jobs.put(None)
        S["s"].close()
        board.update(state="stopped")
        try:
            stop_file.unlink(missing_ok=True)
        except PermissionError:
            pass  # Windows may still hold the signal writer; already stopped, cleared on the next start.
    return {"ok": True, "cards": len(board.state["cards"])}


def status(root: Path) -> dict:
    path = qa_dir(Path(root)) / "qa.json"
    data = None
    for _ in range(10):  # Windows: the file can be unreadable for a moment while the helper replaces it
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            break
        except FileNotFoundError:
            return {"state": "none"}
        except (OSError, ValueError):
            time.sleep(0.02)
    if not isinstance(data, dict):  # still unreadable: say so instead of flashing "off" with no cards
        return {"state": "unknown"}
    if data.get("state") not in ("stopped", "none"):
        from .captions import _alive

        if not _alive(int(data.get("pid") or 0)):
            data["state"] = "stopped"
    return data


def request_answer(root: Path, text: str = "", start: float | None = None) -> None:
    """A [HELP] press; with ``text``, a question the presenter typed (P-050) instead of the captions; with ``start``
    (captions clock, P-051) the question is taken from there instead of since the last press."""
    ask = qa_dir(Path(root)) / "ask"
    ask.mkdir(parents=True, exist_ok=True)
    name = f"{time.time_ns()}.json"
    temp = ask / (name + ".tmp")  # not *.json, so the helper never takes a half-written request
    body = {"text": str(text)[:MAX_QUESTION_CHARS]} if str(text or "").strip() else {}
    if start is not None and not body:
        body["from"] = round(max(0.0, float(start)), 1)
    temp.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
    for attempt in range(20):  # Windows: a virus scan can hold the fresh temp file a moment (WinError 5/32)
        try:
            os.replace(temp, ask / name)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(temp, ask / name)  # still held after about a second: let the caller see the error


def request_stop(root: Path) -> None:
    folder = qa_dir(Path(root))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "stop").write_text("stop", encoding="utf-8")
