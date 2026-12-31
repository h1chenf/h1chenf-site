// 从首页那座塔拍定格：七章页头的底图、没有 WebGL 时首页用的图、分享到别处时的封面。
// 用法：node site/tools/stills.js [og poster stop-world …]      不写名字就全拍。要装 playwright；改了塔的画面才用跑
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');

const SITE = path.resolve(__dirname, '..'), OUT = path.join(SITE, 'static/images');
const want = process.argv.slice(2);
const chapters = [...fs.readFileSync(path.join(SITE, 'site.toml'), 'utf8').matchAll(/\[\[chapter\]\][\s\S]*?id = "(\w+)"[\s\S]*?rise = ([\d.]+)/g)].map((m) => ({ id: m[1], rise: +m[2] }));
const kinds = { '.js': 'text/javascript', '.webp': 'image/webp', '.html': 'text/html', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const pages = {
  '/shoot': '<!DOCTYPE html><body></body>',
  '/cover': `<!DOCTYPE html><style>@font-face{font-family:F;src:url(/static/fonts/fangsong.woff2)}@font-face{font-family:S;src:url(/static/fonts/serif.woff2)}body{margin:0;width:1200px;height:630px;overflow:hidden;background:#000}canvas{position:absolute;inset:0;width:1200px;height:630px}p{position:absolute;margin:0;left:60px;bottom:26px;color:#ece7dc;font:34px/1.3 F;letter-spacing:.06em}span{margin-left:.55em;color:#a8a298;font:500 24px/1 S}</style><canvas></canvas><p>烛城<span>Taper</span></p>`,
};
const server = http.createServer((q, r) => {
  const p = decodeURIComponent(q.url.split('?')[0]);
  if (pages[p]) { r.setHeader('content-type', 'text/html;charset=utf-8'); return r.end(pages[p]); }
  const f = path.join(SITE, p); if (!f.startsWith(SITE) || !fs.existsSync(f)) { r.statusCode = 404; return r.end(); }
  r.setHeader('content-type', kinds[path.extname(f)] || 'application/octet-stream'); fs.createReadStream(f).pipe(r);
});

// 在网页里跑：画一格，返回压好的图
async function shoot({ w, h, scale, type, quality, ...view }) {
  const { createScene } = await import('/js/tower/scene.js');
  const pic = async (n) => { const i = new Image(); i.src = `/static/images/${n}.webp`; await i.decode(); return i; };
  const canvas = document.querySelector('canvas') ?? document.createElement('canvas'), hero = pic('hero-idle'), folk = pic('folk'); await Promise.all([hero, folk]);
  const s = createScene(canvas, { hero, folk }); await new Promise((r) => setTimeout(r, 50));
  s.resize(w, h, scale); s.draw({ time: 20, push: 0, px: 0, py: 0, step: 2, ...view });
  const blob = await new Promise((r) => canvas.toBlob(r, type, quality)), b = new Uint8Array(await blob.arrayBuffer());
  let t = ''; for (let i = 0; i < b.length; i += 8192) t += String.fromCharCode(...b.subarray(i, i + 8192)); return btoa(t);
}

server.listen(0, async () => {
  const base = `http://localhost:${server.address().port}`, browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const save = (name, data) => { fs.writeFileSync(path.join(OUT, name), Buffer.from(data, 'base64')); console.log(name, Math.round(data.length * 0.75 / 1024), 'KB'); };
  const one = async (name, view) => { const p = await browser.newPage(); p.on('pageerror', (e) => { throw e; }); await p.goto(`${base}/shoot`); save(name, await p.evaluate(shoot, view)); await p.close(); };
  const webp = { type: 'image/webp', quality: 0.72, scale: 1, grain: 0 };
  const jobs = {
    ...Object.fromEntries(chapters.map((c) => [`stop-${c.id}`, () => one(`stop-${c.id}.webp`, { ...webp, w: 2000, h: 960, view: 'climb', rise: c.rise })])),
    poster: () => one('poster.webp', { ...webp, w: 1920, h: 1080, view: 'far' }),
    og: async () => {
      const p = await browser.newPage({ viewport: { width: 1200, height: 630 } }); await p.goto(`${base}/cover`); await p.evaluate(shoot, { ...webp, w: 1200, h: 630, view: 'far', grain: 0.6 });
      await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: path.join(SITE, 'static/og.jpg'), type: 'jpeg', quality: 84 }); console.log('og.jpg');
    },
  };
  await Promise.all(Object.keys(jobs).filter((k) => !want.length || want.includes(k)).map((k) => jobs[k]()));
  await browser.close(); server.close();
});
