"""上船的跳板：两块长板并着，上头钉着一道道防滑的木条，踩了几十年踩出两道亮印，当中叫人踩弯了；近的那块裂过，夹了一根木片拿麻绳捆着。
左头搭在岸边（y = 0），右头低下去（y = -0.35），架在水里两根交叉绑着的杆子上；杆子顶上拉着一根扶手绳。
水在 -0.60。_a 跳板，_b 交叉架、岸上那根桩和扶手绳。"""
from quay import *

SIZE = 1024


def make():
    k = Kit('zc_dock_gang', 239)
    k.floor, k.moss = -9.0, 0.6
    rng = k.rng
    k.water(WATER, scum=0.9, slime=1.0, wob=0.018, tide=0.16)
    # 两块长板：左头架在岸边垫木上，往右一路低下去，当中弯着；两块弯得不一样，一块高一块低
    X = np.array([-2.0, -1.1, -0.2, 0.7, 1.45, 2.0])
    line = lambda sag: np.interp(X, [-2.0, 2.0], [-0.030, -0.370]) - sag * np.sin(np.clip((X + 2.0) / 3.45, 0, 1) * np.pi)
    pl = dict(crack=1.5, soak=0.9, relief=0.0030, chip=0.012, round=0.008, oil=0.0, tol=0.0032, under=0.45)
    Yf, Yb = line(0.075), line(0.048)
    a = k.board(np.stack([X, Yf, np.full(6, 0.165) + [0.01, 0, -0.004, 0, 0.006, 0.012]], 1), [0, 1.0, 0.02], [0.140, 0.144, 0.142, 0.140, 0.143, 0.138], 0.056, ends=(sawn(bev=0.006, slu=0.06), rot(0.030, 0.05, bev=0.010)), cols=2, rag=0.004, **pl)
    b = k.board(np.stack([X, Yb, np.full(6, -0.140) + [0, -0.006, 0, 0.004, 0, -0.008]], 1), [0, 1.0, -0.015], [0.134, 0.136, 0.139, 0.137, 0.133, 0.134], 0.052, ends=(rot(0.020, 0.05, bev=0.010), sawn(bev=0.006, slu=-0.10)), cols=2, tone=1.12, **pl)
    for p, us in ((a, (-0.03, 0.05)), (b, (0.02,))):
        for u in us: k.feat(p, WORN, p['L'] * 0.48, u, 1, p['L'] * 0.40, 0.055, 0.0028)
        for s in rng.uniform(0.4, 3.6, 3): k.feat(p, KNOT, s, rng.uniform(-0.09, 0.09), 1, 0, rng.uniform(0.013, 0.022), 0)
    k.feat(a, SPLIT, 1.86, 0.045, 0, 0.62, 0.0075, 0.045); k.feat(b, SPLIT, b['L'], -0.03, 1, 0.55, 0.006, 0.030); k.feat(a, BITE, 2.95, 0, -1, 0.18, 0, 0.020)
    at = lambda p, x: np.array([np.interp(x, p['nodes']['c'][:, 0], p['nodes']['c'][:, j]) for j in range(3)])
    # 防滑条：隔一步一根，长短厚薄不一；少了两根，剩钉眼和一道白印；有一根只剩一头钉着，转开了
    for i, x in enumerate(np.linspace(-1.70, 1.72, 11)):
        x += rng.uniform(-0.05, 0.05)
        pa, pb = at(a, x) + [0, 0.028, 0], at(b, x) + [0, 0.026, 0]
        if i in (3, 7):
            for p in (a, b):
                s = float(np.interp(x, p['nodes']['c'][:, 0], p['nodes']['s']))
                for u in (-0.07, 0.08): k.feat(p, HOLE, s, u, 1, 0, 0.0075, 0); k.feat(p, RUST, s, u, 1, 0.05, 0.012, 0.9)
            continue
        w, h = rng.uniform(0.020, 0.027), rng.uniform(0.022, 0.030)
        z0, z1 = -0.285 + rng.uniform(-0.03, 0.02), 0.325 + rng.uniform(-0.03, 0.04)
        sk = rng.uniform(-0.018, 0.018)
        lift = lambda z: float(np.interp(z, [pb[2], pa[2]], [pb[1], pa[1]])) + h / 2 - 0.002
        if i == 5:                                                       # 转开的那根
            c = pb + [0, 0, 0.02]; d = unit(np.array([0.70, 0.0, 1.0])); r = np.array([c + d * t for t in (-0.14, 0.02, 0.18, 0.34)])
            on = [at(a if z > 0.01 else b, x_)[1] + (0.028 if z > 0.01 else 0.026) for x_, _, z in r]      # 平平地躺在两块板上头，头子翘起来一点
            r[:, 1] = np.polyval(np.polyfit(r[:, 2], on, 1), r[:, 2]); r[:, 1] += max(np.array(on) - r[:, 1]) + h / 2 + 0.001 + np.array([0, 0, 0.002, 0.010])
            q = k.board(r, [0.0, 1, 0], w, h, ends=(sawn(bev=0.003), snap(0.05, 0.012, bev=0.002)), crack=1.3, chip=0.008, round=0.005, soak=0.6, tone=1.15, tol=0.003)
            k.nail(q, 0.13, 0.0, r=0.0068, up=0.004, run=0.05, rust=1.0); continue
        q = k.board([[x - sk, lift(z0) + 0.001, z0], [x, lift(0.02) + 0.001, 0.02], [x + sk, lift(z1), z1]], [0.05, 1, 0], w, h, ends=(sawn(bev=0.003, slu=rng.uniform(-0.2, 0.2)), sawn(bev=0.003, slu=rng.uniform(-0.2, 0.2))), crack=1.2, chip=0.009, round=0.005, soak=0.6, tone=rng.uniform(0.95, 1.25), tol=0.003)
        k.feat(q, WORN, q['L'] * 0.5, 0, 1, 0.20, 0.03, 0.0030)
        for z in (-0.20, 0.0 - 0.07, 0.10, 0.24): k.nail(q, float(np.clip(z - z0, 0.03, q['L'] - 0.03)), rng.uniform(-0.004, 0.004), r=0.0062, up=0.0015, run=0.03, rust=0.9)
    # 夹板：贴在近的那块板外侧，捆两道
    s0 = at(a, -0.42) + [0, 0.006, 0.158]; s1 = at(a, 0.42) + [0, -0.010, 0.158]
    sp = k.board([s0, (s0 + s1) / 2 + [0, 0.004, 0], s1], [0, 0.05, 1.0], 0.034, 0.030, ends=(axe(0.4, bev=0.003), rot(0.02, 0.03, bev=0.006)), crack=1.2, chip=0.009, round=0.006, tone=1.30, soak=0.5, tol=0.003)
    for x, t in ((-0.26, 4.3), (0.27, 3.4)):
        c = at(a, x); d = unit(at(a, x + 0.1) - at(a, x - 0.1))
        w = lash(k, [a, sp], c + [0, 0, 0.01], d, t, 0.0205, 0.0098, start=2.2 + x, n=24, sink=0.0)
        e = w[-1]
        k.rope(np.concatenate([w, [e + [0.01, -0.03, 0.02], e + [0.02, -0.10, 0.025], e + [0.01, -0.17, 0.02]]]) if x > 0 else w, 0.0098, cols=5, tol=0.004)
    # 岸边那头垫的一截木头
    k.log([[-1.86, -0.120, -0.42], [-1.84, -0.114, 0.0], [-1.88, -0.118, 0.44]], [0.058, 0.062, 0.060], ends=(sawn(bev=0.005), sawn(bev=0.006, slu=0.1)), cols=11, wander=0.006, crack=1.7, soak=1.0, tol=0.004, cap=(0.6, 1.5))
    # 交叉架：两根杆子脚插在水底，在水下交叉，上头张开成一个杈；板子底下横着绑一根短木头，板子就搁在那上头，两边叫杆子夹着跑不掉
    cx = 1.45; top_ = float(at(a, cx)[1]) - 0.028
    r_ = 0.043
    yb = top_ - r_ - 0.002
    be = k.log([[cx + 0.01, yb, -0.47], [cx, yb, 0.0], [cx - 0.01, yb + 0.004, 0.49]], [r_, r_, r_ * 0.95], ends=(sawn(bev=0.005), sawn(bev=0.006, slu=0.2)), piece='_b', cols=11, wander=0.005, crack=1.6, soak=1.0, tol=0.004, cap=(0.6, 1.5), adze=0.002)
    p1 = k.log([[cx + 0.085, -2.7, -1.02], [cx + 0.082, -1.00, -0.02], [cx + 0.080, top_, 0.372], [cx + 0.095, 0.10, 0.60]], [0.050, 0.046, 0.044, 0.038], ends=(hid(), axe(0.6, bev=0.006)), piece='_b', cols=11, wander=0.007, crack=1.6, soak=1.0, tol=0.0042, deep=0.25, face=[0.0, 0, 1.0])
    p2 = k.log([[cx - 0.090, -2.7, 0.98], [cx - 0.086, -1.00, 0.02], [cx - 0.080, top_, -0.352], [cx - 0.060, 0.12, -0.50], [cx - 0.045, 0.66, -0.565]], [0.048, 0.046, 0.043, 0.040, 0.034], ends=(hid(), rot(0.02, 0.03, bev=0.008)), piece='_b', cols=11, wander=0.007, crack=1.6, soak=1.0, tol=0.0042, deep=0.25, face=[0.0, 0, 1.0])
    for p, z in ((p1, 0.345), (p2, -0.325)):
        c = [cx + (0.040 if z > 0 else -0.042), yb, z]
        for ax in ([0.25, 0.72, 0.65], [0.25, 0.72, -0.65]):
            k.rope(lash(k, [p, be], c, ax, 2.3, 0.021, 0.0098, start=1.0 + ax[2], n=20), 0.0098, piece='_b', cols=5, tol=0.004)
    # 岸边那根桩（插得深，摆在土里、摆在水里都行）、扶手绳：从桩顶兜到交叉架顶上，当中垂着
    q = k.log([[-1.81, -1.90, -0.40], [-1.80, -0.50, -0.40], [-1.79, 0.25, -0.405], [-1.83, 0.93, -0.42]], [0.050, 0.047, 0.043, 0.040], ends=(hid(), rot(0.025, 0.03, bev=0.010)), piece='_b', cols=11, wander=0.007, crack=1.7, soak=1.0, tol=0.0042, deep=0.25, face=[0.0, 0, 1.0])
    w1, f1 = girdle(k, q, upto(q, 0.80), 2.3, 0.021, 0.0105, start=1.0, n=16)
    w2, f2 = girdle(k, p2, upto(p2, 0.50), 2.3, 0.021, 0.0105, start=4.0, n=16)
    u, v = w1[-1], w2[0]
    mid = [u + (v - u) * t + np.array([0, -0.30 * 4 * t * (1 - t), 0.02 * np.sin(t * 9)]) for t in np.linspace(0.06, 0.94, 11)]
    e = w2[-1]
    k.rope(np.concatenate([w1, mid, w2, [e + f2[-1] * 0.01 + [0.01, -0.05, 0], e + f2[-1] * 0.02 + [0.01, -0.16, 0], e + f2[-1] * 0.01 + [0.0, -0.27, 0]]]), 0.0105, piece='_b', cols=6, tol=0.004)
    return k
