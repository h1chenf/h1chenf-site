"""残亭那一间：大小、檐多高、哪儿能踩，全照新工程里那间灰模房（taper/rooms/crane/crane_room.gd），只把一块块黑板子换成真的亭子、石板、断墙和崖。
坐标：X 往右，Y 往画里头，Z 朝上，米；人在 Y=0 这个面上打。名字是“料_东西”。
用法：import room; P = room.parts()"""
import math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); U = os.path.join(HERE, '..', 'underground'); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'street'), os.path.join(U, 'style'), U]
import kit as k, house as h
from house import A, bar, disc, face, flags, join, loft, rect, rubble, slab, solid, tone
from kit import block, fbm, ss, unit
S = h.Set(); g = k.rng(31)
EAVE, FRONT, BACK, LEFT, RIGHT = 3.70, -1.50, 9.0, -9.0, 9.0          # 檐口离地多高、檐伸到镜头这边多少、后排柱子、左右两面崖
XC, WL, WR, DEEP, TOP = .60, 5.75, 4.95, 5.2, 6.62          # 顶尖在哪、往左往右各多宽、多深、多高


# ---------- 顶：四面坡的亭子，朝镜头这一坡看得见；右边塌了一片 ----------
hip = lambda x: np.clip(1 - np.abs(x - XC) / np.where(x < XC, WL, WR), 0, 1)
def lip(x): return EAVE + .13 + .92 * np.clip((-x - 3.35) / 1.85, 0, 1) ** 1.8 + .55 * np.clip((x - 3.9) / 1.7, 0, 1) ** 1.8          # 檐口多高：中间平，两头挑起来
def crest(x): q = hip(x); return np.where(x < XC, lip(np.float64(XC - WL)), lip(np.float64(XC + WR))) * (1 - q ** 1.10) + TOP * q ** 1.10          # 斜脊多高
def slope(x, s, back=False):          # x 那一垄上，从檐口往上走了几成
    z = lip(x) + (crest(x) - lip(x)) * (.64 * s + .36 * s * s); y = DEEP * hip(x) * s; return (FRONT + 2 * DEEP - y if back else FRONT + y), z
def gone(x, a):          # 塌掉的地方：右边一大片，靠左一小处，最右头的角
    n = .55 * fbm(np.stack([x * .9, a * .9, 0 * x], -1), 5, 3); big = ((x - 3.05) / 1.35) ** 2 + ((a - 2.30) / 1.35) ** 2 + n; small = ((x + 2.05) / .42) ** 2 + ((a - 1.75) / .50) ** 2 + n; end = (5.0 - x) / .55 + .35 * a + 1.2 * n; return (big < 1) | (small < 1) | (end < 1)


def roof(rib=.285, course=.40):
    nr = round((WL + WR) / rib); x0 = XC - WL; rb = (WL + WR) / nr; cols = np.r_[np.ravel(np.arange(nr)[:, None] + np.array([0, .20, .32, .5, .68, .80])), nr] * rb; up, off, rid = h._tiles(cols, rb); X = x0 + cols; mid = x0 + (np.minimum(rid, nr - 1) + .5) * rb; L = np.hypot(DEEP * hip(mid), crest(mid) - lip(mid)); J = g.normal(0, .010, (30, nr + 1)); tn = 1 + g.normal(0, .17, (30, nr + 1)); T = []
    for j in range(int(L.max() / course) + 1):
        a, b = j * course, (j + 1) * course; keep = (~gone(mid, 0 * mid + a + course / 2)) & (a < L - .05); slip = np.where(g.random(nr + 1)[rid] < .06, -g.uniform(.04, .15), 0) * (j > 0); rows, sh = [], []
        for t, q in ((b, 0.0), ((a + b) / 2, .55), (a + .004, 1.0)): s = np.clip((t + slip) / np.maximum(L, .3), 0, 1); y, z = slope(X, s); H = q * .052 + J[j, rid] + up * .080; rows.append(np.stack([X, y - H * .45, z + H * .89], -1)); sh.append(tn[j, rid] * (.62 + .5 * q) * (.72 + .28 * np.where(up > 0, 1, .4 + .6 * off)))
        s = np.clip((a + slip) / np.maximum(L, .3), 0, 1); y, z = slope(X, s); low = (.050 + .080 * np.clip(1 - off / .42, 0, 1) if j == 0 else .05 + 0 * off); rows.append(np.stack([X, y - .035, z + .012 + up * .072 - low], -1)); sh.append(np.full(len(X), .55))
        V, F, C = face(np.stack(rows), (0, -.5, .9), np.stack(sh)); n = len(X); c = F.min(1) % n; F = F[keep[c] & (rid[c] == rid[np.minimum(c + 1, n - 1)]) | (keep[c] & keep[np.minimum(c + 1, n - 1)])]; T.append((V, F, C))
    S.put('瓦_前坡', join(T)); xs = np.linspace(x0, XC + WR, 60); W = np.stack([np.stack([xs, *slope(xs, s, True)], -1) for s in np.linspace(0, 1, 14)]); V, F, C = face(W, (0, .5, .9), .8); m = V[F].mean(1); F = F[~((m[:, 0] > 1.35) & (m[:, 0] < 4.7) & (m[:, 1] > 3.9))]; S.put('瓦_后坡', join([(V, F, C), (V - [0, 0, .05], F[:, ::-1], C)]))
    R = []          # 椽子：一根根从斜脊搭到檐口，塌了的地方断的断、掉的掉
    for x in np.arange(x0 + .25, XC + WR - .1, .34):
        q = np.array([-.045, .33, .66, 1.0]); L_ = float(np.hypot(DEEP * hip(x), crest(x) - lip(x))); cut = 0.0; r = g.random()
        if gone(np.float64(x), np.float64(L_ * .5)): cut = g.uniform(.0, .75) if r < .45 else 0.0
        if x > 4.55: cut = g.uniform(.25, .9)
        q = cut + (q - cut) * (q > cut) if cut else q; q = np.unique(np.round(q, 3)); y, z = slope(np.full(len(q), x), q)
        if len(q) > 1: R.append(loft(np.c_[np.full(len(q), x + g.normal(0, .012)), y, z - .125], slab(.066, .095), (0, 0, 1), 1.0, .9 + .2 * g.random()))
    for x in np.arange(x0 + .4, XC + WR - .2, .42): q = np.array([0, .5, 1.0]); y, z = slope(np.full(3, x), q, True); R.append(loft(np.c_[np.full(3, x), y, z - .13], slab(.066, .09), (0, 0, 1)))
    S.put('木_椽', join(R)); P = []
    for s, bk in ((.36, False), (.70, False), (.36, True), (.70, True)):          # 檩条
        a = np.linspace(XC - WL * (1 - s) * .98, XC + WR * (1 - s) * .98, 7); y, z = slope(a, np.clip(s / np.maximum(hip(a), .05) * 1.0, 0, 1) if False else np.full(7, s), bk); P.append(loft(np.c_[a, np.full(7, y.max() if not bk else y.min()), np.interp(a, a, np.full(7, float(slope(np.float64(XC), s, bk)[1]) - .20))], disc(.065, 7), (0, 0, 1)))
    S.put('木_檩', join(P)); a = np.linspace(x0 + .35, 4.3, 24); y, z = slope(a, 0 * a); S.put('木_檐板', loft(np.c_[a, y + .03, z - .135], slab(.03, .085), (0, 0, 1)))
    a = np.linspace(XC, x0, 12); y, z = slope(a, np.ones(12)); e = np.linspace(.15, 1, 6); tip = np.c_[x0 - .42 * e, y[-1] - .28 * e, z[-1] + .10 * e + .34 * e ** 2]; Q = np.vstack([np.c_[a, y, z + .10], tip]); size = np.r_[np.ones(12), 1 - .82 * e]; S.put('脊_左', join([loft(Q, rect(.17, .27, .03), (0, 0, 1), size, 1.05), loft(Q + np.c_[0 * size, 0 * size, .15 * size], rect(.23, .05, .01), (0, 0, 1), size, 1.15)]))
    a = np.linspace(XC, 2.05, 5); y, z = slope(a, np.ones(5)); S.put('脊_右', loft(np.c_[a, y, z + .10], rect(.17, .27, .03), (0, 0, 1), 1.0, 1.0)); a = np.linspace(3.5, 5.0, 5); y, z = slope(a, np.ones(5)); S.put('木_斜梁', loft(np.c_[np.linspace(2.0, 5.35, 9), *(lambda y, z: (y, z - .10))(*slope(np.linspace(2.0, 5.35, 9), np.ones(9)))], rect(.13, .19, .02), (0, 0, 1)))
    S.put('脊_顶', solid(k.lathe([(.30, -.16), (.33, -.02), (.20, .06), (.15, .12), (.26, .26), (.27, .36), (.15, .50), (.08, .56), (.12, .64), (.10, .72), (.02, .86)], 12)), lambda V: V @ np.array([[1, 0, .10], [0, 1, 0], [-.10, 0, 1]]) + [XC, FRONT + DEEP, TOP + .10])
    H = []          # 檐口底下挂着的：断椽、掉下来一头的板。中间那段留空，那儿是鹤倒挂的地方
    for x in (-4.55, -4.15, -3.72, -3.30, -2.62, 2.28, 2.75, 3.12, 3.62, 4.05, 4.48, 4.82): y, z = slope(np.float64(x), np.float64(0.0)); q = math.radians(g.uniform(-24, 24)); l = g.uniform(.16, .52); y0 = g.uniform(-.1, .5); H.append(bar((x, y + y0, z - .10), (x + l * math.sin(q), y + y0 + g.uniform(-.1, .1), z - .10 - l * math.cos(q)), g.uniform(.045, .10), .03, (0, 1, 0), 0))
    for x, z, l, q in ((4.35, 4.05, 1.25, 74), (4.95, 4.25, .95, 58), (-4.0, 3.82, 1.05, 84)): c, s = math.cos(math.radians(q)), math.sin(math.radians(q)); H.append(bar((x - l * s / 2, FRONT + .2, z + l * c / 2), (x + l * s / 2, FRONT + .1, z - l * c / 2), .11, .035, (0, 1, 0), 0))
    S.put('木_断茬', join(H))


# ---------- 后排的柱、枋、挂落 ----------
def frame():
    X = (-4.1, -.4, 3.3)
    for i, x in enumerate(X): S.put('朱_柱', h.post(x, BACK, .18, 3.92, .135, 12, g)); S.put('石_础', solid(k.lathe([(.20, 0), (.25, .05), (.25, .12), (.19, .19), (.16, .20)], 14)), lambda V, x=x: V + [x, BACK, 0])
    S.put('青_枋', bar((-4.75, BACK, 3.52), (3.95, BACK, 3.52), .13, .30, (0, 0, 1), .02)); S.put('青_枋', bar((-4.55, BACK, 3.12), (3.35, BACK, 3.12), .08, .13, (0, 0, 1), .012))
    B = []; bay = lambda a, b, z0, z1, n, miss: [B.append(bar((x, BACK, z0), (x, BACK, z1), .026, .03, (0, 1, 0), 0)) for x in np.linspace(a, b, n) if g.random() > miss]
    for a, b, miss in ((-3.95, -.55, .12), (-.25, 3.15, .22)):          # 两道枋之间的棂子；底下一溜挂落，断了几处
        bay(a, b, 3.17, 3.38, 23, miss); n = 12; w = (b - a) / n
        for j in range(n):
            x = a + j * w; d = (.42, .20, .34, .14, .14, .14, .14, .14, .14, .34, .20, .42)[j]
            if g.random() < .25 and 2 < j < 10: continue
            B += [bar((x, BACK, 3.06), (x, BACK, 3.06 - d), .028, .03, (0, 1, 0), 0), bar((x, BACK, 3.06 - d), (x + w, BACK, 3.06 - d), .028, .03, (0, 0, 1), 0), bar((x + w, BACK, 3.06), (x + w, BACK, 3.06 - d), .028, .03, (0, 1, 0), 0)] + ([bar((x, BACK, 3.06 - d * .5), (x + w, BACK, 3.06 - d * .5), .024, .03, (0, 0, 1), 0)] if d > .3 else [])
    S.put('朱_挂落', join(B)); S.put('木_板', join([bar((1.02, BACK - .35, .05), (2.10, BACK - .1, .09), .30, .05), bar((-3.75, BACK - .5, .04), (-2.95, BACK - .2, .06), .10, .07)]))          # 坐凳栏杆早塌了，只剩地上两块板


# ---------- 地：人踩的这一层，顶面正好在 0；前沿一条棱 ----------
def ground():
    S.put('石_板', flags(-11.5, 11.5, FRONT - .10, BACK + .55, 41, size=(.70, 1.15), long=(.9, 2.1), gap=.022, thick=.16, rough=.004)); S.put('石_沿', solid(block((-13, BACK + .55, -.1), (13, BACK + .95, .13), .03), .9)); B = rubble(25, 1.45, g, .4, .46); S.put('石_台', B, lambda V: V + [-12.5, FRONT - .02, -1.60])
    x, z = np.meshgrid(np.linspace(-13, 13, 150), np.linspace(-4.6, -1.5, 26)); import cliff; S.put('崖_底', face(np.stack([x, FRONT - .15 - .75 * np.clip((-1.5 - z) / 2, 0, 1) - .8 * cliff.crust(x, z, .95, 3), z], -1), (0, -1, 0), 1.0)); x, y = np.meshgrid(np.linspace(-26, 26, 80), np.linspace(BACK + .9, 30, 40)); S.put('土_后', face(np.stack([x, y, .05 + .16 * fbm(np.stack([x * .4, y * .4, 0 * x], -1), 8, 3) - .02 * (y - 10)], -1), (0, 0, 1), .8))
    for i in range(9): r = g.uniform(.09, .30); S.put('石_碎', solid(k.crag(60 + i, (r, r * .8, r * .7), 60), .95), lambda V, r=r, x=(4.2, 4.75, 5.2, 5.9, 6.6, -6.1, -7.2, -7.9, 7.6)[i], y=(7.7, 8.2, 7.0, 7.9, 6.6, 7.4, 5.6, 7.0, 5.2)[i]: V + [x, y, r * .18])


# ---------- 右头塌下来的石墙，两边的崖 ----------
def ruin():
    """一段垒起来的石墙，从右往左塌下来：顶上的石头掉了，剩下的歪着，掉的散在墙脚。"""
    from light import pieces
    V, F, C = rubble(8.4, 3.3, g, .6, .36); k, q = pieces(V, F); c = np.stack([np.bincount(q, V[:, i], k) / np.bincount(q, minlength=k) for i in range(3)], 1); top = np.interp(c[:, 0], (0, .5, 1.1, 1.7, 2.3, 3.0, 3.7, 4.6, 8.4), (.30, .75, 1.35, 1.20, 2.15, 2.45, 1.95, 2.90, 3.20)) + g.normal(0, .10, k); keep = c[:, 2] < top; lo, hi = (np.stack([f(V[q == i], 0) for i in range(k)]) for f in (np.min, np.max))
    for i in np.argsort(lo[:, 2]): under = keep & (np.abs(hi[:, 2] - lo[i, 2]) < .05); keep[i] &= lo[i, 2] < .1 or np.clip(np.minimum(hi[under, 0], hi[i, 0]) - np.maximum(lo[under, 0], lo[i, 0]), 0, None).sum() > .6 * (hi[i, 0] - lo[i, 0])          # 底下空了的跟着掉
    loose = keep & (c[:, 2] > top - .42)
    for i in np.flatnonzero(loose): m = q == i; a = math.radians(g.normal(0, 6)); d = V[m] - c[i]; V[m] = c[i] + np.c_[d[:, 0] * math.cos(a) - d[:, 2] * math.sin(a), d[:, 1], d[:, 0] * math.sin(a) + d[:, 2] * math.cos(a)] + [g.normal(0, .02), g.normal(0, .05), 0]
    S.put('石_断墙', (V, F[keep[q[F[:, 0]]]], C), lambda V: V + [5.05, BACK, 0])
    for i in range(15): r = g.uniform(.12, .34); x = 4.7 + 5.0 * g.random() ** 1.3; m = solid(block((-r, -r * .7, -r * .55), (r, r * .7, r * .55), .04), .95); t = k_turn(g.normal(0, .5), g.normal(0, .35)); S.put('石_断墙', m, lambda V, r=r, x=x, t=t, y=BACK - g.uniform(.2, 1.3): V @ t.T + [x, y, r * .45])
def k_turn(a, b): return np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]]) @ np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
def sides():
    ruin()
    import cliff
    for side, seed in ((-1, 71), (1, 85)):
        K = A((9.9, -6), (9.55, -3), (9.25, -.5), (9.12, 2), (9.18, 4.5), (9.45, 6.4), (10.3, 7.9), (12.4, 9.4), (17, 11), (26, 13)); Q = k.spline(K, 12); Q, s = k.even(Q, .24); z = np.linspace(-4.6, 9.8, 62); T = unit(np.gradient(Q, axis=0)); N = np.c_[-T[:, 1], T[:, 0]]; Sg, Z = np.meshgrid(s, z); D = .62 * cliff.crust(Sg, Z, 1.55, seed) + .16 * cliff.crust(Sg, Z, .55, seed + 9); D = D - np.where(Z < 3, np.maximum(D, 0) * ss(3, 1.5, Z), 0); lean = .055 * np.clip(Z - 2, 0, None) ** 1.35; X = Q[None, :, 0] + N[None, :, 0] * D - lean; Y = Q[None, :, 1] + N[None, :, 1] * D; S.put('崖_左' if side < 0 else '崖_右', face(np.stack([side * X, Y, Z], -1), (-side, -.4, 0), 1 + .22 * fbm(np.stack([Sg * .5, Z * .5, 0 * Z + seed], -1), seed, 3)))
    (pv, pf, pc), wood = h.lantern(g, .175, .42, .30); at = A(-4.62, FRONT + .15, 4.13); S.put('纸_灯笼', (pv, pf, pc), lambda V: V + at); S.put('木_灯笼', wood, lambda V: V + at)          # 没点的灯


def parts():
    if not S.D: roof(); frame(); ground(); sides()
    return S.parts()


def bodies():
    """人和鹤：游戏里那一格摆好的样子。每个点多带一份没摆姿势时的位置，笔触长在身上靠它。返回 (零件, 原位)。"""
    import cam
    b = open(f'{cam.WORK}/out/{cam.TICK}.bin', 'rb').read(); P, R = {}, {}
    for q in cam.SHOT['parts']:
        n, m, o = q['verts'], q['tris'], q['from']; f = lambda i: cam.turn(np.frombuffer(b, np.float32, n * 3, o + i * n * 12).reshape(-1, 3).astype(float)); V, N, T0 = f(0), f(1), f(2); F = np.frombuffer(b, np.int32, m * 3, o + 3 * n * 12).reshape(-1, 3).astype(np.int64); a = '鹤_身' if q['who'] == '鹤' else '人_' + q['mat']
        if a in P: V0, F0, C0 = P[a]; F = np.vstack([F0, F + len(V0)]); V = np.vstack([V0, V]); T0 = np.vstack([R[a], T0])
        P[a] = (V, F, tone(V)); R[a] = T0
    return P, R


if __name__ == '__main__': P = parts(); print(len(P), '样', sum(len(q[1]) for q in P.values()), '面'); [print(f'{n} {len(q[1])}', end='  ') for n, q in P.items()]
