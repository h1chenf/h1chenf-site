"""贴着塔翻的雾：几片竖着的薄片，对着主镜头，浓淡存在顶点上，边上淡到没有。人走的那条线前头不放。"""
import math, numpy as np
import plan as p, kit as k
from kit import M, A, unit, rng
from forms import Part


def fb(x, y, seed, o=5):
    """平滑的噪声，0..1。"""
    g = rng(seed); T = g.random((64, 64)); v = t = 0; a = .5
    for _ in range(o):
        i, j = np.floor(x).astype(int), np.floor(y).astype(int); u, w = x - i, y - j; u, w = u * u * (3 - 2 * u), w * w * (3 - 2 * w); q = lambda b, c: T[(i + b) % 64, (j + c) % 64]; v = v + a * ((q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - w) + (q(0, 1) * (1 - u) + q(1, 1) * u) * w); t += a; a *= .5; x, y = x * 2.03 + 11.7, y * 2.03 + 5.1
    return v / t


def card(c, w, h, much, seed, n=(56, 40), size=6.0, edge=.42, lean=0.0):
    """一片雾：中心 c，宽 w 高 h，正对主镜头。"""
    d = unit(A(c[0] - p.CAM[0], c[1] - p.CAM[1], 0)); s = A(d[1], -d[0], 0); u, v = np.meshgrid(np.linspace(-1, 1, n[0]), np.linspace(-1, 1, n[1])); P = A(*c) + s * (u * w / 2)[..., None] + A(0, 0, 1) * ((v + lean * u) * h / 2)[..., None]; e = np.clip(1 - np.hypot(u, v), 0, 1); e = np.clip(e / edge, 0, 1); e = e * e * (3 - 2 * e); f = fb(u * w / size + seed, v * h / size * 1.25, seed); f = np.clip((f - .34) / .30, 0, 1); return k.grid(P, (much * e * (.25 + .75 * f * f * (3 - 2 * f))).ravel())


# (中心, 宽, 高, 多浓)
CARDS = [((14.5, 34, -5), 24, 22, .74), ((17, 46, 1), 30, 24, .70), ((11, 52, 3), 28, 20, .60), ((20, 60, -7), 34, 22, .40), ((12, 24, -10), 20, 14, .62), ((16, 27, -15), 20, 14, .55), ((8.5, 33, -3), 14, 13, .40), ((4, 40, 2), 20, 9, .35), ((-3, 39, 3), 16, 8, .22)]


def inside(back=3.0, n=(66, 20)):
    """灯罩里头的那团雾气：贴着墙的背面一整张，蓝灰的，有浓有淡。没有它，镂孔里直接露出后头的蓝天，一个个洞又亮又花。"""
    s, t = np.meshgrid(np.linspace(0, p.NR - 1, n[0]), np.linspace(0, 1, n[1])); z = p.DADO + (p.top(s) - 1.2 - p.DADO) * t; P = p.wall(s, z, -back * (.45 + .55 * t)); f = fb(s * .62 + 3, z / 9.0 + 1, 77, 4); top = 1 - np.clip((t - .90) / .10, 0, 1); return k.grid(P, ((.94 - .34 * np.clip((f - .42) / .26, 0, 1)) * top).ravel())


def parts(): return {**{f'雾_{i + 1:02d}': Part('雾', [(card(*q, 40 + i), '雾片')]) for i, q in enumerate(CARDS)}, '罩里': Part('雾', [(inside(), '罩里')])}
