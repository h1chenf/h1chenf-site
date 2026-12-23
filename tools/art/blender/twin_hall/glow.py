"""光和雾：都是一片片很薄的面，顶点色存的是浓淡，不受光、不投影。
天窗里的白光往下漫，把近处的云冲淡；正中一道光柱跟着那束线落到矮台上；尽头墙前头一层冷雾，云边和蜡帘化在雾里，两座门才从后头跳出来。
浓淡都写在各个函数里；颜色在 paint.py 的 AIR 里。"""
import math, numpy as np
import plan as p, kit as k, apse
from forms import Part
from kit import M, A, ss, noise1
from plan import YD, RW, YC


def noise2(x, y, seed=0):
    """二维平滑噪声，-1..1。"""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0] * 2 - 1
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


def sheet(X, a):
    """一张片。X：(行, 列, 3) 的点阵；a：每点多浓。"""
    m = k.grid(X); m.C = [np.clip(a, 0, 1).astype(np.float32).ravel()]; return m


def upright(x0, x1, z0, z1, y, a, nx=90, nz=70):
    """正对镜头竖着的一片，a(x, z) 是各处多浓。"""
    x, z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz)); return sheet(np.stack([x, np.full_like(x, y), z], -1), a(x, z))


def beam():
    """正中的光柱：芯子贴着那束线，外头一大圈淡的，越往上越宽。"""
    m = M(); m.put(upright(-3.2, 3.2, .2, 60, YD + .6, lambda x, z: (.20 * np.exp(-(x / .55) ** 2) + .12 * np.exp(-(x / 1.7) ** 2)) * ss(3.2, 2.4, np.abs(x)) * (.55 + .45 * ss(0, 30, z)), 61, 30)); m.put(upright(-16, 16, .2, 60, YD + 4, lambda x, z: .20 * np.exp(-(x / (5 + .10 * z)) ** 2) * ss(16, 12, np.abs(x)) * (.35 + .65 * ss(4, 40, z)), 61, 30)); return m


def bloom():
    """天窗底下那团白：把近处的云冲淡。"""
    m = M()
    for y, a, z0, sx, sz in ((YD + 9, .72, 52, 12.5, 12.5), (YD + 2, .50, 52, 11, 11)): m.put(upright(-26, 26, 22, 62, y, lambda x, z, a=a, z0=z0, sx=sx, sz=sz: a * np.exp(-((x / sx) ** 2 + (np.minimum(z - z0, 0) / sz) ** 2) ** .9) * ss(26, 19, np.abs(x)), 70, 50))
    return m


def cold():
    """尽头墙前头的冷雾，顺着墙弯：云边那一截最浓，往下渐淡。"""
    m = M(); L = RW * math.radians(58) + 9.0; s = np.linspace(-L, L, 120)
    for off, a, seed in ((1.7, .34, 3), (3.4, .22, 7)): W, n = apse.way(s); z = np.linspace(.1, 33, 44); S, Z = np.meshgrid(s, z); X = np.concatenate([np.repeat((W + n * off)[None], len(z), 0), Z[..., None]], -1); m.put(sheet(X, a * (.22 + .24 * ss(9, 16, Z) + .95 * np.exp(-((Z - 22.5) / 5.2) ** 2) + .30 * ss(3, 0, Z)) * (1 + .35 * noise2(S * .16, Z * .22, seed)) * ss(L, L - 4, np.abs(S)) * ss(33, 28, Z)))
    return m


def rings(at):
    """每朵火外头的一小圈晕，朝着镜头。"""
    n = 12; a = np.arange(n) * 2 * math.pi / n; R = A(0, .25, .55, 1.0); K = A(.42, .17, .04, 0); m = M(); u, w = A(1, 0, 0), k.unit(A(0, math.sin(-.2), math.cos(.2)))
    for x, y, z, h in at:
        o = A(x, y - .10, z + h * .55); r = h * 1.9; V = np.vstack([[o]] + [o + r * q * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w) for q in R[1:]]); F = np.c_[np.zeros(n, int), 1 + np.arange(n), 1 + (np.arange(n) + 1) % n]; m.add(V, F, np.r_[K[0], np.repeat(K[1:], n)]); i = np.arange(n); j = (i + 1) % n
        for b in range(2): c = 1 + b * n; d = c + n; m.T.append(np.vstack([np.c_[c + i, d + i, d + j], np.c_[c + i, d + j, c + j]]) + m.n - len(V))
    return m


def parts(fires):
    P = {'光柱': Part('光', [(beam(), '光柱')]), '天窗的白': Part('光', [(bloom(), '光团')]), '尽头的雾': Part('光', [(cold(), '冷雾')])}
    if len(fires): P['烛晕'] = Part('光', [(rings(fires), '烛晕')])
    return P
