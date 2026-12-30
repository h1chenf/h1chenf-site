# -*- coding: utf-8 -*-
"""整片地形：一张高度图。先有路，地才照着路长出来：每块陆地都是一条背着路的山脊，朝里是水，背后沉进雾里。
所以凡是露出水面的地方，身上都有路；没有路的地方就没有地。"""
import math
import numpy as np
from scipy import ndimage as ndi
import rooms3d as W

STEP = 1.5
X0, X1, N0, N1 = -190.0, 370.0, -470.0, 110.0
NX, NN = int((X1 - X0) / STEP) + 1, int((N1 - N0) / STEP) + 1
xs = X0 + np.arange(NX) * STEP
ns = N0 + np.arange(NN) * STEP
XX, NNN = np.meshgrid(xs, ns)                # [n][x]
R = W.R
SEA = -7.0                                   # 水底
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def noise(cell, seed, octaves=4, gain=.5):
    """值噪声，-1..1；cell = 最大的一团多少米。"""
    r = np.random.default_rng(seed); o = np.zeros_like(XX); amp, tot = 1.0, 0.0
    for k in range(octaves):
        c = cell / 2 ** k
        gx, gn = int((X1 - X0) / c) + 4, int((N1 - N0) / c) + 4
        g = r.uniform(-1, 1, (gn, gx))
        o += amp * ndi.map_coordinates(g, [(NNN - N0) / c + 1, (XX - X0) / c + 1], order=3, mode="nearest")
        tot += amp; amp *= gain
    return o / tot * 1.6


def mask(pts, warp=5.0, seed=1, cell=26):
    """多边形里头是 True。边用噪声揉一下，不要直线。"""
    im = Image.new("L", (NX * 2, NN * 2), 0)
    ImageDraw.Draw(im).polygon([((x - X0) / STEP * 2, (n - N0) / STEP * 2) for x, n in pts], fill=255)
    m = np.asarray(im, dtype=np.float32) / 255
    wx, wn = noise(cell, seed) * warp, noise(cell, seed + 50) * warp
    return ndi.map_coordinates(m, [((NNN + wn - N0) / STEP) * 2, ((XX + wx - X0) / STEP) * 2], order=1, mode="nearest") > .5


def soft(r, sig=9.0):
    """路的高低抹平以后的样子：台阶只留在路上，不许一道道印到旁边的山上去。"""
    d = np.arange(-60, r.len + 60, .5); fd, fy = zip(*r.floor); y = np.interp(d, fd, fy); return d, ndi.gaussian_filter1d(y, sig / .5, mode="nearest")


def lane_field(rooms, power=2.6, smooth=0.0):
    """离这几条路多近就多像它们的高低。返回加权的高、离最近一条路多远、在路的哪一侧（正 = 镜头看过去的那边）、沿路走到哪。"""
    num, den = np.zeros_like(XX), np.zeros_like(XX); best = np.full_like(XX, 1e9); side = np.zeros_like(XX); along = np.zeros_like(XX)
    for r, d0, d1 in rooms:
        dx, dn = XX - r.x, NNN - r.n
        d = np.clip(dx * r.dx + dn * r.dn, d0, d1); s = dx * r.lx + dn * r.ln
        q = np.hypot(XX - (r.x + r.dx * d), NNN - (r.n + r.dn * d))
        fd, fy = soft(r, smooth) if smooth else zip(*r.floor); y = np.interp(d, fd, fy)
        w = 1 / (q + 1.5) ** power
        num += w * y; den += w; near = q < best; best = np.where(near, q, best); side = np.where(near, s, side); along = np.where(near, d, along)
    return num / den, best, side, along


full = lambda i: (R[i], 0, R[i].len)
K7, K3, K8 = R["K7"], R["K3"], R["K8"]
P2 = lambda i, d, s: R[i].at(d, s)[:2] if isinstance(i, str) else i.at(d, s)[:2]
S_ = W.S_

# ── 两块陆地的边。南岸写成“沿路走多远、往水那边探出多少”；正数是水那边，负数是背后 ──
SOUTH = [S_(d, s) for d, s in ((-52, 4), (-46, 20), (-28, 33), (-8, 40), (14, 41), (40, 40), (62, 40), (78, 37), (86, 28), (89, 16), (93, 8.5), (106, 6.4), (116, 6.8), (126, 8.5), (134, 9.5), (144, 7.2), (156, 9.5), (170, 13), (184, 12))] + \
        [P2("K3", d, s) for d, s in ((6, 17), (20, 24), (45, 28), (70, 26), (86, 23))] + [P2("K7", d, s) for d, s in ((6, 17), (15, 12), (22, 6), (23.4, 0), (23, -9), (17, -22), (0, -32), (-12, -34))] + \
        [P2("K3", d, s) for d, s in ((70, -33), (45, -34), (20, -33), (0, -34))] + [S_(d, s) for d, s in ((176, -36), (150, -34), (120, -36), (90, -38), (60, -42), (30, -42), (0, -40), (-28, -34), (-44, -24), (-52, -10))]
NORTH = [P2("K7", d, s) for d, s in ((137, -26), (124, -20), (113, -13), (110.8, 0), (113, 8), (121, 15))] + \
        [(282, -158.5), (262, -157.6), (236, -158.8), (206, -157.8), (186, -164), (172, -176), (152, -184), (126, -184), (104, -180), (84, -176), (60, -172), (30, -174), (-18, -174), (-56, -173), (-84, -170), (-103, -160),
         (-116, -138), (-119, -112), (-103, -92), (-87, -66), (-82, -30), (-80, 14), (-64, 52), (-34, 74), (8, 78), (48, 66), (70, 36), (78, 4), (74, -34), (68, -70), (80, -106), (118, -125), (150, -130), (190, -131), (240, -132), (284, -134), (310, -138), (319, -152)]


def build():
    # ── 南岸 ── 路多高地就多高；朝水那边往下矮，背后拱起一道脊再落下去
    south_l = [full(i) for i in ("V1", "V2", "V3", "V4", "V7", "K1", "K2", "K3")] + [(K7, 0, 22)]
    hs, ds, ss, _ = lane_field(south_l, 3.2, smooth=8)
    back = sm(8, 24, ds) * (ss < 0)
    hs = hs + back * (9.5 + 6.5 * noise(46, 11)) - (sm(9, 34, ds) * (ss > 0)) * 3.0
    v56 = np.zeros_like(XX)
    for i in ("V5", "V6"):                                                                 # 上半村的台地
        r = R[i]; dx, dn = XX - r.x, NNN - r.n; a = dx * r.dx + dn * r.dn; b = dx * r.lx + dn * r.ln
        v56 = np.maximum(v56, 1 - sm(0, 6, np.hypot(np.maximum(np.abs(a - r.len / 2) - r.len / 2 - .5, 0), np.maximum(np.abs(b) - 6, 0))))
    hs = hs + v56 * 5.2
    _, dk, sk, ak = lane_field([full("K3")])                                                # 空寨：朝水那面先抬成一道坎，寨子叠在上头
    kk = sm(-2, 16, ak) * (1 - sm(88, 112, ak))
    hs = hs + np.where(sk > 0, sm(7, 15, dk) * (1 - sm(19, 30, dk)), 0) * kk * (5 + 4 * sm(20, 80, ak))
    hs = hs + noise(30, 12) * 1.5 * sm(6, 18, ds)
    # ── 北岸 ── 栈道那面崖比路高出一截，往西一路矮下去；止步原是平的
    hn, dn, sn, an = lane_field([full(i) for i in ("K8", "Z1", "Z5", "Z6")] + [(K7, 111, 132.5)], 3.0, smooth=12)
    f9, q9, s9, _ = lane_field([full("F9")], smooth=4)
    _, d8, s8, a8 = lane_field([full("K8")])
    ridge = (1 - sm(96, 146, a8)) * sm(2, 16, d8) * (1 - sm(34, 60, d8)) * (s8 < 0)
    hn = hn + ridge * (7.5 + 5 * noise(38, 21))
    plain = sm(-150, -128, NNN) * (1 - sm(96, 140, XX))
    hn = hn * (1 - plain) + W.PLAIN * plain
    hn = hn + noise(26, 22) * 1.0 * sm(5, 16, dn) * (1 - .75 * plain)
    pile = np.exp(-((XX - R["Z2"].at(73)[0]) / 38) ** 4) * np.exp(-((NNN + 160) / 8.5) ** 4)      # 箱山底下垫一道石脊
    hn = hn + pile * 9.5
    mud = 1 - sm(3.5, 12, q9); hn = hn * (1 - mud) + f9 * mud                                # 泥滩石阶那一带跟着石阶走

    ms, mn = mask(SOUTH, 3.4, 3), mask(NORTH, 2.6, 5, 22)
    for i, w in (("V1", 6), ("V2", 6), ("V3", 6), ("V4", 6), ("V7", 4.4), ("K1", 4.6), ("K2", 6), ("K3", 7)): ms |= lane_field([full(i)])[1] < w      # 路脚下不许被啃掉
    for i, w in (("Z1", 6), ("Z2", 8), ("Z5", 9), ("Z6", 12), ("F9", 3.4)): mn |= lane_field([full(i)])[1] < w
    _, q8, s8b, _ = lane_field([(K8, 0, 128)]); mn &= ~((q8 < 9) & (s8b > -1.4) & (NNN > -172) & (XX > 172))          # 栈道悬在崖外
    bed = SEA + 1.4 * noise(50, 31)
    h = bed.copy(); piece = np.zeros_like(h, dtype=np.int8)
    _, _, s7, a7 = lane_field([full("K7")]); gorge = (1 - sm(24, 46, np.abs(s7))) * sm(-20, 6, a7 + 0.0) * (1 - sm(132, 150, a7))          # 雾涧两壁陡
    wside = np.where(sk > 0, 1.0, 0.0) * sm(4, 18, ak)                                                                              # 空寨朝水那面也陡一点，长街才不贴着崖
    for k, (m, top, slope, sd) in enumerate(((ms, hs, 2.6 + 4.4 * gorge + 1.4 * wside * (1 - gorge), 41), (mn, hn, 3.0 + 4.0 * gorge, 43)), 1):
        dist, idx = ndi.distance_transform_edt(~m, return_indices=True); dist = np.maximum(dist * STEP - .4, 0)
        inner = ndi.distance_transform_edt(m) * STEP
        t = np.where(m, top - 1.0 * (1 - sm(0, 4.0, inner)), top[idx[0], idx[1]] - 1.0)
        led = noise(17, sd, 3)                                                                # 崖面一层一层的坎
        fall = np.maximum(dist + 2.2 * led * sm(0, 4, dist), 0)
        z = t - np.where(m, 0, fall * slope); step = 6.5
        z = np.where(m, z, z * .55 + .45 * (np.floor(z / step) * step + step * sm(.55, 1, z / step - np.floor(z / step))))
        z = np.maximum(z, bed + np.maximum(0, 6.5 - dist * .32) * (dist < 20))                 # 崖脚的碎石
        better = z > h; h = np.where(better, z, h); piece = np.where(better, k, piece)
    # 路：两边压平，再往外慢慢接回去
    for i, d0, d1, w0, w1 in [(i, 0, R[i].len, 3.4, 8) for i in ("V1", "V2", "V3", "V4", "K1", "K2", "K3", "Z1", "Z5", "Z6")] + [("Z2", 0, 13, 3.4, 8), ("Z2", 133, 146, 3.4, 8), ("Z4", 0, 4.5, 2.6, 6), ("V7", 0, R["V7"].len, 2.6, 5.5), ("F9", 0, 71, 2.0, 5.0), ("K7", 0, 22.6, 3, 6), ("K7", 111.4, 132.5, 3, 6)]:
        y, q, s, a = lane_field([(R[i], d0, d1)]); w = 1 - sm(w0, w1, q); h = h * (1 - w) + (y - .04) * w
    # 拐弯的几小截路也压平
    for a, b in W.TURNS:
        if (a, b) in (("F4", "K7b"), ("K7b", "F7")): continue
        o = W.between(R[a], R[b], 24)
        if a == "Z2": o = CORNER
        if a == "F9": o = W.merge()
        best = np.full_like(XX, 1e9); yy = np.zeros_like(XX)
        for (x, n, y), (x2, n2, y2) in zip(o, o[1:]):
            for t in np.linspace(0, 1, 4): q = np.hypot(XX - x - (x2 - x) * t, NNN - n - (n2 - n) * t); yy = np.where(q < best, y + (y2 - y) * t, yy); best = np.minimum(best, q)
        w = 1 - sm(2.2, 5.5, best); h = h * (1 - w) + (yy - .04) * w
    # 最后一道：凡是有路的地方，山都给它让开，不许把人埋进土里，镜头这边两米多也不许挡
    paths = [[r.at(d) for d, _ in r.floor] for r in R.values() if r.kind == "surface"] + [list(p) for a, b, p, how in W.CONNECT] + [W.between(R[a], R[b], 24) for a, b in W.TURNS if (a, b) in (("F4", "K7b"), ("K7b", "F7"))]
    for o in paths:
        best = np.full_like(XX, 1e9); yy = np.zeros_like(XX)
        for (x, n, y), (x2, n2, y2) in zip(o, o[1:]):
            L2 = (x2 - x) ** 2 + (n2 - n) ** 2
            if L2 < 1e-6: continue
            u = np.clip(((XX - x) * (x2 - x) + (NNN - n) * (n2 - n)) / L2, 0, 1); q = np.hypot(XX - x - (x2 - x) * u, NNN - n - (n2 - n) * u); c = q < best; yy = np.where(c, y + (y2 - y) * u, yy); best = np.minimum(best, q)
        h = np.minimum(h, yy - .05 + np.maximum(0, best - 3.4) * 6.0)
    return h, piece


def _corner():
    """千箱旧道西头拐回屋脚线：贴着最外一排房子兜半圈。"""
    a, b = R["Z2"].end(), R["Z5"].at(0); cx, cn = min(a[0], b[0]), (a[1] + b[1]) / 2; r = abs(b[1] - a[1]) / 2
    return [a] + [(cx - r * .92 * math.sin(t), cn - r * math.cos(t), W.PLAIN) for t in np.linspace(0, math.pi, 17)] + [b]


CORNER = _corner()
H, PIECE = build()


def ground(x, n):
    """这儿的地面多高。"""
    i, j = (np.asarray(x) - X0) / STEP, (np.asarray(n) - N0) / STEP
    return ndi.map_coordinates(H, [np.atleast_1d(j), np.atleast_1d(i)], order=1, mode="nearest")


if __name__ == "__main__":                  # 俯瞰图，看一眼大形
    import sys
    from PIL import Image, ImageDraw
    gy, gx = np.gradient(H, STEP)
    nz = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); lit = np.clip((-gx * .5 - gy * -.6 + .62) * nz, 0, 1)
    base = np.clip((H + 8) / 90, 0, 1)
    c = np.stack([60 + 120 * base * .6 + 90 * lit, 66 + 120 * base * .6 + 90 * lit, 74 + 110 * base * .6 + 90 * lit], -1)
    c[H < 0] = c[H < 0] * .35 + np.array([30, 50, 62])
    im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)[::-1]).resize((NX * 4, NN * 4), Image.BICUBIC); d = ImageDraw.Draw(im)
    P = lambda x, n: ((x - X0) / STEP * 4, (N1 - n) / STEP * 4)
    for i, r in R.items():
        if r.kind != "surface": continue
        a, b = r.at(0), r.end(); d.line([P(*a[:2]), P(*b[:2])], fill=(235, 130, 50) if i in W.SURFACE_MAIN else (90, 180, 220) if i in W.LOWER else (240, 230, 200), width=4)
    for a, b in W.TURNS: d.line([P(*p[:2]) for p in (CORNER if a == "Z2" else W.merge() if a == "F9" else W.between(R[a], R[b]))], fill=(250, 210, 60), width=4)
    x0, y0 = P(-58, 58); x1, y1 = P(58, -58); d.ellipse((x0, y0, x1, y1), outline=(255, 255, 255), width=4)
    im.save(sys.argv[1]); print(im.size, H.min(), H.max())
