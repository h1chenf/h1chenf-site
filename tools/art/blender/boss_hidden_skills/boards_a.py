"""前十个技能的分镜：都靠身手，一招用他身上一样不同的东西。每招三格，函数名就是图名。

    python boards_a.py lo A1a A1b    # lo 出小图看构图；不写名字就全出
    python boards_a.py               # 1120×700，出在 out/

01 拖火  02 等剑落  03 攥刀  04 滚环  05 抽环成鞭  06 倒影三落  07 短打  08 晃披风  09 倒柱  10 抡火
"""
import sys
import time

import numpy as np

from kit import *  # noqa: F401,F403
from kit import _tx  # noqa: F401


# ================================================================ 01 拖火
def A1a():
    """擦身过去，剑尖在水上拖出一道火线。"""
    s = shot(.3, 10.6)
    s.hid("拖跑", (2.2, 0, 0))
    p = s.last.copy()
    s.hero("背架", (-.35, .1, 0), mirror=False)
    tip = [p[3][0] - .05, -.1, .02]
    c = go(s, "A1a", x0=.2)
    rip(c, s, -.35, .5, y=.1)
    fire = lambda x: .16 + .20 * np.clip((tip[0] - x) / 4., 0, 1) + .05 * np.sin(x * 7)
    gust(c, s, -4.8, p[5][0] - .5, (1.45, 1.0, .62), n=3, a=.45)
    Fire(s, 3).wall(-5.4, tip[0], fire, .25, .10, .75, up=(-.35, -1.)).on(c, .9, mirror=.7)
    c.raw("A1a")
    Fire(s, 4).wall(-5.4, tip[0], lambda x: fire(x) * .8, -.25, .16, .8, up=(-.45, -1.)).on(c, 1., mirror=.5)
    splash(c, s.px(tip), 58 * Q, 60, seed=5, side=1.5, up=1.1)
    splash(c, s.px([2.85, -.2, 0]), 60 * Q, 40, seed=8, side=1.6)
    embers(c, s, (-4.8, tip[0], .1, 1.1), 70, 5)
    fin(c, "A1a")


def A1b():
    """回身一撩，整条线烧成一堵墙。"""
    s = shot(.2, 10.6)
    s.hid("高撩", (3.55, 0, 0), True)
    p = s.last.copy()
    s.hero("上冲", (1.75, -.1, 0), mirror=False)
    h = s.last.copy()
    top = lambda x: np.interp(x, (-5.6, -4.6, -2., 1.0, 1.9, 2.6), (1.4, 2.1, 2.9, 3.1, 1.6, .5))
    c = go(s, "A1b", x0=.2, dim=.86, back=lambda c: Fire(s, 11).sheet(-5.6, 2.5, top, .4, .10).on(c, 1., mirror=.45, glow=.4))
    rip(c, s, 3.5, .6)
    c.raw("A1b")
    Fire(s, 12).wall(-5.6, 1.0, lambda x: top(x) * .30, -.35, .24, .6, (.10, -1.), .5, .6).on(c, .8, mirror=.2, glow=.3)
    c.streak(swing(s, (p[6][0] + .1, p[6][2] - .1), 1.5, 250, 118), 5, 24 * Q, 2.6 * Q, a=.9)
    embers(c, s, (-5.2, 2.2, .3, 4.2), 150, 6)
    splash(c, s.px([h[5][0] + .3, -.2, 0]), 60 * Q, 40, seed=3, side=1.5)
    fin(c, "A1b")


def A1c():
    """从火里扑回来，这一剑是重手：贴着他身子底下影穿过去。"""
    through("A1c_影", .4, 9.4, 2.15)
    s = shot(.4, 9.4)
    s.hid("扑斩", (1.10, 0, .80))
    p = s.last.copy()
    s.hero("穿", (.55, -.25, 0))
    top = lambda x: np.interp(x, (-5, -3.4, -1.9, -1.1, -.4, .1), (2.3, 3.0, 3.2, 2.7, 1.1, .1))
    c = go(s, "A1c", x0=.2, dim=.86, back=lambda c: Fire(s, 21).sheet(-4.8, .1, top, .4, .12).on(c, 1., mirror=.45, glow=.4))
    gust(c, s, -2.4, p[6][0] - .3, (1.55, 1.95, 2.3), n=4, a=.55)
    trail(c, s, "A1c_影", -1.05, n=2)
    rip(c, s, .4, .55)
    c.raw("A1c")
    Fire(s, 22).wall(-4.8, -1.35, lambda x: top(x) * .32, -.35, .24, .6, (.12, -1.), .5, .6).on(c, .8, mirror=.2, glow=.3)
    fl = Fire(s, 23)
    for q in ((.35, 1.3), (.55, 2.1), (.25, .95), (.65, 1.7)):
        fl.lick(s.px([q[0], -.2, q[1]]), 95 * Q, (-1., -.25), .5, .8)
    fl.on(c, .8)
    embers(c, s, (-3.6, 1.8, .3, 3.2), 110, 7)
    fin(c, "A1c")


# ================================================================ 02 等剑落
def skysword(c, s, o, r, a0, n=4):
    """剑在天上转：几道淡弧。"""
    for k in range(n):
        c.streak(swing(s, o, r * (1 - .10 * k), a0 + 150 + 9 * k, a0 + 12, y=.1), 2, 7 * Q, 1.7 * Q, a=.5 - .08 * k, seed=k)


def A2a():
    """把剑抛上天。"""
    s = shot(-.1, 8.2, .87)
    s.hid("抛剑", (-1.75, 0, 0), sword=False)
    p = s.last.copy()
    swordat(s, (-1.18, 3.62), 38, .1)
    s.hero("架", (1.75, 0, 0))
    c = go(s, "A2a", x0=1.)
    rip(c, s, -1.7, .55)
    rip(c, s, 1.75, .5)
    skysword(c, s, (-.86, 3.86), .72, 38)
    c.streak(s.px(np.stack([np.linspace(p[1][0], -1.0, 30), np.full(30, .1), np.linspace(p[1][2] + .15, 3.3, 30)], 1)), 4, 16 * Q, 2. * Q, a=.6)
    c.raw("A2a")
    fin(c, "A2a")


def A2b():
    """空着手贴上来：烧着的左掌。"""
    s = shot(.1, 7.6, .87)
    s.hid("掌", (-.62, 0, 0), sword=False)
    p = s.last.copy()
    swordat(s, (.05, 3.20), -52, .1)
    s.hero("架紧", (.98, -.05, 0))
    c = go(s, "A2b", x0=1.)
    rip(c, s, -.5, .6)
    rip(c, s, 1.0, .5)
    skysword(c, s, (.33, 2.92), .70, -52)
    gust(c, s, -2.6, -.75, (1.42, 1.1, .7), n=3, a=.45)
    c.raw("A2b")
    x = np.array([p[2][0] + .12, -.3, p[2][2] + .05])
    f = Fire(s, 5)
    for k in range(18):
        a = np.radians(np.random.default_rng(k).uniform(-78, 78))
        f.lick(s.px(x - [.05, 0, 0]), 105 * Q * (.7 + .5 * (k % 3) / 2), (np.cos(a), -np.sin(a)), .45, .9)
    f.on(c, .95)
    clash(c, s, x + [.05, 0, 0], 50, 18, 34)
    mask(c, shade(s, (.33, -.1), .62, .10), (12, 13, 16), .5)
    fin(c, "A2b")


def shade(s, at, rx, ry):
    """水面上一团影子。"""
    L = Image.new("L", (s.W, s.H), 0)
    q = s.px([at[0], at[1], 0.])
    ImageDraw.Draw(L).ellipse([q[0] - rx * s.ppm, q[1] - ry * s.ppm, q[0] + rx * s.ppm, q[1] + ry * s.ppm], fill=255)
    return L.filter(ImageFilter.GaussianBlur(7 * Q))


def A2c():
    """头也不抬接住，顺势劈到底。这一劈是重手：迎着剑影穿过去。"""
    solo("A2c_0", .1, 8.2, lambda s: s.hid("接剑", (-1.15, .15, 0)), .87)
    through("A2c_影", .1, 8.2, 1.35, gy=.87)
    s = shot(.1, 8.2, .87)
    s.hid("劈到底", (.45, 0, 0))
    p = s.last.copy()
    s.hero("穿", (-1.75, -.35, 0))
    c = go(s, "A2c", x0=1.)
    swell(c, s, .6, lambda x: 1.15 * np.clip((x - 1.4) / .35, 0, 1) * np.clip((3.7 - x) / 2.2, 0, 1) ** 1.2, lean=.9, seed=5, curls=4, drops=70, a=.9)
    c.ghost("A2c_0", .55, (212, 210, 204), .35, 1.2)
    rip(c, s, .8, .7)
    rip(c, s, -1.8, .5)
    c.raw("A2c")
    trail(c, s, "A2c_影", -2.1)
    o = (p[6][0] - .55, p[6][2] + .05)
    c.streak(swing(s, o, 1.55, 118, -32), 6, 30 * Q, 3. * Q, a=.95)
    splash(c, s.px([p[3][0] + .1, -.2, 0]), 120 * Q, 130, seed=9, side=1.2)
    crack(c, s.px([p[3][0], -.1, 0]), 90 * Q, 7, 4, (236, 238, 240), .16, .55, 2. * Q)
    fin(c, "A2c")


# ================================================================ 03 攥刀（投技）
def A3a():
    """一把攥住你的刀，火顺着刀往上爬。"""
    s = shot(.35, 5.0, .86)
    s.hid("攥", (-.62, 0, 0))
    p = s.last.copy()
    g = p[2] + [.03, -.02, -.09]                              # 攥在哪
    q = npz("hero")["砍_p"]
    s.hero("砍", (g[0] + 1.02, g[1] - q[6][1], g[2] - .775))
    h = s.last.copy()
    c = go(s, "A3a", x0=1.)
    rip(c, s, -.6, .6)
    rip(c, s, h[5][0], .55)
    c.raw("A3a")
    P = s.px(np.linspace(h[3] + [.05, -.25, 0], h[0] + [-.25, -.25, 0], 30))
    f = Fire(s, 4)
    f.along(P, lambda u: (112 - 74 * u) * Q, lay=.8, wide=.6, n=26, gain=.8)
    f.on(c, 1.)
    embers(c, s, (g[0] - .1, h[0][0], g[2], g[2] + .9), 40, 5)
    fin(c, "A3a")


def A3b():
    """按进水里，拖着跑半个场子。"""
    s = shot(-.4, 8.8)
    s.hid("拖人", (.55, 0, 0))
    p = s.last.copy()
    s.hero("仰倒", (p[2][0] + .34, -.14, -.20), mirror=True)
    c = go(s, "A3b", x0=.6)
    gust(c, s, -4.6, -.2, (1.55, 1.2, .85), n=4, a=.6, spread=30)
    swell(c, s, .9, lambda x: 1.35 * np.clip((.9 - x) / .8, 0, 1) * np.clip((x + 4.4) / 4.6, 0, 1) ** 1.1, lean=-.7, seed=7, curls=5, drops=110, a=.85)
    c.raw("A3b")
    swell(c, s, -.8, lambda x: .40 * np.clip((.35 - x) / .8, 0, 1) * np.clip((x + 4.6) / 4.4, 0, 1) ** 1.3, lean=-.8, seed=17, curls=4, drops=70, a=.95, refl=0)
    x = p[2][0] + .75
    splash(c, s.px([x + .3, -.4, .05]), 92 * Q, 110, seed=9, side=1.5)
    splash(c, s.px([x - .5, -.5, .05]), 66 * Q, 50, seed=12, side=1.8)
    fin(c, "A3b")


def A3c():
    """抡出去，人还在空中就追上来补一剑。"""
    solo("A3c_0", .1, 9.6, lambda s: s.hid("甩出去", (-3.1, .2, 0)))
    s = shot(.1, 9.6)
    s.hid("扑斩", (.15, .05, .78))
    p = s.last.copy()
    s.hero("甩飞", (2.25, -.1, .82), mirror=False)
    c = go(s, "A3c", x0=.6)
    c.ghost("A3c_0", .66, (212, 210, 204), .35, 1.2)
    P = smooth_path([(-2.35, .1, 1.6), (-1.0, .1, 2.75), (.6, .1, 3.0), (2.0, .1, 2.35)])
    c.streak(s.px(P), 5, 30 * Q, 2.6 * Q, a=.75)
    gust(c, s, -2.6, -.6, (1.35, 1.75, 2.15), n=3, a=.5)
    c.raw("A3c")
    splash(c, s.px([-2.4, -.2, 0]), 110 * Q, 90, seed=6, side=1.3)
    c.star(s.px(p[3] * .85 + p[0] * .15 - [0, .3, 0]), 32 * Q)
    fin(c, "A3c")


# ================================================================ 04 滚环
def A4a():
    """一脚把线环踹出去。"""
    s = shot(.2, 9.6)
    s.hid("踹", (-2.95, 0, 0), ring=False)
    s.ringat((-.75, 1.22), 1.20, th=1.9, y=.0)
    spikes(s, (-.75, 1.22), 1.20, th0=10)
    s.hero("架", (3.05, 0, 0))
    c = go(s, "A4a", x0=.6)
    rip(c, s, -2.9, .5)
    rip(c, s, -.75, .7)
    for k in range(4):
        c.streak(swing(s, (-.75 - .30 * k, 1.22), 1.24, 108 + 6 * k, 246 - 6 * k, y=.1), 2, 6 * Q, 2.2 * Q, a=.55 - .11 * k, seed=k)
    c.raw("A4a")
    splash(c, s.px([-1.0, -.1, 0]), 96 * Q, 90, seed=5, side=1.4)
    clash(c, s, [-1.93, 0, 1.38], 44, 16, 0)
    fin(c, "A4a")


def A4b():
    """钻进环里跟着跑，他在后头追着劈。"""
    s = shot(.7, 9.0)
    s.hid("砍", (-.95, 0, 0), ring=False)
    p = s.last.copy()
    s.ringat((1.95, 1.30), 1.28, th=1.9, y=.0)
    spikes(s, (1.95, 1.30), 1.28, th0=24)
    s.hero("穿", (1.75, -.05, 0), mirror=False)
    c = go(s, "A4b", x0=.4)
    rip(c, s, -.9, .6)
    for k in range(5):
        c.streak(swing(s, (1.95 - .32 * k, 1.30), 1.32, 104 + 6 * k, 250 - 6 * k, y=.1), 2, 6 * Q, 2.2 * Q, a=.5 - .09 * k, seed=k)
    c.raw("A4b")
    splash(c, s.px([1.75, -.1, 0]), 110 * Q, 110, seed=5, side=1.4)
    o = (p[6][0], p[6][2] - .2)
    c.streak(swing(s, o, 1.45, 120, -8), 5, 26 * Q, 2.6 * Q, a=.85)
    clash(c, s, [.70, 0, .98], 56, 24, 0)
    fin(c, "A4b")


def A4c():
    """一拽线，环又从你背后滚回来。"""
    s = shot(.5, 9.6)
    s.hid("拽线", (-2.7, 0, 0), ring=False)
    p = s.last.copy()
    s.ringat((2.55, 1.20), 1.18, th=1.9, y=.0)
    spikes(s, (2.55, 1.20), 1.18, th0=3)
    s.hero("跃斩", (.35, -.05, .92))
    c = go(s, "A4c", x0=.6)
    rip(c, s, -2.7, .55)
    for k in range(4):
        c.streak(swing(s, (2.55 + .32 * k, 1.20), 1.22, 72 - 6 * k, -66 + 6 * k, y=.1), 2, 6 * Q, 2.2 * Q, a=.5 - .10 * k, seed=k)
    c.raw("A4c")
    thr(c, s, [p[2] - [0, .1, 0], [1.42, -.05, .92]], 3.)
    splash(c, s.px([2.5, -.1, 0]), 104 * Q, 100, seed=8, side=1.4)
    c.streak(s.px(smooth_path([(2.1, .1, .8), (1.6, .1, 1.9), (.75, .1, 2.15)])), 4, 24 * Q, 2.2 * Q, a=.6)
    fin(c, "A4c")


# ================================================================ 05 抽环成鞭
def needles(c, s, P, n=9, seed=2, size=.16, col=(196, 198, 200)):
    """鞭子上的针结：每隔一段别着一根亮针。"""
    g = np.random.default_rng(seed)
    X = s.px(P)
    T = np.gradient(X, axis=0)
    for u in np.linspace(.16, .97, n):
        i = int(u * (len(X) - 1))
        a = np.arctan2(T[i][1], T[i][0]) + g.choice([-1, 1]) * g.uniform(.5, 1.1)
        d = np.array([np.cos(a), np.sin(a)]) * size * s.ppm
        c.line([X[i] - d * .45, X[i] + d], 2.6 * Q, col, .95, (.6, 1.))
    return c


def A5a():
    """从环上扯出线头，整只环抽散开。"""
    s = shot(-.1, 9.6)
    s.hid("扬鞭", (-1.9, 0, 0), ring=False)
    p = s.last.copy()
    s.ringat((-2.55, 1.62), .80, th=1.5, y=.25, cut=(20, 236))
    w = p[2] + [.02, .0, .10]
    P = whip(s, [w, w + [-.75, .1, .70], w + [-.55, .1, 1.55], w + [.65, .1, 1.95], w + [2.0, .1, 1.45], w + [3.0, .1, .75], w + [3.75, .1, .95], w + [4.3, .1, 1.45]], 1.5)
    s.hero("架", (2.75, 0, 0))
    c = go(s, "A5a", x0=.8)
    rip(c, s, -1.9, .55)
    rip(c, s, 2.75, .5)
    c.streak(s.px(P + [-.15, .1, .16])[40:], 4, 34 * Q, 2.2 * Q, a=.5)
    c.raw("A5a")
    needles(c, s, P - [0, .1, 0])
    fin(c, "A5a")


def A5b():
    """贴着水扫一鞭。"""
    s = shot(.2, 9.6)
    s.hid("低扫鞭", (-2.75, 0, 0), ring=False)
    p = s.last.copy()
    w = p[2] + [.10, 0, -.02]
    P = whip(s, [w, w + [.7, -.15, -.30], w + [1.7, -.3, -.47], w + [2.9, -.35, -.50], w + [4.1, -.25, -.46], w + [5.1, -.1, -.30], w + [5.8, .0, .12]], 2.1)
    s.hero("跃", (1.15, 0, .74))
    c = go(s, "A5b", x0=.6)
    rip(c, s, -2.7, .55)
    under(c, s.px(P * [1, 1, 0] + [0, 0, .02])[6:], 26, .62, 7)
    under(c, s.px(P)[6:], 15, .5, 3)
    c.streak(s.px(P + [0, .5, .10]), 6, 40 * Q, 2.4 * Q, a=.5)
    c.raw("A5b")
    needles(c, s, P - [0, .1, 0], 10)
    g = np.random.default_rng(4)
    for k in range(9):
        x = -1.2 + .55 * k
        splash(c, s.px([x, -.35, 0]), (34 + 26 * g.random()) * Q, 22, seed=20 + k, side=1.7, a=.8)
    fin(c, "A5b")


def A5c():
    """缠住你的刀往回拽，顺着劲砍过去。"""
    s = shot(-.1, 8.2)
    s.hid("拽线", (-1.85, 0, 0), ring=False)
    p = s.last.copy()
    s.hero("跃斩", (.95, -.05, .60))
    h = s.last.copy()
    a, b = h[3] * .62 + h[0] * .38, p[2] + [.05, -.02, 0]
    d = (b - a) / np.linalg.norm(b - a)
    P = whip(s, [b, b - d * .4 + [0, 0, -.02], a + d * .25 + [0, 0, .02], a], 1.5, 0, 240)
    w = np.linspace(0, 4.5 * 2 * np.pi, 120)                  # 缠在刀上的几圈
    e = (h[3] - h[0]) / np.linalg.norm(h[3] - h[0])
    m = np.array([-e[2], 0, e[0]])
    rope(s, a + e * ((w / w[-1] - .5) * .44)[:, None] + m * (np.sin(w) * .062)[:, None] + np.array([0, 1., 0]) * (np.cos(w) * .062)[:, None], .017, 2., col=(.42, .42, .43))
    c = go(s, "A5c", x0=.8)
    rip(c, s, -1.8, .55)
    gust(c, s, 3.6, 1.7, (1.3, 1.7, 2.1), n=4, a=.6)
    c.raw("A5c")
    needles(c, s, P - [0, .1, 0], 4)
    splash(c, s.px([2.3, -.1, 0]), 80 * Q, 60, seed=8, side=1.3)
    fin(c, "A5c")


# ================================================================ 06 倒影三落
def A6a():
    """人跳出画面了，水里的倒影在哪儿他就落哪儿。"""
    gy, k, wm = .50, .56, 8.2
    solo("A6a_0", .0, wm, lambda s: s.hid("倒扎", (-1.0, 0, -1.62)), .97)
    s = shot(.0, wm, gy)
    s.hero("看水", (1.45, 0, 0))
    c = go(s, "A6a", x0=.8, floor=(-5.5, 9.), ppm=80)
    g, h = int(s.gy), int(H * k)                              # 倒影压扁一点：人已经跳出画面了，水里还看得见
    d = g - int((1 - .97) * h) - int(.035 * H)
    fl = lambda im, b: im.transpose(Image.FLIP_TOP_BOTTOM).resize((W, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(b * Q))
    a = np.asarray(fl(Image.open(B + "raw/A6a_0.png").convert("RGBA"), .8)).astype(np.float32)
    n = np.arange(h)
    sh = np.round((np.sin(n / (3.3 * Q)) * 1.2 + np.sin(n / (8.3 * Q)) * 2.6) * Q).astype(int)
    a = np.stack([np.roll(a[i], sh[i], 0) for i in n])
    a[..., :3] *= .86
    a[..., 3] *= .92
    z = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    z.paste(Image.fromarray(a.astype(np.uint8), "RGBA"), (0, d))
    fz = Image.new("RGB", (W, H))
    fz.paste(fl(c.fire("A6a_0"), 1.2), (0, d))
    under(c, [(W * .38, H * .66), (W * .38, H * .90)], 200, .42, 46)
    c.lay(z)
    c.light(fz, .85, .4)
    rip(c, s, -1.0, .45, 5, .8)
    rip(c, s, 1.45, .5)
    c.raw("A6a")
    fin(c, "A6a")


def A6b():
    """头一下砸空，震起一圈水。"""
    s = shot(.2, 8.6)
    s.hid("扎地", (-.75, 0, 0))
    p = s.last.copy()
    s.hero("侧滚", (2.15, -.2, .04), mirror=False)
    c = go(s, "A6b", x0=.8)
    jets(c, s, p[3][0], 1.15, 1.9, 44, 5)
    for k in range(4):
        x = p[3][0] - .5 + .22 * k
        c.streak(s.px(np.stack([np.full(30, x), np.full(30, .2), np.linspace(5.0, 1.9, 30)], 1)), 2, 9 * Q, 2.4 * Q, a=.55, seed=k)
    c.raw("A6b")
    jets(c, s, p[3][0], 1.15, 1.7, 26, 5, back=False, a=.75)
    crack(c, s.px([p[3][0], -.1, 0]), 120 * Q, 8, 6, (240, 240, 238), .18, .6, 2.2 * Q)
    fin(c, "A6b")


def A6c():
    """第三下是重手：他扎进水里那一下，贴着他影穿过去。"""
    through("A6c_影", .0, 8.0, 1.75, gy=.90)
    s = shot(.0, 8.0, .90)
    s.hid("倒扎", (.62, .0, -2.62), True)
    p = s.last.copy()
    s.hero("穿", (-1.15, -.3, 0))
    c = go(s, "A6c", x0=.9, back=lambda c: jets(c, s, p[3][0], .55, 1.5, 34, 8, y=.4))
    rip(c, s, p[3][0], .6, 5, .8)
    rip(c, s, -1.2, .5)
    for k in range(5):
        x = p[5][0] - .45 + .2 * k
        c.streak(s.px(np.stack([np.full(30, x), np.full(30, .2), np.linspace(5.0, 2.7, 30)], 1)), 2, 9 * Q, 2.4 * Q, a=.6, seed=k)
    c.raw("A6c")
    trail(c, s, "A6c_影", -2.0)
    jets(c, s, p[3][0], .55, .8, 22, 8, back=False, a=.85)
    fin(c, "A6c")


# ================================================================ 07 短打
def A7a():
    """反握，剑首顶过来。"""
    s = shot(.1, 5.6)
    s.hid("剑首", (-.92, 0, 0))
    p = s.last.copy()
    s.hero("架紧", (.52, -.04, 0))
    c = go(s, "A7a", x0=1.)
    rip(c, s, -.8, .5)
    rip(c, s, .5, .45)
    gust(c, s, -2.4, -1.0, (1.45, 1.1, .7), n=3, a=.45)
    c.raw("A7a")
    clash(c, s, p[0] + [.14, 0, .02], 52, 20, 32)
    fin(c, "A7a")


def A7b():
    """贴地扫腿。"""
    s = shot(.0, 5.6)
    s.hid("扫腿", (-.95, 0, 0))
    s.hero("跃", (.42, -.05, .42))
    c = go(s, "A7b", x0=1.)
    rip(c, s, -.9, .5)
    c.raw("A7b")
    c.streak(ring(s.px, (-.95, -.1), .95, 1.25, -118, -8, .10, 60, .45), 6, 24 * Q, 2.6 * Q, a=.8)
    splash(c, s.px([.05, -.4, 0]), 92 * Q, 110, seed=5, side=1.6)
    fin(c, "A7b")


def A7c():
    """最后反手从下往上一撩。这一下是重手：从剑底下影穿过去。"""
    solo("A7c_0", .1, 5.6, lambda s: s.hid("扫腿", (-.55, .2, 0)))
    through("A7c_影", .1, 5.6, 1.15)
    s = shot(.1, 5.6)
    s.hid("反手撩", (.10, 0, 0))
    p = s.last.copy()
    s.hero("穿", (-1.50, -.35, 0))
    c = go(s, "A7c", x0=1.)
    c.ghost("A7c_0", .34, (206, 208, 212), .5, 1.6, smear=-24 * Q)
    rip(c, s, .2, .5)
    rip(c, s, -1.55, .45)
    c.raw("A7c")
    trail(c, s, "A7c_影", -1.75)
    c.streak(swing(s, (p[6][0] + .05, p[6][2] - .25), 1.42, -72, 44), 6, 28 * Q, 3. * Q, a=.95)
    splash(c, s.px([1.15, -.3, 0]), 72 * Q, 60, seed=6, side=1.2, up=1.5)
    fin(c, "A7c")


# ================================================================ 08 晃披风
def cape(c, s, at, seed=3, gain=.9, h=62):
    """披风边上烧着的一圈。"""
    f = Fire(s, seed)
    f.along(s.px(at.edge() - [0, .1, 0])[::-1], lambda u: h * Q, lay=1., wide=.55, gain=gain, n=30)
    f.along(s.px(at.side(.045) - [0, .1, 0])[::-1], lambda u: h * .8 * Q, lay=1., wide=.55, gain=gain, n=16)
    return f.on(c, .95)


def A8a():
    """扯下披风拎在身前，站着不动，等你来砍。"""
    s = shot(.15, 6.4, .85)
    s.hid("捏线", (-1.45, .1, 0), off=CAPE + ("缝线_后缝_披风",))
    h = s.last[2]
    at = cloth(s, [h + [-.10, -.2, .10], h + [1.30, -.2, .34], h + [1.42, -.2, -.92], h + [.06, -.2, -1.16]], 3, waves=2.2, sag=.10, sway=.14)
    s.hero("架", (2.05, .0, 0))
    c = go(s, "A8a", x0=1.)
    rip(c, s, -1.4, .55)
    rip(c, s, 2.0, .5)
    c.raw("A8a")
    cape(c, s, at, 5, h=52)
    embers(c, s, (-1.0, 1.4, .6, 2.6), 50, 4)
    fin(c, "A8a")


def A8b():
    """一刀砍在布上，布裹住刀，他已经转到你背后。"""
    solo("A8b_0", .2, 7.0, lambda s: s.hid("倒走", (-.15, .5, 0), off=CAPE + ("缝线_后缝_披风",)))
    s = shot(.2, 7.0)
    s.hid("起手", (2.25, .15, 0), True, off=CAPE + ("缝线_后缝_披风",))
    p = s.last.copy()
    at = cloth(s, [(-1.80, -.05, 2.35), (-.28, -.05, 2.15), (.30, -.05, .72), (-1.48, -.05, .42)], 9, waves=2.4, sag=-.12, sway=.18, poke=(.78, .62, .34, (-.34, -.05, .10)))
    s.hero("斜砍", (.62, -.15, 0))
    h = s.last.copy()
    c = go(s, "A8b", x0=1.)
    c.ghost("A8b_0", .34, (212, 210, 204), .40, 1.4, smear=150 * Q)
    rip(c, s, 2.2, .6)
    rip(c, s, .6, .5)
    c.streak(s.px(smooth_path([(-.9, .6, 1.35), (.2, .8, 1.75), (1.3, .7, 1.80), (2.1, .4, 1.55)])), 6, 46 * Q, 2.4 * Q, a=.75)
    c.raw("A8b")
    cape(c, s, at, 6, h=52)
    c.streak(swing(s, (h[6][0] + .05, h[6][2] + .5), 1.25, 66, 196), 4, 22 * Q, 2.2 * Q, a=.7)
    embers(c, s, (-1.8, 1.0, .6, 2.6), 60, 4)
    fin(c, "A8b")


def blade(c, a, b, w, col=(228, 226, 220)):
    """从布里露出来的那截剑：亮面、暗面各一半。"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = (b - a) / np.linalg.norm(b - a)
    n = np.array([d[1], -d[0]]) * w / 2
    L = Image.new("RGBA", (c.W * 2, c.H * 2), (0, 0, 0, 0))
    g = ImageDraw.Draw(L)
    k = b - d * w * 2.6
    g.polygon([tuple(q * 2) for q in (a + n, k + n, b, a)], fill=(*col, 255))
    g.polygon([tuple(q * 2) for q in (a - n, k - n, b, a)], fill=(150, 148, 144, 255))
    return c.lay(L.resize((c.W, c.H), Image.LANCZOS))


def A8c():
    """披风甩开一圈火，横着一剑扫过来。这一剑是重手，从剑底下影穿过去。"""
    through("A8c_影", .2, 7.4, -1.75, pose="穿", mirror=False)
    s = shot(.2, 7.4)
    s.hid("横断", (.35, 0, 0), True, off=CAPE + ("缝线_后缝_披风",))
    p = s.last.copy()
    at = cloth(s, [(.45, .30, 1.80), (2.75, .30, 2.75), (3.15, .30, 1.62), (.62, .30, .78)], 11, waves=2.6, sag=-.20, sway=.22)
    s.hero("穿", (2.05, -.3, 0), mirror=False)
    c = go(s, "A8c", x0=.9)
    rip(c, s, .3, .6)
    rip(c, s, 2.1, .5)
    c.raw("A8c")
    cape(c, s, at, 5, h=58)
    trail(c, s, "A8c_影", 2.5)
    a = np.linspace(200, 352, 70)                             # 横着一圈：远的那半在他身后
    c.streak(s.px(np.stack([p[6][0] + 1.75 * np.cos(np.radians(a)), .1 + .9 * np.sin(np.radians(a)), np.full(70, 1.12)], 1)), 6, 24 * Q, 2.8 * Q, a=.95)
    embers(c, s, (-1.4, 3.2, .6, 2.8), 80, 4)
    fin(c, "A8c")


# ================================================================ 09 倒柱
def A9a():
    """回身一剑，把石柱齐根削断。"""
    s = shot(.6, 11.6, .84)
    pillar(s, (-.35, .85, 0), 9.6, .46, upto=1.10, flare=.45)
    pillar(s, (-.33, .85, .05), 9.6, .46, cut=1.12, tilt=8., flare=0)
    s.hid("横断", (-1.42, -.15, 0))
    p = s.last.copy()
    s.hero("抬头", (3.7, 0, 0))
    c = go(s, "A9a", x0=-1.4)
    rip(c, s, -1.5, .6)
    rip(c, s, -.35, .95, 3, .6, .85)
    rip(c, s, 3.7, .5)
    c.raw("A9a")
    k = np.linspace(0, 1, 60)
    c.streak(s.px(np.stack([-2.9 + 5.2 * k, np.full(60, -.2), 1.02 + .20 * k + .10 * np.sin(3.1 * k)], 1)), 5, 17 * Q, 2.6 * Q, a=.95)
    chips(c, s, (.35, 1.18), .62, .34, 60, 5)
    dust(c, s.px([.35, .2, 1.22]), 120 * Q, 44 * Q, .5, (222, 218, 210), 4)
    fin(c, "A9a")


def chips(c, s, o, rx, rz, n, seed=5, col=(214, 210, 202)):
    """崩下来的碎石。"""
    g = np.random.default_rng(seed)
    L = Image.new("L", (W * 2, H * 2), 0)
    d = ImageDraw.Draw(L)
    for _ in range(n):
        q = s.px([o[0] + g.normal(.1, rx), -.2, o[1] + g.normal(.05, rz)]) * 2
        r, a = g.uniform(1.2, 7) * Q, g.uniform(0, 6)
        d.polygon([(q[0] + r * np.cos(a + k), q[1] + r * np.sin(a + k)) for k in (0, 1.7, 3.6)], fill=int(g.uniform(110, 245)))
    return mask(c, L.resize((W, H), Image.BOX), col)


def A9b():
    """柱子朝你倒，他踩着柱身一路冲过来。"""
    s = shot(1.3, 12.2, .84)
    T_ = 74.
    pillar(s, (-3.7, .55, 0), 10.6, .46, upto=1.10, flare=.45)
    at = pillar(s, (-3.7, .55, 0), 10.6, .46, cut=1.12, tilt=T_, flare=0)
    q = at([-.40, 0, 5.6])
    s.hid("拖跑", (q[0], .25, q[2] - .02), tilt=90 - T_)
    p = s.last.copy()
    s.hero("后跳", (4.9, -.1, .30))
    c = go(s, "A9b", x0=-1.4)
    rip(c, s, -3.7, .95, 3, .6, .75)
    n = np.array([-np.cos(np.radians(T_)), 0, np.sin(np.radians(T_))])
    A, Z = at([-.40, 0, 1.4]), at([-.40, 0, 5.2])
    for k, o in enumerate((.45, 1.0, 1.5)):
        c.streak(s.px(np.linspace(A + n * o, Z + n * o, 40) + [0, .1, 0]), 3, 16 * Q, 2.2 * Q, a=.5, seed=k)
    for k in range(5):                                        # 柱头带起的风
        t0 = np.radians(np.linspace(46 - 3 * k, T_ - 3, 40))
        r = 9.8 - .75 * k
        c.streak(s.px(np.stack([-3.7 + r * np.sin(t0), np.full(40, .4), 1.1 + r * np.cos(t0)], 1)), 2, 12 * Q, 2.2 * Q, a=.5, seed=k + 5)
    c.raw("A9b")
    g = p[3] - [0, .1, .04]
    c.spark(s.px(g), 46 * Q, 22, dirn=180 - (90 - T_) * 0 + 14, wide=70)
    chips(c, s, (g[0] - .5, g[2] + .1), .4, .14, 26, 8)
    embers(c, s, (p[3][0] - 1.6, p[3][0], p[3][2] - .1, p[3][2] + 1.), 30, 5)
    fin(c, "A9b")


def A9c():
    """柱子砸进水里，两个人在柱子上擦身过去。他这一剑是重手，影穿。"""
    def log(s):
        at = pillar(s, (-8.4, .30, -.80), 13., .52, cut=1.0, tilt=90., yaw=35, flare=0)
        return at([-.46, 0, 7])[2]
    z = log(shot(.2, 9.6, .80))
    through("A9c_影", .2, 9.6, .95, z, .80, y=.0)
    s = shot(.2, 9.6, .80)
    log(s)
    s.hid("砍", (.75, .1, z))
    p = s.last.copy()
    s.hero("穿", (-1.55, .0, z))
    c = go(s, "A9c", x0=-1.0, back=lambda c: [jets(c, s, x, r, q, 30, k, lean=.25, y=1.) for k, (x, r, q) in enumerate(((-3.4, 1.0, 1.9), (3.3, 1.1, 2.3), (.2, 1.5, 1.2)))])
    c.raw("A9c")
    for k, x in enumerate(np.linspace(-4.4, 4.0, 15)):
        splash(c, s.px([x, -.6, 0]), (50 + 26 * (k % 3)) * Q, 40, seed=30 + k, side=1.7, a=.85)
        dust(c, s.px([x, -.6, .06]), 110 * Q, 26 * Q, .42, (226, 226, 222), 40 + k, 12)
    jets(c, s, 4.35, .55, 1.5, 26, 77, back=False, lean=.5)
    trail(c, s, "A9c_影", -1.7)
    c.streak(swing(s, (p[6][0], p[6][2]), 1.45, 128, -2), 6, 26 * Q, 2.8 * Q, a=.95)
    fin(c, "A9c")


# ================================================================ 10 抡火
def ember_body(c, name, dim=.42):
    """火都流进剑里了：人暗下去。"""
    im = Image.open(B + "raw/" + name + ".png").convert("RGBA")
    al = im.getchannel("A")
    q = ImageChops.multiply(im.convert("RGB"), Image.new("RGB", im.size, tuple(int(255 * dim * k) for k in (.96, .97, 1.0)))).convert("RGBA")
    q.putalpha(al)
    c.lay(q)
    f = c.fire(name)
    return c.light(f, .9) if f else c


def suck(c, s, x, a, seed=3):
    """从肩、背、长衣上往剑里抽的火丝。x 他站哪儿，a 剑根（世界坐标）。"""
    g = np.random.default_rng(seed)
    segs = []
    for q in ((.30, 1.42), (.10, 1.25), (-.05, 1.0), (-.25, .62), (-.45, .30), (.15, 1.52), (.02, .8), (-.3, .9)):
        z = np.array([x + q[0], -.2, q[1]])
        m = z * .5 + a * .5 + [g.normal(0, .08), 0, .14 + .10 * g.random()]
        segs.append((s.px(smooth_path([a - [0, .2, 0], m, z], 40)), g.uniform(2.2, 4.4) * Q, .9))
    hair(c, segs, (255, 236, 206), 2.6 * Q)
    return hair(c, segs, (255, 244, 224))


def A10a():
    """身上的火全流进剑里，剑拖在水上越长越长。"""
    s = shot(-.3, 11.4)
    s.hid("拖抡", (1.35, 0, 0), fire=.28)
    p = s.last.copy()
    s.hero("架", (4.35, -.2, 0))
    c = go(s, "A10a", x0=.0, dim=.74)
    d = (p[3] - p[0]) / np.linalg.norm(p[3] - p[0])
    a = p[0] + d * .16
    e = np.array([a[0] - 5.2, 0, .14])
    v = s.px(e) - s.px(a)
    Fire(s, 7).wall(-4.7, .1, lambda x: .42 + .2 * np.sin(x * 4), .35, .16, .6, (-.7, -1), .4, .7).on(c, .9, mirror=.7, glow=.4)
    ember_body(c, "A10a", .50)
    Fire(s, 6).blade(s.px(a), v, np.linalg.norm(v), 52 * Q, (-.3, -1.)).on(c, 1., mirror=.7, glow=.5)
    suck(c, s, 1.35, a)
    embers(c, s, (-4.6, 1.2, .1, 1.9), 110, 5)
    splash(c, s.px([-3.7, -.3, 0]), 60 * Q, 60, seed=5, side=1.7)
    fin(c, "A10a", .44)


def A10b():
    """抡过头顶，半个画面都是火。"""
    s = shot(.3, 12.4, .85)
    s.hid("抡顶", (-1.0, 0, 0), fire=.22)
    p = s.last.copy()
    s.hero("上冲", (2.35, -.1, 0), mirror=True)
    c = go(s, "A10b", x0=-.6, dim=.70)
    o = (p[0][0], p[0][2])
    f = Fire(s, 8)
    f.along(swing(s, o, 5.0, 212, 112, y=.2, n=90), lambda u: (44 + 92 * u) * Q, lay=.35, wide=.6, n=66, gain=.62, mix=.08)
    f.along(swing(s, o, 3.9, 204, 114, y=.2, n=70), lambda u: (28 + 66 * u) * Q, lay=.3, wide=.6, n=34, gain=.5, mix=.08)
    f.on(c, .95, mirror=.35, glow=.4)
    ember_body(c, "A10b", .50)
    d = (p[3] - p[0]) / np.linalg.norm(p[3] - p[0])
    v = s.px(p[0] + d) - s.px(p[0])
    Fire(s, 9).blade(s.px(p[0] + d * .16), v, 5.0 * s.ppm, 56 * Q, (-.9, .25)).on(c, 1., mirror=.4, glow=.5)
    suck(c, s, -1.0, p[0] + d * .1)
    embers(c, s, (-5., 2., .4, 6.), 130, 5)
    splash(c, s.px([2.9, -.2, 0]), 60 * Q, 46, seed=5, side=1.4)
    fin(c, "A10b", .44)


def A10c():
    """剑砸进水里，你已经钻到他脚边了。"""
    s = shot(1.0, 12.4, .85)
    s.hid("抡前", (-1.55, 0, 0), fire=.22)
    p = s.last.copy()
    s.hero("穿", (.35, -.35, 0))
    c = go(s, "A10c", x0=-.6, dim=.70)
    o = (p[0][0], p[0][2])
    f = Fire(s, 8)
    f.along(swing(s, o, 5.1, 106, 0, y=.2, n=110), lambda u: (38 + 104 * u ** 1.3) * Q, lay=.38, wide=.6, n=78, gain=.62, mix=.08)
    f.along(swing(s, o, 4.0, 100, 4, y=.2, n=80), lambda u: (22 + 66 * u) * Q, lay=.32, wide=.6, n=38, gain=.5, mix=.08)
    f.on(c, .95, mirror=.3, glow=.4)
    jets(c, s, 3.9, .95, 2.3, 40, 9, lean=.35)
    ember_body(c, "A10c", .50)
    a, b = s.px([p[0][0] + .1, -.2, p[0][2]]), s.px([p[0][0] + 5.2, -.2, .06])
    Fire(s, 9).blade(a, b - a, np.linalg.norm(b - a), 56 * Q, (0., -1.)).on(c, 1., mirror=.7, glow=.5)
    jets(c, s, 3.9, .95, 1.8, 26, 9, back=False, a=.7)
    suck(c, s, -1.55, p[0])
    embers(c, s, (-1., 6., .2, 5.), 130, 5)
    fin(c, "A10c", .44)


if __name__ == "__main__":
    want = [a for a in sys.argv[1:] if a != "lo"] or [k for k in list(globals()) if k[0] == "A" and k[1:2].isdigit()]
    for n in want:
        t = time.time()
        globals()[n]()
        print(n, round(time.time() - t, 1), flush=True)
