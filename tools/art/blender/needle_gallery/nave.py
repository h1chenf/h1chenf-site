"""石作：柱子、柱外的花格翼、两柱之间的花格屏（当中空出一朵烛焰）、拱顶、栏杆、楼板。
左边（+Y）做一份，右边镜像。返回 {名字: Part}，同一件摆几处就存几个位置。"""
import math

import numpy as np

import plan as p
import kit as k
import forms as f
import lace as l
from forms import Part, UP
from kit import M, A, rng, ss, box, tube, sweep, lathe, resample, unit
from plan import PIERS, HALF, BAY, SPRING, CROWN, PIER_IN, PIER_OUT, PIER_LONG, RAIL, RAIL_T, NEWEL, FIN, FIN_LOW, FIRST

DEEP = PIER_OUT - PIER_IN                       # 柱子横着多厚


def spot(x, side=1, y=0.0, z=0.0):
    """局部 (u 顺着廊, v 从廊里往外, z) → 世界。side：1 左边，-1 右边。"""
    T = np.eye(4)
    T[1, 1], T[:3, 3] = side, (x, side * y, z)
    return T


def pillars(first=0):
    """有柱子的地方：[(第几对, 哪边)]。图上左边最前头那根塌了。"""
    return [(i, s) for i in range(first, len(PIERS)) for s in (1, -1) if not (i == 0 and s == 1)]


# ---------- 柱 ----------
CORNER = [(.84, .16, .16), (.62, .07, .07), (.97, .34, .06), (.70, .20, .11)]        # 一个角上的一束小柱 (u, v, 粗)
TOP = SPRING - .50                              # 柱身到这里为止，再往上是柱头


def sec(e):
    """柱头、柱脚那一圈的轮廓。"""
    return f.rrect(2 * PIER_LONG - .12 + 2 * e, DEEP + .10 + 2 * e, .26 + e * .5) + [0, DEEP / 2]


def cap(z=SPRING):
    """柱头：两道细箍，当中收一收，不撑大盘子。"""
    return f.stackup([(-.04, z - .56), (.03, z - .54), (.055, z - .49), (.03, z - .44), (-.03, z - .42), (-.03, z - .20), (.04, z - .17), (.10, z - .13), (.12, z - .08), (.10, z - .03), (.04, z), (-.2, z)], sec)


def pier(seed=0, fine=1.0, first=False):
    """一根柱子：四角各一束小柱，每面当中又立一根，夹出两道凹槽；槽里是暗的，外头罩一条枝杈花格。返回 (石, 暗, 花格)。
    first：图上右前那一根，离镜头最近：朝镜头那面整面都是粗枝，枝上挂着针芒。"""
    g, d, h = M(), M(), M()
    for a in (1, -1):
        for b in (0, 1):
            if first and a < 0:                                                                  # 图上最右边：枝子后头是黑的，不露浅色的小柱
                continue
            g.put(f.bundle([(a * u, DEEP - v if b else v, r) for u, v, r in CORNER], 1.0, TOP, None, .05, .055 / fine))
        if not (first and a < 0):
            g.put(f.bundle([(a * .95, DEEP / 2, .085), (a * .88, DEEP / 2 - .09, .05), (a * .88, DEEP / 2 + .09, .05)], 1.0, TOP, None, .03, .045 / fine))
    for v in (1,) if first else (0, 1):
        g.put(f.bundle([(u, DEEP - q if v else q, r) for u, q, r in ((0, .05, .10), (-.09, .13, .05), (.09, .13, .05))], 1.0, TOP, None, .03, .045 / fine))
    d.put(box((-.95 if first else -.76, .24, .3), (.76, DEEP - .24, SPRING - .1), .02))
    g.put(f.base(sec if not first else lambda e: sec(e * .55 - .06), 0, 1.05))                     # 最前头那根的柱脚全埋在蜡里，收一圈免得露出来
    g.put(cap())
    c = dict(a=.17, b=.32, w=.032) if fine >= 1 else dict(a=.24, b=.46, w=.045)
    for i, (o, ex, ey) in enumerate([((.33, .10, 0), (1, 0, 0), (0, 1, 0)), ((-.33, .10, 0), (1, 0, 0), (0, 1, 0))] + [((e * .92, DEEP / 2 + q, 0), (0, 1, 0), (-e, 0, 0)) for e in (-1, 1) for q in (-.27, .27)]):
        if first and i in (2, 3):
            continue
        h.put(l.web(-.22, .22, 1.0, TOP, seed=seed * 9 + i, big=1.6, star=.05, n=8 if fine >= 1 else 5, back=False, **c), k.frame(o, ex, ey, UP))
    if first:
        h.put(l.web(0, 1.44, .9, 7.4, .33, .62, .052, None, 77, 1.55, 2.1, .42, n=16, fat=True), k.frame((-.98, -.02, 0), (0, 1, 0), (1, 0, 0), UP))
        h.put(l.web(.02, .70, .9, 7.4, .21, .40, .036, None, 78, 1.6, 1.9, .30, n=14, fat=True), k.move((0, .02, 0)))
        h.put(l.web(-1.04, -.56, .9, 7.4, .26, .50, .048, None, 79, 1.5, 2.0, .35, n=16, fat=True), k.move((0, -.04, 0)))
    return g, d, h


def buttress():
    """柱头往上、靠外的那一截，翼就长在它上头。"""
    g = M()
    g.put(f.bundle([(0, .95, .30), (-.34, .90, .12), (.34, .90, .12), (0, 1.32, .14)], SPRING - .1, 14.6, None, .06, .07))
    return g


# ---------- 翼 ----------
def fin(seed, w=FIN, low=FIN_LOW, top=14.2, cell=(.27, .50), bar=.042, near=True):
    """柱外的一片花格翼，正对镜头那面。局部：u 从柱边往外，z 竖。下沿、外沿都破了。"""
    e = l.torn(0, w, low, seed, .55, -.25)
    o = lambda z: w + .20 * k.noise1(np.asarray(z) * .8, seed + 3) + .12 * k.noise1(np.asarray(z) * 2.7, seed + 4) - 1.0 * ss(3.2, 0, np.asarray(z) - low)
    hem = l.torn(0, 1, RAIL + .25, seed + 8, .5)
    inside = lambda u, z: ((z > e(u)) & (u < o(z)) | (u < .30 + .16 * k.noise1(np.asarray(z) * 1.1, seed + 9)) & (z > hem(u))) & (z < top) & (u > -.05)         # 贴着柱子的一窄条一直拖到栏杆上
    g = l.web(0, w + .4, RAIL, top, *cell, bar, inside, seed, 2.0, 2.1, .06, n=10 if near else 5, back=near)
    if near:
        r = rng(seed)
        for q in r.uniform(low + 1.0, top - .5, 16):                                                     # 外沿上钩着的线头、小芽
            u = float(o(q)) - .05
            t = np.linspace(0, 1, 5)
            h = r.uniform(.14, .42)
            g.put(l.bar(np.c_[u + h * t, q + h * (.9 * t ** 2 - .5 * t) * r.choice([-1, 1])], bar * .8, taper=(1, .15)))
        x = np.linspace(.05, w * .8, 20)
        g.put(l.strands(np.c_[x, e(x) + .25], 18, 1.4, bar * .6, seed))
    return l.crumbs(g, 1, .35)


# ---------- 两柱之间的花格屏 ----------
def profile(n=28):
    """拱的侧影：离墙几成（0 墙边，1 正中）→ 升到几成高。所有的拱和拱顶都用这一条，交起来才是直的斜棱。"""
    t = np.linspace(0, 1, n)
    x = (1 - t) ** 3 + 3 * (1 - t) ** 2 * t + 3 * (1 - t) * t * t * .35
    z = 3 * (1 - t) ** 2 * t * .50 + 3 * (1 - t) * t * t * .74 + t ** 3
    return 1 - x, z


PD, PH = profile(60)
rise = lambda d: SPRING + (CROWN - SPRING) * np.interp(np.clip(d, 0, 1), PD, PH)              # 拱在离墙几成处多高
over = lambda u: rise(1 - np.abs(u) / (BAY / 2))                                                 # 两柱之间，离正中 u 米处的拱有多高
CLEAR = BAY / 2 - PIER_LONG                                                                     # 两柱之间的半宽


def screen(seed, w=6.3, top=11.1, tear=None, near=True, cell=(.32, .60), bar=.044):
    """花格屏：四角都是蕾丝，当中空出一朵大烛焰，焰口镶一道棱。tear(u, z)：说哪里还没破。返回 (花格, 焰口的棱)。"""
    F = k.flame(w, top - .15, 40, (0, .15))
    R = F[np.argsort(F[:, 1])]
    R = R[R[:, 0] >= -1e-6]
    half = lambda z: np.interp(z, R[:, 1], R[:, 0], left=0, right=0)
    inside = lambda u, z: (np.abs(u) > half(z) + .09) & (z < over(u) - .10) & (np.abs(u) < CLEAR + .02) & (z > RAIL - .05)
    keep = inside if tear is None else lambda u, z: inside(u, z) & tear(u, z)
    g = l.web(-CLEAR, CLEAR, 0, CROWN, *cell, bar, keep, seed, 2.0, 2.0, .08, n=8 if near else 5, back=False)
    e = M()
    O = resample(F, .28)
    O = O[(O[:, 1] > RAIL - .2)]
    i = np.argmax(np.linalg.norm(np.diff(np.vstack([O, O[:1]]), axis=0), axis=1))
    O = np.roll(O, -i - 1, 0)                                                                    # 从栏杆这头开口，绕过焰尖到那头
    for off, r in ((.02, .085), (.17, .045)):
        P = f.shift(O[::-1] if O[0, 0] < O[-1, 0] else O, off)
        m = np.ones(len(P), bool) if tear is None else tear(P[:, 0], P[:, 1])
        for q in l.pieces([P], lambda u, z: m if len(np.atleast_1d(u)) == len(m) else True):
            e.put(tube(np.c_[q[:, 0], 0 * q[:, 0], q[:, 1]], r, 8 if near else 5, up=(0, -1, 0)))
    return g, e


def sewn(seed=9):
    """撕开又缝上的一扇：整面花格，从左下往右上一道长口子；下半截被一针一针拉拢了，上半截还敞着，针挂在线头上。
    局部同 screen()。返回 (花格, 口子两边的硬边, 黑线, 钢, 针眼的暗)。"""
    from sewing import needle, along
    T = np.linspace(0, 1, 80)
    C = k.curve(A([-3.3, 1.7], [-1.9, 3.0], [-.6, 5.0], [.9, 7.0], [2.9, 10.2]), 80)
    D = unit(np.gradient(C, axis=0))
    N = np.c_[-D[:, 1], D[:, 0]]
    W = (.13 + .05 * k.noise1(T * 9, seed) + 1.25 * ss(.52, .80, T) * ss(1.0, .84, T)) * ss(0, .06, T) * ss(1.0, .96, T)

    def gap(u, z):
        X = np.stack([np.ravel(u), np.ravel(z)], -1)
        i = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        return np.reshape(np.linalg.norm(X - C[i], axis=1) > W[i] + .16, np.shape(u))
    keep = lambda u, z: (z < over(u) - .10) & (np.abs(u) < CLEAR + .02) & (z > RAIL - .05) & gap(u, z)
    g = l.web(-CLEAR, CLEAR, 0, CROWN, .30, .56, .046, keep, seed, 2.0, 2.0, .10, n=8, back=False)
    r, e, h = rng(seed), M(), M()
    for s in (1, -1):                                                                            # 口子两边各一道翻起来的硬边，口子才看得清
        P = C + N * s * (W + .05 + .03 * k.noise1(T * 23, seed + s)[:]) [:, None]
        e.put(tube(np.c_[P[:, 0], -.03 - .05 * np.abs(k.noise1(T * 14, seed + 5 + s)), P[:, 1]], .055 * np.interp(T, [0, .04, .96, 1], [.3, 1, 1, .3]), 6, up=(0, -1, 0)))
    S = []
    for j, i in enumerate(np.linspace(3, 45, 9).astype(int)):                                    # 一针一针横过口子；针脚有长有短，拉得紧的地方往里陷
        q = [C[i] + N[i] * s * (W[i] + r.uniform(.36, .58)) + D[i] * (.16 * s + r.normal(0, .05)) for s in (1, -1)]
        t = np.linspace(0, 1, 11)[:, None]
        P = q[0] + (q[1] - q[0]) * t
        b = np.sin(math.pi * t[:, 0]) ** .5
        h.put(tube(np.c_[P[:, 0], .06 - .22 * b, P[:, 1]], .050, 6, up=(0, 0, 1)))
        for x in q:                                                                              # 两头的针眼：线往里钻，边上磨出一圈
            h.put(tube(np.c_[x[0] + .07 * np.cos(np.linspace(0, 2 * math.pi, 10)), np.full(10, -.05), x[1] + .07 * np.sin(np.linspace(0, 2 * math.pi, 10))], .022, 4, caps=False))
        if S:                                                                                    # 背面斜着连到下一针，从花格的窟窿里看得见
            o = S[-1][1]
            P = o + (q[0] - o) * t
            h.put(tube(np.c_[P[:, 0], .06 + .10 * b, P[:, 1]], .036, 6, up=(0, 0, 1)))
        S.append(q)
    b = S[-1][1]
    eye = A(b[0] + 1.45, -.95, b[1] - .35)
    h.put(tube(k.curve(A([b[0], .06, b[1]], [b[0] + .28, -.42, b[1] + .14], [b[0] + .95, -.88, b[1] + .22], eye), 18), .046, 6))
    F = along(eye + A(.66, .10, -4.35), eye)
    n, d = (M().put(m, lambda V: V @ F[:3, :3].T + F[:3, 3]) for m in needle(4.60, .130, .66, 24))
    end = A(-.65, -.74, .03)
    h.put(tube(k.curve(A(eye, eye + A(-.32, -.05, -1.2), [end[0] + .75, end[1] - .06, 2.2], [end[0] + .18, end[1], .45], end), 26), .044, 6))
    return g, e, h, n, d


# ---------- 拱顶 ----------
RIB = np.array([(-.17, .10), (-.17, -.02), (-.13, -.07), (-.07, -.06), (-.055, -.13), (0, -.17), (.055, -.13), (.07, -.06), (.13, -.07), (.17, -.02), (.17, .10)])          # 肋的截面：(横, 往下)


def rib(P, normal, s=1.0):
    """沿拱线 P 扫一根肋；normal 是拱所在平面的朝向。"""
    P = np.asarray(P, float)
    T = np.cross(P[len(P) // 4] - P[0], normal)
    flip = 1 if T[2] > 0 else -1                                                                 # 截面的“往下”要朝廊里
    S = np.c_[RIB[:, 1] * flip, RIB[:, 0]] * s
    return sweep(P, S if flip < 0 else S[::-1], up=normal)


def vault(n=9):
    """一间的顶：四片拱面加斜肋、墙肋、脊肋。局部：u 从前一根柱心到后一根，v 从 -HALF 到 HALF。返回 (拱面, 肋)。"""
    q = np.linspace(0, 1, n + 1)
    d = np.interp(q, np.linspace(0, 1, 60), PD)                                                    # 按拱线取点，斜棱正好落在格子的对角上
    x = np.r_[d / 2, 1 - d[-2::-1] / 2] * BAY
    y = np.r_[d - 1, 1 - d[-2::-1]] * HALF
    X, Y = np.meshgrid(x, y, indexing='ij')
    D = np.minimum(np.arange(2 * n + 1), 2 * n - np.arange(2 * n + 1))
    Z = rise(d[np.maximum(*np.meshgrid(D, D, indexing='ij'))])
    m = 2 * n + 1
    F = []
    for i in range(2 * n):
        for j in range(2 * n):
            a, b, c, e = i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1
            F += [(a, b, c), (a, c, e)] if (i < n) == (j < n) else [(a, b, e), (b, c, e)]
    web = M().add(np.stack([X, Y, Z], -1).reshape(-1, 3), np.array(F)[:, ::-1])                   # 朝下的面朝外
    r = M()
    t = np.linspace(0, 1, 15)
    dd = np.interp(t, np.linspace(0, 1, 60), PD)
    zz = rise(dd)
    for a in (1, -1):
        s = np.r_[dd / 2, 1 - dd[-2::-1] / 2]
        P = np.c_[s * BAY, a * (2 * s - 1) * HALF, np.r_[zz, zz[-2::-1]] - .02]
        r.put(rib(P, unit(np.cross(P[-1] - P[0], UP)), .80))                                    # 斜肋
        P = np.c_[s * BAY, 0 * s + a * (HALF - .02), np.r_[zz, zz[-2::-1]]]
        r.put(rib(P, A(0, 1, 0), .75))                                                          # 墙肋
    r.put(rib(np.c_[np.linspace(0, BAY, 9), 0 * np.linspace(0, 1, 9), 0 * np.linspace(0, 1, 9) + CROWN], A(0, 1, 0), .55))                                            # 脊肋
    r.put(lathe([(.02, -.42), (.10, -.36), (.16, -.24), (.24, -.20), (.27, -.10), (.24, 0), (.12, .06)], 12), k.move((BAY / 2, 0, CROWN)))
    return web, r


def crust(seed=5):
    """拱面上爬着的一层枝：和两边的花格是一路长上去的。局部同 vault()。"""
    w = l.web(0, BAY, -HALF + .12, HALF - .12, .38, .50, .040, None, seed, 2.0, 2.2, .05, n=5, back=False)
    V, Q, T, K = w.arrays()
    dx, dy = 1 - np.abs(2 * V[:, 0] / BAY - 1), 1 - np.abs(V[:, 2]) / HALF
    Z = rise(np.maximum(np.clip(dx, 0, 1), np.clip(dy, 0, 1)))
    m = M()
    U = np.c_[np.clip(V[:, 0], .02, BAY - .02), np.clip(V[:, 2], -HALF + .02, HALF - .02), Z - .02 + V[:, 1] * 1.3]
    m.add(U, Q[:, ::-1], K)
    if len(T):
        m.T.append(T[:, ::-1])
    return m


def cross_arch():
    """横在两根柱子之间的大拱。局部：u=0 的平面里。"""
    t = np.linspace(0, 1, 19)
    d = np.interp(t, np.linspace(0, 1, 60), PD)
    y = np.r_[d - 1, 1 - d[-2::-1]] * (PIER_IN + .36)
    z = rise(d)
    P = np.c_[0 * y, y, np.r_[z, z[-2::-1]] - .05]
    g = rib(P, A(1, 0, 0), 1.6)
    for a in (-1, 1):
        g.put(rib(P + [a * .38, 0, .10], A(1, 0, 0), .8))
    return g


# ---------- 栏杆 ----------
def railing(fine=True):
    """两根望柱之间的一段栏杆。局部：u 从 0 到 NEWEL，v=0 是里侧的面，往外 RAIL_T。返回 (石, 凹板)。"""
    g, d = M(), M()
    L, T = NEWEL, RAIL_T
    run = lambda prof: k.grid(np.stack([np.c_[np.full(len(prof), x), prof] for x in (0, L)])[:, ::-1])
    g.put(run(A([-.10, 0], [-.10, .10], [-.07, .125], [-.07, .17], [-.02, .205], [.005, .215], [.005, .25])))                                                    # 脚线
    g.put(run(A([.005, .86], [.005, .885], [-.05, .915], [-.05, .945], [-.085, .97], [-.105, 1.0], [-.105, 1.06], [-.08, 1.10], [-.03, RAIL], [T + .03, RAIL], [T + .10, 1.06], [T + .10, .98], [T, .92], [T, .02])))
    a = NEWEL * .5
    panels = [(.30, .62), (.74, L - .74), (L - .62, L - .30)]
    edges = [.0] + [q for w in panels for q in w] + [L]
    for u0, u1 in zip(edges[::2], edges[1::2]):
        g.put(k.grid([[(u0, .005, .25), (u1, .005, .25)], [(u0, .005, .86), (u1, .005, .86)]]))
    for i, (u0, u1) in enumerate(panels):
        z0, z1 = .25, .86
        d.put(k.grid([[(u0, .10, z0), (u1, .10, z0)], [(u0, .10, z1), (u1, .10, z1)]]))
        R = A([u0, z0], [u1, z0], [u1, z1], [u0, z1])
        X = np.stack([np.c_[Q[:, 0], np.full(4, v), Q[:, 1]] for o, v in ((0, .005), (-.018, .012), (-.022, .04), (-.05, .055), (-.055, .10)) for Q in (k.offset(R, o),)])
        X = np.concatenate([X, X[:, :1]], 1)
        g.put(k.grid(X[:, ::-1]))
        if fine:
            if i == 1:
                n = 4
                e = (u1 - u0 - .10) / n
                G = l.lace(u0 + .05, u1 - .05, z0 + .05, z1 - .05, e, .51, .034, seed=i, fill=.7, star=.3, wob=.01, step=10)
                g.put(G, lambda V: V + [0, .085, 0])
            else:
                g.put(k.rim(resample(k.flame((u1 - u0) * .56, .42, 9, ((u0 + u1) / 2, z0 + .09)), .07), .014, .085, 5))
    return g, d


def newel():
    """望柱：方身，凹板，挑出来的盖。立在栏杆的中线上。蜡做的尖顶另算。"""
    g = M()
    s = lambda e: f.rrect(.40 + 2 * e, .44 + 2 * e, .03, 2)
    g.put(f.stackup([(.09, 0), (.09, .12), (.05, .16), (.05, .20), (0, .24), (0, .86), (.03, .89), (.03, .93), (.09, .98), (.11, 1.01), (.11, 1.10), (.08, 1.14), (0, 1.16)], s))
    for q in (-1, 1):
        g.put(k.rim(resample(k.flame(.16, .50, 9, (0, .32)), .07), .016, -.222, 5))
    return g


def slab():
    """楼板的边：廊外挑出去一圈，底下是空的。侧面看过来这一边的顶面归地面铺。"""
    g = M()
    X = np.linspace(p.START, p.END, 40)
    y0, y1 = HALF + .12, p.FLOOR_OUT
    P = A([y0, 0], [y1 - .06, 0], [y1, -.05], [y1, -.22], [y1 - .12, -.30], [y1 - .12, -.44], [y1 - .30, -.60], [y1 - .30, -.75], [y1 - .75, -p.SLAB], [y0, -p.SLAB])
    for s in (1, -1):
        Q = P[::-1] if s > 0 else P[1:]
        g.put(k.grid(np.stack([np.c_[np.full(len(Q), x), s * Q[:, 0], Q[:, 1]] for x in X])))
    return g


def parts():
    P = {}
    S = pillars()
    near = [q for q in S if 0 < q[0] <= 2]
    for n, seed, who in (('柱_先', 3, [(0, -1)]), ('柱_近', 1, near), ('柱_远', 2, [q for q in S if q[0] > 2])):
        g, d, h = pier(seed, .7 if n == '柱_远' else 1.0, n == '柱_先')
        at = [spot(PIERS[i], s, PIER_IN) for i, s in who]
        P[n] = Part('柱', [(g, '石'), (d, '暗'), (h, '银枝' if n == '柱_先' else '花格')], at)
    P['柱_外撑'] = Part('柱', [(buttress(), '石')], [spot(PIERS[i], s, PIER_IN) for i, s in pillars(FIRST)])
    turn = lambda x, s, y: np.array([[0, 1, 0, x], [s, 0, 0, s * y], [0, 0, 1, 0], [0, 0, 0, 1.]])                       # 翼：局部 u 往廊外，正面朝镜头（-X）
    for i, s in pillars(FIRST):
        far = i > 3
        w = {(1, 1): 1.95, (1, -1): 1.05}.get((i, s), 1.5)
        low = {(1, 1): 3.9, (1, -1): 3.6}.get((i, s), 3.2 + 1.5 * (i * 37 % 10) / 10)
        for back in (0, 1) if i <= 2 else (0,):                                                  # 近处两层：前头一层，柱子后沿还有一层
            m = fin(10 * i + s + 3 + 50 * back, w - .25 * back, low + .9 * back, 14.2, (.235, .44) if not far else (.42, .80), .042 if not far else .065, not far and not back)
            P[f'翼_{"左" if s > 0 else "右"}{i + 1}' + '后' * back] = Part('翼', [(m, '花格')], [turn(PIERS[i] + (-.80 if not back else .75), s, PIER_OUT - .12)])
    for i in range(FIRST, len(PIERS) - 1):
        for s in (1, -1):
            far = i > 3
            seed = 40 + 2 * i + (s > 0)
            e = l.torn(-CLEAR, CLEAR, {0: 0, 1: 5.0, 2: 2.0}.get((i + (s < 0)) % 3, 0), seed, 1.0, .5 * (-1) ** i)
            if s > 0 and i == p.SEWN:
                P['屏_缝着的'] = Part('屏', list(zip(sewn(), ('花格', '石', '黑线', '钢', '暗'))), [spot((PIERS[i] + PIERS[i + 1]) / 2, s, HALF + RAIL_T / 2)])
                continue
            G, E = screen(seed, tear=None if (i + (s < 0)) % 3 == 0 else (lambda u, z, e=e: z > e(u) - 4.0 * ss(2.9, 4.0, np.abs(u))), near=not far, cell=(.32, .60) if not far else (.48, .90), bar=.044 if not far else .066)
            P[f'屏_{"左" if s > 0 else "右"}{i + 1}'] = Part('屏', [(G, '花格'), (E, '石')], [spot((PIERS[i] + PIERS[i + 1]) / 2, s, HALF + RAIL_T / 2)])
    w, r = vault()
    bays = range(FIRST, len(PIERS) - 1)
    P['拱顶'] = Part('顶', [(w, '拱面'), (r, '肋'), (crust(), '顶花')], [spot(PIERS[i]) for i in bays])
    P['横拱'] = Part('顶', [(cross_arch(), '肋')], [spot(x) for x in PIERS[FIRST:]])
    g, d = railing()
    lit = lambda m: M().put(m, c=1.22)                                                           # 栏杆朝里那面背着光，底色提一点
    lo, hi = math.ceil((p.START - p.X0) / NEWEL), math.floor((p.END - p.X0) / NEWEL)
    g2, d2 = railing(False)
    cut = 20
    for n, G, D, js in (('栏杆', g, d, range(lo, cut)), ('栏杆_远', g2, d2, range(cut, hi))):
        P[n] = Part('栏杆', [(lit(G), '石'), (lit(D), '凹')], [spot(p.X0 + NEWEL * j, s, HALF) for j in js for s in (1, -1)])
    P['望柱'] = Part('栏杆', [(lit(newel()), '石')], [spot(p.X0 + NEWEL * j, s, HALF + RAIL_T / 2) for j in range(lo, hi + 1) for s in (1, -1) if j % 4 or (j == 0 and s > 0) or j < 0])
    P['楼板边'] = Part('地', [(slab(), '石')])
    return P


if __name__ == '__main__':
    import time
    t = time.time()
    tot = 0
    for n, q in parts().items():
        c = [len(m.arrays()[1]) * 2 + len(m.arrays()[2]) for m, _ in q.meshes]
        tot += sum(c) * len(q.at or [0])
        print(n, c, '×', len(q.at or [0]))
    print('共', round(tot / 1e4, 1), '万三角', round(time.time() - t, 1), 's')
