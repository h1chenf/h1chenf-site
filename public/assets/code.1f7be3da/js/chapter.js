// 阅读页：读到哪一节、整座塔里爬到多高、点灯、引用的小节指上去先看一眼。
import { $, $$, make, sections } from './common.js';

const main = $('#main'), toc = $('.toc'), parts = $$('section', main), links = new Map($$('.toc a').map((a) => [decodeURIComponent(a.hash.slice(1)), a]));
const needle = $('.needle'), from = +needle.dataset.from, to = +needle.dataset.to, still = matchMedia('(prefers-reduced-motion: reduce)').matches;

let on = null, waiting = false;
function follow() {
  waiting = false;
  const line = innerHeight * 0.36, now = parts.findLast((s) => s.getBoundingClientRect().top < line) ?? parts[0], a = links.get(now.id);
  if (a && a !== on) {
    on?.classList.remove('on'); on = a; a.classList.add('on');
    const box = toc.getBoundingClientRect(), at = a.getBoundingClientRect();      // 小节太多、目录自己要滚的时候才动它。别用 scrollIntoView：手机上会把整页拽回目录
    if (at.top < box.top) toc.scrollTop -= box.top - at.top + 12; else if (at.bottom > box.bottom) toc.scrollTop += at.bottom - box.bottom + 12;
  }
  const r = main.getBoundingClientRect(), k = Math.min(1, Math.max(0, (innerHeight * 0.6 - r.top) / r.height));
  needle.style.setProperty('--at', (from + (to - from) * k).toFixed(4));
}
addEventListener('scroll', () => { if (!waiting) { waiting = true; requestAnimationFrame(follow); } }, { passive: true });
addEventListener('resize', follow); follow();

// ───────── 点灯、吹灯：从按钮那里亮开一圈 ─────────
const lamp = $('[data-lamp]'), html = document.documentElement;
const name = () => { const lit = html.classList.contains('lamp'); lamp.textContent = lit ? '吹灯' : '点灯'; lamp.setAttribute('aria-pressed', lit); $('meta[name="theme-color"]').content = lit ? '#f0e9db' : '#050505'; };
name();
lamp.addEventListener('click', () => {
  const change = () => { const lit = html.classList.toggle('lamp'); try { localStorage.lamp = lit ? 'on' : 'off'; } catch { /* 存不了就算了，这次照样亮 */ } name(); };
  if (still || !document.startViewTransition) return change();
  const b = lamp.getBoundingClientRect(), x = b.left + b.width / 2, y = b.top + b.height / 2, r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  html.classList.add('lighting');
  const t = document.startViewTransition(change);
  t.ready.then(() => html.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] }, { duration: 700, easing: 'cubic-bezier(.3,.6,.2,1)', pseudoElement: '::view-transition-new(root)' })).catch(() => {});
  t.finished.finally(() => html.classList.remove('lighting'));
});

// ───────── 引用的小节：指上去先看一眼 ─────────
if (matchMedia('(hover: hover)').matches && HTMLElement.prototype.showPopover) {
  const card = make('aside', { className: 'peek', popover: 'manual' }); document.body.append(card);
  let timer = 0;
  const hide = () => { clearTimeout(timer); timer = setTimeout(() => card.matches(':popover-open') && card.hidePopover(), 160); };
  const show = (a) => { clearTimeout(timer); timer = setTimeout(async () => {
    const [c, id] = a.dataset.ref.split('/'), s = (await sections().catch(() => [])).find((q) => q.c === c && q.i === id); if (!s) return;
    card.replaceChildren(make('small', { textContent: `${s.n} ${s.h}` }), make('b', { textContent: s.t }), make('p', { textContent: s.x.slice(0, 220).replace(/\n/g, ' ') }));
    if (!card.matches(':popover-open')) card.showPopover();
    const r = a.getClientRects()[0], w = card.offsetWidth, h = card.offsetHeight, below = r.bottom + 12 + h < innerHeight;
    card.style.left = `${Math.max(16, Math.min(innerWidth - w - 16, r.left - 24))}px`; card.style.top = `${below ? r.bottom + 12 : r.top - h - 12}px`;
  }, 180); };
  for (const a of $$('.ref')) { a.addEventListener('pointerenter', () => show(a)); a.addEventListener('pointerleave', hide); a.addEventListener('focus', () => a.matches(':focus-visible') && show(a)); a.addEventListener('blur', hide); }
  card.addEventListener('pointerenter', () => clearTimeout(timer)); card.addEventListener('pointerleave', hide); addEventListener('scroll', hide, { passive: true });
}
