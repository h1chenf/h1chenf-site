"""蜡。天上的线把蜡一直引下来：先积在门顶那丛蜡柱上，漫过檐，挂成一排排坠子；再顺着门两边淌到台子上，把台阶外头那半边埋掉，
一层层漫过石座，淌到地上。点在各处的大蜡烛也烧化了，和它们连成一片。
每一堆是一缸（flow.Vat）：先摆石头和烛身，再一波波往外倒，先倒的长、薄，后倒的短、厚。都在门自己的坐标里倒，右边一份、左边镜像；小蜡烛左右各摆各的。"""
import math, numpy as np
import plan as p, kit as k, shrine, steps
from flow import Vat, TAU
from forms import Part
from kit import M, A, rng, ss, noise1, tube, lathe
from plan import ZL, ZM, VT, VM0, VM1, VF, SA, SB, DEEP, LEDGE, LEDGE_U, LO, PIER, INNER, OUTER, STEP, T
FRONT = -math.pi / 2                                       # 朝台阶脚那边
H = .055                                                   # 格子多细（米）。离镜头二三十米，一格还不到一个像素


# ---------- 大蜡烛 ----------
def drown(V, C, seed, w=(.10, .17), face=FRONT, floor=0.0, long=1.0):
    """给一堆大蜡烛倒蜡，从高的往矮的倒。C：[(u, v, 半径, 底, 顶)...]。w：淌痕半宽。
    头一拨挨个绕一圈，从肩上一路淌到脚下；第二拨粗些、短些，压在上头；最后几道细的从口沿上挂下来。细过两格的会化没，别再往细里调。"""
    C = sorted(C, key=lambda a: -a[4]); W = [[], [], []]; g = rng(seed)
    for i, (x, y, r, z0, z1) in enumerate(C):
        h = z1 - max(z0, floor); m = (w[0] + w[1]) / 2; round_ = TAU * r * 1.08
        for j, (n, q, lo, hi, top, nk) in enumerate(((round_ / (m * 2.7), 1.0, .55, 1.25, .90, .20), (round_ / (m * 6.0), 1.25, .18, .62, .84, .25), (round_ / (m * 7.0), .72, .10, .60, .70, .25))):
            n = max(4, int(n * (.8 if j else 1)))
            for t in range(n): a = face + TAU * .94 * ((t + g.uniform(.1, .9)) / n - .5); e = g.uniform(*w) * q * min(1, .55 + r); W[j].append(dict(x=x + r * top * math.cos(a), y=y + r * top * math.sin(a), z=z1 - r * .10 * (top > .8), r=e, L=(r * (1 - top) + h * g.uniform(lo, hi)) * long, dx=math.cos(a), dy=math.sin(a), seed=int(g.integers(1, 90000)), wob=.16, hang=1.2, wide=1.5, flat=1.0, neck=nk, tip=.36, k=e * .16))
    for L in W: g.shuffle(L); V.pour(L)


def candles(V, C, seed, cap=.46, foot=.14, lean=.05, taper=.16):
    g = rng(seed)
    for i, (x, y, r, z0, z1) in enumerate(C): V.candle(x, y, z0, r, z1 - z0, seed + i, cap=cap + .10 * (i % 3) - .1, taper=taper, dish=.32, q=.10, foot=foot, lean=tuple(g.normal(0, lean, 2)), rough=.05, sag=.28)


def edge(V, u0, u1, v0, z, n, seed, L=(.4, 1.8), w=(.06, .16), side=0, ends=True, inset=.05, hang=.5):
    """一道沿：从上头漫过来，挂一排。side：两头往哪边也挂（-1 往里，1 往外，0 不挂）。返回要倒的一股股。"""
    g = rng(seed); o = []
    for i in range(n): x, r = g.uniform(u0, u1), g.uniform(*w) * (1 if g.random() < .75 else 1.35); o.append(dict(x=x, y=v0 + inset + g.uniform(0, .35), z=max(z, V.top(x, v0 + .2)) + r * .3, r=r, L=g.uniform(*L) + (L[1] - L[0]) * .8 * g.random() ** 3, bx=g.normal(0, .3), seed=seed * 13 + i, wob=.20, wide=1.35, hang=hang, flat=.76, neck=.34, k=r * .55))
    if side:
        u = u1 if side > 0 else u0
        for i in range(max(3, n // 4)): r = g.uniform(*w); y = v0 + g.uniform(.1, 2.6); o.append(dict(x=u - side * g.uniform(.05, .3), y=y, z=max(z, V.top(u - side * .2, y)) + r * .3, r=r, L=g.uniform(*L), dx=side, dy=-.1, seed=seed * 17 + i, wob=.2, wide=1.3, hang=hang, flat=.76, neck=.34, k=r * .55))
    return o


def skirt(V, u0, u1, v0, z, seed, r=(.20, .34), foot=1.0):
    """石座正面整面淌下来的蜡：一股挨一股贴着正面往下，粗的直落到地、脚下摊开，上头再压一层短的。照图上那几排“指头”。v0：正面在哪。返回几拨。"""
    g = rng(seed); W = u1 - u0; out = []
    for wave, (gap, q, lo, hi) in enumerate(((1.95, 1.0, .92, 1.10), (4.2, .85, .30, .80), (7.0, .62, .20, .95))):
        n = max(3, int(W / (gap * (r[0] + r[1]) / 2))); L = []
        for i in range(n): x = u0 + W * (i + g.uniform(.15, .85)) / n; w = g.uniform(*r) * q; L.append(dict(x=x, y=v0 - .15 - .5 * w * (wave > 0), z=z + .02 + w * .1, r=w, L=z * g.uniform(lo, hi) * foot + (.5 * g.random() if wave == 0 else 0), dx=0, dy=-.25, dz=-1, bx=g.normal(0, .6), by=-.5, seed=seed * 31 + 100 * wave + i, wob=.07, wide=1.3, neck=.24, flat=1.0, tip=.40, k=w * .14, hang=z))
        g.shuffle(L); out.append(L)
    return out


def cap(V, u0, u1, v0, v1, z, seed, thick=.13, over=.10):
    """石座顶上盖着的一层旧蜡，漫过沿一点。"""
    n2 = k.noise1
    def fn(X, Y, Z): q = np.maximum(np.maximum(u0 - over - X, X - u1 - over), np.maximum(v0 - over - Y, Y - v1)); t = thick * (1 + .45 * n2(X * .9 + 3 * n2(Y * .5, seed), seed) + .30 * n2(Y * 1.3, seed + 2)); d = np.abs(Z - z + .06) - t; return np.where(q > 0, np.hypot(np.maximum(d, 0), q) + np.minimum(d, 0) * 0, np.maximum(d, q))
    return V.slab(fn, (u0 - .6, v0 - .6, z - .6), (u1 + .6, v1 + .2, z + .7), .10)


# ---------- 门里侧（靠殿心那边）的一堆 ----------
TALL = [(-6.45, -2.35, .74, 4.7, 16.3), (-7.35, -2.55, .62, 4.7, 14.7), (-5.75, -1.75, .56, 5.8, 13.4), (-6.95, -3.45, .60, 4.7, 11.6), (-5.95, -3.05, .50, 5.8, 10.3), (-7.95, -3.55, .46, 4.7, 10.6), (-6.35, -4.25, .52, 4.7, 8.4), (-5.25, -4.05, .40, 5.8, 8.0), (-7.4, -4.9, .50, 4.6, 7.2),       # 靠门的一丛
        (-9.35, -5.6, .50, 4.6, 10.7), (-10.35, -6.0, .36, 4.6, 9.6), (-8.55, -5.7, .36, 4.6, 8.2), (-11.75, -6.7, 1.02, 3.6, 11.0), (-10.6, -7.4, .42, 4.6, 6.9), (-9.6, -7.2, .36, 4.6, 6.2), (-12.9, -7.4, .40, 2.2, 7.0), (-8.6, -7.3, .40, 4.6, 5.9)]
LOWC = [(-12.45, -10.4, .34, 2.1, 4.5), (-11.7, -10.9, .26, 2.1, 3.7), (-12.75, -11.3, .20, 2.1, 3.5), (-10.4, -11.2, .30, 2.1, 3.3), (-8.9, -10.6, .36, 2.1, 3.9), (-7.6, -11.4, .26, 2.1, 3.1), (-9.8, -9.6, .42, 2.1, 5.0), (-6.4, -10.2, .30, 2.1, 3.6)]
CROWN = (-7.55, -4.15, 17.9, .92)                           # 细柱上顶着的一圈蜡烛


def inner():
    """里侧那一堆：挨着门的一丛最高，往殿心一层层矮下去；两层石座的沿上都挂满；漫到地上。返回 (网格, 缸)。"""
    V = Vat((-15.2, -14.8, -.12), (-3.1, .3, 19.6), .062); V.box((-30, 0, -1), (-5.9, 4, 40)); V.box((-30, VT, -1), (SA[0], 5, ZL)); V.box((-6.6, VM0 + .4, 0), (SA[0] + .1, VT, 3.0))
    for u0, u1, v0, v1, z in INNER: V.box((u0 - .15, v0 - .15, -1), (u1, v1 + 2, z))
    V.ground(lambda X, Y: np.where((X > SA[0] - .5) & (Y > VM0) & (Y < VT), ZM + (Y - VM0) / T * STEP + .5, np.where((X > SB[0] - .5) & (Y > VF) & (Y < VM1), (Y - VF) / T * STEP + .5, 0.0))); V.soften(.05)
    for i, (u0, u1, v0, v1, z) in enumerate(INNER): cap(V, u0, u1 - .1, v0, v1 + 1.5, z, 11 + i)
    cap(V, -7.4, SA[0] - .5, VT, 0, ZL, 14, .16); u, v, z, R = CROWN
    for i, (a, b, r) in enumerate(((-.16, .05, .24), (.22, -.10, .20), (.04, .26, .18), (-.05, -.30, .17))): V.candle(u + a, v + b, 4.6, r, z - 4.7, 90 + i, cap=.3, taper=.10, dish=.1, q=.12, foot=.2, rough=.05)
    V.blobs([(u, v, z, R, .24, .16), (u + .1, v, z - .55, R * .62, .55, .2), (u, v, z - 1.3, .42, .8, .2)]); candles(V, TALL, 60); candles(V, LOWC, 160, foot=.10); drown(V, TALL, 700, (.10, .17), FRONT, 4.7); drown(V, LOWC, 800, (.08, .12)); g = rng(5)
    for (u0, u1, v0, v1, z), s, w in zip(INNER, (31, 32), ((.13, .23), (.13, .22))): [V.pour(q) for q in skirt(V, u0 - .05, u1 - .1, v0, z, s, w)]
    L = []
    for i in range(34): a = TAU * i / 34; r = g.uniform(.05, .11); L.append(dict(x=u + R * .8 * math.cos(a), y=v + R * .8 * math.sin(a), z=z + .2, r=r, L=g.uniform(1.0, 4.2), dx=math.cos(a), dy=math.sin(a), seed=i, wob=.12, hang=g.uniform(.5, 1) * 2.6, neck=.2, k=r * .5, wide=1.2))
    for i in range(20): L.append(dict(x=g.uniform(-7.2, -5.6), y=-.1, z=g.uniform(14.0, 19.0), r=g.uniform(.08, .20), L=g.uniform(4, 12), seed=50 + i, wob=.14, neck=.4, k=.06))                  # 门边墙上淌下来的
    for (u0, u1, v0, v1, z), s in zip(INNER, (31, 32)): L += edge(V, u0, u1, v0, z, int((u1 - u0) * 2.0), s, (.5, 1.9), (.06, .12), -1)
    L += edge(V, SA[0] - .75, SA[0] - .4, VT + .1, ZL, 6, 33, (1.5, 4.0), (.10, .20))
    for i in range(40): x = g.uniform(-14.2, -5.6); y = -12.9 + g.uniform(-.2, .6) if x > -13.2 else g.uniform(-12.5, -8.5); w = g.uniform(.10, .22); a = FRONT + g.normal(0, .5) - .5 * (x < -12.6); L.append(dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=g.uniform(.4, 1.5), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a), by=-.3, seed=i + 300, wob=.5, wide=1.7, flat=.55, k=w * .6))
    V.pour(L); return V.mesh(.26, loose=.9), V


# ---------- 门外侧的一堆：大半是从檐上和外侧那根柱上淌下来的，最厚 ----------
HEAP = [(5.35, -4.2, .95, 5.8, 8.6), (6.6, -3.1, .80, 5.8, 10.4), (4.5, -5.7, .85, 3.0, 6.4), (6.1, -5.6, .95, 3.4, 7.2), (7.6, -4.6, .75, 5.2, 8.4), (8.6, -5.6, .85, 5.2, 7.4), (3.6, -6.9, .70, 1.8, 4.6), (5.4, -7.5, .85, 1.8, 5.2), (9.9, -7.0, .90, 5.0, 6.9), (11.3, -7.4, .95, 5.0, 6.6), (7.7, -7.4, .80, 5.0, 6.5), (12.4, -6.6, .7, 5.0, 7.2), (8.0, -10.2, .9, 0, 3.6), (9.8, -10.3, .8, 0, 2.6), (6.4, -9.6, .70, 1.8, 3.6)]       # 外侧那一坨：矮粗的大蜡，圆肩
POOL = [(2.4, -11.6, .42, 2.2, 3.9), (3.4, -12.4, .30, 2.2, 3.4), (4.4, -11.4, .46, 2.2, 4.4), (5.3, -12.6, .28, 2.2, 3.2), (6.3, -11.6, .40, 2.2, 3.9), (7.4, -12.8, .30, 2.2, 3.2), (2.0, -10.4, .36, 2.2, 4.6), (3.3, -9.8, .40, 2.2, 4.9), (7.9, -11.3, .34, 2.2, 3.7), (1.75, -13.6, .24, 2.2, 3.1), (6.2, -13.9, .22, 2.2, 2.9), (4.2, -13.8, .26, 2.2, 3.1)]


def outer():
    """外侧那一堆。返回 (网格, 缸)。"""
    V = Vat((.2, -17.2, -.12), (14.2, -.3, 12.6), .062); V.box((-30, VT, -1), (30, 5, ZL - .02)); V.box((PIER[0] - .45, PIER[1] - .45, 0), (PIER[0] + .45, 0, 16))
    for u0, u1, v0, v1, z in OUTER: V.box((u0 - .15, v0 - .15, -1), (u1, v1 + 2, z))
    V.ground(lambda X, Y: np.where((X < SA[1] + .5) & (Y > VM0) & (Y < VT), ZM + (Y - VM0) / T * STEP + .5 * (X > SA[1]), np.where((X < SB[1]) & (Y > VF) & (Y <= VM0), np.minimum(np.ceil((Y - VF) / T), p.N2) * STEP, 0.0))); V.soften(.06)
    for i, (u0, u1, v0, v1, z) in enumerate(OUTER): cap(V, u0, u1, v0, v1 + 1.5, z, 21 + i, .16)
    candles(V, HEAP, 260, cap=.52, foot=.30, lean=.10, taper=.55); candles(V, POOL, 360); drown(V, HEAP, 1700, (.13, .22), FRONT, 0, 1.3); drown(V, POOL, 1900, (.09, .14)); g = rng(6)
    for (u0, u1, v0, v1, z), s, w in zip(OUTER, (41, 42), ((.19, .32), (.14, .23))): [V.pour(q) for q in skirt(V, u0 - .05, u1 + .05, v0, z, s, w)]
    L = []
    for (u0, u1, v0, v1, z), s, side in zip(OUTER, (41, 42), (0, -1)): L += edge(V, u0, u1, v0, z, int((u1 - u0) * 1.8), s, (.8, 3.2) if s == 41 else (.6, 1.9), (.07, .14), side)
    for i in range(26): x, y = g.uniform(5.2, 8.6), g.uniform(-3.4, -1.9); L.append(dict(x=x, y=y, z=V.top(x, y) + .1, r=g.uniform(.14, .26), L=g.uniform(2.5, 7), seed=70 + i, wob=.3, wide=1.8, neck=.4, flat=.7, k=.12))                      # 柱脚底下漫下来的
    for i in range(56): x = g.uniform(.8, 12.8); y = (-15.2 if x < 8.7 else -9.6) + g.uniform(-.3, .5); w = g.uniform(.12, .28); a = FRONT + g.normal(0, .5); L.append(dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=g.uniform(.5, 2.2), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a) * .6, by=-.35, seed=i + 500, wob=.5, wide=1.8, flat=.55, k=w * .6))
    for i in range(22): x = g.uniform(.5, 2.2); y = g.uniform(-13.0, -8.0); w = g.uniform(.10, .20); L.append(dict(x=x + .6, y=y, z=V.top(x + .6, y) + w * .3, r=w, L=g.uniform(1.2, 3.6), dx=-.6, dy=-.8, seed=i + 700, wob=.4, wide=1.7, flat=.6, k=w * .6))                                       # 往台阶上漫的
    V.pour(L); return V.mesh(.26), V


# ---------- 檐上的 ----------
def eave():
    """门檐：一层厚蜡盖住檐面，往下挂满长短坠子，两头最长；檐角上的顺着门边淌下去。返回 (网格, 缸)。"""
    u0, u1 = LEDGE_U; V = Vat((u0 - 1.7, -2.7, 14.5), (21.4, 1.4, LEDGE + 2.2), .060); V.box((u0 - .45, -LO, LEDGE - .36), (u1 + .35, 9, LEDGE)); V.box((u0, 0, 0), (u1, 9, LEDGE)); V.box((u0 - .3, -.9, LEDGE - .62), (u1 + .2, 9, LEDGE - .3)); V.box((u1, .35, 0), (16, 9, 21.4)); V.box((u1 - .2, -.45, 21.0), (15.0, 9, 21.4)); V.box((14.6, .85, 0), (24, 9, 21.4)); V.box((14.4, .05, 21.0), (24, 9, 21.4)); V.box((PIER[0] - .45, PIER[1] - .45, 0), (PIER[0] + .45, 0, PIER[2])); V.box((PIER[0] - .8, PIER[1] - .8, PIER[2] - .3), (PIER[0] + .8, PIER[1] + .8, PIER[2])); V.soften(.05); g = rng(9)
    cap(V, u0 - .35, u1 + .3, -LO, 1.0, LEDGE, 51, .26, .14); cap(V, u1 + .2, 14.9, -.45, 1.0, 21.4, 52, .20, .12); cap(V, 14.6, 21.6, .05, 1.0, 21.4, 53, .20, .12); V.blobs([(PIER[0], PIER[1], PIER[2] + .05, .98, .30, .15)]); L = []
    for i in range(210):
        x = g.uniform(u0 - .3, u1 + .25); q = abs((x - 1.1) / 7.2); r = float(g.choice([.07, .11, .16, .23], p=[.32, .32, .24, .12])); fall = 1.0 + 1.6 * q ** 2.5 + 1.1 * (.5 + .5 * noise1(x * .9, 5)); L.append(dict(x=x, y=-LO + g.uniform(.02, .5), z=LEDGE + .28, r=r, L=.6 + g.uniform(.4, 1.0) * fall + 5 * r, seed=i, wob=.10, hang=g.uniform(.55, 1.0) * (.5 + fall) + 3.5 * r, neck=.12, k=r * .5, wide=1.2, dx=0, dy=-1))
    for e, a0 in ((u0 - .3, math.pi), (u1 + .2, 0)):
        for i in range(34): r = g.uniform(.08, .20); y = g.uniform(-LO, .4); L.append(dict(x=e, y=y, z=LEDGE + .25, r=r, L=g.uniform(1.5, 6.5), dx=math.cos(a0), dy=-.2, seed=300 + i + int(a0 * 50), wob=.12, hang=g.uniform(.4, 1) * 3.8, neck=.15, k=r * .5, wide=1.2))
    for i in range(116): r = g.uniform(.07, .16); x = g.uniform(u1 + .3, 21.0); L.append(dict(x=x, y=-.40 + .5 * (x > 14.9) + g.uniform(0, .4), z=21.65, r=r, L=g.uniform(1.2, 4.5), seed=500 + i, wob=.12, hang=g.uniform(.5, 1) * 3.4, neck=.15, k=r * .5, wide=1.2))
    for i in range(30): a = TAU * i / 30; r = g.uniform(.05, .12); L.append(dict(x=PIER[0] + .8 * math.cos(a), y=PIER[1] + .8 * math.sin(a), z=PIER[2] + .3, r=r, L=g.uniform(.6, 2.0), dx=math.cos(a), dy=math.sin(a), seed=600 + i, wob=.12, hang=g.uniform(.5, 1) * 1.6, neck=.2, k=r * .5, wide=1.2))
    for i in range(46): x = float(g.choice([g.uniform(u0 - .1, u0 + 1.0), g.uniform(u1 - 1.9, u1)], p=[.6, .4])); r = g.uniform(.08, .20); L.append(dict(x=x, y=-.12, z=g.uniform(20, 25.4), r=r, L=g.uniform(4, 11), seed=700 + i, wob=.14, neck=.4, k=r * .5))                      # 门两边墙上一道道
    V.pour(L); return V.mesh(.26), V


def crust():
    """檐上那丛蜡柱身上淌的：从一支支尖肩上出来，顺着竖沟往下，把一根根粘成一整丛；半腰凝出几道悬着的檐，下头挂坠子。"""
    V = Vat((-7.2, -1.9, LEDGE - .3), (10.0, 5.2, 58), .11); S = shrine.shafts(); g = rng(13)
    for i, (u, v, R, z1) in enumerate(S):
        X = shrine.stem(u, v, R, z1, 300 + i)
        for a, b in zip(X[:-1], X[1:]):
            c0, c1 = a.mean(0), b.mean(0); r0, r1 = (np.linalg.norm(q[:, :2] - q.mean(0)[:2], axis=1).max() for q in (a, b)); n = max(1, int((c1[2] - c0[2]) / 1.4))
            for j in range(n): t0, t1 = j / n, (j + 1) / n; m = c0 + (c1 - c0) * (t0 + t1) / 2; V.lathe(m[0], m[1], [(r0 + (r1 - r0) * t0, c0[2] + (c1[2] - c0[2]) * t0), (r0 + (r1 - r0) * t1, c0[2] + (c1[2] - c0[2]) * t1)])
    V.soften(.08); L = []
    for i, (u, v, R, z1) in enumerate(S):
        for j in range(int(7 + 9 * R)): z = z1 - R * g.uniform(3.2, 7.0) - (0 if g.random() < .5 else g.uniform(0, 12)); z = max(z, LEDGE + 2); q = u + (shrine.LEAN[0] - u) * .34 * (z - LEDGE) / 30, v + (shrine.LEAN[1] - v) * .34 * (z - LEDGE) / 30; a = FRONT + g.normal(0, .9); r = g.uniform(.10, .22); L.append(dict(x=q[0] + R * 1.05 * math.cos(a), y=q[1] + R * 1.05 * math.sin(a), z=z, r=r, L=g.uniform(4, 17), dx=math.cos(a), dy=math.sin(a), seed=i * 40 + j, wob=.10, neck=.40, k=r * .6, wide=1.2, hang=.6))
    V.pour(L); L = []
    for u, v, z, w in ((6.05, -.45, 34.6, 1.0), (4.4, .3, 38.5, .8), (-1.6, -.1, 39.4, .9), (-4.6, .1, 33.2, .7), (1.6, .1, 43.6, .9), (.2, -.2, 34.0, .7)):                                                                 # 半腰上凝着的几坨，像挂住的帽檐
        V.blobs([(u, v, z, w, w * .55, .3), (u, v, z + w * .6, w * .6, w * .6, .3)])
        for j in range(22): a = TAU * j / 22; r = g.uniform(.08, .17); L.append(dict(x=u + w * .85 * math.cos(a), y=v + w * .85 * math.sin(a), z=z + .1, r=r, L=g.uniform(1.2, 5.0), dx=math.cos(a), dy=math.sin(a), seed=2000 + j + int(z * 9), wob=.10, hang=g.uniform(.4, 1) * 2.4, neck=.15, k=r * .5, wide=1.2))
    V.pour(L); return V.mesh(.22, loose=1.2), None


def nook():
    """门洞里：拱顶下头挂着一排细长的，窗前垂着蜡帘。"""
    V = Vat((-3.9, 1.8, ZL - .1), (3.9, 5.0, 20.9), .07); V.box((-9, DEEP + .1, 0), (9, 9, 30)); V.box((-9, 0, 0), (9, 9, ZL)); g = rng(19); P = shrine.INN; P = P[P[:, 1] > 12]; L = []
    for i in range(80): j = int(g.integers(2, len(P) - 2)); r = g.uniform(.05, .13); u, z = P[j]; z = min(z, 20.4); L.append(dict(x=u * .97, y=DEEP + .05 - g.uniform(0, .1), z=z - .15, r=r, L=g.uniform(1.5, 9.5), seed=i, wob=.10, neck=.3, k=r * .5, hang=g.uniform(0, 1.0)))
    for q in (-1, 1): V.box((q * 1.86 - 1.45, DEEP - .42, ZL + .5), (q * 1.86 + 1.45, 9, ZL + .75))
    for i in range(30): r = g.uniform(.05, .11); L.append(dict(x=float(g.choice((-1, 1))) * (1.86 + g.uniform(-1.3, 1.3)), y=DEEP - .38, z=ZL + .85, r=r, L=g.uniform(.3, 1.1), seed=200 + i, wob=.15, hang=.4, k=r * .5))
    V.pour(L); return V.mesh(.30), None


# ---------- 小蜡烛 ----------
def taper(a, s):
    """一支粗 1 高 a 的小蜡烛：身子直，口沿塌了一点，肩上凝着几道，脚下一小圈。八条边，远看够圆。"""
    g = rng(int(a * 10) * 7 + s); n = 9; t = np.arange(n) * TAU / n; Z = np.array([-.2, .12, .5, a * .35, a * .62, a - 1.1, a - .35, a - .05, a + .02, a - .16]); R = np.array([1.75, 1.45, 1.10, 1.04, 1.0, 1.02, 1.08, .98, .70, .02]); run = np.cumsum(g.random(n) < .45) % 2; low = np.where(run > 0, g.uniform(.25, 1.0, n), 0) * (a - .6); X = []
    for z, r in zip(Z, R): e = r * (1 + .20 * (z > a - low) * (run > 0) * (z < a - .02) * (z > .3)); X.append(np.stack([e * np.cos(t), e * np.sin(t), np.full(n, z) + (.16 * np.sin(t + s) if z > a - .5 else 0)], -1))
    return k.grid(np.array(X)[:, np.r_[0:n, 0]])
SHAPES = [(a, s) for a in (3.0, 4.6, 6.6, 9.0, 12.0, 16.0) for s in range(3)]      # (高是粗的几倍, 第几种)


class Tub:
    """一堆网格，连同每个点有多暖（挨着火苗的地方）。"""
    def __init__(s): s.m, s.w = M(), []
    def put(s, m, xf=None, warm=0.0): s.w.append(np.broadcast_to(np.asarray(warm, np.float32), (m.n,)).copy()); s.m.put(m, xf); return s
    def done(s): s.m.warm = np.concatenate(s.w) if s.w else np.zeros(0, np.float32); return s.m


def fire(h, lean=0.0, n=7):
    """一朵火：下头圆、上头尖。连着一小截芯。"""
    t = np.linspace(0, 1, 8); R = h * .205 * np.sqrt(np.clip(t, 0, 1)) * (1 - t) ** .85 * 1.95; g = lathe(np.c_[np.maximum(R, 1e-4), t * h + h * .10], n, close=True); wick = tube([(0, 0, -h * .25), (h * .02, 0, h * .24)], [h * .035, h * .022], 4); return M().put(g, lambda V: V + np.c_[lean * V[:, 2] ** 2 / max(h, 1e-3), 0 * V[:, 2], 0 * V[:, 2]]), wick


class Lot:
    """攒一片小蜡烛：身子、芯、火，还有每朵火在哪。坐标都已经是世界的。"""
    KIT = {}
    def __init__(s): s.body, s.fire, s.wick, s.at = Tub(), M(), M(), []
    def light(s, o, h, big=1.0): f, w = fire(h, .10 * math.sin(o[0] * 9 + o[1] * 5)); s.fire.put(f, k.move(o)); s.wick.put(w, k.move(o)); s.at.append((*o, h * big))
    def small(s, o, r, h, seed, lit=True, lean=.03):
        """摆一支小的：挑一个长短差不多的样子，转个方向。"""
        x, y, z = o; g = rng(seed * 17 + 3); a = h / r; i = min(range(0, len(SHAPES), 3), key=lambda i: abs(math.log(SHAPES[i][0] / a))) + int(g.integers(0, 3)); V, T_ = s.KIT.setdefault(i, None) or s.KIT.__setitem__(i, (lambda m: (m.arrays()[0], m.arrays()[1]))(taper(*SHAPES[i]))) or s.KIT[i]; b = g.uniform(0, TAU); c, d = math.cos(b), math.sin(b); q = h / SHAPES[i][0]; V = np.c_[(V[:, 0] * c - V[:, 1] * d) * r, (V[:, 0] * d + V[:, 1] * c) * r, V[:, 2] * q]; e = g.normal(0, lean, 2); V[:, :2] += e * np.maximum(V[:, 2:], 0)
        s.body.put(M().add(V, T_), k.move((x, y, z)), (.95 if lit else .08) * np.exp(-np.maximum(h - V[:, 2], 0) / (r * 1.9 + .30)))
        if lit: s.light((x + e[0] * h, y + e[1] * h, z + h - r * .16), .30 * (r / .10) ** .5)
    def parts(s): o = Part('蜡', [(m, x) for m, x in ((s.body.done(), '烛'), (s.wick, '芯'), (s.fire, '火')) if m.n]); o.fires = np.array(s.at).reshape(-1, 4); return o


def tapers(side, tops, seed):
    """一边的小蜡烛：照图摆那几处，再往大蜡烛顶上、石座上补。tops：{哪一缸: 取高低的函数}。"""
    L = Lot(); g = rng(seed); left = side < 0; put = lambda u, v, z, r, h, i, lit=True: L.small(p.world(A(u, v, z), left), r, h, seed + i, lit)
    for i, (u, v, r, z0, z1) in enumerate(TALL + LOWC):                                                          # 大蜡烛顶上各插一两支
        for j in range(1 + (r > .5) + (r > .9)): e = r * .45 * (j > 0 or r > .5); a = g.uniform(0, TAU) + j * 2.4; q = (u + e * math.cos(a), v + e * math.sin(a)); s = np.clip(r * g.uniform(.15, .22), .075, .15); put(*q, tops['里'](*q) - .08, s, s * g.uniform(6.0, 13.0), 10 * i + j, g.random() < .85)
    u, v, z, R = CROWN
    for i in range(9): a = TAU * i / 9 + g.uniform(-.15, .15); e = R * (.66 if i else 0); q = (u + e * math.cos(a), v + e * math.sin(a)); put(*q, tops['里'](*q) - .05, .085, g.uniform(.9, 1.9), 400 + i, i % 3 != 2)
    for i, (u, v, r, z0, z1) in enumerate(HEAP + POOL):
        for j in range(int(r < .5 or g.random() < .5)): e = r * .3 * (r > .5); a = g.uniform(0, TAU) + j * 2.6; q = (u + e * math.cos(a), v + e * math.sin(a)); s = g.uniform(.08, .12); put(*q, tops['外'](*q) - .08, s, s * g.uniform(7, 15), 500 + 10 * i + j, g.random() < .8)
    for i, (u, v, r, h) in enumerate(((13.0, -7.9, .13, 2.3), (12.0, -8.3, .11, 1.7), (10.9, -8.2, .14, 2.6), (9.2, -7.9, .11, 1.8), (8.3, -8.4, .13, 2.2), (7.4, -8.3, .10, 1.3), (6.9, -6.2, .11, 1.6), (5.9, -7.0, .10, 1.2))): put(u, v, tops['外'](u, v) - .08, r, h, 800 + i, i % 4 != 3)                                                    # 外侧大蜡台上那几支高的
    for i in range(26):
        u, v = g.uniform(1.6, 8.3), g.uniform(-14.7, -9.4); z = tops['外'](u, v)
        if z > 2.2: r = g.uniform(.065, .10); put(u, v, z - .05, r, r * g.uniform(6, 14), 900 + i, g.random() < .6)
    for i in range(26):
        w = i % 2; u0, u1, v0, v1, z0 = INNER[w]; u, v = g.uniform(u0 + .3, u1 - .4), g.uniform(v0 + .25, v0 + 2.6); z = tops['里'](u, v)
        if z > z0 - .2: r = g.uniform(.065, .10); put(u, v, z - .05, r, r * g.uniform(6, 14), 1000 + i, g.random() < .6)
    for i in range(9): u = LEDGE_U[0] + .7 + 13.0 * (i + g.uniform(-.2, .2)) / 9; q = (u, -LO + .45); r = g.uniform(.10, .14); put(*q, tops['檐'](*q) - .06, r, g.uniform(1.0, 1.9), 1100 + i, i % 5 != 3)                                                              # 檐上那几支
    for i in range(5): a = TAU * i / 5 + .4; q = (PIER[0] + .48 * math.cos(a), PIER[1] + .48 * math.sin(a)); put(*q, tops['檐柱'](*q) - .05, .11, g.uniform(1.0, 2.1), 1200 + i, i != 3)                                                                    # 外侧柱头上那一把
    for i, (u, v, z, R) in enumerate(steps.small()[1]):                                                            # 高脚烛台上的
        for j in range(3 if R > .38 else 1): a = 2.1 * j + i; e = R * .5 * (j > 0); put(u + e * math.cos(a), v + e * math.sin(a), z - .03, .075, g.uniform(.6, 1.1) * (1 if j else 1.25), 1300 + 10 * i + j)
    for i, (u, v, h) in enumerate(((-.95, -1.6, .85), (-.45, -1.6, .55), (-1.35, -1.65, .5))): put(u, v, ZL + 1.86 * 1.12 - .02, .08, h, 1400 + i, i != 2)                                      # 供台上的
    for i in range(8): u, v = g.uniform(.6, 7.8), VF + g.uniform(-1.5, .6) if i % 2 else -9.8 + g.uniform(-1, .5); q = tops['外'](u, v); r = g.uniform(.065, .10); q < 1.0 and put(u, v, max(q, 0) - .03, r, r * g.uniform(5, 11), 1500 + i, g.random() < .55)
    for i in range(7): u, v = g.uniform(-14.6, -5.9), -13.0 + g.uniform(-.9, .3); q = tops['里'](u, v); r = g.uniform(.065, .10); q < 1.0 and put(u, v, max(q, 0) - .03, r, r * g.uniform(5, 11), 1600 + i, g.random() < .55)
    return L


def votives(L):
    """尽头墙脚下一圈小烛台，正中小座上一支粗的。"""
    g = rng(77); st = M()
    for i, a in enumerate(np.linspace(-1.02, 1.02, 27)):
        if abs(a) < .03: continue
        R = p.RW - 1.5 - g.uniform(0, 1.3); h = float(g.choice([.7, 1.1, 1.6])); o = A(R * math.sin(a), p.YC + R * math.cos(a), 0); st.put(shrine.stand(h, .16), k.move(o)); L.small(o + [0, 0, h - .03], .085, g.uniform(.6, 1.3), 3000 + i, g.random() < .7)
    return st


def _run(n): m, V = globals()[n](); return m, None if V is None else (V.S[::1], V.lo, V.h, V.n)


def _top(q):
    """缸里 (u, v) 处最上面有多高。"""
    S, lo, h, n = q
    def f(u, v, z1=None): i, j = (int(np.clip(round((w - lo[a]) / h), 0, n[a] - 1)) for a, w in ((0, u), (1, v))); c = S[:, j, i]; m = len(c) if z1 is None else int((z1 - lo[2]) / h); t = np.flatnonzero(c[:m] < 0); return float(lo[2] + h * t[-1]) if len(t) else 0.0
    return f


def parts():
    """六缸各倒各的，同时跑。"""
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: got = dict(zip(('inner', 'outer', 'eave', 'crust', 'nook'), pool.map(_run, ('inner', 'outer', 'eave', 'crust', 'nook'), 1)))
    tops = {'里': _top(got['inner'][1]), '外': _top(got['outer'][1]), '檐': _top(got['eave'][1])}; tops['檐柱'] = lambda u, v: tops['檐'](u, v, PIER[2] + 1.2); L, R = tapers(-1, tops, 5000), tapers(1, tops, 9000); L_ = Lot(); st = votives(L_)
    for a, u0, u1, d in (('eave', 8.2, 10.6, .55), ('outer', 8.0, 13.0, .30)): m = got[a][0]; V, _, _, C = m.arrays(); m.C = [C * (1 - d * ss(u0, u1, V[:, 0]))]                  # 越往外越沉在暗处
    P = {n: shrine.pair('蜡', (got[a][0], '蜡')) for n, a in (('蜡_里', 'inner'), ('蜡_外', 'outer'), ('蜡_檐', 'eave'), ('蜡_塔', 'crust'), ('蜡_门洞', 'nook'))}; return {**P, '烛_左': L.parts(), '烛_右': R.parts(), '墙脚烛': L_.parts(), '墙脚烛台': Part('小件', [(st, '墙石')])}


if __name__ == '__main__':
    import time
    t = time.time()
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
    print(round(time.time() - t, 1), 's')
