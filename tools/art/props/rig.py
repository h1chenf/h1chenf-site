"""绳子和铁件怎么缠、怎么挂：都按木头真的表面算，不是套一个圆圈。"""
from hull import *


def lash(k, parts, at, axis, turns, pitch, r, start=0.0, n=20, sink=0.10, wob=0.0012, dirn=1):
    """一条绳子把几根木头捆在一起：在垂直于 axis 的平面里兜着它们绷紧（两根木头当中是直的）。返回一串点"""
    axis, at = unit(np.array(axis, float)), np.array(at, float)
    a = unit(np.cross(axis, [0.31, 0.12, 0.94] if abs(axis[2]) < 0.9 else [1.0, 0.1, 0])); b = np.cross(axis, a)
    m = int(turns * n) + 1
    g, h = start + dirn * np.linspace(0, turns * 2 * np.pi, m), (np.linspace(0, turns, m) - turns / 2) * pitch
    q = np.linspace(0, 2 * np.pi, 73)[:-1]
    rings = []
    for p in parts:
        N, L = p['nodes'], k._load()
        i = int(np.argmin(((N['c'] - at) ** 2).sum(1)))
        s0 = float(N['s'][i])
        # 从芯子往外一圈一圈量到真的面上（圆的、扁的、石头都行），再顺着它的走向挪到那个平面上
        o, lo, hi = np.zeros(len(q), np.float32), np.zeros(len(q)), np.full(len(q), 1.6 * float(max(N['e0'][i], N['e1'][i], N['hb'][i])) + 0.03)
        for _ in range(16):
            x = (lo + hi) / 2
            L.shape(p['id'], len(q), F32(np.stack([np.full(len(q), s0), x * np.cos(q), x * np.sin(q)], 1)), o)
            lo, hi = np.where(o < 0, x, lo), np.where(o < 0, hi, x)
        u, v = hi * np.cos(q), hi * np.sin(q)
        rings.append((N['c'][i] + N['a'][i] * u[:, None] + N['b'][i] * v[:, None], N['t'][i].astype(float)))
    out = []
    for gg, hh in zip(g, h):
        d = a * np.cos(gg) + b * np.sin(gg); best, bp = -1e9, None
        for P, t in rings:
            f = (P - at) @ axis - hh
            X = P - t * (f / (t @ axis if abs(t @ axis) > 0.15 else 0.15 * np.sign(t @ axis + 1e-9)))[:, None]
            w = X @ d; j = int(np.argmax(w))
            if w[j] > best: best, bp = w[j], X[j]
        out.append(bp + d * r * (1 - sink))
    return np.array(out) + k.rng.uniform(-wob, wob, (m, 1)) * axis


def ring(k, at, normal, R, half=0.0075, thick=0.015, squash=1.0, down=(0, -1, 0), piece='_a', **kw):
    """一只铁环：at 是环心，normal 是环面朝哪"""
    normal = unit(np.array(normal, float)); a = np.array(down, float); a = unit(a - normal * (a @ normal)); b = np.cross(normal, a)
    g = np.linspace(0, 2 * np.pi, 25) + 0.4
    P = np.array([np.array(at) + a * R * np.cos(x) * squash + b * R * np.sin(x) for x in g])
    F = np.array([unit(a * np.cos(x) + b * np.sin(x)) for x in g])
    return k.iron(P, F, half, thick, piece=piece, tol=kw.pop('tol', 0.0018), round=half * 0.8, **kw)


def eye(k, at, out, up, half=0.0085, wide=0.030, high=0.030, piece='_a'):
    """钉在木头上的铁鼻子（挂环的）：at 在木头面上，out 朝外，up 是两只脚排开的方向"""
    at, out, up = np.array(at, float), unit(np.array(out, float)), unit(np.array(up, float))
    P = [at - out * 0.05 - up * wide * 0.8, at - up * wide, at + out * high * 0.7 - up * wide * 0.75, at + out * high, at + out * high * 0.7 + up * wide * 0.75, at + up * wide, at - out * 0.05 + up * wide * 0.8]
    F = [-up, unit(-up + out * 0.1), unit(out - up), out, unit(out + up), unit(up + out * 0.1), up]
    return k.iron(P, F, half, 0.013, piece=piece, tol=0.002)


def fray(k, end_, d, r, l=0.10, piece='_a', spread=0.45, sag=0.35, n=3, **kw):
    """绳子断头：三股散开，各奔各的"""
    d = unit(np.array(d, float)); a = unit(np.cross(d, [0.2, 0.9, 0.3])); b = np.cross(d, a)
    g0 = k.rng.uniform(0, 6.28)
    for i in range(n):
        g = g0 + i * 2.094 + k.rng.uniform(-0.3, 0.3); q = a * np.cos(g) + b * np.sin(g)
        L, sp = l * k.rng.uniform(0.65, 1.25), spread * k.rng.uniform(0.6, 1.3)
        P = [end_ - d * r * 1.2 + q * r * 0.45, end_ + d * L * 0.35 + q * (r * 0.5 + L * sp * 0.25), end_ + d * L * 0.75 + q * L * sp * 0.75 - np.array([0, sag * L * 0.25, 0]), end_ + d * L + q * L * sp * 1.2 - np.array([0, sag * L * 0.7, 0])]
        k.rope(P, r * 0.50, piece=piece, cols=5, tol=0.003, ends=(hid(), sawn(bev=0.001)), dens=0.8, **kw)


def post(k, foot, head, r, piece='_a', bend=0.02, **kw):
    """一根桩：foot 到 head，当中微微弯一点"""
    foot, head = np.array(foot, float), np.array(head, float)
    d = unit(head - foot); a = unit(np.cross(d, [0.1, 0.05, 1.0])); b = np.cross(d, a); g = k.rng.uniform(0, 6.28)
    w = (a * np.cos(g) + b * np.sin(g)) * bend
    kw.setdefault('ends', (hid(), rot(0.03, 0.05, bev=0.010)))
    return k.log([foot, foot * 0.65 + head * 0.35 + w * 0.9, foot * 0.35 + head * 0.65 + w * 0.7, head], r, face=[0, 0, 1.0], piece=piece, **kw)


def knob(k, p, *at):
    """竖着的木头侧面留几个砍掉枝杈的疙瘩，黑影子的边才不是一条直线。at 一个个写：(多高, 1 右边 ／ -1 左边, 多大)"""
    for i, (y, side, w) in enumerate(at):
        k.feat(p, KNOT, upto(p, y), (0.0 if side > 0 else np.pi) + 0.35 * np.sin(p['seed'] * 1.7 + i * 2.1), 1, 0, w, w * 0.62)


def upto(p, y):
    """这根木头走到多高的地方，是顺着长的第几米"""
    n = p['nodes']; o = np.argsort(n['c'][:, 1])
    return float(np.interp(y, n['c'][o, 1], n['s'][o]))
