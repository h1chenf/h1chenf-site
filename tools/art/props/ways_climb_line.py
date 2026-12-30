#!/usr/bin/env python3
"""往里走的长石阶，把人走的那条线写成 json：ways_climb_line.py 模型夹子 出.json 名字=下截,上截/弯的表u:x,u:x… …
弯的表就是人走的正中往左右偏多少（u 往里是正的）；写出来是一串点：往里多少米、左右多少米、高多少米，原点跟模型一样"""
import json, sys
import numpy as np
from scipy import ndimage as nd
from ways_walk import read_glb, height

root, out = sys.argv[1:3]
try: q = json.load(open(out))
except FileNotFoundError: q = {}

def thin(p, eps):                                             # 折线去掉多余的点
    keep = [0, len(p) - 1]; todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        t = np.interp(p[a + 1:b, 0], [p[a, 0], p[b, 0]], [p[a, 1], p[b, 1]]); e = np.abs(p[a + 1:b, 1] - t); i = int(e.argmax())
        if e[i] > eps: m = a + 1 + i; keep.append(m); todo += [(a, m), (m, b)]
    return p[sorted(keep)]

for a in sys.argv[3:]:
    name, rest = a.split('='); parts, bend = rest.split('/')
    bend = np.array([[float(t) for t in s.split(':')] for s in bend.split(',')])
    V, F, at = [], [], 0
    for n in parts.split(','):
        m = read_glb('%s/%s.glb' % (root, n))[0]
        V.append(m['v'][:, [2, 1, 0]] * [-1, 1, 1]); F.append(m['f'].reshape(-1, 3) + at); at += len(m['v'])
    V, F = np.concatenate(V).astype(float), np.concatenate(F).astype(int)
    V[:, 2] -= np.interp(V[:, 0], bend[:, 0], bend[:, 1])
    us = np.arange(0.0, V[:, 0].max() - 0.05, 0.01)
    h = np.nanmedian([height(V, F, us, o) for o in (-0.06, 0.0, 0.06)], 0); ok = np.isfinite(h); ok &= np.r_[True, np.abs(np.diff(np.where(ok, h, 0))) < 1.2]
    p = thin(np.c_[us[ok], nd.grey_closing(h[ok], 7)], 0.012)          # 两级当中那道一两指宽的缝填平，脚不会掉进去
    q[name] = [[round(float(u), 2), round(float(np.interp(u, bend[:, 0], bend[:, 1])), 3), round(float(y), 3)] for u, y in p]
    print(name, len(p), '个点，从', q[name][0], '到', q[name][-1])
json.dump(q, open(out, 'w'), ensure_ascii=False)
