"""《烛城》据点 · 坡地村落的 3D 场景（给 strips.py village 用）

照「据点方向 B · 坡地村落 Fable 版」的布局和设计建模，构件、材质沿用 kit.py：
  三级坡地（低街 0 / 中街 +1.35 / 上街 +2.35 米）、两段石阶、山涧上的风雨廊桥；
  ③茶摊 ⑨晒坪蓝靛布和老黄葛树 ②送行亭 ④廊桥名签和记事先生 ⑤磨刀铺 ⑥灯笼铺 ⑦守箱老人和寨门；
  每家一块不识字也看得懂的幌子；NPC 是低模小人（淡靛蓝 / 麻色，和纯黑主角拉开）。
坐标：X 向右（0 = 原图第 280 列，1 米 ≈ 34 像素），Y 朝画面里，主角走在 y = -1 这条线上。
NPC 造型、幌子细节都还是占位级的低模，只保证剪影和位置对。
"""
import math

from mathutils import Vector

import kit

# 村子专用的几种材质（线性底色；明度对照 docs/08 §2.1：NPC 比主角亮、比墙暗或接近）
kit.MATS.update({
    "indigo":   dict(base=(0.020, 0.030, 0.060), rough=0.75),   # 蓝靛布 / NPC 靛蓝衣
    "hemp":     dict(base=(0.170, 0.145, 0.105), rough=0.8),    # 麻衣
    "npc_dark": dict(base=(0.012, 0.011, 0.013), rough=0.7),    # NPC 的头发、裤脚、深色长衫
    "straw":    dict(base=(0.120, 0.100, 0.060), rough=0.8),    # 斗笠、蓑衣、竹篾
    "plaster":  dict(base=(0.300, 0.220, 0.140), rough=0.9),    # 铺子里的土墙（灯下暖）
    "steel":    dict(base=(0.160, 0.170, 0.180), rough=0.25),   # 刀口、砂轮轴
    "leaf":     dict(base=(0.030, 0.040, 0.036), rough=0.9),    # 老黄葛树的叶团
})

Z_A, Z_B, Z_C = 0.0, 1.35, 2.35       # 低街 / 中街 / 上街
ST1 = (1.65, 4.0)                     # 低街 → 中街 石阶
RAV = (14.9, 18.0)                    # 山涧
ST2 = (23.15, 24.6)                   # 中街 → 上街 石阶
X_END = 34.5


# ---------------------------------------------------------------- 地形

def tier(B, rng, x0, x1, z, y_back=5.6):
    """一级台地：路面石板（y -2.6…1.2）+ 屋前院坝（到 y_back）+ 正面堡坎一直砌到画面底。"""
    y = -2.6
    while y < 1.2:
        d = rng.uniform(0.45, 0.8)
        x = x0
        while x < x1:
            w = min(rng.uniform(0.6, 1.3), x1 - x)
            B.box("path", (w - 0.03, d - 0.03, 0.25), (x + w / 2, y + d / 2, z - 0.125 + kit.jit(rng, 0.008)),
                  rot=(kit.jit(rng, 0.004), kit.jit(rng, 0.004), 0), tint=kit.tint_of(rng, 0.3))
            x += w
        y += d
    B.box("dark_in", (x1 - x0, 3.8, 0.1), ((x0 + x1) / 2, -0.7, z - 0.2))
    B.box("path", (x1 - x0, y_back - 1.2, 0.2), ((x0 + x1) / 2, (y_back + 1.2) / 2, z - 0.1), tint=0.7)
    zz, row = z - 0.28, 0                      # 堡坎：错缝条石，一行一行砌到画面底
    while zz > -3.2:
        hh = rng.uniform(0.26, 0.36)
        x = x0 - (rng.uniform(0.2, 0.5) if row % 2 else 0.0)
        while x < x1:
            w = rng.uniform(0.55, 1.15)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.08:
                B.box("stone_dark", (xb - xa - 0.03, 0.5, hh - 0.03), ((xa + xb) / 2, -2.85 + kit.jit(rng, 0.03), zz - hh / 2),
                      tint=(1 + kit.jit(rng, 0.4)) * (1.25 if row == 0 else 1.0))
                if rng.random() < 0.08:
                    kit.moss_clump(B, (xa + xb) / 2, -3.08, zz - 0.02, rng, n=3, size=0.07)
            x += w
        zz -= hh
        row += 1
    B.box("stone_dark", (x1 - x0, y_back + 2.6, z + 9), ((x0 + x1) / 2, (y_back - 2.6) / 2, z - 0.3 - (z + 9) / 2))


def stairs(B, rng, x0, x1, z0, z1):
    n = max(3, round((z1 - z0) / 0.17))
    run = (x1 - x0) / n
    for i in range(n):
        zt = z0 + (z1 - z0) * (i + 1) / n
        B.box("path", (run + 0.02, 3.8, 0.14), (x0 + run * (i + 0.5), -0.7, zt - 0.07), tint=kit.tint_of(rng, 0.25))
        B.box("stone_dark", (run + 0.02, 4.0, zt + 9), (x0 + run * (i + 0.5), -0.7, zt - 0.14 - (zt + 9) / 2))
        if rng.random() < 0.4:
            kit.moss_clump(B, x0 + run * i, -2.7, zt - 0.1, rng, n=2, size=0.06)


def road_lamp(B, rng, x, z, y=1.35, lights=None):
    """坡口的引路灯：每段石阶顶上一盏点着的小灯。"""
    B.beam("wood_old", (x, y, z), (x, y, z + 1.55), 0.08)
    B.beam("wood_old", (x, y, z + 1.5), (x + 0.4, y, z + 1.55), 0.05)
    kit.lantern(B, x + 0.36, y, z + 1.52, rng, lit=True, r=0.13, h=0.28)
    kit.stone_pad(B, x, y, rng, z=z, s=0.3)
    if lights is not None:
        lights.append(("spill", x + 0.36, y - 0.4, z + 1.1))


# ---------------------------------------------------------------- 人

def npc(B, rng, x, y, z, robe="indigo", pose="stand", h=1.6, hat=False, face=1, legs="npc_dark"):
    """低模小人。pose: stand / sit / bend（弓身干活）。face = 朝向（1 右，-1 左）。"""
    s = h / 1.6
    if pose == "sit":
        seat = z + 0.42 * s
        for dy in (-0.09, 0.09):
            B.box(legs, (0.42 * s, 0.13 * s, 0.14 * s), (x + face * 0.2 * s, y + dy * s, seat))
            B.box(legs, (0.13 * s, 0.13 * s, 0.42 * s), (x + face * 0.4 * s, y + dy * s, seat - 0.2 * s))
        base, top = Vector((x, y, seat - 0.05 * s)), Vector((x + face * 0.05 * s, y, seat + 0.62 * s))
    elif pose == "bend":
        for dy in (-0.1, 0.1):
            B.box(legs, (0.15 * s, 0.14 * s, 0.8 * s), (x - face * 0.05 * s, y + dy * s, z + 0.4 * s))
        base, top = Vector((x - face * 0.05 * s, y, z + 0.72 * s)), Vector((x + face * 0.42 * s, y, z + 1.2 * s))
    else:
        for dy in (-0.09, 0.09):
            B.box(legs, (0.14 * s, 0.14 * s, 0.5 * s), (x, y + dy * s, z + 0.25 * s))
        base, top = Vector((x, y, z + 0.3 * s)), Vector((x, y, z + 1.32 * s))
    B.cyl(robe, base, top, 0.25 * s, seg=7, r2=0.17 * s, tint=kit.tint_of(rng, 0.12))
    d = (top - base).normalized()
    sh = top - d * 0.08 * s
    for dy in (-0.2, 0.2):                       # 手臂
        hand = sh + Vector((face * 0.3 * s, dy * s * 0.6, -0.42 * s))
        B.beam(robe, sh + Vector((0, dy * s, 0)), hand, 0.1 * s, tint=0.9)
    head = top + d * 0.16 * s
    B.blob("npc_dark", head, 0.125 * s, rng, squash=(1, 1, 1.1), rough=0.05)
    if hat:
        B.cyl("straw", head + Vector((0, 0, 0.05 * s)), head + Vector((0, 0, 0.24 * s)), 0.36 * s, seg=9, r2=0.03 * s)
    else:
        B.blob("npc_dark", head + Vector((-face * 0.06 * s, 0, 0.12 * s)), 0.06 * s, rng, rough=0.05)   # 发髻
    return head


# ---------------------------------------------------------------- 铺子与构筑

def open_shop(B, rng, x0, w, y0, zg, lights, depth=2.8, f1=2.4, f2=2.3, decay=0.35, lit_up=(True, False), rail=False):
    """卸了门板的两层铺面：一层敞开（看得见屋里暖墙），二层板壁格窗，青瓦坡顶。"""
    x1, xm = x0 + w, x0 + w / 2
    n = max(2, round(w / 1.9))
    xs = [x0 + w * i / n for i in range(n + 1)]
    zc, zt = zg + f1, zg + f1 + f2
    yf2 = y0 - 0.5
    for x in xs:
        zp = kit.stone_pad(B, x, y0, rng, z=zg)
        B.beam("wood", (x, y0, zp), (x, y0, zc), 0.17, tint=kit.tint_of(rng))
        B.beam("wood", (x, yf2, zc - 0.1), (x, yf2, zt), 0.15, tint=kit.tint_of(rng))
        B.beam("wood", (x, y0 + 0.2, zc - 0.05), (x, yf2 - 0.2, zc - 0.05), 0.13, 0.17, tint=kit.tint_of(rng))
    B.box("wood_old", (w, depth, 0.08), (xm, y0 + depth / 2, zg + 0.04), tint=0.9)                 # 铺面地板
    B.box("plaster", (w, 0.08, f1), (xm, y0 + depth, zg + f1 / 2), tint=kit.tint_of(rng, 0.05))   # 后墙
    B.box("wood_old", (w, depth, 0.1), (xm, y0 + depth / 2, zc - 0.05), tint=0.7)                 # 楼板
    for gx in (x0 + 0.04, x1 - 0.04):
        kit.plank_wall(B, y0 + 0.15, y0 + depth, zg + 0.08, zc - 0.1, gx, rng, decay=decay, side=True)
        kit.plank_wall(B, yf2 + 0.1, y0 + depth, zc + 0.1, zt - 0.05, gx, rng, decay=decay, side=True)
    B.box("wood", (w + 0.5, 0.2, 0.22), (xm, y0 - 0.02, zc), tint=kit.tint_of(rng))
    B.box("wood", (w + 0.4, 0.18, 0.2), (xm, yf2, zc + 0.02), tint=kit.tint_of(rng))
    kit.plank_wall(B, x0, x1, zc + 0.1, zt - 0.05, yf2 + 0.1, rng, decay=decay)
    B.box("dark_in", (w, 0.05, f2), (xm, yf2 + 0.2, zc + f2 / 2))
    kit.lattice_window(B, x0 + w * 0.3, zc + f2 * 0.55, yf2 + 0.05, 0.95, 0.9, rng, lit=lit_up[0])
    kit.lattice_window(B, x0 + w * 0.72, zc + f2 * 0.55, yf2 + 0.05, 0.95, 0.9, rng, lit=lit_up[1])
    if rail:
        kit.railing(B, x0 - 0.1, x1 + 0.1, zc + 0.08, yf2 - 0.35, rng)
    zr = kit.roof(B, x0 - 1.0, x1 + 1.0, yf2 - 0.9, y0 + depth / 2, zt, 0.48, rng, decay=decay)
    for gx in (x0 - 0.02, x1 + 0.02):
        kit.gable_end(B, gx, yf2 - 0.2, y0 + depth / 2, zt, zr, rng, decay)
    lights.append((xm, y0 + depth * 0.45, zg + f1 * 0.62))
    lights.append(("spill", xm, y0 - 0.3, zg + 1.2))
    return dict(zc=zc, zt=zt, yf2=yf2, xs=xs)


def sign(B, rng, x, y, z_top, kind):
    """幌子：挑出去的一根杆，下面吊一块木头做的实物形。"""
    B.beam("wood", (x - 0.45, y, z_top), (x + 0.15, y, z_top), 0.06)
    B.beam("wood", (x, y, z_top), (x, y, z_top - 0.2), 0.02)
    z = z_top - 0.2
    if kind == "knife":      # 一把木头大刀，刀尖朝下
        B.box("wood_old", (0.07, 0.04, 0.22), (x, y, z - 0.11))
        B.box("wood_old", (0.26, 0.05, 0.05), (x, y, z - 0.24))
        B.box("hemp", (0.14, 0.03, 0.8), (x + 0.02, y, z - 0.66), tint=0.8)
    elif kind == "teapot":
        B.blob("brass", (x, y, z - 0.25), 0.22, rng, squash=(1, 0.5, 0.85), rough=0.03)
        B.beam("brass", (x + 0.15, y, z - 0.27), (x + 0.36, y, z - 0.12), 0.05)
        B.box("brass", (0.1, 0.05, 0.06), (x, y, z - 0.05))
    elif kind == "lantern":
        kit.lantern(B, x, y, z, rng, lit=True, r=0.24, h=0.5)


def tea_stall(B, rng, x0, z, lights):
    x1 = x0 + 3.0
    # 竹篾棚：两根杆撑一面斜顶
    for (x, yy) in ((x0, 0.3), (x1, 0.3)):
        B.beam("wood_old", (x, yy, z), (x, yy, z + 2.35), 0.07)
    B.beam("wood_old", (x0 - 0.2, 0.3, z + 2.3), (x1 + 0.3, 0.3, z + 2.3), 0.06)
    for i in range(16):
        u = x0 - 0.2 + (x1 - x0 + 0.5) * i / 15
        B.box("straw", (0.23, 2.3, 0.04), (u, 1.3, z + 2.62), rot=(0.28, 0, 0), tint=(1 + kit.jit(rng, 0.35)) * 0.55)
        B.box("straw", (0.2, 0.03, rng.uniform(0.08, 0.2)), (u, 0.16, z + 2.24), tint=0.4)
    for x in (x0, x1):
        B.beam("wood_old", (x, 2.4, z), (x, 2.4, z + 2.95), 0.07)
    kit.lantern(B, x0 + 0.25, 0.25, z + 2.28, rng, lit=True, r=0.14, h=0.3)
    sign(B, rng, x0 - 0.35, 0.3, z + 2.2, "teapot")
    # 泥灶 + 大铜壶
    B.box("stone", (0.75, 0.6, 0.6), (x0 + 0.8, 0.9, z + 0.3), tint=0.6)
    B.box("glow", (0.2, 0.02, 0.16), (x0 + 0.8, 0.59, z + 0.2))
    B.blob("brass", (x0 + 0.8, 0.9, z + 0.86), 0.3, rng, squash=(1, 1, 0.8), rough=0.03)
    B.beam("brass", (x0 + 1.0, 0.9, z + 0.9), (x0 + 1.32, 0.9, z + 1.16), 0.05)
    B.beam("brass", (x0 + 0.62, 0.9, z + 1.05), (x0 + 0.98, 0.9, z + 1.05), 0.03)
    lights.append(("spill", x0 + 0.8, 0.3, z + 0.5))
    # 矮桌 + 条凳 + 茶碗
    B.box("wood_old", (0.8, 0.5, 0.06), (x0 + 1.95, 0.7, z + 0.55))
    for dx in (-0.33, 0.33):
        B.box("wood_old", (0.06, 0.4, 0.52), (x0 + 1.95 + dx, 0.7, z + 0.26))
    B.box("paper", (0.1, 0.1, 0.05), (x0 + 2.05, 0.6, z + 0.6))
    B.box("wood_old", (0.7, 0.25, 0.05), (x0 + 1.45, 0.75, z + 0.4))
    npc(B, rng, x0 + 1.45, 0.75, z, robe="npc_dark", pose="sit", hat=True)          # 歇脚的过路人
    B.cyl("straw", (x0 + 1.1, 0.4, z), (x0 + 1.1, 0.4, z + 0.45), 0.2, seg=8, r2=0.24)   # 背篓
    npc(B, rng, x0 + 2.6, 0.7, z, robe="hemp", face=-1, legs="indigo")              # 茶嫂


def indigo_rack(B, rng, x0, x1, z, y=1.5):
    for x in (x0, x1):
        B.beam("wood_old", (x, y, z), (x, y, z + 3.0), 0.06)
    for zz in (z + 2.95, z + 2.55):
        B.beam("wood_old", (x0 - 0.2, y, zz), (x1 + 0.2, y, zz), 0.04)
    n = 6
    for i in range(n):
        x = x0 + 0.2 + (x1 - x0 - 0.4) * i / (n - 1)
        L = rng.uniform(1.5, 2.4)
        top = z + (2.93 if i % 2 == 0 else 2.53)
        B.box("indigo", (0.3, 0.02, L), (x, y - 0.03 * (i % 2), top - L / 2), rot=(0, kit.jit(rng, 0.02), 0), tint=kit.tint_of(rng, 0.25))
    for (cx, cy) in ((x0 + 0.5, 0.5), (x1 - 0.2, 0.2)):      # 晒坪上两只鸡
        B.blob("hemp", (cx, cy, z + 0.14), 0.13, rng, squash=(1.3, 0.8, 1), rough=0.1, tint=0.7)
        B.blob("hemp", (cx + 0.13, cy, z + 0.26), 0.06, rng, rough=0.1, tint=0.7)


def big_tree(B, rng, x, y, z):
    """老黄葛树：粗干、几股大杈，叶子是很多小团攒成的几朵云（不用大块面，免得一看就是低模）。"""
    B.cyl("wood_old", (x, y, z - 0.5), (x + 0.2, y, z + 3.2), 0.5, seg=8, r2=0.34)
    for k in range(5):                                  # 板根
        a = rng.uniform(0, math.tau)
        B.cyl("wood_old", (x + 0.9 * math.cos(a), y + 0.5 * math.sin(a), z - 0.2), (x + 0.05, y, z + 1.1), 0.16, seg=5, r2=0.1)
    for (dx, dz, r, n) in ((-2.3, 1.9, 0.2, 26), (-0.6, 3.3, 0.2, 30), (1.0, 2.7, 0.2, 26), (2.5, 1.6, 0.17, 22), (0.4, 1.5, 0.14, 14)):
        tip = Vector((x + dx, y + 0.3, z + 3.0 + dz))
        B.cyl("wood_old", (x + 0.2, y, z + 3.0), tip, r, seg=6, r2=r * 0.4)
        for k in range(n):
            a, rr = rng.uniform(0, math.tau), rng.uniform(0.2, 1.5)
            c = tip + Vector((rr * 1.25 * math.cos(a), kit.jit(rng, 0.7), rr * 0.62 * math.sin(a) + 0.25))
            B.blob("leaf", c, rng.uniform(0.3, 0.55), rng, squash=(1.35, 1, 0.6),
                   tint=(1 + kit.jit(rng, 0.25)) * (1.25 if c.z > tip.z + 0.2 else 0.85), rough=0.3)


def pavilion(B, rng, x0, x1, z):
    """送行亭：歇山小顶两层檐、宝顶，檐下一排没点的白灯笼，一家人坐着看塔。"""
    yf, yb = 0.35, 2.7
    for x in (x0, (x0 + x1) / 2, x1):
        for y in (yf, yb):
            kit.stone_pad(B, x, y, rng, z=z, s=0.34)
            B.beam("wood", (x, y, z + 0.25), (x, y, z + 2.5), 0.15, tint=kit.tint_of(rng))
    B.box("wood", (x1 - x0 + 0.5, 0.16, 0.18), ((x0 + x1) / 2, yf, z + 2.45), tint=kit.tint_of(rng))
    B.box("wood", (x1 - x0 + 0.5, 0.16, 0.18), ((x0 + x1) / 2, yb, z + 2.45), tint=kit.tint_of(rng))
    zr = kit.roof(B, x0 - 1.1, x1 + 1.1, yf - 1.0, (yf + yb) / 2, z + 2.5, 0.36, rng, decay=0.3, upturn=0.6)
    for x in (x0 + 0.5, (x0 + x1) / 2, x1 - 0.5):
        B.beam("wood", (x, yf + 0.5, zr - 0.25), (x, yf + 0.5, zr + 0.4), 0.12)
    zr2 = kit.roof(B, x0 - 0.2, x1 + 0.2, yf - 0.3, (yf + yb) / 2, zr + 0.35, 0.5, rng, decay=0.3, upturn=0.5)
    B.blob("stone", ((x0 + x1) / 2, (yf + yb) / 2, zr2 + 0.22), 0.2, rng, squash=(1, 1, 1.3), rough=0.03, tint=0.7)
    for i in range(7):
        kit.lantern(B, x0 + 0.3 + (x1 - x0 - 0.6) * i / 6, yf - 0.25, z + 2.36, rng, r=0.13 + 0.03 * (i % 2), h=0.3)
    kit.railing(B, (x0 + x1) / 2 + 0.2, x1 - 0.1, z, yb - 0.1, rng, h=0.75)
    B.box("wood_old", (1.5, 0.3, 0.05), (x0 + 1.1, 1.1, z + 0.42))                      # 条凳
    for dx in (-0.6, 0.6):
        B.box("wood_old", (0.06, 0.26, 0.4), (x0 + 1.1 + dx, 1.1, z + 0.2))
    npc(B, rng, x0 + 0.9, 1.1, z, robe="indigo", pose="sit")                            # 老太太
    h = npc(B, rng, x0 + 1.9, 0.9, z, robe="npc_dark", h=1.7)                           # 提白灯笼的男人
    kit.lantern(B, x0 + 2.2, 0.75, z + 1.05, rng, r=0.13, h=0.3)
    B.box("wood_old", (0.9, 0.3, 0.05), (x1 - 0.75, 1.0, z + 0.42))
    npc(B, rng, x1 - 0.8, 1.0, z + 0.44, robe="hemp", h=1.0, legs="npc_dark")           # 踩在凳上指塔的孩子
    B.beam("hemp", (x1 - 0.75, 1.0, z + 1.25), (x1 - 0.3, 1.0, z + 1.5), 0.06)


def bridge(B, OV, rng, x0, x1, z, lights):
    """风雨廊桥：伸臂木梁托桥面，梁下挂满送过的人的名签，记事先生在桥头。
    靠镜头一侧的柱子和栏杆放进 OV（盖在主角前面的那一层）：人是从廊里穿过去的。"""
    xm = (x0 + x1) / 2
    for k in range(3):                                 # 两岸各三层伸臂梁，一层比一层探得远
        for sgn, xe in ((1, x0), (-1, x1)):
            for y in (-2.2, -0.6, 1.0):
                B.beam("wood", (xe - sgn * 0.6, y, z - 0.3 - 0.22 * (2 - k)), (xe + sgn * (0.5 + 0.45 * k), y, z - 0.3 - 0.22 * (2 - k)), 0.18, tint=kit.tint_of(rng))
    x = x0 - 0.1
    while x < x1 + 0.1:                                # 桥面板
        w = rng.uniform(0.22, 0.32)
        B.box("wood_old", (w - 0.02, 4.0, 0.1), (x + w / 2, -0.7, z - 0.05), tint=kit.tint_of(rng, 0.3))
        x += w
    for y in (-2.3, 1.1):
        B.beam("wood", (x0 - 0.2, y, z - 0.18), (x1 + 0.2, y, z - 0.18), 0.2, tint=0.8)
    posts = [x0 + 0.15, x0 + (x1 - x0) / 3, x0 + 2 * (x1 - x0) / 3, x1 - 0.15]
    for px in posts:
        B.beam("wood", (px, 1.25, z), (px, 1.25, z + 2.45), 0.14, tint=kit.tint_of(rng))
        OV.beam("wood", (px, -2.45, z), (px, -2.45, z + 2.45), 0.14, tint=kit.tint_of(rng))
    B.box("wood", (x1 - x0 + 0.4, 0.15, 0.16), (xm, 1.25, z + 2.4), tint=kit.tint_of(rng))
    OV.box("wood", (x1 - x0 + 0.4, 0.15, 0.16), (xm, -2.45, z + 2.4), tint=kit.tint_of(rng))
    kit.railing(B, x0 + 0.2, x1 - 0.2, z, 1.2, rng, h=0.8)
    kit.railing(OV, x0 + 0.2, x1 - 0.2, z, -2.4, rng, h=0.55)
    kit.roof(OV, x0 - 0.8, x1 + 0.8, -3.3, -0.6, z + 2.45, 0.34, rng, decay=0.4, upturn=0.5)
    # 名签：一张纸一个名字，长短不齐，越靠塔的一头越密
    for row_y, row_z in ((1.15, z + 2.3), (0.2, z + 2.42)):
        x = x0 + 0.3
        while x < x1 - 0.2:
            L = rng.uniform(0.25, 0.6)
            B.box("paper", (0.07, 0.01, L), (x, row_y, row_z - L / 2), rot=(0, kit.jit(rng, 0.06), 0), tint=kit.tint_of(rng, 0.2))
            x += rng.uniform(0.1, 0.34) * (1.3 - 0.6 * (x - x0) / (x1 - x0))
    # 记事先生：矮桌、一摞册子、一盏小灯
    B.box("wood_old", (0.7, 0.45, 0.06), (x0 + 1.25, 0.7, z + 0.5))
    for dx in (-0.3, 0.3):
        B.box("wood_old", (0.06, 0.4, 0.48), (x0 + 1.25 + dx, 0.7, z + 0.24))
    B.box("paper", (0.22, 0.2, 0.1), (x0 + 1.05, 0.7, z + 0.58))
    B.box("glow", (0.05, 0.05, 0.1), (x0 + 1.48, 0.7, z + 0.6))
    lights.append(("spill", x0 + 1.4, 0.4, z + 0.9))
    npc(B, rng, x0 + 0.75, 0.75, z, robe="hemp", pose="sit", legs="hemp")
    # 山涧两岸的石岸
    for xe, sgn in ((x0, -1), (x1, 1)):
        for k in range(26):
            B.box("stone", (rng.uniform(0.5, 0.9), rng.uniform(0.6, 1.2), rng.uniform(0.3, 0.45)),
                  (xe + sgn * rng.uniform(-0.1, 0.25) - sgn * 0.02 * k, rng.uniform(-2.6, 1.0), z - 0.6 - k * 0.32),
                  rot=(0, 0, kit.jit(rng, 0.1)), tint=kit.tint_of(rng, 0.3))
            if rng.random() < 0.35:
                kit.moss_clump(B, xe, rng.uniform(-2.9, -2.6), z - 0.6 - k * 0.32, rng, n=3, size=0.09)


def knife_shop(B, rng, x0, z, lights):
    w = 3.9
    s = open_shop(B, rng, x0, w, 1.4, z, lights, lit_up=(False, True), decay=0.3)
    sign(B, rng, x0 - 0.5, 0.9, z + 2.25, "knife")
    # 后墙刀架：一排等人来取的刀（刀口一线亮）
    B.box("wood_old", (1.5, 0.06, 0.06), (x0 + 1.0, 4.1, z + 1.75))
    for i in range(6):
        B.box("steel", (0.045, 0.02, rng.uniform(0.7, 1.0)), (x0 + 0.4 + i * 0.24, 4.08, z + 1.3), tint=kit.tint_of(rng, 0.2))
    # 脚踏大砂轮 + 磨刀匠
    B.cyl("stone", (x0 + 2.65, 1.0, z + 0.55), (x0 + 2.65, 1.22, z + 0.55), 0.48, seg=14, tint=0.9)
    B.cyl("steel", (x0 + 2.65, 0.95, z + 0.55), (x0 + 2.65, 1.27, z + 0.55), 0.07, seg=6)
    for dx in (-0.3, 0.3):
        B.beam("wood_old", (x0 + 2.65 + dx, 1.1, z), (x0 + 2.65, 1.1, z + 0.55), 0.07)
    B.box("stone", (0.9, 0.4, 0.22), (x0 + 3.3, 0.8, z + 0.11), tint=0.7)                  # 水槽
    npc(B, rng, x0 + 2.05, 1.05, z, robe="npc_dark", pose="bend", h=1.7, legs="npc_dark")
    B.box("hemp", (0.3, 0.3, 0.55), (x0 + 2.12, 0.9, z + 0.8), tint=0.7)                   # 皮围裙
    return s


def lantern_shop(B, rng, x0, z, lights):
    w = 2.8
    s = open_shop(B, rng, x0, w, 1.4, z, lights, lit_up=(True, True), decay=0.25)
    sign(B, rng, x0 - 0.45, 0.9, z + 2.3, "lantern")
    # 全村最亮处：铺里铺外挂满灯
    for i in range(7):
        kit.lantern(B, x0 + 0.3 + i * 0.36, 1.1 + 0.25 * (i % 2), z + 2.3 - 0.12 * (i % 3), rng, lit=(i % 3 != 1), r=0.12, h=0.26)
    # 门外晾灯的竹架，探到石阶上方：一串灯从高到低，把人往上引
    B.beam("straw", (x0 + 0.1, 0.9, z + 2.2), (x0 - 2.4, 0.9, z + 1.55), 0.04)
    B.beam("wood_old", (x0 - 2.3, 0.9, z - 1.0), (x0 - 2.3, 0.9, z + 1.6), 0.06)
    for i in range(5):
        u = i / 4
        kit.lantern(B, x0 - 0.2 - 2.0 * u, 0.9, z + 2.12 - 0.62 * u, rng, lit=(i % 2 == 0), r=0.11, h=0.24)
    lights.append(("spill", x0 - 1.0, 0.5, z + 1.4))
    # 灯笼匠：坐在铺口小凳上扎一只大灯的竹骨架
    B.box("wood_old", (0.35, 0.3, 0.3), (x0 + 1.0, 1.2, z + 0.15))
    npc(B, rng, x0 + 1.0, 1.2, z - 0.1, robe="indigo", pose="sit")
    for a in range(6):
        th = math.pi * a / 6
        for sgn in (-1, 1):
            B.beam("straw", (x0 + 1.75, 1.2, z + 0.95), (x0 + 1.75 + sgn * 0.3 * math.cos(th), 1.2 + 0.3 * math.sin(th), z + 0.55), 0.015)
            B.beam("straw", (x0 + 1.75, 1.2, z + 0.15), (x0 + 1.75 + sgn * 0.3 * math.cos(th), 1.2 + 0.3 * math.sin(th), z + 0.55), 0.015)
    return s


def gate(B, OV, rng, x0, x1, z, lights):
    """出村寨门：两排柱托一个小坡顶，门下一盏点着的大灯——往塔去的路从这里出村。"""
    for x in (x0, x1):
        kit.stone_pad(B, x, 1.3, rng, z=z, s=0.4)
        B.beam("wood", (x, 1.3, z + 0.25), (x, 1.3, z + 2.95), 0.18, tint=kit.tint_of(rng))
        OV.beam("wood", (x, -2.5, z), (x, -2.5, z + 2.95), 0.18, tint=kit.tint_of(rng))
    for (Bq, y) in ((B, 1.3), (OV, -2.5)):
        Bq.box("wood", (x1 - x0 + 1.0, 0.16, 0.18), ((x0 + x1) / 2, y, z + 2.9), tint=kit.tint_of(rng))
        Bq.box("wood", (x1 - x0 + 0.5, 0.12, 0.12), ((x0 + x1) / 2, y, z + 2.55), tint=kit.tint_of(rng))
    kit.roof(OV, x0 - 0.9, x1 + 0.9, -3.4, -0.6, z + 3.0, 0.4, rng, decay=0.5, upturn=0.55)
    kit.lantern(B, x0 + 0.5, 1.0, z + 2.5, rng, lit=True, r=0.2, h=0.42)
    lights.append(("spill", x0 + 0.5, 0.6, z + 1.8))


# ---------------------------------------------------------------- 整个村子

def build(rng):
    F, OV, BK = kit.Builder("front"), kit.Builder("over"), kit.Builder("back")
    lights = []
    # 地形
    tier(F, rng, 0.4, ST1[0], Z_A)
    stairs(F, rng, ST1[0], ST1[1], Z_A, Z_B)
    tier(F, rng, ST1[1], RAV[0], Z_B)
    tier(F, rng, RAV[1], ST2[0], Z_B)
    stairs(F, rng, ST2[0], ST2[1], Z_B, Z_C)
    tier(F, rng, ST2[1], X_END, Z_C)
    kit.moss_clump(F, 3.0, 1.2, 0.7, rng, n=5, size=0.1)

    road_lamp(F, rng, 4.25, Z_B, lights=lights)
    tea_stall(F, rng, 4.9, Z_B, lights)                       # ③
    indigo_rack(F, rng, 8.5, 10.5, Z_B)                       # ⑨
    pavilion(F, rng, 11.2, 14.5, Z_B)                         # ②
    bridge(F, OV, rng, RAV[0] - 0.2, RAV[1] + 0.2, Z_B, lights)   # ④
    knife_shop(F, rng, 18.9, Z_B, lights)                     # ⑤
    road_lamp(F, rng, 24.75, Z_C, lights=lights)
    npc(F, rng, 23.75, 0.9, Z_B + 0.55, robe="indigo", hat=True)   # 背背篓上坡的村民
    F.cyl("straw", (23.5, 0.9, Z_B + 1.25), (23.5, 0.9, Z_B + 1.75), 0.17, seg=8, r2=0.21)
    lantern_shop(F, rng, 25.3, Z_C, lights)                   # ⑥
    # ⑦ 守箱老人：披蓑衣戴斗笠，坐在自家没拆的箱笼上
    kit.chest(F, 28.5, 1.0, Z_C, rng, w=0.85)
    kit.chest(F, 29.25, 1.05, Z_C, rng, w=0.6, h=0.4, rot=0.1)
    kit.chest(F, 28.55, 1.0, Z_C + 0.48, rng, w=0.65, h=0.4, rot=-0.08)
    npc(F, rng, 28.6, 0.95, Z_C + 0.45, robe="straw", pose="sit", hat=True)
    gate(F, OV, rng, 29.9, 31.6, Z_C, lights)

    # 后排：晒坪后面的老黄葛树，贴着山坡往上叠的吊脚楼
    big_tree(BK, rng, 9.6, 4.6, Z_B)
    levels = []
    for (xa, xb, zt) in ((-2.0, RAV[0] - 0.6, Z_B), (RAV[1] + 0.6, 36.0, Z_C)):
        sgn = 1 if xa > RAV[0] else 0          # 靠山涧的一侧一级一级往外退，沟口呈 V 形而不是两堵直墙
        cut = lambda d: (xa + d * sgn, xb - d * (1 - sgn))
        levels += [cut(0) + (5.6, 9.0, zt + 2.0), cut(0.9) + (9.0, 12.0, zt + 3.4), cut(2.2) + (12.0, 15.0, zt + 5.2),
                   cut(4.2) + (15.0, 40.0, zt + 7.5)]
    for (xa, xb, ya, yb, zt) in levels:
        BK.box("stone_dark", (xb - xa, yb - ya, zt + 14), ((xa + xb) / 2, (ya + yb) / 2, zt - (zt + 14) / 2))
        xx = xa
        while xx < xb:
            ww = rng.uniform(0.6, 1.2)
            zz = -0.2
            while zz < zt - 0.1:
                hh = rng.uniform(0.3, 0.5)
                BK.box("stone", (ww - 0.05, 0.2, hh - 0.05), (xx + ww / 2, ya - 0.08, zz + hh / 2), tint=kit.tint_of(rng, 0.3))
                zz += hh
            if rng.random() < 0.5:
                kit.moss_clump(BK, xx + ww / 2, ya - 0.15, zt, rng, n=4, size=0.1)
            xx += ww
    # 山涧：两岸之间是一道往里退的石沟，沟底一线水光，沟顶留一条缝看得见远山和塔那边的天
    xa, xb = RAV[0] - 0.8, RAV[1] + 0.8
    for k in range(7):
        yy, zt = 2.2 + k * 1.6, Z_B - 5.5 + k * 1.15
        BK.box("stone_dark", (xb - xa, 1.7, 12), ((xa + xb) / 2, yy + 0.85, zt - 6), tint=0.8)
        for j in range(9):
            BK.box("stone", (rng.uniform(0.5, 1.3), rng.uniform(0.4, 0.8), rng.uniform(0.3, 0.7)),
                   (rng.uniform(xa + 0.3, xb - 0.3), yy + rng.uniform(0, 0.6), zt + 0.1),
                   rot=(kit.jit(rng, 0.2), kit.jit(rng, 0.2), kit.jit(rng, 0.5)), tint=kit.tint_of(rng, 0.35))
        BK.box("paper", (rng.uniform(0.25, 0.4), 0.05, 1.3), ((xa + xb) / 2 + kit.jit(rng, 0.5), yy - 0.03, zt - 0.55), tint=0.55)   # 跌水
        if k % 2:
            kit.moss_clump(BK, rng.uniform(xa + 0.5, xb - 0.5), yy, zt + 0.2, rng, n=6, size=0.14)
    for (x, w, y, st, fl, dc, lit, g, bal) in (
            (0.2, 4.6, 7.4, 2.6, (2.2, 2.4), 0.6, (False, True), Z_B + 2.0, True),
            (5.6, 4.4, 7.6, 2.4, (2.1, 2.4), 0.4, (True, False), Z_B + 2.0, True),
            (11.6, 3.0, 7.4, 2.6, (2.2, 2.3), 0.7, (False, False), Z_B + 2.0, False),
            (2.6, 4.8, 10.2, 3.0, (2.3, 2.3), 0.5, (False, False), Z_B + 3.4, False),
            (8.6, 4.2, 10.4, 2.8, (2.2, 2.4), 0.6, (False, True), Z_B + 3.4, True),
            (4.0, 6.0, 16.5, 2.0, (2.2, 2.6), 0.7, (False, False), Z_B + 7.5, True),
            (19.0, 4.6, 7.5, 2.6, (2.2, 2.4), 0.5, (False, False), Z_C + 2.0, True),
            (25.0, 4.2, 7.6, 2.4, (2.1, 2.3), 0.7, (True, False), Z_C + 2.0, False),
            (30.5, 4.6, 7.4, 2.8, (2.2, 2.4), 0.6, (False, False), Z_C + 2.0, True),
            (21.5, 4.8, 10.2, 3.0, (2.3, 2.3), 0.4, (False, True), Z_C + 3.4, False),
            (28.0, 4.4, 10.4, 2.8, (2.2, 2.3), 0.6, (False, False), Z_C + 3.4, True),
            (23.0, 6.0, 16.5, 2.0, (2.2, 2.6), 0.7, (False, False), Z_C + 7.5, True)):
        kit.house(BK, x, w, y, rng, stilt=st, floors=fl, decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=bal, light_out=lights)
    return {"front": [F], "over": [OV], "back": [BK]}, lights
