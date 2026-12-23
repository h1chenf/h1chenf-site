"""两头各一道蜡坝：外侧那堆蜡漫过地面、凝住了，一直拦到镜头跟前，人走到这儿就过不去。
里边的沿顺着正中那个镜头的画框斜着让开：镜头停在正中看不见它，滑到头它才在画面一角露出来。世界坐标，右边做一份、左边镜像。"""
import math, numpy as np
import plan as p, kit as k, pour
from flow import Vat
from forms import Part, I4, MX
from kit import A, rng
FACE = math.radians(-140)                                  # 朝镜头和殿心那面
CREST = [(19.15, -2.7, .92, 2.2), (19.7, -.5, 1.02, 3.3), (20.9, 1.9, 1.08, 2.9), (22.4, 4.4, 1.15, 3.7), (24.5, 6.9, 1.20, 3.5), (27.0, 9.2, 1.30, 4.6), (29.6, 11.4, 1.30, 5.0)]      # 坝脊上一堆堆蜡 (X, Y, 半径, 多高)，从镜头跟前往外侧那堆蜡排过去
LIT = [(19.75, -.55, .115, 1.15), (19.45, -.95, .085, .62), (20.15, -.15, .075, .80), (20.9, 1.8, .11, 1.45), (21.2, 2.2, .08, .75), (22.3, 4.3, .12, 1.7), (22.7, 4.8, .09, 1.1), (24.4, 6.8, .10, 1.3), (26.9, 9.0, .11, 1.8), (27.4, 9.4, .09, 1.1), (19.0, -2.6, .10, .9)]      # 坝上的蜡烛 (X, Y, 半径, 多长)


def bank():
    """一道坝。返回 (网格, 缸)。"""
    V = Vat((15.4, -5.2, -.12), (32.0, 14.2, 5.6), .038); V.box((0, -20, -1), (50, 40, 0))
    for i, (x, y, r, z) in enumerate(CREST): pour.mound(V, x, y, r, 0, z, 900 + 7 * i, (.075, .135), face=FACE, foot=.35)
    g = rng(15); L = []
    for i in range(70):                                                                          # 坝脚摊开的薄蜡
        t = g.uniform(0, len(CREST) - 1.01); j = int(t); a, b = CREST[j], CREST[j + 1]; f = t - j; x, y, r = (a[n] + (b[n] - a[n]) * f for n in range(3)); q = FACE + g.normal(0, .5); w = g.uniform(.06, .13); u, v = x + r * 1.55 * math.cos(q), y + r * 1.55 * math.sin(q); L.append(dict(x=u, y=v, z=V.top(u, v) + w * .3, r=w, L=g.uniform(.3, 1.3), dx=math.cos(q), dy=math.sin(q), bx=math.cos(q) * .6, by=math.sin(q) * .6, seed=i, wob=.5, wide=1.8, flat=.5, k=w * .6))
    V.pour(L); return V.mesh(.22, loose=.9), V


def parts():
    m, V = bank(); top = pour._top((V.S, V.lo, V.h, V.n)); L = pour.Lot()
    for s in (1, -1):
        for i, (x, y, r, h) in enumerate(LIT): L.small((s * x, y, top(x, y) - .10), r, h, 7000 + 50 * (s < 0) + i, i % 5 != 4)
    return {'蜡坝': Part('蜡', [(m, '蜡近')], [I4, MX]), '蜡坝烛': L.parts()}


if __name__ == '__main__':
    P = parts(); V = P['蜡坝'].meshes[0][0].arrays()[0]; print('面', len(V), '最靠里', V[np.abs(V[:, 1]) < .9, 0].min().round(2)); U = p.px(V); d = p.depth(V); print('正中镜头里露出来的点', int(((U[:, 0] < p.W) & (U[:, 1] < p.H) & (U[:, 1] > 0) & (d > 0)).sum())); E = p.px(V - [p.PAN, 0, 0]); print('滑到头时占到第几列', E[(E[:, 1] < p.H) & (E[:, 1] > 0), 0].min().round())
