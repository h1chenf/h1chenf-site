"""只剩篷架子的船：小一号，席子烂光了，剩几根弯架子，一根歪一个样；有一根从顶上折断，那半截让顶上的长篾吊着。"""
from mats import *

SIZE = 2048


def build():
    k = Kit('zc_boat_hoops', 47)
    k.moss = 0.7; k.thrift = 1.2; k.deep = -0.22
    rng = k.rng
    h = Hull([(-2.02, 0.10, 0.33), (-1.4, 0.012, 0.42), (-0.1, 0.0, 0.46), (1.25, 0.03, 0.39), (2.10, 0.22, 0.20)],
             [(-2.45, 0.53, 0.40), (-1.4, 0.445, 0.545), (-0.1, 0.43, 0.60), (1.25, 0.52, 0.50), (2.72, 0.84, 0.215)], thick=0.026, belly=0.018)
    one, zero = (lambda t: 1.0), (lambda t: 0.0)
    g1 = lambda t: 0.50 + 0.04 * np.sin(t * 4 + 1)
    for z in (1, -1):
        for a, b in ((zero, g1), (g1, one)):
            h.strake(k, a, b, z, lift=rng.uniform(0, 0.004), flags=3, putty=0.6, oil=0.4, tol=0.0032)
        t = np.linspace(0, 1, 70)
        p = h.side(t, 1.0, z) + [0, 0.013, 0] + h.out(t, 1.0, z) * 0.010
        k.board(p, np.array([0, 1.0, 0]) + h.out(t, 1.0, z) * 0.14, 0.046, 0.030, ends=(rot(0.02, 0.05, bev=0.01), sawn(bev=0.008)), rag=0.004, crack=1.8, chip=0.010, tol=0.0032)
    for i in range(3):
        t = np.linspace(0, 1, 60); q = h.side(t, 0.0); a, b = -1 + i * 2 / 3, -1 + (i + 1) * 2 / 3
        k.board(np.stack([q[:, 0], q[:, 1] + 0.013, q[:, 2] * (a + b) / 2], 1), [0, -1, 0], (q[:, 2] / 3 + 0.002, q[:, 2] / 3 + 0.002), 0.026, dens=0.45, crack=0.5)
    for end_, t, n in ((1, 1.0, 3), (-1, 0.0, 2)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(n):
            c0, c1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2; up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_; m = m - face * 0.012
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.028, flags=3, putty=0.5)
    h.deck(k, 1.55, 2.68, 7, thick=0.026, up=0.030, crack=1.8, chip=0.012, round=0.007)
    h.deck(k, -2.42, -1.62, 4, thick=0.026, up=0.030, crack=1.7, chip=0.012, round=0.007, skip=(2,))
    ts = np.linspace(0, 1, 801); ln = h.side(ts, 1.0)
    f, A = arch(0.60, 0.74, 2.1)
    def P(x, s, out=0.0, lean=0.0, W=1.0, H=1.0, skew=0.0, dy=0.0, dz=0.0, turn=0.0):
        """一根架子：lean 顶往船头倒多少度，W、H 撑开、压扁几成，skew 顶往那边歪（米），turn 绕着竖轴拧多少度"""
        s = np.asarray(s, float); y, z = f(s); e = 1e-3; y2, z2 = f(s + e); y1, z1 = f(s - e); ty, tz = y2 - y1, z2 - z1; l = np.hypot(ty, tz)
        y, z = y - tz / l * out, z + ty / l * out
        gy, gz = np.interp(x, ln[:, 0], ln[:, 1]), np.interp(x, ln[:, 0], ln[:, 2])
        z = z * (gz + 0.01) / 0.60 * W - skew * np.sin(np.pi * np.clip(s, 0, 1)) + dz; y = y * H
        a, b = np.radians(lean), np.radians(turn)
        X = y * np.sin(a) + z * np.sin(b)
        return np.stack([x + X, gy - 0.02 + dy + y * np.cos(a), z * np.cos(b)], -1)
    def hoop(x, s0=-0.03, s1=1.03, ends=None, r=0.021, **q):
        s = np.linspace(s0, s1, 28)
        return k.half(P(x, s, 0.0, **q), P(x, s, -0.2, **q) - P(x, s, 0.0, **q), r, 0.004, ends=ends or (rot(0.01, 0.02, bev=0.006), rot(0.01, 0.02, bev=0.006)), dens=0.9, crack=1.6, chip=0.004)
    B = [dict(x=-1.45, lean=-13, skew=0.03, turn=3), dict(x=-0.86, lean=-4, H=0.97, skew=-0.04), dict(x=-0.22, lean=3, H=1.03), dict(x=0.42, lean=11, H=0.86, W=1.05, skew=0.10, turn=-6), dict(x=1.12, lean=20, H=0.80, skew=0.02, turn=8)]
    hoop(**B[0]); hoop(**B[1])
    hoop(s1=0.46, ends=(rot(0.01, 0.02), snap(0.16, 0.014)), **B[2])
    hoop(**B[3])
    hoop(s1=0.40, ends=(rot(0.01, 0.02), snap(0.12, 0.012)), **B[4]); hoop(s0=0.74, ends=(snap(0.10, 0.012), rot(0.01, 0.02)), **B[4])
    # 顶上那条长篾：绑在一根根架子外头，过了最后一根就折了，头耷拉着
    top = [P(q['x'], 0.5, 0.030, **{a: b for a, b in q.items() if a != 'x'}) for q in B[:4]]
    a, b = top[0] - unit(top[1] - top[0]) * 0.30 + [0, -0.03, 0], top[3] + [0.34, -0.03, 0.02]
    k.half([a, top[0], (top[0] + top[1]) / 2 + [0, -0.035, 0], top[1], top[1] * 0.5 + top[3] * 0.5 + [0, -0.075, 0], top[3], b], [0, -1, 0], 0.018, 0.003, ends=(rot(0.02, 0.02), snap(0.10, 0.010)), dens=0.9)
    c = b + [0.02, -0.005, 0]
    k.half([c - [0.05, 0.0, 0], c + [0.16, -0.17, 0.05], c + [0.27, -0.38, 0.09]], [-0.7, -0.6, 0], 0.017, 0.003, ends=(snap(0.10, 0.010), rot(0.02, 0.02)), dens=0.9)
    # 折断的那半截：让顶上的长篾吊着，头朝下晃在舱里
    d = top[1] * 0.5 + top[3] * 0.5 + [0.02, -0.10, -0.02]
    k.half([d + [0.0, 0.10, 0.05], d + [0.02, -0.03, -0.06], d + [0.05, -0.28, -0.20], d + [0.07, -0.60, -0.24]], [-0.2, 0, 1.0], 0.021, 0.004, ends=(snap(0.14, 0.013), rot(0.02, 0.03)), dens=0.9)
    # 那边腰上的一条
    s = 0.80
    side = [P(q['x'], s, 0.026, **{a: b for a, b in q.items() if a != 'x'}) for q in B[:3]]
    k.half([side[0] + (side[0] - side[1]) * 0.30, side[0], side[1], side[1] * 0.35 + side[2] * 0.65 + [0, -0.03, 0]], [0, 0, 1.0], 0.016, 0.003, ends=(rot(0.02, 0.02), snap(0.12, 0.010)), dens=0.8)
    # 最后一片席子
    def S(a, l):
        a, l = np.broadcast_arrays(np.asarray(a, float), np.asarray(l, float)); sh = a.shape; a, l = a.ravel(), l.ravel(); t = np.clip(l / 0.72, -0.1, 1.1); s = 0.50 + a / A
        q0, q1 = [{c: d for c, d in q.items() if c != 'x'} for q in B[:2]]
        p0 = np.array([P(B[0]['x'], x, 0.040, **q0) for x in s]); p1 = np.array([P(B[1]['x'], x, 0.040, **q1) for x in s])
        out = p0 * (1 - t[:, None]) + p1 * t[:, None] + np.stack([np.zeros(len(a)), -0.05 * np.sin(np.pi * np.clip(t, 0, 1)), np.zeros(len(a))], 1)
        return out.reshape(*sh, 3)
    mat(k, S, 0.62, 0.70, holes=[(0.42, 0.52, 0.16, 0.14)], ends=(0.05, 0.12), feet=(0.03, [(0, 0.10), (0.5, 0.22), (1, 0.34)]), seed=1, stub=0.10)
    return k, h


def make():
    k, h = build()
    k.pose(yaw=-38, pitch=2.0, roll=4.0, shift=(0, -0.19, 0))
    k.water(0.0, scum=0.85, slime=1.0, wob=0.010, tide=0.04, stain=0.32)
    return k
