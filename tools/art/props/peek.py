#!/usr/bin/env python3
"""大件先看形：peek.py cliff_a [角度,角度…] [--view 米] [--at x,y,z] [--film 照残亭的光] [--fine 带细处] [--size 宽x高] [--out 图.png]
草稿快看：DRAFT=1 TAPER_PROPS=/tmp/draft peek.py …"""
import argparse, time
from lib import *

a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('turns', nargs='?', default='0')
a.add_argument('--view', type=float, default=0); a.add_argument('--at'); a.add_argument('--fine', action='store_true'); a.add_argument('--film', action='store_true')
a.add_argument('--size', default='1000x900'); a.add_argument('--out'); a.add_argument('--tilt', type=float, default=0.055); a.add_argument('--samples', type=int, default=1)
a.add_argument('--ao', type=float, default=1.6); a.add_argument('--rain', action='store_true'); a.add_argument('--nobuild', action='store_true')
o = a.parse_args()
t = time.time()
s = Shape(o.name, not o.nobuild)
if o.rain:
    s.rain(160000, 0.03, 900, 0.998)
t1 = time.time()
w, h = map(int, o.size.split('x'))
at = [float(x) for x in o.at.split(',')] if o.at else [float(x) for x in (s.lo + s.hi) / 2]
view = o.view or float(max((s.hi[1] - s.lo[1]) * 1.12, (s.hi[0] - s.lo[0]) * 1.1 * h / w))
f, i = C.c_float, C.c_int
s.L.peek.argtypes = [i, i, f, f, f, f, f, f, i, i, f, i, F]
rows = []
for q in o.turns.split(','):
    out = np.zeros(w * h, np.float32)
    s.L.peek(w, h, *at, view, np.radians(float(q)), o.tilt, int(o.fine), int(o.film), o.ao, o.samples, out)
    rows.append(out.reshape(h, w))
save(np.concatenate(rows, 1), o.out or os.path.join(OUT, o.name + '_peek.png'))
print('大形 %.1f 秒，画 %.1f 秒' % (t1 - t, time.time() - t1))
