"""针线活剩下的东西：斜插的大针、滚落的线轴、地上散着的线圈，还有顶上一盏盏冰碴似的吊灯。"""
import math

import numpy as np

import plan as p
import kit as k
import forms as f
from forms import Part, UP
from kit import M, A, rng, ss, tube, lathe, unit, curve, noise1


def along(a, b):
    """从 a 指向 b 的一根轴：局部 z 顺着它，原点在 a。"""
    z = unit(np.asarray(b, float) - a)
    x = unit(np.cross(UP, z)) if abs(z[2]) < .99 else A(1, 0, 0)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = x, np.cross(z, x), z, a
    return T


# ---------- 针 ----------
def needle(L, r, head, n=20):
    """一枚针，尖在原点，身子顺着 +z。圆头是一片厚铁片，边上一道棱；头下面开着一条长眼。返回 (钢, 眼里的暗)。"""
    z = np.array([0, .004, .03, .09, .22, .42, .62, .80, .90, 1.0]) * L
    R = r * np.array([.02, .10, .22, .42, .72, .92, 1.0, 1.0, .96, .92])
    g = lathe(np.c_[R, z], n)
    h = head / 2
    g.put(lathe([(r * .90, L - h * .60), (r * 1.22, L - h * .46), (r * 1.22, L - h * .34), (r * 1.05, L - h * .26), (h * .62, L - h * .16), (h * .93, L - h * .12), (h * 1.0, L - h * .06), (h * 1.0, L + h * .02),
                 (h * .96, L + h * .07), (h * .86, L + h * .06), (h * .80, L + h * .10), (h * .55, L + h * .19), (h * .28, L + h * .24), (.001, L + h * .26)], max(n, 28)))
    d = M()
    a, b = L - h * 1.0 - r * 9, L - h * 1.0                                                     # 针眼：两面各一条凹槽，穿线
    for q in (1, -1):
        t = np.linspace(0, 1, 9)
        w = r * .42 * np.sqrt(np.maximum(1 - (2 * t - 1) ** 6, 0))
        X = np.stack([np.c_[-w, 0 * w - r * 1.02, a + (b - a) * t], np.c_[w, 0 * w - r * 1.02, a + (b - a) * t]], 1)
        d.put(k.grid(X * [q, q, 1]))
        O = np.vstack([np.c_[w, a + (b - a) * t], np.c_[-w, a + (b - a) * t][::-1][1:-1]])
        g.put(k.rim(O, r * .13, -r * .98, 5), lambda V, q=q: V * [q, q, 1])
    return g, d


# ---------- 线轴 ----------
def spool(R, L, small=.80, wound=.80, seed=0, n=36):
    """一只线轴，轴顺着 z、中心在原点。一头是乳白的大圆盘，当中有孔，盘面上压着一圈烛焰；一头是带孔的旧铁盖。返回 (线, 乳白盘, 铁, 孔)。"""
    r = rng(seed)
    a, b = -L / 2, L / 2
    th = R * .16
    rw = R * wound
    z = np.linspace(a + th, b - th * 1.1, 46)                                                    # 缠着的线：一道一道的棱
    u = np.linspace(0, 1, len(z))
    q = rw * (1 - (1 - small) * u) * (1 + .035 * np.sin(u * math.pi)) + R * .016 * noise1(u * 14, seed)
    w = lathe(np.c_[q, z], n, close=True)
    O = np.array([(.150, .10), (.150, -.040), (.170, -.062), (.232, -.062), (.262, -.034), (.275, .018), (.300, .030), (.660, .030), (.690, .008), (.715, -.018), (.755, -.018), (.785, .004), (.860, 0)]) * R + (0, a)       # 从孔边往外：一圈鼓起的唇，一圈浅浅的盘面，再一道棱
    e = lathe(np.vstack([O, [(R * .97, a + th * .18), (R, a + th * .5), (R * .97, a + th * .82), (R * .86, a + th), (rw * .8, a + th * 1.02), (R * .150, a + th * 1.02), O[0]]]), n, close=True)
    q = k.rim(k.flame(R * .150, R * .255, 6), R * .010, 0, 4)
    for t in 2 * math.pi * (np.arange(9) + .5) / 9:
        c, d_ = math.cos(t), math.sin(t)
        e.put(q, lambda V, c=c, d_=d_: np.stack([-d_ * V[:, 0] + c * (V[:, 2] + R * .350), c * V[:, 0] + d_ * (V[:, 2] + R * .350), a + R * .028 + V[:, 1]], 1))
    s = R * (small + .02)
    i = lathe([(rw * .5, b - th * 1.15), (s * .90, b - th * 1.12), (s, b - th * .95), (s, b - th * .30), (s * .95, b - th * .10), (s * .86, b - th * .06), (s * .82, b - th * .22), (s * .40, b - th * .16), (s * .36, b + th * .10), (s * .24, b + th * .12), (s * .22, b - th * .3)], n, close=True)
    for j in range(12):                                                                          # 盖面上一圈压出来的辐条
        t = 2 * math.pi * j / 12
        c, d_ = math.cos(t), math.sin(t)
        i.put(tube([(s * .40 * c, s * .40 * d_, b - th * .15), (s * .80 * c, s * .80 * d_, b - th * .19)], s * .018, 4, up=(0, 0, 1)))
    h = lathe([(.001, b - th * .1), (s * .23, b - th * .1)], 16, close=True)
    h.put(lathe([(.001, 0), (R * .158, 0)], 16, close=True), k.move((0, 0, a + R * .06), 1, 0, math.pi))
    return w, e, i, h


def lay(x, y, deg, R, L, tilt=0.0):
    """把线轴放倒在地上：轴平着，朝向 deg（和 X 轴的夹角），大盘着地，小头自然往下歪一点。"""
    a = math.radians(deg)
    d = unit(A(math.cos(a), math.sin(a), tilt))
    return along(A(x, y, R) - d * 0, A(x, y, R) + d)


# ---------- 地上的线 ----------
def on_floor(P, r, n=5):
    P = np.asarray(P, float)
    C = curve(np.c_[P, np.full(len(P), r * .8)], max(12, len(P) * 9))
    return tube(C, r, n)


def coil(x, y, R, turns, r, seed):
    """地上绕着的一团线：一圈圈不重合，扁扁的。"""
    g = rng(seed)
    t = np.linspace(0, turns * 2 * math.pi, int(turns * 26))
    e = R * (1 + .16 * noise1(t * .23, seed) - .10 * t / t[-1])
    P = np.c_[x + e * np.cos(t) + .22 * R * noise1(t * .11, seed + 1), y + e * np.sin(t) * .92 + .22 * R * noise1(t * .11, seed + 2), r + .006 * (1 + noise1(t * .7, seed + 3)) + 0 * t]
    del g
    return tube(P, r, 5)


# ---------- 吊灯 ----------
def lamp(arms=8, fine=True):
    """一盏吊灯，吊点在原点，灯身往下 1.9 米。树枝一样岔开的细铁，挂满冰碴似的坠子，臂梢各托一支烛。返回 (铁, 坠子, 蜡, [火在哪])。"""
    g, c, w, fire = M(), M(), M(), []
    n = 6 if fine else 4
    g.put(lathe([(.012, -.95), (.03, -.90), (.05, -.80), (.03, -.70), (.02, -.45), (.05, -.35), (.02, -.25), (.012, 0)], n))
    g.put(lathe([(.002, -1.95), (.04, -1.86), (.075, -1.76), (.03, -1.66), (.05, -1.52), (.13, -1.40), (.16, -1.30), (.07, -1.20), (.05, -1.05), (.10, -.98), (.03, -.90)], 8))
    drop = lathe([(.001, -.11), (.011, -.085), (.014, -.06), (.004, -.012), (.001, 0)], 4)
    r = rng(3)
    for tier, (m, R, z, up) in enumerate(((arms, .62, -1.30, .28), (arms - 2, .36, -1.02, .22))):
        for i in range(m):
            a = 2 * math.pi * (i + .5 * tier) / m + r.uniform(-.06, .06)
            d = A(math.cos(a), math.sin(a), 0)
            C = curve(np.array([d * .06 + UP * z, d * R * .45 + UP * (z - .10), d * R * .92 + UP * (z - .02), d * R + UP * (z + up * .55), d * R * 1.02 + UP * (z + up)]), 12 if fine else 7)
            g.put(tube(C, np.linspace(.017, .010, len(C)), 5 if fine else 4))
            if fine:
                for q, s in ((.40, 1), (.62, -1), (.80, 1)):                                    # 岔出去的小枝
                    j = int(q * (len(C) - 1))
                    e = unit(np.cross(UP, d)) * s
                    B = curve(np.array([C[j], C[j] + e * .08 + UP * .05 + d * .04, C[j] + e * .13 + UP * .16 + d * .07]), 5)
                    g.put(tube(B, np.linspace(.009, .003, 5), 4))
            o = C[-1]
            g.put(lathe([(.008, 0), (.045, .012), (.05, .03), (.02, .032)], 6), k.move(o))
            w.put(lathe([(.019, .03), (.019, .13), (.014, .135)], 6), k.move(o))
            fire.append((*o + UP * .14, .085))
            for q in np.linspace(.25, 1, 5 if fine else 2):
                j = int(q * (len(C) - 1))
                h = r.uniform(.7, 1.7)
                c.put(drop, lambda V, j=j, h=h: V * [1.1, 1.1, h] + C[j] - UP * .012)
            if fine:
                e = 2 * math.pi / m                                                                 # 臂和臂之间垂一串坠子
                d2 = A(math.cos(a + e), math.sin(a + e), 0)
                for t in np.linspace(.12, .88, 6):
                    q = d * R * .9 * (1 - t) + d2 * R * .9 * t + UP * (z - .02 - .16 * math.sin(math.pi * t))
                    c.put(drop, lambda V, q=q: V * .9 + q)
    for t in np.linspace(0, 1, 9 if fine else 4):
        for a in np.arange(6) * math.pi / 3:
            q = .10 * (1 - t) + .015
            c.put(drop, lambda V, q=q, a=a, t=t: V * 1.2 + A(q * math.cos(a), q * math.sin(a), -1.42 - .42 * t))
    return g, c, w, fire


LAMPS = [(p.PIERS[i] + p.BAY / 2, z) for i, z in ((1, 11.9), (2, 11.0), (3, 10.9), (4, 10.9), (5, 10.9))]          # 一间一盏，吊点多高


def parts():
    P = {}
    for n, (tip, head, hd, r) in p.NEEDLES.items():
        L = float(np.linalg.norm(head - tip))
        d = unit(head - tip)
        g, e = needle(L + .04, r / 2, hd)
        P['针_' + n] = Part('针', [(g, '钢'), (e, '暗')], [along(tip - d * .04, head)])
    for i, (x, y, a, l, t) in enumerate(p.FAR_NEEDLES):
        d = A(math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), math.cos(t))
        g, e = needle(l, .032, .22, 10)
        P[f'针_远{i + 1}'] = Part('针', [(g, '钢')], [along(A(x, y, -.05), A(x, y, 0) + d)])
    for n, (x, y, a, D, l) in p.SPOOLS.items():
        w, e, i, h = spool(D / 2, l, seed=len(P))
        X = lay(x, y, a, D / 2, l, .10 if n == '右' else .06)
        P['线轴_' + n] = Part('线轴', [(w, '线轴线'), (e, '牙白'), (i, '旧铁'), (h, '暗')], [X])
    x, y, a, D, l = p.BLACK_SPOOL
    w, e, i, h = spool(D / 2, l, .90, .78, 77, 40)
    P['线轴_黑'] = Part('线轴', [(w, '黑线轴'), (e, '牙白'), (i, '旧铁'), (h, '暗')], [lay(x, y, a, D / 2, l, .05)])
    P['黑线_地'] = Part('线', [(on_floor(p.BLACK_TRAIL, .034, 6), '黑线')])
    for i, (x, y, a, D, l) in enumerate(p.FAR_SPOOLS):
        w, e, i_, h = spool(D / 2, l, .92, .82, 9 + i, 22)
        X = lay(x, y, a, D / 2, l)
        P[f'线轴_远{i + 1}'] = Part('线轴', [(w, '线轴线'), (e, '牙白'), (i_, '牙白'), (h, '暗')], [X])
    m = M()
    for q in p.FLOOR_THREADS:
        m.put(on_floor(q, .0075))
    for x, y, R, t, s in ((9.65, .10, .36, 3.2, 1), (9.95, -.30, .22, 2.2, 5), (24.0, 1.0, .30, 2.5, 7)):
        m.put(coil(x, y, R, t, .0065, s))
    P['地上的线'] = Part('线轴', [(m, '白线')])
    for fine in (True, False):
        g, c, w, fire = lamp(8, fine)
        L = [q for i, q in enumerate(LAMPS) if (i < 3) == fine]
        rod = M().put(tube([(0, 0, 0), (0, 0, 1)], .010, 4))
        q = P['吊灯' if fine else '吊灯_远'] = Part('吊灯', [(g, '旧铁'), (c, '坠子'), (w, '蜡')], [np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, 1, z], [0, 0, 0, 1.]]) for x, z in L])
        q.fires = np.array([(x + a, b, z + c_, h) for x, z in L for a, b, c_, h in fire])
        P['吊灯_索' + ('' if fine else '_远')] = Part('吊灯', [(rod, '旧铁')], [np.array([[1, 0, 0, x], [0, 1, 0, 0], [0, 0, p.CROWN - .3 - z, z], [0, 0, 0, 1.]]) for x, z in L])
    F = np.vstack([q.fires for q in P.values() if hasattr(q, 'fires')])
    m = M()
    for x, y, z, h in F:
        t = np.linspace(0, 1, 8)
        r = h * .20 * np.sqrt(t) * (1 - t) ** .85 * 2
        m.put(lathe(np.c_[np.maximum(r, 1e-4), t * h * 1.25], 6, close=True), k.move((x, y, z - .005)))
    P['火'] = Part('吊灯', [(m, '火')])
    return P


if __name__ == '__main__':
    for n, q in parts().items():
        print(n, [(len(m.arrays()[1]) * 2 + len(m.arrays()[2]), c) for m, c in q.meshes], '×', len(q.at or [0]))
