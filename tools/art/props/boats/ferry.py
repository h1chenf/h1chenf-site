"""篙钉住的渡船：平底、方头，船头甲板上一个眼，篙从眼里插到河底，船就钉在那儿不走。用了几十年，补过一块板，打过锔子。
_a 船身，_b 篙和绳子，_c 长桨（搁在船尾，出去一截）。出文件时水面是 y = 0，吃水 0.13。"""
from hull import *
from rig import fray

SIZE = 2048


def build():
    k = Kit('zc_boat_ferry', 11)
    k.floor, k.moss, k.origin = 0.13, 0.55, (0, 0.13, 0); k.thrift = 1.15
    k.water(0.13, scum=0.85, slime=1.0, wob=0.010, tide=0.035, stain=0.30)
    k.water(0.225, now=False, scum=0.8, slime=0.0, wob=0.010, tide=0.0)          # 载着人的时候吃水深：上头还有一道旧的，两道当中糊着干泥
    h = Hull([(-2.10, 0.095, 0.38), (-1.45, 0.012, 0.455), (-0.1, 0.0, 0.48), (1.30, 0.012, 0.445), (2.08, 0.115, 0.31)],
             [(-2.58, 0.555, 0.42), (-1.45, 0.478, 0.575), (-0.1, 0.455, 0.625), (1.30, 0.490, 0.565), (2.58, 0.650, 0.33)], thick=0.030)
    rng = k.rng
    wet = dict(oil=0.46, soak=0.8)
    # 船帮：一边三条，宽窄不一；近镜头这边的中间那条是两截接起来的（斜口对接）
    g1, g2 = (lambda t: 0.36 + 0.03 * np.sin(t * 5)), (lambda t: 0.70 - 0.035 * np.sin(t * 4 + 1))
    zero, one = (lambda t: 0.0), (lambda t: 1.0)
    for z in (1, -1):
        near = z > 0
        a = h.strake(k, zero, g1, z, lift=0.000, flags=1, putty=0.75, ends=(sawn(bev=0.004), sawn(bev=0.004)), crack=0.8, **wet)
        if near:
            b1 = h.strake(k, g1, g2, z, t1=0.60, lift=0.004, flags=3, putty=0.8, ends=(sawn(), sawn(slu=1.35, bev=0.003)), tone=1.12, crack=1.3, oil=0.46, soak=0.25)
            b2 = h.strake(k, g1, g2, z, t0=0.60 - 0.0035, lift=0.0015, flags=3, putty=0.8, ends=(sawn(slu=-1.35, bev=0.003), sawn()), tone=0.90, crack=1.0, oil=0.46, soak=0.25)
        else:
            b1 = b2 = h.strake(k, g1, g2, z, lift=0.003, flags=3, putty=0.7, **wet)
        c = h.strake(k, g2, one, z, lift=0.001, flags=2, putty=0.7, crack=1.4, rag=0.004, oil=0.42)
        if near:
            strakes = (a, b1, b2, c)
            for p, st in ((b1, 0.12), (b2, 0.22), (c, 0.16)):
                w = p['nodes']
                seam_plugs(k, p, (w['s'], -w['e0'] + 0.034), start=st, full=0.62)
    a, b1, b2, c = strakes
    # 船底：四条长板，看不见多少，只在两头翘起来的地方露一点
    for i in range(4):
        t = np.linspace(0, 1, 60)
        q = h.side(t, 0.0)
        w0, w1 = -1 + i / 2, -1 + (i + 1) / 2
        p = np.stack([q[:, 0], q[:, 1] + 0.015, q[:, 2] * (w0 + w1) / 2], 1)
        k.board(p, [0, -1, 0], (q[:, 2] / 4 + 0.002, q[:, 2] / 4 + 0.002), 0.03, oil=0.3, dens=0.45, crack=0.5)
    # 船舷外头对半劈的大木头，两头伸出去一截，是全船最粗的一笔
    for z in (1, -1):
        r = h.rail(k, z, r=0.050, past=(0.11, 0.13), ends=(rot(0.018, 0.05, bev=0.012), sawn(bev=0.012, slu=0.12)) if z > 0 else (sawn(bev=0.012), rot(0.012, 0.05)), oil=0.30, crack=2.0, round=0.009, chip=0.014, tone=1.18)
        if z > 0:
            rail = r
            k.feat(r, GROOVE, 4.35, 0, 0, 0, 0.022, 0.006)          # 系绳子勒出来的
            k.feat(r, SPLIT, 1.45, -0.62, 0, 0.62, 0.0055, 0.016); k.feat(r, SPLIT, 3.35, -0.35, 0, 0.45, 0.0045, 0.014); k.feat(r, SPLIT, 0.02, -0.9, 0, 0.55, 0.006, 0.018)
            k.feat(r, KNOT, 2.55, -0.75, 1, 0, 0.017, 0); k.feat(r, KNOT, 0.95, -1.9, 1, 0, 0.013, 0)
            for s in np.arange(0.35, r['L'] - 0.2, 0.62):
                k.nail(r, s + rng.uniform(-0.05, 0.05), -np.pi / 2 + rng.uniform(-0.15, 0.25), r=0.0085, up=0.003, run=0.05, rust=0.9)
    # 船头船尾的封板：三块横着叠起来
    for end_, t, n in ((1, 1.0, 3), (-1, 0.0, 3)):
        lo, hi = h.side(t, 0.0), h.side(t, 1.0)
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            c0, c1 = lo + (hi - lo) * f0, lo + (hi - lo) * f1
            m, half = (c0 + c1) / 2, np.linalg.norm((c1 - c0)[:2]) / 2
            up = unit(np.array([*(c1 - c0)[:2], 0]))
            face = np.array([up[1], -up[0], 0]) * end_
            m = m - face * 0.012
            sl = (c1[2] - c0[2]) / (2 * half) * np.sign(np.cross(face, [0, 0, 1.0]) @ up)
            k.board([[m[0], m[1], -m[2]], [m[0], m[1], m[2]]], face, half + 0.002, 0.03, ends=(sawn(slu=-sl), sawn(slu=-sl)), flags=3, putty=0.6, **wet)
    # 隔舱板和横肋
    for x, kind in ((-1.62, 'b'), (-0.86, 'r'), (-0.12, 'b'), (0.66, 'r'), (1.42, 'b')):
        if kind == 'b':
            for y, hw in ((0.12, 0.10), (0.305, 0.088)):
                h.cross(k, x, y, hw, 0.030, [-1.0, 0, 0], oil=0.7, dens=0.7)
        else:
            h.cross(k, x, 0.055, 0.032, 0.05, [-1.0, 0, 0], oil=0.7, dens=0.6)
            for z in (1, -1):
                t = [h.t_at(x, g) for g in (0.02, 0.5, 0.97)]
                q = np.array([h.side(np.array(tt), g, z) - h.out(np.array(tt), g, z) * 0.052 for tt, g in zip(t, (0.02, 0.5, 0.97))])
                k.board(q + [0, 0.02, 0], [-1.0, 0, 0], 0.024, 0.045, ends=(sawn(), rot(0.012, 0.03)), oil=0.6, dens=0.7)
    # 舱里的铺板，掀掉了一块，看得见舱底的水
    xs = np.linspace(-1.60, 1.40, 13)
    for i, (x0, x1) in enumerate(zip(xs[:-1], xs[1:])):
        if i == 7: continue
        w = float(np.interp((x0 + x1) / 2, [-1.6, -0.1, 1.4], [0.50, 0.555, 0.49]))
        yaw = rng.uniform(-0.012, 0.012); y = 0.385 + rng.uniform(-0.005, 0.005) + 0.012 * abs(i - 6) / 6
        c_ = (x0 + x1) / 2
        k.board([[c_ - yaw, y, -w], [c_ + yaw, y, w]], [0, 1, 0], (x1 - x0) / 2 - 0.003, 0.026, ends=(sawn(slu=rng.uniform(-0.05, 0.05)), sawn(slu=rng.uniform(-0.05, 0.05))), oil=0.15, crack=1.2, chip=0.008, dens=0.85)
    # 舱底积的雨水
    t = np.linspace(0.06, 0.94, 25)
    q = h.side(t, 0.36)
    v = np.concatenate([np.stack([q[:, 0], np.full(25, 0.165), q[:, 2] * s], 1) for s in (-0.97, 0.97)])
    k.sheet(v, [(i, i + 25, i + 1) for i in range(24)] + [(i + 1, i + 25, i + 26) for i in range(24)], mat=1, dens=0.35)
    # 甲板
    fore = h.deck(k, 1.44, 2.56, 8, thick=0.028, up=0.018, oil=0.10, crack=1.8, chip=0.012, round=0.007, relief=0.0024)
    aft = h.deck(k, -2.56, -1.64, 6, thick=0.028, up=0.016, oil=0.12, crack=1.7, chip=0.012, round=0.007, relief=0.0024)
    for p in fore + aft:
        for u in (-0.35, 0.3):
            for s in (0.045, p['L'] - 0.045):
                k.nail(p, s + rng.uniform(-0.008, 0.008), u * p['nodes']['e1'][0] * 1.6 + rng.uniform(-0.006, 0.006), r=0.0060, run=0.0, rust=0.55)
    # 肋骨、隔舱板那儿的钉子：一竖排一竖排，往下淌锈
    for x in (-1.62, -0.86, -0.12, 0.66, 1.42):
        for p in (a, b1, b2, c):
            n = p['nodes']
            if not n['c'][0, 0] + 0.08 < x < n['c'][-1, 0] - 0.08: continue
            s = float(np.interp(x, n['c'][:, 0], n['s']))
            for u in (-0.42, 0.45):
                k.nail(p, s + rng.uniform(-0.012, 0.012), u * float(np.interp(s, n['s'], n['e1'])) + rng.uniform(-0.008, 0.008), r=rng.uniform(0.0052, 0.0068), up=0.0012, run=rng.uniform(0.05, 0.13), rust=rng.uniform(0.5, 1.0))
    # 补过的地方：中间那条裂了，三只锔子拉住；尾上钉了一块补板，四边抹着灰
    s0 = 2.02
    k.feat(b1, SPLIT, s0, 0.012, 0, 0.36, 0.0038, 0.012)
    for ds, tr, ln in ((-0.20, 82, 0.085), (0.02, 96, 0.10), (0.21, 88, 0.078)):
        staple(k, b1, s0 + ds, 0.012 + rng.uniform(-0.004, 0.004), ln, tr, below=a, run=0.13)
    t = h.t_at(-1.28, 0.55)
    q0, q1 = h.side(np.array(h.t_at(-1.46, 0.52)), 0.52), h.side(np.array(h.t_at(-1.10, 0.50)), 0.50)
    nn = h.out(np.array(t), 0.5)
    pt = k.board([q0 + nn * 0.012, (q0 + q1) / 2 + nn * 0.013, q1 + nn * 0.011], nn, 0.088, 0.018, ends=(sawn(slu=0.10, bev=0.004), sawn(slu=-0.05, bev=0.004)), oil=0.10, tone=1.25, crack=0.9, chip=0.007, soak=0.4, round=0.004)
    for s in np.linspace(0.022, pt['L'] - 0.022, 5):
        for u in (-0.072, 0.072):
            k.nail(pt, s + rng.uniform(-0.006, 0.006), u + rng.uniform(-0.004, 0.004), r=0.0055, run=0.07, rust=0.9, below=a if u < 0 else None)
    # 船头那个矮桩、船尾支桨的桩
    pb = h.side(np.array(h.t_at(1.62)), 1.0)
    bol = k.log([[1.60, pb[1] - 0.10, 0.36], [1.615, pb[1] + 0.25, 0.365]], 0.043, ends=(hid(), rot(0.010, 0.03, bev=0.010, hollow=0.012)), oil=0.3, crack=1.4, wander=0.004)
    k.feat(bol, GROOVE, 0.20, 0, 0, 0, 0.030, 0.006)
    ps = h.side(np.array(h.t_at(-2.30)), 1.0)
    k.log([[-2.32, ps[1] - 0.08, 0.20], [-2.335, ps[1] + 0.17, 0.205]], 0.030, ends=(hid(), axe(0.5, bev=0.004)), oil=0.3, crack=1.2, wander=0.003)
    return k, h, dict(bol=bol, fore=fore, rail=rail)


def finish(k, h, q):
    rng = k.rng
    y = lambda x: float(h.side(np.array(h.t_at(x)), 1.0)[1])
    # 篙：从船头的眼里插下去，微微弯着，绳子在船头桩上绕两道再绑住它
    x = 2.12
    pole = k.log([[x - 0.13, -1.35, 0.03], [x - 0.02, y(x) - 0.1, 0.0], [x + 0.10, 1.75, -0.02], [x + 0.30, 2.95, -0.06]], [0.027, 0.026, 0.024, 0.018], piece='_b', ends=(hid(), axe(0.6, bev=0.003)), wander=0.0030, crack=1.4, oil=0.25, tone=0.90, cols=8, dens=0.8, relief=0.0014, adze=0.0016)
    k.feat(pole, KNOT, 2.62, 1.3, 1, 0, 0.011, 0.002); k.feat(pole, KNOT, 3.40, 2.2, 1, 0, 0.009, 0.002)      # 硬木刨出来的杆，两处节疤也刨平了
    k.feat(pole, SPLIT, 3.05, 1.5, 0, 0.55, 0.0022, 0.007)
    c, d = np.array([x - 0.005, y(x) + 0.115, 0.0]), unit(np.array([0.06, 1, -0.01]))
    w1 = wraps(c, d, 0.026 + 0.009, 3.4, 0.0175, start=0.4, rng=rng, wob=0.002)
    b0 = np.array([1.606, y(1.62) + 0.075, 0.362])
    w2 = wraps(b0, [0.03, 1, 0], 0.040 + 0.008, 2.3, 0.0175, start=2.6, rng=rng, wob=0.002)
    mid = [(w1[0] * (1 - f) + w2[-1] * f) + [0, -0.065 * np.sin(np.pi * f), 0] for f in (0.2, 0.4, 0.6, 0.8)]
    g = q['rail']['nodes']; i_ = int(np.argmin(np.abs(g['c'][:, 0] - 1.45))); o = g['c'][i_].astype(float) * [1, 1, np.sign(g['c'][i_][2])]      # 船舷上那根半圆木：绳子从它顶上翻过去，再垂到水面上头
    tail = [w2[0] + [-0.045, -0.020, 0.050], [1.500, o[1] + 0.090, o[2] - 0.085], [1.470, o[1] + 0.064, o[2] - 0.035], [1.458, o[1] + 0.052, o[2] + 0.018], [1.452, o[1] + 0.026, o[2] + 0.060], [1.448, o[1] - 0.030, o[2] + 0.070], [1.447, o[1] - 0.115, o[2] + 0.064], [1.450, o[1] - 0.205, o[2] + 0.055], [1.456, o[1] - 0.285, o[2] + 0.046]]
    k.rope(np.concatenate([w1[::-1], np.array(mid)[:], w2[::-1], np.array(tail)]), 0.0088, piece='_b', cols=6, tol=0.003)
    fray(k, np.array(tail[-1]), np.array(tail[-1]) - np.array(tail[-2]), 0.0088, l=0.07, piece='_b', spread=0.3)
    # 尾桨：柄是圆的，板是扁的，两截拿麻绳扎在一起。搁在舱里，板那头从船尾伸出去
    p0, p1 = np.array([0.55, 0.445, -0.12]), np.array([-1.55, y(-1.55) + 0.055, 0.10])
    q1 = np.array([-3.28, y(-2.3) - 0.02, 0.26])
    k.log([p0, p0 + (p1 - p0) * 0.5 + [0, -0.004, 0], p1, p1 + (q1 - p1) * 0.22], [0.019, 0.023, 0.026, 0.024], piece='_c', ends=(rot(0.006, 0.02, bev=0.006), sawn(bev=0.006)), oil=0.3, wander=0.002, cols=8, crack=1.0)
    d = unit(q1 - p1)
    s0 = p1 - d * 0.18 + [0, 0.030, 0]
    k.board([s0, s0 + d * 0.5, s0 + d * 1.2 + [0, -0.004, 0], q1 + [0, 0.02, 0]], [0.05, 1.0, 0.10], [0.030, 0.034, 0.062, 0.078], [0.030, 0.028, 0.022, 0.014], piece='_c', ends=(sawn(bev=0.004, slu=0.3), rot(0.030, 0.05, bev=0.005)), oil=0.25, crack=1.3, cup=0.0, chip=0.008, tone=1.1)
    for f in (0.03, 0.30):
        k.rope(wraps(p1 + d * (f - 0.16) + [0, 0.014, 0], d, 0.043, 4, 0.0135, rng=rng, wob=0.001), 0.0068, piece='_c', cols=5, tol=0.003)
    return k


def make():
    return finish(*build())
