"""茅草。湿透了的草是一绺一绺粘着的，风从右边来，全往左梳；下头一团黑，只有压在外头的几片亮。
zc_sward_a 坡脚那一蓬：像往左扑的浪头，后脑勺塌下去一块。
zc_sward_b 崖边垂下来的：三条长短不齐的舌头，土塌了，露着几根根须。原点在崖口的棱上，崖面在 z = 0。
zc_sward_c 路边一溜，三米六：高一截矮一截，两处让人踩秃了，秃的地方长着车前草。
zc_sward_d 石缝里一小撮。"""
import sys
from kit import *
import paint


def sheet(seed, dry=0.5, road=False):
    a = Atlas(1024, 384 if road else 256)
    a.column(40, ('亮一', 1024, paint.leaf(seed + 1, (22, 700), tone=0.30, dry=dry, fold=0.5, foot=(0.04, 0.42), black=0.82, spots=9, veins=3)))
    a.column(40, ('亮二', 1024, paint.leaf(seed + 2, (22, 700), tone=0.33, dry=dry + 0.25, fold=0.4, foot=(0.02, 0.34), black=0.78, spots=12, veins=3)))
    a.column(36, ('暗一', 1024, paint.leaf(seed + 3, (24, 700), tone=0.17, dry=dry, dim=True, fold=0.5, veins=3)))
    a.column(36, ('暗二', 1024, paint.leaf(seed + 4, (24, 700), tone=0.13, dry=dry - 0.2, dim=True, fold=0.5, veins=3)))
    a.column(36, ('枯', 1024, paint.leaf(seed + 5, (22, 500), tone=0.24, dry=1.1, fold=0.35, rot=0.15, foot=(0.0, 0.25), black=0.7, veins=3)))
    a.column(28, ('茎', 1024, paint.cane(seed + 6, (16, 1300), [0.16, 0.36, 0.60], tone=0.19, foot=(0.1, 0.5))))
    a.column(40, ('穗一', 512, paint.lock(seed + 7, (18, 150), tone=0.30)), ('穗二', 512, paint.lock(seed + 8, (18, 150), tone=0.17)))
    if road:                                                        # 车前草：宽叶子五道粗脉，穗子一条老鼠尾巴
        a.column(96, ('车前一', 384, waybread(seed + 9, (60, 170), tone=0.21)), ('车前二', 384, waybread(seed + 10, (60, 170), tone=0.15, rot=0.35)), ('车前穗', 256, tail(seed + 11, (22, 130))))
    return a


def waybread(seed, real, tone=0.2, rot=0.15):
    """车前草的叶子：几道粗脉从叶柄一路弯到叶尖，脉和脉之间鼓起来，虫咬过、踩烂过"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        full = np.sin(np.pi * np.clip(s * 0.92 + 0.06, 0, 1)) ** 0.55                   # 脉跟着叶子的宽窄收
        u = x / np.maximum(full, 0.15) * 0.55 + 0.06 * noise(s * 5, 0 * s, seed)
        k = u * 5
        near = np.abs(k - np.round(k))
        rib = bell(near, 0.11) * (0.6 + 0.4 * (np.abs(np.round(k)) < 0.5))
        puff = 0.5 + 0.5 * np.cos((k - np.round(k)) * 2 * np.pi)
        cross = 0.5 + 0.5 * np.cos((s * real[1] / 7 + np.abs(u) * 5 + 0.8 * noise(u * 4, s * 9, seed + 1)) * 2 * np.pi)
        old = step(-0.15, 0.35, fbm(x * 1.6, s * 4, seed + 2, 4) + 0.7 * step(0.6, 1.0, np.maximum(np.abs(x), s)) - 0.15)
        bad = step(0.70 - rot, 0.80 - rot, 0.5 + 0.5 * fbm(x * 2.6 + 7, s * 6, seed + 3, 4))
        t = tone * (0.55 + 0.45 * old) * (1 + 0.55 * rib) * (1 - 0.22 * (1 - puff)) * (1 + 0.22 * fbm(x * 7, s * 18, seed + 4, 3)) * (1 - 0.75 * bad) * (0.35 + 0.65 * step(0.0, 0.28, s))
        bead = step(0.30, 0.6, noise(x * 5, s * real[1] / 8, seed + 5)) * (1 - bad)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.GREEN, paint.BROWN, old), h=0.9 * rib - 0.9 * (1 - puff) + 0.25 * cross - 0.6 * bad, rough=0.58 + 0.12 * old - 0.20 * bead + 0.25 * bad, damp=0.45 + 0.3 * bead - 0.3 * bad, ao=(0.6 + 0.4 * puff) * (0.5 + 0.5 * step(0, 0.3, s)), real=real)
    return paint_


def tail(seed, real, tone=0.10):
    """车前草的穗：密密一层小壳"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        u, v = x * 5.0, s * real[1] / 2.6
        i = np.floor(v)
        d = np.hypot((u + 0.5 * (i % 2)) % 1 - 0.5, (v - i - 0.5) * 0.9) * 2
        pip = np.sqrt(np.clip(1 - d ** 2, 0, 1))
        t = tone * (0.6 + 0.5 * pip) * (1 + 0.6 * noise(np.floor(u + 0.5 * (i % 2)) * 3.3 + 0.5, i * 2.7 + 0.5, seed)) * (1 + 0.5 * noise(x * 3, s * 22, seed + 1))
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, pip), h=0.25 * pip, rough=0.80 - 0.1 * pip, damp=0.3 + 0 * s, ao=0.4 + 0.6 * pip, real=real)
    return paint_


def blade(c, root, d, long, wide, soft, kind, ph, wind=1.2, weak=(), rank=None, heed=1.0, floor=0.0, turn=None, lift=1.0, taper=0.16):
    """一片长草"""
    r = c.r
    q = grow(root, d, long, soft, wind=wind, taper=taper, power=2.4, weak=weak, wob=0.8, rng=r, floor=floor)
    s = q.s
    w = wide * (0.50 + 0.50 * step(0, 0.25, s)) * np.maximum(1 - np.clip((s - 0.32) / 0.68, 0, 1) ** 1.7, 0)
    turn = (r.choice([-1, 1]) * r.uniform(35, 75) + r.uniform(-70, 70) * s) if turn is None else turn
    high = min(0.42 * long * lift, 1.0)
    return c.add(Ribbon(q, w, c.where[kind], turn), ride=(0, high), phase=ph, flutter=0.9, rank=rank, least=2, heed=heed)


def lock(c, root, lean, face, long, soft, many, kinds, wide=0.017, wind=1.2, weak=(), tight=0.03, spread=5.0, rank=0.2, heed=1.0, floor=0.0):
    """粘在一起的一绺：根挨着根，往一处弯，梢子又散开一点"""
    r = c.r
    ph = r.uniform()
    base = float(soft)
    for k in range(many):
        at = np.asarray(root, float) + r.normal(0, tight, 3) * [1, 0, 1]
        d = aim(lean + r.normal(0, spread), face + r.normal(0, spread * 1.6))
        kind = kinds[k % len(kinds)]
        wk = [(a + r.normal(0, 0.03), b) for a, b in weak]
        blade(c, at, d, long * r.uniform(0.70, 1.08), wide * r.uniform(0.80, 1.25), base * r.uniform(0.75, 1.35), kind, ph, wind=wind * r.uniform(0.85, 1.15), weak=wk, rank=rank + 0.6 * k / many, heed=heed, floor=floor)


def spike(c, root, lean, face, long, soft, big, ph=None, weak=(), rank=0.1, wide=0.026, thick=0.0155):
    """挑出来的一根细穗：茅草的穗是一条细绒棒，湿了就贴成一缕，歪着头"""
    r = c.r
    ph = r.uniform() if ph is None else ph
    p = grow(root, aim(lean, face), long, soft, wind=0.8, taper=0.30, power=2.4, head=0.7, weak=weak, wob=0.4, rng=r)
    ride = min(0.42 * long, 1.0)
    c.add(Ribbon(p, thick * (1 - 0.25 * p.s), c.where['茎'], 60, show=0.95), ride=(0, ride), phase=ph, rank=rank, least=4, heed=1.6)
    ax = grow(p.p[-1] - p.d[-1] * 0.03, p.d[-1], big, 14, wind=0.8, taper=0.5, power=2, wob=0.5, rng=r)
    s = ax.s
    w = wide * step(0, 0.16, s) ** 0.6 * np.maximum(1 - step(0.55, 1.03, s), 0)
    for k, kind in enumerate(['穗一', '穗二']):
        c.add(Ribbon(ax, w * (1.0 if k == 0 else 1.15), c.where[kind], 25 + 90 * k, show=0.9), ride=(ride, ride + 0.04), phase=ph, flutter=0.3, rank=rank + 0.3 * k, least=2, heed=1.5)
    many = 10
    t = np.linspace(0.06, 0.92, many) + r.uniform(-0.03, 0.03, many)
    root_, way = [], []
    for g in t:
        q, dd, _ = ax.at(g)
        root_.append(q)
        way.append(unit(dd * 1.0 + np.array([-0.15, -0.40, 0]) + r.normal(0, 0.22, 3)) * r.uniform(0.030, 0.060))
    c.add(spikes(root_, way, np.full(many, 0.008), c.where['穗一'], ride + 0.03, r), phase=ph, flutter=0.5, rank=0.6)


def skirt(c, x, z, many, long=0.22, kind='枯', lean=(55, 100), wide=0.013):
    """根边上一圈折了趴在地上的短枯叶，把插进土里的那条线挡住"""
    r = c.r
    a = r.uniform(0, 2 * np.pi, many)
    root = np.stack([np.cos(a) * x * r.uniform(0.7, 1.05, many), np.full(many, 0.0), np.sin(a) * z * r.uniform(0.7, 1.05, many)], 1)
    way = []
    for k in range(many):
        lay = r.uniform(*lean)
        out = np.array([np.cos(a[k]) - 0.8, 0, np.sin(a[k]) + 0.1])
        out = unit(out)
        way.append((out * np.sin(np.radians(lay)) + UP * max(np.cos(np.radians(lay)), 0.02)) * long * r.uniform(0.5, 1.4))
    root[:, 1] = 0.02
    c.add(spikes(root, way, r.uniform(wide * 0.8, wide * 1.5, many), c.where[kind], 0.03, r), phase=0.4, flutter=0.2, rank=0.4)


def sward_a():
    c = Clump(11)
    c.where = atlas.where
    # 当中垫底的一团：宽、短、黑，不反光
    r = c.r
    for k in range(30):
        x, z = r.uniform(-0.22, 0.26), r.uniform(-0.16, 0.16)
        blade(c, (x, 0, z), aim(8 - 60 * x + r.normal(0, 14), r.uniform(-50, 50)), r.uniform(0.50, 0.92), 0.034, r.uniform(4, 11), ['暗一', '暗二'][k % 2], r.uniform(), wind=0.9, rank=0.10 + 0.02 * k, heed=0.7)
    # 一绺一绺：从右到左，先是硬撑着的，再是浪头，再是拖到地上的
    lit, dull = ['亮一', '暗一', '亮二', '暗二'], ['暗一', '暗二', '枯']
    lock(c, (0.30, 0, 0.02), -26, 0, 0.66, 5, 7, dull, wind=0.8)
    lock(c, (0.36, 0, 0.12), -60, 25, 0.62, 14, 6, ['枯', '暗二', '亮二'], wind=0.5)
    lock(c, (0.22, 0, -0.14), -8, -20, 0.98, 6, 6, dull, weak=[(0.40, 0.004)], wind=1.1)
    lock(c, (0.08, 0, -0.10), -6, 0, 1.42, 5.0, 11, lit, wind=1.0, wide=0.021, heed=1.2)
    lock(c, (0.02, 0, 0.06), 4, 25, 1.46, 7.0, 12, ['亮二', '暗一', '亮一', '暗二'], wind=1.0, wide=0.021, heed=1.2)
    lock(c, (-0.10, 0, -0.06), 16, -10, 1.24, 8, 10, lit, wind=1.0, wide=0.020)
    lock(c, (-0.12, 0, 0.12), 30, 35, 1.12, 13, 9, ['暗一', '亮一', '枯'], wind=1.0)
    lock(c, (-0.22, 0, 0.00), 48, 5, 1.00, 17, 8, ['枯', '暗二', '亮二'], wind=0.9)
    lock(c, (0.14, 0, 0.16), 10, 70, 0.80, 16, 7, dull, wind=1.1)
    # 几根细穗
    for x, z, lean, face, long, soft, big in [(0.12, -0.06, -7, 0, 1.44, 1.5, 0.19), (0.04, 0.02, 3, 10, 1.40, 1.9, 0.20), (0.18, -0.10, -15, 0, 1.16, 1.4, 0.15), (-0.06, 0.04, 13, 0, 1.30, 2.3, 0.18), (-0.02, -0.08, 24, -10, 1.14, 2.6, 0.16)]:
        spike(c, (x, 0, z), lean, face, long, soft, big)
    spike(c, (0.22, 0, 0.06), -18, 20, 1.12, 1.6, 0.15, weak=[(0.62, 0.003)])
    skirt(c, 0.36, 0.26, 46)
    return c


def over(q, out):
    """翻过崖口往下挂：在崖口后头的不许陷进地里，到了崖口底下的不许插进崖里"""
    y = q.p[:, 1]
    q.p[:, 2] = np.where(y < 0.0, np.maximum(q.p[:, 2], out), q.p[:, 2])
    q.p[:, 1] = np.where(q.p[:, 2] < 0.0, np.maximum(y, 0.012), y)
    k = np.ones(3) / 3
    for j in (1, 2):
        q.p[1:-1, j] = np.convolve(q.p[:, j], k, 'valid')
    q.d = unit(np.gradient(q.p, axis=0))
    return q


def sward_b():
    c = Clump(29)
    c.where = atlas.where
    r = c.r

    def spill(x, z, long, soft, kind, wide, rank, wind=0.20, face=None, lean=None, heed=1.0, ph=None, weak=()):
        lean = r.uniform(34, 74) if lean is None else lean
        q = grow((x, 0.0, z), aim(lean, r.normal(82, 24) if face is None else face), long, soft, wind=wind, taper=0.16, power=2.4, weak=weak, wob=1.0, rng=r)
        q = over(q, r.uniform(0.010, 0.060))
        s = q.s
        w = wide * (0.50 + 0.50 * step(0, 0.25, s)) * np.maximum(1 - np.clip((s - 0.36) / 0.64, 0, 1) ** 1.8, 0)
        c.add(Ribbon(q, w, c.where[kind], r.choice([-1, 1]) * r.uniform(30, 70) + r.uniform(-70, 70) * s), ride=(0, min(0.46 * long, 0.62)), phase=r.uniform() if ph is None else ph, flutter=0.9, rank=rank, least=3, heed=heed)

    # 三条舌头：左头中等，当中最长，右头那条短、拐着弯；中间两处秃的，看得见崖口
    for x, sx, long, lo in [(-0.58, 0.075, 0.70, 9), (-0.06, 0.105, 1.30, 15), (0.46, 0.060, 0.50, 7), (0.80, 0.040, 0.26, 3)]:
        for k in range(int(lo * 1.6)):                                   # 垫底的黑
            t = r.normal(0, 1)
            spill(x + t * sx, r.uniform(-0.12, -0.01), long * r.uniform(0.35, 0.90) * np.exp(-0.30 * t * t), r.uniform(26, 60), ['暗一', '暗二'][k % 2], r.uniform(0.022, 0.032), 0.08 + 0.7 * r.uniform(), heed=0.7)
        for j in range(max(2, lo // 3)):                                  # 一绺一绺粘住的，梢上并成一个尖
            t0 = r.normal(0, 0.9)
            x0, z0, l0, ph = x + t0 * sx, r.uniform(-0.10, -0.01), long * r.uniform(0.62, 1.05) * np.exp(-0.25 * t0 * t0), r.uniform()
            soft, lean, face, wind = r.uniform(30, 60), r.uniform(40, 76), r.normal(84, 18), r.uniform(0.08, 0.34)
            for k in range(4):
                spill(x0 + r.normal(0, 0.018), z0 + r.normal(0, 0.012), l0 * r.uniform(0.78, 1.04), soft * r.uniform(0.85, 1.2), ['亮一', '暗一', '亮二', '枯'][(k + j) % 4], r.uniform(0.014, 0.020), 0.1 + 0.2 * k, wind=wind * r.uniform(0.9, 1.1), face=face + r.normal(0, 7), lean=lean + r.normal(0, 5), ph=ph, heed=1.2)
    # 崖口上站着的：短，往左梳，右边两绺还硬撑着
    for x, z, lean, long, many, kinds in [(0.02, -0.12, 18, 0.46, 7, ['亮一', '暗一', '亮二']), (-0.42, -0.10, 34, 0.34, 6, ['暗一', '枯', '亮二']), (0.44, -0.12, -6, 0.36, 6, ['暗二', '亮一', '枯']), (0.70, -0.08, -22, 0.24, 5, ['枯', '暗一']), (-0.72, -0.08, 50, 0.26, 4, ['暗二', '枯']), (0.22, -0.14, 6, 0.26, 4, ['暗一', '枯'])]:
        lock(c, (x, 0.0, z), lean, 0, long, 7, many, kinds, wide=0.016, wind=1.0, tight=0.04, spread=11, rank=0.15)
    # 两根枯穗从崖口探出去，头朝下
    for x, long, lean in [(-0.12, 0.74, 52), (0.40, 0.52, 40)]:
        spike(c, (x, 0.0, -0.06), lean, 30, long, 5.0, 0.13, rank=0.2)
    # 土塌了露出来的根须：细、黑、拐弯，贴着崖面挂
    for k in range(15):
        x = [-0.56, -0.02, 0.24, 0.50][k % 4] + r.normal(0, 0.12)
        q = grow((x, -0.015, 0.012), unit([r.normal(0, 0.4), -0.6, r.uniform(0.2, 0.7)]), r.uniform(0.12, 0.42), r.uniform(10, 40), wind=0.12, wob=4.0, rng=r)
        q = over(q, 0.012)
        c.add(Ribbon(q, r.uniform(0.012, 0.016) * (1 - 0.7 * q.s ** 2), c.where['茎'], r.uniform(20, 70), show=0.8, v1=0.10), ride=(0, 0.05), phase=r.uniform(), rank=0.4, least=3, heed=0.8, dark=0.6)
    # 崖口上一溜短枯叶，盖住草和土接的那条线
    m = 40
    x = np.concatenate([r.normal(a, b, m // 4) for a, b in [(-0.56, 0.14), (-0.02, 0.18), (0.50, 0.12), (0.76, 0.06)]])
    root = np.stack([x, np.full(m, 0.008), r.uniform(-0.18, 0.0, m)], 1)
    c.add(spikes(root, unit(np.stack([r.normal(-0.7, 0.5, m), r.uniform(-0.1, 0.35, m), r.uniform(0.1, 1.0, m)], 1)) * r.uniform(0.06, 0.16, m)[:, None], r.uniform(0.012, 0.018, m), c.where['枯'], 0.02, r), phase=0.4, flutter=0.2, rank=0.4)
    return c


def broad(c, x, z, lean, face, long, wide, kind, ph, rank=0.2, soft=6.0, weak=(), y=0.01, hollow=0.18):
    """车前草的一片：叶柄细，叶面宽，当中一道沟，尖上往下耷"""
    r = c.r
    q = grow((x, y, z), aim(lean, face), long, soft, wind=0.4, taper=0.35, power=2.0, weak=weak, wob=0.8, rng=r, floor=0.006)
    s = q.s
    w = wide * (0.16 + 0.84 * step(0.16, 0.46, s)) * np.maximum(1 - np.clip((s - 0.52) / 0.48, 0, 1) ** 2.2, 0)
    # 叶面朝天，不朝镜头：宽的那一向放平
    side = unit(np.cross(q.d, UP * 0.9 + CAM * 0.45 + r.normal(0, 0.15, 3)))
    q.side = side
    return c.add(Ribbon(q, w, c.where[kind], r.uniform(-18, 18), cols=3, fold=hollow, show=0.0, round_=0.5), ride=(0, 0.06), phase=ph, flutter=0.5, rank=rank, least=3, heed=1.4)


def waybread_at(c, x, z, big, many, tails, y=0.0):
    """一棵车前草：叶子贴地摊开一圈，当中竖两三根老鼠尾巴"""
    r = c.r
    ph = r.uniform()
    t0 = r.uniform(0, 360)
    for k in range(many):
        face = t0 + 360 * k / many + r.normal(0, 14)
        broad(c, x + 0.012 * -np.cos(np.radians(face)), z + 0.012 * np.sin(np.radians(face)), r.uniform(22, 62), face, big * r.uniform(0.75, 1.15), big * r.uniform(0.34, 0.42), ['车前一', '车前二'][k % 2], ph, rank=0.1 + 0.08 * k, soft=r.uniform(7, 16), y=y + 0.012, weak=[(r.uniform(0.5, 0.7), 0.05)] if r.uniform() < 0.25 else ())
    for lean, face, long in tails:
        q = grow((x, y, z), aim(lean, face), long, 1.6, wind=0.9, taper=0.5, power=2.0, wob=1.4, rng=r)
        ride = min(0.42 * long, 1)
        c.add(Ribbon(q, 0.0115 * (1 - 0.9 * q.s ** 4), c.where['茎'], 40, show=0.95), ride=(0, ride), phase=ph, rank=0.2, least=3, heed=1.2)
        a = q.cut(0.42, 1.0)
        c.add(Tube(a, 0.0078 * np.clip(4 * a.s, 0.35, 1) * np.maximum(1 - 0.85 * a.s ** 3, 0.05), c.where['车前穗'], sides=4), ride=(ride * 0.42 ** 1.5, ride), phase=ph, rank=0.2, least=4, heed=2.0)


def sward_c():
    c = Clump(47)
    c.where = atlas.where
    r = c.r
    lit, dull = ['亮一', '暗一', '亮二', '暗二'], ['暗一', '枯', '暗二', '亮二']
    # 从左到右，一墩一墩：x、多宽、多高、几片、整墩往哪边歪
    for x, z, sx, h, many, lean, kinds in [
            (-1.66, 0.04, 0.050, 0.27, 9, 34, dull), (-1.40, -0.04, 0.070, 0.56, 17, 16, lit), (-1.18, 0.06, 0.060, 0.38, 12, 28, dull), (-0.93, 0.00, 0.055, 0.30, 10, 20, lit), (-0.72, 0.05, 0.035, 0.16, 6, 44, dull),
            (0.06, 0.02, 0.045, 0.24, 8, 24, dull), (0.28, -0.05, 0.060, 0.47, 14, 12, lit), (0.50, 0.03, 0.075, 0.70, 21, 10, lit), (0.72, -0.02, 0.055, 0.42, 12, -8, dull), (0.92, 0.06, 0.040, 0.19, 7, -30, dull),
            (1.42, 0.02, 0.055, 0.33, 11, 18, lit), (1.62, -0.03, 0.045, 0.45, 11, -4, dull), (1.76, 0.05, 0.025, 0.17, 5, -34, dull)]:
        ph = r.uniform()
        for k in range(many):
            t = r.normal(0, 1)
            l = h * r.uniform(0.55, 1.12) * 1.2
            blade(c, (x + t * sx, 0.0, z + r.normal(0, 0.045)), aim(lean - t * 13 + r.normal(0, 7), r.normal(0, 34)), l, r.uniform(0.013, 0.020), r.uniform(4, 15), kinds[k % 4], (ph + 0.12 * (k % 3)) % 1, wind=r.uniform(0.8, 1.3), rank=0.06 + 0.9 * k / many, weak=[(r.uniform(0.3, 0.6), 0.004)] if r.uniform() < 0.12 else ())
    # 高的那两墩里挑出来几根穗
    for x, lean, long, big in [(-1.40, 6, 0.74, 0.11), (0.44, 2, 0.95, 0.14), (0.56, 14, 0.82, 0.12), (0.30, -8, 0.60, 0.10)]:
        spike(c, (x, 0, -0.02), lean, r.normal(0, 20), long, 1.8, big, rank=0.15, wide=0.022, thick=0.0125)
    # 踩秃了的两处：断草趴在地上，长着车前草
    for a, b, many in [(-0.62, -0.06, 16), (1.02, 1.34, 12)]:
        for k in range(many):
            blade(c, (r.uniform(a, b), 0.004, r.uniform(-0.10, 0.14)), aim(r.uniform(66, 96), r.normal(0, 60) + (180 if k % 4 == 0 else 0)), r.uniform(0.08, 0.20), r.uniform(0.013, 0.018), 12, ['枯', '暗一'][k % 2], r.uniform(), wind=0.5, rank=0.5, heed=0.6, floor=0.004)
    waybread_at(c, -0.36, 0.05, 0.185, 9, [(2, 10, 0.36), (20, 30, 0.25), (-20, 0, 0.19)])
    waybread_at(c, 1.17, 0.03, 0.140, 7, [(6, 20, 0.28)])
    for x, sx in [(-1.35, 0.42), (0.45, 0.50), (1.6, 0.20)]:                # 根边上的短枯叶
        m = int(sx * 70)
        root = np.stack([x + r.uniform(-sx, sx, m), np.full(m, 0.012), r.uniform(-0.10, 0.12, m)], 1)
        c.add(spikes(root, unit(np.stack([r.normal(-0.6, 0.7, m), r.uniform(0.0, 0.5, m), r.normal(0.2, 0.6, m)], 1)) * r.uniform(0.05, 0.13, m)[:, None], r.uniform(0.011, 0.017, m), c.where['枯'], 0.03, r), phase=0.4, flutter=0.2, rank=0.4)
    return c


def sward_d():
    c = Clump(61)
    c.where = atlas.where
    r = c.r
    ph = r.uniform()
    for x, lean, long, soft, kind, weak in [
            (0.01, 4, 0.34, 2.0, '亮一', ()), (0.03, -10, 0.27, 2.2, '暗一', ()), (-0.01, 16, 0.38, 4.5, '亮二', ()), (0.00, 24, 0.31, 6.0, '暗二', ()), (-0.03, 34, 0.33, 9.0, '亮一', ()), (0.05, -26, 0.20, 3.0, '枯', ()),
            (0.04, -2, 0.30, 3.0, '枯', [(0.55, 0.003)]), (-0.02, 10, 0.24, 3.0, '暗一', ()), (-0.05, 48, 0.26, 12, '枯', ()), (0.07, -44, 0.17, 7.0, '亮二', ()), (0.02, 14, 0.19, 5.0, '暗二', ()), (-0.04, 28, 0.21, 5.0, '暗一', [(0.45, 0.004)]),
            (0.06, -14, 0.14, 4.0, '暗二', ()), (-0.06, 62, 0.19, 10, '暗一', ()), (0.00, 40, 0.15, 5.0, '枯', ()), (0.03, 6, 0.12, 4.0, '暗一', ()), (0.08, -60, 0.12, 9.0, '枯', ())]:
        blade(c, (x + r.normal(0, 0.006), -0.02, r.normal(0, 0.010)), aim(lean + r.normal(0, 4), r.normal(20, 34)), long, r.uniform(0.013, 0.018), soft, kind, (ph + 0.1 * r.integers(4)) % 1, wind=r.uniform(0.6, 1.0), weak=weak, rank=r.uniform(0.05, 1.0), floor=0.0 if lean > 44 or lean < -40 else None)
    for lean, face, long in [(70, 30, 0.080), (80, 120, 0.070), (60, 200, 0.060)]:
        broad(c, 0.095, 0.012, lean, face, long, long * 0.52, '车前一', ph, rank=0.5)
    m = 9
    c.add(spikes(np.stack([r.normal(0, 0.05, m), np.full(m, 0.004), r.normal(0.005, 0.008, m)], 1), unit(np.stack([r.normal(-0.4, 0.8, m), r.uniform(-0.1, 0.4, m), r.uniform(0, 0.8, m)], 1)) * r.uniform(0.03, 0.08, m)[:, None], 0.013, c.where['枯'], 0.02, r), phase=0.4, rank=0.4)
    return c


# 哪一件：种子、近处几面、远处几面、借谁的贴图
MAKE = {'a': (sward_a, 500, 1500, 480, None), 'b': (sward_b, 540, 1500, 480, None), 'c': (sward_c, 580, 1700, 520, None), 'd': (sward_d, 580, 320, 110, 'zc_sward_c')}

if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE:
        make, seed, near, far, tex = MAKE[k]
        atlas = sheet(seed, dry=0.75 if k == 'b' else 0.5, road=k in 'cd')
        c = make()
        ground = -9 if k == 'b' else 0.0
        save('zc_sward_' + k, atlas, c.mesh(near, ground=ground), c.mesh(far, far=True, ground=ground), tex=tex)
