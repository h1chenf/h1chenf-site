"""侧躺在泥里的船：一条五米半的小货船，退水的时候翻倒了，敞着的肚子朝镜头；船头扎进泥里，船尾翘着，底下让水掏出一个坑。
看得见里头一道道肋骨、两道隔舱板；船底掉了一块半，天从那儿漏进来。下头那边船帮叫泥埋住了，泥淤进肚子里，汪着一洼水。
上头那边船舷断了一截，两根肋的头露在外头。掉下来的坐板、铺板躺在前头的泥上。船头朝左。y = 0 是泥面。_a 船，_b 泥、水和掉下来的板。"""
from rig import *
from hull import *
import silt

SIZE = 2048
ROLL, YAW, PITCH, SHIFT = 74.0, 9.0, 12.0, (0.0, 0.315, -0.36)


def mud(x, z, foot=None):
    x, z = np.asarray(x, float), np.asarray(z, float)
    inn = np.exp(-((x + 0.75) / 1.75) ** 6) * np.clip(np.clip((z + 0.45) / 0.20, 0, 1) * np.clip((0.40 - z) / 0.42, 0, 1), 0, 1)      # 肚子里淤的
    y = 0.040 + 0.165 * inn * (1 + 0.25 * np.sin(x * 2.1 + 0.6)) + 0.050 * np.exp(-((z - 0.50) / 0.16) ** 2) * np.exp(-(x / 2.6) ** 8) * (1 + 0.6 * np.sin(x * 3.1))
    y = y + 0.012 * np.sin(x * 2.7 + z * 3.3) * np.cos(z * 2.9 - x) + 0.008 * np.sin(x * 7.3 - z * 5.1) * np.sin(z * 8.3 + x * 2.2)
    y = y - 0.155 * np.exp(-np.abs((x - 2.05) / 0.85) ** 2.6 - np.abs((z - 0.45) / 0.62) ** 2.6)                      # 船尾底下掏出来的水坑
    if foot is not None and len(foot):
        y = y + 0.020 * np.exp(-((x[..., None] - foot[:, 0]) ** 2 + (z[..., None] - foot[:, 1]) ** 2) / 0.10 ** 2).max(-1)
    return y


def make():
    k = Kit('zc_hulk_lying', 293)
    k.floor, k.moss = 0.0, 0.8
    rng = k.rng
    h = Hull([(-2.20, 0.150, 0.22), (-1.35, 0.020, 0.42), (0.0, 0.0, 0.52), (1.35, 0.015, 0.50), (2.30, 0.110, 0.40)],
             [(-2.80, 0.760, 0.27), (-1.50, 0.630, 0.60), (0.0, 0.590, 0.76), (1.45, 0.620, 0.71), (2.72, 0.730, 0.52)], thick=0.030, belly=0.030)
    old = dict(oil=0.22, soak=1.0, crack=1.6, chip=0.012, relief=0.0030, tol=0.0085, tips=12)
    worn = lambda d, b, **q: snap(d, b, bev=0.006, **q)
    G = [0.0, 0.26, 0.52, 0.77, 1.0]
    def st(z, i, t0=0.0, t1=1.0, a=None, b=None, **kw):
        return h.strake(k, G[i], G[i + 1] - 0.005, z, t0=t0, t1=t1, ends=(b, a) if z < 0 else (a, b), rag=kw.pop('rag', 0.009), **{**old, **kw})
    # ---- 上头那边（-z）：最上一条断了一截，第三条少了半条 ----
    U = [st(-1, 0, tone=0.95), st(-1, 1, tone=1.08), st(-1, 2, t1=0.40, b=snap(0.30, 0.034)), st(-1, 2, t0=0.63, a=worn(0.26, 0.036), tone=1.1), st(-1, 3, t1=0.53, b=worn(0.30, 0.034)), st(-1, 3, t0=0.74, a=snap(0.30, 0.036))]
    k.feat(U[1], BITE, 2.6, 0, 1, 0.24, 0, 0.050)
    # ---- 下头那边（+z）：半埋着 ----
    for i in range(4): st(1, i, dens=0.7, **(dict(tol=0.012)))
    # ---- 船底五块：第二块没了一大截，第四块从中间折断往里塌 ----
    def bot(i, t0, t1, a, b, dy=0.0, **kw):
        t = np.linspace(t0, t1, 24); q = h.side(t, 0.0); lo, hi = -1 + i * 0.4, -1 + (i + 1) * 0.4
        c = np.stack([q[:, 0], q[:, 1] + 0.015 + dy * np.clip((t - t0) / (t1 - t0), 0, 1) ** 2, q[:, 2] * (lo + hi) / 2], 1)
        w = q[:, 2] * 0.2 - 0.003
        return k.board(c, [0, 1, 0], (w, w), 0.032, ends=(a, b), cols=1, rag=kw.pop('rag', 0.010), **{**old, **kw})
    B = [bot(0, 0.0, 1.0, None, None), bot(1, 0.0, 0.235, None, snap(0.28, 0.034)), bot(1, 0.60, 1.0, worn(0.22, 0.036), None, tone=1.12), bot(2, 0.0, 1.0, None, None, tone=0.92), bot(3, 0.0, 0.46, None, snap(0.32, 0.036)), bot(3, 0.54, 1.0, worn(0.26, 0.034), None, tone=1.05), bot(4, 0.0, 1.0, None, None)]
    k.feat(B[3], SPLIT, 2.4, 0.01, 0, 0.9, 0.006, 0.020)
    # ---- 头尾封板 ----
    for t, n, sg in ((0.0, 3, -1), (1.0, 3, 1)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(n):
            if t == 1.0 and i == 1: continue
            c0, c1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
            up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * sg
            m = m - face * 0.014; sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up); w = m[2] + 0.016
            k.board([[m[0], m[1], -w], [m[0], m[1], w]], face, half - 0.003, 0.034, ends=(sawn(slu=-sl), sawn(slu=-sl)), **old)
    # ---- 肋：一根横的躺在船底，两根弯的顶着船帮。有长有断 ----
    R = [(-1.62, 1.03, 1.0), (-1.06, 0.98, 1.0), (-0.16, 1.10, 1.0), (0.33, 0.62, 1.0), (0.82, 1.07, 1.0), (1.72, 0.96, 1.0)]
    for i, (x, tu, tl) in enumerate(R):
        yb = float(h.side(np.array(h.t_at(x, 0.0)), 0.0)[1])
        bw = float(h.side(np.array(h.t_at(x, 0.0)), 0.0)[2])
        f = k.board([[x, yb + 0.052, -bw + 0.01], [x + rng.uniform(-0.015, 0.015), yb + 0.056, 0], [x, yb + 0.052, bw - 0.01]], [0, 0, 0] + np.array([1.0, 0, 0]), 0.026, 0.060, ends=(sawn(), sawn()), adze=0.003, wander=0.007, cols=0, **old)
        for zc in (-0.26, 0.24): k.feat(f, BITE, bw + zc, 0, -1 if f['nodes']['a'][0][1] > 0 else 1, 0.035, 0, 0.022)                 # 过水的豁口
        for z, top in ((-1, tu), (1, tl)):
            gs = np.array([0.03, 0.30, 0.62, 1.0]) * top
            q = np.array([h.side(np.array(h.t_at(x, min(g, 1.0))), g, z) - h.out(np.array(h.t_at(x, min(g, 1.0))), min(g, 1.0), z) * 0.050 for g in gs])
            q[:, 0] += 0.060 if i % 2 else -0.060
            q[:, 0] += rng.uniform(-0.012, 0.012, 4)
            e = snap(0.13, 0.026) if (z < 0 and top < 0.9) else rot(0.03, 0.03, bev=0.008)
            p = k.board(q, [1.0, 0, 0], (0.030, 0.030), np.array([0.064, 0.060, 0.056, 0.048]), ends=(sawn(), e), adze=0.003, wander=0.008, cols=0, **old)
            if z < 0:
                for s in np.arange(0.10, p['L'] - 0.05, 0.16):
                    k.feat(p, RUST, s, 0, 1, 0.07, 0.011, 0.8)
    # ---- 隔舱板：前头那道剩两块，后头那道整的，掉了最上一块 ----
    for x, rows in ((-1.34, ((0.115, 0.085), (0.285, 0.080))), (1.28, ((0.110, 0.085), (0.280, 0.082), (0.445, 0.078)))):
        for j, (y, hw) in enumerate(rows):
            kw = {}
            if x < 0 and j == 1: kw = dict(ends=(sawn(), snap(0.26, 0.034)))
            h.cross(k, x, y + 0.02, hw, 0.028, [1.0, 0, 0], rag=0.008, **kw, **old)
    # ---- 船头的小铺板 ----
    dk = h.deck(k, -2.74, -1.62, 6, thick=0.028, up=0.012, skip=(3,), jig=0.005, rag=0.006, cols=1, **{**old, 'oil': 0.05})
    for p in dk:
        if p:
            for s in (0.045, p['L'] - 0.045):
                for u in (-0.035, 0.04): k.nail(p, s, u, r=0.0062, up=0.002, run=0.08, rust=1.0)
    # 坐板一根还卡在上头，一头掉下来
    k.board([[0.56, 0.36, -0.66], [0.52, 0.34, 0.0], [0.42, 0.20, 0.56]], [0.12, 1.0, 0.2], 0.080, 0.032, ends=(sawn(slu=0.05), worn(0.10, 0.03)), rag=0.008, **old)
    # ---- 船舷护木：上头这根断成两截，后半截只剩一头钉着，翘出来 ----
    r1 = h.rail(k, -1, t0=0.0, t1=0.50, r=0.046, flat=0.012, drop=0.030, past=(0.10, 0.0), ends=(worn(0.24, 0.026), rot(0.03, 0.04)), **old)
    p0 = h.side(np.array(0.985), 1.0, -1) + h.out(np.array(0.985), 1.0, -1) * 0.014 + [0, -0.030, 0]
    p1 = h.side(np.array(0.80), 1.0, -1) + h.out(np.array(0.80), 1.0, -1) * 0.030 + [0, -0.020, 0]
    k.half([p1 + [-0.62, 0.020, -0.135], p1, p0, p0 + (p0 - p1) * 0.12], -h.out(np.array(0.9), 1.0, -1), 0.046, 0.012, ends=(snap(0.26, 0.026), sawn()), **old)
    h.rail(k, 1, t0=0.0, t1=1.0, r=0.046, flat=0.012, drop=0.030, dens=0.5, **{**old, 'tol': 0.012})
    # ---- 钉眼、锈、锔子 ----
    for p in U + B:
        n = p['nodes']
        seam_plugs(k, p, (n['s'], -n['e0'] + 0.030), start=0.12, full=0.25, rust=1.0, step=0.20, side=-1 if p in U else 1)
    staple(k, B[3], 1.75, 0.01, 0.12, 82); staple(k, B[3], 2.05, 0.01, 0.12, 97)
    # ==== 翻倒：肚子朝镜头 ====
    T = k.pose(yaw=YAW, pitch=PITCH, roll=ROLL, shift=SHIFT)
    n_hull = len(k.parts)
    foot = []
    for q in k.parts:
        c = q['nodes']['c']
        for a in np.flatnonzero((c[:-1, 1] < 0.02) != (c[1:, 1] < 0.02)): foot.append([c[a, 0], c[a, 2]])
    foot = np.array(foot)
    # ---- 泥：肚子里淤起来，外头平平一片，外沿一道一道的 ----
    wide, small = silt._noise(np.random.default_rng(2931), 2.7, 2), silt._noise(np.random.default_rng(2932), 0.95, 2)
    def far(x, z):
        i, j = np.abs(x) / 4.05, np.abs(z - 0.30) / np.where(z > 0.30, 1.95, 1.35)
        d = (i ** 2.4 + j ** 2.4) ** (1 / 2.4) - 0.50
        d = d - 0.26 * np.exp(-((x + 2.35) / 0.75) ** 2 - ((z - 1.35) / 0.55) ** 2) + 0.34 * np.exp(-((x - 1.85) / 0.55) ** 2 - ((z - 1.60) / 0.55) ** 2)      # 左前伸出去一块，右边凹进来一个小湾，通着船尾底下的水坑
        return np.clip(d + 0.075 * wide(x, z) + 0.032 * small(x, z), 0, 1.3)
    bank = silt.bank(293, lambda x, z: mud(x, z, foot), far)
    V_, f = silt.lay(bank, (-4.2, 4.2), (-2.0, 2.6), n=1100)
    k.sheet(V_, f, mat=0, dens=0.60, piece='_b', H=bank)
    # ---- 掉在前头的板 ----
    for a, b, hw, e, up in (([-1.75, 0.92], [-0.42, 1.12], 0.078, (sawn(), snap(0.24, 0.034)), 0.012), ([0.55, 1.18], [1.52, 0.86], 0.070, (worn(0.12, 0.034), rot(0.04, 0.05)), 0.014), ([-2.95, 1.35], [-2.25, 1.62], 0.062, (snap(0.16, 0.03), sawn()), 0.010)):
        a, b = np.array(a), np.array(b)
        xy = np.array([a + (b - a) * t for t in (0, 0.5, 1)]); y = bank(xy[:, 0], xy[:, 1])
        y[1] = (y[0] + y[2]) / 2 * 0.6 + y[1] * 0.4
        q = k.board([[p[0], yy + up, p[1]] for p, yy in zip(xy, y)], [rng.uniform(-0.08, 0.08), 1, rng.uniform(0.05, 0.25)], hw, 0.030, ends=e, piece='_b', under=0.2, rag=0.012, **old)
        for s in np.arange(0.10, q['L'] - 0.08, 0.40):
            for v in (-0.04, 0.04): k.feat(q, HOLE, s, v, 1, 0, 0.0065, 0); k.feat(q, RUST, s, v, 1, 0.03, 0.012, 0.9)
    # 船尾封板掉下来的那块：一头泡在坑里，一头斜搭在下头的船舷上
    e = T(h.side(np.array(0.93), 1.0, 1)); d = unit(np.array([-0.62, 0.52, -0.40]))
    top = e + np.array([0.0, 0.052, 0.030])
    q = k.board([top - d * ((top[1] + 0.16) / d[1]), top, top + d * 0.34], unit(np.array([0.35, 0.75, 0.62])), 0.088, 0.032, ends=(rot(0.04, 0.05), sawn()), piece='_b', rag=0.010, **old)
    for s in (q['L'] - 0.05, 0.10):
        for v in (-0.045, 0.045): k.feat(q, HOLE, s, v, 1, 0, 0.0065, 0); k.feat(q, RUST, s, v, 1, 0.04, 0.012, 0.9)
    # 船头拴过的绳子，断了，顺着泥躺着
    s0 = T([-2.55, 0.74, -0.10])
    m = lambda x, z: float(bank(x, z)) + 0.012
    k.rope([s0, s0 + [-0.05, -0.10, 0.07], [s0[0] - 0.10, 0.30, s0[2] + 0.16], [-3.02, m(-3.02, 0.55) - 0.02, 0.55], [-2.70, m(-2.7, 0.84) - 0.02, 0.84], [-2.22, m(-2.22, 0.95), 0.95], [-1.98, m(-1.98, 1.14), 1.14]], 0.0105, cols=5, piece='_b', tol=0.005)
    # 船头那边长着几根苇子，断的
    for cx, cz, n in ((-2.72, 0.42, 6), (3.18, 0.12, 5)):
        for i in range(n):
            x, z = cx + rng.normal(0, 0.10), cz + rng.normal(0, 0.09); hh, to = rng.uniform(0.14, 0.62), rng.uniform(0.10, 0.45); y0 = m(x, z) - 0.06
            P = [[x, y0, z], [x + hh * to * 0.45, y0 + 0.06 + hh * 0.52, z], [x + hh * to, y0 + 0.06 + hh, z + rng.uniform(-0.2, 0.2) * hh]]
            if i % 3 == 0 and hh > 0.25: P = [[x, y0, z], [x + hh * to * 0.5, y0 + 0.06 + hh * 0.7, z], [x + hh * to * 0.62, y0 + 0.06 + hh * 0.74, z + 0.01], [x + hh * to * 0.62 + 0.20, y0 + 0.06 + hh * 0.36, z + 0.06]]
            k.log(P, [0.0080, 0.0072, 0.0064] if len(P) == 3 else [0.0080, 0.0072, 0.0072, 0.0062], ends=(hid(), snap(0.03, 0.005)), cols=4, wander=0.0, crack=0, relief=0.0006, soak=0.6, age=0.6, tol=0.012, piece='_b', tone=rng.uniform(0.8, 1.15), deep=0.2)
    k.water(0.0, scum=0.4, slime=0.9, wob=0.030, tide=0.08, stain=0.45)
    k.water(-0.075, scum=0, slime=0, wob=0.0, tide=0.0, stain=0.0)
    return k
