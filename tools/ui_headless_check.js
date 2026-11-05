// Headless check of the 암기장 entry in the app screen (dev tool, pairs with tools/ui_headless.py serve).
// Usage: node tools/ui_headless_check.js http://127.0.0.1:8765/ "<memo page path>" [screenshot dir]
// Checks: no JS errors; the rail button opens the panel; an unset/missing path says what to do; a good path
// turns the panel ready; the linked course shows "독일어 암기장" in the course list; no overflow at 1280/1440,
// light and dark.
const { chromium } = require('playwright');
const [url, memoPage, shots] = process.argv.slice(2);
let fails = 0;
const ok = (cond, msg) => { console.log((cond ? 'ok   ' : 'FAIL ') + msg); if(!cond) fails++; };

(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 800 } });
  const errs = [];
  p.on('pageerror', e => errs.push(String(e)));
  p.on('console', m => { if(m.type() === 'error') errs.push(m.text()); });
  await p.goto(url);
  await p.waitForFunction(() => window.__lecturehubReady === true, null, { timeout: 30000 });
  ok(await p.isVisible('#memoBtn'), '왼쪽 레일에 "암기" 버튼');

  await p.click('#memoBtn');
  await p.waitForSelector('.memo-panel .memo-warn, .memo-panel .memo-ready');
  const warn = await p.textContent('.memo-panel');
  ok(warn.includes('아직 고르지 않았습니다') && warn.includes('local.html'), '경로 미지정: 무엇을 하면 되는지 알려 줌');
  if(shots) await p.screenshot({ path: shots + '/memo_unset_1280.png' });

  await p.fill('#memoPath', '/없는/폴더/local.html');
  await p.click('[data-c="save"]');
  await p.waitForFunction(() => document.querySelector('.memo-msg.err'));
  ok((await p.textContent('.memo-msg')).includes('파일이 없습니다'), '없는 파일: 거절하고 이유를 보여 줌');
  ok((await p.inputValue('#memoPath')) === '/없는/폴더/local.html', '거절돼도 입력한 경로가 남음');

  await p.fill('#memoPath', '"' + memoPage + '"');  // Explorer "경로로 복사" adds quotes
  await p.press('#memoPath', 'Enter');
  await p.waitForSelector('.memo-panel .memo-ready');
  ok((await p.textContent('.memo-path')) === memoPage, '따옴표 붙은 경로도 받아 준비 상태가 됨');
  ok((await p.inputValue('#memoCourse')) === '독일어', '이름에 독일어가 든 과목을 기본으로 연결');
  ok(!(await p.textContent('.memo-panel')).includes('카드 0장 기록'), '기록이 없으면 "아직 없음"으로 안내');
  if(shots) await p.screenshot({ path: shots + '/memo_ready_1280.png' });
  const over = await p.evaluate(() => { const el = document.querySelector('.memo-panel'); return el.scrollWidth - el.clientWidth; });
  ok(over <= 0, '패널 가로 넘침 없음');

  await p.keyboard.press('Escape');
  ok(!(await p.$('.memo-scrim')), 'Esc로 닫힘');
  // the linked course shows the entry in the course list
  await p.click('#sideBtn');
  const crs = await p.$('[data-toggle="독일어"]');
  if(crs) await crs.click();
  await p.waitForTimeout(300);
  ok(!!(await p.$('[data-memo]')), '강의 목록의 독일어 아래 "독일어 암기장"');

  for(const [w, theme] of [[1440, 'dark'], [1280, 'light']]){
    await p.setViewportSize({ width: w, height: 900 });
    await p.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme);
    await p.click('#memoBtn');
    await p.waitForSelector('.memo-panel .memo-ready');
    const wide = await p.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    ok(wide <= 0, `${w} ${theme}: 가로 스크롤 없음`);
    if(shots) await p.screenshot({ path: `${shots}/memo_${theme}_${w}.png` });
    await p.keyboard.press('Escape');
  }
  ok(errs.length === 0, 'JS 오류 없음 ' + JSON.stringify(errs));
  await b.close();
  console.log(fails ? fails + ' FAIL' : 'all ok');
  process.exit(fails ? 1 : 0);
})();
