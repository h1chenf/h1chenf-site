"""天、雾和飘着的碎屑。天是一张银灰的风暴云图：既是背景，也是全场唯一的光。
用法：weather.py      重画那张天图（约十秒），存在 WORK/天.npy 和 天.png"""
import math
import os

import numpy as np

import plan as p
import kit as k
from forms import Part
from kit import M, A, rng, ss, noise1
FILE = f'{k.WORK}/天.npy'
TINT = np.array([.928, 1.0, 1.180])             # 银灰里带一点冷，不是蓝天


def _hash(i, j, l, s):
    h = (i * 374761393 + j * 668265263 + l * 2147483647 + s * 974711) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff).astype(np.float32) / 65535


def noise3(P, s):
    i = np.floor(P).astype(np.int64)
    f = (P - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                r = r + w * _hash(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c, s)
    return r * 2 - 1


def fbm(P, s, n=6, g=.52):
    r, a, t = 0, 1, 0
    for i in range(n):
        r = r + a * noise3(P * 2.03 ** i + 17.1 * i, s + i)
        t += a
        a *= g
    return r / t


def panorama(w=2048, h=1024):
    """整圈的天，明度 0–10。风从右往左斜着刮，云跟着斜。u=0.5 是 +X（长廊尽头），往左是 +Y。"""
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    az, el = (.5 - u) * 2 * math.pi, (.5 - v) * math.pi
    D = np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], -1).astype(np.float32)
    S = D * [1.0, 1.0, 1.9]
    S = np.stack([S[..., 0] + .55 * S[..., 2], S[..., 1] - .80 * S[..., 2], S[..., 2]], -1)       # 斜着拉
    q = np.stack([fbm(S * 2.1 + 3, 5, 4), fbm(S * 2.1 + 9, 15, 4), fbm(S * 2.1 - 5, 25, 4)], -1)
    c = fbm(S * 3.0 + 1.35 * q, 40, 7)
    big = fbm(S * 1.15 + .5 * q + 31, 70, 3)
    V = 7.86 + 5.2 * c + 3.0 * big
    V = V + 2.5 * np.exp(-(((az + .40) / .45) ** 2 + ((el - .25) / .55) ** 2))                    # 右边那片天亮一些
    V = V + .55 * ss(.0, -.55, D[..., 2]) - .10 * ss(.35, .9, D[..., 2])                           # 底下是一片白雾
    e = np.exp(-((az / .55) ** 2 + ((el - .02) / .30) ** 2))                                       # 尽头那一块最亮
    V = V * (1 - .5 * e) + 8.2 * .5 * e
    V = np.where(V > 8.1, 8.1 + .68 * (1 - np.exp(-(V - 8.1) / .68)), V)                          # 最亮留给火和招式的亮光（规范 7.4 第 4 条）：天慢慢收在 8.8 以下
    return np.maximum(V, 4.9).astype(np.float32)


def lin(V):
    s = np.asarray(V, float) / 10
    return np.where(s > .04045, ((s + .055) / 1.055) ** 2.4, s / 12.92)


def paint():
    V = panorama()
    h = TINT / (TINT @ [.2126, .7152, .0722])
    s = ss(8.8, 6.0, V)[..., None]                                                                 # 越暗的云越冷
    C = lin(V)[..., None] * (1 + (h - 1) * (.80 + .35 * s))
    np.save(FILE, C.astype(np.float32))
    from PIL import Image
    x = np.where(C > .0031308, 1.055 * np.maximum(C, 1e-9) ** (1 / 2.4) - .055, C * 12.92)
    Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)).save(FILE.replace('.npy', '.png'))


def dome(R=260.0):
    """背景的天：一个大球，朝里。贴图坐标按方向算（paint.py 里）。"""
    a, b = np.meshgrid(np.linspace(0, 2 * math.pi, 65), np.linspace(-math.pi / 2, math.pi / 2, 33), indexing='ij')
    X = np.stack([np.cos(b) * np.cos(a), np.cos(b) * np.sin(a), np.sin(b)], -1) * R
    return k.grid(X)


def flecks(n=260, seed=5):
    """风里卷着的蜡屑：一片片指甲盖大的白，顺着风拉长。"""
    g, m = rng(seed), M()
    W = k.unit(A(-.8, .55, -.12))
    for i in range(n):
        x = g.uniform(3.0, 46)
        side = g.choice([1, 1, 1, -1])
        o = A(x, side * g.uniform(1.5, 4 + .35 * x), g.uniform(.4, 9))
        l, h = g.uniform(.03, .10), g.uniform(.010, .028)
        e = k.unit(np.cross(W, k.unit(g.normal(0, 1, 3))))
        d = W * l + g.normal(0, .01, 3)
        m.add(np.stack([o - d, o + e * h, o + d, o - e * h]), [[0, 1, 2, 3]])
    return m


def parts():
    return {'碎屑': Part('线', [(flecks(), '碎屑')])}


if __name__ == '__main__':
    paint()
    print(FILE, round(os.path.getsize(FILE) / 1e6), 'MB')
