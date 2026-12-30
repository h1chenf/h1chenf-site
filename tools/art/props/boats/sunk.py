"""半沉的船：窄头小划子，船头那一舱封得紧，还浮着，船尾沉到底了。整个往镜头这边歪，帮上一条板从船头弹开，翘在外头。
水面是 y = 0。老水线跟着船歪，新水线是平的。"""
from hull import *

SIZE = 2048


def make():
    k = Kit('zc_hulk_sunk', 23)
    k.floor, k.moss, k.deep = 0.0, 0.85, -0.50
    rng = k.rng
    h = Hull([(-1.86, 0.095, 0.27), (-1.10, 0.012, 0.40), (0.0, 0.0, 0.43), (1.10, 0.025, 0.35), (1.86, 0.150, 0.17)],
             [(-2.28, 0.585, 0.31), (-1.20, 0.505, 0.52), (0.0, 0.485, 0.565), (1.20, 0.535, 0.475), (2.30, 0.700, 0.215)], thick=0.026)
    G = [0.0, 0.27, 0.53, 0.78, 1.0]
    old = dict(oil=0.36, soak=1.0, crack=1.4, chip=0.008, relief=0.0022, tol=0.0032)
    S = {}
    # ---- 近镜头这一边：第二条从船头弹开，第三条中间烂断了一截 ----
    S[1] = h.strake(k, G[0], G[1], 1, flags=1, putty=0.45, **old)
    S[2] = h.strake(k, G[1], G[2], 1, lift=lambda t: 0.002 + 0.34 * max(0.0, (t - 0.50) / 0.5) ** 1.75, flags=3, putty=0.35, tone=1.10, ends=(None, sawn(bev=0.004)), rag=0.006, **old)
    S[3] = h.strake(k, G[2], G[3], 1, t1=0.36, flags=3, putty=0.4, ends=(None, snap(0.20, 0.030)), lift=0.004, **old)
    S[4] = h.strake(k, G[2], G[3], 1, t0=0.475, flags=3, putty=0.4, ends=(snap(0.26, 0.034), None), lift=0.002, tone=0.94, **old)
    S[5] = h.strake(k, G[3], G[4], 1, t0=0.05, flags=2, putty=0.4, rag=0.014, lift=0.001, ends=(rot(0.09, 0.06), None), **old)
    k.feat(S[5], BITE, 1.55, 0, 1, 0.34, 0, 0.062)
    k.feat(S[5], BITE, 2.42, 0, 1, 0.12, 0, 0.030)
    k.feat(S[4], SPLIT, 0.75, 0.01, -1, 0.55, 0.005, 0.014)
    # ---- 那一边：中间少了一条，天光从那儿漏过来 ----
    h.strake(k, G[0], G[1], -1, flags=1, putty=0.4, **old)
    h.strake(k, G[1], G[2], -1, t0=0.0, t1=0.50, flags=3, putty=0.4, ends=(snap(0.24, 0.03), None), **old)
    h.strake(k, G[1], G[2], -1, t0=0.735, flags=3, putty=0.4, ends=(None, snap(0.12, 0.028)), **old)      # 接到隔舱后头去：短一截的话，隔着近处张开的那道缝会漏一小条白
    h.strake(k, G[2], G[3], -1, t0=0.0, t1=0.56, flags=3, putty=0.4, ends=(snap(0.15, 0.026), None), **old)
    h.strake(k, G[2], G[3], -1, t0=0.76, flags=3, putty=0.4, ends=(None, snap(0.18, 0.03)), **old)
    S[6] = h.strake(k, G[3], G[4], -1, flags=2, putty=0.4, rag=0.010, **old)
    # ---- 船底 ----
    for i in range(3):
        t = np.linspace(0, 1, 60); q = h.side(t, 0.0); a, b = -1 + i * 2 / 3, -1 + (i + 1) * 2 / 3
        k.board(np.stack([q[:, 0], q[:, 1] + 0.013, q[:, 2] * (a + b) / 2], 1), [0, -1, 0], (q[:, 2] / 3 + 0.002, q[:, 2] / 3 + 0.002), 0.026, dens=0.6, **old)
    # ---- 头尾的封板 ----
    for end_, t, n in ((1, 1.0, 3), (-1, 0.0, 2)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(n):
            c0, c1 = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
            up = unit(np.array([*(c1 - c0)[:2], 0])); face = np.array([up[1], -up[0], 0]) * end_
            m = m - face * 0.012; sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up)
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.028, ends=(sawn(slu=-sl), sawn(slu=-sl)), flags=3, putty=0.4, **old)
    # ---- 船舷上头一条压条。近的这条断了，断头翘着 ----
    def cap(z, t0, t1, ends, **kw):
        t = np.linspace(t0, t1, 60)
        p = h.side(t, 1.0, z) + [0, 0.012, 0] + h.out(t, 1.0, z) * 0.004
        up = np.array([0, 1.0, 0]) + h.out(t, 1.0, z) * 0.10
        return k.board(p, up, 0.043, 0.026, ends=ends, **{**old, **kw})
    c1 = cap(1, 0.44, 1.0, (snap(0.16, 0.024), sawn(bev=0.006)), rag=0.006, tone=1.12)
    c2 = cap(-1, 0.0, 1.0, (sawn(bev=0.006), sawn(bev=0.006)), rag=0.005)
    # ---- 肋和隔舱 ----
    ribs = []
    for i, x in enumerate((0.60, -0.02, -0.64, -1.24)):
        h.cross(k, x, 0.045, 0.026, 0.045, [-1.0, 0, 0], dens=0.6, **old)
        for z in (1, -1):
            gs = (0.02, 0.5, 1.04 if (i, z) != (1, 1) else 0.80)
            q = np.array([h.side(np.array(h.t_at(x, min(g, 1))), g, z) - h.out(np.array(h.t_at(x, min(g, 1))), min(g, 1), z) * 0.046 for g in gs])
            ribs.append(k.board(q + [0, 0.02, 0], [-1.0, 0, 0], 0.021, 0.042, ends=(sawn(), rot(0.03, 0.03, bev=0.008)), adze=0.0012, wander=0.004, **{**old, 'chip': 0.006}))
    for y, hw in ((0.105, 0.085), (0.275, 0.080), (0.430, 0.070)):
        h.cross(k, 1.13, y, hw, 0.026, [-1.0, 0, 0], **old)
    # ---- 船头的小甲板，少了一块 ----
    dk = h.deck(k, 1.10, 2.27, 7, thick=0.026, up=0.012, skip=(2,), **{**old, 'oil': 0.1, 'rag': 0.004})
    for p in dk:
        if p:
            for u in (-0.03, 0.035):
                for s in (0.04, p['L'] - 0.04):
                    k.nail(p, s, u, r=0.0055, run=0, rust=0.7)
    # ---- 坐板：一头掉下来了 ----
    k.board([[-0.32, 0.40, -0.50], [-0.30, 0.33, 0.02], [-0.26, 0.17, 0.44]], [0.05, 1, 0.3], 0.088, 0.028, ends=(sawn(slu=0.1), sawn(slu=-0.2)), **old)
    # ---- 钉眼、锈 ----
    for p, st in ((S[2], 0.10), (S[3], 0.14), (S[4], 0.30), (S[5], 0.20)):
        n = p['nodes']
        seam_plugs(k, p, (n['s'], -n['e0'] + 0.030), start=st, full=0.35, rust=0.9)
    for x in (1.13, 0.60, -0.02, -0.64, -1.24):
        for j, p in S.items():
            n = p['nodes']; z_ = n['c'][:, 2]
            if p is S[6] or not n['c'][:, 0].min() + 0.1 < x < n['c'][:, 0].max() - 0.1: continue
            s = float(np.interp(x, n['c'][:, 0], n['s']))
            loose = p is S[2] and x > 0.3                              # 弹开的那条：钉子留在肋上，板上只剩眼
            for u in (-0.4, 0.45):
                uu = u * float(np.interp(s, n['s'], n['e1']))
                if loose:
                    k.feat(p, HOLE, s, uu, 1, 0, 0.007, 0); k.feat(p, RUST, s, uu, 1, 0.09, 0.009, 1.0)
                else:
                    k.nail(p, s + rng.uniform(-0.01, 0.01), uu, r=0.0058, up=0.0018, run=rng.uniform(0.06, 0.16), rust=1.0)
    # ==== 沉下去：船头抬着，往镜头这边歪 ====
    T = k.pose(yaw=9, pitch=10.8, roll=9.5, shift=(0.05, -0.245, 0.0))
    k.water(0.0, scum=0.7, slime=1.0, wob=0.014, stain=0.38)
    up = T.R @ np.array([0, 1.0, 0])
    k.water(float(up @ T([0, 0.150, 0])), now=False, scum=0.65, slime=0.25, wob=0.016, normal=up)
    # ---- 船沉了一半，缆还拴着：船头矮桩上绕两圈，翻过船头的边，绷进水里 ----
    y0 = float(h.side(np.array(h.t_at(1.98)), 1.0)[1]) + 0.012
    q0, q1 = T([1.975, y0 - 0.10, 0.03]), T([1.985, y0 + 0.165, 0.035])
    post = k.log([q0, q1], 0.034, ends=(hid(), rot(0.010, 0.03, bev=0.008, hollow=0.012)), oil=0.2, crack=1.5, wander=0.004, chip=0.008, cols=10)
    ax = unit(q1 - q0)
    w = wraps(q0 + ax * 0.145, ax, 0.034 + 0.0095, 2.6, 0.0195, start=1.1, rng=rng, wob=0.0025)
    edge = T(np.array([h.side(np.array(1.0), 1.0)[0] + 0.004, h.side(np.array(1.0), 1.0)[1] + 0.022, 0.085]))
    dive = np.array([3.32, -0.62, 0.42])
    line = [edge + (dive - edge) * f + [0, -0.055 * np.sin(np.pi * f), 0] for f in (0.025, 0.12, 0.3, 0.5, 0.72, 1.0)]
    k.rope(np.concatenate([w[::-1][:-1], [w[0] * 0.45 + edge * 0.55 + [0, 0.002, 0], edge + [-0.03, 0.001, 0]], line]), 0.0100, cols=6, tol=0.004)
    # 漂着的一块铺板
    k.board([[-1.62, 0.004, 0.66], [-0.86, 0.012, 0.80]], [0.02, 1, 0.06], 0.075, 0.024, ends=(sawn(slu=0.08), snap(0.10, 0.03)), piece='_b', **old)
    return k
