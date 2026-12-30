"""独木舟：一整根大树掏的，两头没掏空，砍成平的、斜的。年头久了从船尾裂进来一道大口子，拿两只铁锔子、一块元宝木榫拉着；近镜头这边的口沿烂掉一截。
没人划了，拖上岸歪着，肚子里积着雨水，插着一根断了的短桨。y = 0 是地面。_a 船，_b 桨，_c 垫在底下的两根圆木头。"""
from hull import *

SIZE = 1024


def make():
    k = Kit('zc_boat_dugout', 83)
    k.floor, k.moss = 0.0, 0.7
    rng = k.rng
    old = dict(oil=0.10, soak=1.0, crack=2.0, chip=0.016, relief=0.0032)
    # 树本来就有点弯，根那头粗
    b = k.trough([[-1.96, 0.335, 0.02], [-1.10, 0.285, -0.025], [0.0, 0.272, 0.010], [1.05, 0.298, 0.035], [1.90, 0.372, -0.01]], [0, 1, 0],
                 [0.262, 0.292, 0.284, 0.266, 0.215], [0.115, 0.095, 0.085, 0.092, 0.130], 0.058, (0.36, 0.50),
                 ends=(rot(0.035, 0.07, bev=0.020, slv=-0.55), axe(0.22, bev=0.016, slv=-1.15)), cols=11, adze=0.0045, wander=0.016, tol=0.0045, dens=1.0, under=0.35, **old)
    L = b['L']
    k.feat(b, SPLIT, 2.9, -0.55, 0, 0.60, 0.006, 0.020)
    k.feat(b, BITE, 2.62, 0.32, 0, 0.42, 0, 0.060); k.feat(b, BITE, 1.05, 2.9, 0, 0.22, 0, 0.040)
    k.feat(b, KNOT, 1.62, -0.75, 1, 0, 0.034, 0.018); k.feat(b, KNOT, 3.05, -2.4, 1, 0, 0.026, 0.012); k.feat(b, KNOT, 0.62, -0.2, 1, 0, 0.020, 0.008)
    # 船头那截没掏的木头上凿了个眼，穿缆绳用的；边上叫绳子勒出一道
    k.feat(b, GROOVE, L - 0.24, 1.57, 0, 0, 0.030, 0.007)
    # ==== 歪过来，船头架得高一点 ====
    T = k.pose(yaw=12, pitch=3.4, roll=15.0, shift=(0.0, 0.075, 0.0))
    # 裂口上的两只锔子、一块元宝榫：贴着船帮的弧面
    n = b['nodes']
    def skin(s, g, up=0.0):
        """船帮外皮上一点：顺着走到 s，绕到角度 g"""
        L_ = k._load(); o = np.zeros(1, np.float32)
        L_.radii(b['id'], 1, F32([s]), F32([g]), o)
        r = float(o[0]) + up
        return k.spot(b, s, r * np.cos(g), r * np.sin(g)), unit(k.spot(b, s, np.cos(g), np.sin(g)) - k.spot(b, s, 0, 0))
    for s, w in ((0.30, 0.20), (0.74, 0.17)):
        gs = np.linspace(-0.62 - w, -0.62 + w, 7)
        p, f = zip(*[skin(s + rng.uniform(-0.004, 0.004), g, 0.004) for g in gs])
        p, f = list(p), list(f)
        q = [p[0] - f[0] * 0.028] + p + [p[-1] - f[-1] * 0.028]
        d0, d1 = unit(p[0] - p[1]), unit(p[-1] - p[-2])
        k.iron(q, [d0] + [unit(f[0] + d0)] + f[1:-1] + [unit(f[-1] + d1)] + [d1], 0.0095, 0.009, tol=0.002)
        for g in (gs[0], gs[-1]):
            k.feat(b, RUST, s, g, 1, 0.09, 0.012, 0.9)
    k.feat(b, SPLIT, -0.06, -0.62, -1, 1.25, 0.0085, 0.030)
    a0, f0 = skin(0.52, -0.62 - 0.17, -0.004); a1, f1 = skin(0.52, -0.62 + 0.17, -0.004); am, fm = skin(0.52, -0.62, 0.0)
    k.board([a0, am, a1], [f0, fm, f1], [0.036, 0.017, 0.036], 0.030, ends=(sawn(bev=0.003), sawn(bev=0.003)), tone=1.35, oil=0.0, soak=0.6, crack=0.8, chip=0.005, round=0.003, tol=0.002, cols=1)
    # 肚子里的雨水：平的，边埋在帮子里
    y = float(k.spot(b, L * 0.46, 0.02, -0.105)[1])
    P = []
    for s in np.linspace(0.42, L - 0.62, 14):
        c = k.spot(b, s, 0, 0); ax = unit(np.cross([0, 1.0, 0], n['t'][int(s / L * (len(n) - 1))]))
        lo, hi = -0.235, 0.235
        P += [[c[0] + ax[0] * w, y, c[2] + ax[2] * w] for w in np.linspace(lo, hi, 4)]
    f = [t for i in range(13) for j in range(3) for t in ((i * 4 + j, i * 4 + j + 1, i * 4 + j + 4), (i * 4 + j + 1, i * 4 + j + 5, i * 4 + j + 4))]
    k.sheet(P, f, mat=1, dens=0.6)
    # 短桨：柄断了，泡在水里，头搭在口沿上
    c = k.spot(b, L * 0.40, 0.0, -0.10); r, fr = skin(L * 0.40 + 0.95, 0.42, 0.012)
    d = unit(r - c)
    k.log([c + d * 0.42, r, r + d * 0.42], [0.0165, 0.0165, 0.0155], piece='_b', ends=(hid(), worn(0.09, 0.009)), cols=8, wander=0.002, crack=1.0, oil=0.2, tol=0.002)
    k.board([c + d * -0.05, c + d * 0.22, c + d * 0.52], unit(np.cross(d, [0.2, 0.1, 1.0])), [0.052, 0.068, 0.030], [0.012, 0.018, 0.026], piece='_b', ends=(rot(0.02, 0.03, bev=0.005), sawn()), crack=1.3, oil=0.1, chip=0.007, tol=0.003)
    # 垫在底下的两根圆木头，拖船用的滚子
    for x, dz, r_, yaw in ((-1.05, 0.05, 0.062, 0.10), (1.12, -0.04, 0.055, -0.16)):
        k.log([[x - yaw * 0.62, r_ - 0.022, 0.66 + dz], [x, r_ - 0.018, 0.0], [x + yaw * 0.62, r_ - 0.024, -0.60 + dz]], [r_ * 1.05, r_, r_ * 0.94], piece='_c', ends=(sawn(bev=0.006, slu=0.15), rot(0.03, 0.04, bev=0.008)), cols=11, wander=0.006, crack=1.7, soak=1.0, tol=0.004, cap=(1.6, 0.5), under=0.4)
    return k


worn = lambda d, b, **q: snap(d, b, bev=0.004, **q)
