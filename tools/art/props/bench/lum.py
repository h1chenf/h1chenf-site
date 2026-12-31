#!/usr/bin/env python3
"""量一张图里几块地方多亮（0 到 10，L*/10）：lum.py 图 名字=左,上,右,下 …"""
import sys, numpy as np
from PIL import Image
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(float) / 255
lin = np.where(im <= .04045, im / 12.92, ((im + .055) / 1.055) ** 2.4) @ [.2126, .7152, .0722]
L = np.where(lin > .008856, 116 * np.cbrt(lin) - 16, 903.3 * lin) / 10
for a in sys.argv[2:]:
    n, b = a.split("="); l, t, r, d = map(int, b.split(",")); q = L[t:d, l:r]
    print("%-14s 中间 %.1f　暗处 %.1f　亮处 %.1f　最亮 %.1f" % (n, np.median(q), np.percentile(q, 10), np.percentile(q, 90), q.max()))
