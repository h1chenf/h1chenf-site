// 首页的镜头：滚到哪，画布上的镜头就到哪。
// 开场和那一段话：远远看着塔，慢慢推近。实机画面：画布盖住了，不画。七章：贴着塔壁往上爬，停在火跟前。
import { $, $$ } from './common.js';
import { createScene } from './tower/scene.js';

const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const canvas = $('#night'), title = $('.title'), down = $('.down'), walk = $('.walk'), climb = $('.climb'), flame = $('.flame'), brief = $('.brief'), needle = $('.needle');
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), ease = (t) => t * t * (3 - 2 * t);
const picture = async (src) => { const i = new Image(); i.src = src; await i.decode(); return i; };

// ───────── 实机画面：往下滚，路往左走，他在原地跑 ─────────
const road = $('.road', walk), list = $('ol', road), items = $$('li', list), ground = $('.ground', walk), runner = $('.runner', walk), [back, next] = $$('.steps button', walk);
const FRAMES = 18, REST = 16, STRIDE = 214;        // 一圈 18 格，站着 16 格；跑一圈路往后退多少像素
let along = 0, target = 0, long = 0, moved = 0, ran = 0, facing = 1;
const pinned = !still && CSS.supports('position', 'sticky');
walk.classList.toggle('pinned', pinned);
runner.style.backgroundImage = `url("${runner.dataset.stand}")`;

const fromTop = () => walk.getBoundingClientRect().top + scrollY;
const spot = (li) => clamp(li.offsetLeft - (innerWidth - li.offsetWidth) / 2, 0, long);
function measure() {
  long = Math.max(0, list.scrollWidth - innerWidth);
  if (pinned) walk.style.setProperty('--len', long);
}
const nearest = () => { const x = pinned ? target : road.scrollLeft; return items.reduce((best, li, i) => Math.abs(spot(li) - x) < Math.abs(spot(items[best]) - x) ? i : best, 0); };
function goTo(i) {
  const x = spot(items[clamp(i, 0, items.length - 1)]);
  if (pinned) scrollTo({ top: fromTop() + x, behavior: 'smooth' }); else road.scrollTo({ left: x, behavior: still ? 'auto' : 'smooth' });
}
back.addEventListener('click', () => goTo(nearest() - 1));
next.addEventListener('click', () => goTo(nearest() + 1));
items.forEach((li, i) => $('a', li).addEventListener('focus', (e) => { if (e.target.matches(':focus-visible')) goTo(i); }));
const inWalk = () => { const r = walk.getBoundingClientRect(); return r.top < innerHeight * 0.4 && r.bottom > innerHeight * 0.6; };
addEventListener('keydown', (e) => {
  if (e.ctrlKey || e.metaKey || e.altKey || /^(input|textarea)$/i.test(e.target.tagName) || !inWalk() || $('dialog[open]')) return;
  const d = /^(d|ArrowRight)$/i.test(e.key) ? 1 : /^(a|ArrowLeft)$/i.test(e.key) ? -1 : 0;
  if (d) { e.preventDefault(); goTo(nearest() + d); }
});

let pose = '';
function run(now) {
  const box = walk.getBoundingClientRect(); if (box.top > innerHeight || box.bottom < 0) return;
  target = pinned ? clamp(-box.top, 0, long) : road.scrollLeft;
  const was = along; along += (target - along) * (pinned ? 0.16 : 1); if (Math.abs(target - along) < 0.2) along = target;
  const step = along - was;
  if (step) { if (pinned) walk.style.setProperty('--x', along.toFixed(1)); else ground.style.setProperty('--x', along.toFixed(1)); }
  if (Math.abs(step) > 0.4) { facing = Math.sign(step); moved = now; ran += Math.abs(step); }
  const running = now - moved < 90, kind = running ? 'run' : 'stand';
  if (pose !== kind) { pose = kind; runner.style.backgroundImage = `url("${runner.dataset[kind]}")`; }
  const f = running ? Math.floor(ran / STRIDE * FRAMES) % FRAMES : Math.floor(now / 1000 * 6) % REST;
  runner.style.backgroundPositionX = `${-f * runner.clientWidth}px`; runner.style.scale = `${facing} 1`;
  back.disabled = target < 4; next.disabled = target > long - 4;
}
new Image().src = runner.dataset.run;

// ───────── 爬塔：滚到哪一章，就爬到那一章的高处 ─────────
const stops = [...$$('.stop'), flame].map((el) => ({ el, rise: +el.dataset.rise }));
let marks = [];
function survey() {                                // 每一章的中线在页面的多高处
  marks = stops.map(({ el, rise }) => { const r = el.getBoundingClientRect(); return { y: r.top + scrollY + Math.min(r.height, innerHeight) / 2, rise }; });
  marks.unshift({ y: climb.getBoundingClientRect().top + scrollY - innerHeight * 0.2, rise: 0 });
}
function riseAt(y) {
  let i = 0; while (i < marks.length - 2 && y > marks[i + 1].y) i++;
  const a = marks[i], b = marks[i + 1]; return a.rise + (b.rise - a.rise) * clamp((y - a.y) / (b.y - a.y));
}

// 点进一章：章名从这里飞到那一页的页头（浏览器支持才有）
const names = $$('.stop h2 span');
names.forEach((el) => el.closest('a').addEventListener('click', () => names.forEach((q) => { q.style.viewTransitionName = q === el ? 'chapter' : ''; })));

// ───────── 画 ─────────
let scene = null, rise = 0, push = 0, step = 0, sharp = Math.min(devicePixelRatio || 1, 2), last = 0, drawn = 0, clock = 12;
const mouse = { x: 0, y: 0, px: 0, py: 0 };
addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') { mouse.x = e.clientX / innerWidth * 2 - 1; mouse.y = 1 - e.clientY / innerHeight * 2; } }, { passive: true });

function fit() { measure(); survey(); scene?.resize(innerWidth, innerHeight, sharp); drawn = 0; }

// 画不动就降一档清晰度。降了还是一样慢，就不是画面拖的（比如手机省电时只给 30 帧）：升回去，把这个快慢当成正常
let frames = 0, spent = 0, before = 0, prior = sharp, limit = 0.024;
function adapt(dt) {
  spent += dt; if (++frames < 30) return;
  const pace = spent / frames, now = sharp; frames = spent = 0;
  if (before && pace > before * 0.88) { sharp = prior; limit = pace * 1.25; before = 0; }
  else if (pace > limit && sharp > 0.6) { prior = sharp; sharp = Math.max(0.6, sharp * 0.75); before = pace; }
  else before = 0;
  if (sharp !== now) scene.resize(innerWidth, innerHeight, sharp);
}

function paint(now, dt) {
  const top = climb.getBoundingClientRect().top, covered = walk.getBoundingClientRect(), hidden = covered.top <= 0 && covered.bottom >= innerHeight;
  const near = top < innerHeight, y = scrollY + innerHeight / 2, to = riseAt(y), pushed = clamp(scrollY / (brief.offsetTop + brief.offsetHeight - innerHeight * 0.4));
  const fire = flame.getBoundingClientRect();
  document.body.classList.toggle('climbing', top < innerHeight * 0.5 && fire.top > innerHeight * 0.4);
  document.body.classList.toggle('day', fire.bottom < innerHeight * 0.95);
  if (!drawn) { rise = to; push = pushed; }        // 从别处退回来：直接在该在的地方，不从头飞一遍
  const was = rise; rise += (to - rise) * Math.min(1, dt * 5.5); if (Math.abs(to - rise) < 1e-5) rise = to;
  step += (rise - was) * 497 / 1.24 * 12 * 0.42;   // 爬了多少米，换成手脚动了几格
  needle.style.setProperty('--at', rise.toFixed(4));
  push += (pushed - push) * Math.min(1, dt * 5);
  if (!scene || hidden || document.hidden || fire.bottom < 0) return;
  title.style.opacity = down.style.opacity = clamp(1 - scrollY / (innerHeight * 0.4));
  mouse.px += (mouse.x - mouse.px) * Math.min(1, dt * 2.2); mouse.py += (mouse.y - mouse.py) * Math.min(1, dt * 2.2);
  if (still && drawn && Math.abs(was - rise) < 1e-4) return;
  if (!still) { clock += dt; adapt(dt); }
  scene.draw({ view: near ? 'climb' : 'far', time: clock, rise, push: ease(clamp(push)), px: mouse.px, py: mouse.py, step: Math.floor(((step % 12) + 12) % 12) });
  if (!drawn++) requestAnimationFrame(() => canvas.classList.add('lit'));
}

function loop(now) {
  const dt = Math.min(0.1, (now - last) / 1000 || 0.016); last = now;
  run(now); paint(now, dt);
  requestAnimationFrame(loop);
}

addEventListener('resize', fit); addEventListener('load', fit); document.fonts?.ready.then(fit);
fit(); requestAnimationFrame(loop);
requestAnimationFrame(() => setTimeout(() => {
  const hero = picture(canvas.dataset.hero), folk = picture(canvas.dataset.folk);
  try { scene = createScene(canvas, { hero, folk }); } catch (e) { console.error(e); }
  Promise.allSettled([hero, folk]).then(() => { drawn = 0; });      // 关掉动画的人只画一格：图到了要补画
  if (scene) { canvas.addEventListener('webglcontextlost', () => { scene = null; }); fit(); return; }
  const img = Object.assign(new Image(), { className: 'night', alt: '', src: canvas.dataset.poster }); img.decode().then(() => { canvas.replaceWith(img); requestAnimationFrame(() => img.classList.add('lit')); });
}, 30));
