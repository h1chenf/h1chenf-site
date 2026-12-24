"""裁缝二阶段：两片铆成一把大剪（按 1.45 倍长大）。路数：先弹粉线，再下剪。"""

import math
import numpy as np
from scipy.interpolate import splev, splprep
from engine import Move
from moves_phase1 import INV, LF, OPEN, RF, ready
from taper_math import X, Y, Feet, plane, rot, smooth, unit, wheel

S2 = 1.45
RING = -0.385
P1 = {"pinch": 1.0}


def spl(P, n=40):
    tck, _ = splprep(np.array(P, float).T, s=0, k=3)
    x, z = splev(np.linspace(0, 1, n), tck)
    return [(float(a), 0.0, float(b)) for a, b in zip(x, z)]


def pair(O, d, op, S=S2, n=None):
    """一把合着的大剪，不在手里（飞着、插着）。O 铆钉，d 刀尖方向，op 张开几度。"""
    n = wheel() if n is None else unit(n)
    d = unit(np.asarray(d, float))
    out = []
    for sd, sg in (("R", 1), ("L", -1)):
        dj = rot(n, op / 2 * sg) @ d
        e = np.cross(n, dj) * (-1 if sd == "R" else 1)
        out.append((np.asarray(O, float), np.stack([e, dj, np.cross(e, dj)], 1), S))
    return out


def carry(m, t, x=0.0, **kw):
    """二阶段站架：右手拎着剪柄，大剪拖在身后；左手两指捏一根线。"""
    k = dict(
        yaw=-30,
        lean=0,
        roll=0,
        flip=0,
        tilt=0,
        spin=0,
        pel=(x + 0.17, 0, 1.57),
        torso=(-3, 3, 6),
        look=(0, 2, 1),
        neck=0,
        tiltH=5,
        nR=wheel(4),
        thR=-145,
        wR=1,
        wL=0,
        joint=1,
        open=3,
        size=S2,
        jyR=RING,
        jyL=RING,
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
    m.key(t, **k).hands_at(t, "R", -0.557, -0.40, -0.40)


def held(m, t):
    """左手指间那根线，另一头在看不见的高处。"""
    st = m.frames[min(m.real(t), len(m.frames) - 1)]
    i = m.r.i
    q = (st["h"][i["idx3_L"]] + st["h"][i["thb3_L"]]) / 2
    return [tuple(q), (q[0] + 2.2, q[1], q[2] + 4.6)]


CL = ((0.42, 0.24, 0.02), (0.45, -0.1, 0.9), (-0.2, -0.9, -0.1))  # 左手捏线


def hejian3(b):
    """圆舞合剪：大剪当大刀抡两下，第三下张口合拢（第三下红光，要闪）。"""
    m = Move(b, "hejian3", 190, hits=(40, 80, 126))
    carry(m, 0)
    m.shape["L"] = [(0, P1), (10, OPEN)]
    m.hand_free("L", [(0, *CL), (10, (0.30, 0.10, -0.10), (0.3, -0.6, 0.6), (-0.5, -0.6, 0.2)), (190, *CL)])
    m.key(15, wL=1, jyR=-0.14, jyL=RING, yaw=-52, pel=(0.02, 0, 1.56), torso=(-4, 4, -14), thR=-196).hands_at(
        15, "R", -0.34, -0.34, 0.36
    )
    m.key(
        27, yaw=-66, lean=-5, pel=(-0.10, 0, 1.44), torso=(-6, 8, -24), nR=wheel(10), thR=-224, look=(0, 3, 1), tiltH=6
    ).hands_at(27, "R", -0.14, -0.26, 0.70)
    m.key(
        40, yaw=-14, lean=22, pel=(1.05, 0, 1.20), torso=(14, -4, 12), nR=wheel(14), thR=-373, look=(0, 4, 1), tiltH=0
    ).hands_at(40, "R", 0.76, -0.10, 0.20)
    m.key(48, yaw=14, lean=20, pel=(1.22, 0, 1.22), torso=(12, -4, 18), nR=wheel(10), thR=-392, open=3).hands_at(
        48, "R", 0.62, 0.0, 0.06
    )
    m.key(
        62, yaw=170, lean=4, pel=(1.40, 0, 1.52), torso=(0, 0, 4), nR=plane(0, 0), thR=-206, look=(180, 0, 0.3)
    ).hands_at(62, "R", -0.56, 0.06, 0.20)
    m.key(
        72, yaw=286, lean=8, pel=(1.66, 0, 1.34), torso=(8, 4, -18), nR=plane(20, 10), thR=-90, look=(360, 0, 1)
    ).hands_at(72, "R", 0.02, -0.50, 0.06)
    m.key(
        80, yaw=346, lean=14, pel=(2.20, 0, 1.42), torso=(-14, 4, 4), nR=plane(40, 20), thR=4, look=(360, -4, 1)
    ).hands_at(80, "R", 0.70, -0.12, 0.58)
    m.key(87, yaw=372, lean=-6, pel=(2.16, 0, 1.68), torso=(-14, 2, 16), nR=plane(48, 30), thR=44, ptL=0).hands_at(
        87, "R", 0.36, 0.16, 0.78
    )
    m.key(
        98,
        yaw=318,
        lean=-4,
        pel=(2.10, 0, 1.52),
        torso=(-8, 6, -12),
        nR=wheel(6),
        thR=20,
        open=40,
        jyR=-0.06,
        jyL=-0.26,
        gripR=(0.40, -0.12, -0.24),
    )
    m.key(
        114,
        open=124,
        yaw=308,
        lean=-9,
        pel=(1.98, 0, 1.36),
        torso=(-9, 8, -20),
        gripR=(0.40, -0.16, -0.40),
        nR=wheel(6),
        thR=8,
        look=(360, 3, 1),
        tiltH=4,
        jyR=-0.05,
        jyL=-0.26,
    )
    m.key(121, open=122)
    m.key(160, wL=1)
    m.key(
        126,
        open=4,
        yaw=344,
        lean=26,
        pel=(4.30, 0, 1.10),
        torso=(18, 0, 4),
        gripR=(0.74, -0.04, -0.12),
        nR=wheel(4),
        thR=-5,
        look=(360, 6, 1),
        tiltH=0,
        jyR=-0.14,
        jyL=RING,
    )
    m.key(134, open=3, yaw=346, lean=30, pel=(4.46, 0, 1.04), torso=(18, 0, 4), gripR=(0.74, -0.04, -0.15), thR=-8)
    m.key(152, open=3, yaw=344, lean=26, pel=(4.42, 0, 1.08), torso=(16, 0, 2), gripR=(0.74, -0.04, -0.17), thR=-10)
    m.key(152, nR=wheel(4)).key(169, nR=wheel(-32))  # 大剪从身前拖到身后：往镜头这边歪着拖过去，尖不扎地、不穿腿
    m.key(
        186,
        yaw=330,
        lean=0,
        pel=(4.55, 0, 1.57),
        torso=(-3, 3, 6),
        look=(360, 2, 1),
        tiltH=5,
        nR=wheel(4),
        thR=-145,
        wL=0,
        jyR=RING,
        jyL=RING,
    ).hands_at(186, "R", -0.557, -0.40, -0.40)
    y = m.yawf
    m.feet["R"] = (
        Feet(*RF)
        .step(14, -0.52, -0.18, -60, lift=0.05)
        .plant(28)
        .step(38.5, 1.56, -0.12, 0, lift=0.12)
        .pivot(70, 30, y)
        .step(92, 2.30, -0.12, 330, lift=0.08)
        .step(108, 1.42, -0.20, 300, lift=0.05)
        .plant(117)
        .step(125, 5.04, -0.12, 360, lift=0.14)
        .plant(171)
        .step(186, 4.70, -0.08, 330, lift=0.05)
    )
    m.feet["L"] = (
        Feet(*LF)
        .step(24, 0.36, 0.10, -10, lift=0.05)
        .plant(37)
        .orbit(78, 2.52, 0.10, (1.56, -0.12), 180, y, 346, lift=0.06, r_mid=0.62)
        .plant(118)
        .slide(136, 3.42, 0.12, 350)
        .plant(154)
        .step(170, 4.40, 0.10, 380, lift=0.05)
    )
    m.props = lambda t: dict(threads=[held(m, t)] if t < 9 else [])
    m.stop(40, 4).stop(80, 3).stop(126, 7)
    return m


def fangchui(b):
    """纺锤突刺：合着的大剪举过头，人和剪拧成一根纺锤，贴着线钻过去；过头了滑停，回身一手按地。"""
    m = Move(b, "fangchui", 130, hits=(51,))
    carry(m, 0)
    z = 1.30
    m.hand_free(
        "L",
        [
            (0, *CL),
            (12, (0.30, 0.0, -0.10), (0.6, -0.6, 0.0), (-0.4, -0.6, 0.2)),
            (66, (0.34, -0.1, -0.2), (0.6, -0.6, 0.0), (-0.4, -0.6, 0.2)),
            (84, (0.30, 0.34, -0.62), (0.5, 0.2, -0.8), (-0.8, 0.0, -0.5)),
            (104, (0.30, 0.34, -0.64), (0.5, 0.2, -0.8), (-0.8, 0.0, -0.5)),
            (130, *CL),
        ],
    )
    m.shape["L"] = [(0, P1), (12, OPEN), (130, OPEN)]
    m.key(12, yaw=-46, thR=-250, wL=0, pel=(0.0, 0, 1.56), torso=(-4, 4, -10)).hands_at(12, "R", -0.20, -0.42, 0.60)
    m.key(24, wL=1, jyL=-0.12, jyR=RING)
    m.key(
        33,
        yaw=-70,
        lean=12,
        roll=0,
        pel=(-0.42, 0, 1.06),
        torso=(10, 4, -20),
        nR=wheel(4),
        thR=-361,
        look=(0, 4, 1),
        tiltH=8,
    ).hands_at(33, "R", 0.16, -0.36, 0.20)
    m.key(
        38,
        yaw=-40,
        lean=34,
        pel=(0.10, 0, 1.12),
        torso=(4, 0, -8),
        jyR=-0.24,
        jyL=-0.24,
        look=(0, 0, 0.5),
        tiltH=0,
        spin=0,
        gripR=(0.30, -0.10, 0.42),
        thR=-358,
    )
    for t in range(43, 64, 2):
        a = (t - 43) * 27.0
        m.key(t, nR=(0, -math.cos(math.radians(a)), math.sin(math.radians(a))))
    m.key(
        43,
        yaw=0,
        lean=82,
        spin=0,
        pel=(1.10, 0, z),
        torso=(-2, 0, 0),
        gripR=(0.02, 0, 0.98),
        jyR=-0.16,
        jyL=-0.245,
        thR=-353,
        look=(0, 0, 0),
        wL=1,
    )
    m.key(
        63,
        yaw=0,
        lean=82,
        spin=540,
        pel=(6.0, 0, z),
        torso=(-2, 0, 30),
        gripR=(0.02, 0, 0.98),
        thR=-353,
        look=(0, 0, 0),
    )
    m.key(63, nR=(0, -math.cos(math.radians(540)), math.sin(math.radians(540))))
    m.key(
        72,
        yaw=0,
        lean=40,
        spin=540,
        pel=(7.2, 0, 1.30),
        torso=(6, 0, 0),
        nR=(0, 1, 0),
        thR=-340,
        wL=0,
        jyR=RING,
        gripR=(0.40, -0.30, -0.10),
        look=(180, 0, 0.5),
    )
    m.key(
        84,
        yaw=0,
        lean=-32,
        spin=540,
        roll=0,
        pel=(8.0, 0, 0.92),
        torso=(26, 0, 16),
        nR=(0, 1, -0.25),
        thR=-394,
        look=(180, 4, 1),
    ).hands_at(84, "R", 0.86, 0.44, 0.44)
    m.key(
        104,
        yaw=0,
        lean=-30,
        spin=540,
        pel=(8.2, 0, 0.94),
        torso=(24, 0, 14),
        nR=(0, 1, -0.25),
        thR=-392,
        look=(180, 4, 1),
    ).hands_at(104, "R", 0.86, 0.44, 0.42)
    m.feet["R"] = (
        Feet(*RF)
        .step(28, -0.98, -0.18, -50, lift=0.05)
        .plant(38)
        .air(72, 7.90, 0.16, 200)
        .slide(92, 8.72, 0.18, 190)
        .plant(130)
    )
    m.feet["L"] = (
        Feet(*LF)
        .plant(20)
        .step(31, 0.42, 0.10, -10, lift=0.05)
        .plant(37)
        .air(75, 6.96, -0.12, 180)
        .slide(92, 7.62, -0.10, 176)
        .plant(130)
    )
    m.key(45, legR=(-3, -3, 3, 64), legL=(5, -4, 12, 64))
    m.key(61, legR=(-3, -3, 3, 64), legL=(5, -4, 12, 64))
    m.stop(51, 3)
    m.props = lambda t: dict(threads=[[(-8, 0.02, z + 0.02), (16, 0.02, z + 0.02)]] if 18 < t < 74 else [])
    m.drag = lambda t: 3.2 if 39 < t < 72 else 1.1
    return m


LINES = [((1.55, 3.55), (5.55, 0.02)), ((6.05, 3.15), (1.30, 0.52)), ((0.95, 0.98), (6.75, 0.98))]  # 三道粉线（x,z）


def fenxian(b):
    """弹粉线、三裁：她跳到半空的线上坐下，指头一弹，空中多出三道粉线；大剪自己顺着线裁过去，一拍一剪；裁完她跳下来。"""
    m = Move(b, "fenxian", 262, hits=(90, 130, 170))
    carry(m, 0)
    sx, sz = -1.05, 2.52
    H = [
        (0, *CL),
        (10, (0.30, 0.40, -0.30), (0.6, 0.3, -0.4), (0.2, -0.6, -0.6)),
        (28, (0.46, 0.22, 0.16), (0.8, -0.1, 0.5), (0.1, -0.7, -0.7)),
    ]
    for k, t in enumerate((40, 52, 64)):
        H += [
            (t - 4, (0.44, 0.22, 0.20 - 0.03 * k), (0.7, -0.1, 0.7), (0.2, -0.7, -0.7)),
            (t, (0.54, 0.20, 0.10 - 0.05 * k), (1, -0.1, -0.1), (-0.1, -0.5, -0.9)),
        ]
    H += [
        (80, (0.44, 0.22, 0.12), (0.8, -0.1, 0.5), (0.1, -0.7, -0.7)),
        (184, (0.44, 0.22, 0.12), (0.8, -0.1, 0.5), (0.1, -0.7, -0.7)),
        (204, (0.30, 0.50, 0.10), (0.4, 0.6, 0.4), (0.1, -0.5, -0.8)),
        (240, *CL),
    ]
    m.hand_free("L", H)
    m.shape["L"] = [
        (0, P1),
        (10, OPEN),
        (28, {"fine": 0.5, "open": 0.5}),
        (36, {"pinch": 1.0}),
        (40, INV),
        (48, P1),
        (52, INV),
        (60, P1),
        (64, INV),
        (184, INV),
        (204, OPEN),
        (240, P1),
    ]
    m.hand_free(
        "R",
        [
            (0, (-0.1, -0.4, -0.5), (0, 0, -1), (0, 1, 0)),
            (18, (-0.10, -0.44, -0.30), (-0.2, -0.5, -0.8), (-0.3, 0.8, 0)),
            (30, (-0.34, -0.30, -0.50), (-0.7, -0.3, -0.6), (-0.2, 0.2, -0.95)),
            (184, (-0.34, -0.30, -0.50), (-0.7, -0.3, -0.6), (-0.2, 0.2, -0.95)),
            (202, (0.10, -0.58, 0.02), (0.3, -0.8, 0.2), (0.1, 0.4, -0.9)),
            (222, (0.10, -0.50, -0.30), (0.4, -0.3, -0.7), (0, 1, 0)),
        ],
    )
    m.shape["R"] = [(0, OPEN), (20, {"fine": 0.4, "open": 0.6})]
    m.show["R"] = [(0, 1), (14, 0), (218, 1)]
    m.show["L"] = [(0, 1), (14, 0), (218, 1)]
    m.key(8, wR=1, wL=0)
    m.key(15, wR=0, wL=0)
    m.key(11, pel=(0.05, 0, 1.28), lean=10, torso=(12, 2, 0), yaw=-34)
    m.key(20, pel=(-0.62, 0, 2.60), lean=-8, torso=(-8, 2, 0), yaw=-40)
    m.key(29, pel=(sx, 0, sz + 0.12), lean=-9, torso=(2, 3, 2), yaw=-42, look=(0, 12, 1), tiltH=8)
    m.key(184, pel=(sx, 0, sz + 0.12), lean=-9, torso=(0, 4, 2), yaw=-42, look=(0, 13, 1), tiltH=10)
    m.key(192, pel=(sx + 0.10, 0, sz + 0.16), lean=6, torso=(6, 3, 0), yaw=-40)
    m.key(212, pel=(-0.72, 0, 1.42), lean=8, torso=(8, 2, 0), yaw=-36, look=(0, 0, 1), tiltH=4)
    m.key(219, pel=(-0.66, 0, 1.16), lean=16, torso=(18, 2, 0), yaw=-34)
    m.key(212, wR=0)
    carry(m, 244, -0.80)
    m.feet["R"] = Feet(*RF).plant(13).air(212, RF[0] - 0.80, RF[1], RF[2]).plant(262)
    m.feet["L"] = Feet(*LF).plant(13).air(214, LF[0] - 0.80, LF[1], LF[2]).plant(262)
    m.key(17, legR=(50, 6, 70, 50), legL=(20, 2, 50, 50))
    m.key(29, legR=(96, -13, 66, 42), legL=(76, 2, 74, 46))
    m.key(184, legR=(96, -13, 60, 42), legL=(76, 2, 78, 46))
    m.key(198, legR=(52, 2, 52, 50), legL=(34, 4, 60, 52))

    def f(t):
        if t < 14:
            return {}
        th = [[(-9, 0.03, 4.6), (sx, 0.03, sz), (9.5, 0.03, 4.9)]] if t < 204 else []
        ch = []
        hd = m.frames[min(m.real(t), len(m.frames) - 1)]["wrist"]["L"] + np.array([0.12, 0, 0.02])
        P = lambda q: np.array([q[0], 0, q[1]])
        for k, (a, c) in enumerate(LINES):
            t0, th_ = (40, 52, 64)[k], m.hits[k]
            if t >= t0 and t < th_ + 10:
                ch.append([tuple(P(a)), tuple(P(c))])
                th.append([tuple(hd), tuple(P(a))])
        rest = np.array([-1.75, 0.1, 1.85])
        O, d, op = rest, np.array([0.12, 0, -1]), 3.0
        for k, (a, c) in enumerate(LINES):
            t1 = m.hits[k]
            a, c = P(a), P(c)
            dr = unit(c - a)
            L = np.linalg.norm(c - a)
            st = a - dr * 1.35
            u0 = smooth((t - (t1 - 26)) / 12)
            O = O * (1 - u0) + st * u0
            d = unit(d * (1 - u0) + dr * u0)
            v = np.clip((t - (t1 - 5)) / 11, 0, 1)
            O = O + dr * (L + 0.2) * v if v > 0 else O
            op = op if v <= 0 else 34 * abs(math.cos(math.pi * 2.5 * v)) + 3
        if t > 184:  # 裁完了，她一扯线，大剪尾巴朝前飞回手边
            u = smooth((t - 184) / 34)
            O = O * (1 - u) + np.array([-0.55, -0.35, 1.25]) * u
            th.append([tuple(hd), tuple(O + np.array([-0.55, 0, 0]))])
        return dict(blades=pair(O, d, op), threads=th, chalk=ch)

    m.props = f
    return m


def zhuicai(b):
    """坠裁：竖着弹一道粉线，她踩在大剪的指环上，像缝纫机的针一样直扎下来；扎进地里，她还立在上头。
    然后跳下来，两手攥住指环拔剪，拔两下才拔出来（最大的还手机会）。"""
    m = Move(b, "zhuicai", 190, hits=(56,))
    carry(m, 0)
    X0 = 3.3
    G0 = 1.515 - 0.26
    TOP = 0.503 * S2 - 0.075

    def oz(t):
        return np.interp(t, [0, 18, 30, 42, 49, 56, 200], [G0 + 0.2, G0 + 0.4, G0 + 1.9, G0 + 2.35, G0 + 1.9, G0, G0])

    def ox(t):
        return np.interp(t, [0, 18, 34, 200], [-0.3, 0.2, X0, X0])

    OUT = 152  # 拔出来的那一格
    m.show["R"] = [(0, 1), (14, 0), (OUT, 1)]
    m.show["L"] = [(0, 1), (14, 0), (OUT, 1)]
    m.key(8, wR=1, wL=0)
    m.key(15, wR=0, wL=0)
    m.hand_free(
        "L",
        [
            (0, *CL),
            (12, (0.36, 0.34, -0.30), (0.6, 0.3, -0.5), (0.2, -0.6, -0.6)),
            (30, (0.10, 0.26, 0.60), (0.15, 0.0, 1), (0.2, -1, 0.0)),
            (74, (0.10, 0.26, 0.60), (0.15, 0.0, 1), (0.2, -1, 0.0)),
            (92, (0.22, 0.50, 0.10), (0.4, 0.7, 0.3), (0.1, -0.5, -0.8)),
            (110, (0.40, 0.10, -0.10), (1, -0.1, 0), (0.1, -1, 0)),
            (166, (0.40, 0.10, -0.10), (1, -0.1, 0), (0.1, -1, 0)),
            (182, *CL),
        ],
    )
    m.shape["L"] = [(0, P1), (74, P1), (92, OPEN), (106, {"fine": 1.0}), (156, {"fine": 1.0}), (176, P1)]
    m.hand_free(
        "R",
        [
            (0, (-0.1, -0.4, -0.5), (0, 0, -1), (0, 1, 0)),
            (14, (-0.10, -0.46, -0.30), (-0.2, -0.6, -0.7), (-0.3, 0.8, 0)),
            (34, (-0.22, -0.60, 0.02), (-0.4, -1, 0.1), (0.5, -0.1, -0.9)),
            (74, (-0.22, -0.62, 0.05), (-0.4, -1, 0.15), (0.5, -0.1, -0.9)),
            (92, (0.16, -0.56, 0.10), (0.3, -0.8, 0.3), (0.1, 0.5, -0.8)),
            (110, (0.40, -0.10, 0.0), (1, 0.1, 0), (0.1, 1, 0)),
            (190, (0.40, -0.10, 0.0), (1, 0.1, 0), (0.1, 1, 0)),
        ],
    )
    # 拔剪：两只手攥在指环上，手不动、身子往后坐
    zr = G0 + 0.53
    hold = lambda dz, sg: [(t, (X0 - 0.11, 0.05 * sg, zr + dz), (1, -0.1 * sg, 0), (0.1, -sg, 0)) for t in (100, 190)]
    m.hand_world("R", hold(0.05, -1), [(100, 0), (108, 1), (OUT - 1, 1), (OUT + 4, 0)])
    m.hand_world("L", hold(-0.10, 1), [(100, 0), (108, 1), (OUT - 1, 1), (OUT + 6, 0)])
    m.shape["R"] = [(0, OPEN), (20, INV), (74, INV), (92, OPEN), (106, {"fine": 1.0})]
    m.key(OUT - 2, wR=0)
    m.key(OUT + 6, wR=1)
    m.key(12, pel=(0.10, 0, 1.24), lean=12, torso=(14, 2, 0))
    for t in (22, 30, 36, 42, 49, 56, 64, 76):
        z = oz(t) + TOP
        m.key(t, pel=(ox(t) + (0.0 if t > 30 else -0.2), 0, z + 1.66), fzL=z if t >= 30 else 0)
    m.key(24, yaw=-40, lean=-2, torso=(-8, 3, 0), look=(0, 10, 1))
    m.key(42, yaw=-48, lean=0, torso=(-7, 5, -6), look=(0, 26, 1), tiltH=8, ptL=1)
    m.key(76, yaw=-48, lean=0, torso=(-6, 6, -6), look=(0, 24, 1), tiltH=10, ptL=1)
    m.key(99, yaw=-30, lean=10, torso=(12, 2, 0), pel=(X0 - 0.74, 0, 1.40), look=(0, 0, 1), tiltH=4, ptL=0, fzL=0)
    m.key(104, yaw=-28, lean=12, torso=(14, 2, 0), pel=(X0 - 0.72, 0, 1.22))
    m.key(112, yaw=-24, lean=8, torso=(8, 0, 4), pel=(X0 - 0.70, 0, 1.42))
    m.key(124, yaw=-20, lean=-16, torso=(-8, 0, 4), pel=(X0 - 0.94, 0, 1.24), look=(0, -6, 1))
    m.key(133, yaw=-22, lean=-2, torso=(4, 0, 4), pel=(X0 - 0.76, 0, 1.40))
    m.key(147, yaw=-18, lean=-22, torso=(-12, 0, 4), pel=(X0 - 1.02, 0, 1.18), look=(0, -8, 1))
    m.key(OUT + 6, yaw=-30, lean=-20, torso=(-10, 0, 4), pel=(X0 - 1.16, 0, 1.36), thR=-96).hands_at(
        OUT + 6, "R", 0.52, -0.16, 0.50
    )
    m.key(167, yaw=-38, lean=-4, torso=(-4, 0, 2), pel=(X0 - 1.12, 0, 1.52), thR=-122).hands_at(
        167, "R", 0.10, -0.46, 0.10
    )
    carry(m, 182, X0 - 1.12)
    m.feet["L"] = Feet(*LF).plant(13).air(31, X0 - 0.02, 0.0, -30).plant(80).air(101, X0 - 1.10, 0.10, 10).plant(190)
    m.feet["R"] = (
        Feet(*RF)
        .plant(13)
        .air(99, X0 - 0.60, -0.10, -30)
        .plant(156)
        .step(170, X0 - 0.82, -0.08, -30, lift=0.05)
        .plant(190)
    )
    m.key(80, fzL=G0 + TOP)
    m.key(90, legL=(30, 4, 50, 52))
    m.key(24, legR=(40, 8, 60, 50), legL=(20, 4, 30, 50))
    m.key(42, legR=(58, 24, 118, 55))
    m.key(56, legR=(66, 26, 124, 55))
    m.key(76, legR=(60, 24, 120, 55))
    m.key(90, legR=(44, 6, 60, 52))

    def f(t):
        if t < 14 or t >= OUT:
            return {}
        O = np.array([ox(t), 0, oz(t)])
        hd = m.frames[min(m.real(t), len(m.frames) - 1)]["wrist"]["L"] + np.array([0, 0, 0.16])
        th = [[tuple(hd), (hd[0] + 0.1, 0, 9.0)]] if 24 < t < 82 else []
        return dict(
            blades=pair(O, (0, 0, -1), 2.0),
            threads=th,
            chalk=[[(X0, 0, min(5.6, O[2] - 1.62) if t > 28 else 5.6), (X0, 0, 0)]] if 18 < t < 54 else [],
        )

    m.props = f
    m.stop(56, 6)
    return m


def jinjin(b):
    """剪尽（转阶段）：跪下去，把自己腕上最后一根线也剪断；连刚才这一仗都忘了。两片一铆，又行一次礼。"""
    m = Move(b, "jinjin", 240)
    ready(m, 0)
    SO = np.array([0.92, 0.16, 0.86])
    m.show["L"] = [(0, 1), (22, 0), (104, 1)]
    m.key(16, wL=1)
    m.key(24, wL=0)
    m.key(96, wL=0)
    m.key(104, wL=1)
    m.hand_free(
        "L",
        [
            (0, (0.10, 0.36, -0.50), (0.3, 0, -1), (0, -1, 0)),
            (28, (0.40, 0.20, -0.20), (0.3, -0.2, 1), (-0.9, -0.3, 0.1)),
            (48, (0.44, 0.08, -0.02), (0.15, -0.25, 1), (-0.9, -0.4, 0.1)),
            (76, (0.44, 0.08, -0.02), (0.15, -0.25, 1), (-0.9, -0.4, 0.1)),
            (88, (0.40, 0.16, -0.26), (0.5, -0.1, 0.5), (-0.6, -0.3, 0.7)),
            (104, (0.44, 0.18, -0.44), (0.6, 0.1, -0.5), (0.1, -0.8, -0.4)),
            (150, (0.30, 0.20, -0.2), (0.6, 0.1, -0.5), (0.1, -0.8, -0.4)),
            (196, (0.19, 0.0, -0.10), (0.05, -0.9, 0.5), (-0.95, 0.1, 0.0)),
            (240, (0.19, 0.0, -0.10), (0.05, -0.9, 0.5), (-0.95, 0.1, 0.0)),
        ],
    )
    m.shape["L"] = [(0, OPEN), (30, {"open": 0.6, "pinch": 0.4}), (96, OPEN), (170, INV)]
    m.key(
        10,
        yaw=-34,
        lean=-7,
        pel=(-0.12, 0, 1.44),
        torso=(-10, 4, 4),
        look=(0, -4, 1),
        gripR=(0.06, -0.46, -0.40),
        thR=-40,
    )
    m.key(
        30,
        yaw=-40,
        lean=10,
        pel=(-0.10, 0, 0.88),
        torso=(22, 3, -4),
        look=(0, 24, 1),
        gripR=(0.36, -0.34, -0.40),
        nR=wheel(10),
        thR=20,
        tiltH=6,
    )
    m.key(
        48,
        yaw=-42,
        lean=6,
        pel=(-0.10, 0, 0.84),
        torso=(20, 3, -4),
        look=(0, 10, 1),
        gripR=(0.50, -0.24, -0.34),
        nR=wheel(10),
        thR=62,
        tiltH=10,
    )
    m.key(
        68,
        yaw=-42,
        lean=6,
        pel=(-0.10, 0, 0.84),
        torso=(20, 3, -4),
        look=(0, 8, 1),
        gripR=(0.50, -0.24, -0.34),
        nR=wheel(10),
        thR=58,
        tiltH=11,
    )
    m.key(
        75,
        yaw=-40,
        lean=5,
        pel=(-0.10, 0, 0.85),
        torso=(16, 3, 0),
        look=(0, 4, 1),
        gripR=(0.60, -0.12, -0.22),
        nR=wheel(14),
        thR=14,
        tiltH=8,
    )
    m.key(71, thR=66)
    m.key(
        90,
        yaw=-40,
        lean=2,
        pel=(-0.10, 0, 0.85),
        torso=(8, 2, 0),
        look=(0, -14, 1),
        gripR=(0.42, -0.30, -0.46),
        nR=wheel(8),
        thR=-14,
        tiltH=0,
    )
    m.key(112, joint=0)
    m.key(
        122,
        joint=1,
        open=74,
        yaw=-46,
        lean=0,
        pel=(-0.10, 0, 0.98),
        torso=(0, 3, -6),
        look=(0, 4, 1),
        gripR=(0.46, -0.08, -0.18),
        nR=wheel(6),
        thR=20,
        size=1.0,
        jyR=-0.34,
        jyL=-0.34,
    )
    m.key(130, open=4, size=1.0, pel=(-0.08, 0, 1.05))
    m.key(136, open=3, gripR=(0.46, -0.08, 0.0), thR=48, size=1.08)
    m.key(
        156,
        open=3,
        yaw=-44,
        pel=(0.04, 0, 1.50),
        lean=-4,
        torso=(-10, 3, -4),
        gripR=(0.50, -0.16, 0.24),
        thR=54,
        size=S2,
        jyR=-0.14,
        jyL=RING,
        look=(0, -12, 1),
    )
    m.key(160, wL=1)
    m.key(172, wL=0, thR=150, jyR=RING)
    m.key(
        198,
        yaw=-34,
        lean=16,
        roll=0,
        pel=(0.04, 0, 1.24),
        torso=(16, 5, 6),
        nR=wheel(4),
        thR=208,
        look=(0, 14, 1),
        tiltH=18,
    ).hands_at(198, "R", -0.62, -0.46, -0.02)
    m.key(226, yaw=-34, lean=16, pel=(0.04, 0, 1.24), torso=(16, 5, 6), thR=208, look=(0, 10, 1), tiltH=19).hands_at(
        226, "R", -0.62, -0.46, -0.02
    )
    m.feet["R"] = (
        Feet(*RF)
        .step(12, -0.42, -0.14, -40, lift=0.05)
        .slide(30, -0.72, -0.15, -30)
        .plant(146)
        .step(166, -0.50, 0.26, -20, lift=0.05)
        .plant(240)
    )
    m.feet["L"] = Feet(*LF).plant(14).step(27, 0.34, 0.10, -14, lift=0.05).plant(240)

    def f(t):
        out = []
        th = []
        st = m.frames[min(m.real(t), len(m.frames) - 1)]
        w = st["wrist"]["L"] + np.array([0.0, 0, 0.02])
        if 22 <= t < 104:
            M = np.stack([X, np.array([0, 0, -1.0]), np.cross(X, [0, 0, -1.0])], 1) @ np.eye(3)
            M = rot(Y, -7) @ M
            out.append((SO + np.array([-0.10, 0.1, 0]) * 0, M, 1.0))
        if 26 < t < 75:
            th.append([tuple(w), (w[0] + 0.50, 0, 6.4)])
        elif 75 <= t < 100:
            u = (t - 75) / 25
            th += [
                spl(
                    [
                        (w[0], w[2]),
                        (w[0] + 0.09, w[2] - 0.10),
                        (w[0] + 0.12, w[2] - 0.24),
                        (w[0] + 0.05, w[2] - 0.36 - 0.1 * u),
                    ]
                ),
                spl(
                    [
                        (w[0] + 0.02 + 0.1 * u, w[2] + 0.40 + 1.6 * u),
                        (w[0] + 0.11 + 0.1 * u, w[2] + 0.52 + 1.6 * u),
                        (w[0] + 0.06 + 0.1 * u, w[2] + 0.74 + 1.6 * u),
                        (w[0] + 0.15 + 0.1 * u, w[2] + 1.1 + 1.6 * u),
                        (w[0] + 0.20 + 0.1 * u, w[2] + 1.9 + 1.6 * u),
                        (w[0] + 0.32, 6.4),
                    ]
                ),
            ]
        return dict(blades=out, threads=th)

    m.props = f
    return m


def jia(b):
    """被架开（0.3 秒，一阶段的刀都能接）：两臂被震开，上身往后一仰，后脚一撑又站住。"""
    m = Move(b, "jia", 60)
    ready(
        m,
        0,
        yaw=-14,
        lean=16,
        pel=(0.40, 0, 1.30),
        torso=(10, -4, 12),
        gripR=(0.62, -0.12, -0.16),
        nR=plane(-14, -42),
        thR=0,
        gripL=(-0.10, 0.46, -0.10),
        nL=plane(16, -10),
        thL=130,
        look=(0, 2, 1),
    )
    m.key(
        5,
        yaw=-30,
        lean=-12,
        roll=3,
        pel=(0.16, 0, 1.44),
        torso=(-15, 6, -16),
        gripR=(0.30, -0.46, 0.44),
        nR=plane(30, -40),
        thR=62,
        gripL=(0.24, 0.50, 0.18),
        nL=plane(30, 10),
        thL=70,
        look=(0, -6, 1),
        tiltH=-8,
    )
    m.key(
        13,
        yaw=-38,
        lean=-14,
        roll=2,
        pel=(0.0, 0, 1.42),
        torso=(-14, 7, -20),
        gripR=(0.10, -0.56, 0.40),
        nR=plane(34, -40),
        thR=84,
        gripL=(0.14, 0.56, 0.12),
        nL=plane(24, 10),
        thL=88,
        look=(0, -2, 1),
        tiltH=-6,
    )
    ready(m, 44, -0.12)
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


def tan(b):
    """瘫（失衡攒满，合计 3 秒）：膝盖一软跪坐下去，两片剪刃插在地上撑着，头垂着；中间那段可以循环；最后撑着剪子起来。"""
    m = Move(b, "tan", 186)
    ready(m, 0)
    m.key(
        6,
        lean=-8,
        pel=(0.06, 0, 1.50),
        torso=(-12, 4, 0),
        look=(0, -22, 1),
        gripR=(0.10, -0.56, -0.10),
        thR=-20,
        gripL=(0.10, 0.56, -0.10),
        thL=20,
    )
    m.key(
        20,
        yaw=-36,
        lean=14,
        pel=(0.02, 0, 0.98),
        torso=(20, 2, 0),
        look=(0, 26, 1),
        gripR=(0.44, -0.34, -0.20),
        nR=wheel(6),
        thR=-84,
        gripL=(0.40, 0.34, -0.24),
        nL=wheel(-4),
        thL=-78,
    )
    m.key(
        31,
        yaw=-38,
        lean=16,
        roll=0,
        pel=(-0.12, 0, 0.55),
        torso=(30, 4, 2),
        look=(0, 36, 1),
        neck=10,
        tiltH=8,
        gripR=(0.54, -0.26, 0.26),
        nR=wheel(8),
        thR=-97,
        gripL=(0.52, 0.26, 0.20),
        nL=wheel(-8),
        thL=-80,
    )
    m.key(60, pel=(-0.13, 0, 0.535), torso=(33, 4, 2), neck=13)
    m.key(92, yaw=-38, lean=16, pel=(-0.12, 0, 0.55), torso=(29, 4, 2), neck=9)
    m.key(124, pel=(-0.13, 0, 0.535), torso=(33, 4, 2), neck=13)
    m.key(
        140,
        yaw=-38,
        lean=16,
        pel=(-0.12, 0, 0.55),
        torso=(30, 4, 2),
        look=(0, 30, 1),
        neck=8,
        tiltH=8,
        gripR=(0.54, -0.26, 0.26),
        nR=wheel(8),
        thR=-97,
        gripL=(0.52, 0.26, 0.20),
        nL=wheel(-8),
        thL=-80,
    )
    m.key(
        156,
        yaw=-34,
        lean=16,
        pel=(0.0, 0, 0.98),
        torso=(18, 2, 0),
        look=(0, 4, 1),
        neck=0,
        gripR=(0.42, -0.30, -0.24),
        thR=-86,
        gripL=(0.38, 0.32, -0.28),
        thL=-78,
    )
    ready(m, 182, 0.0)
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


def huaxing(b):
    """平时不走路：脚踩一根贴地的银线，一条腿支着往前溜，像滑冰。"""
    m = Move(b, "huaxing", 90)
    ready(m, 0)
    zt = 0.10
    m.key(
        16,
        yaw=-34,
        lean=9,
        roll=-3,
        pel=(1.0, 0, 1.60),
        torso=(-6, 3, 4),
        look=(0, 2, 1),
        tiltH=6,
        gripR=(-0.16, -0.56, -0.40),
        nR=plane(6, -10),
        thR=-166,
        gripL=(-0.02, 0.60, -0.30),
        nL=plane(8, 6),
        thL=160,
        fzL=zt,
    )
    m.key(
        60,
        yaw=-38,
        lean=11,
        roll=-3,
        pel=(4.6, 0, 1.61),
        torso=(-7, 3, 4),
        look=(0, 2, 1),
        tiltH=7,
        gripR=(-0.18, -0.58, -0.34),
        nR=plane(10, -10),
        thR=-168,
        gripL=(-0.04, 0.62, -0.26),
        nL=plane(12, 6),
        thL=164,
        fzL=zt,
    )
    ready(m, 86, 5.4)
    m.key(9, edgeR=90, edgeL=90)
    m.key(74, edgeR=90, edgeL=90)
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


def bai(b):
    """落败：大剪散成两片掉在地上。她跪坐着，把剪断的线头捡起来，一圈一圈系回自己腕上。"""
    m = Move(b, "bai", 240)
    ready(m, 0)
    m.show["R"] = [(0, 0)]
    m.show["L"] = [(0, 0)]
    m.key(0, wR=0, wL=0, yaw=-38, lean=8, pel=(-0.10, 0, 0.55), torso=(18, 4, 0), look=(0, 24, 1), tiltH=10, neck=6)
    m.shape["L"] = [(0, {"open": 0.5, "fine": 0.5})]
    m.shape["R"] = [(0, P1)]
    m.hand_free(
        "L",
        [
            (0, (0.36, 0.10, -0.26), (0.5, -0.6, 0.4), (-0.6, -0.3, 0.7)),
            (240, (0.36, 0.10, -0.26), (0.5, -0.6, 0.4), (-0.6, -0.3, 0.7)),
        ],
    )
    m.hand_free(
        "R",
        [
            (0, (0.42, -0.16, -0.12), (0.3, 0.6, -0.5), (-0.4, 0.1, -0.8)),
            (240, (0.42, -0.16, -0.12), (0.3, 0.6, -0.5), (-0.4, 0.1, -0.8)),
        ],
    )
    m.key(200, yaw=-38, lean=7, pel=(-0.10, 0, 0.555), torso=(16, 4, 0), look=(0, 20, 1), tiltH=12, neck=5)
    m.feet["R"] = Feet(-0.74, -0.14, -26).plant(240, heel=62)
    m.feet["L"] = Feet(-0.70, 0.14, 8).plant(240, heel=62)

    def f(t):
        st = m.frames[min(m.real(t), len(m.frames) - 1)]
        w, q = st["wrist"]["L"], st["wrist"]["R"]
        q = q + unit(st["h"][m.r.i["mid1_R"]] - q) * 0.17
        M1 = np.stack([unit([0, 0.3, 1]), unit([1, 0.25, 0.0]), np.cross(unit([0, 0.3, 1]), unit([1, 0.25, 0]))], 1)
        M2 = np.stack(
            [unit([0, -0.3, 1]), unit([-0.9, 0.4, 0.02]), np.cross(unit([0, -0.3, 1]), unit([-0.9, 0.4, 0.02]))], 1
        )
        ring = [
            tuple(w + np.array([0.035 * math.cos(a), 0, 0.03 * math.sin(a) + 0.01 * k]))
            for k, a in enumerate(np.linspace(0, 12, 40) * 1.0)
        ]
        return dict(
            blades=[(np.array([1.25, -0.25, 0.05]), M1, 1.0), (np.array([-0.95, 0.35, 0.05]), M2, 1.0)],
            threads=[
                ring,
                [
                    tuple(w),
                    tuple(q),
                    *spl(
                        [
                            (q[0], q[2]),
                            (q[0] + 0.11, q[2] - 0.20),
                            (q[0] + 0.05, q[2] - 0.48),
                            (q[0] + 0.20, 0.14),
                            (q[0] + 0.55, 0.03),
                            (q[0] + 1.0, 0.06),
                            (q[0] + 1.7, 0.02),
                        ]
                    ),
                ],
            ],
        )

    m.props = f
    return m


MOVES = dict(
    hejian3=hejian3,
    fangchui=fangchui,
    fenxian=fenxian,
    zhuicai=zhuicai,
    jinjin=jinjin,
    jia=jia,
    tan=tan,
    huaxing=huaxing,
    bai=bai,
)
