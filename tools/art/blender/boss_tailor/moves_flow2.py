"""二阶段的连打：两片铆成一把比人还长的大剪。人不是在挥它，是被它带着走：先拧胯、剪子后到，抡过去收不住，就顺着那股劲接下一下。

所有招也只在两个架子之间走（同 moves_flow1.py）：
  T  左脚在前、身子拧向右，大剪拖在身后，尖蹭着地；左手空着，指着人
  F  右脚在前、身子拧向左：刚抡完一下，大剪扛在左肩后头
T 到 F 是从右下抡到左上（剪尖的角度往大里走，-150 到 150），F 到 T 是从左上劈到右下，来回正好一个歪着的 8 字。
"""

import math
import numpy as np
from engine import Move
from moves_flow1 import K, feet
from moves_phase1 import INV, OPEN
from moves_phase2 import RING, S2, pair
from taper_math import wheel

TR, TL = (-0.70, -0.12, -70), (0.54, 0.10, 0)  # T 的右脚、左脚（胯在 0）
FR, FL = (0.66, -0.10, 0), (-0.74, 0.12, 50)  # F 的右脚、左脚


def S(m, t, hand=None, n=None, th=None, open=None, **kw):
    """一格姿势（大剪）：hand = 右手离胯多远（前后、左右、高），n / th = 剪尖在哪个面里、朝哪，open = 张开几度。"""
    for k, v in (("nR", n), ("thR", th), ("open", open)):
        if v is not None:
            kw[k] = v
    K(m, t, **kw)
    if hand is not None:
        m.hands_at(t, "R", *hand)
    return m


def T(m, t, x=0.0, turn=0.0, dz=0.0, th=-150, **kw):
    """架子 T：大剪拖在身后。th 写哪一圈由各招自己定（-150 = 210）。"""
    d = dict(yaw=-44 + turn, lean=13, roll=0, p=(x, 1.12 + dz), tor=(10, 6, -14), look=(turn, 2, 1), neck=0, tiltH=4)
    d.update(hand=(-0.34, -0.40, 0.04), n=wheel(8), th=th, open=3, joint=1, size=S2, jyR=RING, jyL=RING, wR=1)
    d.update(kw)
    return S(m, t, **d)


def F(m, t, x=0.0, turn=0.0, dz=0.0, th=150, **kw):
    """架子 F：右脚在前，大剪扛在左肩后头，两只手都在柄上。"""
    d = dict(yaw=30 + turn, lean=16, roll=0, p=(x, 1.06 + dz), tor=(12, -6, 26), look=(turn, 2, 1), neck=0, tiltH=0)
    d.update(hand=(0.16, 0.20, 0.42), n=wheel(-24), th=th, open=3, joint=1, size=S2, jyR=RING, jyL=RING, wR=1)
    d.update(kw)
    return S(m, t, **d)


POINT = ((0.50, 0.26, 0.02), (0.9, 0.05, 0.25), (0.0, 0.2, -1.0))  # 左手空着：平伸出去指着人
BACK = ((-0.10, 0.60, 0.06), (-0.4, 0.9, 0.1), (-0.3, -0.2, -1.0))  # 甩在身后，稳住身子


def hands(m, *keys, at=(), sd="L"):
    """哪只手空着：keys 是 (格, 1 握着柄 / 0 空着)；at 是空着的时候手在哪，(格, POINT 或 BACK)，不写就一直指着人。右手照左手左右对调。"""
    flip = 1 if sd == "L" else -1
    side = lambda q: tuple((a, b * flip, c) for a, b, c in q)
    m.hand_free(sd, [(t, *side(q)) for t, q in (at or ((0, POINT),))])
    m.shape[sd] = [(t, {"grip": 1.0} if g > 0.5 else OPEN) for t, g in keys]
    for t, g in keys:
        m.key(t, **{"w" + sd: g})


# ---------------- 站、踱、闪 ----------------


def zhan2(b):
    """T 架子站着（循环两秒）：大剪沉，肩膀一沉一起，剪尖在地上慢慢划弧。"""
    n = 120
    m = Move(b, "zhan2", 3 * n + 1)
    for k in range(4):
        t = k * n
        T(m, t)
        if k < 3:
            T(m, t + 36, x=0.05, dz=-0.05, th=-147, lean=15, tor=(13, 7, -18), hand=(-0.36, -0.42, 0.02))
            T(m, t + 70, x=-0.03, dz=-0.01, th=-153, tor=(9, 5, -10), hand=(-0.32, -0.40, 0.07))
            T(m, t + 98, x=-0.05, dz=0.02, th=-152, tor=(8, 5, -11), lean=11)
    hands(m, (0, 0))
    R, L = feet(m, TR, TL)
    R.plant(3 * n + 1)
    L.plant(3 * n + 1)
    m.loop = (n, 2 * n)
    return m


def zou2(b):
    """拖着剪子逼近（循环）：胯先走，剪子在后头拽着，肩膀一步一拧。"""
    n, go = 60, 1.6
    m = Move(b, "zou2", 3 * n + 1)
    R, L = feet(m, TR, TL)
    for k in range(3):
        t, x = k * n, k * go
        T(m, t, x=x)
        T(m, t + 15, x=x + 0.40, dz=0.05, yaw=-34, tor=(12, 4, -20), th=-153, hand=(-0.42, -0.36, 0.06))
        T(m, t + 30, x=x + 0.86, dz=-0.02, yaw=-20, tor=(13, 5, -30), th=-148, hand=(-0.40, -0.38, 0.04))
        T(m, t + 45, x=x + 1.22, dz=0.05, yaw=-34, tor=(11, 5, -20), th=-153, hand=(-0.40, -0.38, 0.06))
        R.plant(t + 2).step(t + 26, x + go - 0.70, -0.20, -40, lift=0.11).plant(t + n, yaw=-70)
        L.plant(t + 31).step(t + 56, x + go + 0.54, 0.10, 0, lift=0.11).plant(t + n)
    T(m, 3 * n, x=3 * go)
    hands(m, (0, 0))
    m.loop = (n, 2 * n)
    return m


def tui2(b):
    """拖着剪子往后绕（循环）：剪子横到身侧，尖一路划着地。"""
    n, go = 56, -1.35
    m = Move(b, "tui2", 3 * n + 1)
    R, L = feet(m, TR, TL)
    for k in range(3):
        t, x = k * n, k * go
        T(m, t, x=x)
        T(m, t + 14, x=x - 0.32, dz=0.04, yaw=-52, tor=(9, 5, -8), th=-152)
        T(m, t + 28, x=x - 0.70, dz=-0.02, yaw=-62, tor=(11, 6, -2), th=-149, hand=(-0.30, -0.40, 0.05))
        T(m, t + 42, x=x - 1.02, dz=0.04, yaw=-54, tor=(9, 5, -8), th=-152)
        L.plant(t + 2).step(t + 24, x + go + 0.54, 0.20, -20, lift=0.09).plant(t + n, yaw=0)
        R.plant(t + 28).step(t + 52, x + go - 0.70, -0.12, -70, lift=0.09).plant(t + n)
    T(m, 3 * n, x=3 * go)
    hands(m, (0, 0))
    m.loop = (n, 2 * n)
    return m


def zhuan2(b):
    """拖着剪子转过来：人先拧，大剪竖着从头顶翻到另一边，换左手接住。走完是反着的 T。"""
    m = Move(b, "zhuan2", 38)
    T(m, 0, th=210)
    S(m, 9, (-0.10, -0.50, 0.34), wheel(24), 168, yaw=-72, lean=8, p=(-0.02, 1.12), tor=(8, 4, -10), look=(-120, 2, 1))
    S(m, 17, (0.06, -0.52, 0.52), wheel(18), 92, yaw=-98, lean=4, p=(-0.02, 1.18), tor=(6, -2, 4), look=(-180, 2, 1))
    S(m, 25, (0.30, -0.46, 0.24), wheel(8), 10, yaw=-124, lean=8, p=(0.0, 1.12), tor=(9, -6, 12), look=(-180, 2, 1))
    T2(m, 34)
    hands(m, (0, 0), (4, 0), (13, 1), (38, 1))
    hands(m, (0, 1), (18, 1), (28, 0), (38, 0), sd="R")
    y = m.yawf
    R, L = feet(m, TR, TL)
    R.plant(6).pivot(20, -70, y).plant(22).step(33, -0.54, -0.10, -180, lift=0.05).plant(38)
    L.plant(4).step(18, 0.70, 0.12, -110, lift=0.05).plant(38)
    return m


def T2(m, t, x=0.0, dz=0.0, th=-30, **kw):
    """反着的 T（人已经转过去了）：左右手脚对调，换左手拎着剪子。"""
    d = dict(yaw=-136, lean=13, roll=0, p=(x, 1.12 + dz), tor=(10, -6, 14), look=(-180, 2, 1), neck=0, tiltH=-4)
    d.update(hand=(0.34, -0.40, 0.04), n=wheel(8), th=th, open=3, joint=1, size=S2, jyR=RING, jyL=RING, wR=1)
    d.update(kw)
    return S(m, t, **d)


def home(m, t0, t1, x, th=210):
    """没有下一招：大剪从左肩后头抬过头顶，放回右边拖着（从 F 收回 T），t0 到 t1。"""
    k = (t1 - t0) / 26
    over = dict(hand=(0.06, 0.02, 1.08), n=wheel(-6), th=th - 48, yaw=6, lean=4, p=(x, 1.20), tor=(-2, 0, 4))
    S(m, t0 + 11 * k, look=(0, 2, 1), **over)
    S(m, t0 + 18 * k, (-0.16, -0.38, 0.52), wheel(8), th - 16, yaw=-30, lean=8, p=(x, 1.18), tor=(6, 5, -10))
    T(m, t1, x=x, th=th)
    m.key(t0 + 14 * k, wL=1)
    m.key(t0 + 22 * k, wL=0)


def hou2(b):
    """后跃：前脚一蹬，人贴着地往后弹，大剪在身侧划一道线。"""
    m = Move(b, "hou2", 48)
    T(m, 0)
    T(m, 6, x=0.10, dz=-0.10, yaw=-52, lean=17, tor=(16, 7, -10), th=-146)
    T(m, 14, x=-1.20, dz=0.14, yaw=-36, lean=6, tor=(12, 3, 0), th=-166, hand=(-0.34, -0.42, 0.20))
    T(m, 22, x=-2.30, dz=-0.02, yaw=-54, lean=5, tor=(16, 7, -10), th=-160, hand=(-0.36, -0.42, 0.14))
    T(m, 31, x=-2.56, dz=-0.10, lean=15, tor=(14, 7, -16), th=-146)
    T(m, 46, x=-2.50)
    hands(m, (0, 0), at=((0, POINT), (14, BACK), (30, POINT)))
    R, L = feet(m, TR, TL)
    R.plant(7).air(20, -3.14, -0.12, -70).plant(48)
    L.plant(10).air(24, -1.96, 0.10, 0).plant(48)
    m.key(15, legR=(-22, 6, 46, 40), legL=(66, 4, 44, 14))
    return m


# ---------------- 从 T 起 ----------------


def liao2(b):
    """拖刀撩：身子一沉，拖在地上的剪尖蹭着地甩到前头，一路撩上去，人跟着长高。主角跳着也够得到。"""
    m = Move(b, "liao2", 92, hits=(20,))
    T(m, 0)
    S(m, 8, (-0.42, -0.42, 0.02), wheel(-8), -156, yaw=-58, lean=16, p=(-0.10, 1.02), tor=(14, 9, -26), tiltH=2)
    S(m, 14, (-0.16, -0.52, 0.02), wheel(-52), -92, yaw=-34, lean=20, p=(0.34, 0.97), tor=(16, 3, -12))
    S(m, 20, (0.62, -0.10, 0.08), wheel(-56), -4, yaw=-2, lean=18, p=(0.86, 0.99), tor=(10, -2, 14), tiltH=0)
    S(m, 25, (0.42, 0.22, 0.40), wheel(-42), 76, yaw=16, lean=6, p=(1.06, 1.18), tor=(-4, -4, 22), look=(0, 12, 1))
    F(m, 32, x=1.12, dz=0.08, th=140, tor=(4, -6, 28), lean=10)
    F(m, 42, x=1.12)
    home(m, 52, 80, 1.06)
    T(m, 90, x=1.04, th=210)
    hands(m, (0, 0), (6, 0), (13, 1))
    R, L = feet(m, TR, TL)
    R.plant(9).step(19.5, 1.78, -0.10, 0, lift=0.12).plant(58).step(74, 0.34, -0.12, -70, lift=0.06).plant(92)
    L.plant(14, yaw=16).slide(30, 0.38, 0.12, 50).plant(66).step(82, 1.58, 0.10, 0, lift=0.08).plant(92)
    return m


def heng2(b):
    """横抡：拧到底再放，大剪贴着腰高平着扫过来，走的是最外头那一圈，够得最远；扫过去人被带得又迈半步。"""
    m = Move(b, "heng2", 102, hits=(31,))
    T(m, 0)
    S(m, 11, (-0.46, -0.36, 0.14), wheel(-30), -172, yaw=-78, lean=8, p=(-0.24, 1.04), tor=(10, 10, -34), tiltH=6)
    S(m, 20, (-0.44, -0.44, 0.16), wheel(-66), -150, yaw=-70, lean=12, p=(-0.10, 1.00), tor=(12, 9, -36))
    S(m, 26, (-0.10, -0.60, 0.14), wheel(-80), -80, yaw=-36, lean=20, p=(0.66, 0.98), tor=(12, 4, -16))
    S(m, 31, (0.62, -0.12, 0.12), wheel(-82), 0, yaw=2, lean=22, p=(1.24, 0.98), tor=(12, -2, 14), tiltH=0)
    S(m, 36, (0.44, 0.34, 0.16), wheel(-76), 62, yaw=26, lean=18, p=(1.50, 1.02), tor=(12, -4, 26))
    F(m, 44, x=1.66, dz=-0.04, th=138)
    F(m, 54, x=1.64)
    home(m, 62, 90, 1.58)
    T(m, 100, x=1.56, th=210)
    hands(m, (0, 0), (8, 0), (17, 1))
    R, L = feet(m, TR, TL)
    R.plant(19).step(30, 2.06, -0.10, 0, lift=0.13).plant(68).step(84, 0.86, -0.12, -70, lift=0.06).plant(102)
    L.plant(6).step(15, 0.40, 0.10, 0, lift=0.03).plant(28, yaw=20).slide(43, 0.92, 0.12, 50).plant(76).step(
        92, 2.10, 0.10, 0, lift=0.08
    ).plant(102)
    return m


def lun2(b):
    """连抡两圈：头一下扫过去不收，整个人被大剪拽着转一整圈，第二下更低、更远。"""
    m = Move(b, "lun2", 124, hits=(28, 53))
    T(m, 0)
    S(m, 10, (-0.46, -0.38, 0.14), wheel(-34), -168, yaw=-70, lean=10, p=(-0.18, 1.04), tor=(11, 9, -30), tiltH=6)
    S(m, 21, (-0.16, -0.58, 0.16), wheel(-78), -96, yaw=-38, lean=16, p=(0.36, 1.02), tor=(12, 5, -20))
    S(m, 28, (0.60, -0.10, 0.20), wheel(-84), 2, yaw=8, lean=14, p=(0.96, 1.04), tor=(8, -2, 10), tiltH=0)
    spin = dict(look=(180, 0, 0.4), tiltH=0)
    S(m, 36, (0.04, 0.60, 0.22), wheel(-85), 94, yaw=106, lean=4, p=(1.34, 1.16), tor=(4, 0, 14), **spin)
    S(m, 44, (-0.60, -0.10, 0.18), wheel(-84), 190, yaw=212, lean=6, p=(1.66, 1.12), tor=(6, 0, 10), **spin)
    S(m, 49, (-0.02, -0.62, 0.10), wheel(-82), 278, yaw=300, lean=14, p=(1.98, 1.02), tor=(10, 2, -2), look=(360, 2, 1))
    S(m, 53, (0.62, -0.12, 0.02), wheel(-80), 358, yaw=356, lean=22, p=(2.36, 0.94), tor=(14, -2, 12))
    S(m, 59, (0.44, 0.32, 0.16), wheel(-66), 432, yaw=384, lean=20, p=(2.62, 0.98), tor=(12, -4, 26))
    F(m, 67, x=2.74, dz=-0.04, turn=360, th=500)
    F(m, 76, x=2.72, turn=360, th=510)
    over = dict(look=(360, 2, 1), lean=4)
    S(m, 95, (0.06, 0.02, 1.08), wheel(-6), 522, yaw=366, p=(2.68, 1.20), tor=(-2, 0, 4), **over)
    S(m, 103, (-0.16, -0.38, 0.52), wheel(8), 554, yaw=330, p=(2.66, 1.18), tor=(6, 5, -10), **over)
    T(m, 112, x=2.64, turn=360, th=570)
    T(m, 122, x=2.62, turn=360, th=570)
    hands(m, (0, 0), (7, 0), (15, 1), (97, 1), (106, 0))
    y = m.yawf
    R, L = feet(m, TR, TL)
    R.plant(15).step(27, 1.66, -0.10, 6, lift=0.12).pivot(44, 0, y).plant(46).step(53, 3.28, -0.10, 360, lift=0.12)
    R.plant(88).step(104, 1.92, -0.12, 290, lift=0.06).plant(124)
    L.plant(28, yaw=30).orbit(45, 2.10, 0.12, (1.62, -0.10), 180, y, 350, lift=0.05, r_mid=0.62).plant(
        53, yaw=370
    ).slide(66, 2.00, 0.12, 410).plant(96).step(112, 3.16, 0.10, 360, lift=0.08).plant(124)
    return m


def ka2(b):
    """连剪三下：大剪在身前一翻、张开，咔、咔、咔，一步一剪，人贴着剪口往前撵；最后一下剪空了就顺手抡到肩上。"""
    m = Move(b, "ka2", 116, hits=(27, 40, 54))
    T(m, 0)
    S(m, 8, (-0.10, -0.58, 0.10), wheel(-60), -96, yaw=-50, lean=14, p=(-0.10, 1.04), tor=(12, 7, -22), tiltH=2)
    grip = dict(jyR=-0.06, jyL=-0.26)
    S(m, 18, (0.40, -0.18, 0.18), wheel(-8), 8, 78, yaw=-46, lean=6, p=(0.18, 1.06), tor=(6, 5, -14), **grip)
    S(m, 22, (0.40, -0.18, 0.18), wheel(4), 8, 84, yaw=-46, lean=6, p=(0.36, 1.04), tor=(6, 5, -14))
    S(m, 27, (0.72, -0.12, 0.14), wheel(4), -2, 4, yaw=-20, lean=20, p=(0.94, 1.00), tor=(12, 0, 2), tiltH=0)
    S(m, 34, (0.44, -0.16, 0.26), wheel(4), 4, 76, yaw=-34, lean=6, p=(1.22, 1.10), tor=(4, 4, -8), tiltH=3)
    S(m, 40, (0.72, -0.12, 0.02), wheel(4), -8, 4, yaw=-16, lean=22, p=(1.76, 0.98), tor=(14, 0, 2), tiltH=0)
    S(m, 47, (0.40, -0.16, 0.30), wheel(4), 14, 100, yaw=-36, lean=2, p=(2.00, 1.12), tor=(0, 5, -10), tiltH=4)
    S(m, 54, (0.78, -0.08, 0.06), wheel(2), -4, 3, yaw=-8, lean=30, p=(2.78, 0.92), tor=(16, -2, 6), tiltH=0)
    S(
        m,
        60,
        (0.66, 0.10, 0.10),
        wheel(-30),
        14,
        3,
        yaw=10,
        lean=26,
        p=(2.94, 0.96),
        tor=(16, -4, 16),
        jyR=RING,
        jyL=RING,
    )
    S(m, 66, (0.44, 0.24, 0.34), wheel(-44), 84, yaw=22, lean=16, p=(2.96, 1.06), tor=(8, -5, 24))
    F(m, 73, x=2.96, th=146)
    F(m, 80, x=2.94)
    home(m, 84, 106, 2.88)
    T(m, 114, x=2.86, th=210)
    hands(m, (0, 0), (6, 0), (14, 1))
    R, L = feet(m, TR, TL)
    L.plant(18).step(26.5, 1.44, 0.10, 0, lift=0.07).plant(33).step(39.5, 2.30, 0.10, 0, lift=0.07).plant(62, yaw=20)
    L.slide(72, 2.24, 0.12, 50).plant(98).step(110, 3.40, 0.10, 0, lift=0.07).plant(116)
    R.plant(19).step(30, 0.62, -0.14, -50, lift=0.05).plant(41).step(53, 3.62, -0.10, 0, lift=0.14).plant(88)
    R.step(100, 2.16, -0.12, -70, lift=0.06).plant(116)
    return m


def chong2(b):
    """拖剪冲：人先窜出去，大剪在后头拖一路，快到跟前猛地一刹，剪子收不住，从身侧抡到前头。"""
    m = Move(b, "chong2", 108, hits=(35,))
    T(m, 0)
    T(m, 8, x=-0.14, dz=-0.14, yaw=-56, lean=20, tor=(16, 7, -20), th=-152)
    low = dict(n=wheel(4), lean=40)
    S(m, 15, (-0.46, -0.32, 0.06), th=-172, yaw=-34, p=(0.80, 1.00), tor=(8, 3, -18), tiltH=-6, **low)
    S(m, 26, (-0.50, -0.30, 0.04), th=-168, yaw=-40, p=(3.30, 0.98), tor=(8, 4, -24), **low)
    S(m, 30, (-0.24, -0.54, 0.10), wheel(-64), -112, yaw=-34, lean=18, p=(4.10, 0.98), tor=(10, 5, -20), tiltH=0)
    S(m, 35, (0.62, -0.12, 0.10), wheel(-74), -2, yaw=4, lean=12, p=(4.54, 1.00), tor=(10, -2, 14))
    S(m, 41, (0.40, 0.34, 0.22), wheel(-62), 78, yaw=28, lean=14, p=(4.72, 1.04), tor=(10, -5, 28))
    F(m, 49, x=4.80, dz=-0.03, th=142)
    F(m, 58, x=4.78)
    home(m, 66, 94, 4.72)
    T(m, 106, x=4.70, th=210)
    hands(m, (0, 0), (20, 0), (29, 1), at=((0, POINT), (14, BACK), (34, BACK)))
    R, L = feet(m, TR, TL)
    L.plant(11).air(29, 4.60, 0.10, 0).slide(36, 5.06, 0.10, 10).plant(40, yaw=20).slide(50, 4.06, 0.12, 50).plant(80)
    L.step(96, 5.24, 0.10, 0, lift=0.08).plant(108)
    R.plant(8).air(34, 5.44, -0.10, 0).plant(72).step(88, 4.00, -0.12, -70, lift=0.06).plant(108)
    m.key(14, legR=(-30, 6, 40, 50))
    m.key(20, legR=(50, 4, 90, 10), legL=(-28, 6, 40, 50))
    m.key(26, legR=(-16, 6, 96, 40), legL=(56, 4, 54, 4))
    return m


def jian2(b):
    """大合剪（红，架不住）：大剪翻到身前，她一边往后坐一边把剪口撑到最大；整个人扑出去合上，剪尖扎在地里，拔两下才拔得动。"""
    m = Move(b, "jian2", 126, hits=(47,))
    T(m, 0)
    S(m, 9, (-0.10, -0.58, 0.10), wheel(-60), -96, yaw=-54, lean=12, p=(-0.12, 1.06), tor=(10, 7, -22), tiltH=2)
    grip = dict(jyR=-0.05, jyL=-0.26)
    S(m, 19, (0.38, -0.18, 0.10), wheel(0), 6, 50, yaw=-54, lean=2, p=(-0.34, 1.04), tor=(2, 7, -20), tiltH=4, **grip)
    S(m, 30, (0.30, -0.20, 0.28), wheel(6), 15, 112, yaw=-60, lean=-5, p=(-0.64, 0.96), tor=(-4, 9, -24), tiltH=6)
    S(m, 41, (0.28, -0.20, 0.32), wheel(6), 17, 120, yaw=-64, lean=-8, p=(-0.80, 0.90), tor=(-6, 10, -26))
    S(m, 47, (0.80, -0.08, -0.02), wheel(3), -4, 4, yaw=-12, lean=28, p=(2.30, 1.00), tor=(16, -2, 6), tiltH=0)
    S(m, 53, (0.74, 0.04, -0.10), wheel(2), -22, 3, yaw=-8, lean=36, p=(2.72, 0.84), tor=(22, 0, 6), look=(0, 6, 1))
    S(m, 64, (0.78, 0.04, -0.12), wheel(2), -21, yaw=-24, lean=22, p=(2.46, 0.98), tor=(18, 2, -2))
    S(m, 72, (0.74, 0.04, -0.12), wheel(2), -22, yaw=-10, lean=34, p=(2.66, 0.86), tor=(22, 0, 4))
    S(m, 84, (0.72, -0.10, 0.0), wheel(-4), -18, yaw=-34, lean=14, p=(2.34, 1.04), tor=(12, 4, -8), jyR=RING, jyL=RING)
    S(m, 95, (0.0, -0.60, 0.10), wheel(-66), -88, yaw=-56, lean=6, p=(2.22, 1.12), tor=(6, 7, -22), look=(0, 2, 1))
    T(m, 106, x=2.20)
    T(m, 124, x=2.18)
    hands(m, (0, 0), (6, 0), (15, 1), (90, 1), (100, 0))
    R, L = feet(m, TR, TL)
    R.plant(14).step(26, -1.40, -0.14, -70, lift=0.05).plant(40).step(47, 3.20, -0.24, 0, lift=0.16).plant(86).step(
        104, 1.48, -0.12, -70, lift=0.06
    ).plant(126)
    L.plant(26).step(36, 0.02, 0.12, 0, lift=0.03).plant(43, yaw=10).slide(56, 1.66, 0.12, 20).plant(98).step(
        114, 2.72, 0.10, 0, lift=0.07
    ).plant(126)
    return m


# ---------------- 从 F 起 ----------------


def xie2(b):
    """反劈：肩上的大剪顺着来路斜着劈回来，左脚跟着跨过去，剪尖一直带到身后，又拖住了。"""
    m = Move(b, "xie2", 72, hits=(24,))
    F(m, 0)
    S(m, 8, (0.06, 0.28, 0.58), wheel(-28), 164, yaw=46, lean=10, p=(-0.12, 1.08), tor=(8, -8, 34), tiltH=2)
    S(m, 17, (0.24, 0.20, 0.72), wheel(-38), 100, yaw=22, lean=12, p=(0.26, 1.14), tor=(6, -4, 24))
    S(m, 24, (0.64, -0.10, 0.12), wheel(-42), 2, yaw=-12, lean=26, p=(0.94, 0.98), tor=(18, 0, -4), tiltH=0)
    S(m, 29, (0.24, -0.50, -0.02), wheel(-56), -72, yaw=-34, lean=22, p=(1.18, 0.97), tor=(16, 5, -20))
    S(m, 33, (-0.12, -0.54, 0.12), wheel(-62), -116, yaw=-42, lean=18, p=(1.26, 1.00), tor=(13, 6, -20))
    T(m, 39, x=1.30, dz=-0.06, th=-146, lean=16)
    T(m, 52, x=1.28)
    T(m, 70, x=1.26)
    hands(m, (0, 1), (29, 1), (38, 0), at=((0, BACK), (36, BACK), (48, POINT)))
    R, L = feet(m, FR, FL)
    L.plant(10).step(23.5, 1.84, 0.10, 0, lift=0.13).plant(72)
    R.plant(20, yaw=-10).slide(38, 0.58, -0.12, -70).plant(72)
    return m


def pi2(b):
    """抡圆了砸：人往上一拔，大剪从背后翻过头顶，连人带剪一起砸下来，剪尖啃进地里；借着往回拽的劲拖到身后。"""
    m = Move(b, "pi2", 98, hits=(33,))
    F(m, 0)
    S(m, 9, (0.10, 0.22, 0.46), wheel(-24), 158, yaw=36, lean=20, p=(-0.14, 0.94), tor=(18, -6, 28), tiltH=6)
    S(
        m,
        18,
        (0.02, 0.02, 0.94),
        wheel(-8),
        128,
        yaw=4,
        lean=-6,
        p=(0.30, 1.32),
        tor=(-14, 0, 4),
        look=(0, 6, 1),
        tiltH=-4,
    )
    S(m, 26, (0.16, -0.02, 1.02), wheel(-2), 96, yaw=-10, lean=0, p=(0.98, 1.44), tor=(-14, 0, -4), look=(0, 8, 1))
    S(m, 33, (0.70, -0.08, 0.02), wheel(2), -10, yaw=-14, lean=32, p=(1.62, 0.92), tor=(24, 0, -4), tiltH=0)
    S(m, 38, (0.68, 0.02, -0.12), wheel(2), -24, yaw=-14, lean=36, p=(1.76, 0.84), tor=(26, 0, -4), look=(0, 8, 1))
    S(m, 47, (0.70, 0.0, -0.10), wheel(0), -23, yaw=-22, lean=28, p=(1.70, 0.92), tor=(20, 2, -6))
    S(m, 56, (0.10, -0.58, 0.08), wheel(-64), -84, yaw=-50, lean=10, p=(1.60, 1.06), tor=(8, 7, -20), look=(0, 2, 1))
    T(m, 65, x=1.56, dz=-0.04)
    T(m, 96, x=1.54)
    hands(m, (0, 1), (56, 1), (64, 0), at=((0, BACK), (60, BACK), (76, POINT)))
    R, L = feet(m, FR, FL)
    L.plant(15).air(32, 2.24, 0.10, 0).plant(54).step(64, 2.10, 0.10, 0, lift=0.04).plant(98)
    R.plant(18).air(35, 0.90, -0.12, -40).plant(98, yaw=-70)
    m.key(23, legL=(58, 6, 80, 20), legR=(-14, 6, 34, 46))
    m.key(29, legL=(52, 6, 26, 0), legR=(-20, 6, 50, 40))
    m.fly(18, 32, 0.10)
    return m


# ---------------- 主角在背后 ----------------


def hui3(b):
    """回身撩（从 T）：剪尖本来就拖在他脚边，她不转身先把它挑起来，人再跟着拧过去；大剪翻过头顶，换左手拖住。走完是反着的 T。"""
    m = Move(b, "hui3", 68, hits=(18,))
    T(m, 0, th=210)
    S(m, 7, (-0.28, -0.42, 0.0), wheel(12), 214, yaw=-62, lean=16, p=(0.06, 0.99), tor=(16, 2, -4), look=(-120, -4, 1))
    S(m, 13, (-0.48, -0.36, 0.12), wheel(14), 194, yaw=-88, lean=8, p=(-0.06, 1.02), tor=(8, -4, 6), look=(-180, 0, 1))
    S(
        m,
        18,
        (-0.60, -0.28, 0.30),
        wheel(14),
        166,
        yaw=-106,
        lean=2,
        p=(-0.20, 1.12),
        tor=(-2, -6, 10),
        look=(-180, 2, 1),
    )
    S(m, 24, (-0.22, -0.42, 0.72), wheel(12), 106, yaw=-122, lean=-4, p=(-0.28, 1.24), tor=(-8, -6, 12))
    S(m, 32, (0.26, -0.46, 0.34), wheel(8), 20, yaw=-134, lean=8, p=(-0.24, 1.14), tor=(8, -6, 14))
    T2(m, 41, x=-0.20, dz=-0.04, th=-26)
    T2(m, 66, x=-0.18)
    hands(m, (0, 0), (5, 0), (13, 1), (68, 1))
    hands(m, (0, 1), (24, 1), (34, 0), (68, 0), sd="R")
    y = m.yawf
    R, L = feet(m, TR, TL)
    R.plant(5).pivot(22, -60, y).plant(68, yaw=-180)
    L.plant(12).step(27, 0.52, 0.12, -110, lift=0.05).plant(68)
    return m


def hui4(b):
    """回身砸（从 F）：扛在肩上的大剪直接往背后砸下去，人被它带着往左拧过来，剪尖蹭着地绕到另一边。走完是反着的 T。"""
    m = Move(b, "hui4", 72, hits=(21,))
    F(m, 0)
    S(m, 7, (0.10, 0.22, 0.56), wheel(-20), 142, yaw=44, lean=10, p=(0.04, 1.10), tor=(6, -6, 30), look=(120, 0, 0.8))
    S(m, 14, (-0.30, 0.22, 0.62), wheel(-26), 152, yaw=92, lean=8, p=(-0.12, 1.12), tor=(6, -2, 20), look=(180, 0, 1))
    S(m, 21, (-0.64, 0.04, 0.12), wheel(-44), 182, yaw=138, lean=22, p=(-0.44, 1.00), tor=(16, 2, 4), look=(180, 2, 1))
    S(m, 27, (-0.30, -0.50, 0.0), wheel(-60), 254, yaw=176, lean=20, p=(-0.60, 0.98), tor=(14, 0, 4))
    S(m, 34, (0.24, -0.48, 0.06), wheel(-30), 314, yaw=206, lean=15, p=(-0.64, 1.04), tor=(10, -4, 10))
    T2(m, 42, x=-0.62, dz=-0.05, th=332, yaw=224, look=(180, 2, 1))
    for t, v in ((0, 0), (10, 90), (18, 45), (32, 0)):
        m.key(t, elbR=v)
    T2(m, 70, x=-0.60, th=330, yaw=224, look=(180, 2, 1))
    hands(m, (0, 1), (72, 1))
    hands(m, (0, 1), (32, 1), (42, 0), (72, 0), sd="R")
    y = m.yawf
    R, L = feet(m, FR, FL)
    R.plant(8).step(20, -1.20, 0.10, 170, lift=0.08, via=(-0.2, 0.42)).plant(72, yaw=180)
    L.plant(6).pivot(30, 20, y).plant(34).step(46, 0.08, -0.12, 250, lift=0.04).plant(72)
    return m


# ---------------- 挡、卸、露空子 ----------------


def bo4(b):
    """提柄挡：不收剪子，把柄那头往上一提，两个铁环横在身前磕开来刀。第 4 格是碰上的那一下。"""
    m = Move(b, "bo4", 26, hits=(4,))
    T(m, 0)
    S(m, 4, (0.02, -0.34, 0.34), wheel(12), -138, yaw=-38, lean=10, p=(0.06, 1.12), tor=(8, 3, -6), tiltH=2)
    S(m, 9, (-0.14, -0.38, 0.28), wheel(12), -146, yaw=-58, lean=3, p=(-0.12, 1.14), tor=(2, 8, -22), tiltH=8)
    T(m, 22, x=-0.12)
    hands(m, (0, 0), at=((0, POINT), (5, BACK), (20, POINT)))
    R, L = feet(m, TR, TL)
    R.plant(26)
    L.plant(5).slide(13, 0.42, 0.10, 0).plant(26)
    return m


def bo5(b):
    """竖柄挡：肩膀往里一顶，大剪斜着立起来，来刀磕在铆钉上。"""
    m = Move(b, "bo5", 26, hits=(4,))
    T(m, 0)
    S(m, 4, (0.10, -0.52, 0.22), wheel(14), -128, yaw=-52, lean=17, p=(0.12, 1.10), tor=(14, 5, -14), tiltH=4)
    S(m, 9, (-0.06, -0.50, 0.16), wheel(14), -138, yaw=-36, lean=8, p=(-0.04, 1.10), tor=(8, 4, -4), tiltH=0)
    T(m, 22, x=-0.06)
    hands(m, (0, 0), at=((0, POINT), (5, BACK), (20, POINT)))
    R, L = feet(m, TR, TL)
    R.plant(26)
    L.plant(26)
    return m


def jie3(b):
    """借力抡圆：大剪被架得弹回来，她不去拽，让它从头顶翻到身后、再从脚边兜回来，抡满一整圈撩上去。落到 F。"""
    m = Move(b, "jie3", 100, hits=(41,))
    S(m, 0, (0.60, -0.10, 0.16), wheel(-50), 0, 3, yaw=4, lean=18, p=(0.0, 1.04), tor=(12, -2, 14), look=(0, 2, 1))
    m.key(0, joint=1, size=S2, jyR=RING, jyL=RING, wR=1, neck=0, tiltH=0)
    S(m, 7, (0.26, -0.16, 0.70), wheel(-10), 74, yaw=-24, lean=-12, p=(-0.26, 1.20), tor=(-14, 4, -8), look=(0, -4, 1))
    S(m, 15, (-0.20, -0.44, 0.60), wheel(12), 146, yaw=-62, lean=-8, p=(-0.66, 1.20), tor=(-6, 9, -26), tiltH=4)
    S(m, 23, (-0.46, -0.44, 0.08), wheel(4), 200, yaw=-70, lean=6, p=(-0.80, 1.04), tor=(8, 10, -32), look=(0, 0, 1))
    S(m, 30, (-0.38, -0.50, 0.04), wheel(-34), 226, yaw=-62, lean=16, p=(-0.60, 0.98), tor=(14, 7, -26))
    S(m, 36, (-0.06, -0.58, 0.04), wheel(-58), 280, yaw=-30, lean=20, p=(0.14, 0.97), tor=(14, 3, -10), tiltH=0)
    S(m, 41, (0.62, -0.10, 0.08), wheel(-56), 358, yaw=0, lean=18, p=(0.70, 1.00), tor=(10, -2, 14))
    S(m, 46, (0.42, 0.22, 0.40), wheel(-42), 436, yaw=16, lean=6, p=(0.92, 1.18), tor=(-4, -4, 22), look=(0, 12, 1))
    F(m, 53, x=0.98, dz=0.04, th=502)
    F(m, 60, x=0.98, th=510)
    home(m, 64, 90, 0.92, th=570)
    T(m, 98, x=0.90, th=570)
    hands(m, (0, 1), (76, 1), (86, 0))
    R, L = feet(m, FR, FL)
    R.plant(7).step(17, -1.42, -0.14, -80, lift=0.07).plant(31).step(40.5, 1.62, -0.10, 0, lift=0.13).plant(68).step(
        82, 0.20, -0.12, -70, lift=0.06
    ).plant(100)
    L.plant(3).step(12, -0.26, 0.12, 0, lift=0.05).plant(37, yaw=16).slide(50, 0.24, 0.12, 50).plant(74).step(
        90, 1.44, 0.10, 0, lift=0.08
    ).plant(100)
    return m


def jia2(b):
    """被架开三次，露出空子：大剪弹过头顶往后坠，人被它拽得连退三步，跪下去撑着柄喘，再一使劲拖起来。"""
    m = Move(b, "jia2", 72)
    S(m, 0, (0.60, -0.10, 0.16), wheel(-50), 0, 3, yaw=4, lean=18, p=(0.0, 1.04), tor=(12, -2, 14), look=(0, 2, 1))
    m.key(0, joint=1, size=S2, jyR=RING, jyL=RING, wR=1, neck=0, tiltH=0)
    S(
        m,
        6,
        (0.22, -0.18, 0.74),
        wheel(-10),
        78,
        yaw=-24,
        lean=-14,
        p=(-0.28, 1.18),
        tor=(-18, 4, -10),
        look=(0, -8, 0.6),
    )
    S(m, 13, (-0.24, -0.44, 0.62), wheel(12), 148, yaw=-56, lean=-18, p=(-0.94, 1.18), tor=(-14, 9, -22), tiltH=-12)
    S(m, 21, (-0.44, -0.42, 0.10), wheel(8), 204, yaw=-60, lean=-4, p=(-1.50, 1.00), tor=(4, 9, -18), tiltH=6)
    knee = dict(look=(0, -14, 0.6), n=wheel(8))
    S(m, 28, (-0.30, -0.44, 0.10), th=206, yaw=-50, lean=20, p=(-1.66, 0.76), tor=(28, 5, -8), tiltH=16, **knee)
    S(m, 38, (-0.32, -0.44, 0.12), th=205, yaw=-54, lean=14, p=(-1.62, 0.81), tor=(20, 7, -12), tiltH=10, **knee)
    S(m, 47, (-0.30, -0.44, 0.10), th=206, yaw=-50, lean=19, p=(-1.65, 0.77), tor=(26, 5, -8), tiltH=14, **knee)
    S(m, 58, (-0.32, -0.42, 0.08), wheel(8), 208, yaw=-48, lean=14, p=(-1.60, 1.02), tor=(14, 6, -14), look=(0, 0, 1))
    T(m, 68, x=-1.56, th=210)
    hands(m, (0, 1), (10, 1), (18, 0), at=((0, BACK), (26, BACK), (62, POINT)))
    R, L = feet(m, FR, FL)
    R.plant(4).step(13, -0.90, -0.14, -60, lift=0.08).plant(17).step(26, -2.30, -0.12, -70, lift=0.07).plant(72)
    L.plant(2).step(9, -0.52, 0.12, 0, lift=0.05).plant(12).step(21, -1.06, 0.12, 0, lift=0.06).plant(72)
    return m


def _hou(b, nm, feet0):
    """刀被架开，借那股劲往后弹：大剪翻过头顶甩到身后，人跟着它往后跃一大步。feet0 = 起手时右脚、左脚在哪。"""
    m = Move(b, nm, 62)
    S(m, 0, (0.60, -0.10, 0.16), wheel(-50), 0, 3, yaw=4, lean=18, p=(0.0, 1.04), tor=(12, -2, 14), look=(0, 2, 1))
    m.key(0, joint=1, size=S2, jyR=RING, jyL=RING, wR=1, neck=0, tiltH=0)
    S(m, 6, (0.24, -0.16, 0.72), wheel(-10), 78, yaw=-22, lean=-12, p=(-0.30, 1.14), tor=(-14, 4, -8), look=(0, -4, 1))
    S(m, 13, (-0.16, -0.44, 0.56), wheel(10), 150, yaw=-52, lean=-6, p=(-1.14, 1.26), tor=(-2, 8, -22), tiltH=4)
    S(m, 20, (-0.36, -0.42, 0.16), wheel(8), 194, yaw=-56, lean=4, p=(-2.04, 1.16), tor=(10, 8, -18), look=(0, 2, 1))
    T(m, 29, x=-2.46, dz=-0.12, th=212, lean=16, tor=(15, 7, -16))
    T(m, 44, x=-2.40, th=210)
    T(m, 60, x=-2.40, th=210)
    hands(m, (0, 1), (8, 1), (16, 0), at=((0, BACK), (22, BACK), (34, POINT)))
    R, L = feet(m, *feet0)
    first, last = (R, L) if feet0[0][0] > feet0[1][0] else (L, R)
    first.plant(3)
    last.plant(9)
    R.air(22, TR[0] - 2.40, *TR[1:]).plant(62)
    L.air(25, TL[0] - 2.40, *TL[1:]).plant(62)
    m.key(14, legR=(-20, 6, 46, 40), legL=(64, 4, 46, 14))
    return m


def hou3(b):
    """弹开后跃，起手时右脚在前（从 T 抡出来的那几招被架住）。"""
    return _hou(b, "hou3", (FR, FL))


def hou4(b):
    """弹开后跃，起手时左脚在前（从 F 劈下来的那几招被架住）。"""
    return _hou(b, "hou4", ((-0.28, -0.10, -10), (0.90, 0.10, 0)))


# ---------------- 压箱底的两招 ----------------


def chuan2(b):
    """拧身钻过去：剪尖从地上兜到身前指着人，人往后缩成一团，再连人带剪拧成一根锥子钻过去；落地一拧身，剪尖划着地刹住。走完是反着的 T。"""
    m = Move(b, "chuan2", 84, hits=(34,))
    T(m, 0)
    S(m, 7, (-0.10, -0.58, 0.08), wheel(-60), -96, yaw=-56, lean=16, p=(-0.10, 1.02), tor=(13, 7, -22), tiltH=2)
    aim = dict(n=wheel(4), look=(0, 4, 1), tiltH=8)
    S(m, 14, (0.16, -0.38, 0.20), th=-6, yaw=-70, lean=12, p=(-0.40, 1.00), tor=(12, 5, -20), **aim)
    S(m, 21, (0.08, -0.38, 0.22), th=-2, yaw=-74, lean=10, p=(-0.52, 0.95), tor=(12, 6, -24), **aim)
    line = dict(torso=(-2, 0, 0), look=(0, 0, 0), neck=0, tiltH=0)  # 人和剪子拉成一条直线
    m.key(26, yaw=-40, lean=36, spin=0, pel=(0.02, 0, 1.12), torso=(4, 0, -8), look=(0, 0, 0.5), tiltH=0)
    m.key(26, gripR=(0.30, -0.10, 0.42), thR=2, jyR=-0.24, jyL=-0.24)
    m.key(31, yaw=0, lean=82, spin=0, pel=(1.05, 0, 1.28), gripR=(0.02, 0, 0.98), thR=7, jyR=-0.16, jyL=-0.245, **line)
    m.key(47, yaw=0, lean=82, spin=360, pel=(4.80, 0, 1.28), gripR=(0.02, 0, 0.98), thR=7, **line)
    for t in range(31, 48, 2):
        a = math.radians((t - 31) * 22.5)
        m.key(t, nR=(0, -math.cos(a), math.sin(a)))
    S(m, 55, (0.50, -0.26, 0.24), wheel(8), -8, yaw=-66, lean=20, p=(5.90, 1.12), tor=(12, -4, 4), look=(-130, 0, 0.8))
    m.key(55, spin=360, jyR=RING, jyL=RING)
    T2(m, 65, x=6.42, dz=-0.13, th=-24)
    T2(m, 82, x=6.38)
    hands(m, (0, 0), (5, 0), (13, 1), (84, 1))
    hands(m, (0, 1), (54, 1), (63, 0), (84, 0), sd="R")
    R, L = feet(m, TR, TL)
    R.plant(6).step(13, -1.12, -0.16, -60, lift=0.05).plant(25).air(56, 5.62, -0.10, -160).slide(66, 5.84, -0.10, -180)
    R.plant(84)
    L.plant(27).air(53, 6.72, 0.12, -90).slide(66, 7.08, 0.12, -110).plant(84)
    for t in (34, 45):
        m.key(t, legR=(-3, -3, 3, 64), legL=(5, -4, 12, 64))
    m.drag = lambda t: 3.2 if 28 < t < 52 else 1.1
    return m


def zhui2(b):
    """踩着剪子扎下来（红，架不住）：大剪往上一抛，人跟着窜上去，踩在指环上像一根针直扎到底；顺势蹬下来攥住指环，一把拔出来拖到身后。"""
    m = Move(b, "zhui2", 128, hits=(54,))
    at, z0 = 3.3, 1.515 - 0.26  # 扎在哪儿、扎进地里以后铆钉多高
    top = 0.503 * S2 - 0.075  # 铆钉到指环顶上（她的脚踩在那儿）
    out = 100  # 拔出来的那一格

    def oz(t):
        return np.interp(t, [0, 16, 28, 40, 47, 54, 200], [z0 + 0.2, z0 + 0.4, z0 + 1.9, z0 + 2.35, z0 + 1.9, z0, z0])

    def ox(t):
        return np.interp(t, [0, 16, 32, 200], [-0.3, 0.2, at, at])

    T(m, 0)
    T(m, 10, x=0.10, dz=-0.16, yaw=-50, lean=18, tor=(18, 6, -16), th=-146)
    for sd in "RL":
        m.show[sd] = [(0, 1), (13, 0), (out, 1)]
    m.hand_free(
        "L",
        [
            (0, *POINT),
            (12, (0.36, 0.34, -0.30), (0.6, 0.3, -0.5), (0.2, -0.6, -0.6)),
            (28, (0.10, 0.26, 0.60), (0.15, 0.0, 1), (0.2, -1, 0.0)),
            (62, (0.10, 0.26, 0.60), (0.15, 0.0, 1), (0.2, -1, 0.0)),
            (74, (0.24, 0.48, 0.10), (0.4, 0.7, 0.3), (0.1, -0.5, -0.8)),
            (86, (0.40, 0.10, -0.10), (1, -0.1, 0), (0.1, -1, 0)),
            (108, (0.40, 0.10, -0.10), (1, -0.1, 0), (0.1, -1, 0)),
            (120, *POINT),
        ],
    )
    m.shape["L"] = [(0, OPEN), (24, {"pinch": 1.0}), (62, {"pinch": 1.0}), (74, OPEN), (84, {"fine": 1.0})]
    m.shape["L"] += [(102, {"fine": 1.0}), (114, OPEN)]
    m.hand_free(
        "R",
        [
            (0, (-0.1, -0.4, -0.5), (0, 0, -1), (0, 1, 0)),
            (13, (-0.10, -0.46, -0.30), (-0.2, -0.6, -0.7), (-0.3, 0.8, 0)),
            (32, (-0.22, -0.60, 0.02), (-0.4, -1, 0.1), (0.5, -0.1, -0.9)),
            (62, (-0.22, -0.62, 0.05), (-0.4, -1, 0.15), (0.5, -0.1, -0.9)),
            (74, (0.16, -0.56, 0.10), (0.3, -0.8, 0.3), (0.1, 0.5, -0.8)),
            (86, (0.40, -0.10, 0.0), (1, 0.1, 0), (0.1, 1, 0)),
            (128, (0.40, -0.10, 0.0), (1, 0.1, 0), (0.1, 1, 0)),
        ],
    )
    m.shape["R"] = [(0, {"grip": 1.0}), (13, OPEN), (18, INV), (62, INV), (74, OPEN), (84, {"fine": 1.0})]
    # 拔剪：两只手攥在指环上，手不动，身子往后坐
    ring = z0 + 0.53
    for sd, sg, dz, end in (("R", -1, 0.05, 4), ("L", 1, -0.10, 6)):
        q = ((at - 0.11, 0.05 * sg, ring + dz), (1, -0.1 * sg, 0), (0.1, -sg, 0))
        m.hand_world(sd, [(80, *q), (128, *q)], [(80, 0), (87, 1), (out - 1, 1), (out + end, 0)])
    m.key(8, wR=1, wL=0)
    m.key(14, wR=0, wL=0)
    m.key(out - 2, wR=0)
    m.key(out + 5, wR=1)
    for t in (20, 28, 34, 40, 47, 54, 62):
        z = oz(t) + top
        m.key(t, pel=(ox(t) + (0.0 if t > 28 else -0.2), 0, z + 1.66), fzL=z if t >= 28 else 0)
    m.key(22, yaw=-40, lean=-2, torso=(-8, 3, 0), look=(0, 10, 1))
    m.key(40, yaw=-48, lean=0, torso=(-7, 5, -6), look=(0, 26, 1), tiltH=8, ptL=1)
    m.key(62, yaw=-46, lean=4, torso=(2, 6, -6), look=(0, 14, 1), tiltH=8, ptL=1)
    m.key(66, fzL=z0 + top)
    m.key(79, yaw=-30, lean=12, torso=(14, 2, 0), pel=(at - 0.76, 0, 1.36), look=(0, 0, 1), tiltH=4, ptL=0, fzL=0)
    m.key(85, yaw=-28, lean=16, torso=(18, 2, 0), pel=(at - 0.72, 0, 1.14))
    m.key(90, yaw=-24, lean=4, torso=(4, 0, 4), pel=(at - 0.74, 0, 1.34), look=(0, -4, 1))
    m.key(97, yaw=-18, lean=-24, torso=(-14, 0, 4), pel=(at - 1.08, 0, 1.12), look=(0, -8, 1))
    S(m, out + 5, (0.26, -0.18, 0.46), wheel(4), -98, yaw=-32, lean=-20, p=(at - 1.26, 1.32), tor=(-10, 0, 2))
    m.key(out + 5, open=3, joint=1, size=S2, jyR=RING, jyL=RING)
    S(m, out + 12, (0.0, -0.46, 0.14), wheel(6), -124, yaw=-44, lean=-2, p=(at - 1.34, 1.26), tor=(0, 4, -6))
    T(m, out + 21, x=at - 1.30)
    T(m, 128, x=at - 1.30)
    R, L = feet(m, TR, TL)
    L.plant(12).air(29, at - 0.02, 0.0, -30).plant(66).air(81, at - 1.10, 0.10, 10).plant(110)
    L.step(120, at - 1.30 + TL[0], TL[1], TL[2], lift=0.04).plant(128)
    R.plant(12).air(79, at - 0.60, -0.10, -30).plant(out).step(out + 11, at - 1.30 + TR[0], *TR[1:], lift=0.06).plant(
        128
    )
    m.key(72, legL=(30, 4, 50, 52))
    m.key(22, legR=(40, 8, 60, 50), legL=(20, 4, 30, 50))
    m.key(40, legR=(58, 24, 118, 55))
    m.key(54, legR=(66, 26, 124, 55))
    m.key(62, legR=(60, 24, 120, 55))
    m.key(71, legR=(44, 6, 60, 52))

    def f(t):
        if t < 13 or t >= out:
            return {}
        rivet = np.array([ox(t), 0, oz(t)])
        hd = m.frames[min(m.real(t), len(m.frames) - 1)]["wrist"]["L"] + np.array([0, 0, 0.16])
        up = [(at, 0, min(5.6, rivet[2] - 1.62) if t > 26 else 5.6), (at, 0, 0)]
        return dict(
            blades=pair(rivet, (0, 0, -1), 2.0),
            threads=[[tuple(hd), (hd[0] + 0.1, 0, 9.0)]] if 22 < t < 68 else [],
            chalk=[up] if 16 < t < 52 else [],
        )

    m.props = f
    return m


MOVES = dict(
    zhan2=zhan2,
    zou2=zou2,
    tui2=tui2,
    zhuan2=zhuan2,
    hou2=hou2,
    liao2=liao2,
    heng2=heng2,
    lun2=lun2,
    ka2=ka2,
    chong2=chong2,
    jian2=jian2,
    xie2=xie2,
    pi2=pi2,
    hui3=hui3,
    hui4=hui4,
    bo4=bo4,
    bo5=bo5,
    jie3=jie3,
    jia2=jia2,
    hou3=hou3,
    hou4=hou4,
    chuan2=chuan2,
    zhui2=zhui2,
)
