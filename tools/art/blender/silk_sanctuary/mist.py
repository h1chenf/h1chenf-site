"""雾片：几张对着镜头的软边灰片，贴着地、隔在布山和后墙之间。远处低处的雾靠它，合成里那层雾只管远近。"""
import math, numpy as np
import plan as p, kit as k
from plan import A, Part
from kit import M, rng, ss, noise1
# (图上左、上、右、下（像素）, 多深, 多浓)
SHEETS = [(560, 470, 900, 680, 27.0, .46), (620, 520, 840, 672, 21.5, .30), (250, 520, 520, 672, 27.0, .26), (760, 60, 1180, 420, 13.0, .06), (840, 40, 1130, 330, 20.0, .10)]


def parts():
    m = M()
    for i, (x0, y0, x1, y1, Y, a) in enumerate(SHEETS):
        u, v = np.linspace(0, 1, 26), np.linspace(0, 1, 18); U, W = np.meshgrid(u, v, indexing='ij'); X = np.stack([(x0 + (x1 - x0) * U - 672) / p.F * (Y + p.D), 0 * U + Y, p.HC + (p.HY - (y1 + (y0 - y1) * W)) / p.F * (Y + p.D)], -1); f = ss(0, .42, U) * ss(1, .58, U) * (ss(0, .10, W) * ss(1, .15, W) if y1 > 600 else ss(0, .4, W) * ss(1, .6, W)) * (1 + .5 * noise1(U * 4 + W * 2, i)); m.put(k.grid(X, np.clip(a * f, 0, 1).ravel()))
    return {'雾片': Part('光柱', [(m, '雾片')])}
