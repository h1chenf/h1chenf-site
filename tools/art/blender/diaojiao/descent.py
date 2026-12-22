"""《烛城》开场可玩段 · 崖边路尽头往下：下崖石阶 → 崖脚 → 空寨坡入口（落壁影那面残墙）

  blender -b --factory-startup --python strips.py -- descent out_dir/   # 活动层：整段崖边路 + 新加的这一段（取代 road_front）
  blender -b --factory-startup --python strips.py -- hill    out_dir/   # 后排：空寨坡上一级级台地和空吊脚楼（透视）

坐标照 strips.py 的崖边路（x 单位米；Godot 里 x_px = 2366 + (x + 1.005) * 34.04，崖边路地面 y=220）：
  · 崖边路照旧铺到 X_CUT（Godot 3330），往右整条路面一级级往下（和村里的石阶同一种做法），下 3.25 米到崖脚（Godot y=330）。
  · 原来那条路（往望塔崖去）还在：退到石阶后面成一道窄台子。
  · 崖脚往右是空寨坡入口，路后沿一面半塌的青灰残墙（落壁影贴在上面）。
  · 12-16 制作人：台子上那堆塌方和右边那团喀斯特石崖都删掉。代码照旧跑一遍（静音），只为了用掉同样多的随机数，
    后面的石阶、台子、残墙、空吊脚楼才和原来一模一样。
构件、材质、灯光全部沿用 kit.py / village.py / strips.py；随机数顺序和 strips.build_road 一样，崖边路左边那段渲出来和原图一致。
"""
import math

from mathutils import Vector

import kit
import strips
import village

X_CUT = 27.32          # 下崖石阶顶（Godot 3330）
X_BOT = 31.73          # 石阶底（Godot 3480）
Z_LOW = -3.25          # 崖脚地面：比崖边路低 110px（3.25 × 34.04 × cos6°）
N_STEPS = 22
Y_LEDGE = 1.3          # 石阶后面那道窄台子（原来的路）的前沿
ROCK_DY = 4.2          # 塌方往后挪
CRAG = (37.3, 45.6)    # 挡住崖边路尽头的石崖
WALL = (45.55, 51.6)   # 落壁影那面残墙（Godot 3950–4156，中线 4050）
X_END = 72.1

kit.MATS.update({
    "lime": dict(base=(0.118, 0.124, 0.130), rough=0.92),     # 青灰残墙：老石灰墙皮掉成青灰，落壁影要在上面读得出来（08 中景 2.5–4.8）
    "lime_dark": dict(base=(0.060, 0.064, 0.070), rough=0.9),  # 墙皮掉了露出来的毛石芯
    "crag": dict(base=(0.078, 0.075, 0.072), rough=0.95),
    # 12-16 台子顶（原来那条路，塌方删掉后整条露出来）：没有碰撞，08 §5.1 背景物不画亮顶边。
    # 镜头只俯 6°，看朝天的面几乎是掠射，任何有高光的材质都会把天反成一条白带，所以这里不要高光。
    "ledge_top": dict(base=(0.060, 0.062, 0.066), rough=0.95, spec=0.0),      # 喀斯特石崖：和塌方的毛石同色，但更糙（大块石面不吃逆光的高光，不然整条崖边发白）
})


class CutBuilder(kit.Builder):
    """按开关裁掉 / 平移几何：
      cut   = (x_cut, y_max)：x > x_cut 且 y < y_max 的东西不要（跨过 x_cut 的方块截到 x_cut 为止）
      left  = x_left：x < x_left 的东西不要（跨过 x_left 的方块从 x_left 开始）
      shift = Vector：之后加进来的几何整体平移"""

    def __init__(self, name):
        super().__init__(name)
        self.cut = None
        self.left = None
        self.shift = None
        self.remap = {}       # 材质替换（空寨：新木头一律换成发灰的老木）
        self.drop = set()     # 不要的材质（空寨：屋檐下的白纸灯笼）
        self.mute = False     # True：什么都不加（只用掉随机数）

    def box(self, mat, size, loc, rot=(0, 0, 0), tint=1.0, m=None):
        if self.cut and m is None and abs(rot[2]) < 0.05:
            xc, ym = self.cut
            x0, x1 = loc[0] - size[0] / 2, loc[0] + size[0] / 2
            y0 = loc[1] - size[1] / 2
            if x1 > xc and x0 < xc and y0 < ym:
                size = (xc - x0, size[1], size[2])
                loc = ((x0 + xc) / 2, loc[1], loc[2])
        if self.left is not None and m is None:
            x0, x1 = loc[0] - size[0] / 2, loc[0] + size[0] / 2
            if x0 < self.left < x1:
                size = (x1 - self.left, size[1], size[2])
                loc = ((self.left + x1) / 2, loc[1], loc[2])
        super().box(mat, size, loc, rot, tint, m)

    def poly(self, mat, verts, faces, tint=1.0):
        if self.mute or mat in self.drop:
            return
        mat = self.remap.get(mat, mat)
        verts = [Vector(v) for v in verts]
        if self.shift is not None:
            verts = [v + self.shift for v in verts]
        if self.cut:
            c = sum(verts, Vector()) / len(verts)
            if c.x > self.cut[0] + 1e-4 and c.y < self.cut[1]:
                return
        if self.left is not None and sum(v.x for v in verts) / len(verts) < self.left - 1e-4:
            return
        super().poly(mat, verts, faces, tint)


# ---------------------------------------------------------------- 地形

def retaining_rows(B, rng, x0, x1, z, rows, y=None, mat="stone_dark", moss=0.3):
    """一道错缝条石挡土墙（正面朝相机），从 z 往下砌 rows 层。"""
    yw = village.YF - 0.25 if y is None else y
    zz = z - 0.05
    for row in range(rows):
        hh = rng.uniform(0.32, 0.42)
        x = x0 - (rng.uniform(0.2, 0.5) if row % 2 else 0.0)
        while x < x1:
            w = rng.uniform(0.6, 1.3)
            xa, xb = max(x, x0), min(x + w, x1)
            if xb - xa > 0.08:
                B.box(mat, (xb - xa - 0.04, 0.5, hh - 0.04), ((xa + xb) / 2, yw + kit.jit(rng, 0.03), zz - hh / 2),
                      tint=(1 + kit.jit(rng, 0.3)) * max(0.45, 1.0 - 0.1 * row))
                if row < 2 and rng.random() < moss:
                    kit.moss_clump(B, (xa + xb) / 2, yw - 0.22, zz - 0.03, rng, n=3, size=0.08)
            x += w
        zz -= hh


def low_road(B, rng, x0, x1, z):
    """崖脚的路：和崖边路同一种湿青石板 + 前沿挡土墙，只是低 3.25 米。"""
    village.slabs(B, rng, x0, x1, z)
    retaining_rows(B, rng, x0, x1, z - 0.25, 8)
    B.box("stone_dark", (x1 - x0, 1.6 - village.YF, 9.0), ((x0 + x1) / 2, (village.YF + 1.6) / 2, z - 0.3 - 4.5))


def stairs_down(B, rng, x0, x1, z0, z1, n):
    """整条路面一级级往下（村里两段石阶的同一种做法：每级都是整幅路宽）。"""
    run = (x1 - x0) / n
    for i in range(n):
        zt = z0 + (z1 - z0) * (i + 1) / n
        xa = x0 + run * i
        B.box("path", (run + 0.02, 1.2 - village.YF, 0.14), (xa + run / 2, (1.2 + village.YF) / 2, zt - 0.07), tint=1 + kit.jit(rng, 0.12))
        B.box("stone_dark", (run + 0.02, 1.4 - village.YF, 9.0), (xa + run / 2, (1.4 + village.YF) / 2 - 0.1, zt - 0.14 - 4.5))
        # 踏步前沿一道条石（正面朝相机的那一头）
        B.box("stone_dark", (run + 0.02, 0.5, 0.3), (xa + run / 2, village.YF - 0.25, zt - 0.3), tint=(1 + kit.jit(rng, 0.25)) * 0.9)
        if rng.random() < 0.35:
            kit.moss_clump(B, xa, village.YF - 0.05, zt - 0.06, rng, n=2, size=0.06)
    # 石阶底和崖脚接上：顶一级下面那截挡土墙
    retaining_rows(B, rng, x0, x1, z1 - 0.3, 6)


def ledge(B, rng, x0, x1, z, y0, y1, drop):
    """石阶后面那道窄台子（原来往望塔崖去的路）：顶面石板 + 正面条石墙一直砌到崖脚。"""
    x = x0
    while x < x1:
        w = rng.uniform(0.9, 2.0)
        xb = min(x + w, x1)
        # 12-16：塌方删掉后台子顶整条露出来。它没有碰撞，按 08 §5.1 背景物不画湿亮的顶边：
        # 不用湿青石板（path，顶面反天光，像一条能走的路），换成干的、不反光的毛石面
        B.box("ledge_top", (xb - x - 0.02, y1 - y0, 0.25), ((x + xb) / 2, (y0 + y1) / 2, z - 0.125), tint=0.72 + kit.jit(rng, 0.1))
        x = xb
    retaining_rows(B, rng, x0, x1, z - 0.25, int(drop / 0.37) + 1, y=y0 - 0.25, moss=0.45)
    B.box("stone_dark", (x1 - x0, y1 - y0, drop + 6), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.25 - (drop + 6) / 2))


def crag(B, rng, x0, x1, top, y_front=1.3):
    """喀斯特石崖：和塌方同一种毛石（strips.rock 凸包），竖长、一层层码上去，顶上参差，缝里长苔和小灌木。
    后面垫一块顺着崖顶轮廓的石体，石块之间不透天。top(x) = 崖顶高。"""
    n = 28
    zb = Z_LOW - 0.3
    yb0, yb1 = y_front + 0.9, y_front + 14.0
    xs = [x0 + (x1 - x0) * i / n for i in range(n + 1)]
    # 垫底的石体：只有 1.3 米厚、比崖顶矮 1.6 米，堵住石块之间的缝。
    # 不能做深：深了它朝天的斜顶面会从石块上面露出来，被逆光照成一道白边（12-16 第三版的毛病）
    front = [Vector((x0, yb0 + 0.3, zb))] + [Vector((x, yb0 + 0.3, max(zb + 0.2, top(x) - 1.6))) for x in xs] + [Vector((x1, yb0 + 0.3, zb))]
    back = [Vector((v.x, yb0 + 1.6, v.z)) for v in front]
    m = len(front)
    faces = [tuple(range(m)), tuple(reversed(range(m, 2 * m)))] + [(i, (i + 1) % m, m + (i + 1) % m, m + i) for i in range(m)]
    B.poly("crag", front + back, faces, tint=0.45)
    x = x0 - 0.2
    while x < x1:
        w = rng.uniform(0.55, 1.0)
        zt = top(x + w / 2) + rng.uniform(-0.6, 0.5)
        z = zb
        while z < zt:
            rz = rng.uniform(0.55, 1.25) * (1.0 if z < zt - 1.0 else 0.7)
            rx = w * rng.uniform(0.6, 0.85)
            yy = y_front + 0.55 + kit.jit(rng, 0.3) + (0.25 if rng.random() < 0.3 else 0.0)
            strips.rock(B, (x + w / 2 + kit.jit(rng, 0.12), yy, z + rz * 0.8), (rx, rng.uniform(0.5, 0.8), rz), rng, mat="crag",
                        tint=(0.95 + kit.jit(rng, 0.3)) * (0.8 + 0.25 * min(1.0, (z - Z_LOW) / 8)), n=12)
            if rng.random() < 0.16:          # 层理缝里的苔
                kit.moss_clump(B, x + w / 2, yy - 0.55, z + rz * 1.5, rng, n=3, spread=w / 2.5, size=0.09)
            z += rz * rng.uniform(1.25, 1.55)
        if rng.random() < 0.35 and zt > Z_LOW + 1.5:   # 崖顶一丛小灌木
            for k in range(rng.randint(2, 4)):
                B.blob("leaf", (x + w / 2 + kit.jit(rng, 0.4), y_front + 0.9 + kit.jit(rng, 0.3), zt + 0.1 + 0.25 * k),
                       rng.uniform(0.25, 0.45), rng, squash=(1.3, 1.0, 0.7), tint=0.9 + kit.jit(rng, 0.2))
        x += w * rng.uniform(0.7, 0.9)


def ruined_wall(B, rng, x0, x1, y, z, h):
    """半塌的青灰残墙：石灰墙皮掉成青灰，左边还齐整（落壁影贴在这一段），右边一级级塌下去，露出毛石芯；墙根长苔、积一洼水。"""
    th = 0.5
    # 墙顶轮廓：左边齐整，右边一级级塌下去
    def top(x):
        u = (x - x0) / (x1 - x0)
        if u < 0.62:
            return h + 0.05 * math.sin(x * 7.3) - 0.08 * (u > 0.4)
        return h * max(0.12, 1.0 - (u - 0.62) * 2.2) + kit.jit(rng, 0.05)
    x = x0
    while x < x1:
        u = (x - x0) / (x1 - x0)
        w = rng.uniform(0.9, 1.5) if u < 0.6 else rng.uniform(0.3, 0.55)    # 齐整那段是大片墙皮，塌的那头碎
        xb = min(x + w, x1)
        t = top((x + xb) / 2)
        # 墙芯（毛石，暗）
        B.box("lime_dark", (xb - x, th, t), ((x + xb) / 2, y + th / 2, z + t / 2), tint=1 + kit.jit(rng, 0.2))
        # 墙皮（青灰石灰）：大片完整，墙脚一圈溅了泥水更暗；塌的那头掉得只剩几块
        zz = z + 0.06
        while zz < t + z - 0.1:
            hh = rng.uniform(0.6, 1.3) if u < 0.6 else rng.uniform(0.25, 0.5)
            hh = min(hh, t + z - zz)
            if u < 0.55 or rng.random() > 0.45:
                k = (0.72 if zz - z < 0.3 else 0.86 + 0.14 * min(1.0, (zz - z) / 1.4)) * (1 + kit.jit(rng, 0.05))
                B.box("lime", (xb - x + 0.01, 0.04, hh - 0.01), ((x + xb) / 2, y - 0.02, zz + hh / 2), tint=k)
            zz += hh
        x = xb
    # 雨水从墙帽往下淌的竖条（暗一档），齐整那段多
    for k in range(14):
        xs = rng.uniform(x0 + 0.1, x0 + (x1 - x0) * 0.62)
        ln = rng.uniform(0.3, 1.2)
        B.box("lime_dark", (rng.uniform(0.04, 0.09), 0.02, ln), (xs, y - 0.05, z + top(xs) - ln / 2 - 0.05), tint=1.6)
    # 墙帽：一溜青瓦，塌的那头掉了
    x = x0
    while x < x0 + (x1 - x0) * 0.6:
        w = rng.uniform(0.3, 0.5)
        B.box("tile", (w, th + 0.24, 0.1), (x + w / 2, y + th / 2, z + top(x + w / 2) + 0.05), rot=(kit.jit(rng, 0.05), kit.jit(rng, 0.04), 0), tint=0.9)
        x += w
    # 塌下来的碎石、墙皮
    for k in range(9):
        r = rng.uniform(0.1, 0.28)
        strips.rock(B, (rng.uniform(x0 + (x1 - x0) * 0.6, x1 + 0.6), y - rng.uniform(0.1, 1.2), z + r * 0.4), (r * 1.4, r, r * 0.7), rng,
                    mat="stone", tint=kit.tint_of(rng, 0.3), n=8)
    # 墙根：苔 + 一洼水（落壁影淌下来滴进去）
    for k in range(6):
        kit.moss_clump(B, rng.uniform(x0, x1 - 1.0), y - 0.05, z + 0.02, rng, n=4, spread=0.35, size=0.1)
    cx, cy, rx, ry, n = (x0 + x1) / 2 - 0.4, -0.25, 1.3, 0.9, 11
    vs = [Vector((cx + rx * math.cos(math.tau * i / n) * rng.uniform(0.8, 1.05), cy + ry * math.sin(math.tau * i / n) * rng.uniform(0.8, 1.05), z + 0.014))
          for i in range(n)]
    B.poly("puddle", vs, [tuple(range(n))])


def build_front(rng):
    """活动层：strips.build_road 原样（同一串随机数），再裁掉石阶往右的旧路面、塌方往后挪，加上新的一段。"""
    F = CutBuilder("front")
    lights = []
    F.cut = (X_CUT, Y_LEDGE + 0.4)
    strips.path_and_wall(F, rng, -3.0, 40.0, wall_rows=10)
    strips.low_wall(F, rng, 1.6, 29.6, gap=0.24)
    F.cut = None
    for x in (4.2, 13.0, 24.5):
        strips.lantern_post(F, rng, x)
    F.shift = Vector((0.0, ROCK_DY, 0.0))
    F.mute = True                     # 12-16：塌方删掉
    strips.rockfall(F, rng, 31.0)
    F.mute = False
    F.shift = None

    # ---- 新的一段（随机数从这里开始和原图无关）
    stairs_down(F, rng, X_CUT, X_BOT, 0.0, Z_LOW, N_STEPS)
    low_road(F, rng, X_BOT, X_END, Z_LOW)
    ledge(F, rng, X_CUT - 0.4, CRAG[0] + 1.0, 0.0, Y_LEDGE, Y_LEDGE + 6.0, -Z_LOW)
    # 台子前沿一截断了的矮石栏（原路的石栏，塌方压过来时推倒了）
    for k in range(5):
        x = X_CUT + 0.6 + k * 0.9 + kit.jit(rng, 0.2)
        hh = rng.uniform(0.3, 0.55)
        F.box("stone", (0.6, 0.3, hh), (x, Y_LEDGE + 0.25, hh / 2), rot=(0, 0, kit.jit(rng, 0.2)), tint=kit.tint_of(rng, 0.3))

    def crag_top(x):     # 左边高过画面（挡住塌方和崖边路的尽头），往右落到空寨坡
        u = (x - CRAG[0]) / (CRAG[1] - CRAG[0])
        return Z_LOW + 15.0 - 13.6 * max(0.0, u - 0.22) ** 0.85 / 0.78 ** 0.85
    F.mute = True                     # 12-16：石崖和它脚下滚落的大石删掉
    crag(F, rng, CRAG[0], CRAG[1], crag_top)
    for k in range(5):
        r = rng.uniform(0.25, 0.5)
        strips.rock(F, (rng.uniform(CRAG[0] + 1.5, CRAG[1]), rng.uniform(0.6, 1.4), Z_LOW + r * 0.5), (r * 1.3, r, r * 0.8), rng, tint=kit.tint_of(rng, 0.3))
    F.mute = False

    ruined_wall(F, rng, WALL[0], WALL[1], 1.3, Z_LOW, 2.05)

    # 空寨坡入口：路后沿的长苔箱笼、一根倒了的引路灯杆
    kit.chest(F, 53.4, 0.95, Z_LOW, rng, w=0.9, h=0.5, rot=0.08)
    kit.chest(F, 54.3, 1.0, Z_LOW, rng, w=0.7, h=0.42, rot=-0.15)
    kit.chest(F, 53.7, 1.0, Z_LOW + 0.5, rng, w=0.6, h=0.36, rot=0.3)
    F.beam("wood_old", (57.2, 1.1, Z_LOW + 0.1), (59.6, 0.2, Z_LOW + 0.45), 0.1)
    kit.lantern(F, 59.8, 0.1, Z_LOW + 0.55, rng, lit=False, r=0.15, h=0.3)
    # 第一栋空吊脚楼：坡脚，门板歪着、没有灯（空寨的木头一律是发灰的老木，屋檐下不挂灯笼）
    F.remap, F.drop = {"plank": "wood_old", "wood": "wood_old"}, {"paper"}
    kit.house(F, 60.4, 5.0, 3.2, rng, stilt=1.6, floors=(2.1, 2.3), decay=1.0, lit=(False, False), ground=Z_LOW + 0.6,
              props=True, door=True, balcony=True, light_out=lights)
    F.remap, F.drop = {}, set()
    kit.chest(F, 61.0, 0.95, Z_LOW, rng, w=0.8, h=0.45, rot=-0.05)
    # 坡脚往上的土坎（台地第一级的正面），在房子后面。左头藏在残墙背后：以前挡着它的石崖删掉了，不裁就从墙边露出一截光板
    F.left = WALL[0] + 0.1
    strips.terraces(F, rng, ((44.8, X_END + 1, Y_LEDGE + 0.6, 7.0, Z_LOW + 0.6),))
    F.left = None
    return {"front": [F]}, lights


def build_hill(rng):
    """后排：空寨坡一级级台地往上，台地上是空了的吊脚楼（不点灯），越高越远越灰。"""
    BK = CutBuilder("back")
    BK.remap, BK.drop = {"plank": "wood_old", "wood": "wood_old"}, {"paper"}
    lights = []
    z0 = Z_LOW
    strips.terraces(BK, rng, ((41.0, 76, 7.0, 13.0, z0 + 2.2), (42.5, 76, 13.0, 21.0, z0 + 4.2), (44.0, 76, 21.0, 32.0, z0 + 6.6),
                              (46.0, 76, 32.0, 48.0, z0 + 9.4)))
    # 空了的吊脚楼：东一栋西一栋，中间空着（塌了的那几栋只剩石墩）
    for (x, w, y, st, fl, g, bal) in ((49.0, 4.6, 9.0, 1.8, (2.1, 2.3), z0 + 2.2, True),
                                      (64.6, 4.4, 9.4, 1.6, (2.1, 2.2), z0 + 2.2, True),
                                      (55.0, 5.0, 15.0, 2.4, (2.2, 2.3), z0 + 4.2, False),
                                      (46.2, 4.6, 23.5, 2.0, (2.1, 2.2), z0 + 6.6, False),
                                      (61.0, 5.4, 24.0, 2.6, (2.2, 2.3), z0 + 6.6, True),
                                      (53.0, 5.0, 35.0, 2.2, (2.2, 2.4), z0 + 9.4, False),
                                      (67.5, 5.2, 34.0, 2.4, (2.1, 2.3), z0 + 9.4, True)):
        kit.house(BK, x, w, y, rng, stilt=st, floors=fl, decay=1.0, lit=(False, False), ground=g, props=False, door=False,
                  balcony=bal, light_out=lights)
    for (x, y, z) in ((56.0, 10.5, z0 + 2.2), (59.0, 10.2, z0 + 2.2), (68.0, 16.0, z0 + 4.2)):     # 塌了的房子留下的石墩
        for k in range(3):
            kit.stone_pad(BK, x + k * 1.4, y + kit.jit(rng, 0.3), rng, z=z)
    # 坡上的竹丛，把房子之间的空填一点（都在后排，不进活动区）
    for (x, y, z) in ((52.5, 11.0, z0 + 2.2), (67.0, 17.0, z0 + 4.2), (50.5, 26.0, z0 + 6.6)):
        village.bamboo(BK, rng, x, y, z, n=6, h=5.5)
    return {"back": [BK]}, lights
