#!/usr/bin/env python3
"""定形的时候看：ruin_shape.py ruin_wall [--cell 0.012] [--view 4] [--at 0,1.5,0] [--turns 0,35,-35,180] [--out 图.png]
格子放疏、不淋雨、不算细处，十来秒一张：上头几张灰的，底下几张涂黑的（镜头照平时那个机位往下看一点）。"""
import argparse, time
import numpy as np
from PIL import Image
from lib import *

FLAGS = '-O3 -march=native -fno-math-errno -fno-trapping-math -fassociative-math -fno-signed-zeros -freciprocal-math -fopenmp -shared -fPIC -std=c++17 -w'.split()


def draft(name, defs=(), out=None):
    """另编一份：格子疏、不淋雨"""
    so = os.path.join(OUT, 'draft_%s.so' % (out or name))
    os.makedirs(OUT, exist_ok=True)
    subprocess.run(['g++', *FLAGS, *('-D' + d for d in defs), '-o', so, os.path.join(HERE, name + '.cpp')], check=True)
    L = C.CDLL(so)
    return L


if __name__ == '__main__':
    a = argparse.ArgumentParser()
    a.add_argument('name'); a.add_argument('--cell', type=float, default=0.012); a.add_argument('--view', type=float, default=0); a.add_argument('--at')
    a.add_argument('--turns', default='0,38,-38'); a.add_argument('--size', default='760x640'); a.add_argument('--out'); a.add_argument('--tilt', type=float, default=0.10); a.add_argument('--loose', action='store_true')
    a.add_argument('--rows', type=int, default=1)
    o = a.parse_args()
    t = time.time()
    L = draft(o.name, ['CELL=%gf' % o.cell, 'WASH=0', 'DRAFT'] + (['UNSETTLED'] if o.loose else []))
    f, i = C.c_float, C.c_int
    L.bounds.argtypes = [F]
    L.look.argtypes = [i, i, f, f, f, f, f, f, i, i, F]
    t1 = time.time()
    L.prepare()
    t2 = time.time()
    b = np.zeros(6, np.float32); L.bounds(b); lo, hi = b[:3], b[3:]
    w, h = map(int, o.size.split('x'))
    at = [float(x) for x in o.at.split(',')] if o.at else [(lo[0] + hi[0]) / 2, (max(lo[1], 0) + hi[1]) / 2, 0.0]
    view = o.view or float(max((hi[1] - max(lo[1], 0)) * 1.10, (hi[0] - lo[0]) * 1.04 * h / w))
    top, low = [], []
    for q in o.turns.split(','):
        g = np.zeros(w * h, np.float32)
        L.look(w, h, *[float(x) for x in at], view, np.radians(float(q)), o.tilt, 0, 1, g)
        top.append((film(g.reshape(h, w) * 1.6) * 255).astype(np.uint8))
        m = np.zeros(w * h, np.uint8)
        L.shade_black.argtypes = [i, i, f, f, f, f, f, f, np.ctypeslib.ndpointer(np.uint8, flags='C')]
        L.shade_black(w, h, *[float(x) for x in at], view, np.radians(float(q)), o.tilt, m)
        low.append(np.where(m.reshape(h, w) > 0, 18, 205).astype(np.uint8))
    im = np.concatenate([np.concatenate(top, 1), np.concatenate(low, 1)], 0)
    p = o.out or os.path.join(OUT, o.name + '_shape.png')
    Image.fromarray(im).save(p)
    print('编 %.1f 秒，放石头 %.1f 秒，画 %.1f 秒　%s' % (t1 - t, t2 - t1, time.time() - t2, p))
