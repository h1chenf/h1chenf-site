"""银线。竖琴那一把：从第四根肋的正面斜着拉过石台上空，拴在小露台的弦桩上。圆台上下各一把，收进冠里。
两根最长的从塔墙拉过圆台，一直绷到云海那头的山上，圆台就是被它们拽歪的。线缠过肋的地方结着一团团网。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, tube, lathe
from forms import Part
from lace import SHADE, UP
import walk
HARP_POST = A(5.95, 25.35, p.DECK_Z)                     # 弦桩立在小露台左前角外头挑出来的一块石头上，不挡路
KNOT = A(5.95, 25.10, p.DECK_Z + .95)                    # 陡阶顶上左边那根柱：靠下的几根线在这里打了个结


def line(a, b, r, n=1, sag=0.0, sides=4, r1=None):
    """一根线。sag：当中垂下去多少米（绷紧的是 0）。"""
    t = np.linspace(0, 1, n + 1); P = A(*a) + (A(*b) - A(*a)) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t); return tube(P, np.linspace(r, r if r1 is None else r1, n + 1), sides, caps=False)


def peg(o, d, s=1.0):
    """一颗线桩：一小截带箍的钉子。"""
    d = unit(A(*d)); a = unit(np.cross(d, UP if abs(d[2]) < .9 else A(1, 0, 0))); return M().put(lathe([(.10 * s, -.1), (.10 * s, .05), (.15 * s, .08), (.15 * s, .14), (.07 * s, .17), (.07 * s, .30), (.13 * s, .34), (.10 * s, .42), (.01, .47)], 6), k.frame(o, a, np.cross(d, a), d))


def harp():
    """(线, 桩)。"""
    g, s = M(), M(); r = rng(21); n = 24; E = []; z = np.linspace(14.6, 20.6, n); side = unit(A(*(p.FOOT[5] - p.FOOT[3]), 0))
    for i in range(n):
        a = p.wall(4, z[i], 1.16) + side * (.34 * (-1) ** i + .10); t = i / (n - 1); b = HARP_POST + [0, 0, .85 + 3.5 * t]; g.put(line(a, b, .030 + .008 * (i % 5 == 0), 1)); s.put(peg(a - SHADE.normal(4., z[i]) * .28, SHADE.normal(4., z[i]), .8)); E.append((a, b))
    for i in range(9): zz = 12.2 + .28 * i; a = p.wall(4, zz, 1.10) + side * (.4 * (-1) ** i); g.put(line(a, KNOT + r.normal(0, .06, 3), .028, 1)); s.put(peg(a - SHADE.normal(4., zz) * .28, SHADE.normal(4., zz), .8)); E.append((a, KNOT))
    s.put(lathe([(.02, -2.6), (.10, -2.3), (.22, -1.5), (.42, -.75), (.52, -.35), (.52, -.05), (.44, 0)], 9), k.move(HARP_POST)); s.put(lathe([(.30, 0), (.30, .25), (.17, .34), (.17, .60), (.21, .66), (.21, .74), (.14, .80), (.13, 4.55), (.20, 4.62), (.20, 4.72), (.09, 4.80), (.13, 4.92), (.05, 5.15), (.004, 5.45)], 9), k.move(HARP_POST))
    for i in range(8): s.put(peg(HARP_POST + [0, 0, 1.0 + .45 * i], (math.cos(2.4 * i), math.sin(2.4 * i), 0), .7))
    for i in range(7): q = KNOT + r.normal(0, .08, 3) - [.08, 0, 0]; a = math.radians(r.uniform(150, 215)); g.put(line(q, (p.PIER[0] + 1.75 * math.cos(a), p.PIER[1] + 1.75 * math.sin(a), r.uniform(2.6, 5.2)), .022, 3, .25 * r.random()))           # 结上又散下去几根，搭在小露台底下的撑架上
    for i in range(26): q = unit(r.normal(0, 1, 3)) * r.uniform(.18, .50); g.put(line(KNOT - q * .4, KNOT + q, .018, 1, 0, 3))                                             # 结本身
    return g, s, E


def webs(E):
    """线绕过肋、线和线之间结的网：短线头搭来搭去，疏密不匀。"""
    g = M(); r = rng(33); at = lambda e, t: e[0] + (e[1] - e[0]) * t
    for i, much, spread in ((5, 34, 1.5), (6, 70, 2.0), (7, 46, 1.9), (8, 40, 1.7), (9, 30, 1.6)):
        f = p.wall(i, 14, 1.2); d = [np.linspace(0, 1, 60)[np.argmin(np.linalg.norm(((e[0] + (e[1] - e[0]) * np.linspace(0, 1, 60)[:, None]) - f)[:, :2] @ np.diag([.35, 1]), axis=1))] for e in E]
        for _ in range(much):                                                                              # 从线上搭到肋上
            j = int(r.integers(0, len(E))); q = at(E[j], np.clip(d[j] + r.normal(0, .025), .02, .98)); z = q[2] + r.normal(0, 1.1); w = p.wall(i + r.normal(0, .07), z, r.uniform(.45, 1.0))
            if np.linalg.norm(w - q) < 9: g.put(line(q, w, .016, 3, r.uniform(0, .45), 3))
        for _ in range(int(much * 1.3)):                                                                     # 从这根线搭到旁边那根
            j = int(r.integers(0, len(E) - 4)); l = j + int(r.integers(1, 4)); t = np.clip(d[j] + r.normal(0, .05), .02, .98); g.put(line(at(E[j], t), at(E[l], np.clip(t + r.normal(0, .02), 0, 1)), .014, 2, r.uniform(0, .12), 3))
    for _ in range(150): j = int(r.integers(0, len(E) - 4)); l = j + int(r.integers(1, 3)); t = r.uniform(.25, .985) ** .7; g.put(line(at(E[j], t), at(E[l], np.clip(t + r.normal(0, .012), 0, 1)), .013, 1, 0, 3))
    rim = lambda a, h, o=0.0: p.RING + [(p.RING_R + o) * math.cos(a), (p.RING_R + o) * math.sin(a), h]
    def tie(a, t): i = round(a / (2 * math.pi) * STAYS - .5); hi, lo = stay(i); return lo + (hi - lo) * t        # 圆台上头离第 a 度最近的那根吊线，从台沿往上 t 这么多。一定要拴在一根线上，不然线头悬在半空
    for _ in range(38): g.put(line(HARP_POST + [r.normal(0, .1), r.normal(0, .1), r.uniform(2.9, 4.7)], tie(math.radians(r.uniform(104, 165)), r.uniform(.15, .38)), .014, 4, r.uniform(.0, .25), 3))         # 弦桩和圆台上头的吊线之间也牵着些旧线：从窄桥顶上过去，离人的头顶还有一截（拴在台沿上会横在桥当中），拴在靠塔的那一边，跟拍的时候都在人身后
    for _ in range(20): a = rim(math.radians(r.uniform(190, 330)), -.35, -.12); L = r.uniform(.8, 3.0); g.put(line(a, a + [-.16 * L + r.normal(0, .08), -.22 * L + r.normal(0, .08), -L], .016, 3, -.05 * L, 3, .006))      # 圆台沿下挂着的断线头，都被风往一边吹
    return g


STAYS = 78


def stay(i):
    """圆台上头第 i 根吊线的两头：冠上、台沿上。"""
    a = 2 * math.pi * (i + .5) / STAYS; q = A(math.cos(a), math.sin(a), 0); return p.HUB + q * (p.HUB_R * (.96 if i % 2 else .80)) + [0, 0, -.3], p.RING + q * (p.RING_R - .02) + [0, 0, -.1]


def cone():
    """圆台上下两把线。"""
    g = M(); C = p.RING; gap = (math.radians(66), math.radians(98))
    for i in range(STAYS):
        a = 2 * math.pi * (i + .5) / STAYS
        if gap[0] - .02 < a < gap[1] + .02 or abs(a - math.pi) < .13: continue
        g.put(line(*stay(i), .046 if i % 6 == 0 else .026, 1))
    n = 66; Z = np.r_[-1.0, -2.2, -3.6, -5.6, -8, -12, -16.5, (p.TAIL - C)[2] - .1]
    for i in range(n): a = (i + .5) / n; P = walk.funnel(np.full(len(Z), a), Z, .10) + C; g.put(tube(P, .028, 4, caps=False))
    return g


FAR1, FAR2 = p.CAM + unit(p.ray(1720, 545)) * 900, p.CAM + unit(p.ray(1840, 505)) * 900        # 两根长线绷到哪：天边的山上，图外头


def long():
    g, s = M(), M(); q = p.RING + [p.RING_R * math.cos(-.02), p.RING_R * math.sin(-.02), 1.12]; a = p.wall(10.6, 31.0, .7); g.put(line(a, q, .040, 2)); g.put(line(q, FAR1, .040, 3, 0, 4, .5)); s.put(peg(a, SHADE.normal(10.6, 31.0)))
    a = p.wall(10.75, 15.0, .9); m = p.on(1092, 375, y=27.5); g.put(line(a, m, .038, 1)); d = FAR2 - m; g.put(line(m, FAR2, .038, 3, 0, 4, .5)); s.put(peg(a, SHADE.normal(10.75, 15.0)))
    a = p.wall(5, 23.5, 1.0); g.put(line(a, p.wall(10.6, 31.0, .7), .024, 2, .3)); a = p.wall(6, 16.5, 1.0); g.put(line(a, p.wall(10.75, 15.0, .9), .022, 2, .3))
    r = rng(5)
    for u, z, L in ((10.95, 44, 60), (11.0, 40, 52), (11.0, 36.5, 50), (10.9, 47.5, 64), (11.05, 42, 26)): b = p.wall(u, z, p.PROUD + 1.1); g.put(line(b, b - [0, 0, L], .016, 1, 0, 3, .010))      # 从灯罩沿上垂下去的，没进云里
    for x, y, z, L in ((13.2, 31.0, 8.6, 34), (15.4, 32.0, 8.6, 40), (19.6, 33, 13.6, 44), (5.5, 12.2, 3.0, 22)): g.put(line((x, y, z), (x, y, z - L), .016, 1, 0, 3, .010))
    return g, s


def parts():
    h, s, E = harp(); a, b = long(); return {'弦': Part('线', [(h, '线')]), '弦桩': Part('线', [(s.put(b), '银')]), '网': Part('线', [(webs(E), '线')]), '吊线': Part('线', [(cone(), '线')]), '长线': Part('线', [(a, '线')])}


if __name__ == '__main__': [print(n, sum(2 * len(m.arrays()[1]) + len(m.arrays()[2]) for m, _ in q.meshes)) for n, q in parts().items()]
