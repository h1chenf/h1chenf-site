"""主角一个人打的灰模短片：给人挑动作用的，不是成品画面。没有挨打的人，下面一排点是这一套打几下，打中哪一下亮哪个。

  python solo_film.py yaozhu 出片.mp4 --no 3              # 原速两遍（镜头不动），再 1/3 慢放一遍（镜头跟着人）
  python solo_film.py yaozhu 出图.png --still 17,34,81   # 只出这几个招谱 tick 的静图
  python solo_film.py yaozhu 逐格.png --sheet 0,96,4      # 逐格小图，拼成一张；加 --zoom 1.5 放大、镜头跟着人

地上每一道短线是一米。慢放是把两格之间补出来的，不是一格放三遍。
除了他自己还要画别的（线、水花），写在招谱的 DRESS 里。
"""
from __future__ import annotations

import argparse
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from film_actor import Actor
from film_kit import DIM, H, LIGHT, W, Lens, bg, encoder, marks, write
from score_film import FONT
from skills_solo import DRESS, MOVES, SAY, perform

GROUND = 0.875
SLOW = 3                                                # 慢放几倍
HEAD, TAIL = 10, 16                                     # 每一遍开头、结尾各多站几格


class Solo:
    def __init__(self, move, no=0):
        self.s = s = perform(move)
        self.no, (_, _, self.name), self.say = no, MOVES[move], SAY[move]
        self.me = me = Actor(s)
        more = DRESS[move](me) if move in DRESS else (lambda u: [])     # 除了他还画什么
        self.parts = lambda u: [me.draw(me.at(u))] + more(u)
        self.n = self.me.n
        self.box = np.array([(v[:, 0].min(), v[:, 0].max()) for v in me.V])     # 取景只管人和刀
        self.lo, self.hi, self.top = self.box.min() - 0.15, self.box.max() + 0.15, max(v[:, 2].max() for v in me.V) + 0.06
        self.hits = [s.real[q["t"]] for q in s.hits]
        self.lens, self.gy = Lens(W, H), int(GROUND * H)

    def shoot(self, lens, base, u, c, ppm, gy):
        """第 u 格的画面。"""
        return lens.shoot(base, self.parts(u), c, ppm, gy)

    def title(self, tail):
        gy, t = self.gy, []
        x = 52
        if self.no:
            t.append(((x, gy + 32), str(self.no), 60, LIGHT))
            x += 48 + 34 * len(str(self.no))
        t += [((x, gy + 36), self.name, 56, LIGHT), ((x + 30 + 56 * len(self.name), gy + 58), self.say, 26, DIM), ((W - 50, gy + 88), tail, -24, DIM)]
        return write(bg(W, H, gy, (76, 60), (46, 38)), *t)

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
        mid, lens, wall = (self.lo + self.hi) / 2, Lens(w, h), bg(w, h, gy, (76, 60), (46, 38))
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
    ap.add_argument("move", choices=list(MOVES))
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
