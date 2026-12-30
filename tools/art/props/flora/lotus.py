"""残荷。zc_lotus_a：六七根弯杆子挑着塌下来的破叶子；一根折成三角扎回水里，莲蓬低着头。
叶子怎么塌是算出来的（cloth.py）；杆子是硬的，一折就是一个死角，和芦苇那种弧正好两样。"""
from kit import *
from cloth import Brolly, Leaf
import paint


def sheet(seed, leaves=4):
    a = Atlas(1024, 1024)
    z = 448
    for k in range(leaves):
        a.box('叶%d' % k, (k % 2) * z, (k // 2) * z, z, z, paint.pad(seed + 20 * k, (600, 600), tone=[0.25, 0.17, 0.22, 0.14][k], rot=[0.35, 0.55, 0.30, 0.60][k]))
    a.box('杆一', 896, 0, 64, 1024, paint.thorny(seed + 91, (57, 1500), tone=0.15))
    a.box('杆二', 960, 0, 64, 1024, paint.thorny(seed + 92, (57, 1300), tone=0.11))
    a.box('蓬侧', 0, 896, 256, 128, paint.pod_side(seed + 93, (330, 80)))
    a.box('蓬面', 256, 896, 128, 128, paint.pod_top(seed + 94, (112, 112)))
    a.box('蓬面二', 384, 896, 128, 128, paint.pod_top(seed + 95, (112, 112), holes=12, tone=0.12))
    a.box('卷叶', 512, 896, 256, 128, paint.leaf(seed + 96, (90, 300), tone=0.16, dry=0.5, fold=0.0, foot=(0, 0.2)))
    a.box('茬', 768, 896, 128, 128, paint.snap(seed + 97, (30, 60), tone=0.18))
    return a


def stem(c, root, long, lean, face, soft, head=1.0, weak=(), wind=0.35, thick=0.0235, kind='杆一', ph=None, taper=0.6):
    r = c.r
    ph = r.uniform() if ph is None else ph
    p = grow(root, aim(lean, face), long, soft, wind=wind, taper=taper, power=2.2, head=head, weak=weak, wob=0.35, rng=r)
    rad = thick / 2 * (1 - 0.22 * p.s)
    flat = np.ones(N + 1)
    for at, k in weak:                                               # 折的地方瘪了
        rad = rad * (1 - 0.18 * bell(p.s - at - 0.01, 0.022))
        flat = flat * (1 - 0.45 * bell(p.s - at - 0.01, 0.022))
    ride = min(max(p.p[:, 1].max(), 0.2) / 2.7, 1.0)
    c.add(Tube(p, rad, c.where[kind], sides=5, flat=flat), ride=(0, ride), phase=ph, rank=0, least=5, heed=2.0)
    return p, ph, ride


def hang(c, p, ph, ride, tile, radius, seed, nose=None, fine=(22, 6), rough=(11, 3), rank=0, **how):
    """杆子头上挂一片叶子"""
    L = Brolly(seed, radius, p.p[-1], p.d[-1] if nose is None else nose, **how)
    v, f, n, uv, u = L.mesh(*fine, c.where[tile])
    v2, f2, n2, uv2, u2 = L.mesh(*rough, c.where[tile])
    s = Patch(v, f, n, uv, ride + 0.05 * u, far=(v2, f2, n2, uv2), shake=u)
    s.far_ride, s.far_shake = ride + 0.05 * u2, u2
    return c.add(s, phase=ph, flutter=0.8, rank=rank)


def pod(c, at, d, size, ride, ph, side='蓬侧', top='蓬面', sag=0.0, fine=9):
    c.add(Patch(*_pod(c, at, d, size, ph, side, top, sag, fine, [(0.0, 0.20), (0.16, 0.26), (0.45, 0.62), (0.80, 1.0), (0.97, 1.03), (1.0, 0.93)]), ride,
                far=_pod(c, at, d, size, ph, side, top, sag, 5, [(0.0, 0.20), (0.45, 0.62), (1.0, 1.05)])), phase=ph, rank=0)


def _pod(c, at, d, size, ph, side, top, sag, m, prof):
    """莲蓬：细脖子上一个倒扣的喇叭，面上一个个窝。d 是朝哪儿开口"""
    d = unit(d)
    a = unit(np.cross(d, [0.0, 0.1, 1.0]))
    b = np.cross(d, a)
    q = np.arange(m + 1) * 2 * np.pi / m + ph * 9                 # prof：沿着轴走几成、多粗
    lump = 1 + 0.10 * noise(np.cos(q) * 1.5 + ph * 50, np.sin(q) * 1.5, 3)
    lump[-1] = lump[0]
    V, U, F = [], [], []
    x0, y0, x1, y1 = c.where[side]
    for k, (z, w) in enumerate(prof):
        o = np.cos(q)[:, None] * a * 1.06 + np.sin(q)[:, None] * b * 0.94
        V.append(at + d * z * size * 0.80 + o * (w * size * 0.62 * lump)[:, None] + np.array([0, -sag * size * z * z, 0]))
        U.append(np.stack([x0 + (x1 - x0) * np.arange(m + 1) / m, np.full(m + 1, y1 + (y0 - y1) * z)], 1))
    for k in range(len(prof) - 1):
        for j in range(m):
            i = k * (m + 1) + j
            F += [[i, i + 1, i + m + 2], [i, i + m + 2, i + m + 1]]
    v = np.concatenate(V)
    base = len(v)
    x0, y0, x1, y1 = c.where[top]
    ring = V[-1][:m]
    v = np.concatenate([v, ring, [ring.mean(0) + d * size * 0.05]])
    uv = np.concatenate(U + [np.stack([(x0 + x1) / 2 + np.cos(q[:m]) * 0.49 * (x1 - x0), (y0 + y1) / 2 - np.sin(q[:m]) * 0.49 * (y1 - y0)], 1), [[(x0 + x1) / 2, (y0 + y1) / 2]]])
    F += [[base + j, base + (j + 1) % m, base + m] for j in range(m)]
    f = np.array(F)
    from lib import smooth_normals
    n = np.zeros_like(v)
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    n = unit(n)
    n[m] = n[0] = unit(n[m] + n[0])
    return v, f, n, uv


def furl(c, p, ph, ride, long, wide):
    """没展开就枯了的一片：卷成一支笔，尖上耷着"""
    r = c.r
    q = grow(p.p[-1] - p.d[-1] * 0.03, p.d[-1], long, 1.6, wind=0.8, taper=0.5, wob=0.6, rng=r)
    s = q.s
    c.add(Tube(q, wide / 2 * (0.25 + 0.75 * step(0, 0.30, s)) * np.maximum(1 - step(0.45, 1.04, s), 0.05), c.where['卷叶'], sides=5, flat=np.full(N + 1, 0.7)), ride=(ride, ride + 0.03), phase=ph, rank=0.2, least=5)


def lotus_a():
    c = Clump(5)
    c.where = atlas.where
    y = -0.30
    # 领头的一根：往左弯过去，梢头挂着最大的一片，收了一半的破伞
    p, ph, ride = stem(c, (0.26, y, 0.02), 1.98, 0, 10, 0.80, head=1.3, thick=0.026)
    hang(c, p, ph, ride, '叶0', 0.58, 17, nose=(-0.45, 0.86, 0.22), rough=(22, 2), soft=26, slits=((0.55, 0.45),), broken=0.6, ragged=0.12)
    # 一根莲蓬从它后头往右岔出来，最高，脖子折了，低头朝下看
    p, ph, ride = stem(c, (0.18, y, -0.22), 2.10, -14, -10, 0.42, head=0.8, weak=[(0.90, 0.010)], thick=0.022, kind='杆二')
    pod(c, p.p[-1], unit([-0.80, -0.16, 0.44]), 0.135, ride, ph, fine=12)
    # 折成三角扎回水里的一根，梢头那片一半泡在水里
    p, ph, ride = stem(c, (-0.12, y, 0.26), 2.16, 3, 20, 0.45, head=1.6, weak=[(0.60, 0.0008)], kind='杆二')
    hang(c, p, ph, ride, '叶1', 0.46, 77, nose=(-1.0, -0.2, 0.1), fine=(22, 5), soft=24, slits=((0.40, 0.35),), floor=0.004, broken=0.7, ragged=0.13)
    # 右边一根矮的，叶子半边还硬撑着，像顶破帽子
    p, ph, ride = stem(c, (0.92, y, -0.16), 1.26, -7, 30, 0.6, head=0.7)
    hang(c, p, ph, ride, '叶2', 0.46, 35, nose=(0.2, 0.9, 0.4), fine=(22, 5), soft=40, hold=(0.95, 0.18, 0.08), slits=((0.75, 0.40), (0.30, 0.40)), broken=0.5, ragged=0.13)
    # 当中靠后一根半高的，叶子全耷下来裹住了杆子
    p, ph, ride = stem(c, (0.52, y, -0.26), 1.30, 3, -20, 0.8, head=1.0, kind='杆二')
    hang(c, p, ph, ride, '叶3', 0.40, 88, nose=(-0.35, 0.90, -0.10), fine=(22, 4), soft=44, slits=((0.5, 0.5),), broken=0.7, ragged=0.14, rank=0.3)
    # 最左头一个小莲蓬，折了脖子快挨着水
    p, ph, ride = stem(c, (-0.50, y, -0.06), 1.20, 5, 10, 0.7, head=1.2, weak=[(0.74, 0.002)], thick=0.020)
    pod(c, p.p[-1], unit(p.d[-1] + [0, 0, 0.75]), 0.110, ride, ph, top='蓬面二')
    # 两根空杆子从半腰折了，斜着搭过去扎进水里，跟前头几根交叉
    stem(c, (0.66, y, 0.34), 1.66, -4, 20, 0.5, head=0.6, weak=[(0.44, 0.0008)], thick=0.020)
    stem(c, (0.02, y, -0.30), 1.90, -9, -20, 0.5, head=0.6, weak=[(0.56, 0.0010)], thick=0.020, kind='杆二', wind=0.2)
    # 一支没展开的，几根断头的
    p, ph, ride = stem(c, (0.76, y, 0.12), 1.00, 0, 40, 0.8, head=0.4, thick=0.020)
    furl(c, p, ph, ride, 0.28, 0.060)
    for x, z, h, lean in [(1.16, 0.10, 0.70, -16), (0.10, 0.34, 0.52, 12), (-0.28, -0.20, 0.46, -8), (0.40, 0.18, 0.42, 6)]:
        p, ph, ride = stem(c, (x, y, z), h, lean, 0, 0.3, head=0, thick=0.022, kind='杆二')
        for k in range(2):
            t = grow(p.p[-1] - p.d[-1] * 0.015, unit(p.d[-1] + c.r.normal(0, 0.25, 3)), c.r.uniform(0.03, 0.07), 1, wind=0)
            c.add(Ribbon(t, 0.016 * (1 - t.s), c.where['茬'], 70), ride=(ride, ride), phase=ph, rank=0.7, least=1)
    # 趴在水上的一片，边翘着
    L = Leaf(77, 0.36, (-1.14, 0.012, 0.22), (0.08, 1.0, 0.10), slits=((0.15, 0.30), (0.5, 0.4), (0.83, 0.5)), pleat=0.18, stiff=1.5, shrink=0.30, curl=-0.10, water=0.0, float_=0.9, wind=(-0.3, 0, 0), flute=0.12)
    v, f, n, uv, u = L.mesh(18, 4, c.where['叶3'])
    v2, f2, n2, uv2, u2 = L.mesh(12, 2, c.where['叶3'])
    c.add(Patch(v, f, n, uv, 0.02, far=(v2, f2, n2, uv2)), phase=0.3, flutter=0.05, rank=0)
    return c


if __name__ == '__main__':
    atlas = sheet(300)
    c = lotus_a()
    save('zc_lotus_a', atlas, c.mesh(2200), c.mesh(740, far=True))
