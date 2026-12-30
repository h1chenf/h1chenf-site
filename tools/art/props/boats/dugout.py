"""独木舟：一整根弯弯的大树掏出来的，两头没掏空，船尾裂进来一道大口子，两只铁锔子、一块元宝木榫拉着；近镜头这边的口沿烂掉一截。
没人划了，拖上岸歪在两根圆木头上，肚子里积满了雨水，满到那个豁口，天光在里头亮一条；插着一根断了柄的短桨，船头还拴着半截绳子。
y = 0 是地面。_a 船和绳子，_b 桨，_c 垫在底下的两根圆木头。"""
from rig import *

SIZE = 1024


def make():
    k = Kit('zc_boat_dugout', 83)
    k.floor, k.moss = 0.0, 0.35
    rng = k.rng
    old = dict(oil=0.10, soak=1.0, crack=2.0, chip=0.016, relief=0.0032)
    near = np.pi + 0.52                                               # 船帮上朝着镜头的那一边
    # 树本来就弯，根那头粗；船头越来越细，翘起来一点
    b = k.trough([[-1.98, 0.320, 0.03], [-1.15, 0.285, -0.02], [-0.10, 0.268, 0.015], [0.95, 0.300, 0.030], [1.92, 0.470, -0.02]], [0, 1, 0],
                 [0.250, 0.298, 0.290, 0.262, 0.165], [0.112, 0.098, 0.086, 0.094, 0.100], 0.056, (0.34, 0.56),
                 ends=(rot(0.035, 0.07, bev=0.020, slv=-0.60), axe(0.30, bev=0.014, slv=-1.0)), cols=11, adze=0.0045, wander=0.017, tol=0.0045, under=0.4, **old)
    L = b['L']
    k.feat(b, SPLIT, -0.10, near, -1, 1.35, 0.0095, 0.032)
    k.feat(b, SPLIT, 2.75, near - 0.25, 0, 0.55, 0.006, 0.020); k.feat(b, SPLIT, L, np.pi / 2, 1, 0.60, 0.007, 0.025)
    k.feat(b, BITE, 1.62, 0, -1, 0.34, 0, 0.050); k.feat(b, BITE, 2.60, 0, -1, 0.13, 0, 0.022); k.feat(b, BITE, 2.35, 0, 1, 0.42, 0, 0.038)      # 口沿烂低了：近的这边两处，那边一处
    k.feat(b, KNOT, 1.45, near + 0.25, 1, 0, 0.034, 0.018); k.feat(b, KNOT, 3.02, near - 0.1, 1, 0, 0.026, 0.012); k.feat(b, KNOT, 2.35, near + 0.5, 1, 0, 0.020, 0.008)
    # ==== 歪过来，底下垫两根圆木头，两根都挨着 ====
    k.pose(yaw=10, roll=10.5)
    G = np.linspace(-np.pi, 0, 41)

    def skin(s, g, up=0.0):
        """船帮外皮上一点：顺着走到 s，绕到角度 g；还有那儿朝外是哪边"""
        o = np.zeros(1, np.float32)
        k._load().radii(b['id'], 1, F32([s]), F32([g]), o)
        r = float(o[0]) + up
        return k.spot(b, s, r * np.cos(g), r * np.sin(g)), unit(k.spot(b, s, np.cos(g), np.sin(g)) - k.spot(b, s, 0, 0))

    def low(x):
        s = float(np.interp(x, b['nodes']['c'][:, 0], b['nodes']['s']))
        return min(skin(s, g)[0][1] for g in G)
    x0, r0, x1, r1 = -1.08, 0.056, 1.10, 0.076
    for _ in range(3):
        k.pose(pitch=float(np.degrees(np.arctan((2 * (r1 - r0) + 0.004 - (low(x1) - low(x0))) / (x1 - x0)))))
    k.pose(shift=(0, 2 * r0 - 0.028 - low(x0), 0))
    for x, r_, yaw, dz in ((x0, r0, 0.10, 0.05), (x1, r1, -0.15, -0.03)):
        y = low(x) - r_ + 0.004
        k.log([[x - yaw * 0.62, y - 0.010, 0.60 + dz], [x, y, 0.0], [x + yaw * 0.62, y - 0.014, -0.56 + dz]], [r_ * 1.04, r_, r_ * 0.94], piece='_c', ends=(sawn(bev=0.006, slu=0.15), rot(0.03, 0.04, bev=0.008)), cols=11, wander=0.005, crack=1.7, soak=1.0, tol=0.004, cap=(1.6, 0.5), under=0.4)
    # ==== 裂口上的两只锔子、一块元宝榫：贴着船帮的弧面 ====
    for s, w in ((0.36, 0.20), (0.86, 0.17)):
        gs = np.linspace(near - w, near + w, 7) + rng.uniform(-0.03, 0.03)
        p, f = map(list, zip(*[skin(s, g, 0.0075) for j, g in enumerate(gs)]))
        q = [p[0] - f[0] * 0.028] + p + [p[-1] - f[-1] * 0.028]
        d0, d1 = unit(p[0] - p[1]), unit(p[-1] - p[-2])
        k.iron(q, [d0] + [unit(f[0] + d0)] + f[1:-1] + [unit(f[-1] + d1)] + [d1], 0.0085, 0.009, tol=0.002)
        for g in (gs[0], gs[-1]):
            k.feat(b, RUST, s, g, 1, 0.09, 0.012, 0.9)
    a0, f0 = skin(0.61, near - 0.18, 0.001); a1, f1 = skin(0.61, near + 0.18, 0.001); am, fm = skin(0.61, near, 0.005)
    k.board([a0, am, a1], [f0, fm, f1], [0.038, 0.017, 0.038], 0.030, ends=(sawn(bev=0.003), sawn(bev=0.003)), tone=1.35, oil=0.0, soak=0.6, crack=0.8, chip=0.005, round=0.003, tol=0.002, cols=1)
    # ==== 肚子里的雨水：满到豁口 ====
    S = np.linspace(0.36, L - 0.58, 26)
    n, o = b['nodes'], np.zeros((len(S), 2), np.float32)
    k._load().rims(b['id'], len(S), F32(S), o)
    y = min(float(k.spot(b, s, sg * np.sqrt(max(np.interp(s, n['s'], n['e1']) ** 2 - h ** 2, 0)), h)[1]) for s, q in zip(S, o) for sg, h in zip((-1, 1), q)) - 0.006
    lib_, P, W = k._load(), [], np.linspace(-1, 1, 7)
    for s in S:
        c = k.spot(b, s, 0, 0); ax = unit(np.cross([0, 1.0, 0], n['t'][int(s / L * (len(n) - 1))])) * -1
        # 从中间往两边找到帮子的里皮，再往木头里埋 6 毫米
        t = np.linspace(-0.34, 0.34, 273)
        q = np.array([[c[0] + ax[0] * w, y, c[2] + ax[2] * w] for w in t]); o = np.zeros(len(t), np.float32)
        lib_.solid(b['id'], len(t), F32(q), o)
        mid = len(t) // 2
        lo, hi = mid, mid
        while lo > 0 and o[lo] > 0: lo -= 1
        while hi < len(t) - 1 and o[hi] > 0: hi += 1
        a_, b_ = t[lo] - 0.006, t[hi] + 0.006
        P += [[c[0] + ax[0] * (a_ + (b_ - a_) * (w + 1) / 2), y, c[2] + ax[2] * (a_ + (b_ - a_) * (w + 1) / 2)] for w in W]
    m = len(W)
    k.sheet(P, [t for i in range(len(S) - 1) for j in range(m - 1) for t in ((i * m + j, i * m + j + 1, i * m + j + m), (i * m + j + 1, i * m + j + m + 1, i * m + j + m))], mat=1, dens=0.7)
    # ==== 短桨：柄断了，头泡在水里，搭在口沿上 ====
    c = k.spot(b, L * 0.40, 0.02, -0.06); r = k.spot(b, L * 0.40 + 0.62, 0.262, 0.112)
    d = unit(r - c)
    k.log([c + d * 0.36, r, r + d * 0.46], [0.0170, 0.0165, 0.0155], piece='_b', ends=(hid(), snap(0.09, 0.009, bev=0.004)), cols=8, wander=0.002, crack=1.0, oil=0.2, tol=0.002)
    k.board([c + d * -0.05, c + d * 0.20, c + d * 0.48], unit(np.cross(d, [0.2, 0.1, 1.0])), [0.052, 0.070, 0.028], [0.012, 0.018, 0.028], piece='_b', ends=(rot(0.02, 0.03, bev=0.005), sawn()), crack=1.3, oil=0.1, chip=0.007, tol=0.003)
    # ==== 船头的绳子：绕三道，断头拖在地上 ====
    at = k.spot(b, L - 0.33, 0, 0); ax = b['nodes']['t'][int(np.argmin(np.abs(b['nodes']['s'] - (L - 0.33))))].astype(float)
    p = lash(k, [b], at, ax, 2.62, 0.023, 0.0105, start=1.886, n=22)               # 平的甲板上绳子是贴着的，只有绷过棱的地方悬一点
    e = p[-1]; o = unit(e - at)
    tail = np.array([e + o * 0.010 + [0.008, -0.05, 0.002], e + o * 0.012 + [0.018, -0.105, 0.010]])
    x, z = tail[-1][0], tail[-1][2]                                   # 垂到地上是软软地弯过去的，不是折个直角
    g_ = np.array([[x + 0.010, 0.115, z + 0.012], [x + 0.024, 0.062, z + 0.024], [x + 0.052, 0.026, z + 0.040], [x + 0.100, 0.011, z + 0.060], [x + 0.170, 0.008, z + 0.072], [x + 0.250, 0.009, z + 0.058], [x + 0.325, 0.008, z + 0.018], [x + 0.375, 0.010, z - 0.040]])
    assert tail[-1][1] > 0.14, tail
    k.rope(np.concatenate([p, tail, g_]), 0.0105, cols=6, tol=0.004)
    fray(k, g_[-1], g_[-1] - g_[-2], 0.0105, l=0.075, spread=0.42, sag=0.45)
    return k
