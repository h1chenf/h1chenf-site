#!/usr/bin/env python3
"""往里走的长石阶量一遍：人走的那条线上，一级一级齐不齐。ways_climb.py 模型夹子 名字下截,名字上截 头一级在多深 一级多深 一级多高 几级 [弯的表 u:x,u:x…]
每级量两样：前沿比该在的地方探出去、缩进去多少（厘米），踏面比该有的高多少（厘米，磨出来的槽是负的）"""
import sys
import numpy as np
from ways_walk import read_glb, height

root, names, u0, run, rise, n = sys.argv[1], sys.argv[2].split(','), *map(float, sys.argv[3:7])
bend = np.array([[float(q) for q in p.split(':')] for p in sys.argv[7].split(',')]) if len(sys.argv) > 7 else np.array([[0, 0], [99, 0]])
V, F, at = [], [], 0
for name in names:
    m = read_glb('%s/%s.glb' % (root, name))[0]
    V.append(m['v'][:, [2, 1, 0]] * [-1, 1, 1]); F.append(m['f'].reshape(-1, 3)[:, ::1] + at); at += len(m['v'])      # 前后当左右用：往里走是正的（翻一次面，三角的转法正好还是朝上）
V, F = np.concatenate(V).astype(float), np.concatenate(F).astype(int)
us = np.arange(0.0, u0 + run * n + 0.6, 0.01)
bad = 0
for off in (-0.4, -0.2, 0.0, 0.2, 0.4):
    h = np.full(len(us), -np.inf)
    for i, u in enumerate(us):
        x = np.interp(u, bend[:, 0], bend[:, 1]) + off
        k = np.abs(us - u) < 0.006
        h[k] = height(V, F, us[k], x) if k.any() else h[k]
    nose, top = [], []
    for k in range(1, int(n) + 1):
        want, y = u0 + run * k, rise * k                      # 第 k 级的前沿在多深、踏面多高
        w = (us > want - 0.20) & (us < want + 0.20) & np.isfinite(h) & (h < y + 0.6)
        lift = np.flatnonzero(h[w] > y - rise * 0.55)
        nose.append((us[w][lift[0]] - want) * 100 if len(lift) else np.nan)
        t = (us > want + 0.10) & (us < want + run - 0.08) & np.isfinite(h) & (h < y + 0.6)
        top.append((np.median(h[t]) - y) * 100 if t.any() else np.nan)
    nose, top = np.array(nose), np.array(top)
    print('偏 %+.1f　前沿（正 = 往里缩）' % off, ' '.join('%+.0f' % q for q in nose))
    print('　　　　 踏面高低　　　　　', ' '.join('%+.0f' % q for q in top), '｜前沿最偏 %.0f，踏面最高 %+.0f 最低 %+.0f' % (np.nanmax(np.abs(nose)), np.nanmax(top), np.nanmin(top)))
