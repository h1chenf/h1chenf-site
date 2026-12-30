"""船身子怎么搭：两条线定一条船（船底的折角线、船舷的边线），别的板都贴着它走。船头朝 +x，近镜头的一边是 +z，y = 0 在船底最低处。"""
import numpy as np
from boards import *


class Hull:
    def __init__(self, chine, sheer, thick=0.028, belly=0.0):
        """chine、sheer：从船尾到船头几个点 (x, y, 半宽)；belly 是船帮往外鼓多少"""
        from scipy.interpolate import CubicSpline
        self.lines = []
        for q in (chine, sheer):
            q = np.array(q, float)
            t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
            self.lines.append(CubicSpline(t / t[-1], q, bc_type='natural'))
        self.thick, self.belly = thick, belly

    def side(self, t, g, z=1):
        """船帮上一点：t 从尾到头 0 到 1，g 从折角到船舷 0 到 1，z 哪一边"""
        t, g = np.broadcast_arrays(np.asarray(t, float), np.asarray(g, float))
        a, b = self.lines[0](t), self.lines[1](t)
        p = a * (1 - g[..., None]) + b * g[..., None]
        if self.belly:
            w = b - a
            n = unit(np.stack([w[..., 0] * 0, -w[..., 2], w[..., 1]], -1))
            p = p + n * (self.belly * 4 * np.clip(g, 0, 1) * (1 - np.clip(g, 0, 1)))[..., None]
        return p * [1, 1, z]

    def out(self, t, g, z=1):
        """那儿朝外是哪边"""
        e = 1e-3
        a = self.side(np.clip(t + e, 0, 1), g, z) - self.side(np.clip(t - e, 0, 1), g, z)
        b = self.side(t, np.asarray(g) + e, z) - self.side(t, np.asarray(g) - e, z)
        n = unit(np.cross(a, b))
        return n * np.sign(n[..., 2:3]) * z

    def t_at(self, x, g=1.0):
        """x 在哪儿对应的 t"""
        t = np.linspace(0, 1, 801)
        return float(np.interp(x, self.side(t, g)[:, 0], t))

    def strake(self, k, g0, g1, z=1, t0=0.0, t1=1.0, lift=0.0, over=0.003, thick=None, **kw):
        """一条船帮板：下边在 g0(t)，上边在 g1(t)。+u 朝上，+v 朝外；lift 是比别的板往外凸多少"""
        thick = thick or self.thick
        t = np.linspace(t0, t1, 90)
        g0, g1 = [np.array([q(x) for x in t]) if callable(q) else np.full(len(t), float(q)) for q in (g0, g1)]
        lo, hi, mid = self.side(t, g0, z), self.side(t, g1, z), (g0 + g1) / 2
        n = self.out(t, mid, z)
        lift = np.array([lift(x) for x in t]) if callable(lift) else lift
        p = (lo + hi) / 2 + n * (np.reshape(lift, (-1, 1)) if np.ndim(lift) else lift) - n * thick / 2
        T = unit(np.gradient(p, axis=0))
        w = hi - lo
        half = np.linalg.norm(w - T * (w * T).sum(1, keepdims=True), axis=1) / 2 + over
        rake = []                                                    # 两头照船头船尾的斜度切：上头比下头长
        for tt, a, b in ((t0, 0, 1), (t1, -1, -2)):
            e, d = self.side(tt, 1.0, z) - self.side(tt, 0.0, z), unit(p[a] - p[b])
            up = hi[a] - lo[a]
            up = unit(up - d * (up @ d))
            rake.append(-float(e @ d) / float(e @ up) if tt in (0.0, 1.0) else 0.0)
        if z < 0:                                                    # 那一边倒着走，+u 才朝上
            p, n, half, rake = p[::-1], n[::-1], half[::-1], rake[::-1]
        ends = [dict(e or sawn()) for e in kw.pop('ends', (None, None))]
        for e, r in zip(ends, rake):
            e['slu'] += r
        return k.board(p, n, (half, half), thick, ends=ends, **kw)

    def rail(self, k, z=1, t0=0.0, t1=1.0, r=0.048, flat=0.012, drop=0.040, off=0.0, past=(0.10, 0.10), **kw):
        """船舷外头那根对半劈的木头，平面贴着船帮，两头伸出去一点"""
        t = np.linspace(t0, t1, 70)
        p, n = self.side(t, 1.0, z), self.out(t, 1.0, z)
        p = p + n * (flat - 0.003 + off) + [0, -drop, 0]
        d0, d1 = unit(p[0] - p[3]), unit(p[-1] - p[-4])
        if t0 == 0: p = np.concatenate([[p[0] + d0 * past[0]], p]); n = np.concatenate([n[:1], n])
        if t1 == 1: p = np.concatenate([p, [p[-1] + d1 * past[1]]]); n = np.concatenate([n, n[-1:]])
        if z < 0:
            p, n = p[::-1], n[::-1]
        return k.half(p, -n, r, flat, **kw)

    def cross(self, k, x, y, half, thick, face, trim=0.010, lean=0.0, **kw):
        """横着的一块（隔舱板、横肋、坐板）：在 x 处、高 y，两头顶着船帮里子。face = 正面朝哪"""
        t = np.linspace(0, 1, 401)
        w = []
        for g in np.linspace(0, 1, 41):
            q = self.side(t, g)
            i = np.argmin(np.abs(q[:, 0] - x)); w.append(q[i, 1:])
        w = np.array(w)
        at = lambda yy: float(np.interp(yy, w[:, 0], w[:, 1])) - self.thick - trim
        b = at(y)
        slope = (at(y + 0.05) - at(y - 0.05)) / 0.10
        s = -slope * np.cross(face, [0, 0, 1.0])[1]                   # 船帮是往外撇的，板头跟着斜
        e = kw.pop('ends', None) or (sawn(slu=s, bev=0.003), sawn(slu=s, bev=0.003))
        return k.board([[x, y, -b], [x + lean, y, 0], [x, y, b]], face, half, thick, ends=e, **kw)

    def deck(self, k, x0, x1, n, thick=0.026, up=0.0, gap=0.004, g=1.0, over=0.0, jig=0.004, skip=(), **kw):
        """一块块横铺的甲板，跟着船舷的高低走。返回一串板"""
        cut = np.linspace(0, 1, n + 1)
        cut[1:-1] += k.rng.uniform(-0.18, 0.18, n - 1) / n
        out = []
        for i in range(n):
            a, b = x0 + (x1 - x0) * cut[i], x0 + (x1 - x0) * cut[i + 1]
            if i in skip:
                out.append(None); continue
            pa, pb = self.side(self.t_at(a, g), g), self.side(self.t_at(b, g), g)
            c, d = (pa + pb) / 2, unit(np.array([pb[0] - pa[0], pb[1] - pa[1], 0]))
            nrm = np.array([-d[1], d[0], 0])
            w = np.hypot(pb[0] - pa[0], pb[1] - pa[1]) / 2 - gap / 2
            h = c[2] + over
            slope = (pb[2] - pa[2]) / (2 * w)
            y = c[1] + up - thick / 2 + k.rng.uniform(-jig, jig)
            tilt = k.rng.uniform(-0.006, 0.006)
            out.append(k.board([[c[0], y + tilt, -h], [c[0], y, 0], [c[0], y - tilt, h]], nrm, w, thick, ends=(sawn(slu=-slope + k.rng.uniform(-0.03, 0.03), bev=0.004), sawn(slu=-slope + k.rng.uniform(-0.03, 0.03), bev=0.004)), **kw))
        return out


def seam_plugs(k, p, u, step=0.15, full=0.6, rust=0.65, start=0.10, jig=0.35, side=1, below=None, **kw):
    """一条缝上隔一拃一个铲钉眼"""
    s = start
    while s < p['L'] - 0.08:
        w = u if np.isscalar(u) else np.interp(s, *u)
        ok = k.rng.random() < full
        k.plug(p, s, w + k.rng.uniform(-0.004, 0.004), side=side, l=k.rng.uniform(0.012, 0.018), w=k.rng.uniform(0.0065, 0.0095), full=ok, rust=0 if ok and k.rng.random() < 0.6 else rust * k.rng.uniform(0.6, 1.2), run=k.rng.uniform(0.04, 0.12), **kw)
        s += step * (1 + k.rng.uniform(-jig, jig))


def staple(k, p, s, u, along_=0.10, turn=90.0, r=0.0065, side=1, rust=1.0, run=0.30, below=None):
    """铁锔子：横跨一条裂口，两只脚钉进木头。turn = 跟木头走向的夹角"""
    a = np.radians(turn)
    d = np.array([np.cos(a), np.sin(a)]) * along_ / 2
    n = p['nodes']
    P = lambda ds, du, h: k.spot(p, s + ds, u + du, (float(np.interp(s, n['s'], n['hb'])) + h) * side)
    f = lambda key: np.array([np.interp(s, n['s'], n[key][:, j]) for j in range(3)])
    out, T = f('b') * side, unit(f('t') * d[0] + f('a') * d[1])
    h = 0.0035
    q = [P(-d[0], -d[1], -0.02), P(-d[0], -d[1], h * 0.3), P(-d[0] * 0.93, -d[1] * 0.93, h), P(0, 0, h + 0.0012), P(d[0] * 0.93, d[1] * 0.93, h), P(d[0], d[1], h * 0.3), P(d[0], d[1], -0.02)]
    face = [-T, unit(out - T), out, out, out, unit(out + T), T]
    i = k.iron(q, face, r, 0.0075, piece=p['piece'], round=0.002, seed=int(k.rng.integers(1000)))
    for e in (-1, 1):
        k.feat(p, RUST, s + e * d[0], u + e * d[1], side, run * k.rng.uniform(0.7, 1.3), r * k.rng.uniform(1.6, 2.4), rust)
        if below is not None:
            k.drip(below, k.spot(p, s + e * d[0], u + e * d[1], side), run, r * 1.6, rust)
    return i


def wraps(center, axis, r, turns, pitch, start=0.0, wob=0.0, n=14, rng=None):
    """绳子绕着一根木头缠几圈：center 从哪儿起，axis 木头朝哪"""
    axis = unit(np.array(axis, float))
    a = unit(np.cross(axis, [0.3, 0.1, 0.95])); b = np.cross(axis, a)
    m = int(turns * n) + 1
    g = start + np.linspace(0, turns * 2 * np.pi, m)
    h = np.linspace(0, turns * pitch, m) + (rng.uniform(-wob, wob, m) if rng is not None else 0)
    rr = r + (rng.uniform(-0.001, 0.0015, m) if rng is not None else 0)
    return np.array(center) + axis * h[:, None] + a * (rr * np.cos(g))[:, None] + b * (rr * np.sin(g))[:, None]


def girdle(k, p, s, turns, pitch, r, start=0.0, n=16, sink=0.12, wob=0.0010, dirn=1):
    """绳子贴着一根木头真的表面缠几圈（木头歪扭、削平、勒进去都跟着走）。s 从哪儿起，pitch 一圈往前走多少，r 绳子半径。返回一串点和每点朝外的方向"""
    L, i = k._load(), p['id']
    m = int(turns * n) + 1
    g, S = start + dirn * np.linspace(0, turns * 2 * np.pi, m), s + np.linspace(0, turns * pitch, m)
    c, d = np.cos(g), np.sin(g)
    lo, hi = np.zeros(m), np.full(m, float(np.max(p['nodes']['e1'])) * 1.6 + 0.05)
    o = np.zeros(m, np.float32)
    for _ in range(18):
        x = (lo + hi) / 2
        L.shape(i, m, F32(np.stack([S, c * x, d * x], 1)), o)
        lo, hi = np.where(o < 0, x, lo), np.where(o < 0, hi, x)
    x = np.stack([np.maximum(hi[max(j - 1, 0):j + 2].max(), 0) for j in range(m)]) + r * (1 - sink) + k.rng.uniform(-wob, wob, m)      # 绳子绷着，凹的地方架空
    P = np.array([k.spot(p, a, b * z, e * z) for a, b, e, z in zip(S, c, d, x)])
    C = np.array([k.spot(p, a, 0, 0) for a in S])
    return P, unit(P - C)
