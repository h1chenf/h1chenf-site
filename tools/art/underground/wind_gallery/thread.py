"""银线。竖琴那一把：从第四根肋的正面斜着拉过石台上空，拴在小露台的弦桩上。圆台上下各一把，收进冠里。
两根最长的从塔墙拉过圆台，一直绷到云海那头。线缠过肋的地方结着一团团网。"""
import math, numpy as np
import plan as p, kit as k, walk
from kit import M, unit
from walk import rod, TAU
A = p.A
POST = A(5.95, 25.35, p.DECK_Z); KNOT = A(5.95, 25.10, p.DECK_Z + .95)          # 弦桩立在小露台左前角外头，不挡路；靠下的几根线在 KNOT 打了个结


def line(a, b, r, n=1, sag=0.0, m=4, r1=None): t = n if isinstance(n, np.ndarray) else np.linspace(0, 1, n + 1) if n > 1 or np.linalg.norm(A(*b) - A(*a)) < 5 else A(0, .06, .35, .65, .94, 1); n = len(t) - 1; P = A(*a) + (A(*b) - A(*a)) * t[:, None]; P[:, 2] -= sag * 4 * t * (1 - t); return rod(P, np.linspace(r, r if r1 is None else r1, n + 1), m)          # sag：当中垂下去多少米。长的在两头各加一圈点：线头埋在石头里是黑的，别把整根带黑
def out(s, z): return p.facing(float(s), float(z))[0]
def peg(o, d, s=1.0):
    """一颗线桩：一小截带箍的钉子。"""
    d = unit(A(*d)); a = unit(np.cross(d, A(0, 0, 1) if abs(d[2]) < .9 else A(1, 0, 0))); X = np.eye(4); X[:3, 0], X[:3, 1], X[:3, 2], X[:3, 3] = a, np.cross(d, a), d, o; V, F, _ = k.lathe([(.10 * s, -.1), (.10 * s, .05), (.15 * s, .08), (.15 * s, .14), (.07 * s, .17), (.07 * s, .30), (.13 * s, .34), (.10 * s, .42), (.01, .47)], 6).tris(); return M().add(V @ X[:3, :3].T + X[:3, 3], F)


def harp():
    """返回 (线, 桩, 每根线的两头)。"""
    g, s = M(), M(); r = k.rng(21); n = 13; E = []; z = 14.6 + 6.0 * (np.arange(n) / (n - 1)) ** .8 + r.normal(0, .10, n); side = unit(A(*(p.FOOT[5] - p.FOOT[3]), 0))
    for i in range(n): a = p.wall(4, z[i], .55) + side * (.62 + .12 * (-1) ** i); b = POST + [0, 0, .85 + 3.5 * i / (n - 1)]; g.put(line(a, b, .040 + .012 * (i % 4 == 0))); E.append((a, b))
    for i in range(4): zz = 12.2 + .62 * i; a = p.wall(4, zz, .55) + side * (.66 + .12 * (-1) ** i); g.put(line(a, KNOT + r.normal(0, .06, 3), .038)); E.append((a, KNOT))
    s.put(k.lathe([(.02, -2.6), (.10, -2.3), (.22, -1.5), (.42, -.75), (.52, -.35), (.52, -.05), (.30, 0), (.30, .25), (.17, .34), (.17, .60), (.21, .66), (.21, .74), (.14, .80), (.13, 4.55), (.20, 4.62), (.20, 4.72), (.09, 4.80), (.13, 4.92), (.05, 5.15), (.004, 5.45)], 9), k.move(POST)); [s.put(peg(POST + [0, 0, 1.0 + .45 * i], (math.cos(2.4 * i), math.sin(2.4 * i), 0), .7)) for i in range(8)]
    for i in range(7): q = KNOT + r.normal(0, .08, 3) - [.08, 0, 0]; a = math.radians(r.uniform(150, 215)); g.put(line(q, (p.PIER[0] + 1.75 * math.cos(a), p.PIER[1] + 1.75 * math.sin(a), r.uniform(2.6, 5.2)), .022, 3, .25 * r.random()))          # 结上又散下去几根
    for i in range(26): q = unit(r.normal(0, 1, 3)) * r.uniform(.18, .50); g.put(line(KNOT - q * .4, KNOT + q, .018, 1, 0, 3))
    return g, s, E


def webs(E):
    """线绕过肋、线和线之间结的网：短线头搭来搭去，疏密不匀。"""
    g = M(); r = k.rng(33); at = lambda e, t: e[0] + (e[1] - e[0]) * t; T = np.linspace(0, 1, 60)
    for i, much, spread in ((5, 26, 1.5), (6, 64, 2.0), (7, 36, 1.9), (8, 26, 1.7), (9, 18, 1.6)):
        f = p.wall(i, 14, 1.2); d = [T[np.argmin(np.linalg.norm((at(e, T[:, None]) - f)[:, :2] * [.35, 1], axis=1))] for e in E]; near = []
        for _ in range(much):          # 从线上搭到肋上，一头粘着肋，一头粘着线
            j = int(r.integers(0, len(E))); q = at(E[j], np.clip(d[j] + r.normal(0, .025), .02, .98)); w = p.wall(i + r.normal(0, .07), q[2] + r.normal(0, 1.1), r.uniform(.45, 1.0)); near.append(q)
            if np.linalg.norm(w - q) < 9: g.put(line(q, w, .016, 3, r.uniform(0, .45), 3))
        for _ in range(int(much * 1.3)): j = int(r.integers(0, len(E) - 4)); l = j + int(r.integers(1, 4)); t = np.clip(d[j] + r.normal(0, .022), .02, .98); g.put(line(at(E[j], t), at(E[l], np.clip(t + r.normal(0, .010), 0, 1)), .016, 2, r.uniform(0, .12), 3))
        near = np.array(near)          # 肋上那一团：近处的点两两牵起来，像蛛网
        for _ in range(much): a, b = near[r.integers(0, len(near), 2)]; L = np.linalg.norm(a - b); .3 < L < 2.6 and g.put(line(a, b, .014, 2, .12 * L * r.random(), 3))
    for _ in range(16): j = int(r.integers(0, len(E) - 4)); l = j + int(r.integers(1, 3)); t = r.uniform(.25, .985) ** .7; g.put(line(at(E[j], t), at(E[l], np.clip(t + r.normal(0, .012), 0, 1)), .013, 1, 0, 3))
    def tie(a, t): hi, lo = stay(round(a / TAU * walk.STAYS - .5)); return lo + (hi - lo) * t          # 圆台上头离第 a 度最近的那根吊线。一定要拴在一根线上，不然线头悬在半空
    for _ in range(38): g.put(line(POST + [r.normal(0, .1), r.normal(0, .1), r.uniform(2.9, 4.7)], tie(math.radians(r.uniform(104, 165)), r.uniform(.15, .38)), .014, 4, r.uniform(0, .25), 3))          # 弦桩和圆台吊线之间牵着的旧线：从窄桥顶上过去，离人的头顶还有一截
    for _ in range(24): a = math.radians(r.uniform(190, 330)); a = p.RING + [(p.RING_R - .1) * math.cos(a), (p.RING_R - .1) * math.sin(a), -.35]; L = r.uniform(.8, 3.0); g.put(line(a, a + [-.16 * L + r.normal(0, .08), -.22 * L + r.normal(0, .08), -L], .016, 3, -.05 * L, 3, .006))          # 圆台沿下挂着的断线头，都被风往一边吹
    return g


def stay(i): a = TAU * (i + .5) / walk.STAYS; q = A(math.cos(a), math.sin(a), 0); return p.HUB + q * (p.HUB_R * (.96 if i % 2 else .80)) + [0, 0, -.3], p.RING + q * (p.RING_R - .02) + [0, 0, -.1]          # 圆台上头第 i 根吊线的两头：冠上、台沿上
def cone():
    """圆台上头那把线。底下那把粗，在 walk.ring 里。"""
    g = M()
    for i in range(walk.STAYS):
        a = TAU * (i + .5) / walk.STAYS
        if not (walk.GAP[0] - .02 < a < walk.GAP[1] + .02 or abs(a - math.pi) < .13): g.put(line(*stay(i), (.052 if i % 6 == 0 else .036), np.r_[0, .05, .35, .60, .74, np.linspace(.80, 1, 11)]))          # 靠台沿那头点密一点：人在圆台上走，镜头就从线当中穿过去
    return g


FAR1, FAR2 = p.CAM + unit(p.ray(1720, 545)) * 900, p.CAM + unit(p.ray(1840, 505)) * 105          # 两根长线绷到哪：天边，图外头（第二根从圆台前头过去）
POST2 = A(10.55, 24.25, p.DECK_Z + 1.12)          # 第二根在小露台前角的栏杆柱上绕了一道
def long():
    """两根最长的，和从灯罩沿上垂下去没进云里的几根。返回 (线, 桩)。"""
    g, s = M(), M(); q = p.RING + [p.RING_R * math.cos(-.02), p.RING_R * math.sin(-.02), 1.12]; a = p.wall(10.6, 31.0, .7); g.put(line(a, q, .040, 2)); g.put(line(q, FAR1, .040, 3, 0, 4, .5)); s.put(peg(a, out(10.6, 31.0))); a = p.wall(10.75, 15.0, .9); m = POST2; g.put(line(a, m, .036, 2, .15)); g.put(line(m, m + (FAR2 - m) * 8, .036, 3, 0, 4, .4)); s.put(peg(a, out(10.75, 15.0)))
    g.put(line(p.wall(5, 23.5, 1.0), p.wall(10.6, 31.0, .7), .024, 2, .3)); g.put(line(p.wall(6, 16.5, 1.0), p.wall(10.75, 15.0, .9), .022, 2, .3)); [g.put(line(b, b - [0, 0, L], .016, 1, 0, 3, .010)) for u, z, L in ((10.95, 44, 60), (11.0, 40, 52), (11.0, 36.5, 50), (10.9, 47.5, 64), (11.05, 42, 26)) for b in [p.wall(u, z, p.PROUD + 1.1)]]; [g.put(line((x, y, z), (x, y, z - L), .016, 1, 0, 3, .010)) for x, y, z, L in ((13.2, 31.0, 8.6, 34), (15.4, 32.0, 8.6, 40), (19.6, 33, 13.6, 44))]; return g, s


def parts(): h, s, E = harp(); a, b = long(); return {'线_弦': h, '线_网': webs(E), '线_吊': cone(), '线_长': a, '桥_弦桩': s.put(b)}
