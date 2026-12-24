"""光柱：太阳从穹顶的豁口漏进来，斜着穿过厅里的雾，落在树上和地上。
一处豁口几根，粗细不一，挨着；越往下越淡，边上是软的。只有光，不挡东西，也不照亮东西（照亮靠太阳本身）。"""
import math, numpy as np
import plan as p, kit as k, house
from plan import A, Part
from kit import M, rng, unit
SUN = unit(p.SUN)


def parts():
    g = rng(12); Q, L, pt = house.skin(); m = M(); e = unit(np.cross(SUN, (0, 0, 1))); f = np.cross(e, SUN); a = np.arange(28) * math.tau / 28
    for ang, s, w in house.HOLES:
        if abs(ang) < 100: continue                                                                                          # 背着太阳的豁口没有光柱
        o = pt(math.radians(ang), s) + [*p.C, 0]; R = w * .62
        for j in range(5):
            c = o + e * g.normal(0, .42) * R + f * g.normal(0, .42) * R; r = R * g.uniform(.20, .62) if j else R * .95; T = c[2] / -SUN[2]; n = 14; t = np.linspace(-.02, 1, n); X = c + SUN * (T * t)[:, None]; X = X[:, None] + (e * (np.cos(a) * r)[:, None] + f * (np.sin(a) * r * g.uniform(.55, 1))[:, None])[None] * (1 + .25 * t)[:, None, None]; V = np.concatenate([X, X[:, :1]], 1); m.put(k.grid(V, np.repeat(np.clip((1 - t) ** .45 * np.minimum(1, t * 14 + .35), 0, 1) * (1 if j else .6), len(a) + 1)))
    return {'光柱': Part('光柱', [(m, '光柱')])}
