"""蜡：蜡烛一层层挤在肋脚下，烧化了从沿上淌下来，冻成一根根并着的指头。
一层座是一整张皮：从平顶上起，翻过圆沿，往下挂；一根根指头是皮上鼓出来的，粗的头搭在沿上，越往下越细，梢头鼓一颗。没有体素，近处一米几百个面，远处一百来个。
左边最近那两堆上的大烛，位置和粗细照图上量的（NEAR）。人走的那条线上不放蜡。"""
import math, numpy as np
import plan as p, kit as k, ribs, walk
from kit import ss, unit, fbm
A = p.A; TAU = 2 * math.pi


# ---------- 一张往下挂的蜡皮 ----------
def curtain(E, top, foot, seed, long=(.3, 1.2), wide=(.055, .115), du=.045, dv=.10, back=.40, lip=.10, recess=.07, close=False, free=False, pool=.12, thin=.5, wob=.06, ends=False, sink=.09):
    """E：沿的走向 (x, y)，朝外的一面在右手边；top：顶多高；foot：下面那一层多高（数，或 (x, y) → 高）；long：指头最短、最长几米；wide：粗细（半径）；recess：沿底下往里收多少；free：底下悬空，没有指头的地方不要皮；pool：落到下一层摊开多少。"""
    g = k.rng(seed); E, u = k.even(np.asarray(E, float), du); t = unit(np.gradient(E, axis=0)); q = np.minimum(1, np.minimum(u, u[-1] - u) / .5) if not close else np.ones(len(u)); q = q * (np.minimum(1, np.abs(u - u[0]) / .5) * np.minimum(1, np.abs(u[-1] - u) / .5) if close else 1); E = E + np.c_[t[:, 1], -t[:, 0]] * (wob * q * (1.5 * k.noise1(u / .85, seed) + .6 * k.noise1(u / .30, seed + 1)))[:, None]; E = np.vstack([E, E[:1]]) if close else E; u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; t = unit(np.gradient(E, axis=0)); w = max(1, int(.22 / du)); q = np.pad(t, ((w, w), (0, 0)), 'wrap' if close else 'edge'); t = unit(np.stack([np.convolve(q[:, i], np.ones(2 * w + 1), 'valid') for i in (0, 1)], 1)); n = np.c_[t[:, 1], -t[:, 0]]
    zf = np.array([foot(*(e + m * .12)) for e, m in zip(E, n)]) if callable(foot) else np.full(len(E), float(foot)); H = float(top - zf.min()); s = np.r_[np.linspace(-back, -lip, max(2, int(back / dv / .8)))[:-1], -lip + lip * np.pi / 2 * np.linspace(0, 1, 5)[:-1], np.arange(lip * (np.pi / 2 - 1), H - lip + dv * .5, dv)]; L = lip * np.pi / 2 - lip          # s：沿着皮往外走第几米，0 附近是圆沿
    a = np.clip((s + lip) / lip, 0, np.pi / 2); o = np.where(s < -lip, s, -lip + lip * np.sin(a)); z = np.where(s < -lip, 0, -lip + lip * np.cos(a)) - np.maximum(s - L, 0); d = np.maximum(s - L, 0); on, oz = np.sin(a), np.cos(a)          # 皮的底子：往外多少、比顶低多少、皮朝哪
    U, S = np.meshgrid(u, s, indexing='ij'); X = np.zeros_like(U); sag = -.045 - .055 * k.noise1(u / 1.1, seed + 2); m = max(1, u[-1]); fingers = []
    for (gap, fat, l0, l1, e) in ((2.6, 1.0, long[0] * .45, long[1] * .75, 1.2), (5.2, 1.7, long[0], long[1], .7), (3.0, .55, long[0] * .7, long[1] * 1.15, 1.0)):          # 三拨：一般的、几根粗的、缝里细的
        c = 0.0; ph = g.uniform(0, 9)
        while c < u[-1]: r = (wide[0] + (wide[1] - wide[0]) * g.random() ** 1.3) * fat; much = .5 + .5 * math.sin(c * 1.9 + ph + 1.3 * math.sin(c * .7)); fingers.append((c, r, l0 + (l1 - l0) * g.random() ** e * (.5 + .5 * much), g.uniform(.04, back * .9), g.uniform(0, 99))); c += r * gap * g.uniform(.6, 1.5)
    for c, r, l, head, ph in fingers:
        i0, i1 = np.searchsorted(u, [c - 2.6 * r, c + 2.6 * r]); j0, j1 = np.searchsorted(s, [-head, l + r]); j0, j1 = max(j0 - 1, 0), min(j1 + 1, len(s))
        if i1 <= i0 or j1 <= j0: continue
        q = s[j0:j1]; v = np.clip((q + head) / (l + head), 0, 1); R = r * (.74 + .40 * ss(0, .20, v) - .62 * ss(.22, .80, v) + .42 * np.exp(-((v - 1 + .7 * r / l) / (.9 * r / l)) ** 2) + .10 * np.sin(q * 5.2 + ph)) * np.sqrt(np.clip(np.minimum((q + head) / (r * .9), (l - q) / (r * .7)), 0, 1)); mid = c + r * .55 * np.sin(q * 1.7 + ph) * np.clip(q, 0, 1); f = (u[i0:i1, None] - mid) / np.maximum(R, 1e-6); h = R * np.sqrt(np.clip(1 - f * f, 0, 1)) * 1.25; X[i0:i1, j0:j1] = np.maximum(X[i0:i1, j0:j1], h)
    if close: X[-1] = X[0]
    fade = np.clip(np.minimum(u, u[-1] - u) / .30, 0, 1) if ends else np.ones(len(u)); fade = fade * fade * (3 - 2 * fade); X = X * fade[:, None]
    b = .035 * fbm(np.stack([U * 1.6, S * .9, np.full_like(U, seed * 1.7)], -1), seed, 3) - recess * ss(.02, .30, d)[None]          # 底子也不平，沿底下往里收
    low = zf[:, None] - top; near = np.exp(-np.maximum(z[None] - low, 0) / .10) * (0 if free else 1); b = b + pool * near * (1 + .5 * fbm(np.stack([U * 1.3, 0 * U, 0 * U + seed], -1), seed + 5, 2)) + recess * near; b = b - sink * ((X < .004) & (d[None] > .10)) if free else b; D = b + X - .15 * (1 - fade[:, None]) * ss(0, .06, d)[None]
    P = np.stack([E[:, None, 0] + n[:, None, 0] * (o + on * D), E[:, None, 1] + n[:, None, 1] * (o + on * D), top + np.maximum(z + oz * D + sag[:, None] * ss(-back, -lip, s)[None], low - .03) - (1 - fade[:, None]) * .06], -1); m = k.grid(P); V, F, _ = m.tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); out = (np.c_[n, np.full(len(n), .6)][:, None] * np.ones((1, len(s), 1))).reshape(-1, 3); F = F if (f * out[F[:, 0]]).sum() > 0 else F[:, ::-1]
    if free: from scipy.ndimage import binary_dilation; bare = (~binary_dilation(X >= .004, np.ones((3, 3)))).reshape(-1) & (np.broadcast_to(d, X.shape) > .10).reshape(-1); F = F[~bare[F].any(1)]          # 指头的边往里折一圈再断，看不见破口
    else: F = F[~((P[..., 2] <= top + low - .02).reshape(-1)[F].all(1))]
    if thin < 1: V, F, _ = k.slim(V, F, int(len(F) * thin), agg=2)
    return V, F
def slab(P, z, seed, cell=.35): """一层座的平顶。"""; m = walk.flat(np.asarray(P, float), z, area=cell); V, F, _ = m.tris(); V[:, 2] += .03 * fbm(V * 1.3, seed, 2) - .012; return V, F


# ---------- 蜡烛 ----------
def candle(x, y, z, r, h, seed, n=16):
    """一支：底下化开一圈，侧面淌着几道，口上凹进去、沿歪着。"""
    g = k.rng(seed); a = np.linspace(0, TAU, n + 1); lean = g.normal(0, .025, 2); rows = [(-.08, 1.20), (.05, 1.08), (h * .40, 1.0), (h - .09 * r, .985), (h, .90), (h - .12 * r, .72), (h - .22 * r, .001)] if n < 11 else [(-.10, 1.22), (.04, 1.09), (.14, 1.01), (h * .55, 1.0), (h - .10 * r, .985), (h - .02 * r, .95), (h, .86), (h - .10 * r, .74), (h - .22 * r, .001)]; Z, R = np.array(rows).T; bump = np.zeros(n + 1); sag = .13 * r * np.cos(a - g.uniform(0, TAU)) + .05 * r * np.cos(3 * a + g.uniform(0, TAU)); X = np.outer(R * r, np.cos(a)), np.outer(R * r, np.sin(a)), np.outer(Z, np.ones(n + 1)); lip = ss(h * .5, h, Z)[:, None] * sag; D = np.zeros((len(Z), n + 1))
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
def runs(i, z, count, r, long, seed, side=(-1.0, 1.0), n=6):
    """从 z 往下，一根根贴着那束柱淌：上头粗，中段细，梢头鼓一颗。"""
    g = k.rng(seed); m = k.M(); T = np.sort(g.uniform(side[0], side[1], count) * .6 + np.linspace(side[0], side[1], count) * .4)
    for t in T:
        l, r0, ph = g.uniform(*long), g.uniform(*r), g.uniform(0, 9); zz = np.linspace(z + .05, z - l, max(5, int(l / .5))); C = []; D = []
        for q in zz: w = t + .05 * math.sin(q * .55 + ph) + .02 * math.sin(q * 1.9 + ph); e, N, S = halo(i, max(q, .2), .0, (w - .02, w + .02), 3); C.append((*e[1], q)); d = e[2] - e[0]; D.append((*(unit(A(d[1], -d[0])) * np.sign(d @ S)), 0))
        C, D = np.array(C), np.array(D); v = (z + .05 - zz) / l; R = r0 * (1.15 - .55 * ss(0, .35, v) + .10 * np.sin(zz * 2.1 + ph) + .5 * np.exp(-((v - 1 + 1.1 * r0 / l) / (1.2 * r0 / l)) ** 2)) * np.sqrt(np.clip((1 - v) * l / (r0 * .9), .0, 1)); m.put(ribs.tube(C - D * (R * .15)[:, None], D, np.maximum(R, .004), n, 125))
    return m


# ---------- 一堆一堆 ----------
def ground(x, y): """石台和台阶有多高。"""; from scipy.spatial import cKDTree; E = ground.E; t = ground.t; d, i = ground.T.query((x, y)); side = t[i, 0] * (y - E[i, 1]) - t[i, 1] * (x - E[i, 0]) > 0; return min(math.floor(d / p.STEP_D) + 1, p.STEP_N) * p.STEP_H if side else 0.0
def _prep(): from scipy.spatial import cKDTree; ground.E = p.resample(p.EDGE, .1); ground.t = unit(np.gradient(ground.E, axis=0)); ground.T = cKDTree(ground.E)
_prep()


class Heap:
    """一堆蜡：几张皮、几支烛、几朵火。near：离镜头最近的时候有多近（1 最近），远的少用点面。"""
    def __init__(s, seed, near=1.0): s.m, s.c, s.fire, s.wick, s.seed, s.near, s.g = k.M(), k.M(), [], k.M(), seed, near, k.rng(seed)
    def add(s, V, F): s.m.add(V, F); return s
    def tier(s, E, top, foot, P=None, **q): f = s.near; s.seed += 1; q = {**dict(du=.045 / f, dv=.10 / f, wide=tuple(x / f ** .55 for x in (.036, .100)), thin=.40, recess=.15), **q}; s.add(*curtain(E, top, foot, s.seed * 7, **q)); P is None or s.add(*slab(P, top, s.seed, .5 / f)); return s
    def stand(s, S, z, h, lit=.35):
        """在 S 这几处立烛。h：高矮，(低, 高) 或 (x, y, 粗) → 高。"""
        for x, y, r in S: H = h(x, y, r) if callable(h) else s.g.uniform(*h); s.one(x, y, z, r, H, s.g.random() < lit)
        return s
    def one(s, x, y, z, r, h, lit):
        s.seed += 1; s.c.put(candle(x, y, z, r, h, s.seed, int(np.clip(17 * s.near ** 1.2 * (r / .22) ** .5, 6, 20)))); t = z + h - .22 * r
        if s.near > .45: a = np.linspace(0, TAU, 5); s.wick.put(k.grid(np.stack([np.stack([x + q * np.cos(a), y + q * np.sin(a), np.full(5, t + e)], -1) for q, e in ((.013, -.02), (.011, .07), (.002, .11))])))
        if lit: s.fire.append((x, y, t + .08, .24 + .34 * r))
        return s
    def drops(s, P, z, r):
        """化开了堆在地上的一摊摊：扁扁的圆疙瘩，一颗压着一颗。"""
        n = 9 if s.near > .7 else 7
        for x, y in P: q = s.g.uniform(*r); h = q * s.g.uniform(.45, .8); a = np.linspace(0, TAU, n + 1); t = np.radians([-12, 22, 52, 90]); w = 1 + .16 * np.sin(2 * a + s.g.uniform(0, 6)) + .08 * np.sin(3 * a + s.g.uniform(0, 6)); s.m.put(k.grid(np.stack([np.stack([x + q * math.cos(b) * w * np.cos(a), y + q * math.cos(b) * w * np.sin(a), np.full(n + 1, z + h * math.sin(b))], -1) for b in t])))
        return s
    def heaps(s, E, foot, step=.30, r=(.07, .20), rows=2):          # 沿着一层座的脚下堆一溜
        e, u = k.even(np.asarray(E, float), step); t = unit(np.gradient(e, axis=0)); n_ = np.c_[t[:, 1], -t[:, 0]]
        for j in range(rows):
            for q, m in zip(e, n_):
                if s.g.random() < .8 - .25 * j: c = q + m * (.12 + .17 * j + s.g.uniform(-.07, .07)) + t[0] * s.g.uniform(-.1, .1); s.drops([c], foot(*c) if callable(foot) else foot, (r[0], r[1] * (1 - .3 * j)))
        return s


def left():
    """左手边最近的一堆：台阶上头两层座。"""
    s = Heap(3); T1 = np.array([(-13.55, -9.8), (-13.55, -2.0), (-13.40, 3.2), (-13.62, 6.1), (-14.6, 6.9), (-17.5, 7.2)]); T2 = np.array([(-12.86, -9.8), (-12.82, -3), (-12.72, 3.0), (-12.92, 7.0), (-13.8, 8.1), (-17.5, 8.6)]); a, b = (np.vstack([w[:1], p.curve(w, 40)[1:]]) for w in (T1, T2)); back = [(-17.5, -9.8)]
    for j, spans in ((3, ((-8.5, -5.2), (-3.8, 1.7), (2.4, 6.9))), (2, ((-7.2, -5.8), (-2.9, -1.6), (-.2, 1.1), (2.9, 5.0), (5.7, 6.9))), (1, ((-2.5, -1.9), (3.4, 4.5), (6.1, 6.9))), (0, ((3.8, 4.2),))):          # 蜡满出来，一级一级往下淌
        for y0, y1 in spans: y = np.linspace(y0, y1, max(8, int((y1 - y0) / .12))); s.tier(np.c_[p.STEP_X - j * p.STEP_D + .035 + .02 * np.sin(y * 3.1), y], (j + 1) * p.STEP_H + .035, j * p.STEP_H, None, long=(.10, .40), back=.42 if j < 3 else .8, lip=.05, recess=.0, pool=.10, wide=(.030, .075), du=.045, dv=.05, thin=.55, wob=.03, ends=True); s.drops([(p.STEP_X - j * p.STEP_D + .10 + s.g.uniform(-.04, .10), y_) for y_ in np.arange(y0, y1, .22) + s.g.uniform(-.08, .08, len(np.arange(y0, y1, .22)))], j * p.STEP_H, (.05, .13))
    s.tier(b, 2.42, ground, np.vstack([b, back]), long=(.7, 1.35)); s.heaps(b, ground); s.heaps(a, 2.42, .4, (.05, .12), 1); s.tier(a, 3.68, 2.42, np.vstack([a, back]), long=(.7, 1.5)); [s.one(x, y, z0, r, h, lit) for x, y, r, h, z0, lit in standing() if y < 7.6 and z0 > 2.4 and z0 != 2.50]; return s
def two():
    """第二堆，挤在第四根肋脚下，一直铺到石台的地上：三层座，右边一级级矮下去。"""
    s = Heap(11); c = lambda K: p.curve(np.array(K, float), 30); T1 = c([(-16.8, 8.6), (-14.4, 8.8), (-12.3, 8.95), (-10.7, 9.4), (-10.0, 10.6), (-10.4, 12.4), (-11.4, 14.4), (-13.0, 16.2), (-15.5, 17)]); T2 = c([(-16.4, 7.5), (-12.9, 7.65), (-10.7, 7.75), (-9.75, 8.4), (-9.45, 9.7), (-10.4, 11)]); T3 = c([(-10.6, 8.8), (-9.35, 9.6), (-8.95, 11.2), (-9.4, 13.2), (-10.8, 15.0), (-12.4, 15.9), (-14, 16.6)])
    s.heaps(T2, ground); s.heaps(T3, ground); s.heaps(T1, 1.22, .4, (.05, .12), 1); s.tier(T2, 1.14, ground, np.vstack([T2, [(-16.4, 11)]]), long=(.6, 1.2), pool=.26); s.tier(T3, 1.30, ground, np.vstack([T3, [(-14, 9)]]), long=(.6, 1.35), pool=.30); s.tier(T1, 2.50, 1.2, np.vstack([T1, [(-17, 16)]]), long=(.6, 1.5)); [s.one(x, y, z0, r, h, lit) for x, y, r, h, z0, lit in standing() if z0 in (2.50, 1.14, 1.30)]
    s.stand([(-10.45, 11.9, .20), (-10.3, 11.1, .17), (-10.75, 13.2, .18), (-11.4, 13.9, .22)], 2.5, (.5, 1.0)); s.stand([(-9.45, 11.4, .20), (-9.6, 10.4, .17), (-9.35, 12.5, .16), (-9.85, 13.4, .19), (-10.6, 14.4, .17), (-9.3, 11.9, .12), (-11.5, 15.2, .16)], 1.30, (.4, .95)); m = runs(4, 6.4, 13, (.07, .15), (2.0, 4.4), 40); s.m.put(m); return s


def ring_(i, z, off, side=(-1.0, 1.0), n=41): e, N, S = halo(i, z, off, side, n); return e, np.vstack([e, e[-1] - N * (.5 + off), e[0] - N * (.5 + off)])
def rim(s, i, z, count, side, deep, hang=(.35, 2.1), big=1.0):
    """肋腰上勒着的一圈蜡沿，沿下挂一排冰凌，烛前后两排挤着，偏着一边堆成尖。"""
    e, P = ring_(i, z, deep, side); s.tier(e, z, z - hang[1] - .3, P, long=hang, free=True, recess=deep + .22, back=min(deep, .4)); g = s.g; peak = g.uniform(.38, .66); m = max(2, round(count * .45))
    for row, (k_, off, r, h) in enumerate(((m, .16, (.17, .29), (.5, 1.7)), (count - m, deep * .74, (.10, .17), (.16, .6)))):
        E = halo(i, z, off, side, 61)[0]; t = np.cumsum(g.uniform(.55, 1.45, k_ + 1)); t = (t / t[-1])[:-1]
        for a in t: up = max(0.0, 1 - 1.7 * abs(a - peak)); q = (r[0] + (r[1] - r[0]) * up * g.uniform(.7, 1.0)) * big; c = E[int(a * 60)] + g.normal(0, .02, 2); s.one(c[0], c[1], z, q, (h[0] + (h[1] - h[0]) * up * g.uniform(.6, 1.0)) * big, g.random() < .3)
def cling(i, z, foot, sd, off, long, wide, seed, f=1.0):
    """贴着第 i 根肋从 z 挂到 foot 的一整张蜡皮，跟着那束柱往里收、往下走。off：离柱多远。"""
    e, low = (halo(i, h, off, (sd[0] + .03, sd[1] - .03))[0] for h in (z, max(foot, .3))); V, F = curtain(e, z, foot - .1, seed, long=long, wide=wide, du=.06 * f, dv=.16 * f, back=.2, lip=.10, recess=.02, free=True, thin=.45, wob=.05, sink=.12); d = (z - V[:, 2]).clip(0) / max(z - foot, .1); C0, C1 = (halo(i, h, 0)[0].mean(0) for h in (z, max(foot, .3))); r = np.linalg.norm(low - low.mean(0), axis=1).mean() / np.linalg.norm(e - e.mean(0), axis=1).mean(); V[:, :2] = C0 + (C1 - C0) * d[:, None] + (V[:, :2] - C0) * (1 + (r - 1) * d)[:, None]; return V, F
def tower(i, foot, rims, seed, near, n=13):
    """挂在肋上的一道长蜡：腰上勒着几圈沿，烛立在沿上，沿底下一整张蜡皮贴着那束柱挂下去，指头有长有短，长的一直淌到脚下。rims：[(高, 几支, 从哪边到哪边, 伸出多少)]。"""
    s = Heap(seed, near); f = near ** -.5
    for j, (z, m, sd, deep) in enumerate(rims):
        [s.add(*cling(i, z - .12, foot, sd, off, long, tuple(x * f for x in fat), seed * 7 + 31 * j + q, f)) for q, (off, long, fat) in enumerate(((.02, (.35 * (z - foot), z - foot), (.075, .155)), (.13, (.5, .52 * (z - foot)), (.06, .125))))]          # 里头一张长的，外头再叠一张短的
        rim(s, i, z, m, sd, deep)
    return s
def pyramid(i, tiers, seed, near, r=(.14, .24), up=2.4, zb=0.0, side=(-1.0, 1.0)):
    """肋脚下堆成尖的一堆：一层层座，越往上越小。tiers：[(离那束柱多远, 顶多高, 几支)]，从下往上。"""
    s = Heap(seed, near); f = near ** -.5
    for j, (off, z, m) in enumerate(tiers): e, P = ring_(i, max(z, .2), off, side); low = tiers[j - 1][1] if j else zb; s.tier(e, z, low, P, long=((z - low) * .4, (z - low) * 1.1), pool=.30 if j == 0 else .12); s.near > .6 and j == 0 and s.heaps(e, ground, .4, (.10, .24)); s.stand(spots(P, m, s.g, tuple(x * f ** .5 for x in r), .94, .62), z, (.45, 1.25))
    if up > 1: s.m.add(*cling(i, tiers[-1][1] + up, tiers[-1][1] - .2, side, .05, (.35 * up, 1.15 * up), (.08 * f, .16 * f), seed + 5, f))
    return s
def table(at, half, deep, count, seed, near, drop=2.4, r=(.13, .25), tall=(.6, 1.9)):
    """两根肋当中、窗台上搁着的一小摊：蜡从窗台沿上一直挂到台阶上。at：沿墙第几根（小数）。"""
    s = Heap(seed, near); F = p.foot(at); N = p.out(at); S = A(-N[1], N[0]); a = np.linspace(-1.5, 1.5, 31); e = F + S * (half * np.sin(a))[:, None] + N * (.62 + deep * np.cos(a))[:, None]; P = np.vstack([e, F + S * half * .8 - N * .3, F - S * half * .8 - N * .3]); s.tier(e, p.SILL + .12, p.SILL - drop, P, long=(.4, drop * .95), free=True, recess=.35); s.stand(spots(P, count, s.g, r, .9), p.SILL + .12, lambda x, y, q: s.g.uniform(*tall) * (1.15 - .5 * min(1, math.hypot(x - F[0], y - F[1]) / (half + deep)))); return s
def low(E, z, count, seed, near):
    """地上的一小摊：一层座，沿上一圈蜡帘。E：轮廓。"""
    s = Heap(seed, near); e = p.curve(np.vstack([E, E[:1]]).astype(float), 60); a = e[:-1]; area = (a[:, 0] * np.roll(a[:, 1], -1) - np.roll(a[:, 0], -1) * a[:, 1]).sum(); e = e if area > 0 else e[::-1]; s.tier(e, z, ground, e[:-1], long=(.3, z), close=True, pool=.26); s.heaps(e, ground, .34); s.stand(spots(e[:-1], count, s.g, (.14, .24), .92), z, (.35, .95)); return s
def drum(which, near):
    """小露台底下那个墩子：顶上挤满了蜡烛，蜡从鼓沿上挂下去四五米。"""
    C, R, z = (p.PIER, p.PIER_R, p.PIER_TOP) if which == 0 else (p.PIER2, p.PIER2_R, p.PIER2_TOP); s = Heap(50 + which, near); a0, a1 = (-3.05, 2.1) if which == 0 else (-2.6, 1.6); ring = lambda q: np.c_[C[0] + R * q * np.cos(np.linspace(a0, a1, 60)), C[1] + R * q * np.sin(np.linspace(a0, a1, 60))]; T = ((1.0, z - .05, 30), (.80, z + .75, 22), (.58, z + 1.5, 15)) if which == 0 else ((1.0, z - .05, 16), (.70, z + .6, 8)); s.add(*k.grid(np.stack([np.c_[C[0] + R * q * np.cos(b := np.linspace(0, TAU, 33)), C[1] + R * q * np.sin(b), np.full(33, h)] for q, h in ((.70, z - 9), (.84, z - 4.6), (.88, z - .6), (.95, z - .1))][::-1])).tris()[:2])
    for q, h, l in ((1.02, z - 2.5, (.6, 2.6)), (1.04, z - 1.1, (.8, 3.2))): s.tier(ring(q), h, h - l[1] - .3, None, long=l, free=True, recess=.5, back=.3)
    for j, (q, h, n) in enumerate(T): e = ring(q); P = np.vstack([e, [tuple(C)]]); s.tier(e, h, T[j - 1][1] if j else h - 4.4, P, long=(.6, 4.0) if j == 0 else (.3, .95), free=j == 0, recess=.5 if j == 0 else .12, pool=.1); s.stand(spots(P, n, s.g, (.14, .25), .92, .66), h, (.45, 1.1))
    return s
def spill():
    """栏杆根上那一滩：谁在石槛上点过几支，烧没了，蜡顺着石槛淌到地上，摊成几根手指。"""
    s = Heap(77, 1.3); x = float(p.rail_x(.9)); y = np.linspace(-.35, 2.2, 24); e = np.c_[p.rail_x(y) - .20 - .05 * np.sin(y * 5), y][::-1]; s.tier(e, .34, 0.0, None, long=(.12, .34), back=.12, lip=.06, recess=.04, pool=.42, wide=(.035, .075), du=.03, dv=.04, thin=.6); [s.one(p.rail_x(b) - .14, b, .30, r, h, False) for b, r, h in ((.34, .10, .10), (1.42, .09, .16), (1.9, .08, .08))]; return s


JOBS = {'左': left, '二': two, '塔3': lambda: tower(3, 3.7, [(9.3, 11, (-.85, 1.0), .42)], 14, .9), '塔4': lambda: tower(4, 4.4, [(8.6, 6, (-1.0, -.05), .36), (12.3, 8, (-.25, 1.0), .46), (14.4, 11, (-.50, 1.0), .40)], 21, .85), '塔5': lambda: tower(5, 1.4, [(5.4, 7, (-1.0, .3), .44), (8.8, 11, (-1.0, 1.0), .42)], 24, .75), '塔6': lambda: tower(6, 5.0, [(9.8, 10, (-1.0, 1.0), .42)], 74, .6),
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
