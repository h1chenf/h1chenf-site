#!/usr/bin/env python3
"""主美量照片的两把尺。一格 = L*/10：0 全黑，10 全白，天 5 到 6，只有火过 8。

  ways_look.py 亮 图.png… [--box 左,上,右,下]       最亮的一成、百分之一从几格起。踏面 3 到 5.5，路沿和旱地的一成别过 4，水边、翘起来的石板 5 以内
  ways_look.py 黑 图.png… [--box 左,上,右,下] [--man 631]
      人小腿后头横没横着一道黑：平时的镜头（一屏 10.5 米，1920 宽），黑沿子厚过十二厘米的占几成、最长连着几米。
      主美量 zc_inner_turf 定的线：占两三成、最长一米来算过；原先九成、七米半不行。--man 是人在屏上的左右，他挡着的那一条不算。
      路里头那半边一件八米，正中在 960 的话 --box 564,672,1356,742。"""
import argparse, os
import numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, uniform_filter

PX = 102.7                                                                   # 平时的镜头一米几个像素


def steps(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float) / 255
    y = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) @ [0.2126, 0.7152, 0.0722]
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y) / 10


def longest(row):
    """一串真假里，最长一截连着的真有多长"""
    edge = np.flatnonzero(np.diff(np.concatenate([[0], row.astype(int), [0]])))
    return int((edge[1::2] - edge[::2]).max()) if len(edge) else 0


def bright(v):
    t = np.sort(v.ravel()); return '最亮一成从 %.2f 起（平均 %.2f），百分之一从 %.2f 起，当中 %.2f' % (t[int(t.size * 0.9)], t[int(t.size * 0.9):].mean(), t[int(t.size * 0.99)], t[t.size // 2])


def dark(v, left, man):
    v = uniform_filter(v, (1, 3)); see = np.ones(v.shape[1], bool)
    if man is not None: see = np.abs(np.arange(left, left + v.shape[1]) - man) > 42
    thick = np.array([longest(c) for c in (v < 2.0).T]); bar = (thick >= 0.1165 * PX) & see
    return '黑沿子厚过十二厘米的占 %.0f%%，最长连着 %.1f 米，最厚 %.0f 厘米' % (100 * bar[see].mean(), longest(binary_closing(bar, iterations=6)) / PX, 100 * thick[see].max() / PX)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('what', choices=['亮', '黑']); a.add_argument('shot', nargs='+'); a.add_argument('--box'); a.add_argument('--man', type=float); o = a.parse_args()
    for f in o.shot:
        v = steps(f); x0, y0, x1, y1 = map(int, o.box.split(',')) if o.box else ((0, 0, v.shape[1], v.shape[0]) if o.what == '亮' else (140, 672, 1780, 742))
        print(os.path.basename(f), bright(v[y0:y1, x0:x1]) if o.what == '亮' else dark(v[y0:y1, x0:x1], x0, o.man))
