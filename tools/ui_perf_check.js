// Headless perf check of the main and mini windows with a stubbed window.pywebview.api (Linux, no Windows needed).
// Usage: node tools/ui_perf_check.js [ui root, default src/lecturehub/ui] — prints JSON, exits 1 if a check fails.
// UIPERF_001 idle poll writes no DOM · UIPERF_002 recording wave does not re-lay out every tick ·
// UIPERF_003 a library change keeps the open lecture's scroll · UIPERF_004 mini window polls only when visible.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const ROOT = path.resolve(process.argv[2] || path.join(__dirname, '..', 'src', 'lecturehub', 'ui'));
const srv = http.createServer((q, s) => { const p = path.join(ROOT, decodeURIComponent(q.url.split('?')[0])); if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { s.writeHead(404); return s.end(); } const t = {'.js':'text/javascript','.css':'text/css','.html':'text/html'}[path.extname(p)]||'application/octet-stream'; s.writeHead(200, {'Content-Type': t}); fs.createReadStream(p).pipe(s); });
const STUB = () => {
  const segs = Array.from({ length: 300 }, (_, i) => ({ seq: i, start_ms: i * 10000, text: '예시 문장 ' + i, speaker: '', corrections: [] }));
  const LECT = { id: 'L1', course: '독일어', course_id: 1, label: '5주차', date: '2026-11-05', weekday: '목', state: { key: 'reviewable', label: '복습 가능' },
    recordings: [{ path: 'C:/x.wav', exists: true }], transcripts: [{ id: 1, label: 'Google', in_use: true, segments: 300 }], in_use: { transcript_id: 1 }, segments: segs, media: null, range: null, bookmarks: [], notes: [], materials: [], note: null };
  const INFO = { courses: [{ folder: '독일어', name: '초급독일어 1', recordings: 0 }], extras: [], today: [], course: '독일어', date: '11/5(목)', today_iso: '2026-11-05', devices: { mic: [{ name: 'Fake', default: true }], loopback: [] }, device_name: null, out_dir: 'x', config_error: null, engines: {}, prefs: {} };
  const SIDE = { ok: true, courses: [{ folder: '독일어', id: 1, count: 1 }], groups: [{ items: [{ id: 'L1', course: '독일어', date: '2026-11-05', n: 1, label: '5주차', reviewable: true }] }], holds: 0 };
  window.__S = { phase: 'idle', t: 0, lv: 0, calls: {} };
  const state = () => { const S = window.__S; S.t += 250;
    return S.phase === 'recording' ? { phase: 'recording', library_version: S.lv, status: { elapsed_ms: S.t, rms: -30 + 10 * Math.sin(S.t / 300), device: 'Fake', mode: 'mic', course: '독일어' }, bookmarks: [] }
      : { phase: 'idle', library_version: S.lv, probe: { verdict: 'ok', peak: -20 } }; };
  const FIX = { init: () => INFO, state, sidebar: () => SIDE, selection: () => ({ course: '독일어', mode: 'mic' }), lecture: () => { const L = JSON.parse(JSON.stringify(LECT)); if (window.__S.more) L.segments.push({ seq: 999, start_ms: 3e6, text: '새 구간', speaker: '', corrections: [] }); return { ok: true, lecture: L }; },
    material: () => ({ ok: false, error: 'stub', alternatives: [] }), engines: () => ({ ok: false }), quota: () => ({ ok: false }), notices: () => ({ ok: true, unseen: [] }) };
  window.pywebview = { api: new Proxy({}, { get: (_, n) => async (...a) => { window.__S.calls[n] = (window.__S.calls[n] || 0) + 1; return n in FIX ? FIX[n](...a) : { ok: false, error: 'stub' }; } }) };
  window.__muts = 0;
  new MutationObserver((l) => { window.__muts += l.length; }).observe(document, { subtree: true, childList: true, characterData: true, attributes: true });
};
async function measure(pg, cdp, ms) {
  const m0 = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value]));
  const mu0 = await pg.evaluate(() => window.__muts);
  await pg.waitForTimeout(ms);
  const m1 = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value]));
  const mu1 = await pg.evaluate(() => window.__muts), s = ms / 1000, d = (k) => m1[k] - m0[k];
  return { mutations_per_s: +((mu1 - mu0) / s).toFixed(1), layouts_per_s: +(d('LayoutCount') / s).toFixed(1), style_recalcs_per_s: +(d('RecalcStyleCount') / s).toFixed(1),
    main_thread_ms_per_s: +(((d('ScriptDuration') + d('LayoutDuration') + d('RecalcStyleDuration')) * 1000) / s).toFixed(1) };
}
srv.listen(0, async () => {
  const port = srv.address().port, b = await chromium.launch(), out = {}, errs = [];
  const pg = await b.newPage({ viewport: { width: 1280, height: 760 } });
  pg.on('pageerror', (e) => errs.push(String(e.stack).split('\n').slice(0,3).join(' '))); pg.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()); });
  await pg.addInitScript(STUB);
  await pg.goto(`http://127.0.0.1:${port}/web/index.html`);
  await pg.waitForFunction(() => window.__lecturehubReady === true, null, { timeout: 8000 });
  const cdp = await pg.context().newCDPSession(pg); await cdp.send('Performance.enable');
  await pg.waitForTimeout(1000);
  out.home_idle = await measure(pg, cdp, 4000);
  await pg.evaluate(() => { window.__S.phase = 'recording'; }); await pg.waitForTimeout(600);
  out.recording = await measure(pg, cdp, 4000);
  await pg.evaluate(() => { window.__S.phase = 'idle'; }); await pg.waitForTimeout(400);
  await pg.evaluate(() => document.querySelector('[data-toggle="독일어"]').click()); await pg.waitForTimeout(100); await pg.evaluate(() => document.querySelector('[data-lecture="L1"]').click()); await pg.waitForTimeout(800);
  out.lecture_idle = await measure(pg, cdp, 4000);
  await pg.evaluate(() => { document.getElementById('lvList').scrollTop = 1500; });
  const before = await pg.evaluate(() => document.getElementById('lvList').scrollTop);
  await pg.evaluate(() => { window.__S.lv += 1; }); await pg.waitForTimeout(800);  // e.g. another lecture's transcription finished
  out.scroll_after_library_bump = { before, after: await pg.evaluate(() => document.getElementById('lvList').scrollTop) };
  const rows0 = await pg.evaluate(() => document.querySelectorAll('#lvList .seg-row').length);
  await pg.evaluate(() => { window.__S.more = true; window.__S.lv += 1; }); await pg.waitForTimeout(800);  // this lecture changed
  out.scroll_after_own_change = { rows_before: rows0, rows_after: await pg.evaluate(() => document.querySelectorAll('#lvList .seg-row').length), scroll: await pg.evaluate(() => document.getElementById('lvList').scrollTop) };
  // mini window
  const mp = await b.newPage({ viewport: { width: 340, height: 150 } });
  mp.on('pageerror', (e) => errs.push('mini ' + String(e)));
  await mp.addInitScript(STUB);
  await mp.addInitScript(() => { window.__hidden = false; Object.defineProperty(document, 'hidden', { get: () => window.__hidden }); Object.defineProperty(document, 'visibilityState', { get: () => (window.__hidden ? 'hidden' : 'visible') }); });
  await mp.goto(`http://127.0.0.1:${port}/web/mini.html`); await mp.waitForTimeout(500);
  const calls = async (phase, hidden) => { await mp.evaluate(([p, h]) => { window.__S.phase = p; window.__hidden = h; document.dispatchEvent(new Event('visibilitychange')); }, [phase, hidden]);
    await mp.waitForTimeout(1200); const c0 = await mp.evaluate(() => window.__S.calls.state || 0); await mp.waitForTimeout(4000); const c1 = await mp.evaluate(() => window.__S.calls.state || 0); return +((c1 - c0) / 4).toFixed(2); };
  out.mini_state_calls_per_s = { visible_idle: await calls('idle', false), visible_recording: await calls('recording', false), hidden_idle: await calls('idle', true), hidden_recording: await calls('recording', true) };
  await mp.evaluate(() => { window.__S.phase = 'recording'; window.__hidden = false; document.dispatchEvent(new Event('visibilitychange')); }); await mp.waitForTimeout(600);
  out.mini_time_text = await mp.evaluate(() => document.getElementById('time').textContent);
  out.wave_bar_transform = await pg.evaluate(() => { const i = document.querySelector('#wave i'); return i ? (i.style.transform || '') + ' | h=' + (i.style.height || '') : null; });
  out.errors = errs.slice(0, 10);
  const fails = [];
  if (out.home_idle.mutations_per_s > 2 || out.lecture_idle.mutations_per_s > 2) fails.push('UIPERF_001');
  if (out.recording.layouts_per_s > 10) fails.push('UIPERF_002');
  if (out.scroll_after_library_bump.after !== out.scroll_after_library_bump.before || out.scroll_after_own_change.scroll !== out.scroll_after_library_bump.before || out.scroll_after_own_change.rows_after !== out.scroll_after_own_change.rows_before + 1) fails.push('UIPERF_003');
  const mc = out.mini_state_calls_per_s;
  if (mc.hidden_idle > 0.3 || mc.hidden_recording > 0.3 || mc.visible_idle > 1.5 || mc.visible_recording < 3) fails.push('UIPERF_004');
  if (out.errors.length) fails.push('errors');
  out.fails = fails;
  console.log(JSON.stringify(out, null, 1));
  process.exitCode = fails.length ? 1 : 0;
  await b.close(); srv.close();
});
