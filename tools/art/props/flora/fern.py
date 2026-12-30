"""蕨。一根细轴两排小叶，像蜈蚣。小叶一片两个三角（菱形，中间鼓、梢上尖），不用透明贴图。
zc_fern_a 石缝里长出来的：缝在背后的墙上（原点就是根，墙在 z = 0），八片新的往外散、往下垂，去年的枯叶贴着墙吊着。"""
import sys
from kit import *
import paint


def sheet(seed):
    a = Atlas(512, 256)
    a.column(48, ('叶一', 512, paint.pinna(seed + 1, (13, 85), tone=0.30)))
    a.column(48, ('叶二', 512, paint.pinna(seed + 2, (13, 85), tone=0.24, dry=0.6)))
    a.column(40, ('叶暗', 512, paint.pinna(seed + 3, (13, 85), tone=0.26, dim=True)))
    a.column(40, ('叶枯', 512, paint.pinna(seed + 4, (13, 85), tone=0.20, dry=1.2)))
    a.column(32, ('轴', 512, paint.cane(seed + 5, (12, 700), [], tone=0.13, foot=(0.0, 0.35))))
    a.column(32, ('根毛', 512, paint.lock(seed + 6, (14, 60), tone=0.07)))
    return a


def leaflets(p, pairs, size, tile, r, lay=24, droop=0.22, miss=0.05, curl=0.0, t0=0.12, wide=0.0155, fat=1.0, every=1, cup=0.25, front=(0.0, 0.50, 0.86)):
    """两排小叶。lay 往梢上斜多少度，droop 自己往下耷多少，miss 掉了几成，curl 枯了往里卷几成。front 叶面朝哪边（长在墙上的朝外朝上，朝着镜头）。返回 v, f, n, uv, 走到轴的几成, 小叶上走到几成"""
    front = unit(front)
    x0, y0, x1, y1 = tile
    V, N_, U, S, T = [], [], [], [], []
    for k in range(0, pairs, every):
        g = t0 + (1 - t0) * (k + 0.5) / pairs
        for sd in (-1, 1):
            u = min(max(g + r.uniform(-0.25, 0.25) / pairs, 0), 1)
            a, b, l0 = r.uniform(), r.normal(0, 6), r.uniform(0.85, 1.12)
            if r.uniform() < miss:
                continue
            q, d, side = p.at(u)
            side = unit(np.cross(d, front) + side * (0.25 if side @ np.cross(d, front) > 0 else -0.25))
            up = unit(np.cross(side, d))
            l = size * (0.26 + 0.74 * step(0.0, 0.50, g)) * (1 - 0.45 * step(0.78, 1.0, g)) * l0 * (1 - 0.45 * curl * r.uniform(0.3, 1))
            c, s = np.cos(np.radians(lay + b)), np.sin(np.radians(lay + b))
            go = unit(side * sd * c + d * s + up * r.normal(0.06, 0.10) - UP * droop * r.uniform(0.6, 1.4))
            tip = unit(go - UP * (0.35 + 1.4 * curl) + d * 0.15 - side * sd * 0.8 * curl)
            w = unit(np.cross(up, go)) * wide * fat * l0 * (0.75 + 0.25 * step(0, 0.4, g)) / 2 * (1 - 0.45 * curl)
            m = q + go * l * 0.42 + up * l * 0.03
            e = m + tip * l * 0.58
            V.append([q, m - w, m + w, e])
            nn = unit(up * (1 if up[1] >= 0 else -1) + go * 0.1)
            N_.append([nn, unit(nn - w / np.linalg.norm(w) * cup), unit(nn + w / np.linalg.norm(w) * cup), unit(nn + go * 0.35)])
            v0, v1 = y1, y0
            U.append([[(x0 + x1) / 2, v0], [x0, v0 + (v1 - v0) * 0.42], [x1, v0 + (v1 - v0) * 0.42], [(x0 + x1) / 2, v1]])
            S.append([u] * 4); T.append([0, 0.42, 0.42, 1])
    m = len(V)
    f = (np.array([[0, 1, 2], [1, 3, 2]])[None] + np.arange(m)[:, None, None] * 4).reshape(-1, 3)
    return np.array(V).reshape(-1, 3), f, np.array(N_).reshape(-1, 3), np.array(U).reshape(-1, 2), np.array(S).reshape(-1), np.array(T).reshape(-1)


def frond(c, root, d, long, soft, pairs, size, kind, wind=0.5, curl=0.0, miss=0.05, weak=(), rank=0.0, tip=True, thick=0.0062, droop=0.22, wide=0.0155, floor=None, front=(0.0, 0.50, 0.86)):
    """一整片：轴、两排小叶、梢上顶着的一片长的"""
    r = c.r
    ph = r.uniform()
    p = grow(root, d, long, soft, wind=wind, taper=0.22, power=2.2, weak=weak, wob=0.6, rng=r, floor=floor)
    ride = 0.22 * long / 0.7
    c.add(Ribbon(p, thick * (1 - 0.65 * p.s), c.where['轴'], 40, show=0.95), ride=(0, ride), phase=ph, rank=rank, least=5, heed=2.0)
    seed = int(r.integers(1 << 30))
    v, f, n, uv, s, t = leaflets(p, pairs, size, c.where[kind], np.random.default_rng(seed), droop=droop, miss=miss, curl=curl, wide=wide, front=front)
    v2, f2, n2, uv2, s2, t2 = leaflets(p, pairs, size, c.where[kind], np.random.default_rng(seed), droop=droop, miss=miss * 0.5, curl=curl, wide=wide, fat=1.75, every=2, front=front)
    x = Patch(v, f, n, uv, ride * s ** 1.5 + 0.02 * t, far=(v2, f2, n2, uv2), shake=0.25 + 0.75 * t)
    x.far_ride, x.far_shake = ride * s2 ** 1.5 + 0.02 * t2, 0.25 + 0.75 * t2
    c.add(x, phase=ph, flutter=0.45, rank=rank)
    if tip:
        q = grow(p.p[-1], p.d[-1], size * 0.9, 6, wind=0.5, wob=0.5, rng=r)
        c.add(Ribbon(q, wide * np.sin(np.pi * np.clip(q.s * 0.86 + 0.14, 0, 1)) ** 0.8, c.where[kind], 50, show=0.9), ride=(ride, ride + 0.03), phase=ph, flutter=0.5, rank=rank + 0.3, least=2)
    return p


def fern_a():
    c = Clump(41)
    c.where = atlas.where
    r = c.r
    # 去年的：黑的、卷了的，贴着墙吊着
    for x, long, lean, k in [(-0.09, 0.56, 170, 17), (0.03, 0.66, 177, 19), (0.13, 0.46, -168, 14), (-0.19, 0.42, 160, 13)]:
        frond(c, (x, -0.01, 0.03), aim(abs(lean), 0 if lean > 0 else 180) + [0, 0, 0.10], long, 3, k, 0.070, '叶枯', curl=0.45, miss=0.18, rank=0.5, tip=False, droop=0.6, wind=0.2)
    # 今年的：先拱出来，再垂下去；左边的长，右边的让风按着
    lean_ = lambda a: aim(abs(a), 0 if a > 0 else 180)
    for x, y, a, out, long, soft, k, size, kind, tilt in [
            (-0.03, 0.02, 40, 0.30, 0.84, 9.0, 29, 0.105, '叶一', -0.15), (0.03, 0.03, 12, 0.35, 0.78, 10.0, 28, 0.100, '叶二', 0.10), (0.06, 0.02, -38, 0.35, 0.70, 10.0, 26, 0.095, '叶一', 0.25),
            (-0.07, 0.00, 74, 0.35, 0.78, 12, 27, 0.100, '叶暗', -0.20), (0.00, 0.00, 60, 0.90, 0.60, 16, 23, 0.095, '叶二', 0.0), (0.09, 0.00, -72, 0.40, 0.62, 13, 23, 0.090, '叶暗', 0.30), (-0.12, -0.02, 104, 0.35, 0.62, 12, 23, 0.085, '叶一', -0.25), (0.05, -0.01, -20, 1.10, 0.56, 18, 21, 0.090, '叶暗', 0.1)]:
        frond(c, (x, y, 0.03), lean_(a) + [0, 0, out], long, soft, k, size, kind, miss=0.05, wind=0.22, front=(tilt, 0.50, 0.86))
    # 根上一团黑毛，把缝塞住
    m = 40
    root = np.stack([r.normal(0, 0.09, m), r.normal(0, 0.022, m), np.full(m, 0.0)], 1)
    way = np.stack([r.normal(-0.2, 0.6, m), r.normal(-0.3, 0.7, m), r.uniform(0.3, 1.0, m)], 1)
    c.add(spikes(root, unit(way) * r.uniform(0.03, 0.07, m)[:, None], 0.013, c.where['根毛'], 0.0, r), phase=0.5, rank=0.3)
    return c


if __name__ == '__main__':
    atlas = sheet(900)
    c = fern_a()
    save('zc_fern_a', atlas, c.mesh(1500, ground=-9), c.mesh(520, far=True, ground=-9))
