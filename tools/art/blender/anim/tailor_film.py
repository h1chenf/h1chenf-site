"""裁缝自己的招（skills_tailor.py）的灰模短片：给人看大概动作、看靴子和脚踝用的，不是成品画面。

  python tailor_film.py yuangui 出片.mp4                  # 原速两遍，再 1/3 慢放一遍；慢放时右边是两只靴子的近景
  python tailor_film.py yuangui 出图.png --still 38,56    # 只出这几个招谱 tick 的静图（慢放那种版面）

近景里裙子和头发先藏掉，不然挡着靴子；靴子的颜色也调亮，看得出弯在哪。地上每一道短线是一米。
"""
from __future__ import annotations

import argparse

import numpy as np
from PIL import Image

from reacts import react
from film_kit import H, INK, LIGHT, DIM, W, Lens, bg, encoder, marks, write
from score_film import face_light, paint
from skills_tailor import MOVES, SAY, perform

GROUND = 0.87
SIDE_W = 560                                            # 慢放时右边那一列多宽
BOOT = 620.0                                            # 近景一米多少像素


def bare(r, F):
    """哪些面不是裙子、不是头发（近景里只留这些）。"""
    nm = np.array([n[:2] in ("sk", "tg", "hr") for n in r.names])
    v = (r.ww * nm[r.wi]).sum(1) > 0.35
    keep = np.ones(len(F), bool)
    n = len(r.F)
    keep[:n] = ~v[F[:n]].any(1)
    return keep


SHOE = np.array([(44, 47, 57), (74, 79, 92), (112, 119, 134), (158, 165, 178)], np.uint8)     # 近景里靴子和腿的四档灰


class Film:
    def __init__(self, move):
        self.s = s = perform(move, tail=18)
        self.v = v = react(move, s)
        self.move, (_, _, self.name) = move, MOVES[move]
        self.n = len(s.m.frames)
        self.VS, self.VV = [s.verts(k).astype(np.float32) for k in range(self.n)], [v.verts(k).astype(np.float32) for k in range(self.n)]
        self.F, self.cs = paint(s)
        self.G, self.cv = paint(v, pale=True)
        self.legs = bare(s.r, self.F)
        # 每一格两个人从哪到哪（收起来的刃、灰假人手里没画的刀不算）
        show, foe = [q[q[:, 2] > -1] for q in self.VS], [q[:len(v.r.V)] for q in self.VV]
        self.box = np.array([(min(a[:, 0].min(), b[:, 0].min()), max(a[:, 0].max(), b[:, 0].max())) for a, b in zip(show, foe)])
        self.lo, self.hi, self.top = self.box[:, 0].min() - 0.2, self.box[:, 1].max() + 0.2, max(q[:, 2].max() for q in show)
        self.wide, self.main, self.boot = Lens(W, H), Lens(W - SIDE_W, H), Lens(SIDE_W, H // 2)
        self.ank = {sd: np.array([s.bones(f)[s.r.i["foot_" + sd]] for f in s.m.frames]) for sd in "RL"}

    def parts(self, k, only=None):
        c = self.cs(self.VS[k])
        if only is not None:
            return [(self.VS[k], self.F[only], c[only])]
        return [(self.VV[k], self.G, self.cv(self.VV[k])), (self.VS[k], self.F, c)]

    def title(self, w, tail):
        gy = int(GROUND * H)
        return write(bg(w, H, gy), ((48, gy + 34), self.name, 56, LIGHT), ((184, gy + 61), SAY[self.move], 25, DIM), ((w - 44 - 29 * len(tail), gy + 59), tail, 27, LIGHT))

    def fast(self):
        """原速：镜头不动，整招都在画面里。"""
        ppm = min(W / (self.hi - self.lo), (GROUND * H - 30) / self.top, 300.0)
        base = marks(self.title(W, "原速"), (self.lo + self.hi) / 2, ppm, int(GROUND * H))
        for k in range(self.n):
            yield self.wide.shoot(base, self.parts(k), (self.lo + self.hi) / 2, ppm, int(GROUND * H))

    def slow(self, ks):
        """慢放：左边跟着人走，右边两只靴子近看。"""
        w = W - SIDE_W
        r = 24
        ker = np.exp(-0.5 * (np.arange(-r, r + 1) / 9.0) ** 2)
        soft = lambda v: np.convolve(np.pad(v, r, mode="edge"), ker / ker.sum(), mode="valid")
        cam = soft(self.box.mean(1))
        half = np.abs(self.box - cam[:, None]).max() + 0.12   # 两个人连刃带脚尖一直都在画面里
        ppm = min((GROUND * H - 24) / self.top, w / 2 / half, 262.0)
        base = self.title(w, "1/3 慢放")
        for k in ks:
            out = np.empty((H, W, 3), np.uint8)
            out[:, :w] = self.main.shoot(marks(base.copy(), cam[k], ppm, int(GROUND * H)), self.parts(k), cam[k], ppm, int(GROUND * H))
            p = self.parts(k, self.legs)
            for j, (sd, nm) in enumerate((("R", "右脚"), ("L", "左脚"))):
                a = self.ank[sd][k]
                gy = int(H // 2 * 0.60 + a[2] * BOOT)
                q = self.near(p, sd, k)
                b = self.boot.shoot(bg(SIDE_W, H // 2, gy), q, a[0], BOOT, gy)
                out[j * (H // 2):(j + 1) * (H // 2), w:] = write(b, ((18, 12), nm, 30, INK))
            out[:, w:w + 3] = 40
            out[H // 2 - 1:H // 2 + 2, w:] = 40
            yield out

    def near(self, p, sd, k):
        """近景：只留这条腿，另一条腿、刃、裙子都不画。"""
        (V, F, _), i = p[0], self.s.r.i
        if not hasattr(self, "_own"):
            r = self.s.r
            self._own, self._far = {}, {}
            for q in "RL":
                m = np.zeros(len(r.names), bool)
                for nm in ("thigh_", "shin_", "foot_", "toe_"):
                    m[i[nm + q]] = True
                on = (r.ww * m[r.wi]).sum(1) > 0.5
                f = np.zeros(len(self.F), bool)
                f[:len(r.F)] = on[self.F[:len(r.F)]].all(1)
                a, b = r.H[i["shin_" + q]], r.H[i["thigh_" + q]]
                up = ((r.P - a) @ (b - a) / np.linalg.norm(b - a))[self.F[:len(r.F)]].mean(1)
                far = np.zeros(len(self.F))             # 膝盖往上淡出去，不露大腿的断口
                far[:len(r.F)] = np.clip((up - 0.08) / 0.26, 0, 1)
                f &= far < 1
                self._own[q], self._far[q] = f[self.legs], far[self.legs][f[self.legs]][:, None]
        f, u = F[self._own[sd]], self._far[sd]
        C = SHOE[np.digitize(face_light(V, f), (-0.30, 0.18, 0.62))]
        return [(V, f, (C * (1 - u) + 156 * u).astype(np.uint8))]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move", choices=list(MOVES))
    ap.add_argument("out")
    ap.add_argument("--still", default="", help="只出这几个招谱 tick 的静图")
    a = ap.parse_args()
    f = Film(a.move)
    if a.still:
        ts = [float(t) for t in a.still.split(",")]
        for t, im in zip(ts, f.slow([min(f.s.m.real(t), f.n - 1) for t in ts])):
            Image.fromarray(im).save(a.out.replace(".png", f"_{t:g}.png"))
        return
    ff = encoder(a.out)
    fast = [q.tobytes() for q in f.fast()]
    for _ in range(2):
        for q in fast:
            ff.stdin.write(q)
    for q in f.slow(range(f.n)):
        q = q.tobytes()
        for _ in range(3):
            ff.stdin.write(q)
    ff.stdin.close()
    ff.wait()
    print(a.out, f.n, "格")


if __name__ == "__main__":
    main()
