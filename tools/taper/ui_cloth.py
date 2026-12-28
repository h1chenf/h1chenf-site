"""画血条和 BOSS 针脚用的料子：墨、雾、麻布、蜡革、旧衣、白蜡、线，切成一块块拼在一张图上。

写进 taper/ui/data/ 三个文件：
    cloth.png   所有的块拼成的一张图
    cloth.json  每一块在图上的哪儿、左上角离它自己的正中多远；血条上每一格在哪
    thread.png  一小段拧着的线，首尾接得上，铺那根松掉的线头用

全是算出来的，没用别人的图。换颜色、换粗细都改这里再跑：

    pip install numpy opencv-python-headless
    python3 tools/taper/ui_cloth.py

长度都按 1080p 上的一个像素算。S 是画的时候一个像素画几个点，PX 是成品里一个像素几个点。
"""
import json
from pathlib import Path

import cv2
import numpy as np

S = 6
PX = 2
OUT = Path(__file__).resolve().parents[2] / "taper/ui/data"
TOP = 0.85                                          # 最亮到这儿。docs/08 2.2：更亮的只留给火、灯、预警和刀光
SUN = np.array([-0.46, -0.66, 0.60]) / np.linalg.norm([-0.46, -0.66, 0.60])     # 光从左上来

INK = (0.040, 0.043, 0.054)
FOG = (0.573, 0.591, 0.600)
HEMP = (0.700, 0.675, 0.615)
LEATHER = (0.295, 0.270, 0.245)
ROBE = (0.236, 0.240, 0.244)
MEND = (0.440, 0.435, 0.420)                        # 旧衣上又补的那一小块
WAX = (0.785, 0.765, 0.715)
BLACK_THREAD = (0.075, 0.080, 0.095)                # 影线平时是黑的
PALE_THREAD = (0.700, 0.720, 0.735)                 # BOSS 的线绷着，所以亮
SADDLE = (0.660, 0.630, 0.560)                      # 皮子自己的缝线


# ---------------- 小工具 ----------------

def ease(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(shape, cx, cy, seed, layers=1, gain=0.5):
    """平滑的乱数，0 到 1，均值约 0.5。cx、cy 是一团大概多宽多高。"""
    h, w = shape
    r = np.random.default_rng(seed)
    out, amp, total = np.zeros(shape, np.float32), 1.0, 0.0
    for _ in range(layers):
        gh, gw = (max(3, int(np.ceil(n / (c * S))) + 3) for n, c in ((h, cy), (w, cx)))
        g = r.random((gh, gw)).astype(np.float32)
        out += amp * cv2.resize(g, (int(gw * cx * S) + 1, int(gh * cy * S) + 1), interpolation=cv2.INTER_CUBIC)[:h, :w]
        total += amp
        amp *= gain
        cx, cy = max(cx / 2, 1.0 / S), max(cy / 2, 1.0 / S)
    return out / total


def soften(a, size):
    return cv2.GaussianBlur(a.astype(np.float32), (0, 0), size * S)


def light(color, height, shine=0.0, sharp=8.0, flat=0.70, lit=0.48, bump=0.5, tint=(0.96, 0.99, 1.03)):
    """按高低打一层很浅的光。flat 是不管朝哪都有的，lit 是朝着光才有的。"""
    gy, gx = np.gradient(height * S * bump)
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    half = SUN + (0, 0, 1)
    d = np.clip(n @ SUN, 0, 1)
    s = np.clip(n @ (half / np.linalg.norm(half)), 0, 1) ** sharp
    return np.clip(color * (flat + lit * d)[..., None] * np.array(tint) + shine * s[..., None], 0, 1).astype(np.float32)


def daub(c, r):
    """像用笔一块块铺出来的：每点看四个角，取里头最匀的那块颜色（Kuwahara）。不这么做会像塑料浮雕。"""
    k, g = (r + 1, r + 1), c.mean(2)
    mean, m1, m2 = (cv2.boxFilter(x, -1, k, anchor=(0, 0)) for x in (c, g, g * g))
    var = m2 - m1 * m1
    size = (c.shape[1], c.shape[0])
    best = out = None
    for dy in (0, r):
        for dx in (0, r):
            move = np.float32([[1, 0, dx], [0, 1, dy]])
            m, v = (cv2.warpAffine(x, move, size, borderMode=cv2.BORDER_REPLICATE) for x in (mean, var))
            if best is None:
                best, out = v, m
            else:
                t = v < best
                best, out = np.where(t, v, best), np.where(t[..., None], m, out)
    return out


def grain(c, seed, much):
    fine, wide = noise(c.shape[:2], 0.9, 0.9, seed, 2) - 0.5, noise(c.shape[:2], 8, 8, seed + 1, 3) - 0.5
    return np.clip(c * (1 + much * (1.6 * fine + 1.8 * wide))[..., None], 0, 1)


def paint(shape, color):
    return np.ones(shape + (3,), np.float32) * np.array(color, np.float32)


class Sheet:
    """一张透明的纸，(0, 0) 在正中。颜色存的是乘过透明度的。"""

    def __init__(self, w, h, shadows=True):
        self.w, self.h, self.shadows = w, h, shadows
        self.rgb = np.zeros((h * S, w * S, 3), np.float32)
        self.a = np.zeros((h * S, w * S), np.float32)

    def window(self, x, y, w, h):
        """以 (x, y) 为中心的一块：切片，和里头每个点的坐标。"""
        x0, x1 = (int(np.clip((x + self.w / 2 + d) * S, 0, self.w * S)) for d in (-w / 2, w / 2))
        y0, y1 = (int(np.clip((y + self.h / 2 + d) * S, 0, self.h * S)) for d in (-h / 2, h / 2))
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        return (slice(y0, y1), slice(x0, x1)), (xx + 0.5) / S - self.w / 2, (yy + 0.5) / S - self.h / 2

    def put(self, at, rgb, a):
        a = np.clip(a, 0, 1).astype(np.float32)
        self.rgb[at] = rgb * a[..., None] + self.rgb[at] * (1 - a[..., None])
        self.a[at] = a + self.a[at] * (1 - a)

    def shadow(self, at, a, dx, dy, blur, much):
        if self.shadows:
            s = cv2.warpAffine(a.astype(np.float32), np.float32([[1, 0, dx * S], [0, 1, dy * S]]), (a.shape[1], a.shape[0]))
            self.put(at, np.zeros(3, np.float32), soften(s, blur / 2) * much)

    def done(self):
        """缩成成品大小：不预乘的 RGBA，0 到 1。"""
        p = cv2.resize(np.dstack([self.rgb, self.a]), (self.w * PX, self.h * PX), interpolation=cv2.INTER_AREA)
        a = p[..., 3:]
        c = np.where(a > 1e-4, p[..., :3] / np.maximum(a, 1e-4), 0)
        c = np.where(c > 0.68, 0.68 + (c - 0.68) * 0.5, c)
        return np.dstack([np.clip(c, 0, TOP), np.clip(a, 0, 1)])


# ---------------- 线 ----------------

def curve(points, n):
    """过这几个点的弯线。"""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out, count = [], len(p) - 3
    for i in range(count):
        t = np.linspace(0, 1, max(2, n // count), endpoint=i == count - 1)[:, None]
        a, b, c, d = p[i:i + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out)


def twisted(d, along, side, width, twist, color, shine, thin=1.0):
    """两股拧成的线：离线中间 d、沿着线走了 along 的地方是什么颜色、多实。"""
    half = width * 0.5 * thin
    r = np.clip(d / np.maximum(half, 1e-3), 0, 1)
    turn = along * 2 * np.pi / (width * twist) + side * r * 1.25
    round_ = np.sqrt(1 - r ** 2)
    height = round_ * half + 0.16 * width * np.cos(turn) * round_
    c = paint(d.shape, color) * (1.0 + 0.10 * np.cos(turn))[..., None]
    return light(c, height, shine, 14, 0.45, 0.80, 1.0), 1 - ease(half - 0.9 / S, half + 0.9 / S, d)


def thread(on, points, width, color, shine=0.30, twist=3.0, ends=(0, 0), shadow=0.5, eyes=False, a=1.0):
    """一根线。ends 是两头各有多长收细；eyes 是两头扎进针眼里。"""
    path = curve(points, 60) if len(points) > 2 else np.array(points, float)
    lo, hi = path.min(0) - width - 5, path.max(0) + width + 5
    at, xx, yy = on.window(*(lo + hi) / 2, *(hi - lo))
    if eyes:
        for x, y in (path[0], path[-1]):
            on.put(at, np.zeros(3, np.float32), 0.75 * (1 - ease(width * 0.45, width * 1.15, np.hypot(xx - x, yy - y))))
    seg = np.diff(path, axis=0)
    long = np.hypot(*seg.T) + 1e-6
    start = np.concatenate([[0], np.cumsum(long)])
    d, along, side = np.full(xx.shape, 1e9, np.float32), np.zeros(xx.shape, np.float32), np.zeros(xx.shape, np.float32)
    for (x, y), (sx, sy), l, s in zip(path, seg, long, start):
        t = np.clip(((xx - x) * sx + (yy - y) * sy) / l ** 2, 0, 1)
        far = np.hypot(xx - x - t * sx, yy - y - t * sy)
        near = far < d
        d, along = np.where(near, far, d), np.where(near, s + t * l, along)
        side = np.where(near, np.sign(sx * (yy - y) - sy * (xx - x)), side)
    thin = np.ones_like(d)
    if ends[0]:
        thin *= 0.25 + 0.75 * ease(0, ends[0], along)
    if ends[1]:
        thin *= 0.12 + 0.88 * ease(0, ends[1], start[-1] - along)
    c, solid = twisted(d, along, side, width, twist, color, shine, thin)
    on.shadow(at, solid, 0.6, 1.0, 1.0, shadow)
    on.put(at, c, solid * a)


# ---------------- 他自己的：雾和墨 ----------------

def fog(on, w, h, seed=3):
    """淡淡抹开的一抹雾，墨点靠它衬出来：黑墨直接放在黑地上，看着像空的。"""
    at, xx, yy = on.window(0, 0, w + 80, h + 40)
    sh = xx.shape
    u, v = xx / w + 0.5, yy / (h / 2)
    bend = (noise(sh, 120, 120, seed + 7, 2) - 0.5) * 20 + 4 * np.sin(u * 2.6 + 0.6)
    tall = (sh[0] + 60 * S, sh[1])
    look = (((xx + w / 2 + 40) * S).astype(np.float32), ((yy + h / 2 + 50 + bend) * S).astype(np.float32))
    hair, band = (cv2.remap(noise(tall, *size, s, n), *look, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                  for size, s, n in (((150, 2.0), seed, 3), ((70, 7.5), seed + 1, 2)))
    cloud = noise(sh, 34, 22, seed + 2, 3)
    k = (hair - 0.5) * 0.34 + (band - 0.5) * 0.50 + (cloud - 0.5) * 0.75
    a = ease(-0.20, 0.13, u + k * 0.26) * (1 - ease(0.84, 1.22, u + k * 0.34)) * (1 - ease(0.50, 1.20, np.abs(v + bend * 0.7 / h) + k * 0.62))
    tail = np.clip(ease(0.20, -0.10, u) + ease(0.80, 1.10, u), 0, 1) * 0.62             # 两头更散
    a = soften(a, 0.9) * (1 - tail) + soften(a, 5.5) * tail
    c = paint(sh, FOG) * (0.94 + 0.09 * (hair - 0.5) + 0.20 * (cloud - 0.5))[..., None]
    on.put(at, grain(c, seed + 20, 0.06), a * 0.94)


def drop(xx, yy, h, lean, fat, seed):
    """一点墨的形状：上头尖、肚子圆，微微歪着。返回离边多远，里头是正的。"""
    t = yy / h + 0.5
    rho = fat / h
    mid, turn = 1 - rho, 0.30                       # 圆肚子的正中；从圆转成尖的地方
    neck, wide = mid - rho * np.sin(turn), fat * np.cos(turn)
    tt = np.clip(t, 0, 1)
    ax = lean * h * (0.62 * (1 - tt) ** 1.7 - 0.06)
    d = np.where(tt < neck, (wide * np.clip(tt / neck, 0, 1) ** 1.30 - np.abs(xx - ax)) * 0.86, fat - np.hypot(xx - ax, (t - mid) * h))
    return np.minimum(d, t * h + 0.4) + (noise(xx.shape, 9, 9, seed, 2) - 0.5) * 2 * ease(0.05, 0.4, tt)


def ink(on, h, lean, fat, seed, dry=False):
    at, xx, yy = on.window(0, 0, 68, h + 24)
    sh = xx.shape
    d = drop(xx, yy, h, lean, fat, seed)
    if dry:                                         # 干了：边上一圈深，里头淡
        ring = np.exp(-((d - 1.1) / 0.75) ** 2) * 0.62 * (0.45 + 0.9 * noise(sh, 12, 12, seed + 5, 2))
        on.put(at, paint(sh, (0.150, 0.165, 0.185)), ring + ease(0, 2.5, d) * 0.15 * (0.5 + noise(sh, 7, 7, seed + 9, 2)))
        return
    bleed = ease(-5.5, 0.6, d + (noise(sh, 5, 5, seed + 3, 3) - 0.5) * 5)
    on.put(at, paint(sh, (0.12, 0.13, 0.15)), bleed * 0.36)
    inner = drop(xx - 1.7, yy - 2.0, h, lean, fat, seed)
    wet = ease(0, 1.8, d - 1.2) * (1 - ease(-0.6, 1.6, inner - 1.2)) * ease(0.30, 0.62, yy / h + 0.5)      # 左边一弯湿的亮
    on.put(at, paint(sh, INK) + (wet * (0.55 + 0.6 * noise(sh, 10, 10, seed + 6, 2)) * 0.20)[..., None], ease(-0.35, 0.35, d))


# ---------------- 她缝上去的 ----------------

HALF = (22.0, 27.0)                                 # 一块料子半宽、半高


def turned(xx, yy, x, y, angle):
    c, s = np.cos(angle), np.sin(angle)
    return (xx - x) * c + (yy - y) * s, (yy - y) * c - (xx - x) * s


def tear(u, v, a, keep, seed):
    """撕掉以后左边还剩 keep 这么宽，边是毛的。正的留下。"""
    return 2 * a * keep - a + (noise(u.shape, 9, 5, seed + 71, 3) - 0.5) * 13 + 3.5 * np.sin(v * 0.21 + seed) - u


def slab(u, v, a, b, seed, skew, corner, rough, cell):
    """裁得不太正的一块，角是圆的。离边多远，里头是正的。"""
    k = np.random.default_rng(seed).uniform(-skew, skew, 4)
    au = u - (k[0] + k[1] * u / a) * v / b
    bv = v - (k[2] + k[3] * v / b) * u / a
    qx, qy = np.abs(au) - a + corner, np.abs(bv) - b + corner
    d = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - corner
    return (noise(u.shape, cell, cell, seed + 31, 3) - 0.5) * 2 * rough - d


def bevel(d, wide):
    return np.sqrt(np.clip(1 - (1 - np.clip(d / wide, 0, 1)) ** 2, 0, 1))


def round_the_edge(on, x, y, angle, a, b, step, long, width, color, seed, left_of=None):
    """沿边走一圈针脚。"""
    r = np.random.default_rng(seed)
    c, s = np.cos(angle), np.sin(angle)
    for x0, y0, x1, y1 in ((-a, -b, a, -b), (a, -b, a, b), (a, b, -a, b), (-a, b, -a, -b)):
        n = max(1, round(np.hypot(x1 - x0, y1 - y0) / step))
        for t in (np.arange(n) + 0.5) / n:
            u, v = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            way = np.arctan2(y1 - y0, x1 - x0) + r.uniform(-0.13, 0.13) + angle
            shift = r.uniform(-0.4, 0.4, 2)
            if left_of is None or u <= left_of:
                mid = np.array([x + u * c - v * s, y + u * s + v * c]) + shift
                d = np.array([np.cos(way), np.sin(way)]) * long / 2
                thread(on, [mid - d, mid + d], width, color, 0.18, 2.4, shadow=0.45, eyes=True)


def hemp(on, y, angle, seed, keep=None):
    """麻布：一根压一根织出来的，四边露线头。"""
    a, b, step, n = 21.5, HALF[1], 3.7, 40
    at, xx, yy = on.window(0, y, 2 * a + 24, 2 * b + 24)
    sh = xx.shape
    u, v = turned(xx, yy, 0, y, angle)
    u = u + (noise(sh, 40, 14, seed, 2) - 0.5) * 3.2
    v = v + (noise(sh, 14, 40, seed + 1, 2) - 0.5) * 3.2
    r = np.random.default_rng(seed)
    i, j = (np.clip(np.floor(x / step).astype(int) + n // 2, 0, n - 1) for x in (u, v))
    su, sv = (x / step - np.floor(x / step) - 0.5 for x in (u, v))
    wide_up, wide_across = (0.80 + 0.18 * r.random(n))[i], (0.80 + 0.18 * r.random(n))[j]
    ends = [half + r.random(n) ** 2 * more - 0.6 for half, more in ((b, 6.0), (b, 6.5), (a, 5.0), (a, 6.0))]
    top, foot, left, right = ends[0][i], ends[1][i], ends[2][j], ends[3][j]
    mid = (np.arange(n) - n // 2 + 0.5) * step
    is_up, is_across = (np.abs(mid) < a)[i], (np.abs(mid) < b)[j]
    if keep is not None:
        cut = tear(u, v, a, keep, seed)
        is_up &= (mid < 2 * a * keep - a + 3)[i]
        right = np.minimum(right, u + cut + (r.random(n) ** 2 * 9)[j])
    up = ease(0.5, 0.40, np.abs(su) / wide_up) * is_up * ease(-0.3, 0.6, top + v) * ease(-0.3, 0.6, foot - v)
    across = ease(0.5, 0.40, np.abs(sv) / wide_across) * is_across * ease(-0.3, 0.6, left + u) * ease(-0.3, 0.6, right - u)
    body = ease(-1, 3, np.minimum(a - np.abs(u), b - np.abs(v)))
    if keep is not None:
        up, body = up * ease(-1.5, 1.5, cut), body * ease(-1, 2, cut)
    over = np.where((i + j) % 2 == 0, 0.72, -0.72)
    h_up = np.where(up > 0.02, 1.15 * np.sqrt(np.clip(1 - (2 * su / wide_up) ** 2, 0, 1)) + over * np.cos(np.pi * sv), -9)
    h_across = np.where(across > 0.02, 1.15 * np.sqrt(np.clip(1 - (2 * sv / wide_across) ** 2, 0, 1)) - over * np.cos(np.pi * su), -9)
    on_top = h_up > h_across
    height = np.maximum(h_up, h_across)
    height = np.where(height > -8, height, -1.2)
    hair = np.where(on_top, noise(sh, 0.8, 7, seed + 4, 2), noise(sh, 7, 0.8, seed + 5, 2))
    shade = np.where(on_top, (0.86 + 0.24 * r.random(n))[i], (0.86 + 0.24 * r.random(n))[j])
    c = paint(sh, HEMP) * ((0.78 + 0.40 * hair) * shade * (0.82 + 0.34 * noise(sh, 20, 20, seed + 6, 3)))[..., None]
    solid = np.maximum(up, across)
    on.shadow(at, solid, 1.4, 2.2, 2.6, 0.62)
    on.put(at, paint(sh, (0.130, 0.125, 0.115)), body * 0.88)                              # 线缝里透黑
    height = soften(height + (noise(sh, 26, 26, seed + 7, 2) - 0.5) * 6, 0.22)
    on.put(at, grain(daub(light(c, height, 0, 8, 0.70, 0.48, 0.55), 4), seed + 80, 0.09), solid)


def leather(on, y, angle, seed, keep=None):
    """浸过蜡的旧皮：细裂纹里和边上积着白蜡，自己有一圈缝线。"""
    a, b = HALF[0], HALF[1] + 0.5
    at, xx, yy = on.window(0, y, 2 * a + 16, 2 * b + 16)
    sh = xx.shape
    u, v = turned(xx, yy, 0, y, angle)
    d = slab(u, v, a, b, seed, 2.6, 5.0, 0.9, 7)
    if keep is not None:
        d = np.minimum(d, tear(u, v, a, keep, seed) * 0.8)
    wave = (noise(sh, 11, 11, seed + 43, 2) - 0.5) * 7
    one = np.abs(np.sin((v + wave + 0.35 * u) * 0.19 + 1.1 + noise(sh, 13, 9, seed + 3) * 1.6))
    two = np.abs(np.sin((u * 0.9 - v * 0.55 + wave * 1.3) * 0.135 + noise(sh, 6.5, 6.5, seed + 4) * 1.4 + 0.4))
    where = noise(sh, 13, 13, seed + 44, 2)
    crack = np.clip(np.minimum(np.minimum(one * 5.2, 1) + ease(0.42, 0.60, where), np.minimum(two * 4.4, 1) + ease(0.58, 0.40, where)), 0, 1)
    height = 3 * bevel(d, 4.2) + 1.7 * ease(0, 0.8, crack) + 0.32 * noise(sh, 1.7, 1.7, seed + 5, 2) + (noise(sh, 16, 16, seed + 2, 2) - 0.5) * 3.2
    c = paint(sh, LEATHER) * (0.74 + 0.52 * noise(sh, 24, 24, seed + 6, 3))[..., None]
    wax_in = (1 - ease(0, 0.55, crack)) * 0.40 * (0.4 + noise(sh, 9, 9, seed + 41, 2)) + ease(2.6, 0.2, d) * 0.34
    c = c * (1 - wax_in[..., None]) + paint(sh, (0.60, 0.57, 0.51)) * wax_in[..., None]
    solid = ease(-0.3, 0.4, d)
    on.shadow(at, solid, 1.5, 2.4, 2.8, 0.66)
    on.put(at, grain(daub(light(c, soften(height, 0.25), 0.10, 6, 0.68, 0.50, 0.34), 7), seed + 80, 0.12), solid)
    round_the_edge(on, 0, y, angle, a - 5.2, b - 5.2, 7.4, 4.6, 1.55, SADDLE, seed + 8, None if keep is None else 2 * a * keep - a - 5)


def robe(on, y, angle, seed, keep=None, mended=False):
    """防雨的深色旧长衣：边上磨白了，有的地方又补了一小块。"""
    a, b = HALF
    at, xx, yy = on.window(0, y, 2 * a + 16, 2 * b + 16)
    sh = xx.shape
    u, v = turned(xx, yy, 0, y, angle)
    d = slab(u, v, a, b, seed, 2.2, 2.0, 1.0, 4)
    if keep is not None:
        d = np.minimum(d, tear(u, v, a, keep, seed) * 0.8)
    twill = np.sin((u * 0.8 + v) * 2 * np.pi / 2.3)
    height = 1.6 * bevel(d, 2.6) + (noise(sh, 30, 17, seed + 1, 2) - 0.5) * 13 + 0.03 * twill
    c = paint(sh, ROBE) * (0.78 + 0.46 * noise(sh, 11, 11, seed + 2, 3))[..., None]
    c = c + (ease(2.4, 0.2, d) * 0.20 * (0.5 + noise(sh, 7, 7, seed + 42, 2)) + twill * 0.015)[..., None]
    solid = ease(-0.3, 0.4, d)
    on.shadow(at, solid, 1.4, 2.2, 2.6, 0.62)
    on.put(at, grain(daub(light(c, soften(height, 0.22), 0.05, 6, 0.66, 0.62, 0.42), 5), seed + 80, 0.12), solid)
    if mended and keep is None:
        x1, y1, a1, b1 = 5.0, y + 9.0, 8.5, 8.0
        at, xx, yy = on.window(x1, y1, 2 * a1 + 10, 2 * b1 + 10)
        u, v = turned(xx, yy, x1, y1, angle + 0.12)
        d = slab(u, v, a1, b1, seed + 50, 1.0, 1.2, 0.7, 3)
        height = 1.2 * bevel(d, 2) + 0.28 * np.sin(u * 2 * np.pi / 1.9) * np.sin(v * 2 * np.pi / 1.9) + (noise(d.shape, 12, 12, seed + 52, 2) - 0.5) * 5
        solid = ease(-0.3, 0.4, d)
        on.shadow(at, solid, 0.8, 1.2, 1.4, 0.55)
        on.put(at, light(paint(d.shape, MEND) * (0.8 + 0.4 * noise(d.shape, 6, 6, seed + 53, 2))[..., None], soften(height, 0.2), 0.05, 8, 0.46, 0.92, 0.7), solid)
        round_the_edge(on, x1, y1, angle + 0.12, a1 - 1.6, b1 - 1.6, 6.2, 4.4, 1.35, (0.10, 0.105, 0.12), seed + 55)


def wax(on, y, angle, seed, keep=None, drips=(), cracks=()):
    """白封蜡：边圆，底下往下坠了几滴。"""
    a, b = HALF
    at, xx, yy = on.window(0, y, 2 * a + 28, 2 * b + 28)
    sh = xx.shape
    u, v = turned(xx, yy, 0, y, angle)
    d = slab(u, v, a, b, seed, 1.6, 8.0, 0.55, 12)
    for x, long, wide in drips:
        t = np.clip(v - b + 6, 0, long + 6)
        one = wide * (0.72 + 0.42 * ease(0, long + 6, t)) - np.hypot(u - x, v - b + 6 - t)
        h = np.clip(0.5 + (one - d) / 6, 0, 1)
        d = d * (1 - h) + one * h + 3 * h * (1 - h)
    if keep is not None:
        d = np.minimum(d, tear(u, v, a, keep, seed) * 0.9)
    height = 6.2 * bevel(d, 9.5) + (noise(sh, 17, 17, seed + 1, 2) - 0.5) * 5.5
    c = paint(sh, WAX) * ((0.93 + 0.12 * noise(sh, 22, 22, seed + 2, 2)) * (1 - 0.30 * ease(7, 0, d)))[..., None]     # 边薄，透出底下的暗
    solid = ease(-0.35, 0.45, d)
    on.shadow(at, solid, 1.5, 2.6, 3.0, 0.60)
    on.put(at, grain(daub(light(c, soften(height, 0.75), 0.05, 16, 0.70, 0.40, 0.50, (0.985, 0.99, 1.0)), 7), seed + 80, 0.05), solid)
    if keep is None:
        for points, wide in cracks:
            thread(on, [(px, py + y) for px, py in points], wide, (0.26, 0.25, 0.24), 0, 4, (6, 10), 0, a=0.85)


def ghost(on, y, angle, seed):
    """撕掉以后，原来缝着的那一圈针眼还看得出来，数得清少了几格。"""
    r = np.random.default_rng(seed)
    a, b = HALF[0] - 3, HALF[1] - 2.5
    rows = [(-a + 2 * a * (k + 0.5) / 4, side * b, 0) for side in (-1, 1) for k in (1, 2, 3)] + [(a, -b + 2 * b * (k + 0.5) / 5, np.pi / 2) for k in range(5)]
    for u, v, way in rows:
        way += angle + r.uniform(-0.12, 0.12)
        mid = np.array([u * np.cos(angle) - v * np.sin(angle), y + u * np.sin(angle) + v * np.cos(angle)])
        d = np.array([np.cos(way), np.sin(way)]) * 2.9
        thread(on, [mid - d, mid + d], 1.5, (0.37, 0.385, 0.40), 0, 3, (1.5, 1.5), 0, a=0.9)


def loose_ends(on, y, seed):
    r = np.random.default_rng(seed)
    for k in range(3):
        y0, long = y - 15 + 13 * k + r.uniform(-3, 3), r.uniform(9, 19)
        thread(on, [(-11, y0), (-11 + long / 2, y0 + r.uniform(-3, 3)), (-11 + long, y0 + r.uniform(3, 10))], 1.25, (0.52, 0.51, 0.48), 0.15, 3, (0, 7), 0, a=0.8)


# 她按这个顺序缝：缝腕一块麻布，裹躯一块蜡革，披衣两块旧衣，完人壳两块白蜡。
# 每行：怎么画、上下挪多少、歪多少、种子、别的
PATCHES = [
    (hemp, 0.0, -0.035, 11, {}),
    (leather, 1.0, 0.030, 23, {}),
    (robe, -0.5, -0.025, 37, {"mended": True}),
    (robe, 1.0, 0.030, 43, {}),
    (wax, -0.5, -0.020, 51, {"drips": ((-9, 3, 4.2), (6, 8, 3.2))}),
    (wax, 0.5, 0.025, 58, {"drips": ((-2, 11, 3.3), (10, 2, 3.8)), "cracks": (([(-2, -26), (1, -15), (-4, -6), (2, 4)], 1.1), ([(-4, -6), (-10, -1), (-12, 6)], 0.9))}),
]
DROPS = [(52, 0.20, 15.2, 101, 0.5), (55, 0.12, 16.2, 108, -1.0), (51, 0.24, 14.8, 115, 0.8)]     # 高、歪、肚子多宽、种子、上下挪多少
KEEP = 0.27                                         # 撕掉以后剩几成
DROP_STEP, PATCH_FROM, PATCH_STEP = 40.0, 122.0, 41.0
STITCH, CROSS = 20.5, 7.5                           # 一针多长；打叉的那一针半边多大


# ---------------- 拼成一张图 ----------------

def pieces():
    """名字 → 画好的一张（正中就是这一块的正中）。"""
    out = {}

    def one(name, w, h, draw, shadows=True):
        on = Sheet(w, h, shadows)
        draw(on)
        out[name] = on.done()

    one("fog", 300, 130, lambda on: fog(on, 158, 66))
    for i, (h, lean, fat, seed, y) in enumerate(DROPS):
        one(f"ink{i}", 80, 90, lambda on: ink(on, h, lean, fat, seed))
        one(f"dry{i}", 80, 90, lambda on: ink(on, h, lean, fat, seed, dry=True))
    for k, (draw, y, angle, seed, more) in enumerate(PATCHES):
        one(f"patch{k}", 90, 100, lambda on: draw(on, y, angle, seed, **more))

        def rest(on):
            draw(on, y, angle, seed, KEEP, **more)
            ghost(on, y, angle, 400 + k)
            loose_ends(on, y, 300 + k)
        one(f"rest{k}", 90, 100, rest)
        # 撕下来飞掉的那一片：整块减去剩下的。剩下的先胖一圈再减，不然边上会留一圈细线
        one("whole", 90, 100, lambda on: draw(on, y, angle, seed, **more), False)
        one("kept", 90, 100, lambda on: draw(on, y, angle, seed, KEEP, **more), False)
        whole, kept = out.pop("whole"), out.pop("kept")
        whole[..., 3] *= 1 - ease(0, 0.4, cv2.dilate(kept[..., 3], np.ones((3, 3))))
        out[f"torn{k}"] = whole
        # 跨过缝的三针黑线，一针一张，缝的时候一针一针出来
        r = np.random.default_rng(200 + k)
        for n in range(3):
            y0, way, half, x0 = y - 18 + 12 * (n + 0.5) + r.uniform(-1.6, 1.6), r.uniform(-0.38, 0.38), 6.5 * r.uniform(0.88, 1.12), -PATCH_STEP / 2 - 0.5 + r.uniform(-1, 1)
            d = np.array([np.cos(way), np.sin(way)]) * half
            one(f"seam{k}{n}", 90, 100, lambda on: thread(on, [(x0 - d[0], y0 - d[1]), (x0, y0 - 0.8), (x0 + d[0], y0 + d[1])], 2.1, BLACK_THREAD, shadow=0.55, eyes=True))
    r = np.random.default_rng(9)
    for n in range(4):
        way, half, bright = r.uniform(-0.055, 0.055), STITCH / 2 * r.uniform(0.95, 1.05), r.uniform(0.92, 1.04)
        d = np.array([np.cos(way), np.sin(way)]) * half
        one(f"stitch{n}", 40, 20, lambda on: thread(on, [-d, d], 3.7, np.array(PALE_THREAD) * bright, 0.03, 1.9, (2.6, 2.6)))

    def cross(on):
        for y in (-CROSS, CROSS):
            thread(on, [(-CROSS, y), (CROSS, -y)], 3.7, PALE_THREAD, 0.03, 1.9, (2.4, 2.4), 0.6)
    one("cross", 40, 40, cross)

    def eye(on):
        at, xx, yy = on.window(0, 0, 10, 10)
        d = np.hypot(xx, yy)
        on.put(at, paint(d.shape, (0.40, 0.42, 0.44)), (1 - ease(1.5, 2.2, d)) * 0.85)
        on.put(at, paint(d.shape, (0.02, 0.02, 0.02)), 1 - ease(0.8, 1.4, d))
    one("eye", 12, 12, eye)
    return out


def pack(all_, wide=1024, gap=8):
    """高的先放，一排排码过去；隔开一点，窗口缩小了也不会串到旁边那块。返回拼好的图和每一块的 [左, 上, 宽, 高, 离正中往右, 往下]。"""
    cut, where = {}, {}
    for name, im in all_.items():
        ys, xs = np.where(im[..., 3] > 0.004)
        x0, x1, y0, y1 = max(xs.min() - 1, 0), min(xs.max() + 2, im.shape[1]), max(ys.min() - 1, 0), min(ys.max() + 2, im.shape[0])
        cut[name] = im[y0:y1, x0:x1]
        where[name] = [0, 0, int(x1 - x0), int(y1 - y0), x0 / PX - im.shape[1] / PX / 2, y0 / PX - im.shape[0] / PX / 2]
    x = y = row = 0
    for name in sorted(cut, key=lambda n: (-cut[n].shape[0], n)):
        h, w = cut[name].shape[:2]
        if x + w > wide:
            x, y, row = 0, y + row + gap, 0
        where[name][:2] = x, y
        x, row = x + w + gap, max(row, h)
    sheet = np.zeros((y + row, wide, 4), np.float32)
    for name, im in cut.items():
        x, y, w, h = where[name][:4]
        sheet[y:y + h, x:x + w] = im
    return sheet, where


def rope():
    """拧着的线，一个来回长。上下各空出半根线，边才不发锯齿。"""
    h, turns = 16, 3
    width, twist = 3.0, 2.125
    room = width * 2.0
    scale = 12 * h / room
    yy, xx = np.mgrid[0:12 * h, 0:round(turns * width * twist * scale)].astype(np.float32)
    v = (yy + 0.5) / scale - room / 2
    global S
    keep, S = S, scale
    c, a = twisted(np.abs(v), (xx + 0.5) / scale, np.sign(v), width, twist, PALE_THREAD, 0.03)
    S = keep
    one = xx.shape[1] // turns
    im = np.dstack([c * a[..., None], a])[:, one:2 * one]
    im = cv2.resize(im, (round(width * twist / room * h), h), interpolation=cv2.INTER_AREA)
    c = im[..., :3] / np.maximum(im[..., 3:], 1e-4)
    return np.dstack([np.clip(np.where(c > 0.68, 0.68 + (c - 0.68) * 0.5, c), 0, TOP), im[..., 3]]), room


def save(name, im):
    im = im.copy()
    solid = im[..., 3] > 0.1
    c = im[..., :3][solid]
    assert c.max() <= TOP + 1e-3, "太亮了，会跟火和预警抢"
    bright = c[c.max(1) > 0.5]
    assert ((bright.max(1) - bright.min(1)) / bright.max(1)).max() < 0.2, "太艳了，界面不许有金有红"
    cv2.imwrite(str(OUT / name), (im[..., [2, 1, 0, 3]] * 255 + 0.5).astype(np.uint8))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sheet, where = pack(pieces())
    save("cloth.png", sheet)
    line, room = rope()
    save("thread.png", line)
    cells = [[i * DROP_STEP, DROPS[i][4]] for i in range(3)] + [[PATCH_FROM + k * PATCH_STEP, 0.0] for k in range(len(PATCHES))]
    table = {"px": PX, "cells": cells, "fog": [55.0, 0.0], "stitch": STITCH, "cross": CROSS, "thread": room, "pieces": {n: where[n] for n in sorted(where)}}
    (OUT / "cloth.json").write_text(json.dumps(table, ensure_ascii=False, separators=(",", ":")) + "\n", "utf-8")
    print("cloth.png %d×%d，%d 块" % (sheet.shape[1], sheet.shape[0], len(where)))


if __name__ == "__main__":
    main()
