// 两张当场算出来的贴图：雾和雨夜用的噪声、塔身上淌下来的蜡。不下载图片，也不占仓库。
import { dice } from './shape.js';

// 红：云那么大的一团团；绿：细一档的；蓝：胶片颗粒
export function noiseMap(size = 256) {
  const rnd = dice(7), px = new Uint8Array(size * size * 4), s = (t) => t * t * (3 - 2 * t);
  const layer = (n) => {
    const g = Float32Array.from({ length: n * n }, () => rnd()), wrap = (k) => ((k % n) + n) % n;
    return (x, y) => {
      const u = x * n / size, v = y * n / size, i = Math.floor(u), j = Math.floor(v), a = s(u - i), b = s(v - j);
      const r0 = wrap(j) * n, r1 = wrap(j + 1) * n, c0 = wrap(i), c1 = wrap(i + 1);
      return (g[r0 + c0] * (1 - a) + g[r0 + c1] * a) * (1 - b) + (g[r1 + c0] * (1 - a) + g[r1 + c1] * a) * b;
    };
  };
  const sum = (set) => (x, y) => { let v = 0, w = 0.5, all = 0; for (const f of set) { v += f(x, y) * w; all += w; w *= 0.52; } return v / all; };
  const big = sum([4, 8, 16, 32, 64].map(layer)), fine = sum([16, 32, 64, 128].map(layer)), k = (v) => Math.max(0, Math.min(255, (v - 0.5) * 485 + 128));
  for (let y = 0, i = 0; y < size; y++) for (let x = 0; x < size; x++, i += 4) { px[i] = k(big(x, y)); px[i + 1] = k(fine(x, y)); px[i + 2] = rnd() * 255; px[i + 3] = 255; }
  return { size: [size, size], px };
}

// 蜡：几百道往下淌的蜡，一道压一道，底下收成圆头。红绿存朝向，蓝存高低，四边接得上
export function waxMap(W = 512, H = 1024) {
  const rnd = dice(41), z = new Float32Array(W * H);
  for (let k = 0; k < 430; k++) {
    const big = 1 - k / 430, w = 2.2 + 25 * big ** 2.4 * (0.5 + 0.5 * rnd()), x0 = rnd() * W, y0 = rnd() * H, len = (110 + 760 * rnd() ** 1.5) * (0.45 + 0.55 * big + 0.25 * rnd());
    const base = (1 - big) * 9 + rnd() * 5, bend = rnd() * 6.3, sway = 1 + w * 0.22;
    for (let j = 0; j < len + w * 1.4; j++) {
      const y = (Math.floor(y0) + j) % H, left = len - j, r = w * (0.78 + 0.42 * Math.exp(-((left / (w * 2.6)) ** 2))), cx = x0 + Math.sin(j * 0.011 + bend) * sway + Math.sin(j * 0.037 + bend * 2) * sway * 0.3;
      const rise = Math.min(1, j / (len * 0.45)), end = left < 0 ? 1 - (left / (w * 1.4)) ** 2 : 1; if (end <= 0) break;
      const rr = r * Math.sqrt(end), top = (base + r * 0.85 * Math.sqrt(end)) * rise * rise * (3 - 2 * rise);
      for (let i = Math.ceil(cx - rr); i <= cx + rr; i++) {
        const u = (i - cx) / rr, v = top * Math.sqrt(Math.max(0, 1 - u * u)), q = y * W + ((i % W) + W) % W;
        if (v > z[q]) z[q] = v;
      }
    }
  }
  const px = new Uint8Array(W * H * 4), at = (x, y) => z[((y + H) % H) * W + ((x + W) % W)];
  for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i += 4) {
    const dx = (at(x + 1, y) - at(x - 1, y)) * 0.34, dy = (at(x, y + 1) - at(x, y - 1)) * 0.34, l = 1 / Math.sqrt(dx * dx + dy * dy + 1);
    px[i] = 127.5 - dx * l * 127; px[i + 1] = 127.5 + dy * l * 127; px[i + 2] = Math.min(255, at(x, y) * 7.4); px[i + 3] = 255;
  }
  return { size: [W, H], px };
}
