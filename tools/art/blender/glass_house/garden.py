"""两只大花坛、两棵枯树。花在 lily.py。
枯树照概念图里枝子的走向搭：图上量到的折线反投影到花坛那个进深，再往前后岔开，转过去看也是一棵树。
树身是一束拧在一起的旧烛芯：一股一股的，根上散开，越往上越细，枝梢开叉。"""
import functools, math, numpy as np
import plan as p, kit as k, lily
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, noise1, sweep, tube, lathe, box, rect, circle, flame, plate, rim, resample
from sdfkit import transport, tangents
UP = A(0, 0, 1)
BIG = dict(c=A(-1.0, 27.5), r=6.0, h=2.45, n=24)         # 中间那只：圆心、半径、高、几格花板
SML = dict(c=A(9.19, 7.06), r=2.72, h=1.83, n=16)        # 右边那只


# ---------- 花坛 ----------
def pillow(L, h, y=0.0, seg=(1, .93, .78, .55, .28)):
    """一片鼓起来的浮雕：轮廓 L 是 (x, z)，朝 -y 鼓 h 高。"""
    L = np.asarray(L, float); c = L.mean(0); n = len(L); V = [np.c_[c[0] + (L[:, 0] - c[0]) * s, np.full(n, y - h * math.sqrt(1 - s * s)), c[1] + (L[:, 1] - c[1]) * s] for s in seg]; V = np.vstack([*V, [[c[0], y - h, c[1]]]]); i = np.arange(len(seg) - 1)[:, None]; j = np.arange(n)[None]; j2 = (j + 1) % n; m = M().add(V, np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4)); k0 = (len(seg) - 1) * n; m.T.append(np.stack([k0 + np.arange(n), k0 + (np.arange(n) + 1) % n, np.full(n, len(V) - 1)], 1)); return m


def turn(L, a, c=(0, 0)): L = np.asarray(L, float); s, t = math.sin(a), math.cos(a); return np.c_[c[0] + L[:, 0] * t - L[:, 1] * s, c[1] + L[:, 0] * s + L[:, 1] * t]


def planter(q):
    """底座、上口是整圈车出来的，中间夹两道绞绳；坛身一格一格：圆花板镂空，正中一朵浮雕百合，四角卷叶，檐下一排倒挂的小焰，格与格之间一根小烛柱。返回 (石头, 花板, 凹底, 每格的摆放)。"""
    r, h, n = q['r'], q['h'], q['n']; s = h / 2.45; m = M(); sides = n if n < 20 else 24; ph = math.pi / sides; o = here(*q['c'])
    m.put(lathe([(r + .52 * s, 0), (r + .52 * s, .14 * s), (r + .50 * s, .19 * s), (r + .45 * s, .22 * s), (r + .30 * s, .235 * s), (r + .30 * s, .33 * s), (r + .285 * s, .36 * s), (r + .30 * s, .40 * s), (r + .27 * s, .455 * s), (r + .19 * s, .50 * s), (r + .15 * s, .52 * s), (r + .14 * s, .60 * s), (r + .10 * s, .64 * s), (r - .20 * s, .64 * s)], sides * 4, ph))
    m.put(lathe([(r - .20 * s, 1.84 * s), (r + .07 * s, 1.84 * s), (r + .09 * s, 1.87 * s), (r + .09 * s, 1.93 * s), (r + .06 * s, 1.95 * s), (r + .06 * s, 2.08 * s), (r + .13 * s, 2.10 * s), (r + .20 * s, 2.13 * s), (r + .29 * s, 2.145 * s), (r + .35 * s, 2.19 * s), (r + .37 * s, 2.25 * s), (r + .36 * s, 2.32 * s), (r + .31 * s, 2.36 * s), (r + .31 * s, 2.40 * s), (r + .27 * s, 2.445 * s), (r + .20 * s, 2.45 * s), (r - .5 * s, 2.45 * s)], sides * 4, ph))
    for rr, z, c in ((r + .19 * s, .575 * s, .050 * s), (r + .33 * s, 2.375 * s, .034 * s)): N = int(math.tau * rr / (.045 * max(s, .8))); a = np.linspace(0, math.tau, N + 1)[:-1]; m.put(cord(np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a + z], np.full(N, c), 3, round(math.tau * rr / (.30 * s)), .20, 9, closed=True))
    w = 2 * r * math.tan(math.pi / n); a = w / 2; z0, z1 = .62 * s, 1.86 * s; zc = (z0 + z1) / 2; pan, bk = M(), M(); H = []; rr = min(a, (z1 - z0) / 2) * .66; y = -r
    for j in range(4): b = math.pi / 2 * j; H.append(turn(flame(rr * .78, rr * .92, 14, (0, rr * .06)), b, (0, zc)))                          # 圆花里四朵焰
    for j in range(4): b = math.pi / 4 + math.pi / 2 * j; e = np.arange(8) * math.tau / 8; H.append(np.c_[rr * .62 * math.cos(b) + rr * .13 * np.cos(e), zc + rr * .62 * math.sin(b) + rr * .13 * np.sin(e)])
    for qx in (-1, 1):
        for qz in (-1, 1): c1 = A(qx * a * .42, zc + qz * (z1 - z0) / 2 * .80); H.append(turn(flame(.13 * s, .30 * s, 10, (0, 0)), -math.atan2(c1[0], (zc - c1[1]) * .12) + math.pi, c1))
    pan.put(plate(A([-a, z0], [a, z0], [a, z1], [-a, z1]), H, .10 * s), k.move((0, y + .10 * s, 0)))
    e = np.arange(36) * math.tau / 36; ring = lambda q: np.c_[q * np.cos(e), zc + q * np.sin(e)]; pan.put(rim(ring(rr * 1.10), .034 * s, y + .045 * s, 8)); P = np.arange(90) * math.tau / 90; pan.put(cord(np.c_[rr * 1.23 * np.cos(P), 0 * P + y + .042 * s, zc + rr * 1.23 * np.sin(P)], np.full(90, .020 * s), 3, 22, .22, 7, closed=True))
    F = A([-a + .09 * s, z0 + .08 * s], [a - .09 * s, z0 + .08 * s], [a - .09 * s, z1 - .08 * s], [-a + .09 * s, z1 - .08 * s]); pan.put(rim(F, .028 * s, y + .045 * s, 6)); pan.put(rim(A([-a + .15 * s, z0 + .14 * s], [a - .15 * s, z0 + .14 * s], [a - .15 * s, z1 - .14 * s], [-a + .15 * s, z1 - .14 * s]), .012 * s, y + .048 * s, 5))
    for j in range(6): b = math.tau * j / 6; pan.put(pillow(turn(flame(rr * (.24 if j % 2 else .30), rr * .44, 12, (0, rr * .03)), b, (0, zc)), (.045 if j % 2 else .060) * s, y + (.055 if j % 2 else .045) * s))       # 正中一朵浮雕百合
    pan.put(lathe([(rr * .105, 0), (rr * .10, .03 * s), (rr * .06, .055 * s), (0, .062 * s)], 10), k.move((0, y - .010 * s, zc), 1, 0, math.pi / 2))
    for qx in (-1, 1):                                                                                                      # 四角的卷叶：三片一簇，尖朝里
        for qz in (-1, 1):
            c0 = A(qx * (a - .13 * s), zc + qz * ((z1 - z0) / 2 - .13 * s)); b = math.atan2(-(zc - c0[1]) * 0 - qx * -1, -qz)
            for d, L in ((0, .30), (.62, .21), (-.62, .21)): t = math.atan2(qx, -qz) + d; pan.put(pillow(turn(flame(.085 * s, L * s, 10, (0, .01 * s)), t, c0), .030 * s, y + .052 * s))
    nd = max(4, int(round(w / (.21 * s))))
    for j in range(nd): pan.put(lathe([(0, -.150 * s), (.016 * s, -.120 * s), (.040 * s, -.068 * s), (.046 * s, -.040 * s), (.034 * s, -.014 * s), (.018 * s, 0)], 8), k.move((-a + (j + .5) * w / nd, y - .072 * s, 2.092 * s)))                    # 檐下倒挂的小焰
    st = M(); st.put(box((a - .085 * s, y - .02 * s, z0 - .02), (a + .085 * s, y + .12 * s, z1 + .02), .02 * s, 1))                          # 格与格之间：一支小烛
    st.put(lathe([(.090 * s, 0), (.090 * s, .05 * s), (.070 * s, .075 * s), (.078 * s, .105 * s), (.056 * s, .13 * s), (.052 * s, .50 * s), (.060 * s, .52 * s), (.060 * s, .55 * s), (.052 * s, .57 * s), (.050 * s, .90 * s), (.066 * s, .93 * s), (.092 * s, .985 * s), (.092 * s, 1.02 * s), (.045 * s, 1.03 * s)], 12), k.move((a, y - .045 * s, z0))); f = np.linspace(0, 1, 9); st.put(lathe(np.c_[np.maximum(1e-4, f ** .5 * (1 - f) * .125 * s), f * .19 * s], 9), k.move((a, y - .045 * s, z0 + 1.03 * s))); pan.put(st)
    bk.put(lathe([(r - .10 * s, z0 - .05), (r - .10 * s, z1 + .05)], sides * 3, ph)); return m, pan, bk, [o @ here(0, 0, 0, math.tau * i / n) for i in range(n)]


# ---------- 枯树 ----------
def cord(P, r, lobes=3, turns=4.0, amp=.17, sides=None, closed=False, seed=0):
    """一股绞着的芯：截面有几道棱，一路拧着走。P 中线，r 每点的半径，turns 一共拧几圈（closed 时要整数）。"""
    P = np.asarray(P, float); n = len(P); r = np.broadcast_to(np.asarray(r, float), (n,)); sides = sides or lobes * 6
    if closed: T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)); up = unit(np.cross(P[n // 3] - P[0], P[2 * n // 3] - P[0])); U = np.broadcast_to(up, (n, 3)); s = np.linspace(0, 1, n + 1)[:-1]
    else: T = tangents(P); U = transport(T, np.cross(T[0], [.13, 1, .2])); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s = s / s[-1]
    W = np.cross(T, U); a = np.arange(sides) * math.tau / sides; ph = math.tau * turns * s; f = np.abs(np.cos(lobes * (a[None] - ph[:, None] / 1.0) / 2)) ** .62; q = r[:, None] * (1 - amp + amp * 1.25 * f); V = P[:, None] + U[:, None] * (q * np.cos(a))[..., None] + W[:, None] * (q * np.sin(a))[..., None]; c = .80 + .22 * f
    i = np.arange(n if closed else n - 1)[:, None]; j = np.arange(sides)[None]; i2, j2 = (i + 1) % n, (j + 1) % sides; m = M().add(V.reshape(-1, 3), np.stack([i * sides + j, i * sides + j2, i2 * sides + j2, i2 * sides + j], -1).reshape(-1, 4), c.ravel())
    if not closed:
        for e, rev in ((0, True), (n - 1, False)): t = np.stack([np.arange(sides), (np.arange(sides) + 1) % sides, np.full(sides, sides)], 1); m.add(np.vstack([V[e], P[e][None]]), t[:, ::-1] if rev else t, .8)
    return m


def frames(P): P = np.asarray(P, float); T = tangents(P); U = transport(T, np.cross(T[0], [0, 1, .2])); return T, U, np.cross(T, U)


def rope(P, R, n, turns=.5, seed=0, sides=7, core=.62, loose=0.0, fine=0, fall=.55, twist=0.0, split=0.0):
    """一束拧着的芯：沿 P 走 n 股粗的，缝里再嵌 fine 股细的；半径 R 是整束的粗细。loose：根部散开多少，fall：往上走多远收拢。twist：粗的每米自己拧几圈，0 就是光滑的圆股。split：比这还粗的股（米）再拆成七根细芯拧在一起，细股也不许粗过它，不然树根像一条条光溜溜的腿。"""
    g = rng(seed); m = M(); P = np.asarray(P, float); T, U, W = frames(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; R = np.asarray(R, float); m0 = float(R.max())
    if core: m.put(tube(P, R * core, 8, up=(0, 1, 0)))
    def strand(i, th, rho, r, sd, lobes=0):
        c = P + (rho * np.cos(th))[:, None] * U + (rho * np.sin(th))[:, None] * W
        if not lobes: m.put(tube(c, r, sd, up=(0, 1, 0))); return
        way = g.choice([-1, 1])
        if not split or r.max() < split: m.put(cord(c, r, lobes, twist * L * way, .26, lobes * 5, seed=i)); return
        t, a, b = frames(c); m.put(tube(c, r * .5, 6, up=(0, 1, 0)))
        for j in range(7): ph = math.tau * (j + g.uniform(-.2, .2)) / 7 + way * math.tau * .16 * s / max(r.max(), .1) * .4 + .5 * noise1(s / m0 * .9, seed * 23 + i * 7 + j); q = r * (.64 + .10 * noise1(s / m0 * 1.3 + 3, seed * 29 + i * 7 + j)); m.put(cord(c + (q * np.cos(ph))[:, None] * a + (q * np.sin(ph))[:, None] * b, r * .43 * g.uniform(.82, 1.18), 3, twist * L * 1.5 * way, .24, 12, seed=j))
    for i in range(n):
        th = math.tau * (i + g.uniform(-.25, .25)) / n + math.tau * turns * s / L + .55 * noise1(s / m0 * .55, seed * 7 + i); rho = R * (.66 + .16 * noise1(s / m0 * .8 + 9, seed * 3 + i) + loose * np.exp(-s / (m0 * fall))); strand(i, th, rho, R * min(.50, .92 * math.sin(math.pi / max(n, 3)) * g.uniform(.70, 1.25)) * (1 + .22 * noise1(s / m0 * 1.7, seed * 11 + i)), sides, int(g.integers(4, 7)) if twist else 0)
    for i in range(fine):                                                                                                    # 细股拧得更急，浮在粗股上头
        th = math.tau * (i + g.uniform(-.4, .4)) / fine + math.tau * turns * g.uniform(.6, 2.2) * s / L + .8 * noise1(s / m0 * .8, seed * 13 + i); rho = R * (.90 + .13 * noise1(s / m0 * 1.1 + 5, seed * 17 + i) + loose * np.exp(-s / (m0 * fall))); strand(i, th, rho, np.minimum(R * g.uniform(.05, .15), split * g.uniform(.35, .75) if split else 9) * (1 + .3 * noise1(s / m0 * 2.1, seed * 19 + i)), 6)
    return m


def wrap(P, R, a, turns, r, seed=0):
    """拿一根细芯把整束缠住几圈，像捆扎：从 P 的第 a 成处起，两头掖进缝里。"""
    P = np.asarray(P, float); T, U, W = frames(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(turns * 18); t = np.linspace(0, 1, n); L = turns * r * 2.05; q = np.clip(s[-1] * a + L * (t - .5), 0, s[-1]); at = lambda Q: np.stack([np.interp(q, s, Q[:, i]) for i in range(3)], -1); rr = np.interp(q, s, R); th = math.tau * turns * t + seed; dip = np.minimum(1, np.minimum(t, 1 - t) * turns * 2.5); g = rng(seed); off = (rr * (.80 + .24 * dip) + r * .8 * dip)[:, None] * (1 + .03 * noise1(t * turns * 3, seed)[:, None])
    return cord(at(P) + off * (np.cos(th)[:, None] * at(U) + np.sin(th)[:, None] * at(W)), np.full(n, r), 3, turns * 5, .2, 9)


def knobby(P, seed=0, amp=.06, step=.35):
    """枯枝不走顺溜的弧：每隔一段拐一下。"""
    P = curve(np.asarray(P, float), step=step); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = ss(0, .8, s) ; N = np.stack([noise1(s / (step * 2.1), seed * 5 + a) for a in range(3)], 1); return curve(P + N * amp * w[:, None] * min(1.6, s[-1] / 3 + .4), step=step * .45)


def twig(p0, d, L, r, seed, m, tips, level=2, root=None):
    """枝梢：拐两三下，岔开。root：从母枝里头哪一点长出来，不给就从 p0 起头。"""
    g = rng(seed); n = 5; X = [np.asarray(p0, float)]; d = unit(np.asarray(d, float))
    for i in range(n): d = unit(d + g.normal(0, .34, 3) + [0, 0, .06]); X.append(X[-1] + d * L / n * g.uniform(.7, 1.25))
    X = np.array(X); n1 = 14
    if root is not None: X = np.r_[[root], X]; n1 = 18
    P = curve(X, n1); R = r * np.linspace(1, .30, n1); m.put(tube(P, R, 6, up=(0, 1, 0))); tips.append((P, R))
    if root is not None: X = X[1:]
    if level:
        for j in range(g.integers(1, 4)): i = g.integers(1, n); e = unit(d + g.normal(0, .8, 3)); twig(X[i], e, L * g.uniform(.35, .62), r * .62 * (1 - .10 * i), seed * 7 + j + 1, m, tips, level - 1)


def limbs(name):
    """每根枝：(图上折线, 起止半径（图上像素）, 梢头往前（负）或往后（正）岔开几米, 几股)。"""
    if name == '中':
        return 27.5, 1.02, [([(652, 592), (650, 548), (646, 500), (638, 450), (632, 400), (626, 350), (628, 310), (640, 270), (655, 245), (686, 212), (704, 192), (727, 181)], [66, 56, 43, 33, 24, 18, 13.5, 9.5, 8, 5.5, 3.2, 1.4], 0, 12),
            ([(636, 282), (648, 252), (640, 226), (632, 200)], [13, 10, 7, 2], .8, 3), ([(645, 262), (661, 238), (656, 220), (662, 203)], [12, 9, 6, 2], -.6, 3), ([(676, 222), (692, 200), (694, 184), (688, 165)], [9, 7, 5, 2], -.5, 2), ([(640, 226), (624, 214), (618, 196)], [6, 4, 1.5], .9, 2), ([(656, 220), (668, 208), (671, 190)], [5, 4, 1.5], -.7, 2), ([(704, 192), (712, 178), (709, 160)], [5, 3.5, 1.5], -.2, 1), ([(634, 290), (622, 262), (595, 238), (578, 222)], [13, 9, 6, 2], 1.0, 3),
            ([(630, 372), (604, 332), (588, 300), (566, 262), (550, 238)], [17, 13, 10, 7, 3], -1.2, 4), ([(634, 380), (605, 325), (560, 310), (530, 322), (500, 325)], [17, 14, 10, 7, 3], -2.6, 4), ([(644, 585), (634, 520), (600, 470), (560, 452), (512, 425), (480, 400)], [24, 24, 20, 14, 8, 3], -3.4, 5), ([(560, 452), (520, 462), (483, 475)], [7, 5, 2], -2.2, 2),
            ([(650, 585), (660, 525), (690, 480), (738, 432), (780, 434), (812, 410)], [26, 26, 22, 14, 8, 3], -3.0, 5), ([(790, 432), (815, 434), (843, 452)], [6, 4, 2], -2.6, 2), ([(648, 430), (690, 390), (735, 350), (765, 335), (797, 290)], [20, 16, 11, 7, 3], -1.6, 4), ([(735, 350), (742, 322), (736, 300)], [6, 4, 2], -.9, 2), ([(765, 335), (785, 322), (800, 318)], [5, 4, 2], -1.9, 2),
            ([(656, 585), (668, 530), (694, 497), (722, 460), (752, 470), (777, 512)], [20, 20, 17, 11, 8, 4], -4.0, 4), ([(632, 585), (618, 535), (590, 500), (560, 470), (540, 430), (520, 400)], [22, 22, 18, 13, 9, 4], -2.8, 4),
            ([(640, 420), (612, 380), (585, 345), (560, 338)], [16, 12, 8, 3], 3.2, 3), ([(645, 440), (690, 420), (720, 385), (745, 380)], [16, 12, 8, 3], 3.4, 3), ([(634, 330), (650, 296), (672, 262), (700, 252)], [13, 9, 6, 3], 2.4, 3)]
    return 7.06, 1.0, [([(1126, 606), (1121, 556), (1114, 505), (1108, 445), (1103, 390), (1101, 345), (1093, 300), (1080, 262), (1080, 238), (1086, 200), (1100, 166), (1110, 150), (1096, 115), (1070, 72)], [74, 62, 47, 35, 28, 24, 19, 15, 11, 9, 7.5, 6, 4.5, 1.8], 0, 12),
        ([(1080, 268), (1062, 246), (1048, 226), (1036, 205)], [17, 13, 9, 4], -.5, 4), ([(1100, 166), (1078, 148), (1060, 142), (1046, 150)], [7, 5, 3, 1.5], .5, 2), ([(1110, 150), (1118, 136), (1125, 116)], [6, 4, 1.5], -.4, 2), ([(1108, 154), (1130, 148), (1150, 124)], [6, 4, 1.5], .5, 2), ([(1096, 115), (1092, 98), (1098, 84)], [4, 3, 1.2], .3, 1),
        ([(1098, 420), (1060, 385), (1025, 362), (990, 345), (960, 320), (930, 298), (900, 275), (868, 240)], [26, 21, 17, 14, 11, 8, 6, 2.5], -1.1, 5), ([(930, 298), (934, 280), (931, 264)], [5, 3, 1.5], -.6, 2), ([(900, 275), (899, 256), (910, 240)], [5, 3, 1.5], -.8, 2), ([(1050, 380), (1010, 356), (966, 368), (944, 360)], [16, 12, 8, 3], -1.5, 3),
        ([(1106, 400), (1122, 362), (1134, 346), (1176, 336), (1200, 324), (1206, 290), (1236, 270)], [23, 18, 15, 12, 9, 6, 2.5], -.9, 4), ([(1200, 324), (1222, 336), (1242, 344)], [6, 4, 2], -.9, 2), ([(1206, 290), (1190, 296), (1172, 312)], [4, 3, 1.2], .2, 1),
        ([(1118, 585), (1122, 490), (1148, 440), (1170, 390), (1200, 360), (1232, 365)], [20, 20, 17, 13, 9, 3], -.6, 4), ([(1200, 360), (1212, 340)], [4, 1.5], -.4, 1), ([(1098, 318), (1122, 268), (1150, 240), (1182, 234), (1204, 212), (1222, 188)], [16, 13, 10, 7, 5, 2], .7, 4), ([(1190, 230), (1215, 220), (1240, 208)], [5, 3, 1.5], .9, 2), ([(1140, 318), (1155, 284), (1168, 260), (1196, 248)], [9, 7, 4, 1.8], 1.0, 2),
        ([(1112, 585), (1098, 500), (1050, 452), (1000, 466), (944, 482)], [18, 18, 14, 9, 3], -1.0, 4), ([(1020, 462), (985, 455), (966, 440)], [6, 4, 1.5], -1.2, 2), ([(1110, 440), (1140, 400), (1165, 372), (1180, 372)], [17, 13, 9, 4], 1.5, 3), ([(1104, 420), (1078, 380), (1060, 340), (1040, 325)], [17, 13, 8, 3], 1.5, 3), ([(1100, 360), (1070, 322), (1046, 310), (1030, 316)], [13, 9, 6, 2.5], .9, 3), ([(1122, 585), (1132, 522), (1175, 480), (1205, 490), (1240, 502)], [16, 16, 12, 8, 3], -.2, 3)]


@functools.lru_cache(None)
def bones(name):
    """枝子的中线和半径，世界坐标：[(P, R, 股数)]。melt.py 挂蜡也用它。"""
    Y0, kr, L = limbs(name); out = []; sc = (Y0 + p.D) / p.F
    for i, (Q, r, dy, n) in enumerate(L):
        Q = np.asarray(Q, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u = u / u[-1]; big = i == 0; Y = Y0 + dy * u ** .85 + (0 if big else .0); P = np.stack([p.world(x, y, yy) for (x, y), yy in zip(Q, Y)]); K = knobby(P, i + (3 if name == '中' else 40), (.17 if big else .13) * (1 if name == '中' else .55), (1.1 if big else .8) if name == '中' else (.62 if big else .45))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; out.append((K, np.interp(t / t[-1], s / s[-1], np.asarray(r, float) * sc * kr * (1 if big else .72)), n))
    return out


@functools.lru_cache(None)
def tree(name):
    """返回 (树, 梢头们)：梢头给 melt.py 挂蜡珠。"""
    m = M(); tips = []; g = rng(5 if name == '中' else 6); big = name == '中'; u = 1.0 if big else .56
    for i, (P, R, n) in enumerate(bones(name)):
        L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); D = curve(P, step=(.16 if big else .075)); s0 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s1 = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))]; RD = np.interp(s1 / s1[-1], s0 / s0[-1], R)
        if i and n > 1: RD = RD * (1 - .55 * ss(L - 8 * R[-1], L, s1))                                                       # 到头上一股股收拢，裹住里头伸出来的枝梢，不留一刀切平的断口
        if i == 0: m.put(rope(D, RD, n + 2, .55, 1, 12, .56, .42, 90, 1.15, .55 / u, .15 * u)); [m.put(wrap(D, RD, q, g.uniform(4, 7), .030 * u, i * 10 + j)) for j, q in enumerate((.43, .62, .80))]
        elif n > 1:
            m.put(rope(D, RD, max(3, n), g.uniform(.4, 1.1) * g.choice([-1, 1]), 10 + i, 7, .66, 0, 5 + 2 * n, .55, .8 / u, .15 * u)); r1 = .30 * RD.max()
            if L > 2.2 * u and n > 2: m.put(wrap(D, RD, g.uniform(.34, .62), g.uniform(3, 6), max(.012, min(.026 * u, r1)), 200 + i))
        else: m.put(tube(P, R, 7, up=(0, 1, 0)))
        T = tangents(P)
        for j in range(3 if i else 5): a = g.uniform(.50, .98); q = min(len(P) - 1, int(a * len(P))); d = unit(T[q] * .7 + g.normal(0, .55, 3) + [0, 0, .35]); twig(P[q], d, g.uniform(.5, 1.25) * (1.35 if big else .72), max(R[q] * .42, .03 if big else .016), 100 * i + j, m, tips, 2)
        if i: q = s0[-1] - min(6 * R[-1], .3 * s0[-1]); twig(P[-1], T[-1], (1.0 if big else .55), R[-1] * .92, 900 + i, m, tips, 1 if big else 2, np.array([np.interp(q, s0, P[:, a]) for a in range(3)]))
        if i and n > 2:                                                                                                      # 折断的茬子：一小截，断口上露着芯
            for j in range(g.integers(0, 3)): q = int(g.uniform(.25, .75) * len(P)); d = unit(np.cross(T[q], g.normal(0, 1, 3)) + T[q] * .4); r = R[q] * g.uniform(.26, .42); X = np.stack([P[q], P[q] + d * R[q] * 1.1, P[q] + d * (R[q] * 1.3 + r * g.uniform(1.2, 3.0))]); X = curve(X, 7); m.put(rope(X, r * np.linspace(1.15, .82, 7), 4, .3, 500 + i * 5 + j, 6, .7, 0, 4))
    P, R, _ = bones(name)[0]; h = (BIG if big else SML)['h']; i = int(np.argmin(np.abs(P[:, 2] - h))); c = A(*P[i, :2], h); R = R[i:]; n = 30                                                                              # 露出来的根
    for i in range(n):
        a = math.tau * (i + g.uniform(-.3, .3)) / n; L = R[0] * g.uniform(1.15, 1.85); e = A(math.cos(a), math.sin(a), 0); w = A(-e[1], e[0], 0) * R[0] * g.uniform(-.25, .25); X = curve(np.stack([c + e * R[0] * .20 + [0, 0, R[0] * g.uniform(1.2, 2.1)], c + e * R[0] * .62 + [0, 0, R[0] * .72], c + e * R[0] * .90 + [0, 0, R[0] * .30], c + e * R[0] * 1.12 + w + [0, 0, R[0] * .05], c + e * L + w * 1.6 + [0, 0, -.22 * R[0]]]), 30); m.put(rope(X, R[0] * np.linspace(.17, .045, 30) * g.uniform(.75, 1.2), 6, .9, 70 + i, 6, .6, 0, 8, .55, 1.6 / u))
    return m, tips


def bow(p0, m0, p1, m1, n=30): t = np.linspace(0, 1, n)[:, None]; return (2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * m0 + (-2 * t ** 3 + 3 * t ** 2) * p1 + (t ** 3 - t ** 2) * m1


def stems(name):
    """花梗：一团花共一根粗梗，从最近的枝子上拐出来；小花和花苞从粗梗上分岔。"""
    st = M(); allp = np.vstack([x[0] for x in bones(name)]); Y0 = limbs(name)[0]; F = lily.flowers(name, Y0); nb = len(lily.FLOWERS[name]); main = []; g = rng(77)
    for i, (c, E, D, o, _) in enumerate(F[:nb]):
        d = E[2]; a = c - d * D * .15; q = c - d * D * .42 - UP * D * .10; e = allp[np.argmin(np.linalg.norm(allp - q - UP * .30 * D, axis=1))]; L = np.linalg.norm(e - a); X = bow(a, -d * L * 1.5 - UP * L * .35, e, unit(e - a) * L * .8 + UP * L * .55, 40); main.append(X); st.put(rope(X, np.interp(np.linspace(0, 1, 40), [0, .12, 1], [.030, .036, .058]) * D, 4, .8, 300 + i, 6, .6, 0, 5, .55, 1.3 / D))
    near = np.vstack([X[4:] for X in main]); tan = np.vstack([np.gradient(X, axis=0)[4:] for X in main])
    def fork(a, d, D, r, i): j = np.argmin(np.linalg.norm(near - (a - d * D * .5 - UP * D * .1), axis=1)); e = near[j]; L = max(np.linalg.norm(e - a), .05); st.put(rope(bow(a, -d * L * 1.3, e, unit(tan[j]) * L * .8 - UP * L * .2, 22), np.linspace(.028, .040, 22) * r, 3, .7, 400 + i, 6, .6, 0, 3, .55, 1.4 / D))
    for i, (c, E, D, o, _) in enumerate(F[nb:]): fork(c - E[2] * D * .15, E[2], D, D * 1.05, i)
    for i, (q, d, L) in enumerate(lily.buds(name, Y0)): fork(q + d * L * .05, d, L * 1.4, L * 1.0, 90 + i); st.put(lathe([(.02 * L, -.05 * L), (.075 * L, -.01 * L), (.082 * L, .04 * L), (.05 * L, .07 * L)], 9), k.frame(q, *lily.along(d)))
    return st


def fallen(name):
    """掉下来的花瓣：坛面上几片，坛脚边几片，平躺着，边上还翘着。"""
    q = BIG if name == '中' else SML; big = name == '中'; g = rng(61 if big else 62); m = M()
    for i in range(16 if big else 14):
        a = g.uniform(0, math.tau) if i % 3 else g.uniform(-2.4, -.8); on = i < 8; s = q['r'] * (g.uniform(.62, .96) if on else 1) + (0 if on else g.uniform(.75, 1.9)); o = A(q['c'][0] + s * math.cos(a), q['c'][1] + s * math.sin(a), (q['h'] + .035 * (1 if big else .56)) if on else .003); L = (1.0 if big else .52) * g.uniform(.6, 1.05); y = g.uniform(0, math.tau); f = -1 if g.random() < .35 else 1; X, *_ = lily.petal(L, L * g.uniform(.38, .50), 78, 104, .26, 900 + i, 20, 13, 10); T = k.move((0, 0, 0), 1, y, .10 * g.normal()); V = T(np.vstack(X.V)); m.put(X, lambda W, T=T, o=o, f=f, z=float(V[:, 2].min() if f > 0 else -V[:, 2].max()): T(W) * A(1, f, f) + o - A(0, 0, z))
    return m


def parts():
    P = {}
    for n, q in (('中', BIG), ('右', SML)):
        m, pan, bk, at = planter(q); P[f'花坛_{n}_石'] = Part('花坛', [(m, '雕花')], [here(*q['c'])]); P[f'花坛_{n}_花板'] = Part('花坛', [(pan, '雕花')], at); P[f'花坛_{n}_凹底'] = Part('花坛', [(bk, '凹底')], [here(*q['c'])]); P[f'枯树_{n}'] = Part('枯树', [(tree(n)[0], '枯木')]); Y0 = limbs(n)[0]
        for i, f in enumerate(lily.flowers(n, Y0)): u, v, T, _ = lily.place(i + (0 if n == '中' else 50), *f); P[f'百合_{n}_{i + 1:02d}'] = Part('百合', [(M().put(u), '花瓣'), *([(M().put(v), '花蕊')] if v.V else [])], [T])
        m = M()
        for i, (o, d, L) in enumerate(lily.buds(n, Y0)): m.put(lily.bud(round(L, 2), i % 7)[0], k.frame(o, *lily.along(d)))
        P[f'花苞_{n}'] = Part('百合', [(m, '花瓣')]); P[f'落瓣_{n}'] = Part('百合', [(fallen(n), '花瓣')]); P[f'花梗_{n}'] = Part('百合', [(stems(n), '枯木')])
    return P
