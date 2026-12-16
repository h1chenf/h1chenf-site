"""主角「无面送行人」的动作表（侧视画面角度，见 planar_pose.py）。

角度：0 = 朝前（画面右），90 = 朝上，-90 = 朝下，逆时针为正。
root = (前后, 上下) 米；tilt = 整体俯仰（度）。
帧率按 08 §7.2 的 12–15 fps 跳帧，这里先按 12 fps 写（暂定，可整体换算）。

每个动作：
  frames  逐帧 pose（由关键帧插出来，或程序生成）
  loop    是否循环
  ground  是否自动把脚踩回地面
  size / origin  这一条精灵的帧尺寸和脚底原点（像素），翻窗这种带位移的单独给大框
  events  给游戏用的帧标记：hit = 打击帧（停顿、判定），flash = 引线拉紧闪亮，
          parry = 架刀判定窗口，break = 线崩（VFX 散线）
"""
from __future__ import annotations

import math

from planar_pose import sample_keys

FPS = 12

# 持刀待机的基础姿势：挺拔，刀斜垂向前下（照 v2 草图）
READY = {
    "spine": 88, "chest": 91, "neck": 93, "head": 90,
    "uarm_n": -95, "farm_n": -64, "hand_n": -64, "sword": -74,
    "uarm_f": -86, "farm_f": -82,
    "thigh_n": -97, "shin_n": -93, "foot_n": 0,
    "thigh_f": -83, "shin_f": -89, "foot_f": 0,
}


def P(**kw):
    """在 READY 上改几个关节。"""
    d = dict(READY)
    for k, v in kw.items():
        d[k] = v
    return d


def idle():
    a = P()
    b = P(chest=92.5, neck=94, head=91, uarm_n=-96, farm_n=-62, hand_n=-62, sword=-72,
          uarm_f=-85, farm_f=-80, shin_n=-96, shin_f=-93)
    return sample_keys([(0, a, "smooth"), (8, b, "smooth")], 16, loop=True)


def run():
    frames = []
    for i in range(8):
        ph = 2 * math.pi * i / 8
        def leg(phi):
            thigh = -90 + 42 * math.sin(phi)
            bend = 22 + 80 * max(0.0, math.cos(phi))
            foot = -32 * max(0.0, math.cos(phi)) + 8 * max(0.0, math.sin(phi))
            return thigh, thigh - bend, foot
        tn, sn, fn = leg(ph)
        tf, sf, ff = leg(ph + math.pi)
        uf = -90 + 45 * math.sin(ph)
        lift = 0.035 * max(0.0, -math.sin(2 * ph))
        frames.append({
            "spine": 77, "chest": 79, "neck": 84, "head": 86,
            "thigh_n": tn, "shin_n": sn, "foot_n": fn,
            "thigh_f": tf, "shin_f": sf, "foot_f": ff,
            "uarm_f": uf, "farm_f": uf + 75,
            # 握刀手拖在身后，刀几乎水平朝后（跑起来剪影里刀最显眼）
            "uarm_n": -118 - 8 * math.sin(ph), "farm_n": -150, "hand_n": -160,
            "sword": 188 - 5 * math.sin(ph),
            "root": (0.0, lift),
        })
    return frames


def jump_up():
    k0 = P(spine=74, chest=76, neck=82, head=84, thigh_n=-62, shin_n=-122, thigh_f=-68, shin_f=-118,
           uarm_n=-128, farm_n=-150, hand_n=-160, sword=196, uarm_f=-30, farm_f=10)
    k1 = P(spine=82, chest=84, neck=88, thigh_n=-78, shin_n=-84, foot_n=-30, thigh_f=-42, shin_f=-104,
           uarm_n=-132, farm_n=-158, hand_n=-165, sword=186, uarm_f=10, farm_f=45)
    k2 = P(spine=84, chest=86, thigh_n=-82, shin_n=-112, foot_n=-25, thigh_f=-34, shin_f=-98,
           uarm_n=-136, farm_n=-165, hand_n=-170, sword=180, uarm_f=20, farm_f=55)
    return [dict(k) for k in sample_keys([(0, k0, "lin"), (1, k1, "lin"), (2, k2, "lin")], 3, loop=False)]


def jump_top():
    k0 = P(spine=86, chest=88, thigh_n=-56, shin_n=-124, foot_n=-20, thigh_f=-40, shin_f=-112,
           uarm_n=-140, farm_n=-178, hand_n=-178, sword=172, uarm_f=25, farm_f=60)
    k1 = P(spine=87, chest=89, thigh_n=-60, shin_n=-118, foot_n=-18, thigh_f=-46, shin_f=-108,
           uarm_n=-145, farm_n=178, hand_n=176, sword=168, uarm_f=30, farm_f=62)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin")], 2, loop=False)


def fall():
    k0 = P(spine=88, chest=90, thigh_n=-76, shin_n=-102, foot_n=-15, thigh_f=-60, shin_f=-96,
           uarm_n=-150, farm_n=165, hand_n=160, sword=150, uarm_f=12, farm_f=42)
    k1 = P(spine=89, chest=91, thigh_n=-79, shin_n=-100, foot_n=-15, thigh_f=-63, shin_f=-94,
           uarm_n=-152, farm_n=160, hand_n=155, sword=146, uarm_f=18, farm_f=48)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin")], 2, loop=True)


def land():
    k0 = P(spine=68, chest=70, neck=76, head=80, thigh_n=-38, shin_n=-128, thigh_f=-44, shin_f=-124,
           uarm_n=-105, farm_n=-70, sword=-50, uarm_f=-60, farm_f=-30)
    k1 = P(spine=78, chest=82, neck=86, thigh_n=-60, shin_n=-112, thigh_f=-66, shin_f=-108,
           uarm_n=-100, farm_n=-66, sword=-62)
    k2 = P(shin_n=-97, shin_f=-94)
    return sample_keys([(0, k0, "lin"), (1, k1, "lin"), (2, k2, "lin")], 3, loop=False)


# ---- 三段挥刀连击 ----
STEP_N = dict(thigh_n=-58, shin_n=-88, thigh_f=-118, shin_f=-122, foot_f=-10)


def attack1():
    """一段：举到肩后，斜劈向前。"""
    wind = P(spine=94, chest=97, neck=94, uarm_n=140, farm_n=115, hand_n=120, sword=150,
             uarm_f=-70, farm_f=-40, thigh_n=-75, shin_n=-96, thigh_f=-105, shin_f=-108)
    wind2 = P(spine=96, chest=100, neck=95, uarm_n=150, farm_n=135, hand_n=145, sword=168,
              uarm_f=-60, farm_f=-30, thigh_n=-72, shin_n=-98, thigh_f=-108, shin_f=-110)
    strike = P(spine=80, chest=78, neck=84, head=86, uarm_n=25, farm_n=8, hand_n=0, sword=-12,
               uarm_f=-120, farm_f=-100, **STEP_N)
    follow = P(spine=76, chest=74, neck=82, head=84, uarm_n=-25, farm_n=-42, hand_n=-45, sword=-52,
               uarm_f=-125, farm_f=-105, **STEP_N)
    settle = P(spine=82, chest=84, uarm_n=-70, farm_n=-60, sword=-66, thigh_n=-66, shin_n=-92,
               thigh_f=-110, shin_f=-112)
    keys = [(0, wind, "lin"), (1, wind2, "lin"), (2, strike, "lin"), (3, follow, "lin"),
            (4, follow, "out"), (7, settle, "lin")]
    return sample_keys(keys, 8, loop=False)


def attack2():
    """二段：从身后下方往前上方撩。"""
    low = P(spine=78, chest=76, neck=84, uarm_n=-128, farm_n=-148, hand_n=-155, sword=-165,
            uarm_f=-60, farm_f=-30, thigh_n=-60, shin_n=-105, thigh_f=-112, shin_f=-120)
    low2 = P(spine=80, chest=78, uarm_n=-112, farm_n=-128, hand_n=-135, sword=-150,
             uarm_f=-62, farm_f=-34, thigh_n=-60, shin_n=-104, thigh_f=-112, shin_f=-118)
    strike = P(spine=96, chest=100, neck=96, head=94, uarm_n=45, farm_n=72, hand_n=78, sword=82,
               uarm_f=-130, farm_f=-110, thigh_n=-62, shin_n=-84, thigh_f=-115, shin_f=-112, root=(0.0, 0.02))
    follow = P(spine=98, chest=103, neck=97, head=96, uarm_n=72, farm_n=98, hand_n=105, sword=118,
               uarm_f=-128, farm_f=-112, thigh_n=-64, shin_n=-86, thigh_f=-114, shin_f=-112)
    settle = P(spine=88, chest=90, uarm_n=-60, farm_n=-30, sword=-40, thigh_n=-68, shin_n=-92,
               thigh_f=-108, shin_f=-110)
    keys = [(0, low, "lin"), (1, low2, "lin"), (2, strike, "lin"), (3, follow, "lin"),
            (4, follow, "out"), (7, settle, "lin")]
    return sample_keys(keys, 8, loop=False)


def attack3():
    """三段：高举过头的重劈，踏步前压。"""
    up1 = P(spine=96, chest=99, neck=95, uarm_n=105, farm_n=135, hand_n=140, sword=150,
            uarm_f=40, farm_f=80, thigh_n=-80, shin_n=-96, thigh_f=-100, shin_f=-104)
    up2 = P(spine=100, chest=104, neck=96, head=94, uarm_n=118, farm_n=150, hand_n=160, sword=172,
            uarm_f=60, farm_f=95, thigh_n=-78, shin_n=-100, thigh_f=-102, shin_f=-106)
    up3 = P(spine=102, chest=106, neck=97, head=95, uarm_n=122, farm_n=158, hand_n=168, sword=182,
            uarm_f=66, farm_f=100, thigh_n=-76, shin_n=-102, thigh_f=-104, shin_f=-108)
    chop = P(spine=64, chest=60, neck=72, head=76, uarm_n=-8, farm_n=-38, hand_n=-45, sword=-66,
             uarm_f=-140, farm_f=-120, thigh_n=-40, shin_n=-96, thigh_f=-132, shin_f=-140, foot_f=-20)
    hold = P(spine=63, chest=59, neck=71, head=75, uarm_n=-12, farm_n=-44, hand_n=-50, sword=-70,
             uarm_f=-142, farm_f=-122, thigh_n=-40, shin_n=-97, thigh_f=-133, shin_f=-141, foot_f=-20)
    settle = P(spine=80, chest=82, uarm_n=-80, farm_n=-62, sword=-70, thigh_n=-62, shin_n=-94,
               thigh_f=-112, shin_f=-114)
    keys = [(0, up1, "lin"), (1, up2, "lin"), (2, up3, "lin"), (3, chop, "lin"), (5, hold, "out"),
            (9, settle, "lin")]
    return sample_keys(keys, 10, loop=False)


# ---- 架刀（0 死很弱）----
GUARD = P(spine=95, chest=97, neck=94, head=92, uarm_n=-35, farm_n=52, hand_n=60, sword=122,
          uarm_f=-110, farm_f=-80, thigh_n=-70, shin_n=-102, thigh_f=-110, shin_f=-104)


def parry():
    pre = P(spine=92, chest=94, uarm_n=-60, farm_n=10, hand_n=20, sword=80, thigh_n=-80, shin_n=-98,
            thigh_f=-102, shin_f=-100)
    g2 = dict(GUARD, spine=96, chest=98)
    keys = [(0, pre, "lin"), (1, GUARD, "lin"), (3, g2, "lin"), (5, P(), "lin")]
    return sample_keys(keys, 6, loop=False)


def parry_break():
    """架崩：重劈压过来，刀被磕飞到身后，人往后踉跄（引线散开交给 VFX）。"""
    hit = P(spine=106, chest=112, neck=104, head=108, uarm_n=70, farm_n=120, hand_n=130, sword=165,
            uarm_f=-40, farm_f=0, thigh_n=-62, shin_n=-96, thigh_f=-118, shin_f=-112, root=(-0.06, 0.0))
    reel = P(spine=110, chest=114, neck=106, head=110, uarm_n=95, farm_n=140, hand_n=150, sword=190,
             uarm_f=-20, farm_f=20, thigh_n=-58, shin_n=-94, thigh_f=-125, shin_f=-120, root=(-0.12, 0.0))
    stag = P(spine=86, chest=86, neck=84, head=82, uarm_n=-110, farm_n=-120, sword=-130,
             thigh_n=-66, shin_n=-104, thigh_f=-112, shin_f=-118, root=(-0.14, 0.0))
    keys = [(0, GUARD, "lin"), (1, hit, "lin"), (2, reel, "out"), (4, stag, "smooth"), (7, P(root=(-0.14, 0.0)), "lin")]
    return sample_keys(keys, 8, loop=False)


def hurt():
    hit = P(spine=108, chest=114, neck=108, head=116, uarm_n=-62, farm_n=-40, sword=-28,
            uarm_f=-55, farm_f=-30, thigh_n=-74, shin_n=-92, thigh_f=-104, shin_f=-112, root=(-0.05, 0.0))
    back = P(spine=104, chest=108, neck=104, head=108, uarm_n=-75, farm_n=-50, sword=-40,
             uarm_f=-70, farm_f=-50, thigh_n=-76, shin_n=-98, thigh_f=-104, shin_f=-114, root=(-0.08, 0.0))
    keys = [(0, hit, "lin"), (1, back, "out"), (4, P(root=(-0.08, 0.0)), "lin")]
    return sample_keys(keys, 5, loop=False)


def window():
    """翻窗：蹲在窗台上（离地约 1.82 米），一撑落进巷子，前移约 1 米落地。
    原点 = 窗台上的脚底；最后一帧脚底在 (+1.0, -1.82) 米。"""
    SILL = 1.82
    crouch = P(spine=58, chest=60, neck=70, head=74, thigh_n=-18, shin_n=-150, thigh_f=-24, shin_f=-146,
               uarm_n=-75, farm_n=-95, sword=-80, uarm_f=-60, farm_f=-80, root=(0.0, -0.62))
    push = P(spine=70, chest=74, neck=80, head=82, thigh_n=-62, shin_n=-82, foot_n=-30,
             thigh_f=-40, shin_f=-110, uarm_n=-120, farm_n=-140, hand_n=-150, sword=190,
             uarm_f=0, farm_f=30, root=(0.15, -0.02))
    air1 = P(spine=84, chest=86, thigh_n=-52, shin_n=-120, foot_n=-20, thigh_f=-38, shin_f=-112,
             uarm_n=-138, farm_n=-170, hand_n=-175, sword=175, uarm_f=25, farm_f=60, root=(0.38, -0.12))
    air2 = P(spine=88, chest=90, thigh_n=-72, shin_n=-104, foot_n=-15, thigh_f=-58, shin_f=-98,
             uarm_n=-150, farm_n=165, hand_n=160, sword=150, uarm_f=15, farm_f=45, root=(0.62, -0.70))
    reach = P(spine=86, chest=88, thigh_n=-82, shin_n=-96, foot_n=-10, thigh_f=-68, shin_f=-94,
              uarm_n=-145, farm_n=170, hand_n=165, sword=155, uarm_f=20, farm_f=50, root=(0.85, -1.50))
    land0 = P(spine=68, chest=70, neck=76, head=80, thigh_n=-38, shin_n=-128, thigh_f=-44, shin_f=-124,
              uarm_n=-105, farm_n=-70, sword=-50, uarm_f=-60, farm_f=-30, root=(0.97, -SILL - 0.33))
    land1 = P(spine=78, chest=82, neck=86, thigh_n=-60, shin_n=-112, thigh_f=-66, shin_f=-108,
              uarm_n=-100, farm_n=-66, sword=-62, root=(1.0, -SILL - 0.14))
    stand = P(root=(1.0, -SILL))
    keys = [(0, crouch, "lin"), (2, crouch, "lin"), (3, push, "lin"), (4, air1, "lin"), (5, air2, "lin"),
            (6, reach, "lin"), (7, land0, "lin"), (8, land1, "lin"), (10, stand, "lin")]
    return sample_keys(keys, 11, loop=False)


BIG = (192, 128, 96, 116)       # 帧宽、帧高、脚底原点 x、y（像素）

ANIMS = {
    "idle":        dict(frames=idle, loop=True, ground=True, frame=BIG, events={}),
    "run":         dict(frames=run, loop=True, ground=True, frame=BIG, events={}),
    "jump_up":     dict(frames=jump_up, loop=False, ground=True, frame=BIG, events={}),
    "jump_top":    dict(frames=jump_top, loop=False, ground=True, frame=BIG, events={}),
    "fall":        dict(frames=fall, loop=True, ground=True, frame=BIG, events={}),
    "land":        dict(frames=land, loop=False, ground=True, frame=BIG, events={}),
    "attack1":     dict(frames=attack1, loop=False, ground=True, frame=BIG, events={"hit": [2], "flash": [2]}),
    "attack2":     dict(frames=attack2, loop=False, ground=True, frame=BIG, events={"hit": [2], "flash": [2]}),
    "attack3":     dict(frames=attack3, loop=False, ground=True, frame=BIG, events={"hit": [3], "flash": [3, 4]}),
    "parry":       dict(frames=parry, loop=False, ground=True, frame=BIG, events={"parry": [1, 2, 3], "flash": [1]}),
    "parry_break": dict(frames=parry_break, loop=False, ground=True, frame=BIG, events={"break": [1, 2]}),
    "hurt":        dict(frames=hurt, loop=False, ground=True, frame=BIG, events={"break": [0]}),
    # 翻窗：原点是窗台上的脚底，落地点在原点右 34px、下 62px
    "window":      dict(frames=window, loop=False, ground=False, frame=(192, 192, 64, 110), events={},
                        end_offset_m=(1.0, -1.82)),
}
