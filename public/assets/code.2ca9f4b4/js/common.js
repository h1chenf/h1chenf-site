// 每一页都有的几样：搜索、放大看图、正文里引用的悬浮预览。
const root = document.documentElement.dataset.root;
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const make = (tag, props = {}, ...kids) => { const el = Object.assign(document.createElement(tag), props); el.append(...kids); return el; };
const files = $('.maker').getAttribute('href').endsWith('index.html') ? 'index.html' : '';
const pageUrl = (c, id) => `${root}${c}/${files}#${encodeURIComponent(id)}`;

let index;                                         // 全部小节的文字，第一次要用时才下载
const sections = () => index ??= fetch(`${root}search.json`).then((r) => { if (!r.ok) throw r; return r.json(); }).catch((e) => { index = null; throw e; });

const scrolled = () => document.body.classList.toggle('scrolled', scrollY > 40);
addEventListener('scroll', scrolled, { passive: true }); scrolled();

// ───────── 搜索 ─────────
const box = $('#search'), input = $('input', box), found = $('#found');
let picked = 0;

function rank(list, words) {
  const out = [];
  for (const s of list) {
    let score = 0;
    for (const w of words) {
      const t = s.t.toLowerCase().indexOf(w), x = s.x.toLowerCase().indexOf(w);
      if (t < 0 && x < 0 && !s.h.toLowerCase().includes(w)) { score = 0; break; }
      score += (t === 0 ? 60 : t > 0 ? 40 : 0) + (x >= 0 ? 10 + Math.min(8, s.x.toLowerCase().split(w).length - 1) : 0) + (s.h.toLowerCase().includes(w) ? 4 : 0);
    }
    if (score) out.push([score, s]);
  }
  return out.sort((a, b) => b[0] - a[0]).slice(0, 24).map((q) => q[1]);
}

function lit(text, words) {                        // 把搜的字标亮
  const f = document.createDocumentFragment(), re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'gi');
  text.split(re).forEach((part, i) => f.append(i % 2 ? make('mark', { textContent: part }) : part));
  return f;
}

async function search() {
  const words = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
  let list;
  try { list = await sections(); } catch { found.replaceChildren(make('p', { className: 'none', textContent: '没连上，过一会儿再试。' })); return; }
  const hits = words.length ? rank(list, words) : list.filter((s, i) => i === 0 || list[i - 1].c !== s.c);
  found.replaceChildren(...hits.map((s) => {
    const at = words.length ? Math.max(0, Math.min(...words.map((w) => { const k = s.x.toLowerCase().indexOf(w); return k < 0 ? 1e9 : k; }))) : 0, from = at > 1e8 ? 0 : Math.max(0, at - 18);
    const text = (from ? '…' : '') + s.x.slice(from, from + 110).replace(/\n/g, ' ');
    return make('a', { href: pageUrl(s.c, s.i), role: 'option' }, make('small', { textContent: `${s.n} ${s.h}` }), make('b', {}, words.length ? lit(s.t, words) : s.t), make('p', {}, words.length ? lit(text, words) : text));
  }));
  if (!hits.length) found.replaceChildren(make('p', { className: 'none', textContent: '没搜到。换个词试试，比如“影线”或者“残亭”。' }));
  pick(0);
}

function pick(i) {
  const all = $$('a', found); if (!all.length) return;
  picked = (i + all.length) % all.length;
  all.forEach((a, k) => a.setAttribute('aria-selected', k === picked));
  all[picked].scrollIntoView({ block: 'nearest' });
}

function openSearch() { $('#menu').hidePopover?.(); if (!box.open) box.showModal(); input.select(); search(); }
$$('[data-search]').forEach((b) => b.addEventListener('click', openSearch));
input.addEventListener('input', search);
input.addEventListener('keydown', (e) => {
  if (e.isComposing) return;
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); pick(picked + (e.key === 'ArrowDown' ? 1 : -1)); }
  if (e.key === 'Enter') { e.preventDefault(); $$('a', found)[picked]?.click(); }
  if (e.key === 'Escape') { e.preventDefault(); box.close(); }      // 不然第一下只会清空
});
found.addEventListener('click', (e) => { if (e.target.closest('a')) box.close(); });
box.addEventListener('click', (e) => { if (e.target === box) box.close(); });
addEventListener('keydown', (e) => {
  if (e.isComposing || /^(input|textarea|select)$/i.test(e.target.tagName)) return;
  if (e.key === '/' || (e.key.toLowerCase() === 'k' && (e.ctrlKey || e.metaKey))) { e.preventDefault(); openSearch(); }
});

// ───────── 目录：点了同一页里的链接也要收起来 ─────────
$('#menu').addEventListener('click', (e) => { if (e.target.closest('a')) $('#menu').hidePopover(); });

// ───────── 放大看图 ─────────
const shots = $$('[data-zoom]');
if (shots.length) {
  const img = make('img'), name = make('span'), go = (d) => show((now + d + shots.length) % shots.length); let now = 0;
  const button = (text, d) => make('button', { type: 'button', textContent: text, hidden: shots.length < 2, onclick: () => go(d) });
  const view = make('dialog', { className: 'zoom', ariaLabel: '放大看图' }, img, make('form', { method: 'dialog' }, button('上一张', -1), name, button('下一张', 1), make('button', { textContent: '关上' })));
  const show = (i) => { now = i; const small = $('img', shots[i]); img.src = shots[i].href; img.alt = small.alt; name.textContent = $('figcaption', shots[i].closest('figure'))?.textContent.trim() ?? ''; };
  document.body.append(view);
  shots.forEach((a, i) => a.addEventListener('click', (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); show(i); view.showModal(); }));
  view.addEventListener('keydown', (e) => { if (/^(ArrowRight|d)$/i.test(e.key)) go(1); if (/^(ArrowLeft|a)$/i.test(e.key)) go(-1); e.stopPropagation(); });
  view.addEventListener('click', (e) => { if (e.target === view || e.target === img) view.close(); });
}

export { $, $$, make, sections };
