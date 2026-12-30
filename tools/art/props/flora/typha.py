"""水烛（香蒲）。叶子是一把一把的长剑，硬，一折就是一个死角；棒子高矮不齐。
zc_typha_a 四根棒子：一根最高，一根往右歪，一根炸了絮往左飘，一根连着叶子一起折下来，头快挨着水。"""
import sys
from kit import *
import paint


def sheet(seed):
    a = Atlas(1024, 512)
    a.column(56, ('亮一', 1024, paint.leaf(seed + 1, (26, 1500), tone=0.27, dry=0.50, fold=0.25, foot=(0.02, 0.36), black=0.80, spots=30, veins=2, fine=0.35)))
    a.column(56, ('亮二', 1024, paint.leaf(seed + 2, (26, 1500), tone=0.31, dry=0.80, fold=0.20, foot=(0.02, 0.28), black=0.76, spots=36, veins=2, fine=0.35)))
    a.column(48, ('暗一', 1024, paint.leaf(seed + 3, (26, 1500), tone=0.16, dry=0.50, dim=True, fold=0.25, veins=2, fine=0.35)))
    a.column(48, ('暗二', 1024, paint.leaf(seed + 4, (26, 1500), tone=0.12, dry=0.30, dim=True, fold=0.25, veins=2, fine=0.35)))
    a.column(48, ('枯', 1024, paint.leaf(seed + 5, (26, 1000), tone=0.20, dry=1.1, fold=0.20, rot=0.18, foot=(0.0, 0.3), veins=2, fine=0.35)))
    a.column(40, ('秆', 1024, paint.cane(seed + 6, (32, 1700), [0.10, 0.30], tone=0.17, foot=(0.08, 0.45), sheath=0.2)))
    a.column(96, ('棒', 512, paint.velvet(seed + 7, (95, 190))), ('棒二', 512, paint.velvet(seed + 8, (95, 190), tone=0.055)))
    a.column(56, ('絮', 512, paint.lock(seed + 9, (24, 90), tone=0.62)), ('尖', 512, paint.lock(seed + 10, (9, 120), tone=0.24)))
    return a


def sword(c, root, lean, face, long, wide, soft, kind, ph=None, wind=0.7, weak=(), rank=None, heed=1.0, spin=None):
    """一片长剑叶：厚、硬，自己拧着长，拧过来的那一截才接着光"""
    r = c.r
    q = grow(root, aim(lean, face), long, soft, wind=wind, taper=0.30, power=2.2, weak=weak, wob=0.5, rng=r, floor=0.0)
    s = q.s
    w = wide * (0.72 + 0.28 * step(0, 0.20, s)) * np.maximum(1 - np.clip((s - 0.70) / 0.30, 0, 1) ** 1.8, 0)
    turn = r.uniform(20, 70) * r.choice([-1, 1]) + (r.uniform(-190, 190) if spin is None else spin) * s
    return c.add(Ribbon(q, w, c.where[kind], turn), ride=(0, min(0.36 * long, 1)), phase=r.uniform() if ph is None else ph, flutter=0.5, rank=rank, least=3, heed=heed)


def club(c, root, lean, face, long, soft, head=0.165, fat=0.030, where=0.80, weak=(), kind='棒', burst=False, wind=0.35):
    """一根棒子：秆、绒棒、棒子顶上那一截干了的尖。burst = 炸了絮"""
    r = c.r
    ph = r.uniform()
    p = grow(root, aim(lean, face), long, soft, wind=wind, taper=0.55, power=2.2, head=0.9, weak=weak, wob=0.25, rng=r)
    ride = min(0.36 * long, 1)
    up = lambda t: ride * t ** 1.5
    end = where + head / long
    rad = 0.0085 * (1 - 0.30 * p.s)
    for at, k in weak:
        rad = rad * (1 - 0.2 * bell(p.s - at - 0.01, 0.02))
    a = p.cut(0, where + 0.01)
    c.add(Tube(a, np.interp(np.linspace(0, where + 0.01, len(a.s)), p.s, rad), c.where['秆'], sides=4), ride=(0, up(where)), phase=ph, rank=0, least=4, heed=1.6)
    b = p.cut(where, end)
    s = b.s
    shape = np.clip(1 - np.abs(2 * s - 1) ** 5, 0, 1) ** 0.5 * (0.93 + 0.10 * s) * (1 + 0.07 * noise(s * 5, 0 * s + long, 5)) * (1 - 0.22 * bell(s - r.uniform(0.62, 0.86), 0.05))
    if burst:
        shape = shape * np.where(s < 0.36, 1.0, 0.50) * (1 + 0.25 * noise(s * 9, 0 * s, 3))
    c.add(Tube(b, np.maximum(fat / 2 * shape, 0.0015), c.where[kind], sides=7), ride=(up(where), up(end)), phase=ph, rank=0, least=7, heed=3.0)
    t = p.cut(end - 0.004, 1.0)
    c.add(Ribbon(t, 0.0085 * (1 - 0.6 * t.s ** 2), c.where['尖'], 40, show=0.95), ride=(up(end), ride), phase=ph, rank=0.2, least=2, heed=1.5)
    if burst:                                                       # 絮：从裂口里翻出来，湿了并成一绺一绺，风往左扯，越靠下坠得越沉
        root_, way, wide = [], [], []
        for g, many, l in [(0.34, 3, 0.065), (0.47, 5, 0.100), (0.58, 3, 0.055), (0.72, 5, 0.085), (0.90, 4, 0.060), (0.98, 2, 0.045)]:      # 裂开的几处：哪儿、几绺、多长
            q, dd, _ = b.at(g)
            lean_ = r.uniform(-0.6, 0.6)
            for k in range(many):
                ang = lean_ + r.normal(0, 0.5)
                out = unit(np.array([-np.cos(ang), 0.3 * r.normal(), np.sin(ang)]))      # 这一绺从哪边翻出来
                pull_ = unit(out * 0.7 + np.array([-0.55, -0.75 * r.uniform(0.2, 1.3), 0.0]) + r.normal(0, 0.18, 3))
                m = l * r.uniform(0.55, 1.25)
                foot_ = q + dd * r.normal(0, 0.009) + out * fat * 0.16
                n_ = 6
                for j in range(n_):
                    t = (j / n_) ** 0.8                              # 一绺里前后错着：根上厚，梢上散，越往外越往下坠
                    way_ = unit(pull_ + r.normal(0, 0.10 + 0.25 * t, 3) + [0, -0.7 * t, 0]) * m * r.uniform(0.36, 0.66)
                    root_.append(foot_ + pull_ * m * 0.60 * t + np.array([0, -0.25 * m * t * t, 0]) + r.normal(0, 0.003, 3))
                    way.append(way_)
                    wide.append(r.uniform(0.007, 0.013) * (1.25 - 0.55 * t))
        c.add(spikes(root_, way, np.array(wide), c.where['絮'], up(end) + 0.03, r), phase=ph, flutter=0.8, rank=0.1)
    return p, ph


def typha_a():
    c = Clump(31)
    c.where = atlas.where
    r = c.r
    y = -0.25
    club(c, (0.08, y, 0.00), 5, 0, 2.24, 0.6, head=0.190, fat=0.044)
    club(c, (0.24, y, -0.12), -10, -10, 1.90, 0.50, head=0.155, fat=0.038, kind='棒二')
    club(c, (-0.04, y, 0.14), 8, 15, 1.70, 0.75, head=0.180, fat=0.044, burst=True, where=0.80)
    club(c, (-0.14, y, 0.04), 7, 10, 1.76, 0.6, head=0.155, fat=0.040, kind='棒二', weak=[(0.55, 0.0008)])
    # 剑叶：撑着的，一把往左歪，两三片不服
    for x, z, lean, face, long, soft, kind in [
            (0.02, -0.04, 1, 0, 2.02, 1.0, '亮一'), (0.13, 0.06, -5, 20, 1.88, 1.0, '暗一'), (0.19, -0.02, -12, 0, 1.70, 1.0, '亮二'), (-0.06, 0.06, 10, 10, 1.86, 1.6, '亮二'),
            (-0.10, -0.08, 16, -15, 1.72, 1.8, '暗二'), (0.06, 0.12, 4, 50, 1.62, 1.6, '暗一'), (0.27, 0.04, -20, 15, 1.36, 1.4, '暗二'), (-0.16, 0.04, 24, 10, 1.60, 2.4, '亮一'),
            (0.10, -0.14, -2, -30, 1.92, 1.2, '暗一'), (-0.02, -0.12, 7, -30, 1.76, 1.6, '暗二'), (0.16, 0.12, -8, 40, 1.44, 1.4, '亮一'), (-0.08, 0.14, 14, 45, 1.46, 2.0, '暗一')]:
        sword(c, (x, y, z), lean, face, long, r.uniform(0.020, 0.026), soft, kind, heed=1.3, wind=0.5)
    # 折了的：死角，梢子搭到水上
    for x, z, lean, face, long, weak, kind, wind in [
            (0.26, 0.10, -11, 30, 1.66, [(0.56, 0.0006)], '亮二', 0.5), (-0.14, 0.12, 12, 25, 1.90, [(0.62, 0.0003)], '枯', 0.05), (0.15, 0.16, -2, 40, 1.52, [(0.74, 0.0004)], '枯', 0.1),
            (-0.08, 0.02, 19, 0, 1.54, [(0.40, 0.0008)], '暗二', 0.5), (0.30, -0.06, -26, -10, 1.60, [(0.42, 0.0010), (0.72, 0.0010)], '枯', 0.0), (0.04, 0.18, 6, 60, 1.30, [(0.55, 0.0008)], '亮一', 0.3)]:
        sword(c, (x, y, z), lean, face, long, r.uniform(0.020, 0.026), 1.2, kind, weak=weak, wind=wind, heed=1.3, spin=r.uniform(-60, 60))
    # 根上一把短的黑的，和烂了泡着的
    for k in range(14):
        sword(c, (r.uniform(-0.20, 0.30), y, r.uniform(-0.14, 0.18)), r.uniform(-26, 28), r.uniform(-60, 60), r.uniform(0.60, 1.0), 0.030, r.uniform(1.2, 4), ['暗一', '暗二', '枯'][k % 3], weak=[(r.uniform(0.45, 0.8), 0.002)] if k % 2 else (), rank=0.10 + 0.05 * k, heed=0.6)
    return c


if __name__ == '__main__':
    atlas = sheet(700)
    c = typha_a()
    save('zc_typha_a', atlas, c.mesh(1500), c.mesh(520, far=True))
