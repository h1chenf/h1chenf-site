"""《烛城》新手村的村民（低模，给 village.py 用）

原则（docs/08 §2.1、§4.1 + NPC 设计表 v2）：
  · 活人有肤色的脸和手、两三种低饱和布色（淡靛蓝 / 麻 / 蓑草），整体比纯黑无面的主角亮 3 阶以上；
  · 每人一个压黑也认得出的剪影记号（一米长的壶嘴、扁担挑的三只灯、比人高的名册架、背上一排刀柄……）；
  · 60 像素高的尺度：头约 7 像素，脸只留朝前的两三列肤色，不画五官。
person() 搭一个带关节的人，返回关键点；后面每个角色函数在关键点上挂道具。
"""
import math

from mathutils import Vector

import kit

kit.MATS.update({
    "skin":        dict(base=(0.360, 0.240, 0.165), rough=0.7),
    "indigo_pale": dict(base=(0.105, 0.150, 0.250), rough=0.8),    # 洗旧的淡靛蓝
    "hemp_pale":   dict(base=(0.300, 0.265, 0.200), rough=0.85),   # 本色麻布
    "white_cloth": dict(base=(0.400, 0.390, 0.360), rough=0.8),    # 孝带、包头、胡子
})

HANG = (0.03, -0.27, 0.08, -0.52)      # 手臂自然下垂：肘、手相对肩的位置（朝向, 高），单位 = 身高/1.65


def person(B, rng, x, y, z, h=1.65, face=1, pose="stand", top="indigo_pale", bottom="indigo", skirt=False,
           build=1.0, lean=0.0, arm_near=None, arm_far=None, sleeves=True, hair="npc_dark"):
    """pose: stand / sit / bend。face = 朝向（1 右，-1 左）。lean = 上身前倾（弧度）。"""
    s, f = h / 1.65, face

    def P(dx, dz, dy=0.0):
        return Vector((x + f * dx * s, y + dy * s, z + dz * s))

    if pose == "sit":
        hip = P(0, 0.47)
        for dy in (-0.09, 0.09):
            knee, foot = P(0.40, 0.50, dy), P(0.42, 0.05, dy)
            B.cyl(bottom, hip + Vector((0, dy * s, 0)), knee, 0.09 * s, seg=6)
            B.cyl(bottom, knee, foot, 0.075 * s, seg=6, r2=0.055 * s)
            B.box("npc_dark", (0.2 * s, 0.09 * s, 0.07 * s), foot + Vector((f * 0.05 * s, 0, -0.01)))
        if skirt:
            B.cyl(bottom, P(0.42, 0.12), P(0.2, 0.5), 0.2 * s, seg=7, r2=0.17 * s)
    else:
        off = -0.14 if pose == "bend" else 0.0
        hip = P(off, 0.86)
        for dy, dx in ((-0.09, 0.11), (0.09, -0.09)):
            foot = P(off + dx, 0.05, dy)
            B.cyl(bottom, hip + Vector((0, dy * s, 0)), foot, 0.095 * s, seg=6, r2=0.06 * s)
            B.box("npc_dark", (0.2 * s, 0.09 * s, 0.07 * s), foot + Vector((f * 0.04 * s, 0, -0.01)))
        if skirt:
            B.cyl(bottom, P(off, 0.12), hip + Vector((0, 0, 0.06 * s)), 0.29 * s * build, seg=8, r2=0.17 * s * build)
    d = Vector((f * math.sin(lean), 0, math.cos(lean)))
    sh = hip + d * 0.52 * s
    B.cyl(top, hip - d * 0.05 * s, sh, 0.17 * s * build, seg=8, r2=0.2 * s * build, tint=1 + kit.jit(rng, 0.06))
    B.cyl(top, sh, sh + d * 0.06 * s, 0.2 * s * build, seg=8, r2=0.07 * s)            # 肩
    head = sh + d * 0.21 * s + Vector((f * 0.025 * s, 0, 0))
    B.blob("skin", head, 0.11 * s, rng, squash=(1, 1, 1.12), rough=0.03)
    if hair:
        B.blob(hair, head + Vector((-f * 0.04 * s, 0, 0.04 * s)), 0.118 * s, rng, squash=(1, 1.05, 1.05), rough=0.03)
    hands = []
    for dy, spec in ((-0.21 * build, arm_near), (0.21 * build, arm_far)):
        ex, ez, hx, hz = spec or HANG
        a = sh + Vector((0, dy * s, -0.02 * s))
        e = a + Vector((f * ex * s, 0, ez * s))
        hd = a + Vector((f * hx * s, 0, hz * s))
        B.cyl(top, a, e, 0.065 * s, seg=6)
        B.cyl(top if sleeves else "skin", e, hd, 0.058 * s, seg=6, r2=0.045 * s)
        B.blob("skin", hd, 0.05 * s, rng, squash=(1, 1, 1), rough=0.03)
        hands.append(hd)
    return dict(head=head, sh=sh, hip=hip, hands=hands, d=d, s=s, f=f,
                back=sh + Vector((-f * 0.2 * s * build, 0, -0.18 * s)))


def douli(B, p, r=0.36):
    s = p["s"]
    B.cyl("straw", p["head"] + Vector((0, 0, 0.05 * s)), p["head"] + Vector((0, 0, 0.25 * s)), r * s, seg=10, r2=0.03 * s, tint=1.25)


def wrap(B, p, mat="white_cloth", hgt=0.13):
    s = p["s"]
    B.cyl(mat, p["head"] + Vector((-p["f"] * 0.02 * s, 0, 0.03 * s)), p["head"] + Vector((-p["f"] * 0.03 * s, 0, (0.03 + hgt) * s)),
          0.128 * s, seg=8, r2=0.115 * s)


def bun(B, p, rng):
    s = p["s"]
    B.blob("npc_dark", p["head"] + Vector((-p["f"] * 0.1 * s, 0, 0.1 * s)), 0.065 * s, rng, squash=(1, 1, 1), rough=0.03)


def beard(B, p, L=0.2):
    s = p["s"]
    B.box("white_cloth", (0.06 * s, 0.07 * s, L * s), p["head"] + Vector((p["f"] * 0.085 * s, 0, -(0.06 + L / 2) * s)))


def cape(B, p, rng):
    """蓑衣：两层草披。"""
    s, d = p["s"], p["d"]
    B.cyl("straw", p["hip"] + Vector((0, 0, -0.05 * s)), p["sh"] - d * 0.12 * s, 0.33 * s, seg=9, r2=0.26 * s, tint=0.8)
    B.cyl("straw", p["sh"] - d * 0.3 * s, p["sh"] + d * 0.09 * s, 0.31 * s, seg=9, r2=0.1 * s, tint=1.1)


def stool(B, x, y, z, hgt=0.42, w=0.34):
    B.box("wood_old", (w, 0.3, 0.05), (x, y, z + hgt))
    for dx in (-w / 2 + 0.04, w / 2 - 0.04):
        B.box("wood_old", (0.05, 0.26, hgt), (x + dx, y, z + hgt / 2))


# ---------------------------------------------------------------- 各人

def tea_woman(B, rng, x, y, z, face=-1):
    """茶嫂：圆、白包头、麻布围裙，举着一把一米长嘴的铜壶续水。"""
    p = person(B, rng, x, y, z, h=1.58, face=face, top="indigo_pale", bottom="indigo", skirt=True, build=1.3,
               arm_near=(0.2, -0.1, 0.36, 0.06), arm_far=(0.18, -0.2, 0.3, -0.12))
    wrap(B, p, "white_cloth", 0.15)
    s, f = p["s"], face
    B.box("hemp_pale", (0.05, 0.36 * s, 0.62 * s), p["hip"] + Vector((f * 0.24 * s, 0, -0.2 * s)))          # 围裙
    B.box("hemp_pale", (0.3 * s, 0.38 * s, 0.05), p["hip"] + Vector((f * 0.08 * s, 0, 0.1 * s)))
    pot = p["hands"][0] + Vector((f * 0.1, 0, 0.12))
    B.blob("brass", pot, 0.17, rng, squash=(1, 1, 0.85), rough=0.03)
    B.beam("brass", pot + Vector((f * 0.12, 0, 0.02)), pot + Vector((f * 1.05, 0, -0.36)), 0.035)            # 长壶嘴
    B.beam("brass", pot + Vector((-f * 0.1, 0, 0.16)), pot + Vector((f * 0.1, 0, 0.16)), 0.03)
    return p


def traveller(B, rng, x, y, z, face=1):
    """歇脚的过路人：斗笠蓑衣，坐着端一只碗，背篓放在脚边。"""
    p = person(B, rng, x, y, z, h=1.66, face=face, pose="sit", top="hemp_pale", bottom="indigo", lean=0.15,
               arm_near=(0.16, -0.2, 0.36, -0.14))
    cape(B, p, rng)
    douli(B, p)
    B.box("white_cloth", (0.12, 0.12, 0.06), p["hands"][0] + Vector((face * 0.06, 0, 0.04)))
    return p


def granny(B, rng, x, y, z, face=1):
    """送行的老太太：靛蓝包头、麻布对襟、驼背，坐着拄一根拐。"""
    p = person(B, rng, x, y, z, h=1.5, face=face, pose="sit", top="hemp_pale", bottom="indigo", skirt=True, lean=0.3,
               arm_near=(0.2, -0.16, 0.42, -0.2))
    wrap(B, p, "indigo", 0.16)
    B.beam("wood_old", p["hands"][0] + Vector((0, 0, 0.12)), Vector((p["hands"][0].x + face * 0.12, y - 0.1, z + 0.02)), 0.035)
    return p


def mourner(B, rng, x, y, z, face=1):
    """送行的男人：一身没染的麻衣（披麻）、脑后一条垂到腰的白孝带、臂上一圈白、背着包袱、提一盏没点的白灯笼。"""
    p = person(B, rng, x, y, z, h=1.74, face=face, top="white_cloth", bottom="hemp_pale", skirt=True,
               arm_near=(0.14, -0.24, 0.36, -0.3))
    s = p["s"]
    bun(B, p, rng)
    B.box("white_cloth", (0.05, 0.07, 0.6 * s), p["head"] + Vector((-face * 0.15 * s, 0, -0.22 * s)), rot=(0, face * 0.12, 0))
    B.cyl("white_cloth", p["sh"] + Vector((0, -0.21 * s, -0.1 * s)), p["sh"] + Vector((face * 0.02, -0.21 * s, -0.2 * s)), 0.075 * s, seg=6)
    B.blob("indigo", p["back"] + Vector((-face * 0.08, 0, 0.05)), 0.21 * s, rng, squash=(0.8, 1, 1.1), rough=0.08)
    B.beam("hemp_pale", p["back"] + Vector((0, -0.1, 0.2)), p["sh"] + Vector((face * 0.15, -0.1, -0.2)), 0.03)
    kit.lantern(B, p["hands"][0].x + face * 0.04, y - 0.25, p["hands"][0].z + 0.02, rng, r=0.14, h=0.32)
    return p


def child(B, rng, x, y, z, face=1):
    """孩子：踩在凳上抬手指塔，背上挂着大人的斗笠，头顶两个小髻。"""
    p = person(B, rng, x, y, z, h=1.08, face=face, top="hemp_pale", bottom="indigo_pale", build=0.95,
               arm_near=(0.2, 0.1, 0.42, 0.3), sleeves=False)
    s = p["s"]
    for dy in (-0.06, 0.06):
        B.blob("npc_dark", p["head"] + Vector((-face * 0.02, dy, 0.13 * s)), 0.05 * s, rng, squash=(1, 1, 1), rough=0.03)
    B.cyl("straw", p["back"] + Vector((-face * 0.02, 0, 0.1 * s)), p["back"] + Vector((-face * 0.1, 0, 0.12 * s)), 0.33, seg=10, r2=0.05, tint=1.2)
    return p


def clerk(B, rng, x, y, z, face=1):
    """记事先生：佝着背坐在矮桌后提笔，白胡子、方巾；背后一架比人还高的名册，架上挂着名签。"""
    stool(B, x, y, z)
    p = person(B, rng, x, y, z, h=1.6, face=face, pose="sit", top="hemp_pale", bottom="hemp_pale", skirt=True, lean=0.36,
               arm_near=(0.2, -0.16, 0.44, -0.1), arm_far=(0.16, -0.22, 0.34, -0.26))
    s = p["s"]
    B.box("npc_dark", (0.2 * s, 0.2 * s, 0.13 * s), p["head"] + Vector((-face * 0.03, 0, 0.13 * s)))        # 方巾
    beard(B, p, 0.24)
    B.beam("wood_old", p["hands"][0] + Vector((0, 0, 0.16)), p["hands"][0] + Vector((face * 0.05, 0, -0.12)), 0.02)   # 笔
    bx = x - face * 0.42
    for dy in (-0.17, 0.17):                         # 名册架
        B.beam("wood_old", (bx, y + dy, z + 0.2), (bx - face * 0.08, y + dy, z + 2.05), 0.045)
    for k in range(4):
        zz = z + 0.55 + 0.38 * k
        B.box("wood_old", (0.26, 0.4, 0.03), (bx - face * 0.03, y, zz))
        B.box("white_cloth", (0.2, 0.32, 0.2), (bx - face * 0.03, y, zz + 0.12), tint=0.75 + 0.1 * (k % 2))
    for k in range(4):
        B.box("white_cloth", (0.05, 0.01, 0.2 + 0.07 * (k % 2)), (bx - face * (0.2 + 0.0), y - 0.2 + 0.13 * k, z + 1.9), tint=0.9)
    return p


def grinder(B, rng, x, y, z, face=1):
    """磨刀匠：宽桶身，弓在砂轮上，光着小臂，皮围裙，背后露出一排刀柄，腰上挂一把小木刀。"""
    p = person(B, rng, x, y, z, h=1.72, face=face, pose="bend", top="hemp_pale", bottom="indigo", build=1.4, lean=0.62,
               arm_near=(0.2, -0.34, 0.5, -0.42), arm_far=(0.22, -0.3, 0.5, -0.36), sleeves=False)
    s = p["s"]
    wrap(B, p, "indigo", 0.1)
    B.box("leather", (0.06, 0.42 * s, 0.75 * s), p["hip"] + Vector((face * 0.2 * s, 0, -0.18 * s)), tint=1.5)
    for k in range(4):                               # 背上一排刀柄
        a = p["hip"] + p["d"] * (0.12 + 0.11 * k) * s + Vector((-face * 0.2 * s, 0, 0.05))
        B.beam("wood_old", a, a + Vector((-face * 0.3, 0, 0.3)), 0.04, tint=1.5)
    B.box("hemp_pale", (0.06, 0.04, 0.3), p["hip"] + Vector((-face * 0.05, -0.26 * s, -0.22)), rot=(0, 0.3, 0))    # 小木刀
    B.beam("steel", p["hands"][0] + Vector((-face * 0.05, 0, 0.02)), p["hands"][0] + Vector((face * 0.55, 0, -0.06)), 0.05, 0.015)   # 手里那把在磨的
    return p


def porter(B, rng, x, y, z, face=1):
    """背背篓上坡的村民：斗笠、淡靛蓝短褂，篓里冒出一捆竹篾。"""
    p = person(B, rng, x, y, z, h=1.64, face=face, top="indigo_pale", bottom="indigo", lean=0.22,
               arm_near=(0.1, -0.2, 0.16, -0.02))
    douli(B, p)
    b = p["back"] + Vector((-face * 0.14, 0, -0.1))
    B.cyl("straw", b + Vector((0, 0, -0.3)), b + Vector((0, 0, 0.28)), 0.17, seg=8, r2=0.24, tint=1.1)
    for k in range(4):
        B.beam("straw", b + Vector((kit.jit(rng, 0.08), 0, 0.2)), b + Vector((-face * 0.15 + kit.jit(rng, 0.2), 0, 0.85)), 0.025, tint=1.4)
    return p


def lantern_maker(B, rng, x, y, z, lights, face=-1):
    """灯笼匠：高瘦，肩上一根扁担挑着三只灯（一只点着、一只白的、一只还是骨架），腋下夹一卷路图。"""
    p = person(B, rng, x, y, z, h=1.82, face=face, top="indigo_pale", bottom="hemp_pale", build=0.82,
               arm_near=(0.16, -0.06, 0.3, 0.1), arm_far=(-0.02, -0.26, 0.12, -0.36))
    s = p["s"]
    bun(B, p, rng)
    a = p["sh"] + Vector((0.95, -0.1, 0.02))
    b = p["sh"] + Vector((-0.95, -0.1, 0.1))
    B.beam("wood_old", a, b, 0.045, tint=1.4)                                                    # 扁担
    kit.lantern(B, a.x - 0.08, a.y, a.z, rng, lit=True, r=0.17, h=0.36)
    kit.lantern(B, b.x + 0.08, b.y, b.z, rng, lit=False, r=0.16, h=0.34)
    fx, fz = b.x + 0.5, b.z - 0.28                                                               # 骨架灯
    B.beam("straw", (fx, a.y, b.z + 0.03), (fx, a.y, fz + 0.2), 0.012)
    for k in range(6):
        th = math.pi * k / 6
        for sg in (-1, 1):
            m = Vector((fx + sg * 0.15 * math.cos(th), a.y + 0.15 * math.sin(th), fz))
            B.beam("straw", (fx, a.y, fz + 0.2), m, 0.014, tint=1.5)
            B.beam("straw", (fx, a.y, fz - 0.2), m, 0.014, tint=1.5)
    B.cyl("white_cloth", p["hands"][1] + Vector((-0.2, 0, 0.12)), p["hands"][1] + Vector((0.3, 0, 0.2)), 0.05, seg=6, tint=0.85)   # 路图
    lights.append(("dim", a.x - 0.08, a.y - 0.3, a.z - 0.5))
    return p


def chest_keeper(B, rng, x, y, z, face=1):
    """守箱老人：斗笠蓑衣，坐在自家没拆的箱笼上抽一杆旱烟，白胡子垂到胸口。"""
    p = person(B, rng, x, y, z, h=1.6, face=face, pose="sit", top="hemp_pale", bottom="indigo", lean=0.22,
               arm_near=(0.18, -0.12, 0.34, 0.1))
    cape(B, p, rng)
    douli(B, p, 0.38)
    beard(B, p, 0.26)
    h0 = p["hands"][0]
    B.beam("wood_old", p["head"] + Vector((face * 0.11, 0, -0.03)), h0 + Vector((face * 0.34, 0, -0.1)), 0.022, tint=1.6)   # 旱烟杆
    B.box("brass", (0.06, 0.06, 0.07), h0 + Vector((face * 0.36, 0, -0.08)))
    return p
