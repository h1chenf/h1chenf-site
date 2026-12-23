"""空气：后厅里一层层竖着的薄雾，贴地的一层，和从高处落到台上的几道光。
都是对着镜头的薄片，边上化开，顶点色 tone 存的是浓淡（不是深浅），不投影、不挡光。前后几层东西隔着它，才不会粘在一起；人动、镜头动，层和层之间会错开。"""
import numpy as np
import kit as k
from kit import M, ss, noise1
# 竖着的雾：(在哪个 Y, 半宽, 多高, 正中多浓, 两边留几成, 往上多少米淡掉一大半)
VEIL = [(8.6, 13, 15, .07, .10, 4.5), (12.6, 13, 18, .09, .08, 5.0), (18.6, 14, 22, .13, .07, 6.0), (24.8, 14, 25, .16, .06, 7.0), (31.0, 15, 28, .19, .06, 8.5), (37.2, 15, 31, .21, .06, 10.5), (43.0, 15, 34, .22, .06, 12.5)]
LOW = [(7.8, 12.5, 1.7, .16, 0), (11.0, 13, 2.2, .20, 0), (15.5, 13, 2.8, .22, 0), (22.0, 13, 3.4, .24, 0), (2.45, 9.8, 2.9, .24, 4.4)]      # 贴地的雾：(Y, 半宽, 多高, 多浓, 离正中多远才开始有)。最后一层在人身后、两边柱子脚前头：那里最暗，没有它主角走过去就看不见
BEAM = [(-2.6, -1.0, 15.5, 1.15, .15), (.5, .4, 15.5, 1.5, .17), (3.2, 2.0, 15.5, 1.0, .13)]                    # 落下来的光：(顶上 X, 地上 X, 顶多高, 地上半宽, 多浓)，在 Y=6.4


def sheet(w, h, y, a, nx=97, nz=65):
    """一张雾片。a(x, z) 是各处多浓；四边总要化到零。"""
    x, z = np.meshgrid(np.linspace(-w, w, nx), np.linspace(0, h, nz) ** 1.0); g = k.grid(np.stack([x, np.full_like(x, y), z], -1)); g.C = [np.clip(a(x, z) * ss(0, .24, 1 - np.abs(x) / w), 0, 1).ravel()]; return g


def veils():
    P = {}
    for i, (y, w, h, a, side, fall) in enumerate(VEIL):
        s = i * 7.3; f = lambda x, z: a * (side + (1 - side) * np.exp(-(x / (w * .40)) ** 2)) * (.16 + .84 * np.exp(-z / fall)) * ss(0, .4, 1 - z / h) * (1 + .20 * noise1(x * .19 + z * .10 + s, 31) + .12 * noise1(z * .41 - x * .13 + s, 41)); P[f'雾_{i + 1}'] = sheet(w, h, y, f)
    return P


def low():
    m = M()
    for i, (y, w, h, a, gap) in enumerate(LOW): s = i * 5.1; m.put(sheet(w, h, y, lambda x, z: a * ss(gap, gap + 2.0, np.abs(x) + (gap == 0) * 9) * ss(0, .16, z / h) * ss(0, .8, 1 - z / h) * (.80 + .30 * noise1(x * .22 + s + z * .3, 21) + .16 * noise1(x * .7 + 2 * s - z * .6, 22)), 121, 19))
    return m


def beams(y=6.4):
    """上头窄、下头宽，中间亮、两边化开，顺着光有细细的深浅。"""
    m = M(); u, t = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 33))
    for i, (x0, x1, h, w, a) in enumerate(BEAM): X = x0 + (x1 - x0) * t + u * w * (.34 + .66 * t); g = k.grid(np.stack([X, y + i * .35 + 0 * X, h * (1 - t)], -1)); g.C = [np.clip(a * (1 - u * u) ** 1.5 * (.80 + .22 * noise1(u * 4.5 + i * 3, 51) + .12 * noise1(u * 13 + i, 52)) * ss(0, .25, t) * (.45 + .55 * (1 - t)) * ss(0, .12, 1 - t), 0, 1).ravel()]; m.put(g)
    return m


def parts():
    """{名字: 网格}，材质都是 雾片。"""
    return {**veils(), '雾_贴地': low(), '落光': beams()}
