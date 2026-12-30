"""散了架的木排：八根圆木拿横杆和麻绳扎成的排，半沉在水里，尾巴上立着一根树杈，搁着一把大长桨。
右头前面那道绳子烂断了，靠镜头的两根木头岔出去，有一根已经快脱了；当中铺的几块板歪七扭八。桨从右边高高翘着，一路斜下去插进左边水里。
y = 0 是水面。_a 排，_b 长桨，_c 漂开的一根。"""
from rig import *

SIZE = 2048


def make():
    k = Kit('zc_raft_logs', 251)
    k.moss, k.deep = 0.8, -0.15
    rng = k.rng
    k.water(0.0, scum=0.7, slime=1.0, wob=0.012, tide=0.055, stain=0.26)
    q = dict(crack=1.8, soak=1.1, relief=0.0036, wander=0.015, tol=0.0048, deep=0.35, under=0.45, oil=0.0)
    # 八根：从远到近。粗细、长短、伸出多少都不一样；浮得高低也不一样
    Z = [-0.86, -0.63, -0.38, -0.12, 0.10, 0.36]
    R = [0.115, 0.098, 0.130, 0.108, 0.094, 0.128]
    X0 = [-1.72, -2.02, -1.86, -2.10, -1.70, -1.94]
    X1 = [1.92, 1.58, 2.06, 1.78, 2.10, 1.86]
    H = [0.030, 0.018, 0.036, 0.020, 0.012, 0.030]
    E = [sawn(bev=0.012), axe(0.45, bev=0.014), rot(0.05, 0.05, bev=0.016), sawn(bev=0.010, slu=0.2), axe(0.5, bev=0.012), rot(0.04, 0.06, bev=0.018)]
    logs = []
    for i in range(6):
        w = rng.uniform(-0.022, 0.022, 2)
        logs.append(k.log([[X0[i], H[i] - 0.010, Z[i] + w[0]], [-0.6, H[i], Z[i] - w[0]], [0.7, H[i] + 0.004, Z[i] + w[1]], [X1[i], H[i] - 0.012, Z[i] - w[1]]], [R[i] * 1.06, R[i] * 1.02, R[i] * 0.98, R[i] * 0.90], ends=(E[(i * 5 + 2) % 6], E[i]), cols=13, tone=float(rng.uniform(0.82, 1.14)), **q))
    # 近镜头的两根：左头还捆着，右头岔开了
    n1 = k.log([[-2.05, 0.022, 0.585], [-0.9, 0.026, 0.630], [0.5, 0.012, 0.790], [1.74, -0.030, 1.02]], [0.118, 0.114, 0.108, 0.100], ends=(rot(0.05, 0.05, bev=0.016), snap(0.24, 0.032, bev=0.007)), cols=14, tone=0.94, **q)
    n2 = k.log([[-1.62, 0.016, 0.800], [-0.6, 0.020, 0.880], [0.8, -0.004, 1.13], [2.22, -0.055, 1.52]], [0.102, 0.104, 0.098, 0.090], ends=(axe(0.5, bev=0.014), sawn(bev=0.012, slu=-0.15)), cols=13, tone=1.08, **q)
    logs += [n1, n2]
    for p, s, g in ((n1, 1.2, 1.4), (n2, 2.4, 1.2), (logs[5], 1.9, 1.6)): k.feat(p, SPLIT, s, g, 0, 0.7, 0.009, 0.030)
    for p in logs:
        for s in rng.uniform(0.4, 3.2, 2): k.feat(p, KNOT, s, rng.uniform(0.4, 2.7), 1, 0, rng.uniform(0.020, 0.034), rng.uniform(0.006, 0.016))
    top = lambda p, x: float(np.interp(x, p['nodes']['c'][:, 0], p['nodes']['c'][:, 1]) + np.interp(x, p['nodes']['c'][:, 0], p['nodes']['e1']))
    at = lambda p, x: np.array([np.interp(x, p['nodes']['c'][:, 0], p['nodes']['c'][:, j]) for j in range(3)])
    # 三根横杆压在上头：左边两根还捆得住，右边那根从近头断了
    bars = []
    for x, z0, z1, r, use, e in ((-1.38, -1.00, 0.98, 0.043, logs, (sawn(bev=0.005), rot(0.02, 0.03, bev=0.009))), (0.02, -0.98, 0.86, 0.040, logs[:7], (rot(0.02, 0.03, bev=0.009), axe(0.6, bev=0.006))), (1.34, -1.02, 0.50, 0.042, logs[:6], (sawn(bev=0.005), snap(0.16, 0.018, bev=0.004)))):
        y0 = max(top(p, x) for p in use[:3]) + r * 0.86; y1 = max(top(p, x) for p in use[-3:]) + r * 0.86
        b = k.log([[x - 0.02, y0, z0], [x, (y0 + y1) / 2 - 0.003, (z0 + z1) / 2], [x + 0.03, y1, z1]], [r * 1.05, r, r * 0.93], ends=e, cols=10, wander=0.006, crack=1.5, soak=1.0, tol=0.004, cap=(0.6, 1.6), under=0.4)
        bars.append(b)
        # 每个十字口上捆一道，斜着打叉
        for i, p in enumerate(use):
            c = at(p, x); bc = c * 1.0; bc[1] = (c[1] + (y0 if c[2] < 0 else y1)) / 2 + 0.02
            if x > 1 and i == 5: continue                                # 烂断的就是这一道
            for sg in ((1, -1) if i >= len(use) - 3 else (1 if i % 2 else -1,)):
                ax = unit(np.array([0.70, 0.12, 0.70 * sg]))
                w = lash(k, [p, b], bc, ax, 1.55 if i < len(use) - 3 else 2.2, 0.021, 0.0095, start=rng.uniform(0, 6), n=16)
                k.rope(w, 0.0095, cols=5 if i >= len(use) - 3 else 4, tol=0.0072 if i >= len(use) - 3 else 0.0105, dens=0.8, deep=0.2)
    # 断了的那道绳：一头还缠在横杆上，断头搭在木头上泡进水里
    b = bars[2]; c = at(logs[5], 1.34)
    w, f = girdle(k, b, b['L'] - 0.36, 2.2, 0.020, 0.0095, start=1.0, n=14)
    e = w[-1]
    P = [e + [0.03, 0.004, 0.03], e + [0.09, -0.030, 0.09], [e[0] + 0.14, top(logs[5], 1.46) + 0.006, c[2] + 0.05], [e[0] + 0.17, 0.03, c[2] + 0.150], [e[0] + 0.20, -0.10, c[2] + 0.18]]
    k.rope(np.concatenate([w, P]), 0.0095, cols=5, tol=0.004)
    # 铺的板：五块，新旧宽窄不一，有一块翘着，有一块只剩半截
    deck = max(top(bars[1], 0.02), 0) if False else float(bars[1]['nodes']['c'][:, 1].mean()) + 0.040
    B = float(bars[0]['nodes']['c'][:, 1].mean()) + 0.043
    for x0, x1, z, w_, y0, y1, e, yaw in ((-1.62, 0.26, -0.70, 0.105, B, deck, (sawn(), rot(0.03, 0.05, bev=0.008)), 0.03), (-1.55, 0.18, -0.44, 0.120, B, deck, (rot(0.03, 0.05, bev=0.008), sawn()), -0.02), (-1.70, 0.34, -0.16, 0.098, B, deck, (sawn(slu=0.1), snap(0.18, 0.03, bev=0.004)), 0.05), (-1.50, -0.42, 0.12, 0.112, B, deck + 0.012, (sawn(), snap(0.26, 0.034, bev=0.004)), -0.04), (-1.58, 0.42, 0.40, 0.092, B + 0.004, deck + 0.034, (sawn(), rot(0.03, 0.05, bev=0.008)), 0.09)):
        a = np.array([x0, y0 + 0.012, z - yaw]); g = np.array([x1, y1 + 0.012 if x1 > 0 else y0 + (y1 - y0) * (x1 - x0) / (0.02 - x0) + 0.012, z + yaw])
        p = k.board([a, (a + g) / 2 + [0, rng.uniform(-0.004, 0.002), 0], g], [rng.uniform(-0.03, 0.03), 1, rng.uniform(-0.03, 0.04)], w_, 0.026, ends=e, crack=1.7, soak=0.9, chip=0.012, rag=0.006, round=0.006, relief=0.0028, tone=rng.uniform(0.95, 1.2), tol=0.004, under=0.3)
        for s in (-1.38 - x0, 0.02 - x0):
            if 0.05 < s < p['L'] - 0.05:
                for u in (-0.05, 0.05): k.nail(p, s, u + rng.uniform(-0.01, 0.01), r=0.0068, up=0.0015, run=0.05, rust=1.0)
    # 树杈：立在尾巴上，脚夹在两根木头当中，拿斜棍撑着
    fx, fz = -1.06, -0.02
    y0 = np.array([fx + 0.03, 0.72, fz])
    st = k.log([[fx, -0.10, fz - 0.01], [fx - 0.012, 0.36, fz], y0, y0 + [0.075, 0.13, 0.0], y0 + [0.115, 0.27, 0.01]], [0.046, 0.043, 0.041, 0.030, 0.025], ends=(hid(), axe(0.7, bev=0.004)), cols=12, wander=0.007, crack=1.4, soak=1.0, tol=0.0034, twist=0.2)
    k.log([y0 + [0.010, -0.065, 0.0], y0 + [-0.062, 0.085, 0.004], y0 + [-0.098, 0.20, 0.012]], [0.032, 0.029, 0.024], ends=(hid(), rot(0.015, 0.02, bev=0.007)), cols=10, wander=0.005, crack=1.2, tol=0.0034)
    k.feat(st, KNOT, 0.50, 1.7, 1, 0, 0.022, 0.014)
    for a, g in (([fx + 0.60, 0.150, fz + 0.03], [fx + 0.012, 0.52, fz + 0.066]), ([fx - 0.05, 0.150, fz - 0.62], [fx - 0.055, 0.50, fz - 0.040])):
        a, g = np.array(a), np.array(g); d = unit(g - a)
        k.log([a - d * 0.10, (a + g) / 2, g + d * 0.10], [0.024, 0.025, 0.022], ends=(sawn(bev=0.003), sawn(bev=0.004)), cols=8, wander=0.004, crack=1.3, soak=1.0, tol=0.0034)
        w = lash(k, [st, k.parts[-1]], g, unit(d + np.array([0, 0.9, 0])), 2.6, 0.018, 0.0085, start=1.2, n=14)
        k.rope(w, 0.0085, cols=5, tol=0.004)
    # 大长桨：整根细树削的，叶子是加上去的一块板。搁在树杈里，绳子兜着
    c = y0 + [0.006, 0.066, 0.0]
    a, d = None, unit(np.array([0.94, 0.335, 0.03]))
    A, Bk = c + d * -2.75, c + d * 1.62
    lo = k.log([c - d * 1.75 + [0, 0.036, 0], c - d * 0.6 + [0, 0.036, 0], c + [0, 0.036, 0], c + d * 0.8 + [0, 0.030, 0], Bk + [0, 0.012, 0]], [0.030, 0.036, 0.037, 0.032, 0.024], piece='_b', ends=(sawn(bev=0.006), rot(0.012, 0.02, bev=0.010)), cols=11, wander=0.005, crack=1.3, soak=0.8, tol=0.0036, oil=0.15)
    k.feat(lo, GROOVE, 1.75, 0.2, 0, 0, 0.030, 0.006); k.feat(lo, WORN, lo['L'] - 0.35, 1.5, 1, 0.22, 2.0, 0.002)
    n_ = unit(np.array([-0.30, 0.42, 0.86])); n_ = unit(n_ - d * (n_ @ d))
    bl = k.board([c - d * 1.32 + n_ * 0.034 + [0, 0.036, 0], c - d * 1.80 + n_ * 0.032 + [0, 0.033, 0], A + d * 0.45 + n_ * 0.020 + [0, 0.02, 0], A], n_, [0.036, 0.062, 0.104, 0.112], [0.034, 0.032, 0.026, 0.018], piece='_b', ends=(sawn(slv=1.2, bev=0.003), rot(0.05, 0.05, bev=0.006)), crack=1.5, chip=0.012, soak=1.0, oil=0.1, tol=0.0036, rag=0.004)
    for t in (1.42, 1.66):
        w = lash(k, [lo, bl], c - d * t + n_ * 0.016 + [0, 0.036, 0], d, 3.3, 0.0175, 0.0085, start=t, n=16)
        k.rope(w, 0.0085, cols=5, piece='_b', tol=0.004)
    w = lash(k, [lo, st], c + [0.0, 0.022, 0.0], unit(np.array([0.62, 0.60, 0.50])), 2.4, 0.020, 0.0095, start=2.2, n=18)
    e = w[-1]
    k.rope(np.concatenate([w, [e + [0.02, -0.05, 0.03], e + [0.02, -0.17, 0.035], e + [0.03, -0.31, 0.03]]]), 0.0095, cols=5, tol=0.004)
    # 漂开的一根
    k.log([[-0.30, -0.018, 1.72], [0.55, -0.006, 1.86], [1.42, -0.022, 1.92]], [0.088, 0.092, 0.084], piece='_c', ends=(rot(0.05, 0.05, bev=0.014), sawn(bev=0.012)), cols=12, **q)
    return k
