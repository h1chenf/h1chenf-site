"""裁缝的招式编排。一小节三拍（圆舞），每拍 40 tick。"""

import math
import numpy as np
from engine import Move
from taper_math import X, Y, Z, Feet, plane, rot, ry, slerp_m, smooth, unit, wheel

OPEN = {"open": 1.0}
INV = {"invite": 1.0}


def ready(m, t, x=0.0, turn=0.0, **kw):
    k = dict(
        yaw=-26 + turn,
        lean=0,
        roll=0,
        flip=0,
        tilt=0,
        spin=0,
        pel=(x + 0.17, 0, 1.57),
        torso=(-2, 3, 8),
        look=(turn, 2, 1),
        neck=0,
        tiltH=4,
        gripR=(0.12, -0.34, -0.52),
        nR=plane(-62, 0),
        thR=0 + turn,
        gripL=(0.10, 0.36, -0.50),
        nL=plane(-66, -20),
        thL=20 + turn,
        wR=1,
        wL=1,
        joint=0,
        twR=0,
        twL=0,
        ptR=0,
        ptL=0,
        fzR=0,
        fzL=0,
        elbR=0,
        elbL=0,
        kneeR=8,
        kneeL=8,
    )
    k.update(kw)
    m.key(t, **k)
    m.key(t, edgeR=90, edgeL=90)
    q = t + 9 if t < 5 else t - 12
    m.key(q, edgeR=0, edgeL=0)  # 站着的时候刃面朝镜头，出招前翻回刃口


RF = (0.30, -0.08, -30)
LF = (0.02, 0.10, 20)


def sanbu(b):
    """圆舞三步：一、右刃从右上斜斩到左下；二、转一整圈左刃反手撩到左上；三、立到脚尖，双刃一起砸下来。"""
    m = Move(b, "sanbu", 196, hits=(40, 80, 120))
    ready(m, 0)
    # 预备：立起来，两臂张开（请起舞的架子），右刃抽到身后
    m.key(12, ptL=0, ptR=0)
    m.key(
        15,
        yaw=-48,
        pel=(0.02, 0, 1.66),
        torso=(-9, 5, -14),
        look=(0, 2, 1),
        gripR=(-0.02, -0.62, 0.02),
        nR=plane(20, -10),
        thR=-122,
        gripL=(0.50, 0.20, 0.02),
        nL=plane(52, 0),
        thL=6,
        ptL=1,
    )
    m.key(24, ptL=1)
    m.key(
        31,
        yaw=-66,
        lean=4,
        pel=(-0.06, 0, 1.50),
        torso=(2, 8, -28),
        gripR=(-0.12, -0.60, 0.06),
        nR=plane(4, -24),
        thR=-166,
        gripL=(0.56, 0.14, -0.02),
        nL=plane(44, 0),
        thL=10,
        ptL=0,
    )
    m.key(35.5, gripL=(0.28, 0.58, 0.0), thL=74)  # 左手从外侧甩过去，不从胸前穿
    # 一：右脚一大步踏进去，斜斩
    m.key(
        40,
        yaw=-16,
        lean=18,
        roll=-3,
        pel=(0.98, 0, 1.26),
        torso=(12, -4, 14),
        gripR=(0.62, -0.12, -0.16),
        nR=plane(-14, -42),
        thR=0,
        gripL=(-0.26, 0.46, 0.02),
        nL=plane(26, -10),
        thL=146,
    )
    m.key(
        46,
        yaw=40,
        lean=12,
        pel=(1.16, 0, 1.32),
        torso=(6, -6, 30),
        gripR=(0.40, 0.24, -0.30),
        nR=plane(-8, -36),
        thR=88,
        gripL=(-0.10, 0.46, -0.16),
        nL=plane(10, -14),
        thL=164,
    )
    # 顺着刀劲往左转，左刃藏在怀里
    m.key(
        60,
        yaw=182,
        lean=2,
        pel=(1.32, 0, 1.58),
        torso=(-4, 0, 8),
        gripR=(0.36, -0.22, -0.02),
        nR=plane(0, 20),
        thR=196,
        gripL=(0.26, 0.02, -0.30),
        nL=plane(-14, 14),
        thL=178,
        look=(180, 0, 0.3),
    )
    m.key(
        71,
        yaw=284,
        lean=6,
        pel=(1.60, 0, 1.44),
        torso=(8, 4, -22),
        gripR=(0.10, -0.54, 0.02),
        nR=plane(10, 30),
        thR=262,
        gripL=(0.24, -0.14, -0.44),
        nL=plane(-22, 20),
        thL=240,
        look=(360, 0, 1),
    )
    # 二：左刃从右下反手撩到左上
    m.key(
        80,
        yaw=338,
        lean=14,
        roll=4,
        pel=(2.00, 0, 1.30),
        torso=(8, 4, -4),
        gripR=(-0.10, -0.58, -0.04),
        nR=plane(20, 40),
        thR=262,
        gripL=(0.66, 0.10, -0.12),
        nL=plane(8, 48),
        thL=360,
    )
    m.key(
        86,
        yaw=376,
        lean=2,
        pel=(2.14, 0, 1.42),
        torso=(-6, 2, 18),
        gripR=(-0.04, -0.58, 0.02),
        nR=plane(20, 50),
        thR=268,
        gripL=(0.34, 0.46, 0.22),
        nL=plane(16, 52),
        thL=440,
    )
    # 立到脚尖，双刃举过头
    m.key(92, ptR=0, ptL=0)
    m.key(
        102,
        yaw=344,
        lean=-5,
        pel=(2.36, 0, 1.70),
        torso=(-13, 0, -6),
        gripR=(0.12, -0.24, 0.42),
        nR=wheel(6),
        thR=480,
        gripL=(0.12, 0.20, 0.42),
        nL=wheel(-4),
        thL=486,
        look=(360, 6, 1),
        ptR=1,
        ptL=1,
    )
    m.key(
        110,
        yaw=340,
        lean=-4,
        pel=(2.42, 0, 1.70),
        torso=(-15, 0, -10),
        gripR=(0.06, -0.24, 0.43),
        nR=wheel(6),
        thR=500,
        gripL=(0.06, 0.18, 0.43),
        nL=wheel(-4),
        thL=504,
        ptR=1,
    )
    m.key(114, ptR=0, ptL=0)
    # 三：左脚砸进深弓步，双刃落地
    m.key(
        120,
        yaw=334,
        lean=26,
        pel=(3.04, 0, 1.08),
        torso=(24, 0, 2),
        gripR=(0.62, -0.15, -0.12),
        nR=wheel(8),
        thR=352,
        gripL=(0.62, 0.10, -0.10),
        nL=wheel(-5),
        thL=356,
        look=(360, 4, 1),
    )
    m.key(
        127,
        yaw=330,
        lean=28,
        pel=(3.12, 0, 1.00),
        torso=(24, 0, 2),
        gripR=(0.62, -0.17, -0.24),
        nR=wheel(9),
        thR=338,
        gripL=(0.60, 0.12, -0.22),
        nL=wheel(-6),
        thL=342,
    )
    m.key(
        158,
        yaw=330,
        lean=26,
        pel=(3.12, 0, 1.03),
        torso=(22, 0, 2),
        gripR=(0.60, -0.17, -0.26),
        nR=wheel(9),
        thR=338,
        gripL=(0.58, 0.12, -0.24),
        nL=wheel(-6),
        thL=342,
    )
    ready(m, 192, 3.10, 360)
    m.key(192, nR=wheel(0), thR=298, nL=wheel(-14), thL=296, ptR=0, ptL=0)
    y = m.yawf
    m.feet["R"] = (
        Feet(*RF)
        .step(11, -0.42, -0.18, -50, lift=0.06)
        .plant(27)
        .step(37.5, 1.32, -0.12, 2, lift=0.12)
        .pivot(70, 30, y)
        .step(90, 2.36, -0.12, 340, lift=0.08)
        .plant(109)
        .plant(160)
        .step(184, 3.40, -0.08, 330, lift=0.05)
    )
    m.feet["L"] = (
        Feet(*LF)
        .plant(36)
        .orbit(78, 2.46, 0.10, (1.32, -0.12), 180, y, 346, lift=0.06, r_mid=0.62)
        .plant(90)
        .step(97, 2.30, 0.10, 350, lift=0.03)
        .plant(109)
        .step(118.5, 3.62, 0.10, 358, lift=0.14)
        .plant(196)
    )
    m.stop(40, 3).stop(80, 3).stop(120, 7)
    m.breath(126, 162)
    return m


def huaxian(b):
    """踩线滑斩：一根银线绷直，她单脚立上去，整个人放平了顺着线掠过去。"""
    m = Move(b, "huaxian", 128, hits=(56,))
    ready(m, 0)
    zt = 0.30
    m.key(8, pel=(0.06, 0, 1.44), lean=6, torso=(10, 2, 0))
    m.key(8, fzL=0, ptL=0)
    m.key(
        17,
        yaw=-44,
        pel=(0.16, 0, 1.94),
        lean=-2,
        torso=(-9, 6, -10),
        look=(0, 4, 1),
        tiltH=8,
        gripR=(-0.10, -0.46, -0.26),
        nR=wheel(6),
        thR=2,
        gripL=(0.02, 0.26, 0.46),
        nL=wheel(-12),
        thL=118,
        fzL=zt,
        ptL=1,
    )
    m.key(
        40,
        yaw=-48,
        pel=(0.14, 0, 1.95),
        lean=-3,
        torso=(-10, 7, -14),
        look=(0, 4, 1),
        tiltH=9,
        gripR=(-0.16, -0.46, -0.24),
        nR=wheel(6),
        thR=1,
        gripL=(0.0, 0.26, 0.47),
        nL=wheel(-12),
        thL=124,
        fzL=zt,
        ptL=1,
    )
    m.key(
        48,
        yaw=-30,
        lean=44,
        pel=(1.12, 0, 1.66),
        torso=(-4, 0, 0),
        nR=wheel(4),
        thR=-8,
        nL=wheel(-8),
        thL=168,
        ptL=0.6,
        look=(0, 0, 1),
        tiltH=0,
    ).hands_at(48, "R", 0.86, -0.16, 0.24).hands_at(48, "L", -0.10, 0.52, 0.34)
    m.key(
        56,
        yaw=-20,
        lean=60,
        pel=(3.02, 0, 1.44),
        torso=(-12, 0, 4),
        nR=wheel(4),
        thR=-13,
        nL=wheel(-8),
        thL=186,
        ptL=0.4,
    ).hands_at(56, "R", 1.08, -0.14, 0.10).hands_at(56, "L", -0.32, 0.46, 0.26)
    m.key(
        66,
        yaw=-14,
        lean=54,
        pel=(5.46, 0, 1.46),
        torso=(-12, 0, 4),
        nR=wheel(4),
        thR=-12,
        nL=wheel(-8),
        thL=188,
        ptL=0.3,
        fzL=zt,
    ).hands_at(66, "R", 1.02, -0.14, 0.14).hands_at(66, "L", -0.32, 0.46, 0.28)
    m.key(
        78,
        yaw=78,
        lean=20,
        pel=(6.86, 0, 1.34),
        torso=(8, 0, 20),
        gripR=(0.46, -0.02, -0.20),
        nR=wheel(10),
        thR=-6,
        gripL=(0.30, 0.36, -0.24),
        nL=wheel(-20),
        thL=196,
        fzL=0,
        ptL=0,
        look=(120, 0, 0.8),
    )
    m.key(
        88,
        yaw=158,
        lean=8,
        pel=(7.06, 0, 1.36),
        torso=(6, 0, 16),
        gripR=(0.42, 0.10, -0.18),
        nR=wheel(-10),
        thR=150,
        gripL=(0.36, 0.02, -0.32),
        nL=wheel(-30),
        thL=222,
        look=(180, 0, 1),
    )
    ready(m, 122, 6.98, 180)
    m.key(122, nR=wheel(0), thR=242, nL=wheel(-14), thL=244, look=(180, 2, 1))
    m.feet["L"] = (
        Feet(*LF)
        .plant(9)
        .step(15, 0.04, 0.02, -10, lift=0.10)
        .plant(43)
        .slide(68, 6.06, 0.02, -10, p=1.0)
        .step(80, 7.34, 0.12, 150, lift=0.10)
        .plant(100)
        .step(116, 6.90, -0.10, 200, lift=0.05)
    )
    m.feet["R"] = (
        Feet(*RF)
        .plant(9)
        .air(74, 6.62, -0.14, 60)
        .pivot(90, -20, m.yawf)
        .step(108, 6.66, 0.08, 150, lift=0.05)
        .plant(128)
    )
    m.props = lambda t: dict(
        threads=(
            [
                [
                    (-7, 0.02, 0.62),
                    (float(m.feet["L"].at(t)["pos"][0]) if 9 < t < 69 else 3.0, 0.02, 0.29 if 12 < t < 69 else 0.56),
                    (13, 0.02, 0.62),
                ]
            ]
            if t > 4
            else []
        )
    )
    m.key(15, legR=(70, 26, 118, 40))
    m.key(41, legR=(76, 28, 122, 40))
    m.key(48, legR=(-20, 10, 30, 55))
    m.key(56, legR=(-46, 8, 14, 60))
    m.key(64, legR=(-44, 8, 18, 58))
    m.key(70, legR=(-8, 8, 30, 20))
    return m


def fangxian(b):
    """飞刃回线：把右刃连着线甩出去，停在远处打转；她一扯线，刃从背后飞回来。"""
    m = Move(b, "fangxian", 150, hits=(56, 102))
    ready(m, 0)
    m.shape["R"] = [(0, OPEN), (46, OPEN), (52, {"pinch": 1.0}), (108, {"pinch": 1.0}), (112, OPEN)]
    m.show["R"] = [(0, 1), (45, 0), (112, 1)]
    m.key(
        14,
        yaw=-60,
        pel=(0.0, 0, 1.52),
        torso=(0, 6, -16),
        gripR=(-0.10, -0.52, -0.02),
        nR=wheel(14),
        thR=60,
        gripL=(0.50, 0.18, 0.0),
        nL=wheel(-8),
        thL=20,
    )
    m.key(
        32,
        yaw=-92,
        lean=0,
        roll=0,
        pel=(-0.16, 0, 1.42),
        torso=(-6, 10, -24),
        gripR=(-0.16, -0.40, 0.34),
        nR=wheel(12),
        thR=168,
        gripL=(0.50, 0.34, -0.12),
        nL=wheel(-8),
        thL=58,
        look=(0, 2, 1),
    )
    m.key(
        45,
        yaw=-14,
        lean=20,
        pel=(0.62, 0, 1.30),
        torso=(12, -4, 16),
        gripR=(0.72, -0.10, 0.06),
        nR=wheel(6),
        thR=4,
        gripL=(-0.08, 0.46, -0.34),
        nL=wheel(-8),
        thL=-140,
    )
    m.key(50, yaw=10, lean=22, pel=(0.74, 0, 1.26), torso=(14, -4, 22), gripR=(0.70, 0.02, -0.10), nR=wheel(6), thR=-14)
    m.key(
        66,
        yaw=-34,
        lean=-3,
        pel=(0.42, 0, 1.56),
        torso=(-5, 4, -8),
        gripR=(0.62, -0.20, -0.16),
        nR=wheel(0),
        thR=0,
        gripL=(0.06, 0.36, -0.52),
        nL=wheel(-8),
        thL=-116,
        look=(0, 2, 1),
        tiltH=8,
    )
    m.key(
        86,
        yaw=-32,
        lean=-2,
        pel=(0.44, 0, 1.57),
        torso=(-5, 4, -6),
        gripR=(0.63, -0.20, -0.14),
        nR=wheel(0),
        thR=2,
        tiltH=9,
    )
    m.key(
        96,
        yaw=-84,
        lean=-4,
        roll=0,
        pel=(-0.10, 0, 1.38),
        torso=(4, 12, -30),
        gripR=(-0.10, -0.50, -0.10),
        nR=wheel(0),
        thR=0,
        gripL=(0.52, 0.10, -0.10),
        nL=wheel(-8),
        thL=-60,
        tiltH=0,
    )
    m.key(
        104,
        yaw=-100,
        lean=-4,
        pel=(-0.26, 0, 1.34),
        torso=(4, 14, -34),
        gripR=(-0.22, -0.54, 0.06),
        nR=wheel(0),
        thR=10,
        gripL=(0.54, 0.06, -0.08),
        nL=wheel(-8),
        thL=-50,
    )
    m.key(113, yaw=-92, pel=(-0.30, 0, 1.42), torso=(0, 10, -24), gripR=(-0.12, -0.60, 0.10), nR=wheel(10), thR=20)
    ready(m, 144, -0.10)
    m.key(144, nR=wheel(0), thR=-62, nL=wheel(-14), thL=-64)

    def fly(t):
        if not 45 <= t < 112:
            return {}
        h = m.frames[min(m.real(t), len(m.frames) - 1)]["wrist"]["R"]
        far = np.array([5.7, 0, 1.18])
        a = m.frames[m.real(45)]["wrist"]["R"] + np.array([0.3, 0, 0])
        u = 1 - (1 - min(1, (t - 45) / 17)) ** 2.2
        p = a + (far - a) * u
        p[2] += 0.25 * math.sin(math.pi * u)
        if t > 92:
            w = ((t - 92) / 20) ** 1.7
            p = far + (h - far) * w
        an = -(min(t, 64) - 45) * 34 - (max(0, min(t, 92) - 64)) * 9 - (max(0, t - 92)) * 31
        M = ry(-an) @ np.stack([-Z, X, Y], 1)
        ring = p + M[:, 1] * -0.38
        sag = 0.0 if t < 60 or t > 90 else 0.55 * min(1, (t - 60) / 8, (90 - t) / 4)
        pts = [tuple(h + (ring - h) * q - Z * sag * 4 * q * (1 - q)) for q in np.linspace(0, 1, 25)]
        return dict(blades=[(p, M)], threads=[pts])

    m.props = fly
    m.feet["R"] = (
        Feet(*RF)
        .step(12, -0.42, -0.16, -70, lift=0.05)
        .plant(36, heel=6)
        .step(47, 0.18, -0.16, -20, lift=0.06)
        .plant(86)
        .step(97, -0.62, -0.18, -80, lift=0.05)
        .plant(122)
        .step(138, 0.20, -0.08, -30, lift=0.05)
    )
    m.feet["L"] = (
        Feet(*LF)
        .step(20, 0.36, 0.10, -20, lift=0.05)
        .plant(33)
        .step(43, 1.12, 0.12, 0, lift=0.12)
        .plant(52)
        .step(64, 0.70, 0.10, 10, lift=0.05)
        .plant(90)
        .step(104, 0.18, 0.12, -30, lift=0.03)
        .plant(124)
        .step(140, -0.08, 0.10, 20, lift=0.05)
    )
    return m


def hejian(b):
    """合剪（重招，挡不住）：两片在铆钉处交叉，张成一张大口，一步扑出去合上；合上以后卡在地里拔不出来。"""
    m = Move(b, "hejian", 150, hits=(58,))
    ready(m, 0)
    m.key(4, joint=0, open=10)
    m.key(
        14,
        joint=1,
        open=14,
        yaw=-34,
        pel=(0.05, 0, 1.52),
        torso=(6, 2, -8),
        gripR=(0.48, -0.02, -0.30),
        nR=wheel(4),
        thR=4,
        gripL=(0.30, 0.10, -0.30),
        nL=wheel(4),
        thL=0,
    )
    m.key(
        30,
        open=88,
        yaw=-46,
        lean=-4,
        pel=(-0.24, 0, 1.44),
        torso=(-4, 6, -16),
        gripR=(0.68, -0.09, -0.29),
        nR=wheel(6),
        thR=6,
        nL=wheel(6),
        thL=0,
    )
    m.key(
        50,
        open=122,
        yaw=-50,
        lean=-9,
        pel=(-0.42, 0, 1.34),
        torso=(-8, 8, -20),
        gripR=(0.72, -0.10, -0.27),
        nR=wheel(6),
        thR=10,
        look=(0, 3, 1),
    )
    m.key(54, open=118)
    m.key(
        58,
        open=5,
        yaw=-18,
        lean=24,
        pel=(1.86, 0, 1.14),
        torso=(16, 0, 4),
        gripR=(0.62, -0.02, -0.12),
        nR=wheel(4),
        thR=-4,
    )
    m.key(
        64,
        open=3,
        yaw=-14,
        lean=34,
        pel=(2.10, 0, 0.98),
        torso=(22, 0, 6),
        gripR=(0.62, 0.0, -0.20),
        nR=wheel(4),
        thR=-41,
        look=(0, 10, 1),
    )
    m.key(78, open=3, yaw=-24, lean=22, pel=(1.96, 0, 1.08), torso=(20, 0, 0), gripR=(0.70, -0.02, -0.30), thR=-40)
    m.key(88, open=3, yaw=-16, lean=32, pel=(2.06, 0, 1.00), torso=(22, 0, 4), gripR=(0.63, 0.0, -0.22), thR=-41)
    m.key(100, open=4, yaw=-28, lean=16, pel=(1.86, 0, 1.16), torso=(18, 0, -4), gripR=(0.68, -0.02, -0.36), thR=-36)
    m.key(
        112,
        open=20,
        joint=1,
        yaw=-30,
        lean=4,
        pel=(1.72, 0, 1.40),
        torso=(2, 2, -6),
        gripR=(0.50, -0.04, -0.26),
        nR=wheel(4),
        thR=0,
    )
    m.key(124, joint=0, open=30)
    ready(m, 146, 1.60)
    m.key(146, nR=wheel(0), thR=-62, nL=wheel(-14), thL=-64)
    m.feet["R"] = (
        Feet(*RF)
        .step(26, -0.74, -0.18, -60, lift=0.05)
        .plant(48)
        .step(57, 2.52, -0.12, 0, lift=0.12)
        .plant(104)
        .step(124, 1.90, -0.08, -30, lift=0.05)
    )
    m.feet["L"] = (
        Feet(*LF)
        .plant(30)
        .step(40, 0.16, 0.12, -6, lift=0.03)
        .plant(54)
        .slide(68, 1.02, 0.12, -10)
        .plant(106)
        .step(130, 1.62, 0.10, 20, lift=0.05)
    )
    m.stop(58, 8)
    return m


def _hang(m, t0=8):
    """松开的两片剪刃被线吊在她身后。"""

    def f(t):
        if t < t0:
            return {}
        u = smooth((t - t0 + 1) / 20)
        hp = m.frames[min(m.real(t), len(m.frames) - 1)]["h"][m.r.i["hips"]]
        out = []
        th = []
        for k, (dx, dy, z, a) in enumerate(((-0.78, 0.55, 1.98, -8), (-1.16, 0.75, 2.22, 7))):
            s = m.frames[m.real(t0) - 1]["blade"]["RL"[k]]
            q = np.array([hp[0] + dx, dy, z + 0.03 * math.sin(t / 17 + k)])
            M = rot(Y, a + 3 * math.sin(t / 23 + k * 2)) @ np.stack([X, -Z, Y], 1)
            o = s["o"] * (1 - u) + q * u
            Mx = slerp_m(s["M"], M, u)
            out.append((o, Mx))
            ring = o + Mx[:, 1] * -0.45
            th.append([tuple(ring), (ring[0] + 0.25 * (1 if k else -1), dy, 6.5)])
        return dict(blades=out, threads=th)

    return f


def yaowu(b):
    """邀舞（投技）：松开双刃，屈膝行礼，伸手请人跳舞；然后踮着脚尖滑过来。"""
    m = Move(b, "yaowu", 168, hits=(104,))
    ready(m, 0)
    P1 = {"pinch": 1.0}
    m.show["R"] = [(0, 1), (8, 0), (146, 1)]  # 没请到人：两手往身后一摊，吊着的刃落回手里
    m.show["L"] = [(0, 1), (8, 0), (146, 1)]
    m.shape["R"] = [(0, OPEN), (10, OPEN), (24, P1), (78, P1), (92, OPEN), (144, OPEN), (150, {"grip": 1.0})]
    m.shape["L"] = [(0, OPEN), (10, OPEN), (26, INV), (128, INV), (138, OPEN), (150, {"grip": 1.0})]
    m.key(5, wR=1, wL=1)
    m.key(12, wR=0, wL=0)
    m.hand_free(
        "L",
        [
            (0, (0.08, 0.36, -0.44), (0.3, 0, -1), (0, -1, 0)),
            (12, (0.10, 0.60, 0.10), (0.2, 0.8, 0.5), (0.3, 0, 1)),
            (30, (0.30, 0.62, -0.14), (0.25, 1, -0.08), (-0.1, 0.0, 1)),
            (74, (0.30, 0.63, -0.12), (0.25, 1, -0.04), (-0.1, 0.0, 1)),
            (92, (0.26, 0.66, 0.02), (0.2, 1, 0.04), (-0.1, 0.0, 1)),
            (104, (0.30, 0.64, 0.0), (0.3, 1, 0.0), (-0.4, 0.1, 0.8)),
            (126, (0.33, 0.60, -0.04), (0.4, 1, -0.1), (-0.4, 0.1, 0.8)),
            (144, (-0.10, 0.62, -0.10), (-0.4, 0.9, 0.1), (-0.8, -0.3, 0.3)),
            (168, (0.10, 0.36, -0.44), (0.3, 0, -1), (0, -1, 0)),
        ],
    )
    m.hand_free(
        "R",
        [
            (0, (0.10, -0.34, -0.46), (0.3, 0, -1), (0, 1, 0)),
            (12, (0.04, -0.62, 0.06), (0.1, -0.8, 0.5), (0, 0.2, 1)),
            (30, (0.0, -0.52, -0.44), (0.05, -0.62, -0.75), (0.1, 0.6, -0.6)),
            (74, (0.0, -0.52, -0.43), (0.05, -0.62, -0.75), (0.1, 0.6, -0.6)),
            (92, (0.02, -0.64, 0.02), (0.0, -1, 0.12), (0.5, 0.1, -0.8)),
            (104, (0.18, -0.58, 0.06), (0.4, -0.9, 0.1), (0.8, 0.4, -0.3)),
            (126, (0.28, -0.52, 0.02), (0.6, -0.7, 0.0), (0.7, 0.7, -0.2)),
            (144, (-0.12, -0.62, -0.10), (-0.4, -0.9, 0.1), (-0.8, 0.3, 0.3)),
            (168, (0.10, -0.34, -0.46), (0.3, 0, -1), (0, 1, 0)),
        ],
    )
    m.key(12, yaw=-52, pel=(0.10, 0, 1.63), torso=(-9, 0, 0), look=(0, 4, 1), tiltH=0)
    m.key(30, yaw=-70, lean=9, roll=-3, pel=(0.16, 0, 1.17), torso=(12, -6, 8), look=(0, 8, 1), tiltH=11, ptR=0, ptL=0)
    m.key(74, yaw=-70, lean=10, roll=-3, pel=(0.16, 0, 1.15), torso=(13, -6, 8), look=(0, 6, 1), tiltH=13)
    m.key(84, yaw=-62, lean=0, roll=0, pel=(0.30, 0, 1.58), torso=(-5, -2, 8), tiltH=6, ptR=0, ptL=0)
    m.key(92, yaw=-56, lean=0, roll=-5, pel=(1.20, 0, 1.68), torso=(-8, -4, 10), ptR=1, ptL=1)
    m.key(
        104, yaw=-50, lean=3, roll=-8, pel=(3.00, 0, 1.67), torso=(-6, -5, 12), look=(0, 10, 1), tiltH=10, ptR=1, ptL=1
    )
    m.key(128, yaw=-50, lean=3, roll=-6, pel=(3.10, 0, 1.66), torso=(-4, -5, 12), ptR=1, ptL=1)
    m.key(144, yaw=-36, lean=-3, roll=0, pel=(3.06, 0, 1.58), torso=(-9, 0, 6), tiltH=6, ptR=0, ptL=0)
    m.key(142, wR=0, wL=0)
    ready(m, 162, 2.89)
    m.feet["R"] = (
        Feet(*RF)
        .step(26, 0.56, 0.40, -78, lift=0.05)
        .plant(76)
        .step(90, 0.80, 0.04, -60, lift=0.05)
        .slide(106, 2.86, 0.05, -55, p=1.25)
        .plant(134)
        .step(148, 2.89 + RF[0], RF[1], RF[2], lift=0.05)
        .plant(168)
    )
    m.feet["L"] = (
        Feet(*LF)
        .step(18, 0.06, -0.04, -52, lift=0.04)
        .plant(82)
        .step(94, 1.55, 0.02, -48, lift=0.04)
        .slide(106, 3.10, -0.02, -48, p=1.25)
        .plant(146)
        .step(158, 2.89 + LF[0], LF[1], LF[2], lift=0.05)
        .plant(168)
    )
    m.breath(32, 74)
    m.props = _hang(m)
    return m


def yaowu_zhong(b):
    """邀舞被请到了：托起主角的右手，悬着的两片剪刃自己合上，把他腕上的黑线剪断。"""
    m = Move(b, "yaowu_zhong", 90, hits=(44,))
    P1 = {"pinch": 1.0}
    m.show["R"] = [(0, 0)]
    m.show["L"] = [(0, 0)]
    m.shape["L"] = [(0, {"fine": 0.6, "open": 0.4})]
    m.shape["R"] = [(0, P1)]
    m.key(0, wR=0, wL=0)
    m.hand_free(
        "L",
        [
            (0, (0.42, 0.50, -0.10), (0.5, 0.9, -0.1), (-0.6, 0.2, -0.8)),
            (30, (0.40, 0.42, 0.06), (0.5, 0.9, 0.1), (-0.3, 0.3, -0.9)),
            (90, (0.40, 0.42, 0.06), (0.5, 0.9, 0.1), (-0.3, 0.3, -0.9)),
        ],
    )
    m.hand_free(
        "R",
        [
            (0, (0.3, -0.5, 0.0), (0.7, -0.6, 0.0), (0.6, 0.8, -0.2)),
            (30, (-0.12, -0.50, 0.50), (0.15, -0.1, 1), (1, 0.2, 0.0)),
            (44, (-0.10, -0.52, 0.43), (0.15, -0.1, 1), (1, 0.2, 0.0)),
            (90, (-0.10, -0.52, 0.43), (0.15, -0.1, 1), (1, 0.2, 0.0)),
        ],
    )
    m.key(0, yaw=-50, lean=3, roll=-6, pel=(0.10, 0, 1.62), torso=(-4, -5, 12), look=(0, 16, 1), tiltH=8)
    m.key(30, yaw=-46, lean=6, roll=-4, pel=(0.12, 0, 1.55), torso=(4, -7, 10), look=(0, 16, 1), tiltH=14)
    m.key(44, yaw=-44, lean=7, roll=-4, pel=(0.12, 0, 1.55), torso=(5, -7, 12), look=(0, 14, 1), tiltH=15)
    m.feet["R"] = Feet(-0.06, 0.10, -60).plant(90)
    m.feet["L"] = Feet(0.18, -0.02, -40).plant(90)

    def f(t):
        op = 70 * (1 - smooth((t - 36) / 8)) + 6
        c = np.array([1.30, -0.02, 2.16])
        D = unit(np.array([-0.55, 0, -0.84]))
        N = np.array([0, -1.0, 0])
        out = []
        th = []
        for a, sg in ((op / 2, 1), (-op / 2, -1)):
            d = rot(N, a) @ D
            e = np.cross(N, d) * (-sg)
            M = np.stack([e, d, np.cross(e, d)], 1)
            o = c + Y * 0.02 * sg
            out.append((o, M))
            r = o - d * 0.45
            th.append([tuple(r), (r[0] + 0.5 * sg + 0.3, 0, 6.5)])
        return dict(blades=out, threads=th)

    m.props = f
    return m


def zhuanli(b):
    """转离：挨了几下就抽身，裙子像伞一样撑开，转着退出三米多，落定时双刃交叉护在身前。"""
    m = Move(b, "zhuanli", 84)
    ready(m, 0)
    m.key(
        8,
        yaw=-10,
        pel=(0.10, 0, 1.32),
        lean=8,
        torso=(12, 0, 14),
        gripR=(0.34, -0.10, -0.30),
        nR=plane(-20, 0),
        thR=20,
        gripL=(0.10, 0.48, -0.24),
        nL=plane(-20, 0),
        thL=70,
    )
    m.key(
        18,
        yaw=-120,
        pel=(-0.86, 0, 1.66),
        lean=-6,
        torso=(-6, 0, -12),
        gripR=(0.16, -0.42, 0.02),
        nR=plane(-46, 0),
        thR=-120,
        gripL=(0.24, 0.30, 0.0),
        nL=plane(-46, 0),
        thL=-130,
        look=(-60, 0, 0.8),
        ptR=0,
        ptL=0,
    )
    m.key(
        26,
        yaw=-280,
        pel=(-1.62, 0, 1.70),
        lean=-4,
        torso=(-6, 0, -6),
        gripR=(0.10, -0.50, 0.10),
        nR=plane(-50, 0),
        thR=-300,
        gripL=(0.16, 0.48, 0.08),
        nL=plane(-50, 0),
        thL=-310,
        look=(-360, 0, 0.7),
        ptR=1,
    )
    m.key(
        36,
        yaw=-392,
        pel=(-2.66, 0, 1.46),
        lean=4,
        torso=(4, 0, -6),
        gripR=(0.36, -0.16, -0.22),
        nR=plane(40, 30),
        thR=-352,
        gripL=(0.32, 0.14, 0.02),
        nL=plane(-10, -20),
        thL=-368,
        look=(-360, 0, 1),
        ptR=0,
    )
    m.key(
        48,
        yaw=-400,
        pel=(-3.02, 0, 1.22),
        lean=6,
        torso=(10, 0, -6),
        gripR=(0.44, 0.06, -0.34),
        nR=plane(62, 20),
        thR=-352,
        gripL=(0.38, -0.04, 0.02),
        nL=plane(-26, -10),
        thL=-366,
        look=(-360, 2, 1),
    )
    m.key(
        62,
        yaw=-400,
        pel=(-3.04, 0, 1.25),
        lean=6,
        torso=(9, 0, -6),
        gripR=(0.44, 0.06, -0.34),
        nR=plane(62, 20),
        thR=-352,
        gripL=(0.38, -0.04, 0.02),
        nL=plane(-26, -10),
        thL=-366,
        look=(-360, 2, 1),
    )
    m.feet["R"] = (
        Feet(*RF)
        .plant(11)
        .step(18.5, -1.42, -0.04, -150, lift=0.10)
        .pivot(27, -10, m.yawf)
        .air(43, -3.76, -0.16, -420)
        .plant(84)
    )
    m.feet["L"] = (
        Feet(*LF).plant(9).step(14, -0.40, 0.06, -60, lift=0.06).plant(17).air(33, -2.46, 0.10, -370).plant(84)
    )
    m.key(22, legL=(62, 30, 112, 45))
    m.key(28, legL=(40, 30, 70, 45))
    m.key(32, legR=(-26, 10, 20, 50))
    m.key(38, legR=(-30, 12, 16, 40))
    m.fly(27.5, 33, 0.05)
    return m


def beici(b):
    """背刺针脚：人在她身后，她不转身，只回头看一眼，刃在手里一转，从腋下往后扎。"""
    m = Move(b, "beici", 84, hits=(30,))
    ready(m, 0)
    m.key(4, twR=0)
    m.key(13, twR=180)
    m.key(
        14,
        yaw=-18,
        pel=(0.26, 0, 1.50),
        lean=4,
        torso=(4, 2, -10),
        look=(-150, 4, 1),
        gripR=(0.42, -0.20, -0.22),
        nR=wheel(0),
        thR=0,
        gripL=(0.30, 0.22, -0.30),
        nL=wheel(-6),
        thL=40,
    )
    m.key(
        24,
        yaw=-14,
        pel=(0.36, 0, 1.46),
        lean=8,
        torso=(6, 0, -6),
        look=(-152, 4, 1),
        gripR=(0.50, -0.18, -0.16),
        nR=wheel(0),
        thR=2,
        twR=180,
        gripL=(0.36, 0.20, -0.22),
        nL=wheel(-6),
        thL=52,
    )
    m.key(
        30,
        yaw=-42,
        pel=(-0.34, 0, 1.36),
        lean=-10,
        torso=(-2, 10, -22),
        look=(-168, 2, 1),
        gripR=(-0.10, -0.40, -0.20),
        nR=wheel(0),
        thR=-4,
        gripL=(0.46, 0.20, 0.02),
        nL=wheel(-6),
        thL=66,
    )
    m.key(
        36,
        yaw=-46,
        pel=(-0.44, 0, 1.34),
        lean=-12,
        torso=(-2, 12, -24),
        look=(-168, 2, 1),
        gripR=(-0.16, -0.40, -0.18),
        nR=wheel(0),
        thR=-5,
        gripL=(0.46, 0.20, 0.04),
        nL=wheel(-6),
        thL=70,
    )
    m.key(58, twR=180)
    m.key(68, twR=0)
    ready(m, 80, -0.10)
    m.key(80, nR=wheel(0), thR=-62, nL=wheel(-14), thL=-64, look=(0, 2, 1))
    m.feet["R"] = (
        Feet(*RF).plant(18).step(29, -0.92, -0.16, -70, lift=0.06).plant(54).step(72, 0.20, -0.08, -30, lift=0.05)
    )
    m.feet["L"] = Feet(*LF).step(16, 0.42, 0.10, 0, lift=0.04).plant(56).step(78, -0.08, 0.10, 20, lift=0.04)
    m.stop(30, 3)
    return m


def tiaokong(b):
    """挑空：专打跳起来的人。沉下去，双刃从身后贴地兜上来，立到脚尖、一条腿往后翘。"""
    m = Move(b, "tiaokong", 96, hits=(30,))
    ready(m, 0)
    m.key(
        12,
        yaw=-40,
        pel=(-0.02, 0, 1.24),
        lean=16,
        torso=(22, 4, -14),
        gripR=(-0.06, -0.52, -0.28),
        nR=wheel(14),
        thR=-138,
        gripL=(0.02, 0.44, -0.36),
        nL=wheel(-10),
        thL=-140,
        look=(0, -14, 1),
    )
    m.key(
        22,
        yaw=-46,
        pel=(-0.06, 0, 1.12),
        lean=20,
        torso=(26, 4, -18),
        gripR=(-0.14, -0.50, -0.26),
        nR=wheel(16),
        thR=-152,
        gripL=(-0.06, 0.42, -0.34),
        nL=wheel(-10),
        thL=-154,
        look=(0, -18, 1),
    )
    m.key(
        30,
        yaw=-24,
        pel=(0.52, 0, 1.58),
        lean=4,
        torso=(-6, 2, 0),
        gripR=(0.62, -0.16, 0.16),
        nR=wheel(8),
        thR=36,
        gripL=(0.62, 0.16, 0.14),
        nL=wheel(-8),
        thL=28,
        look=(0, -22, 1),
        ptL=0.3,
    )
    m.key(
        37,
        yaw=-20,
        pel=(0.66, 0, 1.71),
        lean=-6,
        torso=(-18, 2, 4),
        gripR=(0.34, -0.20, 0.52),
        nR=wheel(8),
        thR=96,
        gripL=(0.32, 0.20, 0.52),
        nL=wheel(-8),
        thL=90,
        look=(0, -20, 1),
        ptL=1,
    )
    m.key(
        54,
        yaw=-22,
        pel=(0.66, 0, 1.70),
        lean=-5,
        torso=(-16, 2, 2),
        gripR=(0.30, -0.22, 0.50),
        nR=wheel(8),
        thR=100,
        gripL=(0.28, 0.22, 0.50),
        nL=wheel(-8),
        thL=94,
        look=(0, -10, 1),
        ptL=1,
    )
    m.key(64, ptL=0)
    ready(m, 90, 0.62)
    m.key(90, nR=wheel(0), thR=-62, nL=wheel(-14), thL=-64)
    m.feet["L"] = Feet(*LF).step(12, 0.30, 0.10, 4, lift=0.03).plant(24).step(29, 0.62, 0.06, 0, lift=0.03).plant(96)
    m.feet["R"] = Feet(*RF).step(12, -0.40, -0.14, -40, lift=0.05).plant(25).air(76, 0.80, -0.08, -30)
    m.key(31, legR=(-30, 12, 40, 55))
    m.key(38, legR=(-52, 16, 62, 60))
    m.key(54, legR=(-46, 16, 56, 60))
    m.key(66, legR=(-10, 10, 40, 30))
    m.stop(30, 3)
    return m


MOVES = dict(
    sanbu=sanbu,
    huaxian=huaxian,
    fangxian=fangxian,
    hejian=hejian,
    yaowu=yaowu,
    yaowu_zhong=yaowu_zhong,
    zhuanli=zhuanli,
    beici=beici,
    tiaokong=tiaokong,
)
