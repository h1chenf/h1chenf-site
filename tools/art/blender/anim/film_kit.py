"""灰模短片共用的几样：画面（正侧面、平行投影）、灰墙灰地、写字、地上一米一道的线、出片。tailor_film.py 和 solo_film.py 都用。"""
from __future__ import annotations

import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from score_film import FONT, raster

W, H, SS = 1920, 1080, 2
INK, LIGHT, DIM = (24, 25, 28), (232, 233, 235), (186, 188, 193)


def bg(w, h, gy, wall=(166, 146), floor=(98, 84)):
    """灰墙、灰地：从上到下的两头各多亮。"""
    im = np.empty((h, w, 3), np.uint8)
    im[:] = np.linspace(*wall, h).astype(np.uint8)[:, None, None]
    if gy < h:
        im[max(0, gy):] = np.linspace(*floor, h).astype(np.uint8)[max(0, gy):][:, None, None]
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


def write(base, *text):
    """text = ((x, y), 字, 字号, 颜色)；字号写成负数 = x 是右边界，往左排。"""
    im = Image.fromarray(base)
    d = ImageDraw.Draw(im)
    for (x, y), s, size, col in text:
        f = ImageFont.truetype(FONT, abs(size))
        d.text((x - (d.textlength(s, font=f) if size < 0 else 0), y), s, font=f, fill=col)
    return np.asarray(im).copy()


def marks(im, cx, ppm, gy):
    """地面上每一米一道短线：镜头跟着人走的时候，看得出走了多远、脚滑没滑。"""
    h, w = im.shape[:2]
    for x in range(int(np.floor(cx - w / 2 / ppm)), int(np.ceil(cx + w / 2 / ppm)) + 1):
        c = int(round(w / 2 + (x - cx) * ppm))
        if 1 <= c < w - 1 and gy < h:
            im[gy:min(h, gy + 14), c - 1:c + 2] = np.minimum(im[gy:min(h, gy + 14), c - 1:c + 2].astype(int) + 42, 255)
    return im


def encoder(out, crf=20):
    return subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "60", "-i", "-",
                             "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-pix_fmt", "yuv420p", "-threads", "1", out], stdin=subprocess.PIPE)
