"""主角一个人打的灰模短片：给人挑动作用的，不是成品画面。没有挨打的人，下面一排点是这一套打几下，打中哪一下亮哪个。

  python solo_film.py yaozhu 出片.mp4 --no 3              # 原速两遍（镜头不动），再 1/3 慢放一遍（镜头跟着人）
  python solo_film.py yaozhu 出图.png --still 17,34,81   # 只出这几个招谱 tick 的静图

地上每一道短线是一米。慢放是把两格之间补出来的，不是一格放三遍。
"""
from __future__ import annotations

import argparse

import numpy as np
from PIL import Image, ImageDraw

from body3 import slerp_m
from film_kit import DIM, H, LIGHT, W, Lens, bg, encoder, marks, write
from score_film import face_light
from score_view import HERO_GREY
from skills_solo import MOVES, SAY, perform

GROUND = 0.875
SLOW = 3                                                # 慢放几倍
HEAD, TAIL = 10, 16                                     # 每一遍开头、结尾各多站几格


def clay(s):
    """灰模的颜色：每块料子一个灰度，按光连续地过渡。游戏里他是近黑的，看动作时胳膊和身子会糊成一片，这里调亮。"""
    F, C = s.mesh()
    g = (42 + HERO_GREY * 0.82)[C]
    return F, lambda V: np.repeat(np.clip(g * (0.42 + 0.98 * np.clip(face_light(V, F) * 0.5 + 0.5, 0, 1)), 0, 246).astype(np.uint8)[:, None], 3, 1)


class Solo:
    def __init__(self, move, no=0):
        self.s = s = perform(move)
        self.no, (_, _, self.name), self.say = no, MOVES[move], SAY[move]
        self.fr, self.nb = s.m.frames, len(s.r.V)
        self.n = len(self.fr)
        self.V = [s.verts(k).astype(np.float32) for k in range(self.n)]
        self.F, self.col = clay(s)
        self.lo, self.hi = min(v[:, 0].min() for v in self.V) - 0.15, max(v[:, 0].max() for v in self.V) + 0.15
        self.top = max(v[:, 2].max() for v in self.V) + 0.06
        self.hits = [s.real[q["t"]] for q in s.hits]
        self.lens, self.gy = Lens(W, H), int(GROUND * H)

    def verts(self, u):
        """第 u 格（可以是半格）的顶点：身子和布直接补，刀是硬的，按转过的角度补。"""
        k = int(min(self.n - 1, max(0, np.floor(u))))
        w = u - k
        if w < 1e-6 or k + 1 >= self.n:
            return self.V[k]
        V = self.V[k] * (1 - w) + self.V[k + 1] * w
        a, b = self.fr[k], self.fr[k + 1]
        q = (self.V[k][self.nb:] - a["sword_o"]) @ a["sword_R"]
        V[self.nb:] = q @ slerp_m(a["sword_R"], b["sword_R"], w).T + a["sword_o"] * (1 - w) + b["sword_o"] * w
        return V.astype(np.float32)

    def title(self, tail):
        gy, t = self.gy, []
        x = 52
        if self.no:
            t.append(((x, gy + 32), str(self.no), 60, LIGHT))
            x += 48 + 34 * len(str(self.no))
        t += [((x, gy + 36), self.name, 56, LIGHT), ((x + 142, gy + 58), self.say, 26, DIM), ((W - 50, gy + 88), tail, -24, DIM)]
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
            V = self.V[k]
            yield self.dots(self.lens.shoot(base, [(V, self.F, self.col(V))], c, ppm, self.gy), k)

    def slow(self, us=None):
        """慢放：镜头跟着人慢慢走，人大一点。"""
        box = np.array([(v[:, 0].min(), v[:, 0].max()) for v in self.V])
        r = 30
        ker = np.exp(-0.5 * (np.arange(-r, r + 1) / 12.0) ** 2)
        cam = np.convolve(np.pad(box.mean(1), r, mode="edge"), ker / ker.sum(), mode="valid")
        half = np.abs(box - cam[:, None]).max() + 0.10
        ppm = min(W / 2 / half, (self.gy - 14) / self.top, 400.0)
        base = self.title("1/3 慢放")
        for u in np.arange(0, self.n - 1 + 1e-6, 1 / SLOW) if us is None else us:
            c = float(np.interp(u, np.arange(self.n), cam))
            V = self.verts(u)
            yield self.dots(self.lens.shoot(marks(base.copy(), c, ppm, self.gy), [(V, self.F, self.col(V))], c, ppm, self.gy), u)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move", choices=list(MOVES))
    ap.add_argument("out")
    ap.add_argument("--no", type=int, default=0, help="第几套（写在名字前面）")
    ap.add_argument("--still", default="", help="只出这几个招谱 tick 的静图（慢放那种画面）")
    ap.add_argument("--wide", action="store_true", help="静图用原速那种画面")
    a = ap.parse_args()
    f = Solo(a.move, a.no)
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
