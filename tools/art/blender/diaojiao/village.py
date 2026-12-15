"""《烛城》据点 · 坡地村落（新手村）的 3D 场景（给 strips.py village 用）

照「据点方向 B · 坡地村落 Fable 版」的布局和设计建模，构件、材质沿用 kit.py：
  三级坡地（低街 0 / 中街 +1.35 / 上街 +2.35 米）、两段石阶、山涧上的风雨廊桥；
  ③茶摊 ⑨晒坪蓝靛布和老黄葛树 ②送行亭 ④廊桥名签和记事先生 ⑤磨刀铺 ⑥灯笼铺 ⑦守箱老人和寨门；
  每家一块不识字也看得懂的幌子；NPC 是低模小人（淡靛蓝 / 麻色，和纯黑主角拉开）。
v2（美化）：风雨廊桥做成全村主景（石墩、层层挑出的伸臂木、三座重檐桥亭）；后排吊脚楼压低、
  留出天和山涧的缺口；铺面加土墙、货架、门板、檐下挂的苞谷和灯；坡下探上来的屋顶和竹子做前景。
  颜色守 docs/08 §4.1「暖褐土灰 + 琥珀灯光 + 蓝靛布」：暖色只来自灯和灯照到的土墙。
坐标：X 向右（0 = 原图第 280 列，1 米 ≈ 34 像素），Y 朝画面里，主角走在 y = -1 这条线上。
NPC 造型还是占位级的低模，只保证剪影和位置对。
"""
import math

from mathutils import Vector

import kit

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
    "corn":     dict(base=(0.200, 0.140, 0.055), rough=0.8),    # 檐下晾的苞谷（低饱和土黄）
    "water":    dict(base=(0.230, 0.250, 0.260), rough=0.2),    # 跌水的白
})

Z_A, Z_B, Z_C = 0.0, 1.35, 2.35       # 低街 / 中街 / 上街
ST1 = (1.65, 4.0)                     # 低街 → 中街 石阶
RAV = (15.6, 22.4)                    # 山涧（廊桥跨过去）
ST2 = (28.15, 29.6)                   # 中街 → 上街 石阶
X_END = 39.5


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
        lights.append(("dim", x + 0.36, y - 0.5, z + 1.2))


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


def tier_roofs(B, rng, cx, w, z, tiers, y_front=-2.6, y_back=-0.6, lit=False, decay=0.3, shrink=0.24, finial=True):
    """重檐亭顶：一层比一层收小的檐，层间一圈木格腰身，最上面一个宝顶。返回顶高。"""
    zt = z
    for t in range(tiers):
        ww = w * (1 - shrink * t)
        yf = y_front + 0.35 * t
        if t > 0:      # 腰身：一圈矮格窗
            B.box("plank", (ww * 0.8, 0.1, 0.62), (cx, yf + 0.75, zt + 0.25), tint=0.9)
            n = max(3, int(ww * 0.8 / 0.28))
            for i in range(n):
                x = cx - ww * 0.4 + ww * 0.8 * (i + 0.5) / n
                B.box("glow" if (lit and t == 1 and 0 < i < n - 1) else "dark_in", (ww * 0.8 / n - 0.07, 0.02, 0.3), (x, yf + 0.69, zt + 0.3))
            zt += 0.5
        zr = kit.roof(B, cx - ww / 2 - 0.5, cx + ww / 2 + 0.5, yf, y_back, zt, 0.42, rng, decay=decay, upturn=0.7)
        zt = zt + (zr - zt) * 0.6
    if finial:         # 宝顶：石座 + 葫芦 + 一根针
        B.cyl("stone", (cx, y_back, zr - 0.05), (cx, y_back, zr + 0.18), 0.2, seg=8, r2=0.14, tint=0.7)
        B.blob("stone", (cx, y_back, zr + 0.34), 0.17, rng, squash=(1, 1, 1), rough=0.03, tint=0.75)
        B.blob("stone", (cx, y_back, zr + 0.56), 0.11, rng, squash=(1, 1, 1), rough=0.03, tint=0.75)
        B.cyl("stone", (cx, y_back, zr + 0.6), (cx, y_back, zr + 0.95), 0.03, seg=5, r2=0.008, tint=0.7)
    else:
        ridge_crest(B, rng, cx - w * (1 - shrink * (tiers - 1)) / 2, cx + w * (1 - shrink * (tiers - 1)) / 2, y_back, zr)
    return zr


def open_shop(B, rng, x0, w, y0, zg, lights, depth=2.8, f1=2.45, f2=2.2, decay=0.35, lit_up=(True, False), corn=True):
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
    B.box("wood", (w + 0.5, 0.2, 0.22), (xm, y0 - 0.02, zc), tint=kit.tint_of(rng))
    B.box("wood", (w + 0.4, 0.18, 0.2), (xm, yf2, zc + 0.02), tint=kit.tint_of(rng))
    # 卸下来的门板靠在一头
    for k in range(4):
        B.box("plank", (0.3, 0.05, 1.9), (x1 - 0.25 - 0.07 * k, y0 + 0.3 + 0.07 * k, zg + 1.1), rot=(0.1, 0, 0), tint=0.8 + 0.08 * k)
    # 二层：板壁 + 格窗 + 美人靠
    kit.plank_wall(B, x0, x1, zc + 0.1, zt - 0.05, yf2 + 0.1, rng, decay=decay)
    B.box("dark_in", (w, 0.05, f2), (xm, yf2 + 0.2, zc + f2 / 2))
    kit.lattice_window(B, x0 + w * 0.3, zc + f2 * 0.56, yf2 + 0.05, 1.0, 0.9, rng, lit=lit_up[0])
    kit.lattice_window(B, x0 + w * 0.72, zc + f2 * 0.56, yf2 + 0.05, 1.0, 0.9, rng, lit=lit_up[1])
    kit.railing(B, x0 - 0.1, x1 + 0.1, zc + 0.08, yf2 - 0.4, rng, h=0.75)
    B.box("wood_old", (w + 0.4, 0.5, 0.06), (xm, yf2 - 0.18, zc + 0.1), tint=0.8)
    zr = kit.roof(B, x0 - 1.0, x1 + 1.0, yf2 - 1.0, y0 + depth / 2, zt, 0.48, rng, decay=decay, upturn=0.55)
    ridge_crest(B, rng, x0 - 0.9, x1 + 0.9, y0 + depth / 2, zr)
    for gx in (x0 - 0.02, x1 + 0.02):
        kit.gable_end(B, gx, yf2 - 0.2, y0 + depth / 2, zt, zr, rng, decay)
    if corn:
        hang_string(B, rng, x0 + 0.3, x0 + w * 0.45, yf2 - 0.75, zt - 0.12, "corn", drop=0.55)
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
    lights.append(("spill", x0 + 0.8, 0.3, z + 0.5))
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
    npc(B, rng, x0 + 1.6, 0.3, z, robe="npc_dark", pose="sit", hat=True)                    # 歇脚的过路人
    B.cyl("straw", (x0 + 1.15, 0.0, z), (x0 + 1.15, 0.0, z + 0.45), 0.2, seg=8, r2=0.24)    # 背篓
    npc(B, rng, x0 + 2.85, 0.8, z, robe="hemp", face=-1, legs="indigo")                     # 茶嫂
    vat(B, rng, x1 + 0.45, 1.6, z, fill="water")


def indigo_yard(B, rng, x0, x1, z):
    """晒坪：两排高架晾着长短不一的蓝靛布，三口染缸，几只鸡。"""
    for (y, top) in ((1.4, 3.3), (2.3, 3.9)):
        for x in (x0, x1):
            B.beam("wood_old", (x, y, z), (x, y, z + top + 0.1), 0.07)
            B.beam("wood_old", (x - 0.35, y, z), (x, y, z + 1.0), 0.05)
        B.beam("wood_old", (x0 - 0.25, y, z + top), (x1 + 0.25, y, z + top), 0.05)
        n = 6
        for i in range(n):
            x = x0 + 0.22 + (x1 - x0 - 0.44) * i / (n - 1) + kit.jit(rng, 0.04)
            L = rng.uniform(1.6, 2.7) if y < 2 else rng.uniform(1.2, 2.0)
            B.box("indigo", (0.3, 0.02, L), (x, y, z + top - 0.02 - L / 2), rot=(0, kit.jit(rng, 0.015), 0),
                  tint=rng.choice((0.75, 1.0, 1.0, 1.35, 1.8)))
        if y < 2:       # 前排夹一匹没染的白坯布
            B.box("hemp", (0.3, 0.02, 1.5), (x0 + 0.22 + (x1 - x0 - 0.44) * 2 / (n - 1), y - 0.02, z + top - 0.77), tint=1.3)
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
    for (dx, dz, r, n) in ((-2.6, 2.0, 0.2, 30), (-0.8, 3.6, 0.2, 34), (1.1, 3.0, 0.2, 30), (2.8, 1.7, 0.17, 26), (0.4, 1.6, 0.14, 16)):
        tip = Vector((x + dx, y + 0.3, z + 3.2 + dz))
        B.cyl("wood_old", (x + 0.2, y, z + 3.2), tip, r, seg=6, r2=r * 0.4)
        for k in range(n):
            a, rr = rng.uniform(0, math.tau), rng.uniform(0.2, 1.6)
            c = tip + Vector((rr * 1.3 * math.cos(a), kit.jit(rng, 0.7), rr * 0.62 * math.sin(a) + 0.25))
            B.blob("leaf", c, rng.uniform(0.3, 0.55), rng, squash=(1.35, 1, 0.6),
                   tint=(1 + kit.jit(rng, 0.25)) * (1.35 if c.z > tip.z + 0.2 else 0.85), rough=0.3)
    for k in range(7):                                  # 祈愿布条
        bx = x + rng.uniform(-2.2, 2.4)
        B.box("hemp" if k % 3 else "indigo", (0.06, 0.01, rng.uniform(0.4, 0.8)), (bx, y - 0.9, z + 3.3 + rng.uniform(0, 0.6)),
              rot=(0, kit.jit(rng, 0.15), 0), tint=1.2)


def pavilion(B, rng, x0, x1, z):
    """送行亭：石台基、重檐亭顶带宝顶，檐下一排没点的白灯笼，一家人坐着看塔。"""
    yf, yb = 0.35, 2.7
    xm = (x0 + x1) / 2
    B.box("stone", (x1 - x0 + 0.9, yb - yf + 0.9, 0.16), (xm, (yf + yb) / 2, z + 0.08), tint=0.8)
    for x in (x0, xm, x1):
        for y in (yf, yb):
            kit.stone_pad(B, x, y, rng, z=z + 0.14, s=0.34)
            B.beam("wood", (x, y, z + 0.35), (x, y, z + 2.6), 0.16, tint=kit.tint_of(rng))
            B.beam("wood", (x - 0.02, y, z + 2.0), (x + (0.5 if x < x1 else -0.5), y, z + 2.5), 0.07)   # 雀替
    for y in (yf, yb):
        B.box("wood", (x1 - x0 + 0.5, 0.16, 0.18), (xm, y, z + 2.55), tint=kit.tint_of(rng))
    tier_roofs(B, rng, xm, x1 - x0 + 1.0, z + 2.6, 2, y_front=yf - 1.0, y_back=(yf + yb) / 2, decay=0.3, shrink=0.42)
    for i in range(7):
        kit.lantern(B, x0 + 0.3 + (x1 - x0 - 0.6) * i / 6, yf - 0.25, z + 2.46, rng, r=0.13 + 0.03 * (i % 2), h=0.3)
    kit.railing(B, xm + 0.2, x1 - 0.1, z + 0.14, yb - 0.1, rng, h=0.75)
    kit.railing(B, x0 + 0.1, xm - 0.2, z + 0.14, yb - 0.1, rng, h=0.75)
    B.box("wood_old", (1.5, 0.3, 0.05), (x0 + 1.1, 1.1, z + 0.56))                      # 条凳
    for dx in (-0.6, 0.6):
        B.box("wood_old", (0.06, 0.26, 0.4), (x0 + 1.1 + dx, 1.1, z + 0.34))
    npc(B, rng, x0 + 0.9, 1.1, z + 0.14, robe="indigo", pose="sit")                     # 老太太
    npc(B, rng, x0 + 1.9, 0.9, z + 0.14, robe="npc_dark", h=1.7)                        # 提白灯笼的男人
    kit.lantern(B, x0 + 2.2, 0.75, z + 1.2, rng, r=0.13, h=0.3)
    B.box("wood_old", (0.9, 0.3, 0.05), (x1 - 0.75, 1.0, z + 0.56))
    npc(B, rng, x1 - 0.8, 1.0, z + 0.58, robe="hemp", h=1.0, legs="npc_dark")           # 踩在凳上指塔的孩子
    B.beam("hemp", (x1 - 0.75, 1.0, z + 1.4), (x1 - 0.3, 1.0, z + 1.65), 0.06)


def bridge(B, OV, BK, rng, x0, x1, z, lights):
    """风雨廊桥（全村主景）：两岸石台 + 涧心一个石墩，墩上层层挑出的伸臂木托着桥面；
    长廊通檐，上面三座桥亭——中间三重檐带宝顶，两头两重檐；梁下挂满送过的人的名签，记事先生在廊里。
    靠镜头一侧的柱子放进 OV（盖在主角前面）：人是从廊里穿过去的。"""
    xa, xb, xc = x0 - 1.0, x1 + 1.0, (x0 + x1) / 2
    # 涧心石墩（分水尖朝上游，这里只看得见正面的条石）
    zz, k = z - 1.05, 0
    while zz > z - 6.0:
        hw = 0.8 + 0.035 * k
        B.box("stone", (hw * 2, 3.9, 0.36), (xc + kit.jit(rng, 0.02), -0.7, zz - 0.19), tint=(1 + kit.jit(rng, 0.2)) * 0.8)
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
                B.box("wood", (half * 2, 0.24, 0.22), (cx, y, zl), tint=(1 + kit.jit(rng, 0.15)) * (1.15 if y < -2 else 0.9))
            for sx in (-1, 1):       # 梁头
                B.box("wood_old", (0.06, 0.28, 0.26), (cx + sx * half, -2.47, zl), tint=1.4)
        for xq in (xc - 0.5, xc + 0.5, x0 + 0.1, x1 - 0.1):   # 横垫木
            B.box("wood_old", (0.2, 4.0, 0.06), (xq, -0.7, zl + 0.13), tint=0.8)
    for y in (-2.45, -1.2, 0.05, 1.15):          # 通长大梁
        B.box("wood", (xb - xa, 0.26, 0.24), ((xa + xb) / 2, y, z - 0.17), tint=1.0 if y < -2 else 0.8)
    x = xa
    while x < xb:                                # 桥面板
        w = rng.uniform(0.22, 0.32)
        B.box("wood_old", (w - 0.02, 4.0, 0.1), (x + w / 2, -0.7, z - 0.05), tint=1 + kit.jit(rng, 0.3))
        x += w
    # 廊：柱、额枋、雀替、美人靠
    n = 9
    posts = [xa + 0.2 + (xb - xa - 0.4) * i / (n - 1) for i in range(n)]
    for i, px in enumerate(posts):
        B.beam("wood", (px, 1.25, z), (px, 1.25, z + 2.75), 0.16, tint=kit.tint_of(rng))
        if i % 2 == 0:
            OV.beam("wood", (px, -2.5, z), (px, -2.5, z + 2.75), 0.15, tint=kit.tint_of(rng))
            for sx in (-1, 1):
                if 0 <= i + sx < n:
                    OV.beam("wood", (px, -2.5, z + 2.2), (px + sx * 0.5, -2.5, z + 2.66), 0.06)
        for sx in (-1, 1):
            if 0 <= i + sx < n:
                B.beam("wood", (px, 1.25, z + 2.2), (px + sx * 0.5, 1.25, z + 2.66), 0.06)
    for (Bq, y) in ((B, 1.25), (OV, -2.5)):
        Bq.box("wood", (xb - xa + 0.5, 0.16, 0.2), ((xa + xb) / 2, y, z + 2.72), tint=kit.tint_of(rng))
    B.box("wood", (xb - xa, 0.12, 0.1), ((xa + xb) / 2, 1.25, z + 2.2), tint=0.9)
    kit.railing(B, xa + 0.3, xb - 0.3, z, 1.2, rng, h=0.85)
    B.box("wood_old", (xb - xa - 0.6, 0.4, 0.06), ((xa + xb) / 2, 0.95, z + 0.45), tint=0.9)      # 靠里的一条长凳
    # 屋面：通檐一道，上面三座桥亭
    zr = kit.roof(B, xa - 0.9, xb + 0.9, -3.5, -0.6, z + 2.78, 0.30, rng, decay=0.35, upturn=0.75)
    zt = z + 2.78 + (zr - z - 2.78) * 0.55
    tier_roofs(B, rng, xa + 1.5, 2.3, zt, 2, decay=0.35, shrink=0.3)
    tier_roofs(B, rng, xb - 1.5, 2.3, zt, 2, decay=0.35, shrink=0.3)
    top = tier_roofs(B, rng, xc, 3.4, zt + 0.1, 3, lit=True, decay=0.3, shrink=0.26)
    lights.append(("spill", xc, -2.2, zt + 1.3))
    # 檐下一排送行白灯笼（不点），两头桥口各一盏点着的
    for i in range(len(posts) - 1):
        lx = (posts[i] + posts[i + 1]) / 2
        edge = i in (0, len(posts) - 2)
        kit.lantern(OV, lx, -2.6, z + 2.62, rng, lit=edge, r=0.15 if edge else 0.12, h=0.32 if edge else 0.26)
        if edge:
            lights.append(("spill", lx, -2.2, z + 1.9))
    # 名签：一张纸一个名字，长短不齐，挂在梁下高处（不进人头以下那条干净带），越靠塔的一头越密
    for row_y, row_z in ((1.1, z + 2.62), (0.35, z + 2.68), (-0.4, z + 2.7)):
        x = xa + 0.4
        while x < xb - 0.3:
            L = rng.uniform(0.22, 0.62)
            B.box("paper", (0.08, 0.01, L), (x, row_y, row_z - 0.12 - L / 2), rot=(0, kit.jit(rng, 0.06), 0), tint=rng.uniform(0.6, 1.0))
            x += rng.uniform(0.1, 0.36) * (1.35 - 0.7 * (x - xa) / (xb - xa))
    # 记事先生：廊心靠里，矮桌、一摞册子、一盏小灯、笔架
    dx0 = xc - 1.0
    B.box("wood_old", (0.9, 0.5, 0.06), (dx0 + 0.6, 0.45, z + 0.5))
    for dx in (-0.38, 0.38):
        B.box("wood_old", (0.06, 0.45, 0.48), (dx0 + 0.6 + dx, 0.45, z + 0.24))
    B.box("paper", (0.24, 0.2, 0.12), (dx0 + 0.35, 0.45, z + 0.59), tint=0.8)
    B.box("paper", (0.3, 0.22, 0.02), (dx0 + 0.75, 0.4, z + 0.54), tint=0.9)
    B.box("glow", (0.05, 0.05, 0.1), (dx0 + 0.98, 0.45, z + 0.6))
    lights.append(("spill", dx0 + 0.9, 0.2, z + 1.0))
    npc(B, rng, dx0 - 0.05, 0.5, z, robe="hemp", pose="sit", legs="hemp")
    # 桥口两对石灯
    for px in (xa - 0.35, xb + 0.35):
        B.box("stone", (0.3, 0.3, 0.9), (px, 1.55, z + 0.45), tint=0.7)
        B.box("glow", (0.16, 0.16, 0.18), (px, 1.55, z + 1.0))
        B.box("stone", (0.44, 0.44, 0.1), (px, 1.55, z + 1.15), tint=0.7)
        B.box("stone", (0.24, 0.24, 0.1), (px, 1.55, z + 1.25), tint=0.7)
        lights.append(("spill", px, 1.1, z + 1.0))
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
    npc(B, rng, x0 + 2.05, 1.05, z + 0.1, robe="npc_dark", pose="bend", h=1.7, legs="npc_dark")
    B.box("hemp", (0.3, 0.3, 0.55), (x0 + 2.12, 0.9, z + 0.9), tint=0.7)                   # 皮围裙
    # 门外：水槽、一排磨好等取的长刀靠在架上
    B.box("stone", (1.0, 0.45, 0.3), (x0 + 0.9, 0.55, z + 0.15), tint=0.7)
    B.box("water", (0.86, 0.33, 0.02), (x0 + 0.9, 0.55, z + 0.3), tint=0.5)
    return s


def lantern_shop(B, rng, x0, z, lights):
    w = 3.0
    s = open_shop(B, rng, x0, w, 1.4, z, lights, lit_up=(True, True), decay=0.25, corn=False)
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
    B.box("wood_old", (0.35, 0.3, 0.3), (x0 + 1.0, 1.2, z + 0.25))
    npc(B, rng, x0 + 1.0, 1.2, z, robe="indigo", pose="sit")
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
    npc(F, rng, 28.75, 0.9, Z_B + 0.55, robe="indigo", hat=True)   # 背背篓上坡的村民
    F.cyl("straw", (28.5, 0.9, Z_B + 1.25), (28.5, 0.9, Z_B + 1.75), 0.17, seg=8, r2=0.21)
    lantern_shop(F, rng, 30.4, Z_C, lights)                   # ⑥
    # ⑦ 守箱老人：披蓑衣戴斗笠，坐在自家没拆的箱笼上
    kit.chest(F, 34.0, 1.0, Z_C, rng, w=0.85)
    kit.chest(F, 34.75, 1.05, Z_C, rng, w=0.6, h=0.4, rot=0.1)
    kit.chest(F, 34.05, 1.0, Z_C + 0.48, rng, w=0.65, h=0.4, rot=-0.08)
    npc(F, rng, 34.1, 0.95, Z_C + 0.45, robe="straw", pose="sit", hat=True)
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
    row1 = ((-1.6, 4.6, 0.5, (False, True), True), (4.2, 3.6, 0.35, (True, False), False), (12.2, 3.2, 0.6, (False, True), True),
            (23.6, 4.2, 0.4, (False, True), True), (30.0, 4.0, 0.5, (True, False), False))
    for (x, w, dc, lit, bal) in row1:
        g = (Z_B if x < RAV[0] else Z_C) + 0.9
        st, fl = rng.uniform(0.7, 1.1), (2.1, rng.uniform(2.0, 2.3))
        kit.house(BK, x, w, 7.0, rng, stilt=st, floors=fl, decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=bal, light_out=back_lights, lantern_lit=(dc < 0.4))
        plaster_bays(BK, rng, x, w, 7.0, g + st, fl[0])
        hang_string(BK, rng, x + 0.3, x + w * 0.5, 7.0 - 0.8 - 0.75, g + st + fl[0] + fl[1] - 0.15, "corn", drop=0.5)
    # 第二排（坡上）：只有三四栋，泡在雨雾里
    for (x, w, dc, lit) in ((4.6, 4.6, 0.6, (False, True)), (26.4, 4.4, 0.6, (False, False))):
        g = (Z_B if x < RAV[0] else Z_C) + 3.0
        kit.house(BK, x, w, 11.0, rng, stilt=1.0, floors=(2.0, 2.2), decay=dc, lit=lit, ground=g, props=False, door=False,
                  balcony=True, light_out=back_lights)
    # 坡顶：竹林和几棵树的剪影
    for (x, zt) in ((-0.5, Z_B), (1.5, Z_B), (10.5, Z_B), (12.5, Z_B), (31.5, Z_C), (33.4, Z_C), (36.0, Z_C), (39.5, Z_C)):
        bamboo(BK, rng, x, 14.6 + rng.uniform(0, 1.5), zt + 5.4, n=9, h=rng.uniform(4.5, 6.5), lean=rng.choice((-1, 1)))
    for (x, zt) in ((0.6, Z_B), (34.8, Z_C), (38.8, Z_C)):
        bamboo(BK, rng, x, 9.9, zt + 3.0, n=6, h=4.2, lean=rng.choice((-1, 1)))

    # ---- 前景：坡下人家探上来的屋顶和竹梢（压在街面以下，不挡路）
    for (xa, xb, zt, dc) in ((6.2, 11.8, Z_B, 0.5), (23.3, 26.6, Z_B, 0.7), (33.2, 38.6, Z_C, 0.4)):
        zr = kit.roof(FG, xa, xb, -9.5, -6.5, zt - 2.1, 0.45, rng, decay=dc, upturn=0.6)
        ridge_crest(FG, rng, xa + 0.2, xb - 0.2, -6.5, zr)
    bamboo(FG, rng, 13.4, -7.5, Z_B - 6.5, n=6, h=6.3, lean=-1)
    bamboo(FG, rng, 27.6, -7.5, Z_B - 6.6, n=5, h=6.2, lean=1)
    lights += [("back", tuple(L)) for L in back_lights]
    return {"front": [F], "over": [OV], "back": [BK], "fg": [FG]}, lights
