// End-to-end: the real 암기장 page (outside this repository) saving through the app's MemoStore.
// Usage: 1) tools/ui_headless.py serve, 2) set the page in the 암기 panel (or memo_set), 3)
//   node tools/memo_headless_check.js http://127.0.0.1:8765/
// Plays cards, closes the page, opens it again in a fresh browser profile (empty localStorage, as the app's
// private_mode leaves it) and checks the answers came back from _lecturehub/memo/progress.json.
const { chromium } = require('playwright');
const base = process.argv[2].replace(/\/$/, '');
let fails = 0;
const ok = (cond, msg) => { console.log((cond ? 'ok   ' : 'FAIL ') + msg); if(!cond) fails++; };

async function step(p){
  return p.evaluate(() => {
    if(!document.getElementById('quit')) return 'done';
    const card = document.querySelector('#app .card');
    const ins = card ? [...card.querySelectorAll('input:not([disabled]):not([type=hidden])')] : [];
    if(ins.length){
      const arts = card.querySelectorAll('.artb');
      if(arts.length && !card.querySelector('.artb[aria-pressed="true"]')){ arts[0].click(); return 'art'; }
      ins.forEach(el => { el.value = 'x'; el.dispatchEvent(new Event('input', { bubbles:true })); });
      const sub = card.querySelector('[type=submit]'); if(sub){ sub.click(); return 'submit'; }
    }
    const art = card && card.querySelector('.artb:not([disabled])'); if(art){ art.click(); return 'pick'; }
    const ovr = document.getElementById('ovr'); if(ovr) ovr.click();
    const prim = document.querySelector('#app .btn.primary:not([disabled])'); if(prim){ prim.click(); return 'next'; }
    return 'stuck';
  });
}

(async () => {
  const b = await chromium.launch();
  const ctx1 = await b.newContext({ viewport:{ width:480, height:860 } });
  const p = await ctx1.newPage(); const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  await p.goto(base + '/memo');
  await p.waitForFunction(() => /앱에 저장/.test((document.getElementById('sync') || {}).textContent || ''), null, { timeout: 10000 });
  ok(true, '앱 창에서 열면 상단에 "Lecture Hub 앱에 저장"');
  await p.click('#start');
  for(let i = 0; i < 600 && (await step(p)) !== 'done'; i++) await p.waitForTimeout(15);
  const before = await p.evaluate(() => { const c = window.__mem.S.c; return Object.keys(c).filter(id => c[id].seen > 0).sort(); });
  ok(before.length > 0, '한 판 풀고 기록 ' + before.length + '장');
  await p.waitForTimeout(1500);  // the page saves shortly after each answer
  await ctx1.close();            // the app is closed: this browser profile and its localStorage are gone

  const status = await (await fetch(base + '/api/memo', { method:'POST', body:'[]' })).json();
  ok(status.saved && status.saved.seen >= before.length, '앱 패널에 저장된 기록 ' + JSON.stringify(status.saved));

  const ctx2 = await b.newContext({ viewport:{ width:480, height:860 } });
  const q = await ctx2.newPage();
  q.on('pageerror', e => errs.push(String(e)));
  await q.goto(base + '/memo');
  await q.waitForFunction(() => /앱에 저장/.test((document.getElementById('sync') || {}).textContent || ''), null, { timeout: 10000 });
  const after = await q.evaluate(() => { const c = window.__mem.S.c; return Object.keys(c).filter(id => c[id].seen > 0).sort(); });
  ok(JSON.stringify(after) === JSON.stringify(before), '앱을 껐다 켜도 같은 기록이 돌아옴 (' + after.length + '장)');
  ok(errs.length === 0, 'JS 오류 없음 ' + JSON.stringify(errs));
  await b.close();
  console.log(fails ? fails + ' FAIL' : 'all ok');
  process.exit(fails ? 1 : 0);
})();
