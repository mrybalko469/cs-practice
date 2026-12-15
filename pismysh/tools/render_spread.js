// Рендер журнала: PNG-превью каждой полосы + PDF. Запуск из корня папки pismysh:
//   NODE_PATH=$(npm root -g) node tools/render_spread.js spread/spread.html /tmp/out 2 pdf
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const [html, outDir, scaleArg, mode] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 }, deviceScaleFactor: Number(scaleArg || 1) });
  await page.goto('file://' + path.resolve(html), { waitUntil: 'networkidle' });
  await page.waitForFunction(() => document.body.dataset.flowDone === '1');
  const report = await page.evaluate(() => {
    const ov = id => { const e = document.getElementById(id); return { id, clientW: e.clientWidth, scrollW: e.scrollWidth, blocks: e.children.length, overflow: e.scrollWidth > e.clientWidth + 1 }; };
    // сколько места осталось внизу последних колонок: позиция низа последнего блока
    const lastBottom = id => { const e = document.getElementById(id); const l = e.lastElementChild; if (!l) return null; const r = l.getBoundingClientRect(), c = e.getBoundingClientRect(); return { lastBottom: Math.round(r.bottom - c.top), containerH: Math.round(c.height), lastRight: Math.round(r.right - c.left), w: Math.round(c.width) }; };
    // проверка, что ничего не вылезает за пределы полос
    const pages = [...document.querySelectorAll('.page, .cover')].map((p, i) => {
      const pr = p.getBoundingClientRect();
      let maxBottom = 0;
      p.querySelectorAll('*').forEach(el => { if (el.closest('.foot')) return; const r = el.getBoundingClientRect(); if (r.height > 0) maxBottom = Math.max(maxBottom, r.bottom - pr.top); });
      const foot = p.querySelector('.foot');
      return { i, h: Math.round(pr.height), contentBottom: Math.round(maxBottom), footTop: foot ? Math.round(foot.getBoundingClientRect().top - pr.top) : null };
    });
    const fonts = [...new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family))];
    return { A: ov('flowA'), B: ov('flowB'), lastA: lastBottom('flowA'), lastB: lastBottom('flowB'), firstB: document.getElementById('flowB').firstElementChild?.textContent.slice(0, 60), pages, fonts };
  });
  console.log(JSON.stringify(report, null, 1));
  const sheets = await page.$$('.sheet');
  for (let i = 0; i < sheets.length; i++) {
    await sheets[i].screenshot({ path: path.join(outDir, `sheet${i}.png`) });
  }
  if (mode === 'pdf') {
    await page.emulateMedia({ media: 'print' });
    await page.pdf({ path: path.join(outDir, 'out.pdf'), printBackground: true, preferCSSPageSize: true });
  }
  await browser.close();
})();
