"""《烛城》寄居巷吊脚楼 · 模块化 3D 构件（Blender bpy）

单位：米。坐标：X 向右，Z 向上，Y 朝画面里（相机在 -Y 看 +Y）。
尺度对齐 art-tools/region-styles/尺度表.md：主角 1.75 m = 60 px（约 34 px/m）。

一套构件（石墩 / 柱 / 穿枋 / 斜撑 / 垂瓜 / 板壁 / 格窗 / 板门 / 栏杆 / 瓦面 / 屋脊 /
檐下椽子 / 苔团 / 箱笼 / 白纸灯笼 / 油布雨棚），由 house() 按参数拼出整栋楼。
同一 seed 出同一栋，换 seed / decay / 层数 / 朝向拼出整条街的新旧贫富。

所有几何先攒进 Builder（按材质分组），最后每栋楼每种材质合成一个网格对象，
避免成千上万个 bpy 对象。每个面带一个 tint 颜色属性，材质里乘到底色上，
让每块板、每片瓦的深浅略有不同（但都落在 docs/08 第 2.1 节的明度区间内）。
"""
import math
import random

import bpy
from mathutils import Matrix, Vector, noise

# ---------------------------------------------------------------- 材质

# 底色（线性空间，未打光）。明度对照 docs/08 §2.1 / §7.3 色板：
#   中景建筑 2.5–4.8（受光后）、湿木不能是黑、苔只成团。
MATS = {
    "wood":      dict(base=(0.080, 0.038, 0.019), rough=0.55),   # 湿黑木（偏褐）
    "wood_old":  dict(base=(0.052, 0.041, 0.033), rough=0.6),    # 年久发灰的木
    "plank":     dict(base=(0.108, 0.058, 0.031), rough=0.6),    # 板壁
    "tile":      dict(base=(0.027, 0.030, 0.043), rough=0.30),   # 青灰小瓦（湿，带反光）
    "stone":     dict(base=(0.082, 0.077, 0.072), rough=0.45),
    "stone_dark": dict(base=(0.015, 0.017, 0.022), rough=0.5),   # 路基挡土墙（压暗，不抢戏）   # 石墩 / 青石
    "path":      dict(base=(0.150, 0.162, 0.183), rough=0.32),   # 湿青石板路：顶面是全场最亮的一条带（08 §2.1 顶边受光面 4.5–6.2）
    "puddle":    dict(base=(0.020, 0.024, 0.032), rough=0.10),   # 积水：镜面，映天和灯
    "moss":      dict(base=(0.034, 0.068, 0.026), rough=0.8),    # 深绿青苔
    "paper":     dict(base=(0.20, 0.19, 0.17), rough=0.7),  # 白纸灯笼 / 封条
    "oilcloth":  dict(base=(0.040, 0.046, 0.055), rough=0.3),    # 油布
    "leather":   dict(base=(0.065, 0.040, 0.026), rough=0.5),    # 旧皮箱
    "brass":     dict(base=(0.30, 0.22, 0.10), rough=0.35, metal=1.0),
    "glow":      dict(base=(0.0, 0.0, 0.0), emit=(1.0, 0.52, 0.12), strength=0.95),  # 窗纸暖光
    "dark_in":   dict(base=(0.008, 0.008, 0.009), rough=1.0),    # 屋内黑
    "thread":    dict(base=(0.004, 0.004, 0.005), rough=0.7),    # 断了的线（黑，同主角引线）
    "thread_taut": dict(base=(0.11, 0.11, 0.105), rough=0.5),     # 绷紧的线（发亮）
    "paper_lit": dict(base=(0.50, 0.48, 0.42), rough=0.7),      # 塔上残纸（远看要白）
    "wax":       dict(base=(0.62, 0.62, 0.58), rough=0.5, sss=True),  # 烛塔白蜡
    "bamboo":    dict(base=(0.30, 0.27, 0.22), rough=0.6),       # 灯罩竹骨
    "flame":     dict(base=(0.0, 0.0, 0.0), emit=(1.0, 0.93, 0.80), strength=8.0),  # 塔顶静火
    "mountain":  dict(base=(0.06, 0.065, 0.075), rough=0.9),
    "terrace":   dict(base=(0.050, 0.056, 0.052), rough=0.3),   # 梯田：田面有水，朝天反光
    "ink":       dict(base=(0.004, 0.004, 0.005), rough=0.6),    # 主角纯黑
}


def make_materials():
    out = {}
    for name, p in MATS.items():
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Roughness"].default_value = p.get("rough", 0.5)
        bsdf.inputs["Metallic"].default_value = p.get("metal", 0.0)
        if "spec" in p:      # 只有写了 spec 的材质才改（其余保持 Blender 默认 0.5）
            bsdf.inputs["Specular IOR Level"].default_value = p["spec"]
        if "emit" in p:
            bsdf.inputs["Base Color"].default_value = (*p["base"], 1)
            bsdf.inputs["Emission Color"].default_value = (*p["emit"], 1)
            bsdf.inputs["Emission Strength"].default_value = p["strength"]
        else:
            # 底色 × 每面 tint
            vc = nt.nodes.new("ShaderNodeVertexColor")
            vc.layer_name = "tint"
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 1.0
            mix.inputs["A"].default_value = (*p["base"], 1)
            nt.links.new(vc.outputs["Color"], mix.inputs["B"])
            nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
            if p.get("sss"):
                bsdf.inputs["Subsurface Weight"].default_value = 0.25
                bsdf.inputs["Subsurface Radius"].default_value = (0.3, 0.25, 0.2)
        out[name] = m
    return out


# ---------------------------------------------------------------- Builder

class Builder:
    """按材质攒顶点/面，最后 flush 成对象。"""

    def __init__(self, name):
        self.name = name
        self.parts = {}   # mat -> [verts, faces, tints]

    def _bucket(self, mat):
        return self.parts.setdefault(mat, [[], [], []])

    def poly(self, mat, verts, faces, tint=1.0):
        b = self._bucket(mat)
        off = len(b[0])
        b[0].extend(verts)
        for f in faces:
            b[1].append([i + off for i in f])
            b[2].append(tint)

    def box(self, mat, size, loc, rot=(0, 0, 0), tint=1.0, m=None):
        sx, sy, sz = (s / 2 for s in size)
        local = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
                 (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        M = m if m is not None else (Matrix.Translation(loc) @ Matrix.Rotation(rot[2], 4, "Z")
                                      @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X"))
        verts = [M @ Vector(v) for v in local]
        faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.poly(mat, verts, faces, tint)

    def beam(self, mat, a, b, w, h=None, tint=1.0, roll=0.0):
        """从点 a 到点 b 的方木（截面 w×h）。"""
        a, b = Vector(a), Vector(b)
        d = b - a
        L = d.length
        h = h or w
        z = d.normalized()
        up = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((0, 1, 0))
        x = up.cross(z).normalized()
        y = z.cross(x)
        R = Matrix((x, y, z)).transposed().to_4x4()
        M = Matrix.Translation((a + b) / 2) @ R @ Matrix.Rotation(roll, 4, "Z")
        self.box(mat, (w, h, L), None, m=M, tint=tint)

    def cyl(self, mat, a, b, r, seg=6, tint=1.0, r2=None):
        a, b = Vector(a), Vector(b)
        d = b - a
        z = d.normalized()
        up = Vector((0, 0, 1)) if abs(z.z) < 0.95 else Vector((0, 1, 0))
        x = up.cross(z).normalized()
        y = z.cross(x)
        r2 = r if r2 is None else r2
        verts = []
        for (c, rr) in ((a, r), (b, r2)):
            for i in range(seg):
                t = 2 * math.pi * i / seg
                verts.append(c + (x * math.cos(t) + y * math.sin(t)) * rr)
        faces = [(i, (i + 1) % seg, seg + (i + 1) % seg, seg + i) for i in range(seg)]
        faces.append(tuple(reversed(range(seg))))
        faces.append(tuple(range(seg, 2 * seg)))
        self.poly(mat, verts, faces, tint)

    def blob(self, mat, center, radius, rng, squash=(1, 1, 0.6), tint=1.0, rough=0.35):
        """苔团 / 碎石：扰动的低模球。"""
        verts, faces = [], []
        rings, seg = 4, 7
        c = Vector(center)
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                k = 1 + rng.uniform(-rough, rough)
                verts.append(c + Vector((math.sin(phi) * math.cos(th) * radius * squash[0] * k,
                                         math.sin(phi) * math.sin(th) * radius * squash[1] * k,
                                         math.cos(phi) * radius * squash[2] * k)))
        for i in range(rings):
            for j in range(seg):
                a = i * seg + j
                b = i * seg + (j + 1) % seg
                faces.append((a, b, b + seg, a + seg))
        self.poly(mat, verts, faces, tint)

    def flush(self, mats, collection=None):
        objs = []
        for mat, (verts, faces, tints) in self.parts.items():
            if not faces:
                continue
            me = bpy.data.meshes.new(f"{self.name}_{mat}")
            me.from_pydata([tuple(v) for v in verts], [], faces)
            me.validate()
            attr = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER")
            data = []
            for poly, t in zip(me.polygons, tints):
                tt = t if isinstance(t, tuple) else (t, t, t)
                for _ in poly.loop_indices:
                    data.extend((*tt, 1.0))
            attr.data.foreach_set("color", data)
            for p in me.polygons:
                p.use_smooth = False
            me.materials.append(mats[mat])
            ob = bpy.data.objects.new(me.name, me)
            (collection or bpy.context.scene.collection).objects.link(ob)
            objs.append(ob)
        self.parts = {}
        return objs


def jit(rng, a):
    return rng.uniform(-a, a)


def tint_of(rng, spread=0.18, warm=0.0):
    k = 1 + jit(rng, spread)
    return (k * (1 + warm), k, k * (1 - warm))


# ---------------------------------------------------------------- 构件

def stone_pad(B, x, y, rng, z=0.0, s=0.42):
    h = 0.30 + jit(rng, 0.06)
    B.box("stone", (s + jit(rng, 0.06), s + jit(rng, 0.06), h), (x, y, z + h / 2),
          rot=(jit(rng, 0.03), jit(rng, 0.03), jit(rng, 0.15)), tint=tint_of(rng, 0.25))
    return z + h


def moss_clump(B, x, y, z, rng, n=4, spread=0.25, size=0.09):
    for _ in range(n):
        B.blob("moss", (x + jit(rng, spread), y + jit(rng, spread * 0.6), z + rng.uniform(0, 0.03)),
               size * rng.uniform(0.6, 1.4), rng, squash=(1.3, 1.0, 0.55), tint=tint_of(rng, 0.3))


def plank_wall(B, x0, x1, z0, z1, y, rng, decay=0.3, gaps=None, pw=0.2, thick=0.04, side=False):
    """竖向木板壁。decay 越高：补板越多、缺板越多、色差越大。
    gaps 收集缺板的位置（供屋内光漏出来）。side=True 时沿 Y 铺（山墙面），x0/x1 是 Y 范围、y 是 X 位置。"""
    if side:
        B = _SwapXY(B)
    x = x0
    while x < x1 - 0.02:
        w = min(pw + jit(rng, 0.04), x1 - x)
        r = rng.random()
        if r < decay * 0.08:          # 缺一块：露出屋内
            if gaps is not None:
                gaps.append((x, w))
            x += w
            continue
        top = z1 - (rng.uniform(0, 0.25) if rng.random() < decay * 0.25 else 0)   # 烂掉的板头
        replaced = rng.random() < decay * 0.3                                   # 后补的新板（偏浅、偏黄）
        t = tint_of(rng, 0.22 + decay * 0.2, warm=0.12 if replaced else 0.0)
        if replaced:
            t = tuple(c * 1.55 for c in t)
        B.box("plank", (w - 0.012, thick, top - z0), (x + w / 2, y + jit(rng, 0.012), (z0 + top) / 2),
              rot=(0, jit(rng, 0.008), 0), tint=t)
        x += w
    # 板壁底部的水渍暗带
    B.box("wood_old", (x1 - x0, thick + 0.01, 0.18), ((x0 + x1) / 2, y - 0.005, z0 + 0.09), tint=0.55)


class _SwapXY:
    """把沿 X 铺的构件转 90° 铺到 Y 方向（山墙面板壁用）。"""

    def __init__(self, B):
        self.B = B

    def box(self, mat, size, loc, rot=(0, 0, 0), tint=1.0, m=None):
        self.B.box(mat, (size[1], size[0], size[2]), (loc[1], loc[0], loc[2]), rot=(rot[1], rot[0], rot[2]), tint=tint)


def lattice_window(B, cx, cz, y, w, h, rng, lit=False, broken=0.0):
    """格窗：外框 + 方格棂 + 后面窗纸（亮/暗）。"""
    f = 0.06
    B.box("wood", (w + 2 * f, 0.07, f), (cx, y - 0.02, cz + h / 2 + f / 2), tint=tint_of(rng))
    B.box("wood", (w + 2 * f, 0.07, f), (cx, y - 0.02, cz - h / 2 - f / 2), tint=tint_of(rng))
    B.box("wood", (f, 0.07, h), (cx - w / 2 - f / 2, y - 0.02, cz), tint=tint_of(rng))
    B.box("wood", (f, 0.07, h), (cx + w / 2 + f / 2, y - 0.02, cz), tint=tint_of(rng))
    # 窗台（雨水在上面反光）
    B.box("wood_old", (w + 0.3, 0.16, 0.05), (cx, y - 0.07, cz - h / 2 - f - 0.02), tint=tint_of(rng))
    n_x = max(3, round(w / 0.16))
    n_z = max(3, round(h / 0.16))
    bar = 0.022
    for i in range(1, n_x):
        B.box("wood", (bar, 0.03, h), (cx - w / 2 + w * i / n_x, y - 0.03, cz), tint=0.8)
    for j in range(1, n_z):
        if rng.random() < broken:
            continue
        B.box("wood", (w, 0.03, bar), (cx, y - 0.03, cz - h / 2 + h * j / n_z), tint=0.8)
    # 窗纸：亮窗用发光，暗窗用屋内黑；破洞窗纸只占一部分
    B.box("glow" if lit else "dark_in", (w, 0.01, h), (cx, y + 0.01, cz))


def plank_door(B, cx, z0, y, rng, w=0.9, h=2.0, barred=True):
    plank_wall(B, cx - w / 2, cx + w / 2, z0, z0 + h, y - 0.03, rng, decay=0.15, pw=0.15, thick=0.05)
    B.box("wood", (w + 0.16, 0.08, 0.1), (cx, y - 0.05, z0 + h + 0.05), tint=tint_of(rng))
    if barred:  # 门外横闩：本来要走却没走，门从外面闩着
        B.box("wood_old", (w + 0.5, 0.07, 0.09), (cx, y - 0.11, z0 + h * 0.55), rot=(0, 0.03, 0), tint=1.2)
        B.box("brass", (0.08, 0.04, 0.12), (cx + 0.1, y - 0.16, z0 + h * 0.55))


def railing(B, x0, x1, z, y, rng, h=0.9):
    """美人靠栏杆：扶手 + 竖棂 + 外倾靠背。"""
    B.beam("wood", (x0, y, z + h), (x1, y, z + h), 0.07, tint=tint_of(rng))
    B.beam("wood", (x0, y, z + 0.12), (x1, y, z + 0.12), 0.06, tint=tint_of(rng))
    x = x0 + 0.1
    while x < x1:
        lean = -0.16  # 靠背向外倾
        B.beam("wood", (x, y, z + 0.12), (x, y + lean, z + h), 0.03, tint=tint_of(rng, 0.25))
        x += 0.13 + jit(rng, 0.01)


def hanging_post(B, x, y, ztop, rng, length=0.7):
    """垂瓜柱：吊脚楼挑出部分的悬空短柱，下端雕成瓜形。"""
    zb = ztop - length
    B.box("wood", (0.13, 0.13, length), (x, y, ztop - length / 2), tint=tint_of(rng))
    B.blob("wood", (x, y, zb - 0.05), 0.11, rng, squash=(1, 1, 1.3), rough=0.1, tint=tint_of(rng))


def roof(B, x0, x1, y_front, y_back, z_eave, pitch, rng, decay=0.3, upturn=0.45,
         tile_w=0.2, tile_l=0.24, gable_l=None, gable_r=None):
    """双坡瓦面（只建朝相机的前坡 + 屋脊；后坡对横版镜头看不到大半，简化为一块板）。
    瓦：板瓦 + 盖瓦交替成垄，每片略微错位；两端起翘（翼角）。"""
    run = y_back - y_front
    rise = math.tan(pitch) * run
    z_ridge = z_eave + rise
    W = x1 - x0
    ncols = int(W / tile_w)
    nrows = int(math.hypot(run, rise) / tile_l)
    slope = Vector((0, run, rise)).normalized()

    def lift(x):
        # 两端起翘：离端头 1.2 m 内抛物线抬起
        d = min(x - x0, x1 - x)
        return upturn * max(0.0, 1 - d / 1.2) ** 2

    sag = 0.12 * decay  # 檐口下垂
    for c in range(ncols):
        xc = x0 + (c + 0.5) * W / ncols
        cover = c % 2 == 1   # 盖瓦（凸）/ 板瓦（凹）
        # 中间下垂（年久）
        mid = 1 - abs((xc - (x0 + x1) / 2) / (W / 2))
        dz_col = lift(xc) - sag * mid
        for r in range(nrows):
            if rng.random() < decay * 0.02 and r > 1:   # 掉瓦
                continue
            s0 = r * tile_l
            p = Vector((xc, y_front, z_eave + dz_col * (1 - r / nrows))) + slope * s0
            p.x += jit(rng, 0.01)
            # 每片瓦：一段弧面（4 段）
            seg = 4
            rad = tile_w * 0.55
            verts = []
            L = tile_l * 1.35
            for k in range(2):
                base = p + slope * (L * k)
                for i in range(seg + 1):
                    t = math.pi * i / seg
                    if cover:
                        off = Vector((-math.cos(t) * rad, 0, math.sin(t) * rad * 0.6 + 0.04))
                    else:
                        off = Vector((-math.cos(t) * rad, 0, -math.sin(t) * rad * 0.35 + 0.04))
                    off = Matrix.Rotation(-math.atan2(rise, run), 3, "X") @ off
                    verts.append(base + off + Vector((0, 0, jit(rng, 0.006))))
            faces = [(i, i + 1, seg + 2 + i, seg + 1 + i) for i in range(seg)]
            t = tint_of(rng, 0.18 + 0.15 * decay)
            B.poly("tile", verts, faces, tint=t)
            # 瓦头（滴水）：第一排盖瓦端头一个小圆面
            if r == 0 and cover:
                B.cyl("tile", p - slope * 0.02, p + slope * 0.04, rad * 0.62, seg=6, tint=0.8)
        # 苔：长在下半截瓦垄的凹处
        if rng.random() < 0.18 + decay * 0.35:
            s = rng.uniform(0, 0.45) * math.hypot(run, rise)
            p = Vector((xc, y_front, z_eave + dz_col)) + slope * s
            moss_clump(B, p.x, p.y, p.z + 0.04, rng, n=rng.randint(2, 5), spread=0.18, size=0.07)
    # 衬板（屋面板）
    B.poly("wood_old", [Vector((x0, y_front + 0.02, z_eave - 0.04)), Vector((x1, y_front + 0.02, z_eave - 0.04)),
                        Vector((x1, y_back, z_ridge - 0.04)), Vector((x0, y_back, z_ridge - 0.04))],
           [(0, 1, 2, 3)], tint=0.4)
    # 屋脊：叠瓦 + 两端起翘的脊头
    B.box("tile", (W + 0.2, 0.24, 0.22), ((x0 + x1) / 2, y_back, z_ridge + 0.1), tint=0.9)
    x = x0
    while x < x1:  # 脊上竖排小瓦（花脊）
        B.box("tile", (0.05, 0.2, 0.14), (x, y_back, z_ridge + 0.28), rot=(0, 0.5, 0), tint=tint_of(rng))
        x += 0.12
    for xe, sgn in ((x0 - 0.05, -1), (x1 + 0.05, 1)):   # 脊头：短而回卷
        B.beam("tile", (xe, y_back, z_ridge + 0.12), (xe + sgn * 0.3, y_back, z_ridge + 0.32), 0.18, tint=0.9)
        B.beam("tile", (xe + sgn * 0.3, y_back, z_ridge + 0.32), (xe + sgn * 0.22, y_back, z_ridge + 0.48), 0.13, tint=0.9)
    # 后坡（一块板，只为了遮光和挡住天）
    B.poly("tile", [Vector((x0, y_back, z_ridge)), Vector((x1, y_back, z_ridge)),
                    Vector((x1, y_back + run, z_eave)), Vector((x0, y_back + run, z_eave))],
           [(3, 2, 1, 0)], tint=0.7)
    # 封檐板 + 檐下椽子（相机在下方，看得到）
    B.box("wood", (W + 0.1, 0.05, 0.16), ((x0 + x1) / 2, y_front + 0.04, z_eave - 0.04), tint=tint_of(rng))
    x = x0 + 0.1
    while x < x1:
        B.beam("wood", (x, y_front + 0.06, z_eave - 0.12 + lift(x)), (x, y_front + 1.4, z_eave - 0.12 + rise * 1.4 / run),
               0.07, tint=tint_of(rng, 0.25))
        x += 0.32
    return z_ridge


def gable_end(B, x, y_front, y_back, z_eave, z_ridge, rng, decay):
    """山墙面：穿斗架的立柱 + 层层穿枋，透过山面看得见结构（横版镜头下最有辨识度）。"""
    run = y_back - y_front
    for k, yy in enumerate((y_front + 0.3, y_front + run * 0.5, y_back)):
        zt = z_eave + (yy - y_front) / run * (z_ridge - z_eave)
        B.box("wood", (0.16, 0.16, zt - z_eave + 0.3), (x, yy, (z_eave + zt) / 2), tint=tint_of(rng))
    for t in (0.3, 0.62):
        z = z_eave + (z_ridge - z_eave) * t
        yz = y_front + (z - z_eave) / (z_ridge - z_eave) * run + 0.25   # 只到屋面下
        B.box("wood", (0.12, y_back - yz, 0.1), (x, (yz + y_back) / 2, z), tint=tint_of(rng))
    # 山面封板（三角）：竖板，退在立柱后面
    B.poly("plank", [Vector((x, y_front + 0.4, z_eave)), Vector((x, y_back + run * 0.75, z_eave)),
                     Vector((x, y_back, z_ridge - 0.15))], [(0, 1, 2)], tint=0.75)


def chest(B, x, y, z, rng, w=0.8, d=0.5, h=0.48, sealed=True, moss=0.6, rot=0.0):
    """旧皮箱 / 木箱笼：贴交叉白封条、长苔、从没打开过。"""
    mat = "leather" if rng.random() < 0.5 else "wood_old"
    R = Matrix.Translation((x, y, z + h / 2)) @ Matrix.Rotation(rot, 4, "Z")
    B.box(mat, (w, d, h), None, m=R, tint=tint_of(rng, 0.3))
    # 箱角包铜 / 箍
    for sx in (-1, 1):
        B.box("brass", (0.05, d + 0.02, h + 0.02), None,
              m=R @ Matrix.Translation((sx * (w / 2 - 0.08), 0, 0)), tint=0.6)
    B.box("wood", (w + 0.02, d + 0.02, 0.05), None, m=R @ Matrix.Translation((0, 0, h * 0.18)), tint=0.7)
    if sealed:  # 交叉白封条（贴在正面）
        for a in (0.55, -0.55):
            B.box("paper", (0.05, 0.01, math.hypot(w, h) * 0.55), None,
                  m=R @ Matrix.Translation((0, -d / 2 - 0.006, 0)) @ Matrix.Rotation(a, 4, "Y"),
                  tint=tint_of(rng, 0.15))
    if rng.random() < moss:
        moss_clump(B, x + jit(rng, w / 3), y, z + h, rng, n=rng.randint(2, 5), spread=w / 3, size=0.07)


def lantern(B, x, y, z_top, rng, lit=False, r=0.2, h=0.42):
    """白纸送行灯笼（不点）：竹骨 + 纸面 + 吊绳。"""
    B.beam("wood", (x, y, z_top), (x, y, z_top - 0.25), 0.015)
    cz = z_top - 0.25 - h / 2
    seg = 8
    rings = 5
    verts, faces = [], []
    for i in range(rings + 1):
        t = i / rings
        zz = cz + h / 2 - h * t
        rr = r * (0.55 + 0.45 * math.sin(math.pi * t))
        for j in range(seg):
            th = 2 * math.pi * j / seg
            verts.append(Vector((x + rr * math.cos(th), y + rr * math.sin(th), zz)))
    for i in range(rings):
        for j in range(seg):
            a = i * seg + j
            b = i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    B.poly("glow" if lit else "paper", verts, faces, tint=tint_of(rng, 0.08))
    B.cyl("wood", (x, y, cz + h / 2), (x, y, cz + h / 2 + 0.04), r * 0.6, seg=8)
    B.cyl("wood", (x, y, cz - h / 2 - 0.04), (x, y, cz - h / 2), r * 0.6, seg=8)
    # 下垂的白纸穗
    B.box("paper", (0.04, 0.01, 0.3), (x, y, cz - h / 2 - 0.2), tint=0.9)


def awning(B, x0, x1, y0, z0, depth, drop, rng):
    """油布斜雨棚：两根撑杆 + 一块下垂的油布（中间兜水下凹），补丁。"""
    nx, ny = 8, 4
    verts, faces = [], []
    for i in range(nx + 1):
        for j in range(ny + 1):
            u, v = i / nx, j / ny
            sag = 0.12 * math.sin(math.pi * u) * math.sin(math.pi * v * 0.9)
            verts.append(Vector((x0 + (x1 - x0) * u + jit(rng, 0.01),
                                 y0 - depth * v,
                                 z0 - drop * v - sag)))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            faces.append((a, a + ny + 1, a + ny + 2, a + 1))
    B.poly("oilcloth", verts, faces, tint=tint_of(rng, 0.15))
    for xx in (x0 + 0.05, x1 - 0.05):
        B.beam("wood", (xx, y0 - depth, z0 - drop), (xx, y0 - depth + 0.1, z0 - drop - 1.6), 0.05)


# ---------------------------------------------------------------- 整栋楼

def house(B, x0, width, y0, rng, stilt=1.3, floors=(2.1, 2.5), cantilever=0.8, depth=4.0,
          decay=0.35, lit=(False, True), balcony=True, pitch=0.48, ground=0.0, door=True,
          props=True, lantern_lit=False, gable_side=None, light_out=None):
    """一栋吊脚楼（正立面朝相机）。

    x0, width     立面左端与宽度（下层）
    y0            下层立面所在 Y（上层挑出 cantilever 到 y0 - cantilever）
    stilt         吊脚高度；floors 每层层高
    decay         0 = 刚住下几年的送行人，1 = 困了三代人的老住户
    lit           每层是否有亮窗；light_out 收集屋内补光位置给场景放灯
    """
    x1 = x0 + width
    bay = width / max(2, round(width / 1.7))
    xs = [x0 + i * bay for i in range(round(width / bay) + 1)]
    ys = (y0, y0 + depth / 2, y0 + depth)
    z_floor1 = ground + stilt
    z_floor2 = z_floor1 + floors[0]
    z_top = z_floor2 + floors[1]
    yf2 = y0 - cantilever

    # 石墩 + 吊脚 + 通柱（每根略歪）
    for x in xs:
        for y in ys:
            zp = stone_pad(B, x, y, rng, z=ground)
            lean = jit(rng, 0.025) * (0.5 + decay)
            top = z_floor2 if y == y0 else z_top
            B.beam("wood", (x, y, zp), (x + lean * top, y, top), 0.17, tint=tint_of(rng))
            if rng.random() < 0.5 + decay * 0.5:
                moss_clump(B, x, y - 0.15, zp, rng, n=3, spread=0.2, size=0.08)
    # 上层前排立柱（落在挑梁上）
    for x in xs:
        B.beam("wood", (x, yf2, z_floor2 - 0.1), (x, yf2, z_top), 0.15, tint=tint_of(rng))
        hanging_post(B, x, yf2, z_floor2, rng, length=0.55)
    # 吊脚之间的斜撑（剪刀撑）
    for i in range(len(xs) - 1):
        if rng.random() < 0.75:
            a, b = xs[i], xs[i + 1]
            if rng.random() < 0.5:
                a, b = b, a
            B.beam("wood_old", (a, y0 + 0.12, ground + 0.35), (b, y0 + 0.12, z_floor1 - 0.1), 0.09, tint=tint_of(rng))
    # 楼面：地栿梁 + 穿枋（梁头穿出立面）
    for z in (z_floor1, z_floor2):
        B.box("wood", (width + 0.5, 0.2, 0.22), ((x0 + x1) / 2, y0 - 0.02, z), tint=tint_of(rng))
        for x in xs:
            B.box("wood", (0.12, 0.45, 0.14), (x, y0 - 0.2, z + 0.28), tint=tint_of(rng, 0.25))  # 梁头
    # 挑枋：从下层立面挑出托住上层
    for x in xs:
        B.beam("wood", (x, y0 + 0.3, z_floor2 - 0.05), (x, yf2 - 0.25, z_floor2 - 0.05), 0.14, 0.18, tint=tint_of(rng))
        B.beam("wood", (x, y0 - 0.02, z_floor2 - 0.9), (x, yf2 + 0.08, z_floor2 - 0.12), 0.09, tint=tint_of(rng))  # 斜撑
    B.box("wood", (width + 0.4, 0.18, 0.2), ((x0 + x1) / 2, yf2, z_floor2), tint=tint_of(rng))
    B.box("wood_old", (width + 0.3, cantilever + 0.2, 0.08), ((x0 + x1) / 2, (y0 + yf2) / 2, z_floor2 + 0.05), tint=0.8)

    # 下层：吊脚间是空的（放箱笼），下层板壁 + 门 + 窗
    gaps = []
    plank_wall(B, x0, x1, z_floor1 + 0.1, z_floor2 - 0.12, y0, rng, decay=decay, gaps=gaps)
    B.box("dark_in", (width, 0.05, floors[0]), ((x0 + x1) / 2, y0 + 0.08, (z_floor1 + z_floor2) / 2))
    if door:
        plank_door(B, x0 + bay * 0.5 + 0.1, z_floor1 + 0.1, y0 - 0.03, rng, h=min(2.0, floors[0] - 0.2))
    wx = x0 + bay * 1.5 if len(xs) > 2 else x1 - 0.7
    lattice_window(B, wx, z_floor1 + floors[0] * 0.55, y0 - 0.05, 0.9, 0.8, rng, lit=lit[0], broken=decay * 0.3)
    # 上层：板壁 + 大格窗 + 美人靠
    plank_wall(B, x0, x1, z_floor2 + 0.1, z_top - 0.05, yf2 + 0.1, rng, decay=decay * 0.8, gaps=gaps)
    B.box("dark_in", (width, 0.05, floors[1]), ((x0 + x1) / 2, yf2 + 0.2, (z_floor2 + z_top) / 2))
    lattice_window(B, x0 + width * 0.32, z_floor2 + floors[1] * 0.55, yf2 + 0.05, 1.3, 1.0, rng,
                   lit=lit[1], broken=decay * 0.2)
    if width > 4:
        lattice_window(B, x0 + width * 0.75, z_floor2 + floors[1] * 0.55, yf2 + 0.05, 0.8, 0.9, rng,
                       lit=False, broken=decay * 0.4)
    # 两侧山墙面板壁（下层整进深，上层含挑出部分）
    for sx, gx in ((-1, x0 + 0.02), (1, x1 - 0.02)):
        plank_wall(B, y0, y0 + depth, z_floor1 + 0.1, z_floor2 - 0.12, gx - sx * 0.08, rng, decay=decay, side=True)
        plank_wall(B, yf2 + 0.1, y0 + depth, z_floor2 + 0.1, z_top - 0.05, gx - sx * 0.08, rng, decay=decay * 0.8, side=True)
        # 山面穿枋：横向穿过立柱、梁头出头（穿斗架在侧面看得见）
        for zz in (z_floor1 + floors[0] * 0.5, z_floor2 + floors[1] * 0.45, z_top - 0.15):
            ya = yf2 - 0.25 if zz > z_floor2 else y0 - 0.25
            B.box("wood", (0.1, y0 + depth + 0.5 - ya, 0.13), (gx + sx * 0.02, (ya + y0 + depth + 0.25) / 2, zz),
                  tint=tint_of(rng))
    if balcony:
        railing(B, x0 - 0.1, x1 + 0.1, z_floor2 + 0.08, yf2 - 0.35, rng)
        B.box("wood_old", (width + 0.4, 0.45, 0.06), ((x0 + x1) / 2, yf2 - 0.15, z_floor2 + 0.1), tint=0.8)
    # 屋顶
    z_ridge = roof(B, x0 - 1.0, x1 + 1.0, yf2 - 0.9, y0 + depth / 2, z_top, pitch, rng, decay=decay)
    for gx in (x0 - 0.02, x1 + 0.02):
        gable_end(B, gx, yf2 - 0.2, y0 + depth / 2, z_top, z_ridge, rng, decay)
    # 檐下挂灯笼
    lantern(B, x0 + width * 0.82, yf2 - 0.7, z_top - 0.05, rng, lit=lantern_lit)

    # 生活痕迹：吊脚下堆箱笼（贴封条、长苔、从没拎走）
    if props:
        cx = x0 + 0.3
        while cx < x1 - 0.8:
            if rng.random() < 0.7:
                w = rng.uniform(0.6, 0.9)
                chest(B, cx + w / 2, y0 + 0.5 + jit(rng, 0.2), ground, rng, w=w, rot=jit(rng, 0.12))
                if rng.random() < 0.5:
                    w2 = w * rng.uniform(0.7, 0.9)
                    chest(B, cx + w / 2 + jit(rng, 0.1), y0 + 0.5, ground + 0.48, rng, w=w2, h=0.4, rot=jit(rng, 0.2))
                cx += w + 0.1
            else:
                cx += 0.6
    if light_out is not None:
        if lit[0]:
            light_out.append((wx, y0 + 1.0, z_floor1 + floors[0] * 0.55))
            light_out.append(("spill", wx, y0 - 0.5, z_floor1 + floors[0] * 0.55))
        if lit[1]:
            light_out.append((x0 + width * 0.32, yf2 + 1.0, z_floor2 + floors[1] * 0.55))
    return dict(z_top=z_top, z_ridge=z_ridge, z_floor1=z_floor1, z_floor2=z_floor2, yf2=yf2)


def far_house(B, x, y, z, rng, s=1.0, lit=False):
    """远村屋：只保留大形（吊脚、屋身、挑檐、起翘屋顶），参数化出不同高矮胖瘦。"""
    w = rng.uniform(3.5, 7.0) * s
    h1 = rng.uniform(2.0, 2.6) * s
    nf = rng.choice((1, 1, 1, 2))
    st = rng.uniform(1.0, 3.5) * s
    d = 4.0 * s
    for i in range(4):
        xx = x - w / 2 + w * i / 3
        B.beam("wood", (xx, y, z - 2.0 * s), (xx, y, z + st), 0.25 * s, tint=tint_of(rng))
    zz = z + st
    for f in range(nf):
        ww = w + (0.6 * s if f > 0 else 0)
        B.box("plank", (ww, d, h1), (x, y + d / 2 - (0.5 * s if f > 0 else 0), zz + h1 / 2), tint=tint_of(rng, 0.3))
        if lit and f == nf - 1:
            B.box("glow", (0.7 * s, 0.05, 0.6 * s), (x + jit(rng, w / 4), y - 0.55 * s, zz + h1 / 2))
        zz += h1
    # 屋顶：两坡 + 起翘
    ov = 1.6 * s
    rz = zz + rng.uniform(2.0, 2.8) * s
    x0, x1 = x - w / 2 - ov, x + w / 2 + ov
    up = rng.uniform(0.3, 0.7) * s
    xm = (x0 + x1) / 2
    verts = [Vector((x0, y - 1.2 * s, zz + up)), Vector((xm, y - 1.2 * s, zz)), Vector((x1, y - 1.2 * s, zz + up)),
             Vector((x1 - 0.6 * s, y + d / 2, rz)), Vector((xm, y + d / 2, rz)), Vector((x0 + 0.6 * s, y + d / 2, rz))]
    B.poly("tile", verts, [(0, 1, 4, 5), (1, 2, 3, 4)], tint=0.5 * (1 + jit(rng, 0.2)))
    B.box("tile", (w, 0.3 * s, 0.3 * s), (x, y + d / 2, rz), tint=0.45)
    if rng.random() < 0.5:
        lantern(B, x + w / 3, y - 1.0 * s, zz, rng, r=0.25 * s, h=0.5 * s)
