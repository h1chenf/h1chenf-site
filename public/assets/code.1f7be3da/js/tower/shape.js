// 针塔和群山的形状。塔的胖瘦、檐、断环、针眼照着游戏里那座搭（tools/taper/world/tower.py），单位是米。

const UP = 10.5, WIDE = 22;                        // 塔图上的一格：高 10.5 米，宽 22 米
const TAU = Math.PI * 2;
export const LEAN = 0.06 * WIDE / UP;              // 每高一米往右歪多少
export const EYE = { y: 49.3 * UP, w: 0.74 * WIDE, h: 2.9 * UP };
export const FIRE_Y = EYE.y - EYE.h + 7;
export const EAVES = [1.9, 3.1, 4.3, 5.6, 6.9, 8.3, 9.8, 11.4, 13];
export const HOLES = { from: 14.6, step: 0.27, count: 54, turn: 0.42, start: -1.2 };
const RINGS = [[20.3, 2.2, 0.62], [23.4, -0.6, 0.5], [26.6, 1.0, 0.56]];
const SIDE = [[-1, 3.12], [0, 3.12], [0.14, 2.84], [0.36, 2.56], [0.7, 2.31], [1.2, 2.08], [2, 1.87], [3, 1.73], [4.4, 1.645],
  [6, 1.6], [10, 1.54], [16, 1.44], [24, 1.28], [32, 1.1], [38, 0.95], [41.5, 0.82], [43.5, 0.67], [45, 0.6], [46.2, 0.69],
  [48, 0.98], [49.8, 1.08], [51.4, 0.94], [53, 0.55], [54.2, 0.22], [55, 0.004]];

// 几十个点连成一条不打弯的线（保单调的三次插值）
function curve(pts) {
  const n = pts.length, d = [], m = [];
  for (let i = 0; i < n - 1; i++) d.push((pts[i + 1][1] - pts[i][1]) / (pts[i + 1][0] - pts[i][0]));
  m.push(d[0]);
  for (let i = 1; i < n - 1; i++) m.push(d[i - 1] * d[i] <= 0 ? 0 : 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]));
  m.push(d[n - 2]);
  return (x) => {
    let i = 0;
    while (i < n - 2 && x > pts[i + 1][0]) i++;
    const h = pts[i + 1][0] - pts[i][0], t = Math.min(1, Math.max(0, (x - pts[i][0]) / h)), t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * pts[i][1] + (t3 - 2 * t2 + t) * h * m[i] + (3 * t2 - 2 * t3) * pts[i + 1][1] + (t3 - t2) * h * m[i + 1];
  };
}
const half = curve(SIDE);
export const radiusAt = (y) => half(y / UP) * WIDE;
export const axisAt = (y) => y * LEAN;

// 每次都一样的随机数：塔和山不能刷新一次换个样
export function dice(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t ^= t + Math.imul(t ^ (t >>> 7), 61 | t);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const unit = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];

// 每点 7 个数：位置、朝向、是哪一样（0 塔身，1 檐，2 断环，3 针眼里头）
export function buildTower() {
  let out = new Float32Array(3.5e6), size = 0;      // 三百多万个数，用普通数组攒要慢一倍
  const put = (p, n, k) => {
    if (size + 7 > out.length) { const more = new Float32Array(out.length * 1.5); more.set(out); out = more; }
    out[size] = p[0]; out[size + 1] = p[1]; out[size + 2] = p[2]; out[size + 3] = n[0]; out[size + 4] = n[1]; out[size + 5] = n[2]; out[size + 6] = k; size += 7;
  };
  const quad = (a, b, c, d, k) => { const n = unit(cross(sub(b, a), sub(c, a))); for (const q of [a, b, c, a, c, d]) put(q, n, k); };

  // 塔身：一圈圈的棱，往上越收越细，到针眼那里再鼓出来
  const K = 168, hs = [];
  const span = (a, b, n) => { for (let i = 0; i < n; i++) hs.push(a + (b - a) * i / (n - 1)); };
  span(-0.6, 1.6, 18); span(1.75, 13.4, 60); span(13.65, 29.4, 56); span(29.7, 45.5, 54); span(45.7, 55, 58);
  const rib = (a, h) => 1 + (0.035 * Math.sin(a * 11 + 0.4) + 0.025 * Math.sin(a * 23 + 1.1) + 0.016 * Math.sin(a * 5)) * (1 + 0.5 * Math.sin(h * 0.7)) + 0.012 * Math.sin(a * 17 + h * 2.1);
  const at = (h, a) => { const r = half(h) * WIDE * rib(a, h), y = h * UP; return [y * LEAN + Math.cos(a) * r, y, Math.sin(a) * r]; };
  const rows = hs.map((h) => Array.from({ length: K + 1 }, (_, i) => {
    const a = i / K * TAU, e = 0.004;
    return [at(h, a), unit(cross(sub(at(Math.min(55, h + 0.02), a), at(h - 0.02, a)), sub(at(h, a + e), at(h, a - e))))];
  }));
  for (let j = 0; j < hs.length - 1; j++) for (let i = 0; i < K; i++) {
    const a = rows[j][i], b = rows[j + 1][i], c = rows[j + 1][i + 1], d = rows[j][i + 1];
    for (const q of [a, b, c, a, c, d]) put(q[0], q[1], 0);
  }

  // 一层雨檐：九道石檐，檐口挂着一根根蜡
  EAVES.forEach((h, k) => {
    const N = 220, rnd = dice(300 + k), y = h * UP, cx = y * LEAN, ri = half(h) * WIDE * 0.96, ro = half(h) * WIDE + 5.2 - k * 0.28;
    const p = (a, r, yy) => [cx + Math.cos(a) * r, yy, Math.sin(a) * r], wave = (a) => 1 + 0.018 * Math.sin(a * 9 + k) + 0.007 * Math.sin(a * 31 + k * 2);
    for (let i = 0; i < N; i++) {
      const a = i / N * TAU, b = (i + 1) / N * TAU, u = ro * wave(a), v = ro * wave(b);
      quad(p(a, ri, y + 2.1), p(a, u, y + 0.2), p(b, v, y + 0.2), p(b, ri, y + 2.1), 1);
      quad(p(a, u, y + 0.2), p(a, u - 0.05, y - 0.7), p(b, v - 0.05, y - 0.7), p(b, v, y + 0.2), 1);
      quad(p(a, u - 0.1, y - 0.6), p(a, ri, y - 1.4), p(b, ri, y - 1.4), p(b, v - 0.1, y - 0.6), 1);
      for (let d = 0; d < 2; d++) {                 // 蜡泪：一根根挂着，往下变细，底下收成一颗圆头
        const long = -Math.log(1 - rnd() * 0.99) * 1.25; if (long < 0.3) continue;
        const m = a + (b - a) * (d * 0.5 + 0.5 * rnd()), wide = 0.13 + 0.16 * rnd() + long * 0.03, r = ro * wave(m) - 0.12, tx = -Math.sin(m), tz = Math.cos(m);
        const at = [[0, 1.5], [0.12, 0.8], [0.6, 0.5], [0.88, 0.62], [0.96, 0.45], [1, 0]].map(([t, w]) => ({ c: p(m, r - t * 0.1, y - 0.45 - t * long), w: w * wide }));
        const side = (q, k) => [[q.c[0] + tx * q.w * k - Math.cos(m) * 0.12 * Math.abs(k), q.c[1], q.c[2] + tz * q.w * k - Math.sin(m) * 0.12 * Math.abs(k)], unit([Math.cos(m) + tx * k * 1.5, 0.05, Math.sin(m) + tz * k * 1.5])];
        for (let j = 0; j < 5; j++) for (const [k0, k1] of [[-1, 0], [0, 1]]) {
          const A = side(at[j], k0), B = side(at[j + 1], k0), C = side(at[j + 1], k1), D = side(at[j], k1);
          for (const q of [A, B, C, A, C, D]) put(q[0], q[1], 1);
        }
      }
    }
  });

  // 腰上三段断环，几根细撑连着塔身
  const bar = (a, b, r) => {
    const d = unit(sub(b, a)), s = unit(cross(d, Math.abs(d[1]) > 0.9 ? [1, 0, 0] : [0, 1, 0])), t = cross(d, s);
    const rim = (c, o) => [0, 1, 2].map((x) => c[x] + (s[x] * Math.cos(o) + t[x] * Math.sin(o)) * r);
    for (let i = 0; i < 6; i++) { const u = i / 6 * TAU, v = (i + 1) / 6 * TAU; quad(rim(a, u), rim(b, u), rim(b, v), rim(a, v), 2); }
  };
  for (const [h, start, part] of RINGS) {
    const y = h * UP, cx = y * LEAN, r = half(h) * WIDE + 13, N = 90, p = (a, rr, dy = Math.sin(a) * 2) => [cx + Math.cos(a) * rr, y + dy, Math.sin(a) * rr];
    for (let i = 0; i < N; i++) bar(p(start + i / N * TAU * part, r), p(start + (i + 1) / N * TAU * part, r), 0.85);
    for (let i = 0; i <= N; i += 15) { const a = start + i / N * TAU * part; bar(p(a, r), p(a, half(h) * WIDE * 0.9, 1), 0.42); }
  }

  // 针眼的内壁，和底下那一圈圆台
  const skin = (x, y, s) => {                       // 塔身在这一点有多厚：棱有高低，内壁要正好接到外皮上
    let z = Math.sqrt(Math.max(0.01, radiusAt(y) ** 2 - x * x));
    for (let k = 0; k < 6; k++) z = Math.sqrt(Math.max(0.01, (radiusAt(y) * rib(Math.atan2(s * z, x), y / UP)) ** 2 - x * x));
    return s * z * 0.997;
  };
  const N = 180, ring = Array.from({ length: N + 1 }, (_, i) => {
    const t = i / N * TAU, y = EYE.y + EYE.h * Math.sin(t), x = EYE.w * Math.cos(t);
    return { x: y * LEAN + x, y, back: skin(x, y, -1), front: skin(x, y, 1), n: unit([-Math.cos(t) / EYE.w, -Math.sin(t) / EYE.h, 0]) };
  });
  for (let i = 0; i < N; i++) {
    const a = ring[i], b = ring[i + 1];
    for (const [q, side] of [[a, 'back'], [b, 'back'], [b, 'front'], [a, 'back'], [b, 'front'], [a, 'front']]) put([q.x, q.y, q[side]], q.n, 3);
  }
  const fy = EYE.y - EYE.h + 4.2, fx = fy * LEAN, disc = (t, r, y) => [fx + Math.cos(t) * r, y, Math.sin(t) * r * 0.86];
  for (let i = 0; i < 48; i++) {
    const a = i / 48 * TAU, b = (i + 1) / 48 * TAU;
    for (const q of [disc(a, 0, fy), disc(a, 9.2, fy), disc(b, 9.2, fy)]) put(q, [0, 1, 0], 3);
    const na = unit([Math.cos(a), 0.3, Math.sin(a)]), nb = unit([Math.cos(b), 0.3, Math.sin(b)]), A = disc(a, 9.2, fy), B = disc(a, 10.4, fy - 4), C = disc(b, 10.4, fy - 4), D = disc(b, 9.2, fy);
    for (const [q, n] of [[A, na], [B, na], [C, nb], [A, na], [C, nb], [D, nb]]) put(q, n, 3);
  }
  return out.subarray(0, size);
}

// 绕着塔一整圈的石头孤峰，四层，越远越淡。每点 6 个数：位置、离峰顶多远、坡往哪边斜、第几层
export function buildPeaks() {
  const out = [];
  [[560, 78, 91, 26], [860, 170, 77, 30], [1250, 285, 53, 34], [1900, 400, 19, 44]].forEach(([dist, tall, seed, count], layer) => {
    const rnd = dice(seed), peaks = [];
    const add = (c, h, w) => peaks.push({ c, h, w, p: 2.1 + rnd() * 1.5, q: 0.5 + rnd() * 0.35, lean: (rnd() - 0.5) * 0.5 });
    for (let i = 0; i < count; i++) {
      const c = (i + rnd() * 0.95) / count * TAU, h = tall * (0.3 + 0.7 * rnd() ** 1.7), w = h / dist * (0.34 + 0.32 * rnd()) + 0.012;
      add(c, h, w);
      if (rnd() < 0.7) add(c + (rnd() < 0.5 ? -1 : 1) * w * (0.7 + rnd() * 0.6), h * (0.4 + rnd() * 0.38), w * (0.5 + rnd() * 0.5));      // 旁边再挤一座矮的
    }
    const N = 3000, crag = dice(seed + 9), jag = Array.from({ length: N }, () => crag()), bump = (i, n) => { const u = i / n, k = Math.floor(u), f = u - k; return jag[(k * 13) % N] * (1 - f) + jag[((k + 1) * 13) % N] * f; };
    const top = (a, i) => {
      let y = -60, s = 0;
      for (const k of peaks) {
        let d = a - k.c; d -= TAU * Math.round(d / TAU);
        let u = d / k.w; if (Math.abs(u) >= 1) continue;
        u += k.lean * u * (1 - Math.abs(u));
        const v = k.h * (1 - Math.abs(u) ** k.p) ** k.q;
        if (v > y) { y = v; s = u; }
      }
      const rough = (bump(i, 9) - 0.5) * 0.075 + (bump(i, 3) - 0.5) * 0.03;
      return y < 0 ? [y, 0] : [y * (1 + rough) + (jag[i % N] * 0.7 + jag[(i * 7) % N] * 0.3) * (1.2 + layer * 0.9), s];
    };
    let was = null;
    for (let i = 0; i <= N; i++) {
      const a = i / N * TAU, [y, s] = top(a, i % N), x = Math.sin(a) * dist, z = Math.cos(a) * dist, hi = [x, y, z, 0, s, layer], lo = [x, -60, z, y + 60, s, layer];
      if (was) out.push(...was[0], ...was[1], ...lo, ...was[0], ...lo, ...hi);
      was = [hi, lo];
    }
  });
  return new Float32Array(out);
}

// 从针眼底下牵出去的几根线，拉到远处的山头，中间坠下去一点。每点 4 个数：位置、浓淡
export function buildThreads() {
  const out = [], from = [axisAt(EYE.y - EYE.h), EYE.y - EYE.h + 3, 0];
  for (const [x, y, z, sag] of [[-780, 130, -640, 74], [-400, 170, -900, 52], [610, 150, -760, 44], [980, 110, -300, 86]]) {
    const N = 60, at = (t) => [from[0] + (x - from[0]) * t, from[1] + (y - from[1]) * t - Math.sin(t * Math.PI) * sag, from[2] + (z - from[2]) * t, 0.95 * (1 - t * 0.86)];
    for (let i = 0; i < N; i++) out.push(...at(i / N), ...at((i + 1) / N));
  }
  return new Float32Array(out);
}

// 崖头和崖上的草，贴着屏幕画：横竖都拿屏幕的高当 1，左下角是原点。每点 4 个数：横、竖、草尖摆多少、哪一刻摆
export const CLIFF = { top: 0.168, stand: -0.115 };  // 崖面多高；他站在离崖尖多远的地方
export function buildCliff() {
  const out = [], rnd = dice(23), noise = Array.from({ length: 64 }, () => rnd() - 0.5);
  const n = (x) => { const k = Math.floor(x), f = x - k; return noise[((k % 64) + 64) % 64] * (1 - f) + noise[(((k + 1) % 64) + 64) % 64] * f; };
  // 横坐标从崖尖往左数，0 是崖尖；他脚下那一块是平的
  const edge = (x) => {
    const flat = Math.exp(-(((x - CLIFF.stand) / 0.06) ** 2));
    return CLIFF.top + (1 - flat) * (n(x * 9) * 0.022 + n(x * 31) * 0.008 - Math.max(0, x + 0.05) ** 1.5 * 2.2) + Math.max(0, -x - 0.35) * 0.05;
  };
  const N = 300, tri = (a, b, c) => out.push(...a, ...b, ...c), p = (x, y, s = 0, t = 0) => [x, y, s, t];
  const under = (x) => { const d = Math.min(1, -x / 0.3); return edge(0) - 0.42 * d ** 1.2 - (n(x * 60) * 0.02 + n(x * 23 + 9) * 0.034) * Math.min(1, d * 6) - Math.min(d * 0.35, 0.012); };     // 越往里越厚
  for (let i = 0; i < N; i++) {
    const a = -2.6 * (1 - i / N) ** 1.6, b = -2.6 * (1 - (i + 1) / N) ** 1.6, la = Math.min(edge(a) - 0.004, under(a)), lb = Math.min(edge(b) - 0.004, under(b));
    tri(p(a, edge(a)), p(a, la), p(b, lb)); tri(p(a, edge(a)), p(b, lb), p(b, edge(b)));
  }
  for (let i = 0; i < 520; i++) {                  // 草：风从右边来，都往左倒
    const x = -2.5 * rnd() ** 1.5 - 0.002; if (Math.abs(x - CLIFF.stand) < 0.028) continue;
    const clump = 0.5 + 0.5 * Math.sin(x * 47) * Math.sin(x * 13 + 1), h = (0.012 + 0.05 * rnd() ** 2.2) * (0.5 + clump), w = 0.0011 + 0.0011 * rnd(), y = edge(x) - 0.004, lean = -h * (0.3 + 0.5 * rnd()), t = rnd() * 6.3;
    const m = [x + lean * 0.32, y + h * 0.62], sway = h * 0.55;
    tri(p(x - w, y), p(x + w, y), p(m[0] + w * 0.7, m[1], sway * 0.35, t)); tri(p(x - w, y), p(m[0] + w * 0.7, m[1], sway * 0.35, t), p(m[0] - w * 0.7, m[1], sway * 0.35, t));
    tri(p(m[0] - w * 0.7, m[1], sway * 0.35, t), p(m[0] + w * 0.7, m[1], sway * 0.35, t), p(x + lean, y + h, sway, t));
  }
  return new Float32Array(out);
}
