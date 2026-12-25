"""画台球的号码图：0–9 横排，每格 96×96，灰度是“离笔画边多远”（128 正好在边上），凑多近看边都是利的。
6 和 9 底下带一道横，球滚倒了也分得清。

跑法：python make_digits.py ../../game/billiards/look/digits.png [字体文件]
字体用 Liberation Serif Bold（SIL OFL 1.1，画成图可以随便用）。
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

CELL, BIG = 96, 8
SPREAD = 7.0  # 图上多少像素内从 0 变到 255
font = ImageFont.truetype(sys.argv[2] if len(sys.argv) > 2 else "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf", 88 * BIG)
out = np.zeros((CELL, CELL * 10), np.uint8)
for d in range(10):
    im = Image.new("L", (CELL * BIG, CELL * BIG), 0)
    dr = ImageDraw.Draw(im)
    under = d in (6, 9)
    x0, y0, x1, y1 = dr.textbbox((0, 0), str(d), font=font)
    cy = CELL * BIG / 2 - (6 * BIG if under else 0)
    dr.text((CELL * BIG / 2 - (x0 + x1) / 2, cy - (y0 + y1) / 2), str(d), font=font, fill=255)
    if under:
        w = (x1 - x0) * 0.46
        top = cy + (y1 - y0) / 2 + 7 * BIG
        dr.rectangle((CELL * BIG / 2 - w, top, CELL * BIG / 2 + w, top + 6 * BIG), fill=255)
    on = np.asarray(im) > 127
    dist = (distance_transform_edt(on) - distance_transform_edt(~on)) / BIG
    small = dist.reshape(CELL, BIG, CELL, BIG).mean((1, 3))
    out[:, d * CELL:(d + 1) * CELL] = np.clip(127.5 + small * 127.5 / SPREAD, 0, 255)
Image.fromarray(out).save(sys.argv[1])
