"""漂着的皮条箱：盖子像盒盖一样整个套在外头，两道皮条。左边那道松开了，弹起来拱着，从左头搭下去，皮条头漂在水上；右头一只皮提手翘着。
影子就认这道拱：箱子放得平平的，别的漂箱子才是斜着的。
_a 箱子，_b 漂在水上的皮条头。出文件时水面是 y = 0，箱子歪着漂；踩上去怎么放平、怎么沉，看 stage/afloat.gd。"""
from trunks import *

SIZE = 1024
A, B, UP, DOWN = 0.56, 0.41, 0.180, 0.42                             # 半长、半宽、露出来多高、水底下多深


def make():
    k = Kit('zc_raft_strap', 61)
    k.moss = 0.40; k.deep = -0.24; k.lift, k.airy = 3.1, 0.47
    rng = k.rng
    wood = dict(crack=1.3, chip=0.006, round=0.005, oil=0.25, soak=1.0)
    lid, rim = 0.078, 0.016                                           # 盒盖的边多深、比箱身宽出多少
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
    o = 0.004; LIP = UP - lid - 0.024                                 # LIP：盖沿的底边，皮条要先绕出来再往上走
    OFF, END = [-A - rim - 0.008, UP + 0.006, -0.070], [-0.594, 0.060, -0.058]                     # 松开的那道从左头哪儿搭下去、哪儿碰到水
    # 还扣着的那道：从后头翻过盖子下来，穿进铁扣，压着底下那根梁出来，头垂着泡在水里；底下半条从水里上来，拴在铁扣上
    x, fz, by = 0.270, B + rim + o, 0.137                             # by：铁扣当中多高
    band(k, [[x, -0.14, -B - o], [x, LIP - 0.016, -B - o], [x, LIP + 0.001, -B - rim - o], [x, UP + o, -B - rim - o], [x, UP + o, fz], [x, by + 0.020, fz], [x, by, fz + 0.003], [x, by - 0.026, fz + 0.0200], [x + 0.002, by - 0.052, fz + 0.0195], [x + 0.005, 0.030, fz + 0.010], [x + 0.010, -0.026, fz + 0.014]],
         X, [x, 0, 0], 0.022, 0.0080, True, wob=0.002, fine=0.010, ends=(hid(), sawn(slu=0.55, bev=0.002)))
    band(k, [[x, by - 0.020, fz + 0.002], [x, LIP + 0.001, fz], [x, LIP - 0.016, B + o], [x, -0.20, B + o]], X, [x, 0, 0], 0.0205, 0.0080, True, fine=0.010, ends=(hid(), hid()))
    buckle(k, [x, by, fz + 0.005], Z, Y, over=0.004)
    # 松开的那道是整整一条：贴着后墙上来，到后沿没有折过去，自己弹起来，一边拱一边往左拧，落在盖子左头，再从左边那头搭下去。拱在人走的那条线后头，脚碰不着
    wall = [[-0.255, -0.14, -B - o], [-0.255, LIP - 0.016, -B - o], [-0.255, LIP + 0.001, -B - rim - o], [-0.255, UP - 0.006, -B - rim - o]]
    arch = [[-0.258, UP + 0.058, -0.402], [-0.278, UP + 0.126, -0.328], [-0.330, UP + 0.158, -0.248], [-0.402, UP + 0.126, -0.182], [-0.462, UP + 0.050, -0.138], [-0.510, UP + 0.008, -0.108], [-0.552, UP + 0.006, -0.086], OFF, [-0.592, UP - 0.046, -0.062], END]
    Q = rounded(wall + arch, [0.012] * 4 + [0.05] * len(arch), 0.014); f = unit(np.gradient(Q, axis=0))
    up = int(np.argmax(Q[:, 1] > UP + 0.03)); off = int(np.argmin(np.linalg.norm(Q - OFF, axis=1))); i = np.arange(len(Q))[:, None]
    h = unit(f * [1, 0, 1] + 1e-6); w0, w1 = np.clip((up + 6 - i) / 6.0, 0, 1), np.clip((i - off + 12) / 10.0, 0, 1); h = unit(h * (1 - w0) * (1 - w1) + Z * w0 - X * w1)      # 直上直下的那两截没有朝向：后墙上当它朝镜头，左头当它朝左
    s = unit(np.cross(Y, h)); F = unit(np.cross(f, s))
    k.strap(Q, F, 0.022, 0.0080, piece='_a', ends=(hid(), hid()))
    # 右头的皮提手，翘着
    grip(k, [A + rim, UP - 0.050, 0.0], X, Z, Y, droop=0.012)
    # 锁片：盖沿上垂下来的一条铁舌头，下头往外翘一点，好抠
    k.iron(rounded([[0.0, UP - 0.012, B + rim + 0.0026], [0.001, 0.110, B + rim + 0.0028], [0.002, 0.078, B + rim + 0.0050], [0.003, 0.062, B + rim + 0.0140]], 0.02, 0.004), Z, 0.026, 0.0055, tol=0.0012, mat=2, fine=0.006)
    for x in (-0.013, 0.014): stud(k, [x, UP - 0.028, B + rim + 0.0050], Z, 0.0055)
    for p in cap:
        for s in (0.035, p['L'] * 0.5, p['L'] - 0.035):
            for u in (-0.6, 0.55): k.nail(p, s + rng.uniform(-0.01, 0.01), u * p['nodes']['e1'][0], r=0.0058, run=0, rust=0.7)
    for p in [front] + side:
        for s in (0.05, p['L'] - 0.05):
            for u in (-0.022, 0.026): k.nail(p, s + rng.uniform(-0.006, 0.006), u, r=0.0058, run=0.05, rust=0.9)
    k.feat(cap[1], SPLIT, 0.30, 0.02, 1, 0.42, 0.0035, 0.012); k.feat(cap[1], WORN, 0.60, 0, 1, 0.20, 0.10, 0.55)
    for x, l, d in ((-0.47, 0.030, 0.008), (0.03, 0.075, 0.011), (0.50, 0.040, 0.013)): nick(k, cap[0], [x, UP, B + rim], l, d)
    for p in cap + [front]: k.feat(p, WORN, k.inside(p, [-0.255, UP, B])[0], 0, 1, 0.017, 1.0, 0.60)      # 皮条压了多少年的那一道，比旁边新
    nick(k, cap[0], [-0.255, UP, B + rim], 0.026, 0.005)
    pose = k.pose(yaw=12, pitch=1.5, roll=7.5)                        # 平着漂：跟绳捆箱都歪一头的话，涂黑了翻个面就是同一口
    # 漂在水上的皮条头：接着垂下来的那截，平着躺在水面上，拐一道弯
    e = pose(END); W = [e, e + [-0.004, -0.040, 0.004], [e[0] - 0.040, 0.008, e[2] + 0.018], [e[0] - 0.090, 0.004, e[2] + 0.050], [e[0] - 0.180, 0.003, e[2] + 0.060], [e[0] - 0.265, 0.002, e[2] + 0.020], [e[0] - 0.350, -0.002, e[2] + 0.050]]
    Q = rounded(W, 0.05, 0.014); f = unit(np.gradient(Q, axis=0)); up = np.linspace(0, 1, len(Q))[:, None]; up = np.clip((up - 0.10) / 0.12, 0, 1)
    F0 = pose.R @ np.array([-1.0, 0.1, 0]); F = unit(F0 * (1 - up) + np.array([0, 1.0, 0.05]) * up); F = unit(F - f * (F * f).sum(1, keepdims=True))
    k.strap(Q, F, 0.022, 0.0080, piece='_b', ends=(hid(), sawn(slu=0.5, bev=0.002)))
    k.water(0.0, scum=0.8, slime=1.0, wob=0.008, tide=0.035, stain=0.14)
    return k
