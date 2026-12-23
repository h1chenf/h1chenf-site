"""蜡：从柱头漫下来，顺着小柱一股股往下淌，到柱脚堆成裙摆，漫过栏杆、流到地上；栏杆顶上一层，望柱上一堆堆尖的。
每根柱子一缸（keyhole_gate/flow.py 的 Vat）：先摆石头，再一波波往下倒，先倒长的薄的，后倒短的厚的。花格那几道留着不盖。
局部坐标和 nave.py 一样：u 顺着廊，v 从廊里往外，z 竖。
用法：pour.py [名字...]      只重倒点了名的；存在 WORK/蜡.pkl"""
import math
import multiprocessing as mp
import os
import pickle
import sys
import time

import numpy as np

import plan as p
import kit as k
import lace as l
from flow import Vat, TAU
from forms import Part
from kit import M, A, rng, ss, noise1
from nave import spot, pillars, sec, DEEP
from plan import PIERS, SPRING, PIER_LONG, PIER_IN, HALF, RAIL, RAIL_T, NEWEL
FILE = f'{k.WORK}/蜡.pkl'
V0 = HALF - PIER_IN                             # 栏杆里侧的面在局部 v 的哪里


def stones(V, rail=True, first=False):
    """一根柱子周围的石头：柱身、柱头、柱脚、栏杆、地。"""
    V.box((-9, -9, -1), (9, 9, 0))
    V.box((-.95, .04, 0), (.95, DEEP - .04, SPRING), .10)
    for a in (1, -1):
        for v in (.20, DEEP - .20):
            V.lathe(a * .80, v, [(.21, 0), (.21, SPRING - .9)])
    c = PIER_LONG
    V.box((-c - .02, -.14, SPRING - .42), (c + .02, DEEP + .14, SPRING - .20), .06)
    V.box((-c - .12, -.24, SPRING - .20), (c + .12, DEEP + .24, SPRING), .04)
    if first:
        V.box((-c - .12, -.18, 0), (c + .12, DEEP + .18, .80), .08)
        V.box((-c - .02, -.10, .80), (c + .02, DEEP + .10, 1.02), .08)
    else:                                                                                        # 柱脚一层层的台子照 forms.base 的样子摆，蜡才是漫过那道棱，不是只露出两只眼睛似的棱
        a, b = sec(0).min(0), sec(0).max(0)
        for e, z0, z1 in ((.34, 0, .20), (.26, .16, .32), (.17, .28, .76), (.25, .74, .87), (.12, .84, 1.02)):
            V.box((a[0] - e, a[1] - e, z0), (b[0] + e, b[1] + e, z1), .05)
    if rail:
        V.box((-9, V0, 0), (9, V0 + RAIL_T, RAIL), .03)
        V.box((-9, V0 - .10, RAIL - .15), (9, V0 + RAIL_T + .10, RAIL), .04)
        V.box((-9, V0 - .10, 0), (9, V0, .13), .03)
    return V


def ring(sec_, n):
    """一圈轮廓上均匀的 n 个点和朝外的方向。"""
    Q = k.resample(sec_, .02)
    i = (np.arange(n) * len(Q) / n).astype(int)
    T = k.unit(np.roll(Q, -1, 0) - np.roll(Q, 1, 0))
    return Q[i], np.c_[T[:, 1], -T[:, 0]][i]


BODY = k.rect(2.02, DEEP + .04, .16, 3) + [0, DEEP / 2]                                          # 柱身那一圈


def shy(q, first=False):
    """这一点往下会不会正好盖住花格。first：右前那根，朝镜头那面整面露着枝，朝廊里那面露一条。"""
    u, v = q[0], q[1]
    if first and (u < -.60 or v < .12 and .02 < u < .66):
        return True
    if v < .12 or v > DEEP - .12:
        return .14 < abs(u) < .52
    return .15 < abs(v - DEEP / 2) < .42


def column(seed, heavy=1.0, reach=1.6, inward=1.0, toward=0.0, h=.045, hush=.12, foot=1.0, r=1.0, low=0.0, melt=.30, first=False, clear=None):
    """一根柱子上的蜡。heavy：多密；r：多粗；reach：柱脚那堆沿栏杆往两边铺多远；inward：往廊里淌多远；toward：朝镜头（-u）那边多堆多少；
    hush：花格上还倒几成；low：从多低的地方开始才倒长的（近处只看得见下半截的那根用）；melt：股和股之间化开多少，小了才看得出一绺一绺；
    first：右前那根；clear：旁边的线轴 (u, v, 朝向, 半径, 半长)，蜡绕开它。"""
    top = SPRING - .55
    g = rng(seed * 101 + 7)
    V = stones(Vat((-reach - 1.5, -1.0 - 1.4 * inward, -.12), (reach + 1.5, DEEP + .75, SPRING + .55), h), first=first)
    V.soften(.03)
    sd = lambda: int(g.integers(1, 90000))

    def run(q, m, z, w, L, **kw):
        a = kw.pop('grow', 0)                                                                     # 起头细、越往下越粗：半路上才冒出来的，不能是一个圆疙瘩
        S = {**dict(x=q[0], y=q[1], z=z, r=w, L=L, dx=m[0], dy=m[1], dz=-.8, bx=m[0] * .7, by=m[1] * .7, seed=sd(), wob=.13, hang=.4, wide=1.35, flat=.95, neck=.22, tip=.30, k=w * melt), **kw}
        return {**S, 'r': w / (1 + a), 'neck': -a} if a else S
    # 柱头上：积着一层，沿上挂下来的
    Q, N = ring(sec(.10), 300)
    L = []
    for i in range(int(44 * heavy)):
        j = int(g.integers(300))
        w = g.uniform(.030, .070) * r ** .5
        L.append(run(Q[j] - N[j] * .16, N[j], SPRING + w * .4, w, g.uniform(.5, 1.0) + 1.4 * g.random() ** 2.5, dz=0, hang=g.uniform(.15, 1.0), neck=.30, k=w * .5))
    V.pour(L)
    # 柱身上：从柱头底下贴着小柱往下。几道主流（同一处淌过好几回，一绺压一绺），主流之间露着石头
    Q, N = ring(BODY, 400)
    main = [j for j in g.permutation(400) if not shy(Q[j], first) and N[j][1] < .5][:int(9 * heavy)]
    kink = 4 if first else 7
    if first:                                                                                    # 照图：左边一道，当中到右边一大片，右沿一道
        main = [int(np.argmin(np.hypot(Q[:, 0] - u, Q[:, 1] - v))) for u, v in ((.90, 0), (.80, 0), (-.10, 0), (-.26, 0), (-.42, 0), (.98, .14))]
    for n, w0, w1, z0, z1, l0, l1 in ((40, .050, .090, top * .74, top * .98, 4.0, 10.6), (54, .032, .060, 3.4, top * .97, 2.0, 7.5), (54, .018, .032, 2.0, top * .94, .8, 4.6)):
        L = []
        for i in range(int(n * heavy)):
            j = int(main[int(g.integers(len(main)))] + g.normal(0, kink)) % 400 if g.random() < (.94 if first else .8) else int(g.integers(400))
            q, m = Q[j], N[j]
            if shy(q, first) and g.random() > hush:
                continue
            w = g.uniform(w0, w1) * r
            z = g.uniform(max(z0, low), max(z1, low + 1))
            L.append(run(q, m, z, w, g.uniform(l0, l1), wob=.11, grow=1.0))
        V.pour(L)
    # 柱脚：一股股接着往外淌，漫过台子，在地上摊成一片舌头
    for n, w0, w1, z0, z1, out in ((40, .055, .095, 1.4, 3.8, 1.0), (52, .035, .065, 1.0, 2.6, .8), (30, .022, .040, .9, 2.0, .6)):
        L = []
        for i in range(int(n * foot)):
            j = int(main[int(g.integers(len(main)))] + g.normal(0, 26)) % 400 if g.random() < .55 else int(g.integers(400))
            q, m = Q[j], N[j]
            if m[1] > .5 or q[1] > DEEP * .8:
                continue
            w = g.uniform(w0, w1) * r
            z = g.uniform(z0, z1)
            L.append(run(q, m, z, w, z + .10 + .16 * out * g.random(), bx=m[0] * .9 + g.normal(0, .3), by=-.9, wob=.20, wide=1.5, flat=.85, grow=1.8, tip=.1, k=w * melt * 1.2))
        V.pour(L)
    L = []                                                                                       # 到了地上：扁扁的一条条舌头，一层叠一层往外摊
    for i in range(int(46 * foot)):
        t = g.uniform(-1, 1)
        o = .12 if first else .28                                                                 # 从台子外沿起
        q = (t * (PIER_LONG + o), -.04 - o) if abs(t) < .8 else (math.copysign(PIER_LONG + o, t), g.uniform(-.14, V0 - .2))
        a = -math.pi / 2 + (1.1 * t if abs(t) < .8 else math.copysign(1.4, t)) + g.normal(0, .25)
        L.append(run(q, (math.cos(a), math.sin(a)), .05, g.uniform(.035, .075), inward * g.uniform(.25, 1.1) * (2.4 if first and t < -.6 else 1), dz=0, bx=math.cos(a), by=math.sin(a), wob=.34, wide=2.2, flat=.50, neck=.30, tip=.0, k=.02))
    V.pour(L)
    if first:                                                                                    # 右前那根的裙摆：从齐胸高往下全是蜡，柱脚一点不露
        for n, w0, w1 in ((70, .05, .085), (80, .03, .055)):
            L = []
            for i in range(n):
                t = g.uniform(-.55, 1.45)                                                         # 沿着柱脚走：<0 是朝镜头那面，>0 是朝廊里那面
                q, m = ((-1.12, -t * 2.3), (-1, 0)) if t < 0 else ((-1.10 + t * 1.45, -.12), (0, -1))
                w, z = g.uniform(w0, w1), g.uniform(1.1, 2.6) - .25 * max(t, 0)
                L.append(run(q, m, z, w, z + .10 + .20 * g.random(), bx=m[0] * .9 + g.normal(0, .25), by=-.7 * abs(m[1]) - .1, wob=.2, wide=1.5, flat=.9, grow=1.9, tip=.1, k=w * melt))
            V.pour(L)
    # 漫过栏杆的：柱子两旁最多，越远越少、越细
    L = []
    for i in range(int(84 * foot * reach / 1.6)):
        u = g.normal(-.42 * toward, .60) * reach
        if abs(u) > reach + .6:
            continue
        f = 1 - .6 * min(1, abs(u) / reach)
        w = g.uniform(.026, .070) * (.5 + .8 * f) * r ** .6
        L.append(run((u, V0 + g.uniform(.0, .22)), (0, -1), RAIL + .10 * f + w * .5, w, g.uniform(.3, 1.6) * (.6 + .9 * f), dz=0, bx=g.normal(0, .3), by=-1, wob=.18, wide=1.45, flat=.90, neck=.22))
    V.pour(L)
    pud = noise1(np.arange(64) * .55, seed + 60)                                                 # 地上摊开的一滩：薄薄一层，把一条条舌头连起来
    def pool(X, Y):
        dx, dy = np.maximum(np.abs(X) - PIER_LONG - .1, 0), np.maximum(-.16 - Y, 0)
        a = np.arctan2(dy, X) / math.pi * 18
        R = (.42 + .30 * np.interp(a, np.arange(64), pud)) * inward + .18 * noise1(X * 5.1 + Y * 3.3, seed + 61)
        return np.where((Y < -.16) | (np.abs(X) > PIER_LONG + .1) & (Y < V0 - .12), .030 - .09 * np.maximum(np.hypot(dx * .8, dy) - R, -.12), -1.0)
    V.film(pool, .03)
    B = [(g.uniform(-reach - .9, reach + .9), -g.uniform(.25, .55 + .9 * inward), .0, g.uniform(.025, .085), g.uniform(.010, .026), .02) for _ in range(int(40 * foot))]
    V.blobs(B)                                                                                   # 溅开的点
    if clear:
        u, v, a, R, l = clear
        sl, X, Y, Z = V._at((u - 1, v - 1, 0), (u + 1, v + 1, 2 * R + .3), 0)
        c, s = math.cos(a), math.sin(a)
        t, q = (X - u) * c + (Y - v) * s, -(X - u) * s + (Y - v) * c
        d = np.maximum(np.hypot(q, Z - R) - R, np.abs(t) - l) - .03
        V.W[sl] = np.maximum(V.W[sl], -np.broadcast_to(d, V.W[sl].shape))
    return V.mesh(.26, blur=0 if h < .035 else 1)


def curb(seed, h=.022):
    """一段栏杆顶上的蜡：薄薄一层，里侧的沿上挂几滴。局部 u 从 0 到 NEWEL。"""
    g = rng(seed * 57 + 3)
    V = Vat((-.05, V0 - .55, .0), (NEWEL + .05, V0 + RAIL_T + .3, RAIL + .22), h)
    V.box((-9, V0, 0), (9, V0 + RAIL_T, RAIL), .02)
    V.box((-9, V0 - .10, RAIL - .14), (9, V0 + RAIL_T + .10, RAIL), .03)
    V.box((-9, V0 - .10, 0), (9, V0, .13), .03)
    V.box((-9, -9, -1), (9, 9, 0))
    V.soften(.015)
    by = lambda x: np.exp(-(np.minimum(x, NEWEL - x) / .50) ** 2)                                # 离望柱多近
    t = lambda x, y: -.022 + .030 * (noise1(x * 2.1, seed) + .5 * noise1(x * 5.3 + y * 6, seed + 1)) + .062 * by(x) - .5 * np.maximum(np.abs(y - V0 - RAIL_T / 2) - RAIL_T / 2 - .085, 0)
    V.slab(lambda X, Y, Z: np.maximum((Z - RAIL - t(X, Y)) * .85, RAIL - .05 - Z), (-.1, V0 - .2, RAIL - .1), (NEWEL + .1, V0 + RAIL_T + .2, RAIL + .2), .02)
    L = []
    for i in range(20):
        u, w = g.uniform(.05, NEWEL - .05), g.uniform(.014, .036)
        if g.random() > .22 + by(u):
            continue
        L.append(dict(x=u, y=V0 - g.uniform(-.06, .06), z=RAIL + .03, r=w, L=.12 + .8 * g.random() ** 2.2, dx=0, dy=-1, by=-1, seed=int(g.integers(1, 90000)), wob=.12, hang=.3, wide=1.4, flat=.8, neck=.25, tip=.45, k=w * .6))
    V.pour(L)
    return V.mesh(.34)


def heap(seed, h=.016):
    """望柱顶上一堆蜡：一支烧塌的小烛，一道道往下淌，摞成矮矮的尖顶。原点在望柱顶面中心。"""
    g = rng(seed * 31 + 5)
    V = Vat((-.56, -.56, -.56), (.56, .56, .60), h)
    V.box((-.29, -.31, -.10), (.29, .31, 0), .03)
    V.box((-.20, -.22, -1), (.20, .22, -.05), .02)
    V.soften(.012)
    top = g.uniform(.36, .46)
    V.slab(lambda X, Y, Z: (np.hypot(X * 1.04, Y) - (.30 * np.clip(1 - Z / top, 0, 1) ** 1.25 + .012)) * .8 + np.where(Z < 0, .5, 0), (-.5, -.5, 0), (.5, .5, top), .02)
    for n, w0, w1, l0, l1 in ((34, .016, .030, .20, .60), (46, .010, .018, .10, .40)):
        L = []
        for i in range(n):
            a, t = g.uniform(0, TAU), g.random() ** .8
            r = .30 * (1 - t) ** 1.25
            w = g.uniform(w0, w1)
            L.append(dict(x=r * math.cos(a), y=r * math.sin(a), z=t * top + .04, r=w, L=g.uniform(l0, l1), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a), by=math.sin(a), seed=int(g.integers(1, 90000)), wob=.18, hang=.25, wide=1.3, flat=.9, neck=.15, tip=.5, k=w * .35))
        V.pour(L)
    return V.mesh(.34, blur=0)


def lip(seed, h=.020):
    """楼板朝镜头那条边上漫下去的蜡，侧面看就在画面最底下。局部 u 从 0 到 NEWEL，v=0 是板边，往外是负的。"""
    g = rng(seed * 91 + 7)
    V = Vat((-.05, -.40, -.86), (NEWEL + .05, .62, .16), h)
    V.box((-9, 0, -.24), (9, 9, 0), .03)
    V.box((-9, .12, -9), (9, 9, -.2), .03)
    V.soften(.015)
    L = []
    for c in g.uniform(.25, NEWEL - .25, 2 + seed % 2):                                          # 一处一处漫下来的，不是一整排
        for i in range(int(g.uniform(6, 12))):
            w = g.uniform(.022, .055)
            L.append(dict(x=c + g.normal(0, .22), y=g.uniform(.10, .45), z=.02, r=w, L=g.uniform(.35, 1.25), dx=0, dy=-1, by=-1, bx=g.normal(0, .15), seed=int(g.integers(1, 90000)), wob=.16, hang=g.uniform(.1, .5), wide=1.7, flat=.75, neck=-.4, tip=.2, k=w * .5))
    V.pour(L)
    return V.mesh(.30)


JOBS = {
    '柱蜡_左2': lambda: column(1, 1.1, 1.9, 1.0, .5, h=.030, foot=1.6),
    '柱蜡_右2': lambda: column(2, 1.0, 1.7, .9, .3, h=.032, foot=1.7),
    '柱蜡_右1': lambda: column(3, 1.15, 1.5, .42, -.1, h=.024, hush=.0, foot=2.1, r=.95, low=4.0, melt=.24, first=True, clear=(p.SPOOLS['右'][0] - p.X0, -p.SPOOLS['右'][1] - PIER_IN, math.radians(-p.SPOOLS['右'][2]), p.SPOOLS['右'][3] / 2, p.SPOOLS['右'][4] / 2)),
    '柱蜡_甲': lambda: column(4, .95, 1.6, .8, .3, h=.036, foot=1.6, melt=.17),
    '柱蜡_乙': lambda: column(5, 1.0, 1.7, .9, -.2, h=.036, foot=1.6, melt=.17),
    '柱蜡_丙': lambda: column(6, .90, 1.5, .7, .2, h=.036, foot=1.6, melt=.17),
    **{f'栏蜡_{i + 1}': (lambda i=i: curb(i)) for i in range(4)},
    **{f'尖蜡_{i + 1}': (lambda i=i: heap(i)) for i in range(4)},
    **{f'沿蜡_{i + 1}': (lambda i=i: lip(i)) for i in range(4)},
}


def _run(n):
    t = time.time()
    m = l.crumbs(JOBS[n](), size=.75 if n.startswith('柱蜡') else .05)                             # 柱身上半路冒出来的一小截，看着像悬着的蜡烛头
    return n, m.arrays(), round(time.time() - t, 1)


def make(names=None):
    old = pickle.load(open(FILE, 'rb')) if os.path.exists(FILE) else {}
    todo = [n for n in JOBS if n not in old or (names and any(n.startswith(x) for x in names))]
    if todo:
        with mp.get_context('fork').Pool(4) as pool:
            for n, a, t in pool.imap_unordered(_run, todo, chunksize=1):
                old[n] = a
                print(n, len(a[0]), '点', len(a[1]) * 2 + len(a[2]), '面', t, 's', flush=True)
        pickle.dump(old, open(FILE, 'wb'), 4)
    return old


def parts():
    W = make()

    def g(n):
        V, Q, T, K = W[n]
        m = M()
        m.V, m.Q, m.T, m.C, m.n = [V], [Q], [T], [K], len(V)
        return m
    P = {}
    where = {}
    for i, s in pillars():
        n = {(1, 1): '柱蜡_左2', (1, -1): '柱蜡_右2', (0, -1): '柱蜡_右1'}.get((i, s)) or '柱蜡_' + '甲乙丙'[(2 * i + (s > 0)) % 3]
        where.setdefault(n, []).append(spot(PIERS[i], s, PIER_IN))
    for n, at in where.items():
        P[n] = Part('蜡', [(g(n), '蜡')], at)
    r = rng(12)
    lo, hi = math.ceil((p.START - p.X0) / NEWEL), math.floor((p.END - p.X0) / NEWEL)
    where = {}
    for j in range(lo, hi + 1):
        for s in (1, -1):
            if j < hi:
                where.setdefault(f'栏蜡_{(j * 3 + (s > 0)) % 4 + 1}', []).append(spot(p.X0 + NEWEL * j, s, PIER_IN))
            if j % 4 or (j == 0 and s > 0) or j < 0:
                T = spot(p.X0 + NEWEL * j, s, HALF + RAIL_T / 2, 1.145)
                a = r.choice([0, 1, 2, 3]) * math.pi / 2
                R = np.eye(4)
                R[:2, :2] = [[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]
                q = r.uniform(.76, .94)
                where.setdefault(f'尖蜡_{(j * 5 + (s > 0) * 2) % 4 + 1}', []).append(T @ R @ np.diag([q, q, r.uniform(.85, 1.15), 1]))
    for j in range(lo, hi):
        if r.random() < .62:
            T = np.eye(4)
            T[:3, 3] = (p.X0 + NEWEL * j, -p.FLOOR_OUT, 0)
            where.setdefault(f'沿蜡_{int(r.integers(4)) + 1}', []).append(T)
    for n, at in where.items():
        P[n] = Part('蜡', [(g(n), '蜡')], at)
    return P


if __name__ == '__main__':
    t = time.time()
    make(sys.argv[1:])
    print(round(time.time() - t, 1), 's')
