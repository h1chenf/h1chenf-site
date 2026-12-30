"""木碇：石头和木头绑成的老锚。一根碇杆，两只顺着树杈长的木爪，横着一条凿出来的石头压重，全靠麻绳绑。
退水以后搁在滩上，一只爪子陷进泥里，另一只翘着，石头歪在一边，缆绳断了。
y = 0 是地面。_a 碇，_b 脚下那圈泥。"""
from rig import *

SIZE = 1024


def make():
    k = Kit('zc_moor_anchor', 211)
    k.floor, k.moss = 0.0, 0.9
    rng = k.rng
    q = dict(crack=1.8, soak=1.1, relief=0.0036, tol=0.0036, wander=0.008)
    # 碇杆：右头（带爪子的）压在泥里，左头让石头垫着翘起来
    A, B = np.array([0.82, 0.125, 0.02]), np.array([-0.98, 0.225, -0.06])
    d = unit(B - A)
    sh = k.log([A - d * 0.10, A * 0.5 + B * 0.5 + [0, -0.012, 0.012], B], [0.066, 0.060, 0.050], ends=(axe(0.4, bev=0.010), rot(0.020, 0.04, bev=0.012)), cols=13, **q)
    k.feat(sh, GROOVE, sh['L'] - 0.13, 0.3, 0, 0, 0.022, 0.009); k.feat(sh, SPLIT, sh['L'], 1.35, 1, 0.55, 0.008, 0.028); k.feat(sh, KNOT, 0.95, 1.9, 1, 0, 0.022, 0.012)
    # 两只爪子：从碇冠往回弯，尖上包铁
    side = unit(np.cross(d, [0, 1.0, 0.25])); up = np.cross(side, d); up = up * np.sign(up[1])
    tips = []
    for sg, l, r0, e in ((1, 1.0, 0.050, None), (-1, 0.95, 0.046, None)):
        o = unit(up * (1.0 if sg > 0 else -0.62) + side * (0.42 * sg if sg > 0 else -0.75))
        base = A + d * 0.02 + o * 0.052
        pts = [base - d * 0.09 + o * -0.004, base + d * 0.10 + o * 0.020, base + d * 0.27 * l + o * 0.135 * l, base + d * 0.40 * l + o * 0.33 * l, base + d * 0.44 * l + o * 0.56 * l]
        f = k.log(pts, [r0 * 0.9, r0, r0 * 0.94, r0 * 0.74, r0 * 0.44], ends=(sawn(bev=0.008, slu=0.2), rot(0.008, 0.02, bev=0.008)), cols=11, **q)
        k.feat(f, KNOT, 0.24, 1.0 if sg > 0 else 2.0, 1, 0, 0.020, 0.010); k.feat(f, SPLIT, 0.30, 1.6, 0, 0.26, 0.006, 0.020)
        tips.append((f, o))
        # 铁尖：两片夹着木头
        t1 = unit(pts[-1] - pts[-2]); tip = pts[-1]
        w1 = unit(np.cross(t1, side))
        for g in (1, -1):
            k.iron([tip - t1 * 0.13 + w1 * g * 0.031, tip - t1 * 0.03 + w1 * g * 0.020, tip + t1 * 0.040 + w1 * g * 0.003], w1 * g, [0.021, 0.018, 0.007], [0.010, 0.011, 0.012], round=0.003)
    # 绑爪子的绳：碇冠上缠两组
    R = 0.0112
    for f_, tm in ((0.055, 5.3), (0.215, 4.2)):
        at = A + d * f_
        w = lash(k, [sh] + [x[0] for x in tips], at + up * 0.01, d, tm, 0.0235, R, start=rng.uniform(0, 6), n=20)
        k.rope(np.concatenate([[w[0] * 0.6 + at * 0.4], w, [w[-1] + unit(w[-1] - w[-2]) * 0.05 + [0, 0.012, 0]]]), R, cols=6, tol=0.004)
    # 石头：凿成两头细的长条，横着压在碇杆底下，两道绳子打叉绑住
    C = A + (B - A) * 0.74
    ax = unit(np.array([0.10, 0.045, 1.0]))
    P0 = C + [0.0, -0.124, 0.02]
    st = k.rock(P0 - ax * 0.50, P0 + ax * 0.50, [0.06, 1.0, 0], 0.082, 0.150, block=3.0, cut=0.20, n=13, adze=0.0032)
    for s_ in (0.40, 0.60): k.feat(st, GROOVE, st['L'] * s_, 0, 0, 0, 0.030, 0.008)
    for sg in (1, -1):
        # 斜着兜：石头的走向和碇杆的走向当中那个方向
        n_ = unit(ax + d * sg)
        k.rope(lash(k, [sh, st], (C + P0) / 2, n_, 2.3, 0.0245, R, start=0.6 if sg > 0 else 2.1, n=22), R, cols=6, tol=0.004)
    # 碇杆头上拴的缆：打个套，断了，拖在地上
    p, f = girdle(k, sh, sh['L'] - 0.165, 2.5, 0.024, 0.0125, start=2.0, n=18)
    e = p[-1]; t = unit(p[-1] - p[-2])
    G = [e + t * 0.05 + f[-1] * 0.006, e + t * 0.08 + [-0.06, -0.10, 0.05], e + t * 0.06 + [-0.13, -0.24, 0.10], [e[0] - 0.22, 0.02, e[2] + 0.19], [e[0] - 0.36, 0.011, e[2] + 0.27], [e[0] - 0.52, 0.012, e[2] + 0.20], [e[0] - 0.62, 0.012, e[2] + 0.28], [e[0] - 0.74, 0.020, e[2] + 0.36]]
    P = np.concatenate([[p[0] - f[0] * 0.02 - unit(p[1] - p[0]) * 0.04], p, G])
    k.rope(P, 0.0125, cols=7, tol=0.0042)
    fray(k, P[-1], P[-1] - P[-2], 0.0125, l=0.10)
    # 泥：爪子扎进去拱起来一圈，石头压着的地方陷下去
    foot = np.array([[*(tips[1][0]['nodes']['c'][int(i)][[0, 2]]),] for i in (18, 24, 30)] + [[0.86, 0.02]])
    def mud(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        y = 0.018 * np.sin(x * 3.1 + 0.6) * np.cos(z * 3.7) + 0.010 * np.sin(x * 7.7 - z * 5.1)
        y = y + 0.060 * np.exp(-((x[..., None] - foot[:, 0]) ** 2 + (z[..., None] - foot[:, 1]) ** 2) / 0.17 ** 2).max(-1)
        dd = np.hypot((x - P0[0]) / 0.20, (z - P0[2]) / 0.62)
        return y + 0.030 * np.exp(-((dd - 1.15) / 0.30) ** 2) - 0.03 * np.exp(-(dd / 0.8) ** 4)
    na, nr = 40, 9
    V_ = [np.array([[0.0, float(mud(0.0, 0.0)), 0.0]])]
    for r in range(1, nr + 1):
        g = np.linspace(0, 2 * np.pi, na + 1)[:-1]; rr = (r / nr) ** 0.85
        e_ = 1 + 0.10 * np.sin(g * 3 + 1) + 0.07 * np.sin(g * 5 + 2)
        x, z = -0.05 + 1.62 * rr * e_ * np.cos(g), 0.06 + 0.86 * rr * e_ * np.sin(g)
        V_.append(np.stack([x, mud(x, z) * (1 - np.clip((rr - 0.7) / 0.3, 0, 1)) - 0.09 * np.clip((rr - 0.72) / 0.28, 0, 1) ** 1.4, z], 1))
    f = [(0, 1 + (i + 1) % na, 1 + i) for i in range(na)]
    for r in range(nr - 1):
        for i in range(na):
            a, b, c, e_ = 1 + r * na + i, 1 + r * na + (i + 1) % na, 1 + (r + 1) * na + i, 1 + (r + 1) * na + (i + 1) % na
            f += [(a, b, c), (b, e_, c)]
    k.sheet(np.concatenate(V_), f, mat=0, dens=0.55, piece='_b')
    k.pose(yaw=26)
    return k
