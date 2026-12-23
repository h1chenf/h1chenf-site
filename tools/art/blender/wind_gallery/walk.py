"""人走的地方：石台、台阶、栏杆、两段楼梯、小露台、窄桥、吊在半空的断环台，还有托着它们的撑架和墩子。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, sweep, tube, lathe, curve
from forms import Part, resample
from lace import Net, Skin, Way, SHADE, UP, HEX, DIA, bar, fence, newel, steps, foam, lead
TAU = 2 * math.pi


def fan(P, z, up=True):
    """平的一片：轮廓 (x, y)，中心往外三角一圈（轮廓要对中心看得通）。"""
    P = np.asarray(P, float); n = len(P); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); P = P if a > 0 else P[::-1]; V = np.vstack([np.c_[P, np.full(n, z)], [*P.mean(0), z]]); i = np.arange(n); T = np.stack([i, (i + 1) % n, np.full(n, n)], 1); return M().add(V, T if up else T[:, ::-1])


def ears(P, z):
    """平的一片，轮廓可以有凹进去的地方：一只耳朵一只耳朵剪。"""
    P = np.asarray(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); P = P if a > 0 else P[::-1]; I = list(range(len(P))); T = []; x = lambda a, b, c_: (b[0] - a[0]) * (c_[1] - a[1]) - (b[1] - a[1]) * (c_[0] - a[0])
    while len(I) > 3:
        best = None
        for j in range(len(I)):
            a, b, c_ = I[j - 1], I[j], I[(j + 1) % len(I)]; A_, B, C = P[a], P[b], P[c_]
            if x(A_, B, C) <= 1e-9: continue
            R = P[[q for q in I if q not in (a, b, c_)]]
            if len(R) and np.any((x_(A_, B, R) >= 0) & (x_(B, C, R) >= 0) & (x_(C, A_, R) >= 0)): continue
            s = x(A_, B, C) / (np.sum((A_ - C) ** 2) + np.sum((A_ - B) ** 2) + np.sum((B - C) ** 2))
            if best is None or s > best[0]: best = (s, j, (a, b, c_))
        if best is None: break
        T.append(best[2]); I.pop(best[1])
    T.append(tuple(I)); return M().add(np.c_[P, np.full(len(P), z)], np.array(T))
def x_(a, b, R): return (b[0] - a[0]) * (R[:, 1] - a[1]) - (b[1] - a[1]) * (R[:, 0] - a[0])


def ledge(P, prof, close=False):
    """沿一条边 P (x, y) 走一圈线脚 prof [(往右多少, 高)...]。"""
    P = np.asarray(P, float); w = Way(np.c_[P, np.zeros(len(P))], max(40, len(P) * 3)) if not close else None
    if close:
        d1, d2 = unit(P - np.roll(P, 1, 0)), unit(np.roll(P, -1, 0) - P); n1, n2 = np.c_[d1[:, 1], -d1[:, 0]], np.c_[d2[:, 1], -d2[:, 0]]; b = unit(n1 + n2); b = b / np.maximum((b * n1).sum(1), .5)[:, None]; X = np.stack([np.c_[P + b * o, np.full(len(P), z)] for o, z in prof], 1); X = np.concatenate([X, X[:1]]); return k.grid(X)
    u = np.linspace(0, w.L, max(12, int(w.L / 1.3))); return k.grid(np.stack([w.at(u, o, z) for o, z in prof], 1))


# ---------- 石台 ----------
# 台阶最下面一级的沿：直着过来，在第二堆蜡后头折回去，再贴着墙脚走到尽头
EDGE = np.vstack([[(p.STEP_X, -17.5), (p.STEP_X, -9), (p.STEP_X, 0), (p.STEP_X, 7.2)], [(-11.15, 8.2), (-12.2, 9.4)], [tuple(p.foot(s) + p.out(s) * o) for s, o in ((3.75, 3.6), (4.2, 3.1), (4.6, 2.75), (5, 2.6), (5.5, 2.5), (6, 2.5), (6.5, 2.45), (7, 2.4), (7.5, 2.3), (7.95, 2.1))]])


def inset(P, d):
    """整条边往左（墙那边）退 d。"""
    t = unit(np.gradient(P, axis=0)); return P + np.c_[-t[:, 1], t[:, 0]] * d


def terrace():
    E = p.RAIL[np.linspace(0, len(p.RAIL) - 1, 34).astype(int)] + [.26, 0]; far = np.array([(-3.4, 30.6), (-3.1, 33.0), (-2.2, 36.2)]); W = EDGE + [0, 0]; o = {}
    floor = np.vstack([E, far, W[::-1] - np.c_[np.full(len(W), .9), np.zeros(len(W))]]); o['地面'] = Part('石台', [(ears(floor, 0), '地')])
    rim_ = np.vstack([E, far]); g = M(); g.put(ledge(rim_, [(-.02, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.20, -1.05), (-.95, -1.15), (-1.35, -4.0), (-2.2, -10.0), (-3.4, -17)]))
    w = Way(np.c_[rim_, 0 * rim_[:, 0]]); S = Skin(lambda u, z, q: w.at(np.asarray(u), np.interp(z, [-17, -10, -4, -1.0], [-2.6, -1.45, -.60, -.22]) + q, z), .05, .05)                             # 石台外头的脸：一片往里收的大镂空，像灯罩倒扣着，托着台沿
    N = Net(S); N.m.put(foam(S, 1, (0, w.L), -15.5, -.98, 2.7, 5.4, .17, .0, rng(61), .10, 3, .80, 1.1, 2.0)); n = int(w.L / 5.4); e = w.L / n
    for i in range(n + 1): N.strand(np.c_[np.full(6, e * i), np.linspace(-16.5, -1.0, 6)], .24, .30, .06)
    q = np.linspace(7.0, p.NR - 1, 40); g.put(ledge(p.foot(q) + p.out(q) * (3.5 - .9 * ss(10.5, 13, q))[:, None], [(-3.0, 1.45), (-2.9, 0), (0, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.25, -1.10), (-1.0, -2.0), (-1.9, -3.8), (-2.6, -7.0), (-3.0, -12), (-3.2, -20)]))       # 石台走完以后，墙脚还有一道窄沿接着往前：后头那几堆蜡搁在上头
    o['台沿'] = Part('石台', [(g, '石')]); o['台沿_拱'] = Part('石台', [(N.m, '银')])
    s = M()
    for j in range(p.STEP_N):
        P = inset(EDGE, j * p.STEP_D); z0, z1 = j * p.STEP_H, (j + 1) * p.STEP_H; s.put(ledge(P, [(-p.STEP_D - .05 if j < p.STEP_N - 1 else -7.5, z1), (.02, z1), (.045, z1 - .02), (.045, z1 - .075), (0, z1 - .10), (0, z0 - .01)]))
    o['台阶'] = Part('石台', [(s, '石阶')]); return o


def rails():
    """石台临空那一边的栏杆。"""
    w = Way(np.c_[p.RAIL, 0 * p.RAIL[:, 0]]); at = np.interp([-15.3, -12.4, -9.45, -6.45, -5.25, -2.15, .9, 3.9, 6.9, 9.9, 12.9, 15.9, 18.9, 21.9, 24.9, 28.3], w.C[:, 1], w.q); u1 = at[8]; a, b = fence(u1, p.RAIL_H, fine=2, at=at[:9]), fence(w.L - u1, p.RAIL_H, fine=1, u0=u1, at=at[8:], ends=(False, True)); g = M(); w.put(g, a); w.put(g, b); return {'石栏': Part('石台', [(g, '栏')])}


# ---------- 楼梯、小露台、窄桥 ----------
def flight(P, wide, fine=1, ends=((True, True), (True, True))):
    """一段楼梯：踏步、两边斜着的梁、栏杆。P：踏面中线。ends：(左边, 右边) 的栏杆两头立不立方柱，挨着台子自己的方柱就不立。返回 (石, 栏杆)。"""
    w = Way(P); a, b = (wide, wide) if np.ndim(wide) == 0 else wide; rise = P[-1][2] - P[0][2]; n = max(3, round(rise / .172)); r = rise / n; zz = P[0][2] + r * np.arange(n + 1); zz[-1] -= .012; q = np.interp(zz, w.C[:, 2], w.q); q[0], q[-1] = 0, w.L;  g, f = M(), M(); W = lambda u: a + (b - a) * u / w.L
    for i in range(n):
        u0, u1 = q[i], q[i + 1]; h = W(u0) / 2; s = M().put(bar(u0 - .04, u1 + .04, -h, h, zz[i + 1] - .07, zz[i + 1], .015, .7)).put(bar(u0, u1 + .02, -h + .05, h - .05, zz[i + 1] - r - .06, zz[i + 1] - .07, 0, 1.2)); w.put(g, s, True)
    u = np.linspace(0, w.L, max(6, int(w.L / 1.1))); st = np.array([(-.13, .16), (.13, .16), (.15, .06), (.11, -.02), (.11, -.34), (.17, -.42), (.13, -.56), (0, -.66), (-.13, -.56), (-.17, -.42), (-.11, -.34), (-.11, -.02), (-.15, .06)])[::-1]
    for e in (-1, 1): C = w.at(u, e * (W(u) / 2 + .04), 0.0); g.put(sweep(C, st, up=UP)); F = fence(w.L, 1.12, 2.4, .60, fine, ends=ends[(e + 1) // 2]); V, Q, T, K = F.arrays(); V = np.c_[V[:, 0], V[:, 1] + e * (W(V[:, 0]) / 2 + .04), V[:, 2] + .16]; m = M(); m.V, m.C, m.n, m.Q, m.T = [V], [K], len(V), [Q] if len(Q) else [], [T] if len(T) else []; w.put(f, m)
    g.put(k.grid(np.stack([w.at(u, v, -.40) for v in np.linspace(-.5, .5, 3)[:, None] * W(u)], 1))); return g, f


def apron(P, side, z_, n=1.7, r=.07):
    """楼梯外侧底下挂着的一片镂空：上沿贴着斜梁，下沿是一道弧。z_(走了几成) → 比踏面低多少。"""
    w = Way(P); N = Net(Skin(lambda u, t, o: w.at(np.asarray(u) * w.L, side + o, -.6 - (1 - np.asarray(t)) * z_(np.asarray(u))), .004, .02), w.L); m = max(2, round(w.L / n)); return w, N, m


def deck(P, z, th=.34, fine=1, skip=(), more=()):
    """一块台面：板、一圈线脚、栏杆。skip：哪几条边不立栏杆（留给楼梯和桥）；more：另外补的几段 [(x, y), (x, y)]。返回 (石, 地, 栏杆)。"""
    P = np.asarray(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); rev = a < 0; P = P[::-1] if rev else P; n = len(P); g, f = M(), M(); top = fan(P, z)
    g.put(ledge(P, [(.0, z), (.07, z - .02), (.07, z - .12), (.0, z - .16), (.0, z - th), (.10, z - th - .06), (.10, z - th - .16), (-.10, z - th - .26), (-.35, z - th - .30)], True)); g.put(fan(P + (P.mean(0) - P) * .10, z - th - .29, False))
    for i in range(n):
        j = (i + 1) % n; e = (n - 2 - i) % n if rev else i
        if e in skip: continue
        d = unit(P[j] - P[i]); a_, b_ = P[i], P[j]; q = np.array([d[1], -d[0]]) * .17; W = Way(np.array([[*(a_ - q), z], [*((a_ + b_) / 2 - q), z], [*(b_ - q), z]]), 20); W.put(f, fence(W.L, 1.18, 2.0, .52, fine))
    for a_, b_ in more: a_, b_ = np.asarray(a_, float), np.asarray(b_, float); W = Way(np.array([[*a_, z], [*((a_ + b_) / 2), z], [*b_, z]]), 20); W.put(f, fence(W.L, 1.18, 2.0, .52, fine, ends=(True, False)))
    return g, top, f


def trunk(A0, B, r0, r1, lift=.62, n=12, sides=7, fork=None):
    """一根从下面长上来、往外翻出去托住台沿的撑架：脚下竖着，梢头平着伸出去。fork：半路再分一叉到哪一点。"""
    A0, B = np.asarray(A0, float), np.asarray(B, float); t = np.linspace(0, 1, n); f = lambda E: np.c_[A0[0] + (E[0] - A0[0]) * t ** 2.3, A0[1] + (E[1] - A0[1]) * t ** 2.3, A0[2] + (E[2] - A0[2]) * (1 - (1 - t) ** (1 + lift))]; g = M(); C = f(B); s = unit(A(*(C[-1] - C[0])[:2], 0)); q = np.linspace(r0, r1, n); g.put(sweep(C, HEX * 1.0, up=np.broadcast_to(s, (n, 3)), scale=np.c_[q, q]))
    if fork is not None: E = np.asarray(fork, float); i0 = n // 3; D = f(E); D[:i0] = C[:i0]; t2 = np.linspace(0, 1, n - i0)[:, None]; D = np.vstack([C[i0], C[i0] + (D[i0:] - D[i0]) + (C[i0] - D[i0]) * 0])[1:]; D = C[i0] + (E - C[i0]) * np.c_[t2 ** 1.7, t2 ** 1.7, 1 - (1 - t2) ** 1.5]; g.put(sweep(D, HEX, up=np.broadcast_to(s, (len(D), 3)), scale=np.repeat(np.linspace(r0 * .7, r1 * .8, len(D))[:, None], 2, 1)))
    return g


def climb():
    o = {}; g, f = flight(p.FLIGHT1, p.WIDE1, 1, ((True, True), (True, False))); a, b = flight(p.FLIGHT2, p.WIDE2, 1, ((False, False), (False, False))); c_, d = flight(p.BRIDGE, p.WIDE3, 1); L, lt, lf = deck(p.LAND, p.LAND_Z, skip=(5,)); D, dt, df = deck(p.DECK, p.DECK_Z, skip=(0, 5), more=[((14.45, 32.76), (15.1, 32.65)), ((12.0, 33.18), (10.72, 33.40))])
    N = []
    w, n1, m = apron(p.FLIGHT1, 1.02, lambda u: .55 + 3.4 * ss(.18, .95, u), 1.6)                                          # 第一段底下的镂空：越往上越深
    n1.m.put(foam(Skin(lambda u, b, o: n1.skin(u, np.asarray(b) / 4, o), .004, .08), w.L, (.10, .985), .0, 4.0, 1.15, 1.75, .062, 0, rng(3), .10, 2, 1, 1.1, 1.7, .12)); n1.strand(np.c_[np.linspace(.10, .985, 22), np.zeros(22)], .11, .13); n1.strand(np.c_[np.full(6, .985), np.linspace(0, 1, 6)], .13, .13); N.append(n1.m)
    br = M(); root = A(p.rail_x(11.6) - .8, 11.6, -6.0)
    for to, r in (((5.35, 12.5, p.LAND_Z - .62), .30), ((3.1, 12.4, p.LAND_Z - .62), .20), ((5.75, 14.4, p.LAND_Z - .62), .22)): br.put(trunk(root, to, r, r * .62, .75, 16))                                       # 小台底下那根粗的弯撑，从石台的侧脸上长出来
    for y in (15.5, 19.5, 23.5): x = p.rail_x(y) - 1.0; q = Way(p.FLIGHT1); j = np.argmin(np.abs(q.C[:, 1] - y - 1.2)); br.put(trunk((x, y, -5.5), q.C[j] + [.5, 0, -.7], .20, .12, .8, 12))
    z = p.DECK_Z - .62; C = A(*p.PIER, p.PIER_TOP + .6); E = resample(p.DECK, 1.05); q = E.mean(0); ang = np.arctan2(E[:, 1] - q[1], E[:, 0] - q[0]); B = []
    for i in range(len(E)):                                                                        # 小露台底下：从墩子上一圈长出来的树杈，往外翻着托住台沿
        a_ = ang[i]; s = A(*(p.PIER + A(math.cos(a_), math.sin(a_)) * 1.75), p.PIER_TOP - .3); e = E[i] + (q - E[i]) * .06
        if i % 2 == 0: B.append((s, e)); br.put(trunk(s, (*e, z), .25, .13, .95, 13, fork=(*(E[(i + 1) % len(E)] * .94 + q * .06), z)))
    s_ = Skin(lambda t, h, o_: under(t, h, o_), .004, .03); n2 = Net(s_, 26); n2.m.put(foam(s_, 26, (0, 1), 3.6, p.DECK_Z - .72, 1.25, 2.0, .075, -.05, rng(5), .13, 2, 1.25, wrap=True)); N.append(n2.m)
    o['长阶'] = Part('楼梯', [(g, '石阶'), (f, '栏')]); o['转角台'] = Part('楼梯', [(L, '石'), (lt, '地'), (lf, '栏')]); o['陡阶'] = Part('楼梯', [(a, '石阶'), (b, '栏')]); o['小露台'] = Part('楼梯', [(D, '石'), (dt, '地'), (df, '栏')]); o['窄桥'] = Part('楼梯', [(c_, '石阶'), (d, '栏')]); o['撑架'] = Part('楼梯', [(br, '石'), (M().put(N[0]).put(N[1]), '银')]); return o


def under(t, h, o):
    """小露台底下那只往外翻的罩子：下头是墩子的圆，上头是台沿的多边形。"""
    P = np.vstack([p.DECK, p.DECK[:1]]); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.asarray(t, float) % 1; h = np.asarray(h, float); c0 = p.DECK.mean(0); E = np.stack([np.interp(t * q[-1], q, P[:, i]) for i in (0, 1)], -1); E = E + (c0 - E) * .07; a = np.arctan2(E[..., 1] - c0[1], E[..., 0] - c0[0]); B = p.PIER + np.stack([np.cos(a), np.sin(a)], -1) * 1.75; v = np.clip((h - p.PIER_TOP) / (p.DECK_Z - .62 - p.PIER_TOP), 0, 1); v = (1 - (1 - v) ** .55) ** 1.25; X = B + (E - B) * v[..., None]; d = unit(E - c0); return np.concatenate([X + d * np.asarray(o, float)[..., None] if np.ndim(o) else X + d * o, np.broadcast_to(h, X.shape[:-1])[..., None]], -1)


def piers():
    """小露台底下的两个墩子：从云里升上来的石鼓，一层比一层探出来。"""
    g = M(); prof = lambda R, z: [(R * .80, -26), (R * .80, z - 9), (R * .86, z - 8.6), (R * .84, z - 8), (R * .80, z - 5), (R * .84, z - 3.6), (R * .95, z - 2.9), (R * .95, z - 2.6), (R * .90, z - 2.3), (R * .93, z - 1.2), (R * 1.0, z - .7), (R * 1.0, z - .35), (R * .97, z - .28), (R * .97, z)]
    for C, R, z in ((p.PIER, p.PIER_R, p.PIER_TOP), (p.PIER2, p.PIER2_R, p.PIER2_TOP)): g.put(lathe(prof(R, z), 28), k.move((*C, 0)))
    N = M(); w = lambda C, R: Net(Skin(lambda t, h, o: np.stack([C[0] + (R + np.asarray(o)) * np.cos(np.asarray(t) * TAU), C[1] + (R + np.asarray(o)) * np.sin(np.asarray(t) * TAU), np.broadcast_to(h, np.shape(t)) + 0.0], -1), .01, .05), TAU * R)
    for C, R, z, n in ((p.PIER, p.PIER_R * .82, p.PIER_TOP, 9), (p.PIER2, p.PIER2_R * .82, p.PIER2_TOP, 7)):
        S = w(C, R)
        for i in range(n): S.flame((i + .5) / n, z - 7.8, .74 / n, 4.6, .08, .02, 7)
        N.put(S.m)
    a = np.linspace(-1.9, 1.5, 12); W = Way(np.c_[p.PIER2[0] + (p.PIER2_R + .05) * np.cos(a), p.PIER2[1] + (p.PIER2_R + .05) * np.sin(a), np.full(12, p.PIER2_TOP)], 60); f = M(); W.put(f, fence(W.L, 1.05, 1.9, .50, 0)); return {'墩子': Part('楼梯', [(g, '石'), (N, '银'), (f, '栏')])}


# ---------- 断环台 ----------
def ring():
    """吊在半空的圆台：一圈能走的台面，当中一个洞，看得见底下的云；背着人的那一边断了一截。上头一把线收进冠里，底下一把线收成锭尖。"""
    C = p.RING; R, r, z = p.RING_R, p.RING_IN, 0.0; o = {}; n = 44; gap = (math.radians(66), math.radians(98)); a = np.linspace(gap[1], gap[0] + TAU, n + 1); ci = lambda q, h: np.stack([q * np.cos(a), q * np.sin(a), np.full(n + 1, h)], -1); mv = k.move(C)
    top = M().put(k.grid(np.stack([ci(q, 0) for q in np.linspace(r, R, 4)], 1)[:, ::-1])); g = M(); pf = [(R, 0), (R + .10, -.03), (R + .10, -.20), (R, -.26), (R - .02, -.52), (R + .14, -.62), (R + .14, -.80), (R - .12, -.95), (R - 1.0, -1.10), (r + .9, -1.02), (r + .2, -.80), (r - .10, -.62), (r - .10, -.10), (r, 0)]; g.put(k.grid(np.stack([ci(q, h) for q, h in pf], 1)))
    for j, e in ((0, -1), (n, 1)): S = np.array([[q * math.cos(a[j]), q * math.sin(a[j]), h] for q, h in pf]); m = len(S); T = np.stack([np.arange(m), (np.arange(m) + 1) % m, np.full(m, m)], 1); g.add(np.vstack([S, S.mean(0)]), T if e < 0 else T[:, ::-1])       # 断口
    f = M(); br = math.radians(180); aa = np.linspace(gap[1], gap[0] + TAU, 60)
    for b0, b1 in ((gap[1], br - .16), (br + .16, gap[0] + TAU)): b = np.linspace(b0, b1, 40); W = Way(np.c_[(R - .18) * np.cos(b), (R - .18) * np.sin(b), 0 * b], 160); W.put(f, fence(W.L, 1.20, 2.6, .56, 1))
    b = np.linspace(gap[1] + .1, gap[0] + TAU - .1, 40); W = Way(np.c_[(r + .14) * np.cos(b), (r + .14) * np.sin(b), 0 * b], 100); W.put(f, fence(W.L, 1.0, 1.9, .56, 0))
    S = Skin(lambda t, h, q: bowl(t, h, q), .004, .03); N = Net(S, TAU * R); N.m.put(foam(S, TAU * R, (0, 1), -4.0, -.88, 1.35, 1.75, .085, .02, rng(9), .10, 2, .9, wrap=True)); N.strand(np.c_[np.linspace(0, 1, 61), np.full(61, -.95)], .10, .10, .02)
    rb = M(); T0 = p.TAIL - p.RING
    for i in range(13):                                                                                        # 几根粗骨顺着线往下收
        t = i / 13; h = np.r_[np.linspace(-.9, -3.6, 5), np.linspace(-5.5, T0[2] + .4, 9)]; P = funnel(np.full(len(h), t), h, 0.0); q = np.linspace(.21, .085, len(h)); nrm = unit(P * [1, 1, 0] - np.c_[np.interp(h, [T0[2], 0], [T0[0], 0]), 0 * h, 0 * h]); rb.put(sweep(P, HEX, up=nrm, scale=np.c_[q, q]))
    o['断环台'] = Part('断环台', [(g, '石'), (top, '地'), (f, '栏'), (N.m, '银'), (rb, '银')], [np.block([[np.eye(3), C[:, None]], [np.zeros(3), 1]])]); return o


def bowl(t, h, o): return funnel(t, h, o)
def funnel(t, h, o=0.0):
    """圆台底下收成锭尖的那张面（圆台自己的坐标）：台沿下头先鼓着收，再直直地收到底下的冠里。h 从 0 往下。"""
    T = p.TAIL - p.RING; h = np.asarray(h, float); v = np.clip(h / T[2], 0, 1); R = p.TAIL_R + (p.RING_R - .35 - p.TAIL_R) * ((1 - v) ** 1.22 * .80 + .20 * np.clip(1 - v / .20, 0, 1) ** 1.3); a = np.asarray(t, float) * TAU; R = R + o; return np.stack([T[0] * v + R * np.cos(a), T[1] * v + R * np.sin(a), np.broadcast_to(h, a.shape) + 0.0], -1)


def crowns():
    """上头吊线的冠、底下收线的冠，都是一圈圈焰围起来的，尖朝外撇。"""
    g, s = M(), M(); H, R = p.HUB, p.HUB_R
    s.put(lathe([(R * .98, -.45), (R * 1.06, -.38), (R * 1.06, -.10), (R * .96, 0), (R * .96, .35), (R * 1.10, .45), (R * 1.10, .72), (R * .92, .80), (R * .80, 2.2), (R * .72, 2.7), (R * .80, 2.9), (R * .80, 3.15), (R * .55, 3.3), (R * .30, 3.9), (R * .24, 5.2), (0.02, 5.6)], 20), k.move(H))
    def around(C, r, n, w, h, z, tilt, th=.3, m=6):
        q = c.spike(w, h, th, m)
        for i in range(n): a = TAU * (i + .5) / n; d = A(math.cos(a), math.sin(a), 0); g.put(q, k.frame(C + d * r + [0, 0, z], A(-d[1], d[0], 0), -d, unit(A(d[0] * tilt, d[1] * tilt, 1))))
    around(H, R * 1.06, 14, .52, 1.5, .5, .32); around(H, R * 1.05, 14, .30, -.9 * -1, -.35, -.15, .3, 5); T, r = p.TAIL, p.TAIL_R
    s.put(lathe([(.25, -6.2), (.30, -4.6), (r * .55, -4.0), (r * .62, -3.0), (r * .95, -2.5), (r * .98, -2.2), (r * .86, -2.05), (r * .86, -1.1), (r * 1.04, -.95), (r * 1.06, -.65), (r * .95, -.5), (r * .95, .05), (r * 1.05, .15), (r * 1.05, .38), (r * .9, .45)], 18), k.move(T))
    around(T, r * .95, 12, .46, 1.35, .25, .10); around(T, r * 1.04, 7, .42, 3.3, -1.0, .30, .3, 7); around(T, r * .96, 11, .34, .95, -2.2, .25, .3, 5); N = M(); [N.put(k.rim(resample(k.flame(.50, .95, 6), .12), .045, 0, 5), k.frame(T + [r * .90 * math.cos(b), r * .90 * math.sin(b), -2.05], (-math.sin(b), math.cos(b), 0), (-math.cos(b), -math.sin(b), 0), UP)) for b in np.arange(11) * TAU / 11]; g.put(N); return {'冠': Part('断环台', [(s, '石'), (g, '银')])}


def parts():
    o = terrace(); o |= rails(); o |= climb(); o |= piers(); o |= ring(); o |= crowns(); return o


if __name__ == '__main__': [print(n, x, sum((2 * len(m.arrays()[1]) + len(m.arrays()[2])) * len(q.at or [0]) for m, x_ in q.meshes)) for n, q in parts().items() for x in [[y for _, y in q.meshes]]]
