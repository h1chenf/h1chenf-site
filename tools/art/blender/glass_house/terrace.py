"""台地（绕厅一圈的高台：脚下三级宽台阶、一溜尖拱龛、檐口、镂花矮墙、焰形顶花）和左边的阶梯。
阶梯：底下七级朝镜头平着铺开，一级套一级，圆角绕到右边；上头十二级往左转着上到台地。外侧一道跟着台阶升的镂花扶手墙。"""
import math, numpy as np
import plan as p, kit as k, carve
from house import rolls
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, sweep, tube, lathe, box, rect, circle, flame, plate, rim, resample
Path = p.terrace(); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Path, axis=0), axis=1))]
pos = lambda s: np.stack([np.interp(s, S, Path[:, i]) for i in (0, 1)], -1)
NRISE = 19; RISE = p.ZT / NRISE                # 阶梯一共几级、每级多高
LOW, TREAD = 7, .36                            # 平着铺开的有几级，每级多深
O0 = A(p.EL, 8.2)                              # 转弯那一段的圆心
OA, OB = 4.1, 3.8                              # 外沿的半径（X、Y）
IA, IB = .62, .45                              # 里沿的半径


def bend(m, f):
    """把一块网格按 f 弯过去（非线性，M.put 不能用）。"""
    V, Q, T, C = m.arrays(); g = M(); W = f(V)
    if len(Q): g.add(W, Q, C)
    if len(T): g.add(W, T, C)
    return g


# ---------- 台地 ----------
def stations():
    """矮墙的分段：[(起, 止)]，沿边的长度。跳过阶梯开口。"""
    y = [np.interp(v, Path[:40, 1], S[:40]) for v in p.STAIR]; a = np.linspace(0, y[0], 4); n = 44; b = np.linspace(y[1], S[-1], n + 1); return list(zip(a[:-1], a[1:])), list(zip(b[:-1], b[1:]))


ML = 2.0                                       # 一格多长（按实际长度伸缩）


def niche():
    """台地的立面一格：一个尖拱龛，里头深三十公分，两边细柱，檐下一排小焰。局部坐标 (u, y, z)，-y 朝厅里。"""
    from house import lancet
    w, d = M(), M(); a = .70; L = lancet(0, a, .62, 1.62, 1.55, 12); zt = 2.86
    w.put(plate(A([-ML / 2, .48], [ML / 2, .48], [ML / 2, zt], [-ML / 2, zt]), [L], .10), k.move((0, .05, 0))); P = np.c_[L[:, 0], np.full(len(L), 0.), L[:, 1]]
    w.put(sweep(P, rolls([(.05, 0, .05), (.15, .05, .055)]), up=(0, -1, 0)))
    for q in (-1, 1): w.put(tube([(q * .98, -.05, .5), (q * .98, -.05, 2.5)], .075, 8)); w.put(carve.cup(.075, .34, 6), k.move((q * .98, -.05, 2.50))); w.put(carve.foot(.075, .30, 10), k.move((q * .98, -.05, .48)))
    G = np.vstack([L, L[:1]]); E = np.stack([np.c_[G[:, 0], np.full(len(G), .10), G[:, 1]], np.c_[G[:, 0], np.full(len(G), .40), G[:, 1]]], 0); d.put(k.grid(E)); V, T = k.tri2d(L); d.add(np.c_[V[:, 0], np.full(len(V), .40), V[:, 1]], T); f = flame(.50, 1.02, 16, (0, .86)); d.put(rim(resample(f, .06), .030, .385, 6)); d.put(rim(resample(flame(.24, .50, 12, (0, .98)), .05), .018, .385, 5))
    f = flame(.62, 1.05, 12, (0, .98)); w.put(tube([(0, .08, .62), (0, .08, 1.62)], .045, 6)); r = 1.55
    from house import arc
    for q in (-1, 1): h = math.sqrt(2 * r * a / 2 - a * a / 4); w.put(sweep(np.c_[arc(0, r, q, 1.62, 1.62 + h, 8)[:, 0], np.full(8, .08), arc(0, r, q, 1.62, 1.62 + h, 8)[:, 1]], circle(.038, 6), up=(0, -1, 0)))
    return w, d


HEAD, TAIL = A(-16.45, 2.4), A(15.86, 2.4)                                            # 台地最前头的断面：两边各往外拐，到玻璃墙角底下的圆墩收住


def drum(r, h=3.41, n=12, z0=-.42):
    """圆墩：圆身外头贴一圈细柱，细柱之间刻一朵长焰，头脚各几道箍。阶梯绕着它转；台地最前头也在它这里收住，玻璃墙角站在它上头。原点在地面正中。"""
    m = M(); m.put(lathe([(r + .10, z0), (r + .10, .56), (r + .06, .62), (r + .07, .67), (r + .02, .72), (r - .04, .76), (r - .04, h - .50), (r + .02, h - .44), (r + .02, h - .39), (r + .07, h - .33), (r + .11, h - .23), (r + .13, h - .21), (r + .13, h - .04), (r + .10, h), (0, h)], 56)); f = resample(flame(.17 * r, h - 1.75, 18, (0, .98)), .05)
    for i in range(n):
        a = math.tau * i / n; c, q = r * math.cos(a), r * math.sin(a); m.put(tube(A([c, q, .74], [c, q, h - .46]), .048, 8)); m.put(carve.foot(.048, .20, 10), k.move((c, q, .72))); m.put(carve.cup(.048, .22, 6), k.move((c, q, h - .68)))
        m.put(rim(f, .017, -(r - .045), 6), k.move((0, 0, 0), 1, a + math.pi / n))
    return m


def ring_step(t, z0, z1):
    """台地脚下的宽台阶到了圆墩跟前，跟着圆墩转过去。"""
    return lathe([(t - .02, z0), (t - .02, z1 - .04), (t, z1 - .03), (t, z1 - .008), (t - .01, z1), (0, z1)], 56)


def runs(m, a, b, sec, z=0.0, step=.33):
    """沿台地边走一条线脚：sec 是 [(离边多远（往厅里为正）, 高)]。走到最前头就跟着拐过去；露在外头的断口补平。"""
    n = max(2, int((b - a) / step) + 1); q = pos(np.linspace(a, b, n)); q = np.vstack([*([HEAD] if a < .01 else []), q, *([TAIL] if b > S[-1] - .01 else [])]); s = np.asarray(sec, float); s = s if np.sum(s[:, 0] * np.roll(s[:, 1], -1) - np.roll(s[:, 0], -1) * s[:, 1]) > 0 else s[::-1]
    g = sweep(np.c_[q, np.full(len(q), z)], s, up=(0, 0, 1), caps=False); m.put(g); V = g.arrays()[0]; k0 = len(s); U, T = k.tri2d(s); B = np.c_[s, np.ones(k0)]
    for ring, flip in ((V[:k0], False), (V[-k0:], True)):
        W = np.c_[U, np.ones(len(U))] @ np.linalg.lstsq(B, ring, rcond=None)[0]; f = T[:, ::-1] if flip else T; u, v, w = W[f[0]]; o = np.cross(v - u, w - u); d = V[k0:2 * k0].mean(0) - V[:k0].mean(0) if not flip else V[-2 * k0:-k0].mean(0) - V[-k0:].mean(0); m.add(W, f if o @ d < 0 else f[:, ::-1])


def panel():
    """矮墙一格的镂花板：一朵朵焰头尾相接。"""
    W = ML / 2 - .04; H = []; n = 5; w = 2 * W / n
    for i in range(n):
        u = -W + (i + .5) * w; H.append(flame(w * .52, .50, 12, (u, 3.60)))
        for q in (-1, 1): g = flame(w * .24, .26, 8, (0, 0)); H.append(g * [1, -1] + [u + q * w * .36, 4.19]); H.append(flame(w * .20, .20, 8, (u + q * w * .38, 3.58)))
    m = M(); m.put(plate(A([-ML / 2, 3.50], [ML / 2, 3.50], [ML / 2, 4.26], [-ML / 2, 4.26]), H, .10)); return m


def finial(s=1.0):
    """矮墙柱头上的顶花：座、六根弯骨围成一只笼，顶上一朵没点的焰。原点在底，高约 0.95 米。"""
    m = M(); m.put(lathe([(.17, 0), (.17, .05), (.09, .10), (.075, .17), (.15, .24), (.17, .27), (.17, .31), (.10, .35), (0, .36)], 12)); m.put(lathe([(.05, .34), (.045, .40), (.03, .52)], 8))
    for i in range(6): a = math.tau * i / 6; P = curve(A((.09, .33), (.20, .42), (.21, .52), (.10, .61)), 8); m.put(tube(np.c_[P[:, 0] * math.cos(a), P[:, 0] * math.sin(a), P[:, 1]], .022, 5, up=(math.sin(a), -math.cos(a), 0)))
    m.put(lathe([(.10, .58), (.19, .62), (.20, .66), (.12, .70), (.05, .72), (.085, .77), (.095, .83), (.065, .90), (.025, .98), (0, 1.05)], 12)); return M().put(m, k.move((0, 0, 0), s))


def newel(h=1.12, w=.46):
    """矮墙的柱：方身，四面嵌一朵焰，上头一块大帽。原点在脚下正中。"""
    m = M(); a = w / 2; m.put(box((-a - .06, -a - .06, 0), (a + .06, a + .06, .16), .02, 1)); m.put(box((-a, -a, .1), (a, a, h - .08), .02, 1)); m.put(box((-a - .05, -a - .05, h - .14), (a + .05, a + .05, h - .07), .02, 1)); m.put(box((-a - .11, -a - .11, h - .07), (a + .11, a + .11, h + .03), .03, 2))
    for i in range(4):
        f = flame(w * .44, h * .52, 12, (0, .28)); m.put(M().put(rim(resample(f, .06), .020, -a - .004, 6)).put(rim(A([-w * .36, .22], [w * .36, .22], [w * .36, h - .20], [-w * .36, h - .20]), .016, -a, 5)), k.move((0, 0, 0), 1, i * math.pi / 2))
    return m


# ---------- 阶梯 ----------
def outer(phi, d=0.0):
    """阶梯转弯段的外沿往外偏 d：phi 0 在右边（朝镜头那头），pi/2 接上台地。"""
    phi = np.asarray(phi, float); P = np.stack([OA * np.cos(phi), OB * np.sin(phi)], -1); n = unit(np.stack([OB * np.cos(phi), OA * np.sin(phi)], -1)); return O0 + P + n * np.asarray(d, float)[..., None]
def inner(phi): phi = np.asarray(phi, float); return O0 + np.stack([IA * np.cos(phi), IB * np.sin(phi)], -1)
def slope(phi): return (LOW + (NRISE - LOW) * np.asarray(phi, float) / (math.pi / 2)) * RISE       # 台阶尖的连线有多高


def slab(P, z0, z1, m, nose=.035):
    """一级台阶：底下缩进一点，上沿一道圆棱。P 逆时针。"""
    P = np.asarray(P, float); area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); P = P if area > 0 else P[::-1]; L = [(k.offset(P, -nose), z0), (k.offset(P, -nose), z1 - .062), (k.offset(P, -.008), z1 - .050), (P, z1 - .034), (P, z1 - .014), (k.offset(P, -.014), z1)]; n = len(P)
    V = np.vstack([np.c_[q, np.full(n, z)] for q, z in L]); i = np.arange(len(L) - 1)[:, None]; j = np.arange(n)[None]; j2 = (j + 1) % n; m.add(V, np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4)); q, T = k.tri2d(L[-1][0]); a, b, c = q[T[:, 0]], q[T[:, 1]], q[T[:, 2]]; s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); m.add(np.c_[q, np.full(len(q), z1)], np.where((s < 0)[:, None], T[:, ::-1], T))


def stair():
    st, wall, pan = M(), M(), M(); H = math.pi / 2; XW = p.EL - .1
    for i in range(LOW):                                                                                                    # 底下几级：一圈套一圈
        d = TREAD * (LOW - i); c = outer(0.0); a = np.linspace(-H, 0, 12); E = outer(np.linspace(0, H, 34), d); P = np.vstack([[[XW, O0[1] - d]], np.c_[c[0] + d * np.cos(a), c[1] + d * np.sin(a)], E[1:], [[XW, E[-1, 1]]]]); slab(P, i * RISE - .02, (i + 1) * RISE, st)
    n = NRISE - LOW - 1
    for i in range(n + 1):                                                                                                  # 上头转着上的几级
        a0, a1 = H * i / (n + 1), H * min(1, (i + 1) / (n + 1) + .02); a = np.linspace(a0, a1, 6); land = [[p.EL - .55, inner(H)[1]], [p.EL - .55, outer(H, -.05)[1]]] if i == n else np.zeros((0, 2)); P = np.vstack([inner(a), land, outer(a, -.05)[::-1]]); slab(P, .3, (LOW + i + 1) * RISE + (.006 if i == n else 0), st, .03)      # 最后一级往里多伸半米，压在台面上，高出几毫米：两个面不能正好一样高，会渲成黑的
    # 外侧的扶手墙：墙身、压顶、镂花板、扶手
    a = np.linspace(-.0, H, 50); top = slope(a) + .16; C = outer(a, .06)
    for off, sg in ((.17, 1), (-.17, -1)): B = outer(a, .06 + off); X = np.stack([np.c_[B, 0 * a + .3], np.c_[B, top]], 0 if sg > 0 else 0); wall.put(k.grid(X if sg < 0 else X[::-1]))
    rake = lambda z, off=0.0: np.c_[outer(a, .06 + off), slope(a) + z]
    for z, sec in ((.20, rect(.46, .12, .04, 2)), (.98, rect(.36, .13, .05, 2)), (.34, rect(.26, .10, .03, 1)), (.90, rect(.22, .07, .02, 1))): wall.put(sweep(rake(z), sec, up=(0, 0, 1)))
    Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; L = Ls[-1]; m = 12; w = (L - .30) / m; Hs = []
    for i in range(m):
        u = .15 + (i + .5) * w; Hs.append(flame(w * .54, .47, 12, (u, .42)))
        for q in (-1, 1): Hs.append(flame(w * .22, .22, 8, (0, 0)) * [1, -1] + [u + q * w * .37, .87]); Hs.append(flame(w * .20, .19, 8, (u + q * w * .39, .40)))
    O = resample(A([0, .36], [L, .36], [L, .92], [0, .92]), .12); g = plate(O, Hs, .10, area=.03)
    def f(V): s = np.interp(V[:, 0], Ls, a); return np.c_[outer(s, .06 - V[:, 1]), slope(s) + V[:, 2]]
    pan.put(bend(g, lambda V: f(V))); return st, wall, pan


def parts():
    P = {}; a, b = stations(); segs = a + b; F = [p.frame(pos(x), pos(y), ML) for x, y in segs]; back = [f for f, (x, y) in zip(F, segs)]
    split = lambda x0, x1, n: [p.frame(A(a, 2.4), A(b, 2.4), ML) for a, b in zip(np.linspace(x0, x1, n + 1)[:-1], np.linspace(x0, x1, n + 1)[1:])]                                                # 台地最前头的断面，也做成一样的龛和矮墙
    w, d = niche(); P['台地_龛'] = Part('台地', [(w, '白石'), (d, '龛底')], back + split(-15.79, p.EL, 2) + split(p.ER, 15.20, 1)); P['台地_矮墙板'] = Part('台地', [(panel(), '白铁')], F + split(-16.35, p.EL, 2) + split(p.ER, 15.78, 2))
    c = outer(0.0, .06); z = LOW * RISE; plinth = M().put(lathe([(.52, 0), (.52, z - .13), (.49, z - .10), (.49, z - .05), (.45, z), (.45, z + .012), (0, z + .012)], 8, math.pi / 8), k.move((c[0], c[1] - .30, 0)))          # 扶手起头那根柱子的墩：从地面一直顶到柱脚，柱子不悬在台阶外头
    P['台地_圆墩'] = Part('台地', [(drum(.70), '白石')], [here(*q) for q in (HEAD, TAIL)])
    m = M(); s0, s1 = a[0][0], S[-1]; y1 = b[0][0]
    for i in range(3): t = .46 * (3 - i); z0 = i * .16 - (.02 if i else .42); [m.put(ring_step(t, z0, (i + 1) * .16 - .003), k.move((*q, 0))) for q in (HEAD, TAIL)]; runs(m, s0, s1, [(-.1, z0), (t - .02, z0), (t - .02, (i + 1) * .16 - .04), (t, (i + 1) * .16 - .03), (t, (i + 1) * .16 - .008), (t - .01, (i + 1) * .16), (-.1, (i + 1) * .16)])
    runs(m, s0, s1, [(-.1, .47), (.14, .47), (.14, .60), (.09, .66), (.07, .72), (.02, .76), (-.1, .76)])
    runs(m, s0, s1, [(-.1, 2.80), (.04, 2.80), (.07, 2.88), (.07, 2.93), (.16, 3.02), (.22, 3.12), (.22, 3.18), (.31, 3.22), (.34, 3.28), (.34, 3.37), (.31, 3.40), (-.5, 3.40)])
    for x0, x1 in ((a[0][0], a[-1][1]), (b[0][0], b[-1][1])): runs(m, x0, x1, [(-.13, 3.39), (.13, 3.39), (.13, 3.47), (.07, 3.52), (-.07, 3.52), (-.13, 3.47)]); runs(m, x0, x1, [(-.09, 4.22), (.09, 4.22), (.17, 4.29), (.17, 4.36), (.11, 4.42), (-.11, 4.42), (-.17, 4.36), (-.17, 4.29)])
    for q, x in ((-1, p.EL), (1, p.ER)): m.put(box((x - .10 if q > 0 else x - .42, 2.30, .40), (x + .42 if q > 0 else x + .10, 2.82, 2.92), .03, 1))                       # 角上一根方柱，两面的龛在这里收头
    P['台地_线脚'] = Part('台地', [(m, '白石')])
    q = [x for x, _ in a] + [a[-1][1]] + [x for x, _ in b][::2] + [b[-1][1]]; at = []
    for s in q: t = unit(pos(min(S[-1], s + .2)) - pos(max(0, s - .2))); at.append(here(*pos(s), p.ZT, math.atan2(t[1], t[0])))
    at += [here(x, 2.4, p.ZT) for x in (-14.50, 14.34)]; P['台地_矮墙柱'] = Part('台地', [(newel(), '白石')], at); fin = [T @ here(0, 0, 1.15) for T in at]
    st, wall, pan = stair(); P['阶梯_台阶'] = Part('台地', [(st, '台阶')]); P['阶梯_扶手墙'] = Part('台地', [(wall.put(plinth), '白石')]); P['阶梯_镂花板'] = Part('台地', [(pan, '白铁')])
    foot = here(c[0], c[1] - .30, LOW * RISE, 0, (1.12, 1.12, 1.22)); P['阶梯_柱'] = Part('台地', [(newel(), '白石')], [foot]); fin.append(here(c[0], c[1] - .30, LOW * RISE + 1.15 * 1.22, 0, 1.12)); P['顶花'] = Part('台地', [(finial(), '白铁')], fin)
    P['阶梯_里墩'] = Part('台地', [(drum(.68, 3.42), '白石')], [here(p.EL, 8.06)])                                                          # 阶梯绕着它往上转，每一级的里头都插进它身子里
    # 台面
    out = [p.walls()[0][0] + A(-p.AISLE - .6, -1.6)] + [p.SIDE[-1][0] + A(-p.AISLE - .5, -1.0)] + [p.at(x, p.RG + .5)[:2] for x in p.PIER] + [p.SIDE[1][0] + A(p.AISLE + .5, -1.0), p.SIDE[1][1] + A(p.AISLE + .6, -1.6)]; edge = Path - 0.0; poly = np.vstack([edge, np.array(out)[::-1]]); V, T = k.tri2d(poly); u, v, w = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; s = (v[:, 0] - u[:, 0]) * (w[:, 1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (w[:, 0] - u[:, 0])
    P['台面'] = Part('台地', [(M().add(np.c_[V, np.full(len(V), p.ZT - .004)], np.where((s < 0)[:, None], T[:, ::-1], T)), '地砖')]); return P
