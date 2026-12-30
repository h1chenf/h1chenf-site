"""只剩肋骨的船：载货的平底大船，搁在泥滩上烂了几十年。
泥里的底板没烂，船帮中间那一截一会儿湿一会儿干，烂得最早；船头翘在外头，封板和两截船帮还在。远的那排肋骨高，近的这排矮、断的多。
船舷的大木头从中间折了：前半截还钉在肋上，后半截顺着肋骨滑下来，一头扎进泥里。船头斜着朝右前方。y = 0 是泥面。"""
from hull import *
import silt

SIZE = 2048
YAW = 28


def mud(x, z, foot=None):
    """泥面高低：船底下淤起来一片，比外头的滩高四五厘米，船帮边上再拱一圈，里头兜着一洼水。再往外怎么下到水里看 silt.bank"""
    x, z = np.asarray(x, float), np.asarray(z, float)
    c, s = np.cos(np.radians(YAW)), np.sin(np.radians(YAW))
    a, b = x * c + z * s, -x * s + z * c                               # 转回船身的方向：a 顺着船，b 横着
    i, j = a / 2.95, b / 0.92
    d = np.maximum(np.abs(i), np.abs(j)) + 0.05 * np.sin(a * 2.1 + 1.0) + 0.05 * np.sin(b * 3.3 + a * 1.3)
    ring = np.exp(-((d - 1.10) / 0.17) ** 2) * (1 + 0.45 * np.sin(a * 1.7 + 0.6) * np.cos(b * 1.1))
    lump = 0.011 * np.sin(x * 2.3 + z * 3.1) * np.cos(z * 2.7 - x) + 0.006 * np.sin(x * 6.1 - z * 4.7) * np.sin(z * 7.3 + x * 2.0)
    dish = np.clip(1.08 - d, 0, 1); dish = dish * dish / (dish + 0.06)
    y = 0.040 + 0.016 * ring + lump - 0.092 * np.minimum(dish * 2.2, 1) * (1 - 0.35 * np.clip(-b, 0, 1))
    if foot is not None and len(foot):
        y = y + 0.016 * np.exp(-((x[..., None] - foot[:, 0]) ** 2 + (z[..., None] - foot[:, 1]) ** 2) / 0.10 ** 2).max(-1)
    return y


def make():
    k = Kit('zc_hulk_ribs', 37)
    k.floor, k.moss = 0.0, 0.8
    rng = k.rng
    h = Hull([(-2.72, 0.14, 0.52), (-1.60, 0.015, 0.74), (0.0, 0.0, 0.80), (1.60, 0.02, 0.71), (2.72, 0.17, 0.43)],
             [(-3.22, 1.02, 0.66), (-1.70, 0.90, 0.98), (0.0, 0.86, 1.05), (1.70, 0.94, 0.93), (3.22, 1.24, 0.54)], thick=0.036, belly=0.062)
    old = dict(oil=0.18, soak=1.0, crack=1.6, chip=0.012, round=0.008, relief=0.0030)
    worn = lambda d, b, **q: snap(d, b, bev=0.006, **q)
    #    x      远：留多高 前后歪 断法      近
    R = [(-2.56, (0.52, -0.06, 'n'), (0.26, 0.03, 'n')),
         (-2.03, (1.05, 0.05, 'r'), (0.78, -0.08, 'w')),
         (-1.52, (0.88, -0.04, 'w'), (0.55, 0.05, 'n')),
         (-0.94, (1.08, 0.03, 'r'), (0.95, -0.02, 'r')),
         (-0.43, (0.40, 0.02, 'n'), (0.30, 0.02, 'w')),
         (0.13, (0.97, -0.05, 'w'), (0.70, -0.12, 'n')),
         (0.72, (1.09, 0.02, 'r'), None),
         (1.24, (0.80, 0.06, 'n'), (0.90, 0.06, 'w')),
         (1.78, (1.07, 0.02, 'r'), (0.60, 0.02, 'n')),
         (2.32, (1.04, 0.05, 'r'), (1.00, 0.04, 'r'))]
    ribs = {}
    for i, (x, *two) in enumerate(R):
        # 船底的横肋：弯木头砍的，靠近镜头那头有个过水的缺口
        q = h.side(np.array(h.t_at(x, 0.0)), 0.0)
        yb, b = q[1] + 0.045, q[2]
        if i not in (0, 5):
            f = k.board([[x + rng.uniform(-0.02, 0.02), yb + 0.02, -b], [x, yb, -b * 0.3], [x + 0.01, yb - 0.004, b * 0.35], [x + rng.uniform(-0.02, 0.02), yb + 0.015, b]], [-1.0, 0, 0], (0.048, 0.056), 0.082, ends=(sawn(), sawn()), adze=0.003, wander=0.008, under=0.3, tol=0.011, cols=0, **old)
            k.feat(f, BITE, b, 0, -1, 0.05, 0, 0.034)
        for z, q in zip((-1, 1), two):
            if q is None: continue
            top, lean, how = q
            w = rng.uniform(0.040, 0.050)
            g = np.array([-0.04, 0.16, 0.36, 0.58, 0.80, 1.0]) * top
            t = np.array([h.t_at(x, float(np.clip(a, 0, 1))) for a in g])
            pts = np.array([h.side(np.array(tt), a, z) - h.out(np.array(tt), float(np.clip(a, 0, 1)), z) * 0.080 for tt, a in zip(t, g)])
            f = np.linspace(0, 1, 6)
            pts[:, 0] += lean * f ** 1.3 + rng.uniform(-0.03, 0.03) * np.sin(f * np.pi) + rng.uniform(-0.010, 0.010, 6)
            pts[:, 2] += z * 0.028 * np.sin(f * np.pi * 0.9) * top + rng.uniform(-0.008, 0.008, 6)
            e = snap(min(rng.uniform(0.18, 0.30), top * 0.34), 0.028, slu=rng.uniform(-0.9, 0.9)) if how == 'n' else worn(min(rng.uniform(0.09, 0.15), top * 0.3), 0.036, slu=rng.uniform(-0.6, 0.6)) if how == 'w' else rot(rng.uniform(0.05, 0.08), 0.030, bev=0.010, slu=rng.uniform(-0.7, 0.7))
            p = k.board(pts, [-1.0, 0, 0.14 * rng.uniform(-1, 1)], (np.array([1.22, 1.12, 1.04, 0.98, 0.90, 0.78]) * w, np.array([1.18, 1.15, 1.02, 1.0, 0.86, 0.80]) * w), np.array([0.094, 0.088, 0.080, 0.074, 0.066, 0.056]),
                        ends=(sawn(), e), adze=0.004, wander=0.010, cols=0, rag=0.005, tol=0.0085, tips=10, **{**old, 'tone': rng.uniform(0.82, 1.2)})
            ribs[(i, z)] = p
            # 船帮拆了，钉眼、断钉子还在；最上头给船舷让出来的一个缺口
            for s in np.arange(0.10, p['L'] - 0.10, 0.125):
                if rng.random() < 0.6:
                    a = rng.choice([-1, 1])
                    k.feat(p, HOLE, s, rng.uniform(-0.3, 0.3) * w, a, 0, 0.0065, 0)
                    k.feat(p, RUST, s, 0, a, 0.10, 0.010, 0.9)
            if how == 'r':
                k.feat(p, BITE, p['L'] - 0.13, 0, 1 if z < 0 else -1, 0.045, 0, 0.016)
            if top > 0.6 and rng.random() < 0.7:
                k.feat(p, SPLIT, p['L'] * 0.95, rng.uniform(-0.010, 0.010), 1, p['L'] * rng.uniform(0.35, 0.6), 0.005, 0.018)
    # ---- 还挂着的船帮 ----
    pl = dict(old, relief=0.0034, crack=1.7)
    def left(z, g0, g1, t0, t1, a, b, **kw):
        return h.strake(k, g0, g1, z, t0=t0, t1=t1, ends=(b, a) if z < 0 else (a, b), rag=kw.pop('rag', 0.012), tol=kw.pop('tol', 0.0065), **{**pl, **kw})
    A = left(-1, 0.0, lambda t: 0.20 + 0.015 * np.sin(t * 9), 0.03, 0.985, worn(0.12, 0.04), rot(0.05, 0.05), tol=0.010)
    B = left(-1, 0.215, 0.41, 0.315, 0.70, snap(0.34, 0.035), worn(0.20, 0.034), lift=0.006, tone=1.1, tol=0.0065)
    C_ = left(-1, 0.43, 0.66, 0.715, 0.995, snap(0.38, 0.038), sawn(), lift=0.004)
    D = left(-1, 0.67, 0.90, 0.785, 0.995, worn(0.26, 0.042), sawn(), lift=0.002, tone=0.9)
    left(1, 0.0, 0.23, 0.585, 0.99, snap(0.42, 0.036), sawn(), tone=0.95)
    left(1, 0.24, 0.45, 0.80, 0.99, worn(0.24, 0.036), sawn(), lift=0.012)
    k.feat(A, BITE, 2.1, 0, 1, 0.16, 0, 0.05); k.feat(A, BITE, 3.35, 0, 1, 0.10, 0, 0.035)
    for p in (A, B, C_, D):
        n = p['nodes']
        for x, *_ in R:
            if n['c'][:, 0].min() + 0.06 < x < n['c'][:, 0].max() - 0.04:
                s = float(np.interp(-x, -n['c'][:, 0], n['s']))
                for u in (-0.4, 0.4):
                    k.nail(p, s + rng.uniform(-0.012, 0.012), u * float(np.interp(s, n['s'], n['e1'])), side=-1, r=0.0075, up=0.003, run=rng.uniform(0.08, 0.2), rust=1.0)
    # 船头底下翘起来的三块底板：一头钉在封板上，一头钻进泥里
    for i, z in enumerate((-0.29, 0.0, 0.28)):
        t = np.linspace(h.t_at(1.25, 0.0), 0.996, 6); q = h.side(t, 0.0)
        w = np.interp(q[:, 0], [1.25, 2.72], [0.155, 0.142])
        k.board(np.stack([q[:, 0], q[:, 1] - 0.012 + 0.004 * (i == 1), np.full(6, z)], 1), [0, -1.0, 0], w, 0.036, ends=(sawn(), sawn()), rag=0.006, tol=0.010, cols=1, **pl)
    # ---- 船头封板：四块，最上头一块松了一头，斜挂着 ----
    lo, hi = h.side(1.0, 0.0), h.side(1.0, 1.0)
    for i in range(4):
        c0, c1 = lo + (hi - lo) * i / 4, lo + (hi - lo) * (i + 1) / 4
        m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
        up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0])
        m = m - face * 0.016; sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up)
        a, b = np.array([m[0], m[1], -m[2] - 0.02]), np.array([m[0], m[1], m[2] + 0.02])
        if i == 3:
            b = b + [0.05, -0.17, -0.03]; a = a + [0.03, 0.02, 0]
        q = k.board([a, b], face, half - 0.003, 0.040, ends=(sawn(slu=-sl), sawn(slu=-sl) if i != 2 else snap(0.12, 0.034)), rag=0.006, tol=0.0055, tips=14, **pl)
        for s in (0.05, q['L'] - 0.06):
            for u in (-0.05, 0.05):
                k.nail(q, s, u, r=0.008, up=0.003, run=0.14, rust=1.0)
    # ---- 船舷的大木头：从中间折了 ----
    t = np.array([0.992, 0.90, 0.80, 0.70, 0.60])
    p = np.array([h.side(np.array(x), 0.985, -1) + h.out(np.array(x), 0.98, -1) * 0.040 for x in t])
    W1 = k.log(p, [0.066, 0.070, 0.072, 0.070, 0.068], ends=(rot(0.05, 0.05), snap(0.42, 0.030)), cols=11, wander=0.009, crack=2.0, tol=0.0055, **{q: v for q, v in old.items() if q != 'crack'})
    e = p[-1]
    p = np.array([e + [0.16, -0.19, -0.02], e + [-0.55, -0.36, -0.03], e + [-1.25, -0.60, -0.02], e + [-2.05, -0.95, 0.02]])
    W2 = k.log(p, [0.066, 0.068, 0.064, 0.058], ends=(snap(0.34, 0.028), hid()), cols=11, wander=0.009, crack=2.0, tol=0.0055, **{q: v for q, v in old.items() if q != 'crack'})
    k.feat(W1, SPLIT, 1.5, 1.2, 0, 0.7, 0.007, 0.020); k.feat(W2, SPLIT, 0.5, 0.9, 0, 0.5, 0.007, 0.022)
    for w, s in ((W1, 0.42), (W1, 1.02), (W1, 1.6), (W2, 0.55), (W2, 1.2)):
        k.feat(w, HOLE, s, 1.5, 1, 0, 0.009, 0); k.feat(w, RUST, s, 1.5, 1, 0.06, 0.016, 1.0)
    # 近的这边：一条船帮板一头还钉在第八根肋上，另一头搭到泥里
    a, b = h.side(np.array(h.t_at(1.86, 0.55)), 0.60, 1), h.side(np.array(h.t_at(0.55, 0.0)), 0.0, 1)
    hang = k.board([a + [0.05, 0.02, 0.030], (a + b) / 2 + [0, -0.02, 0.10], b + [-0.10, -0.02, 0.24]], [0, 0.18, 1.0], 0.082, 0.034, ends=(worn(0.10, 0.03), snap(0.22, 0.034)), rag=0.012, tol=0.0065, tips=12, **pl)
    for u in (-0.03, 0.035):
        k.nail(hang, 0.13, u, r=0.0085, up=0.004, run=0.25, rust=1.0)
    # ==== 陷进泥里：往镜头这边歪，船头转过来 ====
    T = k.pose(yaw=YAW, pitch=1.5, roll=8.0, shift=(0.0, -0.085, 0.0))
    foot = []                                                        # 每根木头在哪儿钻出泥面
    for q in k.parts:
        c = q['nodes']['c']
        for a in np.flatnonzero((c[:-1, 1] < 0.0) != (c[1:, 1] < 0.0)):
            foot.append([c[a, 0], c[a, 2]])
    foot = np.array(foot)
    # 泥：低低平平一片，外沿让水舔成一级一级的
    c_, s_ = np.cos(np.radians(YAW)), np.sin(np.radians(YAW))
    wide, small = silt._noise(np.random.default_rng(371), 3.1, 2), silt._noise(np.random.default_rng(372), 1.1, 2)
    def far(x, z):
        a, b = x * c_ + z * s_, -x * s_ + z * c_
        i, j = np.abs(a - 0.05) / 3.95, np.abs(b - 0.25) / np.where(b > 0.25, 2.05, 1.50)      # 朝镜头这边宽，背后窄
        d = (i ** 2.6 + j ** 2.6) ** (1 / 2.6) - 0.47
        # 船头右前方伸出去一条泥舌头，左前方凹进来一个小湾
        d = d - 0.30 * np.exp(-((x - 2.55) / 0.85) ** 2 - ((z - 2.25) / 0.70) ** 2) + 0.34 * np.exp(-((x + 1.55) / 0.60) ** 2 - ((z - 1.55) / 0.55) ** 2)
        return np.clip(d + 0.085 * wide(x, z) + 0.035 * small(x, z), 0, 1.3)
    bank = silt.bank(37, lambda x, z: mud(x, z, foot), far)
    V_, f = silt.lay(bank, (-4.7, 4.7), (-3.2, 3.6), n=1250)
    k.sheet(V_, f, mat=0, dens=0.62, piece='_b', H=bank)
    # 船肚子里那洼水：平的一片，泥高出来的地方就是岸
    u = np.linspace(-2.45, 2.35, 13); w = np.linspace(-0.62, 0.86, 5)
    G = np.stack(np.meshgrid(u, w, indexing='ij'), -1).reshape(-1, 2)
    P = np.stack([G[:, 0] * c_ - G[:, 1] * s_, np.full(len(G), -0.012), G[:, 0] * s_ + G[:, 1] * c_], 1)
    q = lambda i, j: i * 5 + j
    f = [t for i in range(12) for j in range(4) for t in ((q(i, j), q(i, j + 1), q(i + 1, j)), (q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)))]
    k.sheet(P, f, mat=1, dens=0.30, piece='_b')
    # ---- 掉在泥上的板：一半陷进去 ----
    for a, b, hw, e, up in (([-1.30, 1.18], [0.28, 1.62], 0.085, (snap(0.22, 0.03), rot(0.05, 0.05)), 0.010), ([0.95, 2.05], [1.98, 1.74], 0.070, (worn(0.10, 0.04), snap(0.26, 0.034)), 0.012), ([-3.10, -0.20], [-2.28, 0.42], 0.080, (snap(0.18, 0.03), sawn()), 0.004)):
        a, b = np.array(a), np.array(b)
        xy = np.array([a + (b - a) * t for t in (0, 0.5, 1)])
        y = bank(xy[:, 0], xy[:, 1])
        y[1] = (y[0] + y[2]) / 2 * 0.5 + y[1] * 0.5
        q = k.board([[p[0], yy + up, p[1]] for p, yy in zip(xy, y)], [rng.uniform(-0.08, 0.08), 1, rng.uniform(0.05, 0.25)], hw, 0.034, ends=e, rag=0.014, piece='_b', under=0.2, tol=0.0065, tips=12, **pl)
        for s in np.arange(0.12, q['L'] - 0.1, 0.42):
            for v in (-0.045, 0.045):
                k.feat(q, HOLE, s, v, 1, 0, 0.007, 0); k.feat(q, RUST, s, v, 1, 0.03, 0.012, 0.9)
    # ---- 断了的苇子秆，三小丛，都往一边倒；还有几块碎板立着扎在泥里 ----
    for cx, cz, n in ((2.95, 2.35, 6), (-2.75, 0.75, 5), (0.35, 2.12, 4)):
        for i in range(n):
            x, z = cx + rng.normal(0, 0.13), cz + rng.normal(0, 0.10)
            hh, to = rng.uniform(0.10, 0.46), rng.uniform(0.15, 0.55)
            y0 = float(bank(x, z)) - 0.06
            top = np.array([x + hh * to, y0 + 0.06 + hh, z + rng.uniform(-0.3, 0.3) * hh])
            P = [[x, y0, z], [x + hh * to * 0.45, y0 + 0.06 + hh * 0.52, z], top]
            if i % 3 == 0 and hh > 0.2:                                   # 折了，上半截耷拉下来
                P = [[x, y0, z], [x + hh * to * 0.5, y0 + 0.06 + hh * 0.7, z], [x + hh * to * 0.62, y0 + 0.06 + hh * 0.74, z + 0.01], [x + hh * to * 0.62 + 0.17, y0 + 0.06 + hh * 0.38, z + 0.05]]
            k.log(P, [0.0080, 0.0072, 0.0064] if len(P) == 3 else [0.0080, 0.0072, 0.0072, 0.0062], ends=(hid(), snap(0.03, 0.005)), cols=4, wander=0.0, crack=0, relief=0.0006, soak=0.6, age=0.6, tol=0.012, piece='_b', tone=rng.uniform(0.8, 1.15), deep=0.2)
    for x, z, hh, lean, hw in ((2.42, 2.02, 0.16, 1.55, 0.036), (-1.95, 1.18, 0.13, -1.25, 0.032), (-3.15, -0.72, 0.19, 1.30, 0.040)):      # 斜着扎进去的，别立成一块牌子
        y0 = float(bank(x, z))
        k.board([[x - lean * 0.10, y0 - 0.10, z], [x + lean * hh, y0 + hh, z + rng.uniform(-0.06, 0.06)]], [-0.5 * np.sign(lean), 0.7, 0.6], hw, 0.028, ends=(hid(), snap(0.15, 0.022, bev=0.004)), rag=0.010, tips=10, piece='_b', **pl)
    k.water(0.0, scum=0.4, slime=0.9, wob=0.030, tide=0.10)
    k.water(-0.075, scum=0, slime=0, wob=0.0, tide=0.0, stain=0.0)
    up = T.R @ np.array([0, 1.0, 0])
    k.water(float(up @ T([0, 0.33, 0])), now=False, scum=0.45, slime=0.0, wob=0.020, normal=up)
    return k
