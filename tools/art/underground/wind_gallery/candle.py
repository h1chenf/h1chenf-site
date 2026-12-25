"""蜡：蜡烛一层层挤在肋脚下，烧化了从沿上淌下来，冻成一根根并着的指头。
皮是拿 melt.py 的格子化出来的：座、沿、挂下来的一根根、脚下的疙瘩、贴着柱淌的几道，挨着就连成一片。
左边最近那两堆上的大烛，位置和粗细照图上量的（NEAR）。人走的那条线上不放蜡。"""
import math, numpy as np
import plan as p, kit as k, ribs, walk
from kit import ss, unit, fbm
from melt import Melt
A = p.A; TAU = 2 * math.pi


# ---------- 蜡烛 ----------
def candle(x, y, z, r, h, seed, n=16):
    """一支：底下化开一圈，侧面淌着几道，口上凹进去、沿歪着。"""
    g = k.rng(seed); a = np.linspace(0, TAU, n + 1); lean = g.normal(0, .025, 2); rows = [(-.10, .70), (.03, 1.08), (h * .40, 1.0), (h - .09 * r, .985), (h, .90), (h - .12 * r, .72), (h - .22 * r, .001)] if n < 11 else [(-.12, .70), (.03, 1.08), (.14, 1.01), (h * .55, 1.0), (h - .10 * r, .985), (h - .02 * r, .95), (h, .86), (h - .10 * r, .74), (h - .22 * r, .001)]; Z, R = np.array(rows).T; bump = np.zeros(n + 1); sag = .13 * r * np.cos(a - g.uniform(0, TAU)) + .05 * r * np.cos(3 * a + g.uniform(0, TAU)); X = np.outer(R * r, np.cos(a)), np.outer(R * r, np.sin(a)), np.outer(Z, np.ones(n + 1)); lip = ss(h * .5, h, Z)[:, None] * sag; D = np.zeros((len(Z), n + 1))
    for _ in range(int(g.integers(2, 5))): c, w, l = g.uniform(0, TAU), g.uniform(.16, .34), g.uniform(.25, 1.0); q = np.abs((a - c + np.pi) % TAU - np.pi); D += (.10 * np.exp(-(q / w) ** 2))[None] * (ss(h * (1 - l) - .08, h * (1 - l) + .06, Z) * (Z <= h))[:, None]
    D[:, -1] = D[:, 0]; V = np.stack([X[0] * (1 + D * (R[:, None] > .8)) + x + lean[0] * Z[:, None], X[1] * (1 + D * (R[:, None] > .8)) + y + lean[1] * Z[:, None], X[2] + lip + z], -1); m = k.grid(V); W, F, _ = m.tris(); c = V[3, :-1].mean(0); f = np.cross(W[F[:, 1]] - W[F[:, 0]], W[F[:, 2]] - W[F[:, 0]]); return k.grid(V if (f * (W[F].mean(1) - c)).sum() > 0 else V[:, ::-1], np.repeat(np.maximum(h - Z, 0), n + 1))
def inside(P, q): a, b = P, np.roll(P, -1, 0); return bool(np.count_nonzero(((a[:, 1] > q[1]) != (b[:, 1] > q[1])) & (q[0] < (b[:, 0] - a[:, 0]) * (q[1] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0])) % 2)
def spots(P, n, g, r, gap=.96, rim=None):
    """在轮廓里挑 n 处立烛，互相不挤。rim：离沿多远以内，烛多半挤在沿上。返回 [(x, y, 半径)]。"""
    from scipy.spatial import cKDTree
    P = np.asarray(P, float); E = cKDTree(p.resample(np.vstack([P, P[:1]]), .05)); o = []; lo, hi = P.min(0), P.max(0)
    for _ in range(n * 60):
        if len(o) >= n: break
        q = g.uniform(lo, hi); a = g.uniform(*r); d = E.query(q)[0]
        if not inside(P, q) or d < a + .06 or (rim and d > rim) or any(math.hypot(q[0] - x, q[1] - y) < (a + b) * gap for x, y, b in o): continue
        o.append((*q, a))
    return o


# ---------- 贴着肋的 ----------
def halo(i, z, off=0.0, side=(-1.0, 1.0), n=41):
    """绕着第 i 根肋朝外的半圈，离那束柱 off 米。side：从哪边到哪边。返回 (点 (x, y), 朝外)。"""
    C = p.wall(i, z, 0); N, _, S = p.facing(float(i), z); N, S = unit(N[:2]), unit(S[:2]); G = float(ribs.girth(np.array(z), i)); a = np.linspace(side[0], side[1], n) * 1.5; wide = (1.0 + .36 * ss(17.5, 12.5, z) + .36 * ss(9.0, 4.0, z)) * G + off; deep = p.PROUD + .84 * G + off; q = np.sin(a) * wide; o = np.abs(np.cos(a)) ** .75 * (deep + .1) - .1; return C[:2] + S * q[:, None] + N * o[:, None], N, S
_SEC = []
def shape():
    """那束柱的截面，换成 (朝哪个角, 多远)。"""
    if not _SEC: q = ribs.section(.004) - A(0, -.75); a = np.arctan2(q[:, 0], q[:, 1]); o = np.argsort(a); t = np.linspace(-1.42, 1.42, 285); _SEC.extend((t, np.interp(t, a[o], np.hypot(*q.T)[o])))
    return _SEC
def trunk(i, z):
    """第 i 根肋在高 z 处：(中线, 顺着墙, 朝外, 多粗)。"""
    z = np.asarray(z, float); zf = ribs.fork(i); q = ss(zf - .8, zf + 4.5, z); N, _, S = p.facing(np.full(z.shape, float(i)), z); return p.wall(i, z, p.PROUD) - N * (.50 * q)[..., None], S, N, ribs.girth(z, i) * (1 - .52 * q)
def skin(i, t, z, off=0.0):
    """贴着那束柱的点：朝哪个角 t（弧度，0 是正前方）、多高 z、离石头 off 米。"""
    t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); C, S, N, G = trunk(i, z); r = np.interp(t, *shape()) * G + off; return C + S * (np.sin(t) * r)[..., None] + N * (np.cos(t) * r - .75 * G)[..., None]
def buried(i):
    """这些点是不是陷在那束柱里头。"""
    z = np.linspace(-1, 30, 125); C, S, N, G = trunk(i, z); at = lambda X, h: np.stack([np.interp(h, z, X[..., j]) for j in range(3)], -1)
    def f(V): d = V - at(C, V[:, 2]); g = np.interp(V[:, 2], z, G); x, y = (d * at(S, V[:, 2])).sum(1), (d * at(N, V[:, 2])).sum(1) + .75 * g; t = np.arctan2(x, y); return (np.abs(t) < 1.40) & (np.hypot(x, y) < np.interp(t, *shape()) * g - .03)
    return f


# ---------- 一堆一堆 ----------
def ground(x, y): """石台和台阶有多高。"""; from scipy.spatial import cKDTree; E = ground.E; t = ground.t; d, i = ground.T.query((x, y)); side = t[i, 0] * (y - E[i, 1]) - t[i, 1] * (x - E[i, 0]) > 0; return min(math.floor(d / p.STEP_D) + 1, p.STEP_N) * p.STEP_H if side else 0.0
def _prep(): from scipy.spatial import cKDTree; ground.E = p.resample(p.EDGE, .1); ground.t = unit(np.gradient(ground.E, axis=0)); ground.T = cKDTree(ground.E)
_prep()


class Heap:
    """一堆蜡：几张皮、几支烛、几朵火。near：离镜头最近的时候有多近（1 最近），远的少用点面。"""
    def __init__(s, seed, near=1.0, box=None, h=None): s.m, s.c, s.fire, s.wick, s.seed, s.near, s.g = k.M(), k.M(), [], k.M(), seed, near, k.rng(seed); s.w = Melt(*box, h or .046 / near ** .6, seed) if box else None
    def add(s, V, F): s.m.add(V, F); return s
    def done(s, tris, cut=None): return s.add(*s.w.mesh(tris, cut=cut))
    def stand(s, S, z, h, lit=.35):
        """在 S 这几处立烛。h：高矮，(低, 高) 或 (x, y, 粗) → 高。"""
        for x, y, r in S: H = h(x, y, r) if callable(h) else s.g.uniform(*h); s.one(x, y, z, r, H, s.g.random() < lit)
        return s
    def one(s, x, y, z, r, h, lit):
        s.seed += 1; s.c.put(candle(x, y, z, r, h, s.seed, int(np.clip(17 * s.near ** 1.2 * (r / .22) ** .6, 6, 24)))); t = z + h - .22 * r
        if s.w: s.w.blob((x, y, z + .01), (r * 1.36, r * 1.36, .06 + .22 * r), .07)          # 脚下化开一圈，和座连着
        if s.near > .45: a = np.linspace(0, TAU, 5); s.wick.put(k.grid(np.stack([np.stack([x + q * np.cos(a), y + q * np.sin(a), np.full(5, t + e)], -1) for q, e in ((.013, -.02), (.011, .07), (.002, .11))])))
        if lit: s.fire.append((x, y, t + .08, .24 + .34 * r))
        return s
    def streaks(s, i, z, foot, sd=(-1.0, 1.0), up=2.0, fat=(.055, .12), step=.20, long=.62):
        """贴着第 i 根肋淌的：从 z 一道道挂到 foot，z 上头往上收成一个尖。long：几成一直淌到底。"""
        g = s.g; a0, a1 = sd[0] * 1.28, sd[1] * 1.28; m = 1.30 * float(trunk(i, A(z))[3][0]); T = np.arange(a0, a1, step / m)
        for c in T + g.uniform(-.3, .3, len(T)) * step / m:
            l = z - foot if g.random() < long else min(z - foot, 4.5) * g.uniform(.2, .75); q = np.linspace(0, 1, max(4, int(l / .28))); r = g.uniform(*fat) * (1.35 if g.random() < .2 else 1); ph = g.uniform(0, 9); h = z + .05 - l * q; R = r * (1.0 - .42 * ss(.0, .45, q) + .14 * np.sin(h * 2.7 + ph) + (.45 * ss(1.2, .1, h - foot) if l > z - foot - .1 else 0)); R[-1] = r * .8; s.w.run(skin(i, np.clip(c + (.05 * np.sin(h * .8 + ph) + .02 * np.sin(h * 2.6 + ph)) * ss(0, .3, q), -1.38, 1.38), h, .15 * R), R, .09)
        if up > .2:
            k0 = g.uniform(.35, .65) * (a1 - a0) + a0
            for c in np.linspace(a0 + .06, a1 - .06, max(4, int((a1 - a0) * m / .19))): e = 1 - min(1, abs(c - k0) / (.62 * (a1 - a0))); t = up * (.12 + .88 * e ** 1.5) * g.uniform(.75, 1.0); q = np.linspace(0, 1, max(3, int(t / .22))); ph = g.uniform(0, 9); s.w.run(skin(i, c + .09 * (k0 - c) * (1 - q) + .03 * np.sin(q * 7 + ph), z + t * (1 - q), .02), (.05 + (.15 + .08 * e) * q ** 1.2 + .02 * np.sin(q * t * 5 + ph)) * g.uniform(.8, 1.2), .12)
        return s


def ring_(i, z, off, side=(-1.0, 1.0), n=41): e, N, S = halo(i, z, off, side, n); return e, np.vstack([e, e[-1] - N * (.5 + off), e[0] - N * (.5 + off)])
def around(i, z0, z1, off, side=(-1.0, 1.0)):
    """第 i 根肋从 z0 到 z1、连着伸出去的 off 米，装得下的一个盒子。"""
    q = np.vstack([np.c_[halo(i, h, off + .30, side)[0], np.full(41, h)] for h in np.linspace(max(z0, .1), z1, 8)]); lo, hi = q.min(0), q.max(0); return A(lo[0], lo[1], z0 - .1), A(hi[0], hi[1], z1 + .2)
def left():
    """左手边最近的一堆：台阶上头两层座，蜡满出来，一级一级往下淌。"""
    s = Heap(3, 1.0, ((-15.2, -10.0, -.1), (-7.9, 8.4, 3.95)), .050); w, g = s.w, s.g; T1 = np.array([(-13.55, -9.8), (-13.55, -2.0), (-13.40, 3.2), (-13.62, 6.1), (-14.6, 6.9), (-15.3, 7.1)]); T2 = np.array([(-12.86, -9.8), (-12.82, -3), (-12.72, 3.0), (-12.92, 7.0), (-13.8, 8.1), (-15.3, 8.4)]); a, b = (np.vstack([q[:1], p.curve(q, 40)[1:]]) for q in (T1, T2)); back = [(-15.3, -9.8)]
    w.tier(b, np.vstack([b, back]), 2.42, ground, (.40, 1.6), (.075, .150), .16, step=.115); w.lumps(b, ground, (.08, .24), .14, (.0, .42)); w.tier(a, np.vstack([a, back]), 3.68, 2.42, (.35, 1.2), (.070, .145), .16, step=.115); w.lumps(a, 2.42, (.05, .12), .2, (.0, .16))
    for y0, y1, n in ((-9.3, -8.2, 2), (-7.4, -5.6, 4), (-4.6, -3.9, 1), (-3.1, -1.4, 4), (-.4, 1.2, 3), (1.7, 2.3, 1), (2.8, 4.9, 4), (5.6, 7.0, 3)):          # 一道道翻过台阶的沿：n，最远的那几道淌过几级
        for y in np.arange(y0, y1, .105): e = 1 - abs(2 * (y - y0) / (y1 - y0) - 1); rill(w, y + g.uniform(-.06, .06), max(.25, n * (.20 + .80 * e ** .7) * g.uniform(.25, 1.05)), g.uniform(.030, .064) * (1.4 if g.random() < .15 else 1))
    [s.one(x, y, z0, r, h, lit) for x, y, r, h, z0, lit in standing() if y < 7.6 and z0 > 2.4 and z0 != 2.50]; return s.done(52000, lambda V: V[:, 2] < np.array([ground(*q) for q in V[:, :2]]) - .05)
def rill(w, y, n, r):
    """一道蜡从上头那层座脚下出来，顺着台阶翻过 n 级（可以停在半级上）。"""
    g = w.g; D, H, X = p.STEP_D, p.STEP_H, p.STEP_X; Q = [(X - 3 * D - .55, 4 * H + .02)]
    for j in range(3, -1, -1): Q += [(X - j * D - .12, (j + 1) * H + .025), (X - j * D + .03, (j + 1) * H - .01), (X - j * D + .055, (j + 1) * H - .13), (X - j * D + .05, j * H + .10), (X - j * D + .16, j * H + .025)]
    Q = A(*Q); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; L = .45 + (n * (D + H)); e = np.linspace(0, min(L, u[-1]), max(4, int(L / .07))); q = np.stack([np.interp(e, u, Q[:, i]) for i in (0, 1)], 1); v = e / e[-1]; R = r * (1.1 - .35 * v + .12 * np.sin(e * 6 + y * 9)); R[-3:] *= (1.0, 1.15, 1.25); w.run(np.c_[q[:, 0], y + .05 * np.sin(e * 2.3 + y * 7) * v, q[:, 1]], R, .07)
def two():
    """第二堆，挤在第四根肋脚下，一直铺到石台的地上：三层座，右边一级级矮下去。"""
    s = Heap(11, 1.0, ((-16.9, 7.0, -.1), (-8.2, 17.2, 7.4)), .052); w = s.w; c = lambda K: p.curve(np.array(K, float), 30); T1 = c([(-16.8, 8.6), (-14.4, 8.8), (-12.3, 8.95), (-10.7, 9.4), (-10.0, 10.6), (-10.4, 12.4), (-11.4, 14.4), (-13.0, 16.2), (-15.5, 17)]); T2 = c([(-16.4, 7.5), (-12.9, 7.65), (-10.7, 7.75), (-9.75, 8.4), (-9.45, 9.7), (-10.4, 11)]); T3 = c([(-10.6, 8.8), (-9.35, 9.6), (-8.95, 11.2), (-9.4, 13.2), (-10.8, 15.0), (-12.4, 15.9), (-14, 16.6)])
    w.tier(T2, np.vstack([T2, [(-16.4, 11)]]), 1.14, ground, (.35, 1.1), (.070, .140), .14, step=.115); w.tier(T3, np.vstack([T3, [(-14, 9)]]), 1.30, ground, (.35, 1.2), (.070, .145), .14, step=.115); w.lumps(T2, ground, (.10, .26), .16, (.0, .42)); w.lumps(T3, ground, (.10, .28), .16, (.0, .45)); w.tier(T1, np.vstack([T1, [(-17, 16)]]), 2.50, 1.2, (.35, 1.2), (.070, .145), .15, step=.115); w.lumps(T1, 1.22, (.05, .12), .2, (.0, .16)); [s.one(x, y, z0, r, h, lit) for x, y, r, h, z0, lit in standing() if z0 in (2.50, 1.14, 1.30)]
    s.stand([(-10.45, 11.9, .20), (-10.3, 11.1, .17), (-10.75, 13.2, .18), (-11.4, 13.9, .22)], 2.5, (.5, 1.0)); s.stand([(-9.45, 11.4, .20), (-9.6, 10.4, .17), (-9.35, 12.5, .16), (-9.85, 13.4, .19), (-10.6, 14.4, .17), (-9.3, 11.9, .12), (-11.5, 15.2, .16)], 1.30, (.4, .95)); old = [(x, y, r) for x, y, r, h, z0, _ in standing() if z0 == 2.50]; more = [q for q in spots(np.vstack([T1, [(-17, 16)]]), 46, s.g, (.11, .24), 1.15) if q[1] > 9.6 and math.hypot(q[0] + 14.4, q[1] - 12.4) > 1.5 and all(math.hypot(q[0] - x, q[1] - y) > q[2] + r + .06 for x, y, r in old)]; s.stand(more, 2.5, lambda x, y, r: r * s.g.uniform(2.0, 4.6)); [w.blob((x + s.g.normal(0, .2), y + s.g.normal(0, .2), 2.47), (s.g.uniform(.4, .8), s.g.uniform(.4, .8), s.g.uniform(.08, .16)), .12) for x, y, _ in more[::2]]          # 上头那层后半边：人爬到楼梯上往回看得见
    s.streaks(4, 3.6, 2.4, up=3.4); bury = buried(4); return s.done(40000, lambda V: (V[:, 2] < np.array([ground(*q) for q in V[:, :2]]) - .05) | bury(V))
def rim(s, i, z, count, side, deep, hang=(.25, 1.5), big=1.0):
    """肋腰上勒着的一圈蜡沿：一坨坨鼓着，高高低低，沿下挂一排，烛前后两排挤着，偏着一边堆成尖。"""
    q = s.near ** -.4; g = s.g; w = s.w; e, u = k.even(ring_(i, z, deep, side)[0], .05); ph = g.uniform(0, 99); dip = lambda c: .17 * k.noise1(np.atleast_1d(c / .85 + ph), 5)[0] + .07 * k.noise1(np.atleast_1d(c / .28 + ph), 6)[0]
    for off, r0, r1, step in ((deep, .085, .155, .15), (deep * .45, .17, .26, .24), (0.0, .16, .24, .26)):          # 外沿、当中、贴着柱的三圈，一坨压着一坨
        f, v = k.even(halo(i, z, off, side)[0], step)
        for c, x in zip(v, f): r = g.uniform(r0, r1) * q ** .5; w.blob((*(x + g.normal(0, .035, 2)), z - .55 * r + dip(c * u[-1] / v[-1]) * (.4 + .6 * off / deep) + g.uniform(-.03, .03)), (r * 1.2, r * 1.2, r * (1.0 if off else 1.5)), .11)
    w.fringe(k.even(ring_(i, z, deep + .085, side)[0], .05)[0], z - .02, z - hang[1] - .5, hang, (.036 * q, .085 * q), .062 * q, 1.0, .05, dip); peak = g.uniform(.38, .66); m = max(2, round(count * .45))
    for t in np.linspace(side[0], side[1], 9)[1:-1]: c = halo(i, z, deep * .4, side, 61)[0][int((t - side[0]) / (side[1] - side[0]) * 60)]; w.blob((*c, z - .36), (deep * .85, deep * .85, .34), .16)          # 沿底下鼓着的一兜，收进柱里
    for row, (k_, off, r, h) in enumerate(((m, .16, (.17, .29), (.5, 1.7)), (count - m, deep * .74, (.10, .17), (.16, .6)))):
        E = halo(i, z, off, side, 61)[0]; t = np.cumsum(g.uniform(.55, 1.45, k_ + 1)); t = (t / t[-1])[:-1]
        for a in t: up = max(0.0, 1 - 1.7 * abs(a - peak)); q = (r[0] + (r[1] - r[0]) * up * g.uniform(.7, 1.0)) * big; c = E[int(a * 60)] + g.normal(0, .02, 2); s.one(c[0], c[1], z - .04, q, (h[0] + (h[1] - h[0]) * up * g.uniform(.6, 1.0)) * big, g.random() < .3)
def tower(i, foot, rims, seed, near, up=None, tris=4400):
    """挂在肋上的一道长蜡：腰上勒着几圈沿，烛立在沿上；沿底下一道道贴着那束柱淌到脚下，沿上头收成一个尖。rims：[(高, 几支, 从哪边到哪边, 伸出多少)]；up：每圈沿上头的尖有几米高。"""
    up = up or [3.0] * len(rims); s = Heap(seed, near, around(i, foot, max(z + u for (z, *_), u in zip(rims, up)), max(r[3] for r in rims)))
    for (z, m, sd, deep), u in zip(rims, up): s.streaks(i, z - .15, foot, sd, u, tuple(x * near ** -.3 for x in (.06, .14)), .16 * near ** -.4); rim(s, i, z, m, sd, deep)
    return s.done(tris * len(rims), buried(i))
def pyramid(i, tiers, seed, near, r=(.095, .20), up=2.4, zb=0.0, side=(-1.0, 1.0), tris=1850):
    """肋脚下堆成尖的一堆：一层层座，越往上越小。tiers：[(离那束柱多远, 顶多高, 几支)]，从下往上。"""
    top = tiers[-1][1]; s = Heap(seed, near, around(i, zb, top + max(up, .3), max(q[0] for q in tiers) + .25, side)); f = near ** -.5
    for j, (off, z, m) in enumerate(tiers): e, P = ring_(i, max(z, .2), off, side); low = tiers[j - 1][1] if j else zb; ph = s.g.uniform(0, 99); dip = lambda c: .13 * k.noise1(np.atleast_1d(c / 1.1 + ph), 5)[0]; s.w.tier(e, P, z, low, ((z - low) * .35, (z - low) * .95), (.060 * f, .125 * f), .16, step=.125 * f, wavy=dip); s.w.lumps(e, low, *(((.10 * f, .24 * f), .22 * f, (.0, .4)) if j == 0 else ((.09 * f, .19 * f), .20 * f, (-.05, .22)))); s.stand(spots(P, round(m * 1.7), s.g, tuple(x * f ** .5 for x in r), .90, .70), z, (.32, 1.15))
    up > 1 and s.streaks(i, top + .1, top - .2, side, up); return s.done(tris * len(tiers), buried(i))
def table(at, half, deep, count, seed, near, drop=2.4, r=(.13, .25), tall=(.6, 1.9)):
    """两根肋当中、窗台上搁着的一小摊：蜡从窗台沿上一直挂到台阶上。at：沿墙第几根（小数）。"""
    F = p.foot(at); N = p.out(at); S = A(-N[1], N[0]); a = np.linspace(-1.5, 1.5, 31); e = F + S * (half * np.sin(a))[:, None] + N * (.62 + deep * np.cos(a))[:, None]; P = np.vstack([e, F + S * half * .8 - N * .1, F - S * half * .8 - N * .1]); z = p.SILL + .12; s = Heap(seed, near, ((*(P.min(0) - .35), z - drop - .1), (*(P.max(0) + .35), z + .3))); s.w.tier(e, P, z, z - drop, (.3, drop * .95), (.045, .10), body=False, much=1.0); s.stand(spots(P, count, s.g, r, .9), z, lambda x, y, q: s.g.uniform(*tall) * (1.15 - .5 * min(1, math.hypot(x - F[0], y - F[1]) / (half + deep)))); return s.done(3200)
def low(E, z, count, seed, near):
    """地上的一小摊：一层座，沿上一圈蜡帘。E：轮廓。"""
    e = p.curve(np.vstack([E, E[:1]]).astype(float), 60); a = e[:-1]; area = (a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]).sum(); e = e if area > 0 else e[::-1]; s = Heap(seed, near, ((*(e.min(0) - .75), -.1), (*(e.max(0) + .75), z + .3))); s.w.tier(e, e[:-1], z, ground, (.25, z), (.065, .135)); s.w.lumps(e, ground, (.10, .24), .18, (.0, .42)); s.stand(spots(e[:-1], count, s.g, (.14, .24), .92), z, (.35, .95)); return s.done(4600, lambda V: V[:, 2] < -.04)
def drum(which, near):
    """小露台底下那个墩子：顶上堆成一座小山，挤满了蜡烛；蜡翻过鼓沿，一道挨一道挂下去五六米。"""
    C, R, z = (p.PIER, p.PIER_R, p.PIER_TOP) if which == 0 else (p.PIER2, p.PIER2_R, p.PIER2_TOP); a0, a1 = (-3.05, 2.1) if which == 0 else (-2.6, 1.6); up, n, deep = (2.0, 165, 6.2) if which == 0 else (1.1, 48, 5.0); ring = lambda q: np.c_[C[0] + R * q * np.cos(np.linspace(a0, a1, 60)), C[1] + R * q * np.sin(np.linspace(a0, a1, 60))]; full = np.c_[C[0] + R * np.cos(np.linspace(0, TAU, 49)[:-1]), C[1] + R * np.sin(np.linspace(0, TAU, 49)[:-1])]; s = Heap(50 + which, near, ((*(C - R - .4), z - deep - .3), (*(C + R + .4), z + (3.8 if which == 0 else up + .5))), .066 if which == 0 else .078); g, w = s.g, s.w
    hill = lambda q: z + up * (1 - np.minimum(q, 1) ** 1.25)
    w.slab(full, z - .55 * deep, z, .16, .14); w.fringe(ring(.950), z, z - deep, (.55 * deep, deep), (.10, .22), .135, 1.0, .16, air=True); w.fringe(ring(.99), z + .02, z - deep, (.5, .85 * deep), (.055, .125), .135, 1.0, .07, air=True)          # 里头一层连成片的，外头一层一根根的
    for q, h in ((1.0, z), (.985, z + .05)): [w.blob((*(e + g.normal(0, .05, 2)), h - .08 + g.uniform(-.12, .10)), (r * 1.2, r * 1.2, r), .10) for e in k.even(ring(q), .20)[0] for r in [g.uniform(.09, .20)]]
    for _ in range(170 if which == 0 else 60): q, a = math.sqrt(g.random()) * .97, g.uniform(0, TAU); r = g.uniform(.16, .36) * (1 if which == 0 else .8); w.blob((C[0] + R * q * math.cos(a), C[1] + R * q * math.sin(a), hill(q) - .40 * r + g.uniform(-.08, .06)), (r * 1.35, r * 1.35, r * .62), .16)
    for q in (.80, .60, .40): e = ring(q); w.slab(np.c_[C[0] + R * q * np.cos(np.linspace(0, TAU, 33)[:-1]), C[1] + R * q * np.sin(np.linspace(0, TAU, 33)[:-1])], z - .3, float(hill(q)) - .12, .05, .12, .12); w.fringe(e, float(hill(q)) + .02, float(hill(min(q + .2, 1))), (.12, .60), (.05, .10), .12, .9)          # 小山一级一级的，级上也往下淌
    if which == 0:          # 露台那圈撑架的脚让蜡裹住，一道道贴着往下淌
        for i in range(24):
            h = z + np.linspace(g.uniform(1.4, 3.4), .15, 9); t = i / 24 + g.uniform(-.008, .008); r = g.uniform(.10, .20); w.run(walk.under(np.full(9, t), h, .10), r * np.linspace(.35, 1.25, 9), .12)
    have = []
    for _ in range(n * 60):
        if len(have) >= n: break
        q, a = math.sqrt(g.uniform(.03, .93)), g.uniform(-math.pi, math.pi); r = g.uniform(.085, .235) * (1 if which == 0 else .85); x = C + R * q * A(math.cos(a), math.sin(a))
        if all(np.hypot(*(x - y[:2])) > (r + y[2]) * .93 for y in have): have.append((*x, r)); s.one(*x, float(hill(q)) - .10, r, g.uniform(.30, .95) * (.6 + .4 * r / .16), g.random() < .3)
    return s.done(31000 if which == 0 else 8500, lambda V: np.hypot(V[:, 0] - C[0], V[:, 1] - C[1]) < R * (.84 + .04 * ss(z - 4.6, z - .6, V[:, 2])) * (V[:, 2] < z - .3) - .04)
def spill():
    """栏杆根上那一滩：谁在石槛上点过几支，烧没了，蜡顺着石槛淌到地上，摊成几根手指。"""
    s = Heap(77, 1.0, ((-.3, -1.0, -.1), (1.3, 2.9, .75)), .030); y = np.linspace(-.35, 2.2, 24); e = np.c_[p.rail_x(y) - .20 - .05 * np.sin(y * 5), y][::-1]; w, g = s.w, s.g
    for q in e[::2]: w.blob((q[0] + .10, q[1], .31), (.12, .13, .07), .06)
    for b in np.arange(-.3, 2.2, .15): x = float(p.rail_x(b)) - .20; l = g.uniform(.1, .55) * (.5 + .7 * math.sin((b + .3) / 2.5 * 3.1)); r = g.uniform(.045, .08); w.run([(x + .12, b, .31), (x - .01, b, .27), (x - .03, b + .01, .10), (x - .08, b + .02, .035), (x - .08 - l, b + g.uniform(-.08, .08), .02)], [r, r, r * .85, r * 1.1, r * .8], .06)
    [s.one(p.rail_x(b) - .14, b, .30, r, h, False) for b, r, h in ((.34, .10, .10), (1.42, .09, .16), (1.9, .08, .08))]; return s.done(3600, lambda V: V[:, 2] < -.03)


JOBS = {'左': left, '二': two, '塔3': lambda: tower(3, 3.7, [(9.3, 10, (-.80, .95), .27)], 14, .9), '塔4': lambda: tower(4, 4.4, [(8.6, 6, (-1.0, -.10), .24), (12.3, 8, (-.25, 1.0), .30), (14.4, 10, (-.50, .95), .26)], 21, .85), '塔5': lambda: tower(5, 1.4, [(5.4, 8, (-1.0, .4), .34), (8.8, 10, (-.95, .95), .28)], 24, .75), '塔6': lambda: tower(6, 5.0, [(9.8, 10, (-.95, .95), .30)], 74, .6),
        '间4': lambda: table(4.42, 1.0, .55, 7, 44, .8, 2.1, (.13, .24), (.7, 2.0)), '间5': lambda: table(5.40, 1.1, .6, 8, 54, .7, 2.2, (.14, .26), (.8, 2.4)), '间6': lambda: table(6.45, 1.0, .55, 6, 124, .6, 2.3, (.15, .26), (.8, 2.2)), '堆5': lambda: low([(-12.4, 20.9), (-10.7, 20.7), (-9.9, 21.6), (-9.9, 23.4), (-10.8, 24.2), (-12.6, 23.8)], 1.05, 14, 34, .85), '堆6': lambda: low([(-10.0, 27.0), (-8.5, 26.6), (-7.9, 27.6), (-8.4, 28.8), (-9.8, 28.8)], .9, 8, 66, .8),
        '尖1': lambda: pyramid(1, [(1.05, 2.5, 16), (.6, 3.7, 14), (.2, 5.0, 9)], 114, .8, up=.6, zb=1.36, side=(-1.0, .9)), '尖6': lambda: pyramid(6, [(1.5, 1.4, 20), (1.0, 2.7, 22), (.5, 4.1, 17), (.12, 5.6, 9)], 64, .7), '尖7': lambda: pyramid(7, [(2.2, 1.5, 20), (1.5, 3.0, 22), (.9, 4.6, 17), (.4, 6.2, 11), (.1, 7.6, 5)], 84, .55), '尖8': lambda: pyramid(8, [(2.0, 1.6, 14), (1.2, 3.2, 16), (.6, 5.0, 11), (.2, 6.6, 6)], 94, .45), '尖9': lambda: pyramid(9, [(1.8, 1.6, 12), (1.0, 3.4, 11), (.4, 5.2, 7)], 104, .4), '墩0': lambda: drum(0, .75), '墩1': lambda: drum(1, .5), '柱脚': spill}


# ---------- 左边那些大烛 ----------
# (图上烛口的列, 行, 宽几个像素, 立在多高的座上, 点着没有)。照概念图量的
NEAR = [(8, 380, 30, 3.68, 1), (46, 381, 37, 3.68, 1), (20, 407, 22, 3.68, 0), (38, 407, 21, 3.68, 1), (76, 413, 29, 3.68, 1), (55, 425, 20, 3.68, 0), (-20, 396, 30, 3.68, 1), (107, 456, 20, 2.42, 1), (131, 449, 22, 2.42, 1), (152, 463, 22, 2.42, 1), (120, 477, 18, 2.42, 1), (134, 488, 13, 2.42, 0), (95, 470, 16, 2.42, 0), (165, 480, 14, 2.42, 0),
        (217, 465, 23, 2.50, 1), (240, 477, 20, 2.50, 1), (257, 466, 21, 2.50, 0), (216, 485, 18, 2.50, 1), (278, 481, 18, 2.50, 0), (190, 484, 18, 2.50, 0), (176, 492, 14, 2.50, 0), (296, 490, 13, 2.50, 0), (308, 497, 13, 2.50, 1), (201, 529, 25, 1.14, 1), (221, 530, 17, 1.14, 1), (247, 528, 19, 1.14, 1), (230, 541, 12, 1.14, 1), (265, 536, 15, 1.14, 0), (182, 538, 13, 1.14, 0), (312, 506, 14, 1.30, 0), (325, 507, 13, 1.30, 1), (337, 521, 12, 1.30, 0), (300, 520, 12, 1.30, 0)]
def stand(u, v, w, z0):
    """图上那支烛立在哪：在它那层座的面上找一处，让烛口、粗细都对得上图。"""
    best = None
    for y in np.arange(1.5, 13.6, .05):
        q = p.on(u, v, y=y); r = w / 2 * ((q - p.CAM) @ p.FWD) / p.F; h = q[2] - z0
        if not (.35 < h < 2.6): continue
        c = abs(math.log(h / (1.05 if z0 > 3 else .95))) + abs(math.log(max(r, .05) / .28)) * .3 + (9 if q[0] > (-13.75 if z0 > 3.5 else -13.15 if z0 > 2.4 and y < 7.3 else -9.6) else 0) + (4 if z0 > 3 and y > 5.9 else 0) + (3 if z0 == 2.42 and not 3 < y < 7.4 else 0) + (3 if z0 == 2.50 and not 9.2 < y < 13.5 else 0) + (3 if z0 == 1.14 and not 7.9 < y < 9.6 else 0)
        if best is None or c < best[0]: best = (c, q[0], y, r, h)
    return best
_S = None
def standing():
    """[(x, y, 半径, 高, 座有多高, 点着没有)]：图上量的那些，加上图外头那几米随便立的（横着走的时候看得到）。"""
    global _S
    if _S is None:
        _S = []; g = k.rng(8)
        for u, v, w, z0, lit in NEAR: b = stand(u, v, w, z0); b is None or _S.append((b[1], b[2], b[3], b[4], z0, lit))
        for i in range(90):
            y = g.uniform(-9.0, 6.4); z0, x = (3.68, g.uniform(-14.4, -13.95)) if g.random() < .7 else (2.42, g.uniform(-13.30, -13.08)); r = g.uniform(.14, .32) if z0 > 3 else g.uniform(.09, .14)
            if any(math.hypot(x - q[0], y - q[1]) < r + q[2] + .05 for q in _S) or (y > 1.2 and x > -14.3 and z0 > 3): continue
            _S.append((x, y, r, r * g.uniform(2.2, 4.6), z0, int(g.random() < .5)))
    return _S
