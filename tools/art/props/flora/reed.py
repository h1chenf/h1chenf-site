"""芦苇。杆子的节在贴图和网格上是同一处：叶子从节上长出来。
zc_reed_a 压弯的一丛：主杆子三高两低，风一直从右边来，叶子全飘到背风那边；两根从半腰折了，穗子倒挂到水面。
zc_reed_b 倒伏的一片：大雨压平的，杆子朝左躺在水上，一层压一层，梢头又自己抬起来。
zc_reed_c 稀稀拉拉五根：高矮差一截，叶子剩几片碎的，只有一根的穗子还厚。
zc_reed_d 割过的茬：一刀一个斜口，长短不齐，戳在水里。"""
import sys
from kit import *
import paint
from paint import grid

NODES = [0.085, 0.165, 0.245, 0.325, 0.405, 0.48, 0.555, 0.625, 0.69, 0.75, 0.81, 0.865]


def sheet(seed, mark=1.0):
    a = Atlas(1024, 512)
    a.column(56, ('亮一', 1024, paint.leaf(seed + 1, (44, 600), tone=0.27, dry=0.45, fold=0.5, foot=(0.0, 0.34), black=0.72)))
    a.column(56, ('亮二', 1024, paint.leaf(seed + 2, (44, 600), tone=0.29, dry=0.66, spots=24, fold=0.42, foot=(0.0, 0.26), black=0.66)))
    a.column(52, ('亮三', 1024, paint.leaf(seed + 3, (44, 560), tone=0.25, dry=0.28, fold=0.55, foot=(0.0, 0.40), black=0.75)))
    a.column(48, ('暗一', 1024, paint.leaf(seed + 4, (44, 640), tone=0.16, dry=0.45, dim=True, fold=0.45)))
    a.column(48, ('暗二', 1024, paint.leaf(seed + 5, (44, 640), tone=0.14, dry=0.20, dim=True, fold=0.5)))
    a.column(48, ('枯', 1024, paint.leaf(seed + 6, (32, 480), tone=0.16, dry=1.05, fold=0.45, dim=True, rot=0.12, foot=(0.02, 0.25))))
    a.column(44, ('杆一', 1024, paint.cane(seed + 7, (47, 2700), NODES, tone=0.17, mark=mark)))
    a.column(44, ('杆二', 1024, paint.cane(seed + 8, (47, 2300), NODES, tone=0.13, mould=1.3, mark=mark)))
    a.column(44, ('绺一', 512, paint.lock(seed + 9, (20, 150), tone=0.17)), ('绺二', 512, paint.lock(seed + 10, (20, 150), tone=0.13)))
    a.column(44, ('茬', 128, paint.snap(seed + 11, (16, 80))), ('口', 44, ring(seed + 13, (24, 24))), ('短杆', 768, paint.cane(seed + 12, (47, 600), [0.12, 0.45, 0.78], tone=0.12, foot=(0.0, 0.5), mark=mark)))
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
    w = wide * (0.32 + 0.68 * step(0, 0.20, s)) * np.maximum(1 - np.clip((s - 0.30) / 0.70, 0, 1) ** 1.8, 0)
    turn = r.choice([-1, 1]) * r.uniform(42, 78) + r.uniform(-90, 90) * s
    ride = rt * t ** 1.5
    return c.add(Ribbon(q, w, c.where[kind], turn), ride=(ride, min(ride + 0.16 * long / 0.45, 1)), phase=ph, flutter=1.0, rank=rank, least=3, heed=heed)


def stalk(c, root, long, lean, face, soft, leaves, big, kind='杆一', thick=0.0195, weak=(), lit=0.5, old=2, head=None, wind=0.55, taper=0.34, size=1.0, thin=False, skip=0.18, top=1.0, curl=0.0, floor=None, low=2, wet=1.0, part=1.0, worn=0.22):
    """一整根：杆子、叶子、穗。part 用贴图的几成（短杆子只用一截，节才不挤成竹子），worn 几成叶子折了耷着。leaves 上半截几片叶子，old 下半截挂几片枯的，big 穗多长（0 = 没有），lit 几成叶子留亮，thin 杆子只出一条窄片（藏在里头的）"""
    r = c.r
    ph = r.uniform()
    head = (0.45 * big / 0.3 if big else 0.0) if head is None else head
    p = grow(root, aim(lean, face), long, soft, wind=wind, taper=taper, power=2.8, head=head, weak=weak, wob=0.35, rng=r, curl=curl, floor=floor)
    rad = thick / 2 * (1 - 0.34 * p.s)
    for at, k in weak:                                        # 折的地方压扁
        rad = rad * (1 - 0.25 * bell(p.s - at, 0.02))
    ride = min(max(p.p[:, 1].max(), 0.4) / 2.7, 1.0)
    if thin:
        c.add(Ribbon(p, rad * 1.9, c.where[kind], 60, show=0.9, v1=part), ride=(0, ride), phase=ph, rank=0.3, least=4, heed=0.8)
    else:
        c.add(Tube(p, rad, c.where[kind], sides=4 if big else 3, v1=part), ride=(0, ride), phase=ph, rank=0, least=5, heed=1.6)
    if big:
        plume(c, p.p[-1], p.d[-1], big, ride, ph, wet=wet)
    use = [n / part for n in NODES if n / part < top][-leaves:] if leaves else []
    for k, n in enumerate(use):
        if r.uniform() < skip:                                # 有的叶子早掉了
            continue
        g = k / max(len(use) - 1, 1)
        long_ = size * r.uniform(0.40, 0.66) * (1.12 - 0.40 * abs(g - 0.35) * 1.5)
        side = (0 if k % 2 else 180) + r.normal(0, 36)
        what = ['亮一', '亮二', '亮三'][r.integers(3)] if r.uniform() < lit else ['暗一', '暗二', '枯'][r.integers(3)]
        mood = r.uniform()
        if mood < worn:                                       # 折了，外半截挂下来
            flag(c, p, n, ride, long_, size * r.uniform(0.036, 0.048), 7, side, r.uniform(20, 36), what, ph, wind=1.4, weak=[(r.uniform(0.28, 0.6), 0.004)], rank=0.05 + 0.5 * (k % 2))
        elif mood < worn + 0.23 * (1 - worn):                  # 湿重的，往下耷得多
            flag(c, p, n, ride, long_ * 1.1, size * r.uniform(0.038, 0.052), r.uniform(12, 20), side, r.uniform(24, 46), what, ph, wind=r.uniform(0.5, 0.9), rank=0.05 + 0.5 * (k % 2))
        else:                                                 # 让风扯直的
            flag(c, p, n, ride, long_, size * r.uniform(0.034, 0.050), r.uniform(4.5, 10), side, r.uniform(16, 34), what, ph, wind=r.uniform(1.2, 2.1), rank=0.05 + 0.5 * (k % 2))
    for k in range(old):                                      # 下半截的枯叶子：贴着杆子挂
        n = min(NODES[low + int(r.integers(4))] / part, 0.92)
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


def reed_b():
    """倒伏的一片。底下一层贴着水，当中一层架着，上头几根梢子又抬起来；右头是根，左头是穗"""
    c = Clump(23)
    c.where = c_atlas.where
    r = c.r
    y = -0.16
    # 抬头的五根：躺下去以后自己往上长，穗子又坠回来
    for x, z, long, lean, face, curl, big, lit, kind, n in [
            (1.30, 0.10, 3.05, 74, 4, -1.10, 0.36, 0.65, '杆一', 7), (0.92, -0.22, 2.70, 68, -10, -0.75, 0.30, 0.45, '杆二', 6), (1.62, 0.30, 2.60, 80, 12, -1.45, 0.32, 0.65, '杆一', 6),
            (1.05, 0.42, 2.25, 77, 22, -1.70, 0.24, 0.40, '杆二', 5), (1.80, -0.34, 2.90, 71, -14, -0.95, 0.30, 0.35, '杆一', 6)]:
        stalk(c, (x, y, z), long, lean, face, 0.55, n, big, kind=kind, curl=curl, lit=lit, old=1, wind=0.25, floor=0.012, head=0.35, low=4)
    # 当中架着的：直直地斜搭着
    for x, z, long, lean, face in [(1.48, -0.10, 2.35, 80, -6), (0.86, 0.12, 2.05, 79, 10), (1.70, 0.12, 2.75, 82, -3), (1.18, -0.40, 2.40, 78, -18), (0.70, -0.12, 1.75, 76, 4), (1.40, 0.46, 2.30, 81, 16)]:
        stalk(c, (x, y, z), long, lean, face, 0.8, 5, 0, lit=0.30, old=1, wind=0.2, floor=0.012, thin=True, curl=r.uniform(-0.6, 0.1), size=0.95, low=4)
    # 贴着水的一层：黑的，梢上的穗子泡着
    for k in range(9):
        x, z = r.uniform(0.5, 1.7), r.uniform(-0.62, 0.66)
        stalk(c, (x, 0.05, z), r.uniform(1.4, 2.6), 89, r.normal(0, 14), 5, 3, 0.22 if k % 3 == 0 else 0, kind='杆二', lit=0.12, old=0, wind=0.2, floor=0.008, thin=k % 3 != 0, head=0.0, size=0.9)
    # 没倒的：两根折在膝盖高，上半截搭到倒了的那片上头；一根光杆子还直着
    stalk(c, (1.72, y, 0.02), 1.95, 6, 14, 0.5, 5, 0.26, weak=[(0.40, 0.0005)], lit=0.5, old=1, skip=0.0)
    stalk(c, (1.36, y, 0.30), 1.60, -4, 30, 0.5, 4, 0, kind='杆二', weak=[(0.36, 0.0005)], lit=0.3, old=0)
    p, ph, ride = stalk(c, (1.92, y, 0.16), 0.98, -9, 20, 0.4, 0, 0, kind='杆二', head=0, old=1, taper=0.85, part=0.42)
    split(c, p, ride, ph, 2)
    # 根上：往左梳的一把黑叶子
    for k in range(40):
        root = np.array([1.35 + np.clip(r.normal(0, 0.34), -0.7, 0.62), -0.05, r.normal(0.02, 0.26)])
        long = 0.35 + 0.85 * r.uniform() ** 1.4
        q = grow(root, aim(r.uniform(20, 78), r.normal(0, 40)), long, r.uniform(2, 9), wind=r.uniform(0.5, 1.2), taper=0.2, power=2.4, wob=1.0, rng=r, floor=0.0)
        w = r.uniform(0.026, 0.044) * (0.65 + 0.35 * step(0, 0.25, q.s)) * np.maximum(1 - np.clip((q.s - 0.35) / 0.65, 0, 1) ** 2.0, 0)
        c.add(Ribbon(q, w, c.where[['暗一', '暗二', '枯'][k % 3]], r.choice([-1, 1]) * r.uniform(45, 85) + r.uniform(-60, 60) * q.s), ride=(0, min(long / 2.4, 0.4)), phase=r.uniform(), flutter=0.7, least=2, heed=0.35)
    stubs(c, [(1.50, 0.05, 0.26, 0.24), (0.9, 0.0, 0.2, 0.3)], 9, 0.05, 0.26, under=0.16)
    drift(c, 14, (-1.7, 1.6, -0.75, 0.80), 0.25, 0.70)
    return c


def reed_c():
    """五根，熬过一冬剩下的：老大最高，还有穗；老二往右歪，穗子秃了一半；老三半高，只剩一根穗轴；老四断了头；还有一根从膝盖上折下来。
    叶子没剩几片，又短又碎，多半折了耷着"""
    c = Clump(37)
    c.where = c_atlas.where
    r = c.r
    y = -0.25
    k = dict(size=0.62, worn=0.55)
    stalk(c, (0.16, y, 0.02), 3.70, 1, 10, 0.85, 6, 0.40, lit=0.6, old=1, wind=0.6, thick=0.021, skip=0.22, **k)
    stalk(c, (-0.02, y, 0.10), 3.05, -7, 20, 0.95, 5, 0.24, lit=0.5, old=2, kind='杆二', wind=0.55, wet=1.4, skip=0.25, **k)
    p, ph, ride = stalk(c, (0.36, y, -0.12), 2.35, -9, -10, 0.70, 4, 0, lit=0.4, old=1, wind=0.4, head=0.2, skip=0.25, part=0.9, **k)
    ax = grow(p.p[-1], p.d[-1], 0.22, 14, wind=0.4, wob=1.5, rng=r)                          # 秃了的穗轴，挂着三两绺
    c.add(Ribbon(ax, 0.013 * (1 - ax.s ** 3), c.where['绺二'], 80), ride=(ride, ride + 0.04), phase=ph, rank=0, least=3)
    at = [ax.at(g) for g in (0.12, 0.3, 0.42, 0.6, 0.75, 0.9)]
    c.add(spikes([a[0] for a in at], [unit(a[1] * 0.6 + np.array([-0.2, -0.8, r.normal(0, 0.3)])) * r.uniform(0.03, 0.10) for a in at], 0.013, c.where['绺一'], ride + 0.04, r), phase=ph, flutter=0.6, rank=0.4)
    p, ph, ride = stalk(c, (-0.26, y, -0.06), 1.45, 9, 0, 0.6, 2, 0, kind='杆二', head=0, old=2, taper=0.8, skip=0.0, part=0.55, **k)
    split(c, p, ride, ph, 2)
    stalk(c, (0.05, y, 0.18), 1.75, 3, 30, 0.6, 3, 0, kind='杆二', weak=[(0.45, 0.0005)], lit=0.2, old=0, skip=0.0, part=0.68, **k)
    spots = [(0.14, 0.0, 0.10, 0.08), (-0.14, 0.04, 0.09, 0.07), (0.32, -0.08, 0.05, 0.06)]
    base(c, spots, 22, 0.20, 0.62, soft=(1.5, 12), wide=(0.018, 0.030), kind=('暗一', '枯', '暗二'), heed=0.4)
    stubs(c, spots, 7, 0.05, 0.34)
    drift(c, 4, (-0.6, 0.4, -0.1, 0.25), 0.25, 0.5)
    return c


def cut_end(c, root, d, h, rad, way, k, ride=0.02, sides=5, tile='短杆', mouth='口', span=0.9):
    """一根茬：杆子、斜着一刀的口、口上一圈白的、当中空的。way 刀往哪边走，斜面朝它。远处那份三个棱、不画口。span 贴图一条管多长"""
    r = c.r
    d = unit(d)
    a = unit(np.cross(d, CAM * 0.9 + UP * 0.1))
    b = np.cross(d, a)
    turn, slant, v0 = r.uniform(0, 1), r.uniform(0.9, 1.5), r.uniform(0.0, 0.35)
    x0, y0, x1, y1 = c.where[tile]
    tx0, ty0, tx1, ty1 = c.where[mouth]

    def make(sides, fat, cap):
        q = np.arange(sides) * 2 * np.pi / sides + turn
        o = np.cos(q)[:, None] * a + np.sin(q)[:, None] * b
        lift = -(o @ unit(way - d * (way @ d))) * rad * slant                 # 刀过去的那边低
        lo = root + o * rad * 1.05 * fat
        hi = root + d * h + o * rad * fat + d * lift[:, None]
        u = np.arange(sides + 1) / sides
        v = [np.concatenate([lo, lo[:1]]), np.concatenate([hi, hi[:1]])]
        n = [np.concatenate([o, o[:1]])] * 2
        uv = [np.stack([x0 + (x1 - x0) * u, np.full(sides + 1, y1 + (y0 - y1) * v0)], 1), np.stack([x0 + (x1 - x0) * u, np.full(sides + 1, y1 + (y0 - y1) * min(v0 + h / span, 1))], 1)]
        f = [[j, j + 1, j + sides + 2] for j in range(sides)] + [[j, j + sides + 2, j + sides + 1] for j in range(sides)]
        if cap:
            face = unit(np.cross(hi[1] - hi[0], hi[2] - hi[0]))
            face = face if face @ d > 0 else -face
            e = 2 * (sides + 1)
            v += [hi, [hi.mean(0) - d * rad * 0.4]]
            n += [np.tile(face, (sides, 1)), [face]]
            uv += [np.stack([(tx0 + tx1) / 2 + np.cos(q) * 0.46 * (tx1 - tx0), (ty0 + ty1) / 2 + np.sin(q) * 0.46 * (ty1 - ty0)], 1), [[(tx0 + tx1) / 2, (ty0 + ty1) / 2]]]
            f += [[e + j, e + (j + 1) % sides, e + sides] for j in range(sides)]
        return np.concatenate(v), np.array(f), np.concatenate(n), np.concatenate(uv)
    c.add(Patch(*make(sides, 1.0, True), ride, far=make(3, 1.3, False), shake=0.0), phase=r.uniform(), rank=k)


def ring(seed, real, tone=0.40):
    """割开的口：外头一圈白茬，里头是空的"""
    def paint_(w, h):
        x, s = grid(w, h)
        y = s * 2 - 1
        d = np.hypot(x, y) / 0.92
        a = np.arctan2(y, x)
        rim_ = step(0.52, 0.62, d + 0.04 * noise(np.cos(a) * 3, np.sin(a) * 3, seed))
        t = tone * rim_ * (1 + 0.5 * noise(x * 7, y * 7, seed + 1)) * step(1.12, 0.92, d) + 0.012
        return dict(c=paint.tint(t, paint.STRAW, paint.STRAW, s * 0), h=0.9 * rim_, rough=0.80 - 0.2 * (1 - rim_), damp=0.25 + 0.5 * (1 - rim_), ao=0.30 + 0.70 * rim_, real=real)
    return paint_


def reed_d():
    """割过的茬：三小片，一片密两片稀，当中留出两道水；全是一个人从右往左割的，口子都朝左上斜。边上割漏了两根，一根折着，一根矮的还带叶子"""
    c = Clump(53)
    c.where = c_atlas.where
    r = c.r
    for cx, cz, sx, sz, many, a, b in [(-0.72, 0.10, 0.17, 0.26, 17, 0.06, 0.24), (0.16, -0.26, 0.15, 0.22, 12, 0.05, 0.17), (0.86, 0.16, 0.19, 0.26, 15, 0.13, 0.40)]:
        got = []
        while len(got) < many:
            q = np.array([cx + np.clip(r.normal(0, sx), -0.36, 0.36), cz + np.clip(r.normal(0, sz), -0.5, 0.5)])
            if all(np.hypot(*(q - g)) > 0.045 for g in got):
                got.append(q)
        for k, (x, z) in enumerate(got):
            h = a + (b - a) * r.beta(1.2, 1.6)
            d = aim(r.normal(6, 11), r.normal(0, 70))
            cut_end(c, np.array([x, -0.14, z]), d, h + 0.14, r.uniform(0.0080, 0.0108), np.array([-0.85, 0.0, 0.5]), 0.6 * (k % 5) / 4)
            if r.uniform() < 0.34:                                     # 茬上还挂着半片枯叶
                e = np.array([x, -0.14, z]) + unit(d) * (0.14 + h * r.uniform(0.3, 0.9))
                q = grow(e, aim(r.uniform(20, 70), r.normal(0, 50)), r.uniform(0.12, 0.34), r.uniform(6, 24), wind=0.9, wob=1.5, rng=r, floor=0.0)
                w = r.uniform(0.018, 0.028) * np.maximum(1 - np.clip((q.s - 0.25) / 0.75, 0, 1) ** 1.6, 0) * (0.4 + 0.6 * step(0, 0.2, q.s))
                c.add(Ribbon(q, w, c.where[['枯', '亮二', '暗一'][k % 3]], r.uniform(30, 80) + r.uniform(-50, 50) * q.s), ride=(0.02, 0.10), phase=r.uniform(), flutter=0.7, rank=0.5, least=2)
    # 割漏了的
    stalk(c, (1.16, -0.14, 0.05), 1.05, -6, 20, 0.5, 2, 0, kind='杆二', thick=0.017, head=0, old=1, weak=[(0.52, 0.0005)], part=0.42, size=0.7, worn=0.6, skip=0.0)
    p, ph, ride = stalk(c, (-1.02, -0.14, 0.02), 0.80, 9, 20, 0.6, 1, 0, kind='杆一', head=0, old=1, taper=0.8, thick=0.0155, part=0.30, size=0.55, worn=1.0, skip=0.0)
    split(c, p, ride, ph, 2)
    # 割下来没捞走的两三根漂着，和一层碎叶子
    for x, z, long, face in [(0.42, 0.34, 0.95, 12), (-0.10, 0.46, 0.60, -20), (0.55, -0.10, 0.42, 30)]:
        q = grow((x, 0.010, z), aim(90, face), long, 1.0, wind=0.1, floor=0.002)
        c.add(Tube(q, np.full(N + 1, 0.0080), c.where['短杆'], sides=3), ride=(0, 0.02), phase=r.uniform(), rank=0.3, least=1)
    drift(c, 13, (-0.95, 1.15, -0.45, 0.55), 0.14, 0.42)
    return c


# 哪一件：种子、近处几面、远处几面
MAKE = {'a': (reed_a, 100, 2600, 800), 'b': (reed_b, 140, 2100, 690), 'c': (reed_c, 180, 1000, 330), 'd': (reed_d, 220, 1000, 320)}

if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE:
        make, seed, near, far = MAKE[k]
        c_atlas = sheet(seed, 1.0 if k == 'a' else 0.55)
        c = make()
        save('zc_reed_' + k, c_atlas, c.mesh(near), c.mesh(far, far=True))
