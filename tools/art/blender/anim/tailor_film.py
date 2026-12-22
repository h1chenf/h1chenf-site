"""裁缝自己的招（skills_tailor.py）的灰模短片：给人看大概动作、看靴子和脚踝用的，不是成品画面。

  python tailor_film.py yuangui 出片.mp4                  # 原速两遍，再 1/3 慢放一遍；慢放时右边是两只靴子的近景
  python tailor_film.py yuangui 出图.png --still 38,56    # 只出这几个招谱 tick 的静图（慢放那种版面）

近景里裙子和头发先藏掉，不然挡着靴子；靴子的颜色也调亮，看得出弯在哪。地上每一道短线是一米。
"""
from __future__ import annotations

import argparse
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from reacts import react
from score_film import FONT, face_light, paint, raster
from skills_tailor import MOVES, SAY, perform

W, H, SS = 1920, 1080, 2
GROUND = 0.87
SIDE_W = 560                                            # 慢放时右边那一列多宽
BOOT = 620.0                                            # 近景一米多少像素


def bg(w, h, gy):
    """灰墙、灰地。"""
    im = np.empty((h, w, 3), np.uint8)
    im[:] = np.linspace(166, 146, h).astype(np.uint8)[:, None, None]
    if gy < h:
        im[max(0, gy):] = np.linspace(98, 84, h).astype(np.uint8)[max(0, gy):][:, None, None]
    return im


class Lens:
    """一块画面：正侧面，平行投影。"""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.zb = np.empty((h * SS, w * SS), np.float32)
        self.buf = np.zeros((h * SS, w * SS, 4), np.uint8)

    def shoot(self, base, parts, cx, ppm, gy):
        """parts = [(顶点, 面, 每面颜色)]；cx = 画面正中对着世界里的哪个 x；gy = 地面在第几行。"""
        w, h, k = self.w, self.h, ppm * SS
        P = []
        for V, T, C in parts:
            Q = np.stack([(V[:, 0] - cx) * k + w * SS / 2, gy * SS - V[:, 2] * k], 1)
            q = Q[T]
            lo, hi = q.min(1), q.max(1)
            on = (hi[:, 0] > 0) & (lo[:, 0] < w * SS) & (hi[:, 1] > 0) & (lo[:, 1] < h * SS)
            if on.any():
                P.append((q[on], (-V[:, 1])[T][on], C[on]))
        out = base.copy()
        if not P:
            return out
        a = np.concatenate([p[0].reshape(-1, 2) for p in P])
        x0, y0 = (int(np.clip(v // SS * SS - SS * 2, 0, m)) for v, m in zip(a.min(0), (w * SS - SS, h * SS - SS)))
        x1, y1 = (int(np.clip(v // SS * SS + SS * 3, SS, m)) for v, m in zip(a.max(0), (w * SS, h * SS)))
        z, b = self.zb[y0:y1, x0:x1], self.buf[y0:y1, x0:x1]
        z[:], b[:] = -1e9, 0
        for Q, D, C in P:
            raster(Q, D, C, x0, y0, b, z)
        c = b.reshape((y1 - y0) // SS, SS, (x1 - x0) // SS, SS, 4).astype(np.uint16)
        n = (c[..., 3:4] > 0)
        rgb, n = (c[..., :3] * n).sum((1, 3)), n.sum((1, 3))
        r = out[y0 // SS:y1 // SS, x0 // SS:x1 // SS]
        r[:] = ((rgb + r.astype(np.uint16) * (SS * SS - n)) // (SS * SS)).astype(np.uint8)
        return out


def bare(r, F):
    """哪些面不是裙子、不是头发（近景里只留这些）。"""
    nm = np.array([n[:2] in ("sk", "tg", "hr") for n in r.names])
    v = (r.ww * nm[r.wi]).sum(1) > 0.35
    keep = np.ones(len(F), bool)
    n = len(r.F)
    keep[:n] = ~v[F[:n]].any(1)
    return keep


def write(base, *text):
    im = Image.fromarray(base)
    d = ImageDraw.Draw(im)
    for xy, s, size, col in text:
        d.text(xy, s, font=ImageFont.truetype(FONT, size), fill=col)
    return np.asarray(im).copy()


def marks(im, cx, ppm, gy):
    """地面上每一米一道短线：镜头跟着人走的时候，看得出她走了多远、脚滑没滑。"""
    h, w = im.shape[:2]
    for x in range(int(np.floor(cx - w / 2 / ppm)), int(np.ceil(cx + w / 2 / ppm)) + 1):
        c = int(round(w / 2 + (x - cx) * ppm))
        if 1 <= c < w - 1 and gy < h:
            im[gy:min(h, gy + 14), c - 1:c + 2] = 132
    return im


INK, LIGHT, DIM = (24, 25, 28), (232, 233, 235), (186, 188, 193)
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
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "1", a.out], stdin=subprocess.PIPE)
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
