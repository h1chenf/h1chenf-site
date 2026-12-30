"""漂着的绳捆箱：四口里最大的，粗麻绳横竖各捆一道，盖子上打着死结，绳头拖在水里。箱里的东西滑到右头去了，左头翘着。
盖子是一块块横着的短板，两头各压一条木档。出文件时水面是 y = 0，箱子歪着漂；踩上去怎么放平、怎么沉，看 stage/afloat.gd。"""
from trunks import *

SIZE = 1024
A, B, UP, DOWN, R = 0.65, 0.50, 0.200, 0.45, 0.0155


def make():
    k = Kit('zc_raft_rope', 62)
    k.moss = 0.55; k.deep = -0.12; k.lift, k.airy = 2.7, 0.42
    rng = k.rng
    wood = dict(crack=1.4, chip=0.008, round=0.006, oil=0.20, soak=1.0)
    top = UP - 0.028
    for z in (1, -1): F = planks(k, [0, (top - DOWN) / 2, z * B], Y, Z * z, A, (top + DOWN) / 2, 3, 0.026, uneven=0.4, **wood); front = F if z > 0 else front
    for x in (1, -1): planks(k, [x * (A - 0.030), (top - DOWN) / 2, 0], Y, X * x, B - 0.028, (top + DOWN) / 2, 3, 0.026, uneven=0.4, **wood)
    # 两头外角各立一根方木，箱身的板钉在上头
    for x in (1, -1):
        for z in (1, -1): k.board([[x * (A - 0.055), -0.30, z * (B + 0.016)], [x * (A - 0.055), UP - 0.034, z * (B + 0.017)]], Z * z, 0.042, 0.034, ends=(hid(), sawn(bev=0.004)), **wood)
    k.board([[-A + 0.02, UP - 0.060, 0], [A - 0.02, UP - 0.060, 0]], Y, B - 0.02, 0.030, dens=0.15, cols=0, crack=0)      # 里头垫一层，缝里才不透光
    k.board([[-A + 0.02, -0.05, 0], [A - 0.02, -0.05, 0]], Y, B - 0.02, 0.030, dens=0.10, cols=0, crack=0)
    # 盖板：横着七块，宽窄不一，当中两块短一截，缺口里看得见黑的
    lid = planks(k, [0, UP, 0], X, Y, B + 0.030, A + 0.015, 7, 0.028, uneven=0.35, jig=0.005, tone=1.08, ends=lambda i: (sawn(slu=rng.uniform(-0.05, 0.05), bev=0.004), rot(0.035, 0.05, bev=0.006) if i == 4 else sawn(slu=rng.uniform(-0.05, 0.05), bev=0.004)), **{**wood, 'crack': 1.5, 'relief': 0.0016, 'chip': 0.010})
    clt = [k.board([[x, UP + 0.012, -B + 0.02], [x + rng.uniform(-0.006, 0.006), UP + 0.013, B - 0.015]], Y, 0.036, 0.026, ends=(sawn(bev=0.006, slu=0.1), sawn(bev=0.006, slu=-0.08)), **{**wood, 'tone': 0.92}) for x in (-A + 0.085, A - 0.080)]
    for p in lid:
        for s in (0.030, p['L'] - 0.030):
            k.nail(p, s + rng.uniform(-0.006, 0.006), rng.uniform(-0.02, 0.02), r=0.0062, run=0, rust=0.75)
    for p in clt:
        for s in (0.08, 0.36, 0.62, 0.86): k.nail(p, s + rng.uniform(-0.02, 0.02), rng.uniform(-0.008, 0.008), r=0.0066, run=0, rust=0.9)
    for p in front[1:]:
        for s in (0.055, 0.080, p['L'] - 0.080, p['L'] - 0.055): k.nail(p, s, rng.uniform(-0.4, 0.4) * p['nodes']['e1'][0], r=0.0060, run=0.07, rust=0.9)
    k.feat(lid[2], SPLIT, 0.75, 0.01, 1, 0.34, 0.0040, 0.014)
    # 绳子：竖着（顺长）一道，横着一道，在盖子上碰头，绕两圈打住
    h, e = UP + R * 0.80, B + 0.030 + R * 0.7
    lx = A + 0.015 + R * 0.7
    zc, xc = 0.03, 0.10
    long_ = [[-lx, -0.22, zc + 0.02], [-lx, UP - 0.012, zc + 0.02], [-lx + 0.012, h, zc + 0.018], [-A + 0.085, h + 0.027, zc + 0.012], [-A + 0.17, h, zc + 0.008], [xc - 0.05, h + 0.004, zc], [xc + 0.05, h + 0.004, zc - 0.004], [A - 0.17, h, zc - 0.012], [A - 0.080, h + 0.027, zc - 0.014], [lx - 0.012, h, zc - 0.016], [lx, UP - 0.012, zc - 0.018], [lx, -0.22, zc - 0.02]]
    k.rope(rounded(long_, 0.016, 0.010), R, cols=6, tol=0.0040)
    side_ = lambda s, x: [[x, -0.22, s * (B + 0.034 + R * 0.7)], [x, UP - 0.035, s * (B + 0.034 + R * 0.7)], [x, UP - 0.006, s * e], [x, h - 0.002, s * (e - 0.014)]]
    coil = wraps([xc - 0.030, h + 0.004, zc], X, R * 1.95, 2.5, R * 2.05, start=-np.pi / 2 - 0.4, rng=rng, wob=0.0012)
    coil[:, 1] = np.maximum(coil[:, 1], UP + R * 0.55)                 # 压在盖子上的那半圈是扁的
    near, far = side_(1, xc - 0.055), side_(-1, xc + 0.050)
    a, b = (coil, coil[::-1])
    q = np.concatenate([rounded(near + [[xc - 0.045, h + 0.004, 0.16]], 0.016, 0.010), a, rounded(far + [[xc + 0.040, h + 0.004, -0.10]], 0.016, 0.010)[::-1]])
    k.rope(q, R, cols=6, tol=0.0040)
    # 打完结剩下的两个头：一个短的翘着，一个长的搭过前沿垂进水里
    c = np.array([xc, h + R * 1.6, zc])
    k.rope([c + [0.01, -0.012, 0.01], c + [0.045, 0.006, 0.040], c + [0.085, 0.010, 0.050], c + [0.120, -0.006, 0.085], c + [0.140, -0.020, 0.130]], R * 0.96, cols=6, tol=0.0040, ends=(hid(), sawn(bev=0.002)))
    fray(k, c + [0.140, -0.020, 0.130], [0.02, -0.02, 0.05], R, l=0.085, spread=0.4)
    tail = [c + [-0.02, -0.010, 0.02], c + [-0.060, 0.008, 0.050], c + [-0.115, -0.018, 0.14], c + [-0.180, -0.026, 0.28], [xc - 0.225, h - 0.002, e - 0.03], [xc - 0.240, UP - 0.012, e + 0.012], [xc - 0.246, UP - 0.080, e + 0.020], [xc - 0.250, 0.040, e + 0.022], [xc - 0.262, -0.120, e + 0.030]]
    k.rope(tail, R * 0.96, cols=6, tol=0.0040, ends=(hid(), hid()))
    # 左头一只麻绳提手
    x = -A - 0.004
    H = [[x + 0.02, 0.070, 0.16], [x - 0.012, 0.072, 0.155], [x - 0.042, 0.050, 0.10], [x - 0.050, 0.038, 0.0], [x - 0.040, 0.046, -0.10], [x - 0.012, 0.070, -0.150], [x + 0.02, 0.070, -0.155]]
    k.rope(H, 0.0115, cols=5, tol=0.0035, ends=(hid(), hid()))
    k.pose(yaw=-16, pitch=-6.5, roll=6.0)
    k.water(0.0, scum=0.85, slime=1.0, wob=0.008, tide=0.035, stain=0.14)
    return k
