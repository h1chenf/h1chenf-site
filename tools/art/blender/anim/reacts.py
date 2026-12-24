"""挨打的那个人（12-22）：和 skills5.py 的五招一一对着编，出短片、看站位用。不进游戏（游戏里敌人和主角各有自己的受击动作）。

《影之刃零》的打斗是两个人一起编、一起录的：哪一下打在哪、那个人当场怎么弯、往哪退，和出招的人是一条时间线。
这里也一样：快慢用出招那个人的（同一张快慢表、同样的顿帧），站的位置用招谱里 foe(...) 写的那条线，
所以换谁来打、打快打慢，挨打的都对得上。身子用的是主角的骨架（1.75 米），面朝 +x 编，出画面时转 180 度去面对出招的人。
"""
from __future__ import annotations

import numpy as np

from score import HeroStage, plane, wheel
from skills3 import HANG_L

FLING = ((0.40, 0.26, -0.18), (0.8, 0.2, -0.4), (0.0, -1.0, 0.1))       # 左手甩出去
SPREAD = ((0.02, 0.46, -0.10), (0.1, 0.9, 0.2), (0.6, 0.0, -0.8))        # 左手张开（往后倒、躺平）
CLUTCH = ((0.24, 0.02, -0.34), (0.3, -0.8, -0.3), (-0.8, 0.0, 0.2))     # 左手捂肚子
DROOP = ((0.24, 0.16, -0.40), (0.5, 0.0, -0.9), (0.0, -1.0, 0.1))       # 弯着腰，手往下耷拉


class Victim(HeroStage):
    quiet = True
    ARM = dict(low=((0.24, -0.26, -0.40), -34), fold=((0.36, -0.20, -0.36), -62), wide=((0.12, -0.38, -0.24), 6), back=((0.02, -0.46, -0.10), 40))

    def __init__(self, s):
        self.s = s
        super().__init__("挨打", s.n0, s.tm)
        self.m.stops = list(s.m.stops)                  # 顿帧两个人一起顿
        self.x0 = s.foe_at(0)[0]
        self.lh = [(0, HANG_L)]
        self.big = s.kleg                               # 高个子一下子推得更远

    def X(self, t):
        """自己这边往前是正，所以被推着往后退 = 负。"""
        return self.x0 - self.s.foe_at(t)[0]

    def a(self, t, d):
        """第 t tick 挨的那一下，过了 d 个真实 tick（顿帧不算）是招谱的第几 tick。"""
        return self.tm.back(self.tm(t) + d)

    def p(self, t, z, dx=0.0, x=None, hand=None, arm=None, **k):
        """一张姿势：胯高 z，比该站的位置再偏 dx。hand = 左手；arm = 右手和刀（ARM 里的一种）。"""
        if arm:
            g, th = self.ARM[arm]
            k["A"] = (g, wheel(), th)
        self.k(t, pel=((self.X(t) if x is None else x) + dx, 0, z), **k)
        if hand is not None:
            self.lh.append((t, hand))
        return self

    def still(self, t, **k):
        self.ready(t, self.X(t), **k)
        self.lh.append((t, HANG_L))
        return self

    def walk(self, *steps):
        """两只脚轮着往后退：(脚, 起, 落, 落在胯前面多远)。"""
        for sd, t0, t1, d in steps:
            self.foot(sd).plant(t0).step(t1, self.X(t1) + d, None, lift=0.05)

    def drag(self, *steps):
        """脚贴着地被推着滑：(脚, 起, 到, 停在胯前面多远)。"""
        for sd, t0, t1, d in steps:
            self.foot(sd).plant(t0).slide(t1, self.X(t1) + d, None)

    def fall(self, t, land, x0, x1, up=0.0, yaw=0.0):
        """往后飞出去、背着地：t 离地，land 落地；胯从 x0 到 x1；up = 半路再高多少。"""
        q = lambda u: t + (land - t) * u
        self.p(q(0.5), 0.74 + up, x=x0 + (x1 - x0) * 0.55, lean=-6, roll=0, flip=-44, yaw=yaw * 0.6, tor=(16, 0, 0), look=(0, -20, 1), arm="back", hand=SPREAD)
        self.p(land, 0.15, x=x0 + (x1 - x0) * 0.94, lean=0, roll=0, flip=-92, yaw=yaw, tor=(14, 0, 0), look=(0, -30, 1), A=((-0.06, -0.44, -0.22), plane(0, 0), -60), hand=SPREAD)
        self.p(self.a(land, 6), 0.17, x=x1, lean=0, flip=-88, yaw=yaw, tor=(4, 0, 0), look=(0, 0, 1))
        self.lie(self.a(land, 15), x1, yaw)
        for sd, o in (("R", 1), ("L", -1)):
            self.foot(sd).plant(t).air(self.n0 + 40, x1 + 0.8, -0.12 * o)
            leg = "leg" + sd
            self.k(q(0.4), **{leg: (44 + 10 * o, 8, 50 + 12 * o, 24)})
            self.k(land, **{leg: (54 + 14 * o, 8, 34 - 8 * o, 30)})
            self.k(self.a(land, 7), **{leg: (22 + 12 * o, 10, 26 + 14 * o, 36)})
            self.k(self.a(land, 16), **{leg: (6 + 8 * (o > 0), 12, 12 + 18 * (o > 0), 40)})
        return self

    def lie(self, t, x, yaw=0.0):
        return self.p(t, 0.135, x=x, lean=0, roll=0, flip=-90, yaw=yaw, tor=(0, 0, 0), look=(14, 0, 1), A=((-0.10, -0.44, -0.24), plane(0, 0), -62), hand=SPREAD)

    def done(self):
        seen = {}
        for t, h in self.lh:
            seen[round(t, 3)] = h
        self.m.hand_free("L", [(t, *h) for t, h in sorted(seen.items())])
        self.tether()
        self.m.warp = lambda: self.s.m.W                # 逐格对齐
        self.build()
        return self

    def tether(self):
        """高个子一下子把人推出去老远，招谱里那几步跟不上：腿够不着的时候，脚就贴着地被拖过去，人不会飘起来。"""
        m, L = self.m, self.r.L
        reach = 0.985 * (L["tR"] + L["sR"])

        def pull(t, x):
            p = m.c["pel"](t)
            d = max(0.06, reach ** 2 - (p[2] - 0.15) ** 2) ** 0.5
            return float(np.clip(x, p[0] - d, p[0] + d))

        for sd in "RL":
            def at(t, raw=self.m.feet[sd].at):
                o = raw(t)
                if o["kind"] != "air":
                    o["pos"] = (pull(t, o["pos"][0]), o["pos"][1])
                elif o["u"] < 0.5:                      # 离地那一刻从被拖到的地方起
                    o["pos"] = (pull(o["sg"]["t0"], o["pos"][0]), o["pos"][1])
                return o
            self.m.feet[sd].at = at

    def verts(self, k):
        """侧对着看是面朝左的：转 180 度，站到对面去。躺下来时哪儿陷进地里就整个人抬到刚好贴着地。"""
        V = super().verts(k) * np.array([-1.0, -1.0, 1.0]) + np.array([self.x0, 0, 0])
        n = len(self.r.V)
        V[:, 2] += max(0.0, -0.01 - float(np.partition(V[:n, 2], 40)[40]))
        return V


def cuzhu(v):
    X, a = v.X, v.a
    v.still(0).still(10.6)
    # 膝盖挨一脚：前腿一软，人往前栽
    v.p(a(11, 2.5), 0.74, dx=0.02, yaw=-8, lean=26, roll=4, tor=(18, 4, 10), look=(0, 30, 1), arm="low", hand=FLING)
    v.p(a(11, 8), 0.73, yaw=-6, lean=24, roll=3, tor=(16, 2, 6), arm="low", hand=DROOP)
    v.p(23.6, 0.80, yaw=-4, lean=12, roll=0, tor=(8, 0, 0), look=(0, 0, 1), arm="low")
    # 肚子挨一脚：对折，往后滑
    v.p(a(24, 2.5), 0.80, dx=-0.10, yaw=0, lean=36, tor=(30, 0, 0), look=(0, 34, 1), arm="fold", hand=FLING)
    v.p(a(24, 7), 0.74, dx=-0.08, lean=38, tor=(30, 0, 0), arm="fold", hand=CLUTCH)
    v.p(38.6, 0.84, lean=8, tor=(8, 0, 0), look=(0, 0, 1), arm="low", hand=CLUTCH)
    # 头上挨一脚：甩向远处那边
    v.p(a(39, 2.5), 0.82, dx=-0.08, yaw=-34, lean=-6, roll=20, tor=(-6, 20, -30), look=(-40, 0, 1), arm="wide", hand=FLING)
    v.p(a(39, 8), 0.76, dx=-0.08, yaw=-44, lean=-2, roll=16, tor=(4, 14, -24), look=(-30, 0, 1), arm="wide", hand=FLING)
    v.p(48.6, 0.80, yaw=-14, lean=2, roll=5, tor=(6, 4, -8), look=(0, 0, 1), arm="low", hand=DROOP)
    # 斜着劈下来：往后倒
    v.p(a(49, 2), 0.74, dx=-0.06, yaw=0, lean=-8, roll=0, tor=(-8, 0, 0), look=(0, -20, 1), arm="wide", hand=SPREAD)
    v.drag(("R", a(11, 0.5), a(11, 4), -0.02))
    v.walk(("L", 16.5, 20, -0.22))
    v.drag(("R", a(24, 0.5), a(24, 9), 0.10), ("L", a(24, 0.5), a(24, 9), -0.24))
    v.walk(("L", 34, 37.5, -0.26), ("R", a(39, 1), a(39, 6), 0.02), ("L", a(39, 5), a(39, 9), -0.30))
    v.fall(a(49, 3), a(49, 19), X(49) - 0.08, X(49) - 0.95 * v.big)


def zouzhen(v):
    X, a = v.X, v.a
    v.still(0).still(9.6)
    # 大腿、肚子、喉咙：一下比一下高，人从弯腰到仰头
    v.p(a(10, 2), 0.78, dx=-0.04, yaw=12, lean=22, tor=(14, 0, -10), look=(0, 20, 1), arm="low", hand=FLING)
    v.p(16.6, 0.80, yaw=6, lean=14, tor=(8, 0, -4), look=(0, 0, 1), arm="low", hand=DROOP)
    v.p(a(17, 2), 0.82, dx=-0.08, yaw=-6, lean=24, tor=(24, 0, 8), look=(0, 24, 1), arm="fold", hand=CLUTCH)
    v.p(23.6, 0.84, yaw=-2, lean=10, tor=(10, 0, 2), look=(0, 0, 1), arm="low", hand=CLUTCH)
    v.p(a(24, 2), 0.86, dx=-0.08, yaw=8, lean=-14, tor=(-14, 0, -8), look=(0, -34, 1), arm="wide", hand=FLING)
    v.p(a(24, 8), 0.80, dx=-0.04, yaw=6, lean=-6, tor=(-4, 0, -4), look=(0, -10, 1), arm="wide", hand=FLING)
    v.p(39.6, 0.82, yaw=2, lean=8, tor=(8, 0, 0), look=(0, 0, 1), arm="low", hand=DROOP)
    # 整个人扑过来的一针：身子挂在兵器上，两脚拖着往后走
    v.p(a(40, 2), 0.80, dx=-0.04, yaw=0, lean=22, tor=(26, 0, 0), look=(0, 24, 1), arm="fold", hand=FLING)
    v.p(46, 0.80, dx=-0.06, lean=18, tor=(22, 0, 0), look=(0, 14, 1), arm="fold", hand=FLING)
    v.p(50.2, 0.80, lean=16, tor=(20, 0, 0), look=(0, 10, 1), arm="fold", hand=CLUTCH)
    # 横着豁出来：带得人一拧，转着摔下去
    v.p(a(50.5, 2.5), 0.78, dx=0.02, yaw=40, lean=6, roll=8, tor=(4, 6, 24), look=(30, 0, 1), arm="wide", hand=FLING)
    v.walk(("L", a(10, 1), 14.5, -0.24), ("R", 14.5, a(17, 3), 0.06), ("L", a(17, 2), 21.5, -0.26), ("R", 21.8, a(24, 3), 0.02), ("L", a(24, 2), 30, -0.28))
    v.drag(("R", 40.3, 48.5, 0.16), ("L", 40.3, 48.5, -0.24))
    v.fall(a(50.5, 4), a(50.5, 20), X(50.5), X(50.5) - 0.62 * v.big, yaw=24)


def fuxian(v):
    X, a = v.X, v.a
    v.still(0).still(13.6)
    # 脚腕挨了一刀：两腿从底下没了，跪下来
    v.p(a(14, 3), 0.74, dx=0.05, lean=20, tor=(14, 0, 0), look=(0, 20, 1), arm="low", hand=FLING)
    v.p(a(14, 11), 0.46, dx=0.16, lean=14, tor=(12, 0, 0), look=(0, 10, 1), arm="low", hand=DROOP)
    v.p(31.6, 0.45, dx=0.16, lean=6, tor=(8, 0, 4), look=(16, 0, 1), arm="low", hand=DROOP)
    # 背后斜着往上一刀：挑离地面
    v.p(a(32, 3), 0.62, dx=0.18, lean=-4, tor=(-18, 0, 0), look=(0, -30, 1), arm="wide", hand=SPREAD)
    v.p(a(32, 8), 0.90, dx=0.20, lean=6, tor=(-12, 0, 0), look=(0, -16, 1), arm="wide", hand=SPREAD)
    v.p(44.2, 0.98, dx=0.12, lean=22, tor=(4, 0, 0), look=(0, 0, 1), arm="wide", hand=FLING)
    # 脖子后面一刀：往前扑出去，脸朝下趴着
    x = X(44.5) + 0.12
    b = 1.05 * v.big
    q = lambda d: a(44.5, d)
    v.p(q(3), 0.96, x=x + 0.10, lean=34, tor=(12, 0, 0), look=(0, 30, 1), arm="wide", hand=FLING)
    v.p(q(10), 0.66, x=x + b * 0.55, lean=66, tor=(8, 0, 0), look=(0, 10, 1), arm="low", hand=FLING)
    v.p(q(18), 0.17, x=x + b * 0.92, lean=92, tor=(-12, 0, 0), look=(0, -30, 1), A=((0.10, -0.40, 0.30), plane(0, 0), -30), hand=((0.12, 0.40, 0.24), (0.1, 0.4, 0.9), (1.0, 0.0, 0.0)))
    v.p(q(25), 0.16, x=x + b, lean=88, tor=(-4, 0, 0), look=(0, -10, 1))
    v.p(q(34), 0.135, x=x + b, lean=90, tor=(0, 0, 0), look=(20, 0, 1), A=((0.12, -0.40, 0.28), plane(0, 0), -26), hand=((0.12, 0.42, 0.20), (0.1, 0.5, 0.9), (1.0, 0.0, 0.0)))
    k = a(14, 11)
    for sd, y in (("R", -0.13), ("L", 0.13)):
        v.foot(sd).plant(a(14, 0.5)).slide(k, X(k) - 0.24, y, 0, heel=62).plant(a(32, 1.5), heel=62).air(v.n0 + 40, 2.0, y)
    for sd, o in (("R", 1), ("L", -1)):
        leg = "leg" + sd
        v.k(a(32, 8), **{leg: (-6 + 14 * o, 8, 62 - 10 * o, 40)})
        v.k(44.2, **{leg: (-10 + 12 * o, 10, 50 - 14 * o, 44)})
        v.k(q(10), **{leg: (-24 + 10 * o, 12, 40, 50)})
        v.k(q(18), **{leg: (-26 + 8 * o, 10, 30 + 8 * o, 60)})
        v.k(q(28), **{leg: (0, 10, 8 + 8 * (o > 0), 70)})


def pankou(v):
    X, a = v.X, v.a
    v.still(0).still(8.6)
    # 一肘顶上来：仰头，退半步
    v.p(a(9, 2.5), 0.84, dx=-0.08, yaw=-10, lean=-14, tor=(-8, 0, -12), look=(-10, -30, 1), arm="wide", hand=FLING)
    v.p(a(9, 7), 0.80, dx=-0.04, yaw=-4, lean=-4, tor=(4, 0, -4), look=(0, 0, 1), arm="low", hand=FLING)
    # 刀从腰上抹过去：弯着腰，跟着它拧（对方从镜头这边绕过去，自己的左手边）
    v.p(17.2, 0.80, yaw=8, lean=12, tor=(16, 4, 8), look=(20, 10, 1), arm="low", hand=CLUTCH)
    v.p(a(17.5, 5), 0.77, yaw=26, lean=22, tor=(24, 6, 18), look=(30, 14, 1), arm="fold", hand=CLUTCH)
    v.p(29.4, 0.79, yaw=22, lean=16, tor=(16, 2, 12), look=(24, 0, 1), arm="low", hand=CLUTCH)
    # 脚底下一空：平着摔下去，背着地
    x = X(30)
    v.p(a(30, 3), 0.70, x=x - 0.02, yaw=16, lean=0, flip=-26, tor=(14, 0, 4), look=(0, -20, 1), arm="wide", hand=SPREAD)
    v.p(a(30, 10), 0.17, x=x + 0.24, yaw=8, lean=0, flip=-90, tor=(12, 0, 0), look=(0, -20, 1), A=((-0.06, -0.44, -0.22), plane(0, 0), -60), hand=SPREAD)
    e = 41.8
    v.lie(e, x + 0.30, 6)
    # 刀压下来：身子一弹，摊开
    v.p(a(42.5, 2), 0.16, x=x + 0.30, yaw=6, lean=0, flip=-86, tor=(26, 0, 0), look=(0, 20, 1), hand=FLING)
    v.p(a(42.5, 8), 0.14, x=x + 0.30, yaw=6, lean=0, flip=-90, tor=(4, 0, 0), look=(10, 0, 1), hand=SPREAD)
    v.lie(a(42.5, 18), x + 0.30, 6)
    v.walk(("L", a(9, 1), a(9, 7), -0.26), ("R", 13.2, 17.0, 0.12))
    for sd, o in (("R", 1), ("L", -1)):
        v.foot(sd).plant(29.9).air(v.n0 + 40, x + 1.0, -0.12 * o)
        leg = "leg" + sd
        v.k(a(30, 4), **{leg: (56 + 8 * o, 6, 20 + 8 * o, 10)})
        v.k(a(30, 10), **{leg: (62 + 10 * o, 8, 30 - 8 * o, 20)})
        v.k(a(30, 16), **{leg: (22 + 10 * o, 10, 30 + 12 * o, 36)})
        v.k(42.2, **{leg: (12 + 8 * o, 10, 24 + 14 * o, 40)})
        v.k(a(42.5, 3), **{leg: (40 + 8 * o, 10, 50 + 8 * o, 30)})
        v.k(a(42.5, 12), **{leg: (6 + 8 * (o > 0), 12, 12 + 18 * (o > 0), 40)})


def tiaodeng(v):
    X, a = v.X, v.a
    v.still(0).still(18.6)
    # 膝盖撞在胸口：含胸往后退
    v.p(a(19, 2.5), 0.82, dx=-0.10, lean=18, tor=(24, 0, 0), look=(0, 24, 1), arm="fold", hand=FLING)
    # 被两只脚踩着往后压
    v.p(24.5, 0.78, dx=-0.10, lean=-8, tor=(10, 0, 0), look=(0, 0, 1), arm="low", hand=FLING)
    v.p(28.9, 0.74, dx=-0.12, lean=-16, tor=(6, 0, 0), look=(0, 0, 1), arm="low", hand=FLING)
    # 一蹬加一挑：离地，往后飞出去
    v.p(a(29.3, 2.5), 0.86, dx=-0.16, lean=-10, flip=-10, tor=(-14, 0, 0), look=(0, -34, 1), arm="wide", hand=SPREAD)
    v.walk(("L", a(19, 1), a(19, 6), -0.34), ("R", a(19, 4), 25.0, 0.10))
    v.fall(a(29.3, 3), a(29.3, 26), X(29.3) - 0.16, X(29.3) - 1.25 * v.big, up=0.42)


# ---------------------------------------------------------------- 裁缝自己的三招（skills_tailor.py）
def yuangui(v):
    X, a = v.X, v.a
    v.still(0).still(37.6)
    # 小腿被扫：人往下一坐，两手乱甩
    v.p(a(38, 2.5), 0.74, dx=0.05, yaw=-14, lean=20, roll=8, tor=(10, 8, -12), look=(0, 20, 1), arm="wide", hand=FLING)
    v.p(a(38, 8), 0.68, dx=0.05, yaw=-10, lean=24, roll=5, tor=(14, 4, -6), look=(0, 0, 1), arm="low", hand=DROOP)
    v.p(55.6, 0.76, yaw=-4, lean=14, roll=0, tor=(10, 0, 0), look=(0, -6, 1), arm="low", hand=DROOP)
    # 腰上挨一刃：对折，跟着刃拧过去
    v.p(a(56, 2.5), 0.76, dx=-0.08, yaw=-24, lean=30, roll=4, tor=(28, 0, -16), look=(0, 20, 1), arm="fold", hand=CLUTCH)
    v.p(63.6, 0.78, dx=-0.04, yaw=-20, lean=20, roll=2, tor=(20, 0, -10), look=(0, -10, 1), arm="fold", hand=CLUTCH)
    # 靴跟扫在头上：甩向远处那边，转着退开
    v.p(a(64, 2.5), 0.80, dx=-0.10, yaw=-50, lean=-4, roll=20, tor=(-6, 20, -30), look=(-40, 0, 1), arm="wide", hand=FLING)
    v.p(a(64, 8), 0.74, dx=-0.10, yaw=-66, lean=4, roll=16, tor=(8, 14, -22), look=(-30, 10, 1), arm="wide", hand=FLING)
    v.p(82, 0.72, yaw=-34, lean=16, roll=4, tor=(16, 4, -8), look=(0, 10, 1), arm="low", hand=DROOP)
    v.p(98.6, 0.82, yaw=-6, lean=4, roll=0, tor=(4, 0, 0), look=(0, -14, 1), arm="low", hand=DROOP)
    # 斜着甩下来的一刀：仰面倒
    v.p(a(99, 2), 0.76, dx=-0.08, yaw=-10, lean=-10, roll=4, tor=(-10, 6, -10), look=(0, -20, 1), arm="wide", hand=SPREAD)
    v.drag(("R", a(38, 0.5), a(38, 5), -0.10), ("L", a(38, 1), a(38, 6), 0.08))
    v.walk(("R", 47, 51, 0.12), ("L", a(56, 1), a(56, 5), -0.26), ("R", a(64, 1), a(64, 6), 0.04), ("L", a(64, 6), a(64, 12), -0.30), ("R", 80, 86, 0.10), ("L", 87, 93, -0.22))
    v.fall(a(99, 3), a(99, 20), X(99) - 0.08, X(99) - 0.95 * v.big, yaw=-14)


def kaijian(v):
    X, a = v.X, v.a
    v.still(0).still(40)
    # 看见大剪过来，往后让了半步，没让开
    v.p(47.6, 0.84, dx=-0.04, yaw=0, lean=-4, tor=(2, 0, 0), look=(0, -10, 1), arm="low", hand=FLING)
    # 拦腰剪住：对折在剪子上
    v.p(a(48, 2.5), 0.78, dx=-0.04, lean=34, tor=(30, 0, 0), look=(0, 30, 1), arm="fold", hand=FLING)
    v.p(a(48, 8), 0.76, dx=-0.06, lean=28, tor=(26, 0, 0), look=(0, 20, 1), arm="fold", hand=CLUTCH)
    v.p(58, 0.76, dx=-0.06, lean=20, tor=(22, 0, 0), look=(0, 8, 1), arm="fold", hand=CLUTCH)
    v.p(69.6, 0.74, dx=-0.02, lean=18, tor=(20, 0, 0), look=(0, 0, 1), arm="fold", hand=CLUTCH)
    # 撕开：胸口往上掀，两手甩开，仰面飞出去
    v.p(a(70, 2.5), 0.86, dx=-0.10, yaw=8, lean=-16, tor=(-16, 0, 6), look=(0, -34, 1), arm="wide", hand=SPREAD)
    v.walk(("L", 42, 46, -0.20))
    v.drag(("R", a(48, 1), 66, 0.20), ("L", a(48, 1), 66, -0.20))
    v.fall(a(70, 3), a(70, 22), X(70) - 0.12, X(70) - 1.0 * v.big, up=0.10, yaw=16)


def xiemu(v):
    X, a = v.X, v.a
    v.still(0).still(42.6)
    # 左刃从腰上撩过去：弯腰，往镜头这边拧
    v.p(a(43, 2.5), 0.76, dx=-0.06, yaw=22, lean=28, tor=(26, 0, 14), look=(0, 24, 1), arm="fold", hand=FLING)
    v.p(52.6, 0.80, dx=-0.02, yaw=14, lean=16, tor=(16, 0, 8), look=(0, 0, 1), arm="low", hand=CLUTCH)
    # 右刃从胸口往上撩：挺起来，往后仰
    v.p(a(53, 2.5), 0.86, dx=-0.08, yaw=26, lean=-14, roll=-4, tor=(-14, -4, 14), look=(0, -30, 1), arm="wide", hand=SPREAD)
    v.p(a(53, 9), 0.78, dx=-0.04, yaw=20, lean=0, tor=(6, 0, 8), look=(0, 0, 1), arm="low", hand=DROOP)
    # 捂着肚子往后退，抬头看见那条腿
    v.p(70, 0.76, yaw=10, lean=16, tor=(20, 0, 4), look=(0, 4, 1), arm="low", hand=CLUTCH)
    v.p(82, 0.79, yaw=4, lean=8, tor=(12, 0, 0), look=(0, -34, 1), arm="low", hand=CLUTCH)
    v.p(90, 0.78, yaw=2, lean=4, tor=(8, 0, 0), look=(0, -30, 1), arm="low", hand=CLUTCH)
    v.p(92, 0.87, dx=-0.02, yaw=2, lean=1, tor=(5, 0, 0), look=(0, -20, 1), arm="low", hand=CLUTCH)
    # 靴跟砸在头顶上：人被靴底一路压着往下，膝盖先着地，脸朝下拍在地上
    x = X(92)
    v.p(92.6, 0.78, x=x - 0.08, yaw=1, lean=10, tor=(14, 0, 0), look=(0, 0, 1), arm="low", hand=CLUTCH)
    v.p(a(92, 2), 0.54, x=x - 0.30, yaw=0, lean=38, tor=(28, 0, 0), look=(0, 34, 1), arm="low", hand=DROOP)
    v.p(a(92, 4.2), 0.31, x=x - 0.50, lean=70, tor=(18, 0, 0), look=(0, 20, 1), arm="low", hand=FLING)
    v.p(a(92, 6.6), 0.165, x=x - 0.62, lean=92, tor=(0, 0, 0), look=(0, 0, 1), A=((0.10, -0.40, 0.30), plane(0, 0), -30), hand=((0.12, 0.40, 0.24), (0.1, 0.4, 0.9), (1.0, 0.0, 0.0)))
    v.p(a(92, 11), 0.19, x=x - 0.66, lean=88, tor=(-7, 0, 0), look=(0, -8, 1))
    v.p(a(92, 20), 0.135, x=x - 0.68, lean=90, tor=(0, 0, 0), look=(20, 0, 1), A=((0.12, -0.40, 0.28), plane(0, 0), -26), hand=((0.12, 0.42, 0.20), (0.1, 0.5, 0.9), (1.0, 0.0, 0.0)))
    v.walk(("L", a(43, 1), a(43, 6), -0.26), ("R", a(53, 1), a(53, 6), 0.02), ("L", a(53, 5), 66, -0.30), ("R", 68, 75, 0.12))
    for sd, y in (("R", -0.13), ("L", 0.13)):
        v.foot(sd).plant(a(92, 1.5)).air(v.n0 + 40, x - 1.52, y)
    for sd, o in (("R", 1), ("L", -1)):
        leg = "leg" + sd
        v.k(a(92, 4.2), **{leg: (36 + 12 * o, 8, 70, 34)})
        v.k(a(92, 7), **{leg: (0 + 8 * o, 10, 36 + 10 * o, 56)})
        v.k(a(92, 12), **{leg: (-8 + 6 * o, 11, 26 + 8 * o, 62)})
        v.k(a(92, 22), **{leg: (0, 10, 8 + 8 * (o > 0), 70)})


REACTS = dict(cuzhu=cuzhu, zouzhen=zouzhen, fuxian=fuxian, pankou=pankou, tiaodeng=tiaodeng, yuangui=yuangui, kaijian=kaijian, xiemu=xiemu)


def react(move, s):
    """s = 已经 build 好的出招那个人。回挨打那个人，逐格对齐。"""
    v = Victim(s)
    REACTS[move](v)
    return v.done()
