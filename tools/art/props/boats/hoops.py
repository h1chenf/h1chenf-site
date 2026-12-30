"""只剩篷架子的船：小一号，席子烂光了，剩几根弯架子，一根歪一个样；有一根从顶上折断，那半截让顶上的长篾吊着，头朝下晃在舱里。
船头朝左、往里去。_a 船和架子，_b 吊着的那半截和绳子。出文件时水面是 y = 0。"""
from mats import *

SIZE = 2048
B = [dict(x=-1.45, lean=-14, skew=0.03, turn=4), dict(x=-0.84, lean=-3, H=0.97, skew=-0.05), dict(x=-0.20, lean=5, H=1.04), dict(x=0.44, lean=15, H=0.84, W=1.06, skew=0.10, turn=-7), dict(x=1.14, lean=26, H=0.80, skew=0.02, turn=9)]


def frame(h, W=0.60, H0=0.74):
    ts = np.linspace(0, 1, 801); ln = h.side(ts, 1.0)
    f, A = arch(W, H0, 2.1)
    def P(x, s, out=0.0, lean=0.0, W=1.0, H=1.0, skew=0.0, dy=0.0, dz=0.0, turn=0.0):
        """一根架子：lean 顶往船头倒多少度，W、H 撑开、压扁几成，skew 顶往那边歪（米），turn 绕着竖轴拧多少度"""
        s = np.asarray(s, float); y, z = f(s); e = 1e-3; y2, z2 = f(s + e); y1, z1 = f(s - e); ty, tz = y2 - y1, z2 - z1; l = np.hypot(ty, tz)
        y, z = y - tz / l * out, z + ty / l * out
        gy, gz = np.interp(x, ln[:, 0], ln[:, 1]), np.interp(x, ln[:, 0], ln[:, 2])
        z = z * (gz + 0.01) / 0.60 * W - skew * np.sin(np.pi * np.clip(s, 0, 1)) + dz; y = y * H
        a, b = np.radians(lean), np.radians(turn)
        return np.stack([x + y * np.sin(a) + z * np.sin(b), gy - 0.02 + dy + y * np.cos(a), z * np.cos(b)], -1)
    return P, A


def build():
    k = Kit('zc_boat_hoops', 47)
    k.moss = 0.7; k.thrift = 1.2; k.deep = -0.13; k.lift, k.airy = 2.0, 0.35
    rng = k.rng
    h = Hull([(-2.02, 0.10, 0.33), (-1.4, 0.012, 0.42), (-0.1, 0.0, 0.46), (1.25, 0.03, 0.39), (2.10, 0.22, 0.20)],
             [(-2.45, 0.53, 0.40), (-1.4, 0.445, 0.545), (-0.1, 0.43, 0.60), (1.25, 0.52, 0.50), (2.72, 0.84, 0.215)], thick=0.026, belly=0.018)
    one, zero = (lambda t: 1.0), (lambda t: 0.0)
    g1 = lambda t: 0.50 + 0.04 * np.sin(t * 4 + 1)
    S = {}
    for z in (1, -1):
        for a, b in ((zero, g1), (g1, one)):
            S[z, b is one] = h.strake(k, a, b, z, lift=rng.uniform(0, 0.004), flags=3, putty=0.6, oil=0.4, crack=1.3, tol=0.0036)
        t = np.linspace(0, 1, 70)
        p = h.side(t, 1.0, z) + [0, 0.013, 0] + h.out(t, 1.0, z) * 0.010
        S[z, 'cap'] = k.board(p, np.array([0, 1.0, 0]) + h.out(t, 1.0, z) * 0.14, 0.046, 0.030, ends=(rot(0.02, 0.05, bev=0.01), sawn(bev=0.008)), rag=0.004, crack=1.8, chip=0.010, tol=0.0036)
    for i in range(3):
        t = np.linspace(0, 1, 60); q = h.side(t, 0.0); a, b = -1 + i * 2 / 3, -1 + (i + 1) * 2 / 3
        k.board(np.stack([q[:, 0], q[:, 1] + 0.013, q[:, 2] * (a + b) / 2], 1), [0, -1, 0], (q[:, 2] / 3 + 0.002, q[:, 2] / 3 + 0.002), 0.026, dens=0.4, crack=0.5, tol=0.006, cols=0)
    for end_, t, n in ((1, 1.0, 3), (-1, 0.0, 2)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(n):
            c0, c1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2; up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_; m = m - face * 0.012
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.028, flags=3, putty=0.5, tol=0.003)
    fore = h.deck(k, 1.55, 2.68, 7, thick=0.026, up=0.030, crack=1.8, chip=0.012, round=0.007, relief=0.0024, tol=0.0032)
    aft = h.deck(k, -2.42, -1.62, 4, thick=0.026, up=0.030, crack=1.7, chip=0.012, round=0.007, relief=0.0024, skip=(2,), tol=0.0032)
    for x in (-1.62, 1.55): h.cross(k, x, 0.27, 0.16, 0.026, [1.0, 0, 0], oil=0.7, dens=0.6, tol=0.004)
    for x in (-0.55, 0.62):                                          # 两道横肋，坐人的那块板早没了
        h.cross(k, x, 0.10, 0.045, 0.045, [1.0, 0, 0], oil=0.6, dens=0.6, tol=0.004)
        for z in (1, -1):
            t = [h.t_at(x, g) for g in (0.02, 0.5, 0.96)]
            q = np.array([h.side(np.array(tt), g, z) - h.out(np.array(tt), g, z) * 0.046 for tt, g in zip(t, (0.02, 0.5, 0.96))])
            k.board(q + [0, 0.02, 0], [1.0, 0, 0], 0.022, 0.042, ends=(sawn(), rot(0.012, 0.03)), oil=0.6, dens=0.7, tol=0.004)
    # 舱底一汪雨水
    t = np.linspace(0.10, 0.84, 25); q = h.side(t, 0.30); w = np.interp(t, [0.10, 0.2, 0.7, 0.84], [0.1, 0.94, 0.94, 0.1])
    v = np.concatenate([np.stack([q[:, 0], np.full(25, 0.115), q[:, 2] * s * w], 1) for s in (-1, 1)])
    k.sheet(v, [(i, i + 25, i + 1) for i in range(24)] + [(i + 1, i + 25, i + 26) for i in range(24)], mat=1, dens=0.35)
    P, A = frame(h)
    def hoop(x, s0=-0.03, s1=1.03, ends=None, r=0.022, **q):
        s = np.linspace(s0, s1, 28)
        return k.half(P(x, s, 0.0, **q), P(x, s, -0.2, **q) - P(x, s, 0.0, **q), r, 0.004, ends=ends or (rot(0.01, 0.02, bev=0.006), rot(0.01, 0.02, bev=0.006)), dens=1.0, crack=1.6, chip=0.004, tol=0.0060, cols=6)
    Hs = [hoop(**B[0]), hoop(**B[1]), hoop(s1=0.46, ends=(rot(0.01, 0.02), snap(0.16, 0.014)), **B[2]), hoop(**B[3]), hoop(s1=0.40, ends=(rot(0.01, 0.02), snap(0.12, 0.012)), **B[4]), hoop(s0=0.74, ends=(snap(0.10, 0.012), rot(0.01, 0.02)), **B[4])]
    # 顶上那条长篾：绑在一根根架子外头，过了最后一根就折了，头耷拉着
    free = lambda q: {a: b for a, b in q.items() if a != 'x'}
    top = [P(q['x'], 0.5, 0.030, **free(q)) for q in B[:4]]
    a, b = top[0] - unit(top[1] - top[0]) * 0.32 + [0, -0.03, 0], top[3] + [0.30, -0.05, 0.02]
    L_top = k.half([a, top[0], (top[0] + top[1]) / 2 + [0, -0.022, 0], top[1], top[1] * 0.5 + top[3] * 0.5 + [0, -0.055, 0], top[3], b], [0, -1, 0], 0.0185, 0.003, ends=(rot(0.02, 0.02), snap(0.10, 0.010)), dens=1.0, tol=0.0050, cols=6)
    c = b + [0.02, -0.005, 0]
    k.half([c - [0.05, 0.0, 0], c + [0.16, -0.17, 0.05], c + [0.25, -0.38, 0.09]], [-0.7, -0.6, 0], 0.017, 0.003, ends=(snap(0.10, 0.010), rot(0.02, 0.02)), dens=1.0, tol=0.0050, cols=6)
    # 折断的那半截
    d = top[1] * 0.5 + top[3] * 0.5 + [0.02, -0.085, -0.02]
    D = k.half([d + [0.0, 0.10, 0.05], d + [0.02, -0.03, -0.06], d + [0.05, -0.28, -0.20], d + [0.07, -0.60, -0.24]], [-0.2, 0, 1.0], 0.022, 0.004, ends=(snap(0.14, 0.013), rot(0.02, 0.03)), dens=1.0, tol=0.0050, cols=6, piece='_b')
    # 腰上的两条：那边一条还连着三根架子，这边一条只剩头两根
    def waist(s, ids, e0, e1, sag):
        q = [P(B[i]['x'], s, 0.026, **free(B[i])) for i in ids]
        pts = [q[0] + unit(q[0] - q[1]) * e0] + q[:-1] + [q[-2] * (1 - e1) + q[-1] * e1 + [0, -sag, 0]]
        n = P(B[ids[0]]['x'], s, 0.0, **free(B[ids[0]])) - P(B[ids[0]]['x'], s, 0.2, **free(B[ids[0]]))
        return k.half(pts, n, 0.0165, 0.003, ends=(rot(0.02, 0.02), snap(0.12, 0.010)), dens=1.0, tol=0.0050, cols=6)
    L_far, L_near = waist(0.80, (0, 1, 2), 0.22, 0.66, 0.03), waist(0.23, (0, 1, 2), 0.16, 0.40, 0.06)
    # 最后一片席子，挂在船尾两根架子当中
    def S_(a, l):
        a, l = np.broadcast_arrays(np.asarray(a, float), np.asarray(l, float)); sh = a.shape; a, l = a.ravel(), l.ravel(); t = np.clip(l / 0.72, -0.1, 1.1); s = 0.47 + a / A
        p0 = np.array([P(B[0]['x'], x, 0.032, **free(B[0])) for x in s]); p1 = np.array([P(B[1]['x'], x, 0.032, **free(B[1])) for x in s])
        out = p0 * (1 - t[:, None]) + p1 * t[:, None] + np.stack([np.zeros(len(a)), -0.05 * np.sin(np.pi * np.clip(t, 0, 1)), np.zeros(len(a))], 1)
        return out.reshape(*sh, 3)
    M = mat(k, S_, 0.72, 0.70, w=0.026, block=(5, 6), holes=[(0.46, 0.50, 0.15, 0.13)], ends=(0.05, 0.12), feet=([(0, 0.04), (0.6, 0.10), (1, 0.02)], [(0, 0.10), (0.5, 0.24), (1, 0.38)]), seed=1, stub=0.13, limp=1.6)
    return k, h, dict(S=S, fore=fore, aft=aft, hoops=Hs, top=L_top, waist=(L_far, L_near), drop=D, mat=M, P=P, tops=top)


def finish(k, h, q):
    rng = k.rng
    S = q['S']
    for z in (1, -1):
        p = S[z, True]; w = p['nodes']
        seam_plugs(k, p, (w['s'], -w['e0'] + 0.030), start=0.12, full=0.55)
        o = np.argsort(w['c'][:, 0])
        for x in (-1.62, -0.55, 0.62, 1.55):
            s = float(np.interp(x, w['c'][o, 0], w['s'][o]))
            for u in (-0.42, 0.42): k.nail(p, s + rng.uniform(-0.012, 0.012), u * float(np.interp(s, w['s'], w['e1'])), r=0.0058, run=rng.uniform(0.05, 0.12), rust=rng.uniform(0.6, 1.0))
        c = S[z, 'cap']
        for s in np.arange(0.2, c['L'] - 0.1, 0.36): k.nail(c, s + rng.uniform(-0.05, 0.05), rng.uniform(-0.012, 0.012), r=0.0062, run=0, rust=0.7)
        for s, l in ((0.9, 0.5), (3.3, 0.6)): k.feat(c, SPLIT, s, rng.uniform(-0.015, 0.015), 0, l, 0.0045, 0.014)
    for p in [x for x in q['fore'] + q['aft'] if x]:
        for u in (-0.5, 0.45):
            for s in (0.04, p['L'] - 0.04): k.nail(p, s + rng.uniform(-0.008, 0.008), u * p['nodes']['e1'][0] + rng.uniform(-0.006, 0.006), r=0.0060, run=0, rust=0.55)
    # 长篾跟架子交叉的地方，一处一把麻绳
    H, T = q['hoops'], q['top']
    def tie(a, b, at, turns, r=0.0066, tail=0.0, **kw):
        i, j = [int(np.argmin(((p['nodes']['c'] - at) ** 2).sum(1))) for p in (a, b)]
        ax = unit(unit(a['nodes']['t'][i].astype(float)) + unit(b['nodes']['t'][j].astype(float)))
        L = lash(k, [a, b], (a['nodes']['c'][i] + b['nodes']['c'][j]) / 2, ax, turns, 0.0145, r, start=rng.uniform(0, 6))
        if tail:
            e = L[-1]; o = unit(e - (a['nodes']['c'][i] + b['nodes']['c'][j]) / 2)
            L = np.concatenate([L, [e + o * 0.018 + [0, -0.004, 0], e + o * 0.032 + [0, -tail * 0.4, 0], e + o * 0.030 + [0.004, -tail, 0]]])
        return k.rope(L, r, cols=5, tol=0.0040, **kw)
    for j, (i, turns, tail) in enumerate(((0, 2.4, 0.0), (1, 2.2, 0.13), (3, 2.6, 0.0))): tie(H[i], T, q['tops'][i], turns, tail=tail)
    tie(q['drop'], T, q['drop']['nodes']['c'][3], 2.6, tail=0.10, piece='_b')
    # 架子脚：穿过船舷板拿绳子绑死，镜头这边看得见的四处
    for i, s in ((0, 0.985), (1, 0.985), (3, 0.985), (5, 0.985)):
        j = min(i, 4); at = q['P'](B[j]['x'], s, 0.0, **{a: b for a, b in B[j].items() if a != 'x'}); c = S[-1, 'cap']
        tie(H[i], c, at + [0, 0.018, 0], 2.2)
    for lath, s in zip(q['waist'], (0.80, 0.23)):
        for i in (0, 1): tie(H[i], lath, q['P'](B[i]['x'], s, 0.013, **{a: b for a, b in B[i].items() if a != 'x'}), 2.2, tail=0.09 if i == 0 and s < 0.5 else 0.0)
    return k


def make():
    k = finish(*build())
    k.pose(yaw=212, pitch=2.0, roll=-4.5, shift=(0, -0.19, 0))
    k.water(0.0, scum=0.85, slime=1.0, wob=0.010, tide=0.04, stain=0.32)
    return k
