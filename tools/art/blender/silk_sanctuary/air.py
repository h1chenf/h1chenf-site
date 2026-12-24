"""光柱：天光从右墙高处五扇窗里斜着落进来，穿过殿里的浮尘，落在雕像和线上。
一扇窗三四根，粗细不一，挨着；越往下越淡，边上是软的。只往画面上加一点亮，不挡东西，也不照亮东西。"""
import math, numpy as np
import plan as p, kit as k
from plan import A, Part
from kit import M, rng, unit
SUN = unit(p.SUN)


def parts():
    g = rng(12); m = M(); e = unit(np.cross(SUN, (0, 0, 1))); f = np.cross(e, SUN); a = np.arange(20) * math.tau / 20
    for (l, r, n) in p.bays():
        if n not in p.WINDOWS: continue
        T = p.frame(l, r)
        for j in range(4):
            u, z = (-.65 if j % 2 else .65) + g.normal(0, .12), p.SILL + 2.6 + 2.4 * (j // 2) + g.normal(0, .3); o = (T @ A(u, .3, z, 1))[:3]; L = g.uniform(15, 27); h = 12; t = np.linspace(0, 1, h); w = g.uniform(.38, .62); X = o + SUN * (L * t)[:, None]; X = X[:, None] + (T[:3, 0] * (np.cos(a) * w)[:, None] + A(0, 0, 1) * (np.sin(a) * w * g.uniform(1.6, 2.4))[:, None])[None] * (1 + .35 * t)[:, None, None]
            m.put(k.grid(np.concatenate([X, X[:, :1]], 1), np.repeat(np.clip((1 - t) ** 1.1, 0, 1), len(a) + 1)))
    return {'光柱': Part('光柱', [(m, '光柱')])}
