"""漂着的皮条箱：盖子像盒盖一样整个套在外头，两道皮条。左边那道松开了，皮条头漂在水上；右头一只皮提手翘着。"""
from trunks import *

SIZE = 1024
A, B, UP, DOWN = 0.56, 0.41, 0.186, 0.42                             # 半长、半宽、露出来多高、水底下多深（真有四十来厘米，只做看得见的那截）


def make():
    k = Kit('zc_raft_strap', 61)
    k.moss = 0.45; k.deep = -0.24
    rng = k.rng
    wood = dict(crack=1.3, chip=0.006, round=0.005, oil=0.25, soak=1.0)
    lid, rim = 0.100, 0.016                                           # 盒盖的边多深、比箱身宽出多少
    top = UP - 0.024
    # 箱身：前后两块长板夹着两头
    for z in (1, -1): planks(k, [0, (top - DOWN) / 2 - 0.01, z * B], Y, Z * z, A, (top + DOWN) / 2 - 0.012, 3, 0.024, **wood)
    for x in (1, -1): planks(k, [x * A, (top - DOWN) / 2 - 0.01, 0], Y, X * x, B - 0.025, (top + DOWN) / 2 - 0.012, 2, 0.024, **wood)
    # 盖子：三块顺长的板，四边套下来
    cap = planks(k, [0, UP, 0], -Z, Y, A + rim, B + rim, 3, 0.026, tone=1.1, **{**wood, 'crack': 1.8, 'relief': 0.0024})
    for z in (1, -1): planks(k, [0, UP - lid / 2 - 0.012, z * (B + rim)], Y, Z * z, A + rim, lid / 2 + 0.010, 1, 0.022, uneven=0, **wood)
    for x in (1, -1): planks(k, [x * (A + rim), UP - lid / 2 - 0.012, 0], Y, X * x, B + rim - 0.022, lid / 2 + 0.010, 1, 0.022, uneven=0, **wood)
    # 皮条
    o = 0.004
    def girth(x, y0, y1):
        return [[x, y0, B + o], [x, UP - lid - 0.012, B + o + 0.004], [x, UP - lid + 0.010, B + rim + o], [x, UP + o, B + rim + o], [x, UP + o, -B - rim - o], [x, UP - lid, -B - rim - o], [x, UP - lid - 0.03, -B - o], [x, y1, -B - o]]
    band(k, girth(0.270, -0.30, -0.24), X, [0.27, 0, 0], 0.021, 0.0075, True, wob=0.003)
    P = girth(-0.255, -0.30, -0.24)[4:]                                # 松开的：后头还扣着，搭过盖子，从前沿垂下来漂着
    P = [[-0.255, UP + o, -B - rim - o]] + P[1:]
    band(k, P, X, [-0.255, 0, 0], 0.021, 0.0075, True)
    loose = [[-0.255, UP + o, -B - rim - o + 0.004], [-0.262, UP + o + 0.002, -0.20], [-0.285, UP + o + 0.012, 0.05], [-0.330, UP + o + 0.004, 0.30], [-0.352, UP + 0.006, B + rim - 0.005], [-0.362, UP - 0.040, B + rim + 0.026], [-0.366, 0.060, B + rim + 0.034], [-0.372, 0.012, B + rim + 0.075], [-0.400, 0.004, B + rim + 0.18], [-0.470, 0.002, B + rim + 0.27], [-0.560, 0.000, B + rim + 0.31]]
    Q = rounded(loose, 0.05, 0.014); f = unit(np.gradient(Q, axis=0)); side = unit(np.cross(np.tile(Y, (len(Q), 1)) * 1.0 + np.array([0, 0, 0.001]), f)); F = unit(np.cross(f, side)); F[F[:, 1] < -0.2] *= -1
    k.strap(Q, F, 0.021, 0.0075, piece='_b', ends=(sawn(), sawn(slu=0.5, bev=0.002)))
    buckle(k, [0.270, UP - lid * 0.55, B + rim + o + 0.004], Z, Y)
    # 右头的皮提手
    x = A + rim + 0.004; y = UP - 0.050
    H = rounded([[x - 0.01, y, 0.115], [x + 0.020, y + 0.004, 0.110], [x + 0.075, y + 0.045, 0.060], [x + 0.090, y + 0.055, 0.0], [x + 0.075, y + 0.040, -0.060], [x + 0.020, y, -0.110], [x - 0.01, y - 0.004, -0.115]], 0.06, 0.012)
    k.strap(H, unit(np.cross(np.gradient(H, axis=0), [0.25, -1.0, 0])), 0.016, 0.013, tol=0.002)
    for z in (0.115, -0.115): k.iron([[x + 0.012, y - 0.032, z], [x + 0.014, y + 0.034, z]], X, 0.017, 0.006)
    for p in cap:
        for s in (0.035, p['L'] - 0.035):
            for u in (-0.6, 0.55): k.nail(p, s, u * p['nodes']['e1'][0], r=0.0058, run=0, rust=0.7)
    k.pose(yaw=14, pitch=4.5, roll=2.5)
    k.water(0.0, scum=0.8, slime=1.0, wob=0.008, tide=0.03, stain=0.20)
    return k
