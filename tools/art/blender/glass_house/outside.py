"""玻璃外头：雾里一圈高得过分的枯树，裹着蜡，矮处是一座座塔形的蜡树，像点剩的烛台。只看得见影子，做得很省。"""
import math, numpy as np
import plan as p, kit as k
from plan import Part, here
from kit import M, rng, unit, tube, lathe, curve, noise1


def bare(H, seed):
    """一棵枯树：主干分叉，三四级，越往外越细。原点在脚下。"""
    g = rng(seed); m = M()
    def grow(o, d, L, r, lv):
        n = 5; X = [o]
        for i in range(n): d = unit(d + g.normal(0, .13 + .05 * (3 - lv), 3) + np.array([0, 0, .10])); X.append(X[-1] + d * L / n)
        X = np.array(X); m.put(tube(X, r * np.linspace(1, .55 if lv else .2, n + 1), 5 if lv > 1 else 4, up=(0, 1, 0)))
        if lv:
            for j in range({3: 6, 2: 5, 1: 3}[lv]): i = g.integers(2 if lv == 3 else 1, n + 1); a = g.uniform(0, math.tau); e = unit(d * g.uniform(.4, 1.0) + np.array([math.cos(a), math.sin(a), g.uniform(0, .6)]) * .8); grow(X[i], e, L * g.uniform(.42, .72), r * .50 * (1 - .06 * i), lv - 1)
            grow(X[-1], d, L * .62, r * .55, lv - 1)
    grow(np.zeros(3), np.array([0, 0, 1.0]), H * .52, H * .017, 3); return m


def tier(H, seed):
    """塔形蜡树：一层层往下垂的裙边，边上参差不齐。"""
    g = rng(seed); m = M(); n = 9; K = 44; a = np.linspace(0, math.tau, K + 1)[:-1]
    for i in range(n):
        z1 = H * (1 - (i / n) ** .92 * .92); R = H * .24 * ((i + 1) / n) ** .85; drop = H * (.13 + .04 * i / n); j = 1 + .10 * np.sin(np.arange(K) * math.pi) + .12 * g.normal(0, 1, K); j[::2] += g.uniform(0, .55, K // 2); X = [np.c_[R * f * np.cos(a) * w, R * f * np.sin(a) * w, z1 - drop * h * v * np.ones(K)] for f, h, w, v in ((.06, 0, 1, 1), (.45, .30, 1, 1), (.86, .68, j ** .5, 1), (1.0, 1.0, j ** .25, j), (.62, .86, 1, 1), (.10, .62, 1, 1))]; X = np.stack(X); X = np.concatenate([X, X[:, :1]], 1); m.put(k.grid(X[::-1]))
    m.put(lathe([(H * .02, 0), (H * .012, H)], 6)); m.put(lathe([(H * .13, .05 * H), (H * .17, .16 * H), (H * .10, .48 * H), (H * .045, .80 * H), (0, .97 * H)], 14)); return m                                  # 里头再套一个实心的锥，裙边的缝里不漏黑


def clear(m, T):
    """枝子伸进屋里的树，顺着朝外的方向往后挪，直到一根都不碰屋子：过道那一圈玻璃墙，和它里头的穹顶。"""
    V = m.arrays()[0]; T = np.array(T, float); d = unit(T[:2, 3] - np.asarray(p.C[:2]))
    for _ in range(60):
        Q = V @ T[:3, :3].T + T[:3, 3]; r = np.hypot(*(Q[:, :2] - p.C[:2]).T)
        if not np.any((r < p.RG + .8) & (Q[:, 2] < np.where(r < p.R, p.dome(r) + 1.3, p.ZR + 1.5))): return T
        T[:2, 3] += d * .5
    return T


def parts():
    g = rng(8); P = {}; T = {i: [] for i in range(5)}; F = {i: [] for i in range(3)}
    for i in range(46):
        a = math.radians(-128 + 256 * (i + g.uniform(-.4, .4)) / 45); r = g.uniform(32, 60) if i % 3 else g.uniform(29, 37); x, y, _ = p.at(a, r); T[i % 5].append(here(x, y, -.4, g.uniform(0, 6.3), g.uniform(.82, 1.30)))
    for i in range(64): a = math.radians(-124 + 248 * (i + g.uniform(-.4, .4)) / 63); r = g.uniform(28, 39); x, y, _ = p.at(a, r); F[i % 3].append(here(x, y, -.3, g.uniform(0, 6.3), g.uniform(.7, 1.5)))
    for i, L in T.items(): m = bare(29 + 2.2 * i, 20 + i); P[f'外树_{i + 1}'] = Part('墙外', [(m, '外树')], [clear(m, q) for q in L])
    for i, L in F.items(): P[f'塔树_{i + 1}'] = Part('墙外', [(tier(9.0 + 1.6 * i, 40 + i), '雪地')], L)
    r = np.linspace(0, 1, 24) ** 1.6 * 170; a = np.linspace(0, math.tau, 73); X = np.stack([np.stack([p.C[0] + q * np.cos(a), p.C[1] + q * np.sin(a), -.35 + 0 * a + np.minimum(1, max(0, q - 30) / 40) * (1.6 * np.sin(a * 5 + q * .05) + 1.2 * np.sin(a * 3 - q * .09) + q * .02)], 1) for q in r]); P['外地'] = Part('墙外', [(k.grid(X), '雪地')]); return P
