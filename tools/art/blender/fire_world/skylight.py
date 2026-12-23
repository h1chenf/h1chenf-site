"""给高度图、石柱打光用的天：按方位和仰角写清楚哪片天多亮。颜色都是线性的，1 = 白。"""
import numpy as np
from relief import lin
def dome(glow, at, wide, low, high, back, nd=24, ne=8, lift=1.0):
    """glow 地平线上那团光的颜色，at 在哪个方位（度，90 = 正前方），wide 多宽；low 地平线一圈，high 头顶，back 镜头背后补的光。"""
    a = 360 * (np.arange(nd) + .5) / nd; e = 90 * (np.arange(ne) + .5) / ne; d = np.abs((a - at + 180) % 360 - 180); g = np.exp(-(d / wide) ** 2)[:, None] * np.exp(-e / 9.0)[None] * lift; l = np.exp(-e / 16.0)[None] * np.ones((nd, 1)); b = (np.clip(np.cos(np.radians(a + 90)), 0, 1) ** .7)[:, None] * np.exp(-((e - 40) / 30) ** 2)[None]
    f = lambda w, c: w[..., None] * np.asarray(c, float); return (f(g, glow) + f(l, low) + f(1 - l, high) + f(b, back)).astype(np.float32)
def on(N, glow, at, low, high, back, wrap=.15, up=1.0):
    """石柱这种立着的东西：按朝向算收到多少光（不管遮挡，另乘看得见多少天）。"""
    a = np.radians(at); g = np.array([np.cos(a), np.sin(a), .10]); g /= np.linalg.norm(g); q = np.clip((N @ g + wrap) / (1 + wrap), 0, 1)[..., None]; h = np.clip(N[..., 2:3] * .5 + .5, 0, 1); b = np.clip(N @ np.array([-.35, -.85, .4]), 0, 1)[..., None]
    return q * np.asarray(glow, float) + (1 - np.abs(N[..., 2:3])) * .5 * np.asarray(low, float) + h * up * np.asarray(high, float) + b * np.asarray(back, float)
