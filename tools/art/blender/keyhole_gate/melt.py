"""蜡：等在门前的人点的大蜡烛，烧化了把门和台阶一起封住。
门两边是两堆高高矮矮的大蜡烛，烧塌了口沿，蜡一层层淌到台面上；台阶两旁是一片高矮错落的烛；门拱和柱头上积着蜡，挂成一排排蜡坠；
两股蜡从门脚淌下台阶，和地上那滩连成一片。人走的那条线上不放蜡，只在两头各堆一道，把路封住。
每一堆是一缸（flow.Vat）：先摆石头和烛身，再一波波往外倒，先倒的长、薄，后倒的短、厚。右边做一份，左边镜像；小蜡烛左右各摆各的。"""
import math, numpy as np
import plan as p, kit as k, court
from flow import Vat, TAU
from forms import Part, both, UP, arch, shift, resample
from kit import M, A, unit, rng, ss, curve, noise1, tube, lathe
from plan import ZL, ZP, YW, YD, DW, DZS, DZT, on
FRONT = -math.pi / 2                                       # 朝镜头


def noise2(x, y, seed=0):
    """二维平滑噪声，-1..1。"""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0] * 2 - 1
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


# ---------- 大蜡烛 ----------
def drown(V, C, g, seed, face=FRONT, floor=ZL, big=1.0, thin=1.0):
    """给一堆大蜡烛倒蜡，从高的往矮的倒。C：[(x, y, 半径, 底, 顶)...]。先是漫到脚下的旧蜡，再是一道道粗的，最后口沿上新淌出来的细的。"""
    C = sorted(C, key=lambda a: -a[4]); old, new, wet = [], [], []
    for i, (x, y, r, z0, z1) in enumerate(C):
        h = z1 - max(z0, floor); w = r ** .5
        old += V.lip(x, y, z1, r, int(8 + 12 * r), seed + i, (.7 * h, 1.7 * h), (.085 * w, .15 * w), face, TAU * .92, wob=.30, hang=.7, wide=2.0, neck=.28, k=.06 * w)
        new += V.lip(x, y, z1, r, int(4 + 7 * r), seed + 200 + i, (.9 * r, .75 * h), (.12 * w, .21 * w), face, TAU * .70, wob=.22, hang=.8, wide=1.8, flat=.74, neck=.44, k=.055 * w)
        wet += V.lip(x, y, z1, r, int(7 + 10 * r), seed + 400 + i, (.4 * r, 2.4 * r), (.05 * w, .085 * w), face, TAU * .80, wob=.18, hang=.5, k=.022)
    for a, q in ((old, 1), (new, big), (wet, thin)): V.pour([{**s, 'r': s['r'] * q} for s in a])


# 门两边的两堆：x、y、半径、底、顶。最高的一支靠着墙垛，一支比一支矮地往前排；靠门的一堆贴着大柱
PILE = [(11.45, 20.9, .50, ZL, 19.2), (11.98, 20.35, .62, ZL, 16.4), (11.00, 20.3, .54, ZL, 14.4), (12.78, 20.5, .42, ZL, 14.6), (12.10, 19.5, .64, ZL, 12.2), (11.15, 19.4, .48, ZL, 11.0), (13.0, 19.75, .44, ZL, 10.2), (13.75, 20.7, .36, ZL, 12.4), (11.95, 18.65, .56, ZL, 9.3), (10.42, 18.9, .42, ZL, 9.6), (11.05, 17.9, .60, ZL, 7.5), (9.85, 17.95, .48, ZL, 7.9), (12.75, 18.0, .46, ZL, 6.8), (10.2, 17.0, .38, ZL, 5.8),
        (8.58, 20.05, .33, ZL, 17.2), (8.74, 19.7, .50, ZL, 15.2), (8.36, 19.25, .60, ZL, 13.2), (9.08, 18.95, .54, ZL, 11.7), (8.36, 18.3, .72, ZL, 10.2), (9.18, 17.85, .50, ZL, 8.3), (7.62, 18.65, .40, ZL, 8.7), (8.25, 17.2, .60, ZL - .3, 7.1), (7.45, 17.7, .34, ZL - .3, 6.2), (9.1, 16.7, .40, ZL, 5.6)]
LIT = (0, 3, 5, 8, 10, 13, 14, 17, 20, 21, 23)                # 哪几支顶上还点着


def pile():
    """门两边的两堆。返回 (蜡, [(火的位置, 多高)...])。"""
    V = Vat((6.7, 15.5, 3.5), (14.4, 22.4, 20.2), .035); V.box((0, 10, 0), (20, 26, ZL)); V.box((0, p.YP, 0), (11.05, 26, ZP)); V.lathe(p.COL_X, p.COL_Y, [(1.6, ZP), (1.45, ZP + 1.6), (p.COL_R, ZP + 2.1), (p.COL_R, 21)]); V.box((9.95, 21.5, ZP), (11.15, 23, 21)); V.box((11.1, 22.0, ZL), (14.5, 23.5, 21)); g = rng(5)
    for i, (x, y, r, z0, z1) in enumerate(PILE): V.candle(x, y, z0, r, z1 - z0, 10 + i, cap=.48, taper=.24, dish=.34, q=.16, foot=.22, lean=tuple(g.normal(0, .10, 2)), rough=.05, sag=.30)
    drown(V, PILE, g, 100); return V.mesh(.34), [(PILE[i][0], PILE[i][1], PILE[i][4] - .10, .42 + .36 * PILE[i][2]) for i in LIT]


# ---------- 小蜡烛：先做一套样子，再一支支摆 ----------
SHAPES = [(a, s) for a in (2.4, 3.4, 4.8, 6.6, 9.0, 12.0) for s in range(3)]      # (高是粗的几倍, 第几种)


def taper(a, s):
    """一支粗 1 高 a 的小蜡烛：身子直，口沿烧塌了一边，挂着几道，脚下一小圈。"""
    g = rng(int(a * 10) * 7 + s); V = Vat((-2.1, -2.1, -.4), (2.1, 2.1, a + .7), .085); V.box((-9, -9, -9), (9, 9, 0)); V.candle(0, 0, -.2, 1.0, a + .2, 40 + s, cap=.24, taper=.05, dish=.30, q=.1, foot=.10, rough=.02, sag=(.18, .34, .5)[s]); n = (5, 8, 11)[s]
    V.pour(V.lip(0, 0, a, 1.0, n, 60 + s, (.5, a * (.55, .9, 1.25)[s]), (.15, .26), None, TAU, wob=.12, wide=1.7, neck=.40, k=.08, flat=.7)); V.pour(V.lip(0, 0, a, 1.0, n, 80 + s, (.3, a * .35), (.10, .15), None, TAU, wob=.10, k=.05)); m = V.mesh(.30 if a < 6 else .22); return m.arrays()[0], m.arrays()[2]


class Tub:
    """一堆网格，连同每个点有多暖（挨着火苗的地方）。"""
    def __init__(s): s.m, s.w = M(), []
    def put(s, m, xf=None, warm=0.0): s.w.append(np.broadcast_to(np.asarray(warm, np.float32), (m.n,)).copy()); s.m.put(m, xf); return s
    def done(s): s.m.warm = np.concatenate(s.w) if s.w else np.zeros(0, np.float32); return s.m


def fire(h, lean=0.0, n=9):
    """一朵火：下头圆、上头尖。连着一小截芯。"""
    t = np.linspace(0, 1, 11); R = h * .205 * np.sqrt(np.clip(t, 0, 1)) * (1 - t) ** .85 * 1.95; g = lathe(np.c_[np.maximum(R, 1e-4), t * h + h * .10], n, close=True); wick = tube([(0, 0, -h * .25), (.0, 0, h * .06), (h * .02, 0, h * .24)], [h * .035, h * .03, h * .022], 5); xf = lambda V: V + np.c_[lean * V[:, 2] ** 2 / max(h, 1e-3), 0 * V[:, 2], 0 * V[:, 2]]; return M().put(g, xf), wick


class Lot:
    """攒一片蜡烛：大块的蜡、小烛的身子、芯、火，还有每朵火在哪。"""
    KIT = {}
    def __init__(s): s.wax, s.body, s.fire, s.wick, s.at = Tub(), Tub(), M(), M(), []
    def light(s, o, h, big=1.0): f, w = fire(h, .10 * math.sin(o[0] * 9 + o[1] * 5)); s.fire.put(f, k.move(o)); s.wick.put(w, k.move(o)); s.at.append((*o, h * big))
    def small(s, x, y, z, r, h, seed, lit=True, lean=.03):
        """摆一支小的：挑一个长短差不多的样子，转个方向。"""
        g = rng(seed * 17 + 3); a = h / r; i = min(range(0, len(SHAPES), 3), key=lambda i: abs(math.log(SHAPES[i][0] / a))) + int(g.integers(0, 3)); V, T = s.KIT.setdefault(i, None) or s.KIT.__setitem__(i, taper(*SHAPES[i])) or s.KIT[i]; b = g.uniform(0, TAU); c, d = math.cos(b), math.sin(b); q = h / SHAPES[i][0]; V = np.c_[(V[:, 0] * c - V[:, 1] * d) * r, (V[:, 0] * d + V[:, 1] * c) * r, V[:, 2] * q]; e = g.normal(0, lean, 2); V[:, :2] += e * np.maximum(V[:, 2:], 0)
        s.body.put(M().add(V, T), k.move((x, y, z)), (.95 if lit else .08) * np.exp(-np.maximum(h - V[:, 2], 0) / (r * 1.9 + .20)))
        if lit: s.light((x + e[0] * h, y + e[1] * h, z + h - r * .16), .245 * (r / .14) ** .45)
    def parts(s, name, sym=True):
        q = [(s.wax.done(), '蜡'), (s.body.done(), '烛'), (s.wick, '芯'), (s.fire, '火')]; q = [(m, x) for m, x in q if m.n]; o = both('蜡', *q) if sym else Part('蜡', q); o.fires = np.array(s.at + ([(-x, *b) for x, *b in s.at] if sym else [])); return o


# ---------- 台阶两旁：墙脚的大蜡烛、一层层台座、地上那滩 ----------
BLOCKS = [(14.75, 6.35, 1.00, 2.80), (13.10, 6.15, .90, 2.66), (16.6, 6.6, .95, 2.35), (13.80, 7.15, .72, 5.75), (14.75, 7.45, .62, 5.05), (12.75, 7.25, .54, 4.85), (15.75, 7.3, .60, 4.1), (12.35, 8.35, .58, 6.10), (11.80, 7.20, .68, 2.95), (11.22, 7.9, .48, 2.35), (10.52, 8.5, .44, 1.70), (9.98, 9.25, .40, 1.92), (13.3, 9.0, .72, 4.95)]          # x、y、半径、顶。照概念图量的


STUB = [(9.70 + .05 * (i % 2), 9.4 + .82 * i + .34, .40 - .02 * (i % 3), 2 * p.STEP * (i + 1) + (.62, .95, .55, .80, .50, .70)[i]) for i in range(6)]         # 台座挨着台阶的那一头，各蹲一支烧得只剩半截的，把石头的断面盖住


def cover(X, Y):
    """台座上盖着的蜡面有多高：照着石头的高低垫平、抹圆。返回 (蜡面, 石头面)。"""
    from scipy.ndimage import gaussian_filter, maximum_filter
    d = X[0, 1] - X[0, 0]; raw = heights(X, Y); g = lambda a, w: gaussian_filter(a, w / d, mode='nearest'); Z = np.maximum(g(maximum_filter(raw, max(1, int(.20 / d))), .09), g(raw, .30) * .97) + .035 + .035 * noise2(X * 1.3, Y * 1.3, 7); q = ss(p.W1 - .02, p.W1 + .06, X) * ss(5.9, 7.2, Y + .5 * noise1(X * .7, 3)); return np.where(q > .02, Z * q + (raw - .25) * (1 - q), raw - .3), raw
def heights(X, Y): return np.array([[court.height(a, b) for a in X[0]] for b in Y[:, 0]])


def bank():
    """右边那一片。返回 (蜡, 缸)：小蜡烛照缸里的高低落脚。"""
    V = Vat((8.0, 3.6, -.12), (17.9, 15.9, 6.7), .034); g = rng(63); V.ground(heights); V.soften(.03); x, y = (V.lo[i] + V.h * np.arange(V.n[i]) for i in (0, 1)); Z, raw = cover(*np.meshgrid(x, y)); gy, gx = np.gradient(Z, V.h); f = 1 / np.sqrt(1 + gx ** 2 + gy ** 2); V.slab(lambda X, Y, z: (z - Z[None]) * f[None], V.lo, V.lo + V.h * V.n, .04)
    for i, (x, y, r, z) in enumerate(BLOCKS): V.candle(x, y, -.1, r, z + .1, 60 + i, cap=.46 + .10 * (i % 3) if i != 8 else .34, taper=.17, dish=.32, q=.10, foot=.12, lean=tuple(g.normal(0, .06, 2)), rough=.045, sag=.26)
    for i, (x, y, r, z) in enumerate(STUB): V.candle(x, y, max(z - 1.6, -.1), r, min(1.6, z + .1), 90 + i, cap=.52, taper=.22, dish=.30, q=.12, foot=.18, rough=.05, sag=.24)
    drown(V, [(x, y, r, 0, z) for x, y, r, z in BLOCKS], g, 700, floor=0); drown(V, [(x, y, r, max(z - 1.6, 0), z) for x, y, r, z in STUB], g, 820, FRONT - .5, floor=0); L = []
    for j, (x0, x1, y0, z) in enumerate(court.tiers()):                                                     # 台座一层层的沿：朝前的、朝台阶的，都挂一排
        for i in range(int((x1 - x0) * 7)): x, w = g.uniform(x0, x1), g.uniform(.04, .095); L.append(dict(x=x, y=y0 + g.uniform(.04, .30), z=max(z, V.top(x, y0 + .1)) + w * .3, r=w, L=g.uniform(.25, .5) + 1.1 * g.random() ** 2, bx=g.normal(0, .3), seed=1000 + 90 * j + i, wob=.22, wide=1.25, hang=.35, flat=.74, neck=.32, k=w * .55))
        if x0 == p.W1:
            for i in range(9): y, w = y0 + g.uniform(.05, .95), g.uniform(.04, .09); L.append(dict(x=x0 + g.uniform(.05, .25), y=y, z=max(z, V.top(x0 + .1, y)) + w * .3, r=w, L=g.uniform(.2, .45) + .9 * g.random() ** 2, dx=-1, dy=-.2, seed=4000 + 20 * j + i, wob=.2, wide=1.25, hang=.35, flat=.74, neck=.32, k=w * .55))
    for i in range(46):                                                                                 # 漫到地上的，前沿离人还有五米
        x = p.W1 + .1 + 7.8 * (i + g.random()) / 46; y = 7.4 - 1.3 * ss(9.5, 13, x) + g.uniform(-.2, .7); w = g.uniform(.10, .22); a = FRONT + g.normal(0, .5) - .5 * (x < 10.4); L.append(dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=g.uniform(.6, 2.1), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a), by=.2, seed=i + 300, wob=.55, wide=1.7, flat=.55, k=w * .6))
    V.pour(L); V.blobs([(8.3 + 8.6 * g.random(), 4.9 + .9 * g.random(), .01, g.uniform(.05, .13), g.uniform(.02, .05), .02) for _ in range(26)]); return V.mesh(.34), V                      # 最后是溅开的蜡点


HAND = [(22, 440, 22), (10, 497, 30), (35, 505, 18), (53, 525, 17), (163, 400, 12), (165, 457, 11), (130, 523, 17), (133, 570, 16), (178, 478, 14), (205, 485, 8), (228, 525, 10), (260, 512, 12), (210, 563, 16), (218, 590, 10), (243, 578, 30), (272, 572, 24), (305, 558, 28), (338, 556, 22), (340, 537, 14), (382, 527, 18), (376, 549, 10), (424, 513, 10), (439, 505, 9), (446, 518, 8), (368, 580, 8), (328, 602, 8), (295, 622, 22), (356, 566, 12), (398, 541, 13), (410, 527, 11), (320, 585, 14), (288, 545, 13), (250, 543, 14), (362, 540, 12), (318, 540, 10)]      # 概念图左边的小蜡烛：烛口在图上哪里、多宽（像素）
FLOOR = [(13.05, 4.72, .19, .95), (12.70, 4.52, .17, .30), (11.45, 5.30, .17, .82), (11.12, 5.52, .12, .40), (9.05, 6.25, .20, .38), (8.35, 5.95, .13, .22), (14.15, 4.85, .15, .58), (15.45, 5.0, .20, .85), (10.35, 6.55, .15, .78), (9.72, 6.95, .19, .52), (12.15, 4.95, .10, .24), (10.0, 6.05, .11, .30), (16.4, 5.1, .16, .5)]          # 立在地上的几支：x、y、粗、高
ONTOP = [(14.6, 6.1, .20, .34), (13.1, 5.95, .17, .38), (15.2, 6.5, .13, .5), (12.75, 7.2, .15, .65), (14.85, 7.3, .17, .55), (12.3, 8.3, .20, .95), (11.8, 7.2, .14, .42), (12.05, 7.4, .10, .7), (11.2, 7.85, .13, .36), (13.4, 8.9, .16, .7), (13.2, 9.25, .11, .45), (15.7, 7.1, .16, .6), (13.85, 7.1, .19, .55)]       # 插在大蜡烛顶上的


def tapers(V, side, seed):
    """一边的小蜡烛：先照图摆那几十支，再往空处补。返回 Lot（世界坐标，side 已经带进去）。"""
    L = Lot(); g = rng(seed); used = [(x, y, r * 1.02) for x, y, r, _ in BLOCKS + STUB]; free = lambda x, y, r, e=.05: all(math.hypot(x - a, y - b) > r + c + e for a, b, c in used)
    for i, (u, v, w) in enumerate(HAND):
        best = None
        for y in np.arange(5.6, 15.6, .1):
            q = on(u, v, y=y); x, r = -q[0], w / 2 * p.depth(q) / p.F
            if x < p.W1 + r * .9 or x > 17.2 or not free(x, y, r, .0): continue
            z = V.top(x, y); h = q[2] - z; c = abs(math.log(max(h, .05) / (.85 + r * 2.2)))
            if h > .25 and (best is None or c < best[0]): best = (c, x, y, z, r, h)
        if best is None or best[0] > 1.4 or best[5] > best[4] * 11: continue
        _, x, y, z, r, h = best; j = g.normal(0, .06, 2) * (side < 0); used.append((x, y, r)); L.small(side * (x + j[0]), y + j[1], z - .06, r, h + .06, seed + i, g.random() < .80)
    for i, (x, y, r, h) in enumerate(FLOOR): j = g.normal(0, .10, 2); used.append((x, y, r)); L.small(side * (x + j[0]), y + j[1], V.top(x + j[0], y + j[1]) - .02, r, h * g.uniform(.85, 1.15), seed + 60 + i, i % 5 != 3)
    for i, (x, y, r, h) in enumerate(ONTOP): j = g.normal(0, .05, 2); L.small(side * (x + j[0]), y + j[1], V.top(x + j[0], y + j[1]) - .08, r, (h + .08) * g.uniform(.8, 1.2), seed + 80 + i, i % 6 != 4)
    for i in range(900):
        x, y = g.uniform(p.W1 + .15, 14.6), g.uniform(6.0, 15.7); r = float(g.choice([.07, .09, .12, .16, .21], p=[.2, .28, .27, .17, .08]))
        if x < p.W1 + r + .05 or y < 6.4 + .9 * ss(12.5, 9.5, x) or not free(x, y, r, .07) or len(used) > 140: continue
        crowd = .5 + .5 * noise2(x * .8, y * .8, 9)
        if g.random() > .35 + .65 * crowd: continue
        h = r * g.uniform(2.6, 9.5) * (.7 + .6 * crowd); used.append((x, y, r)); L.small(side * x, y, V.top(x, y) - .05, r, h + .05, seed + 100 + i, g.random() < .55)
    return L


# ---------- 人走的线两头 ----------
ENDS = [(11.85, .25, .58, 3.10), (12.95, 1.28, .78, 4.45), (11.45, 1.10, .35, 1.30), (12.35, 2.10, .44, 2.15), (11.30, -.58, .33, .92), (12.35, -.90, .52, 1.85), (13.25, -.12, .66, 3.60), (14.00, 2.45, .84, 3.85), (13.20, 2.80, .50, 2.75), (14.10, 3.92, .62, 2.50), (13.46, 3.74, .32, 1.05), (15.00, 3.75, .70, 2.95)]     # x、y、半径、顶。从墙脚那堆一直排到近处的大柱脚下，横在人走的线上：走到这儿就过不去了。里边的沿跟着正中那个镜头的边斜着让开，站在正中看不见
ENDFOOT = [(11.06, .34, .15, .62), (10.94, -.12, .10, .28), (11.58, 1.74, .13, .46), (11.92, 2.62, .17, .80), (11.42, 2.02, .08, .20), (12.55, 3.10, .14, .42), (12.92, 3.62, .19, .74), (11.10, .74, .08, .24), (12.42, 3.55, .09, .22)]          # 脚边的小蜡烛：x、y、粗、高
ENDTOP = [(11.72, .12, .17, .52), (12.02, .42, .12, .34), (12.82, 1.10, .20, .62), (13.12, 1.46, .14, .95), (11.45, 1.08, .13, .44), (12.29, 2.02, .17, .50), (13.18, -.20, .19, .58), (13.82, 2.30, .20, .72), (13.18, 2.74, .15, .40), (14.04, 3.84, .18, .55), (11.32, -.56, .13, .36), (12.33, -.90, .16, .48)]                    # 插在大蜡烛顶上的


def ends():
    """人走的线两头各堆一道：和墙脚那堆是一回事，等在门前的人一路点到了柱子底下。返回 (蜡, 左边的小蜡烛, 右边的小蜡烛)。"""
    V = Vat((9.9, -2.1, -.12), (15.7, 5.4, 5.5), .027); V.box((5, -9, -1), (20, 12, 0)); V.box((14.02, -1.95, 0), (17, -.25, 6)); g = rng(88)
    for i, (x, y, r, z) in enumerate(ENDS): V.candle(x, y, -.1, r, z + .1, 1200 + i, cap=.44 + .09 * (i % 3), taper=.18, dish=.32, q=.10, foot=.16, lean=tuple(g.normal(0, .06, 2)), rough=.045, sag=.26)
    drown(V, [(x, y, r, 0, z) for x, y, r, z in ENDS], g, 1700, FRONT - .55, floor=0); V.pour([q for i, (x, y, r, z) in enumerate(ENDS) for q in V.lip(x, y, z, r, int(10 + 16 * r), 1760 + i, (.4 * r, .62 * z), (.030, .056), FRONT - .55, TAU * .80, wob=.20, hang=.4, k=.014, neck=.32, wide=1.3)]); L = []      # 离镜头最近，再淌一遍细的
    for i in range(30): x, y, r, _ = ENDS[int(g.choice([0, 2, 3, 4, 8, 10], p=[.26, .22, .20, .14, .10, .08]))]; a = FRONT - .75 + g.normal(0, .62); x, y, w = x + r * .9 * math.cos(a), y + r * .9 * math.sin(a), g.uniform(.08, .17); L.append(dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=g.uniform(.25, .80) * float(np.clip((x - 10.45) / .8, .1, 1)), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a), by=math.sin(a), seed=i + 1900, wob=.5, wide=1.7, flat=.5, k=w * .6))      # 漫到地上的，往殿心淌
    V.pour(L); V.blobs([(10.5 + 1.0 * g.random(), g.uniform(-.7, 1.6), .01, g.uniform(.04, .10), g.uniform(.015, .03), .02) for _ in range(12)]); o = []
    for side, sd in ((-1, 2600), (1, 3600)):
        L = Lot(); g = rng(sd)
        for j, (T, e, sink) in enumerate(((ENDFOOT, .05, .02), (ENDTOP, .04, .08))):
            for i, (x, y, r, h) in enumerate(T): q = g.normal(0, e, 2); x, y = x + q[0], y + q[1]; at = V.top if j else V.foot; z = at(x, y); lo = min(at(x + r * math.cos(b), y + r * math.sin(b)) for b in np.linspace(0, TAU, 9)[:-1]); L.small(side * x, y, max(lo, z - .45) - sink, r, h * g.uniform(.85, 1.2) + z - max(lo, z - .45) + sink, sd + 40 * j + i, (i + j) % 5 != 3)              # 脚底落在一圈里最低的地方，不悬半边
        o.append(L)
    return V.mesh(.34, loose=9), *(L.parts('', False) for L in o)


# ---------- 淌下台阶的 ----------
CREST = [(5.2, 22.5), (5.3, 20.9), (5.5, 19.5), (5.9, 17.8), (6.35, 16.2), (6.9, 14.8), (7.5, 13.4), (8.1, 12.0), (8.75, 10.6), (9.4, 8.8)]          # 斜着淌下台阶走的路 (x, y)：从门脚那堆蜡底下出来
SILL = [(7.25, 22.55, .56, 2.2), (6.45, 22.85, .46, 1.35), (7.05, 21.75, .48, 1.15), (5.75, 22.95, .38, .80), (6.3, 21.95, .36, .62), (5.15, 22.75, .30, .42), (7.5, 21.05, .40, .85)]       # 门脚墙根的几支：x、y、半径、高


# 淌下台阶的几股：[(从路中间偏多少, 半宽, 多厚, 左右摆多少, 摆一个来回走几米, 错开, 从哪起, 到哪止)]，起止是路走了几成
STREAM = [(-.20, .32, .22, .46, 7.5, .3, 0, 1.0), (.50, .20, .17, .42, 5.6, 2.1, 0, .95), (-.85, .17, .14, .40, 6.6, 4.0, .07, .98), (.10, .13, .20, .72, 8.3, 1.2, .12, 1.0), (1.05, .10, .10, .34, 4.4, .8, .16, .80), (-1.30, .11, .10, .32, 5.2, 3.0, .26, .90)]
STRAY = [(.34, .70, 1.5), (.44, -.95, 1.7), (.54, 1.05, 1.8), (.63, -.90, 1.8), (.74, .95, 1.5), (.84, -1.05, 1.4), (.90, 1.15, 1.2)]             # 半路上岔出去的几条舌头：在路的几成处、往哪边、淌多远。短而宽，长了像线头


def brook():
    """台阶上那几股蜡，看成一片高低：返回 [(折线 (x, y), 每点半宽, 每点多厚)...]。"""
    C = curve(np.array(CREST), 160); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; T = unit(np.gradient(C, axis=0)); N = np.c_[T[:, 1], -T[:, 0]]; u = q / q[-1]; o = []
    for i, (off, w, t, amp, wave, ph, a, b) in enumerate(STREAM):
        m = (u >= a) & (u <= b); P = C + N * ((off * (1 + .35 * u) + amp * np.sin(q / wave * TAU + ph)) * (.12 + .88 * ss(.02, .34, u)) + .07 * noise1(q * 1.3, 40 + i))[:, None]; v = (u - a) / (b - a); W = w * (1 + .28 * noise1(q * .9, 50 + i) + .16 * noise1(q * 2.3, 56 + i)) * (.85 + .45 * u) * np.interp(v, [0, .05, .90, 1], [.7, 1, 1, .35]); D = t * (.75 + .55 * u) * (1 + .30 * noise1(q * .7, 60 + i)) * np.interp(v, [0, .04, .97, 1], [.5, 1, 1, .45]); o.append((P[m], W[m], D[m]))
    for i, (at, side, L) in enumerate(STRAY):
        j = int(at * 159); n = 40; s = np.linspace(0, 1, n); d = unit(T[j] * .8 + N[j] * side); P = C[j] + N[j] * side * .30 + d * (L * s)[:, None] + A(0, -1) * (L * .30 * s ** 2)[:, None] + N[j] * (.10 * np.sin(s * 5 + i))[:, None]; o.append((P, .185 * (1 + .30 * noise1(s * L * 2.2, 70 + i)) * np.interp(s, [0, .55, .85, 1], [1.1, .8, 1.35, .9]), .120 * np.interp(s, [0, .55, .85, 1], [1, .7, 1, .8])))
    return o


def veil(X, Y):
    """每处的蜡面多高（世界高度）、有几成是蜡。薄的地方跟着台阶一级级走，厚的地方把棱角填平，成一道斜着淌的长坡。"""
    from scipy.ndimage import gaussian_filter, maximum_filter
    from scipy.spatial import cKDTree
    d = X[0, 1] - X[0, 0]; raw = heights(X, Y); top = maximum_filter(raw, size=(max(1, int(2 * p.T1 * 1.02 / d)), 1)); top = np.minimum(top, raw + p.STEP); ramp = gaussian_filter(top, (.20 / d, .05 / d), mode='nearest'); near = gaussian_filter(maximum_filter(raw, max(1, int(.07 / d))), .045 / d, mode='nearest'); T = np.full(X.shape, -1.0); G = np.zeros(X.shape); XY = np.c_[X.ravel(), Y.ravel()]
    for i, (P, W, D) in enumerate(brook()):
        Q = k.resample(np.c_[P, W, D], .03, False); r, j = cKDTree(Q[:, :2]).query(XY, distance_upper_bound=1.6); ok = np.isfinite(r); r, j = r[ok], j[ok]; t = unit(np.gradient(Q[:, :2], axis=0))[j]; e = XY[ok] - Q[j, :2]; side = np.sign(t[:, 0] * e[:, 1] - t[:, 1] * e[:, 0]) * r; s = j * .03; w = Q[j, 2] * (1 + .16 * noise1(s * 2.6 + side * 1.2, 80 + i)); v = side / w; h = Q[j, 3] * (np.maximum(1 - np.abs(v) ** 2.2, -3)); m = np.abs(v) < 1
        h = h + m * Q[j, 3] * (1 - np.abs(v) ** 3) * (.26 * noise1(side * 11 + .9 * noise1(s * 1.1, 90 + i), 91 + i) + .16 * noise1(side * 24 + s * .5, 95 + i))                       # 顺着淌的方向一绺一绺的
        f = np.full(X.size, -1.0); f[ok] = h; f = f.reshape(X.shape); q = np.maximum(.10 - np.abs(T - f), 0); T = np.maximum(T, f) + q * q / .40
    full = ss(.035, .150, T); soft = near + np.maximum(T, 0) * .55 + .012; Z = soft * (1 - full) + (ramp + np.maximum(T, 0) * .85) * full; return np.where(T > 0, Z, raw - .06 + np.maximum(T, -.6) * .5), T


def stairs():
    """从门脚漫出来，顺着台阶斜着淌到地上：几股粗的你压我、我压你，厚的地方把一级级的棱都填平了，薄的边上还看得见台阶；半路岔出几股细的；
    淌过棱的边上挂几滴。门脚两边的几支大蜡烛也在这一缸里。"""
    V = Vat((1.4, 6.6, -.12), (11.4, 23.42, 8.2), .034); V.ground(heights); V.soften(.03); V.box((0, YD, 0), (12, 26, 12)); g = rng(77); x, y = (V.lo[i] + V.h * np.arange(V.n[i]) for i in (0, 1)); Z, T = veil(*np.meshgrid(x, y)); gy, gx = np.gradient(Z, V.h); f = 1 / np.sqrt(1 + np.minimum(gx ** 2 + gy ** 2, 9)); V.slab(lambda X, Y, z: (z - Z[None]) * f[None], V.lo, V.lo + V.h * V.n, .03)
    for i, (x_, y_, r, h) in enumerate(SILL): V.candle(x_, y_, ZP - .1, r, h + .1, 950 + i, cap=.46, taper=.24, dish=.34, q=.10, foot=.30, rough=.05, sag=.30)
    drown(V, [(x_, y_, r, ZP, ZP + h) for x_, y_, r, h in SILL], g, 960, FRONT - .5, ZP); L = []; run = lambda x, y, w, l, sd, **kw: L.append({**dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=l, seed=sd, wob=.30, wide=1.25, flat=.62, hang=.25, neck=.25, k=w * .6), **kw}); at = lambda a, b: float(T[int((b - V.lo[1]) / V.h), int((a - V.lo[0]) / V.h)])
    for j, (yy, z) in enumerate([(p.Y2 + i * p.T2, ZL + (i + 1) * p.STEP) for i in range(p.N2)] + [(p.Y1 + i * p.T1, (i + 1) * p.STEP) for i in range(p.N1)]):                    # 薄边淌过棱，挂几滴
        for i in range(60):
            x_ = g.uniform(2.2, 10.6); t = at(x_, yy + .06)
            if .004 < t < .085 and g.random() < .42: w = g.uniform(.024, .046); run(x_, yy + .05, w, g.uniform(.10, .34), 1000 + 80 * j + i, wob=.10, wide=1.3, flat=.8, tip=.38, neck=.30, k=.03)
    V.pour(L); L = []
    for i in range(30): run(4.5 + 3.0 * g.random() ** .7, p.YP + .04, g.uniform(.030, .075), g.uniform(.15, .8), 2600 + i, wob=.10, wide=1.3, flat=.8, tip=.38, neck=.30)                               # 沿上挂下来的
    for i in range(16): x_ = 9.1 + g.normal(0, .75); run(x_, g.uniform(9.35, 10.25), g.uniform(.10, .20), g.uniform(.5, 1.9), 200 + i, bx=g.uniform(-.6, .8), wob=.45, wide=1.9, flat=.46, k=.10)                                              # 台阶脚下往外淌的指头
    V.pour(L); return V.mesh(.34), V


# ---------- 挂着的蜡 ----------
def hanging():
    """门拱上积着一层，漫过圆棱往下挂；大柱的柱头整个被蜡扣住，蜡顺着柱身往下淌好几米。返回 (门拱上的, 柱上的)。"""
    g = rng(9); top = arch(2 * DW, DZS, DZT, 0, 60); y0 = YW - .42; V = Vat((-.4, 19.7, 25.5), (10.6, 22.6, 39.2), .042); Q = shift(top, 1.80)[1:60]; c = resample(Q, .05, False)
    from scipy.spatial import cKDTree
    X, Z = np.meshgrid(V.lo[0] + V.h * np.arange(V.n[0]), V.lo[2] + V.h * np.arange(V.n[2])); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; d, i = cKDTree(c).query(np.c_[X.ravel(), Z.ravel()]); R = (.44 + .13 * noise1(s * 1.1, 8) + .07 * noise1(s * 2.7, 9))[i].reshape(X.shape); d = d.reshape(X.shape); V.slab(lambda x, y, z: np.sqrt(d[:, None] ** 2 + (y - y0 + .06) ** 2) - R[:, None], V.lo, V.lo + V.h * V.n)
    for off, y, r in ((1.62, -.42, .30), (1.22, -.30, .12), (2.02, -.30, .13)): q = cKDTree(resample(shift(top, off), .05, False)).query(np.c_[X.ravel(), Z.ravel()])[0].reshape(X.shape); V._stone((slice(None),) * 3, (np.sqrt(q[:, None] ** 2 + (V.lo[1] + V.h * np.arange(V.n[1])[None, :, None] - YW - y) ** 2) - r).astype(np.float32))
    L = []; n = len(c)
    for i in range(120): j = int(g.uniform(.03, .99) * n); w = float(g.choice([.06, .09, .13, .18], p=[.35, .33, .22, .10])); L.append(dict(x=c[j, 0], y=y0 - .10 - .3 * g.random(), z=c[j, 1] + .30, r=w, L=g.uniform(1.0, 2.6), seed=i, wob=.12, hang=g.uniform(.5, 1.0) ** 2 * (1.2 + 9 * w), neck=.1, k=w * .5, wide=1.2))
    V.pour(L); a = V.mesh(.34); V = Vat((7.3, 19.2, ZP), (13.7, 22.3, 30.2), .036); L = []
    for x, y, R, zt, n, hh in ((p.COL_X, p.COL_Y, p.COL_R, p.COL_Z, 60, 16), (12.25, 20.75, .66, 29.4, 40, 13)):
        V.lathe(x, y, [(R, ZP), (R, zt - 2.3), (R + .18, zt - 1.7), (R + .34, zt - .9), (R + .46, zt - .4), (R + .48, zt)]); V.slab(lambda X, Y, Z, x=x, y=y, R=R, zt=zt: (np.sqrt(((X - x) / (R + .62)) ** 2 + ((Y - y) / (R + .62)) ** 2 + ((Z - zt + .06) / (.46 + .10 * noise2(X * 1.7, Y * 1.7, 5))) ** 2) - 1) * .42, (x - R - 1, y - R - 1, zt - .9), (x + R + 1, y + R + 1, zt + .9))
        for i in range(n): a_ = FRONT + math.pi * 1.5 * ((i + g.random()) / n - .5); w = float(g.choice([.06, .09, .13, .19], p=[.32, .33, .23, .12])); L.append(dict(x=x + (R + .30) * math.cos(a_), y=y + (R + .30) * math.sin(a_), z=zt + .45, r=w, L=1.2 + hh * g.random() ** 2.6, dx=math.cos(a_), dy=math.sin(a_), seed=300 + i, wob=.14, hang=g.uniform(.4, 1.0) * (1.0 + 7 * w) * (1 if g.random() < .7 else 0), neck=.30, k=w * .5, wide=1.2))
    V.box((9.95, YW - .30, ZP), (11.15, 23, 30.2))
    for i in range(22): x, w = g.uniform(9.95, 11.15), g.uniform(.06, .15); L.append(dict(x=x, y=YW - .30 - w * .2, z=g.uniform(20, 30), r=w, L=g.uniform(3, 13), seed=400 + i, wob=.12, neck=.4, k=w * .5))                                                                                    # 墙垛上一道道淌下来的
    V.pour(sorted(L, key=lambda q: q['L'], reverse=True)); return a, V.mesh(.34)


def ledges(L):
    """柱子半腰上的小托座：一把小蜡烛插在上头，蜡漫过边往下挂。把烛光带到高处。返回石头那部分。"""
    g = rng(414); st = M()
    for i, (x, y, z, R, n) in enumerate(((13.92, 7.02, 9.55, .50, 6), (11.72, 19.75, 16.4, .56, 5), (13.72, 12.40, 9.9, .34, 4))):
        P = [(.03, z - R * 1.9), (R * .22, z - R * 1.6), (R * .30, z - R * 1.2), (R * .62, z - R * .6), (R * .92, z - R * .22), (R, z - R * .16), (R, z)]; st.put(lathe(P, 24), k.move((x, y, 0))); V = Vat((x - R * 1.5, y - R * 1.5, z - R * 3.4), (x + R * 1.5, y + R * 1.5, z + R * .6), R * .045); V.lathe(x, y, P); V.blobs([(x, y, z, R * .98, R * .24, .02)] + [(x + R * .5 * math.cos(b), y + R * .5 * math.sin(b), z + R * .06, R * .42, R * .24, R * .1) for b in g.uniform(0, TAU, 5)]); q = []
        for j in range(26): b = TAU * (j + g.random()) / 26; w = R * g.uniform(.05, .13); q.append(dict(x=x + R * .8 * math.cos(b), y=y + R * .8 * math.sin(b), z=z + R * .2, r=w, L=R * g.uniform(.6, 1.9), dx=math.cos(b), dy=math.sin(b), seed=500 + j, wob=.10, hang=R * g.uniform(.3, 1.5), neck=.2, k=w * .5, wide=1.2))
        V.pour(q); L.wax.put(V.mesh(.4))
        for j in range(n): b = TAU * (j + g.uniform(-.2, .2)) / n; e = R * (.58 if j else 0); L.small(x + e * math.cos(b), y + e * math.sin(b), z + R * .14, R * g.uniform(.15, .21), R * (g.uniform(.8, 1.6) if j else 2.0), 900 + 10 * i + j)
    return st


def _bank(): w, V = bank(); return w, *(tapers(V, side, sd).parts('', False) for side, sd in ((-1, 500), (1, 1500)))
def _stairs(): return stairs()[0]
def _run(n): return globals()[n]()


def parts():
    """五缸各倒各的，同时跑。"""
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: (w, F), (ground, left, right), steps, (arch_, cols), (tip, tl, tr) = pool.map(_run, ('pile', '_bank', '_stairs', 'hanging', 'ends'), 1)
    T = Lot(); T.wax.put(w); [T.light((x, y, z), h, 1.5) for x, y, z, h in F]; st = ledges(T); one = lambda m: both('蜡', (m, '蜡')); return {'托座': both('拱廊', (st, '石')), '蜡_塔': T.parts('蜡_塔'), '蜡_墙脚': one(ground), '烛_左': left, '烛_右': right, '蜡_台阶': one(steps), '蜡_门拱': one(arch_), '蜡_柱头': one(cols), '蜡_两头': one(tip), '烛_两头左': tl, '烛_两头右': tr}


if __name__ == '__main__':
    import time
    t = time.time(); P = parts(); [print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes]) for n, q in P.items()]; print(round(time.time() - t, 1), 's')
