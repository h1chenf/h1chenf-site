"""菜单上的几笔，写进 taper/ui/menu/：白的，浓淡存在透明度里，墨色、亮色由 page.gd 染；只有两个墨点是先染好的（引擎的图标不能染）。跑法见 menu.sh。
每一笔占哪一块写在 page.gd 的 STROKE，改了这儿那边也要改。横着都是整笔拉到字那么宽。
strokes.png：长条的几笔。拉得又窄又扁，导入时不要开 mipmaps，开了就糊。
    0   0  256×16  选中哪个，字底下的一笔
    0  16  256×24  拖条的底
    0  40  256×24  拖条拖到的那一截
rings.png：整个缩小的几笔，导入时开着 mipmaps，不然小窗口里一个个锯齿。
    0   0  160×96  挑了哪个，圈起来的一笔
  168   0   32×32  拖条上的墨点
  208   0   44×44  选中时的墨点"""
from pathlib import Path

import numpy as np
import scipy.ndimage as nd
from PIL import Image

F = np.float32
OUT = Path(__file__).resolve().parents[3] / "taper/ui/menu"
S = 4


def noise(n, sc, seed):
    g = nd.gaussian_filter1d(np.random.default_rng(seed).standard_normal(n + 8 * int(sc) + 8), sc)[4 * int(sc) + 4:][:n]
    return g / max(g.std(), 1e-6)


def line(w, h, y, thick, seed, ends=(18, 34), dry=.25, wave=.5):
    """一笔横的：起笔重，收笔尖，中间有一点飞白。"""
    W, H = w * S, h * S
    x = (np.arange(W) + .5) / S
    t = np.minimum(np.clip(x / ends[0], 0, 1) ** .5, np.clip((w - x) / ends[1], 0, 1) ** .7)
    up = thick / 2 * t * (1 + .10 * noise(W, 14 * S, seed) + .05 * noise(W, 3 * S, seed + 1))
    dn = thick / 2 * t * (1 + .10 * noise(W, 14 * S, seed + 2) + .05 * noise(W, 3 * S, seed + 3))
    mid = y + wave * noise(W, 40 * S, seed + 4)
    yy = ((np.arange(H) + .5) / S)[:, None]
    a = np.clip((yy - mid + up) * S + .5, 0, 1) * np.clip((mid + dn - yy) * S + .5, 0, 1)
    fly = nd.gaussian_filter(np.random.default_rng(seed + 5).standard_normal((H, W)), (.35 * S, 16 * S))
    fly = fly / fly.std()
    a = a * (1 - dry * np.clip(fly - .6, 0, 1) * np.clip(x / w * 1.6 - .3, 0, 1))
    return nd.gaussian_filter(a, .35 * S).reshape(h, S, w, S).mean((1, 3))


def ring(w, h, thick, seed):
    """圈起来的一笔：左上起笔，绕一圈，收笔搭过起笔一点。"""
    n = 900
    t = np.linspace(-.02, 1.05, n)
    a = -2.35 + t * 2 * np.pi
    grow = 1 + .045 * (t - .5)
    e = 2.7                                           # 不是正圆，方一点，好拉长
    c, s = np.cos(a), np.sin(a)
    rx, ry = w / 2 - 7, h / 2 - 7
    k = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
    x = w / 2 + rx * k * c * grow + .5 * noise(n, 60, seed)
    y = h / 2 + ry * k * s * grow + .5 * noise(n, 60, seed + 1)
    r = thick / 2 * (np.clip(t * 14 + .45, 0, 1) ** .6 * np.clip((1.05 - t) * 9, 0, 1) ** .7) * (1 + .16 * noise(n, 50, seed + 2)) * (.86 + .28 * (s > 0) * s)
    yy, xx = np.mgrid[0:h * S, 0:w * S].astype(F)
    xx, yy = (xx + .5) / S, (yy + .5) / S
    a_ = np.zeros((h * S, w * S), F)
    for i in range(0, n):
        x0, x1, y0, y1 = [int(max(0, v)) for v in ((x[i] - 5) * S, (x[i] + 5) * S, (y[i] - 5) * S, (y[i] + 5) * S)]
        q = np.clip((r[i] - np.hypot(xx[y0:y1, x0:x1] - x[i], yy[y0:y1, x0:x1] - y[i])) * S + .5, 0, 1)
        a_[y0:y1, x0:x1] = np.maximum(a_[y0:y1, x0:x1], q)
    return nd.gaussian_filter(a_, .3 * S).reshape(h, S, w, S).mean((1, 3))


def dot(d, r, seed):
    yy, xx = np.mgrid[0:d * S, 0:d * S].astype(F)
    xx, yy = (xx + .5) / S - d / 2, (yy + .5) / S - d / 2
    a = np.arctan2(yy, xx)
    out = r * (1 + .035 * np.sin(2 * a + seed) + .02 * np.sin(3 * a + 2 * seed) + .012 * np.sin(5 * a + 3 * seed))
    return np.clip((out - np.hypot(xx * .94, yy * 1.04)) * S * .7 + .5, 0, 1).reshape(d, S, d, S).mean((1, 3))


def write(name, h, pieces):
    a = np.zeros((h, 256), F)
    for x, y, one in pieces:
        a[y:y + one.shape[0], x:x + one.shape[1]] = one
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    rgb = np.full(a.shape + (3,), 255, np.uint8)
    if name == "rings.png":
        rgb[:, 164:204], rgb[:, 204:] = (64, 65, 66), (26, 26, 27)          # 跟 page.gd 的 GREY、INK 一个颜色
    Image.fromarray(np.dstack([rgb, a])).save(OUT / name, optimize=True)
    print(name, (OUT / name).stat().st_size // 1024, "KB")


write("strokes.png", 64, [
    (0, 0, line(256, 16, 8, 4.2, 3)),
    (0, 16, line(256, 24, 12, 2.0, 21, dry=.0, wave=.2)),
    (0, 40, line(256, 24, 12, 6.0, 31, ends=(14, 6), dry=.2, wave=.25))])
write("rings.png", 96, [
    (0, 0, ring(160, 96, 4.0, 11)),
    (168, 0, dot(32, 9.5, 1.0)),
    (208, 0, dot(44, 13.0, 2.2))])
