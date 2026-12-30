"""板箱的零件：一面几块板、皮条、铁箍、提手、绳子翻过棱。坐标：x 顺着长，z 朝镜头，y = 0 是漂着时的水面（箱子正中那儿）。
每口箱子多大、板怎么走、盖子怎么盖、哪儿坏，都由件自己写。"""
from mats import *

X, Y, Z = np.eye(3)


def planks(k, c, up, face, hu, hv, n, th=0.024, gap=0.003, jig=0.0025, uneven=0.30, skip=(), ends=None, bow=0.0, knots=1.0, **kw):
    """一面墙：n 块板一条条叠起来。c 这一面正中（外皮上），up 一条条往哪边叠，face 朝外；板子横着走，半长 hu，整面半宽 hv；bow 当中往外鼓多少，knots 一米几个节"""
    c, up, face = [np.array(q, float) for q in (c, up, face)]
    u = np.cross(up, face)
    w = 1 + k.rng.uniform(-uneven, uneven, n); w = w / w.sum() * 2 * hv
    at, out = -hv, []
    for i, q in enumerate(w):
        m = at + q / 2; at += q
        if i in skip: out.append(None); continue
        o = c + up * m - face * (th / 2 + k.rng.uniform(0, jig))
        a, b = k.rng.uniform(-jig, jig, 2)
        e = ends(i) if callable(ends) else (sawn(slu=k.rng.uniform(-0.02, 0.02), bev=0.003), sawn(slu=k.rng.uniform(-0.02, 0.02), bev=0.003))
        out.append(grain(k, k.board([o - u * (hu + a), o + face * (bow + k.rng.uniform(-0.001, 0.001)), o + u * (hu + b)], face, q / 2 - gap / 2, th, ends=e, **kw), knots))
    return out


def grain(k, p, knots=1.0):
    """箱子用的是宽板：斜着下的锯，纹路是一层套一层的尖拱，带节。光有直丝，斜着看过去就像灯芯绒"""
    r = np.random.default_rng(p['seed'] * 977 + 3); e = float(min(p['nodes']['e0'].mean(), p['nodes']['e1'].mean()))
    p['ring'], p['pv'], p['twist'] = float(r.uniform(0.012, 0.022)), -float(r.uniform(0.010, 0.045)), float(r.uniform(0.035, 0.080) * r.choice([-1, 1]))
    if e > 0.040:
        for _ in range(r.poisson(knots * p['L'])): k.feat(p, KNOT, float(r.uniform(0.08, 0.92)) * p['L'], float(r.uniform(-0.65, 0.65)) * e, 1, 0, float(r.uniform(0.009, 0.018)), 0)
    return p


def nick(k, p, at, l=0.05, d=0.010):
    """边上磕掉一口：at 是磕在哪儿，挑离它近的那条边"""
    s, u, _ = k.inside(p, at); k.feat(p, BITE, s, 0, 1 if u > 0 else -1, l, 0, d)


def rounded(pts, r=0.012, step=0.012):
    """折线，拐角磨圆：返回密密的一串点（绳子、皮条、铁箍翻过箱子的棱）"""
    p = np.array(pts, float); out = [p[0]]
    r = np.broadcast_to(r, len(p))
    for i in range(1, len(p) - 1):
        a, b = unit(p[i - 1] - p[i]), unit(p[i + 1] - p[i]); q = min(r[i], 0.45 * np.linalg.norm(p[i - 1] - p[i]), 0.45 * np.linalg.norm(p[i + 1] - p[i]))
        t = np.linspace(0, 1, 7)[:, None]
        out += list((1 - t) ** 2 * (p[i] + a * q) + 2 * t * (1 - t) * p[i] + t ** 2 * (p[i] + b * q))
    out.append(p[-1]); out = np.array(out)
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))]; keep = np.r_[True, np.diff(d) > 1e-6]; out, d = out[keep], d[keep]
    n = max(int(d[-1] / step), 64)
    s = np.unique(np.r_[np.linspace(0, d[-1], n), d])
    return np.stack([np.interp(s, d, out[:, j]) for j in range(3)], 1)


def outward(P, axis, inside):
    """绕着箱子走的一条带子，每点朝外是哪边：垂直于走向、垂直于 axis，背着 inside"""
    t = unit(np.gradient(P, axis=0)); n = unit(np.cross(t, axis)); m = np.array(inside, float)
    s = np.sign(((P - m) * n).sum(1)); s[s == 0] = 1
    return n * (np.median(s) if abs(np.median(s)) > 0 else 1)


def band(k, pts, axis, inside, half, thick, leather=False, r=0.012, wob=0.0, **kw):
    """一条贴着箱子走的带子：铁箍或者皮条"""
    P = rounded(pts, r)
    if wob: P = P + np.array(axis, float) * (wob * noise(int(k.rng.integers(1e6)))(np.linspace(0, 6, len(P))))[:, None]
    F = outward(P, axis, inside)
    return (k.strap if leather else k.iron)(P, F, half, thick, **kw)


def buckle(k, at, out, up, w=0.030, h=0.026, r=0.0062, piece='_a'):
    """方铁扣，当中一根舌头"""
    at, out, up = np.array(at, float), unit(np.array(out, float)), unit(np.array(up, float)); s = np.cross(up, out)
    P = rounded([at + s * w * 0.2 + up * h, at + s * w + up * h, at + s * w - up * h, at - s * w - up * h, at - s * w + up * h, at + s * w * 0.1 + up * h], 0.008, 0.008) + out * 0.006
    k.iron(P, np.repeat(out[None], len(P), 0), r, 0.010, piece=piece, tol=0.0025, mat=2)
    k.iron([at - up * h + out * 0.006, at + out * 0.012, at + up * h * 1.15 + out * 0.010], out, 0.0045, 0.008, piece=piece, tol=0.0025, mat=2)


def corner(k, at, dx, dy, dz, l=0.075, w=0.020, t=0.005, **kw):
    """包角的铁：三条铁片从箱角往三个方向各走一截（at 是箱角，dx、dy、dz 是从角上往里去的方向）"""
    at = np.array(at, float); D = [np.array(q, float) for q in (dx, dy, dz)]
    out = -unit(sum(D))
    for a, b, n in ((0, 1, 2), (0, 2, 1), (1, 2, 0)):                    # 每条棱上一片折过去的
        f = -D[n]
        P = rounded([at + D[a] * l + f * 0.003, at + D[a] * 0.004 + D[b] * 0.004 + f * 0.003, at + D[b] * l + f * 0.003], 0.004, 0.02)
        k.iron(P + (D[a] + D[b]) * w * 0.6, np.repeat(f[None], len(P), 0), w, t, tol=0.0030, mat=2, **kw)
