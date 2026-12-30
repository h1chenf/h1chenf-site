"""码头的根：四米一段，左头接土路，右头接木码头。靠水这边拿圆木头横着一根根摞起来挡土，外头打几根桩子顶着，转角处两边的木头咬着口；
挡土的木头烂断了一根，里头的土和石头漏出来，流到水边。土面踩得实实的，跟木码头接头的地方横着一根门槛木，当中让人踩凹了。没有砌石头。
y = 0 是人走的面，水在 -0.60。_a 木头，_b 土、泥和石头。"""
from quay import *
import silt

SIZE = 2048


def make():
    k = Kit('zc_dock_root', 263)
    k.floor, k.moss = -9.0, 1.0
    rng = k.rng
    q = dict(crack=1.9, soak=1.1, relief=0.0036, wander=0.012, tol=0.005, oil=0.0)
    # ---- 挡土的墙：四层横木头，粗细不一，右头伸出转角 ----
    Y, R = [-0.150, -0.335, -0.530, -0.735], [0.092, 0.098, 0.100, 0.108]
    walls = []
    for i, (y, r) in enumerate(zip(Y, R)):
        z = 1.035 + 0.018 * i
        x1 = (0.06, 0.24, 0.02, 0.18)[i]
        e = (sawn(bev=0.010, slu=0.12), rot(0.05, 0.05, bev=0.014), sawn(bev=0.012), axe(0.4, bev=0.012))[i]
        if i == 1:                                                       # 烂断的那根：中间空了半米
            walls.append(k.log([[-2.0, y, z], [-1.65, y - 0.004, z + 0.004], [-1.22, y - 0.030, z + 0.035]], [r, r, r * 0.94], ends=(sawn(), snap(0.20, 0.030, bev=0.008)), cols=13, **q))
            walls.append(k.log([[-0.74, y - 0.012, z + 0.012], [-0.3, y, z], [x1, y + 0.006, z - 0.006]], [r * 0.92, r, r], ends=(rot(0.09, 0.05, bev=0.016), e), cols=13, **q))
            continue
        sag = -0.018 if i == 0 else 0.0
        walls.append(k.log([[-2.0, y, z], [-1.0, y + sag, z + rng.uniform(-0.01, 0.014)], [x1, y + 0.004, z - 0.004]], [r * 0.98, r, r * 1.03], ends=(sawn(), e), cols=13, **q))
        k.feat(walls[-1], SPLIT, rng.uniform(0.7, 1.4), rng.uniform(1.2, 1.9), 0, rng.uniform(0.4, 0.8), 0.009, 0.030)
        k.feat(walls[-1], KNOT, rng.uniform(0.3, 1.7), rng.uniform(1.0, 2.1), 1, 0, rng.uniform(0.022, 0.034), rng.uniform(0.008, 0.016))
    k.feat(walls[0], BITE, 0.62, 1.2, 0, 0.16, 0, 0.026)
    # 转角：横过来的木头跟墙上的木头错开半层，咬着口，头朝着镜头
    for i, (y, r) in enumerate(((-0.245, 0.088), (-0.435, 0.094), (-0.635, 0.098))):
        x = -0.135 + rng.uniform(-0.012, 0.012)
        k.log([[x, y, -1.10], [x + 0.01, y - 0.004, 0.0], [x, y, 1.235 + (0.03, -0.02, 0.05)[i]]], [r, r, r * 1.02], ends=(sawn(), (axe(0.35, bev=0.010), sawn(bev=0.012, slu=0.1), rot(0.04, 0.05, bev=0.014))[i]), cols=14, cap=(0.4, 1.7), under=0.6, **q)
    # 外头打的桩，顶住墙：高矮不一，最右边那根高，拴过船
    stakes = []
    for x, z, top, r, lx, lz, e in ((-1.70, 1.245, 0.10, 0.060, 0.03, -0.06, axe(0.5, bev=0.008)), (-0.92, 1.285, -0.115, 0.066, -0.05, 0.05, rot(0.05, 0.04, bev=0.012)), (-0.36, 1.250, 0.52, 0.064, 0.06, -0.03, rot(0.06, 0.04, bev=0.012, hollow=0.03))):
        stakes.append(pile(k, x, z, top, r, lx, lz, e, deep=-1.7, cols=12, wander=0.009, tol=0.005))
    knob(k, stakes[2], (0.02, -1, 0.026), (0.40, 1, 0.022))
    k.feat(stakes[2], SPLIT, stakes[2]['L'] - 0.05, 1.7, 0, 0.5, 0.008, 0.026)
    w, f = girdle(k, stakes[2], upto(stakes[2], 0.20), 2.4, 0.026, 0.0125, start=2.4, n=16)
    e = w[-1]; t = unit(w[-1] - w[-2])
    k.rope(np.concatenate([w, [e + t * 0.04 + f[-1] * 0.005, e + t * 0.08 + f[-1] * 0.02 + [0, -0.12, 0], e + t * 0.08 + f[-1] * 0.03 + [0, -0.34, 0], e + t * 0.09 + f[-1] * 0.03 + [0, -0.56, 0.01]]]), 0.0125, cols=6, tol=0.005)
    # ---- 门槛木：架在转角上，当中踩凹了 ----
    sill = k.log([[-0.130, -0.075, -1.14], [-0.125, -0.070, 0.0], [-0.120, -0.074, 1.20]], [0.092, 0.096, 0.094], ends=(sawn(), sawn(bev=0.012, slv=0.1)), cols=15, cap=(0.4, 1.7), **q)
    k.feat(sill, BITE, 1.16, -np.pi / 2 if sill['nodes']['b'][0][1] < 0 else np.pi / 2, 0, 0.52, 0, 0.032); k.feat(sill, WORN, 1.16, np.pi / 2, 1, 0.5, 1.2, 0.002)
    # ---- 右半边：木码头 ----
    knob(k, pile(k, 1.36, 1.17, 0.30, 0.100, 0.04, 0.02, rot(0.06, 0.045, bev=0.012, hollow=0.05)), (0.10, 1, 0.034))
    pile(k, 1.28, -1.18, -0.30, 0.094, 0.0, 0.0, sawn())
    bear(k, 1.32, -1.40, 1.36, 0.085, tilt=0.006)
    run(k, [[-0.32, -0.176, 0.70], [0.8, -0.180, 0.73], [2.0, -0.172, 0.72]], [0.074, 0.078, 0.075], (sawn(), sawn()))
    run(k, [[-0.32, -0.174, -0.72], [0.9, -0.178, -0.75], [2.0, -0.172, -0.74]], [0.075, 0.076, 0.075], (sawn(), sawn()), dens=0.6)
    deck(k, -0.015, 2.0, {4: dict(e=rot(0.05, 0.05, bev=0.012)), 7: dict(max=0.99), 8: dict(max=0.99), 9: dict(max=0.99)})
    # ---- 土面上垫的两块旧板，半截踩进土里 ----
    earth = lambda x, z: -0.012 + 0.012 * np.sin(x * 2.9 + 1) * np.cos(z * 2.3) + 0.007 * np.sin(x * 7.1 - z * 4.0) - 0.022 * np.exp(-(z / 0.30) ** 2) - 0.05 * np.clip((np.abs(z + 0.02) - 0.86) / 0.18, 0, 1) ** 1.5 + 0.02 * np.exp(-((x + 0.24) / 0.10) ** 2)
    for x0, x1, z, hw, e, yw in ((-1.62, -0.24, -0.22, 0.105, (rot(0.05, 0.05, bev=0.010), sawn(bev=0.006)), 0.04), (-1.18, -0.21, 0.13, 0.092, (snap(0.16, 0.032, bev=0.006), sawn(bev=0.006)), -0.05)):
        xs = np.linspace(x0, x1, 4)
        p = k.board([[x, float(earth(x, z)) + 0.008 + 0.010 * (x - x0), z + yw * (x - x0) / (x1 - x0)] for x in xs], [rng.uniform(-0.02, 0.02), 1, rng.uniform(-0.02, 0.05)], hw, 0.036, ends=e, crack=1.7, soak=0.9, chip=0.013, rag=0.008, round=0.008, relief=0.0030, tol=0.004, under=0.2, tone=rng.uniform(0.95, 1.1))
        k.feat(p, WORN, p['L'] * 0.5, 0, 1, p['L'] * 0.42, 0.07, 0.003)
        for s in (0.10, p['L'] - 0.07):
            for u in (-0.05, 0.05): k.nail(p, s, u, r=0.0075, up=0.002, run=0.05, rust=1.0)
    # ---- 土 ----
    U, Z_ = np.linspace(-2.0, -0.13, 26), np.linspace(-1.12, 0.985, 22)
    P = [[x, float(earth(x, z)), z] for x in U for z in Z_]; m = len(Z_)
    k.sheet(P, [t for i in range(len(U) - 1) for j in range(m - 1) for t in ((i * m + j, i * m + j + 1, i * m + j + m), (i * m + j + 1, i * m + j + m + 1, i * m + j + m))], mat=0, dens=0.55, piece='_b')
    # 墙后头的土：从断了的缺口里漏出来，摊成一个扇面，雨水从上往下冲出几道细沟，脚下让水舔成一级一级的，再往外沉到水底
    n1, n2, n3 = silt._noise(np.random.default_rng(2631), 0.55, 3), silt._noise(np.random.default_rng(2632), 0.13, 2), silt._noise(np.random.default_rng(2633), 1.4, 2)
    GX, GZ = -0.98, 0.70                                                 # 土是从这儿往外撒的
    def spill(x, z):
        x, z = np.asarray(x, float), np.asarray(z, float)
        out = np.maximum(z - 0.86, 0)
        c = np.exp(-(np.abs((x - GX - 0.06 * out) / (0.25 + 0.42 * out)) ** 2.4))          # 越往外摊得越开
        a = np.interp(z, [0.80, 0.98, 1.16, 1.42, 1.85, 2.6], [-0.18, -0.30, -0.46, -0.60, -0.78, -1.25])
        b = np.interp(z, [0.80, 0.98, 1.16, 1.42, 1.85, 2.6], [-0.60, -0.655, -0.68, -0.74, -0.86, -1.25])
        wall = np.interp(z, [0.80, 0.87, 0.93, 0.99, 1.07], [-0.13, -0.20, -0.37, -0.53, -0.66]) + 0.018 * n1(x, z * 2)      # 缺口里头露出来的土壁，不然从缝里看见天
        b = np.maximum(b, b + (wall - b) * np.clip((0.62 - np.abs(x - GX)) / 0.12, 0, 1) * (z < 1.07))
        g = np.arctan2(x - GX, np.maximum(z - GZ, 0.02))
        r = np.hypot(x - GX, z - GZ)
        rill = np.abs(np.sin(g * 6.3 + 0.9 * n1(x, z) + 1.1)) ** 0.6 - 0.72                # 细沟：从缺口往外散，沟尖脊圆
        y = b + (a - b) * c + c * (0.020 * rill * np.clip(r / 0.5, 0.3, 1) + 0.016 * n1(z, x) + 0.007 * n2(x, z)) + (1 - c) * 0.012 * n1(x, z)
        w = y / 0.019 + 0.6 * n3(x, z); f = w - np.floor(w); t = np.clip((f - 0.5) / 0.18 + 0.5, 0, 1)
        k_ = (np.floor(w) + t * t * (3 - 2 * t) - 0.6 * n3(x, z)) * 0.019
        on = np.clip((-0.515 - y) / 0.03, 0, 1) * np.clip((y + 0.70) / 0.03, 0, 1) * (0.55 + 0.45 * np.tanh(2 * n1(x * 0.5, z)))
        y = y * (1 - on) + k_ * on
        return y - 0.40 * np.clip((x + 0.05) / 0.60, 0, 1) ** 1.5        # 转角外头落到水底下
    V_, f = silt.lay(spill, (-2.0, 0.55), (0.80, 2.0), n=700, grid=0.020, floor=WATER)
    k.sheet(V_, f, mat=0, dens=0.72, piece='_b', H=spill)
    # 漏出来的石头：半埋着，大的在缺口底下，滚得远的小。敲开的碎石，有棱
    for x, z, a, b, c, n, t in ((-1.10, 1.17, 0.125, 0.090, 0.085, 9, 0.62), (-0.80, 1.27, 0.088, 0.066, 0.060, 7, 0.54), (-1.34, 1.33, 0.070, 0.055, 0.050, 6, 0.58), (-0.97, 1.47, 0.105, 0.078, 0.062, 8, 0.50), (-0.56, 1.42, 0.056, 0.045, 0.042, 6, 0.60),
                                (-0.93, 1.06, 0.050, 0.040, 0.036, 6, 0.66), (0.16, 1.24, 0.125, 0.092, 0.080, 9, 0.56), (0.36, 1.46, 0.078, 0.060, 0.052, 6, 0.50)):
        y = float(spill(x, z)) if x < 0 else -0.68
        g = rng.uniform(-0.9, 0.9); d = np.array([np.cos(g), rng.uniform(-0.25, 0.25), np.sin(g)]) * a
        k.rock(np.array([x, y + c * 0.22, z]) - d, np.array([x, y + c * 0.22, z]) + d, [rng.uniform(-0.4, 0.4), 1, rng.uniform(0.0, 0.5)], b, c * 2, block=rng.uniform(3.4, 4.4), cut=rng.uniform(0.34, 0.46), n=n, soft=0.06, tone=t, piece='_b')
    k.water(WATER, scum=0.95, slime=1.0, wob=0.022, tide=0.15)
    return k
