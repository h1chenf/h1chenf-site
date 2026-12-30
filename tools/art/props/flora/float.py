"""漂在水面上的。镜头几乎贴着水平看过去，平躺的东西只剩一条线，所以每样都有几处翘起来、折起来、戳出水面的。
zc_float_a 萍蓬草：一片圆叶子，缺着口，有的让风掀起半边，有的烂了一半；两个小酒坛样的果子歪在水上。
zc_float_b 冲到一起的断草断芦苇：一溜，左头细右头厚，几根断茬支棱着。
zc_float_c 水里拖着的长水草：全顺着水往左淌，梢上露出水面一点。"""
import sys
from kit import *
import paint
from reed import cut_end, ring


def lily(seed, real, tone=0.20, rot=0.3):
    """萍蓬草的叶子：中脉粗，侧脉从中脉斜出去、快到边上分岔；蜡面，水在上头站成一粒一粒；烂的地方先黑后破"""
    def paint_(w, h):
        X, Y = np.meshgrid((np.arange(w) + 0.5) / w * 2 - 1, 1 - (np.arange(h) + 0.5) / h * 2)
        u = np.hypot(X, Y)
        ax = np.abs(X)
        k = (Y - ax * 0.75) * 6.5 + 0.35 * noise(X * 3, Y * 3, seed) + 0.5 * (X > 0)
        near = np.abs(k - np.round(k)) / 6.5 * real[0] / 2
        thick = 3.2 * (1 - 0.75 * ax) + 0.6
        vein = np.exp(-(near / thick) ** 2) * step(-1.1, -0.7, Y - ax * 0.75)
        k2 = (Y - ax * 1.25) * 13 + 0.5 * noise(X * 4, Y * 4, seed + 1)
        twig = np.exp(-(np.abs(k2 - np.round(k2)) / 13 * real[0] / 2 / 1.0) ** 2) * step(0.45, 0.75, ax)
        rib = np.exp(-(X * real[0] / 2 / (4.6 * (1 - 0.45 * np.clip(Y, -1, 1)))) ** 2) * step(-0.62, -0.50, Y)
        old = step(-0.12, 0.28, fbm(X * 2.2 + 3, Y * 2.2, seed + 2, 4) + 0.7 * step(0.55, 1.0, u) - 0.1)
        dead = step(0.70 - rot * 0.5, 0.86 - rot * 0.5, 0.5 + 0.42 * fbm(X * 3.4 + 20, Y * 3.4, seed + 3, 4) + 0.20 * fbm(X * 11, Y * 11, seed + 8, 3) + 0.22 * (u - 0.5))
        t = tone * (0.60 + 0.40 * old) * (1 + 0.8 * rib + 0.55 * vein + 0.2 * twig) * (1 + 0.24 * fbm(X * 9, Y * 9, seed + 4, 3)) * (1 - 0.62 * dead) * (1 - 0.35 * bell(old - 0.45, 0.2))
        bead = step(0.34, 0.60, noise(X * real[0] / 16, Y * real[0] / 16, seed + 5)) * (1 - dead)
        pool = step(0.10, 0.40, fbm(X * 1.8 + 9, Y * 1.8, seed + 6, 3)) * (1 - dead) * step(0.95, 0.6, u)
        h_ = 1.8 * rib + 1.0 * vein + 0.4 * twig + 1.2 * fbm(X * 4, Y * 4, seed + 7, 3) + 0.9 * bead - 1.2 * dead
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.GREEN, paint.BROWN, old), h=h_ * (1 - 0.75 * pool), rough=0.60 + 0.10 * old - 0.24 * pool - 0.12 * bead + 0.24 * dead, damp=0.40 + 0.4 * pool + 0.2 * bead - 0.2 * dead, ao=1 - 0.4 * dead, real=real)
    return paint_


def pad(c, at, size, turn, tile, seed, tilt=0.0, hinge=0.0, lift=0.10, bite=(), rank=0.0, long=1.24, notch=0.30, tall=0.004):
    """一片漂着的叶子：缺口在根上。turn 尖朝哪边（0 左，90 朝镜头）；tilt 让风掀起来几度、hinge 从哪边掀；bite = [(哪个方向, 多宽, 留几成)…] 烂掉的缺口"""
    x0, y0, x1, y1 = c.where[tile]

    def make(m, rings):
        th = np.linspace(notch, 2 * np.pi - notch, m + 1)                # 从缺口一边绕到另一边，0 正对缺口
        lobe = 1 - 0.30 * bell(th - notch, 0.16) - 0.30 * bell(th - 2 * np.pi + notch, 0.16)
        edge = (0.66 + 0.34 * (1 - np.cos(th)) / 2) * lobe * (1 + 0.05 * noise(th * 2.2, 0 * th + 1.5, seed) + 0.03 * noise(th * 6, 0 * th + 4.5, seed))
        for g, wide, keep in bite:
            edge = edge * (1 - (1 - keep) * step(wide, wide * 0.55, np.abs(th - g)))
        us = np.linspace(0, 1, rings + 1)[1:]
        P, UV, U = [[0, 0]], [], [0.0]
        for u in us:
            P += [[u * e * -np.cos(t) * long, u * e * np.sin(t)] for t, e in zip(th, edge)]
            U += [u] * (m + 1)
        P, U = np.array(P), np.array(U)
        P[:, 0] -= 0.18 * (P[:, 0] > 9)                                  # 根在缺口底
        t_ = np.concatenate([[0], np.tile(th, len(us))])
        y = size * lift * U ** 2.2 * (0.35 + 1.1 * np.maximum(noise(t_ * 1.7 + 0.3, U * 0 + 2.5, seed + 1), -0.25)) + size * 0.05 * U * np.abs(np.sin(t_)) + size * 0.028 * U * noise(t_ * 5, U * 2, seed + 2)
        v = np.stack([P[:, 0] * size, y, P[:, 1] * size], 1)
        f = [[0, 1 + j, 2 + j] for j in range(m)]
        for i in range(len(us) - 1):
            for j in range(m):
                a = 1 + i * (m + 1) + j
                f += [[a, a + m + 1, a + m + 2], [a, a + m + 2, a + 1]]
        uv = np.stack([(x0 + x1) / 2 + np.clip(P[:, 1], -1, 1) * 0.49 * (x1 - x0), (y0 + y1) / 2 - np.clip(P[:, 0] / long, -1, 1) * 0.49 * (y1 - y0)], 1)
        if tilt:                                                         # 掀起来：绕着贴水的那条边转
            h = np.radians(hinge)
            out = np.array([np.cos(h), 0, np.sin(h)])
            low = (v @ out).min()
            q = (v @ out) - low
            a = np.radians(tilt) * step(0.12, 0.75, q / max(q.max(), 1e-6))
            v = v + out * (q * (np.cos(a) - 1))[:, None] + UP * (q * np.sin(a))[:, None]
        a = np.radians(turn)
        R = np.array([[-np.cos(a), 0, np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])   # 尖（+x）转到 turn 那边
        v = v @ R.T
        v = v + np.asarray(at, float)
        v[:, 1] = np.maximum(v[:, 1], at[1] + tall)
        f = np.array(f)
        n = np.zeros_like(v)
        fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
        for k in range(3):
            np.add.at(n, f[:, k], fn)
        n = unit(n)
        n = np.where(n[:, 1:2] < 0, -n, n)
        return (v, f, n, uv), U
    (m, U), (far, U2) = make(13, 2), make(7, 1)
    p = Patch(*m, 0.0, far=far, shake=0.25 * U ** 2 if tilt else 0.0)
    if tilt:
        p.far_shake = 0.25 * U2 ** 2
    c.add(p, phase=c.r.uniform(), flutter=0.6 if tilt else 0.0, rank=rank)


def flask(c, at, d, size, ph):
    """果子：小酒坛，肚子圆，脖子细，口上一个盘"""
    d = unit(d)
    q = Path(np.linspace(0, 1, N + 1), at + d * (np.linspace(0, 1, N + 1) * size)[:, None], np.tile(d, (N + 1, 1)), np.tile(unit(np.cross(d, CAM)), (N + 1, 1)), size)
    s = q.s
    rad = size * np.interp(s, [0, 0.06, 0.30, 0.55, 0.74, 0.86, 0.90, 1.0], [0.10, 0.24, 0.40, 0.36, 0.19, 0.15, 0.27, 0.25])
    c.add(Tube(q, rad, c.where['果'], sides=7, cap=True), ride=(0.02, 0.02), phase=ph, rank=0, least=6, heed=6)


def float_a():
    c = Clump(91)
    c.where = atlas.where
    r = c.r
    # x、z、多大、尖朝哪边、哪种、掀几度、从哪边掀、烂掉的口
    for k, (x, z, size, turn, tile, tilt, hinge, bite) in enumerate([
            (0.10, 0.02, 0.185, 200, '叶一', 0, 0, ()), (-0.34, 0.16, 0.160, 150, '叶二', 0, 0, [(3.6, 0.55, 0.45)]), (0.52, -0.14, 0.175, 250, '叶一', 0, 0, ()), (-0.12, -0.26, 0.150, 60, '叶二', 0, 0, ()),
            (0.42, 0.24, 0.150, 320, '叶二', 0, 0, [(1.7, 0.5, 0.35)]), (0.88, 0.06, 0.160, 280, '叶一', 0, 0, ()), (-0.70, -0.06, 0.140, 170, '叶一', 0, 0, ()), (1.10, -0.24, 0.115, 30, '叶二', 0, 0, ()),
            (0.24, -0.40, 0.165, 100, '叶一', 20, 0, ()), (-0.46, -0.30, 0.150, 200, '叶二', 24, 24, [(4.4, 0.4, 0.5)]), (0.76, 0.34, 0.120, 10, '叶一', 15, -30, ()), (-1.02, 0.12, 0.110, 140, '叶二', 0, 0, ()), (-1.22, -0.16, 0.085, 210, '叶一', 0, 0, ())]):
        pad(c, (x, 0.0025 * (k % 4), z), size, turn, tile, 300 + 7 * k, tilt=tilt, hinge=hinge, bite=bite, lift=[0.10, 0.26, 0.06, 0.18][k % 4] if not tilt else 0.08, rank=0 if size > 0.13 else 0.3)
    # 还卷着的嫩叶子，从水里戳出来两支
    for x, z, h, lean in [(-0.05, 0.10, 0.13, 30), (0.66, -0.02, 0.08, 52)]:
        q = grow((x, -0.05, z), aim(lean, 20), h + 0.05, 5, wind=0.6, wob=2.0, rng=r)
        c.add(Tube(q, 0.0125 * np.maximum(np.sin(np.pi * np.clip(q.s * 0.92 + 0.10, 0, 1)), 0.05) ** 0.7, c.where['茎'], sides=4, flat=np.full(N + 1, 0.6)), ride=(0, 0.05), phase=r.uniform(), rank=0.2, least=4, heed=2)
    # 果子，杆子从水里出来
    for x, z, long, lean, face, size in [(0.30, 0.12, 0.17, 24, 20, 0.052), (-0.58, 0.06, 0.12, 50, 10, 0.044)]:
        q = grow((x, -0.05, z), aim(lean, face), long, 2.0, wind=0.3, wob=0.6, rng=r)
        ph = r.uniform()
        c.add(Tube(q, np.full(N + 1, 0.0065), c.where['茎'], sides=3), ride=(0, 0.02), phase=ph, rank=0.1, least=2)
        flask(c, q.p[-1], unit(q.d[-1] + [-0.2, 0.3, 0.2]), size, ph)
    # 水面上拐来拐去的几根断茎
    for x, z, long, face in [(0.98, 0.20, 0.70, 14), (0.0, 0.34, 0.52, -20), (-0.30, -0.12, 0.60, 30)]:
        s = np.linspace(0, 1, N + 1)
        p = np.stack([x - s * long, 0.004 + 0.018 * bell(s - 0.4, 0.06), z + 0.10 * np.sin(s * 7 + face) * long + np.radians(face) * s * long * 0.4], 1)
        d = unit(np.gradient(p, axis=0))
        q = Path(s, p, d, unit(np.cross(d, UP)), long)
        c.add(Ribbon(q, 0.013 * (1 - 0.5 * q.s), c.where['茎'], 0, show=0.0), ride=(0, 0), phase=0.4, rank=0.5, least=5, heed=1)
    return c


def sheet_a(seed):
    a = Atlas(512, 512)
    a.box('叶一', 0, 0, 256, 256, lily(seed + 1, (340, 420), tone=0.20, rot=0.18))
    a.box('叶二', 0, 256, 256, 256, lily(seed + 2, (320, 400), tone=0.16, rot=0.46))
    a.box('茎', 256, 0, 64, 512, paint.cane(seed + 3, (40, 400), [], tone=0.10, foot=(0.0, 0.1)))
    a.box('果', 320, 0, 128, 128, paint.pod_side(seed + 4, (130, 60), tone=0.12))
    a.full[128:, 320:] = a.full[127:128, 320:321]
    a.full[:128, 448:] = a.full[:128, 447:448]
    return a


def sheet_b(seed):
    a = Atlas(1024, 512)
    k = dict(veins=3, fine=0.45)
    a.column(48, ('草亮', 1024, paint.leaf(seed + 1, (24, 700), tone=0.27, dry=1.0, fold=0.4, foot=(-0.2, -0.1), black=0.0, rot=0.10, **k)))
    a.column(48, ('草暗', 1024, paint.leaf(seed + 2, (24, 700), tone=0.18, dry=0.8, dim=True, foot=(-0.2, -0.1), black=0.0, **k)))
    a.column(48, ('草烂', 1024, paint.leaf(seed + 3, (24, 600), tone=0.16, dry=1.1, rot=0.30, foot=(-0.2, -0.1), black=0.0, **k)))
    a.column(44, ('杆', 1024, paint.cane(seed + 4, (45, 1200), [0.10, 0.27, 0.45, 0.62, 0.80], tone=0.17, foot=(-0.2, -0.1), mark=0.55)))
    a.column(44, ('短杆', 768, paint.cane(seed + 5, (45, 900), [0.12, 0.45, 0.78], tone=0.12, foot=(-0.2, -0.1), mark=0.55)), ('口', 44, ring(seed + 6, (24, 24))), ('茬', 212, paint.snap(seed + 7, (16, 80))))
    a.column(44, ('绺一', 512, paint.lock(seed + 8, (20, 150), tone=0.17)), ('绺二', 512, paint.lock(seed + 9, (20, 150), tone=0.13)))
    a.column(56, ('丝一', 1024, strand(seed + 10, (26, 900), tone=0.10)))
    a.column(52, ('丝二', 1024, strand(seed + 11, (26, 900), tone=0.055)))
    a.column(128, ('毯', 1024, mat(seed + 12, (190, 900))))
    return a


def strand(seed, real, tone=0.08):
    """泡在水里的长水草：一股细丝贴在一起，滑"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        y = s * real[1]
        way = x + 0.5 * noise(y / 120, 0 * s, seed)
        f = noise(way * 2.4, y / 160, seed + 1)
        g = noise(way * 6, y / 60, seed + 2)
        t = tone * (0.5 + 0.7 * step(-0.3, 0.4, f)) * (1 + 0.4 * g)
        run = step(0.05, 0.45, f) * step(-0.2, 0.3, noise(y / 50, 0 * s + 3, seed + 3))
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.GREEN, paint.BROWN, step(-0.2, 0.5, g)), h=0.7 * f + 0.3 * g, rough=0.62 - 0.24 * run, damp=0.4 + 0.5 * run, ao=0.6 + 0.4 * step(-0.5, 0.2, f), real=real)
    return paint_


def mat(seed, real, many=150, tone=0.085):
    """绞成一片的水草：一根压一根，多半顺着水流的方向走，压在底下的黑"""
    def paint_(w, h):
        r = np.random.default_rng(seed)
        x, s = paint.grid(w, h)
        X, y = x * real[0] / 2, s * real[1]
        t = np.full_like(s, 0.010)
        z = 0 * s
        ao = np.full_like(s, 0.35)
        wet = 0 * s
        for k in range(many):
            up = k / many
            at, wave, ph, half = r.uniform(-1.1, 1.1) * real[0] / 2, r.uniform(5, 26), r.uniform(0, 6.3), r.uniform(1.8, 4.2)
            slant = r.normal(0, 0.05)
            mid = at + slant * (y - real[1] / 2) + wave * np.sin(y / r.uniform(45, 130) + ph)
            a, b = sorted(r.uniform(-60, real[1] + 60, 2))
            q = np.abs(X - mid) / (half * np.maximum(np.sqrt(np.clip((y - a) * (b - y), 0, None)) / (b - a + 1) * 2, 0.01))
            on = (q < 1) & (y > a) & (y < b)
            lit = tone * r.uniform(0.4, 1.25) * (0.35 + 0.65 * up)
            shade = lit * (1 - 0.45 * q ** 2) * (1 + 0.35 * noise(X / 1.6 + k, y / 60, seed + 1))
            t = np.where(on, shade, t * np.where((q < 1.7) & (y > a) & (y < b), 0.55, 1.0))
            z = np.where(on, 3.0 * up + 1.3 * (1 - q ** 2), z)
            ao = np.where(on, 0.55 + 0.45 * up, ao * np.where((q < 1.7) & (y > a) & (y < b), 0.7, 1.0))
            wet = np.where(on, r.uniform() * (0.4 + 0.6 * up), wet)
        run = step(0.45, 0.8, wet)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.GREEN, paint.BROWN, wet), h=z, rough=0.70 - 0.32 * run, damp=0.35 + 0.55 * run, ao=np.clip(ao, 0.1, 1), real=real)
    return paint_


def float_b():
    c = Clump(97)
    c.where = atlas.where
    r = c.r
    thick = lambda x: 0.25 + 0.75 * step(-1.2, 0.55, x) * step(1.25, 0.85, x)              # 左头细右头厚
    for k in range(58):                                               # 一层层摞着的断叶子
        x = 1.05 - 2.2 * r.beta(1.1, 1.7)
        t = thick(x)
        face = r.normal(0, 15) if k % 5 else r.uniform(35, 145)
        long = r.uniform(0.22, 0.85) if k % 5 else r.uniform(0.15, 0.40)
        q = grow((x + long * 0.4 * (1 if k % 5 else 0), 0.006 + 0.055 * t * r.uniform() ** 1.5, r.normal(0, 0.11) * t + 0.05 * np.sin(x * 2.6)), aim(r.uniform(80, 93), face), long, r.uniform(2, 12), wind=0.1, wob=2.0, rng=r, floor=0.002)
        s = q.s
        w = r.uniform(0.015, 0.027) * (0.6 + 0.4 * step(0, 0.1, s)) * (1 - 0.75 * step(0.55, 1.0, s))
        c.add(Ribbon(q, w, c.where[['草暗', '草烂', '草亮', '草暗'][k % 4]], r.uniform(20, 75) + r.uniform(-60, 60) * s, show=0.35, v0=r.uniform(0, 0.3), v1=r.uniform(0.6, 1.0)), ride=(0, 0.02), phase=r.uniform(), rank=0.05 + 0.9 * r.uniform(), least=2, heed=0.8)
    for x, y, z, long, face, lean in [(1.05, 0.03, 0.02, 1.30, 5, 89), (0.70, 0.05, -0.06, 0.95, -9, 88), (0.95, 0.02, 0.12, 0.62, 24, 90), (0.10, 0.02, 0.06, 0.80, -4, 90), (0.98, 0.045, -0.10, 0.55, 62, 87)]:      # 断芦苇杆，长的压在上头
        q = grow((x, y, z), aim(lean, face), long, 0.8, wind=0.05, wob=0.2, rng=r, floor=0.006)
        c.add(Tube(q, np.full(N + 1, r.uniform(0.0085, 0.0110)), c.where['杆'], sides=4, v1=long / 1.2, cap=True), ride=(0, 0), phase=r.uniform(), rank=0.1, least=2, heed=1.5)
    # 支棱着的：几截断杆子、几片折起来的叶子
    for x, z, lean, face, h in [(0.62, 0.02, 36, 10, 0.22), (0.80, -0.05, -28, 40, 0.17), (0.34, 0.05, 58, -15, 0.24), (0.98, 0.06, 12, 0, 0.12)]:
        cut_end(c, np.array([x, -0.02, z]), aim(lean, face), h, 0.0092, np.array([-0.7, 0.2, 0.6]), 0.2)
    for x, z, lean, face, long, at in [(0.72, 0.04, 14, 20, 0.34, 0.45), (0.46, -0.04, 30, -10, 0.42, 0.55), (0.90, 0.00, -24, 0, 0.30, None), (0.12, 0.02, 48, 10, 0.34, None), (0.60, 0.09, -8, 30, 0.22, 0.4), (-0.30, 0.0, 52, 0, 0.22, None)]:
        q = grow((x, 0.0, z), aim(lean, face), long, 2.0 if at else 9.0, wind=0.7, weak=[(at, 0.002)] if at else (), wob=1.0, rng=r, floor=0.004)
        c.add(Ribbon(q, 0.021 * np.maximum(1 - q.s ** 2.5, 0), c.where[['草亮', '草暗'][int(long * 100) % 2]], r.uniform(20, 70), show=0.7), ride=(0, 0.10), phase=r.uniform(), flutter=0.6, rank=0.2, least=3, heed=1.2)
    # 右头卡着一根芦苇的穗，湿成一撮
    from reed import plume
    plume(c, np.array([0.52, 0.085, 0.07]), unit([-0.9, 0.12, 0.25]), 0.27, 0.02, 0.3, body=4, wet=1.6)
    m = 46
    x = 1.10 - 2.3 * r.beta(1.1, 1.8, m)
    at = np.stack([x, np.full(m, 0.004), r.normal(0, 0.13, m)], 1)
    c.add(spikes(at, unit(np.stack([r.normal(0, 1, m), r.uniform(0.0, 0.35, m), r.normal(0, 0.6, m)], 1)) * r.uniform(0.03, 0.12, m)[:, None], r.uniform(0.012, 0.018, m), c.where['草烂'], 0.0, r), phase=0.4, rank=0.5)
    return c


def float_c():
    """水草：绞成三片毯子浮在水面上，一高一低地拱着，顺着水往左拖出长尾巴；根从右边水底下斜着上来"""
    c = Clump(101)
    c.where = atlas.where
    r = c.r

    def raft(x0, z0, long, wide, tall, seed, nx=9, nz=4):
        """一片毯子：上水那头圆，下水那头拖成尖；中间一道一道拱起来，边沉进水里"""
        x_0, y_0, x_1, y_1 = c.where['毯']

        def lay(nx, nz):
            g, v = np.linspace(0, 1, nx), np.linspace(-1, 1, nz)
            G, V = np.meshgrid(g, v, indexing='ij')
            half = wide / 2 * np.interp(G, [0, 0.10, 0.35, 0.70, 1.0], [0.15, 0.72, 1.0, 0.62, 0.10]) * (1 + 0.35 * noise(G * 5, V * 1.5 + 3, seed))
            hump = 0.45 + 0.55 * noise(G * 5.5, V * 1.6, seed + 1) + 0.35 * noise(G * 12, V * 3, seed + 2)
            y = tall * np.clip(hump, 0.12, 1.3) * (1 - np.abs(V) ** 2.2) * step(0, 0.12, G) * step(1.0, 0.75, G) - 0.012 * (np.abs(V) > 0.99) - 0.010 * (G < 0.01) - 0.010 * (G > 0.99)
            x = x0 - G * long + 0.03 * noise(V * 2, G * 2, seed + 3)
            z = z0 + V * half + 0.10 * wide * np.sin(G * 5 + seed)
            p = np.stack([x, y, z], -1)
            du, dv = np.gradient(p, axis=0), np.gradient(p, axis=1)
            n = unit(np.cross(du, dv).reshape(-1, 3))
            n = np.where(n[:, 1:2] < 0, -n, n)
            uv = np.stack([(x_0 + x_1) / 2 + V * 0.5 * (x_1 - x_0), y_1 + (y_0 - y_1) * np.clip(G * long / 0.9 + 0.13 * (seed % 3), 0, 1)], -1).reshape(-1, 2)
            f = []
            for i in range(nx - 1):
                for j in range(nz - 1):
                    a, b_, c_, d = i * nz + j, i * nz + j + 1, (i + 1) * nz + j + 1, (i + 1) * nz + j
                    f += [[a, d, c_], [a, c_, b_]]
            return p.reshape(-1, 3), np.array(f), n, uv
        c.add(Patch(*lay(nx, nz), 0.0, far=lay(5, 3), shake=0.0), phase=r.uniform(), rank=0.05)

    def line(x0, z0, long, bend, ph, wide, kind, rank, y0=0.004, dive=False, hump=()):
        s = np.linspace(0, 1, N + 1)
        x = x0 - s * long
        z = z0 + bend * (0.09 * np.sin(s * long * 4.4 + ph) + 0.03 * np.sin(s * long * 11 + ph * 2.3)) - bend * 0.09 * np.sin(ph) * (1 - s)
        y = y0 - 0.022 * step(0.86, 1.0, s) - (0.16 * step(0.30, 0.0, s) if dive else 0)
        for at, tall, w in hump:
            y = y + tall * bell(s - at, w)
        p = np.stack([x, y, z], 1)
        d = unit(np.gradient(p, axis=0))
        q = Path(s, p, d, unit(np.cross(d, UP)), long)
        w = wide * (0.8 + 0.2 * np.sin(s * 9 + ph)) * np.maximum(1 - s ** 4, 0)
        c.add(Ribbon(q, w, c.where[kind], r.uniform(-25, 25), show=0.0), ride=(0, 0), phase=r.uniform(), rank=rank, least=4, heed=0.6)

    for x0, z0, long, wide, tall, seed, many in [(0.62, 0.05, 0.78, 0.30, 0.046, 4, 9), (-0.05, -0.24, 0.50, 0.20, 0.032, 11, 6), (-0.34, 0.22, 0.40, 0.17, 0.026, 18, 5)]:
        raft(x0, z0, long, wide, tall, seed)
        for k in range(many):                                       # 从毯子里拖出去的长丝
            g = r.uniform(0.35, 0.85)
            line(x0 - long * g, z0 + r.normal(0, wide * 0.22), r.uniform(0.5, 1.05) * (0.7 + long * 0.5), r.uniform(0.35, 0.9), r.uniform(0, 6.3), r.uniform(0.014, 0.024), '丝一' if k % 3 == 0 else '丝二', k / many * 0.9 + 0.05, y0=0.004 + 0.003 * (k % 3))
        for k in range(3):                                          # 横着绞在上头的几根，拱起来
            line(x0 - long * r.uniform(-0.05, 0.25), z0 + r.normal(0, wide * 0.2), long * r.uniform(0.7, 1.0), r.uniform(0.6, 1.2), r.uniform(0, 6.3), 0.018, '丝一', 0.3 + 0.2 * k, y0=tall * 0.75, hump=[(r.uniform(0.3, 0.7), tall * r.uniform(0.10, 0.28), 0.15)])
    for k in range(7):                                              # 根那头：从水底下斜着上来
        line(1.28 + r.uniform(-0.2, 0.15), 0.05 + r.normal(0, 0.07), r.uniform(0.7, 1.0), r.uniform(0.3, 0.7), r.uniform(0, 6.3), r.uniform(0.015, 0.024), '丝二', r.uniform(0.1, 0.9), dive=True)
    return c


# 哪一件：贴图、种子、近处几面、远处几面、借谁的贴图
MAKE = {'a': (float_a, sheet_a, 1500, 760, 230, None), 'b': (float_b, sheet_b, 1540, 900, 290, None), 'c': (float_c, sheet_b, 1540, 560, 170, 'zc_float_b')}

if __name__ == '__main__':
    for k in sys.argv[1:] or MAKE:
        make, sheet, seed, near, far, tex = MAKE[k]
        atlas = sheet(seed)
        c = make()
        save('zc_float_' + k, atlas, c.mesh(near), c.mesh(far, far=True), tex=tex)
