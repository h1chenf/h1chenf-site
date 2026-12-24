"""几条轮廓上下放样成的一面墙，和劈开的石面的起伏。空壳静海、蜡根石阶、蜡根桥共用；针尖栈道的崖是一根根石柱，在它自己的 rock.py 里。"""
import numpy as np
from kit import fbm, ss, unit


class Wall:
    """几条轮廓上下放样成一面墙。t：从第几个控制点数起（可以是小数）；z：高。"""
    def __init__(s, curves):
        from scipy.interpolate import PchipInterpolator, CubicSpline
        s.Z = np.array([z for z, _ in curves], float); s.n = len(curves[0][1]); s.t = np.linspace(0, s.n - 1, 24 * (s.n - 1) + 1); P = np.stack([CubicSpline(np.arange(s.n), np.array(c, float))(s.t) for _, c in curves]); s.up = PchipInterpolator(s.Z, P, axis=0)
        R = s.up(s.Z.mean()); s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]; s.long = s.s[-1]
    def at(s, t, z):
        """网格 (高 × 沿墙) 上每一点的 (XY, 朝湖的方向)。"""
        R = s.up(np.clip(z, s.Z[0], s.Z[-1])); X = np.stack([[np.interp(t, s.t, r[:, i]) for i in (0, 1)] for r in R]).transpose(0, 2, 1); T = unit(np.gradient(X, axis=1)); return X, np.stack([T[..., 1], -T[..., 0]], -1)


def relief(g, S, Z, wide, seg, rough, seed, step=(), fine=1.0):
    """石柱墙往外鼓多少（米）。S、Z：沿墙几米、多高。先把坐标揉弯，再按石柱一根根、一段段地给高低，最后开缝、磕边。
    step：[(沿墙从哪到哪, 多高, 底下往外多出多少)]，整排石柱在那个高度断掉，露出台阶。"""
    P = lambda a, b: np.stack([S / a, Z / b, 0 * S], -1); U = S + wide * (.75 * fbm(P(7, 16), seed, 2) + .20 * fbm(P(2.2, 5), seed + 1, 3)); long = S.max() + 6
    b = [-6.0]
    while b[-1] < long: b.append(b[-1] + wide * np.clip(np.exp(g.normal(0, .46)), .38, 2.3))
    b = np.array(b); n = len(b); j = np.clip(np.searchsorted(b, U) - 1, 0, n - 2); w = np.diff(b)[j]; x = np.clip((U - b[j]) / w, 0, 1)          # 第几根、在这根的左右哪儿
    # 几根并成一簇，整簇往前或往后，簇和簇之间是深沟
    c = np.cumsum(g.random(n) < .30); G = c.max() + 1; H = 1.8 * rough * fbm(P(15, 60), seed + 2, 2) + (g.normal(0, .75 * rough, G)[c] + g.normal(0, .30 * rough, n))[j]
    # 一段段：每根自己的断口，断口是斜的；上头的多半往里退一点，所以断口朝上，接得到光
    m = int(np.ceil((Z.max() - Z.min()) / seg[0])) + 2; cut = Z.min() - seg[1] * g.random((n, 1)) + np.cumsum(seg[0] + g.exponential((seg[1] - seg[0]) * .7, (n, m)), 1); tilt = g.normal(0, .26, (n, m)); zz = Z[..., None] + tilt[j] * ((x - .5) * w)[..., None]; q = zz - cut[j]; i = (q >= 0).sum(-1); near = np.abs(q).min(-1)          # 离最近的断口多远
    d = np.where(g.random((n, m + 1)) < .72, -1, .7) * g.gamma(1.6, .22 * rough, (n, m + 1)); d[:, 0] = 0; d = np.cumsum(d, 1); d -= np.take_along_axis(d, np.minimum((cut < Z.mean()).sum(1), m)[:, None], 1); lean = g.normal(0, .022, (n, m + 1)); H += np.clip(d, -2.6 * rough, 2.6 * rough)[j, i] + lean[j, i] * (Z - Z.mean())
    # 每一段的横截面：三面、两面、一面
    kind = np.where(g.random((n, m + 1)) < .7, g.random((n, 1)), g.random((n, m + 1))); a1 = np.where(kind < .5, .24, np.where(kind < .82, .5, .08)) + g.normal(0, .07, kind.shape); a2 = np.where(kind < .5, .74, np.where(kind < .82, .56, .92)) + g.normal(0, .07, kind.shape); h1 = np.where(kind < .5, .26, np.where(kind < .82, .42, .12)) + g.normal(0, .07, kind.shape); h2 = np.where(kind < .5, .30, np.where(kind < .82, .38, .16)) + g.normal(0, .07, kind.shape)
    A1, A2, H1, H2 = (v[j, i] for v in (a1, a2, h1, h2)); A1 = np.clip(A1, .04, .6); A2 = np.clip(A2, A1 + .06, .96); H += w * np.where(x < A1, H1 * x / A1, np.where(x < A2, H1 + (H2 - H1) * (x - A1) / (A2 - A1), H2 * (1 - x) / (1 - A2)))
    # 石柱之间的缝、断口上的缝，宽窄深浅都不一样
    e = np.minimum(x, 1 - x) * w; f = fbm(P(1.6, 4.5), seed + 3, 3); gap = np.r_[(.14 + .75 * g.random(n) ** 3), 0][np.where(x < .5, j, j + 1)]; H -= gap * wide * np.exp(-(e / (np.clip(.09 + .16 * f, .05, .4) * wide)) ** 2); r = np.clip(.10 + .34 * fbm(P(1.4, 1.4), seed + 4, 3), .02, .5); H -= .8 * r * np.clip(1 - near / (r + .05), 0, 1) ** 1.4          # 断口的边磕圆
    H -= .55 * np.clip(1 - np.hypot(near, e) / .9, 0, 1) * np.clip(fbm(P(1.2, 1.5), seed + 5, 3) * 3, 0, 1)          # 角上磕掉的
    H += fine * (facet(S, Z, 1.5, 3.4, seed + 6) * .15 + facet(S, Z, .6, 1.2, seed + 7) * .045 + .07 * fbm(P(.8, 1.4), seed + 8, 4))
    for s0, s1, z0, out in step: H += out * (ss(s0 - 1, s0 + 1, S) - ss(s1 - 1, s1 + 1, S)) * (Z + 1.5 * g.normal(0, .55, n)[j] < z0)
    return H


def facet(S, Z, a, b, seed):
    """劈出来的小平面：平面上撒点，每一点管一小块，各有各的斜度。约 -1..1。"""
    X, Y = S / a, Z / b; I, J = np.floor(X).astype(np.int64), np.floor(Y).astype(np.int64); h = lambda p_, q_, s: (np.sin(p_ * 127.1 + q_ * 311.7 + s * 74.7 + seed * 19.19) * 43758.5453) % 1; best = np.full(X.shape, 9.0); out = np.zeros(X.shape)
    for u in (-1, 0, 1):
        for v in (-1, 0, 1): p_, q_ = I + u, J + v; dx, dy = X - p_ - h(p_, q_, 1), Y - q_ - h(p_, q_, 2); d = dx * dx + dy * dy; m = d < best; best = np.where(m, d, best); out = np.where(m, (h(p_, q_, 3) - .5) * 1.0 + (h(p_, q_, 4) - .5) * 1.5 * dx + (h(p_, q_, 5) - .5) * 1.5 * dy, out)
    return out


def crust(S, Z, a, seed, lean=.55, fine=1.0):
    """斜着劈开的石面往外鼓多少（米）。a：最大一块有多大；fine：小碎块留几成。"""
    P = lambda b, c: np.stack([S / b, Z / c, 0 * S], -1); U = S + lean * Z + .6 * a * fbm(P(2 * a, 2.6 * a), seed + 5, 2); W = Z - .30 * S; return .62 * a * fbm(P(2.4 * a, 3.4 * a), seed, 3) + .26 * a * facet(U, W, a, 2.1 * a, seed + 1) + .13 * a * fine * facet(U, W, .43 * a, .9 * a, seed + 2) + .055 * a * fine * facet(U, W, .18 * a, .36 * a, seed + 3) - .16 * a * np.exp(-(fbm(P(1.6 * a, 3.2 * a), seed + 7, 2) / .045) ** 2)
