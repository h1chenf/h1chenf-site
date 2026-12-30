"""茅草。湿透了的草是一绺一绺粘着的，风从右边来，全往左梳；下头一团黑，只有压在外头的几片亮。
zc_sward_a 坡脚那一蓬：像往左扑的浪头，后脑勺塌下去一块。"""
import sys
from kit import *
import paint


def sheet(seed, dry=0.5):
    a = Atlas(1024, 256)
    a.column(40, ('亮一', 1024, paint.leaf(seed + 1, (22, 700), tone=0.30, dry=dry, fold=0.5, foot=(0.04, 0.42), black=0.82, spots=9, veins=3)))
    a.column(40, ('亮二', 1024, paint.leaf(seed + 2, (22, 700), tone=0.33, dry=dry + 0.25, fold=0.4, foot=(0.02, 0.34), black=0.78, spots=12, veins=3)))
    a.column(36, ('暗一', 1024, paint.leaf(seed + 3, (24, 700), tone=0.17, dry=dry, dim=True, fold=0.5, veins=3)))
    a.column(36, ('暗二', 1024, paint.leaf(seed + 4, (24, 700), tone=0.13, dry=dry - 0.2, dim=True, fold=0.5, veins=3)))
    a.column(36, ('枯', 1024, paint.leaf(seed + 5, (22, 500), tone=0.24, dry=1.1, fold=0.35, rot=0.15, foot=(0.0, 0.25), black=0.7, veins=3)))
    a.column(28, ('茎', 1024, paint.cane(seed + 6, (16, 1300), [0.16, 0.36, 0.60], tone=0.19, foot=(0.1, 0.5))))
    a.column(40, ('穗一', 512, paint.lock(seed + 7, (18, 150), tone=0.30)), ('穗二', 512, paint.lock(seed + 8, (18, 150), tone=0.17)))
    return a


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


if __name__ == '__main__':
    what = sys.argv[1:] or ['a']
    if 'a' in what:
        atlas = sheet(500)
        c = sward_a()
        save('zc_sward_a', atlas, c.mesh(1500), c.mesh(480, far=True))
