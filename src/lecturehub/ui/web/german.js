/* 단어 암기장 아티팩트 창 (DECISIONS P-037 제안).
   시험 대비 화면에서 암기장 과목(memorizer.json의 course, 아직 없으면 아무 과목)을 고르면 [암기장 열기] 칸을 붙인다. 누르면 앱이 Edge(없으면 Chrome, 그것도 없으면
   기본 브라우저)를 claude.ai 아티팩트 주소로 연다. 주소는 _lecturehub\german\memorizer.json에만 있고 저장소에는 없다.
   app.js는 renderCourse 끝에서 window.LHGerman.mountExam(box, folder, toast) 한 줄만 부른다. */
(function () {
  "use strict";
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const api = () => (window.pywebview && window.pywebview.api) || null;
  const matches = (folder, course) => !!folder && (!course || folder === course || folder.includes(course));

  function render(slot, s, toast, editing) {
    const say = typeof toast === "function" ? toast : () => {};
    const hint = `<div class="hint"${s.first_run ? ' style="font-weight:600"' : ""}>${esc(s.hint)}</div>`;
    if (s.configured && !editing) {
      slot.innerHTML = `<h5>암기장<span class="link" data-mem-edit="1">주소 바꾸기</span></h5>` +
        `<div class="exacts"><button class="ghost primary" data-mem-open="1">암기장 열기</button></div>` +
        (s.first_run ? hint : `<div class="hint">${s.browser_found === "default" ? "기본 브라우저" : s.browser_found === "chrome" ? "Chrome" : "Edge"} 창으로 열립니다.</div>`);
    } else {
      slot.innerHTML = `<h5>암기장</h5>` +
        `<div class="hint">휴대폰에서 쓰는 암기장의 주소(https://claude.ai/artifact/…)를 넣어 주세요. 이 PC에만 저장됩니다.</div>` +
        `<div class="exacts"><input class="ask" data-mem-url="1" value="${esc(s.url || "")}" placeholder="https://claude.ai/artifact/…" spellcheck="false" autocomplete="off" style="flex:1;min-width:0">` +
        `<button class="ghost primary" data-mem-save="1">저장</button>${s.configured ? `<button class="ghost" data-mem-cancel="1">취소</button>` : ""}</div>` + hint;
    }
    slot.onclick = async (e) => {
      const t = e.target.closest("[data-mem-open],[data-mem-edit],[data-mem-save],[data-mem-cancel]");
      if (!t || t.disabled || !api()) return;
      const d = t.dataset;
      if (d.memEdit) render(slot, s, toast, true);
      else if (d.memCancel) render(slot, s, toast, false);
      else if (d.memSave) {
        const r = await api().memorizer_config(slot.querySelector("[data-mem-url]").value, null, s.course ? null : (slot.dataset.folder || null));
        if (!r.ok) { say(r.error); return; }
        render(slot, r, toast, false);
      } else if (d.memOpen) {
        t.disabled = true;
        const r = await api().memorizer_open();
        t.disabled = false;
        if (!r.ok) { say(r.error); return; }
        if (r.first_run) say(r.hint);
        render(slot, { ...s, first_run: false, browser_found: r.browser_found }, toast, false);
      }
    };
  }

  async function mountExam(box, folder, toast) {
    const a = api();
    if (!box || !a || typeof a.memorizer_status !== "function") return;
    const slot = document.createElement("div");
    slot.className = "exsec german-mem";
    slot.dataset.folder = folder || "";  // names the memorizer's course on the first save when none is stored
    const first = box.querySelector(".exsec");  // right under 시험 일정; added now so a later re-render simply drops it
    if (first) first.after(slot); else box.appendChild(slot);
    let s;
    try { s = await a.memorizer_status(); } catch (err) { slot.remove(); return; }
    if (!s || !s.ok || !matches(folder, s.course) || !slot.isConnected) { slot.remove(); return; }
    render(slot, s, toast, false);
  }

  // 왼쪽 줄의 [암기장] 버튼: 주소가 있으면 바로 연다. 없으면 시험 대비 화면에서 넣으라고 알린다.
  async function openFromRail(btn, toast, openExam) {
    const a = api();
    const say = typeof toast === "function" ? toast : () => {};
    if (!a || typeof a.memorizer_status !== "function") return;
    if (btn) btn.disabled = true;
    try {
      const s = await a.memorizer_status();
      if (!s || !s.configured) {
        say("암기장 주소가 없어요. 시험 → 암기장을 쓸 과목에서 주소를 넣어 주세요");
        if (typeof openExam === "function") openExam();
        return;
      }
      const r = await a.memorizer_open();
      if (!r.ok) say(r.error);
      else say(r.first_run ? r.hint : "암기장을 여는 중…");
    } catch (err) {
      say("암기장을 열지 못했어요");
    } finally {
      if (btn) btn.disabled = false;
    }
  }

  window.LHGerman = { mountExam, openFromRail };
})();
