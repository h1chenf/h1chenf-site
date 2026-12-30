#!/usr/bin/env python3
"""下崖石阶合不合关卡的数：十七级，每级不高过二十厘米，尖都挨着 (2.6, 0) 到 (7.4, -3.2) 那条直线，差不过三厘米；往镜头这边（z 大于 0.6）只许低，不许高。
ways_steps.py 模型夹子　从做好的两截模型上量。"""
import sys
import numpy as np
from ways_walk import read_glb, height

N, X0, X1, DROP = 17, 2.6, 7.4, 3.2
line = lambda x: np.interp(x, [X0, X1], [0.0, -DROP])
half = {}
for name, shift in (('zc_step_ledge_up', 2.0), ('zc_step_ledge_low', 6.0)):
    m = read_glb(f'{sys.argv[1]}/models/{name}.glb')
    V = np.vstack([q['v'] for q in m]).astype(float); off = np.cumsum([0] + [len(q['v']) for q in m]); F = np.vstack([q['f'].astype(int).reshape(-1, 3) + o for q, o in zip(m, off)])
    V[:, 0] += shift; half[name] = (V, F)
xs = np.arange(2.0, 7.8, 0.005)


def top(z):
    out = np.full(len(xs), -np.inf)
    for (V, F), a, b in ((half['zc_step_ledge_up'], 0, 4.0), (half['zc_step_ledge_low'], 4.0, 9)):
        k = (xs >= a) & (xs < b); out[k] = height(V, F, xs[k], z)
    return out


bad = 0
for z in (-0.4, -0.2, 0.0, 0.2, 0.4):
    h = top(z); tips, level = [], []
    for k in range(N):
        x = X0 + (X1 - X0) / N * k; w = np.abs(xs - x) < 0.13; d = h[w] - line(xs[w]); d = d if k else d[xs[w] >= X0 - 0.03]
        tips.append(float(d.max())); level.append(float(np.median(h[(xs > x - 0.22) & (xs < x - 0.06)])))
    level.append(float(np.median(h[(xs > 7.3) & (xs < 7.5)]))); rise = -np.diff(level)
    bad += sum(abs(t) > 0.03 for t in tips) + int((rise > 0.215).sum())
    print(f'z {z:+.1f}　尖离线（厘米）', ' '.join(f'{t * 100:+.1f}' for t in tips), '｜一级高（厘米）', ' '.join(f'{r * 100:.0f}' for r in rise))
for z in (0.7, 0.85, 1.0, 1.2, 1.4):
    h = top(z); w = (xs > X0) & (xs < X1); d = h[w] - line(xs[w]); k = int(np.argmax(d)); print(f'z {z:+.2f}　最高的地方比线高 {d[k] * 100:+.1f} 厘米，在 x {xs[w][k]:.2f}'); bad += d[k] > 0.03
print('都合' if not bad else f'有 {bad} 处不合')
