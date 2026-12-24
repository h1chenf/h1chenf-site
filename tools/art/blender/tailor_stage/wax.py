"""融蜡：蜡是肉，从灯骨、门檐、柱头、台口上淌下来，落地摊成一滩。
每一处都说得出从哪来：塔尖和柱脚的蜡烛烧化了，顺着檐口、柱身往下走，在檐边挂成蜡坠，最后积在柱脚。
人打斗的那条线（台口边往里 1 米到 4 米）地上不放蜡。
用法：wax.py [名字 ...]（不给名字就全做，四个一起跑，结果存 npz）。长度米，半径厘米。"""
import math, os, subprocess, sys, time, numpy as np
import kit as k, gate, hall, arch
from kit import M, A, ss, noise1, rng, unit, curve, circle
UP = A(0, 0, 1)


# ---------- 蜡的几种样子 ----------
def amounts(n, L, seed, cover=.55, size=1.0):
    """一条边上哪一段有蜡、多厚：0 是没有。cover：大约多少长度有蜡。"""
    x = np.linspace(0, L, n); a = noise1(x / size, seed) * .7 + noise1(x / size * 2.7, seed + 1) * .3; t = np.quantile(a, 1 - cover); return ss(0, .55, a - t + .02) * (a > t)


def edge(P, out=None, seed=0, cover=.55, lens=.5, r=2.4, over=.12, step=.10, size=1.0, hug=0.0, amount=None):
    """沿一条檐口 P 挂下来的蜡：檐面上摊一层，边上一道厚棱，底下长短不齐的蜡坠。
    out：檐口朝外的方向；over：檐面上往里摊多深；hug：坠子往里贴多少（0 是悬空）。"""
    P = np.asarray(P, float); g = rng(seed * 13 + 5); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; n = max(16, int(L / .05)); q = np.linspace(0, L, n); C = np.stack([np.interp(q, s, P[:, a]) for a in range(3)], -1); T = unit(np.gradient(C, axis=0))
    O = unit(np.cross(T, UP)) if out is None else np.asarray(out, float); O = unit(np.stack([np.interp(q, s, O[:, a]) for a in range(3)], -1)) if out is not None and O.ndim == 2 else np.broadcast_to(unit(O), C.shape); a = amounts(n, L, seed, cover, size) if amount is None else np.asarray(amount(q), float); ch = []; on = a > .12; i = 0
    while i < n:
        if not on[i]: i += 1; continue
        j = i
        while j < n and on[j]: j += 1
        if j - i > 3:
            w = np.arange(i, j); t = np.linspace(0, 1, j - i); f = (.50 + .75 * a[w]) * (.55 + .45 * ss(0, .16, np.minimum(t, 1 - t)))
            ch.append((C[w] - O[w] * over * .45 + UP * r * .0012, over * 52 * f, r * .42 * f, O[w])); ch.append((C[w] + O[w] * r * .0018 - UP * (r * .004 * (.5 + noise1(q[w] * 100 / r / 5, seed + 4)))[:, None], r * f * (1 + .50 * noise1(q[w] * 100 / r / 4, seed + 3)), None, None))
        i = j
    x = g.uniform(0, step)
    while x < L:
        i = min(n - 1, int(x / L * (n - 1))); d = a[i]; sag = lambda ln, u: O[i] * (hug * ss(0, min(1, .30 / max(ln, .05)), u))[:, None]
        if d > .12:
            ln = lens * (.12 + d) * (.16 + .84 * g.random() ** 1.6); p = C[i] + O[i] * r * .004
            if g.random() < .62:                                                                                                    # 一片圆头的舌头，底下可能再坠一滴
                lt = ln * g.uniform(.45, .75); u = np.linspace(0, 1, 9); w = r * g.uniform(1.5, 2.9) * (.7 + .4 * d); ch.append((p - UP * (lt * u)[:, None] - sag(lt, u), w * (1 - .30 * u) * np.r_[np.ones(7), .90, .66], r * .80 * (1 - .15 * u), T[i]))
                if g.random() < .65: D = k.drip(p - UP * lt * .86 + T[i] * w * g.uniform(-.004, .004) - O[i] * hug * min(1, lt / .3), ln - lt * .86 + .03, r * g.uniform(.75, 1.05), seed * 91 + i, sway=.01); ch.append(D)
            else: D = k.drip(p, ln, r * g.uniform(.75, 1.15) * (.7 + .4 * d), seed * 91 + i, sway=.01); ch.append((D[0] - sag(ln, np.linspace(0, 1, len(D[0]))), D[1], None, None))
        x += step * g.uniform(.6, 1.7)
    return ch


def flow(S, p0, n, t0, L, r, seed=0, spread=1.25, fill=.5):
    """贴着一个面往下淌的一股：n 道并在一起，中间的走得最远，底下散成几根，梢头鼓着。
    S(p, t, off)：面上横向 p、往下 t 的地方，离面 off 米的点。"""
    g = rng(seed * 29 + 13); ch = []; half = max((n - 1) / 2, .5); W = half * spread * r / 100
    for j in range(n):
        q = (j - (n - 1) / 2) / half; l = L * (1 - .50 * abs(q) ** 1.4) * g.uniform(.42, 1.12) if n > 1 else L; rr = r * g.uniform(.72, 1.30); m = max(9, int(l / (r * .022))); u = np.linspace(0, 1, m); t = t0 + g.uniform(-.6, .6) * r / 100 + l * u
        p = p0 + q * W * (1 - .30 * ss(.1, 1, u)) + .55 * r / 100 * noise1(t / (r * .16), seed * 7 + j) * ss(0, .2, u); w = rr * (1.20 - .58 * ss(.05, .60, u) + .13 * noise1(t / (r * .055), seed * 5 + j)); w[-3:] = [rr * .74, rr * .98, rr * .72]; ch.append((S(p, t, w * .0034), w, None, None))
    if n > 2 and fill: l = L * fill; u = np.linspace(0, 1, max(6, int(l / (r * .05)))); w = 100 * W * (1.05 - .45 * u ** 1.6); c = S(p0 + 0 * u, t0 + l * u, r * .0020); e = S(p0 + .01 + 0 * u, t0 + l * u, r * .0020); ch.append((c, np.maximum(w, r), r * .78, unit(e - c)))
    return ch


def post(c, R):
    """圆柱面。c：柱心 (x, y)；R：高度 → 半径。横向 p 是沿柱面的弧长（0 朝台下），t 从 z=0 往下记负高度。"""
    Rf = R if callable(R) else (lambda z: 0 * np.asarray(z, float) + R)
    def S(p, t, off): z = -np.asarray(t, float); q = Rf(z); a = np.asarray(p) / np.maximum(q, .05) - math.pi / 2; return np.stack(np.broadcast_arrays(c[0] + (q + off) * np.cos(a), c[1] + (q + off) * np.sin(a), z), -1)
    return S


def skirt(c, ledges, seed=0, r=3.0, arc=(-2.2, 2.2), cover=.86, face=-math.pi / 2):
    """柱脚：上头滴下来的蜡积在一级级台面上，再漫过边往下淌，一直连到地上那滩。ledges：[(台面高, 台面半径)]。"""
    ch = []; a = np.linspace(*arc, 40) + face
    for i, (z, R) in enumerate(ledges): P = np.c_[c[0] + R * np.cos(a), c[1] + R * np.sin(a), 0 * a + z]; ch += edge(P, np.c_[np.cos(a), np.sin(a), 0 * a], seed * 3 + i, cover, z * 1.05 if i == 0 else (z - ledges[i - 1][0]) * 1.4, r, R * .28, r * .024, R * 1.6)
    return ch


def pool(c, R, seed=0, n=13, th=2.2, squash=1.0, z=0.0, blobs=True, layers=2):
    """地上一滩：圆头的舌头往外淌，旧的在底下，新的一层压在上面。"""
    g = rng(seed * 19 + 7); ch = []
    for k0 in range(layers):
        Rk = R * (1 - .34 * k0); c0 = A(c[0] + g.normal(0, .06) * R * k0, c[1] + g.normal(0, .06) * R * k0, z + th * .0075 * k0)
        for i in range(n):
            a = 2 * math.pi * (i + g.uniform(-.3, .3)) / n; L = Rk * g.uniform(.74, 1.08); u = np.linspace(0, 1, 9); e = A(math.cos(a), math.sin(a) * squash, 0); s = unit(A(-e[1], e[0], 0)); w = 100 * Rk * math.pi / n * g.uniform(1.0, 1.45); P = c0 + e * (L * u)[:, None] + s * (.06 * L * noise1(u * 2, seed + i + 50 * k0))[:, None]
            ch.append((P, w * (.80 + .30 * np.sin(np.pi * u)) * np.r_[np.ones(7), .92, .74], th * (1.15 - .25 * u) * np.r_[np.ones(7), .94, .78], s))
    for i in range(int(n * .6) if blobs else 0): a, q = g.uniform(0, 2 * math.pi), R * g.uniform(1.15, 1.8); p = A(c[0] + math.cos(a) * q, c[1] + math.sin(a) * q * squash, z + .001); rr = g.uniform(1.4, 3.6); ch.append((np.stack([p - [rr * .002, 0, 0], p + [rr * .002, 0, 0]]), rr, rr * .45, A(0, 1, 0)))                       # 溅开的蜡点
    return ch


def candle(c, r, h, seed=0, z=0.0, base=1.9):
    """一支烧过的蜡烛：口沿高低不平、一边淌穿了，身上挂着几道，脚下一圈。r 厘米，h 米。返回 (蜡, 芯)。"""
    g = rng(seed * 23 + 11); c = A(c[0], c[1], z); a = np.linspace(0, 2 * np.pi, 33); a0 = g.uniform(0, 2 * np.pi); low = np.exp(-(((a - a0 + np.pi) % (2 * np.pi) - np.pi) / .55) ** 2); lean = A(*g.normal(0, .012, 2), 0) * h; at = lambda u: c + UP * (h * u) + lean * u * u
    u = np.linspace(-.02, 1, 12); ch = [(np.stack([at(q) for q in u]) - UP * r * .006, r * (1.10 - .12 * u + .03 * noise1(u * 5, seed)), None, None)]; top = at(1.0); lip = r * (.30 * noise1(a * 1.5, seed + 2) * np.sin(a / 2) - 1.5 * low) / 100
    ch.append((np.c_[top[0] + r * .0084 * np.cos(a), top[1] + r * .0084 * np.sin(a), top[2] + lip], r * .22 * (1 + .2 * np.sin(a * 3)), None, None))
    for i, b in enumerate([a0, *(a0 + 2 * np.pi * (np.arange(1, 7) + g.uniform(-.3, .3, 6)) / 7)]):
        L = h * (g.uniform(.55, .98) if i == 0 else g.uniform(.12, .62)); t = np.linspace(0, 1, 12); w = r * (.40 if i == 0 else g.uniform(.17, .28)); q = r * (1.02 + .06 * t) / 100; b2 = b + .12 * noise1(t * 3, seed + i); P = np.stack([at(1 - L / h * x) for x in t]); P[:, 0] += q * np.cos(b2); P[:, 1] += q * np.sin(b2); W = w * (1 - .45 * ss(0, .6, t)); W[-2:] = [w * .85, w * .6]; ch.append((P, W, None, None))
    if base: ch += pool(c, r * base / 100, seed, 9, max(1.0, r * .16), blobs=False, z=z)
    d = A(*g.normal(0, .3, 2), 0) * .02; return ch, k.tube(curve(A(top - [0, 0, .01], top + d * .4 + [0, 0, .022], top + d + [0, 0, .045 + r * .002]), 6), np.linspace(.0042, .0026, 6) * (1 + r / 14), 5)


def mesh(ch, h=1.5, kk=2.6):
    """太细的地方撑到网格抓得住，不然会断成一截一截。"""
    lo = h * .62; return k.wax([(P, np.maximum(r, lo), None if r2 is None else np.maximum(r2, lo), s) for P, r, r2, s in ch], h=h, k=kk)


# ---------- 各处 ----------
def gate_wax(seed=0):
    """一侧的门：蜡从塔尖蜡烛淌到腰檐，再顺着大柱到柱脚；门拱山花、栏杆、上层檐口也挂着。局部坐标 (u, y, z)。"""
    C, SPR, LEN = gate.C, gate.SPR, gate.LEN; g = rng(seed); ch = []; wk = M(); x1, x2 = C - SPR, C + SPR
    lip = A([.02, -.313, 0], [x1 - .673, -.313, 0], [x1 - .673, -.813, 0], [x1 + .673, -.813, 0], [x1 + .673, -.313, 0], [x2 - .673, -.313, 0], [x2 - .673, -.813, 0], [x2 + .673, -.813, 0], [x2 + .673, -.313, 0], [LEN - .35, -.313, 0]) + UP * 5.372
    for i, x in enumerate((x1, x2)):
        pier = lambda p, t, off, x=x: np.stack(np.broadcast_arrays(x + np.asarray(p, float), np.interp(t, [-7.44, -7.25, -7.02, -6.9, -5.68, -5.64, -5.42], [-.50, -.53, -.575, -.530, -.525, -.575, -.60]) - off, -np.asarray(t, float)), -1)
        ch += pool((x, -.34), .17, seed + 21 + i, 9, 3.2, 1, 7.44, False, 1); ch += flow(pier, -.10, 4, -7.44, 1.95, 2.3, seed + 15 + i) + flow(pier, .11, 3, -7.44, 1.15, 2.1, seed + 17 + i) + flow(pier, .02, 1, -7.44, .5, 1.8, seed + 19 + i)
        ch += pool((x - .06, -.66), .30, seed + 23 + i, 9, 2.6, .45, 5.385, False, 1); front = A([x - .673, -.60, 5.372], [x - .673, -.813, 5.372], [x + .673, -.813, 5.372], [x + .673, -.60, 5.372]); ch += edge(front, None, seed + 11 + i, .55, .85, 3.6, .20, .11, .8)
        cap = post((x, -.40), lambda z: np.interp(z, [.86, 1.0, 3.55, 3.72, 3.98, 4.03, 4.12], [.20, .165, .168, .205, .27, .302, .302])); ch += flow(cap, -.16, 5, -4.12, 1.9, 2.3, seed + 31 + i) + flow(cap, .13, 4, -4.12, 3.1, 2.4, seed + 33 + i) + flow(cap, .30, 3, -4.12, .8, 2.0, seed + 35 + i) + flow(cap, -.34, 2, -4.12, .6, 1.9, seed + 37 + i)
        a = np.linspace(math.pi * 1.02, math.pi * 1.98, 26); ch += edge(np.c_[x + .30 * np.cos(a), -.40 + .30 * np.sin(a), 0 * a + 4.12], None, seed + 41 + i, .7, .34, 2.6, .10, .09, .4)
        ch += skirt((x, -.40), [(.435, .355), (.60, .315)], seed + 51 + i, 3.0); ch += pool((x, -.52), .66, seed + 61 + i, 15, 2.6, .72)
    ch += edge(lip[[8, 9]], None, seed + 14, .5, .55, 3.0, .14, .12, .8)
    P = gate.open_path(gate.arch(.93), .06); P = P[(np.abs(P[:, 0] - C) < 1.27) & (P[:, 1] > gate.ZS)]; T = unit(np.gradient(P, axis=0)); N = np.stack([T[:, 1], -T[:, 0]], 1); N = N * np.sign((N * (P - A(C, 2.6))).sum(1))[:, None]; Q = np.c_[P[:, 0] + N[:, 0] * .055, np.full(len(P), -.405), P[:, 1] + N[:, 1] * .055]   # 山花背上
    s = np.linspace(-1, 1, len(P)); am = np.exp(-((s - .02) / .16) ** 2) + .85 * np.exp(-((s - .46) / .20) ** 2) + .75 * np.exp(-((s + .86) / .13) ** 2) + .45 * np.exp(-((s + .40) / .07) ** 2); am = np.clip(am * (1 + .25 * noise1(s * 9, seed + 3)), 0, 1.15); on = np.flatnonzero(am > .22)          # 从顶花往两边淌，一边长一边短
    for w in np.split(on, np.flatnonzero(np.diff(on) > 1) + 1):
        if len(w) > 2: ch.append((Q[w], 1.6 + 3.2 * am[w], 1.4 + 2.2 * am[w], None)); ch.append((np.c_[P[w, 0], np.full(len(w), -.452), P[w, 1]], 1.4 + 3.6 * am[w], 1.3 + .9 * am[w], A(0, 0, 1)))
    for m in on[::1]:
        if g.random() < .42 * am[m]: ch.append(k.drip(A(P[m, 0] - N[m, 0] * .05, -.455, P[m, 1] - N[m, 1] * .05), (.10 + .62 * am[m]) * g.uniform(.25, 1.1), 2.5 * g.uniform(.7, 1.25), seed * 31 + m))
    ch += edge(A([.05, -.18, 9.73], [LEN - .3, -.18, 9.73]), None, seed + 72, .5, .9, 4.0, .14, .16, 1.1)
    for x, y, r, h in ((x2 + .62, -.86, 5.2, .46), (x2 + .44, -1.02, 3.8, .24), (x2 + .74, -1.00, 3.2, .13), (x1 - .30, -.98, 4.4, .30), (x1 - .16, -1.10, 3.0, .12)): a, b = candle((x + g.uniform(-.03, .03), y), r, h * g.uniform(.85, 1.2), seed + int(x * 100)); ch += a; wk.put(b)      # 柱脚的蜡烛头
    return dict(蜡=M().put(mesh(ch, 1.5, 2.4), gate.XF), 芯=M().put(wk, gate.XF))


def prosc_wax(seed=0):
    """台口柱：柱头上积着一圈，往下淌。"""
    c = (8.50, 3.02); a = np.linspace(-math.pi, 0, 36); ring = lambda r, z: np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), 0 * a + z]; ch = edge(ring(.515, 8.08), None, seed + 1, .85, 1.1, 3.6, .16, .10, .5) + edge(ring(.525, 4.17), None, seed + 2, .7, .7, 3.0, .12, .10, .5)
    S = post(c, lambda z: np.interp(z, [0, 7.6, 7.75, 8.1], [.40, .40, .50, .52])); ch += flow(S, -.35, 5, -8.08, 3.6, 3.4, seed + 3) + flow(S, .25, 6, -8.08, 2.4, 3.6, seed + 4) + flow(S, .02, 3, -8.08, 4.6, 3.0, seed + 5) + flow(S, -.10, 4, -3.72, 2.0, 3.2, seed + 6) + flow(S, .36, 3, -3.72, 1.2, 3.0, seed + 7)
    ch += skirt(c, [(.30, .635), (.60, .58)], seed + 8, 3.8) + pool((c[0], c[1] - .1), 1.0, seed + 9, 15, 3.2, .8); return dict(蜡=mesh(ch, 2.0, 3.0))


def rib_wax(seed=0):
    """后厅一道灯骨：高处往里弯的地方挂着长蜡坠，环箍上积蜡，顺着前头那根圆骨淌下来，脚下一滩、一丛蜡烛。"""
    g = rng(seed * 7 + 1); ch = []; wk = M(); at = lambda dy, z, i: hall.on(dy, float(hall.at_z(z)), i)
    face = lambda d: .47 + .60 * np.exp(-(np.asarray(d) / .30) ** 4)                                                                    # 骨的正面：中间一根圆骨最突出
    def S(p, t, off): p, t = np.broadcast_arrays(np.asarray(p, float), np.asarray(t, float)); return hall.on(p, hall.at_z(-t), face(p) + off)
    for i, (z0, n, L, r, p) in enumerate(((36.0, 7, 9.5, 9, .0), (36.0, 4, 6.0, 8, -.34), (27.4, 5, 7.5, 8.5, .20), (27.4, 3, 4.5, 8, -.36), (22.4, 7, 7.5, 9, -.06), (22.4, 3, 3.0, 7.5, .40), (17.4, 7, 9.5, 9, .05), (17.4, 3, 4.5, 8, -.42), (17.4, 1, 12.5, 7, .16))): ch += flow(S, p + g.uniform(-.08, .08), n, -z0, L * g.uniform(.8, 1.2), r, seed * 9 + i)
    for i in range(16): z = g.uniform(20.5, 34); ch.append(k.drip(at(g.uniform(-.38, .38), z, .98), g.uniform(.6, 3.4) * (1 if z > 23 else .6), g.uniform(7, 14), seed * 50 + i, sway=.008))
    for j, (zc, rr, L) in enumerate(((27.6, .67, 2.6), (22.6, .72, 2.8), (17.6, .76, 2.4), (4.95, .90, 1.7))):
        o = at(0, zc - .05, .45); n = hall.nrm(float(hall.at_z(zc))); a = np.linspace(-1.35, 1.35, 22); P = o + n * (rr * np.cos(a))[:, None] + A(0, 1, 0) * (rr * np.sin(a))[:, None]; ch += edge(P, unit(P - o), seed + 5 * j, .8, L * .8, 10.0, .30, .27, .9)
    ch += skirt(tuple(at(0, 0, .45)[:2]), [(.52, 1.15), (1.10, 1.05)], seed + 40, 8.5, (-1.9, 1.9), face=math.pi); ch += pool((9.75, 0), 1.45, seed + 41, 15, 5.0, 1.15)
    for i, (x, y, r, h) in enumerate(((9.42, -.70, 17, 2.0), (8.98, -.18, 13, 1.25), (9.45, .62, 15, 1.6), (8.86, .42, 10, .75), (9.12, 1.02, 11, 1.0), (9.05, -.95, 9, .45), (8.66, .02, 8, .28))): a, b = candle((x + g.uniform(-.08, .08), y + g.uniform(-.08, .08)), r * g.uniform(.9, 1.1), h * g.uniform(.7, 1.15), seed * 9 + i); ch += a; wk.put(b)
    return dict(蜡=mesh(ch, 3.4, 5.0), 芯=wk)


def bay_wax(seed=0):
    """开间墙裙上那道大线脚：边上挂着一溜。"""
    y = np.linspace(.5, hall.BAY - .5, 40); P = hall.on(y, float(hall.at_z(hall.CORN + .30)), .52); return dict(蜡=mesh(edge(P, A(-1, 0, 0), seed + 3, .5, 1.2, 8.0, .22, .30, 1.4), 3.4, 5.0))


def end_wax(seed=0):
    """尽头：窗棂那几支蜡烛从托盘上往下滴，两边长窗的窗台、墙裙线脚上也挂着。"""
    YE = hall.YE; y1 = YE + 1.55 - .21; g = rng(seed); ch = []
    for x, zc, z2, r in ((0, 13.6, 18.9, 14), (-1.42, 12.4, 16.9, 10), (1.42, 12.4, 16.9, 10)):
        for z in (zc, z2):
            for i in range(6): a = 2 * math.pi * (i + g.uniform(-.3, .3)) / 6; q = r * .0165; ch.append(k.drip(A(x + q * math.cos(a), y1 + q * math.sin(a), z + .02), g.uniform(.6, 3.0), g.uniform(4.5, 8), int(z * 10) + i))
            t = np.linspace(0, 2 * math.pi, 20); ch.append((np.c_[x + r * .016 * np.cos(t), y1 + r * .016 * np.sin(t), 0 * t + z + .03], 5.5, None, None))
    for q in (-1, 1):
        x = q * hall.SW['x']; ch += edge(A([x - 1.5, YE - .56, 5.66], [x + 1.5, YE - .56, 5.66]), A(0, -1, 0), seed + 3 + q, .8, 2.4, 7.5, .25, .22, .8); a, b = sorted((q * 5.8, q * 11.3)); ch += edge(A([a, YE - .42, 4.90], [b, YE - .42, 4.90]), A(0, -1, 0), seed + 7 + q, .6, 1.8, 7.0, .25, .25, 1.0)
    return dict(蜡=mesh(ch, 4.0, 5.5))


def stage_wax(seed=0):
    """台沿：脚灯是几丛矮蜡烛头，蜡漫过台口边，顺着台沿板往下挂；越靠两头越厚，当中留得干净。"""
    YF = arch.YF; g = rng(seed + 2); ch = []; wk = M(); 
    spots = [(-9.35, 1.0, 1.7), (-6.75, .62, 1.2), (5.45, .50, .95), (8.45, 1.0, 2.1)]                                   # (在哪, 多厚, 多宽)
    for i, (x, w, L) in enumerate(spots):
        P = A([x - L / 2, YF - .092, 0], [x + L / 2, YF - .092, 0]); f = lambda q, L=L, i=i, w=w: np.sin(np.pi * np.clip(q / L, 0, 1)) ** .6 * (.40 + .60 * w) * (.85 + .3 * noise1(q * 4, seed + i)); ch += edge(P, None, seed + 20 + i, 1, .25 + .95 * w, 3.0, .24 + .10 * w, .13, amount=f, hug=.02)
        for j in range(1 + round(w * 3)): r = g.uniform(3.0, 5.0); p = (x + (j - w * 1.5) * .26 + g.uniform(-.05, .05), YF + .14 + g.uniform(-.04, .06)); a, b = candle(p, r, g.uniform(.035, .10), seed + 100 + i * 5 + j, base=2.2); ch += a; wk.put(b)
    return dict(蜡=mesh(ch, 1.4, 2.0), 芯=wk)


def mound(seed=0):
    """八音盒最长那根蜡的正底下：滴了不知多少年，地上积起一小堆，边上溅着蜡点，中间还连着一根细细的蜡丝。"""
    import musicbox as mb
    V = mb.wax_parts()['八音盒_蜡'][0].arrays()[0]; p = V[V[:, 2].argmin()]; c = (float(p[0]), float(p[1])); g = rng(seed); ch = pool(c, .66, seed + 1, 15, 2.6, .85, 0, True, 2) + pool(c, .36, seed + 3, 11, 3.4, .9, .035, False, 2) + pool(c, .20, seed + 5, 9, 4.2, 1, .085, False, 1)
    for i in range(8): a, q = g.uniform(0, 2 * math.pi), .20 * g.random() ** .6 * (i > 0); h = (.30 if i == 0 else .20 * (1 - q / .40) * g.uniform(.5, 1.2)) + .08; u = np.linspace(0, 1, 7); ch.append((np.c_[c[0] + q * math.cos(a) + 0 * u, c[1] + q * math.sin(a) * .85 + 0 * u, .03 + h * u], (8.5 if i == 0 else 6.5) * (1 - .62 * u ** .8), None, None))
    z0 = float(p[2]) + .06; t = np.linspace(0, 1, 60); w = .55 + .35 * noise1(t * 9, 3) + 1.1 * np.exp(-((t * 7.3) % 1 - .5) ** 2 / .012) * (t > .1); ch.append((np.c_[c[0] + .012 * noise1(t * 3, 1), c[1] + .012 * noise1(t * 3, 2), z0 + (.20 - z0) * t], np.clip(w * .85, .5, 1.4), None, None)); return dict(蜡=mesh(ch, 1.2, 1.8))


JOBS = {'侧门蜡_右': lambda: gate_wax(0), '侧门蜡_左': lambda: gate_wax(4), '台口柱蜡_右': lambda: prosc_wax(0), '台口柱蜡_左': lambda: prosc_wax(5), '灯骨蜡_1': lambda: rib_wax(1), '灯骨蜡_2': lambda: rib_wax(2), '灯骨蜡_3': lambda: rib_wax(3),
        '开间蜡_1': lambda: bay_wax(1), '开间蜡_2': lambda: bay_wax(2), '尽头蜡': end_wax, '台沿蜡': stage_wax, '地上的蜡堆': mound}


def make(name):
    t = time.time(); out = {}
    for x, m in JOBS[name]().items():
        if not m.V: continue
        V, Q, T, K = m.arrays(); out |= {x + '_V': V.astype(np.float32), x + '_Q': Q.astype(np.int32).reshape(-1, 4), x + '_T': T.astype(np.int32).reshape(-1, 3)}
    np.savez_compressed(f'{k.WORK}/wax_{name}.npz', **out); print(name, {x[:-2]: len(v) for x, v in out.items() if x.endswith('_V')}, round(time.time() - t, 1), 's', flush=True)


def load(name):
    z = np.load(f'{k.WORK}/wax_{name}.npz'); P = {}
    for x in ('蜡', '芯'):
        if x + '_V' in z.files: m = M(); V = z[x + '_V'].astype(float); m.add(V, z[x + '_Q']) if len(z[x + '_Q']) else None; m.add(V, z[x + '_T']) if len(z[x + '_T']) else None; P[x] = m
    return P


def parts():
    """{名字: (网格, 材质, 平移列表或 None)}。灯骨三种、开间两种，轮着摆，左右错开。"""
    P = {}; Y = [*hall.RIBS, hall.YE - .1]
    for sd, f, o in (('右', lambda m: m, 0), ('左', k.mirrored, 1)):
        for n in ('侧门蜡', '台口柱蜡'): P |= {f'{n}_{sd}_{x}' if x != '蜡' else f'{n}_{sd}': (f(m), x, None) for x, m in load(f'{n}_{sd}').items()}
        for i in range(3): P |= {f'灯骨蜡_{sd}{i + 1}' + ('' if x == '蜡' else '_' + x): (f(m), x, [(0, y, 0) for j, y in enumerate(Y) if (j + o) % 3 == i]) for x, m in load(f'灯骨蜡_{i + 1}').items()}
        for i in range(2): P[f'开间蜡_{sd}{i + 1}'] = (f(load(f'开间蜡_{i + 1}')['蜡']), '蜡', [(0, y, 0) for j, y in enumerate(hall.RIBS) if (j + o) % 2 == i])
    for n in ('尽头蜡', '台沿蜡', '地上的蜡堆'): P |= {n + ('' if x == '蜡' else '_' + x): (m, x, None) for x, m in load(n).items()}
    return P


if __name__ == '__main__':
    N = sys.argv[1:] or list(JOBS)
    if len(N) == 1: make(N[0])
    else:
        env = {**os.environ, 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}; run = []
        for n in N:
            while sum(p.poll() is None for p in run) >= 4: time.sleep(.2)
            run.append(subprocess.Popen([sys.executable, __file__, n], env=env))
        [p.wait() for p in run]
