"""还是那条街，把用户散着留的六张图放进去：G2 的大石板铺地，H18 的香炉做成门口那盏灯和远处的塔，H4 的彩玻璃镶在灯上，H2 的珐琅龙做招牌。
C3 的壁画（主屋墙上）和 A6 的星空是画上去的，在 looks/mix.py 里。镜头、房子、人、车、树都不动。
用法：STREET_WORK=~/work/street_mix mix.py      存成另一条街，之后照 README 拆层"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build as b
from build import A, S, at, bar, block, disc, face, join, k, loft, rect, solid, tone, unit
LAMP = (2.10, -.66, 2.045); R = .20          # 灯心在哪儿（主屋墙上往右、往外、多高），灯肚子多粗
SIGN = (.33, 2.50)          # 圆牌子：半径，圆心多高
BOWL = np.array([(.10, .30), (.42, .42), (.72, .64), (.90, .92), (.96, 1.16)]); DOME = np.array([(.93, 2.10), (.90, 2.24), (.76, 2.46), (.52, 2.70), (.33, 2.94), (.23, 3.16), (.19, 3.34)])          # 香炉的下半、上半：离中轴多远、多高，按肚子的半径算


# ---------- 香炉的零件，全按半径 1 算 ----------
ring = lambda r, z, w, h, n=8: solid(k.lathe([(r - w, z), (r, z + h * .15), (r + h * .3, z + h * .5), (r, z + h * .85), (r - w, z + h)], n, math.pi / n, False))
corner = lambda i, r, n=8: A(r * math.cos((i + .5) * 2 * math.pi / n), r * math.sin((i + .5) * 2 * math.pi / n))
def arch(p, q, z0, z1, w, t, n=9):          # 尖拱：两条弧在顶上碰头
    p, q = A(*p), A(*q); s = np.linalg.norm(q - p); up = np.r_[unit((p + q) / 2), 0]; h = min(.866 * s, (z1 - z0) * .8); a = np.linspace(0, math.pi / 3, n); x = 1 - np.cos(a); z = z1 - h + h * np.sin(a) / math.sin(math.pi / 3); L = []
    for u in (x, 1 - x): P = np.c_[p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, z]; L.append(loft(np.vstack([[*P[0, :2], z0], P]), rect(w, t, 0), up))
    return L
def hoop(p, q, z, r, w, n=12):          # 拱里头那个小圆圈
    p, q = A(*p), A(*q); d = unit(q - p); c = (p + q) / 2; a = np.linspace(0, 2 * math.pi, n + 1); return loft(np.c_[c[0] + d[0] * r * np.cos(a), c[1] + d[1] * r * np.cos(a), z + r * np.sin(a)], rect(w, w, 0), np.r_[unit(c), 0])
def spike(x, y, z0, z1, w):          # 小尖塔：方柱、两道箍、尖顶、顶上一朵
    h = z1 - z0; m = z0 + h * .62; T = [k.lathe([(w * .95, m - w * .5), (w * 1.05, m - w * .2), (w * .72, m), (w * .07, z1 - w), (0, z1 - w * .9)], 4, math.pi / 4 + math.atan2(y, x))] + [k.lathe([(0, q - w * .5), (w * s, q), (0, q + w * .5)], 6) for q, s in ((z1 - w * .8, .52), (z0 + h * .82, .62), (z0 + h * .34, .95))]
    return [bar((x, y, z0), (x, y, m), w, w, (x + 1e-3, y, 0), w * .12)] + [(q[0] + [x, y, 0], *q[1:]) for q in map(solid, T)]
def drum(r, z0, z1, top, w=.055, n=8, split=True):          # 一圈尖拱窗，角上立着小尖塔。top：小尖塔多高
    L = [ring(r, z0 - w * 1.3, w * 2, w * 1.6, n), ring(r * .97, z1 - w * .2, w * 2, w * 1.3, n)]
    for i in range(n):
        p, q = corner(i, r * .97, n), corner(i + 1, r * .97, n); L += arch(p, q, z0, z1 - w * .4, w * .9, w * 1.1); L += spike(*corner(i, r, n), z0, top, w * 1.35); s = np.linalg.norm(q - p); m = (p + q) / 2
        if split: c = z1 - w - min(.866 * s, (z1 - z0) * .8) * .36; L += [hoop(p, q, c, s * .15, w * .45), bar((*m, z0), (*m, c - s * .15), w * .5, w * .5, (*m, 0), 0)] + arch(p, m, z0, c - s * .10, w * .45, w * .5, 6) + arch(m, q, z0, c - s * .10, w * .45, w * .5, 6)
    return L
def ribs(P, w, n=8, buds=0):          # 顺着一条侧影，八个角上各一根筋；buds：筋上长几朵卷叶
    P = np.asarray(P, float); C = k.spline(np.c_[P[:, 0], 0 * P[:, 0], P[:, 1]], 4); L = []
    for i in range(n):
        d = corner(i, 1.0, n); X = np.c_[C[:, 0] * d[0], C[:, 0] * d[1], C[:, 2]]; L.append(loft(X, rect(w, w, 0), (*d, .01)))
        for u in np.linspace(.12, .86, buds): q = X[int(u * (len(X) - 1))] + np.r_[d * w * .9, 0]; m = solid(k.lathe([(0, -w * .8), (w * 1.05, 0), (w * .45, w * .8), (0, w)], 5)); L.append((m[0] + q, *m[1:]))
    return L
def shell(P, n=8, inset=.97, m=6):          # 筋和筋之间的面：玻璃就镶在这儿
    C = k.spline(np.c_[np.asarray(P)[:, 0] * inset, 0 * np.asarray(P)[:, 0], np.asarray(P)[:, 1]], 3); X = np.stack([np.stack([C[:, 0] * corner(i, 1, n)[0], C[:, 0] * corner(i, 1, n)[1], C[:, 2]], -1) for i in range(n + 1)], 1); return solid(k.grid(X[:, ::-1]))
def finial(z0, z1, w):          # 顶上的长尖，半腰一圈叶子，最上头一个环
    m = z0 + (z1 - z0) * .56; L = [solid(k.lathe([(w * 1.6, z0), (w * 1.1, z0 + w), (w * .8, z0 + w * 2), (w * .45, z1 - w * 2), (w * .9, z1 - w * 1.4), (w * .3, z1 - w * .6), (0, z1 - w * .5)], 8))]
    return L + [solid(k.lathe([(w * .5, m - w * .7), (w * 1.9, m - w * .1), (w * 2.1, m + w * .3), (w * .5, m + w * .6)], 8))] + [loft(A((0, 0, m), (w * 2.4 * math.cos(a), w * 2.4 * math.sin(a), m + w * .2), (w * 3.1 * math.cos(a), w * 3.1 * math.sin(a), m + w * 1.1)), disc(1.0, 5), (0, .1, 1), A(w * .5, w * .55, w * .2)) for a in np.arange(4) * math.pi / 2]
def chain(p, q, long, thick, sag=0.0):          # 一环扣一环，隔一个转九十度
    p, q = A(*p), A(*q); n = max(int(np.linalg.norm(q - p) / (long * .70)), 2); u = np.linspace(0, 1, n + 1); X = p + (q - p) * u[:, None] - np.c_[0 * u, 0 * u, sag * 4 * u * (1 - u)]; L = []; a = np.linspace(0, 2 * math.pi, 13)
    for i in range(n):
        d = unit(X[i + 1] - X[i]); s = unit(np.cross(d, A(.3, .2, 1) if abs(d[2]) < .9 else A(1, .2, 0))); s = np.cross(d, s) if i % 2 else s; c = (X[i] + X[i + 1]) / 2; L.append(loft(c + np.outer(np.cos(a), d) * long * .5 + np.outer(np.sin(a), s) * long * .27, disc(thick, 5), np.cross(d, s)))
    return L


# ---------- 门口的灯 ----------
def lamp(xf, x, z):          # x、z 是原来那盏的地方，不用
    o = A(LAMP[0], LAMP[1], LAMP[2] - 1.62 * R); put = lambda n, L: S.put(n, join(L), lambda V: xf(V * R + o)); top = 4.02
    put('铁_灯', drum(1.0, 1.30, 2.08, 2.74) + ribs(BOWL, .055) + ribs(DOME, .050, buds=3) + [ring(1.05, 1.13, .16, .12), ring(.20, 3.30, .10, .10)] + finial(3.36, top, .075))
    put('铁_灯', [solid(k.lathe([(0, -.16), (.05, -.10), (.03, -.02), (.11, .06), (.05, .14), (.09, .22), (.19, .29), (.12, .35)], 8))] + [loft(A((0, 0, .30), (.30 * math.cos(a), .30 * math.sin(a), .22), (.46 * math.cos(a), .46 * math.sin(a), .36)), disc(1.0, 6), (0, .1, 1), A(.05, .10, .015)) for a in np.arange(8) * math.pi / 4])          # 底下垂着的花
    a = np.linspace(0, 2 * math.pi, 15); put('铁_灯', [loft(np.c_[.13 * np.cos(a), 0 * a, top + .08 + .13 * np.sin(a)], disc(.024, 6), (0, 1, 0))])
    for i in (0, 2, 4, 6): put('铁_灯链', chain((*corner(i, .99), 2.72), (.02, 0, top + .02), .17, .020))
    put('彩_灯罩', [shell(BOWL)]); put('彩_灯罩', [shell(DOME)]); put('彩_灯罩', [shell([(.94, 1.28), (.93, 1.70), (.94, 2.10)], inset=.93)]); put('亮_灯芯', [solid(k.lathe([(.05, 1.42), (.12, 1.54), (.12, 1.68), (.06, 1.84), (0, 1.98)], 12))])
    y, h = LAMP[1], o[2] + R * (top + .20); S.put('铁_灯臂', join([loft(k.spline(A((LAMP[0], .0, h - .34), (LAMP[0], -.16, h - .10), (LAMP[0], y * .62, h + .035), (LAMP[0], y, h)), 6), disc(1.0, 8), (1, 0, 0), np.linspace(.019, .012, 19)), loft(k.spline(A((LAMP[0], -.01, h - .06), (LAMP[0], y * .35, h - .10), (LAMP[0], y * .50, h - .02), (LAMP[0], y * .40, h + .03), (LAMP[0], y * .30, h - .03)), 5), disc(.009, 6), (1, 0, 0)), solid(block((LAMP[0] - .05, -.03, h - .46), (LAMP[0] + .05, .02, h + .02), .01))]), xf)


# ---------- 招牌：上头一面珐琅圆牌，底下一块写字的 ----------
def sign(xf, x, z):
    r, zc = SIGN; yc = -.54; plate = lambda V: xf(np.c_[x - V[:, 2], yc - V[:, 0], zc + V[:, 1]])          # 朝街口那面：右手边是往外
    S.put('铁_牌臂', join([bar((x, 0, z), (x, -.98, z), .024, .024), loft(A((x, -.01, z - .36), (x, -.22, z - .24), (x, -.46, z - .02)), disc(.010, 6), (1, 0, 0)), solid(block((x - .04, -.02, z - .42), (x + .04, .02, z + .08), .008)), solid(k.lathe([(0, -.03), (.022, -.012), (.022, .012), (0, .03)], 8))]), xf); S.put('铁_牌链', join(chain((x, yc - .20, z - .01), (x, yc - .20, zc + r * .86), .05, .006) + chain((x, yc + .20, z - .01), (x, yc + .20, zc + r * .86), .05, .006)), xf)
    S.put('金_牌圈', solid(k.lathe([(r * .86, .012), (r * .90, .030), (r * .97, .032), (r * 1.0, .018), (r * 1.0, -.018), (r * .90, -.030), (r * .80, -.020)], 64, 0, False)), plate); S.put('金_牌圈', join([(m[0] + [r * 1.0 * math.cos(q), r * 1.0 * math.sin(q), 0], m[1], m[2]) for q in np.arange(72) * 2 * math.pi / 72 for m in [solid(k.lathe([(0, -.016), (.013, 0), (0, .016)], 6))]]), plate)
    q = np.linspace(0, 2 * np.pi, 65)[:-1]; V = np.vstack([[0, 0, .014], np.c_[r * .90 * np.cos(q), r * .90 * np.sin(q), 0 * q + .014]]); i = np.arange(64); S.put('牌_圆', (V, np.c_[0 * i, i + 1, (i + 1) % 64 + 1], tone(V)), plate); W = V * [1, 1, -1]; S.put('金_牌圈', (W, np.c_[0 * i, (i + 1) % 64 + 1, i + 1], tone(W)), plate)
    w, h, z1 = .36, .155, zc - r - .075; S.put('铁_牌链', join(chain((x, yc - .26, zc - r * .78), (x, yc - .26, z1), .05, .006) + chain((x, yc + .26, zc - r * .78), (x, yc + .26, z1), .05, .006)), xf); P = lambda V: xf(V + [x, yc, z1 - h]); S.put('金_牌框', join([bar((0, -w, q), (0, w, q), .046, .034) for q in (-h, h)] + [bar((0, q, -h - .016), (0, q, h + .016), .046, .034, (0, 1, 0)) for q in (-w, w)]), P); S.put('牌_牌面', solid(block((-.014, -w + .01, -h + .01), (.014, w - .01, h - .01), .004)), P)
    for i, c in enumerate('杂货'): V, F = b.glyph(c, .25); S.put('字_字', (V, F, tone(V)), lambda V, i=i: P(np.c_[-.014 + V[:, 1], .165 - .33 * i - V[:, 0], V[:, 2]]))


# ---------- 远处的塔：同一只香炉，长到七八十米高 ----------
def tower(x=36.4, y=168.0):
    X = at(x, y, 0, 14); put = lambda n, L, r, z: S.put(n, join(L), lambda V: X(V * r + [0, 0, z])); r = 8.0; put('塔_身', [solid(k.lathe([(1.10, 0), (1.06, .5), (.96, .7), (.92, 3.4), (1.02, 3.6), (1.02, 3.75), (.90, 3.8)], 8, math.pi / 8))] + ribs([(1.12, 0), (1.0, .8), (.96, 2.0), (.95, 3.5)], .07), r, 0)
    for i in range(8):          # 下半截每面一扇高窄的盲拱
        p, q = corner(i, .93), corner(i + 1, .93); c = (p + q) / 2; put('塔_身', arch(c + (p - c) * .55, c + (q - c) * .55, .9, 3.3, .035, .05), r, 0); S.put('屋里_塔窗', face(np.array([[[*(c + (p - c) * .50) * 1.002, .95], [*(c + (q - c) * .50) * 1.002, .95]], [[*(c + (p - c) * .50) * 1.002, 2.75], [*(c + (q - c) * .50) * 1.002, 2.75]]]), (*unit(c), 0), .5), lambda V: X(V * r))
    put('塔_身', drum(1.0, .0, 1.55, 2.55, .050) + [solid(k.lathe([(.80, -.05), (.80, 1.6)], 8, math.pi / 8))], 8.2, 30.6); put('塔_身', drum(1.0, .0, 1.25, 2.10, .050) + [solid(k.lathe([(.80, -.05), (.80, 1.3), (.95, 1.34)], 8, math.pi / 8))] + [solid(k.lathe([(1.36, -.55), (1.18, -.28), (1.02, .0)], 8, math.pi / 8))], 6.1, 47.4)
    D = np.c_[DOME[:, 0], (DOME[:, 1] - 2.1) * 1.25]; put('塔_身', ribs(D, .05, buds=4) + [solid(k.lathe(D * [.97, 1], 8, math.pi / 8))] + finial(1.54, 3.3, .075), 6.1, 55.2)
    for f, z in ((8.2, 30.6), (6.1, 47.4)):
        for i in range(8): p, q = corner(i, .81), corner(i + 1, .81); c = (p + q) / 2; S.put('屋里_塔窗', face(np.array([[[*(c + (p - c) * .8), .05], [*(c + (q - c) * .8), .05]], [[*(c + (p - c) * .8), 1.0], [*(c + (q - c) * .8), 1.0]]]), (*unit(c), 0), .5), lambda V, f=f, z=z: X(V * f + [0, 0, z]))


# ---------- 地：一块咬一块的大石头 ----------
def stones(x0, x1, y0, y1, seed, cell=.66, gap=.030, thick=.12):
    from scipy.spatial import Voronoi
    g = k.rng(seed); n, m = int((x1 - x0) / cell) + 4, int((y1 - y0) / (cell * .9)) + 4; j, i = np.mgrid[0:m, 0:n]; P = np.stack([x0 + (i - 1.5 + .5 * (j % 2)) * cell, y0 + (j - 1.5) * cell * .9], -1).reshape(-1, 2) + g.uniform(-.27, .27, (n * m, 2)) * cell; v = Voronoi(P); L = []
    for p, r in zip(P, v.point_region):
        q = v.regions[r]
        if not q or -1 in q or not (x0 < p[0] < x1 and y0 < p[1] < y1): continue
        Q = v.vertices[q]; c = Q.mean(0); Q = Q[np.argsort(np.arctan2(*(Q - c).T[::-1]))]; E = [np.linspace(a, d, max(int(np.linalg.norm(d - a) / .10), 1) + 1)[:-1] for a, d in zip(Q, np.roll(Q, -1, 0))]; B = np.vstack(E); u = B - c; far = np.linalg.norm(u, axis=1, keepdims=True); d = u / far; ap = np.median(far); B = B - d * (gap / 2 + g.uniform(0, .010, (len(B), 1))); e = len(B); tilt = g.normal(0, .016, 2); up = g.normal(0, .007); rise = lambda X, z: np.c_[X, z + up + (X - c) @ tilt]
        rings = [rise(B, 0 * B[:, 0] - thick), rise(B, -.024 + g.normal(0, .003, e)), rise(B - d * .016, -.006 + 0 * B[:, 0]), rise(B - d * .055, .001 + g.normal(0, .0014, e)), rise(c + (B - c) * .5, .007 + g.normal(0, .002, e))]; V = np.vstack(rings + [rise(c[None], A(.009))]); a = np.arange(e); q = (a + 1) % e; F = np.vstack([np.vstack([np.c_[a, q, q + e], np.c_[a, q + e, a + e]]) + h * e for h in range(4)] + [np.c_[a + 4 * e, q + 4 * e, 0 * a + 5 * e]]); L.append((V, F, tone(V, 1 + g.normal(0, .12))))
    return join(L)


def ground():
    V, F, C = stones(-2.9, 8.2, .35, 30.0, 31); V[:, 2] += b.dip(V[:, 0], V[:, 1]); S.put('路_石', (V, F, C)); S.put('土_地', face(np.stack([[[x_, y_, -.05] for x_ in (-9, 0, 9, 60)] for y_ in (-1, 2, 5, 10, 20, 45, 170)]), (0, 0, 1), .8))
    for j, (a, c, w, l, d) in enumerate(b.POOLS): t = np.linspace(0, 2 * np.pi, 33)[:-1]; z = -.014 + j * .0006; r = 1.45 + .10 * np.sin(3 * t + a) + .07 * np.sin(5 * t + c); V = np.vstack([[a, c, z], np.c_[a + w * r * np.cos(t), c + l * r * np.sin(t), 0 * t + z]]); i = np.arange(32); S.put('水_积水', (V, np.c_[0 * i, i + 1, (i + 1) % 32 + 1], tone(V)))


if __name__ == '__main__':
    b.lamp, b.sign, b.tower, b.ground = lamp, sign, tower, ground; b.store(b.build(), 灯=LAMP)
