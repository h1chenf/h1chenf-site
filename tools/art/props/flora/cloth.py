"""大叶子怎么塌：一张圆叶子，正中挂在杆子头上，让重量、风、干缩自己把它拽成一把收不拢的破伞。
叶子先按（几圈 × 几瓣）的格子算，撕口、缺边、破洞另用一张图剪，近处远处两份都从同一片叶子上取。"""
import numpy as np
import numba as nb
from kit import fbm, noise, step, unit


@nb.njit(cache=True)
def _solve(p, v, inv, ea, eb, rest, comp, wind, rounds, sub, dt, water, damp, stem, stem_r, float_):
    n = len(p)
    h = dt / sub
    lam = np.zeros(len(ea))
    q = p.copy()
    for it in range(rounds * sub):
        for i in range(n):
            if inv[i] == 0:
                continue
            v[i, 1] -= 9.8 * h
            for k in range(3):
                v[i, k] += (wind[k] - v[i, k]) * damp * h
            q[i] = p[i]
            p[i] = p[i] + v[i] * h
        lam[:] = 0
        for e in range(len(ea)):
            a, b = ea[e], eb[e]
            w = inv[a] + inv[b]
            if w == 0:
                continue
            d = p[a] - p[b]
            l = np.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
            if l < 1e-9:
                continue
            al = comp[e] / (h * h)
            c = l - rest[e]
            dl = -c / (w + al)
            s = d * (dl / l)
            p[a] += s * inv[a]
            p[b] -= s * inv[b]
        for i in range(n):
            if inv[i] == 0:
                continue
            if p[i, 1] < water:                             # 贴在水面上的浮着，别的泡进去一点就慢下来
                if float_ > 0:
                    p[i, 1] = water + (p[i, 1] - water) * (1 - float_)
            for k in range(len(stem) - 1):                  # 别穿过自己的杆子
                a = stem[k]
                ab = stem[k + 1] - a
                t = ((p[i] - a) * ab).sum() / max((ab * ab).sum(), 1e-12)
                t = min(max(t, 0.0), 1.0)
                d = p[i] - (a + ab * t)
                l = np.sqrt((d * d).sum())
                if 1e-9 < l < stem_r:
                    p[i] += d * (stem_r / l - 1)
            v[i] = (p[i] - q[i]) / h * 0.9985
    return p


class Leaf:
    """塌下来的一片荷叶。spokes 几根叶脉（两根中间是一道褶），rings 几圈"""
    def __init__(self, seed, radius, at, nose, spokes=22, rings=7, stiff=1.0, shrink=0.16, curl=0.06, slits=((0.3, 0.35),), wind=(-2.2, 0, 0.2), water=-9.0, float_=0.0, stem=None, rounds=150, ragged=0.16, flute=0.10, pleat=0.34, spin=0.0):
        """at 正中在哪儿，nose 杆子头朝哪儿（叶面和它垂直），stiff 多硬，shrink 边上干缩几成，pleat 两根脉中间折进去几成，slits = [(哪个方向，0 到 1 一圈；从几成半径开始撕)…]"""
        r = np.random.default_rng(seed)
        self.seed, self.radius, self.spokes, self.rings, self.ragged = seed, radius, spokes, rings, ragged
        nose = unit(nose)
        a = np.cross(nose, [0.0, 0.0, 1.0]) if abs(nose[2]) < 0.9 else np.cross(nose, [1.0, 0, 0])
        a = unit(a)
        b = np.cross(nose, a)
        self.slits = [(int(round(s * spokes)) % spokes, t) for s, t in slits]
        rr = np.concatenate([[0.0], (np.arange(1, rings + 1) / rings) ** 0.92])
        self.rr = rr
        ph = np.arange(spokes) * 2 * np.pi / spokes + spin
        self.ph0 = spin
        flat = np.stack([np.cos(ph)[None] * rr[:, None], np.sin(ph)[None] * rr[:, None]], 2) * radius
        edge = radius * (1 + 0.10 * noise(np.cos(ph) * 1.3 + 5, np.sin(ph) * 1.3, seed)) / radius
        flat *= (1 + (edge - 1)[None, :, None] * rr[:, None, None])
        lift = flute * radius * rr[:, None] ** 1.5 * np.where(np.arange(spokes) % 2, 1.0, -1.0)[None] * r.uniform(0.3, 1.5, spokes)[None]
        lift = lift + 0.10 * radius * rr[:, None] ** 2 * noise(np.cos(ph) * 1.1, np.sin(ph) * 1.1, seed + 3)[None]
        p = np.asarray(at, float) + flat[:, :, :1] * a + flat[:, :, 1:] * b + lift[:, :, None] * nose
        idx = np.arange((rings + 1) * spokes).reshape(rings + 1, spokes)
        E, R, K = [], [], []
        cut = {s: t for s, t in self.slits}
        fold = np.clip(pleat * (1 + 0.9 * noise(np.cos(ph) * 1.4 + 9, np.sin(ph) * 1.4, seed + 11)), 0.02, 0.75)

        def link(j0, i0, j1, i1, scale, comp):
            E.append((idx[j0, i0 % spokes], idx[j1, i1 % spokes]))
            d = np.linalg.norm(flat[j0, i0 % spokes] - flat[j1, i1 % spokes])
            R.append(d * scale)
            K.append(comp)
        for j in range(rings):
            for i in range(spokes):
                link(j, i, j + 1, i, 1.0, 1e-7)                                   # 叶脉：拉不长
                torn = i in cut and rr[j + 1] > cut[i]
                if j + 1 <= rings and not torn:
                    dry = 1 - shrink * rr[j + 1] ** 2 * r.uniform(0.3, 1.6)
                    link(j + 1, i, j + 1, i + 1, dry, 2e-6)
                    if j > 0:
                        link(j, i, j + 1, i + 1, 1 - 0.5 * shrink * rr[j + 1] ** 2, 6e-6)
                        link(j, i + 1, j + 1, i, 1 - 0.5 * shrink * rr[j + 1] ** 2, 6e-6)
                if j + 2 <= rings:                                                  # 叶脉自己是硬的，还天生往下卷
                    link(j, i, j + 2, i, 1 - curl * rr[j + 1] * r.uniform(0.2, 1.8), (2.5e-4 + 1.5e-3 * rr[j + 1]) / stiff * r.uniform(0.5, 2.0))
                if j + 3 <= rings and j == 0:
                    link(j, i, j + 3, i, 1 - curl * 0.5, 2.0e-3 / stiff)
                if j > 0 and not torn and not ((i + 1) % spokes in cut and rr[j + 1] > cut[(i + 1) % spokes]):
                    if i % 2 == 0:                                                  # 两根脉往一块收，中间那一条就折进去
                        link(j + 1, i, j + 1, i + 2, 1 - fold[i] * step(0.15, 0.8, rr[j + 1]) - 0.5 * shrink * rr[j + 1] ** 2, 2.5e-4 / stiff)
                    else:
                        link(j + 1, i, j + 1, i + 2, 1 - 0.5 * fold[i] * rr[j + 1], 4e-3 / stiff)
        P = p.reshape(-1, 3).copy()
        inv = np.full(len(P), 1.0) * 1.0
        inv[idx[0]] = 0
        inv[idx[1]] = 0                                                           # 正中一小圈钉在杆子头上
        P[idx[1]] += nose * 0.012 * r.uniform(-1, 1, spokes)[:, None]
        # 一开始就塌一点，省得慢慢往下掉
        inv_m = inv / 0.9
        st = np.asarray(stem, float) if stem is not None else np.zeros((2, 3)) - 9.0
        out = _solve(P, np.zeros_like(P), inv_m, np.array([e[0] for e in E]), np.array([e[1] for e in E]), np.array(R), np.array(K), np.asarray(wind, float), rounds, 12, 1 / 60, water, 2.2, st, 0.014, float_)
        self.p = out.reshape(rings + 1, spokes, 3)

    def on(self, u, w):
        """叶子上（半径几成，转到哪儿 0 到 1）这一点现在在哪儿"""
        j = np.clip(np.interp(u, self.rr, np.arange(self.rings + 1)), 0, self.rings - 1e-6)
        i = (w % 1.0) * self.spokes
        j0, i0 = np.floor(j).astype(int), np.floor(i).astype(int)
        fj, fi = (j - j0)[..., None], (i - i0)[..., None]
        g = lambda a, b: self.p[a, b % self.spokes]
        return (g(j0, i0) * (1 - fi) + g(j0, i0 + 1) * fi) * (1 - fj) + (g(j0 + 1, i0) * (1 - fi) + g(j0 + 1, i0 + 1) * fi) * fj

    def gone(self, u, w):
        """大于 0 的地方没有了：撕口、啃缺的边、破洞"""
        x, y = np.cos(w * 2 * np.pi), np.sin(w * 2 * np.pi)
        web = np.abs(np.sin(w * np.pi * self.spokes / 2)) ** 0.8                      # 两根脉中间的叶肉先烂掉：边是一弯一弯往里凹的，脉头上留着尖
        rim = u - (1.0 - self.ragged * (web * (1.15 + 1.1 * noise(x * 2.2 + 3, y * 2.2, self.seed + 5)) + 0.35 * fbm(x * 5, y * 5, self.seed + 6, 2)))
        out = rim * 6
        for s, t in self.slits:
            d = np.abs(((w * self.spokes - s - 0.5 + 0.5 * self.spokes) % self.spokes) - 0.5 * self.spokes)
            wide = 0.46 * step(t, 1.0, u) ** 0.7 + 0.10
            out = np.maximum(out, np.where(u > t, (wide - d + 0.10 * noise(u * 9, d * 0 + s, self.seed + 7)) * 2.2 * step(t, t + 0.12, u), -1.0))
        hole = fbm(x * u * 3.4 + 7, y * u * 3.4, self.seed + 8, 2) - 0.60
        return np.maximum(out, np.where(u > 0.30, hole * 2.5, -1.0))

    def mesh(self, spokes=22, rings=6, tile=(0, 0, 1, 1)):
        """剪好的网格：点、三角、朝向、贴图位置、离正中几成"""
        rr = np.concatenate([[0.0], (np.arange(1, rings + 1) / rings) ** 0.85])
        jj, ii = np.meshgrid(np.arange(1, rings + 1), np.arange(spokes), indexing='ij')
        w = (ii + 0.5 * (jj % 2) * 0) / spokes
        u = rr[jj]
        U, W = np.concatenate([[0.0], u.ravel()]), np.concatenate([[0.0], w.ravel()])
        at = lambda j, i: 0 if j == 0 else 1 + (j - 1) * spokes + i % spokes
        F = []
        for i in range(spokes):
            F.append((at(0, 0), at(1, i), at(1, i + 1)))
            for j in range(1, rings):
                a, b, c, d = at(j, i), at(j, i + 1), at(j + 1, i), at(j + 1, i + 1)
                F += [(a, c, b), (b, c, d)] if (i + j) % 2 else [(a, c, d), (a, d, b)]
        # 按 gone = 0 那条线剪：跨线的三角切开
        U, W = list(U), list(W)
        X, Y = np.array(U) * np.cos(np.array(W) * 2 * np.pi), np.array(U) * np.sin(np.array(W) * 2 * np.pi)
        X, Y = list(X), list(Y)
        g = list(self.gone(np.array(U), np.array(W)))
        made = {}

        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in made:
                t = min(max(g[a] / (g[a] - g[b]), 0.06), 0.94)
                X.append(X[a] + (X[b] - X[a]) * t); Y.append(Y[a] + (Y[b] - Y[a]) * t)
                g.append(0.0)
                made[k] = len(X) - 1
            return made[k]
        out = []
        for t in F:
            ins = [g[k] < 0 for k in t]
            if all(ins):
                out.append(t)
            elif any(ins):
                k = ins.index(True) if sum(ins) == 1 else ins.index(False)
                a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
                if sum(ins) == 1:
                    out.append((a, mid(a, b), mid(a, c)))
                else:
                    e, h = mid(b, a), mid(c, a)
                    out += [(b, c, h), (b, h, e)]
        X, Y = np.array(X), np.array(Y)
        f = np.array(out)
        used, inv = np.unique(f, return_inverse=True)
        X, Y, f = X[used], Y[used], inv.reshape(-1, 3)
        uu = np.hypot(X, Y)
        ww = np.arctan2(Y, X) / (2 * np.pi)
        v = self.on(uu, ww)
        n = np.zeros_like(v)
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        for k in range(3):
            np.add.at(n, f[:, k], fn)
        x0, y0, x1, y1 = tile
        uv = np.stack([(x0 + x1) / 2 + X * 0.485 * (x1 - x0), (y0 + y1) / 2 - Y * 0.485 * (y1 - y0)], 1)
        keep = np.linalg.norm(fn, axis=1) > 1e-9
        return v, f[keep], unit(n), uv, uu
