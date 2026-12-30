"""漂着的皮条箱：盖子像盒盖一样整个套在外头，两道皮条。左边那道松开了，皮条头漂在水上；右头一只皮提手翘着。
_a 箱子，_b 漂在水上的皮条头。出文件时水面是 y = 0，箱子歪着漂；踩上去怎么放平、怎么沉，看 stage/afloat.gd。"""
from trunks import *

SIZE = 1024
A, B, UP, DOWN = 0.56, 0.41, 0.180, 0.42                             # 半长、半宽、露出来多高、水底下多深


def make():
    k = Kit('zc_raft_strap', 61)
    k.moss = 0.40; k.deep = -0.12; k.lift, k.airy = 2.7, 0.42
    rng = k.rng
    wood = dict(crack=1.3, chip=0.006, round=0.005, oil=0.25, soak=1.0)
    lid, rim = 0.095, 0.016                                           # 盒盖的边多深、比箱身宽出多少
    top = UP - 0.024
    # 箱身：前后两块长板夹着两头
    for z in (1, -1): planks(k, [0, (top - DOWN) / 2 - 0.01, z * B], Y, Z * z, A, (top + DOWN) / 2 - 0.012, 3, 0.024, **wood)
    for x in (1, -1): planks(k, [x * A, (top - DOWN) / 2 - 0.01, 0], Y, X * x, B - 0.025, (top + DOWN) / 2 - 0.012, 2, 0.024, **wood)
    k.board([[-A + 0.02, UP - lid - 0.010, 0], [A - 0.02, UP - lid - 0.010, 0]], Y, B - 0.02, 0.030, dens=0.15, cols=0, crack=0)      # 里头垫一层，缝里才不透光
    # 盖子：三块顺长的板，四边套下来
    cap = planks(k, [0, UP, 0], -Z, Y, A + rim, B + rim, 3, 0.026, tone=1.1, **{**wood, 'crack': 0.9, 'relief': 0.0012})
    front = planks(k, [0, UP - lid / 2 - 0.012, B + rim], Y, Z, A + rim, lid / 2 + 0.010, 1, 0.022, uneven=0, **wood)[0]
    planks(k, [0, UP - lid / 2 - 0.012, -B - rim], Y, -Z, A + rim, lid / 2 + 0.010, 1, 0.022, uneven=0, **wood)
    side = [planks(k, [x * (A + rim), UP - lid / 2 - 0.012, 0], Y, X * x, B + rim - 0.022, lid / 2 + 0.010, 1, 0.022, uneven=0, **wood)[0] for x in (1, -1)]
    # 皮条
    o = 0.004
    def girth(x, y0, y1):
        return [[x, y0, B + o], [x, UP - lid - 0.012, B + o + 0.004], [x, UP - lid + 0.010, B + rim + o], [x, UP + o, B + rim + o], [x, UP + o, -B - rim - o], [x, UP - lid, -B - rim - o], [x, UP - lid - 0.03, -B - o], [x, y1, -B - o]]
    band(k, girth(0.270, -0.20, -0.14), X, [0.27, 0, 0], 0.022, 0.0080, True, wob=0.003)
    P = [[-0.255, UP + o, -B - rim - o + 0.01], [-0.255, UP + o, -B - rim - o]] + girth(-0.255, -0.20, -0.14)[5:]      # 松开的那道：后头还扣着
    band(k, P, X, [-0.255, 0, 0], 0.022, 0.0080, True)
    loose = [[-0.255, UP + o, -B - rim - o + 0.004], [-0.262, UP + o + 0.006, -0.27], [-0.280, UP + o + 0.066, -0.06], [-0.318, UP + o + 0.078, 0.15], [-0.345, UP + o + 0.022, 0.335], [-0.352, UP + 0.006, B + rim - 0.005], [-0.362, UP - 0.040, B + rim + 0.026], [-0.366, 0.070, B + rim + 0.034]]
    Q = rounded(loose, 0.05, 0.014); f = unit(np.gradient(Q, axis=0)); s = unit(np.cross([0, 1.0, 0.001], f)); F = unit(np.cross(f, s)); F[F[:, 1] < -0.2] *= -1
    k.strap(Q, F, 0.022, 0.0080, piece='_a', ends=(sawn(), hid()))
    buckle(k, [0.270, UP - lid * 0.55, B + rim + o + 0.005], Z, Y)
    # 右头的皮提手
    x, y = A + rim + 0.004, UP - 0.046
    H = rounded([[x - 0.01, y, 0.115], [x + 0.020, y + 0.006, 0.110], [x + 0.070, y + 0.060, 0.060], [x + 0.080, y + 0.074, 0.0], [x + 0.066, y + 0.052, -0.060], [x + 0.020, y, -0.110], [x - 0.01, y - 0.004, -0.115]], 0.06, 0.012)
    k.strap(H, unit(np.cross(np.gradient(H, axis=0), [0.35, -1.0, 0])), 0.017, 0.014, tol=0.002)
    for z in (0.115, -0.115): k.iron([[x + 0.012, y - 0.030, z], [x + 0.014, y + 0.034, z]], X, 0.017, 0.006, mat=2)
    # 锁片：盖沿上垂下来的一条铁舌头
    k.iron([[0.0, UP - 0.012, B + rim + 0.002], [0.002, UP - lid * 0.6, B + rim + 0.003], [0.003, UP - lid - 0.016, B + rim + 0.001]], Z, [0.030, 0.026, 0.020], 0.007, tol=0.002, mat=2)
    for p in cap:
        for s in (0.035, p['L'] * 0.5, p['L'] - 0.035):
            for u in (-0.6, 0.55): k.nail(p, s + rng.uniform(-0.01, 0.01), u * p['nodes']['e1'][0], r=0.0058, run=0, rust=0.7)
    for p in [front] + side:
        for s in (0.05, p['L'] - 0.05):
            for u in (-0.022, 0.026): k.nail(p, s + rng.uniform(-0.006, 0.006), u, r=0.0058, run=0.05, rust=0.9)
    k.feat(cap[1], SPLIT, 0.30, 0.02, 1, 0.42, 0.0035, 0.012); k.feat(cap[1], WORN, 0.60, 0, 1, 0.20, 0.10, 0.55)
    for x, l, d in ((-0.47, 0.030, 0.008), (0.03, 0.075, 0.011), (0.50, 0.040, 0.013)): nick(k, cap[0], [x, UP, B + rim], l, d)
    pose = k.pose(yaw=12, pitch=5.0, roll=7.5)
    # 漂在水上的皮条头：接着垂下来的那截，平着躺在水面上，拐一道弯
    e = pose([-0.366, 0.070, B + rim + 0.034]); W = [e, e + [-0.002, -0.036, 0.012], [e[0] - 0.012, 0.010, e[2] + 0.050], [e[0] - 0.050, 0.004, e[2] + 0.125], [e[0] - 0.150, 0.003, e[2] + 0.170], [e[0] - 0.260, 0.002, e[2] + 0.150], [e[0] - 0.345, -0.002, e[2] + 0.205]]
    Q = rounded(W, 0.05, 0.014); f = unit(np.gradient(Q, axis=0)); up = np.linspace(0, 1, len(Q))[:, None]; up = np.clip((up - 0.10) / 0.12, 0, 1)
    F0 = pose.R @ np.array([0, 0.1, 1.0]); F = unit(F0 * (1 - up) + np.array([0, 1.0, 0.05]) * up); F = unit(F - f * (F * f).sum(1, keepdims=True))
    k.strap(Q, F, 0.022, 0.0080, piece='_b', ends=(hid(), sawn(slu=0.5, bev=0.002)))
    k.water(0.0, scum=0.8, slime=1.0, wob=0.008, tide=0.035, stain=0.14)
    return k
