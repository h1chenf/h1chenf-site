# 六座塔站成一排的那片地：天、远山、雾、浅水、脚边的矮房子、近处的崖和人
import math
import numpy as np, cv2
from numba import njit, prange
from sdf import vn, fbm, ss, cl

@njit(parallel=True, fastmath=True, cache=True)
def field(W, H, x0, x1, y0, y1, kx, ky, ox, oy, o, warp):
    o_ = np.zeros((H, W), np.float32)
    for j in prange(H):
        y = y1 + (y0 - y1) * (j + .5) / H
        for i in range(W):
            x = x0 + (x1 - x0) * (i + .5) / W
            u = x / kx + ox; v = y / ky + oy
            if warp > 0:
                a = fbm(u * 0.9 + 5.2, v * 0.9 + 1.3, 0.3, 3) - .5; b = fbm(u * 0.9 + 9.1, v * 0.9 + 7.7, 1.9, 3) - .5
                u += a * warp; v += b * warp
            o_[j, i] = fbm(u, v, 0.77, o)
    return o_

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def sky(W, H, x0, x1, y0, y1, hz=60.0, seed=0.0, glow=None):
    """天：贴着地平线亮，往上沉下去；云越靠近地平线越扁越密。塔背后留一片亮。"""
    q = 2; w, h = W // q, H // q
    yy = np.linspace(y1, y0, h, endpoint=False)[:, None] + np.zeros((1, w)); xx = np.linspace(x0, x1, w, endpoint=False)[None] + np.zeros((h, 1))
    up = np.maximum(yy - hz, 0.0)
    L = np.log(up / 120.0 + 0.55)
    big = np.zeros((h, w), np.float32)
    # 按高度换成对数的坐标，云才有远近
    @njit(parallel=True, fastmath=True)
    def go(xx, L, sd):
        o = np.zeros(xx.shape, np.float32)
        for j in prange(xx.shape[0]):
            for i in range(xx.shape[1]):
                u = xx[j, i] / 620.0 + sd; v = L[j, i] * 1.9 + sd * 0.3
                a = fbm(u * 1.1 + 5.2, v * 1.1 + 1.3, 0.3, 4) - .5; b = fbm(u * 1.1 + 9.1, v * 1.1 + 7.7, 1.9, 4) - .5
                o[j, i] = fbm(u + a * 0.9, v + b * 0.9, 0.77, 6)
        return o
    big = go(xx, L.astype(np.float64), float(seed))
    thick = smooth(0.40, 0.68, big)
    base = 0.60 - 0.36 * smooth(40.0, 640.0, up)
    c = base * (1.18 - 0.62 * thick)
    d = np.roll(big, (6, -10), (0, 1)); rim = np.clip(big - d, 0, 1) * (1 - thick)
    c = c + rim * 0.35
    if glow is not None:
        for gx, gy, gw, gh, ga in glow:
            c = c + ga * np.exp(-((xx - gx) / gw) ** 2 - ((yy - gy) / gh) ** 2)
    return cv2.resize(c.astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)

def ridge(W, x0, x1, seed, n, hmin, hmax, wmin, wmax, base, clump=3):
    """喀斯特的山：三五座挤成一堆，陡，头上毛糙，堆和堆之间空着"""
    rg = np.random.default_rng(seed); x = np.linspace(x0, x1, W, endpoint=False); o = np.full(W, base, float)
    for _ in range(n):
        c0 = rg.uniform(x0 - 80, x1 + 80); h0 = rg.uniform(hmin, hmax)
        for _ in range(rg.integers(2, 2 + clump)):
            c = c0 + rg.normal(0, wmax * 1.1); h = h0 * rg.uniform(.45, 1.0); w = rg.uniform(wmin, wmax) * (.6 + .5 * h / hmax); p = rg.uniform(1.15, 2.1); k = rg.uniform(-.45, .45)
            d = (x - c) / w; d = np.where(d > 0, d * (1 + k), d * (1 - k)); m = np.clip(1 - np.abs(d) ** p, 0, 1) ** rg.uniform(.62, .95)
            o = np.maximum(o, base + h * m)
    q = np.clip((o - base) / (hmax * .35), 0, 1)
    n1 = np.array([fbm(a / 17.0 + seed, 0.3, 0.1, 5) for a in x]); n2 = np.array([fbm(a / 3.6 + seed, 0.9, 0.1, 3) for a in x])
    return o + (n1 - .5) * 26 * q + (n2 - .5) * 6 * q

def town(W, H, x0, x1, y0, y1, seed, spots, base, rows=3):
    """塔脚边的镇子：一堆堆挤在一起的矮屋，前后三排，越后越淡。答每排的遮罩"""
    out = []; sx = 2 * W / (x1 - x0); sy = 2 * H / (y1 - y0)
    P = lambda a: np.array([[(p - x0) * sx * 8, (y1 - q) * sy * 8] for p, q in a], np.float32).round().astype(np.int32)
    for r in range(rows):
        im = np.zeros((H * 2, W * 2), np.uint8); rg = np.random.default_rng(seed + r * 7)
        b0 = base + (rows - 1 - r) * 3.2
        for c0, half in spots:
            half2 = half * (1.0 - r * .12)
            cv2.fillPoly(im, [P([(c0 - half2 - 14, b0 - 2.5), (c0 - half2 * .7, b0 + .6), (c0 + half2 * .7, b0 + .6), (c0 + half2 + 14, b0 - 2.5)])], 255, cv2.LINE_AA, 3)
            x = c0 - half2
            while x < c0 + half2:
                w = rg.uniform(6.5, 13.5); k = 1 - .55 * abs(x - c0) / half2; h = rg.uniform(3.2, 6.5) * (.7 + .7 * k); rr = w * rg.uniform(.26, .40); e = w * .13; l = rg.uniform(-.1, .1) * w
                if rg.random() < .16: h *= 1.7; w *= .72
                a, d = x, x + w; m = .5 * (a + d) + l
                cv2.fillPoly(im, [P([(a, b0 - 1), (a, b0 + h), (a - e, b0 + h - .5), (m - w * .17, b0 + h + rr), (m + w * .17, b0 + h + rr * .97), (d + e, b0 + h - .5), (d, b0 + h), (d, b0 - 1)])], 255, cv2.LINE_AA, 3)
                if rg.random() < .16:
                    q = rg.uniform(a, d); t = h + rr + rg.uniform(3, 9)
                    cv2.polylines(im, [P([(q, b0), (q + rg.uniform(-.8, .8), b0 + t)])], False, 255, 1, cv2.LINE_AA, 3)
                x += w * rg.uniform(.72, 1.25)
        out.append(cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255)
    return out

def houses(W, H, x0, x1, y0, y1, seed, n, base, smin_, smax_, skip=()):
    """矮房子：只有屋脊、墙、几根杆子，给塔当尺子。2 倍画再缩"""
    im = np.zeros((H * 2, W * 2), np.uint8); rg = np.random.default_rng(seed); sx = 2 * W / (x1 - x0); sy = 2 * H / (y1 - y0)
    P = lambda a: np.array([[(p - x0) * sx, (y1 - q) * sy] for p, q in a], np.float32).round().astype(np.int32)
    for _ in range(n):
        c = rg.uniform(x0, x1)
        if any(abs(c - s) < w for s, w in skip): continue
        w = rg.uniform(smin_, smax_); h = w * rg.uniform(.28, .5); r = w * rg.uniform(.22, .42); b = base + rg.uniform(-2, 2)
        t = rg.uniform(-.04, .04) * w
        e = w * .08
        cv2.fillPoly(im, [P([(c - w / 2, b - 1), (c - w / 2, b + h), (c - w / 2 - e, b + h - e * .5), (c - w * .12 + t, b + h + r), (c + w * .16 + t, b + h + r * .94), (c + w / 2 + e, b + h - e * .5), (c + w / 2, b + h), (c + w / 2, b - 1)])], 255)
        if rg.random() < .35:
            a = c + rg.uniform(-1, 1) * w; cv2.line(im, tuple(P([(a, b)])[0]), tuple(P([(a + rg.uniform(-1, 1), b + w * rg.uniform(.9, 1.5))])[0]), 255, 1, cv2.LINE_AA)
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255

def grass(im, x, y, h, n, rg, lean=.35, th=1):
    for _ in range(n):
        a = x + rg.normal(0, h * .35); L = h * rg.uniform(.45, 1.15); k = lean + rg.normal(0, .25)
        t = np.linspace(0, 1, 12); px = a + k * L * t ** 2.2; py = y - L * (t - .18 * t ** 3)
        cv2.polylines(im, [np.stack([px, py], 1).round(1).__mul__(8).astype(np.int32)], False, 255, th, cv2.LINE_AA, 3)
