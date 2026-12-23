"""主角一个人打的灰模短片：给人挑动作用的，不是成品画面。没有挨打的人，下面一排点是这一套打几下，打中哪一下亮哪个。

  python solo_film.py yaozhu 出片.mp4 --no 3              # 原速两遍（镜头不动），再 1/3 慢放一遍（镜头跟着人）
  python solo_film.py yaozhu 出图.png --still 17,34,81   # 只出这几个招谱 tick 的静图
  python solo_film.py gundeng 逐格.png --sheet 0,96,4     # 逐格小图，拼成一张（影子的招用它看，score_view 只画得出人）

地上每一道短线是一米。慢放是把两格之间补出来的，不是一格放三遍。
影子的招（skills_shadow.py）除了他自己还有别的东西要画：灯、线、另一个他，写在招谱的 DRESS 里。
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from film_kit import DIM, H, LIGHT, W, Lens, bg, encoder, marks, write
from score_film import FONT
from score_view import book
from shadow_kit import Actor

GROUND = 0.875
SLOW = 3                                                # 慢放几倍
HEAD, TAIL = 10, 16                                     # 每一遍开头、结尾各多站几格


def halo(im, x, y, r, gain):
    """灯光：在画面上加一团圆的亮。"""
    h, w = im.shape[:2]
    r = int(r)
    x0, x1, y0, y1 = max(0, x - r), min(w, x + r), max(0, y - r), min(h, y + r)
    if x0 >= x1 or y0 >= y1:
        return im
    d = np.hypot(np.arange(x0, x1)[None, :] - x, np.arange(y0, y1)[:, None] - y) / r
    a = (np.clip(1 - d, 0, 1) ** 2 * gain * 256).astype(np.uint16)[..., None]
    q = im[y0:y1, x0:x1].astype(np.uint16)
    im[y0:y1, x0:x1] = (q + (((np.array([255, 236, 196], np.uint16) - np.minimum(q, 190)) * a) >> 8)).clip(0, 255).astype(np.uint8)
    return im


class Solo:
    def __init__(self, move, no=0):
        m = book(move)
        self.s = s = m.perform(move)
        self.no, self.name, self.say = no, m.MOVES[move][2], m.SAY[move]
        self.me = Actor(s)
        dress = getattr(m, "DRESS", {}).get(move)
        self.shadow = dress is not None
        self.parts = dress(self.me) if dress else (lambda u: [self.me.draw(self.me.at(u))])
        self.n = self.me.n
        lo, hi, top = [], [], []
        for k in range(self.n):
            q = [p[0] for p in self.parts(k) if not isinstance(p[0], str) and len(p) == 3]      # 第四项写了东西的不管出不出画面
            lo.append(min(v[:, 0].min() for v in q))
            hi.append(max(v[:, 0].max() for v in q))
            top.append(max(v[:, 2].max() for v in q))
        self.box = np.stack([lo, hi], 1)
        self.lo, self.hi, self.top = min(lo) - 0.15, max(hi) + 0.15, max(top) + 0.06
        self.hits = sorted([s.real[q["t"]] for q in s.hits] + [m_ for m_ in getattr(s, "marks", [])])
        self.lens, self.gy = Lens(W, H), int(GROUND * H)

    def shoot(self, lens, base, u, c, ppm, gy):
        """第 u 格的画面。影子的招：灯把墙照亮一团；地面以下的都遮掉（他能沉进地里）。"""
        P = self.parts(u)
        im = base.copy()
        for p in P:
            if isinstance(p[0], str):                       # ("光", x, z, 照多远（米）, 多亮)
                x, z, r, gain = p[1:]
                halo(im, int(lens.w / 2 + (x - c) * ppm), int(gy - z * ppm), r * ppm, gain)
        keep = im[gy + 2:].copy()
        im = lens.shoot(im, [p[:3] for p in P if not isinstance(p[0], str)], c, ppm, gy)
        if self.shadow:
            im[gy + 2:] = keep
        return im

    def title(self, tail):
        gy, t = self.gy, []
        x = 52
        if self.no:
            t.append(((x, gy + 32), str(self.no), 60, LIGHT))
            x += 48 + 34 * len(str(self.no))
        t += [((x, gy + 36), self.name, 56, LIGHT), ((x + 30 + 56 * len(self.name), gy + 58), self.say, 26, DIM), ((W - 50, gy + 88), tail, -24, DIM)]
        return write(bg(W, H, gy, *(((122, 98), (58, 46)) if self.shadow else ((76, 60), (46, 38)))), *t)

    def dots(self, im, u):
        """右下角一排点：打中一下亮一个。"""
        g, n = 38, len(self.hits)
        x0, y = W - 62 - g * (n - 1), self.gy + 52
        x1 = W - 44
        q = Image.fromarray(im[y - 18:y + 18, x0 - 18:x1])
        q = q.resize((q.width * 3, q.height * 3), Image.BICUBIC)
        d = ImageDraw.Draw(q)
        for j, h in enumerate(self.hits):
            c, since = (18 + g * j) * 3, u - h
            r = (9 + 6 * max(0.0, 1 - since / 7.0) if since >= -1e-6 else 7) * 3
            box = (c - r, 54 - r, c + r, 54 + r)
            if since >= -1e-6:
                d.ellipse(box, fill=LIGHT)
            else:
                d.ellipse(box, outline=(118, 120, 125), width=5)
        im[y - 18:y + 18, x0 - 18:x1] = np.asarray(q.resize((q.width // 3, q.height // 3), Image.LANCZOS))
        return im

    def fast(self):
        """原速：镜头不动，整套都在画面里。"""
        ppm = min(W / (self.hi - self.lo), (self.gy - 16) / self.top, 330.0)
        c = (self.lo + self.hi) / 2
        base = marks(self.title("原速"), c, ppm, self.gy)
        for k in [0] * HEAD + list(range(self.n)) + [self.n - 1] * TAIL:
            yield self.dots(self.shoot(self.lens, base, k, c, ppm, self.gy), k)

    def slow(self, us=None):
        """慢放：镜头跟着人慢慢走，人大一点。"""
        r = 30
        ker = np.exp(-0.5 * (np.arange(-r, r + 1) / 12.0) ** 2)
        cam = np.convolve(np.pad(self.box.mean(1), r, mode="edge"), ker / ker.sum(), mode="valid")
        half = np.abs(self.box - cam[:, None]).max() + 0.10
        ppm = min(W / 2 / half, (self.gy - 14) / self.top, 400.0)
        base = self.title("1/3 慢放")
        for u in np.arange(0, self.n - 1 + 1e-6, 1 / SLOW) if us is None else us:
            c = float(np.interp(u, np.arange(self.n), cam))
            yield self.dots(self.shoot(self.lens, marks(base.copy(), c, ppm, self.gy), u, c, ppm, self.gy), u)

    def sheet(self, us, cols=6, w=320, h=200, zoom=1.0):
        """逐格小图：镜头不动；zoom 大于 1 就跟着人走。红框 = 打中的那一格。"""
        gy = int(GROUND * h)
        ppm = min(w / (self.hi - self.lo), (gy - 4) / self.top, 200.0) * zoom
        mid, lens, wall = (self.lo + self.hi) / 2, Lens(w, h), bg(w, h, gy, *((122, 98), (58, 46)))
        f = ImageFont.truetype(FONT, 14)
        sh = Image.new("RGB", (cols * w, math.ceil(len(us) / cols) * h), (26, 26, 30))
        for j, u in enumerate(us):
            c = mid if zoom <= 1 else float(np.interp(u, np.arange(self.n), self.box.mean(1)))
            im = Image.fromarray(self.shoot(lens, marks(wall.copy(), c, ppm, gy), u, c, ppm, gy))
            d = ImageDraw.Draw(im)
            d.text((5, 3), f"{u:g}", font=f, fill=(250, 225, 140))
            if any(abs(u - q) < 0.51 for q in self.hits):
                d.rectangle([0, 0, w - 1, h - 1], outline=(235, 70, 50), width=2)
            sh.paste(im, (j % cols * w, j // cols * h))
        return sh


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move")
    ap.add_argument("out")
    ap.add_argument("--no", type=int, default=0, help="第几套（写在名字前面）")
    ap.add_argument("--still", default="", help="只出这几个招谱 tick 的静图（慢放那种画面）")
    ap.add_argument("--wide", action="store_true", help="静图用原速那种画面")
    ap.add_argument("--sheet", default="", help="起,止,步：逐格小图拼一张")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--cell", default="320x200")
    ap.add_argument("--zoom", type=float, default=1.0)
    a = ap.parse_args()
    f = Solo(a.move, a.no)
    if a.sheet:
        x0, x1, dx = (float(v) for v in a.sheet.split(","))
        w, h = (int(v) for v in a.cell.split("x"))
        f.sheet(list(np.arange(x0, min(x1, f.n - 1) + 1e-6, dx)), a.cols, w, h, a.zoom).save(a.out)
        return
    if a.still:
        ts = [float(t) for t in a.still.split(",")]
        us = [min(f.s.m.real(t), f.n - 1) for t in ts]
        ims = [q for k, q in enumerate(f.fast()) if k - HEAD in us] if a.wide else f.slow(us)
        for t, im in zip(ts, ims):
            Image.fromarray(im).save(a.out.replace(".png", f"_{t:g}.png"))
        return
    ff = encoder(a.out, 19)
    fast = [q.tobytes() for q in f.fast()]
    for _ in range(2):
        for q in fast:
            ff.stdin.write(q)
    for q in f.slow():
        ff.stdin.write(q.tobytes())
    ff.stdin.close()
    ff.wait()
    print(a.out, f.n, "格")


if __name__ == "__main__":
    main()
