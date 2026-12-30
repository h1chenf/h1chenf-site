#!/usr/bin/env python3
"""涂黑看外形，几件摆一排，左边站一个 1.75 米的人：black.py 出.png 件:左右位置[:转几度[:抬高多少米]] … [--view 一屏多高（米）] [--size 宽x高]
细处全没了还认得出是什么，外形才算过。"""
import argparse, ctypes as C, os
os.environ['TAPER_FORM'] = '1'
import numpy as np
from PIL import Image, ImageDraw
from lib import *
a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('what', nargs='+'); a.add_argument('--view', type=float, default=2.4); a.add_argument('--size', default='1600x620'); a.add_argument('--man', type=float); a.add_argument('--tilt', type=float, default=0.06); a.add_argument('--flat', action='store_true')        # --flat 每件都正对着镜头看，不管摆在左边右边
o = a.parse_args(); w, h = map(int, o.size.split('x')); sky = np.zeros((h, w), np.float32)
for t in o.what:
    n, x, r, y = (t + ':0:0').split(':')[:4]; s = Shape(n); f = s.L.black; f.argtypes = [C.c_int] * 2 + [C.c_float] * 6 + [np.ctypeslib.ndpointer(np.float32)]
    b = np.zeros((h, w), np.float32); f(w, h, -float(x) if float(r) == 0 and not o.flat else 0.0, o.view * 0.42 - float(y), 0.0, o.view, np.radians(float(r)), o.tilt, b)
    if float(r) or o.flat:
        b = np.roll(b, int(float(x) / o.view * h), 1)
    sky = np.maximum(sky, b)
im = Image.fromarray(np.uint8(np.clip(np.array([176, 178, 180]) * (1 - sky[..., None]) + np.array([9, 9, 10]) * sky[..., None], 0, 255))); d = ImageDraw.Draw(im); gy = h * (0.5 + 0.42)
d.line([(0, gy), (w, gy)], fill=(120, 122, 124), width=1)
if o.man is not None:                                    # 一个站着的人，只为看大小
    k = h / o.view; cx = w / 2 + o.man * k; P = lambda x, y: (cx + x * k, gy - y * k)
    d.ellipse([*P(-0.095, 1.75), *P(0.095, 1.50)], fill=(60, 61, 62)); d.polygon([P(-0.21, 1.45), P(0.21, 1.45), P(0.17, 0.85), P(0.13, 0.0), P(0.02, 0.0), P(0.0, 0.75), P(-0.02, 0.0), P(-0.13, 0.0), P(-0.17, 0.85)], fill=(60, 61, 62))
im.save(o.out)
