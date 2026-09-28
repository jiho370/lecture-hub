/* Lecture Hub main window. Components render from api.state(), polled every 250 ms.
   The recorder itself runs in a separate engine process (see ui/backend.py). */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (ms) => { const s = Math.floor((ms || 0) / 1000); return [Math.floor(s / 3600), Math.floor(s % 3600 / 60), s % 60].map((n) => String(n).padStart(2, "0")).join(":"); };
  const shortDevice = (name) => String(name || "").split("(")[0].trim() || "마이크";
  const db = (v) => (v === null || v === undefined ? "-∞" : Math.round(v)) + " dB";

  const ui = { info: null, course: "", device: null, pc: false, state: null, levels: [], lastToast: 0, attachedShown: false };
  let api = null;

  /* ---------- toast ---------- */
  function toast(msg) { const t = $("toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.remove("show"), 1800); }

  /* ---------- dialog (replaces window.confirm, same visual language as the mockup) ---------- */
  function dialog({ title, body, ok = "확인", cancel = "취소", tone = "primary" }) {
    return new Promise((resolve) => {
      const scrim = document.createElement("div");
      scrim.className = "scrim";
      scrim.innerHTML = `<div class="dialog" role="dialog"><h4>${esc(title)}</h4><p>${esc(body)}</p>
        <div class="acts"><button data-r="0">${esc(cancel)}</button><button class="${tone}" data-r="1">${esc(ok)}</button></div></div>`;
      const done = (r) => { scrim.remove(); document.removeEventListener("keydown", key); resolve(r); };
      const key = (e) => { if (e.key === "Escape") done(false); if (e.key === "Enter") done(true); };
      scrim.addEventListener("click", (e) => { const b = e.target.closest("button[data-r]"); if (b) done(b.dataset.r === "1"); else if (e.target === scrim) done(false); });
      document.addEventListener("keydown", key);
      document.body.appendChild(scrim);
      scrim.querySelector(".acts ." + tone).focus();
    });
  }

  /* ---------- dropdown menu ---------- */
  function menu(anchor, sections, onPick) {
    closeMenu();
    const m = document.createElement("div");
    m.className = "menu"; m.id = "menu";
    m.innerHTML = sections.map((s) => (s.label ? `<div class="ml">${esc(s.label)}</div>` : "") +
      s.items.map((it) => `<div class="mi${it.sel ? " sel" : ""}" data-v="${esc(it.value)}">${esc(it.text)}${it.note ? `<small>${esc(it.note)}</small>` : ""}</div>`).join("")).join("");
    document.body.appendChild(m);
    const r = anchor.getBoundingClientRect();
    m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + "px";
    m.style.top = Math.max(8, r.top - m.offsetHeight - 6) + "px";
    m.addEventListener("click", (e) => { const it = e.target.closest(".mi"); if (it) { closeMenu(); onPick(it.dataset.v); } });
    setTimeout(() => document.addEventListener("click", closeMenu, { once: true }), 0);
  }
  function closeMenu() { const m = $("menu"); if (m) m.remove(); }

  /* ---------- top bar ---------- */
  function renderTop() {
    const info = ui.info, c = info.courses.find((x) => x.folder === ui.course);
    const slot = info.today.find((s) => s.folder === ui.course);
    $("title").firstChild.nodeValue = (c ? c.folder : "새 녹음") + " ";
    $("subtitle").textContent = info.date + (slot ? " " + slot.start : "") + (c && c.name !== c.folder ? " · " + c.name : "");
    const e = info.engines, dot = (k) => (k === "ok" ? "ok" : "wait");
    $("engines").innerHTML = `<span><i class="dot ${dot(e.google)}"></i>Google${e.google === "ok" ? "" : " 키 없음"}</span>` +
      `<span><i class="dot wait"></i>MAI 수동</span><span><i class="dot"></i>Whisper 준비 전</span>`;
  }

  /* ---------- sidebar ---------- */
  function renderSide() {
    const st = ui.state || {}, live = ["starting", "recording", "stopping"].includes(st.phase);
    const recCourse = live ? (st.status && st.status.course) || ui.course : null;
    $("courseList").innerHTML = ui.info.courses.map((c) =>
      `<div class="item${c.folder === ui.course && !ui.info.today.some((s) => s.folder === ui.course) ? " sel" : ""}" data-course="${esc(c.folder)}"><svg><use href="#i-folder"/></svg>${esc(c.folder)}${c.recordings ? `<span class="count num">${c.recordings}</span>` : ""}</div>`).join("");
    const today = ui.info.today;
    $("todayLabel").style.display = today.length ? "" : "none";
    $("todayList").innerHTML = today.map((s) => {
      const isLive = recCourse === s.folder, sel = s.folder === ui.course;
      return `<div class="item${sel ? " sel" : ""}" data-course="${esc(s.folder)}"><svg><use href="#i-file"/></svg>${esc(s.folder)}` +
        (isLive ? `<span class="live"><i class="dot rec"></i>녹음 중</span>` : `<span class="meta num">${esc(s.start)}</span>`) + `</div>`;
    }).join("");
  }

  /* ---------- dock ---------- */
  const wave = $("wave"); for (let i = 0; i < 14; i++) wave.appendChild(document.createElement("i"));
  function renderWave(rms) {
    const v = rms === null || rms === undefined ? 0 : Math.max(0, Math.min(1, (rms + 70) / 55));
    ui.levels.push(v); if (ui.levels.length > 14) ui.levels.shift();
    wave.querySelectorAll("i").forEach((b, i) => { const x = ui.levels[i] ?? 0; b.style.height = (4 + x * 18).toFixed(1) + "px"; });
  }

  function healthHtml(st) {
    const s = st.status || {}, sum = st.summary;
    if (st.phase === "starting") return `<span><i class="dot wait"></i>녹음 엔진 시작 중…</span>`;
    if (st.phase === "recording") {
      if (s.quiet) return `<span class="warn"><i class="dot warn"></i>소리 매우 작음 (30초 이상)</span><span class="num faint">${db(s.rms)} · ${esc(shortDevice(s.device))}</span>`;
      if (s.dropped_samples || s.capture_status_count) return `<span class="warn"><i class="dot warn"></i>캡처 누락 ${s.dropped_samples || 0} · 경고 ${s.capture_status_count || 0}</span><span class="num faint">${db(s.rms)}</span>`;
      return `<span><i class="dot ok"></i>소리 정상</span><span class="num faint">${db(s.rms)} · ${esc(shortDevice(s.device))}</span>`;
    }
    if (st.phase === "stopping") return `<span><i class="dot wait"></i>녹음 끝내는 중…</span>`;
    if (st.phase === "finalizing") return `<span><i class="dot wait"></i>저장 중(병합)… ${fmt(sum && sum.total_ms)}</span>`;
    if (st.phase === "done" && sum) {
      const warn = sum.partial || sum.finalize_error;
      let html = `<span class="${warn ? "warn" : ""}"><i class="dot ${warn ? "warn" : "ok"}"></i>저장됨 · <span class="num">${fmt(sum.total_ms)}</span> · 누락 ${sum.dropped_samples || 0}${sum.bookmarks ? " · ★ " + sum.bookmarks : ""}</span>`;
      html += `<span class="link" data-act="folder" title="${esc(sum.session_dir)}">저장 위치</span>`;
      const tr = st.transcription;
      if (tr) html += `<span class="${tr.state === "failed" ? "err" : ""}">전사 ${esc(tr.label || "시작됨")}</span>`;
      else if (sum.master) html += `<span class="link" data-act="transcribe">Google 전사 시작 →</span>`;
      return html;
    }
    if (st.phase === "error") return `<span class="err"><i class="dot rec"></i>${esc(st.error || "오류")}</span>`;
    const p = st.probe;
    if (!p) return `<span><i class="dot wait"></i>소리 점검 준비 중…</span>`;
    if (p.running) return `<span><i class="dot wait"></i>소리 점검 중… ${Math.ceil((p.remaining_ms || 0) / 1000)}초</span><span class="num faint">${p.peak === undefined || p.peak === null ? "" : db(p.peak)}</span>`;
    const where = ui.pc ? "PC 소리" : "마이크";
    const text = { ok: `${where} 점검 정상`, quiet: "소리가 작아요 — 말해서 확인해 보세요", silent: "입력이 거의 없음 — 조용한 곳이면 정상", no_data: "소리가 들어오지 않음 — 장치 확인", error: `${where}를 열 수 없음` }[p.verdict] || "점검 완료";
    const tone = p.verdict === "ok" ? "ok" : p.verdict === "error" || p.verdict === "no_data" ? "rec" : "wait";
    return `<span class="${tone === "rec" ? "err" : ""}"><i class="dot ${tone}"></i>${text}</span><span class="num faint">${p.verdict === "error" ? esc(p.message || "") : db(p.peak)}</span><span class="link" data-act="probe">다시 점검</span>`;
  }

  function renderDock() {
    const st = ui.state || {}, phase = st.phase, live = phase === "recording";
    const btn = $("recBtn");
    btn.classList.toggle("on", live || phase === "stopping");
    btn.classList.toggle("busy", ["starting", "stopping", "finalizing"].includes(phase));
    btn.querySelector(".label").textContent = phase === "starting" ? "시작 중…" : phase === "finalizing" ? "저장 중…" : "녹음 시작";
    $("timer").textContent = fmt(st.status && st.status.elapsed_ms);
    if (live) renderWave(st.status && st.status.rms);
    $("starBtn").classList.toggle("dis", !live);
    const locked = ["starting", "recording", "stopping", "finalizing"].includes(phase);
    $("courseBtn").classList.toggle("off", locked);
    $("micBtn").classList.toggle("off", locked || ui.pc);
    $("pcBtn").classList.toggle("off", locked);
    const h = healthHtml(st);
    if ($("health").dataset.h !== h) { $("health").innerHTML = h; $("health").dataset.h = h; }
  }

  function renderTranscript() {
    const st = ui.state || {}, show = ["starting", "recording", "stopping", "finalizing", "done"].includes(st.phase);
    $("trEmpty").style.display = show ? "none" : "";
    $("trList").style.display = show ? "block" : "none";
    if (!show) return;
    const rows = [];
    const first = st.phase === "done" ? "녹음을 마쳤습니다. 'Google 전사 시작'을 누르면 전사가 시작됩니다." : "녹음 중… 전사는 수업이 끝난 뒤 시작합니다.";
    rows.push(`<div class="seg-row"><div class="t num">00:00</div><div><div class="x" style="color:var(--sub)">${first}</div></div></div>`);
    (st.bookmarks || []).forEach((b) => rows.push(`<div class="seg-row"><div class="t num">${fmt(b.at_ms).replace(/^00:/, "")}</div><div><div class="x">★ 중요 표시</div><div class="badges"><span class="b cue">내가 표시</span></div></div></div>`));
    const html = rows.join("");
    if ($("trList").dataset.h !== html) { $("trList").innerHTML = html; $("trList").dataset.h = html; }
  }

  /* ---------- actions ---------- */
  async function syncSelection() { await api.set_selection(ui.course, ui.pc ? "loopback" : "mic", ui.device); }
  function probe() { api.probe(ui.pc ? "loopback" : "mic", ui.pc ? null : ui.device); }

  async function onRec() {
    const st = ui.state || {};
    if (st.phase === "recording") {
      const ok = await dialog({ title: "녹음을 끝낼까요?", body: `${fmt(st.status && st.status.elapsed_ms)} 녹음했습니다.\n끝내면 파일을 저장하고 병합합니다.`, ok: "녹음 끝내기", cancel: "계속 녹음", tone: "danger" });
      if (ok) await api.stop();
      return;
    }
    if (["starting", "stopping", "finalizing"].includes(st.phase)) return;
    ui.levels = [];
    await syncSelection();
    const r = await api.start(ui.course, ui.pc ? "loopback" : "mic", ui.pc ? null : ui.device);
    if (!r.ok) toast(r.reason || "시작하지 못했습니다");
  }

  async function onTranscribe() {
    const info = await api.transcription_check();
    let consent = !info.needs_consent;
    if (info.needs_consent) {
      consent = await dialog({ title: "Google로 녹음을 보낼까요?", body: `${info.notice}\n과목: ${info.course || "(미지정)"}\n\n${info.once_only ? "과목이 정해지지 않아 이번 녹음에만 적용합니다(저장하지 않음)." : "이 과목에서는 한 번만 묻습니다."}`, ok: "보내고 전사", cancel: "취소" });
      if (!consent) return;
    }
    const r = await api.transcription_start(consent);
    toast(r.ok ? "Google 전사를 시작했습니다" : r.reason || "시작하지 못했습니다");
  }

  function bind() {
    document.querySelectorAll(".seg").forEach((seg) => seg.addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      seg.querySelectorAll("button").forEach((x) => x.classList.remove("on")); b.classList.add("on");
      seg.closest(".pane").querySelectorAll(":scope > .tab").forEach((t) => t.classList.toggle("on", t.id === b.dataset.t));
    }));
    $("themeBtn").onclick = () => {
      const r = document.documentElement, d = r.getAttribute("data-theme");
      const dark = d ? d === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
      r.setAttribute("data-theme", dark ? "light" : "dark");
    };
    $("sideBtn").onclick = () => $("body").classList.toggle("noside");
    $("miniBtn").onclick = async () => { await syncSelection(); api.show_mini(); };
    document.querySelectorAll("[data-later]").forEach((b) => b.addEventListener("click", () => toast(`${b.dataset.later} — 다음 단계에서 연결됩니다`)));
    $("recBtn").onclick = onRec;
    $("starBtn").onclick = async () => { const r = await api.bookmark(); if (r.ok) toast("★ 중요 표시 · " + fmt(r.at_ms)); };
    $("pcBtn").onclick = () => { ui.pc = !ui.pc; $("pcToggle").classList.toggle("on", ui.pc); syncSelection(); probe(); };
    $("courseBtn").onclick = (e) => {
      e.stopPropagation();
      const today = new Set(ui.info.today.map((s) => s.folder));
      menu($("courseBtn"), [
        { label: "과목", items: ui.info.courses.map((c) => ({ value: c.folder, text: c.folder, note: today.has(c.folder) ? "오늘 " + ui.info.today.find((s) => s.folder === c.folder).start : c.name !== c.folder ? c.name : "", sel: c.folder === ui.course })) },
        { items: [{ value: "", text: "과목 없음", sel: !ui.course }] },
      ], (v) => { ui.course = v; renderAll(); syncSelection(); });
    };
    $("micBtn").onclick = (e) => {
      e.stopPropagation();
      const mics = ui.info.devices.mic || [];
      if (!mics.length) { toast(ui.info.devices.error || "마이크를 찾지 못했습니다"); return; }
      menu($("micBtn"), [{ label: "마이크 (이름으로 기억)", items: mics.map((d) => ({ value: d.name, text: d.name, note: d.default ? "기본" : "", sel: d.name === ui.device })) }],
        (v) => { ui.device = v; renderMic(); syncSelection(); probe(); });
    };
    $("health").addEventListener("click", (e) => {
      const a = e.target.closest("[data-act]"); if (!a) return;
      if (a.dataset.act === "probe") probe();
      if (a.dataset.act === "folder") api.open_folder(ui.state.summary.session_dir);
      if (a.dataset.act === "transcribe") onTranscribe();
    });
    document.querySelector(".side").addEventListener("click", (e) => {
      const it = e.target.closest("[data-course]"); if (!it || ["starting", "recording", "stopping", "finalizing"].includes((ui.state || {}).phase)) return;
      ui.course = it.dataset.course; renderAll(); syncSelection();
    });
    let memoTimer = null;
    $("memo").addEventListener("input", () => {
      $("memoSaved").textContent = ""; clearTimeout(memoTimer);
      memoTimer = setTimeout(async () => { const r = await api.save_memo(ui.course, $("memo").value); $("memoSaved").textContent = r.ok ? "자동 저장됨" : "저장 실패"; }, 800);
    });
    document.addEventListener("keydown", (e) => { if (e.ctrlKey && (e.key === "b" || e.key === "B") && (ui.state || {}).phase === "recording") $("starBtn").click(); });
  }

  function renderMic() { $("micName").textContent = "마이크"; $("micBtn").title = ui.pc ? "PC 소리를 녹음합니다" : (ui.device || "마이크"); }
  function renderAll() { renderTop(); renderSide(); renderMic(); $("courseName").textContent = ui.course || "과목 없음"; renderDock(); renderTranscript(); }

  async function poll() {
    try {
      ui.state = await api.state();
      if (ui.state.attached && !ui.attachedShown) { ui.attachedShown = true; toast("진행 중인 녹음에 다시 연결했습니다"); if (ui.state.status && ui.state.status.course !== undefined) ui.course = ui.state.status.course; renderTop(); }
      renderSide(); renderDock(); renderTranscript();
      $("courseName").textContent = ui.course || "과목 없음";
    } catch (err) { /* keep polling */ }
    setTimeout(poll, 250);
  }

  async function start() {
    api = window.pywebview.api;
    ui.info = await api.init();
    ui.course = ui.info.course || "";
    const mics = ui.info.devices.mic || [], want = ui.info.device_name;
    const pick = mics.find((d) => want && d.name.toLowerCase().includes(want.toLowerCase())) || mics.find((d) => d.default) || mics[0];
    ui.device = pick ? pick.name : null;
    bind(); renderAll();
    await syncSelection();
    ui.state = await api.state();
    if (!["recording", "starting"].includes(ui.state.phase)) probe();
    poll();
    if (ui.info.config_error) toast(ui.info.config_error);
    window.__lecturehubReady = true;  // for the verification driver
  }

  if (window.pywebview && window.pywebview.api) start(); else window.addEventListener("pywebviewready", start);
})();
