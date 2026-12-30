"""挂着水草的沉枝（zc_float_c）。一根烂树枝卡在水底下，两个叉戳出水面；涨水的时候草全挂在上头，水退了，一绺一绺湿着垂下来，
挨着水的往左漂。枝子只是架子，一眼看见的是挂着的草。上水那头（右边）还顶着一片绞起来的草毯子，叉上夹着两根断芦苇。"""
import sys
from kit import *
import paint
from float import strand, mat
from reed import ring


def bark(seed, real, tone=0.075, bare=0.21):
    """泡烂了的树皮：竖着裂成一条一条，好几处整块掉了，露出滑的白木头；越靠根越黑越滑"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        X, y = (x + 1) / 2 * real[0], s * real[1]
        round_ = lambda f, k: (1 - x * 0.5 - 0.5) * f(X + real[0], y, k) + (x * 0.5 + 0.5) * f(X, y, k)     # 两边接得上
        way = X + 7 * noise(y / 90, 0 * s, seed)
        rib = round_(lambda a, b, k: noise((a + way - X) / 11, b / 120, k), seed + 1)
        rib = rib + 0.5 * round_(lambda a, b, k: noise((a + way - X) / 5, b / 60, k), seed + 2)
        crack = bell(rib - 0.05, 0.16)
        off = round_(lambda a, b, k: fbm(a / 75, b / 190, k, 4), seed + 3)
        gone = step(0.02, 0.07, off) * step(0.02, 0.20, s)                                                    # 皮掉了的地方
        lip = bell(off - 0.03, 0.035) * step(0.02, 0.20, s)
        grain = round_(lambda a, b, k: noise((a + way - X) / 2.1, b / 85, k), seed + 4)
        check = step(0.55, 0.80, round_(lambda a, b, k: noise((a + way - X) / 5, b / 210, k), seed + 5)) * gone          # 木头上顺着纹裂的细口子
        slime = step(0.46, 0.18, s + 0.10 * noise(X / 30, y / 60, seed + 6))
        flake = noise(X / 6, y / 14, seed + 7)
        skin = tone * (0.75 + 0.45 * rib) * (1 - 0.75 * crack) * (1 + 0.35 * flake)
        wood = bare * (0.80 + 0.30 * grain) * (1 - 0.85 * check) * (0.8 + 0.2 * step(0.0, 0.2, off))
        t = (skin * (1 - gone) + wood * gone) * (1 - 0.55 * lip) * (1 - 0.62 * slime)
        hgt = (1.5 * rib - 2.2 * crack + 0.6 * flake + 2.4) * (1 - gone) + (0.35 * grain - 1.6 * check) * gone
        wet = step(0.1, 0.5, noise(X / 26, y / 70, seed + 8)) * (0.35 + 0.65 * slime)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, gone), h=hgt, rough=0.84 - 0.20 * gone - 0.26 * wet, damp=0.35 + 0.5 * wet, ao=np.clip(1 - 0.6 * crack * (1 - gone) - 0.5 * lip - 0.6 * check, 0.1, 1), real=real)
    return paint_


def through(pts, seed=0, rough=0.0):
    """几个点连成一根枝子的走向"""
    pts = np.asarray(pts, float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    long = t[-1]
    s = np.linspace(0, 1, N + 1)
    m = np.gradient(pts, t, axis=0)                                  # 每个点上的斜率，过点
    k = np.clip(np.searchsorted(t, s * long, 'right') - 1, 0, len(t) - 2)
    h = (t[k + 1] - t[k])[:, None]
    u = ((s * long - t[k]) / h[:, 0])[:, None]
    p = (2 * u ** 3 - 3 * u ** 2 + 1) * pts[k] + (u ** 3 - 2 * u ** 2 + u) * h * m[k] + (3 * u ** 2 - 2 * u ** 3) * pts[k + 1] + (u ** 3 - u ** 2) * h * m[k + 1]
    if rough:
        p = p + rough * np.stack([noise(s * 9 + seed, 0 * s + j + 0.5, seed + 31) for j in range(3)], 1) * np.minimum(s * 8, 1)[:, None]
    d = unit(np.gradient(p, axis=0))
    return Path(s, p, d, unit(np.cross(d, UP + 0.15 * CAM)), long)


def float_c():
    c = Clump(131)
    c.where = atlas.where
    r = c.r

    def bough(pts, r0, r1, v, sides=6, knots=(), rank=0.0, seed=1, least=6, heed=0.8, burst=2):
        """一根枝子：结疤的地方鼓出来，头上是折断的，支着几根木刺"""
        q = through(pts, seed, 0.012)
        s = q.s
        rad = (r0 + (r1 - r0) * s ** 0.8) * (1 + 0.10 * noise(s * 7, 0 * s + 3.5, seed + 5))
        for at, much, w in knots:
            rad = rad * (1 + much * bell(s - at, w))
        c.add(Tube(q, rad, c.where['皮'], sides=sides, v0=v[0], v1=v[1], cap=True), ride=(0, 0), phase=0.1, rank=rank, least=least, heed=heed)
        e, d, side = q.at(1.0)
        n = burst
        if n:
            a = r.uniform(0, 6.3, n)
            up = np.cross(side, d)
            off = (np.cos(a)[:, None] * side + np.sin(a)[:, None] * up) * r1 * 0.55
            c.add(spikes(e + off - d * 0.012, unit(d + off / r1 * 0.18) * r.uniform(0.025, 0.060, n)[:, None], r.uniform(0.016, 0.026, n), c.where['茬'], 0.0, r), phase=0.1, rank=rank + 0.1)
        q.rad = rad
        return q
    main = bough([(0.80, -0.30, 0.00), (0.53, -0.03, 0.02), (0.31, 0.15, 0.05), (0.10, 0.30, 0.02), (-0.13, 0.50, -0.03), (-0.31, 0.58, -0.02), (-0.42, 0.72, 0.02), (-0.60, 0.84, 0.05)], 0.050, 0.020, (0.0, 1.0), knots=[(0.37, 0.35, 0.05), (0.63, 0.30, 0.04), (0.84, 0.25, 0.03)], seed=3, least=8)
    a = bough([(0.31, 0.15, 0.05), (0.335, 0.36, 0.0), (0.245, 0.58, -0.06), (0.275, 0.76, -0.07), (0.17, 1.00, -0.05)], 0.034, 0.015, (0.30, 0.98), sides=5, knots=[(0.62, 0.30, 0.05)], seed=9, least=6)
    b = bough([(-0.13, 0.50, -0.03), (-0.33, 0.445, 0.07), (-0.58, 0.47, 0.13), (-0.86, 0.385, 0.16)], 0.027, 0.013, (0.35, 0.95), sides=5, knots=[(0.55, 0.30, 0.05)], seed=15, least=5)
    bough([(0.262, 0.70, -0.065), (0.40, 0.785, -0.02), (0.44, 0.90, 0.0)], 0.017, 0.009, (0.5, 0.85), sides=4, seed=21, rank=0.2, least=3, burst=1)
    bough([(-0.42, 0.72, 0.02), (-0.40, 0.86, -0.04), (-0.47, 0.965, -0.05)], 0.015, 0.008, (0.5, 0.85), sides=4, seed=27, rank=0.2, least=3, burst=1)
    bough([(0.46, 0.03, 0.03), (0.60, 0.15, 0.09), (0.62, 0.27, 0.10)], 0.021, 0.013, (0.4, 0.7), sides=4, seed=33, rank=0.15, least=3, burst=2)

    def hang(q, t, long, wide, kind, near=True, wind=0.20, rank=0.5, start=0.0):
        """搭在枝子上的一绺：从枝子顶上翻过来，往下垂，梢上收成尖；够着水的那一截贴着水往左漂"""
        p, d, _ = q.at(t)
        rad = np.interp(t, q.s, q.rad)
        over = unit(np.cross(d, UP)) * (1 if np.cross(d, UP)[2] * (1 if near else -1) > 0 else -1)
        g = grow(p + UP * rad * 1.02 - over * rad * 0.3, unit(over + UP * 0.25 + LEFT * r.uniform(-0.15, 0.25)), long, 60 * long / 0.4, wind=wind, taper=0.5, power=1.5, wob=2.4, rng=r, floor=0.003)
        s = g.s
        w = wide * np.interp(s, [0, 0.10, 0.45, 0.80, 1.0], [0.75, 1.0, 0.80, 0.42, 0.0]) * (1 + 0.16 * np.sin(s * r.uniform(9, 17) + r.uniform(0, 6)))
        low = g.p[-1, 1] < 0.02
        c.add(Ribbon(g, w, c.where[kind], r.uniform(-30, 30) + r.uniform(-60, 60) * s, show=0.55, v0=start, v1=min(start + long / 0.9, 1.0)), ride=(0, 0.12 if low else 0.44), phase=r.uniform(), flutter=0.0 if low else 0.25, rank=rank, least=4, heed=1.1)

    kinds = ['丝一', '丝二', '丝三', '丝二']

    def tuft(q, t, long, many, wide=(0.018, 0.040), spread=0.03, wind=0.20, keep=0.5):
        """一撮：都从差不多一个地方搭过来，一两根长的，别的参差短下去"""
        for k in range(many):
            hang(q, np.clip(t + r.normal(0, spread), 0.02, 0.985), long * (1.0 if k == 0 else 0.86 if k == 1 else r.uniform(0.22, 0.78)), r.uniform(*wide) * (1.15 if k < 2 else 1.0), kinds[int(r.integers(4))], near=k % 3 != 2,
                 wind=wind * r.uniform(0.55, 1.5), rank=keep * k / many + (0.05 if k < 2 else 0.25), start=r.uniform(0, 0.3))

    def swag(p, q, t0, t1, sag, wide, kind, rank=0.4, z=0.03):
        """两头都搭着、当中兜下来的一根"""
        a_, b_ = p.at(t0)[0], q.at(t1)[0]
        mid = (a_ + b_) / 2 + [-0.03, -sag, z]
        g = through([a_ + [0, 0.012, 0.01], a_ * 0.7 + mid * 0.3 + [0, -sag * 0.42, z * 0.6], mid + [0, -sag * 0.12, 0], b_ * 0.7 + mid * 0.3 + [0, -sag * 0.42, z * 0.6], b_ + [0, 0.012, 0.01]], int(sag * 1000), 0.006)
        c.add(Ribbon(g, wide * (0.8 + 0.25 * np.sin(g.s * 11)), c.where[kind], 40 * np.sin(g.s * 5), show=0.55, v1=min(g.long / 0.9, 1)), ride=lambda s: 0.26 * np.sin(np.pi * s), phase=r.uniform(), flutter=0.1, rank=rank, least=6, heed=1.0)
    # 左边横着的那根像晾绳：根上一撮、当中一大撮、梢上一撮够着水
    tuft(b, 0.15, 0.40, 5)
    tuft(b, 0.44, 0.62, 8, wide=(0.020, 0.046), spread=0.05)
    tuft(b, 0.70, 0.26, 4)
    tuft(b, 0.945, 0.58, 5, spread=0.018)
    tuft(main, 0.43, 0.26, 4, spread=0.018)
    tuft(main, 0.60, 0.54, 8, wide=(0.020, 0.046), spread=0.035)
    tuft(main, 0.73, 0.30, 4, spread=0.015)
    tuft(main, 0.90, 0.40, 5, spread=0.014, wind=0.30)
    tuft(a, 0.60, 0.44, 5, spread=0.02, wind=0.34)
    tuft(a, 0.86, 0.20, 2, spread=0.01, wind=0.34)
    swag(b, b, 0.20, 0.42, 0.15, 0.020, '丝三', 0.35)
    swag(main, main, 0.76, 0.90, 0.13, 0.018, '丝一', 0.5)
    swag(b, b, 0.52, 0.90, 0.20, 0.022, '丝二', 0.25, z=0.05)

    def wad(q, t0, t1, thick, drop, seed, nu=7, nv=6):
        """一团：骑在枝子上，两边耷拉下来，底边高低不齐"""
        x_0, y_0, x_1, y_1 = c.where['毯']

        def lay(nu, nv):
            u, v = np.linspace(0, 1, nu), np.linspace(-1, 1, nv)
            P = np.zeros((nu, nv, 3))
            for i in range(nu):
                p, d, _ = q.at(t0 + (t1 - t0) * u[i])
                rad = np.interp(t0 + (t1 - t0) * u[i], q.s, q.rad)
                side = unit(np.cross(d, UP))
                side = side if side[2] > 0 else -side
                up = unit(UP - d * d[1])
                ang = v * np.radians(125)
                k = np.sin(np.pi * np.clip(u[i] * 0.9 + 0.05, 0, 1)) ** 0.6
                fat = rad * 1.05 + thick * k * (0.60 + 0.75 * noise(0 * v + u[i] * 6.3, v * 2.2, seed))
                P[i] = p + np.sin(ang)[:, None] * side * fat[:, None] + np.cos(ang)[:, None] * up * fat[:, None]
                P[i, :, 1] -= drop * k * np.clip(np.abs(v) - 0.35, 0, 1) * (0.8 + 1.5 * noise(0 * v + u[i] * 9.1, v * 1.3 + 4, seed + 1))
                P[i, :, 0] -= 0.25 * drop * np.clip(np.abs(v) - 0.35, 0, 1)
            du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1)
            n = unit(np.cross(du, dv).reshape(-1, 3))
            mid = P.mean(1, keepdims=True) - UP * 0.02
            out = (P - mid).reshape(-1, 3)
            n = np.where(np.einsum('ij,ij->i', n, out)[:, None] < 0, -n, n)
            uu = np.repeat(u, nv)
            skew = np.clip(0.04 + 0.92 * uu + 0.16 * np.tile(v, nu) * np.sin(seed + uu * 5), 0.01, 0.99)
            uv = np.stack([x_0 + (x_1 - x_0) * skew, y_1 + (y_0 - y_1) * np.tile((v + 1) / 2 * 0.34 + 0.09 * seed % 0.6, nu)], 1)      # 丝是横搭过去的
            f = []
            for i in range(nu - 1):
                for j in range(nv - 1):
                    k = i * nv + j
                    f += [[k, k + nv, k + nv + 1], [k, k + nv + 1, k + 1]]
            return P.reshape(-1, 3), np.array(f), n, uv
        c.add(Patch(*lay(nu, nv), 0.0, far=lay(max(nu // 2, 3), 4), shake=0.0), phase=0.3, rank=0.05)
    wad(main, 0.545, 0.66, 0.024, 0.10, 3)
    wad(main, 0.34, 0.44, 0.024, 0.07, 5, nu=5, nv=5)
    wad(b, 0.36, 0.52, 0.016, 0.08, 8, nu=6, nv=5)

    # 上水那头顶着的一片毯子，和从它底下拖出去的长丝
    def raft(x0, z0, long, wide, tall, seed, nx=9, nz=4):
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
            n = unit(np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1)).reshape(-1, 3))
            n = np.where(n[:, 1:2] < 0, -n, n)
            uv = np.stack([(x_0 + x_1) / 2 + V * 0.5 * (x_1 - x_0), y_1 + (y_0 - y_1) * np.clip(G * long / 0.9 + 0.13 * (seed % 3), 0, 1)], -1).reshape(-1, 2)
            f = []
            for i in range(nx - 1):
                for j in range(nz - 1):
                    k = i * nz + j
                    f += [[k, k + nz, k + nz + 1], [k, k + nz + 1, k + 1]]
            return p.reshape(-1, 3), np.array(f), n, uv
        c.add(Patch(*lay(nx, nz), 0.0, far=lay(5, 3), shake=0.0), phase=r.uniform(), rank=0.05)

    def line(x0, z0, long, bend, ph, wide, kind, rank, y0=0.004):
        s = np.linspace(0, 1, N + 1)
        x = x0 - s * long
        z = z0 + bend * (0.09 * np.sin(s * long * 4.4 + ph) + 0.03 * np.sin(s * long * 11 + ph * 2.3)) - bend * 0.09 * np.sin(ph) * (1 - s)
        p = np.stack([x, y0 - 0.022 * step(0.86, 1.0, s), z], 1)
        d = unit(np.gradient(p, axis=0))
        q = Path(s, p, d, unit(np.cross(d, UP)), long)
        c.add(Ribbon(q, wide * (0.8 + 0.2 * np.sin(s * 9 + ph)) * np.maximum(1 - s ** 4, 0), c.where[kind], r.uniform(-25, 25), show=0.0), ride=(0, 0), phase=r.uniform(), rank=rank, least=4, heed=0.6)
    raft(1.02, 0.10, 0.80, 0.36, 0.062, 4)
    raft(0.30, 0.20, 0.52, 0.20, 0.034, 18, nx=7)
    for k in range(10):
        line(0.55 - 0.9 * r.uniform(), r.normal(0.10, 0.12), r.uniform(0.6, 1.2), r.uniform(0.35, 0.9), r.uniform(0, 6.3), r.uniform(0.016, 0.028), kinds[k % 4], 0.1 + 0.08 * k, y0=0.004 + 0.003 * (k % 3))

    # 叉上横着卡住的一根断芦苇，半腰折了，短的那头耷拉着
    g = through([(0.70, 0.225, 0.10), (0.36, 0.250, 0.105), (0.02, 0.262, 0.12)], 5, 0.004)
    c.add(Tube(g, np.full(N + 1, 0.0095), c.where['杆'], sides=4, v1=0.75, cap=True), ride=(0, 0), phase=0.6, rank=0.1, least=2, heed=1.5)
    g = through([(0.02, 0.262, 0.12), (-0.06, 0.16, 0.135), (-0.12, 0.05, 0.15)], 6, 0.003)
    c.add(Tube(g, np.linspace(0.0095, 0.0080, N + 1), c.where['杆'], sides=4, v0=0.5, v1=0.75, cap=True), ride=(0, 0), phase=0.6, rank=0.1, least=2, heed=1.5)
    return c


def sheet(seed):
    a = Atlas(1024, 512)
    a.column(144, ('皮', 1024, bark(seed + 1, (200, 1500))))
    a.column(56, ('丝一', 1024, strand(seed + 10, (30, 900), tone=0.135)))
    a.column(52, ('丝二', 1024, strand(seed + 11, (28, 900), tone=0.060)))
    a.column(56, ('丝三', 1024, strand(seed + 14, (34, 900), tone=0.095)))
    a.column(128, ('毯', 1024, mat(seed + 12, (190, 900))))
    a.column(44, ('杆', 768, paint.cane(seed + 5, (45, 900), [0.12, 0.45, 0.78], tone=0.15, foot=(-0.2, -0.1), mark=0.55)), ('口', 44, ring(seed + 6, (24, 24))), ('茬', 212, paint.snap(seed + 7, (16, 80))))
    return a


if __name__ == '__main__':
    atlas = sheet(1720)
    c = float_c()
    save('zc_float_c', atlas, c.mesh(1450), c.mesh(440, far=True))
