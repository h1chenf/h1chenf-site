"""翻过来修的船：搁在岸上，船头架在一条马凳上，船尾着地，整条往镜头这边歪，船底朝着人。
底上撬掉了一截烂板，还没换上，天光从肋骨当中漏过来；要换的新板子就搭在旁边。泡过水的那一截糊着一层干壳子，板缝上的桐油灰一道一道的。
y = 0 是地面。_a 船，_b 马凳，_c 新板子。"""
from hull import *

SIZE = 2048


def make():
    k = Kit('zc_boat_over', 71)
    k.floor, k.moss = 0.0, 0.45; k.thrift = 1.12
    rng = k.rng
    h = Hull([(-2.00, 0.125, 0.40), (-1.35, 0.015, 0.50), (0.0, 0.0, 0.53), (1.25, 0.014, 0.49), (1.95, 0.150, 0.33)],
             [(-2.42, 0.505, 0.46), (-1.35, 0.440, 0.63), (0.0, 0.420, 0.675), (1.25, 0.455, 0.61), (2.40, 0.600, 0.36)], thick=0.030)
    old = dict(oil=0.40, soak=0.9, crack=1.3, chip=0.009, relief=0.0024, tol=0.0032)
    # ---- 船帮：近镜头的一边（扣过来是那一边）三条，外头那根大木头 ----
    near = {}
    for z in (1, -1):
        g = [0.0, 0.33, 0.68, 1.0]
        for i in range(3):
            q = dict(old, tone=float(rng.uniform(0.88, 1.14)))
            if z < 0 and i == 1:
                near[i] = h.strake(k, g[i], g[i + 1], z, lift=0.003, flags=3, putty=0.75, rag=0.004, **q)
            else:
                near[(z, i)] = h.strake(k, g[i], g[i + 1], z, lift=0.0015 * i, flags=(1, 3, 2)[i], putty=0.75, **q)
        h.rail(k, z, r=0.046, past=(0.10, 0.10), ends=(sawn(bev=0.010), rot(0.015, 0.05, bev=0.010)), oil=0.25, crack=1.8, round=0.008, chip=0.013, tol=0.004)
    # ---- 船底四条长板，从近镜头那边数第二条，中间一截撬掉了 ----
    t = np.linspace(0, 1, 70)
    q = h.side(t, 0.0)
    cut = [-1.0, -0.53, -0.02, 0.47, 1.0]
    bottoms = []
    for i in range(4):
        a, b = cut[i], cut[i + 1]
        c, w = (a + b) / 2, (b - a) / 2
        for x0, x1, e in (((-9, 9, (None, None)),) if i != 1 else ((-9, -0.42, (None, sawn(slu=0.03, bev=0.003))), (0.93, 9, (snap(0.16, 0.030), None)))):
            m = (q[:, 0] > x0) & (q[:, 0] < x1)
            p = np.stack([q[m, 0], q[m, 1] + 0.016 - 0.004 * (i == 2), q[m, 2] * c], 1)
            bottoms.append(k.board(p, [0, -1.0, 0], (q[m, 2] * w - 0.0008,) * 2, 0.034, ends=e, flags=3, putty=0.85, piece='_a', tone=float((1.05, 0.9, 1.0, 1.12)[i]), **old))
    # 底上两条护底的木头，拖来拖去磨薄了
    for z, x0, x1 in ((-0.245, -1.55, 1.62), (0.26, -1.60, 1.10)):
        p = []
        for x in np.linspace(x0, x1, 12):
            y = float(h.side(np.array(h.t_at(x, 0.0)), 0.0)[1]); p.append([x, y - 0.018 + 0.016, z * (1 - 0.10 * abs(x) / 2)])
        r = k.board(p, [0, -1.0, 0], 0.029, 0.036, ends=(axe(0.35), rot(0.04, 0.03, bev=0.008) if z < 0 else snap(0.20, 0.016)), tone=1.15, crack=1.6, chip=0.012, round=0.007, oil=0.05, tol=0.004)
        for s in np.arange(0.16, r['L'] - 0.1, 0.40):
            k.nail(r, s + rng.uniform(-0.04, 0.04), rng.uniform(-0.008, 0.008), r=0.0065, up=0.002, run=0.06, rust=1.0)
        k.feat(r, WORN, r['L'] * 0.5, 0, 1, r['L'] * 0.30, 0.022, 0.004)
    # ---- 头尾的封板 ----
    for end_, tt, n in ((1, 1.0, 3), (-1, 0.0, 2)):
        lo, hi = h.side(tt, 0.0), h.side(tt, 1.0)
        for i in range(n):
            c0, c1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
            up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_
            m = m - face * 0.012; sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up)
            s_ = k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.030, ends=(sawn(slu=-sl), sawn(slu=-sl)), flags=3, putty=0.6, **old)
            for s in (0.035, s_['L'] - 0.035):
                k.nail(s_, s, 0.0, r=0.006, run=0.08, rust=0.9)
    # ---- 里头：肋和隔舱板，从撬开的口子里看得见 ----
    X = (-1.62, -1.05, -0.45, 0.20, 0.88, 1.45)
    for i, x in enumerate(X):
        y0 = float(h.side(np.array(h.t_at(x, 0.0)), 0.0)[1]) + 0.004
        if i in (1, 4):
            for y, hw in ((0.12, 0.095), (0.30, 0.080)):
                h.cross(k, x, y + y0, hw, 0.028, [-1.0, 0, 0], dens=0.6, **old)
        else:
            h.cross(k, x, 0.052 + y0, 0.030, 0.055, [-1.0, 0, 0], dens=0.8, adze=0.0015, **old)
            for z in (1, -1):
                g = (0.02, 0.5, 0.94)
                p = np.array([h.side(np.array(h.t_at(x, a)), a, z) - h.out(np.array(h.t_at(x, a)), a, z) * 0.050 for a in g])
                k.board(p + [0, 0.02, 0], [-1.0, 0, 0], 0.023, 0.044, ends=(sawn(), sawn()), dens=0.6, **old)
    # ---- 钉眼 ----
    for p in bottoms:
        n = p['nodes']
        seam_plugs(k, p, (n['s'], -n['e0'] + 0.030), start=0.12, step=0.17, full=0.62, rust=0.8)
        for x in X:
            if n['c'][:, 0].min() + 0.05 < x < n['c'][:, 0].max() - 0.05:
                o = np.argsort(n['c'][:, 0]); s = float(np.interp(x, n['c'][o, 0], n['s'][o]))
                for u in (-0.45, 0.45):
                    k.nail(p, s + rng.uniform(-0.01, 0.01), u * float(np.interp(s, n['s'], n['e1'])), r=0.006, up=0.0015, run=rng.uniform(0.08, 0.2), rust=1.0)
    # 底上补过：一块方补板，四边抹灰；一道裂口拿锔子拉着
    b = bottoms[-1]
    pt = k.board([[-1.20, -0.008, 0.375], [-0.72, -0.012, 0.392]], [0, -1.0, 0], 0.092, 0.018, ends=(sawn(slu=0.06, bev=0.004), sawn(slu=-0.10, bev=0.004)), oil=0.08, tone=1.28, crack=0.9, chip=0.007, soak=0.4, round=0.004)
    for s in np.linspace(0.025, pt['L'] - 0.025, 6):
        for u in (-0.076, 0.076):
            k.nail(pt, s + rng.uniform(-0.006, 0.006), u, r=0.0055, run=0.06, rust=0.9)
    c = bottoms[3]
    k.feat(c, SPLIT, 2.75, 0.02, 0, 0.40, 0.0042, 0.013)
    for ds, tr, ln in ((-0.17, 84, 0.085), (0.12, 95, 0.095)):
        staple(k, c, 2.75 + ds, 0.02, ln, tr, run=0.13)
    # ==== 翻过来：船底朝镜头歪，船头架高 ====
    T = k.pose(yaw=-6, pitch=8.5, roll=180 + 33, shift=(0.0, 0.0, 0.0))
    low = min(float((q_['nodes']['c'][:, 1] - q_['nodes']['hb']).min()) for q_ in k.parts)
    T2 = k.pose(shift=(0.0, -low - 0.050, 0.0))
    up = T.R @ np.array([0, 1.0, 0])
    k.water(float(up @ T2(T([0, 0.150, 0]))), now=False, scum=0.8, slime=0.0, wob=0.012, normal=up, tide=0.0)
    hull_n = len(k.parts)
    # ---- 马凳：一根粗横木，四条腿撇着，有一条陷下去了 ----
    at = T2(T(h.side(np.array(h.t_at(1.42)), 1.0, 1)))                # 船头近镜头那边的船舷落在哪儿
    far = T2(T(h.side(np.array(h.t_at(1.42)), 1.0, -1)))
    a, b = min(at, far, key=lambda p: p[1]), max(at, far, key=lambda p: p[1])
    y0 = a[1] - 0.105
    x = a[0]
    beam = k.log([[x + 0.05, y0 - 0.012, 0.62], [x + 0.02, y0 + 0.004, 0.0], [x - 0.02, y0 + 0.018, -0.66]], [0.078, 0.072, 0.066], ends=(sawn(bev=0.008), sawn(bev=0.006)), cols=12, piece='_b', wander=0.007, crack=1.7, oil=0.05, tol=0.005, cap=(1.6, 0.6))
    for z, sx in ((0.42, 1), (0.40, -1), (-0.44, 1), (-0.46, -1)):
        c = np.array([x + 0.02, y0, z])
        foot = np.array([x + 0.02 + sx * 0.24, -0.10, z + np.sign(z) * 0.13])
        k.log([c + [sx * -0.012, 0.055, 0], (c + foot) / 2 + rng.uniform(-0.008, 0.008, 3), foot], [0.027, 0.031, 0.029], ends=(sawn(bev=0.003), hid()), cols=8, piece='_b', wander=0.005, crack=1.4, oil=0.05, tol=0.004, adze=0.002)
    k.feat(beam, WORN, 0.40, 1.4, 1, 0.10, 0.9, 0.006)
    # ---- 要换上去的新板子：靠在船尾那头，一头着地，白一点，锯口是新的 ----
    c = T2(T(h.side(np.array(h.t_at(-1.22, 0.0)), 0.0, -1)))          # 船底和船帮的折角，板子就靠在这条棱上
    foot = np.array([-3.02, 0.012, c[2] + 0.42])
    d = unit(c - foot); f_ = unit(np.array([-0.30, 1, 0.55]) - d * (np.array([-0.30, 1, 0.55]) @ d))
    c = c + f_ * 0.024; d = unit(c - foot)
    p = k.board([foot, (foot + c) / 2 + [0, -0.012, 0], c + d * 0.26], f_, 0.118, 0.032, ends=(sawn(bev=0.003), sawn(bev=0.003, slu=0.04)), piece='_c', tone=1.50, oil=0.0, soak=0.35, crack=0.6, chip=0.005, relief=0.0014, round=0.003, tol=0.004)
    k.feat(p, KNOT, 0.62, 0.035, 1, 0, 0.017, 0); k.feat(p, KNOT, 1.55, -0.05, 1, 0, 0.012, 0); k.feat(p, SPLIT, p['L'], 0.02, 0, 0.22, 0.003, 0.010)
    return k
