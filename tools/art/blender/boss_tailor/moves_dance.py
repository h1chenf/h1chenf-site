"""第三版动作：她不是在打人，是在跳一支给两个人跳的舞（12-23 用户：“从她的站姿也好，动作也好，完全不够优雅，演出也不够有艺术性”）。"""

import math

import numpy as np

from engine import Move
from moves_flow1 import K, feet
from taper_math import Feet, plane, smooth, soften, wheel

REACH = 0.72  # 肩到握点，胳膊伸直是这么长


def arm(sd, lift, wide, far=0.93):
    """手放在哪：lift = 抬多高（-90 垂着、0 平举、90 举直），wide = 往旁边开多少（0 正前、90 正旁边、超过 90 往后），far = 伸多直（1 = 直）。照胸口算。"""
    a, b, s = math.radians(lift), math.radians(wide), -1.0 if sd == "R" else 1.0
    r = REACH * far
    return (r * math.cos(a) * math.cos(b), s * (0.19 + r * math.cos(a) * math.sin(b)), r * math.sin(a))


def book(b, name, poses, gap=100):
    """姿势册：每隔 gap 格一张，只用来挑姿势。poses = [(说明, 右脚, 左脚, 姿势)]；脚写 (x, y, yaw) 是踩着，写 dict(leg=(前抬, 外张, 膝弯, 绷脚)) 是悬着。
    姿势里多写 go = 这会儿正以每秒几米往前滑，spin = 每秒转几圈，hop = 刚跳起来多高：衣摆和头发要在动的时候才对。"""
    m = Move(b, name, gap * len(poses))
    m.silk = 1.0
    half = gap // 2
    drift = [p[3].get("go", 0.0) / 60.0 for p in poses]
    for sd, q in (("R", 1), ("L", 2)):
        f = None
        for k, p in enumerate(poses):
            t0, t1, s, v = k * gap + 1, (k + 1) * gap - 1, p[q], drift[k]
            x, y, w = s if not isinstance(s, dict) else s.get("at", (0.0, -0.1 if sd == "R" else 0.1, 0.0))
            x0, x1 = x - v * (half - 1), x + v * (half - 1)
            off, w = w - p[3].get("yaw", 0.0), w - p[3].get("spin", 0.0) * 6.0 * (half - 6) if not isinstance(s, dict) else w
            if f is None:
                f = m.feet[sd] = Feet(x0, y, w)
            else:
                f.step(t0, x0, y, w)
            if isinstance(s, dict):
                f.air(t1, x1, y, w)
                m.key(t0 + half - 1, **{"leg" + sd: s["leg"]})
            elif v:
                f.slide(t1, x1, y, w, p=1.0)
            elif p[3].get("spin"):
                f.pivot(t1, off, m.yawf)
            else:
                f.plant(t1)
    for k, p in enumerate(poses):
        d = dict(neck=0, elbR=0, elbL=0, kneeR=8, kneeL=8, ptR=0, ptL=0, tiltH=0, roll=0, outR=0, outL=0)
        d.update(p[3])
        go, spin, hop, t = d.pop("go", 0.0) / 60.0, d.pop("spin", 0.0) * 6.0, d.pop("hop", 0.0), k * gap + half
        K(m, t, **d)
        for s in (-1, 1) if go or spin else ():      # 前后各补一张：匀着滑过去、匀着转过去
            dt = s * (half - 6)
            e = dict(d, p=(d["p"][0] + go * dt, *d["p"][1:]), yaw=d["yaw"] + spin * dt)
            if spin:
                e["look"] = (d["look"][0] + spin * dt, *d["look"][1:])
            K(m, t + dt, **e)
        for dt in (-24, -16, -8, 8, 16) if hop else ():      # 跳：离最高点 dt 格时低多少
            K(m, t - 5 + dt, p=(d["p"][0] + go * (dt - 5), d["p"][1] - hop * (dt / 24) ** 2, *d["p"][2:]))
    return m


BOOK = [
    # 0 站：重心全在左腿，右脚在后面交叉着点地；两片刃斜着垂下来，像裙子的两道边
    ("站", (-0.24, -0.02, -44), (0.03, -0.02, -20),
     dict(yaw=-58, lean=-2, roll=-4, p=(0.03, 1.632), tor=(-8, 8, 8), look=(0, 4, 1), tiltH=8, ptR=1.0, kneeR=-4,
          R=(arm("R", -58, 86, 0.98), wheel(14), -122), elbR=30, L=(arm("L", -60, 74, 0.97), wheel(-8), -66))),
    # 1 滑过来：立着脚尖，腿并着，上身一点不动，两片刃拖在身后
    ("滑", (-0.07, -0.05, -20), (0.12, 0.04, -8),
     dict(go=3.0, yaw=-34, lean=5, roll=0, p=(0.03, 1.632), tor=(-10, 0, 0), look=(0, 3, 1), tiltH=5, ptR=1.0, ptL=1.0,
          R=(arm("R", -52, 112, 0.97), wheel(16), 204), elbR=30, L=(arm("L", -50, 118, 0.97), wheel(-14), 212))),
    # 2 撑伞：右臂圆圆地举过头，刃从头顶上方斜指着人；左臂往前下方舒开
    ("撑伞", (-0.26, -0.02, -44), (0.03, -0.02, -16),
     dict(yaw=-60, lean=-3, roll=-3, p=(0.03, 1.632), tor=(-10, 6, 4), look=(0, 4, 1), tiltH=7, ptR=1.0,
          R=(arm("R", 60, 52, 1.0), wheel(20), 20), L=(arm("L", -34, 84, 0.98), wheel(-10), -36))),
    # 3 空抱：左臂往前上方送出去，右臂在胸前围成半个圈，像搂着谁；刃从那人背后垂下来
    ("空抱", (-0.05, -0.06, -40), (0.13, 0.02, -10),
     dict(yaw=-44, lean=-4, roll=2, p=(0.02, 1.632), tor=(-13, -6, -8), look=(6, 8, 1), tiltH=14, ptR=1.0, ptL=1.0,
          R=(arm("R", -6, -24, 1.04), wheel(12), 276), L=(arm("L", 16, 62, 0.98), wheel(-10), 18))),
    # 4 转：立在一条腿上打转，两臂平着打开，刃尖朝两头
    ("转", (0.0, 0.0, -70), dict(leg=(62, 4, 124, 56)),
     dict(spin=1.3, yaw=-88, lean=0, roll=0, p=(0.0, 1.632), tor=(-6, 0, 0), look=(20, 2, 0.8), tiltH=3, ptR=1.0, outL=66,
          R=(arm("R", -6, 80, 0.98), wheel(6), 184), L=(arm("L", -6, 80, 0.98), wheel(-6), -4))),
    # 5 平刺：单腿站直，另一条腿平伸在身后，刃尖到脚尖一条线
    ("平刺", dict(leg=(-74, 10, 6, 62)), (0.0, 0.02, -10),
     dict(go=1.2, yaw=-16, lean=20, roll=0, p=(0.02, 1.60), tor=(-22, 0, -4), look=(0, -2, 1), tiltH=3,
          R=(arm("R", 4, 116, 0.98), wheel(10), 170), L=(arm("L", 7, 8, 1.06), wheel(-4), 3))),
    # 6 大跳：两条腿在空中劈成一字，两片刃是翅膀
    ("大跳", dict(leg=(-72, 8, 8, 60), at=(-0.7, -0.05, -10)), dict(leg=(78, 6, 6, 60), at=(0.8, 0.05, -10)),
     dict(go=4.5, hop=0.6, yaw=-36, lean=-6, roll=0, p=(0.0, 2.15), tor=(-14, 0, 4), look=(0, 4, 1), tiltH=0,
          R=(arm("R", 6, 92, 0.98), wheel(12), 166), L=(arm("L", 13, 62, 1.03), wheel(-10), 14))),
    # 7 后仰：胸口被线提着，整个人往后弯成一张弓，两片刃从头顶垂到身后
    ("后仰", (0.0, -0.08, -30), (0.84, 0.02, -8),
     dict(yaw=-40, lean=-32, roll=0, p=(0.14, 1.47), tor=(-44, 0, 0), look=(0, -40, 1), tiltH=0, ptL=1.0,
          R=(arm("R", 66, 60, 0.95), wheel(12), 214), L=(arm("L", 62, 40, 0.95), wheel(-10), 226))),
    # 8 合剪：两臂在身前交叉着并拢，刃合成一把
    ("合剪", (-0.10, -0.05, -20), (0.09, 0.04, -8),
     dict(go=2.0, yaw=-22, lean=6, roll=0, p=(0.03, 1.625), tor=(-16, 0, 0), look=(0, 0, 1), tiltH=6, ptR=1.0, ptL=1.0,
          R=(arm("R", -4, -14, 0.96), wheel(6), 14), L=(arm("L", 6, -12, 0.96), wheel(-6), -14))),
    # 9 行礼：右腿远远退到身后，人沉下去，两臂低低地分开，刃铺成裙边
    ("行礼", (-0.72, -0.10, -24), (0.12, 0.02, -14),
     dict(yaw=-50, lean=12, roll=0, p=(-0.20, 1.12), tor=(4, 0, 0), look=(0, 26, 1), tiltH=10, ptR=1.0, kneeL=22,
          R=(arm("R", -30, 96, 0.98), wheel(14), 204), L=(arm("L", -34, 86, 0.98), wheel(-10), -24))),
    # 10 被架开：像被舞伴甩出去，一条手臂飞开，人还在笑着看你
    ("被架开", (0.0, 0.0, -50), dict(leg=(34, 6, 20, 58)),
     dict(go=-1.6, yaw=-70, lean=-12, roll=-14, p=(0.10, 1.60), tor=(-16, -14, -10), look=(0, 0, 1), tiltH=12, ptR=0.6, outL=40,
          R=(arm("R", 22, 96, 0.98), wheel(16), 156), L=(arm("L", 56, 70, 0.98), wheel(-12), 62))),
    # 11 瘫：一条腿折在身下，一条腿往前伸直，人整个伏在腿上，像收起来的翅膀
    ("瘫", dict(leg=(100, 14, 150, 50), at=(-0.10, -0.2, -30)), dict(leg=(114, 4, 4, 60), at=(0.9, 0.1, -8)),
     dict(yaw=-34, lean=32, roll=0, p=(-0.10, 0.36), tor=(40, 0, 0), look=(0, 52, 1), tiltH=0,
          R=(arm("R", 56, 30, 1.0), wheel(10), 2), L=(arm("L", 50, 8, 1.0), wheel(-8), 2))),
]


POSE = {p[0]: p for p in BOOK}


def at(m, t, name=None, x=0.0, turn=0.0, dz=0.0, **kw):
    """在第 t 格摆一个姿势：照册子里的来，挪到 x、整个人（连刃和眼睛）转过去 turn 度；后面写的是这一格要改的。"""
    d = dict(neck=0, elbR=0, elbL=0, tiltH=0, roll=0)
    if name:
        d.update({k: v for k, v in POSE[name][3].items() if k not in ("go", "spin", "hop", "ptR", "ptL", "kneeR", "kneeL", "outR", "outL")})
    d.update(kw)
    px, pz = d.pop("p")[:2]
    y = d.pop("y", 0.0)
    d["yaw"] += turn
    d["look"] = (d["look"][0] + turn, *d["look"][1:])
    return K(m, t, p=(x + px, pz + dz, y), swR=d.pop("sw", turn), swL=d.pop("sL", turn), **d)


def under(m, dx, dy, yaw, base):
    """脚钉在身子底下，跟着胯走、跟着身子转：(dx, dy, yaw) = 身子朝 base 度的时候，脚在胯的哪儿、脚尖朝哪。"""

    def f(t):
        p = soften(m.c["pel"], t, m.SIG["pel"])
        w = m.yawf(t) - base
        c, s = math.cos(math.radians(w)), math.sin(math.radians(w))
        return p[0] + c * dx - s * dy, p[1] + s * dx + c * dy, yaw + w

    return f


def yang(b):
    """样片：一支双人舞，舞伴不在。八音盒上的人偶转过来站住；张开手搂住一个不在的人；转着圈跳过来，松开手；
    立在一条腿上打转；收住、吸一口气，平刺滑出去；大跳；落下来转半圈，合剪；行礼。她的曲子 90 拍，一拍 40 格。"""
    n = 1600
    m = Move(b, "yang", n, hits=(640, 700, 744, 880, 1120, 1200))
    m.silk = 1.0
    P = lambda *a, **k: at(m, *a, **k)
    R_ = lambda *a: arm("R", *a)
    L_ = lambda *a: arm("L", *a)

    # ---- 一、人偶（0–280）：匀匀地转一圈，停住。上身一点不动
    doll = dict(yaw=-58, lean=-2, p=(0.0, 1.632), tor=(-7, 0, 0), look=(0, 12, 1), tiltH=10, R=(R_(-62, 56, 0.95), wheel(14), 244), L=(L_(-62, 56, 0.95), wheel(-10), -66))
    for t in range(0, 241, 40):
        P(t, turn=360 - 1.4 * t, **doll)
    P(256, turn=6, **doll)
    P(268, turn=-3, **doll)
    P(282, turn=0, **doll)
    # ---- 二、空抱（282–480）：胸口先起来，手跟上，刃尖最后到
    P(306, **dict(doll, yaw=-56, lean=-4, p=(0.0, 1.632), tor=(-12, 0, 0), look=(0, 2, 1), tiltH=4, R=(R_(-58, 46, 0.95), wheel(14), 252), L=(L_(-50, 64, 0.96), wheel(-10), -70)))
    P(338, "空抱", R=(R_(-30, 6, 0.97), wheel(12), 256), L=(L_(-14, 66, 0.96), wheel(-10), -44), tiltH=6)
    P(368, "空抱", R=(R_(-4, -22, 1.02), wheel(12), 268), L=(L_(16, 62, 0.98), wheel(-10), 6))
    P(384, "空抱", L=(L_(18, 62, 0.99), wheel(-10), 23))
    P(402, "空抱")
    P(436, "空抱", yaw=-38, lean=-8, p=(-0.05, 1.625), tor=(-14, -11, -10), tiltH=17, L=(L_(20, 58, 0.98), wheel(-10), 23), R=(R_(-2, -22, 1.02), wheel(12), 272))
    P(466, "空抱", yaw=-30, lean=-1, p=(0.0, 1.575), tor=(-9, -2, -4), tiltH=10, L=(L_(12, 62, 0.98), wheel(-10), 13))

    # ---- 三、两圈圆舞（480–720）：头一圈搂着，第二圈松开手，两片刃跟着身子抡平
    t0, step, go = 480, 20, 2.7
    w = lambda t: -360.0 * (t - t0) / 120.0
    xw = lambda t: 0.04 + go * (t - t0) / 240.0
    for t in range(t0, 721, 10):
        k, u, up = (t - t0) / 20.0 % 3, smooth((t - 604) / 40), smooth((t - 612) / 36)      # 右手先往外展，刃再抬平：不然会从腿里扫过去
        dz = -0.045 * max(0.0, math.cos(2 * math.pi * k / 3))          # 三步一沉一浮
        d = dict(yaw=-44, lean=-3, p=(0.0, 1.632), tor=(-12, -7 + 4 * u, -8 + 6 * u), look=(-8 + 8 * u, 6 - 4 * u, 1), tiltH=14 - 9 * u)
        mix = lambda a, c: tuple(p * (1 - u) + q * u for p, q in zip(a, c))
        d["R"] = (mix(R_(-6, -24, 1.03), R_(-6, 82, 0.98)), wheel(12 - 4 * u), 276 - 92 * up)
        d["L"] = (mix(L_(16, 62, 0.98), L_(-6, 80, 0.98)), wheel(-10 + 4 * u), 18 - 24 * u)
        P(t, x=xw(t), turn=w(t), dz=dz, **d)
    # ---- 四、立在一条腿上打转（720–792）：两圈
    base, x1 = -720.0, xw(720)
    T = lambda **k: dict(dict(yaw=-58, lean=0, p=(0.0, 1.632), tor=(-7, 0, 0), look=(0, 2, 1), tiltH=3, R=(R_(-5, 82, 0.98), wheel(6), 184), L=(L_(-5, 80, 0.98), wheel(-6), -4)), **k)
    for t, dw, dz in ((728, -46, -0.05), (736, -130, -0.02), (746, -270, 0.0), (756, -420, 0.0), (766, -560, 0.0), (776, -660, 0.0), (786, -712, 0.0)):
        P(t, x=x1 + 0.12, turn=base + dw, dz=dz, **T(look=(-dw + 0 if False else 0, 2, 1)))
    # 看着人不放，到头了再一甩头追上来
    for t, y in ((728, 0), (736, -30), (741, -260), (747, -352), (756, -372), (762, -600), (768, -712), (778, -720), (786, -720)):
        m.key(t, look=(base + y, 2, 1))
    b2 = base - 720.0
    # ---- 五、往后一收、吸一口气（792–868），平刺滑出去（880）
    x2 = x1 + 0.12
    P(806, turn=b2, x=x2 - 0.10, yaw=-66, lean=-4, p=(0.0, 1.60), tor=(-10, 4, -4), look=(0, 3, 1), tiltH=5, R=(R_(26, 88, 0.98), wheel(16), 150), L=(L_(-18, 74, 0.94), wheel(-8), -16))
    P(836, turn=b2, x=x2 - 0.30, yaw=-78, lean=-11, p=(0.0, 1.55), tor=(-17, 10, -12), look=(0, 4, 1), tiltH=8, R=(R_(56, 62, 1.0), wheel(20), 34), L=(L_(-24, 40, 0.86), wheel(-6), 0))
    P(862, turn=b2, x=x2 - 0.37, yaw=-86, lean=-15, p=(0.0, 1.515), tor=(-19, 12, -16), look=(0, 5, 1), tiltH=10, R=(R_(60, 58, 1.0), wheel(20), 24), L=(L_(-30, 28, 0.78), wheel(-6), 3))
    P(872, turn=b2, x=x2 + 0.06, yaw=-60, lean=2, p=(0.0, 1.54), tor=(-12, 4, -6), look=(0, 2, 1), tiltH=5, R=(R_(48, 84, 1.0), wheel(18), 70), L=(L_(-8, 16, 0.92), wheel(-4), 3))
    P(880, "平刺", turn=b2, x=x2 + 0.95, dz=0.0)
    glide_ = lambda t: x2 + 0.95 + 2.7 * (1 - math.exp(-(t - 880) / 36.0))
    for t, le, tw, up, aL, aR in ((892, 25, -4, 7, 2, 172), (910, 26, -4, 6, 1, 173), (940, 24, -7, 8, 3, 170), (972, 21, -11, 11, 6, 166), (1000, 18, -14, 13, 9, 163)):
        P(t, "平刺", turn=b2, x=glide_(t), lean=le, dz=0.012 if t > 900 else 0.0, tor=(-22 - (t - 892) * 0.03, 0, tw), L=(L_(up, 10, 1.06), wheel(-4), aL), R=(R_(4 + (t - 892) * 0.05, 114, 0.98), wheel(10), aR))
    # ---- 六、大跳（起跳 1091，最高 1120，落 1149）
    x3 = glide_(1006)
    P(1024, turn=b2, x=x3 + 0.26, yaw=-26, lean=9, p=(0.0, 1.61), tor=(-14, 0, -4), look=(0, 0, 1), R=(R_(-14, 108, 0.98), wheel(12), 190), L=(L_(4, 34, 1.0), wheel(-6), -4))
    P(1042, turn=b2, x=x3 + 0.62, yaw=-34, lean=6, p=(0.0, 1.60), tor=(-11, 0, 2), look=(0, 0, 1), R=(R_(-36, 92, 0.98), wheel(12), 212), L=(L_(-22, 56, 0.98), wheel(-8), -28))
    P(1062, turn=b2, x=x3 + 1.12, yaw=-40, lean=6, p=(0.0, 1.58), tor=(-8, 0, 6), look=(0, -2, 1), R=(R_(-50, 80, 0.97), wheel(12), 228), L=(L_(-46, 66, 0.97), wheel(-8), -54))
    P(1080, turn=b2, x=x3 + 1.66, yaw=-34, lean=8, p=(0.0, 1.44), tor=(-3, 0, 6), look=(0, -4, 1), R=(R_(-52, 74, 0.97), wheel(12), 232), L=(L_(-50, 52, 0.96), wheel(-8), -62))
    P(1092, turn=b2, x=x3 + 2.12, yaw=-34, lean=-1, p=(0.0, 1.62), tor=(-12, 0, 4), look=(0, -4, 1), R=(R_(-14, 90, 0.98), wheel(12), 196), L=(L_(-6, 60, 0.98), wheel(-10), -20))
    P(1106, "大跳", turn=b2, x=x3 + 2.86, p=(0.0, 1.66))
    P(1120, "大跳", turn=b2, x=x3 + 3.60, p=(0.0, 1.66), L=(L_(16, 60, 1.03), wheel(-10), 18), R=(R_(12, 92, 0.98), wheel(12), 160))
    P(1136, "大跳", turn=b2, x=x3 + 4.38, p=(0.0, 1.64), L=(L_(17, 60, 1.03), wheel(-10), 21), R=(R_(16, 92, 0.98), wheel(12), 154))
    P(1150, turn=b2, x=x3 + 5.02, yaw=-40, lean=-2, p=(0.0, 1.60), tor=(-10, 0, 0), look=(0, 6, 1), R=(R_(8, 92, 0.98), wheel(12), 164), L=(L_(6, 66, 0.98), wheel(-10), 10))
    # ---- 七、落下来顺着转一圈，合剪（1200）
    x4 = x3 + 5.30
    P(1161, turn=b2, x=x4 - 0.04, yaw=-58, lean=2, p=(0.0, 1.45), tor=(-4, 0, -8), look=(0, 6, 1), R=(R_(-14, 96, 0.98), wheel(12), 190), L=(L_(-16, 76, 0.98), wheel(-10), -12))
    P(1172, turn=b2, x=x4 + 0.10, yaw=-150, lean=0, p=(0.0, 1.57), tor=(-8, 0, -4), look=(-20, 2, 1), sw=-92, sL=-92, R=(R_(-4, 84, 0.98), wheel(8), 184), L=(L_(-4, 80, 0.98), wheel(-8), -4))
    m.key(1172, swR=b2 - 92, swL=b2 - 92)
    P(1183, turn=b2, x=x4 + 0.15, yaw=-290, lean=0, p=(0.0, 1.62), tor=(-10, 0, 0), look=(-330, 2, 1), R=(R_(6, 66, 0.98), wheel(8), 160), L=(L_(10, 62, 0.98), wheel(-8), 20))
    m.key(1183, swR=b2 - 232, swL=b2 - 232)
    b3 = b2 - 360.0
    P(1194, turn=b3, x=x4 + 0.30, yaw=-34, lean=3, p=(0.0, 1.62), tor=(-13, 0, 2), look=(0, 0, 1), tiltH=4, R=(R_(14, 34, 0.98), wheel(6), 52), L=(L_(-10, 36, 0.98), wheel(-6), -46))
    shut = lambda a, **k: dict(R=(R_(-4, -14, 0.96), wheel(6), a), L=(L_(6, -12, 0.96), wheel(-6), -a), **k)      # 两片刃在半路交叉，刃尖合到一起
    P(1200, "合剪", turn=b3, x=x4 + 0.36, **shut(3))
    P(1207, "合剪", turn=b3, x=x4 + 0.36, **shut(5.5))
    P(1216, "合剪", turn=b3, x=x4 + 0.36, **shut(3))
    P(1244, "合剪", turn=b3, x=x4 + 0.34, tor=(-14, 0, 0), **shut(3, look=(0, 3, 1)))
    # ---- 八、行礼
    P(1276, turn=b3, x=x4 + 0.26, yaw=-40, lean=2, p=(0.0, 1.62), tor=(-12, 0, 0), look=(0, 4, 1), tiltH=5, R=(R_(-12, 60, 0.98), wheel(12), -24), L=(L_(-2, 56, 0.98), wheel(-10), -4))
    P(1310, turn=b3, x=x4 + 0.16, yaw=-50, lean=2, p=(0.0, 1.56), tor=(-8, 0, 0), look=(0, 8, 1), tiltH=7, R=(R_(-12, 92, 0.98), wheel(14), -164), L=(L_(-12, 86, 0.98), wheel(-10), -14))
    low = (R_(-30, 96, 0.98), wheel(14), -156)
    P(1364, "行礼", turn=b3, x=x4 + 0.22, R=low)
    P(1420, "行礼", turn=b3, x=x4 + 0.22, dz=-0.015, look=(0, 30, 1), R=low)
    P(1470, turn=b3, x=x4 + 0.12, yaw=-54, lean=4, p=(0.0, 1.45), tor=(-4, 0, 0), look=(0, 10, 1), tiltH=9, R=(R_(-40, 92, 0.98), wheel(14), -144), L=(L_(-44, 84, 0.98), wheel(-10), -40))
    P(1520, "站", turn=b3, x=x4 + 0.12)          # 站的右刃是 -122，接得上
    P(1599, "站", turn=b3, x=x4 + 0.12, look=(0, 6, 1), tiltH=10)

    # ---- 脚
    y = m.yawf
    R, L = m.feet["R"], m.feet["L"] = Feet(0, 0, 0), Feet(0, 0, 0)
    fr, fl = under(m, -0.07, -0.05, -62, -58), under(m, 0.07, 0.035, -34, -58)
    R.x, R.y, R.w = fr(0)
    L.x, L.y, L.w = fl(0)
    R.ride(282, fr).plant(470)
    L.ride(282, fl).plant(318).step(346, 0.14, 0.03, -12, lift=0.03).plant(462)
    for k, t in enumerate(range(t0, 721, step)):          # 一圈六步，两只脚轮流，落在接下来身子要经过的地方底下
        f, sd = (L, 1) if k % 2 == 0 else (R, -1)
        q = min(t + step / 2, 722)
        a = math.radians(w(q) - 44 + 90 * sd)
        if t == 720:
            break
        f.step(t, xw(q) + 0.075 * math.cos(a), 0.075 * math.sin(a), w(t) - 44 + 12 * sd, lift=0.035, toe=8)
        f.pivot(t + step, 12 * sd, y)
    # 转：右脚立着，左脚收到膝盖边上
    R.step(724, x1 + 0.12, 0.0, base - 58 - 30, lift=0.03, toe=6).pivot(792, -10, y)
    L.air(816, x2 + 0.34, -0.02, b2 - 24)
    m.key(738, legL=(60, 4, 118, 56), outL=40)
    m.key(748, legL=(64, 4, 124, 56), outL=62)
    m.key(778, legL=(62, 4, 122, 56), outL=62)
    m.key(796, legL=(36, 4, 58, 58), outL=20)
    for t in (722, 816):
        m.key(t, outL=0)
    # 收：右脚退一步踩住，左脚尖点在前面
    R.step(808, x2 - 0.46, -0.10, b2 - 60, lift=0.05).plant(874).air(1030, x3 + 0.52, -0.05, b2 - 24)
    m.key(884, legR=(-52, 10, 26, 60))
    m.key(900, legR=(-76, 10, 8, 62))
    m.key(940, legR=(-80, 10, 5, 62))
    m.key(990, legR=(-78, 10, 7, 62))
    m.key(1006, legR=(-48, 9, 20, 60))
    m.key(1018, legR=(-4, 7, 38, 50))
    L.plant(866).step(880, x2 + 1.02, 0.02, b2 - 10, lift=0.03, toe=6)
    L.ride(1006, lambda t: (glide_(t) + 0.07 if t > 880 else x2 + 1.02, 0.02, b2 - 10)).plant(1030)
    # 两步助跑，大跳
    R.plant(1052)
    L.step(1052, x3 + 1.14, 0.04, b2 - 14, lift=0.05, toe=14).plant(1074)
    R.step(1073, x3 + 1.80, -0.04, b2 - 22, lift=0.05, toe=14).plant(1092).air(1187, x4 + 0.16, -0.04, b2 - 330)
    L.air(1150, x3 + 5.22, 0.02, b2 - 16)
    m.key(1083, legL=(-8, 6, 40, 58))
    m.key(1094, legL=(50, 6, 34, 58))
    m.key(1106, legL=(76, 6, 8, 60))
    m.key(1121, legL=(82, 6, 5, 60))
    m.key(1140, legL=(54, 6, 8, 50))
    m.key(1104, legR=(-52, 8, 16, 60))
    m.key(1119, legR=(-76, 8, 6, 60))
    m.key(1137, legR=(-72, 8, 12, 60))
    m.key(1153, legR=(-46, 10, 40, 58))
    m.key(1164, legR=(-14, 12, 64, 58))
    m.key(1174, legR=(20, 6, 78, 58))
    m.fly(1092, 1150, 0.95)
    # 落地顺着转
    L.pivot(1187, 24, y).step(1199, x4 + 0.47, 0.03, b3 - 10, lift=0.03, toe=6).plant(1300)
    R.pivot(1198, 4, y).plant(1290)
    # 行礼、起身
    R.step(1340, x4 - 0.50, -0.10, b3 - 24, lift=0.03, toe=10).plant(1450).step(1508, x4 - 0.10, -0.02, b3 - 44, lift=0.03, toe=10).plant(n)
    L.step(1330, x4 + 0.34, 0.02, b3 - 14, lift=0.02, toe=4).plant(1470).step(1500, x4 + 0.15, -0.02, b3 - 20, lift=0.02, toe=4).plant(n)
    for t, r_, l_ in ((0, 1, 1), (440, 1, 1), (466, 0.5, 0.5), (490, 1, 1), (716, 1, 1), (724, 0.6, 0.4), (738, 1, 0), (786, 1, 0), (806, 0.2, 1), (862, 0, 1), (878, 0, 0.3), (900, 0, 0.6), (1006, 0, 0.5),
                      (1040, 0.5, 0.4), (1062, 0.4, 0.5), (1092, 0.3, 0), (1150, 0, 0.3), (1163, 0, 0.2), (1184, 1, 1), (1240, 1, 1), (1290, 0.8, 0.8), (1340, 1, 0), (1440, 1, 0), (1510, 1, 0), (1599, 1, 0)):
        m.key(t, ptR=r_, ptL=l_)
    m.breath(290, 330, 1.5)
    m.breath(890, 1030, 1.0, 0.004, 84)
    m.breath(1210, 1290, 1.4)
    m.breath(1370, 1450, 1.2)

    def wire(t):
        """平刺踩着的那根线：她往后收的时候从地上绷起来（看见它就知道她要从哪儿过来），滑完松下去。"""
        up = smooth((t - 812) / 46.0) * (1 - smooth((t - 1000) / 26.0))
        if up <= 0.02:
            return dict()
        foot = x2 + 0.34 if t < 872 else float(L.at(t)["pos"][0])
        low = 0.03 + 0.30 * (1 - smooth((t - 858) / 16.0)) * up * 0.4
        return dict(threads=[[(-4.4, 0.02, 0.02 + 0.46 * up), (foot, 0.02, low), (15.0, 0.02, 0.02 + 0.46 * up)]])

    m.props = wire
    return m


def ce(b):
    return book(b, "ce", BOOK)


MOVES = dict(ce=ce, yang=yang)
