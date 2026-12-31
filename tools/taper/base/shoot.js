// node shoot.js 清单.json   一张一项：{html, out, w, clear, q}。clear = 背景透明；out 是 .jpg 就存 jpg
const { chromium } = require('playwright'); const fs = require('fs');
(async () => {
  const list = JSON.parse(fs.readFileSync(process.argv[2])); const b = await chromium.launch(); let i = 0;
  const work = async () => { while (i < list.length) { const j = list[i++]; const p = await b.newPage({ viewport: { width: j.w || 1920, height: j.h || 1080 }, deviceScaleFactor: 1 });
    p.on('pageerror', e => console.log('错', j.out, String(e).slice(0, 200))); await p.goto('file://' + j.html); await p.evaluate(() => document.fonts.ready);
    const o = { path: j.out, omitBackground: !!j.clear, fullPage: true }; if (/jpg$/.test(j.out)) { o.type = 'jpeg'; o.quality = j.q || 90; } await p.screenshot(o);
    const s = await p.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.scrollHeight]); console.log(j.out.split('/').pop(), s.join('×')); await p.close(); } };
  await Promise.all([work(), work(), work()]); await b.close();
})();
