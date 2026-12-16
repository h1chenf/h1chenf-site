"""主角的动作表（侧视画面角度，见 planar_pose.py）。

角度：0 = 朝前（画面右），90 = 朝上，-90 = 朝下，逆时针为正。
  大腿 / 小腿：-90 = 垂直向下，比 -90 大 = 往前迈；小腿角度 ≤ 大腿角度（膝盖只能往后折）。
  上臂 / 前臂：前臂角度 ≥ 上臂角度（肘只能往前折）。
  刀：刀尖指的方向。刀是直的，刃口在"顺时针那一侧"（刀朝前时刃朝下）。
root = (前后, 离地) 米；tilt = 整体俯仰；drag = 布往身后拖；flare = 下摆张开；floor = 这一帧地面高度。
帧率按 docs/08 §7.2 的 12–15 fps 跳帧，这里按 12 fps 写（暂定，可整体换算）。

每个动作：
  frames  逐帧 pose（由关键帧插出来，或程序生成）
  loop    是否循环
  frame   这一条精灵的帧宽、帧高、脚底原点 x、y（像素）
  events  给游戏用的帧标记：hit = 打击帧（停顿、判定），flash = 引线拉紧闪亮，
          parry = 架刀判定窗口，break = 线崩（VFX 散线），slash = 这一帧带刀光
"""
from __future__ import annotations

import math

from planar_pose import sample_keys

FPS = 12

# 持刀站姿：站得直，近侧（右）脚在前半步，刀斜垂在身前，刀尖离地一拳
READY = {
    "spine": 88, "chest": 90, "neck": 91, "head": 88,
    "uarm_n": -101, "farm_n": -64, "hand_n": -56, "sword": -46,
    "uarm_f": -84, "farm_f": -62,
    "thigh_n": -80, "shin_n": -97, "foot_n": 0,
    "thigh_f": -101, "shin_f": -106, "foot_f": 0,
}


def P(**kw):
    """在 READY 上改几个关节。"""
    d = dict(READY)
    d.update(kw)
    return d


def idle():
    """呼吸：胸口起伏一点、刀尖浮一点、下摆被风带一下。16 帧一个来回。"""
    a = P(drag=-2)
    b = P(chest=91.5, neck=92, head=88.5, uarm_n=-102, farm_n=-62, hand_n=-54, sword=-44,
          uarm_f=-83, farm_f=-60, shin_n=-99, shin_f=-108, drag=4)
    return sample_keys([(0, a, "smooth"), (8, b, "smooth")], 16, loop=True)


def walk():
    """走：身子基本直着，刀还是待机那样斜垂在身前，远侧手小幅摆臂。10 帧两步，一步约 0.8 米（约 2 米/秒）。"""
    frames = []
    n = 10
    for i in range(n):
        ph = 2 * math.pi * i / n

        def leg(phi):
            c, sn_ = math.cos(phi), math.sin(phi)
            thigh = -90 + 27 * sn_
            # 支撑腿几乎伸直；摆动腿过中点时膝盖折一下
            bend = 5 + 46 * max(0.0, c) ** 1.2
            # 脚跟先着地（脚尖翘一点），蹬离时脚尖点地
            foot = 12 * max(0.0, sn_) ** 2 - 28 * max(0.0, -sn_) ** 2 - 12 * max(0.0, c)
            return thigh, thigh - bend, foot

        tn, sn, fn = leg(ph)
        tf, sf, ff = leg(ph + math.pi)
        uf = -88 + 15 * math.sin(ph)
        bob = 1.0 * math.cos(2 * ph)
        frames.append({
            "spine": 86 + bob, "chest": 87.5 + bob, "neck": 90, "head": 88,
            "thigh_n": tn, "shin_n": sn, "foot_n": fn,
            "thigh_f": tf, "shin_f": sf, "foot_f": ff,
            "uarm_f": uf, "farm_f": uf + 20 + 7 * math.sin(ph),
            "uarm_n": -101 - 4 * math.sin(ph), "farm_n": -64 - 3 * math.sin(ph), "hand_n": -56,
            "sword": -46 + 3 * math.sin(2 * ph + 0.6),
            "drag": 7 + 3 * math.sin(2 * ph),
        })
    return frames


def run():
    """跑：身子前压，刀拖在身后几乎放平（跑起来剪影里刀最显眼），远侧手摆臂。8 帧两步。"""
    frames = []
    for i in range(8):
        ph = 2 * math.pi * i / 8

        def leg(phi):
            thigh = -86 + 44 * math.sin(phi)
            c, sn_ = math.cos(phi), math.sin(phi)
            # 前摆时小腿折起来；后蹬时腿伸直、脚尖点地（不然两腿都弯着像在蹲）
            bend = 10 + 95 * max(0.0, c) ** 1.3 + 12 * max(0.0, -c) ** 2
            foot = -34 * max(0.0, c) + 12 * max(0.0, sn_) * max(0.0, -c) - 46 * max(0.0, -sn_) ** 1.5
            return thigh, thigh - bend, foot

        tn, sn, fn = leg(ph)
        tf, sf, ff = leg(ph + math.pi)
        uf = -92 + 42 * math.sin(ph)
        lift = 0.05 * max(0.0, -math.cos(2 * ph + 0.6))
        bob = 2.0 * math.sin(2 * ph)
        frames.append({
            "spine": 74 + bob, "chest": 73 + bob, "neck": 80, "head": 84,
            "thigh_n": tn, "shin_n": sn, "foot_n": fn,
            "thigh_f": tf, "shin_f": sf, "foot_f": ff,
            "uarm_f": uf, "farm_f": uf + 68 + 10 * math.sin(ph),
            "uarm_n": -128 - 7 * math.sin(ph), "farm_n": -116 - 5 * math.sin(ph), "hand_n": -128,
            "sword": 194 - 5 * math.sin(ph + 0.8),
            "root": (0.0, lift),
            "drag": 20 + 6 * math.sin(2 * ph),
        })
    return frames


# ---- 跳：起跳 3 帧 → 顶点 2 帧 → 下落 2 帧循环 → 落地 3 帧 ----
def jump_up():
    k0 = P(spine=70, chest=70, neck=80, head=84, thigh_n=-48, shin_n=-128, thigh_f=-58, shin_f=-126,
           uarm_n=-132, farm_n=-120, hand_n=-130, sword=200, uarm_f=-120, farm_f=-80, flare=6)
    k1 = P(spine=84, chest=86, neck=90, head=92, thigh_n=-88, shin_n=-92, foot_n=-48,
           thigh_f=-38, shin_f=-112, foot_f=-20,
           uarm_n=-128, farm_n=-112, hand_n=-125, sword=192, uarm_f=-58, farm_f=-6, flare=-8, drag=4)
    k2 = P(spine=86, chest=88, neck=91, head=93, thigh_n=-80, shin_n=-112, foot_n=-40,
           thigh_f=-34, shin_f=-106, foot_f=-20,
           uarm_n=-132, farm_n=-116, hand_n=-128, sword=184, uarm_f=-48, farm_f=6, flare=-10, drag=6)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin"), (2, k2, "lin")], 3, loop=False)


def jump_top():
    k0 = P(spine=87, chest=90, thigh_n=-58, shin_n=-124, foot_n=-28, thigh_f=-38, shin_f=-114, foot_f=-20,
           uarm_n=-138, farm_n=-122, hand_n=-135, sword=172, uarm_f=-42, farm_f=12, flare=6)
    k1 = P(spine=88, chest=91, thigh_n=-62, shin_n=-118, foot_n=-24, thigh_f=-46, shin_f=-110, foot_f=-18,
           uarm_n=-144, farm_n=-128, hand_n=-142, sword=160, uarm_f=-36, farm_f=20, flare=16)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin")], 2, loop=False)


def fall():
    k0 = P(spine=89, chest=92, neck=90, head=84, thigh_n=-74, shin_n=-100, foot_n=-22,
           thigh_f=-58, shin_f=-98, foot_f=-18,
           uarm_n=-152, farm_n=-138, hand_n=-150, sword=140, uarm_f=-30, farm_f=28, flare=30)
    k1 = P(spine=90, chest=93, neck=90, head=84, thigh_n=-77, shin_n=-98, foot_n=-22,
           thigh_f=-62, shin_f=-96, foot_f=-18,
           uarm_n=-155, farm_n=-142, hand_n=-154, sword=134, uarm_f=-24, farm_f=34, flare=36)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin")], 2, loop=True)


def land():
    k0 = P(spine=62, chest=60, neck=72, head=80, thigh_n=-30, shin_n=-132, thigh_f=-46, shin_f=-128,
           uarm_n=-96, farm_n=-40, hand_n=-30, sword=-14, uarm_f=-70, farm_f=-28, flare=-6)
    k1 = P(spine=76, chest=78, neck=84, head=86, thigh_n=-56, shin_n=-116, thigh_f=-70, shin_f=-114,
           uarm_n=-100, farm_n=-56, hand_n=-48, sword=-34, flare=16)
    k2 = P(shin_n=-100, shin_f=-109, flare=6)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin"), (2, k2, "lin")], 3, loop=False)


# ---- 三段连击：劈 → 撩 → 力劈 ----
def attack1():
    """一段·劈：刀从肩后斜劈到身前，前脚踏出半步。第 2 帧打击。"""
    wind = P(spine=95, chest=100, neck=93, head=88, uarm_n=118, farm_n=168, hand_n=178, sword=206,
             uarm_f=-46, farm_f=2, thigh_n=-85, shin_n=-95, thigh_f=-104, shin_f=-114,
             root=(-0.05, 0.0), drag=-6)
    wind2 = P(spine=99, chest=105, neck=94, head=88, uarm_n=126, farm_n=178, hand_n=190, sword=218,
              uarm_f=-38, farm_f=12, thigh_n=-86, shin_n=-94, thigh_f=-106, shin_f=-118,
              root=(-0.08, 0.0), drag=-10)
    strike = P(spine=70, chest=64, neck=76, head=82, uarm_n=-4, farm_n=-10, hand_n=-16, sword=-24,
               uarm_f=-152, farm_f=-128, thigh_n=-46, shin_n=-97, thigh_f=-130, shin_f=-136, foot_f=-26,
               root=(0.24, 0.0), drag=30)
    follow = P(spine=67, chest=60, neck=74, head=80, uarm_n=-44, farm_n=-40, hand_n=-40, sword=-37,
               uarm_f=-158, farm_f=-136, thigh_n=-44, shin_n=-99, thigh_f=-131, shin_f=-138, foot_f=-28,
               root=(0.27, 0.0), drag=-8)
    hold = P(spine=68, chest=62, neck=75, head=81, uarm_n=-50, farm_n=-44, hand_n=-42, sword=-38,
             uarm_f=-154, farm_f=-134, thigh_n=-46, shin_n=-99, thigh_f=-129, shin_f=-136, foot_f=-24,
             root=(0.26, 0.0), drag=-14)
    back = P(spine=82, chest=83, uarm_n=-86, farm_n=-56, hand_n=-50, sword=-42,
             thigh_n=-66, shin_n=-98, thigh_f=-112, shin_f=-116, root=(0.12, 0.0), drag=6)
    keys = [(0, wind, "lin"), (1, wind2, "lin"), (2, strike, "lin"), (3, follow, "lin"),
            (4, hold, "lin"), (6, back, "lin"), (7, P(), "lin")]
    return sample_keys(keys, 8, loop=False)


def attack2():
    """二段·撩：刀先甩到身后下方，再从下往前上方撩起来，人跟着长起来。第 2 帧打击。"""
    low = P(spine=74, chest=68, neck=80, head=84, uarm_n=-136, farm_n=-126, hand_n=-140, sword=-152,
            uarm_f=-40, farm_f=14, thigh_n=-52, shin_n=-106, thigh_f=-120, shin_f=-128, foot_f=-16,
            root=(0.10, 0.0), drag=-12)
    low2 = P(spine=72, chest=65, neck=79, head=84, uarm_n=-142, farm_n=-134, hand_n=-150, sword=-166,
             uarm_f=-34, farm_f=22, thigh_n=-50, shin_n=-108, thigh_f=-122, shin_f=-130, foot_f=-18,
             root=(0.08, 0.0), drag=-16)
    strike = P(spine=94, chest=101, neck=96, head=96, uarm_n=28, farm_n=44, hand_n=52, sword=62,
               uarm_f=-140, farm_f=-112, thigh_n=-60, shin_n=-86, thigh_f=-116, shin_f=-118, foot_f=-12,
               root=(0.22, 0.0), drag=22, flare=8)
    follow = P(spine=98, chest=106, neck=98, head=100, uarm_n=64, farm_n=92, hand_n=104, sword=120,
               uarm_f=-136, farm_f=-110, thigh_n=-64, shin_n=-86, thigh_f=-114, shin_f=-116, foot_f=-8,
               root=(0.24, 0.0), drag=-6, flare=14)
    hold = P(spine=97, chest=104, neck=97, head=98, uarm_n=70, farm_n=100, hand_n=112, sword=128,
             uarm_f=-132, farm_f=-108, thigh_n=-66, shin_n=-88, thigh_f=-112, shin_f=-114,
             root=(0.23, 0.0), drag=-10, flare=6)
    back = P(spine=90, chest=92, uarm_n=-60, farm_n=-20, hand_n=-10, sword=4,
             thigh_n=-72, shin_n=-96, thigh_f=-108, shin_f=-112, root=(0.10, 0.0))
    keys = [(0, low, "lin"), (1, low2, "lin"), (2, strike, "lin"), (3, follow, "lin"),
            (4, hold, "lin"), (6, back, "lin"), (7, P(), "lin")]
    return sample_keys(keys, 8, loop=False)


def attack3():
    """三段·力劈：双手举刀过头，踏一大步整个人压下去劈到底，劈完停两帧。第 3 帧打击。"""
    up1 = P(spine=94, chest=99, neck=94, head=92, uarm_n=96, farm_n=140, hand_n=150, sword=164,
            uarm_f=70, farm_f=122, thigh_n=-82, shin_n=-96, thigh_f=-102, shin_f=-110,
            root=(-0.02, 0.0), flare=4)
    up2 = P(spine=100, chest=107, neck=96, head=92, uarm_n=108, farm_n=160, hand_n=174, sword=196,
            uarm_f=82, farm_f=140, thigh_n=-80, shin_n=-100, thigh_f=-104, shin_f=-114,
            root=(-0.06, 0.02), flare=8, drag=-8)
    up3 = P(spine=103, chest=111, neck=97, head=92, uarm_n=112, farm_n=168, hand_n=184, sword=212,
            uarm_f=86, farm_f=146, thigh_n=-74, shin_n=-104, foot_n=-10, thigh_f=-106, shin_f=-118,
            root=(-0.08, 0.05), flare=10, drag=-12)
    chop = P(spine=58, chest=50, neck=66, head=76, uarm_n=-34, farm_n=-30, hand_n=-30, sword=-33,
             uarm_f=-30, farm_f=-22, thigh_n=-34, shin_n=-100, thigh_f=-138, shin_f=-146, foot_f=-34,
             root=(0.36, 0.0), drag=36)
    hold = P(spine=56, chest=47, neck=64, head=74, uarm_n=-42, farm_n=-34, hand_n=-30, sword=-29,
             uarm_f=-38, farm_f=-26, thigh_n=-32, shin_n=-102, thigh_f=-139, shin_f=-148, foot_f=-36,
             root=(0.38, 0.0), drag=-16)
    hold2 = P(spine=58, chest=50, neck=66, head=76, uarm_n=-44, farm_n=-36, hand_n=-32, sword=-30,
              uarm_f=-60, farm_f=-40, thigh_n=-34, shin_n=-102, thigh_f=-137, shin_f=-146, foot_f=-32,
              root=(0.37, 0.0), drag=-10)
    back = P(spine=78, chest=78, uarm_n=-84, farm_n=-54, hand_n=-48, sword=-40,
             thigh_n=-60, shin_n=-100, thigh_f=-116, shin_f=-120, root=(0.18, 0.0), drag=8)
    keys = [(0, up1, "lin"), (1, up2, "lin"), (2, up3, "lin"), (3, chop, "lin"), (4, hold, "lin"),
            (6, hold2, "lin"), (8, back, "lin"), (9, P(), "lin")]
    return sample_keys(keys, 10, loop=False)


# ---- 架刀（0 死很弱）：刀竖在身前，远侧手托着刀背 ----
GUARD = P(spine=93, chest=95, neck=92, head=88, uarm_n=-52, farm_n=26, hand_n=58, sword=98,
          uarm_f=-28, farm_f=58, thigh_n=-70, shin_n=-102, thigh_f=-112, shin_f=-110,
          root=(-0.03, 0.0))


def parry():
    pre = P(spine=90, chest=92, uarm_n=-76, farm_n=-10, hand_n=20, sword=58, uarm_f=-56, farm_f=10,
            thigh_n=-76, shin_n=-99, thigh_f=-106, shin_f=-108)
    g2 = dict(GUARD, spine=95, chest=98, sword=101, root=(-0.05, 0.0), drag=-6)
    out = P(spine=90, chest=92, uarm_n=-80, farm_n=-30, hand_n=-10, sword=10, uarm_f=-70, farm_f=-30)
    keys = [(0, pre, "lin"), (1, GUARD, "lin"), (3, g2, "lin"), (4, out, "lin"), (5, P(), "lin")]
    return sample_keys(keys, 6, loop=False)


def parry_break():
    """架崩：重劈压下来，刀被磕到身后，人往后踉跄两步（引线散开交给 VFX）。"""
    hit = P(spine=104, chest=112, neck=102, head=106, uarm_n=40, farm_n=110, hand_n=140, sword=168,
            uarm_f=-30, farm_f=30, thigh_n=-66, shin_n=-96, thigh_f=-116, shin_f=-118,
            root=(-0.08, 0.0), drag=-24)
    reel = P(spine=110, chest=118, neck=106, head=112, uarm_n=92, farm_n=150, hand_n=172, sword=204,
             uarm_f=10, farm_f=70, thigh_n=-60, shin_n=-92, foot_n=14, thigh_f=-122, shin_f=-128, foot_f=-14,
             root=(-0.16, 0.0), drag=-30)
    stag = P(spine=84, chest=80, neck=82, head=80, uarm_n=-118, farm_n=-100, hand_n=-112, sword=-128,
             uarm_f=-70, farm_f=-30, thigh_n=-70, shin_n=-108, thigh_f=-108, shin_f=-124,
             root=(-0.24, 0.0), drag=16)
    low = P(spine=80, chest=76, neck=80, head=80, uarm_n=-112, farm_n=-88, hand_n=-96, sword=-110,
            thigh_n=-68, shin_n=-110, thigh_f=-106, shin_f=-122, root=(-0.26, 0.0), drag=6)
    keys = [(0, GUARD, "lin"), (1, hit, "lin"), (2, reel, "lin"), (3, reel, "out"), (5, stag, "lin"),
            (6, low, "lin"), (7, P(root=(-0.26, 0.0)), "lin")]
    return sample_keys(keys, 8, loop=False)


def hurt():
    hit = P(spine=106, chest=114, neck=106, head=114, uarm_n=-70, farm_n=-36, hand_n=-20, sword=-6,
            uarm_f=-40, farm_f=10, thigh_n=-74, shin_n=-94, thigh_f=-106, shin_f=-116,
            root=(-0.06, 0.0), drag=-26)
    back = P(spine=102, chest=108, neck=102, head=106, uarm_n=-82, farm_n=-50, hand_n=-36, sword=-22,
             uarm_f=-60, farm_f=-20, thigh_n=-76, shin_n=-100, thigh_f=-106, shin_f=-118,
             root=(-0.10, 0.0), drag=-10)
    keys = [(0, hit, "lin"), (1, back, "out"), (3, P(root=(-0.10, 0.0), drag=8), "lin"), (4, P(root=(-0.10, 0.0)), "lin")]
    return sample_keys(keys, 5, loop=False)


def window():
    """翻窗：蹲在窗台上（离地约 1.82 米），一撑落进巷子，前移约 1 米落地。
    原点 = 窗台上的脚底；最后一帧脚底在 (+1.0, -1.82) 米。floor = 这一帧脚该在的高度。"""
    SILL = 1.82
    crouch = P(spine=56, chest=54, neck=68, head=78, thigh_n=-14, shin_n=-150, thigh_f=-24, shin_f=-146,
               uarm_n=-80, farm_n=-50, hand_n=-30, sword=-8, uarm_f=-66, farm_f=-80, root=(0.0, 0.0), flare=-4)
    push = P(spine=68, chest=70, neck=78, head=82, thigh_n=-66, shin_n=-84, foot_n=-34,
             thigh_f=-36, shin_f=-112, foot_f=-20, uarm_n=-124, farm_n=-112, hand_n=-125, sword=196,
             uarm_f=-56, farm_f=-4, root=(0.20, 0.0), floor=0.0, drag=14)
    air1 = P(spine=84, chest=87, thigh_n=-54, shin_n=-122, foot_n=-26, thigh_f=-38, shin_f=-114, foot_f=-20,
             uarm_n=-140, farm_n=-124, hand_n=-138, sword=168, uarm_f=-42, farm_f=12,
             root=(0.42, 0.0), floor=-0.10, drag=10, flare=10)
    air2 = P(spine=89, chest=92, head=84, thigh_n=-74, shin_n=-102, foot_n=-22, thigh_f=-58, shin_f=-98, foot_f=-18,
             uarm_n=-152, farm_n=-138, hand_n=-150, sword=140, uarm_f=-30, farm_f=28,
             root=(0.64, 0.0), floor=-0.72, flare=30)
    reach = P(spine=88, chest=91, head=82, thigh_n=-82, shin_n=-95, foot_n=-14, thigh_f=-66, shin_f=-94, foot_f=-12,
              uarm_n=-155, farm_n=-142, hand_n=-154, sword=134, uarm_f=-24, farm_f=34,
              root=(0.86, 0.0), floor=-1.50, flare=36)
    land0 = P(spine=62, chest=60, neck=72, head=80, thigh_n=-30, shin_n=-132, thigh_f=-46, shin_f=-128,
              uarm_n=-96, farm_n=-40, hand_n=-30, sword=-14, uarm_f=-70, farm_f=-28,
              root=(0.97, 0.0), floor=-SILL, flare=-6)
    land1 = P(spine=76, chest=78, neck=84, head=86, thigh_n=-56, shin_n=-116, thigh_f=-70, shin_f=-114,
              uarm_n=-100, farm_n=-56, hand_n=-48, sword=-34, root=(1.0, 0.0), floor=-SILL, flare=16)
    stand = P(root=(1.0, 0.0), floor=-SILL, flare=4)
    keys = [(0, crouch, "lin"), (2, crouch, "lin"), (3, push, "lin"), (4, air1, "lin"), (5, air2, "lin"),
            (6, reach, "lin"), (7, land0, "lin"), (8, land1, "lin"), (10, stand, "lin")]
    return sample_keys(keys, 11, loop=False)


BIG = (192, 128, 80, 118)       # 帧宽、帧高、脚底原点 x、y（像素）

ANIMS = {
    "idle":        dict(frames=idle, loop=True, ground=True, frame=BIG, events={}),
    "walk":        dict(frames=walk, loop=True, ground=True, frame=BIG, events={}),
    "run":         dict(frames=run, loop=True, ground=True, frame=BIG, events={}),
    "jump_up":     dict(frames=jump_up, loop=False, ground=True, frame=BIG, events={}),
    "jump_top":    dict(frames=jump_top, loop=False, ground=True, frame=BIG, events={}),
    "fall":        dict(frames=fall, loop=True, ground=True, frame=BIG, events={}),
    "land":        dict(frames=land, loop=False, ground=True, frame=BIG, events={}),
    "attack1":     dict(frames=attack1, loop=False, ground=True, frame=BIG,
                        events={"hit": [2], "flash": [2], "slash": [2, 3]}),
    "attack2":     dict(frames=attack2, loop=False, ground=True, frame=BIG,
                        events={"hit": [2], "flash": [2], "slash": [2, 3]}),
    "attack3":     dict(frames=attack3, loop=False, ground=True, frame=BIG,
                        events={"hit": [3], "flash": [3, 4], "slash": [3]}),
    "parry":       dict(frames=parry, loop=False, ground=True, frame=BIG, events={"parry": [1, 2, 3], "flash": [1]}),
    "parry_break": dict(frames=parry_break, loop=False, ground=True, frame=BIG, events={"break": [1, 2]}),
    "hurt":        dict(frames=hurt, loop=False, ground=True, frame=BIG, events={"break": [0]}),
    # 翻窗：原点是窗台上的脚底，落地点在原点右 34px、下 62px
    "window":      dict(frames=window, loop=False, ground=True, frame=(192, 192, 64, 110), events={},
                        end_offset_m=(1.0, -1.82)),
}
