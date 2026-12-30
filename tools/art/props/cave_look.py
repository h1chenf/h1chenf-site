#!/usr/bin/env python3
"""照看样台现在的光先看一眼：cave_look.py mouth_split [角度,角度…] [--view 米] [--at x,y,z] [--grey] [--black] [--man x,z] [--size 宽x高] [--out 图.png] [--under=x,y,z 地底的光]
每个角度下头写着石头面上的明暗五档（0 到 10，跟画面规矩里的格一样）。--fine 看细纹（近景用），不写就只看大形。"""
import argparse, time
from lib import *

a = argparse.ArgumentParser()
a.add_argument('name'); a.add_argument('turns', nargs='?', default='0')
a.add_argument('--view', type=float, default=10.5); a.add_argument('--at', default='0,3.6,0'); a.add_argument('--grey', action='store_true'); a.add_argument('--black', action='store_true'); a.add_argument('--fine', action='store_true')
a.add_argument('--man'); a.add_argument('--size', default='700x700'); a.add_argument('--out'); a.add_argument('--tilt', type=float, default=0.055); a.add_argument('--rays', type=int, default=8); a.add_argument('--reach', type=float, default=1.2)
a.add_argument('--ground', type=float, default=0.0); a.add_argument('--dry', action='store_true'); a.add_argument('--samples', type=int, default=1)
a.add_argument('--under')                                   # 地底的光：--under=0.2,0.8,0.55 光从哪儿来（右、上、镜头），后头可以再跟多亮、天光几成
o = a.parse_args()
t = time.time()
s = Shape(o.name)
if not o.dry and not o.grey and not o.black:
    s.rain(120000, 0.02, 500)
t1 = time.time()
w, h = map(int, o.size.split('x'))
i, f = C.c_int, C.c_float
s.L.look2.argtypes = [i, i, F, f, f, f, i, i, i, f, F, f, i, F]
at = np.array([float(x) for x in o.at.split(',')], np.float32)
man = np.array([float(x) for x in o.man.split(',')] if o.man else [0, -99], np.float32)
if o.under:
    q = [float(x) for x in o.under.split(',')]
    q += [2.2, 0.10][len(q) - 3:]
    s.L.look_light.argtypes = [f] * 5
    s.L.look_light(*q)
rows = []
for q in o.turns.split(','):
    out = np.zeros(w * h, np.float32)
    s.L.look2(w, h, at, o.view, np.radians(float(q)), o.tilt, int(o.fine), 2 if o.black else 1 if o.grey else 0, o.rays, o.reach, man, o.ground, o.samples, out)
    rows.append(out.reshape(h, w))
p = o.out or os.path.join(OUT, o.name + '_look.png')
Image.fromarray((np.clip(np.concatenate(rows, 1), 0, 1) * 255 + 0.5).astype(np.uint8)).save(p)
print('淋雨 %.1f 秒，画 %.1f 秒　%s' % (t1 - t, time.time() - t1, p))
