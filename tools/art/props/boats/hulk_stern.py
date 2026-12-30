"""竖起来的船尾：一条载货的大船，头扎进水底，尾巴撅在外头一米半高，甲板斜得站不住人。
铺板有三块顺着坡滑下去，堆在舱口；近镜头的船帮裂开一条，看得见里头的肋；尾封板掉了一块，成了个黑洞；舵还挂着，歪出去半边，舵叶缺了一角。
船尾朝左前方。y = 0 是水面。_a 船身，_b 舵和绳子。"""
from rig import *
from hull import *

SIZE = 2048


def make():
    k = Kit('zc_hulk_stern', 277)
    k.floor, k.moss, k.deep = 0.0, 0.8, -0.45
    rng = k.rng
    h = Hull([(-1.72, 0.30, 0.46), (-0.90, 0.07, 0.66), (0.20, 0.0, 0.76), (2.10, 0.0, 0.80)],
             [(-2.02, 1.12, 0.66), (-1.00, 0.97, 0.93), (0.20, 0.90, 1.05), (2.10, 0.88, 1.09)], thick=0.036, belly=0.055)
    old = dict(oil=0.28, soak=1.0, crack=1.6, chip=0.012, relief=0.0030, tol=0.0085, tips=12)
    worn = lambda d, b, **q: snap(d, b, bev=0.006, **q)
    G = [0.0, 0.21, 0.42, 0.62, 0.81, 1.0]
    def st(z, i, t0=0.0, t1=1.0, a=None, b=None, **kw):
        return h.strake(k, G[i], G[i + 1] - 0.004, z, t0=t0, t1=t1, ends=(b, a) if z < 0 else (a, b), rag=kw.pop('rag', 0.008), **{**old, **kw})
    # ---- 近的这边：五条，第四条从中间断开、下半截往外撇，第二条少了一段 ----
    S = {}
    S[0] = st(1, 0, flags=1, tone=0.92)
    S[1] = st(1, 1, t1=0.30, b=snap(0.26, 0.032), flags=3); S[2] = st(1, 1, t0=0.44, a=worn(0.24, 0.036), flags=3)
    S[3] = st(1, 2, flags=3, tone=1.08, lift=0.003)
    S[4] = st(1, 3, t1=0.36, b=worn(0.30, 0.034), flags=3, tone=0.95)
    S[5] = st(1, 3, t0=0.33, a=snap(0.34, 0.034), lift=lambda t: 0.004 + 0.16 * max(0.0, (0.62 - t) / 0.29) ** 1.6 if t < 0.62 else 0.004, tone=1.12)
    S[6] = st(1, 4, flags=2, tone=1.0, lift=0.002)
    k.feat(S[6], BITE, 1.15, 0, 1, 0.22, 0, 0.040); k.feat(S[3], SPLIT, 1.2, 0.01, 0, 0.7, 0.005, 0.018)
    # ---- 远的那边：看得见的只有上半截里子 ----
    for i, t0, t1, a, b in ((0, 0, 1, None, None), (1, 0, 1, None, None), (2, 0, 0.52, None, worn(0.22, 0.034)), (2, 0.68, 1, snap(0.26, 0.032), None), (3, 0, 1, None, None), (4, 0, 0.60, None, snap(0.30, 0.034))):
        st(-1, i, t0=t0, t1=t1, a=a, b=b, dens=0.8, tol=0.012)
    # ---- 船底 ----
    for i in range(3):
        t = np.linspace(0, 1, 30); q = h.side(t, 0.0); a, b = -1 + i * 2 / 3, -1 + (i + 1) * 2 / 3
        k.board(np.stack([q[:, 0], q[:, 1] + 0.016, q[:, 2] * (a + b) / 2], 1), [0, -1, 0], (q[:, 2] / 3 + 0.002, q[:, 2] / 3 + 0.002), 0.036, dens=0.6, deep=0.2, cols=1, **{**old, 'tol': 0.016})
    # ---- 尾封板：横着四块，第二块没了 ----
    lo, hi = h.side(0.0, 0.0), h.side(0.0, 1.0)
    for i in range(4):
        if i == 2: continue
        c0, c1 = lo + (hi - lo) * i / 4, lo + (hi - lo) * (i + 1) / 4
        m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
        up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([-up[1], up[0], 0])
        m = m - face * 0.018; sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up)
        w = m[2] + 0.018
        e = (sawn(slu=-sl), sawn(slu=-sl))
        q = k.board([[m[0], m[1], -w], [m[0], m[1], w]], face, half - 0.004, 0.042, ends=e, **old)
        for s in (0.05, q['L'] / 2, q['L'] - 0.05):
            for u in (-0.05, 0.05): k.nail(q, s + rng.uniform(-0.01, 0.01), u, r=0.0080, up=0.003, run=0.16, rust=1.0)
    # 掉了的那块还剩个茬，钉在远的那头
    c0, c1 = lo + (hi - lo) * 0.5, lo + (hi - lo) * 0.75
    m = (c0 + c1) / 2; up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([-up[1], up[0], 0]); m = m - face * 0.018
    k.board([[m[0], m[1], -m[2] - 0.018], [m[0] - 0.01, m[1] - 0.01, -m[2] + 0.34]], face, np.linalg.norm((c1 - c0)[:2]) / 2 - 0.004, 0.042, ends=(sawn(), snap(0.20, 0.034)), **old)
    # ---- 肋和隔舱 ----
    for i, x in enumerate((-1.15, -0.42, 0.30, 0.95)):
        h.cross(k, x, float(h.side(np.array(h.t_at(x, 0.0)), 0.0)[1]) + 0.045, 0.040, 0.070, [-1.0, 0, 0], dens=0.6, deep=0.2, cols=0, **{**old, 'tol': 0.014})
        for z in (1, -1):
            gs = np.array([0.02, 0.35, 0.70, 0.985])
            q = np.array([h.side(np.array(h.t_at(x, g)), g, z) - h.out(np.array(h.t_at(x, g)), g, z) * 0.062 for g in gs])
            k.board(q, [-1.0, 0, 0], (0.036, 0.036), 0.070, ends=(sawn(), rot(0.02, 0.03, bev=0.008)), adze=0.003, wander=0.006, cols=0, **{**old, 'tol': 0.006})
    for y, hw in ((0.17, 0.095), (0.37, 0.095), (0.57, 0.095), (0.755, 0.082)):                  # 舱口那道隔舱板，最上头一块掉了一半
        e = None if y != 0.755 else (sawn(), snap(0.24, 0.034))
        q = h.cross(k, -0.40, y, hw, 0.030, [1.0, 0, 0], **({} if e is None else dict(ends=e)), **old)
    # ---- 尾甲板：横着铺，掉了两块；三块滑下去堆在舱口 ----
    dk = h.deck(k, -2.00, -0.44, 9, thick=0.034, up=0.016, skip=(3, 6), jig=0.006, rag=0.006, cols=1, **{**old, 'oil': 0.05})
    for p in dk:
        if p:
            for s in (0.05, p['L'] * 0.5 + rng.uniform(-0.05, 0.05), p['L'] - 0.05):
                for u in (-0.045, 0.045): k.nail(p, s, u + rng.uniform(-0.01, 0.01), r=0.0072, up=0.002, run=0.10, rust=1.0)
    d1 = [p for p in dk if p][1]; k.feat(d1, BITE, d1['L'] - 0.20, 0, 1, 0.14, 0, 0.055)
    yd = lambda x: float(h.side(np.array(h.t_at(x)), 1.0)[1])
    # 舱口：两边顺着的围板，当中横一根挡
    for z, e in ((0.60, (sawn(), hid())), (-0.60, (sawn(), hid()))):
        k.board([[-0.50, yd(-0.5) + 0.085, z], [0.5, yd(0.5) + 0.085, z * 1.02], [2.05, yd(2.05) + 0.085, z * 1.04]], [0, 0, np.sign(z)], 0.098, 0.036, ends=e, rag=0.010, **{**old, 'tol': 0.012})
    k.board([[-0.47, yd(-0.47) + 0.080, -0.72], [-0.47, yd(-0.47) + 0.072, 0.74]], [-1.0, 0.0, 0], 0.092, 0.042, ends=(axe(0.4), axe(0.4)), rag=0.008, **old)
    # 舱口两边走人的窄甲板
    for z, t1 in ((1, 1.95), (-1, 2.05)):
        xs = np.linspace(-0.42, t1, 5)
        for a, b in ((0.63, 0.80), (0.805, 0.985)):
            q = [[x, yd(x) + 0.004, z * (0.0 + (a + b) / 2 * float(h.side(np.array(h.t_at(x)), 1.0)[2]))] for x in xs]
            if z > 0 and b > 0.9: q = q[1:]
            k.board(q, [0, 1, 0], 0.082, 0.030, ends=(worn(0.12, 0.03) if z > 0 and b > 0.9 else sawn(), hid()), rag=0.010, **{**old, 'oil': 0.05, 'tol': 0.012})
    Y = lambda x, up: yd(x) + up
    for a, b, up, hw, e, tl in (([-0.62, -0.66], [-0.52, 0.80], 0.052, 0.082, (sawn(), sawn()), 0.05), ([-0.86, -0.30], [-0.44, 0.98], 0.092, 0.078, (sawn(), snap(0.20, 0.032)), -0.10), ([-0.30, -0.52], [0.32, 0.46], 0.215, 0.080, (rot(0.03, 0.05), sawn()), 0.02)):
        a, b = np.array(a), np.array(b)
        q = k.board([[a[0], Y(a[0], up + tl * 0.4), a[1]], [(a[0] + b[0]) / 2, Y((a[0] + b[0]) / 2, up) - 0.004, (a[1] + b[1]) / 2], [b[0], Y(b[0], up - tl * 0.4), b[1]]], [rng.uniform(-0.10, 0.05), 1, rng.uniform(-0.08, 0.08)], hw, 0.034, ends=e, rag=0.010, **{**old, 'oil': 0.05, 'tone': rng.uniform(1.0, 1.2)})
        for s in (0.06, q['L'] - 0.08):
            for u in (-0.04, 0.045): k.feat(q, HOLE, s, u, 1, 0, 0.007, 0); k.feat(q, RUST, s, u, 1, 0.05, 0.013, 1.0)
    # ---- 船舷外头的护木，近的这根烂断了一截；甲板上两根横梁，头从两边伸出去 ----
    r1 = h.rail(k, 1, t0=0.0, t1=0.44, r=0.058, flat=0.016, drop=0.050, past=(0.12, 0.0), ends=(rot(0.03, 0.04), worn(0.26, 0.030)), **old)
    r2 = h.rail(k, 1, t0=0.62, t1=1.0, r=0.058, flat=0.016, drop=0.050, ends=(worn(0.18, 0.030), sawn()), **old)
    h.rail(k, -1, t0=0.0, t1=1.0, r=0.058, flat=0.016, drop=0.050, past=(0.12, 0.0), ends=(sawn(), rot(0.03, 0.04)), dens=0.6, **old)
    b1 = k.log([[-1.80, yd(-1.8) + 0.085, -1.02], [-1.80, yd(-1.8) + 0.080, 0.0], [-1.81, yd(-1.8) + 0.085, 0.98]], 0.062, ends=(sawn(), rot(0.04, 0.04)), cols=12, **{**old, 'tone': 1.0})
    b2 = k.log([[-0.98, yd(-0.98) + 0.082, -1.20], [-0.98, yd(-0.98) + 0.076, 0.2], [-0.99, yd(-0.98) + 0.082, 0.66]], 0.058, ends=(axe(0.5), snap(0.20, 0.022)), cols=12, **{**old, 'tone': 1.05})
    # 拴缆的桩，歪了
    po = k.log([[-1.42, yd(-1.42) - 0.25, 0.50], [-1.42, yd(-1.42) + 0.06, 0.50], [-1.47, yd(-1.42) + 0.36, 0.52]], [0.050, 0.050, 0.047], ends=(hid(), rot(0.022, 0.03, hollow=0.02)), cols=12, **old)
    k.feat(po, GROOVE, po['L'] - 0.16, 0, 0, 0, 0.024, 0.006)
    # ---- 舵：杆子从尾巴后头的孔里穿下去，底下那道箍绳松了，整个歪出去 ----
    s0, s1 = np.array([-2.13, 1.58, -0.02]), np.array([-2.06, -0.60, 0.30])
    sd = unit(s1 - s0)
    stock = k.log([s0, s0 + sd * 0.9, s1], [0.050, 0.054, 0.046], piece='_b', ends=(rot(0.03, 0.04, hollow=0.02), axe(0.5)), cols=12, **{**old, 'tone': 0.95})
    k.feat(stock, SPLIT, 0.3, 1.6, 1, 0.55, 0.006, 0.022)
    back = unit(np.array([-1.0, 0.0, 0.10])); back = unit(back - sd * (back @ sd)); nb = np.cross(sd, back)
    P = lambda s, a, o=0.0: s0 + sd * s + back * a + nb * o
    for j, (a, w, t0, t1, e) in enumerate(((0.135, 0.090, 1.16, 2.18, (axe(0.4), rot(0.05, 0.05))), (0.318, 0.089, 1.10, 2.12, (rot(0.03, 0.05), sawn())), (0.498, 0.086, 1.18, 1.78, (sawn(slu=0.25), snap(0.26, 0.032))))):
        q = k.board([P(t0, a), P((t0 + t1) / 2, a, 0.004), P(t1, a)], nb, w, 0.040, piece='_b', ends=e, rag=0.010, tone=(0.95, 1.10, 1.02)[j], **{x: y for x, y in old.items()})
        for s in (1.32, 1.92):
            if t0 + 0.05 < s < t1 - 0.05: k.nail(q, s - t0, 0.0, side=1, r=0.009, up=0.012, run=0.22, rust=1.0); k.nail(q, s - t0, 0.0, side=-1, r=0.009, up=0.012, run=0.22, rust=1.0)
    for s, a1, e in ((1.32, 0.60, (axe(0.5), rot(0.02, 0.03))), (1.92, 0.42, (axe(0.5), snap(0.10, 0.02)))):                              # 两根夹板的横档，两面都有
        for o in (1, -1): k.board([P(s - 0.01, -0.04, o * 0.040), P(s + 0.01, a1, o * 0.040)], nb * o, 0.036, 0.034, piece='_b', ends=e, cols=0, **old)
    # 上头：两根从尾甲板底下伸出来的短木头夹着舵杆，拿绳子兜着
    for z in (-0.13, 0.12):
        k.log([[-1.55, yd(-1.55) - 0.075, z * 1.3], [-2.30, 1.105, z]], [0.040, 0.036], ends=(hid(), rot(0.02, 0.03)), cols=10, **old)
    c = s0 + sd * float((np.array([0, 1.12, 0]) - s0)[1] / sd[1])
    # ---- 锈 ----
    for i, p in S.items():
        n = p['nodes']
        seam_plugs(k, p, (n['s'], -n['e0'] + 0.034), start=0.12, full=0.25, rust=1.0, step=0.19)
        for x in (-1.15, -0.42, 0.30):
            if n['c'][:, 0].min() + 0.05 < x < n['c'][:, 0].max() - 0.05:
                s = float(np.interp(x, n['c'][:, 0], n['s']))
                for u in (-0.4, 0.45): k.nail(p, s + rng.uniform(-0.01, 0.01), u * float(np.interp(s, n['s'], n['e1'])), r=0.0075, up=0.003, run=rng.uniform(0.12, 0.28), rust=1.0)
    staple(k, S[3], 1.45, 0.0, 0.13, 80)
    # ==== 头朝下扎进水里：尾巴撅起来，往镜头这边歪 ====
    T = k.pose(yaw=-25, pitch=-31, roll=24, shift=(0.10, -0.38, 0.0))
    k.water(0.0, scum=0.6, slime=1.0, wob=0.016, stain=0.42)
    up = T.R @ np.array([0, 1.0, 0])
    k.water(float(up @ T([0, 0.36, 0])), now=False, scum=0.5, slime=0.2, wob=0.018, normal=up)
    # 箍舵杆的绳子：只剩三圈，断头直直往下垂
    w, f = girdle(k, stock, float(np.linalg.norm(c - s0)) - 0.03, 3.3, 0.021, 0.0105, start=0.4, n=16)
    e, o, t = w[-1], f[-1], unit(w[-1] - w[-2])
    tail = np.array([e + t * 0.03 + o * 0.006, e + t * 0.055 + o * 0.022 + [0, -0.06, 0.02], e + t * 0.06 + o * 0.03 + [0.004, -0.22, 0.05], e + t * 0.055 + o * 0.03 + [0.012, -0.40, 0.055]])
    k.rope(np.concatenate([w, tail]), 0.0105, cols=5, piece='_b', tol=0.006)
    fray(k, tail[-1], tail[-1] - tail[-2], 0.0105, l=0.08, piece='_b', spread=0.3)
    # 桩上断了的缆：绕两圈，顺着甲板垂下来，断头搭在水面上
    w, f = girdle(k, po, po['L'] - 0.20, 2.5, 0.022, 0.0105, start=2.0, n=16)
    e = w[0]; g = T([-1.36, yd(-1.36) + 0.030, 0.80]); o = T([-1.20, yd(-1.2) + 0.012, 1.02])
    k.rope(np.concatenate([w[::-1], [e * 0.5 + g * 0.5 + [0, 0.03, 0], g, o + [0, 0.004, 0], o + [0.02, -0.16, 0.05], o + [0.03, -0.42, 0.06], [o[0] + 0.05, 0.02, o[2] + 0.07], [o[0] + 0.08, -0.12, o[2] + 0.10]]]), 0.0105, cols=5, piece='_b', tol=0.006)
    return k
