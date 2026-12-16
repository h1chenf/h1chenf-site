"""《烛城》开场 2D 绘制层的公用小工具（纯 numpy + PIL，不用 Blender）。

约定：明度 V 用 docs/08 §2.1 的 0–10 灰阶（= HSV 的 V × 10），饱和度 S 是 HSV 的 S（0–1）。
颜色都先在 (V, 色相, 饱和度) 里想好，再转成 sRGB，这样每一层落在 08 的哪个区间一眼看得出来。
"""
import colorsys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0 - 0.5


def bayer(h, w):
    return np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]


def rgb(v, hue, sat):
    """(V 0–10, 色相 度, 饱和度 0–1) → sRGB 0–1 三元组。"""
    return np.array(colorsys.hsv_to_rgb((hue % 360) / 360.0, sat, v / 10.0), np.float32)


def hsv_field(v, hue, sat):
    """逐像素的 V / 色相 / 饱和度 → RGB 图（float 0–1）。v、hue、sat 可以是标量或同形数组。"""
    v = np.asarray(v, np.float32) / 10.0
    h = (np.asarray(hue, np.float32) % 360.0) / 60.0
    s = np.asarray(sat, np.float32)
    v, h, s = np.broadcast_arrays(v, h, s)
    i = np.floor(h).astype(np.int32) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    r = np.choose(i, [v, q, p, p, t, v])
    g = np.choose(i, [t, v, v, q, p, p])
    b = np.choose(i, [p, p, t, v, v, q])
    return np.stack([r, g, b], -1).astype(np.float32)


def value_of(img):
    """RGB(0–1 或 0–255) → 08 的 V（0–10）。"""
    a = np.asarray(img, np.float32)
    if a.max() > 1.5:
        a = a / 255.0
    return a[..., :3].max(-1) * 10.0


def sat_of(img):
    a = np.asarray(img, np.float32)
    if a.max() > 1.5:
        a = a / 255.0
    mx, mn = a[..., :3].max(-1), a[..., :3].min(-1)
    return (mx - mn) / np.maximum(mx, 1e-4)


def noise(h, w, scale, seed, octaves=4, stretch=1.0, gain=0.5):
    """分形值噪声，0–1。scale = 最大一级的格子（像素）；stretch > 1 = 横向拉长。"""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot, sc = 1.0, 0.0, float(scale)
    for _ in range(octaves):
        gh = max(2, int(np.ceil(h / sc)) + 3)
        gw = max(2, int(np.ceil(w / (sc * stretch))) + 3)
        g = rng.random((gh, gw)).astype(np.float32)
        yy = np.arange(h, dtype=np.float32)[:, None] / sc + 1.0
        xx = np.arange(w, dtype=np.float32)[None, :] / (sc * stretch) + 1.0
        yy, xx = np.broadcast_arrays(yy, xx)
        out += amp * ndi.map_coordinates(g, [yy, xx], order=3, mode="reflect")
        tot += amp
        amp *= gain
        sc /= 2.0
    out /= tot
    return np.clip((out - 0.5) * 1.6 + 0.5, 0, 1)


def noise1(w, scale, seed, octaves=4, gain=0.5):
    """一维分形噪声，-1…1。"""
    rng = np.random.default_rng(seed)
    out = np.zeros(w, np.float32)
    amp, tot, sc = 1.0, 0.0, float(scale)
    for _ in range(octaves):
        g = rng.random(int(np.ceil(w / sc)) + 4).astype(np.float32)
        xx = np.arange(w, dtype=np.float32) / sc + 1.0
        out += amp * ndi.map_coordinates(g, [xx], order=3, mode="reflect")
        tot += amp
        amp *= gain
        sc /= 2.0
    return (out / tot - 0.5) * 2.0


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def band(v, step, dither=1.0):
    """把连续明度压成一级一级的色阶，级与级之间用 4×4 有序抖动过渡（只用在雾、云、光边）。"""
    h, w = v.shape
    return np.round(v / step + bayer(h, w) * dither) * step


def to_png(img, alpha=None):
    a8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    if alpha is None:
        return Image.fromarray(a8, "RGB")
    al = (np.clip(alpha, 0, 1) * 255 + 0.5).astype(np.uint8)
    return Image.fromarray(np.dstack([a8, al]), "RGBA")


def over(dst, src):
    """src(RGBA float) 叠到 dst(RGB float) 上。"""
    a = src[..., 3:4]
    return dst * (1 - a) + src[..., :3] * a
