"""菖蒲。扁扁的剑叶一把一把从横着爬的粗根上出来，一把就是一片扇面；当中一道硬脊，折起来是个死角。
zc_calamus_a 六七把挤在一条爬根上，风雨从右边来，有的折了、有的压弯了、有的还直着；杆子半腰上斜出来一根指头样的棒。"""
import sys
from kit import *
import paint


def root_(seed, real, tone=0.13):
    """爬根：一节一节，节上一圈黑须根疤"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        a = x * np.pi
        cx, cy = np.cos(a) * 1.5, np.sin(a) * 1.5
        node = (s * 13 + 0.10 * np.cos(a * 2)) % 1.0
        ring_ = bell(node - 0.5, 0.10)
        rough_ = fbm(cx * 2, cy * 2 + s * 14, seed, 4)
        t = tone * (1 + 0.5 * rough_) * (1 - 0.72 * ring_) * (1 + 0.35 * bell(node - 0.66, 0.06))
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, step(0, 0.5, rough_)), h=1.4 * rough_ - 2.2 * ring_, rough=0.70 - 0.15 * step(0, 0.5, rough_), damp=0.6 + 0 * s, ao=1 - 0.6 * ring_, real=real)
    return paint_


def spadix(seed, real, tone=0.13):
    """棒：一粒一粒圆鼓鼓的小花，错开排，有的掉了、有的烂了"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        a = (x + 1) / 2
        rows = 15
        q = s * rows
        i = np.floor(q)
        u = a * 9 + 0.5 * (i % 2)
        d = np.hypot((u % 1 - 0.5) * 2 / 1.02, (q - i - 0.5) * 2 / 1.10)
        luck = noise(np.floor(u) * 3.7 + 0.5, i * 2.9 + 0.5, seed)
        pip = np.sqrt(np.clip(1 - d ** 2, 0, 1)) * (1 - 0.8 * step(0.30, 0.45, luck))
        t = tone * (0.42 + 0.75 * pip) * (1 + 0.5 * luck) * (1 - 0.4 * step(0.8, 1.0, s))
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, pip), h=1.3 * pip, rough=0.78 - 0.14 * pip, damp=0.4 + 0 * s, ao=0.5 + 0.5 * pip, real=real)
    return paint_


def sheet(seed):
    a = Atlas(1024, 512)
    k = dict(veins=3, fine=0.45)
    a.column(56, ('亮一', 1024, paint.leaf(seed + 1, (28, 900), tone=0.28, dry=0.45, fold=0.7, rib=1.7, foot=(0.04, 0.34), black=0.78, **k)))
    a.column(56, ('亮二', 1024, paint.leaf(seed + 2, (28, 900), tone=0.30, dry=0.75, fold=0.6, rib=1.6, foot=(0.02, 0.28), black=0.72, spots=22, **k)))
    a.column(52, ('暗一', 1024, paint.leaf(seed + 3, (28, 900), tone=0.17, dry=0.45, dim=True, fold=0.7, rib=1.5, **k)))
    a.column(52, ('暗二', 1024, paint.leaf(seed + 4, (28, 900), tone=0.13, dry=0.2, dim=True, fold=0.7, rib=1.4, **k)))
    a.column(48, ('枯', 1024, paint.leaf(seed + 5, (26, 700), tone=0.21, dry=1.1, fold=0.5, rot=0.16, foot=(0.0, 0.25), **k)))
    a.column(72, ('棒', 512, spadix(seed + 6, (50, 75))), ('根', 512, root_(seed + 7, (75, 620))))
    a.column(32, ('须', 1024, paint.lock(seed + 9, (14, 160), tone=0.05)))
    return a


def blade(c, root, lean, face, long, wide, kind, at=None, ph=0.5, hang=0.0006, wind=0.5, soft=1.2, rank=None, heed=1.2, plane=0.0):
    """一片剑叶。at 折在几成的地方（None = 没折）。整把叶子扁在一个面里：plane 那个面朝镜头转开多少度"""
    r = c.r
    q = grow(root, aim(lean, face), long, soft, wind=wind, taper=0.32, power=2.2, weak=[(at, hang)] if at else (), wob=0.4, rng=r, floor=0.004)
    s = q.s
    w = wide * (0.62 + 0.38 * step(0, 0.30, s)) * np.maximum(1 - np.clip((s - 0.62) / 0.38, 0, 1) ** 2.0, 0)
    if at:
        w = w * (1 - 0.35 * bell(s - at - 0.01, 0.02))                   # 折的地方捏细了
    return c.add(Ribbon(q, w, c.where[kind], plane + r.normal(0, 8) + r.uniform(-30, 30) * s, cols=3, fold=0.10, show=0.5), ride=(0, min(0.45 * long, 0.5)), phase=ph, flutter=0.5, rank=rank, least=3, heed=heed)


def calamus_a():
    c = Clump(83)
    c.where = atlas.where
    r = c.r
    # 爬根：一条粗的从右往左爬，半截露在外头，拐两个弯；一条细的岔出去
    for pts, rad in [([(0.60, -0.050, 0.09), (0.44, 0.030, 0.03), (0.22, 0.036, -0.02), (0.02, 0.020, 0.05), (-0.18, 0.034, -0.01), (-0.38, 0.010, 0.07), (-0.52, -0.05, 0.12)], 0.0165), ([(0.12, 0.020, 0.05), (0.02, 0.026, 0.17), (-0.13, 0.012, 0.25), (-0.24, -0.05, 0.28)], 0.0125)]:
        pts = np.array(pts)
        t = np.linspace(0, 1, len(pts))
        k = np.linspace(0, 1, N + 1)
        from scipy.interpolate import CubicSpline
        p = CubicSpline(t, pts)(k)
        d = unit(np.gradient(p, axis=0))
        x = Path(k, p, d, unit(np.cross(d, UP)), 1.0)
        knob = 1 + 0.20 * np.cos(k * 13 * 2 * np.pi) + 0.15 * noise(k * 7, 0 * k, 3)
        c.add(Tube(x, rad * knob * (1 - 0.45 * step(0.8, 1.0, k)), c.where['根'], sides=5), ride=(0, 0), phase=0.4, rank=0, least=7, heed=1.6)
    # 一把一把的叶子：左右散开成一片扇，折的地方差不多高，梢子全朝左倒
    fans = [(0.44, 0.03, -10, 5, 0.92, 24), (0.27, -0.03, -3, 6, 1.02, -18), (0.13, 0.10, 3, 5, 0.80, 30), (0.03, 0.02, 2, 6, 0.96, 12), (-0.16, 0.00, 7, 5, 0.86, -26), (-0.05, 0.20, 8, 4, 0.62, 34), (-0.33, 0.06, 12, 4, 0.66, 20)]
    for i, (x, z, lean, many, tall, plane) in enumerate(fans):
        ph = r.uniform()
        for k in range(many):
            g = (k + 0.5) / many * 2 - 1                                  # 扇里头第几片
            long = tall * (1 - 0.34 * abs(g) ** 1.4) * r.uniform(0.90, 1.08)
            mood = r.uniform()                                            # 三种：折了的、让风压弯的、还直着的
            at = r.uniform(0.34, 0.74) if mood < 0.46 else None
            soft = r.uniform(3.5, 6.5) if 0.46 <= mood < 0.74 else 1.2
            kind = ['亮一', '暗一', '亮二', '暗二', '暗一', '枯'][(k * 2 + i) % 6]
            blade(c, (x + g * 0.030, 0.012, z + r.normal(0, 0.008)), lean - g * 20, r.normal(0, 14), long, r.uniform(0.022, 0.030), kind, at, ph, hang=10 ** r.uniform(-3.7, -2.3), wind=r.uniform(0.3, 1.2), soft=soft, plane=plane, rank=0.05 + 0.13 * k)
    # 两根棒：杆子跟叶子一样扁，半腰上斜出来一根
    for x, z, lean, long, side in [(0.22, 0.04, -5, 0.84, -1), (-0.10, 0.03, 5, 0.70, 1)]:
        ph = r.uniform()
        q = grow((x, 0.0, z), aim(lean, 0), long, 0.8, wind=0.4, taper=0.3, power=2.2, rng=r)
        c.add(Ribbon(q, 0.017 * np.maximum(1 - q.s ** 4, 0), c.where['亮一'], 20, show=0.8), ride=(0, 0.35), phase=ph, rank=0, least=3)
        p, d, _ = q.at(0.52)
        b = grow(p, unit(d + LEFT * 0.75 * -side + CAM * 0.35), 0.092, 0.5, wind=0.2)
        fat = 0.0120 * np.clip(1 - np.abs(2 * b.s - 1) ** 3.0, 0.0, 1) ** 0.6 * (1.08 - 0.42 * b.s) + 0.0006
        c.add(Tube(b, fat, c.where['棒'], sides=6), ride=(0.35 * 0.52 ** 1.5, 0.35 * 0.52 ** 1.5 + 0.02), phase=ph, rank=0, least=6, heed=5)
    # 根边上的须、泡烂了的老叶子
    for k in range(16):
        x = r.uniform(-0.42, 0.46)
        q = grow((x, 0.022, 0.03 + r.normal(0, 0.03)), unit([r.normal(0, 0.5), r.uniform(-0.5, 0.2), r.uniform(0.1, 1.0)]), r.uniform(0.06, 0.16), r.uniform(8, 40), wind=0.2, wob=3, rng=r, floor=-0.08)
        c.add(Ribbon(q, 0.012 * (1 - 0.8 * q.s ** 2), c.where['须'], r.uniform(30, 150), show=0.8), ride=(0, 0.02), phase=0.5, rank=0.45, least=2, heed=0.4)
    for k in range(13):
        q = grow((r.uniform(-0.35, 0.5), 0.03, r.uniform(-0.04, 0.24)), aim(r.uniform(60, 96), r.normal(0, 45)), r.uniform(0.2, 0.5), r.uniform(6, 22), wind=0.6, wob=1.8, rng=r, floor=0.004)
        c.add(Ribbon(q, r.uniform(0.018, 0.026) * np.maximum(1 - q.s ** 3, 0), c.where['枯' if k % 2 else '暗二'], r.uniform(20, 80)), ride=(0, 0.04), phase=r.uniform(), rank=0.3 + 0.05 * k, least=2, heed=0.5)
    return c


if __name__ == '__main__':
    atlas = sheet(1300)
    c = calamus_a()
    save('zc_calamus_a', atlas, c.mesh(1500), c.mesh(500, far=True))
