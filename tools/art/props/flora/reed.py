"""芦苇。zc_reed_a 压弯的一丛：主杆子三高两低，风一直从右边来，叶子全飘到背风那边；两根从半腰折了，穗子倒挂到水面。
杆子的节在贴图和网格上是同一处：叶子从节上长出来。"""
import sys
from kit import *
import paint

NODES = [0.085, 0.165, 0.245, 0.325, 0.405, 0.48, 0.555, 0.625, 0.69, 0.75, 0.81, 0.865]


def sheet(seed):
    a = Atlas(1024, 512)
    a.column(56, ('亮一', 1024, paint.leaf(seed + 1, (44, 600), tone=0.27, dry=0.45, fold=0.5, foot=(0.0, 0.34), black=0.72)))
    a.column(56, ('亮二', 1024, paint.leaf(seed + 2, (44, 600), tone=0.29, dry=0.66, spots=24, fold=0.42, foot=(0.0, 0.26), black=0.66)))
    a.column(52, ('亮三', 1024, paint.leaf(seed + 3, (44, 560), tone=0.25, dry=0.28, fold=0.55, foot=(0.0, 0.40), black=0.75)))
    a.column(48, ('暗一', 1024, paint.leaf(seed + 4, (44, 640), tone=0.16, dry=0.45, dim=True, fold=0.45)))
    a.column(48, ('暗二', 1024, paint.leaf(seed + 5, (44, 640), tone=0.14, dry=0.20, dim=True, fold=0.5)))
    a.column(48, ('枯', 1024, paint.leaf(seed + 6, (32, 480), tone=0.16, dry=1.05, fold=0.45, dim=True, rot=0.12, foot=(0.02, 0.25))))
    a.column(44, ('杆一', 1024, paint.cane(seed + 7, (47, 2700), NODES, tone=0.17)))
    a.column(44, ('杆二', 1024, paint.cane(seed + 8, (47, 2300), NODES, tone=0.13, mould=1.3)))
    a.column(44, ('绺一', 512, paint.lock(seed + 9, (20, 150), tone=0.17)), ('绺二', 512, paint.lock(seed + 10, (20, 150), tone=0.13)))
    a.column(44, ('茬', 256, paint.snap(seed + 11, (16, 80))), ('短杆', 768, paint.cane(seed + 12, (47, 600), [0.12, 0.45, 0.78], tone=0.12, foot=(0.0, 0.5))))
    return a


def plume(c, at, d, big, ride, ph, body=6, wet=1.0):
    """穗：湿透了，轴弯成钩，外头几绺长的叠成一条马尾，底下一排细毛往下垂。根上长，梢上短"""
    r = c.r
    w = c.where
    ax = grow(at, d, big, 17 * wet, wind=0.42, taper=0.45, power=2, wob=0.6, rng=r)
    c.add(Ribbon(ax, 0.020 * np.maximum(1 - ax.s ** 3, 0.0), w['绺二'], 80), ride=(ride, ride + 0.05), phase=ph, rank=0, least=3, flutter=0.3, heed=1.4)
    for k in range(body):
        g = 0.66 * k / body + r.uniform(0, 0.08)
        p, dd, _ = ax.at(g)
        long = big * (0.80 - 0.62 * g) * r.uniform(0.80, 1.20)
        q = grow(p, unit(dd + np.array([-0.05, -0.10, 0]) + r.normal(0, 0.14, 3) * [1, 1, 2]), long, r.uniform(16, 34) * wet, wind=r.uniform(0.2, 0.55), taper=0.4, power=2, wob=1.2, rng=r)
        wide = 0.024 * r.uniform(0.80, 1.20) * (0.35 + 0.65 * step(0, 0.35, q.s)) * np.maximum(1 - step(0.4, 1.0, q.s), 0)
        c.add(Ribbon(q, wide, w['绺一' if k % 2 else '绺二'], r.uniform(30, 150), show=0.8), ride=(ride, ride + 0.09), phase=ph, flutter=0.5, rank=0.1 + 0.12 * k, least=2, heed=0.9)
    many = int(big * 100)
    t = ((np.arange(many) + r.uniform(0, 1, many)) / many) ** 0.85
    root, way = [], []
    for g in t:
        p, dd, _ = ax.at(0.05 + 0.93 * g)
        long = big * (0.46 - 0.30 * g) * r.uniform(0.45, 1.35)
        root.append(p + r.normal(0, 0.003, 3) - [0, 0.009, 0])
        way.append(unit(dd * r.uniform(0.35, 1.0) + np.array([-0.10, -0.95, 0]) + r.normal(0, 0.20, 3) * [1, 0.6, 2]) * long)
    c.add(spikes(root, way, r.uniform(0.011, 0.017, many), w['绺一'], ride + 0.04, r), phase=ph, flutter=0.6, rank=0.4)


def flag(c, stem, t, rt, long, wide, soft, face, off, kind, ph, wind=1.5, weak=(), rank=None, heed=1.2):
    """杆子上长出来的一片叶子：先贴着杆子出来，再让风扯到左边，梢子耷下去"""
    r = c.r
    p, d, side = stem.at(t)
    if p[1] < 0.03:                                           # 折下来栽进水里的那一截，叶子就不长了
        return None
    go = unit(d * np.cos(np.radians(off)) + aim(90, face) * np.sin(np.radians(off)))
    q = grow(p, go, long, soft, wind=wind, taper=0.16, power=2.6, weak=weak, wob=1.2, rng=r, floor=0.0)
    s = q.s
    w = wide * (0.50 + 0.50 * step(0, 0.18, s)) * np.maximum(1 - np.clip((s - 0.30) / 0.70, 0, 1) ** 1.8, 0)
    turn = r.choice([-1, 1]) * r.uniform(42, 78) + r.uniform(-90, 90) * s
    ride = rt * t ** 1.5
    return c.add(Ribbon(q, w, c.where[kind], turn), ride=(ride, min(ride + 0.16 * long / 0.45, 1)), phase=ph, flutter=1.0, rank=rank, least=3, heed=heed)


def stalk(c, root, long, lean, face, soft, leaves, big, kind='杆一', thick=0.0195, weak=(), lit=0.5, old=2, head=None, wind=0.55, taper=0.34, size=1.0, thin=False, skip=0.18, top=1.0):
    """一整根：杆子、叶子、穗。leaves 上半截几片叶子，old 下半截挂几片枯的，big 穗多长（0 = 没有），lit 几成叶子留亮，thin 杆子只出一条窄片（藏在里头的）"""
    r = c.r
    ph = r.uniform()
    head = (0.45 * big / 0.3 if big else 0.0) if head is None else head
    p = grow(root, aim(lean, face), long, soft, wind=wind, taper=taper, power=2.8, head=head, weak=weak, wob=0.35, rng=r)
    rad = thick / 2 * (1 - 0.34 * p.s)
    for at, k in weak:                                        # 折的地方压扁
        rad = rad * (1 - 0.25 * bell(p.s - at, 0.02))
    ride = min(max(p.p[:, 1].max(), 0.4) / 2.7, 1.0)
    if thin:
        c.add(Ribbon(p, rad * 1.9, c.where[kind], 60, show=0.9), ride=(0, ride), phase=ph, rank=0.3, least=4, heed=0.8)
    else:
        c.add(Tube(p, rad, c.where[kind], sides=4 if big else 3), ride=(0, ride), phase=ph, rank=0, least=5, heed=1.6)
    if big:
        plume(c, p.p[-1], p.d[-1], big, ride, ph)
    use = [n for n in NODES if n < top][-leaves:] if leaves else []
    for k, n in enumerate(use):
        if r.uniform() < skip:                                # 有的叶子早掉了
            continue
        g = k / max(len(use) - 1, 1)
        long_ = size * r.uniform(0.40, 0.66) * (1.12 - 0.40 * abs(g - 0.35) * 1.5)
        side = (0 if k % 2 else 180) + r.normal(0, 36)
        what = ['亮一', '亮二', '亮三'][r.integers(3)] if r.uniform() < lit else ['暗一', '暗二', '枯'][r.integers(3)]
        mood = r.uniform()
        if mood < 0.22:                                       # 折了，外半截挂下来
            flag(c, p, n, ride, long_, size * r.uniform(0.036, 0.048), 7, side, r.uniform(20, 36), what, ph, wind=1.4, weak=[(r.uniform(0.28, 0.6), 0.004)], rank=0.05 + 0.5 * (k % 2))
        elif mood < 0.45:                                     # 湿重的，往下耷得多
            flag(c, p, n, ride, long_ * 1.1, size * r.uniform(0.038, 0.052), r.uniform(12, 20), side, r.uniform(24, 46), what, ph, wind=r.uniform(0.5, 0.9), rank=0.05 + 0.5 * (k % 2))
        else:                                                 # 让风扯直的
            flag(c, p, n, ride, long_, size * r.uniform(0.034, 0.050), r.uniform(4.5, 10), side, r.uniform(16, 34), what, ph, wind=r.uniform(1.2, 2.1), rank=0.05 + 0.5 * (k % 2))
    for k in range(old):                                      # 下半截的枯叶子：贴着杆子挂
        n = NODES[2 + int(r.integers(4))]
        flag(c, p, n, ride, r.uniform(0.26, 0.50), r.uniform(0.022, 0.032), r.uniform(26, 60), r.normal(0, 50) + (180 if r.uniform() < 0.3 else 0), r.uniform(50, 100), '枯', ph, wind=r.uniform(0.3, 0.7), rank=0.75, heed=0.8)
    return p, ph, ride


def base(c, spots, many, a, b, kind=('暗一', '暗二'), wide=(0.026, 0.040), floor=0.0, soft=(3, 11), heed=0.55):
    """根上那团黑：从水里、泥里长出来的长叶子，密，全往左弯"""
    r = c.r
    for k in range(many):
        x, z, sx, sz = spots[k % len(spots)]
        root = np.array([x + r.normal(0, sx), -0.06, z + r.normal(0, sz)])
        long = a + (b - a) * r.uniform() ** 1.3
        q = grow(root, aim(r.uniform(-20, 24), r.normal(0, 60)), long, r.uniform(*soft), wind=r.uniform(0.5, 1.2), taper=0.2, power=2.4, wob=1.0, rng=r, floor=floor,
                 weak=[(r.uniform(0.4, 0.75), 0.004)] if r.uniform() < 0.25 else [])
        s = q.s
        w = r.uniform(*wide) * (0.65 + 0.35 * step(0, 0.25, s)) * np.maximum(1 - np.clip((s - 0.35) / 0.65, 0, 1) ** 2.0, 0)
        c.add(Ribbon(q, w, c.where[kind[k % len(kind)]], r.choice([-1, 1]) * r.uniform(45, 85) + r.uniform(-60, 60) * s), ride=(0, min(long / 1.6, 0.6)), phase=r.uniform(), flutter=0.7, least=2, heed=heed)


def drift(c, many, box, a, b, floor=0.0, kind=('枯', '暗一')):
    """漂在水上、趴在泥上的断叶子断杆子"""
    r = c.r
    for k in range(many):
        root = np.array([r.uniform(box[0], box[1]), floor + 0.05, r.uniform(box[2], box[3])])
        q = grow(root, aim(r.uniform(80, 100), r.normal(0, 40) + (180 if r.uniform() < 0.3 else 0)), r.uniform(a, b), r.uniform(20, 40), wind=0.6, wob=2.0, rng=r, floor=floor)
        s = q.s
        w = r.uniform(0.022, 0.034) * (0.5 + 0.5 * step(0, 0.2, s)) * np.maximum(1 - np.clip((s - 0.5) / 0.5, 0, 1) ** 2, 0)
        c.add(Ribbon(q, w, c.where[kind[k % len(kind)]], r.uniform(20, 70) + r.uniform(-40, 40) * s, show=0.3), ride=(0, 0.02), phase=r.uniform(), flutter=0.0, least=2, heed=0.5)


def stubs(c, spots, many, a, b, under=0.25):
    """去年的老茬子：断在水面上一截，断口撕开"""
    r = c.r
    for k in range(many):
        x, z, sx, sz = spots[k % len(spots)]
        root = np.array([x + r.normal(0, sx * 1.4), -under, z + r.normal(0, sz * 1.4)])
        q = grow(root, aim(r.normal(6, 13), r.normal(0, 60)), under + r.uniform(a, b), 0.4, wind=0.4, taper=0.8)
        c.add(Tube(q, np.full(N + 1, 0.0078), c.where['短杆'], sides=3), ride=(0, 0.03), phase=r.uniform(), rank=0.2 + 0.7 * r.uniform(), least=1, heed=0.3)
        split(c, q, 0.03)


def split(c, stem, ride, ph=0.5, many=1):
    """断口上撕开的一两根尖"""
    r = c.r
    e, d, _ = stem.at(1.0)
    for k in range(many):
        t = grow(e - d * 0.014, unit(d + r.normal(0, 0.25, 3)), r.uniform(0.035, 0.08), 1.0, wind=0)
        c.add(Ribbon(t, 0.015 * (1 - t.s), c.where['茬'], 70), ride=(ride, ride), phase=ph, rank=0.6, least=1)


def reed_a():
    c = Clump(11)
    c.where = c_atlas.where
    y = -0.25
    # 一把三根挨着长的领头，叶子叠成一面黑旗；左边两根低一头；最左头一根让风按到水面上
    stalk(c, (0.34, y, 0.00), 3.25, 0, 10, 0.85, 7, 0.40, lit=0.60, old=1)
    stalk(c, (0.26, y, -0.08), 2.95, 4, -20, 1.15, 7, 0.35, lit=0.40, kind='杆二', old=1)
    stalk(c, (0.42, y, 0.10), 2.55, -4, 30, 1.05, 6, 0.30, lit=0.50, old=2)
    stalk(c, (0.02, y, 0.14), 2.40, 8, 24, 2.1, 6, 0.34, lit=0.65, old=2)
    stalk(c, (-0.44, y, 0.08), 1.95, 13, 12, 5.6, 5, 0.32, lit=0.55, old=0)
    # 折了的两根：一根折在半腰，穗子倒挂在左边；一根折得低，上半截搭在水面上
    stalk(c, (-0.10, y, 0.22), 2.55, 1, 20, 0.7, 5, 0.33, kind='杆二', weak=[(0.62, 0.0004)], lit=0.45, old=1, skip=0.0)
    stalk(c, (0.56, y, -0.16), 2.25, 2, -10, 0.8, 4, 0.0, weak=[(0.36, 0.0006)], lit=0.2, old=0)
    stalk(c, (0.62, y, 0.10), 2.10, -5, 35, 1.3, 5, 0.24, kind='杆二', lit=0.35, old=1)
    # 没抽穗的矮杆子，把上头和根上那团黑接起来
    for x, z, h, lean, soft, n in [(0.16, 0.18, 1.80, 5, 1.7, 5), (-0.18, -0.02, 1.50, 12, 2.4, 5), (0.46, 0.02, 2.10, -4, 1.3, 5), (0.30, -0.20, 1.65, 2, 1.6, 4), (-0.44, -0.10, 1.15, 18, 2.6, 4), (0.56, -0.02, 1.35, -8, 1.2, 4), (0.08, 0.02, 1.42, 8, 1.8, 4)]:
        stalk(c, (x, y, z), h, lean, c.r.normal(0, 30), soft, n, 0, lit=0.22, old=0, thin=True, size=0.95, top=0.99)
    # 只剩光杆子的两根，往右戳着，梢头断了
    for x, z, h, lean in [(0.72, 0.10, 1.62, -12), (0.66, -0.12, 0.98, -17)]:
        p, ph, ride = stalk(c, (x, y, z), h, lean, 40, 0.5, 0, 0, kind='杆二', head=0, old=1, taper=0.8)
        split(c, p, ride, ph, 2)
    spots = [(0.30, 0.02, 0.15, 0.12), (0.05, 0.05, 0.12, 0.12), (0.52, 0.02, 0.10, 0.12), (-0.26, 0.06, 0.12, 0.10)]
    base(c, spots, 62, 0.40, 1.20, soft=(1.2, 10), wide=(0.030, 0.052), heed=0.32)
    base(c, spots, 8, 0.80, 1.30, kind=('亮三', '亮一'), wide=(0.026, 0.034), heed=1.0)
    stubs(c, spots, 11, 0.06, 0.34)
    drift(c, 11, (-0.75, 0.75, -0.25, 0.40), 0.25, 0.60)
    return c


if __name__ == '__main__':
    c_atlas = sheet(100)
    c = reed_a()
    save('zc_reed_a', c_atlas, c.mesh(2600), c.mesh(800, far=True))
