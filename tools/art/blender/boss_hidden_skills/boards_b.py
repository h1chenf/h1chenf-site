"""后十个技能的分镜：每个换一种演法。每招三格，函数名就是图名。

    python boards_b.py lo B1a B1b    # lo 出小图看构图；不写名字就全出
    python boards_b.py               # 1120×700，出在 out/

01 越缝越重  02 抽走海平线  03 天上下针  04 倒带  05 三个档  06 假屋  07 老相识  08 灭火  09 裁画面  10 走马灯
（页面上接着前十个排，是 11–20）
"""
import sys
import time

import numpy as np

from forms import *  # noqa: F401,F403


# ================================================================ 11 越缝越重：样子一路变
def loose(s, box, n, seed=4, k=1.):
    """散在半空的壳。box = (x0, x1, z0, z1)，回每块在哪。"""
    g, o = np.random.default_rng(seed), []
    for i in range(n):
        a = np.array([box[0] + (box[1] - box[0]) * ((i + g.random()) / n), g.uniform(-.1, .7), g.uniform(box[2], box[3])])
        s.piece(LOOSE[i % len(LOOSE)], a, tuple(g.uniform(-70, 70, 3)), k * g.uniform(.9, 1.1))
        o.append(a)
    return np.array(o)


def pull(c, s, P, to, seed=3, sag=.10):
    """每块壳上拴着一根线，另一头都在他背上。"""
    g = np.random.default_rng(seed)
    for a in P:
        b = np.asarray(to, float) + [g.normal(0, .05), 0, g.normal(0, .14)]
        m = (a + b) / 2 - [0, 0, sag * np.linalg.norm(a - b) * g.uniform(.2, 1.)]
        q = s.px(smooth_path([a, m, b], 40))
        c.line(q, 1.7 * Q, INK, .95, (1, 1), taper=False)
        c.line(q - [0, .8 * Q], .7 * Q, (176, 180, 186), .4, (1, 1), taper=False)
    return c


def B1a():
    """壳全脱下来拖在线上，只剩一道黑影，几乎只看得见刀光。"""
    for i, (n, x) in enumerate((("砍", -1.9), ("穿", .05))):
        solo("B1a_%d" % i, .3, 9.8, lambda s: s.hid(n, (x, .2, 0), only="影", ring=False, fire=0))
    s = shot(.3, 9.8)
    P = loose(s, (-4.4, .2, .5, 2.5), 17, 6)
    s.hid("刺", (1.95, 0, 0), only="影", ring=False, fire=0)
    p = s.last.copy()
    s.hero("架紧", (3.85, 0, 0))
    c = go(s, "B1a", x0=.6)
    pull(c, s, P, p[6] - [.25, 0, 0])
    c.ghost("B1a_0", .42, (22, 23, 26), .8, 2.2, smear=-90 * Q)
    c.ghost("B1a_1", .60, (18, 19, 22), .7, 1.6, smear=-70 * Q)
    rip(c, s, 1.95, .5)
    rip(c, s, 3.85, .45)
    c.raw("B1a")
    X = smooth_path([(-3.2, 0, 1.9), (-1.0, 0, .72), (-.3, 0, 1.5), (1.2, 0, .62), (2.2, 0, .86), (3.3, 0, .80)], 120)
    c.streak(s.px(X), 6, 22 * Q, 2.8 * Q, a=.95)
    clash(c, s, p[3], 50, 20, 30)
    fin(c, "B1a")


def B1b():
    """每砍一刀，飞回来一批壳缝到身上。"""
    X = (("穿", -4.7, (), .72), ("斜砍", -2.35, ("臂",), .84), ("撩", .35, ("臂", "胸", "腿"), .93))
    for i, (n, x, w, a) in enumerate(X):
        solo("B1b_%d" % i, .5, 12.6, lambda s: s.hid(n, (x, .3 - .1 * i, 0), off=wear(*w), ring=False), .84)
    s = shot(.5, 12.6, .84)
    P = loose(s, (-4.4, 2.2, 1.9, 3.4), 15, 11)
    s.hid("砍", (3.15, -.1, 0), off=wear("臂", "胸", "腿", "头", "衣"), ring=False)
    p = s.last.copy()
    s.hero("架", (5.45, 0, 0))
    c = go(s, "B1b", x0=.2)
    pull(c, s, P, p[6] - [.1, 0, -.1], sag=.05)
    for i, (n, x, w, a) in enumerate(X):
        flipw(c, "B1b_%d" % i, s.gy, .36 * a)
        c.raw("B1b_%d" % i, a)
        rip(c, s, x + .1, .5, a=.5)
    rip(c, s, 3.2, .6)
    c.raw("B1b")
    for o, r, a0, a1, w in (((-4.4, .9), 1.35, 150, -10, 1.6), ((-2.0, 1.0), 1.4, 110, -48, 2.2), ((.7, .95), 1.45, -60, 64, 2.8), ((3.3, 1.1), 1.5, 128, -4, 3.6)):
        c.streak(swing(s, o, r, a0, a1), 5, (14 + 6 * w) * Q, w * Q, a=.85)
    fin(c, "B1b")


def B1c():
    """壳全满了，最后一剑砸下去，整片海跟着晃。这是重手，影穿。"""
    through("B1c_影", .4, 10.6, 1.55, gy=.80)
    s = shot(.4, 10.6, .80)
    s.hid("劈到底", (.35, 0, 0))
    p = s.last.copy()
    s.hero("穿", (-2.15, -.3, 0))
    far = lambda x: 3.6 * np.exp(-((x - 4.6) / 1.5) ** 2) + 3.0 * np.exp(-((x + 5.2) / 1.6) ** 2) + .5
    c = go(s, "B1c", x0=.2, dim=.9, back=lambda c: swell(c, s, 2.2, far, lean=.45, seed=8, curls=7, drops=150, a=.95))
    c.raw("B1c")
    trail(c, s, "B1c_影", -2.6)
    o = (p[6][0] - .55, p[6][2] + .05)
    c.streak(swing(s, o, 1.6, 122, -32), 7, 36 * Q, 3.6 * Q, a=.95)
    crack(c, s.px([p[3][0], -.1, 0]), 230 * Q, 9, 4, (244, 242, 236), .16, .75, 3. * Q)
    jets(c, s, p[3][0] + .1, .8, 1.5, 30, 5, back=False, a=.8)
    swell(c, s, -1.7, lambda x: .9 * np.exp(-((x - 4.6) / 1.4) ** 2) + .9 * np.exp(-((x + 4.4) / 1.3) ** 2), lean=.3, seed=18, curls=3, drops=90, a=.95, refl=0)
    c.im = quake(c.im, -4.2).convert("RGBA")
    fin(c, "B1c", .42)


# ================================================================ 12 抽走海平线：留白
def B2a():
    """两根手指捏住天边那道亮线，往外抽。"""
    s = shot(.3, 8.4)
    s.hid("捏线", (-2.0, 0, 0))
    p = s.last.copy()
    s.hero("架", (2.55, 0, 0))
    q0 = s.px(p[2] + [.10, -.1, .02])

    def back(c):
        x = np.linspace(0, 1, W)[None] + .05 * noise((H, W), ((5, 5), (12, 12)), 4)
        c.im = blend(c.im, void(W, H), 1 - ease(x, .34, .98)).convert("RGBA")
    c = go(s, "B2a", x0=1.0, back=back, mirror=.35)
    hy = horizon(s)
    rip(c, s, 2.55, .5, a=.4)
    c.raw("B2a")
    x = np.linspace(q0[0], W * 1.02, 160)
    u = (x - q0[0]) / (W * .80 - q0[0])
    y = hy + (q0[1] - hy) * (1 - ease(u, 0, 1)) + 26 * Q * np.sin(np.clip(u, 0, 1) * np.pi) ** 2
    glowline(c, np.stack([x, y], 1), 3.6)
    t = np.linspace(0, 1, 120)                                # 抽出来那一截，松着往下堆
    k = np.stack([q0[0] - 10 * Q + (18 + 46 * t) * Q * np.sin(t * 15) - 26 * Q * t, q0[1] + (s.gy - q0[1]) * (t * 1.03) + 10 * Q * np.cos(t * 15)], 1)
    glowline(c, np.vstack([[q0], k]), 2.6, .9)
    bead(c, q0, 8)
    fin(c, "B2a", .22)


def B2b():
    """天海都没了，只剩两个人和一根线。线贴着地扫过来。"""
    s = shot(.5, 9.4, .74)
    s.hid("抡线", (-2.65, 0, 0))
    p = s.last.copy()
    s.hero("跃", (1.15, 0, .82))
    c = gov(s, "B2b", void(W, H))
    h = p[2] + [.05, 0, 0]
    K = np.array([h, h + [1.0, 0, -.42], (.6, 0, .22), (2.6, 0, .16), (4.2, 0, .42), (5.6, 0, 1.25)])
    for k in range(6, 0, -1):                                 # 刚才还在上头，一路扫下来
        a = np.radians(7.5 * k)
        R = (K - h) @ np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]) + h
        c.line(s.px(smooth_path(R, 90)), 1.7 * Q, (255, 240, 214), .34 * (1 - k / 7.5), (.2, 1), taper=False)
    c.raw("B2b")
    glowline(c, s.px(smooth_path(K, 140)), 4.)
    fin(c, "B2b", .16)


def B2c():
    """线弹回去，天和海又合上了。弹回来那下是重手，迎着线影穿。"""
    through("B2c_影", .2, 9.4, 2.35, gy=.78)
    s = shot(.2, 9.4, .78)
    s.hid("甩出去", (-2.95, 0, 0))
    p = s.last.copy()
    s.hero("穿", (.05, -.2, 0))
    s.floor()
    s.lit()
    s.out("B2c")
    P = plate(s, .9)
    hy = int(horizon(s))
    x = np.arange(W) / W
    gap = H * (.50 * ease(x, .30, 1.06) ** 1.25)
    a = np.asarray(P).astype(np.float32)
    v = np.asarray(void(W, H, (132, 129, 124), (150, 146, 139))).astype(np.float32)
    Y = np.arange(H, dtype=np.float32)[:, None]
    X = np.repeat(np.arange(W, dtype=np.float32)[None], H, 0)
    up = cv2.remap(a, X, np.clip(Y + gap[None] * .62, 0, H - 1).astype(np.float32), cv2.INTER_LINEAR)
    dn = cv2.remap(a, X, np.clip(Y - gap[None] * .38, 0, H - 1).astype(np.float32), cv2.INTER_LINEAR)
    e0, e1 = hy - gap * .62, hy + gap * .38
    m0, m1 = np.clip(e0[None] - Y, 0, 1)[..., None], np.clip(Y - e1[None], 0, 1)[..., None]
    c = Comp(Image.fromarray((up * m0 + dn * m1 + v * (1 - m0 - m1)).astype(np.uint8), "RGB"))
    flipw(c, "B2c", s.gy, .4)
    xs = np.arange(0, W, 4)
    for e in (e0, e1):
        glowline(c, np.stack([xs, e[xs]], 1), 2.0, .75)
    rip(c, s, -2.9, .55)
    c.raw("B2c")
    h = p[2] + [.12, 0, .02]
    K = np.array([h, h + [.7, 0, -.55], (-.6, 0, .50), (1.0, 0, .55), (2.4, 0, .95)])
    q = s.px(smooth_path(K, 90))
    e = np.array([W * .82, hy + (e1[int(W * .82)] - hy) * .1])
    q = np.vstack([q, arc(q[-1], e, -14 * Q, 40)[1:]])
    for k in range(4):
        c.line(q + [0, (k + 1) * 7 * Q], 1.6 * Q, (255, 240, 214), .30 - .06 * k, (.1, 1), taper=False)
    glowline(c, q, 4.)
    gust(c, s, -.2, 3.8, (1.15, .8), n=4, a=.5, spread=24)
    trail(c, s, "B2c_影", -1.4)
    fin(c, "B2c", .3)


# ================================================================ 13 天上下针：大小颠倒
def cable(s, K, r=.13):
    return rope(s, K, r, 1.0)


def B3a():
    """海里那种石柱，其实是一根针。它从天上扎下来。"""
    s = shot(.6, 25.5, .85)
    tip = (4.2, -.35)
    e = needle(s, tip, 94., 12.4, .44, (10.3, 1.9, .46))
    s.hid("捏线", (-9.6, 0, 0), ring=True)
    p = s.last.copy()
    s.hero("跑", (.6, 0, 0), mirror=True)
    cable(s, [e + [0, -.35, 0], e + [-1.6, -.5, -.9], e + [-5.0, -.4, -5.2], (-4.6, 0, 3.2), (-7.4, 0, 1.0), p[2] + [.3, 0, -.05], p[2]])
    cable(s, [e + [0, .35, 0], e + [1.0, .3, .9], e + [3.4, .4, 4.2]])
    c = go(s, "B3a", x0=-.4, floor=(-6, 14.))
    jets(c, s, 4.2, 1.5, 5.2, 60, 5, lean=.34)
    rip(c, s, 4.2, 2.6, 5, .8)
    c.raw("B3a")
    jets(c, s, 4.2, 1.5, 3.8, 34, 6, back=False, a=.85, lean=.4)
    swell(c, s, -1.6, lambda x: 1.0 * np.exp(-((x - 7.0) / .9) ** 2) + 1.0 * np.exp(-((x - 1.6) / .9) ** 2), lean=.2, seed=9, curls=3, drops=60, a=.95, refl=0)
    for k in range(5):
        x = 4.2 + (k - 2) * .8
        c.streak(s.px(np.stack([np.full(30, x + .3), np.full(30, .5), np.linspace(16., 12.6, 30)], 1)), 2, 9 * Q, 2.2 * Q, a=.45, seed=k)
    fin(c, "B3a", .4)


def B3b():
    """一针一针，从左缝到右。"""
    s = shot(.6, 25.5, .85)
    e = needle(s, (8.3, .7), 66., 12.4, .44, (10.3, 1.9, .46))
    s.hid("捏线", (-10.6, 0, 0))
    p = s.last.copy()
    s.hero("上冲", (1.05, -.2, 0), mirror=False)
    H_ = [(-8.6, -6.2), (-4.0, -1.4), (3.6, 6.4)]
    for a, b in H_:
        m = (a + b) / 2
        cable(s, [(a, .1, -.5), (a + .25, .05, .12), (m, 0, .34), (b - .25, .05, .12), (b, .1, -.5)], .15)
    cable(s, [p[2], (-9.7, 0, .7), (-8.6, .1, -.4)])
    cable(s, [(7.7, .1, -.5), (8.0, .1, .9), e * .5 + [4.0, .2, 1.4], e + [-.5, .3, -.4], e + [0, .3, 0]])
    c = go(s, "B3b", x0=-.4, floor=(-6, 14.))
    for a, b in H_ + [(7.7, 8.3)]:
        for x in (a, b):
            rip(c, s, x, .9, 4, .8)
    c.raw("B3b")
    for a, b in H_:
        for x in (a, b):
            splash(c, s.px([x, -.3, 0]), 34 * Q, 26, seed=int(abs(x) * 10), side=1.2)
    splash(c, s.px([8.3, -.3, 0]), 110 * Q, 110, seed=9, side=1.0, up=1.4)
    g = np.random.default_rng(4)                              # 针上往下淌的水
    hair(c, [(s.px(np.array([[x, -.4, z], [x + .02, -.4, z - l * .5], [x + .02, -.4, z - l]])), 1.6 * Q, .8) for x, z, l in ((8.3 + (z - .7) * .445 + g.normal(0, .3), z - .5, g.uniform(.5, 1.6)) for z in g.uniform(1.5, 10., 40))])
    fin(c, "B3b", .4)


def B3c():
    """一拽线，海面皱成一道道褶子，往他脚下收。这是重手，从头一道褶子里影穿出来。"""
    through("B3c_影", -.6, 15.5, -1.05, .25, gy=.80, pose="跃斩")
    s = shot(-.6, 15.5, .80)
    s.hid("拽线", (-5.9, 0, 0))
    p = s.last.copy()
    s.hero("跃斩", (-3.15, -.1, .30))
    K = [p[2], (-4.9, 0, 1.75), (-3.4, .6, 2.15), (-1.4, .8, 1.5), (1.0, .8, 1.95), (3.4, .8, 1.3), (6.0, .8, 2.2), (8.0, .8, 2.7)]
    cable(s, K, .11)
    pk = lambda ph, h: (lambda x: h * np.clip((x + 3.3) / 2.2, 0, 1) * (.06 + .94 * np.abs(np.sin((x + ph) * np.pi / 2.35)) ** 3.2))

    def back(c):
        swell(c, s, 3.4, pk(.6, 3.7), lean=-.55, seed=5, curls=9, drops=60, a=.92, lum=.80)
        swell(c, s, 1.5, pk(-.3, 3.1), lean=-.55, seed=7, curls=9, drops=70, a=.95, lum=.92)
    c = go(s, "B3c", x0=.2, back=back)
    c.raw("B3c")
    swell(c, s, -1.6, pk(.9, 1.35), lean=-.6, seed=17, curls=7, drops=120, a=.97, refl=0)
    trail(c, s, "B3c_影", -1.3, .7)
    splash(c, s.px([-2.2, -.3, .9]), 90 * Q, 90, seed=8, side=1.6, up=1.0)
    fin(c, "B3c", .4)


# ================================================================ 14 倒带
def B4a():
    """他倒着走回去，刚才劈出去的剑气全掉头往回飞。"""
    X = (("斜砍", .15, .50), ("撩", 1.05, .34), ("刺", 2.0, .20))
    for i, (n, x, a) in enumerate(X):
        solo("B4a_%d" % i, .2, 10.4, lambda s: s.hid(n, (x, .25, 0)))
    s = shot(.2, 10.4)
    s.hid("倒走", (-1.95, 0, 0))
    p = s.last.copy()
    s.hero("低头", (3.35, -.05, 0), mirror=False)
    c = go(s, "B4a", x0=.4)
    for i, (n, x, a) in list(enumerate(X))[::-1]:
        c.ghost("B4a_%d" % i, a, (216, 214, 208), .30, 1.2, smear=46 * Q)
    rip(c, s, -1.9, .55)
    rip(c, s, 3.35, .5)
    c.raw("B4a")
    moon(c, s.px([5.0, -.2, 1.40]), 118 * Q, 180., 84, .22, seed=4, feather=1.0)
    moon(c, s.px([.55, -.2, 1.75]), 74 * Q, 186., 80, .22, seed=9, feather=.7)
    c.streak(s.px(np.stack([np.linspace(5.6, 4.2, 40), np.full(40, .1), np.full(40, 1.45)], 1)), 5, 60 * Q, 2. * Q, a=.5)
    g = np.random.default_rng(5)                              # 水珠都往回收
    segs = []
    for _ in range(90):
        a, r = g.uniform(np.pi * .05, np.pi * .95), g.uniform(.3, 1.5)
        q = np.array([-.55 + r * np.cos(a) * 1.4, -.2, r * np.sin(a) * .8])
        segs.append((s.px(np.stack([q, q * .86 + np.array([-.55, -.2, 0]) * .14, q * .7 + np.array([-.55, -.2, 0]) * .3])), g.uniform(1.4, 3.4) * Q, .85))
    hair(c, segs)
    fin(c, "B4a")


def B4b():
    """你踩着自己刚才的残影往回追。"""
    X = (("低头", 3.7, 0, .30), ("跃", 2.45, .62, .38), ("侧滚", 1.25, .0, .48), ("架", .15, 0, .58))
    for i, (n, x, z, a) in enumerate(X):
        solo("B4b_%d" % i, .2, 10.4, lambda s: s.hero(n, (x, .1, z)))
    s = shot(.2, 10.4)
    s.hid("倒走", (-3.35, 0, 0))
    s.hero("跑", (-.95, -.1, 0))
    c = go(s, "B4b", x0=.4)
    for i, (n, x, z, a) in enumerate(X):
        flipw(c, "B4b_%d" % i, s.gy, .3 * a)
        c.ghost("B4b_%d" % i, a, (44, 47, 54), .55, .9)
    P = [(3.7, .1, .7), (2.45, .1, 1.45), (1.25, .1, .7), (.15, .1, 1.0), (-.95, .1, 1.0)]
    c.line(s.px(smooth_path(P, 90)), 1.6 * Q, (236, 238, 240), .5, (.2, 1), dash=9 * Q)
    rip(c, s, -3.3, .55)
    rip(c, s, -.95, .45)
    gust(c, s, .6, -.4, (1.2, .8), n=3, a=.5)
    c.raw("B4b")
    moon(c, s.px([-2.05, -.2, 2.05]), 66 * Q, 186., 80, .22, seed=9, feather=.7)
    g = np.random.default_rng(8)
    chips(c, s, (-2.75, 1.7), .38, .4, 26, 4, (230, 226, 218))
    fin(c, "B4b")


def B4c():
    """倒到头，他把头一剑重劈一遍：重手，什么时候来你已经见过了。影穿到背后。"""
    solo("B4c_0", .0, 7.6, lambda s: s.hero("穿", (.55, -.2, 0)))
    s = shot(.0, 7.6)
    s.hid("倒走", (.55, 0, 0))
    p = s.last.copy()
    s.hero("斜砍", (-1.05, -.1, 0), mirror=False)
    h = s.last.copy()
    c = go(s, "B4c", x0=1.0)
    c.ghost("B4c_0", .5, (34, 36, 42), .5, 1.6, smear=90 * Q)
    rip(c, s, .6, .55)
    rip(c, s, -1.0, .5)
    c.raw("B4c")
    c.streak(swing(s, (h[6][0] + .1, h[6][2] + .55), 1.36, 128, -34), 6, 28 * Q, 3. * Q, a=.95)
    burst(c, s, [.02, 0, 1.12], 62, 44)
    fin(c, "B4c")


# ================================================================ 15 三个档：分屏
def panel(name, w, cx, wm, draw, x0, tone=None, wet=0, gy=.80, dim=1.):
    s = Shore(cx, wm, w, H, gy, SP)
    draw(s)
    s.floor()
    s.lit()
    s.out(name)
    c = Comp(plate(s, x0, dim=dim))
    flipw(c, name, s.gy, .42)
    c.raw(name)
    if tone:
        c.im = grade(c.im, **tone).convert("RGBA")
    return s, c


COLD = dict(mul=(.62, .66, .71), add=(3, 5, 8), sat=.35)      # 三条主要靠明暗分开，颜色只带一点（背景饱和不过一成五上下）
PALE = dict(mul=(1.06, 1.06, 1.04), add=(20, 20, 19), sat=.35)
EMBER = dict(mul=(.92, .82, .72), add=(10, 5, 1), sat=.6)


def strips(X, C, slant=70, gap=9):
    """斜着拼几条。X = 每条左右边界在画面几成（中线上），C = 每条的画面和它的中心该落在哪。"""
    o = Image.new("RGB", (W, H), (6, 6, 8))
    for (x0, x1), c in zip(X, C):
        k, sl = 2, slant * Q
        L = Image.new("L", (W * k, H * k), 0)
        a, b = x0 * W + gap * Q / 2, x1 * W - gap * Q / 2
        a0, b0 = (a + sl, b + sl) if x0 > .001 else (-9, b + sl), None
        P = [(a0[0], 0), (b + sl if x1 < .999 else W + 9, 0), (b - sl if x1 < .999 else W + 9, H), (a - sl if x0 > .001 else -9, H)]
        ImageDraw.Draw(L).polygon([(p[0] * k, p[1] * k) for p in P], fill=255)
        im = Image.new("RGB", (W, H), (6, 6, 8))
        im.paste(c.im.convert("RGB"), (int((x0 + x1) / 2 * W - c.W / 2), 0))
        o.paste(im, (0, 0), L.resize((W, H), Image.BOX))
    return Comp(o)


def seam(c, x, slant=70, w=3.):
    """条和条中间那根黑线。"""
    p = np.array([[x * W + slant * Q, -4], [x * W - slant * Q, H + 4]])
    c.line(p, w * Q, INK, 1., (1, 1), taper=False)
    return c.line(p - [1.6 * Q, 0], .8 * Q, (150, 154, 160), .55, (1, 1), taper=False)


def B5a():
    """画面裂成三条。三个你一起动，三个他各出一招，这一跳三边都躲得开。"""
    w = int(W * .47)

    def low(s):
        s.hid("低扫鞭", (-.85, 0, 0), ring=False)
        a = s.last[2]
        whip(s, [a, a + [.7, -.15, -.30], a + [1.5, -.3, -.42], a + [2.4, -.35, -.40], a + [3.3, -.25, -.20], a + [4.0, -.1, .1]], 2.1)
    D = ((lambda s: s.hid("扫腿", (-.45, 0, 0)), .50, COLD, .2), (lambda s: s.hid("刺", (-.75, 0, 0)), .50, PALE, 1.6), (low, .50, EMBER, 3.0))
    C = []
    for i, (him, hx, t, x0) in enumerate(D):
        s, c = panel("B5a_%d" % i, w, -.02, 3.9, lambda s: (him(s), s.hero("跃", (hx, -.05, .98))), x0, t)
        if i == 0:
            rain(c, 150, 4)
            splash(c, s.px([.2, -.3, 0]), 70 * Q, 70, seed=5, side=1.5)
        if i == 1:
            gust(c, s, -.5, 1.3, (.80, .90), y=-.1, n=4, a=.7)
        if i == 2:
            c.streak(s.px(np.stack([np.linspace(-.6, 1.8, 40), np.full(40, -.4), .30 + .10 * np.linspace(-1, 1, 40) ** 2], 1)), 5, 30 * Q, 2.2 * Q, a=.7)
            embers(c, s, (-1.6, 1.8, .2, 4.), 60, 4)
        C.append(c)
    c = strips(((0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)), C)
    seam(c, 1 / 3)
    seam(c, 2 / 3)
    fin(c, "B5a", .2)


def B5b():
    """右边那条里你砍中了他，那条就缝起来合上；左边那条的他不打跟前的你，隔着缝一剑扎进中间。"""
    w = int(W * .62)
    x1, x2 = .40, .80
    s0, a = panel("B5b_0", w, -.60, 5.0, lambda s: (s.hid("刺", (.35, 0, 0)), s.hero("后闪", (-1.45, -.1, 0), mirror=False)), .2, COLD)
    rain(a, 190, 4)
    s1, b = panel("B5b_1", w, .75, 5.0, lambda s: (s.hid("斜砍", (1.75, .1, 0), True), s.hero("架紧", (.45, -.05, 0), mirror=False)), 1.6, PALE)
    clash(b, s1, [.98, 0, 1.0], 52, 20, 30)
    s2, d = panel("B5b_2", int(W * .47), .10, 3.9, lambda s: (s.hid("踉跄", (-.55, 0, 0)), s.hero("斜砍", (.62, -.05, 0))), 3.0, EMBER)
    d.streak(swing(s2, (.62, 1.35), 1.3, 60, 206), 5, 24 * Q, 2.6 * Q, a=.9)
    burst(d, s2, [-.12, 0, 1.12], 56, 40)
    c = strips(((0, x1), (x1, x2), (x2, 1.)), (a, b, d))
    seam(c, x1)
    seam(c, x2)
    stitches(c, np.array([x2 * W + 70 * Q, 0.]), np.array([x2 * W - 70 * Q, float(H)]), 13, 26)
    # 左边他的剑从条缝里穿过来
    im = Image.open(B + "raw/B5b_0.png").convert("RGBA")
    o = int(x1 / 2 * W - w / 2)
    z = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    z.paste(im, (o, 0))
    e = np.asarray(z).copy()
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    k = X - (x1 * W + 70 * Q * (1 - 2 * Y / H))
    e[..., 3] = np.where((k > -8 * Q) & (k < 170 * Q), e[..., 3], 0)
    c.lay(Image.fromarray(e, "RGBA"))
    fz = Image.new("RGB", (W, H))
    fz.paste(a.fire("B5b_0"), (o, 0))
    fz = np.asarray(fz) * (k > -40 * Q)[..., None]
    c.light(Image.fromarray(fz.astype(np.uint8), "RGB"))
    fin(c, "B5b", .2)


def B5c():
    """剩最后一条，他那剑是重手：影穿过去，回手一刀把隔着的线全砍断，三条又并成一条。"""
    s = shot(.1, 7.4)
    s.hid("踉跄", (-1.5, 0, 0))
    s.hero("斜砍", (.55, -.05, 0))
    h = s.last.copy()
    c = go(s, "B5c", x0=.8)
    rip(c, s, -1.4, .55)
    rip(c, s, .6, .5)
    c.raw("B5c")
    A = [grade(c.im, **COLD), c.im.convert("RGB"), grade(c.im, **EMBER)]
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    t = (X - 70 * Q * (1 - 2 * Y / H)) / W
    o = blend(blend(A[1], A[0], 1 - ease(t, .10, .36)), A[2], ease(t, .66, .92))
    c = Comp(o)
    g = np.random.default_rng(3)
    for x in (.30, .70):                                      # 断了的线，两头卷起来
        for sg in (-1, 1):
            u = np.linspace(0, 1, 60)
            y0 = H * (.52 + sg * .05)
            y = y0 + sg * u * H * .55
            xx = x * W + 70 * Q * (1 - 2 * y / H) + sg * 34 * Q * np.exp(-u * 7) * np.sin(u * 26)
            q = np.stack([xx, y], 1)
            c.line(q, 3. * Q, INK, 1., (1, 1), taper=False)
            c.line(q - [1.4 * Q, 0], .8 * Q, (176, 180, 186), .6, (1, 1), taper=False)
    P = swing(s, (h[6][0] + .35, h[6][2] + .5), 2.5, 14, 186, sq=.62)
    c.streak(P, 7, 34 * Q, 3.6 * Q, a=.95)
    g = np.random.default_rng(8)
    hair(c, [(np.array([[x * W, H * .52] + v * 6 * Q, [x * W, H * .52] + v * r * Q]), g.uniform(1, 2.6) * Q, .8)
             for x in (.30, .70) for v, r in ((np.array([np.cos(t), np.sin(t)]), g.uniform(14, 44)) for t in g.uniform(0, 6.28, 16))], (244, 241, 234))
    burst(c, s, [-.95, 0, 1.15], 58, 40)
    fin(c, "B5c", .3)


# ================================================================ 16 假屋：换景
OLD = dict(sat=.60)                                             # 屋里只有油灯那一点浓，墙和木头都压下来


def B6a():
    """黑线在你身边一根根绷起来，缝成一间屋子。"""
    bx, hx = -1.75, 1.25

    def folk(s):
        s.hid("捏线", (bx, 0, 0))
        q = s.last.copy()
        s.hero("抬头", (hx, 0, 0))
        return q
    s = shot(-.1, 8.4, .84)
    folk(s)
    r = Room(s, -3.95, 2.75, 2.95, bench=-1.35, swing=-6., lamp=(-.6, -1., 2.1))
    s.out("B6a_屋")
    s = shot(-.1, 8.4, .84)
    p = folk(s)
    c = go(s, "B6a", x0=.6)
    rip(c, s, hx, .45)
    c.raw("B6a")
    k = Comp(Image.new("RGB", (W, H), (9, 8, 8)))
    k.raw("B6a_屋")
    k.im = grade(k.im, **OLD).convert("RGBA")
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    e = W * (.565 - .17 * (Y / H - .5)) + 26 * Q * noise((H, 1), ((9, 1), (30, 1)), 5)
    c.im = blend(c.im, k.im, np.clip((e - X) / (3 * Q), 0, 1)).convert("RGBA")
    y = np.arange(0, H, 4)
    E = np.stack([e[y, 0], y], 1)
    c.line(E, 2.4 * Q, INK, 1., (1, 1), taper=False)
    g = np.random.default_rng(4)
    for i in range(6, len(E) - 6, 9):                         # 边上一针一针
        w = g.uniform(12, 22) * Q
        c.line([E[i] - [w, 4 * Q], E[i] + [w, -4 * Q]], 2.6 * Q, INK, 1., (1, 1), taper=False)
    m = np.clip((X - e) / (2 * Q), 0, 1)
    z = Comp(Image.new("RGBA", (W, H), (0, 0, 0, 0)))
    for n, P in r.edges().items():                            # 还没缝到的那半，先绷出屋子的棱
        q = s.px(np.linspace(P[0], P[1], 60))
        z.line(q, 3.2 * Q, INK, 1., (1, 1), taper=False)
        z.line(q - [0, 1.2 * Q], .8 * Q, (188, 190, 194), .7, (1, 1), taper=False)
    a = np.asarray(z.im).copy()
    a[..., 3] = (a[..., 3] * m).astype(np.uint8)
    c.lay(Image.fromarray(a, "RGBA"))
    q0 = s.px(p[2] + [.1, -.1, .02])
    for n in ("梁", "后梁", "右上"):
        b = s.px(np.asarray(r.edges()[n][1]))
        c.line(arc(q0, b, -26 * Q, 50), 1.5 * Q, INK, .9, (1, 1), taper=False)
    fin(c, "B6a", .3)


def B6b():
    """屋里抡不开剑，他拿短的贴着打，灯一晃，影子满墙跑。"""
    s = shot(-.35, 7.0, .845)
    s.hid("短刺", (-.95, 0, 0), ring=False)
    p = s.last.copy()
    s.hero("架紧", (.72, -.05, 0))
    r = Room(s, -3.7, 2.65, 2.9, bench=-3.0 + 1.75, lamp=(-.05, -1.15, 2.05), swing=20.)
    s.out("B6b")
    c = Comp(Image.new("RGB", (W, H), (9, 8, 8)))
    c.raw("B6b")
    c.im = grade(c.im, **OLD).convert("RGBA")
    catshade(c, s, -.98, .77, r.d - .02, 1.15, .62)
    f = Fire(s, 3)
    f.lick(s.px(r.lamp), 20 * Q, (.25, -1), .5, 1.1)
    f.on(c, 1.2, glow=1.6)
    clash(c, s, p[3] + [.02, 0, .02], 44, 18, 28)
    c.vig(.45)
    c.save("B6b")


def B6c():
    """从窄窗翻出去，屋子在身后顺着线烧光。"""
    s = shot(2.0, 8.8, .84)
    s.hid("刺", (-.42, 0, 0), ring=False)
    r = Room(s, -3.6, 1.55, 2.9, bench=-2.2, lamp=(-1.1, -1.1, 2.1), swing=-16., win=(.80, 2.36))
    s.hero("扑窗", (2.55, -.05, .62), mirror=False)
    s.floor()
    S.area((9, 6, 4.), (2.5, 0, 1.2), 1100, 2.6, (1., .90, .74))
    S.area((5.4, -7, 5.), (2.6, 0, 1.2), 520, 3., (.95, .97, 1.))
    s.out("B6c")
    c = Comp(plate(s, .2))
    flipw(c, "B6c", s.gy, .34)
    c.raw("B6c")
    x = s.px([r.x1 + .16, 0, 0])[0]
    c.im = blend(c.im, grade(c.im, **OLD), np.repeat((np.arange(W) < x).astype(float)[None], H, 0)).convert("RGBA")
    f = Fire(s, 6)
    E = r.edges()
    for n, h, turn in (("梁", 74, 0), ("右上", 60, 0), ("右下", 56, 0), ("后梁", 46, 0), ("后角", 50, 0), ("地", 40, 0), ("左", 56, 0)):
        P = s.px(np.linspace(E[n][0], E[n][1], 80))
        for q in P[::2]:
            f.lick(q + f.g.normal(0, 2, 2) * Q, h * f.g.uniform(.5, 1.35) * Q, (f.g.normal(.12, .2), -1.), .55, f.g.uniform(.6, .9), mix=.10)
    f.on(c, 1., mirror=.4, glow=.6)
    for n, P in E.items():
        c.line(s.px(np.linspace(P[0], P[1], 60)), 1.8 * Q, (255, 214, 150), .7, (1, 1), taper=False)
    embers(c, s, (-3.4, 4.2, .4, 4.4), 150, 4)
    c.streak(s.px(smooth_path([(1.2, -.2, 1.75), (2.0, -.2, 1.85), (3.1, -.2, 1.75)])), 4, 40 * Q, 2.2 * Q, a=.6)
    fin(c, "B6c", .36)


# ================================================================ 17 老相识：一根线画出来的
FOG = (206, 201, 192)


def paper(c, a=.60, box=None):
    """把场地压淡，像铺开一张纸。"""
    y = np.linspace(0, 1, H)[:, None]
    m = np.repeat(a * (1 - .35 * np.abs(y * 2 - 1.1) ** 2), W, 1)
    c.im = blend(c.im, Image.new("RGB", (W, H), FOG), np.clip(m, 0, 1)).convert("RGBA")
    return c


def drawn(im, at, h, flip=False, anchor=(.5, 1.), start=(0, 0), **k):
    """一张透明底的图缩到 h 像素高、摆在 at，描成一笔线。"""
    im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 60 else 0).getbbox())
    w = int(im.width * h / im.height)
    im = im.resize((w, int(h)), Image.LANCZOS)
    if flip:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    z = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    z.paste(im, (int(at[0] - w * anchor[0]), int(at[1] - h * anchor[1])))
    return order(trace(z, **k), start)


def B7a():
    """剑尖不离线，一笔画出一只濡墨鹤。"""
    s = shot(.2, 9.4)
    s.hid("画", (-3.1, 0, 0))
    p = s.last.copy()
    s.hero("架", (3.75, 0, 0))
    c = go(s, "B7a", x0=.6, back=lambda c: paper(c))
    c.raw("B7a")
    tip = s.px(p[3])
    L = drawn(crane("dianmo", 7), s.px([.75, 0, .02]), 2.75 * s.ppm, True, start=tip, lo=500, hi=600, outer=22, cut=34, fat=2)
    n = [len(q) for q in L]
    k = int(np.searchsorted(np.cumsum(n), .86 * sum(n)))
    last = L[k][:max(4, int(.94 * len(L[k])))]
    pen(c, L[k:], 1.1, (120, 116, 110), .35, 0, edge=None)     # 还没画到的，只有一点淡印
    pen(c, L[:k] + [last], 3.0)
    q = last[-1]
    pen(c, [arc(q, tip, -60 * Q, 60)], 2.2, join=0)
    bead(c, tip, 5)
    fin(c, "B7a", .24)


def B7b():
    """画完就扑过来。这回是裁缝。"""
    solo("B7b_线", .2, 9.4, lambda s: s.tailor("张剪", (0, 0, 0)))
    s = shot(.2, 9.4)
    s.hid("画", (-3.55, 0, 0))
    p = s.last.copy()
    s.hero("跃", (2.55, -.05, .95))
    c = go(s, "B7b", x0=.6, back=lambda c: paper(c))
    c.raw("B7b")
    tip = s.px(p[3])
    L = drawn(Image.open(B + "raw/B7b_线.png").convert("RGBA"), s.px([.75, 0, .0]), 2.46 * s.ppm, start=tip, lo=30, hi=84, inner=22)
    pen(c, L, 2.7)
    a = min(L, key=lambda q: np.linalg.norm(q[0] - tip))[0]
    pen(c, [arc(a, tip, -44 * Q, 60)], 2.2, join=0)
    gust(c, s, -1.6, .2, (1.7, 1.25, .8), n=4, a=.6, col=(60, 58, 56))
    fin(c, "B7b", .24)


def B7c():
    """第三只是重手：影穿过去，回手砍断线头，檐羽在半空散成一团线。"""
    solo("B7c_线", .2, 9.4, lambda s: s.eave("空刺", (0, 0, -1.6)), .97)
    through("B7c_影", .2, 9.4, 2.55, .30, pose="跃斩")
    s = shot(.2, 9.4)
    s.hid("画", (-3.55, 0, 0))
    p = s.last.copy()
    s.hero("跃斩", (-.95, -.05, .62))
    h = s.last.copy()
    c = go(s, "B7c", x0=.6, back=lambda c: paper(c))
    c.raw("B7c")
    tip = s.px(p[3])
    L = drawn(Image.open(B + "raw/B7c_线.png").convert("RGBA"), s.px([2.35, 0, 1.45]), 1.95 * s.ppm, start=tip, lo=40, hi=110, inner=24, anchor=(.5, .5))
    x0, x1 = min(q[:, 0].min() for q in L), max(q[:, 0].max() for q in L)
    g = np.random.default_rng(3)
    out = []
    for q in L:                                               # 线头断了，从尾巴那头开始散
        u = np.clip((x0 + .30 * (x1 - x0) - q[:, 0]) / (.30 * (x1 - x0)), 0, 1)[:, None] ** 1.2
        t = np.linspace(0, g.uniform(2, 5) * np.pi, len(q))
        out.append(q + u * (np.stack([np.sin(t + g.uniform(0, 6)) * 34, np.cos(t * .8 + g.uniform(0, 6)) * 30], 1) * Q + g.normal(0, 12, 2) * Q + [0, 26 * Q]))
    pen(c, out, 2.6, join=.25)
    pen(c, tangle(s.px([.35, 0, .70]), 36 * Q, 4, 4), 2.2, join=0)
    trail(c, s, "B7c_影", -2.4, .5)
    cutp = s.px(h[3] * .75 + h[0] * .25)
    pen(c, [arc(tip, cutp + [-26 * Q, -8 * Q], 26 * Q, 50), np.stack([cutp[0] + 20 * Q + np.linspace(0, 90, 60) * Q, cutp[1] + np.sin(np.linspace(0, 9, 60)) * np.linspace(4, 26, 60) * Q], 1)], 2.2, join=0)
    c.streak(swing(s, (h[6][0] + .1, h[6][2] + .15), 1.3, 60, 214), 5, 24 * Q, 2.6 * Q, (70, 68, 66), a=.85)
    fin(c, "B7c", .24)


# ================================================================ 18 灭火：黑场刮痕
def dark(name, parts, light, wm=7.6, cx=0., gy=.83, back=None, gain=1.25, extra=None):
    """只留被照着的地方：parts(s) 摆人，light(X, Y) 每个像素多亮；全黑里刮出来。"""
    s = shot(cx, wm, gy)
    parts(s)
    s.lit(1.15)
    s.out(name)
    c = Comp(Image.new("RGB", (W, H), (0, 0, 0)))
    im = Image.open(B + "raw/" + name + ".png").convert("RGBA")
    c.lay(im)
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    m = np.clip(light(s, X, Y), 0, 1)
    a = np.asarray(c.im.convert("L")).astype(np.float32) / 255
    al = np.asarray(im.getchannel("A")).astype(np.float32) / 255
    rim = cv2.morphologyEx((al > .5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((int(4 * Q) | 1,) * 2, np.uint8)).astype(np.float32)
    a = np.clip((a * 1.25 + .62 * cv2.GaussianBlur(rim, (0, 0), 1.1 * Q)) * m, 0, 1)
    if extra is not None:
        a = np.maximum(a, extra(s, X, Y) * (1 - al * .9))
    return s, Comp(scratch(Image.fromarray((a * 255).astype(np.uint8), "L").convert("RGB"), gain=gain))


def scar(c, P, w=9., seed=4, n=26, a=1.):
    """刮出来的一道亮口子：中间实、两边拖着一把细痕。"""
    P = np.asarray(P, float)
    T = np.gradient(P, axis=0)
    N = np.stack([-T[:, 1], T[:, 0]], 1) / np.maximum(np.linalg.norm(T, axis=1), 1e-6)[:, None]
    g = np.random.default_rng(seed)
    segs = []
    for k in range(n):
        o = g.normal(0, w * 1.7) * Q
        i0, i1 = sorted(g.integers(0, len(P), 2))
        if i1 - i0 > 8:
            segs.append(((P + N * o * np.linspace(1.4, .2, len(P))[:, None])[i0:i1], g.uniform(.8, 2.2) * Q, a * g.uniform(.4, 1)))
    hair(c, segs, (244, 240, 230))
    return c.line(P, w * Q, (250, 247, 238), a, (.5, 1), glow=0)


def B8a():
    """剑往水里一插，火和天光一起灭下去。"""
    s = shot(-.1, 8.4)
    s.hid("扎地", (-.7, 0, 0), fire=.55)
    p = s.last.copy()
    s.hero("架", (2.55, 0, 0))
    c = go(s, "B8a", x0=.8)
    rip(c, s, p[3][0], .9, 5, .9)
    c.raw("B8a")
    lit = c.im.convert("RGB")
    X, Y = np.meshgrid(np.arange(W), np.arange(H))
    o = s.px([p[3][0], 0, .55])
    d = np.hypot((X - o[0]) * .92, (Y - o[1]) * 1.12) / Q + 60 * noise((H, W), ((6, 9), (18, 26), (50, 70)), 3)
    k = scratch(grade(lit, (.62, .62, .62)), gain=.62, base=20)
    im = blend(lit, k, ease(d, 150, 250))
    c = Comp(blend(im, Image.new("RGB", (W, H), (9, 9, 11)), ease(d, 260, 470)))
    a = np.asarray(Image.open(B + "raw/B8a.png").convert("RGBA").resize((W, H))).astype(np.float32) / 255      # 你站在光边上：一块干净的黑，朝光那边勾一道白
    a[:, :int(s.px([1.5, 0, 0])[0])] = 0
    v = np.clip((a[..., :3].max(-1) - .4) / .2, 0, 1) * (a[..., 3] > .5)                                          # 刀还是亮的
    a = np.clip((a[..., 3] - .8) / .2, 0, 1)
    mask(c, Image.fromarray((a * 255).astype(np.uint8)), (9, 9, 11))
    r = np.maximum(*(cv2.warpAffine(a, np.float32([[1, 0, -u * Q], [0, 1, -v * Q]]), (W, H)) for u, v in ((2.4, .4), (.8, 1.8)))) - a
    mask(c, Image.fromarray((np.clip(np.maximum(r, v), 0, 1) * 235).astype(np.uint8)), (240, 236, 226))
    fin(c, "B8a", .3)


def B8b():
    """每架住一下，火星照亮半秒。连着架，就能一直看见他。"""
    N_ = ((-2.95, "砍", "架"), (.0, "撩", "架紧"), (2.95, "刺", "架"))
    K = {}

    def parts(s):
        for i, (x, a, b) in enumerate(N_):
            s.hid(a, (x - .82, 0, 0), ring=False, fire=0)
            q = s.last.copy()
            s.hero(b, (x + .78, -.05, 0))
            K[i] = q[3] * .85 + q[0] * .15

    def light(s, X, Y):
        m = 0
        for i, g_ in ((0, .62), (1, .95), (2, 1.4)):
            q = s.px(K[i])
            m = np.maximum(m, g_ * np.exp(-(np.hypot(X - q[0], Y - q[1]) / Q / 165) ** 2.2))
        return m
    s, c = dark("B8b", parts, light, 9.9, .0, .74)
    for i, a in ((0, .45), (1, .75), (2, 1.)):
        q = s.px(K[i])
        g = np.random.default_rng(i)
        segs = [(np.array([q + v * r0, q + v * (r0 + r1) / 2 + [0, 2 * Q], q + v * r1 + [0, 7 * Q]]), g.uniform(1.2, 3.2) * Q, a) for v, r0, r1 in
                ((np.array([np.cos(t), np.sin(t)]), g.uniform(5, 20) * Q, g.uniform(34, 112) * Q) for t in g.uniform(0, 6.28, 54))]
        hair(c, segs, (255, 226, 170))
        if i == 2:
            c.star(q, 34 * Q)
    fin(c, "B8b", .2)


def B8c():
    """最后一剑是重手：黑里整条剑忽然亮起来，把他照出来。贴着影穿过去，天光才回来。"""
    P0 = {}

    def parts(s):
        s.hid("斜砍", (.35, 0, 0), ring=True, fire=0)
        P0["p"] = s.last.copy()
        s.hero("穿", (-1.85, -.2, 0))

    def light(s, X, Y):
        p = P0["p"]
        A = P0["A"] = swing(s, (p[6][0] - .12, p[6][2] + .02), 1.42, 122, -44, n=70)
        d = np.min([np.hypot(X - q[0], Y - q[1]) for q in A[::4]], 0) / Q
        b = s.px([p[6][0] - .25, 0, 1.0])
        h = s.px([-1.75, 0, .8])
        return np.maximum(1.3 * np.exp(-(d / 175) ** 1.8), np.maximum(1.05 * np.exp(-(np.hypot(X - b[0], Y - b[1]) / Q / 190) ** 3), .75 * np.exp(-(np.hypot(X - h[0], Y - h[1]) / Q / 150) ** 3)))

    def water(s, X, Y):
        o = s.px([P0["p"][3][0], 0, 0])
        r = np.hypot((X - o[0]), (Y - o[1]) / .16) / Q
        return .5 * (np.cos(r / 7.5) > .55) * np.exp(-(r / 170) ** 2) * (Y > s.gy - 30 * Q)
    s, c = dark("B8c", parts, light, 6.4, -.2, extra=water)
    scar(c, P0["A"], 11, 5, 40)
    fin(c, "B8c", .2)


# ================================================================ 19 裁画面
CA, CB = (.115, -.02), (.80, 1.02)                            # 那根线从哪儿绷到哪儿（占画面几成）


def cutline():
    return np.array([CA[0] * W, CA[1] * H]), np.array([CB[0] * W, CB[1] * H])


def B9a():
    """一根黑线先斜着绷在画面上。线在哪儿，剑就从哪儿过。"""
    s = shot(.2, 9.4)
    s.hid("起手", (-2.9, 0, 0))
    s.hero("架", (2.7, 0, 0))
    c = go(s, "B9a", x0=.6)
    rip(c, s, -2.85, .55)
    rip(c, s, 2.7, .5)
    c.raw("B9a")
    a, b = cutline()
    c.vig(.34)
    L = Image.new("L", (W, H), 0)
    ImageDraw.Draw(L).line([tuple(a + [7 * Q, 7 * Q]), tuple(b + [7 * Q, 7 * Q])], fill=150, width=int(9 * Q))
    mask(c, L.filter(ImageFilter.GaussianBlur(5 * Q)), (0, 0, 0))
    n = 90
    u = np.linspace(0, 1, n)[:, None]
    c.line(a + (b - a) * u, 6.4 * Q, INK, 1., (1, 1), taper=False)
    d = (b - a) / np.linalg.norm(b - a)
    p = np.array([-d[1], d[0]])
    segs = []
    for k in np.arange(0, np.linalg.norm(b - a), 7 * Q):      # 线是拧起来的
        q = a + d * k
        segs.append((np.array([q - p * 2.6 * Q, q + d * 4 * Q + p * 2.6 * Q]), 1.5 * Q, .75))
    hair(c, segs, (168, 170, 174))
    c.save("B9a")


def B9b():
    """他照着线一剑，画面裁成两半错开，人从口子里钻出来。"""
    s = shot(.2, 9.4)
    s.hero("后跳", (1.55, 0, .22))
    c = go(s, "B9b_景", x0=.6)
    rip(c, s, 1.6, .5)
    c.raw("B9b_景")
    c.vig(.34)
    a, b = cutline()
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([d[1], -d[0]])
    im = cut(c.im, a, b, (n * 30 + d * 26) * Q, (-n * 30 - d * 26) * Q)
    c = Comp(im)
    m = side(W, H, a, b)
    for o, sg in ((30, 1), (-30, -1)):                        # 裁口的毛边
        q = np.linspace(a, b, 160) + n * o * Q
        g = np.random.default_rng(3 + sg)
        q = q + n * (gaussian_filter1d(g.normal(0, 1, 160), 1.2) * 2.4 * Q)[:, None]
        c.line(q, 2.0 * Q, (232, 226, 214), .9, (1, 1), taper=False)
    # 他比画面大一圈，从口子里出来
    s2 = shot(.0, 6.6)
    s2.hid("扑斩", (-1.05, 0, 1.05))
    p = s2.last.copy()
    s2.lit(1.05)
    s2.out("B9b")
    c.raw("B9b")
    q = s2.px(p[3])
    P = np.stack([np.linspace(a[0], q[0], 60), np.linspace(a[1], q[1], 60)], 1)
    c.streak(a + (b - a) * np.linspace(.0, .93, 80)[:, None], 5, 13 * Q, 3. * Q, a=.95)
    c.save("B9b")


def B9c():
    """两半撞回去缝上，你已经从口子里落到他背后。"""
    s = shot(.0, 8.2)
    s.hid("劈到底", (.55, 0, 0))
    s.hero("斜砍", (-1.05, -.05, 0), mirror=False)
    h = s.last.copy()
    c = go(s, "B9c", x0=.8)
    rip(c, s, .7, .6)
    rip(c, s, -1.0, .5)
    c.raw("B9c")
    c.streak(swing(s, (h[6][0] + .1, h[6][2] + .5), 1.32, 128, -30), 5, 26 * Q, 2.8 * Q, a=.95)
    burst(c, s, [.05, 0, .98], 60, 44)
    c.vig(.34)
    a, b = cutline()
    d = (b - a) / np.linalg.norm(b - a)
    c = Comp(cut(c.im, a, b, d * 9 * Q, -d * 9 * Q))
    c.line(np.array([a, b]), 3.4 * Q, INK, 1., (1, 1), taper=False)
    stitches(c, a, b, 21, 30)
    g = np.random.default_rng(6)
    segs = []
    for k in range(70):                                       # 撞上那一下从缝里崩出来的
        q = a + (b - a) * g.random()
        v = np.array([d[1], -d[0]]) * g.choice([-1, 1]) + d * g.normal(0, .4)
        r = g.uniform(10, 46) * Q
        segs.append((np.array([q + v * 5 * Q, q + v * r]), g.uniform(1, 2.6) * Q, g.uniform(.3, .9)))
    hair(c, segs, (238, 232, 220))
    c.save("B9c")


# ================================================================ 20 走马灯：光砍人，影子是空当
def cast():
    """灯上剪的那几样：鹤、裁缝、檐羽，都是一路打过来的，还有你自己。"""
    k = B + "raw/剪_"
    if not os.path.exists(k + "裁缝.png"):
        solo("剪_裁缝", .4, 6.0, lambda s: s.tailor("张剪", (0, 0, 0)))
    if not os.path.exists(k + "檐羽.png"):
        solo("剪_檐羽", .4, 8.0, lambda s: s.eave("空刺", (0, 0, -1.6)), .97)
    if not os.path.exists(k + "你.png"):
        solo("剪_你", .0, 4.4, lambda s: s.hero("跑", (0, 0, 0), mirror=False))
    return dict(鹤=sil(im=crane("dianmo", 7), flip=True, cut=40, fat=5), 裁缝=sil("剪_裁缝"), 檐羽=sil("剪_檐羽"), 你=sil("剪_你"))


def lamplit(s, at, k=1.):
    """他自己就是灯芯。"""
    S.point((at[0], -.35, at[2]), 26 * k, .25, (1., .80, .52))


def backlit(c, name, box, k=.42):
    """灯在你前头，身子是背光的：把主角再压暗一点，刀不压。box = 他在画面里的哪一块（左、上、右、下，0..1）。"""
    a = np.asarray(Image.open(B + "raw/" + name + ".png").convert("RGBA").resize((W, H))).astype(np.float32) / 255
    m = np.clip((a[..., 3] - .8) / .2, 0, 1) * np.clip((.42 - a[..., :3].max(-1)) / .12, 0, 1)
    e = np.zeros_like(m)
    e[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)] = 1
    mask(c, Image.fromarray((m * e * 255).astype(np.uint8)), (9, 9, 11), k)


def hangers(c, s, o, R, tilt, A, n=9, h=.62, drop=.5, front=False, spin=0., order_=("裁缝", "你", "檐羽", "鹤")):
    """环底下一圈挂着的剪影。front 画前半圈。"""
    for k in range(n):
        t = 2 * np.pi * k / n + spin
        if (np.sin(t) < 0) != front:
            continue
        e = np.array([o[0] + R * np.cos(t), o[1] + R * np.cos(np.radians(90 - tilt)) * 0 + R * np.sin(t) * .9, o[2] + R * np.sin(t) * np.cos(np.radians(tilt))])
        q = s.px(e)
        z = e - [0, 0, drop]
        c.line(np.array([q, s.px(z)]), 1.3 * Q, INK, .95, (1, 1), taper=False)
        a = A[order_[k % len(order_)]]
        L = put((W, H), a, s.px(z), h * s.ppm * (1.1 if front else .9), (.5, .0), squash=max(.25, abs(np.sin(t)) * .55 + .45))
        mask(c, L, (10, 10, 11) if front else (34, 31, 28), 1.)
        E = Image.fromarray(cv2.morphologyEx(np.asarray(L), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8)))
        mask(c, E, (255, 206, 140), .55)


def beams(c, s, o, L, col=(255, 238, 206)):
    """从剪影中间漏出来的光，一道一道往外扫。L = [(往哪边（度，0 朝右、90 朝上）, 多宽（度）, 照多远（米）, 多亮)]。"""
    k = 2
    q = s.px(o) / k
    X, Y = np.meshgrid(np.arange(W // k, dtype=np.float32), np.arange(H // k, dtype=np.float32))
    d = np.hypot(X - q[0], Y - q[1]) / (s.ppm / k)
    t = np.degrees(np.arctan2(q[1] - Y, X - q[0]))
    M = np.zeros_like(d)
    for deg, w, far, a in L:
        z = np.abs((t - deg + 180) % 360 - 180)
        e = np.clip((w - z) * np.radians(1) * d / .10 + .5, 0, 1)      # 边上是利的，不管多远都一样利
        M = np.maximum(M, a * e * np.clip(d / .9 - .6, 0, 1) * np.clip(1 - d / far, 0, 1) ** .55)
    L_ = Image.fromarray((np.clip(M, 0, 1) * 255).astype(np.uint8), "L").resize((W, H), Image.BICUBIC)
    return mask(c, L_, col)


def B0a():
    """线环横过来，撑成一盏走马灯，他坐在里头当灯芯。"""
    A = cast()
    s = shot(-.2, 6.4, .86)
    x, z = -.9, .95
    s.hid("坐灯", (x, 0, z), ring=False, fire=.95)
    p = s.last.copy()
    o = np.array([x, 0, 2.95])
    s.ringat((o[0], o[2]), 1.42, tilt=76, th=1.6)
    lamplit(s, (x, 0, 2.0))
    s.hero("抬头", (2.05, -.1, 0))
    c = go(s, "B0a", x0=.9, dim=.62)
    G = Image.new("L", (W, H), 0)                             # 灯晕
    q = s.px([x, .5, 2.1])
    ImageDraw.Draw(G).ellipse([q[0] - 210 * Q, q[1] - 230 * Q, q[0] + 210 * Q, q[1] + 230 * Q], fill=120)
    mask(c, G.filter(ImageFilter.GaussianBlur(74 * Q)), (255, 206, 138), .8)
    for k in range(18):
        t = 2 * np.pi * k / 18                                # 环吊在上头一个结上
        e = o + [1.42 * np.cos(t), 1.42 * np.sin(t) * .9, 1.42 * np.sin(t) * np.cos(np.radians(76))]
        if k % 3 == 0:
            c.line(np.array([s.px(e), s.px(o + [0, 0, 1.5])]), 1.2 * Q, INK, .8, (1, 1), taper=False)
    beams(c, s, np.array([x, 0, 2.15]), [(d_, w_, 7.5, .20) for d_, w_ in ((-28, 2.2), (-9, 3.4), (14, 2.2), (31, 3.), (149, 2.6), (167, 3.4), (190, 2.4), (209, 2.8))])
    hangers(c, s, o, 1.42, 76, A, front=False, spin=.3)
    rip(c, s, x, .9, 4, .5)
    c.raw("B0a")
    backlit(c, "B0a", (.78, .4, .95, 1))
    hangers(c, s, o, 1.42, 76, A, front=True, spin=.3)
    embers(c, s, (x - 1.2, x + 1.2, 1.0, 4.4), 50, 4)
    fin(c, "B0a", .46)


def shadows(c, s, o, L):
    """剪影被灯照出来，几十米大，横着扫过天和海。L = [(剪影, 哪儿（米）, 多高（米）, 转, 深浅)]。"""
    M = np.zeros((H, W), np.float32)
    for a, (x, z), h, r, k in L:
        q = s.px([x, 0, z])
        m = np.asarray(put((W, H), a, q, h * s.ppm, (.5, 1.), r, 3.2 * Q)).astype(np.float32) / 255 * k
        M = np.maximum(M, m)
        p = s.px(o)                                           # 往背着灯的方向拖一点虚边
        for j in range(1, 6):
            f = 1 + .022 * j
            T = np.float32([[f, 0, p[0] * (1 - f)], [0, f, p[1] * (1 - f)]])
            M = np.maximum(M, cv2.warpAffine(m, T, (W, H)) * (.62 - .11 * j))
    return mask(c, Image.fromarray((np.clip(M, 0, 1) * 255).astype(np.uint8), "L"), (10, 10, 13))


def B0b():
    """灯一转，光从剪影中间漏出来，一道一道扫过海，碰着就烧。剪影的影子放大几十米，跟着它跑。"""
    A = cast()
    s = shot(1.0, 19., .84)
    x, z = -5.2, 1.05
    s.hid("坐灯", (x, 0, z), ring=False, fire=1.)
    s.ringat((x, 3.05), 1.42, tilt=76, th=1.8)
    lamplit(s, (x, 0, 2.0))
    s.hero("跑", (2.35, -.2, 0), mirror=False)
    o = np.array([x, 0, 2.2])

    def back(c):
        q = s.px(o)
        X, Y = np.meshgrid(np.arange(W), np.arange(H))
        d = np.hypot(X - q[0], Y - q[1]) / Q
        G = 150 * np.exp(-(d / 420) ** 1.3)
        mask(c, Image.fromarray(np.clip(G, 0, 255).astype(np.uint8), "L"), (246, 220, 184))
        shadows(c, s, o, [(A["裁缝"], (4.6, .1), 8.8, 0, .60), (A["檐羽"], (-9.0, 4.2), 5.2, 0, .50), (A["鹤"], (-1.7, 1.9), 5.0, 0, .42)])
        beams(c, s, o, [(-21.4, 2.1, 6.9, .92), (-1.0, .7, 21, .46), (37, 2.2, 16, .50), (64, 2.8, 12, .42), (118, 3.0, 11, .36), (172, 2.4, 10, .40)])
    c = go(s, "B0b", x0=-.4, dim=.80, back=back)
    hangers(c, s, np.array([x, 0, 3.05]), 1.42, 76, A, n=8, h=.7, front=False, spin=.9)
    f = Fire(s, 8)                                            # 光扫过的水面在烧
    f.along(s.px(np.stack([np.linspace(-.5, 1.0, 60), np.full(60, -.2), np.full(60, .02)], 1)), lambda u: (10 + 34 * u) * Q, lay=.35, wide=.5, gain=.8, n=26)
    f.on(c, .9, mirror=.4)
    c.raw("B0b")
    hangers(c, s, np.array([x, 0, 3.05]), 1.42, 76, A, n=8, h=.7, front=True, spin=.9)
    rip(c, s, 2.3, .6)
    fin(c, "B0b", .46)


def B0c():
    """灯下是黑的。钻到他脚边，一刀砍断环。"""
    A = cast()
    s = shot(-.1, 6.4, .86)
    x, z = -.6, 1.15
    s.hid("坐灯", (x, 0, z), ring=False, fire=.8, tilt=-9)
    s.ringat((x + .05, 2.75), 1.42, tilt=70, th=1.6, cut=(300, 590))
    lamplit(s, (x, 0, 2.1), .8)
    s.hero("撩", (1.15, -.15, 0))
    h = s.last.copy()
    c = go(s, "B0c", x0=.9, dim=.62)
    G = Image.new("L", (W, H), 0)
    q = s.px([x, .5, 2.2])
    ImageDraw.Draw(G).ellipse([q[0] - 190 * Q, q[1] - 200 * Q, q[0] + 190 * Q, q[1] + 200 * Q], fill=105)
    mask(c, G.filter(ImageFilter.GaussianBlur(74 * Q)), (255, 206, 138), .8)
    o = np.array([x, 0, 2.75])
    hangers(c, s, o, 1.42, 76, A, n=8, front=False, spin=.3)
    rip(c, s, x, .9, 4, .5)
    c.raw("B0c")
    backlit(c, "B0c", (.6, .44, .8, 1))
    c.streak(swing(s, (h[6][0] - .15, h[6][2] - .25), 1.45, 250, 100), 6, 26 * Q, 3. * Q, a=.95)
    e = np.array([.62, -.3, 2.62])
    burst(c, s, e, 58, 40)
    g = np.random.default_rng(4)
    for k, (n, u, v, r) in enumerate((("裁缝", 2.35, .95, -34), ("檐羽", 1.75, 2.2, 28), ("鹤", -2.0, .7, 40), ("你", -1.75, 1.9, -20))):      # 散落的剪影
        L = put((W, H), A[n], s.px([u, -.5, v]), .72 * s.ppm, (.5, .5), r, squash=.8)
        mask(c, L, (10, 10, 11))
        mask(c, Image.fromarray(cv2.morphologyEx(np.asarray(L), cv2.MORPH_GRADIENT, np.ones((2, 2), np.uint8))), (255, 206, 140), .5)
        t = np.linspace(0, 1, 40)
        c.line(s.px(np.stack([u + .12 * np.sin(t * 9 + k) * t, np.full(40, -.5), v + .3 + .55 * t], 1)), 1.3 * Q, INK, .9, (1, 1), taper=False)
    embers(c, s, (x - 1.4, x + 1.8, .8, 4.), 60, 4)
    fin(c, "B0c", .46)


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a != "lo"] or [k for k in list(globals()) if k[0] == "B" and k[1:2].isdigit()]
    for n in want:
        t = time.time()
        globals()[n]()
        print(n, round(time.time() - t, 1), flush=True)
