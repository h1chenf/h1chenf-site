"""灯心草。细直的圆杆子，没有叶子，头上尖得扎手；梢子往下一拃的地方，一边挂着一小撮籽。
zc_rush_a 一蓬，左半边让人贴着根割走做灯心了，剩一片齐齐的矮茬；右半边还立着。"""
import sys
from kit import *
import paint
from reed import cut_end, ring


def pith(seed, real, tone=0.20, dim=False, foot=0.45):
    """灯心草的杆子：滑、圆、细竖纹，根上裹着一截深褐的鞘"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        a = x * np.pi
        cx, cy = np.cos(a) * 1.6, np.sin(a) * 1.6
        line = 0.5 + 0.5 * np.cos(a * 7 + 1.1 * noise(s * 3, 0 * s, seed))
        old = step(-0.1, 0.35, fbm(cx * 0.8, cy * 0.8 + s * 6, seed + 1, 4) + 0.9 * step(0.55, 1.0, s) - 0.15)
        low = step(foot, 0.02, s + 0.05 * noise(cx * 2, cy * 2, seed + 2))
        t = tone * (0.55 + 0.75 * old) * (1 + 0.16 * (line - 0.5)) * (1 - 0.82 * low)
        for k, (g, n) in enumerate([(0.14, 0.03), (0.22, 0.02)]):          # 两道鞘口
            t = t * (1 - 0.6 * bell(s - g - 0.02 * np.cos(a + k * 2), n * 0.4))
        t = t * (0.40 if dim else 1)
        rough = 0.92 if dim else 0.46 + 0.20 * old
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.GREEN, paint.STRAW, old), h=0.10 * line, rough=rough + 0 * s, damp=(0.08 if dim else 0.55) + 0 * s, ao=1 - 0.5 * low, real=real)
    return paint_


def sheet(seed):
    a = Atlas(1024, 256)
    a.column(40, ('杆亮', 1024, pith(seed + 1, (38, 1100), tone=0.24)))
    a.column(40, ('杆二', 1024, pith(seed + 2, (38, 1100), tone=0.20)))
    a.column(40, ('杆暗', 1024, pith(seed + 3, (38, 1100), tone=0.18, dim=True)))
    a.column(36, ('短杆', 768, pith(seed + 4, (38, 800), tone=0.20, foot=0.7)), ('口', 40, ring(seed + 5, (24, 24), tone=0.55)))
    a.column(40, ('籽', 64, beads(seed + 6, (30, 40), tone=0.13)), ('枯', 960, paint.leaf(seed + 7, (20, 300), tone=0.20, dry=1.1, veins=2, fine=0.4)))
    return a


def beads(seed, real, tone=0.10):
    """籽疙瘩：米粒大的小果一粒挨一粒，朝天的那粒亮一点，缝是黑的"""
    def paint_(w, h):
        x, s = paint.grid(w, h)
        u, v = (x + 1) / 2 * real[0] / 4.2, s * real[1] / 5.0
        near = np.full(u.shape, 9.0)
        luck = np.zeros(u.shape)
        for i in range(-1, 2):
            for j in range(-1, 2):
                iu, iv = np.floor(u) + i, np.floor(v) + j
                px = iu + 0.5 + 0.42 * noise(iu * 5.3 + 0.5, iv * 7.1 + 0.5, seed)
                py = iv + 0.5 + 0.42 * noise(iu * 6.7 + 0.5, iv * 4.3 + 0.5, seed + 1)
                d = np.hypot((u - px) * 1.15, (v - py) * 0.9)
                hit = d < near
                near = np.where(hit, d, near)
                luck = np.where(hit, noise(iu * 3.1 + 0.5, iv * 2.7 + 0.5, seed + 2), luck)
        pip = np.sqrt(np.clip(1 - (near / 0.62) ** 2, 0, 1))
        t = tone * (0.18 + 0.95 * pip) * (1 + 0.8 * luck)
        return dict(c=paint.tint(np.maximum(t, 0.004), paint.BROWN, paint.STRAW, pip), h=0.9 * pip, rough=0.86 - 0.18 * pip, damp=0.3 + 0 * s, ao=0.35 + 0.65 * pip, real=real)
    return paint_


def knob(p, d, out, big, tile, ride, rng):
    """一疙瘩籽：贴着杆子鼓出来一个疙疙瘩瘩的包，下头还支出来一两小枝。远处并成一粒"""
    e = unit(np.cross(d, out))
    o = unit(np.cross(e, d))
    x0, y0, x1, y1 = tile

    def ball(sides, rows, core, fat, long, ax, turn):
        f1 = unit(np.cross(ax, CAM + [0.2, 0.1, 0]))
        f2 = np.cross(ax, f1)
        v, n, uv = [core - ax * long / 2], [-ax], [[0.5, 0.0]]
        for i, h in enumerate(rows):
            for j in range(sides):
                a = (j + 0.5 * (i % 2)) * 2 * np.pi / sides + turn
                dir_ = np.cos(a) * f1 + np.sin(a) * f2
                k = np.sqrt(max(1 - (2 * h - 1) ** 2, 0)) * fat * rng.uniform(0.72, 1.25)
                v.append(core + ax * (h - 0.5) * long + dir_ * k)
                n.append(unit(dir_ + ax * (2 * h - 1) * 0.8))
                uv.append([abs(((j + 0.5 * (i % 2)) / sides) * 2 - 1), h])
        v.append(core + ax * long / 2); n.append(ax); uv.append([0.5, 1.0])
        m = len(rows)
        f = [[0, 1 + (j + 1) % sides, 1 + j] for j in range(sides)]
        for i in range(m - 1):
            for j in range(sides):
                a, b = 1 + i * sides + j, 1 + i * sides + (j + 1) % sides
                c_, e_ = a + sides, b + sides
                f += [[a, b, c_], [b, e_, c_]] if i % 2 == 0 else [[a, b, e_], [a, e_, c_]]
        q = 1 + (m - 1) * sides
        f += [[q + j, q + (j + 1) % sides, len(v) - 1] for j in range(sides)]
        uv = np.array(uv)
        return np.array(v), np.array(f), np.array(n), np.stack([x0 + (x1 - x0) * uv[:, 0], y1 + (y0 - y1) * uv[:, 1]], 1)
    core = p + o * big * 0.38
    ax = unit(d + o * rng.uniform(-0.3, 0.5) - UP * 0.2)
    parts = [ball(5, (0.24, 0.68), core, big * 0.46, big * 1.25, ax, rng.uniform(0, 6))]
    for k in range(rng.integers(1, 3)):                              # 支出来的小枝头上一粒
        go = unit(o * rng.uniform(0.6, 1.0) + e * rng.normal(0, 0.8) + UP * rng.uniform(-1.0, 0.5))
        parts.append(ball(3, (0.5,), core + go * big * 0.80, big * 0.20, big * 0.85, go, rng.uniform(0, 6)))
    v, f, n, uv, c = [], [], [], [], 0
    for a in parts:
        v.append(a[0]); f.append(a[1] + c); n.append(a[2]); uv.append(a[3]); c += len(a[0])
    return Patch(np.concatenate(v), np.concatenate(f), np.concatenate(n), np.concatenate(uv), ride, far=ball(3, (0.5,), core, big * 0.55, big * 1.4, ax, 0.4), shake=0.3)


def reed_pen(c, root, long, lean, face, soft, kind, thick, weak=(), wind=0.5, tuft=True, rank=0.3, heed=1.2):
    r = c.r
    ph = r.uniform()
    q = grow(root, aim(lean, face), long, soft, wind=wind, taper=0.35, power=2.4, weak=weak, wob=0.3, rng=r, floor=0.0)
    ride = min(0.42 * long, 0.75)
    c.add(Tube(q, thick / 2 * np.maximum(1 - 0.35 * q.s - 0.62 * step(0.80, 1.0, q.s), 0.06), c.where[kind], sides=3), ride=(0, ride), phase=ph, rank=rank, least=2, heed=heed)
    if tuft:                                                        # 籽：紧紧一疙瘩，歪在杆子一边
        g = r.uniform(0.74, 0.86)
        p, d, side = q.at(g)
        out = unit(np.array([-0.9, -0.1, r.normal(0, 0.45)]))
        c.add(knob(p, d, out, r.uniform(0.022, 0.034), c.where['籽'], ride * g ** 1.5, r), phase=ph, flutter=0.3, rank=rank)


def rush_a():
    c = Clump(71)
    c.where = atlas.where
    r = c.r
    # 立着的右半边：从竖直往右散一点、往左散得多，长短不齐
    n = 31
    for k in range(n):
        t = (k + 0.5) / n
        x, z = 0.20 + r.uniform(-0.17, 0.20), r.normal(0, 0.10)
        lean = -26 + 60 * r.beta(2.2, 2.0) + (0.2 - x) * 30
        lit = k % 5 in (0, 2)
        reed_pen(c, (x, -0.03, z), r.uniform(0.62, 1.22) * (1 - 0.25 * abs(lean) / 60), lean, r.normal(0, 36), r.uniform(0.5, 2.0), ('杆亮' if k % 2 else '杆二') if lit else '杆暗', r.uniform(0.0125, 0.0155), tuft=k % 5 in (0, 2) and k != 10 or k == 14, rank=0.1 + 0.8 * t if k > 8 else 0, heed=1.3 if lit else 0.7,
                 weak=[(r.uniform(0.35, 0.7), 0.0006)] if k in (5, 12, 19, 26) else ())
    # 让人割走的左半边：一片矮茬，口子朝左上
    got = []
    while len(got) < 30:
        q = np.array([r.uniform(-0.50, 0.04), r.normal(0, 0.12)])
        if abs(q[1]) < 0.24 and all(np.hypot(*(q - g)) > 0.030 for g in got):
            got.append(q)
    for k, (x, z) in enumerate(got):
        cut_end(c, np.array([x, -0.03, z]), aim(r.normal(4, 9) + (-0.22 - x) * -14, r.normal(0, 60)), 0.03 + r.uniform(0.055, 0.115) * (1.1 - 0.5 * abs(x + 0.2)), r.uniform(0.0065, 0.0080), np.array([-0.8, 0.0, 0.6]), 0.3 + 0.7 * (k % 5) / 4, sides=4, span=0.75)
    # 割漏了的两根，和割下来落在地上的三根
    reed_pen(c, (-0.30, -0.03, 0.05), 0.92, 12, 10, 1.1, '杆二', 0.014, rank=0)
    reed_pen(c, (-0.44, -0.03, -0.04), 0.60, 20, 0, 1.4, '杆暗', 0.013, weak=[(0.5, 0.0006)], tuft=False, rank=0.3)
    for x, z, long, face in [(-0.02, 0.20, 0.62, 14), (0.10, 0.25, 0.48, -8), (-0.18, -0.16, 0.55, 22)]:
        reed_pen(c, (x, 0.02, z), long, 88, face, 2, '杆亮', 0.013, wind=0.1, rank=0.35)
    # 根上一圈烂了的老杆子、枯叶
    for k in range(22):
        q = grow((r.uniform(-0.42, 0.42), 0.0, r.normal(0, 0.13)), aim(r.uniform(50, 100) * r.choice([1, 1, -1]), r.normal(0, 60)), r.uniform(0.14, 0.40), r.uniform(6, 20), wind=0.5, wob=1.8, rng=r, floor=0.0)
        c.add(Ribbon(q, r.uniform(0.013, 0.020) * (1 - 0.8 * q.s ** 2), c.where['枯' if k % 3 == 0 else '杆暗'], r.uniform(20, 80)), ride=(0, 0.05), phase=r.uniform(), rank=0.3 + 0.03 * k, least=2, heed=0.5)
    return c


if __name__ == '__main__':
    atlas = sheet(1100)
    c = rush_a()
    save('zc_rush_a', atlas, c.mesh(1350), c.mesh(420, far=True))
