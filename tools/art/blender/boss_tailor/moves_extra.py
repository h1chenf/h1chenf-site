"""进游戏才用得上的几段：两套站架的循环、二阶段的滑行、二阶段被架开和瘫，还有两套圆舞的小步版。

姿势沿用已经发给用户看过的那几张（站架、被架开、瘫），这里只补成能循环、能接上的动作。
"""

from engine import Move
from moves_phase1 import LF, OPEN, RF, ready, sanbu
from moves_phase2 import CL, P1, RING, carry, hejian3, held
from taper_math import Curve, Feet, wheel

BAR = 120  # 一小节三拍，两秒


def flat(m, t0, t1):
    """这一段里刃面一直朝镜头（站着、滑着的时候），不跟着刀路翻刃口。"""
    for k in ("edgeR", "edgeL"):
        ks = [q for q in m.keys.get(k, []) if not t0 - 0.01 <= q[0] <= t1 + 0.01]
        m.keys[k] = ks + [(t0, 90), (t1, 90)]
        m.c[k] = Curve(m.keys[k])


def sway(m, base, bars):
    """跟着三拍子轻轻晃：重心左右挪一点，上身跟着拧一点，头再慢半拍。base 是站架的那组姿势。"""
    x, _, z = base["pel"]
    b, s, w = base["torso"]
    for k in range(bars + 1):
        t = k * BAR
        m.key(t, pel=(x, 0, z), torso=(b, s, w), tiltH=base["tiltH"])
        if k < bars:
            m.key(t + 40, pel=(x + 0.022, 0, z - 0.012), torso=(b + 1.4, s + 1.0, w - 3.0), tiltH=base["tiltH"] + 1.5)
            m.key(t + 80, pel=(x - 0.020, 0, z + 0.004), torso=(b - 0.6, s - 0.8, w + 2.0), tiltH=base["tiltH"] - 1.0)


def zhan1(b):
    """一阶段站架（循环一小节）。"""
    m = Move(b, "zhan1", 3 * BAR + 1)
    ready(m, 0)
    flat(m, 0, 9)
    sway(m, dict(pel=(0.17, 0, 1.57), torso=(-2, 3, 8), tiltH=4), 3)
    for k in range(3):
        m.key(k * BAR + 50, thR=-3, thL=22.5)
        m.key(k * BAR + 100, thR=1.5, thL=18.5)
        m.key((k + 1) * BAR, thR=0, thL=20)
    m.feet["R"] = Feet(*RF).plant(3 * BAR + 1)
    m.feet["L"] = Feet(*LF).plant(3 * BAR + 1)
    m.loop = (BAR, 2 * BAR)
    return m


def zhan2(b):
    """二阶段站架（循环一小节）：拖着大剪，指间捏一根线。"""
    m = Move(b, "zhan2", 3 * BAR + 1)
    carry(m, 0)
    m.hand_free("L", [(0, *CL)])
    m.shape["L"] = [(0, P1)]
    sway(m, dict(pel=(0.17, 0, 1.57), torso=(-3, 3, 6), tiltH=5), 3)
    m.feet["R"] = Feet(*RF).plant(3 * BAR + 1)
    m.feet["L"] = Feet(*LF).plant(3 * BAR + 1)
    m.props = lambda t: dict(threads=[held(m, t)])
    m.loop = (BAR, 2 * BAR)
    return m


def huaxing2(b):
    """二阶段的滑行：同一个架子，大剪平拖在身后。"""
    m = Move(b, "huaxing2", 90)
    carry(m, 0)
    zt = 0.10
    m.hand_free(
        "L",
        [
            (0, *CL),
            (16, (0.16, 0.56, -0.14), (0.2, 0.9, -0.1), (0.3, 0.1, -0.9)),
            (62, (0.14, 0.58, -0.10), (0.2, 0.9, 0.0), (0.3, 0.1, -0.9)),
            (90, *CL),
        ],
    )
    m.shape["L"] = [(0, P1), (14, OPEN), (66, OPEN), (84, P1)]
    m.key(
        16,
        yaw=-34,
        lean=9,
        roll=-3,
        pel=(1.0, 0, 1.60),
        torso=(-6, 3, 2),
        look=(0, 2, 1),
        tiltH=6,
        nR=wheel(4),
        thR=-170,
        fzL=zt,
    ).hands_at(16, "R", -0.60, -0.42, -0.10)
    m.key(
        60,
        yaw=-38,
        lean=11,
        roll=-3,
        pel=(4.6, 0, 1.61),
        torso=(-7, 3, 2),
        look=(0, 2, 1),
        tiltH=7,
        nR=wheel(4),
        thR=-172,
        fzL=zt,
    ).hands_at(60, "R", -0.62, -0.42, -0.06)
    carry(m, 86, 5.4)
    m.feet["L"] = Feet(*LF).plant(5).slide(62, 4.72, 0.04, -6, p=1.05).step(76, 5.2, 0.10, 20, lift=0.04).plant(90)
    m.feet["R"] = Feet(*RF).plant(5).air(72, 5.72, -0.08, -30)
    m.key(18, legR=(-20, 8, 38, 56))
    m.key(60, legR=(-26, 8, 30, 60))
    m.props = lambda t: dict(
        threads=(
            [[(-8, 0.03, zt + 0.18), (float(m.feet["L"].at(t)["pos"][0]), 0.03, zt - 0.01), (16, 0.03, zt + 0.18)]]
            if 4 < t < 74
            else []
        )
    )
    return m


def jia2(b):
    """二阶段被架开：大剪被震得翻过肩头，她让它带着往后退半步，再甩回身后拖着。"""
    m = Move(b, "jia2", 60)
    carry(
        m,
        0,
        yaw=-14,
        lean=18,
        pel=(0.40, 0, 1.28),
        torso=(12, -4, 12),
        nR=wheel(12),
        thR=-8,
        wL=1,
        jyR=-0.14,
        jyL=RING,
        tiltH=0,
    )
    m.hands_at(0, "R", 0.74, -0.10, 0.20)
    m.hand_free("L", [(0, *CL)])
    m.shape["L"] = [(0, OPEN), (30, OPEN), (44, P1)]
    m.key(
        5,
        yaw=-32,
        lean=-12,
        roll=3,
        pel=(0.14, 0, 1.46),
        torso=(-16, 6, -14),
        thR=58,
        look=(0, -6, 1),
        tiltH=-8,
    ).hands_at(5, "R", 0.46, -0.20, 0.62)
    m.key(
        14,
        yaw=-40,
        lean=-13,
        roll=2,
        pel=(-0.02, 0, 1.42),
        torso=(-13, 7, -18),
        thR=100,
        look=(0, -2, 1),
        tiltH=-6,
        wL=0.6,
    ).hands_at(14, "R", 0.10, -0.32, 0.74)
    m.key(26, thR=164, wL=0).hands_at(26, "R", -0.36, -0.42, 0.36)
    carry(m, 46, -0.12, thR=215)
    m.feet["L"] = (
        Feet(0.62, 0.10, 0).plant(8).step(18, 0.30, 0.12, 10, lift=0.05).plant(26).step(40, -0.10, 0.10, 20, lift=0.05)
    )
    m.feet["R"] = (
        Feet(-0.30, -0.14, -30)
        .plant(3)
        .step(10, -0.62, -0.16, -50, lift=0.08)
        .plant(28)
        .step(44, 0.18, -0.08, -30, lift=0.05)
    )
    return m


def tan2(b):
    """二阶段的瘫：大剪往地里一插，她抓着剪柄滑跪下去，额头抵着刃喘。"""
    m = Move(b, "tan2", 186)
    carry(m, 0)
    m.hand_free(
        "L",
        [
            (0, *CL),
            (10, (0.20, 0.50, -0.20), (0.3, 0.6, -0.6), (0.2, -0.4, -0.8)),
            (31, (0.34, 0.26, -0.50), (0.5, -0.1, -0.8), (-0.6, -0.4, -0.4)),
            (142, (0.34, 0.26, -0.50), (0.5, -0.1, -0.8), (-0.6, -0.4, -0.4)),
            (182, *CL),
        ],
    )
    m.shape["L"] = [(0, P1), (8, OPEN), (160, OPEN), (180, P1)]
    m.key(7, lean=-8, pel=(0.06, 0, 1.50), torso=(-12, 4, 0), look=(0, -22, 1), thR=-120).hands_at(
        7, "R", -0.40, -0.44, 0.0
    )
    m.key(
        20,
        yaw=-36,
        lean=12,
        pel=(0.02, 0, 0.98),
        torso=(14, 2, 0),
        look=(0, 22, 1),
        thR=-98,
        jyR=-0.16,
        jyL=RING,
        nR=wheel(4),
    ).hands_at(20, "R", 0.52, -0.16, 0.46)
    m.key(
        31,
        yaw=-38,
        lean=16,
        roll=0,
        pel=(-0.12, 0, 0.55),
        torso=(20, 4, 2),
        look=(0, 34, 1),
        neck=10,
        tiltH=8,
        thR=-93,
        jyR=-0.12,
    ).hands_at(31, "R", 0.62, -0.10, 0.88)
    m.key(60, pel=(-0.13, 0, 0.535), torso=(23, 4, 2), neck=13).hands_at(60, "R", 0.63, -0.10, 0.895)
    m.key(92, pel=(-0.12, 0, 0.55), torso=(19, 4, 2), neck=9).hands_at(92, "R", 0.62, -0.10, 0.88)
    m.key(124, pel=(-0.13, 0, 0.535), torso=(23, 4, 2), neck=13).hands_at(124, "R", 0.63, -0.10, 0.895)
    m.key(
        140, yaw=-38, lean=16, pel=(-0.12, 0, 0.55), torso=(20, 4, 2), look=(0, 28, 1), neck=8, tiltH=8, thR=-93
    ).hands_at(140, "R", 0.62, -0.10, 0.88)
    m.key(157, yaw=-34, lean=14, pel=(0.0, 0, 0.98), torso=(14, 2, 0), look=(0, 4, 1), neck=0, thR=-100).hands_at(
        157, "R", 0.46, -0.20, 0.44
    )
    carry(m, 182, 0.0)
    m.feet["R"] = (
        Feet(*RF)
        .plant(10)
        .step(22, -0.44, -0.12, -30, lift=0.03)
        .slide(32, -0.74, -0.14, -26, heel=62)
        .plant(142, heel=62)
        .step(158, 0.30, -0.10, -20, lift=0.05)
        .plant(186)
    )
    m.feet["L"] = (
        Feet(*LF)
        .plant(14)
        .step(30, -0.72, 0.14, 8, lift=0.03)
        .plant(148, heel=62)
        .step(174, 0.02, 0.10, 20, lift=0.05)
        .plant(190)
    )
    return m


def near(move, name, k, about=None):
    """同一招的小步版：主角贴着她、或者前面没地方时用，拍子和姿势一模一样，只是走得少。
    about = (从第几格, 到第几格)：中间那一整圈只转半圈，后面两下打身后（主角闪到她背后去了）。"""

    def f(b):
        m = move(b).shorter(k)
        m.name = name
        return m.about(*about) if about else m

    return f


MOVES = dict(
    zhan1=zhan1,
    zhan2=zhan2,
    huaxing2=huaxing2,
    jia2=jia2,
    tan2=tan2,
    sanbu_jin=near(sanbu, "sanbu_jin", 0.30),
    sanbu_hui=near(sanbu, "sanbu_hui", 0.30, (50, 80)),
    hejian3_jin=near(hejian3, "hejian3_jin", 0.35),
    hejian3_hui=near(hejian3, "hejian3_hui", 0.35, (50, 80)),
)
