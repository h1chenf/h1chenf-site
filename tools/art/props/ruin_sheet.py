#!/usr/bin/env python3
"""几件的形拼一张，给主美看：ruin_sheet.py 图.jpg ruin_breach ruin_heap … 。一行一件：正面、转四十度、正面涂黑，全按一样的大小"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ruin_shape import draft
from lib import *

out, names = sys.argv[1], sys.argv[2:]
PX, W, H = 150, 800, 320                                          # 一米多少像素、一格多大
TILT = 0.10
rows = []
for n in names:
    L = draft(n, ['CELL=0.009f', 'WASH=0', 'DRAFT'])
    f, i = C.c_float, C.c_int
    L.bounds.argtypes = [F]
    L.look.argtypes = [i, i, f, f, f, f, f, f, i, i, F]
    L.shade_black.argtypes = [i, i, f, f, f, f, f, f, np.ctypeslib.ndpointer(np.uint8, flags='C')]
    L.prepare()
    b = np.zeros(6, np.float32); L.bounds(b)
    at = [float((b[0] + b[3]) / 2), H / PX * 0.5 - 0.42, 0.0]
    row = []
    for t in (0, 40):
        g = np.zeros(W * H * 4, np.float32)
        L.look(W * 2, H * 2, *at, H / PX, np.radians(t), TILT, 0, 1, g)
        im = Image.fromarray((film(g.reshape(H * 2, W * 2) * 1.6) * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        row.append(np.asarray(im))
    m = np.zeros(W * H * 4, np.uint8)
    L.shade_black(W * 2, H * 2, *at, H / PX, 0.0, TILT, m)
    row.append(np.asarray(Image.fromarray(np.where(m.reshape(H * 2, W * 2) > 0, 15, 205).astype(np.uint8)).resize((W, H), Image.LANCZOS)))
    rows.append(np.concatenate(row, 1))
Image.fromarray(np.concatenate(rows, 0)).save(out, quality=92)
print(out)
