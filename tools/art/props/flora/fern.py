"""蕨。一根细轴两排小叶，像蜈蚣。小叶一片四个三角（当中宽、梢子自己弯；远处那份两个），不用透明贴图。
zc_fern_a 石缝里长出来的：背后墙上一道斜缝（原点在缝当中，墙在 z = 0），三处各长出几片，长的有一米，短的一拃，全让风带着往左；三根嫩头还卷着。
zc_fern_b 地上长的大蕨，两米宽：里头几片还拱着，外头一圈枯了塌在地上，有的从半腰折了。一片小叶自己又是一排裂片（画在贴图里）。"""
import argparse, sys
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


def leaflets(p, pairs, size, tile, r, lay=24, droop=0.22, miss=0.05, curl=0.0, t0=0.12, wide=0.0155, fat=1.0, every=1, cup=0.25, front=(0.0, 0.50, 0.86), fine=False, blow=0.0, form=None):
    """两排小叶。form 从根到梢小叶有多长（不给就照石缝蕨）。lay 往梢上斜多少度，droop 自己往下耷多少，miss 掉了几成，curl 枯了往里卷几成，blow 让风扯过去几成。front 叶面朝哪边（长在墙上的朝外朝上，朝着镜头）。
    fine = 一片四个三角（梢子自己弯），不然两个。返回 v, f, n, uv, 走到轴的几成, 小叶上走到几成"""
    front = unit(front)
    x0, y0, x1, y1 = tile
    V, N_, U, S, T = [], [], [], [], []
    a0, a1 = (0.30, 0.68) if form is None else (0.13, 0.62)                # 哪儿最宽：大蕨的小叶根上就宽
    cut = [0, a0, a0, a1, a1, 1] if fine else [0, 0.42, 0.42, 1]
    for k in range(0, pairs, every):
        g = t0 + (1 - t0) * ((k + 0.5) / pairs) ** (1 if form is None else 0.86)
        for sd in (-1, 1):
            u = min(max(g + r.uniform(-0.25, 0.25) / pairs, 0), 1)
            a, b, l0 = r.uniform(), r.normal(0, 6), r.uniform(0.85, 1.12)
            if r.uniform() < miss:
                continue
            q, d, side = p.at(u)
            side = unit(np.cross(d, front) + side * (0.25 if side @ np.cross(d, front) > 0 else -0.25))
            up = unit(np.cross(side, d))
            l = size * ((0.26 + 0.74 * step(0.0, 0.50, g)) * (1 - 0.45 * step(0.78, 1.0, g)) if form is None else form(g)) * l0 * (1 - 0.45 * curl * r.uniform(0.3, 1))
            c, s = np.cos(np.radians(lay + b)), np.sin(np.radians(lay + b))
            go = unit(side * sd * c + d * s + up * r.normal(0.06, 0.10) - UP * droop * r.uniform(0.6, 1.4) + LEFT * blow * r.uniform(0.5, 1.4))
            tip = unit(go - UP * (0.35 + 1.4 * curl) + d * 0.15 - side * sd * 0.8 * curl + LEFT * blow * 0.8)
            w = unit(np.cross(up, go)) * wide * fat * l0 * (0.75 + 0.25 * step(0, 0.4, g) if form is None else 0.40 + 0.60 * form(g)) / 2 * (1 - 0.45 * curl)
            nn = unit(up * (1 if up[1] >= 0 else -1) + go * 0.1)
            ww = w / np.linalg.norm(w) * cup
            if fine:
                m = q + go * l * a0 + up * l * 0.03
                h = m + unit(go + tip) * l * (a1 - a0)
                e = h + tip * l * (1 - a1)
                V.append([q, m - w, m + w, h - w * 0.74, h + w * 0.74, e])
                N_.append([nn, unit(nn - ww), unit(nn + ww), unit(nn - ww + go * 0.2), unit(nn + ww + go * 0.2), unit(nn + go * 0.45)])
            else:
                m = q + go * l * 0.42 + up * l * 0.03
                V.append([q, m - w, m + w, m + tip * l * 0.58])
                N_.append([nn, unit(nn - ww), unit(nn + ww), unit(nn + go * 0.35)])
            v0, v1, xm = y1, y0, (x0 + x1) / 2
            U.append([[xm if j in (0, len(cut) - 1) else (x0 if j % 2 else x1), v0 + (v1 - v0) * t] for j, t in enumerate(cut)])
            S.append([u] * len(cut)); T.append(cut)
    m = len(V)
    one = [[0, 1, 2], [1, 3, 4], [1, 4, 2], [3, 5, 4]] if fine else [[0, 1, 2], [1, 3, 2]]
    f = (np.array(one)[None] + np.arange(m)[:, None, None] * len(cut)).reshape(-1, 3)
    return np.array(V).reshape(-1, 3), f, np.array(N_).reshape(-1, 3), np.array(U).reshape(-1, 2), np.array(S).reshape(-1), np.array(T).reshape(-1)


def frond(c, root, d, long, soft, pairs, size, kind, wind=0.5, curl=0.0, miss=0.05, weak=(), rank=0.0, tip=True, thick=0.0062, droop=0.22, wide=0.0155, floor=None, front=(0.0, 0.50, 0.86), fine=True, blow=0.0, form=None):
    """一整片：轴、两排小叶、梢上顶着的一片长的"""
    r = c.r
    ph = r.uniform()
    p = grow(root, d, long, soft, wind=wind, taper=0.22, power=2.2, weak=weak, wob=0.6, rng=r, floor=floor)
    ride = 0.22 * long / 0.7
    c.add(Ribbon(p, thick * (1 - 0.65 * p.s), c.where['轴'], 40, show=0.95), ride=(0, ride), phase=ph, rank=rank, least=5, heed=2.0)
    seed = int(r.integers(1 << 30))
    how = dict(droop=droop, curl=curl, wide=wide, front=front, blow=blow, form=form)
    v, f, n, uv, s, t = leaflets(p, pairs, size, c.where[kind], np.random.default_rng(seed), miss=miss, fine=fine, **how)
    v2, f2, n2, uv2, s2, t2 = leaflets(p, pairs, size, c.where[kind], np.random.default_rng(seed), miss=miss * 0.5, fat=1.75, every=2, **how)
    if floor is not None:                                              # 趴在地上的，小叶也不许扎进地里
        for a, b in ((v, t), (v2, t2)):
            up = floor + 0.004 + 0.030 * b * (0.5 + 0.5 * noise(a[:, 0] * 23, a[:, 2] * 23, seed % 97))
            a[:, 1] = np.maximum(a[:, 1], up)
    x = Patch(v, f, n, uv, ride * s ** 1.5 + 0.02 * t, far=(v2, f2, n2, uv2), shake=0.25 + 0.75 * t)
    x.far_ride, x.far_shake = ride * s2 ** 1.5 + 0.02 * t2, 0.25 + 0.75 * t2
    c.add(x, phase=ph, flutter=0.45, rank=rank)
    if tip:
        q = grow(p.p[-1], p.d[-1], size * (0.9 if form is None else 0.36), 6, wind=0.5, wob=0.5, rng=r)
        c.add(Ribbon(q, wide * (1 if form is None else 0.45) * np.sin(np.pi * np.clip(q.s * 0.86 + 0.14, 0, 1)) ** 0.8, c.where[kind], 50, show=0.9), ride=(ride, ride + 0.03), phase=ph, flutter=0.5, rank=rank + 0.3, least=2)
    return p


def crook(c, root, d, long, big, turns=1.5, thick=0.013, kind='轴', lean=1.0, open_=0.0):
    """卷着嫩头的一根：直着上来，梢上卷成一个问号。big 卷子外圈的半径，turns 卷几圈，open_ 松开几成（松开的外圈已经张出小叶）"""
    r = c.r
    n = 48
    d = unit(d)
    bend = -unit(np.cross(d, CAM))                                # 在正对镜头的平面里卷，卷向左
    s = np.linspace(0, 1, n + 1)
    turn = 2 * np.pi * turns
    rad = big * (1 - 0.62 * np.clip((np.arange(n + 1) - 18) / (n - 18), 0, 1))      # 越卷越紧
    curve = np.concatenate([np.zeros(18), np.linspace(0, turn, n + 1 - 18)])
    step_ = np.where(s < 18 / n, long / 18, 0)
    p, q, a = [np.asarray(root, float)], np.asarray(root, float), 0.0
    dirs = [d]
    for k in range(1, n + 1):
        if curve[k] > 0:
            da = curve[k] - curve[k - 1]
            a += da
            h = rad[k] * da
        else:
            h, a = step_[k - 1], a + 0.012 * lean
        t = d * np.cos(a) + bend * np.sin(a)
        q = q + t * h
        p.append(q); dirs.append(t)
    p = np.array(p)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, run[-1], N + 1)
    p = np.stack([np.interp(t, run, p[:, k]) for k in range(3)], 1)
    dd = unit(np.gradient(p, axis=0))
    x = Path(np.linspace(0, 1, N + 1), p, dd, unit(CAM - dd * (dd @ CAM)[:, None]), run[-1])
    ph = r.uniform()
    tk = thick / 2 * (1 - 0.55 * x.s) * (1 + 0.25 * bell(x.s - 0.45, 0.2))
    c.add(Ribbon(x, tk * 2, c.where[kind], 20, show=1.0), ride=(0, 0.10), phase=ph, rank=0.2, least=9, heed=6.0)
    # 卷子外圈一溜还没张开的小叶，短短的，贴着；松开的那根张出来几片
    root_, way = [], []
    for t in np.linspace(0.40, 0.86, 9):
        q, dd, _ = x.at(t)
        out = unit(np.cross(dd, CAM)) * (1 if np.cross(dd, CAM) @ (q - x.p[-1]) > 0 else -1)
        root_.append(q)
        way.append(unit(out * 0.7 + dd) * big * (0.42 + open_ * 1.1 * (1 - t)))
    c.add(spikes(root_, way, big * 0.36, c.where['叶暗'], 0.10, r), phase=ph, rank=0.45)
    return x


def wall(path, piece=''):
    """别人的石头：从镜头这边往里看，(x, y) 那儿的面在多深"""
    from moss import solid
    import bpy  # noqa: F401
    from mathutils.bvhtree import BVHTree
    v, f = solid(path, piece)
    t = BVHTree.FromPolygons(v.tolist(), f.tolist())

    def z(x, y):
        hit = [t.ray_cast([x + dx, y + dy, 9.0], [0, 0, -1])[0] for dx in (-0.02, 0, 0.02) for dy in (-0.02, 0, 0.02)]
        hit = [h[2] for h in hit if h is not None]
        assert hit, '(%.2f, %.2f) 那儿没有石头' % (x, y)
        return min(hit)
    return z


def fern_a(z=lambda x, y: 0.0, crack=((0.30, 0.17), (0.00, -0.05), (-0.27, -0.24))):
    """一道斜着的缝，从右上到左下，三处长出来：右上那处最旺，领头一片长的让风扯着往左飘；当中一处矮；左下一处刚冒头。一根嫩头还卷着，一根松开一半"""
    c = Clump(41)
    c.where = atlas.where
    r = c.r
    way = lambda a, out: aim(abs(a), 0 if a > 0 else 180) + [0, 0, out]      # a：0 朝上，90 朝左，负的朝右
    A, B, C_ = crack
    deep = {k: z(*k) for k in crack}
    for (x, y), a, out, long, soft, k, size, kind, tilt, wind, weak in [
            (A, 30, 0.25, 0.98, 7.0, 29, 0.118, '叶一', -0.15, 0.45, [(0.56, 0.060), (0.64, 0.054), (0.72, 0.048), (0.80, 0.042), (0.88, 0.036)]),      # 领头的，拱起来往左飘，后半截自己垂下来
            (A, 66, 0.45, 0.62, 8.0, 20, 0.095, '叶暗', -0.10, 0.70, ()),
            (A, 8, 0.30, 0.46, 8.0, 17, 0.074, '叶二', 0.05, 1.00, ()),
            (A, -48, 0.50, 0.40, 13, 15, 0.066, '叶暗', 0.25, 1.60, ()),                 # 往右出去的，让风拽回来
            (B, 58, 0.50, 0.74, 9.0, 23, 0.102, '叶二', -0.15, 0.60, [(0.62, 0.006)]),    # 折了梢的
            (B, 112, 0.45, 0.44, 14, 17, 0.078, '叶一', -0.20, 0.35, ()),
            (B, 14, 0.75, 0.34, 11, 14, 0.062, '叶一', 0.10, 0.80, ()),
            (C_, 72, 0.35, 0.54, 7.0, 20, 0.084, '叶一', -0.15, 0.90, ()),
            (C_, 20, 0.40, 0.30, 9.0, 12, 0.056, '叶暗', 0.0, 0.90, ()),
            (C_, 140, 0.45, 0.32, 14, 13, 0.062, '叶暗', -0.2, 0.30, ())]:
        deep_, x, y = deep[x, y], x + r.normal(0, 0.018), y + r.normal(0, 0.012)
        frond(c, (x, y, deep_ + 0.005), way(a, out), long, soft, k, size, kind, miss=0.05, wind=wind, weak=weak, front=(tilt, 0.50, 0.86), blow=0.30, fine=size > 0.08)
    # 去年的两片，黑的、卷了的，贴着墙吊着
    for (x, y), a, long, k in [(A, 176, 0.46, 14), (B, -174, 0.36, 12)]:
        frond(c, (x + 0.05, y - 0.01, deep[x, y] + 0.02), way(a, 0.10), long, 3, k, 0.062, '叶枯', curl=0.45, miss=0.20, rank=0.5, tip=False, droop=0.6, wind=0.25, fine=False)
    # 嫩头
    crook(c, (A[0] - 0.02, A[1] + 0.01, deep[A] + 0.01), way(4, 0.20), 0.25, 0.046, turns=1.15)
    crook(c, (B[0] + 0.02, B[1] + 0.01, deep[B] + 0.01), way(-6, 0.35), 0.15, 0.034, turns=1.2, thick=0.012)
    crook(c, (C_[0] - 0.02, C_[1] + 0.01, deep[C_] + 0.01), way(24, 0.30), 0.22, 0.062, turns=0.85, open_=1.0)
    # 每处根上一团黑毛，把插进石头的地方塞住
    for (x, y), m, big in [(A, 16, 0.034), (B, 13, 0.028), (C_, 11, 0.024)]:
        root = np.stack([x + np.clip(r.normal(0, big, m), -1.3 * big, 1.3 * big), y - 0.012 + np.clip(r.normal(0, big * 0.6, m), -big, big), np.full(m, deep[x, y] - 0.004)], 1)
        go = np.stack([r.normal(-0.3, 0.6, m), r.normal(-0.7, 0.5, m), r.uniform(0.2, 0.8, m)], 1)
        c.add(spikes(root, unit(go) * r.uniform(0.02, 0.05, m)[:, None], 0.016, c.where['根毛'], 0.0, r), phase=0.5, rank=0.3)
    return c


def comb(seed, real, tone=0.24, dry=0.3, dim=False):
    """大蕨的一片小叶：当中一根细轴，两边一排一排裂片，裂片边上带齿；裂片和裂片之间是空的，涂黑"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        mw, ml = real
        ax, side = np.abs(x), np.sign(x)
        v = (s * ml - ax * mw / 2 * 0.60) / 8.5 + 0.5 * (side > 0)
        i = np.floor(v)
        f = v - i - 0.5
        long = 0.86 + 0.16 * noise(i * 3.7 + side * 9, 0 * s + 1.5, seed)
        half = 0.43 * (1 - 0.70 * step(0.45, 1.0, ax / long)) + 0.05 * np.cos(ax * mw / 2 / 1.5 * 2 * np.pi)
        on = step(half + 0.06, half - 0.06, np.abs(f)) * step(long + 0.05, long - 0.05, ax)
        rib = bell(x * mw / 2, 1.0)
        on = np.maximum(on, rib)
        mid = bell(f, 0.055) * on
        vein = 0.5 + 0.5 * np.cos((np.abs(f) * 9 + ax * mw / 2 / 1.5) * 2 * np.pi)
        old = step(-0.15, 0.35, fbm(x * 1.6, s * 6, seed, 3) + dry - 0.45 + 0.6 * step(0.5, 1.0, ax) * dry + 0.3 * noise(i * 1.9, side * 3.3, seed + 5))
        spore = bell(np.abs(f) - 0.19, 0.06) * step(0.2, 0.6, np.cos(ax * mw / 2 / 1.7 * 2 * np.pi)) * step(0.85, 0.7, ax)
        t = tone * (0.58 + 0.42 * old) * (1 + 0.45 * mid + 0.16 * (vein - 0.5) + 0.25 * fbm(x * 4, s * 20, seed + 1, 3)) * (1 - 0.45 * spore) * (0.5 + 0.5 * step(0.0, 0.2, s)) * (1 + 0.5 * rib)
        bead = step(0.30, 0.55, noise(x * 4, s * ml / 7, seed + 2)) * on
        rough = 0.62 + 0.12 * old - 0.22 * bead
        if dim:
            t, rough = t * 0.42, np.full_like(t, 0.92)
        return dict(c=paint.tint(np.maximum(t * on, 0.004), paint.GREEN, paint.BROWN, old), h=(0.7 * on + 0.35 * mid + 0.25 * spore) - 0.4 * ax ** 2, rough=rough * on + 0.95 * (1 - on), damp=(0.35 + 0.35 * bead) * on * (0.1 if dim else 1), ao=0.25 + 0.75 * on, real=real)
    return paint_


def sheet_b(seed):
    a = Atlas(512, 384)
    a.column(72, ('羽一', 512, comb(seed + 1, (40, 165), tone=0.29, dry=0.25)))
    a.column(72, ('羽二', 512, comb(seed + 2, (40, 165), tone=0.25, dry=0.6)))
    a.column(72, ('羽暗', 512, comb(seed + 3, (40, 165), tone=0.26, dim=True)))
    a.column(72, ('羽枯', 512, comb(seed + 4, (40, 165), tone=0.21, dry=1.2)))
    a.column(40, ('轴', 512, paint.cane(seed + 5, (22, 1200), [], tone=0.12, foot=(0.0, 0.30))))
    a.column(40, ('根毛', 256, paint.lock(seed + 6, (14, 60), tone=0.07)), ('叶暗', 256, paint.pinna(seed + 7, (13, 60), tone=0.18, dim=True)))
    return a


def fern_b():
    c = Clump(73)
    c.where = atlas.where
    r = c.r
    form = lambda g: float((0.45 + 0.55 * step(0.0, 0.30, g)) * (1 - 0.80 * step(0.42, 1.05, g)))
    # 离开竖直几度（负的朝右）、转到哪边、多长、多软、几对、小叶多长、哪种、风、折在哪儿、卷几成、塌在地上
    for lean, face, long, soft, k, size, kind, wind, weak, curl, down in [
            (10, 0, 1.42, 2.6, 27, 0.165, '羽一', 0.75, (), 0.0, False),                    # 领头的，拱起来往左
            (28, 48, 1.30, 3.6, 25, 0.155, '羽二', 0.65, (), 0.0, False),
            (-14, -30, 1.18, 2.0, 24, 0.145, '羽暗', 0.70, (), 0.0, False),
            (-36, 26, 1.06, 3.0, 22, 0.140, '羽一', 0.95, (), 0.0, False),                  # 右边的，让风拽回来
            (46, -24, 1.26, 4.0, 24, 0.150, '羽暗', 0.50, (), 0.0, False),
            (50, 84, 0.98, 5.0, 20, 0.135, '羽二', 0.35, (), 0.0, False),
            (12, -70, 1.05, 2.4, 21, 0.135, '羽暗', 0.5, [(0.62, 0.0030)], 0.0, False),     # 折了的
            (-52, 60, 0.98, 2.4, 21, 0.130, '羽二', 0.4, [(0.46, 0.0015)], 0.10, True),
            (58, 22, 1.02, 6.0, 20, 0.135, '羽枯', 0.35, [(0.42, 0.010)], 0.20, True),      # 塌在地上的一圈
            (-62, -14, 0.88, 8.0, 18, 0.120, '羽枯', 0.2, [(0.35, 0.010)], 0.30, True),
            (66, 66, 0.86, 9.0, 17, 0.125, '羽枯', 0.3, (), 0.35, True),
            (-60, 110, 0.74, 9.0, 16, 0.110, '羽暗', 0.2, (), 0.20, True),
            (72, -30, 0.80, 9.0, 16, 0.115, '羽枯', 0.3, (), 0.40, True)]:
        f = np.radians(face)
        out = np.array([-np.cos(f) * np.sign(lean), 0, np.sin(f)]) * 0.045
        frond(c, np.array([0.10, 0.045, 0.0]) + out + r.normal(0, 0.008, 3), aim(lean, face), long, soft, k, size, kind, miss=0.04 + 0.25 * curl, wind=wind, weak=weak, curl=curl, front=(-0.15, 0.62, 0.77), blow=0.16, form=form, wide=0.038, thick=0.0125, droop=0.20, floor=0.006 if down else None)
    # 当中还没醒的几个卷头，裹着褐毛
    for x, z, lean, big in [(0.09, 0.03, 6, 0.030), (0.14, 0.01, -14, 0.026), (0.06, -0.02, 18, 0.024)]:
        crook(c, (x, 0.03, z), aim(lean, 30), 0.075, big, turns=1.2, thick=0.018)
    # 老叶柄的茬：一圈黑尖，朝外张着，把根挡住
    m = 30
    a = r.uniform(0, 2 * np.pi, m)
    root = np.stack([0.10 + np.cos(a) * r.uniform(0.01, 0.075, m), np.full(m, 0.0), np.sin(a) * r.uniform(0.01, 0.07, m)], 1)
    go = unit(np.stack([np.cos(a) * 0.7, r.uniform(0.5, 1.3, m), np.sin(a) * 0.7], 1))
    c.add(spikes(root, go * r.uniform(0.06, 0.15, m)[:, None], 0.020, c.where['根毛'], 0.0, r), phase=0.5, rank=0.2, dark=0.6)
    return c


if __name__ == '__main__':
    """fern.py　一面平墙上的。　fern.py b　地上的大蕨。　fern.py on 石头.glb 出的名字 --crack "x,y x,y x,y" [--piece 哪一块]　长在那块石头的三个地方（头一处最旺，第三处最小），深浅照石头的面，原点跟石头一样"""
    if sys.argv[1:] == ['b']:
        atlas = sheet_b(940)
        c = fern_b()
        save('zc_fern_b', atlas, c.mesh(2650), c.mesh(860, far=True))
        sys.exit()
    atlas = sheet(900)
    if len(sys.argv) > 1 and sys.argv[1] == 'on':
        a = argparse.ArgumentParser()
        a.add_argument('_'); a.add_argument('stone'); a.add_argument('name'); a.add_argument('--crack', required=True); a.add_argument('--piece', default='')
        o = a.parse_args()
        c = fern_a(wall(o.stone, o.piece), tuple(tuple(float(k) for k in q.split(',')) for q in o.crack.split()))
        save(o.name, atlas, c.mesh(1500, ground=-9), c.mesh(520, far=True, ground=-9), tex='zc_fern_a')
    else:
        c = fern_a()
        save('zc_fern_a', atlas, c.mesh(1500, ground=-9), c.mesh(520, far=True, ground=-9))
