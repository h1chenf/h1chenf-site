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
# ---- 攻击（12-16 按动作游戏的标准重排）----
# 每一招四段：预备一拍（蓄，重心往后坐）→ 送胯一拍（脚先落地、胯和肩先走，刀还留在后面）
# → 打击一拍（刀一拍之内甩过去，这一拍出刀光）→ 过冲一拍（刀和身子冲过头）→ 回弹一拍 → 收招。
# 预备短（放到游戏里约 0.12 秒），收招长但可以被下一段、影穿打断。root 的 x 是这一拍身子往前送了多少米：
# 游戏里收招时主角真的往前挪这么多（后脚跟上来），不是踏出去又缩回来。
def attack1():
    """一段·劈：刀从肩后斜劈到身前，前脚踏出半步。第 2 帧打击。"""
    coil = P(spine=97, chest=104, neck=94, head=88, uarm_n=122, farm_n=172, hand_n=186, sword=214,
             uarm_f=-44, farm_f=6, thigh_n=-82, shin_n=-104, thigh_f=-100, shin_f=-122,
             root=(-0.07, 0.0), drag=-10)
    snap = P(spine=85, chest=84, neck=88, head=86, uarm_n=74, farm_n=116, hand_n=146, sword=178,
             uarm_f=-96, farm_f=-58, thigh_n=-56, shin_n=-86, foot_n=14, thigh_f=-116, shin_f=-126, foot_f=-14,
             root=(0.10, 0.0), drag=16)
    strike = P(spine=70, chest=63, neck=76, head=82, uarm_n=-4, farm_n=-10, hand_n=-16, sword=-24,
               uarm_f=-152, farm_f=-128, thigh_n=-46, shin_n=-97, thigh_f=-130, shin_f=-136, foot_f=-26,
               root=(0.25, 0.0), drag=32)
    over = P(spine=64, chest=56, neck=72, head=79, uarm_n=-46, farm_n=-44, hand_n=-46, sword=-46,
             uarm_f=-160, farm_f=-140, thigh_n=-42, shin_n=-101, thigh_f=-132, shin_f=-140, foot_f=-30,
             root=(0.29, 0.0), drag=-10)
    rebound = P(spine=69, chest=63, neck=75, head=81, uarm_n=-48, farm_n=-42, hand_n=-38, sword=-34,
                uarm_f=-152, farm_f=-132, thigh_n=-46, shin_n=-99, thigh_f=-129, shin_f=-136, foot_f=-24,
                root=(0.27, 0.0), drag=-16)
    back1 = P(spine=77, chest=75, uarm_n=-72, farm_n=-50, hand_n=-46, sword=-40,
              thigh_n=-58, shin_n=-98, thigh_f=-120, shin_f=-126, root=(0.19, 0.0), drag=2)
    back2 = P(spine=84, chest=85, uarm_n=-92, farm_n=-60, hand_n=-52, sword=-44,
              thigh_n=-72, shin_n=-98, thigh_f=-108, shin_f=-112, root=(0.08, 0.0), drag=6)
    keys = [(0, coil, "lin"), (1, snap, "lin"), (2, strike, "lin"), (3, over, "lin"),
            (4, rebound, "lin"), (5, back1, "lin"), (6, back2, "lin"), (7, P(), "lin")]
    return sample_keys(keys, 8, loop=False)


def attack2():
    """二段·撩：刀先甩到身后下方，再从下往前上方撩起来，人跟着长起来。第 2 帧打击。"""
    low = P(spine=72, chest=65, neck=79, head=84, uarm_n=-140, farm_n=-132, hand_n=-148, sword=-164,
            uarm_f=-36, farm_f=20, thigh_n=-50, shin_n=-108, thigh_f=-122, shin_f=-130, foot_f=-18,
            root=(0.06, 0.0), drag=-16)
    snap = P(spine=80, chest=79, neck=84, head=86, uarm_n=-118, farm_n=-106, hand_n=-126, sword=-150,
             uarm_f=-70, farm_f=-30, thigh_n=-54, shin_n=-98, thigh_f=-120, shin_f=-124, foot_f=-22,
             root=(0.15, 0.0), drag=10)
    strike = P(spine=94, chest=101, neck=96, head=96, uarm_n=28, farm_n=44, hand_n=52, sword=62,
               uarm_f=-140, farm_f=-112, thigh_n=-60, shin_n=-86, thigh_f=-116, shin_f=-118, foot_f=-12,
               root=(0.23, 0.0), drag=22, flare=8)
    over = P(spine=99, chest=108, neck=99, head=101, uarm_n=68, farm_n=98, hand_n=110, sword=126,
             uarm_f=-134, farm_f=-108, thigh_n=-66, shin_n=-84, foot_n=-8, thigh_f=-114, shin_f=-116, foot_f=-30,
             root=(0.26, 0.02), drag=-6, flare=16)
    rebound = P(spine=96, chest=103, neck=97, head=98, uarm_n=62, farm_n=90, hand_n=100, sword=114,
                uarm_f=-130, farm_f=-106, thigh_n=-66, shin_n=-88, thigh_f=-112, shin_f=-114,
                root=(0.24, 0.0), drag=-12, flare=6)
    back1 = P(spine=92, chest=95, uarm_n=10, farm_n=30, hand_n=40, sword=52,
              thigh_n=-70, shin_n=-92, thigh_f=-110, shin_f=-114, root=(0.18, 0.0))
    back2 = P(spine=89, chest=91, uarm_n=-66, farm_n=-28, hand_n=-18, sword=-8,
              thigh_n=-76, shin_n=-96, thigh_f=-104, shin_f=-110, root=(0.08, 0.0))
    keys = [(0, low, "lin"), (1, snap, "lin"), (2, strike, "lin"), (3, over, "lin"),
            (4, rebound, "lin"), (5, back1, "lin"), (6, back2, "lin"), (7, P(), "lin")]
    return sample_keys(keys, 8, loop=False)


def attack3():
    """三段·力劈：双手举刀过头，垫一步整个人压下去劈到底，劈完压住两拍。第 3 帧打击。"""
    up1 = P(spine=94, chest=99, neck=94, head=92, uarm_n=96, farm_n=140, hand_n=150, sword=164,
            uarm_f=70, farm_f=122, thigh_n=-82, shin_n=-96, thigh_f=-102, shin_f=-110,
            root=(-0.02, 0.0), flare=4)
    up2 = P(spine=101, chest=109, neck=96, head=92, uarm_n=110, farm_n=164, hand_n=180, sword=204,
            uarm_f=84, farm_f=142, thigh_n=-78, shin_n=-102, foot_n=-14, thigh_f=-104, shin_f=-116,
            root=(-0.07, 0.04), flare=8, drag=-10)
    hop = P(spine=96, chest=102, neck=94, head=90, uarm_n=104, farm_n=150, hand_n=168, sword=196,
            uarm_f=78, farm_f=132, thigh_n=-52, shin_n=-104, foot_n=-10, thigh_f=-112, shin_f=-130, foot_f=-40,
            root=(0.12, 0.07), flare=12, drag=14)
    chop = P(spine=58, chest=50, neck=66, head=76, uarm_n=-34, farm_n=-30, hand_n=-30, sword=-33,
             uarm_f=-30, farm_f=-22, thigh_n=-34, shin_n=-100, thigh_f=-138, shin_f=-146, foot_f=-34,
             root=(0.38, 0.0), drag=38)
    over = P(spine=52, chest=43, neck=61, head=72, uarm_n=-50, farm_n=-42, hand_n=-36, sword=-30,
             uarm_f=-44, farm_f=-30, thigh_n=-30, shin_n=-104, thigh_f=-140, shin_f=-150, foot_f=-38,
             root=(0.41, 0.0), drag=-18)
    hold = P(spine=56, chest=48, neck=64, head=74, uarm_n=-46, farm_n=-38, hand_n=-32, sword=-28,
             uarm_f=-52, farm_f=-36, thigh_n=-33, shin_n=-102, thigh_f=-138, shin_f=-147, foot_f=-34,
             root=(0.40, 0.0), drag=-12)
    back = P(spine=76, chest=76, uarm_n=-82, farm_n=-54, hand_n=-48, sword=-40,
             thigh_n=-58, shin_n=-100, thigh_f=-118, shin_f=-122, root=(0.26, 0.0), drag=8)
    back2 = P(spine=85, chest=86, thigh_n=-72, shin_n=-98, thigh_f=-106, shin_f=-110, root=(0.10, 0.0))
    keys = [(0, up1, "lin"), (1, up2, "lin"), (2, hop, "lin"), (3, chop, "lin"), (4, over, "lin"),
            (5, hold, "lin"), (6, hold, "lin"), (7, back, "lin"), (8, back2, "lin"), (9, P(), "lin")]
    return sample_keys(keys, 10, loop=False)


def thrust():
    """扎（突刺）：刀收在腰侧放平，整个人弓步送出去，手臂和刀成一条线。第 1 帧打击。
    用在：影穿（蹬地突进）后接 J、连段里停半拍再按 J、架住之后的反击。"""
    chamber = P(spine=93, chest=98, neck=93, head=88, uarm_n=-152, farm_n=-18, hand_n=0, sword=3,
                uarm_f=-48, farm_f=4, thigh_n=-78, shin_n=-102, thigh_f=-102, shin_f=-120,
                root=(-0.07, 0.0), drag=-10)
    hit = P(spine=62, chest=55, neck=72, head=84, uarm_n=-8, farm_n=-2, hand_n=0, sword=0,
            uarm_f=-168, farm_f=-176, thigh_n=-38, shin_n=-98, thigh_f=-140, shin_f=-146, foot_f=-40,
            root=(0.36, 0.0), drag=36)
    over = P(spine=57, chest=50, neck=69, head=82, uarm_n=-4, farm_n=0, hand_n=1, sword=1,
             uarm_f=-172, farm_f=-180, thigh_n=-33, shin_n=-101, thigh_f=-142, shin_f=-150, foot_f=-46,
             root=(0.41, 0.0), drag=-12)
    hold = P(spine=60, chest=54, neck=71, head=83, uarm_n=-8, farm_n=-3, hand_n=0, sword=0,
             uarm_f=-164, farm_f=-170, thigh_n=-36, shin_n=-100, thigh_f=-140, shin_f=-147, foot_f=-40,
             root=(0.40, 0.0), drag=-14)
    back1 = P(spine=74, chest=72, uarm_n=-72, farm_n=-22, hand_n=-10, sword=-8,
              uarm_f=-120, farm_f=-90, thigh_n=-56, shin_n=-100, thigh_f=-122, shin_f=-128,
              root=(0.27, 0.0), drag=4)
    back2 = P(spine=84, chest=85, uarm_n=-94, farm_n=-50, hand_n=-40, sword=-32,
              thigh_n=-72, shin_n=-98, thigh_f=-106, shin_f=-112, root=(0.11, 0.0))
    keys = [(0, chamber, "lin"), (1, hit, "lin"), (2, over, "lin"), (3, hold, "lin"),
            (4, back1, "lin"), (5, back2, "lin"), (6, P(), "lin")]
    return sample_keys(keys, 7, loop=False)


def dash():
    """影穿的身体动作：蹬地突进。不是残影，是后腿一蹬把整个人射出去：
    0 蓄（重心压到后腿，上身前压）→ 1 蹬（后腿髋、膝、踝全伸直，前膝顶出去，身子压到 40 度）
    → 2 滑（前腿伸出去找地）→ 3 刹（前脚落地屈膝吃住冲力，后腿拖在后面，下摆往前甩）→ 4、5 起身。
    位移由游戏给（约 66px），这里 root 不动。"""
    load = P(spine=62, chest=56, neck=70, head=80, uarm_n=-128, farm_n=-150, hand_n=-166, sword=186,
             uarm_f=-42, farm_f=28, thigh_n=-50, shin_n=-112, thigh_f=-98, shin_f=-140, foot_f=-34,
             drag=-10)
    drive = P(spine=44, chest=38, neck=56, head=72, uarm_n=-150, farm_n=-166, hand_n=-176, sword=182,
              uarm_f=-18, farm_f=-8, thigh_n=-22, shin_n=-104, foot_n=-10,
              thigh_f=-146, shin_f=-150, foot_f=-72, drag=42)
    glide = P(spine=47, chest=41, neck=58, head=74, uarm_n=-152, farm_n=-168, hand_n=-178, sword=180,
              uarm_f=-24, farm_f=-14, thigh_n=-28, shin_n=-62, foot_n=22,
              thigh_f=-150, shin_f=-128, foot_f=-62, root=(0.0, 0.03), drag=46)
    brake = P(spine=60, chest=55, neck=68, head=80, uarm_n=-116, farm_n=-136, hand_n=-152, sword=198,
              uarm_f=-62, farm_f=-34, thigh_n=-30, shin_n=-100, thigh_f=-138, shin_f=-162, foot_f=-82,
              drag=-22, flare=10)
    rise = P(spine=76, chest=76, neck=84, head=86, uarm_n=-110, farm_n=-98, hand_n=-92, sword=252,
             uarm_f=-78, farm_f=-52, thigh_n=-62, shin_n=-100, thigh_f=-114, shin_f=-126, foot_f=-20,
             drag=-8)
    ready = P(spine=85, chest=86, uarm_n=-103, farm_n=-70, hand_n=-62, sword=306,
              thigh_n=-76, shin_n=-98, thigh_f=-103, shin_f=-108)
    keys = [(0, load, "lin"), (1, drive, "lin"), (2, glide, "lin"), (3, brake, "lin"),
            (4, rise, "lin"), (5, ready, "lin")]
    return sample_keys(keys, 6, loop=False)


def air_slash():
    """空中斩：滞空时刀从肩后劈到身前下方，腿一前一后剪开。第 2 帧打击，劈完保持到落地。"""
    w1 = P(spine=96, chest=102, neck=94, head=90, uarm_n=110, farm_n=160, hand_n=176, sword=200,
           uarm_f=-40, farm_f=10, thigh_n=-58, shin_n=-124, foot_n=-28, thigh_f=-40, shin_f=-112, foot_f=-20,
           flare=8)
    w2 = P(spine=100, chest=107, neck=95, head=90, uarm_n=118, farm_n=170, hand_n=188, sword=216,
           uarm_f=-34, farm_f=18, thigh_n=-54, shin_n=-128, foot_n=-30, thigh_f=-36, shin_f=-114, foot_f=-20,
           flare=4, drag=-8)
    hit = P(spine=72, chest=64, neck=76, head=80, uarm_n=-20, farm_n=-30, hand_n=-40, sword=-50,
            uarm_f=-150, farm_f=-120, thigh_n=-104, shin_n=-134, foot_n=-50, thigh_f=-48, shin_f=-94, foot_f=-10,
            flare=22, drag=22)
    over = P(spine=68, chest=59, neck=73, head=78, uarm_n=-54, farm_n=-62, hand_n=-72, sword=-80,
             uarm_f=-156, farm_f=-128, thigh_n=-108, shin_n=-138, foot_n=-52, thigh_f=-52, shin_f=-92, foot_f=-8,
             flare=28, drag=-6)
    hold = P(spine=72, chest=65, neck=76, head=80, uarm_n=-58, farm_n=-62, hand_n=-68, sword=-74,
             uarm_f=-140, farm_f=-110, thigh_n=-96, shin_n=-124, foot_n=-40, thigh_f=-60, shin_f=-96, foot_f=-12,
             flare=34)
    fall_ = P(spine=82, chest=80, neck=86, head=84, uarm_n=-78, farm_n=-64, hand_n=-64, sword=-66,
              uarm_f=-70, farm_f=-20, thigh_n=-80, shin_n=-104, foot_n=-24, thigh_f=-62, shin_f=-98, foot_f=-16,
              flare=38)
    keys = [(0, w1, "lin"), (1, w2, "lin"), (2, hit, "lin"), (3, over, "lin"), (4, hold, "lin"), (5, fall_, "lin")]
    return sample_keys(keys, 6, loop=False)


def plunge():
    """坠刺：空中按 下 + J，刀尖朝下双手握住直坠（0、1 两帧下落时循环），落地一拍扎进地面，再起身。"""
    d0 = P(spine=58, chest=50, neck=62, head=66, uarm_n=-66, farm_n=-40, hand_n=-70, sword=-76,
           uarm_f=-60, farm_f=-30, thigh_n=-112, shin_n=-152, foot_n=-70, thigh_f=-92, shin_f=-162, foot_f=-80,
           flare=30, drag=-20)
    d1 = P(spine=57, chest=49, neck=62, head=66, uarm_n=-68, farm_n=-42, hand_n=-70, sword=-74,
           uarm_f=-62, farm_f=-32, thigh_n=-115, shin_n=-156, foot_n=-70, thigh_f=-95, shin_f=-166, foot_f=-80,
           flare=42, drag=-26)
    hit = P(spine=64, chest=56, neck=68, head=70, uarm_n=-72, farm_n=-52, hand_n=-78, sword=-82,
            uarm_f=-66, farm_f=-44, thigh_n=-26, shin_n=-112, thigh_f=-112, shin_f=-172, foot_f=-84,
            drag=-22, flare=34)
    up = P(spine=76, chest=74, neck=82, head=84, uarm_n=-90, farm_n=-62, hand_n=-60, sword=-56,
           uarm_f=-80, farm_f=-56, thigh_n=-56, shin_n=-104, thigh_f=-112, shin_f=-132, foot_f=-30,
           drag=-6, flare=10)
    keys = [(0, d0, "lin"), (1, d1, "lin"), (2, hit, "lin"), (3, up, "lin")]
    return sample_keys(keys, 4, loop=False)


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
    "thrust":      dict(frames=thrust, loop=False, ground=True, frame=BIG, events={"hit": [1], "flash": [1]}),
    "dash":        dict(frames=dash, loop=False, ground=True, frame=BIG, events={}),
    "air_slash":   dict(frames=air_slash, loop=False, ground=True, frame=BIG, events={"hit": [2], "slash": [2]}),
    "plunge":      dict(frames=plunge, loop=False, ground=True, frame=BIG, events={"hit": [2]}),
    "parry":       dict(frames=parry, loop=False, ground=True, frame=BIG, events={"parry": [1, 2, 3], "flash": [1]}),
    "parry_break": dict(frames=parry_break, loop=False, ground=True, frame=BIG, events={"break": [1, 2]}),
    "hurt":        dict(frames=hurt, loop=False, ground=True, frame=BIG, events={"break": [0]}),
    # 翻窗：原点是窗台上的脚底，落地点在原点右 34px、下 62px
    "window":      dict(frames=window, loop=False, ground=True, frame=(192, 192, 64, 110), events={},
                        end_offset_m=(1.0, -1.82)),
}
