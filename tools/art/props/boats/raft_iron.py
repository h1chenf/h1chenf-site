"""漂着的包铁小箱：最小也最沉，厚板，三道铁箍、箱角包铁，盖上一只铁环。东西全压在右前那只角上，那只角快没进水里了，后头翘着。
出文件时水面是 y = 0，箱子歪着漂；踩上去怎么放平、怎么沉，看 stage/afloat.gd。"""
from trunks import *

SIZE = 1024
A, B, UP, DOWN = 0.40, 0.30, 0.140, 0.31


def make():
    k = Kit('zc_raft_iron', 63)
    k.moss = 0.35; k.deep = -0.12; k.lift, k.airy = 4.2, 0.60                       # 盖子伸出来，正面全在檐底下，比别的几口再提一点
    rng = k.rng
    wood = dict(crack=1.1, chip=0.006, round=0.005, oil=0.45, soak=1.0, tone=0.86)
    seam = UP - 0.066                                                  # 盖子和箱身分开的那道缝
    for z in (1, -1):
        planks(k, [0, (seam - DOWN) / 2, z * B], Y, Z * z, A, (seam + DOWN) / 2 - 0.002, 2, 0.032, **wood)
        planks(k, [0, (UP - 0.030 + seam) / 2, z * B], Y, Z * z, A, (UP - 0.030 - seam) / 2 - 0.002, 1, 0.032, uneven=0, **wood)
    for x in (1, -1):
        planks(k, [x * A, (seam - DOWN) / 2, 0], Y, X * x, B - 0.033, (seam + DOWN) / 2 - 0.002, 2, 0.032, **wood)
        planks(k, [x * A, (UP - 0.030 + seam) / 2, 0], Y, X * x, B - 0.033, (UP - 0.030 - seam) / 2 - 0.002, 1, 0.032, uneven=0, **wood)
    cap = planks(k, [0, UP, 0], -Z, Y, A + 0.010, B + 0.010, 2, 0.034, uneven=0.2, **{**wood, 'crack': 0.9, 'relief': 0.0012})
    k.feat(cap[0], WORN, 0.42, 0, 1, 0.16, 0.08, 0.5)
    for x, l, d in ((-0.06, 0.05, 0.008), (0.33, 0.025, 0.007)): nick(k, cap[0], [x, UP, B + 0.01], l, d)
    k.board([[-A + 0.02, seam - 0.012, 0], [A - 0.02, seam - 0.012, 0]], Y, B - 0.025, 0.030, dens=0.15, cols=0, crack=0)      # 里头垫一层，缝里才不透光
    # 铁箍：两道横的，从前头翻过盖子到后头；一道顺长的压在盖子当中
    o = 0.0035
    for x in (-0.235, 0.225):
        band(k, [[x, -0.20, B + o], [x, UP - 0.040, B + o], [x, UP - 0.030, B + 0.010 + o], [x, UP + o, B + 0.010 + o], [x, UP + o, -B - 0.010 - o], [x, UP - 0.034, -B - 0.010 - o], [x, UP - 0.044, -B - o], [x, -0.14, -B - o]], X, [x, 0, 0], 0.0230, 0.0065, wob=0.002, mat=2)
        for z in (0.24, 0.02, -0.21):
            i = min(range(2), key=lambda j: abs(cap[j]['nodes']['c'][:, 2].mean() - z)); s, u, _ = k.inside(cap[i], [x, UP, z]); k.nail(cap[i], s, u, r=0.0105, up=0.0085, run=0, rust=0)
    # 铆钉：蘑菇头，露在铁箍外头
    def stud(at, out, r=0.0095):
        at, out = np.array(at, float), np.array(out, float)
        k.iron([at - out * 0.002, at + out * 0.0045, at + out * 0.0085], [0, 0, 1.0] if abs(out[2]) < 0.5 else X, [r, r * 0.92, r * 0.5], [2 * r, 1.84 * r, r], round=r * 0.55, tol=0.0025, mat=3, ends=(hid(), sawn(bev=0.001)))
    for x in (-0.235, 0.225):
        for z in (0.24, 0.02, -0.21): stud([x + rng.uniform(-0.003, 0.003), UP + 0.0055, z], Y)
        for y in (0.085, 0.030): stud([x, y, B + 0.0060], Z)
    # 箱角包铁
    for x in (1, -1):
        for z in (1, -1): corner(k, [x * (A + 0.011), UP + 0.0005, z * (B + 0.011)], -X * x, -Y, -Z * z, l=0.085 if x * z > 0 else 0.080, w=0.019)
    # 盖上的铁环，倒向右边；左头箱帮上也有一只，垂着
    eye(k, [-0.075, UP, 0.0], Y, X, half=0.0085, wide=0.020, high=0.027, mat=3)
    ring(k, [-0.075 + 0.050, UP + 0.0145, 0.004], [0.15, 0.985, 0.03], 0.050, half=0.0075, thick=0.0150, down=(1.0, -0.15, 0), mat=3)
    eye(k, [-A, 0.070, 0.0], -X, Y, half=0.0080, wide=0.020, high=0.027, mat=3)
    ring(k, [-A - 0.026, 0.030, 0.0], [-0.96, 0.25, 0], 0.044, half=0.0072, thick=0.0144, mat=3)
    # 锁：前脸正中一块铁片、一只断了的锁鼻
    k.iron([[0.0, seam - 0.045, B + 0.002], [0.0, seam + 0.030, B + 0.002]], Z, 0.036, 0.006, tol=0.002, mat=2)
    eye(k, [0.0, seam - 0.010, B + 0.004], Z, X, half=0.0065, wide=0.014, high=0.020, mat=3)
    k.pose(yaw=20, pitch=-8.0, roll=6.5)
    k.water(0.0, scum=0.8, slime=1.0, wob=0.007, tide=0.030, stain=0.12)
    return k
