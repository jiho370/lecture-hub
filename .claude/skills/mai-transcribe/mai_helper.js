// mai-transcribe helper — paste into javascript_tool once per page load (verified 2026-09-29, MAI-Transcribe-2).
// Then per chunk: window.__mai.submit('<chunk file name>')  →  await window.__mai.wait(38000)  →  window.__mai.save('<expected result>')
window.__mai = {
  // Result blocks: header div = "Speaker N" + time <span>, sibling(s) = body. The audio player's "0:00 / 22:04" is excluded.
  extract() {
    const heads = [...document.querySelectorAll('span')].filter(e => e.children.length === 0
      && /^\d{1,2}:\d{2}(:\d{2})?$/.test(e.textContent.trim()) && /^Speaker\s+\d+/.test(e.parentElement.innerText.trim()));
    const pad = t => { const p = t.split(':').map(Number); const s = p.length === 3 ? p[0] * 3600 + p[1] * 60 + p[2] : p[0] * 60 + p[1];
      const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60;
      return (h ? String(h).padStart(2, '0') + ':' : '') + String(m).padStart(2, '0') + ':' + String(x).padStart(2, '0'); };
    return heads.map(e => { const head = e.parentElement, block = head.parentElement;
      const sp = head.innerText.trim().match(/^Speaker\s+(\d+)/)[1];
      const body = [...block.children].filter(c => c !== head).map(c => c.innerText.trim()).join('\n').trim();
      return {t: pad(e.textContent.trim()), s: sp, body}; });
  },
  // Clicks only a button labelled exactly "Submit audio", and only when the file chip is there (else the slot is the mic).
  submit(file) {
    const chip = [...document.querySelectorAll('span,div,p')].some(e => e.children.length === 0 && e.textContent.trim() === file);
    const btn = [...document.querySelectorAll('button')].find(x => (x.getAttribute('aria-label') || '') === 'Submit audio' && !x.disabled);
    const err = /Couldn't read this audio/.test(document.body.innerText);
    if (!chip || !btn || err) return {ok: false, chip, btn: !!btn, err, vis: document.visibilityState};
    window.__maiSent = Date.now(); btn.click(); return {ok: true, vis: document.visibilityState};
  },
  rejected() { return /refused this request/i.test(document.body.innerText); },
  // Polls under the 45 s CDP limit; expands "Show full transcript · N more"; done when the block count is stable.
  async wait(maxMs) {
    const t0 = Date.now(); let last = -1, stable = 0;
    while (Date.now() - t0 < maxMs) {
      if (/Couldn't read this audio/.test(document.body.innerText)) return {err: 'couldnt_read'};
      if (this.rejected()) return {err: 'refused', s: (Date.now() - window.__maiSent) / 1000};
      const more = [...document.querySelectorAll('button')].find(x => /Show full transcript/i.test(x.textContent));
      if (more) more.click();
      const n = this.extract().length;
      if (n > 0 && n === last && !more) { if (++stable >= 2) return {blocks: n, s: (Date.now() - window.__maiSent) / 1000}; }
      else stable = 0;
      last = n; await new Promise(r => setTimeout(r, 3000));
    }
    return {timeout: true, blocks: last, vis: document.visibilityState};
  },
  // Text exactly as shown, in MAI layout ("MM:SS" line, "[S1] body" line); the app adds chunk offsets.
  save(name) {
    const b = this.extract();
    const text = b.map(x => `${x.t}\n[S${x.s}] ${x.body}\n`).join('\n');
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], {type: 'text/plain;charset=utf-8'}));
    a.download = name; document.body.appendChild(a); a.click(); a.remove();
    return {name, blocks: b.length, chars: text.length, first: b[0] && b[0].t, last: b.at(-1) && b.at(-1).t,
            empty: b.filter(x => !x.body).length};
  },
  newChat() {
    const n = [...document.querySelectorAll('button')].find(x => (x.getAttribute('aria-label') || '') === 'New Transcribe Chat');
    if (n) n.click(); return !!n;
  },
};
'mai helper ready';
