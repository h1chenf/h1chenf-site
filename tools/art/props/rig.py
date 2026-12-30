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
        rings.append((N['c'][i] + N['a'][i] * u[:, None] + N['b'][i] * v[:, None], N['t'][i].astype(float), s0, float(p['L'])))
    out = []
    for gg, hh in zip(g, h):
        d = a * np.cos(gg) + b * np.sin(gg); best, bp = -1e9, None
        for P, t, s0, L_ in rings:
            ta = t @ axis
            m_ = -((P - at) @ axis - hh) / (ta if abs(ta) > 0.15 else 0.15 * np.sign(ta + 1e-9))     # 顺着木头挪多远才落到这个平面上
            X, s = P + t * m_[:, None], s0 + m_
            for e, out_ in ((0.0, s < 0), (L_, s > L_)):                  # 挪过了木头的头，那儿就没有木头了：只留到头为止的那几点，别让绳子兜着一截空气
                if out_.any():
                    i = np.where(out_ != np.roll(out_, -1))[0]; i1 = (i + 1) % len(s); w = ((e - s[i]) / (s[i1] - s[i]))[:, None]
                    X, s = np.concatenate([X[~out_], X[i] * (1 - w) + X[i1] * w]), np.concatenate([s[~out_], np.full(len(i), e)])
                    break
            if not len(X): continue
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


def eye(k, at, out, up, half=0.0085, wide=0.030, high=0.030, piece='_a', **kw):
    """钉在木头上的铁鼻子（挂环的）：at 在木头面上，out 朝外，up 是两只脚排开的方向"""
    at, out, up = np.array(at, float), unit(np.array(out, float)), unit(np.array(up, float))
    P = [at - out * 0.05 - up * wide * 0.8, at - up * wide, at + out * high * 0.7 - up * wide * 0.75, at + out * high, at + out * high * 0.7 + up * wide * 0.75, at + up * wide, at - out * 0.05 + up * wide * 0.8]
    F = [-up, unit(-up + out * 0.1), unit(out - up), out, unit(out + up), unit(up + out * 0.1), up]
    return k.iron(P, F, half, 0.013, piece=piece, tol=0.002, **kw)


def fray(k, end_, d, r, l=0.10, piece='_a', spread=0.45, sag=0.35, n=3, **kw):
    """绳子断头：三股散开，各奔各的"""
    d = unit(np.array(d, float)); a = unit(np.cross(d, [0.2, 0.9, 0.3])); b = np.cross(d, a)
    g0 = k.rng.uniform(0, 6.28)
    for i in range(n):
        g = g0 + i * 2.094 + k.rng.uniform(-0.3, 0.3); q = a * np.cos(g) + b * np.sin(g)
        L, sp = l * k.rng.uniform(0.65, 1.25), spread * k.rng.uniform(0.6, 1.3)
        P = [end_ - d * r * 1.2 + q * r * 0.45, end_ + d * L * 0.35 + q * (r * 0.5 + L * sp * 0.25), end_ + d * L * 0.75 + q * L * sp * 0.75 - np.array([0, sag * L * 0.25, 0]), end_ + d * L + q * L * sp * 1.2 - np.array([0, sag * L * 0.7, 0])]
        k.rope(P, r * 0.50, piece=piece, cols=5, tol=0.003, ends=(hid(), sawn(bev=0.001)), dens=0.8, **kw)


def trail(H, xz, r, sink=0.4, step=0.03):
    """绳子拖在地上：xz 是几个拐弯的地方（横、前后），顺成一条松的弯线，高低跟着泥面 H(x, z) 走，微微陷进去一点"""
    from scipy.interpolate import CubicSpline
    q = np.array(xz, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    q = CubicSpline(d, q, bc_type='natural')(np.linspace(0, d[-1], int(d[-1] / step) + 2))
    return np.array([[x, float(H(x, z)) + r * (1 - sink), z] for x, z in q])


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
        k.feat(p, KNOT, upto(p, y), (np.pi if side > 0 else 0.0) + 0.35 * np.sin(p['seed'] * 1.7 + i * 2.1), 1, 0, w, w * 0.62)


def reeds(k, H, at, n, tall=(0.10, 0.50), blow=-0.35, wide=(0.12, 0.08), r=0.0078, leaf=0.7, piece='_b', seed=None, fold=None):
    """一小丛枯苇子，一根一根摆，不是一把。H(x, z) 是泥面多高，blow 让风压歪多少（负的往左）。
    有的齐着半腰断了，有的折下来、上半截挂着，秆子上拖一两片烂叶子。叶子的宽面朝着镜头，侧着就看不见了。
    seed 换一个就是另一丛；fold 是折下来的是第几高的那几根（不给就是最高的、第三高的），别丛丛都折最高那根"""
    rng, up = np.random.default_rng(seed) if seed else k.rng, np.array([0, 1.0, 0])
    dead = dict(piece=piece, crack=0, relief=0.0005, soak=0.7, age=0.5, wander=0.0, chip=0.0, deep=0.2, tol=0.0036)
    slant = lambda: sawn(bev=0.0008, slu=rng.choice([-1, 1]) * rng.uniform(0.9, 2.0))
    def droop(s, side, a0, a1, soft, l, m=8):
        """从 s 出去，先朝 a0 翘着，越往外越耷拉，到头朝 a1。soft 小的是泡软了的"""
        u = (np.arange(m - 1) + 0.5) / (m - 1); a = a0 + (a1 - a0) * (1 - np.exp(-u / soft)) / (1 - np.exp(-1 / soft))
        q = np.array([side, 0, rng.uniform(-0.45, 0.45)]); q = q / np.linalg.norm(q)
        Q = s + np.r_[[[0, 0, 0]], np.cumsum(np.cos(a)[:, None] * q + np.sin(a)[:, None] * up, 0)] * l / (m - 1)
        Q[:, 1] = np.maximum(Q[:, 1], np.array([float(H(*w)) for w in Q[:, [0, 2]]]) + 0.007)
        return Q
    hs = np.sort(tall[0] + (tall[1] - tall[0]) * np.linspace(0.02, 1.0, n) ** 1.35 * rng.uniform(0.85, 1.12, n))[::-1]
    for i, h in enumerate(hs):
        x, z = at[0] + rng.normal(0, wide[0]), at[1] + rng.normal(0, wide[1])
        to, tz, y = blow * rng.uniform(0.35, 1.7) + rng.normal(0, 0.07), rng.normal(0, 0.16), float(H(x, z))
        t = np.linspace(0, 1, 5); wd = np.sign(blow)
        P = np.stack([x + h * to * t ** 1.8, y + h * t * (1 - 0.16 * to * to * t), z + h * tz * t ** 1.5], 1)
        P = np.concatenate([[[x - 0.012 * to, y - 0.07, z]], P])
        k.log(P, [r * 1.08, r, r * 0.97, r * 0.93, r * 0.90, r * 0.86], ends=(hid(), slant()), cols=4, tone=rng.uniform(0.75, 1.15), **dead)
        if (h > 0.45 * tall[1] and i % 2 == 0) if fold is None else i in fold:                            # 折了：茬口是个死弯，上半截挂着，越往梢越软
            a = -rng.uniform(0.5, 1.15)
            k.log(droop(P[-1] - unit(P[-1] - P[-2]) * 0.010, wd, a, a - 0.35, 0.8, max(h * rng.uniform(0.40, 0.75), 0.13), 5), [r * 0.86, r * 0.82, r * 0.80, r * 0.77, r * 0.74], ends=(slant(), slant()), cols=4, tone=rng.uniform(0.75, 1.1), **dead)
        for j in range((int(rng.random() < leaf) + int(rng.random() < leaf * 0.5)) * int(h > 0.13)):
            f, limp = rng.uniform(0.45, 0.98), rng.random() < 0.35
            side = wd if rng.random() < 0.75 else -wd
            Q = droop(np.array([np.interp(f, t, P[1:, m]) for m in range(3)]), side, rng.uniform(0.3, 1.1), -1.45 if limp else -rng.uniform(0.5, 1.25), 0.16 if limp else rng.uniform(0.4, 0.9), max(rng.uniform(0.13, 0.32) * min(1.0, 0.45 + h / tall[1]), 0.10))
            k.board(Q, [0.15 * side, rng.uniform(0.35, 0.7), 1.0], np.interp(np.linspace(0, 1, 8), [0, 0.25, 0.65, 1], [0.0065, 0.0110, 0.0100, 0.0062]), 0.0050, ends=(hid(), slant()), cols=0, tone=rng.uniform(0.7, 1.05), round=0.001, cup=0.0, **dead)


def upto(p, y):
    """这根木头走到多高的地方，是顺着长的第几米"""
    n = p['nodes']; o = np.argsort(n['c'][:, 1])
    return float(np.interp(y, n['c'][o, 1], n['s'][o]))
