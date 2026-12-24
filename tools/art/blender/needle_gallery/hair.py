"""风里的黑线：从破掉的花格上被扯出去，一把一把往廊外、往回飘；右边顶上垂下来几根；还有几根横拉在两排柱子之间。
近处这几把照图上的走势摆：给出图上的折线和两头离镜头多远，反投影回去。远处每间再随便长几把。"""
import math

import numpy as np

import plan as p
import kit as k
from forms import Part
from kit import M, A, rng, tube, curve, noise1, unit

# (图上的折线, 起头多远, 收尾多远, 几根, 散开多宽(米), 粗(米))
BUNDLES = [
    ([(530, 226), (484, 205), (400, 150), (290, 92), (165, 38), (60, -30), (-20, -90), (-240, -230)], 17.3, 8.6, 44, 1.15, .0135),
    ([(520, 214), (478, 175), (405, 105), (345, 45), (300, -30), (250, -130)], 17.3, 12.0, 18, .60, .0120),
    ([(530, 300), (480, 290), (380, 262), (250, 205), (120, 160), (-60, 100), (-330, 40)], 17.3, 8.4, 42, .95, .0130),
    ([(530, 360), (484, 350), (370, 322), (240, 292), (110, 240), (-60, 195), (-300, 130)], 17.3, 9.0, 26, .85, .0110),
    ([(530, 420), (484, 415), (400, 392), (270, 372), (130, 348), (-60, 306), (-330, 250)], 17.3, 8.2, 42, .72, .0130),
    ([(530, 470), (486, 462), (390, 446), (260, 432), (110, 402), (-60, 390), (-300, 340)], 17.3, 8.8, 22, .80, .0100),
    ([(530, 500), (488, 498), (380, 490), (240, 492), (100, 470), (-60, 484), (-320, 440)], 17.3, 8.4, 24, .62, .0100),
]
# 右边垂下来的：(图上的折线, 多远, 粗)
HANGING = [([(1034, -30), (1033, 120), (1040, 260), (1031, 345)], 9.5, .0065), ([(1046, -30), (1041, 90), (1046, 210), (1036, 300)], 9.3, .0055), ([(1078, -30), (1072, 130), (1060, 250), (1078, 400)], 8.8, .0065), ([(1088, -30), (1090, 110), (1078, 240), (1090, 380), (1096, 430)], 8.8, .0060),
           ([(1070, -30), (1066, 150), (1072, 300), (1092, 442)], 9.0, .0050), ([(1100, 60), (1098, 200), (1102, 330), (1120, 436)], 8.4, .0055), ([(1098, 160), (1112, 270), (1108, 360), (1126, 448)], 8.4, .0050), ([(1062, 60), (1050, 190), (1056, 330), (1076, 420)], 9.0, .0045)]
# 横拉在廊里的：(图上的折线, 起头多远, 收尾多远, 几根, 散开, 粗)
ACROSS = [([(588, 296), (660, 372), (745, 410), (830, 402), (905, 366), (962, 330)], 18.0, 18.0, 7, .30, .0070), ([(560, 268), (640, 352), (720, 396), (800, 408), (862, 408)], 17.4, 28.0, 5, .26, .0060), ([(960, 332), (1010, 300), (1060, 262), (1118, 208)], 17.0, 12.0, 11, .60, .0060), ([(612, 330), (680, 430), (742, 452), (800, 436), (838, 380)], 27.0, 27.0, 5, .40, .0070)]


def back(Q, d0, d1, n):
    """图上的折线反投影成空间里的曲线；离镜头多远沿路匀着变。"""
    C = curve(np.asarray(Q, float), n)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    d = d0 + (d1 - d0) * s / s[-1]
    c = p.PIC
    return c.at + c.fwd * d[:, None] + c.right * ((C[:, 0] - c.cx) * d / c.f)[:, None] + A(0, 0, 1) * ((c.cy - C[:, 1]) * d / c.f)[:, None]


def sheaf(C, n, spread, r, seed, both=False):
    """一把线，像被风扯乱的头发。几绺粗的定走势，绺里互相绕着；多半是细的，从绺上散出来，各走各的方向，还打着弯；粗的半路上又劈出几根短的。
    C：这把线大体的走势，从破花格上好几处出来，越远越散。both：两头都收拢。返回 (黑的, 灰的)：细的在风里看着是灰的。"""
    m, q_, g = M(), M(), rng(seed)
    N = len(C)
    t = np.linspace(0, 1, N)
    T = unit(np.gradient(C, axis=0))
    U = unit(np.cross(T, A(0, 0, 1)))
    W = np.cross(U, T)
    s = (np.sin(math.pi * t) ** .8 * .8 + .10 if both else .30 + .70 * t ** 1.1) * spread
    wave = lambda f, i, a: a * (noise1(t * f + i * 7.3, seed + i) * .65 + .35 * noise1(t * f * 2.7 + i * 3.1, seed + 40 + i))
    locks = []
    for c in range(max(3, n // 6)):
        a, q = g.uniform(0, 2 * math.pi), g.uniform(.10, 1) ** .7
        locks.append((q * math.cos(a) * s * .6 + wave(g.uniform(2, 4), c, .24 * spread) * (.3 + t), q * math.sin(a) * s + wave(g.uniform(2, 4), c + 50, .26 * spread) * (.3 + t)))
    end = lambda k0, k1, a0: max(a0 + 6, int(g.uniform(k0, k1) * N))

    def put(x, y, w, a0, a1, grey):
        P = (C + U * x[:, None] + W * y[:, None])[a0:a1]
        u = np.linspace(0, 1, len(P))
        (q_ if grey else m).put(tube(P, .82 * w * np.interp(u, [0, .08, .7, 1], [.7, 1, .85, .30] if not both else [1, 1, 1, 1]), 4, caps=False))
    for i in range(int(n * 1.5)):
        x, y = locks[int(len(locks) * g.random() ** 1.3)]
        e, a = g.uniform(.2, 1) * (.015 + .09 * spread * (.25 + t)), g.uniform(0, 2 * math.pi) + g.uniform(-5, 5) * t                    # 绺里互相绕
        x, y = x + e * np.cos(a), y + e * np.sin(a)
        if g.random() < .30:                                                                     # 粗的，跟着绺走
            a0 = 0
            a1 = N if both else end(.75, 1, 0)
            put(x, y, r * g.uniform(.55, 1.0), a0, a1, False)
            if not both and g.random() < .7:                                                     # 半路劈出一根短的
                b0 = int(g.uniform(.15, .7) * N)
                f = np.maximum(t - t[b0], 0)
                put(x + g.normal(0, .9) * f ** 1.2 * spread, y + g.normal(-.2, 1.1) * f ** 1.2 * spread, r * .34, b0, min(N, b0 + int(g.uniform(.15, .4) * N) + 5), True)
            continue
        b, k_ = g.uniform(0, .55), g.normal(0, .75, 2)                                           # 细的，散出去
        f = np.maximum(t - b, 0) ** 1.25 * spread * (0 if both else 1)
        x, y = x + k_[0] * f + wave(g.uniform(3, 7), i, .09 * spread) * (.4 + t), y + (k_[1] - .20) * f * 1.5 + wave(g.uniform(3, 7), i + 90, .15 * spread) * (.4 + t)
        put(x, y, r * g.uniform(.24, .44), 0, N if both else end(.4, 1, 0), g.random() < .62)
    return m, q_


def far(i, side, seed):
    """里头每间的破口上也飘出一两把：往廊外、往回（-X）吹。"""
    g = rng(seed)
    x = p.PIERS[i] - g.uniform(.2, 1.4)
    o = A(x, side * (p.PIER_OUT + g.uniform(.1, 1.0)), g.uniform(3.5, 9.5))
    L = g.uniform(5, 9)
    d = A(-g.uniform(.5, 1.0), side * g.uniform(.5, 1.0), g.uniform(-.05, .30))
    t = np.linspace(0, 1, 5)[:, None]
    C = curve(o + d * L * t + A(0, 0, 1) * (.09 * L * np.sin(t * 3.0 + g.uniform(0, 2))), 14)
    return sheaf(C, int(g.uniform(7, 14)), g.uniform(.5, 1.0), .010, seed)


def parts():
    P = {}
    for j, (Q, d0, d1, n, w, r) in enumerate(BUNDLES):
        P[f'黑线_{j + 1}'] = Part('线', list(zip(sheaf(back(Q, d0, d1, 34), n, w, r, 100 + j), ('黑线', '灰线'))))
    m = M()
    for j, (Q, d, r) in enumerate(HANGING):
        C = back(Q, d, d, 22)
        t = np.linspace(0, 1, 22)
        m.put(tube(C + np.c_[.05 * noise1(t * 4, j), .03 * noise1(t * 7, j + 5), 0 * t], r, 4, caps=False))
        for e in range(3):                                                                       # 梢上再分出几根细的
            a = 10 + 3 * e
            D = C[a:].copy()
            u = np.linspace(0, 1, len(D))
            D += np.c_[0 * u, (-1) ** e * .22 * u ** 1.3, .10 * u]
            m.put(tube(D, r * .6 * np.linspace(1, .4, len(D)), 4, caps=False))
    P['黑线_垂'] = Part('线', [(m, '黑线')])
    for j, (Q, d0, d1, n, w, r) in enumerate(ACROSS):
        P[f'黑线_横{j + 1}'] = Part('线', list(zip(sheaf(back(Q, d0, d1, 26), n, w, r, 200 + j, j != 2), ('黑线', '灰线'))))
    for i in range(1, len(p.PIERS) - 1):
        for s in (1, -1):
            if i == 1 and s == 1:
                continue
            m, q = M(), M()
            for e in range(2 if i < 5 else 1):
                a, b = far(i, s, 300 + 20 * i + 3 * s + e)
                m.put(a)
                q.put(b)
            P[f'黑线_{"左" if s > 0 else "右"}{i + 1}'] = Part('线', [(m, '黑线'), (q, '灰线')])
    return P


if __name__ == '__main__':
    n = 0
    for a, q in parts().items():
        c = sum(len(m.arrays()[1]) * 2 for m, _ in q.meshes)
        n += c
        print(a, c)
    print(n)
