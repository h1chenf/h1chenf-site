"""《烛城》据点 · 坡地村落（新手村）的 3D 场景（给 strips.py village 用）

照「据点方向 B · 坡地村落 Fable 版」的布局和设计建模，构件、材质沿用 kit.py：
  三级坡地（低街 0 / 中街 +1.35 / 上街 +2.35 米）、两段石阶、山涧上的风雨廊桥；
  ③茶摊 ⑨晒坪蓝靛布和老黄葛树 ②送行亭 ④廊桥名签和记事先生 ⑤磨刀铺 ⑥灯笼铺 ⑦守箱老人和寨门；
  每家一块不识字也看得懂的幌子；NPC 是低模小人（淡靛蓝 / 麻色，和纯黑主角拉开）。
v3（层次 + 构件 + 村民）：高角度天光、后排泡进冷雾；从古建构件里转译了风铎、飞檐角、斜格窗棂、脊刹（一根针两根线）、
  瓦猫（脊兽）、鱼梆、望柱栏杆、须弥座、墀头、影壁（针眼纹）、石幢、出水石嘴、土地龛；村民见 villagers.py。
v2（美化）：风雨廊桥做成全村主景（石墩、层层挑出的伸臂木、三座重檐桥亭）；后排吊脚楼压低、
  留出天和山涧的缺口；铺面加土墙、货架、门板、檐下挂的苞谷和灯；坡下探上来的屋顶和竹子做前景。
  颜色守 docs/08 §4.1「暖褐土灰 + 琥珀灯光 + 蓝靛布」：暖色只来自灯和灯照到的土墙。
坐标：X 向右（0 = 原图第 280 列，1 米 ≈ 34 像素），Y 朝画面里，主角走在 y = -1 这条线上。
"""
import math
import random

from mathutils import Matrix, Vector

import kit
import villagers as V

# 村子专用的几种材质（线性底色；明度对照 docs/08 §2.1：NPC 比主角亮、比墙暗或接近）
kit.MATS.update({
    "indigo":   dict(base=(0.034, 0.060, 0.135), rough=0.75),   # 蓝靛布 / NPC 靛蓝衣
    "hemp":     dict(base=(0.170, 0.145, 0.105), rough=0.8),    # 麻衣、麻布棚
    "npc_dark": dict(base=(0.012, 0.011, 0.013), rough=0.7),    # NPC 的头发、裤脚、深色长衫
    "straw":    dict(base=(0.120, 0.100, 0.060), rough=0.8),    # 斗笠、蓑衣、竹篾
    "plaster":  dict(base=(0.150, 0.118, 0.086), rough=0.9),    # 土墙（08 色板 shop_plaster 一档）
    "steel":    dict(base=(0.160, 0.170, 0.180), rough=0.25),   # 刀口、砂轮轴
    "leaf":     dict(base=(0.030, 0.050, 0.034), rough=0.9),    # 老黄葛树的叶团
    "bamboo_g": dict(base=(0.034, 0.052, 0.030), rough=0.7),    # 竹
    "path_v":   dict(base=(0.205, 0.218, 0.243), rough=0.5),     # 村里的石板路：比巷子里的亮一档、少映一点身后的暗楼
    "deck":     dict(base=(0.110, 0.092, 0.080), rough=0.25),    # 桥面板：踩得发白的湿木
    "chili":    dict(base=(0.110, 0.035, 0.028), rough=0.7),    # 檐下的干辣椒串（压暗的褐红，面积很小）
    "corn":     dict(base=(0.200, 0.140, 0.055), rough=0.8),    # 檐下晾的苞谷（低饱和土黄）
    "water":    dict(base=(0.230, 0.250, 0.260), rough=0.2),    # 跌水的白
})

Z_A, Z_B, Z_C = 0.0, 1.35, 2.35       # 低街 / 中街 / 上街
ST1 = (1.65, 4.0)                     # 低街 → 中街 石阶
RAV = (15.6, 22.4)                    # 山涧（廊桥跨过去）
ST2 = (28.15, 29.6)                   # 中街 → 上街 石阶
X_END = 39.5


# ---------------------------------------------------------------- 地形

YF = -9.0    # 路面前沿：镜头俯 6°，路面从脚底线往镜头这边再铺 8 米，在画面上是脚下约 28px 的一条湿石板带


def slabs(B, rng, x0, x1, z, y1=1.2, mat="path"):
    """湿青石板路面：大块石板成组变化（不铺碎纹），零星积水映着天和灯。"""
    y = YF
    while y < y1 - 0.01:
        d = rng.uniform(1.1, 1.9)
        if y1 - (y + d) < 0.6:
            d = y1 - y
        x = x0 - rng.uniform(0.0, 0.9)
        while x < x1:
            w = rng.uniform(0.9, 2.3)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.06:
                B.box(mat, (xb - xa - 0.015, d - 0.02, 0.25), ((xa + xb) / 2, y + d / 2, z - 0.125 + kit.jit(rng, 0.005)),
                      rot=(kit.jit(rng, 0.003), kit.jit(rng, 0.003), 0), tint=1 + kit.jit(rng, 0.1))
            x += w
        y += d
    B.box(mat, (x1 - x0, y1 - YF, 0.1), ((x0 + x1) / 2, (y1 + YF) / 2, z - 0.06), tint=0.5)      # 石板缝：只比板面暗一档，不留黑缝
    for k in range(max(1, int((x1 - x0) / 4.5))):       # 积水：不规则的浅洼，贴着石板面
        cx, cy = rng.uniform(x0 + 1.2, max(x0 + 1.3, x1 - 1.2)), rng.uniform(YF + 1.2, -0.6)
        rx, ry, n = rng.uniform(0.7, 1.5), rng.uniform(0.6, 1.3), 9
        if cx - rx < x0 or cx + rx > x1:
            continue
        vs = [Vector((cx + rx * math.cos(math.tau * i / n) * rng.uniform(0.75, 1.1), cy + ry * math.sin(math.tau * i / n) * rng.uniform(0.75, 1.1),
                      z + 0.012)) for i in range(n)]
        B.poly("puddle", vs, [tuple(range(n))])


def tier(B, rng, x0, x1, z, y_back=5.6):
    """一级台地：路面石板（YF…1.2）+ 屋前院坝（到 y_back）+ 正面堡坎一直砌到画面底。"""
    slabs(B, rng, x0, x1, z, mat="path_v")   # 村里两边是楼，逆光被挡、倒影偏暗：用更亮、更糙的石板，顶面才到得了 V4.5（08 §2.1）
    B.box("path", (x1 - x0, y_back - 1.2, 0.2), ((x0 + x1) / 2, (y_back + 1.2) / 2, z - 0.1), tint=0.62)
    yw = YF - 0.25
    zz, row = z - 0.26, 0                      # 堡坎：错缝条石，越往下越湿越暗（08 §2.1 地面本体 1.2–2.8）
    while zz > z - 3.2:
        hh = rng.uniform(0.26, 0.36)
        x = x0 - (rng.uniform(0.2, 0.5) if row % 2 else 0.0)
        while x < x1:
            w = rng.uniform(0.55, 1.15)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.08:
                B.box("stone_dark", (xb - xa - 0.03, 0.5, hh - 0.03), ((xa + xb) / 2, yw + kit.jit(rng, 0.03), zz - hh / 2),
                      tint=(1 + kit.jit(rng, 0.3)) * max(0.45, 0.95 - 0.09 * row))
                if rng.random() < (0.3 if row < 2 else 0.1):
                    kit.moss_clump(B, (xa + xb) / 2, yw - 0.23, zz - 0.02, rng, n=3, size=0.07)
            x += w
        zz -= hh
        row += 1
    B.box("stone_dark", (x1 - x0, y_back - YF, z + 9), ((x0 + x1) / 2, (y_back + YF) / 2, z - 0.3 - (z + 9) / 2))


def stairs(B, rng, x0, x1, z0, z1):
    n = max(3, round((z1 - z0) / 0.17))
    run = (x1 - x0) / n
    for i in range(n):
        zt = z0 + (z1 - z0) * (i + 1) / n
        B.box("path_v", (run + 0.02, 1.2 - YF, 0.14), (x0 + run * (i + 0.5), (1.2 + YF) / 2, zt - 0.07), tint=1 + kit.jit(rng, 0.1))
        B.box("stone_dark", (run + 0.02, 1.4 - YF, zt + 9), (x0 + run * (i + 0.5), (1.4 + YF) / 2 - 0.1, zt - 0.14 - (zt + 9) / 2))
        if rng.random() < 0.4:
            kit.moss_clump(B, x0 + run * i, YF - 0.1, zt - 0.1, rng, n=2, size=0.06)
    # 12-16：石阶底下原来只有每级一根一直插到画面底的方柱，像素化后两道堡坎中间夹出一根「带帽的柱子」
    # （制作人问「到底是石头还是房子」）。这里接着两边堡坎的错缝条石砌下去，石阶只露出上面一级级的踏步。
    # 用局部随机数，不碰主 rng（村子布局不变）。
    r = random.Random(int(x0 * 1000) + 77)
    yw = YF - 0.25
    zz, row = z0 - 0.26, 0
    while zz > z0 - 3.2:
        hh = r.uniform(0.26, 0.36)
        x = x0 - 0.3 - (r.uniform(0.2, 0.5) if row % 2 else 0.0)
        while x < x1 + 0.3:
            w = r.uniform(0.55, 1.15)
            xa, xb = max(x, x0 - 0.3), min(x + w, x1 + 0.3)
            if xb - xa > 0.08:
                B.box("stone_dark", (xb - xa - 0.03, 0.5, hh - 0.03), ((xa + xb) / 2, yw + (r.random() - 0.5) * 0.06, zz - hh / 2),
                      tint=(1 + (r.random() - 0.5) * 0.6) * max(0.45, 0.95 - 0.09 * row))
            x += w
        zz -= hh
        row += 1


def rail_h(B, rng, x0, x1, z, y, h=0.85, posts=None):
    """横栏：一根扶手 + 一道地栿，立柱只落在给定位置（默认两头）。人站的那一带（脚上 96px）不放密竖棂和多道横线（08 §2.3 干净活动区）。
    用发灰的老木：衬在雨雾前面反差小。"""
    for (zz, r) in ((h, 0.06), (0.12, 0.05)):
        B.beam("wood_old", (x0, y, z + zz), (x1, y, z + zz), r, tint=1.5)
    for x in (posts if posts is not None else (x0, x1)):
        B.beam("wood_old", (x, y, z), (x, y, z + h + 0.05), 0.07, tint=1.5)


def road_lamp(B, rng, x, z, y=1.35, lights=None):
    """坡口的引路灯：每段石阶顶上一盏点着的小灯。"""
    B.beam("wood_old", (x, y, z), (x, y, z + 1.55), 0.08)
    B.beam("wood_old", (x, y, z + 1.5), (x + 0.4, y, z + 1.55), 0.05)
    kit.lantern(B, x + 0.36, y, z + 1.52, rng, lit=True, r=0.13, h=0.28)
    kit.stone_pad(B, x, y, rng, z=z, s=0.3)
    if lights is not None:
        lights.append(("dim", x + 0.36, y - 0.5, z + 1.2))


# ---------------------------------------------------------------- 铺子与构筑

def wind_bell(B, rng, x, y, z):
    """风铎：檐角下一只小铜铃，铃舌上拴一条纸。"""
    B.beam("wood_old", (x, y, z), (x, y, z - 0.14), 0.015)
    B.cyl("brass", (x, y, z - 0.3), (x, y, z - 0.14), 0.085, seg=7, r2=0.045, tint=0.45)
    B.box("paper", (0.035, 0.01, 0.2), (x, y, z - 0.42), rot=(0, kit.jit(rng, 0.15), 0), tint=0.9)


def eave_horn(B, rng, x, y, z, sx):
    """飞檐角：从檐角再挑出去、往上卷的一根角梁，梁头下挂风铎。"""
    a, b, c = Vector((x - sx * 0.25, y, z - 0.04)), Vector((x + sx * 0.3, y, z + 0.12)), Vector((x + sx * 0.52, y, z + 0.42))
    B.beam("wood", a, b, 0.1, tint=0.9)
    B.beam("wood", b, c, 0.075, tint=0.9)
    B.beam("tile", b + Vector((0, 0, 0.06)), c + Vector((sx * 0.03, 0, 0.1)), 0.05)
    wind_bell(B, rng, x + sx * 0.3, y - 0.02, z + 0.08)


def tile_cat(B, rng, x, y, z, face=1, s=1.0):
    """瓦猫：蹲在脊上的陶猫（西南屋脊上的镇物；也是这座城里那只猫的远亲）。"""
    B.blob("tile", (x, y, z + 0.13 * s), 0.14 * s, rng, squash=(0.9, 0.8, 1.15), rough=0.03, tint=1.5)
    B.blob("tile", (x + face * 0.05 * s, y, z + 0.34 * s), 0.1 * s, rng, squash=(1, 1, 0.95), rough=0.03, tint=1.5)
    for dy in (-0.05, 0.05):
        B.cyl("tile", (x + face * 0.05 * s, y + dy * s, z + 0.4 * s), (x + face * 0.05 * s, y + dy * s * 1.3, z + 0.52 * s), 0.04 * s, seg=4, r2=0.005, tint=1.5)
    B.beam("tile", (x - face * 0.1 * s, y, z + 0.05 * s), (x - face * 0.22 * s, y, z + 0.3 * s), 0.035 * s, tint=1.5)


def lotus_post(B, rng, x, y, z, h=1.0):
    """望柱：方石柱，柱头一朵没开的莲苞。"""
    B.box("stone", (0.2, 0.2, h), (x, y, z + h / 2), tint=1.25)
    B.box("stone", (0.26, 0.26, 0.06), (x, y, z + h + 0.03), tint=1.3)
    B.blob("stone", (x, y, z + h + 0.2), 0.12, rng, squash=(1, 1, 1.45), rough=0.03, tint=1.35)


def balustrade(B, rng, x0, x1, y, z, z1=None, hgt=0.7):
    """石栏：望柱 + 素面栏板（z1 给了就是顺着坡走的斜栏）。"""
    z1 = z if z1 is None else z1
    n = max(1, round(abs(x1 - x0) / 1.25))
    for i in range(n + 1):
        t = i / n
        lotus_post(B, rng, x0 + (x1 - x0) * t, y, z + (z1 - z) * t, hgt + 0.2)
    for i in range(n):
        ta, tb = i / n, (i + 1) / n
        a = Vector((x0 + (x1 - x0) * ta, y, z + (z1 - z) * ta + hgt * 0.5))
        b = Vector((x0 + (x1 - x0) * tb, y, z + (z1 - z) * tb + hgt * 0.5))
        B.beam("stone", a, b, 0.09, hgt * 0.62, tint=1.05)
        B.beam("stone", a + Vector((0, 0, hgt * 0.42)), b + Vector((0, 0, hgt * 0.42)), 0.13, 0.08, tint=1.3)


def sumeru(B, rng, x0, x1, y0, y1, z, h=0.3, mat="stone", tint=0.95):
    """须弥座：上下出涩、中间束腰。"""
    xm, ym, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    B.box(mat, (w, d, h * 0.3), (xm, ym, z + h * 0.15), tint=tint)
    B.box(mat, (w - 0.2, d - 0.2, h * 0.4), (xm, ym, z + h * 0.5), tint=tint * 0.7)
    B.box(mat, (w, d, h * 0.3), (xm, ym, z + h * 0.85), tint=tint * 1.15)


def spout(B, rng, x, z):
    """堡坎上的出水石嘴（螭首的土办法：一块挑出去的条石，嘴下常年一道水渍和苔）。"""
    # 12-16：原来嘴下一条 0.5 宽、1.1 高的苔带加一道 1.5 米水痕，像素化后读成一根带帽的小柱子（像房子）。
    # 改成：挑出去的石嘴压薄，嘴上一个黑洞，嘴下一道细水痕和一小片湿苔，一看就是墙上的出水口。
    B.box("stone", (0.26, 0.6, 0.13), (x, YF - 0.65, z), tint=1.1)
    B.box("dark_in", (0.1, 0.02, 0.05), (x, YF - 0.96, z + 0.0))
    B.box("water", (0.035, 0.02, 0.9), (x, YF - 0.56, z - 0.52), tint=0.4)
    B.box("moss", (0.28, 0.04, 0.42), (x, YF - 0.52, z - 0.3), tint=0.6)
    kit.moss_clump(B, x, YF - 0.55, z - 0.15, rng, n=4, size=0.08)


def stone_pillar(B, rng, x, y, z):
    """送行石幢（经幢的样子）：须弥座、八棱柱身、三重收小的盘盖、莲苞顶；柱身缠着几条送行人系的布。"""
    sumeru(B, rng, x - 0.38, x + 0.38, y - 0.38, y + 0.38, z, 0.34)
    B.cyl("stone", (x, y, z + 0.34), (x, y, z + 2.1), 0.17, seg=8, r2=0.15, tint=1.2)
    for k, (r, zz) in enumerate(((0.36, 2.1), (0.27, 2.32), (0.2, 2.52))):
        B.cyl("stone", (x, y, z + zz), (x, y, z + zz + 0.1), r, seg=8, r2=r * 0.85, tint=1.25)
        B.cyl("stone", (x, y, z + zz + 0.1), (x, y, z + zz + 0.22), 0.11, seg=8, tint=0.9)
    B.blob("stone", (x, y, z + 2.86), 0.12, rng, squash=(1, 1, 1.5), rough=0.03, tint=1.3)
    for k in range(3):
        B.cyl("hemp" if k != 1 else "indigo", (x, y, z + 1.0 + 0.3 * k), (x, y, z + 1.09 + 0.3 * k), 0.19, seg=8, tint=1.3)
        B.box("hemp" if k != 1 else "indigo", (0.05, 0.01, 0.35), (x + 0.1 - 0.1 * k, y - 0.19, z + 0.85 + 0.3 * k), tint=1.3)


def fish_board(B, rng, x, y, z):
    """鱼梆：廊下吊的一条木鱼，送行的日子敲它招呼全村。"""
    for dx in (-0.25, 0.22):
        B.beam("wood_old", (x + dx, y, z), (x + dx, y, z - 0.3), 0.015)
    B.blob("wood_old", (x, y, z - 0.42), 0.3, rng, squash=(1.5, 0.45, 0.5), rough=0.04, tint=2.2)
    B.poly("wood_old", [Vector((x - 0.4, y, z - 0.42)), Vector((x - 0.68, y, z - 0.25)), Vector((x - 0.68, y, z - 0.6))], [(0, 1, 2)], tint=2.0)
    B.box("paper", (0.04, 0.32, 0.2), (x + 0.12, y, z - 0.42), tint=0.6)
    B.box("npc_dark", (0.05, 0.3, 0.05), (x + 0.33, y, z - 0.38))


def shrine(B, rng, x, y, z, lights):
    """土地龛：一块整石凿的小龛，券形龛口里一盏长明的小灯。"""
    B.box("stone", (0.8, 0.6, 0.2), (x, y, z + 0.1), tint=0.9)
    B.box("stone", (0.66, 0.5, 0.75), (x, y, z + 0.57), tint=1.1)
    for k in range(7):                                  # 券形龛口
        a = math.pi * k / 6
        B.box("dark_in", (0.1, 0.03, 0.12), (x + 0.17 * math.cos(a), y - 0.26, z + 0.62 + 0.17 * math.sin(a)))
    B.box("dark_in", (0.36, 0.03, 0.3), (x, y - 0.26, z + 0.47))
    B.box("glow", (0.07, 0.02, 0.1), (x, y - 0.28, z + 0.42))
    kit.roof(B, x - 0.6, x + 0.6, y - 0.5, y, z + 0.95, 0.5, rng, decay=0.5, upturn=0.25)
    kit.moss_clump(B, x - 0.3, y - 0.3, z + 0.02, rng, n=4, size=0.08)
    lights.append(("dim", x, y - 0.6, z + 0.45))


def lattice_diag(B, rng, cx, cz, y, w, h, lit=False):
    """斜格窗棂：外框 + 两个方向的斜棂（三交六椀的简化）+ 窗纸。"""
    f = 0.06
    for (sz, lc) in (((w + 2 * f, 0.07, f), (cx, y - 0.02, cz + h / 2 + f / 2)), ((w + 2 * f, 0.07, f), (cx, y - 0.02, cz - h / 2 - f / 2)),
                     ((f, 0.07, h), (cx - w / 2 - f / 2, y - 0.02, cz)), ((f, 0.07, h), (cx + w / 2 + f / 2, y - 0.02, cz))):
        B.box("wood", sz, lc, tint=kit.tint_of(rng))
    B.box("wood_old", (w + 0.3, 0.16, 0.05), (cx, y - 0.07, cz - h / 2 - f - 0.02))
    st = 0.2
    k = -h
    while k < w:
        for sg in (1, -1):
            xa, xb = max(0.0, k), min(w, k + h)
            if xb - xa > 0.03:
                za, zb = (xa - k), (xb - k)
                if sg < 0:
                    za, zb = h - za, h - zb
                B.beam("wood", (cx - w / 2 + xa, y - 0.03, cz - h / 2 + za), (cx - w / 2 + xb, y - 0.03, cz - h / 2 + zb), 0.028, 0.03, tint=0.8)
        k += st
    B.box("glow" if lit else "dark_in", (w, 0.01, h), (cx, y + 0.01, cz))


def beam_ends(B, rng, x0, x1, y, z, step=0.42):
    """檐下一排出头的梁头（耍头 / 霸王拳的朴素版）：端面的木色比梁身浅。"""
    x = x0
    z -= 0.2      # 12-16：梁头落到椽头下面一排，不再藏在连檐后面只露一条暗边
    while x <= x1 + 0.01:
        B.box("wood", (0.13, 0.3, 0.16), (x, y + 0.1, z), tint=0.9)
        B.box("wood_old", (0.075, 0.012, 0.09), (x, y - 0.056, z + 0.01), tint=(1.6, 1.7, 1.8))   # 木口缩进倒角里，四周留一圈暗棱
        x += step


def dougong(B, rng, x, y, z):
    """柱头一朵简化的斗拱：一斗两层拱。"""
    B.box("wood", (0.24, 0.24, 0.1), (x, y, z + 0.05), tint=1.1)
    B.box("wood", (0.56, 0.14, 0.1), (x, y, z + 0.16), tint=1.0)
    B.box("wood", (0.84, 0.12, 0.09), (x, y, z + 0.27), tint=1.1)
    for dx in (-0.36, 0.36):
        B.box("wood", (0.13, 0.16, 0.07), (x + dx, y, z + 0.2), tint=1.3)


def screen_wall(B, rng, x0, x1, y, z):
    """影壁：须弥座、土墙身、小青瓦压顶；壁心一个针眼纹（一只竖着的眼形环，中间一点铜）。"""
    xm = (x0 + x1) / 2
    sumeru(B, rng, x0 - 0.15, x1 + 0.15, y - 0.3, y + 0.3, z, 0.36)
    B.box("plaster", (x1 - x0, 0.3, 1.75), (xm, y, z + 0.36 + 0.875), tint=1.25)
    for sx in (-1, 1):
        B.box("stone", (0.22, 0.36, 1.75), (xm + sx * (x1 - x0) / 2, y, z + 0.36 + 0.875), tint=0.9)
    B.box("stone", (x1 - x0 + 0.3, 0.4, 0.12), (xm, y, z + 2.17), tint=1.0)
    zr = kit.roof(B, x0 - 0.4, x1 + 0.4, y - 0.55, y, z + 2.23, 0.55, rng, decay=0.4, upturn=0.35)
    ridge_crest(B, rng, x0 - 0.2, x1 + 0.2, y, zr)
    for k in range(16):                                 # 针眼：竖长的环
        a = math.tau * k / 16
        B.box("stone", (0.09, 0.04, 0.09), (xm + 0.24 * math.cos(a), y - 0.17, z + 1.25 + 0.5 * math.sin(a)), rot=(0, a, 0), tint=1.5)
    B.box("brass", (0.08, 0.04, 0.08), (xm, y - 0.17, z + 1.25))
    kit.moss_clump(B, x0 + 0.3, y - 0.35, z + 0.05, rng, n=5, size=0.09)


def ridge_crest(B, rng, x0, x1, y, z):
    """屋脊：正中一撮瓦片堆的脊花，两头翘起的脊尾。"""
    xm = (x0 + x1) / 2
    for i, (dx, h) in enumerate(((-0.24, 0.12), (-0.12, 0.2), (0.0, 0.3), (0.12, 0.2), (0.24, 0.12))):
        B.box("tile", (0.1, 0.12, h), (xm + dx, y, z + h / 2), tint=0.9)
    for sgn, xe in ((-1, x0), (1, x1)):
        B.beam("tile", (xe - sgn * 0.5, y, z + 0.02), (xe + sgn * 0.12, y, z + 0.3), 0.09, tint=0.9)


def hang_string(B, rng, x0, x1, y, z, mat="corn", n=None, drop=0.5):
    """檐下挂的一串东西（苞谷、干货）：一根横竿，下面一挂一挂。"""
    B.beam("wood_old", (x0, y, z), (x1, y, z), 0.035)
    n = n or max(2, int((x1 - x0) / 0.3))
    for i in range(n):
        x = x0 + 0.12 + (x1 - x0 - 0.24) * i / max(1, n - 1)
        L = drop * rng.uniform(0.6, 1.0)
        B.box(mat, (0.13, 0.12, L), (x, y, z - 0.05 - L / 2), tint=1 + kit.jit(rng, 0.25))


def cloth(B, rng, x0, x1, y0, y1, z0, z1, mat="hemp", sag=0.14, tint=1.0):
    """一块布棚：从 (y0,z0) 斜到 (y1,z1)，中间下兜。"""
    nx, ny = 8, 4
    verts, faces = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            verts.append(Vector((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v,
                                 z0 + (z1 - z0) * v - sag * math.sin(math.pi * u) * math.sin(math.pi * v))))
    for i in range(nx):
        for j in range(ny):
            q = i * (ny + 1) + j
            faces.append((q, q + ny + 1, q + ny + 2, q + 1))
    B.poly(mat, verts, faces, tint=tint)


def vat(B, rng, x, y, z, r=0.33, h=0.62, fill="indigo"):
    """大缸（染缸 / 水缸）。"""
    B.cyl("stone", (x, y, z), (x, y, z + h * 0.55), r * 0.8, seg=10, r2=r, tint=0.55)
    B.cyl("stone", (x, y, z + h * 0.55), (x, y, z + h), r, seg=10, r2=r * 0.85, tint=0.6)
    B.cyl(fill, (x, y, z + h - 0.03), (x, y, z + h + 0.005), r * 0.78, seg=10)


def bamboo(B, rng, x, y, z, n=7, h=6.0, lean=1.0):
    """一丛竹：细竿各往一边倒，竿梢带几团叶。"""
    for k in range(n):
        dx = kit.jit(rng, 0.5)
        hh = h * rng.uniform(0.7, 1.05)
        tip = Vector((x + dx + lean * rng.uniform(0.3, 1.4), y + kit.jit(rng, 0.4), z + hh))
        mid = Vector((x + dx + lean * 0.15, y, z + hh * 0.55))
        B.cyl("bamboo_g", (x + dx, y, z - 0.3), mid, 0.045, seg=5, tint=1.2)
        B.cyl("bamboo_g", mid, tip, 0.035, seg=5, r2=0.012, tint=1.2)
        for j in range(5):
            t = rng.uniform(0.35, 1.0)
            c = mid.lerp(tip, t) + Vector((kit.jit(rng, 0.35), kit.jit(rng, 0.3), kit.jit(rng, 0.25)))
            B.blob("bamboo_g", c, rng.uniform(0.28, 0.5), rng, squash=(1.5, 1, 0.45), tint=1 + kit.jit(rng, 0.25), rough=0.3)


def tier_roofs(B, rng, cx, w, z, tiers, y_front=-2.6, y_back=-0.6, lit=False, decay=0.3, shrink=0.24, finial=True, diag=False):
    """重檐亭顶：一层比一层收小的檐，层间一圈木格腰身，最上面一个宝顶。返回顶高。"""
    zt = z
    for t in range(tiers):
        ww = w * (1 - shrink * t)
        yf = y_front + 0.35 * t
        if t > 0:      # 腰身：一圈矮格窗
            B.box("plank", (ww * 0.8, 0.1, 0.62), (cx, yf + 0.75, zt + 0.25), tint=0.9)
            n = max(3, int(ww * 0.8 / 0.28))
            # 12-16：窗上下一道槛、一道额，窗间立短柱，都比窗面凸出来（不再是一块平板上开黑洞）
            for zz in (zt + 0.085, zt + 0.53):        # 槛、额压在窗框外沿，不挡亮窗
                B.box("wood", (ww * 0.8 + 0.12, 0.12, 0.08), (cx, yf + 0.66, zz), tint=1.0)
            if not (diag and lit and t == 1):
                for i in range(n + 1):
                    B.box("wood", (0.09, 0.12, 0.42), (cx - ww * 0.4 + ww * 0.8 * i / n, yf + 0.655, zt + 0.3), tint=0.95)
            if diag and lit and t == 1:
                lattice_diag(B, rng, cx, zt + 0.3, yf + 0.68, ww * 0.6, 0.34, lit=True)
            else:
                for i in range(n):
                    x = cx - ww * 0.4 + ww * 0.8 * (i + 0.5) / n
                    B.box("glow" if (lit and t == 1 and 0 < i < n - 1) else "dark_in", (ww * 0.8 / n - 0.07, 0.02, 0.3), (x, yf + 0.69, zt + 0.3))
            zt += 0.5
        zr = kit.roof(B, cx - ww / 2 - 0.5, cx + ww / 2 + 0.5, yf, y_back, zt, 0.42, rng, decay=decay, upturn=0.7)
        for sx in (-1, 1):
            eave_horn(B, rng, cx + sx * (ww / 2 + 0.5), yf - 0.03, zt + 0.62, sx)
        zt = zt + (zr - zt) * 0.6
    if finial == "needle":   # 脊刹：宝瓶上立一根长针，针眼里穿两根线，拉到两头的脊尾（这座城的针和线）
        B.cyl("stone", (cx, y_back, zr - 0.05), (cx, y_back, zr + 0.2), 0.24, seg=8, r2=0.16, tint=0.9)
        B.blob("stone", (cx, y_back, zr + 0.38), 0.19, rng, squash=(1, 1, 1), rough=0.03, tint=1.0)
        B.cyl("stone", (cx, y_back, zr + 0.5), (cx, y_back, zr + 0.62), 0.2, seg=8, r2=0.1, tint=1.0)
        B.cyl("wax", (cx, y_back, zr + 0.6), (cx, y_back, zr + 2.0), 0.055, seg=6, r2=0.012, tint=0.2)   # 压到灰白：V7 以上的白只留给烛塔
        B.box("dark_in", (0.03, 0.14, 0.16), (cx, y_back, zr + 1.62))
        ww = w * (1 - shrink * (tiers - 1))
        for sx in (-1, 1):
            B.beam("thread_taut", (cx, y_back, zr + 1.62), (cx + sx * (ww / 2 + 0.5), y_back, zr + 0.12), 0.028, tint=1.6)
    elif finial:       # 宝顶：石座 + 葫芦 + 一根针
        B.cyl("stone", (cx, y_back, zr - 0.05), (cx, y_back, zr + 0.18), 0.2, seg=8, r2=0.14, tint=0.7)
        B.blob("stone", (cx, y_back, zr + 0.34), 0.17, rng, squash=(1, 1, 1), rough=0.03, tint=0.75)
        B.blob("stone", (cx, y_back, zr + 0.56), 0.11, rng, squash=(1, 1, 1), rough=0.03, tint=0.75)
        B.cyl("stone", (cx, y_back, zr + 0.6), (cx, y_back, zr + 0.95), 0.03, seg=5, r2=0.008, tint=0.7)
    else:
        ridge_crest(B, rng, cx - w * (1 - shrink * (tiers - 1)) / 2, cx + w * (1 - shrink * (tiers - 1)) / 2, y_back, zr)
    return zr


def open_shop(B, rng, x0, w, y0, zg, lights, depth=2.8, f1=2.45, f2=2.2, decay=0.35, lit_up=(True, False), corn=True, attic=False, cat=True):
    """卸了门板的两层铺面：一层敞开（土墙、货架、柜台），二层板壁格窗带美人靠，青瓦坡顶带脊花。"""
    x1, xm = x0 + w, x0 + w / 2
    n = max(2, round(w / 1.9))
    xs = [x0 + w * i / n for i in range(n + 1)]
    zc, zt = zg + f1, zg + f1 + f2
    yf2 = y0 - 0.55
    B.box("stone", (w + 0.5, 0.5, 0.16), (xm, y0 - 0.15, zg + 0.08), tint=0.8)                    # 门前一步石阶
    for x in xs:
        zp = kit.stone_pad(B, x, y0, rng, z=zg + 0.1)
        B.beam("wood", (x, y0, zp), (x, y0, zc), 0.17, tint=kit.tint_of(rng))
        B.beam("wood", (x, yf2, zc - 0.1), (x, yf2, zt), 0.15, tint=kit.tint_of(rng))
        B.beam("wood", (x, y0 + 0.2, zc - 0.05), (x, yf2 - 0.25, zc - 0.05), 0.13, 0.17, tint=kit.tint_of(rng))
        B.beam("wood", (x, y0 - 0.02, zc - 0.75), (x, yf2 + 0.05, zc - 0.12), 0.08, tint=kit.tint_of(rng))   # 撑拱
        kit.hanging_post(B, x, yf2, zc, rng, length=0.45)
    B.box("wood_old", (w, depth, 0.1), (xm, y0 + depth / 2, zg + 0.13), tint=0.9)                 # 铺面地板
    B.box("plaster", (w, 0.08, f1), (xm, y0 + depth, zg + f1 / 2), tint=1 + kit.jit(rng, 0.05))   # 后墙：土墙
    B.box("wood_old", (w, 0.1, 0.75), (xm, y0 + depth - 0.06, zg + 0.5), tint=0.75)               # 墙裙
    B.box("wood_old", (w, depth, 0.1), (xm, y0 + depth / 2, zc - 0.05), tint=0.7)                 # 楼板
    for gx in (x0 + 0.04, x1 - 0.04):
        kit.plank_wall(B, y0 + 0.15, y0 + depth, zg + 0.08, zc - 0.1, gx, rng, decay=decay, side=True)
        kit.plank_wall(B, yf2 + 0.1, y0 + depth, zc + 0.1, zt - 0.05, gx, rng, decay=decay, side=True)
    kit.bay_beam(B, xs, x0 - 0.25, x1 + 0.25, y0 - 0.02, zc, 0.2, 0.22, kit.tint_of(rng), post_w=0.2)      # 12-16：按柱分间
    kit.bay_beam(B, xs, x0 - 0.2, x1 + 0.2, yf2, zc + 0.02, 0.18, 0.2, kit.tint_of(rng), post_w=0.18)
    # 卸下来的门板靠在一头
    for k in range(4):
        B.box("plank", (0.3, 0.05, 1.9), (x1 - 0.25 - 0.07 * k, y0 + 0.3 + 0.07 * k, zg + 1.1), rot=(0.1, 0, 0), tint=0.8 + 0.08 * k)
    # 二层：板壁 + 格窗 + 美人靠
    kit.plank_wall(B, x0, x1, zc + 0.1, zt - 0.05, yf2 + 0.1, rng, decay=decay)
    B.box("dark_in", (w, 0.05, f2), (xm, yf2 + 0.2, zc + f2 / 2))
    lattice_diag(B, rng, x0 + w * 0.3, zc + f2 * 0.56, yf2 + 0.05, 1.1, 0.95, lit=lit_up[0])
    lattice_diag(B, rng, x0 + w * 0.72, zc + f2 * 0.56, yf2 + 0.05, 1.1, 0.95, lit=lit_up[1])
    beam_ends(B, rng, x0 - 0.6, x1 + 0.6, yf2 - 0.85, zt - 0.1)
    beam_ends(B, rng, x0, x1, yf2 - 0.2, zc - 0.02, step=0.5)
    kit.railing(B, x0 - 0.1, x1 + 0.1, zc + 0.08, yf2 - 0.4, rng, h=0.75)
    B.box("wood_old", (w + 0.4, 0.5, 0.06), (xm, yf2 - 0.18, zc + 0.1), tint=0.8)
    zr = kit.roof(B, x0 - 1.0, x1 + 1.0, yf2 - 1.0, y0 + depth / 2, zt, 0.48, rng, decay=decay, upturn=0.55)
    if attic:        # 屋顶上再冒一层小阁：重檐灯楼，全村天际线的一个尖
        zr = tier_roofs(B, rng, xm, w * 0.62, zt + (zr - zt) * 0.72, 2, y_front=yf2 - 0.55, y_back=y0 + depth / 2, lit=True, decay=decay,
                        shrink=0.3, finial=False, diag=True)
    else:
        ridge_crest(B, rng, x0 - 0.9, x1 + 0.9, y0 + depth / 2, zr)
        for sx, xe in ((-1, x0 - 1.0), (1, x1 + 1.0)):
            eave_horn(B, rng, xe, yf2 - 1.02, zt + 0.42, sx)
    if cat:
        tile_cat(B, rng, x0 - 0.3 if not attic else x1 + 0.4, y0 + depth / 2, (zt + (zr - zt) * (1.0 if not attic else 0.0)) if not attic else zt + 1.35, face=1 if not attic else -1)
    for gx in (x0 - 0.02, x1 + 0.02):
        kit.gable_end(B, gx, yf2 - 0.2, y0 + depth / 2, zt, zt + math.tan(0.48) * (y0 + depth / 2 - yf2 + 1.0), rng, decay)
    if corn:
        hang_string(B, rng, x0 + 0.3, x0 + w * 0.45, yf2 - 0.75, zt - 0.12, "corn", drop=0.55)
        hang_string(B, rng, x0 + w * 0.62, x0 + w * 0.8, yf2 - 0.75, zt - 0.12, "chili", drop=0.7)
    lights.append(("shop", xm, y0 + depth * 0.5, zg + f1 * 0.7))
    lights.append(("spill", xm, y0 - 0.4, zg + 1.2))
    return dict(zc=zc, zt=zt, yf2=yf2, xs=xs)


def shelf(B, rng, x0, x1, y, z, rows=3, goods=("paper", "straw", "brass")):
    for r in range(rows):
        zz = z + 0.42 * r
        B.box("wood_old", (x1 - x0, 0.22, 0.04), ((x0 + x1) / 2, y, zz))
        x = x0 + 0.1
        while x < x1 - 0.1:
            ww, hh = rng.uniform(0.1, 0.22), rng.uniform(0.1, 0.26)
            B.box(rng.choice(goods), (ww, 0.14, hh), (x + ww / 2, y, zz + 0.02 + hh / 2), tint=rng.uniform(0.35, 0.8))
            x += ww + rng.uniform(0.05, 0.25)


def sign(B, rng, x, y, z_top, kind):
    """幌子：挑出去的一根杆，下面吊一块木头做的实物形。"""
    B.beam("wood", (x - 0.5, y, z_top), (x + 0.2, y, z_top), 0.07)
    B.beam("wood", (x - 0.5, y, z_top - 0.4), (x - 0.05, y, z_top - 0.02), 0.04)
    B.beam("wood", (x, y, z_top), (x, y, z_top - 0.2), 0.02)
    z = z_top - 0.2
    if kind == "knife":      # 一把木头大刀，刀尖朝下
        B.box("wood_old", (0.08, 0.04, 0.24), (x, y, z - 0.12))
        B.box("wood_old", (0.3, 0.05, 0.06), (x, y, z - 0.26))
        B.box("hemp", (0.16, 0.03, 0.85), (x + 0.02, y, z - 0.7), tint=0.8)
        B.box("paper", (0.05, 0.02, 0.3), (x, y, z - 1.3), tint=0.7)
    elif kind == "teapot":
        B.blob("brass", (x, y, z - 0.27), 0.25, rng, squash=(1, 0.5, 0.85), rough=0.03)
        B.beam("brass", (x + 0.17, y, z - 0.3), (x + 0.4, y, z - 0.12), 0.05)
        B.box("brass", (0.1, 0.05, 0.06), (x, y, z - 0.05))
        B.box("hemp", (0.05, 0.02, 0.3), (x, y, z - 0.65), tint=0.7)
    elif kind == "lantern":
        kit.lantern(B, x, y, z, rng, lit=True, r=0.26, h=0.55)


def tea_stall(B, rng, x0, z, lights):
    x1 = x0 + 3.2
    # 小青瓦披檐（后高前低）+ 檐口一圈短麻布帘，帘上两块蓝靛补丁
    for (x, yy, h) in ((x0, 0.2, 2.3), (x1, 0.2, 2.3), (x0, 2.5, 3.2), (x1, 2.5, 3.2)):
        kit.stone_pad(B, x, yy, rng, z=z, s=0.26)
        B.beam("wood_old", (x, yy, z), (x, yy, z + h), 0.09)
    B.beam("wood_old", (x0 - 0.3, 0.2, z + 2.3), (x1 + 0.3, 0.2, z + 2.3), 0.08)
    kit.roof(B, x0 - 0.6, x1 + 0.6, -0.35, 2.6, z + 2.36, 0.3, rng, decay=0.55, upturn=0.35)
    for i in range(10):
        u = x0 - 0.2 + (x1 - x0 + 0.4) * i / 9
        B.box("indigo" if i in (3, 7) else "hemp", (0.33, 0.02, 0.3 + 0.05 * (i % 2)), (u, 0.1, z + 2.1), tint=1.3 if i in (3, 7) else 0.55 + 0.1 * (i % 3))
    B.box("plaster", (x1 - x0, 0.1, 1.5), ((x0 + x1) / 2, 2.55, z + 0.75), tint=0.9)        # 棚后一道矮土墙
    shelf(B, rng, x0 + 1.7, x1 - 0.15, 2.4, z + 0.95, rows=2, goods=("brass", "paper", "stone"))
    kit.lantern(B, x0 + 0.3, -0.1, z + 2.05, rng, lit=True, r=0.15, h=0.32)
    kit.lantern(B, x1 - 0.3, -0.1, z + 2.05, rng, lit=True, r=0.13, h=0.28)
    sign(B, rng, x0 - 0.45, 0.2, z + 2.2, "teapot")
    # 泥灶 + 大铜壶 + 一摞蒸笼
    B.box("stone", (0.85, 0.65, 0.62), (x0 + 0.8, 0.95, z + 0.31), tint=0.6)
    B.box("glow", (0.22, 0.02, 0.18), (x0 + 0.8, 0.61, z + 0.2))
    B.blob("brass", (x0 + 0.62, 0.95, z + 0.9), 0.3, rng, squash=(1, 1, 0.8), rough=0.03)
    B.beam("brass", (x0 + 0.82, 0.95, z + 0.95), (x0 + 1.16, 0.95, z + 1.22), 0.05)
    for k in range(3):
        B.cyl("straw", (x0 + 1.5, 1.6, z + 0.62 + 0.16 * k), (x0 + 1.5, 1.6, z + 0.76 + 0.16 * k), 0.26, seg=10, tint=0.8)
    B.box("stone", (0.6, 0.5, 0.62), (x0 + 1.5, 1.6, z + 0.31), tint=0.55)
    lights.append(("dim", x0 + 0.8, 0.3, z + 1.0))
    lights.append(("spill", x0 + 2.0, 1.2, z + 1.9))
    # 矮桌 + 条凳 + 茶碗
    B.box("wood_old", (0.9, 0.55, 0.06), (x0 + 2.2, 0.7, z + 0.55))
    for dx in (-0.38, 0.38):
        B.box("wood_old", (0.06, 0.45, 0.52), (x0 + 2.2 + dx, 0.7, z + 0.26))
    for dx in (-0.2, 0.15):
        B.box("paper", (0.1, 0.1, 0.05), (x0 + 2.2 + dx, 0.6, z + 0.6))
    B.box("wood_old", (0.8, 0.25, 0.05), (x0 + 1.6, 0.3, z + 0.4))
    for dx in (-0.33, 0.33):
        B.box("wood_old", (0.05, 0.22, 0.38), (x0 + 1.6 + dx, 0.3, z + 0.2))
    V.traveller(B, rng, x0 + 1.6, 0.3, z - 0.04)
    B.cyl("straw", (x0 + 1.15, 0.0, z), (x0 + 1.15, 0.0, z + 0.45), 0.2, seg=8, r2=0.24)    # 背篓
    V.tea_woman(B, rng, x0 + 2.95, 0.55, z)
    vat(B, rng, x1 + 0.45, 1.6, z, fill="water")


def indigo_yard(B, rng, x0, x1, z):
    """晒坪：两排高架晾着长短不一的蓝靛布，三口染缸，几只鸡。"""
    for (y, top) in ((1.4, 3.3), (2.3, 3.9)):
        for x in (x0, x1):
            B.beam("wood_old", (x, y, z), (x, y, z + top + 0.1), 0.07)
            B.beam("wood_old", (x - 0.35, y, z), (x, y, z + 1.0), 0.05)
        B.beam("wood_old", (x0 - 0.25, y, z + top), (x1 + 0.25, y, z + top), 0.05)
        n = 4
        for i in range(n):
            x = x0 + 0.26 + (x1 - x0 - 0.52) * i / (n - 1) + kit.jit(rng, 0.03)
            L = rng.uniform(1.6, 2.7) if y < 2 else rng.uniform(1.2, 2.0)
            B.box("indigo", (0.46, 0.02, L), (x, y, z + top - 0.02 - L / 2), rot=(0, kit.jit(rng, 0.015), 0),
                  tint=rng.choice((0.75, 1.0, 1.0, 1.35, 1.8)))
        if y < 2:       # 前排夹一匹没染的白坯布
            B.box("hemp", (0.46, 0.02, 1.5), (x0 + 0.26 + (x1 - x0 - 0.52) * 2 / (n - 1), y - 0.02, z + top - 0.77), tint=1.3)
    for i, dx in enumerate((0.1, 0.85, 1.6)):
        vat(B, rng, x0 + dx + 0.2, 0.45, z, r=0.3 + 0.04 * (i % 2), h=0.6)
    B.beam("wood_old", (x0 + 0.3, 0.3, z + 0.6), (x0 + 0.5, 0.6, z + 1.25), 0.035)          # 搅缸的棍
    for (cx, cy) in ((x1 - 0.5, 0.3), (x1 + 0.3, 0.1), (x1 - 0.1, 0.9)):                    # 鸡
        B.blob("hemp", (cx, cy, z + 0.14), 0.13, rng, squash=(1.3, 0.8, 1), rough=0.1, tint=0.7)
        B.blob("hemp", (cx + 0.13, cy, z + 0.26), 0.06, rng, rough=0.1, tint=0.7)


def big_tree(B, rng, x, y, z):
    """老黄葛树：粗干、几股大杈，叶子是很多小团攒成的几朵云；树下一圈石凳，枝上系着几条祈愿的布条。"""
    B.cyl("wood_old", (x, y, z - 0.5), (x + 0.2, y, z + 3.4), 0.55, seg=8, r2=0.36)
    for k in range(6):                                  # 板根
        a = rng.uniform(0, math.tau)
        B.cyl("wood_old", (x + 1.0 * math.cos(a), y + 0.5 * math.sin(a), z - 0.2), (x + 0.05, y, z + 1.2), 0.17, seg=5, r2=0.1)
    for k in range(10):                                 # 树下一圈石
        a = math.tau * k / 10
        B.box("stone", (0.5, 0.4, 0.4), (x + 1.5 * math.cos(a), y + 0.9 * math.sin(a), z + 0.2), rot=(0, 0, a), tint=0.7)
    for (dx, dz, r, n) in ((-2.6, 2.0, 0.2, 60), (-0.8, 3.6, 0.2, 70), (1.1, 3.0, 0.2, 60), (2.8, 1.7, 0.17, 50), (0.4, 1.6, 0.14, 30)):
        tip = Vector((x + dx, y + 0.3, z + 3.2 + dz))
        B.cyl("wood_old", (x + 0.2, y, z + 3.2), tip, r, seg=6, r2=r * 0.4)
        for k in range(n):
            a, rr = rng.uniform(0, math.tau), rng.uniform(0.2, 1.6)
            c = tip + Vector((rr * 1.3 * math.cos(a), kit.jit(rng, 0.7), rr * 0.62 * math.sin(a) + 0.25))
            B.blob("leaf", c, rng.uniform(0.18, 0.36), rng, squash=(1.5, 1, 0.55),
                   tint=(1 + kit.jit(rng, 0.25)) * (1.5 if c.z > tip.z + 0.25 else (1.0 if c.z > tip.z - 0.1 else 0.7)), rough=0.3)
    for k in range(7):                                  # 祈愿布条
        bx = x + rng.uniform(-2.2, 2.4)
        B.box("hemp" if k % 3 else "indigo", (0.06, 0.01, rng.uniform(0.4, 0.8)), (bx, y - 0.9, z + 3.3 + rng.uniform(0, 0.6)),
              rot=(0, kit.jit(rng, 0.15), 0), tint=1.2)


def drum_tower(B, rng, cx, y, z, tiers=5, w=3.8):
    """鼓楼：寨子里最高的木楼，四根通天柱，密檐一层层收上去，顶上一座小亭；送行那天全寨在楼下聚齐。"""
    for sx in (-1, 1):
        B.beam("wood", (cx + sx * w * 0.44, y - 1.3, z), (cx + sx * w * 0.36, y - 1.3, z + 2.3), 0.3, tint=kit.tint_of(rng))
        B.beam("wood", (cx + sx * w * 0.15, y - 1.3, z), (cx + sx * w * 0.14, y - 1.3, z + 2.3), 0.22, tint=kit.tint_of(rng))
    B.box("dark_in", (w * 0.8, 1.6, 2.2), (cx, y, z + 1.1))
    B.box("wood", (w * 0.95, 0.2, 0.22), (cx, y - 1.35, z + 2.15))
    zt = z + 2.2
    for t in range(tiers):
        ww = w * (1 - 0.115 * t)
        kit.roof(B, cx - ww / 2 - 0.45, cx + ww / 2 + 0.45, y - 1.9 + 0.13 * t, y - 0.3, zt, 0.5, rng, decay=0.3, upturn=0.75)
        for sx in (-1, 1):
            eave_horn(B, rng, cx + sx * (ww / 2 + 0.45), y - 1.93 + 0.13 * t, zt + 0.66, sx)
        B.box("plank", (ww * 0.7, 0.1, 0.46), (cx, y - 0.85 + 0.13 * t, zt + 0.8), tint=0.85)
        zt += 0.74
    ww = w * (1 - 0.115 * tiers)
    return tier_roofs(B, rng, cx, ww * 0.62, zt + 0.25, 2, y_front=y - 1.3, y_back=y - 0.3, shrink=0.35)


def pavilion(B, rng, x0, x1, z):
    """送行亭：石台基、重檐亭顶带宝顶，檐下一排没点的白灯笼，一家人坐着看塔。"""
    yf, yb = 0.35, 2.7
    xm = (x0 + x1) / 2
    sumeru(B, rng, x0 - 0.5, x1 + 0.5, yf - 0.45, yb + 0.45, z, 0.16)
    for x in (x0, xm, x1):
        for y in (yf, yb):
            kit.stone_pad(B, x, y, rng, z=z + 0.14, s=0.34)
            B.beam("wood", (x, y, z + 0.35), (x, y, z + 2.6), 0.16, tint=kit.tint_of(rng))
            for sx in ((1,) if x == x0 else (-1,) if x == x1 else (-1, 1)):    # 雀替（12-16：卷云弧的木托，不是一根斜棍）
                kit.bracket(B, x + sx * 0.08, y, z + 2.46, sx, L=0.5, H=0.36, t=0.09)
    for y in (yf, yb):
        kit.bay_beam(B, (x0, xm, x1), x0 - 0.25, x1 + 0.25, y, z + 2.55, 0.16, 0.18, kit.tint_of(rng), post_w=0.18)
    tier_roofs(B, rng, xm, x1 - x0 + 1.0, z + 2.6, 2, y_front=yf - 1.0, y_back=(yf + yb) / 2, decay=0.3, shrink=0.42)
    for i in range(7):
        kit.lantern(B, x0 + 0.3 + (x1 - x0 - 0.6) * i / 6, yf - 0.25, z + 2.46, rng, r=0.13 + 0.03 * (i % 2), h=0.3)
    rail_h(B, rng, xm + 0.2, x1 - 0.1, z + 0.14, yb - 0.1, h=0.75)
    rail_h(B, rng, x0 + 0.1, xm - 0.2, z + 0.14, yb - 0.1, h=0.75)
    B.box("wood_old", (0.8, 0.3, 0.05), (x0 + 0.45, 1.1, z + 0.56))                     # 条凳
    for dx in (-0.33, 0.33):
        B.box("wood_old", (0.06, 0.26, 0.4), (x0 + 0.45 + dx, 1.1, z + 0.34))
    V.granny(B, rng, x0 + 0.4, 1.1, z + 0.12)
    V.mourner(B, rng, x0 + 1.62, 0.0, z + 0.14)        # 站到柱子前面、亭口的天光里
    B.box("wood_old", (0.6, 0.3, 0.05), (x1 - 0.4, 1.0, z + 0.5))
    for dx in (-0.25, 0.25):
        B.box("wood_old", (0.05, 0.26, 0.36), (x1 - 0.4 + dx, 1.0, z + 0.32))
    V.child(B, rng, x1 - 0.42, 1.0, z + 0.5)


def bridge(B, OV, BK, rng, x0, x1, z, lights):
    """风雨廊桥（全村主景）：两岸石台 + 涧心一个石墩，墩上层层挑出的伸臂木托着桥面；
    长廊通檐，上面三座桥亭——中间三重檐带宝顶，两头两重檐；梁下挂满送过的人的名签，记事先生在廊里。
    靠镜头一侧的柱子放进 OV（盖在主角前面）：人是从廊里穿过去的。"""
    xa, xb, xc = x0 - 1.0, x1 + 1.0, (x0 + x1) / 2
    # 涧心石墩（分水尖朝上游，这里只看得见正面的条石）
    zz, k = z - 1.05, 0
    while zz > z - 6.0:
        hw = 0.8 + 0.035 * k
        # 12-16：原来每层一整块条石（正面一块平的浅灰）。随机数照旧取，正面拆成两三块错缝的料石，
        # 块块起棱、越往下越湿越暗；最上一层是挑出来的盖石，托着伸臂木
        cxk, tk = xc + kit.jit(rng, 0.02), (1 + kit.jit(rng, 0.2)) * 0.8
        B._plain("stone", (hw * 2 - 0.1, 3.6, 0.36), Matrix.Translation((cxk, -0.55, zz - 0.19)), tk * 0.8)
        if k == 0:
            B._block("stone", (hw * 2 + 0.24, 4.1, 0.3), Matrix.Translation((cxk, -0.7, zz - 0.15)), tk * 1.05, e=0.045, stone=True)
        else:
            rk = random.Random(9100 + k)
            xx = cxk - hw + (rk.uniform(0.15, 0.45) if k % 2 else 0.0)
            edges = [cxk - hw]
            while xx < cxk + hw - 0.35:
                if xx > cxk - hw + 0.3:
                    edges.append(xx)
                xx += rk.uniform(0.55, 0.95)
            edges.append(cxk + hw)
            for ea, eb in zip(edges, edges[1:]):
                B.box("stone", (eb - ea - 0.025, 0.5, 0.35), ((ea + eb) / 2, -2.4 + rk.uniform(-0.015, 0.015), zz - 0.19),
                      tint=tk * (1 + rk.uniform(-0.13, 0.13)) * max(0.62, 1 - 0.045 * k))
        if rng.random() < 0.4:
            kit.moss_clump(B, xc + kit.jit(rng, hw), -2.7, zz, rng, n=3, size=0.09)
        zz -= 0.38
        k += 1
    # 伸臂木：一层比一层探得远，梁头露在正面
    for layer in range(3):
        zl = z - 0.92 + 0.26 * layer
        reach = 0.55 + 0.6 * layer
        for (cx, half) in ((xc, 0.85 + reach), (x0 - 0.3, 0.3 + reach), (x1 + 0.3, 0.3 + reach)):
            for y in (-2.45, -1.2, 0.05, 1.15):
                t = (1 + kit.jit(rng, 0.15)) * (1.15 if y < -2 else 0.9)
                if y < -2:   # 12-16：朝镜头这一根，两头做成斜切的梁头（上半截是浅木口，下半截斜着收回去）
                    B.box("wood", (half * 2 - 0.4, 0.24, 0.22), (cx, y, zl), tint=t)
                    for sx in (-1, 1):
                        kit.profile_prism(B, "wood", [(0.0, 0.11), (0.2, 0.11), (0.2, 0.0), (0.07, -0.11), (0.0, -0.11)],
                                          cx + sx * (half - 0.2), y, zl, sx, 0.24, tint=t)
                        for dz in (-0.045, 0.045):         # 上下两层伸臂木之间穿的木销
                            kit.peg(B, cx + sx * (half - 0.32), y - 0.13, zl + dz)
                else:
                    B.box("wood", (half * 2, 0.24, 0.22), (cx, y, zl), tint=t)
        for xq in (xc - 0.5, xc + 0.5, x0 + 0.1, x1 - 0.1):   # 横垫木
            B.box("wood_old", (0.2, 4.0, 0.06), (xq, -0.7, zl + 0.13), tint=0.8)
    for y in (-2.45, -1.2, 0.05, 1.15):          # 通长大梁
        B.box("wood", (xb - xa, 0.26, 0.24), ((xa + xb) / 2, y, z - 0.17), tint=1.0 if y < -2 else 0.8)
    x = xa
    while x < xb:                                # 桥面板
        w = rng.uniform(0.5, 0.9)                 # 宽板：桥面和石板路一样是一条读得出来的亮带，不切成密竖纹
        B.box("deck", (w - 0.02, 4.0, 0.1), (x + w / 2, -0.7, z - 0.05), tint=1 + kit.jit(rng, 0.12))
        x += w
    # 廊：柱、额枋、雀替、美人靠
    n = 9
    posts = [xa + 0.2 + (xb - xa - 0.4) * i / (n - 1) for i in range(n)]
    for i, px in enumerate(posts):
        if i % 2 == 0:       # 里外两排柱子对齐：正面看只有 5 根，廊里人站的那一带留给雨雾（08 §2.3 干净活动区）
            B.beam("wood", (px, 1.25, z), (px, 1.25, z + 2.75), 0.16, tint=kit.tint_of(rng))
            OV.beam("wood", (px, -2.5, z), (px, -2.5, z + 2.75), 0.15, tint=kit.tint_of(rng))
            for sx in (-1, 1):
                if 0 <= i + sx < n:
                    kit.bracket(OV, px + sx * 0.075, -2.5, z + 2.62, sx, L=0.5, H=0.4, t=0.09)   # 12-16：雀替
        for sx in (-1, 1):
            if i % 2 == 0 and 0 <= i + sx < n:
                kit.bracket(B, px + sx * 0.08, 1.25, z + 2.62, sx, L=0.5, H=0.4, t=0.09)
    for (Bq, y) in ((B, 1.25), (OV, -2.5)):           # 12-16：额枋按柱分间，柱从前面穿过、两头出头、柱上销头
        kit.bay_beam(Bq, [p for i, p in enumerate(posts) if i % 2 == 0], xa - 0.25, xb + 0.25, y, z + 2.72, 0.16, 0.2,
                     kit.tint_of(rng), post_w=0.17)
    B.box("wood", (xb - xa, 0.12, 0.1), ((xa + xb) / 2, 1.25, z + 2.2), tint=0.9)
    rail_h(B, rng, xa + 0.3, xb - 0.3, z, 1.2, h=0.85, posts=[p for i, p in enumerate(posts) if i % 2 == 0])
    B.box("wood_old", (xb - xa - 0.6, 0.4, 0.06), ((xa + xb) / 2, 0.95, z + 0.45), tint=0.9)      # 靠里的一条长凳
    # 屋面：通檐一道，上面三座桥亭
    zr = kit.roof(B, xa - 0.9, xb + 0.9, -3.5, -0.6, z + 2.78, 0.30, rng, decay=0.35, upturn=0.75)
    zt = z + 2.78 + (zr - z - 2.78) * 0.55
    zl = tier_roofs(B, rng, xa + 1.5, 2.3, zt, 2, decay=0.35, shrink=0.3, finial=False)
    zq = tier_roofs(B, rng, xb - 1.5, 2.3, zt, 2, decay=0.35, shrink=0.3, finial=False)
    tile_cat(B, rng, xa + 1.0, -0.6, zl + 0.02, face=-1)
    tile_cat(B, rng, xb - 1.0, -0.6, zq + 0.02, face=1)
    top = tier_roofs(B, rng, xc, 3.4, zt + 0.1, 3, lit=True, decay=0.3, shrink=0.26, finial="needle", diag=True)
    for sx, xe in ((-1, xa - 0.9), (1, xb + 0.9)):       # 通檐两头的飞檐角
        eave_horn(B, rng, xe, -3.52, z + 2.78 + 0.6, sx)
    beam_ends(B, rng, xa - 0.4, xb + 0.4, -3.2, z + 2.7, step=0.55)
    for px in posts:
        dougong(B, rng, px, 1.25, z + 2.42)
    fish_board(B, rng, xa + 0.75, 0.2, z + 2.6)
    lights.append(("spill", xc, -2.2, zt + 1.3))
    # 檐下一排送行白灯笼（不点），两头桥口各一盏点着的
    for i in range(len(posts) - 1):
        lx = (posts[i] + posts[i + 1]) / 2
        edge = i in (0, len(posts) - 2)
        kit.lantern(OV, lx, -2.6, z + 2.62, rng, lit=edge, r=0.15 if edge else 0.12, h=0.32 if edge else 0.26)
        if edge:
            lights.append(("spill", lx, -2.2, z + 1.9))
    # 名签：一张纸一个名字，长短不齐，挂在梁下高处（不进人头以下那条干净带），越靠塔的一头越密
    for row_y, row_z in ((1.1, z + 2.62), (0.35, z + 2.68)):
        x = xa + 0.4
        while x < xb - 0.3:
            L = rng.uniform(0.16, 0.42)             # 短签：下沿不低于人头上方半米
            B.box("paper", (0.08, 0.01, L), (x, row_y, row_z - 0.12 - L / 2), rot=(0, kit.jit(rng, 0.06), 0), tint=rng.uniform(0.6, 1.0))
            x += rng.uniform(0.16, 0.5) * (1.35 - 0.7 * (x - xa) / (xb - xa))
    # 记事先生：廊心靠里，矮桌、一摞册子、一盏小灯、笔架
    dx0 = xc - 1.0
    B.box("wood_old", (0.9, 0.5, 0.06), (dx0 + 0.6, 0.45, z + 0.5))
    for dx in (-0.38, 0.38):
        B.box("wood_old", (0.06, 0.45, 0.48), (dx0 + 0.6 + dx, 0.45, z + 0.24))
    B.box("paper", (0.24, 0.2, 0.12), (dx0 + 0.35, 0.45, z + 0.59), tint=0.8)
    B.box("paper", (0.3, 0.22, 0.02), (dx0 + 0.75, 0.4, z + 0.54), tint=0.9)
    B.box("glow", (0.05, 0.05, 0.1), (dx0 + 0.98, 0.45, z + 0.6))
    lights.append(("spill", dx0 + 0.9, 0.2, z + 1.0))
    V.clerk(B, rng, dx0 - 0.05, 0.5, z)
    # 桥口：一头立送行石幢，两头各一段望柱石栏、一对石灯（须弥座）
    stone_pillar(B, rng, xa - 1.15, 2.1, z)
    balustrade(B, rng, xa - 0.95, xa - 0.1, 1.6, z, hgt=0.6)
    balustrade(B, rng, xb + 0.1, xb + 1.6, 1.6, z, hgt=0.6)
    for px in (xa - 0.45, xb + 0.4):
        sumeru(B, rng, px - 0.22, px + 0.22, 0.9, 1.3, z, 0.3)
        B.box("stone", (0.24, 0.24, 0.5), (px, 1.1, z + 0.55), tint=1.0)
        B.box("glow", (0.17, 0.17, 0.2), (px, 1.1, z + 0.9))
        B.box("stone", (0.5, 0.5, 0.08), (px, 1.1, z + 1.04), tint=1.1)
        B.box("stone", (0.26, 0.26, 0.1), (px, 1.1, z + 1.13), tint=1.1)
        lights.append(("dim", px, 0.6, z + 0.9))
    # 12-16：桥底下。原来从石墩两边的缝直接看到远处雾里的涧，是一块浅灰的空。
    # 补上背阴的涧壁（错缝毛石，起棱，越往下越暗）和石墩左边一线跌水
    rg = random.Random(1612)
    B._plain("stone_dark", (x1 - x0 + 1.4, 0.1, 5.8), Matrix.Translation((xc, 2.85, z - 3.4)), 1.0)   # 石缝后面不透空
    zz, row = z - 0.45, 0
    while zz > z - 6.0:
        hh = rg.uniform(0.26, 0.6)
        xx = x0 - 0.6 - rg.uniform(0.0, 0.5)
        while xx < x1 + 0.6:
            ww = rg.uniform(0.45, 1.5)
            hk = hh * rg.uniform(0.7, 1.0)
            B.box("stone", (ww - 0.05, 0.6, hk - 0.04), (xx + ww / 2, 2.35 + rg.uniform(-0.12, 0.12), zz - hh / 2 + rg.uniform(-0.05, 0.05)),
                  rot=(rg.uniform(-0.06, 0.06), rg.uniform(-0.09, 0.09), rg.uniform(-0.1, 0.1)),
                  tint=rg.uniform(0.85, 1.3) * max(0.55, 1 - 0.05 * row))
            if rg.random() < 0.2:
                kit.moss_clump(B, xx + ww / 2, 2.0, zz - 0.02, rg, n=3, size=0.08)
            xx += ww
        zz -= hh
        row += 1
    # 山涧两岸的乱石、涧底的水
    for xe, sgn in ((x0, 1), (x1, -1)):
        for k in range(30):
            B.box("stone", (rng.uniform(0.5, 1.0), rng.uniform(0.6, 1.2), rng.uniform(0.3, 0.5)),
                  (xe + sgn * rng.uniform(-0.1, 0.5 + 0.05 * k), rng.uniform(-2.6, 1.0), z - 1.2 - k * 0.2),
                  rot=(0, 0, kit.jit(rng, 0.2)), tint=1 + kit.jit(rng, 0.3))
            if rng.random() < 0.35:
                kit.moss_clump(B, xe + sgn * 0.2, rng.uniform(-2.9, -2.6), z - 1.0 - k * 0.2, rng, n=3, size=0.09)
    return top


def knife_shop(B, rng, x0, z, lights):
    w = 3.9
    s = open_shop(B, rng, x0, w, 1.4, z, lights, lit_up=(False, True), decay=0.3)
    sign(B, rng, x0 - 0.55, 0.85, z + 2.3, "knife")
    # 后墙刀架：一排等人来取的刀（刀口一线亮）
    B.box("wood_old", (1.6, 0.06, 0.06), (x0 + 1.05, 4.1, z + 1.85))
    for i in range(6):
        B.box("steel", (0.045, 0.02, rng.uniform(0.7, 1.0)), (x0 + 0.4 + i * 0.26, 4.08, z + 1.38), tint=1 + kit.jit(rng, 0.2))
    shelf(B, rng, x0 + 2.2, x0 + 3.3, 4.02, z + 1.1, rows=2, goods=("stone", "wood_old", "steel"))
    # 脚踏大砂轮 + 磨刀匠
    B.cyl("stone", (x0 + 2.65, 1.0, z + 0.62), (x0 + 2.65, 1.22, z + 0.62), 0.5, seg=14, tint=0.9)
    B.cyl("steel", (x0 + 2.65, 0.95, z + 0.62), (x0 + 2.65, 1.27, z + 0.62), 0.07, seg=6)
    for dx in (-0.32, 0.32):
        B.beam("wood_old", (x0 + 2.65 + dx, 1.1, z + 0.1), (x0 + 2.65, 1.1, z + 0.62), 0.07)
    V.grinder(B, rng, x0 + 1.95, 1.0, z + 0.12)
    # 门外：水槽、一排磨好等取的长刀靠在架上
    B.box("stone", (1.0, 0.45, 0.3), (x0 + 0.9, 0.55, z + 0.15), tint=0.7)
    B.box("water", (0.86, 0.33, 0.02), (x0 + 0.9, 0.55, z + 0.3), tint=0.5)
    return s


def lantern_shop(B, rng, x0, z, lights):
    w = 3.0
    s = open_shop(B, rng, x0, w, 1.4, z, lights, lit_up=(True, True), decay=0.25, corn=False, attic=True)
    sign(B, rng, x0 - 0.5, 0.85, z + 2.35, "lantern")
    shelf(B, rng, x0 + 0.3, x0 + 1.5, 4.02, z + 1.1, rows=3, goods=("paper", "straw", "paper"))
    # 全村最亮处：铺里铺外挂满灯，大小高低不一
    for i in range(8):
        kit.lantern(B, x0 + 0.3 + i * 0.34, 1.1 + 0.25 * (i % 2), z + 2.38 - 0.14 * (i % 3), rng, lit=(i % 3 != 1),
                    r=0.11 + 0.03 * (i % 2), h=0.24 + 0.06 * (i % 2))
    for i in range(5):          # 二层美人靠外也挂一排
        kit.lantern(B, x0 + 0.2 + i * 0.65, 0.3, z + 4.45, rng, lit=(i % 2 == 0), r=0.13, h=0.28)
    # 门外晾灯的竹架，探到石阶上方：一串灯从高到低，把人往上引
    B.beam("straw", (x0 + 0.1, 0.9, z + 2.25), (x0 - 2.5, 0.9, z + 1.55), 0.04)
    B.beam("wood_old", (x0 - 2.4, 0.9, z - 1.0), (x0 - 2.4, 0.9, z + 1.6), 0.06)
    for i in range(6):
        u = i / 5
        kit.lantern(B, x0 - 0.15 - 2.1 * u, 0.9, z + 2.16 - 0.64 * u, rng, lit=(i % 2 == 0), r=0.11, h=0.24)
    lights.append(("dim", x0 - 1.0, 0.3, z + 1.5))
    # 灯笼匠：坐在铺口小凳上扎一只大灯的竹骨架
    V.lantern_maker(B, rng, x0 + 1.35, 0.55, z, lights)
    for a in range(6):
        th = math.pi * a / 6
        for sgn in (-1, 1):
            B.beam("straw", (x0 + 1.8, 1.2, z + 1.05), (x0 + 1.8 + sgn * 0.3 * math.cos(th), 1.2 + 0.3 * math.sin(th), z + 0.65), 0.015)
            B.beam("straw", (x0 + 1.8, 1.2, z + 0.25), (x0 + 1.8 + sgn * 0.3 * math.cos(th), 1.2 + 0.3 * math.sin(th), z + 0.65), 0.015)
    return s


def gate(B, OV, rng, x0, x1, z, lights):
    """出村寨门：石砌门垛夹着的木门楼，一道大檐上叠一个小歇山，两扇门朝里开着，门下一对点着的大灯；
    两边接一段长苔的矮寨墙。"""
    xm = (x0 + x1) / 2
    for sx, x in ((-1, x0), (1, x1)):
        # 石门垛（条石，上小下大）
        for r in range(7):
            ww = 1.0 - 0.03 * r
            B.box("stone", (ww, 1.5, 0.33), (x + sx * 0.45, 1.6, z + 0.17 + 0.34 * r), tint=(1 + kit.jit(rng, 0.25)) * 0.8)
        for r in range(3):          # 墀头：垛顶朝门洞一层层挑出去，最上一块浅色的雕砖
            B.box("stone", (0.5 + 0.16 * r, 1.5, 0.14), (x + sx * 0.45 - sx * 0.08 * r, 1.6, z + 2.46 + 0.14 * r), tint=0.95 + 0.15 * r)
        B.box("stone", (0.3, 0.06, 0.3), (x + sx * 0.2, 0.83, z + 2.1), tint=1.5)
        kit.moss_clump(B, x + sx * 0.5, 0.8, z + 0.1, rng, n=5, size=0.1)
        B.beam("wood", (x, 1.2, z + 0.1), (x, 1.2, z + 3.2), 0.24, tint=kit.tint_of(rng))
        OV.beam("wood", (x, -2.5, z), (x, -2.5, z + 3.2), 0.22, tint=kit.tint_of(rng))
        OV.box("stone", (0.5, 0.5, 0.35), (x, -2.5, z + 0.17), tint=0.7)
        # 朝里开着的门扇（只看得见侧边的厚板和门钉）
        B.box("plank", (0.75, 0.08, 2.5), (x - sx * 0.42, 2.0, z + 1.3), rot=(0, 0, sx * 0.5), tint=0.8)
    for (Bq, y) in ((B, 1.2), (OV, -2.5)):
        Bq.box("wood", (x1 - x0 + 1.4, 0.2, 0.24), (xm, y, z + 3.15), tint=kit.tint_of(rng))
        Bq.box("wood", (x1 - x0 + 0.3, 0.14, 0.16), (xm, y, z + 2.72), tint=kit.tint_of(rng))
        for sx, x in ((1, x0), (-1, x1)):
            Bq.beam("wood", (x, y, z + 2.2), (x + sx * 0.6, y, z + 2.68), 0.09)
        for i in range(5):     # 额枋之间一排短柱
            Bq.box("wood", (0.08, 0.1, 0.3), (x0 + (x1 - x0) * (i + 0.5) / 5, y, z + 2.93), tint=0.9)
    zr = kit.roof(B, x0 - 1.5, x1 + 1.5, -3.6, -0.6, z + 3.28, 0.36, rng, decay=0.45, upturn=0.8)
    zt = z + 3.28 + (zr - z - 3.28) * 0.6
    B.box("plank", ((x1 - x0) * 0.7, 0.1, 0.6), (xm, -1.9, zt + 0.2), tint=0.9)
    zr2 = kit.roof(B, xm - (x1 - x0) * 0.35 - 0.6, xm + (x1 - x0) * 0.35 + 0.6, -2.6, -0.6, zt + 0.45, 0.42, rng, decay=0.45, upturn=0.7)
    ridge_crest(B, rng, xm - (x1 - x0) * 0.35 - 0.4, xm + (x1 - x0) * 0.35 + 0.4, -0.6, zr2)
    for sx in (-1, 1):
        eave_horn(B, rng, xm + sx * (x1 - x0 + 3.0) / 2, -3.62, z + 3.28 + 0.66, sx)
        eave_horn(B, rng, xm + sx * ((x1 - x0) * 0.35 + 0.6), -2.62, zt + 0.45 + 0.6, sx)
    tile_cat(B, rng, xm + 0.6, -0.6, zr2 + 0.02, face=1)
    for x in (x0 + 0.5, x1 - 0.5):
        kit.lantern(B, x, 0.9, z + 2.66, rng, lit=True, r=0.21, h=0.44)
    lights.append(("spill", xm, 0.5, z + 1.8))
    # 矮寨墙：毛石干砌，墙头长苔
    for (wa, wb) in ((x0 - 3.4, x0 - 0.9), (x1 + 0.9, x1 + 3.2)):
        x = wa
        while x < wb:
            w = rng.uniform(0.4, 0.8)
            for r in range(4):
                B.box("stone", (w - 0.04, 0.5, 0.3), (x + w / 2 + (0.15 if r % 2 else 0), 2.2, z + 0.15 + 0.31 * r),
                      tint=(1 + kit.jit(rng, 0.3)) * 0.8)
            if rng.random() < 0.5:
                kit.moss_clump(B, x + w / 2, 2.0, z + 1.26, rng, n=4, size=0.1)
            x += w


def plaster_bays(B, rng, x0, width, y0, zf1, f1, skip=(1,)):
    """给 kit.house 的下层立面补几间土墙（木柱之间抹泥），和板壁混着用。"""
    nb = max(2, round(width / 1.7))
    bay = width / nb
    for i in range(nb):
        if i in skip:
            continue
        B.box("plaster", (bay - 0.24, 0.05, f1 - 0.75), (x0 + bay * (i + 0.5), y0 - 0.04, zf1 + 0.1 + (f1 - 0.75) / 2 + 0.5),
              tint=1 + kit.jit(rng, 0.08))


# ---------------------------------------------------------------- 整个村子

def build(rng):
    F, OV, BK, FG = kit.Builder("front"), kit.Builder("over"), kit.Builder("back"), kit.Builder("fg")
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
    indigo_yard(F, rng, 8.7, 10.3, Z_B)                       # ⑨
    pavilion(F, rng, 11.0, 13.2, Z_B)                         # ②
    bridge(F, OV, BK, rng, RAV[0], RAV[1], Z_B, lights)       # ④
    knife_shop(F, rng, 23.9, Z_B, lights)                     # ⑤
    road_lamp(F, rng, 29.75, Z_C, lights=lights)
    V.porter(F, rng, 28.75, 0.6, Z_B + 0.5)                    # 背背篓上坡的村民
    lantern_shop(F, rng, 30.4, Z_C, lights)                   # ⑥
    # ⑦ 守箱老人：披蓑衣戴斗笠，坐在自家没拆的箱笼上
    kit.chest(F, 34.0, 1.0, Z_C, rng, w=0.85)
    kit.chest(F, 34.75, 1.05, Z_C, rng, w=0.6, h=0.4, rot=0.1)
    kit.chest(F, 34.05, 1.0, Z_C + 0.48, rng, w=0.65, h=0.4, rot=-0.08)
    V.chest_keeper(F, rng, 34.1, 0.95, Z_C + 0.41)
    screen_wall(F, rng, 33.2, 35.1, 2.3, Z_C)                 # 影壁：给老人垫一块浅色的底
    # 石阶靠里一侧的斜石栏、街沿的望柱栏、堡坎上的出水石嘴、土地龛
    balustrade(F, rng, ST1[0] + 0.2, ST1[1] - 0.1, 1.45, Z_A + 0.1, Z_B)
    balustrade(F, rng, ST2[0] + 0.1, ST2[1] - 0.1, 1.45, Z_B + 0.1, Z_C)
    balustrade(F, rng, 22.6, 23.6, 1.6, Z_B, hgt=0.6)
    for (sxp, zt) in ((6.0, Z_B), (12.6, Z_B), (25.4, Z_B), (32.0, Z_C), (37.8, Z_C)):
        spout(F, rng, sxp, zt - 0.62)
    shrine(F, rng, 8.35, 2.0, Z_B, lights)
    gate(F, OV, rng, 35.6, 37.5, Z_C, lights)

    back_lights = []
    # ---- 后排：贴着山坡往上叠的吊脚楼。压低、留缺口：树后、山涧上方看得见天和远山
    big_tree(BK, rng, 9.3, 4.4, Z_B)
    for (xa, xb, zt, side) in ((-2.0, RAV[0] - 0.4, Z_B, 0), (RAV[1] + 0.4, 41.0, Z_C, 1)):
        cut = lambda d: (xa + d * side, xb - d * (1 - side))
        for (lv, ya, yb, dz) in ((cut(0), 5.6, 9.5, 0.9), (cut(1.2), 9.5, 14.0, 3.0), (cut(3.2), 14.0, 40.0, 5.4)):
            la, lb = lv
            BK.box("stone_dark", (lb - la, yb - ya, zt + dz + 14), ((la + lb) / 2, (ya + yb) / 2, zt + dz - (zt + dz + 14) / 2))
            BK.box("moss", (lb - la, yb - ya, 0.06), ((la + lb) / 2, (ya + yb) / 2, zt + dz + 0.03), tint=0.7)     # 台面：菜畦和草
            xx = la
            while xx < lb:
                ww = rng.uniform(0.6, 1.2)
                zz = zt - 0.2
                while zz < zt + dz - 0.1:
                    hh = rng.uniform(0.3, 0.5)
                    BK.box("stone", (ww - 0.05, 0.2, hh - 0.05), (xx + ww / 2, ya - 0.08, zz + hh / 2), tint=(1 + kit.jit(rng, 0.3)) * 0.85)
                    zz += hh
                if rng.random() < 0.5:
                    kit.moss_clump(BK, xx + ww / 2, ya - 0.15, zt + dz, rng, n=4, size=0.1)
                xx += ww
    # 山涧：一级一级往里退的石沟，每级一道跌水；沟顶留一条缝看得见远山和塔那边的天
    xa, xb = RAV[0] - 0.6, RAV[1] + 0.6
    for k in range(8):
        yy, zt = 2.0 + k * 1.7, Z_B - 4.6 + k * 1.2
        wv = (xb - xa) * (1 - 0.07 * k)
        BK.box("stone_dark", (wv + 2, 1.8, 12), ((xa + xb) / 2, yy + 0.9, zt - 6), tint=0.9)
        for j in range(12):
            BK.box("stone", (rng.uniform(0.5, 1.4), rng.uniform(0.4, 0.8), rng.uniform(0.3, 0.8)),
                   ((xa + xb) / 2 + kit.jit(rng, wv / 2), yy + rng.uniform(0, 0.6), zt + 0.1),
                   rot=(kit.jit(rng, 0.2), kit.jit(rng, 0.2), kit.jit(rng, 0.5)), tint=1 + kit.jit(rng, 0.35))
        fx = (xa + xb) / 2 + 0.9 * math.sin(k * 1.3)
        BK.box("water", (rng.uniform(0.5, 0.8), 0.05, 1.25), (fx, yy - 0.04, zt - 0.5), tint=0.8)       # 跌水
        BK.box("water", (rng.uniform(0.9, 1.5), 0.5, 0.04), (fx, yy - 0.3, zt - 1.1), tint=0.6)        # 水潭
        for sx in (-1, 1):
            kit.moss_clump(BK, (xa + xb) / 2 + sx * wv * 0.42, yy, zt + 0.2, rng, n=6, size=0.16)
    # 第一排（挨着街）：矮、有亮窗、间着土墙
    row1 = ((-1.6, 4.2, 0.5, (False, True), True), (12.4, 3.0, 0.6, (False, True), True),
            (24.6, 3.4, 0.4, (False, True), True), (30.0, 4.0, 0.5, (True, False), False))
    for (x, w, dc, lit, bal) in row1:
        g = (Z_B if x < RAV[0] else Z_C) + 0.9
        st, fl = rng.uniform(0.7, 1.1), (2.1, rng.uniform(2.0, 2.3))
        kit.house(BK, x, w, 7.0, rng, stilt=st, floors=fl, decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=bal, light_out=back_lights, lantern_lit=(dc < 0.4))
        plaster_bays(BK, rng, x, w, 7.0, g + st, fl[0])
        hang_string(BK, rng, x + 0.3, x + w * 0.5, 7.0 - 0.8 - 0.75, g + st + fl[0] + fl[1] - 0.15, "corn", drop=0.5)
    # 第二排（坡上）：只有三四栋，泡在雨雾里
    drum_tower(BK, rng, 5.6, 9.2, Z_B + 0.9)
    for (x, w, dc, lit) in ((37.2, 4.0, 0.6, (False, True)),):
        g = (Z_B if x < RAV[0] else Z_C) + 3.0
        kit.house(BK, x, w, 11.0, rng, stilt=1.0, floors=(2.0, 2.2), decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=True, light_out=back_lights)
    # 坡顶：竹林和几棵树的剪影
    for (x, zt) in ((-0.5, Z_B), (1.5, Z_B), (10.5, Z_B), (12.5, Z_B), (31.5, Z_C), (33.4, Z_C), (36.0, Z_C), (39.5, Z_C)):
        bamboo(BK, rng, x, 14.6 + rng.uniform(0, 1.5), zt + 5.4, n=9, h=rng.uniform(4.5, 6.5), lean=rng.choice((-1, 1)))
    for (x, zt) in ((0.6, Z_B), (34.8, Z_C), (38.8, Z_C)):
        bamboo(BK, rng, x, 9.9, zt + 3.0, n=6, h=4.2, lean=rng.choice((-1, 1)))

    # ---- 前景：竹梢（压在街面以下，不挡路）
    # 12-16：原来这里还有三片「坡下人家探上来的屋顶」。只露一截黑屋面、一排瓦当和一个脊花，
    # 压在路基堡坎前面，看着像半截没盖完的房子（制作人：「到底是石头还是房子」）。屋顶拿掉了。
    # 照样在一个不出图的 Builder 里搭一遍，只为把主 rng 消耗掉，后面的竹子、树枝位置一点不变。
    gone = kit.Builder("gone")
    for (xa, xb, zt, dc) in ((6.2, 11.8, Z_B, 0.5), (23.3, 26.6, Z_B, 0.7), (33.2, 38.6, Z_C, 0.4)):
        zr = kit.roof(gone, xa, xb, -9.5, -6.5, zt - 2.1, 0.45, rng, decay=dc, upturn=0.6)
        ridge_crest(gone, rng, xa + 0.2, xb - 0.2, -6.5, zr)
    bamboo(FG, rng, 13.4, -7.5, Z_B - 6.5, n=6, h=6.3, lean=-1)
    bamboo(FG, rng, 27.6, -7.5, Z_B - 6.6, n=5, h=6.2, lean=1)
    # 画面上沿：左上角垂下来一枝老树（一根主枝、几根细枝，叶子一小簇一小簇往下坠）
    FG.cyl("wood_old", (-2.2, -7.0, 11.3), (2.6, -7.0, 10.2), 0.13, seg=6, r2=0.05)
    for (ta, tb, tc) in (((0.2, 10.75), (1.3, 9.6), 16), ((1.6, 10.43), (3.3, 9.75), 14), ((2.6, 10.2), (4.7, 10.0), 12), ((-0.9, 11.0), (-0.3, 9.9), 12)):
        FG.cyl("wood_old", (ta[0], -7.0, ta[1]), (tb[0], -7.0, tb[1]), 0.045, seg=5, r2=0.012)
        for k in range(tc):
            t = rng.uniform(0.35, 1.05)
            cxk, czk = ta[0] + (tb[0] - ta[0]) * t, ta[1] + (tb[1] - ta[1]) * t
            FG.blob("leaf", (cxk + kit.jit(rng, 0.32), -7.0, czk - rng.uniform(0.0, 0.3)), rng.uniform(0.09, 0.17), rng,
                    squash=(1.5, 1, 0.7), rough=0.3)
    lights += [("back", tuple(L)) for L in back_lights]
    return {"front": [F], "over": [OV], "back": [BK], "fg": [FG]}, lights
