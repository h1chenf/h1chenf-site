"""两口箱子扎的筏：逃水的人把两口箱子拿麻绳捆在两根长竿上，坐着它走的。左边一口高，右边一口矮、盖子错开了一点；竿头长短不齐地伸出去。
出文件时水面是 y = 0，歪着漂；踩上去怎么放平、怎么沉，看 stage/afloat.gd。"""
from trunks import *

SIZE = 2048
B = 0.385


def make():
    k = Kit('zc_raft_pair', 64)
    k.moss = 0.50; k.deep = -0.13; k.lift, k.airy = 2.7, 0.42
    rng = k.rng
    wood = dict(crack=1.3, chip=0.007, round=0.006, oil=0.22, soak=1.0)
    # ---- 左边一口：高，盖板横着铺，前后两条木档压着 ----
    c, a, b, up = -0.50, 0.43, B, 0.215
    lid = up - 0.026
    for z in (1, -1): F = planks(k, [c, (lid - 0.32) / 2, z * b], Y, Z * z, a, (lid + 0.32) / 2, 3, 0.024, uneven=0.35, **wood); L = F if z > 0 else L
    for x in (1, -1): planks(k, [c + x * (a - 0.004), (lid - 0.32) / 2, 0], Y, X * x, b - 0.025, (lid + 0.32) / 2, 3, 0.024, uneven=0.35, **wood)
    top = planks(k, [c, up, 0], X, Y, b + 0.026, a + 0.020, 5, 0.026, uneven=0.3, jig=0.004, tone=1.06, ends=lambda i: (rot(0.03, 0.05, bev=0.006) if i == 1 else sawn(slu=rng.uniform(-0.05, 0.05), bev=0.004), sawn(slu=rng.uniform(-0.05, 0.05), bev=0.004)), **{**wood, 'crack': 1.5, 'relief': 0.0016})
    bar = [k.board([[c - a + 0.01, up + 0.011, z], [c, up + 0.012, z + rng.uniform(-0.004, 0.004)], [c + a - 0.015, up + 0.011, z]], Y, 0.032, 0.024, ends=(sawn(bev=0.006, slu=0.1), sawn(bev=0.006)), **{**wood, 'tone': 0.90}) for z in (0.27, -0.27)]
    k.board([[c - a + 0.02, up - 0.055, 0], [c + a - 0.02, up - 0.055, 0]], Y, b - 0.02, 0.030, dens=0.15, cols=0, crack=0)
    # ---- 右边一口：矮，盖子是两块顺长的板，错开了三四厘米 ----
    c2, a2, b2, up2 = 0.44, 0.37, B - 0.045, 0.150
    l2 = up2 - 0.030
    for z in (1, -1): F = planks(k, [c2, (l2 - 0.30) / 2, z * b2], Y, Z * z, a2, (l2 + 0.30) / 2, 2, 0.026, **{**wood, 'tone': 0.88}); R = F if z > 0 else R
    for x in (1, -1): planks(k, [c2 + x * (a2 - 0.004), (l2 - 0.30) / 2, 0], Y, X * x, b2 - 0.027, (l2 + 0.30) / 2, 2, 0.026, **{**wood, 'tone': 0.88})
    n0 = len(k.parts)
    cap = planks(k, [0, 0, 0], -Z, Y, a2 + 0.022, b2 + 0.020, 2, 0.030, uneven=0.25, tone=1.14, **{**wood, 'crack': 0.9, 'relief': 0.0012, 'oil': 0.1})
    k.feat(cap[0], WORN, 0.40, 0, 1, 0.17, 0.09, 0.5); nick(k, cap[0], [0.10, 0, b2 + 0.02], 0.06, 0.010); nick(k, cap[0], [-0.30, 0, b2 + 0.02], 0.03, 0.007)
    k.pose(yaw=4.5, shift=(c2 + 0.028, up2, 0.012), parts=k.parts[n0:])
    k.board([[c2 - a2 + 0.02, up2 - 0.055, 0], [c2 + a2 - 0.02, up2 - 0.055, 0]], Y, b2 - 0.02, 0.030, dens=0.15, cols=0, crack=0)
    # 右边那口的铁锁片和一只皮提手（在右头）
    k.iron([[c2 - 0.02, l2 - 0.062, b2 + 0.002], [c2 - 0.02, l2 + 0.004, b2 + 0.002]], Z, 0.030, 0.006, tol=0.002, mat=2)
    eye(k, [c2 - 0.02, l2 - 0.030, b2 + 0.004], Z, X, half=0.0060, wide=0.013, high=0.018)
    x, y = c2 + a2 - 0.002, 0.060
    H = rounded([[x - 0.01, y, 0.105], [x + 0.018, y + 0.004, 0.100], [x + 0.056, y - 0.010, 0.050], [x + 0.062, y - 0.016, 0.0], [x + 0.054, y - 0.012, -0.050], [x + 0.018, y + 0.002, -0.100], [x - 0.01, y, -0.105]], 0.05, 0.012)
    k.strap(H, unit(np.cross(np.gradient(H, axis=0), [0.12, -1.0, 0])), 0.016, 0.012, tol=0.002)
    # ---- 两根长竿，贴着水面，半截泡着 ----
    pole = dict(ends=(rot(0.02, 0.03, bev=0.010), rot(0.02, 0.03, bev=0.010)), crack=1.5, wander=0.006, tol=0.0035)
    p1 = k.log([[-1.16, 0.020, B + 0.050], [-0.4, 0.010, B + 0.046], [0.4, 0.012, B + 0.036], [0.98, 0.022, B + 0.024]], [0.043, 0.040, 0.037, 0.034], ends=(axe(0.5, bev=0.004), rot(0.02, 0.03, bev=0.010)), **{a_: b_ for a_, b_ in pole.items() if a_ != 'ends'})
    p2 = k.log([[-1.02, -0.012, -B - 0.046], [0.0, -0.010, -B - 0.042], [0.6, -0.012, -B - 0.034], [1.06, -0.016, -B - 0.020]], [0.040, 0.038, 0.034, 0.030], **pole)
    k.feat(p1, KNOT, 0.55, 1.2, 1, 0, 0.018, 0.008); k.feat(p2, KNOT, 1.95, 1.6, 1, 0, 0.015, 0.007); k.feat(p1, SPLIT, 1.8, 1.4, 0, 0.5, 0.0040, 0.013)
    # ---- 麻绳：一头在这边竿上绕两圈，从箱子上翻过去，在那边竿上打住 ----
    r = 0.0105
    def girth(x0, x1, h, hb, near, far, bumps=(), turns=1.8, piece='_a'):
        """x0 这边、x1 那边；h 盖面多高、hb 盖子半宽；bumps 盖上的木档 (z, 高)"""
        n1, n2 = p1['nodes'], p2['nodes']
        A1, A2 = [np.array([np.interp(x, n['c'][:, 0], n['c'][:, j]) for j in range(3)]) for x, n in ((x0, n1), (x1, n2))]
        r1, r2 = np.interp(x0, n1['c'][:, 0], n1['e1']), np.interp(x1, n2['c'][:, 0], n2['e1'])
        W1 = wraps(A1 - X * 0.020, X, r1 + r * 0.8, turns, 0.0215, start=0.0, rng=rng, wob=0.001); W2 = wraps(A2 - X * 0.020, X, r2 + r * 0.8, turns, 0.0215, start=0.0, rng=rng, wob=0.001)
        z = np.linspace(hb - 0.012, -hb + 0.012, 15); f = (hb - z) / (2 * hb); q = np.stack([x0 + (x1 - x0) * f, np.full(15, h + r * 0.75), z], 1)
        for zb, hh in bumps: q[:, 1] = np.maximum(q[:, 1], h + r * 0.75 + hh * np.clip(1.35 - np.abs(q[:, 2] - zb) / 0.040, 0, 1))
        e1 = [[x0, near, hb + r * 0.7 - 0.026 + 0.004], [x0, h - 0.040, hb + r * 0.7 - 0.012], [x0, h - 0.010, hb + r * 0.7]]
        e2 = [[x1, h - 0.010, -hb - r * 0.7], [x1, h - 0.040, -hb - r * 0.7 + 0.012], [x1, far, -hb - r * 0.7 + 0.024]]
        # 从竿的上头离开：挑圈上最靠上、最靠箱子的那一点断开
        up1, up2 = W1[-1], W2[0]
        P = np.concatenate([W1, [up1 + [0, 0.030, -0.006]], e1, q, e2, W2 + [0, 0, 0]])
        return k.rope(P, r, cols=5, tol=0.0040, piece=piece)
    girth(-0.735, -0.700, up, b + 0.026, 0.075, 0.075, bumps=((0.27, 0.024), (-0.27, 0.024)))
    girth(-0.255, -0.290, up, b + 0.026, 0.075, 0.075, bumps=((0.27, 0.024), (-0.27, 0.024)))
    girth(0.250, 0.215, up2, b2 + 0.034, 0.060, 0.060)
    girth(0.640, 0.700, up2, b2 + 0.034, 0.060, 0.060)
    # 钉子
    for p in top:
        for s in (0.075, p['L'] - 0.075): k.nail(p, s, rng.uniform(-0.02, 0.02), r=0.0060, run=0, rust=0.75)
    for p in bar:
        for s in (0.06, 0.24, 0.45, 0.62, 0.79): k.nail(p, s + rng.uniform(-0.02, 0.02), rng.uniform(-0.008, 0.008), r=0.0064, run=0, rust=0.9)
    for p in cap:
        for s in (0.035, p['L'] - 0.035):
            for u in (-0.55, 0.5): k.nail(p, s, u * p['nodes']['e1'][0], r=0.0058, run=0, rust=0.7)
    for p in L[1:] + R[1:]:
        for s in (0.022, p['L'] - 0.022):
            for u in (-0.45, 0.4): k.nail(p, s, u * p['nodes']['e1'][0], r=0.0058, run=0.07, rust=0.9)
    k.pose(yaw=10, pitch=1.8, roll=6.0)
    k.water(0.0, scum=0.85, slime=1.0, wob=0.008, tide=0.035, stain=0.14)
    return k
