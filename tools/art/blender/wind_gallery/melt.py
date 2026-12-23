"""蜡：上来的人把蜡烛点在肋脚下避风的一面，一层压一层，烧化了从石座的沿上淌下来，冻成一道道蜡瀑布。
每一堆是一缸（keyhole_gate/flow.py 的 Vat）：先摆石座和肋，再摆烛身，再从沿上、烛口往下倒。近处的两堆用细格子，远处的用粗格子。
左边最近那两堆上的大烛，位置和粗细照图上量的（NEAR）。人走的那条线上不放蜡。
用法：melt.py        把每一堆烘好存进 WORK/melt/（四个进程一起，约一分钟；改了哪一堆只重算哪一堆）"""
import hashlib, inspect, math, multiprocessing as mp, os, pickle, sys, time, numpy as np
import plan as p, kit as k, walk, screen
from flow import Vat, TAU, smin
from forms import Part
from kit import M, A, unit, rng, ss, tube, lathe
STORE = f'{k.WORK}/melt'
UP = A(0, 0, 1)


# ---------- 石头：给蜡贴着走的 ----------
def noise2(x, y, seed=0):
    """二维平滑噪声，-1..1。"""
    i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0] * 2 - 1
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def soil(X, Y):
    """石台和台阶有多高。"""
    from scipy.spatial import cKDTree
    E = k.resample(walk.EDGE, .1, False); t = unit(np.gradient(E, axis=0)); d, i = cKDTree(E).query(np.c_[X.ravel(), Y.ravel()]); v = np.c_[X.ravel(), Y.ravel()] - E[i]; side = (t[i, 0] * v[:, 1] - t[i, 1] * v[:, 0]) > 0; j = np.where(side, np.minimum(np.floor(d / p.STEP_D) + 1, p.STEP_N), 0); return (j * p.STEP_H).reshape(X.shape)


def ribbed(V, i):
    """一根肋：照它那束柱的位置，抹平了缝，斜着往上长。蜡贴着它走。"""
    x, y, z = (np.float32(V.lo[a] + V.h * np.arange(V.n[a])) for a in range(3)); C = p.wall(np.full(len(z), float(i)), np.maximum(z, 0), p.PROUD); n = p.out(i); G = screen.girth(z, i); X, Y = np.meshgrid(x, y)
    for j in range(len(z)):
        a, b = (X - C[j, 0]) * -n[1] + (Y - C[j, 1]) * n[0], (X - C[j, 0]) * n[0] + (Y - C[j, 1]) * n[1]; d = None
        for u, v, r in screen.RODS[:7]: q = np.hypot(a - u * G[j], b - v * G[j]) - r * G[j]; d = q if d is None else smin(d, q, .30)
        d = np.maximum(d, -1.2 - b) if False else d; V.R[j] = np.minimum(V.R[j], d); V.S[j] = np.minimum(V.S[j], d)
    return V


def stone(V, ribs=(), low=True):
    """台阶、矮墙、几根肋。"""
    if low:
        V.ground(soil); x, y, h = (np.float32(V.lo[a] + V.h * np.arange(V.n[a])) for a in range(3)); s = np.linspace(0, p.NR - 1, 700); F = p.foot(s) + p.out(s) * .78
        from scipy.spatial import cKDTree
        X, Y = np.meshgrid(x, y); j = cKDTree(F).query(np.c_[X.ravel(), Y.ravel()])[1]; e = ((np.c_[X.ravel(), Y.ravel()] - F[j]) * p.out(s)[j]).sum(1).reshape(X.shape); D = np.maximum(e[None], h[:, None, None] - p.SILL).astype(np.float32); V.R[:] = np.minimum(V.R, D); V.S[:] = np.minimum(V.S, D)
    for i in ribs: ribbed(V, i)
    return V


# ---------- 蜡座、蜡帘、烛 ----------
def tier(V, P, z0, z1, seed, r=.11, wob=.09, sag=.05, under=0.0):
    """一层蜡座：轮廓 P（闭合），从 z0 实心地长到 z1。沿是圆的、歪歪扭扭的，顶也不平。under：往下每低一米往里收几米（搭在肋腰上的座，底下要收回肋面里）。"""
    from matplotlib.path import Path
    from scipy.ndimage import distance_transform_edt as edt
    P = np.asarray(P, float); lo, hi = np.r_[P.min(0), z0], np.r_[P.max(0), z1]; sl, X, Y, Z = V._at(lo, hi, .5); XX, YY = np.meshgrid(X.ravel(), Y.ravel()); m = Path(P).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(XX.shape); d2 = (edt(~m) - edt(m)) * V.h + wob * noise2(XX * 1.15, YY * 1.15, seed) + wob * .5 * noise2(XX * 2.9, YY * 2.9, seed + 1); top = z1 + sag * noise2(XX * .8, YY * .8, seed + 2) - .10 * ss(-.35, .05, d2)
    q1, q2 = d2[None] + r + under * np.maximum(z1 - .22 - Z, 0), np.maximum(Z - top[None], z0 - Z) + r; D = np.float32(np.sqrt(np.maximum(q1, 0) ** 2 + np.maximum(q2, 0) ** 2) + np.minimum(np.maximum(q1, q2), 0) - r); V.R[sl] = np.minimum(V.R[sl], D + .22); return V._wax(sl, D, .10)


def skirt(V, P, z, g, L, w=(.045, .095), step=.085, seed=0, fat=.12, close=False, **kw):
    """沿着座的沿一排排淌下来：先是长短不齐的细的，再是短的厚的，最后隔一段一道粗的。P 逆时针走，面朝右手边；L：最短、最长几米。"""
    P = k.resample(np.asarray(P, float), .05, close); t = unit(np.gradient(P, axis=0)); N = np.c_[t[:, 1], -t[:, 0]]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for layer, (s_, k_, l0, l1, e) in enumerate(((2.0, 1.0, L[0], L[1], 1.0), (3.1, 1.30, L[0] * .7, L[0] + (L[1] - L[0]) * .60, 1.3), (1 / fat, 1.6, L[0], L[1] * .95, .8), (2.4, .62, L[0] * .5, L[1] * .8, 1.0))):
        n = max(1, int(q[-1] / (step * s_))); o = []; phase = g.uniform(0, 9)
        for i in range(n):
            u = q[-1] * (i + g.uniform(.12, .88)) / n; j = min(int(np.searchsorted(q, u)), len(P) - 1); r = g.uniform(*w) * k_; much = .5 + .5 * math.sin(u * 1.9 + phase + 1.3 * math.sin(u * .7 + layer)); l = l0 + (l1 - l0) * g.random() ** e * (.45 + .55 * much); b = P[j] - N[j] * g.uniform(.10, .34); o.append({**dict(x=b[0], y=b[1], z=(level(V, *b, z, .3) or z) + r * .25, r=r, L=l + .24, dx=N[j][0], dy=N[j][1], seed=seed + 977 * layer + i, wob=.07, wide=1.25, hang=.30, flat=1.0, neck=.30, tip=.30, k=r * .20), **kw})
        g.shuffle(o); V.pour(o)
    return V


def spots(P, n, g, r, gap=.92, rim=None, keep=()):
    """在轮廓里挑 n 处立烛，互相不挤。rim：离沿多远以内（米），烛多半挤在沿上。返回 [(x, y, 半径)]。"""
    from matplotlib.path import Path
    from scipy.spatial import cKDTree
    P = np.asarray(P, float); Q = Path(P); E = cKDTree(k.resample(P, .05)); o = list(keep); lo, hi = P.min(0), P.max(0)
    for _ in range(n * 60):
        if len(o) >= n + len(keep): break
        q = g.uniform(lo, hi); a = g.uniform(*r); d = E.query(q)[0]
        if not Q.contains_point(q) or d < a + .05 or (rim and d > rim) or any(math.hypot(q[0] - x, q[1] - y) < (a + b) * gap for x, y, b in o): continue
        o.append((*q, a))
    return o[len(keep):]


def level(V, x, y, z, up=.45):
    """(x, y) 这里、z 上下的那个面有多高。肋是往外斜着长的，头顶上还有肋，不能直接找最高的面。"""
    i, j, a, b = *(int(np.clip(round((v - V.lo[c]) / V.h), 0, V.n[c] - 1)) for c, v in ((0, x), (1, y))), *(int(np.clip((v - V.lo[2]) / V.h, 0, V.n[2] - 1)) for v in (z - .6, z + up)); q = np.flatnonzero(V.S[a:b, j, i] < 0); return float(V.lo[2] + V.h * (a + q[-1] + .5)) if len(q) and q[-1] < b - a - 1 else None


def candles(V, S, g, h, seed, sink=.12, cap=.24, q=.05, foot=.14, at=None):
    """在 S 这几处立烛。h：高矮，可以是 (x, y) 的函数；at：座有多高（头顶上有肋挡着的时候要给）。返回 [(x, y, 半径, 底, 顶)]。"""
    o = []
    for j, (x, y, r) in enumerate(S):
        z = V.top(x, y) if at is None else level(V, x, y, at)
        if z is None: continue
        H = (h(x, y) if callable(h) else g.uniform(*h)); V.candle(x, y, z - sink, r, H + sink, seed + j, cap=cap, taper=.05, dish=.30, q=q, foot=foot, rough=.02, sag=.20); o.append((x, y, r, z, z + H))
    return o


def lips(V, C, g, seed, n=(5, 9), much=1.0, floor=0.0, long=1.0):
    """从一支支烛口往外倒，从高的往矮的来。C：candles() 给的。"""
    C = sorted(C, key=lambda a: -a[4]); a, b = [], []
    for i, (x, y, r, z0, z1) in enumerate(C):
        h = z1 - max(z0, floor); w = r ** .5; a += V.lip(x, y, z1, r, int(n[0] + n[1] * r), seed + i, (.4 * h * long, 1.25 * h * long), (.065 * w * much, .125 * w * much), None, TAU, wob=.20, hang=.4, wide=1.6, neck=.28, k=.05 * w); b += V.lip(x, y, z1, r, int(n[0] + n[1] * r), seed + 300 + i, (.5 * r, .5 * h), (.09 * w * much, .16 * w * much), None, TAU, wob=.16, hang=.5, wide=1.5, flat=.8, neck=.38, k=.045 * w)
    V.pour(a); V.pour(b); return V


def around(i, z, off, side=(-1.0, 1.0), n=15, back=.5):
    """绕着第 i 根肋朝外的半圈，离肋面 off 米的一条边（从右往左看是逆时针），两头收进肋里。side：从哪边到哪边（-1 到 1）。"""
    C = p.wall(i, z, p.PROUD); N = A(*p.out(i)); S = A(-N[1], N[0]); G = float(screen.girth(np.array(z), i)); a = np.linspace(side[0], side[1], n) * 1.45; X, Y = (1.42 * G + off) * np.sin(a), (.88 * G + off) * np.cos(a) - .10; P = C[:2] + S * X[:, None] + N * Y[:, None]; return P[::-1] if False else P, np.vstack([P, C[:2] + S * X[-1] * .6 - N * back, C[:2] + S * X[0] * .6 - N * back])


_RHO = None
def rho(th):
    """肋的横断面：从中线往 th 这个方向走多远到面上（粗细系数是 1 的时候）。th：0 是正朝外，往左右各能到 1.9。"""
    global _RHO
    if _RHO is None:
        t = np.linspace(-1.95, 1.95, 157); q = np.linspace(.05, 1.8, 351); a, b = q[None] * np.sin(t)[:, None], q[None] * np.cos(t)[:, None]; d = np.full(a.shape, 9.)
        for u, v, r in screen.RODS[:7]: d = smin(d, np.hypot(a - u, b - v) - r, .22)
        _RHO = t, q[len(q) - 1 - np.argmax((d < 0)[:, ::-1], 1)]
    return np.interp(th, *_RHO)


def strands(V, i, z, g, n, r, L, seed=0, side=(-1.0, 1.0), bare=0.0):
    """从肋腰上一根根贴着束柱往下爬的蜡：上头粗，中段细，梢头鼓一颗；肋往里斜它也跟着往里斜，两根之间露着石头。bare：起头没有蜡沿盖着的，高低错开这么多米，起头也是细的。"""
    zs = V.lo[2] + V.h * np.arange(V.n[2]); C = p.wall(np.full(len(zs), float(i)), np.maximum(zs, 0), p.PROUD); N = np.array(p.out(i)); S = np.array([-N[1], N[0]]); G = screen.girth(zs, i); T = np.sort(g.uniform(side[0], side[1], n) * .6 + np.linspace(side[0], side[1], n) * .4) * 1.5
    for j, th in enumerate(T):
        l = g.uniform(*L); z0 = z + g.uniform(-.12, .10) - bare * g.random(); r0 = g.uniform(*r); K = np.flatnonzero((zs <= z0) & (zs >= z0 - l)); ph = g.uniform(0, 9)
        for m in K:
            t = (z0 - zs[m]) / l; w = r0 * (1.25 - .55 * min(1, t / .30) + .16 * math.sin(zs[m] * 2.1 + ph) + .55 * math.exp(-((t - 1 + .9 * r0 / l) / (1.1 * r0 / l)) ** 2)) * math.sqrt(min(1, max(1 - t, 0) * l / (r0 * .9)) + 1e-4); w = w * (min(1.0, .35 + t * l / .9) if bare else 1.0); a = th + .10 * math.sin(zs[m] * .55 + ph) + .05 * math.sin(zs[m] * 1.7 + 2 * ph); c = C[m, :2] + (S * math.sin(a) + N * math.cos(a)) * (rho(a) * G[m] + w * .22) - V.lo[:2]; lo = np.clip(np.floor((c - w - .12) / V.h).astype(int), 0, V.n[:2]); hi = np.clip(np.ceil((c + w + .12) / V.h).astype(int) + 1, 0, V.n[:2])
            if (hi <= lo).any(): continue
            x, y = (V.h * np.arange(lo[q], hi[q]) - c[q] for q in (0, 1)); sl = (m, slice(lo[1], hi[1]), slice(lo[0], hi[0])); d = np.float32(np.hypot(x[None], y[:, None]) - w); V.W[sl] = smin(V.W[sl], d, .15 * r0); V.S[sl] = np.minimum(V.S[sl], V.W[sl])
    return V


def rim(V, i, z, g, n, deep=.40, side=(-1.0, 1.0), seed=0, w=(.055, .10), step=.085, hung=(.3, 1.9), big=1.0):
    """肋腰上勒着的一圈蜡沿：伸出来不多，沿下挂一排冰凌。烛前后两排挤着：靠肋的一排粗、高，偏着一边堆成尖；前头一排矮的、快烧没的。返回烛。"""
    e, P = around(i, z, deep, side, 25); tier(V, P, z - .55, z, seed, .12, .12, .08, .9); skirt(V, e, z + .02, g, hung, w, step, seed + 10, hang=1.4, neck=.30); o = []; peak = g.uniform(.38, .66); m = max(2, round(n * .45))
    for row, (k_, off, r, h) in enumerate(((m, .20, (.17, .30), (.55, 1.9)), (n - m, deep * .80, (.10, .17), (.16, .62)))):
        E, _ = around(i, z, off, side, 61); t = np.cumsum(g.uniform(.55, 1.45, k_ + 1)); t = (t / t[-1])[:-1]
        for j, a in enumerate(t):
            up = max(0.0, 1 - 1.7 * abs(a - peak)); q = (r[0] + (r[1] - r[0]) * up * g.uniform(.7, 1.0)) * big; c = E[int(a * 60)] + g.normal(0, .02, 2); H = (h[0] + (h[1] - h[0]) * up * g.uniform(.6, 1.0)) * big; V.candle(c[0], c[1], z - .16, q, H + .16, seed + 60 + 20 * row + j, cap=.22, taper=.05, dish=.30, q=.07, foot=.16, rough=.025, sag=.22); o.append((c[0], c[1], q, z, z + H))
    lips(V, o, g, seed + 90, (4, 8), .95, 0, .9); return o


def big(V, g, floors, seed):
    """最近那两堆上的大烛：位置、粗细照图上量的（NEAR），图外头的随便补几支。"""
    S = [q for q in standing() if q[4] in floors]; o = []
    for j, (x, y, r, h, z0, lit) in enumerate(S): z = V.top(x, y); V.candle(x, y, z - .14, r, z0 + h - z + .14, seed + j, cap=.17, taper=.03, dish=.24, q=.05, foot=.10, rough=.015, sag=.16); o.append((x, y, r, z, z0 + h))
    return o


# ---------- 一堆一堆 ----------
def heap_left(h=.029):
    """左手边最近的一堆：台阶上头两层蜡座，蜡从沿上一排排挂下来。"""
    V = Vat((-16.6, -9.0, .5), (-10.6, 8.9, 5.2), h); stone(V, (2, 3)); g = rng(3); T1 = [(-18, -9.8), (-13.55, -9.8), (-13.55, -2.0), (-13.40, 3.2), (-13.62, 6.1), (-14.6, 6.9), (-18, 7.2)]; T2 = [(-18, -9.8), (-12.86, -9.8), (-12.82, -3), (-12.72, 3.0), (-12.92, 7.0), (-13.8, 8.1), (-18, 8.6)]
    tier(V, T2, p.DADO - .4, 2.42, 1); tier(V, T1, p.DADO - .4, 3.68, 2); skirt(V, T1[1:7], 3.70, g, (.6, 1.65), seed=100); skirt(V, T2[1:7], 2.44, g, (.55, 1.50), seed=2000); C = big(V, g, (3.68, 2.42), 700); lips(V, C, g, 720, (3, 9), .9, 0, .8)
    V.blobs([(-12.52 + .25 * abs(g.normal()), y, p.DADO + .02, g.uniform(.18, .36), g.uniform(.06, .14), .12) for y in g.uniform(-8.6, 7.0, 30)] + [(-11.9 + .4 * g.normal(), g.uniform(4.6, 7.4), .69, g.uniform(.18, .4), .09, .12) for _ in range(9)]); o = [dict(x=-12.55, y=y, z=p.DADO + .10, r=g.uniform(.05, .10), L=g.uniform(.4, 1.9), dx=1, dy=g.normal(0, .3), seed=int(8000 + i), wob=.25, wide=1.7, flat=.55, hang=.12) for i, y in enumerate(g.uniform(-8.6, 7.4, 46))]; V.pour(o); return V.mesh(.17), {}


def heap_two(h=.032):
    """第二堆，挤在第四根肋脚下，一直铺到石台的地上：三层座，右边一级级矮下去。"""
    V = Vat((-17.0, 6.4, -.1), (-7.7, 16.4, 6.4), h); stone(V, (3, 4)); g = rng(11); T1 = [(-17.8, 8.6), (-14.4, 8.8), (-12.3, 8.95), (-10.7, 9.4), (-10.0, 10.6), (-10.4, 12.4), (-11.4, 14.4), (-13.0, 16.2), (-18, 16.2)]; T2 = [(-16.4, 7.5), (-12.9, 7.65), (-10.7, 7.75), (-9.75, 8.4), (-9.45, 9.7), (-10.4, 11), (-17, 11)]; T3 = [(-12, 9), (-10.6, 8.8), (-9.35, 9.6), (-8.95, 11.2), (-9.4, 13.2), (-10.8, 15.0), (-12.4, 15.4)]
    tier(V, T3, -.1, 1.30, 5); tier(V, T2, -.1, 1.14, 6); tier(V, T1, -.1, 2.50, 7); skirt(V, T1[1:8], 2.52, g, (.6, 1.7), seed=100); skirt(V, T3[1:6], 1.32, g, (.5, 1.5), seed=1500); skirt(V, T2[:5], 1.16, g, (.5, 1.35), seed=3000); B = []
    for _ in range(34): a = g.uniform(0, 1); q = np.array([np.interp(a, [0, .3, .6, 1], [-13.2, -9.7, -8.8, -10.6]), np.interp(a, [0, .3, .6, 1], [7.5, 8.1, 11.0, 15.4])]); B.append((*(q + g.normal(0, .18, 2)), .02, g.uniform(.16, .42), g.uniform(.05, .16), .12))
    V.blobs(B); C = big(V, g, (2.50, 1.14, 1.30), 650) + candles(V, [(-10.45, 11.9, .20), (-10.3, 11.1, .17), (-10.75, 13.2, .18), (-11.4, 13.9, .22), (-9.45, 11.4, .20), (-9.6, 10.4, .17), (-9.35, 12.5, .16), (-9.85, 13.4, .19), (-10.6, 14.4, .17), (-9.0, 13.9, .15), (-8.72, 12.0, .15), (-8.68, 12.8, .11), (-9.0, 10.3, .13), (-11.2, 15.6, .16), (-12.3, 15.4, .2)], g, (.45, 1.0), 60); lips(V, C, g, 900, (4, 8)); strands(V, 4, 6.6, g, 15, (.06, .13), (2.0, 5.2), 0, (-1.0, 1.0), 2.0); return V.mesh(.17), {}


def tower(i, z0, z1, rims, h, seed, n=13, foot=True):
    """挂在肋上的一道长蜡：腰上勒着几圈沿，烛立在沿上，蜡一根根贴着束柱爬到脚下，在脚下堆开。rims：[(高, 几支, 从哪边到哪边, 伸出多少)]，从下往上。"""
    C = np.array([p.wall(i, z, p.PROUD) for z in (z0, z1)]); lo, hi = C.min(0) - [2.7, 2.7, .7], C.max(0) + [2.7, 2.7, .6]; V = Vat(lo, hi, h); stone(V, (i,), z0 < 3.6); g = rng(seed); f = (h / .05) ** .5
    if foot:                                                                                              # 脚下：一股股在肋根上堆开，像一截树根
        for off, dz in ((.10, 1.7), (.30, .9), (.55, .35)): e, P = around(i, z0 + dz, off); tier(V, P, z0 - .4, z0 + dz, seed + 7, .14, .10); skirt(V, e, z0 + dz, g, (.3, dz + .5), (.055 * f, .11 * f), .11 * f, seed + 1300 + int(off * 100))
    for zz, m, sd, deep in rims: k_ = (sd[1] - sd[0]) / 2; strands(V, i, zz - .15, g, max(4, round(n * k_)), (.050 * f, .100 * f), (.55 * (zz - z0), 1.0 * (zz - z0) + .3), seed, sd); strands(V, i, zz - .1, g, max(3, round(n * .8 * k_)), (.06 * f, .12 * f), (.9, 2.8), seed, sd)
    for zz, m, sd, deep in rims: rim(V, i, zz, g, m, deep, sd, seed + int(zz * 10), w=(.052 * f, .095 * f), step=.085 * f)
    return V.mesh(.18), {}


def pyramid(i, tiers, h, seed, r=(.13, .23), keep=.20, up=2.4, zb=0.0, side=(-1.0, 1.0)):
    """肋脚下堆成尖的一堆：一层层蜡座，越往上越小，每层沿上挤着烛。tiers：[(离肋面多远, 顶多高, 几支)]，从下往上。"""
    C = p.wall(i, 0, p.PROUD); R = tiers[0][0] + 2.0; H = tiers[-1][1]; V = Vat((C[0] - R, C[1] - R, zb - .1), (C[0] + R, C[1] + R, H + up + 1.0), h); stone(V, (i,)); g = rng(seed); f = h / .06; L = []
    for j, (off, z, m) in enumerate(tiers): e, P = around(i, max(z, 0), off, side); tier(V, P, zb - .1, z, seed + j, .10, .12)
    if up > 1: strands(V, i, H + up, g, 22, (.055 * f ** .5, .12 * f ** .5), (1.0, up + 1.2), seed, side, 1.2)
    for j, (off, z, m) in enumerate(tiers):
        e, P = around(i, max(z, 0), off, side); below = tiers[j - 1][1] if j else zb; skirt(V, e, z, g, (.3, (z - below) * 1.02), (.052 * f ** .6, .10 * f ** .6), .095 * f, seed + 100 * j, hang=.4); L += candles(V, spots(P, m, g, r, .90, .62), g, (.45, 1.25), seed + 1000 + 50 * j, at=z)
    lips(V, L, g, seed + 700, (3, 7), 1.05); e, _ = around(i, 0, tiers[0][0] + .18, side, 22); V.blobs([(*(q + g.normal(0, .12, 2)), zb + .02, g.uniform(.2, .5), g.uniform(.06, .16), .14) for q in e]); return V.mesh(keep), {}


def drum(which, h=.055):
    """小露台底下那个墩子：顶上挤满了蜡烛，蜡从鼓沿上挂下去四五米。"""
    C, R, z = (p.PIER, p.PIER_R, p.PIER_TOP) if which == 0 else (p.PIER2, p.PIER2_R, p.PIER2_TOP); drop = 5.6 if which == 0 else 4.2; V = Vat((C[0] - R - 1.0, C[1] - R - 1.0, z - drop - .6), (C[0] + R + 1.0, C[1] + R + 1.0, z + 3.6), h); V.lathe(C[0], C[1], [(R * .84, z - 9), (R * .84, z - 3.6), (R * .90, z - 2.9), (R * .90, z - 1.2), (R * .92, z - .5), (R * .92, z)])
    if which == 1: V.lathe(p.PIER[0], p.PIER[1], [(p.PIER_R * .86, z - 6), (p.PIER_R * .95, z + 4)])
    g = rng(50 + which); L = []; ring = lambda q, a0, a1, n: [(C[0] + R * q * math.cos(b), C[1] + R * q * math.sin(b)) for b in np.linspace(a0, a1, n)]; a0, a1 = (-3.05, 2.1) if which == 0 else (-2.5, 1.5); T = ((1.0, z - .05, 30), (.80, z + .75, 22), (.58, z + 1.5, 15)) if which == 0 else ((1.0, z - .05, 18), (.72, z + .55, 9))
    if which == 0:
        for b in np.linspace(0, TAU, 16)[:-1]: V.lathe(p.PIER[0] + 1.75 * math.cos(b), p.PIER[1] + 1.75 * math.sin(b), [(.26, z - .3), (.22, z + 3.6)])
    for j, (q, zz, n) in enumerate(T): tier(V, ring(q, a0, a1, 40) + [tuple(C)], z - (.35 if j == 0 else .2), zz, 70 + j + 10 * which, .14, .11)
    for q, zz, l in ((.97, z - 2.3, (.5, 2.2)), (.99, z - 1.0, (.8, 3.4))): tier(V, ring(q, a0, a1, 40) + [tuple(C)], zz - .5, zz, 80 + int(q * 100), .15, .10); skirt(V, ring(q, a0, a1, 60), zz, g, l, (.065, .13), .13, 300 + int(q * 100), hang=.9)
    for j, (q, zz, n) in enumerate(T): skirt(V, ring(q, a0, a1, 60), zz, g, (.5, drop * .85) if j == 0 else (.25, .85), (.065, .13) if j == 0 else (.055, .105), .115, 600 + 100 * j, hang=.8 if j == 0 else .4); L += candles(V, spots(ring(q, a0, a1, 40) + [tuple(C)], n, g, (.13, .24), .88, .62), g, (.45, 1.1), 90 + 40 * j, at=zz)
    lips(V, L, g, 800, (3, 7)); return V.mesh(.15), {}


def table(f, z, half, deep, n, h, seed, drop=2.6, r=(.12, .24), tall=(.5, 1.4)):
    """两根肋当中、矮墙上搁着的一小摊：蜡从窗台沿上一直挂到台阶上。f：沿墙第几根（小数）。"""
    F = p.foot(f); N = p.out(f); S = A(-N[1], N[0]); o = lambda a, b: tuple(F + S * a + N * b); V = Vat((F[0] - half - 2, F[1] - half - 2, z - drop - .6), (F[0] + half + 2, F[1] + half + 2, z + tall[1] + 1.0), h); stone(V); g = rng(seed); q = h / .06; e = [o(half * math.sin(a), .55 + deep * math.cos(a)) for a in np.linspace(-1.5, 1.5, 21)]; P = e + [o(half * .8, -.4), o(-half * .8, -.4)]; tier(V, P, z - .3, z + .10, seed, .13, .08); skirt(V, e, z + .1, g, (.5, drop), (.055 * q ** .5, .11 * q ** .5), .10 * q, seed + 5, hang=.7)
    C = candles(V, spots(P, n, g, r, .9), g, lambda x, y: g.uniform(*tall) * (1.2 - .6 * min(1, math.hypot(x - F[0], y - F[1]) / (half + deep))), seed + 40); lips(V, C, g, seed + 80, (4, 8)); return V.mesh(.15), {}


def low(E, z, n, h, seed, r=(.13, .22), tall=(.35, .95), L=(.3, 1.1), box=.9):
    """地上的一小摊：一层座，沿上一圈蜡帘。E：轮廓，逆时针。"""
    E = np.asarray(E, float); V = Vat((*(E.min(0) - box), -.1), (*(E.max(0) + box), z + tall[1] + .8), h); stone(V); g = rng(seed); q = h / .06; tier(V, E, -.1, z, seed, .13, .10); skirt(V, np.vstack([E, E[:1]]), z, g, L, (.055 * q ** .5, .105 * q ** .5), .095 * q, seed + 5); C = candles(V, spots(E, n, g, r, .9), g, tall, seed + 40); lips(V, C, g, seed + 80, (4, 8)); Q = k.resample(E, .5); V.blobs([(*(a + g.normal(0, .15, 2)), .02, g.uniform(.2, .45), g.uniform(.05, .13), .12) for a in Q]); return V.mesh(.16), {}


def spill(h=.026):
    """栏杆根上那一滩：谁在石槛上点过几支，烧没了，只剩三个浅浅的蜡底，蜡顺着石槛淌到地上，摊成几根手指。"""
    x = p.rail_x(.9); V = Vat((x - 2.2, -.9, -.1), (x + .5, 3.0, .75), h); V.box((-20, -20, -5), (20, 20, 0)); V.lathe(x, .9, [(.19, -.1), (.19, .95)]); V.box((x - .13, -5, -.2), (x + .13, 8, .13)); g = rng(77); Q = [(x - .02, .34, .13), (x - .03, 1.42, .11), (x - .02, 1.85, .10), (x - .03, -.05, .09)]; C = candles(V, Q, g, (.05, .13), 9, .10, .34, .05, .7); V.blobs([(x - .28 - .3 * g.random(), y, .0, g.uniform(.14, .30), g.uniform(.04, .08), .10) for y in np.linspace(-.2, 2.1, 9)]); o = []
    for i in range(46): c = Q[int(g.choice(4, p=(.36, .30, .2, .14)))]; a = math.radians(g.normal(188, 34)); b = c[1] + g.normal(0, .16); o.append(dict(x=x - .10, y=b, z=.16, r=g.uniform(.030, .066), L=g.uniform(.35, 1.75) * (1.2 - .5 * abs(math.degrees(a) - 188) / 60), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a) * 1.6, by=math.sin(a) * 1.6, seed=i, wob=.5, wide=1.6, flat=.60, tip=.45, neck=.2, k=.022))
    V.pour(o); return V.mesh(.25), {}


JOBS = {'左堆': heap_left, '二堆': heap_two,
        '蜡塔_3': lambda: tower(3, 4.4, 12.2, [(9.3, 11, (-.85, 1.0), .42)], .045, 14, foot=False), '蜡塔_4': lambda: tower(4, 5.0, 17.6, [(8.6, 6, (-1.0, -.05), .36), (12.3, 8, (-.25, 1.0), .46), (14.4, 11, (-.50, 1.0), .40)], .047, 4, foot=False),
        '蜡塔_5': lambda: tower(5, 1.36, 12.2, [(5.4, 7, (-1.0, .3), .44), (8.8, 11, (-1.0, 1.0), .42)], .055, 24), '间_4': lambda: table(4.42, p.SILL, 1.0, .55, 7, .065, 44, 2.1, (.13, .24), (.7, 2.4)), '堆_5': lambda: low([(-12.4, 20.9), (-10.7, 20.7), (-9.9, 21.6), (-9.9, 23.4), (-10.8, 24.2), (-12.6, 23.8)], 1.05, 14, .05, 34),
        '间_5': lambda: table(5.40, p.SILL, 1.1, .6, 8, .075, 54, 2.2, (.14, .26), (.9, 3.4)), '尖堆_6': lambda: pyramid(6, [(2.1, 1.4, 20), (1.50, 2.7, 22), (.95, 4.1, 17), (.40, 5.6, 9)], .048, 64), '蜡塔_6': lambda: tower(6, 5.0, 13.4, [(9.8, 10, (-1.0, 1.0), .42)], .070, 74, foot=False), '堆_6': lambda: low([(-10.0, 27.0), (-8.5, 26.6), (-7.9, 27.6), (-8.4, 28.8), (-9.8, 28.8)], .9, 8, .055, 66),
        '间_6': lambda: table(6.45, p.SILL, 1.0, .55, 6, .095, 124, 2.3, (.15, .26), (.8, 2.4)), '尖堆_7': lambda: pyramid(7, [(2.9, 1.5, 20), (2.10, 3.0, 22), (1.35, 4.6, 17), (.7, 6.2, 11), (.25, 7.6, 5)], .058, 84), '尖堆_8': lambda: pyramid(8, [(2.7, 1.6, 14), (1.8, 3.2, 16), (1.0, 5.0, 11), (.4, 6.6, 6)], .070, 94), '尖堆_9': lambda: pyramid(9, [(2.4, 1.6, 12), (1.5, 3.4, 11), (.7, 5.2, 7)], .085, 104), '尖堆_1': lambda: pyramid(1, [(1.55, 2.5, 16), (1.0, 3.7, 14), (.5, 5.0, 9)], .055, 114, (.14, .25), up=.6, zb=1.36, side=(-1.0, .9)),
        '墩_0': lambda: drum(0), '墩_1': lambda: drum(1), '柱脚': spill}


def key(n): src = ''.join(inspect.getsource(x) for x in (JOBS[n], heap_left if n == '左堆' else heap_two if n == '二堆' else spill if n == '柱脚' else drum if n[0] == '墩' else pyramid if n[0] == '尖' else tower if n[:2] == '蜡塔' else table if n[0] == '间' else low, soil, ribbed, stone, tier, skirt, spots, candles, level, lips, around, rho, strands, rim, big)); return hashlib.md5((src if '<lambda>' not in repr(JOBS[n]) else src.replace(inspect.getsource(JOBS[n]), '') + repr([c.co_consts for c in (JOBS[n].__code__,)]) + repr([x.co_consts for x in JOBS[n].__code__.co_consts if hasattr(x, 'co_consts')])).encode() + repr([p.RIB, walk.EDGE.tolist(), p.FLARE.tolist(), p.PIER.tolist(), p.PIER2.tolist()]).encode()).hexdigest()[:12]
def work(n):
    t = time.time(); m, _ = JOBS[n](); V, Q, T, K = m.arrays(); path = f'{STORE}/{n}.pkl'; pickle.dump((key(n), V.astype(np.float32), T.astype(np.int32)), open(path, 'wb'), 4); return n, len(T), round(time.time() - t, 1)
def fresh(n):
    try: return pickle.load(open(f'{STORE}/{n}.pkl', 'rb'))[0] == key(n)
    except Exception: return False


# ---------- 单支的大蜡烛 ----------
# 左边两堆上最近的那些：(图上烛口的列, 行, 宽几个像素, 立在多高的座上, 点着没有)。照概念图量的
NEAR = [(8, 380, 30, 3.68, 1), (46, 381, 37, 3.68, 1), (20, 407, 22, 3.68, 0), (38, 407, 21, 3.68, 1), (76, 413, 29, 3.68, 1), (55, 425, 20, 3.68, 0), (-20, 396, 30, 3.68, 1), (107, 456, 20, 2.42, 1), (131, 449, 22, 2.42, 1), (152, 463, 22, 2.42, 1), (120, 477, 18, 2.42, 1), (134, 488, 13, 2.42, 0), (95, 470, 16, 2.42, 0), (165, 480, 14, 2.42, 0),
        (217, 465, 23, 2.50, 1), (240, 477, 20, 2.50, 1), (257, 466, 21, 2.50, 0), (216, 485, 18, 2.50, 1), (278, 481, 18, 2.50, 0), (190, 484, 18, 2.50, 0), (176, 492, 14, 2.50, 0), (296, 490, 13, 2.50, 0), (308, 497, 13, 2.50, 1), (201, 529, 25, 1.14, 1), (221, 530, 17, 1.14, 1), (247, 528, 19, 1.14, 1), (230, 541, 12, 1.14, 1), (265, 536, 15, 1.14, 0), (182, 538, 13, 1.14, 0), (312, 506, 14, 1.30, 0), (325, 507, 13, 1.30, 1), (337, 521, 12, 1.30, 0), (300, 520, 12, 1.30, 0)]


def flame(h, lean, n=7):
    """一朵火，被风压得往一边歪。"""
    t = np.r_[0, .05, .18, .36, .56, .76, .90, 1.0]; R = h * .20 * np.sqrt(np.clip(t, .02, 1)) * (1 - t) ** .8 * 1.95; g = lathe(np.c_[np.maximum(R, 1e-4), t * h], n, close=True); return M().put(g, lambda V: V + np.c_[lean[0] * V[:, 2] ** 1.5 / math.sqrt(h), lean[1] * V[:, 2] ** 1.5 / math.sqrt(h), 0 * V[:, 2]])


def stand(u, v, w, z0):
    """图上那支烛立在哪：在它那层座的面上找一处，让烛口、粗细都对得上图。"""
    best = None
    for y in np.arange(1.5, 13.6, .05):
        q = p.on(u, v, y=y); r = w / 2 * p.depth(q) / p.F; h = q[2] - z0
        if not (.35 < h < 2.6): continue
        c = abs(math.log(h / (1.05 if z0 > 3 else .95))) + abs(math.log(max(r, .05) / .28)) * .3 + (9 if q[0] > (-13.75 if z0 > 3.5 else -13.15 if z0 > 2.4 and y < 7.3 else -9.6) else 0) + (4 if z0 > 3 and y > 5.9 else 0) + (3 if z0 == 2.42 and not 3 < y < 7.4 else 0) + (3 if z0 == 2.50 and not 9.2 < y < 13.5 else 0) + (3 if z0 == 1.14 and not 7.9 < y < 9.6 else 0)
        if best is None or c < best[0]: best = (c, q[0], y, r, h)
    return best


_S = None
def standing():
    """[(x, y, 半径, 高, 座有多高, 点着没有)]：图上量的那些，加上图外头那几米随便立的（横着走的时候看得到）。"""
    global _S
    if _S is None:
        _S = []; g = rng(8)
        for i, (u, v, w, z0, lit) in enumerate(NEAR):
            b = stand(u, v, w, z0)
            if b is None: print('没地方立', i, u, v)
            else: _S.append((b[1], b[2], b[3], b[4], z0, lit))
        for i in range(90):
            y = g.uniform(-8.5, 6.4); z0, x = (3.68, g.uniform(-15.9, -13.95)) if g.random() < .7 else (2.42, g.uniform(-13.30, -13.08)); r = g.uniform(.14, .32) if z0 > 3 else g.uniform(.09, .14)
            if any(math.hypot(x - q[0], y - q[1]) < r + q[2] + .05 for q in _S) or (y > 1.2 and x > -14.3 and z0 > 3): continue
            _S.append((x, y, r, r * g.uniform(2.2, 4.6), z0, int(g.random() < .5)))
    return _S


def fires():
    """火苗和芯。"""
    f, s, at, g = M(), M(), [], rng(9)
    for x, y, r, h, z0, lit in standing():
        if lit: at.append((x, y, z0 + h - .10 * r, .26 + .30 * r))
    for x, y, z, h in at: lean = (g.uniform(.10, .28), g.uniform(-.12, .06)); f.put(flame(h * .72, lean), k.move((x, y, z + h * .10))); s.put(tube([(x, y, z - .10), (x, y, z + h * .06), (x + lean[0] * .1, y, z + h * .20)], [.018, .015, .009], 4))
    return f, s, np.array(at)


def crumbs(V, T, small=.18):
    """去掉挂不住的小碎粒：连在一起还不到 18 厘米大的。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n, l = connected_components(coo_matrix((np.ones(2 * len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(len(V),) * 2), directed=False); lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9); np.minimum.at(lo, l, V); np.maximum.at(hi, l, V); return T[((hi - lo).max(1) >= small)[l[T[:, 0]]]]


def parts():
    o = {}
    for n in JOBS:
        if not os.path.exists(f'{STORE}/{n}.pkl'): continue
        _, V, T = pickle.load(open(f'{STORE}/{n}.pkl', 'rb')); T = crumbs(V, T); o['蜡_' + n] = Part('蜡', [(M().add(V.astype(float), T), '蜡')])
    f, s, at = fires(); q = o['烛火'] = Part('蜡', [(f, '火'), (s, '芯')]); q.fires = at; return o


if __name__ == '__main__':
    os.makedirs(STORE, exist_ok=True); import flow; flow._lib(); todo = [n for n in JOBS if (not sys.argv[1:] or n in sys.argv[1:]) and (sys.argv[1:] or not fresh(n))]; t = time.time()
    with mp.get_context('fork').Pool(4) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=1): print(*r, flush=True)
    print('合计', round(time.time() - t, 1), 's')
