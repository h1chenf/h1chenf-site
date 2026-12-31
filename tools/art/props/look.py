#!/usr/bin/env python3
"""先看一眼形状：look.py stone_a [角度,角度…] [--view 米] [--at x,y,z] [--form 只看大形] [--rough 不上细处] [--size 宽x高] [--out 图.png]"""
import argparse, time
import numpy as np
from lib import *

a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('turns', nargs='?', default='0,40,-60')
a.add_argument('--view', type=float, default=0); a.add_argument('--at'); a.add_argument('--rough', action='store_true')
a.add_argument('--size', default='620x860'); a.add_argument('--out'); a.add_argument('--tilt', type=float, default=0.10); a.add_argument('--samples', type=int, default=1)
a.add_argument('--dry', action='store_true')
a.add_argument('--coarse', type=float)                    # 淋雨的格子放粗几倍（1.6 差不多快四倍），试的时候用
a.add_argument('--form', action='store_true')              # 只看大形：不淋雨、不磕碰、不上细处，几秒一张
a.add_argument('--sharp', type=float, default=1)           # 和 --form 一起用：格子细几倍，看碎块、裂缝的时候写 2
o = a.parse_args()
if o.coarse:
    os.environ['TAPER_COARSE'] = str(o.coarse)
if o.form:
    os.environ['TAPER_FORM'] = str(o.sharp)
    o.rough = o.dry = True
t = time.time()
s = Shape(o.name)
if not o.dry:
    s.rain()
t1 = time.time()
w, h = map(int, o.size.split('x'))
at = [float(x) for x in o.at.split(',')] if o.at else None
view = o.view or float(max((s.hi[1] - s.lo[1]) * 1.12, (s.hi[0] - s.lo[0]) * 1.1 * h / w))
rows = [s.look(w, h, at, view, float(q), o.tilt, not o.rough, o.samples) for q in o.turns.split(',')]
save(np.concatenate(rows, 1), o.out or os.path.join(OUT, o.name + '_look.png'))
print('淋雨 %.1f 秒，画 %.1f 秒' % (t1 - t, time.time() - t1))
