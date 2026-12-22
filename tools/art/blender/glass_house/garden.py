"""两只大花坛、两棵枯树、幽灵百合。
枯树照概念图里枝子的走向搭：图上量到的折线反投影到花坛那个进深，再往前后岔开，转过去看也是一棵树。
树身是一束拧在一起的旧烛芯：一股一股的，根上散开，越往上越细，枝梢开叉。"""
import math, numpy as np
import plan as p, kit as k
from plan import A, Part, here
from kit import M, ss, rng, unit, curve, noise1, sweep, tube, lathe, box, rect, circle, flame, plate, rim, resample
from sdfkit import transport, tangents
BIG = dict(c=A(-1.0, 27.5), r=6.0, h=2.45, n=24)         # 中间那只：圆心、半径、高、几格花板
SML = dict(c=A(9.19, 7.06), r=2.72, h=1.83, n=16)        # 右边那只


# ---------- 花坛 ----------
def planter(q):
    """八面、十二面都不如圆的顺：底座、上口是整圈车出来的，坛身一格一格的镂花板。返回 (石头, 花板, 凹底, 每格的摆放)。"""
    r, h, n = q['r'], q['h'], q['n']; s = h / 2.45; m = M(); sides = n if n < 20 else 24; ph = math.pi / sides; o = here(*q['c'])
    m.put(lathe([(r + .52 * s, 0), (r + .52 * s, .20 * s), (r + .46 * s, .25 * s), (r + .30 * s, .26 * s), (r + .30 * s, .40 * s), (r + .24 * s, .48 * s), (r + .12 * s, .56 * s), (r + .10 * s, .64 * s), (r - .20 * s, .64 * s)], sides * 3, ph))
    m.put(lathe([(r - .20 * s, 1.84 * s), (r + .06 * s, 1.84 * s), (r + .09 * s, 1.92 * s), (r + .09 * s, 1.97 * s), (r + .16 * s, 2.06 * s), (r + .24 * s, 2.12 * s), (r + .32 * s, 2.14 * s), (r + .37 * s, 2.20 * s), (r + .37 * s, 2.36 * s), (r + .32 * s, 2.44 * s), (r + .20 * s, 2.45 * s), (r - .5 * s, 2.45 * s)], sides * 3, ph))
    w = 2 * r * math.tan(math.pi / n); a = w / 2; z0, z1 = .62 * s, 1.86 * s; zc = (z0 + z1) / 2; pan, bk = M(), M(); H = []; rr = min(a, (z1 - z0) / 2) * .66
    for j in range(4): b = math.pi / 2 * j; f = flame(rr * .78, rr * .92, 12, (0, rr * .06)); H.append(np.c_[f[:, 0] * math.cos(b) - f[:, 1] * math.sin(b), zc + f[:, 0] * math.sin(b) + f[:, 1] * math.cos(b)])          # 圆花里四朵焰
    for j in range(4): b = math.pi / 4 + math.pi / 2 * j; e = np.arange(8) * math.tau / 8; H.append(np.c_[rr * .62 * math.cos(b) + rr * .13 * np.cos(e), zc + rr * .62 * math.sin(b) + rr * .13 * np.sin(e)])
    for qx in (-1, 1):
        for qz in (-1, 1):                                                                                                  # 四角的卷草
            c0 = A(qx * (a - .14 * s), zc + qz * (z1 - z0) / 2 * .78); f = flame(.16 * s, .40 * s, 9, (0, 0)); b = math.atan2(-c0[0] * .25, (zc - c0[1])) ; H.append(np.c_[c0[0] + f[:, 0] * math.cos(b) + f[:, 1] * math.sin(b), c0[1] - f[:, 0] * math.sin(b) + f[:, 1] * math.cos(b)])
            c1 = A(qx * a * .42, zc + qz * (z1 - z0) / 2 * .80); f = flame(.13 * s, .30 * s, 8, (0, 0)); b = math.atan2(-c1[0], (zc - c1[1]) * -.12); H.append(np.c_[c1[0] - f[:, 0] * math.cos(b) + f[:, 1] * math.sin(b), c1[1] + f[:, 0] * math.sin(b) + f[:, 1] * math.cos(b)])
    y = r * 1.0; pan.put(plate(A([-a, z0], [a, z0], [a, z1], [-a, z1]), H, .10 * s), k.move((0, -y + .10 * s, 0))); e = np.arange(28) * math.tau / 28; pan.put(rim(np.c_[rr * 1.10 * np.cos(e), zc + rr * 1.10 * np.sin(e)], .034 * s, -y + .045 * s, 6)); pan.put(rim(A([-a + .09 * s, z0 + .08 * s], [a - .09 * s, z0 + .08 * s], [a - .09 * s, z1 - .08 * s], [-a + .09 * s, z1 - .08 * s]), .028 * s, -y + .045 * s, 6))
    m2 = M(); m2.put(box((a - .075 * s, -y - .06 * s, z0 - .02), (a + .075 * s, -y + .12 * s, z1 + .02), .025 * s, 1)); m2.put(box((a - .11 * s, -y - .09 * s, z0 - .02), (a + .11 * s, -y + .12 * s, z0 + .12 * s), .02 * s, 1)); m2.put(box((a - .11 * s, -y - .09 * s, z1 - .12 * s), (a + .11 * s, -y + .12 * s, z1 + .02), .02 * s, 1)); pan.put(m2)
    bk.put(lathe([(r - .10 * s, z0 - .05), (r - .10 * s, z1 + .05)], sides * 3, ph)); return m, pan, bk, [o @ here(0, 0, 0, math.tau * i / n) for i in range(n)]


# ---------- 枯树 ----------
def rope(P, R, n, turns=.5, seed=0, sides=7, core=.62, loose=0.0, fine=0, fall=.55):
    """一束拧着的芯：沿 P 走 n 股粗的，缝里再嵌 fine 股细的；半径 R 是整束的粗细。loose：根部散开多少，fall：往上走多远收拢。"""
    g = rng(seed); m = M(); P = np.asarray(P, float); T = tangents(P); U = transport(T, np.cross(T[0], [0, 1, .2])); W = np.cross(T, U); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; R = np.asarray(R, float); m0 = float(R.max())
    if core: m.put(tube(P, R * core, 8, up=(0, 1, 0)))
    def strand(i, th, rho, r, sd): c = P + (rho * np.cos(th))[:, None] * U + (rho * np.sin(th))[:, None] * W; m.put(tube(c, r, sd, up=(0, 1, 0)))
    for i in range(n):
        th = math.tau * (i + g.uniform(-.25, .25)) / n + math.tau * turns * s / L + .55 * noise1(s / m0 * .55, seed * 7 + i); rho = R * (.66 + .16 * noise1(s / m0 * .8 + 9, seed * 3 + i) + loose * np.exp(-s / (m0 * fall))); strand(i, th, rho, R * min(.50, .92 * math.sin(math.pi / max(n, 3)) * g.uniform(.70, 1.25)) * (1 + .22 * noise1(s / m0 * 1.7, seed * 11 + i)), sides)
    for i in range(fine):                                                                                                    # 细股拧得更急，浮在粗股上头
        th = math.tau * (i + g.uniform(-.4, .4)) / fine + math.tau * turns * g.uniform(.6, 2.2) * s / L + .8 * noise1(s / m0 * .8, seed * 13 + i); rho = R * (.90 + .13 * noise1(s / m0 * 1.1 + 5, seed * 17 + i) + loose * np.exp(-s / (m0 * fall))); strand(i, th, rho, R * g.uniform(.07, .17) * (1 + .3 * noise1(s / m0 * 2.1, seed * 19 + i)), 6)
    return m


def knobby(P, seed=0, amp=.06, step=.35):
    """枯枝不走顺溜的弧：每隔一段拐一下。"""
    P = curve(np.asarray(P, float), step=step); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = ss(0, .8, s) ; N = np.stack([noise1(s / (step * 2.1), seed * 5 + a) for a in range(3)], 1); return curve(P + N * amp * w[:, None] * min(1.6, s[-1] / 3 + .4), step=step * .45)


def twig(p0, d, L, r, seed, m, tips, level=2):
    """枝梢：拐两三下，岔开。"""
    g = rng(seed); n = 5; X = [np.asarray(p0, float)]; d = unit(np.asarray(d, float))
    for i in range(n): d = unit(d + g.normal(0, .34, 3) + [0, 0, .06]); X.append(X[-1] + d * L / n * g.uniform(.7, 1.25))
    X = np.array(X); P = curve(X, 14); R = r * np.linspace(1, .30, 14); m.put(tube(P, R, 6, up=(0, 1, 0))); tips.append((P, R))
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


def bones(name):
    """枝子的中线和半径，世界坐标：[(P, R, 股数)]。melt.py 挂蜡也用它。"""
    Y0, kr, L = limbs(name); out = []; sc = (Y0 + p.D) / p.F
    for i, (Q, r, dy, n) in enumerate(L):
        Q = np.asarray(Q, float); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; u = u / u[-1]; big = i == 0; Y = Y0 + dy * u ** .85 + (0 if big else .0); P = np.stack([p.world(x, y, yy) for (x, y), yy in zip(Q, Y)]); K = knobby(P, i + (3 if name == '中' else 40), (.17 if big else .13) * (1 if name == '中' else .55), (1.1 if big else .8) if name == '中' else (.62 if big else .45))
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K, axis=0), axis=1))]; out.append((K, np.interp(t / t[-1], s / s[-1], np.asarray(r, float) * sc * kr * (1 if big else .72)), n))
    return out


def tree(name):
    m = M(); tips = []; g = rng(5 if name == '中' else 6); sc = (limbs(name)[0] + p.D) / p.F
    for i, (P, R, n) in enumerate(bones(name)):
        if i == 0: m.put(rope(P, R, n, .55, 1, 12, .56, .42, 34, 1.15))
        else: m.put(rope(P, R, max(3, n), g.uniform(.4, 1.1) * g.choice([-1, 1]), 10 + i, 7, .66, 0, 4 + 2 * n)) if n > 1 else m.put(tube(P, R, 7, up=(0, 1, 0)))
        T = tangents(P); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        for j in range(2 if i else 3): a = g.uniform(.55, .98); q = min(len(P) - 1, int(a * len(P))); d = unit(T[q] * .7 + g.normal(0, .55, 3) + [0, 0, .35]); twig(P[q], d, g.uniform(.5, 1.25) * (1.35 if name == '中' else .72), max(R[q] * .42, .016 if name == '右' else .03), 100 * i + j, m, tips, 1 if name == '中' else 2)
        if i: twig(P[-1], T[-1], (1.0 if name == '中' else .55), R[-1], 900 + i, m, tips, 1)
    P, R, _ = bones(name)[0]; h = (BIG if name == '中' else SML)['h']; i = int(np.argmin(np.abs(P[:, 2] - h))); c = A(*P[i, :2], h); R = R[i:]; n = 19                                                                              # 露出来的根
    for i in range(n):
        a = math.tau * (i + g.uniform(-.3, .3)) / n; L = R[0] * g.uniform(1.15, 1.7); e = A(math.cos(a), math.sin(a), 0); w = A(-e[1], e[0], 0) * R[0] * g.uniform(-.25, .25); X = curve(np.stack([c + e * R[0] * .20 + [0, 0, R[0] * g.uniform(1.2, 2.1)], c + e * R[0] * .62 + [0, 0, R[0] * .72], c + e * R[0] * .90 + [0, 0, R[0] * .30], c + e * R[0] * 1.12 + w + [0, 0, R[0] * .05], c + e * L + w * 1.6 + [0, 0, -.22 * R[0]]]), 16); m.put(rope(X, R[0] * np.linspace(.20, .05, 16), 3, .6, 70 + i, 7, .6, 0, 4))
    return m


# ---------- 幽灵百合 ----------
def petal(L, W, b0, b1, cup, seed=0, nu=15, nv=9):
    """一片瓣：从花心出去，角度从 b0（贴着花轴）弯到 b1（往后翻），两边兜起来。局部：花轴 +z，瓣朝 +x。"""
    g = rng(seed); u = np.linspace(0, 1, nu); b = np.radians(b0 + (b1 - b0) * u ** 1.25); d = L / (nu - 1); x = np.r_[0, np.cumsum(np.sin((b[1:] + b[:-1]) / 2) * d)] + L * .03; z = np.r_[0, np.cumsum(np.cos((b[1:] + b[:-1]) / 2) * d)]; w = W * 1.62 * (u + .02) ** .66 * np.clip(1 - u, 0, 1) ** .66 * (1 - .15 * u) + .012 * L * (1 - u); v = np.linspace(-1, 1, nv)
    N = np.c_[-np.cos(b), np.sin(b)]; ph = g.uniform(0, 6); off = cup * (v[None] ** 2) * w[:, None] * (1 - .55 * u[:, None]) - .055 * W * np.exp(-(v[None] / .16) ** 2) * np.sin(np.pi * np.clip(u, 0, 1))[:, None] + .045 * W * np.sin(u[:, None] * 9 + ph) * v[None] ** 3
    X = np.stack([x[:, None] + N[:, 0:1] * off, w[:, None] * v[None], z[:, None] + N[:, 1:2] * off], -1); return k.grid(X[:, ::-1])


def lily(D, open_=1.0, seed=0):
    """一朵：外三片窄、里三片宽，六根花丝顶着花药，中间一根花柱。返回 (瓣, 蕊)。D 花盘直径（米）。"""
    g = rng(seed); m, s = M(), M(); L = D * .60
    for i in range(6): wide = i % 2 == 0; a = math.tau * i / 6 + g.normal(0, .07); m.put(petal(L * (1.0 if wide else .96) * g.uniform(.94, 1.05), L * (.47 if wide else .34), 24 + 8 * (1 - open_), (112 if wide else 122) * open_ + 40 * (1 - open_) + g.normal(0, 7), .30, seed * 6 + i), k.move((0, 0, 0 if wide else -.012 * D), 1, a))
    for i in range(6): a = math.tau * (i + .5) / 6 + g.normal(0, .1); e = A(math.cos(a), math.sin(a), 0); X = curve(np.stack([[0, 0, .0], e * L * .10 + [0, 0, L * .28], e * L * .26 + [0, 0, L * .50 * g.uniform(.9, 1.1)]]), 8); s.put(tube(X, D * .0075, 5, up=(e[1], -e[0], .01))); s.put(lathe([(0, -.036 * D), (.014 * D, -.020 * D), (.014 * D, .020 * D), (0, .036 * D)], 6), k.move(X[-1], 1, a, 1.1))
    X = curve(A((0, 0, 0), (.02 * D, 0, .20 * D), (.05 * D, .01 * D, .37 * D)), 8); s.put(tube(X, D * .010, 6, up=(0, 1, 0))); s.put(lathe([(0, 0), (.022 * D, .006 * D), (.026 * D, .018 * D), (0, .030 * D)], 6), k.move(X[-1])); m.put(lathe([(.012 * D, -.34 * D), (.028 * D, -.20 * D), (.060 * D, -.04 * D), (.075 * D, .03 * D)], 10)); return m, s


# 图上的花：(x, y, 直径像素, 离树心多远（负是朝镜头）, 朝向：往右偏几度、往上抬几度, 开了几成)
FLOWERS = {'中': [(672, 385, 78, -3.6, 8, 14, 1), (598, 412, 66, -4.0, -14, 6, 1), (546, 398, 60, -3.4, -24, 22, 1), (512, 374, 46, -3.0, -34, 36, .9), (692, 284, 58, -1.8, 10, 18, 1), (560, 288, 46, -1.6, -20, -46, .8), (750, 414, 54, -3.4, 24, 18, 1), (574, 500, 62, -5.0, -16, 38, 1), (704, 470, 44, -4.4, 30, 8, .9), (628, 470, 40, -4.6, -4, -8, .8), (640, 330, 44, 2.6, 160, 20, 1), (560, 380, 60, 3.2, 200, 24, 1), (735, 400, 62, 3.4, 150, 20, 1), (655, 440, 70, 3.8, 180, 8, 1)],
           '右': [(1095, 418, 104, -1.75, -4, 6, 1), (1146, 184, 74, -.55, 16, 30, 1), (1036, 214, 66, -.75, -22, 30, 1), (980, 290, 62, -.95, -20, 36, 1), (926, 344, 52, -1.25, -34, 26, 1), (1186, 468, 68, -1.35, 30, 12, 1), (1044, 474, 58, -1.45, -30, 14, 1), (1192, 418, 54, -.8, 36, 32, 1), (1014, 530, 56, -1.9, -38, 34, 1), (1126, 248, 34, -.5, 10, -30, .55), (1140, 330, 62, 1.0, 150, 25, 1), (1060, 400, 80, 1.5, 190, 15, 1), (1150, 470, 60, 1.7, 160, 20, 1)]}


def flowers(name):
    """每朵的位置、朝向、大小（世界坐标）：[(中心, 朝向基 3×3 行向量, 直径, 开几成)]。"""
    Y0 = limbs(name)[0]; out = []
    for x, y, d, dy, yaw, pit, o in FLOWERS[name]: q = p.world(x, y, Y0 + dy); a, b = math.radians(yaw), math.radians(pit); f = A(math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)); ex = unit(np.cross((0, 0, 1), f)); out.append((q, np.stack([ex, np.cross(f, ex), f]), 1.12 * d * (Y0 + dy + p.D) / p.F, o))
    return out


def parts():
    P = {}
    for n, q in (('中', BIG), ('右', SML)):
        m, pan, bk, at = planter(q); P[f'花坛_{n}_石'] = Part('花坛', [(m, '雕花')], [here(*q['c'])]); P[f'花坛_{n}_花板'] = Part('花坛', [(pan, '雕花')], at); P[f'花坛_{n}_凹底'] = Part('花坛', [(bk, '凹底')], [here(*q['c'])]); P[f'枯树_{n}'] = Part('枯树', [(tree(n), '枯木')]); a, b, st = M(), M(), M(); g = rng(9); B = bones(n)
        allp = np.vstack([x[0] for x in B]); allr = np.concatenate([x[1] for x in B])
        for i, (c, E, D, o) in enumerate(flowers(n)):
            u, v = lily(D, o, i + (0 if n == '中' else 50)); sp = g.uniform(0, 1); cs, sn = math.cos(sp), math.sin(sp); X = np.stack([E[0] * cs + E[1] * sn, -E[0] * sn + E[1] * cs, E[2]]); f = k.frame(c, *X); a.put(u, f); b.put(v, f)
            tail = c - E[2] * D * .30; j = np.argmin(np.linalg.norm(allp - tail - [0, 0, -.6 * D], axis=1)); e = allp[j]; mid = (tail + e) / 2 - E[2] * D * .12 + [0, 0, -.10 * D]; X = curve(np.stack([c - E[2] * D * .16, tail, mid, e]), 16); st.put(rope(X, np.linspace(.030, .045, 16) * D, 3, .7, 300 + i, 6, .6))
        P[f'百合_{n}'] = Part('百合', [(a, '花瓣'), (b, '花蕊')]); P[f'花梗_{n}'] = Part('百合', [(st, '枯木')])
    return P
