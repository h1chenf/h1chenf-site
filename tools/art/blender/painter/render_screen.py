"""《烛城》开场 · 寨门一屏按油画规格（1920×1080，102 px/米，主角 180px）重渲，并导出“画家”要用的通道。

模型一块不改：场景还是 diaojiao/village.py + strips.py 的崖边路，这里只换镜头规格、分层和打光，
另外给每个构件（每根梁、每片瓦、每块石头）记下“它是哪一件”和“它的长轴朝哪边”，画的时候笔触才知道顺着谁走。

  blender-py render_screen.py 输出目录 keep  [层 ...]   # 保守版：原来的灯和天光，一盏不动
  blender-py render_screen.py 输出目录 stage [层 ...]   # 突破版：逆光、收灯、镜头这边加一道檐廊当框
  层：back front over fg（不写 = 全出）
环境变量：SAMPLES（默认 64）、SCALE（默认 1；0.333 出 640×360 的快速预览）、X0（窗口左边，村子坐标，米）

每层一张多层 EXR：Combined / Depth / Normal / Position / DiffCol，
  灯光分组 Combined_sky（天光）、Combined_rim（逆光，只有突破版用）和 Combined_warm（灯和亮窗）：每类光单独一层，游戏里灯才能单独明灭，
  AOV prim（每个构件一个随机色）/ axis（构件长轴在画面上的方向，双角编码）/ matid（材质编号）。
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "diaojiao"))
import kit      # noqa: E402
import scene as S  # noqa: E402
import village  # noqa: E402
import strips   # noqa: E402

W, H = 1920, 1080
VIEW_W = 18.8                       # 一屏宽（米），和像素版同一个镜头
PPM = W / VIEW_W                    # 102.13 px/米
FEET_ROW = 909                      # 主角脚底线（= 像素版第 303 行 ×3）
PITCH = S.CAM_PITCH
Z_C = village.Z_C
ROAD_DX = 35.84                     # 崖边路 x=0 在村子坐标里的位置（游戏里路的长图左边在 2366px）
X0 = float(os.environ.get("X0", "28.6"))
VARIANT = sys.argv[2] if len(sys.argv) > 2 else "keep"
MAT_IDS = {}


# ---------------------------------------------------------------- 每个构件多记两样东西

def _screen_axis(vs):
    """构件的长轴（主成分）投到画面上 → (cos2φ·w, sin2φ·w, w)；w = 细长程度 0..1（方块、球接近 0）。"""
    a = np.asarray(vs, dtype=np.float64)
    c = a - a.mean(0)
    cov = c.T @ c / max(1, len(a))
    val, vec = np.linalg.eigh(cov)
    ax = vec[:, 2]
    l1, l2 = math.sqrt(max(val[2], 1e-12)), math.sqrt(max(val[1], 1e-12))
    sx = ax[0]
    sy = ax[2] * math.cos(PITCH) + ax[1] * math.sin(PITCH)
    n = math.hypot(sx, sy)
    w = min(1.0, max(0.0, (l1 / l2 - 1.6) / 2.5)) * min(1.0, n * 1.6)
    if n < 1e-6:
        return (0.0, 0.0, 0.0)
    phi = math.atan2(sy, sx)
    return (math.cos(2 * phi) * w, math.sin(2 * phi) * w, w)


class Policy:
    """突破版的收灯：发光的窗纸、灯笼只留在几座“光岛”里，其余换回不发光的材质。"""
    glow_seen = 0
    glow_kept = 0

    @staticmethod
    def keep_glow(c):
        x, y, z = c
        if 30.2 <= x <= 33.5 and Z_C + 1.2 <= z <= Z_C + 2.6 and y < 3.0:      # 灯笼铺檐下那一排：只留三盏
            return "glow" if int(round((x - 30.7) / 0.34)) in (0, 3, 6) else None
        if 27.8 <= x <= 30.3 and z <= Z_C + 2.4 and y < 2.0:                   # 探到石阶上方的那串：留最低的两盏引路
            return "glow_dim" if x < 29.2 else None
        if 35.6 <= x <= 37.6 and Z_C + 1.8 <= z <= Z_C + 2.8 and y < 2.0:      # 寨门下一对大灯：最后一点暖，压暗一档
            return "glow_dim"
        if 37.0 <= x <= 41.5 and y > 9.0:                                      # 坡上雾里一扇还亮着的窗
            return "glow_dim"
        if 34.3 <= x <= 34.9 and y < 1.5 and z < Z_C + 1.6:                    # 掌箱人身边的小灯（突破版加的）
            return "glow_dim"
        return None


_poly0 = kit.Builder.poly


def _poly(self, mat, verts, faces, tint=1.0):
    vs = [Vector(v) for v in verts]
    if mat == "glow" and VARIANT == "stage":
        c = sum(vs, Vector()) / len(vs)
        Policy.glow_seen += 1
        m2 = Policy.keep_glow(c)
        if m2 is None:
            mat = "dark_in" if len(vs) == 8 else "paper"       # 8 个顶点的是窗纸，其余是灯笼
        else:
            mat = m2
            Policy.glow_kept += 1
    b = self.parts.setdefault(mat, [[], [], [], [], []])
    off = len(b[0])
    b[0].extend(vs)
    pid = _poly.rng.random(), _poly.rng.random(), _poly.rng.random()
    ax = _screen_axis(vs)
    for f in faces:
        b[1].append([i + off for i in f])
        b[2].append(tint)
        b[3].append(pid)
        b[4].append(ax)


_poly.rng = random.Random(20261219)


def _flush(self, mats, collection=None):
    objs = []
    for mat, (verts, faces, tints, prims, axes) in self.parts.items():
        if not faces:
            continue
        me = bpy.data.meshes.new(f"{self.name}_{mat}")
        me.from_pydata([tuple(v) for v in verts], [], faces)
        n_poly = len(me.polygons)
        tot = np.empty(n_poly, dtype=np.int32)
        me.polygons.foreach_get("loop_total", tot)

        def corner(vals):
            a = np.array([(*(v if isinstance(v, tuple) else (v, v, v)), 1.0) for v in vals[:n_poly]], dtype=np.float32)
            return np.repeat(a, tot, axis=0).ravel()
        for name, vals in (("tint", tints), ("prim", prims), ("axis", axes)):
            attr = me.color_attributes.new(name, "FLOAT_COLOR", "CORNER")
            attr.data.foreach_set("color", corner(vals))
        me.polygons.foreach_set("use_smooth", np.zeros(n_poly, dtype=bool))
        me.materials.append(mats[mat])
        ob = bpy.data.objects.new(me.name, me)
        (collection or bpy.context.scene.collection).objects.link(ob)
        objs.append(ob)
    self.parts = {}
    return objs


kit.Builder.poly = _poly
kit.Builder.flush = _flush
kit.Builder._bucket = lambda self, mat: self.parts.setdefault(mat, [[], [], [], [], []])


def add_aovs(sc, mats):
    vl = sc.view_layers[0]
    for name, typ in (("prim", "COLOR"), ("axis", "COLOR"), ("matid", "VALUE")):
        a = vl.aovs.add()
        a.name, a.type = name, typ
    for i, (name, m) in enumerate(sorted(mats.items())):
        MAT_IDS[name] = i + 1
        nt = m.node_tree
        for an in ("prim", "axis"):
            at = nt.nodes.new("ShaderNodeAttribute")
            at.attribute_name = an
            out = nt.nodes.new("ShaderNodeOutputAOV")
            out.aov_name = an
            nt.links.new(at.outputs["Color"], out.inputs["Color"])
        v = nt.nodes.new("ShaderNodeValue")
        v.outputs[0].default_value = i + 1
        out = nt.nodes.new("ShaderNodeOutputAOV")
        out.aov_name = "matid"
        nt.links.new(v.outputs[0], out.inputs["Value"])


# ---------------------------------------------------------------- 镜头

def up_of(y, z):
    """正交镜头里一个点在画面上的高度（米）。"""
    return z * math.cos(PITCH) + y * math.sin(PITCH)


def row_of(y, z):
    return FEET_ROW - (up_of(y, z) - up_of(-1.0, Z_C)) * PPM


def z_at_row(row, y):
    return ((FEET_ROW - row) / PPM + up_of(-1.0, Z_C) - y * math.sin(PITCH)) / math.cos(PITCH)


def add_camera(sc, ortho):
    for o in list(bpy.data.objects):
        if o.type == "CAMERA":
            bpy.data.objects.remove(o)
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.clip_end = 20000
    cam.location = (X0 + VIEW_W / 2, -S.CAM_DIST, S.CAM_Z)
    cam.rotation_euler = (math.radians(90) - PITCH, 0, 0)
    if ortho:
        cam_d.type = "ORTHO"
        cam_d.ortho_scale = VIEW_W
    else:
        cam_d.lens = 36 * S.CAM_DIST / VIEW_W
    # 像素版里脚底在 z=0 时落在第 303 行；上街高 2.35 米，镜头跟着抬，内容整体往下挪
    cam_d.shift_y = (Z_C * math.cos(PITCH) * PPM + (FEET_ROW - 909)) / W
    return cam


# ---------------------------------------------------------------- 突破版多搭的一样东西：镜头这边的檐廊

def veranda(FG, rng, x0, x1, post_x=()):
    """街这一侧人家的檐廊：镜头在廊下往外看。屋面朝镜头抬高，所以看得见望板和椽子的底面；
    檐口一排参差的椽尾和缺了几片的滴水瓦。柱子落在屏幕下沿以外，不是飘着的。
    它只占屏幕上沿和最左边，中间留给人走。"""
    y_e, y_in = -4.4, -9.6                      # 檐口 / 往镜头这边的高处
    z_e = z_at_row(168, y_e)                    # 檐口落在屏幕第 168 行上下
    rise = math.tan(math.radians(27)) * (y_e - y_in)
    z_in = z_e + rise

    def on_slope(y, dz=0.0):
        t = (y_e - y) / (y_e - y_in)
        return z_e + rise * t + dz

    def sp(x, y):
        return Vector((x, y, on_slope(y, -0.02)))
    # 望板底面；靠寨门那头烂掉一角，檐口不是齐刷刷一条直线收尾
    FG.poly("dark_in", [sp(x0 - 1, y_e + 0.06), sp(x1 - 2.6, y_e + 0.06), sp(x1 - 2.2, y_e - 0.5), sp(x1 - 1.3, y_e - 0.35),
                        sp(x1 - 0.9, y_e - 1.5), sp(x1 - 0.2, y_e - 1.9), sp(x1 + 0.5, y_in), sp(x0 - 1, y_in)],
            [(0, 1, 2, 3, 4, 5, 6, 7)], tint=1.0)
    x_vp = 32.0                                 # 椽子朝这里收：离镜头越近散得越开，像仰头看檐底时的透视，也把眼睛引向灯笼铺
    x = x0 - 0.8
    while x < x1 - 0.1:                         # 椽子：顺坡，椽尾长短不齐，偶尔缺一根、断一截（不挂任何垂下来的东西）
        if rng.random() > 0.07:
            r = rng.random()
            out = rng.uniform(0.10, 0.55) if r > 0.2 else (-rng.uniform(0.4, 1.3) if r > 0.07 else rng.uniform(0.6, 0.85))
            ya = y_e + out
            xb = x_vp + (x - x_vp) * 1.32 + kit.jit(rng, 0.03)
            xa = x + (x - xb) * (ya - y_e) / (y_e - y_in)
            FG.beam("wood_old", (xa, ya, on_slope(ya, -0.09)), (xb, y_in, on_slope(y_in, -0.09)), 0.095, 0.12,
                    tint=0.55 + kit.jit(rng, 0.14))
        x += rng.uniform(0.33, 0.47)
    for (yy, w, t) in ((y_e - 0.55, 0.20, 0.50), (y_e - 2.3, 0.16, 0.42)):        # 檐檩、金檩
        FG.beam("wood", (x0 - 1, yy, on_slope(yy, -0.24)), (x1 - (1.1 if yy > y_e - 1 else 0.3), yy, on_slope(yy, -0.24) - 0.05), w, tint=t)
    x = x0 - 0.9
    while x < x1 - 2.7:                         # 滴水瓦：檐口一排小瓦头，缺几片
        wv = rng.uniform(0.17, 0.21)
        if rng.random() > 0.22:
            FG.box("tile", (wv - 0.02, 0.5, 0.05), (x + wv / 2, y_e - 0.12, z_e + 0.13 + kit.jit(rng, 0.015)),
                   rot=(math.radians(-27), 0, kit.jit(rng, 0.05)), tint=0.8 + kit.jit(rng, 0.25))
            if rng.random() < 0.35:
                FG.box("tile", (wv * 0.7, 0.04, rng.uniform(0.05, 0.11)), (x + wv / 2, y_e + 0.14, z_e - 0.02), tint=0.7)
        x += wv
    for px in post_x:                           # 廊柱：从檩下一直落到屏幕下沿以外
        yp = y_e - 0.55
        FG.cyl("wood", (px, yp, z_at_row(1300, yp)), (px + kit.jit(rng, 0.03), yp, on_slope(yp, -0.3)), 0.21, seg=12, r2=0.185)
        FG.beam("wood", (px, yp, on_slope(yp, -0.95)), (px + 0.85, yp, on_slope(yp, -0.36)), 0.1, tint=0.7)      # 雀替位置的一根斜撑
        FG.box("wood", (0.5, 0.26, 0.16), (px, yp, on_slope(yp, -0.38)), tint=0.6)


# ---------------------------------------------------------------- 搭场景、打光

def build():
    rng = random.Random(7)
    g_v, l_v = village.build(rng)
    g_r, l_r = strips.build_road(random.Random(7))
    extra, extra_front = [], []
    if VARIANT == "stage":
        FG = kit.Builder("fg")
        veranda(FG, random.Random(11), X0 - 0.5, 34.9, post_x=(X0 + 0.95,))
        extra.append(FG)
        # 掌箱人是要紧的人，不能坐在两座光岛中间的黑里：给他箱子后面插一根竹竿，挑一盏小灯
        FR = kit.Builder("front_extra")
        r2 = random.Random(23)
        FR.beam("bamboo", (34.72, 1.12, Z_C), (34.70, 1.10, Z_C + 1.52), 0.022, tint=0.5)
        FR.beam("bamboo", (34.70, 1.10, Z_C + 1.47), (34.58, 0.86, Z_C + 1.43), 0.016, tint=0.5)
        kit.lantern(FR, 34.58, 0.86, Z_C + 1.43, r2, lit=True, r=0.12, h=0.25)
        extra_front.append(FR)
    mats = kit.make_materials()
    add_aovs(bpy.context.scene, mats)
    layers = {k: [] for k in ("back", "front", "over", "fg")}
    for g, builders in g_v.items():
        for b in builders:
            layers[g] += b.flush(mats)
    for b in extra:
        layers["fg"] += b.flush(mats)
    for b in extra_front:
        layers["front"] += b.flush(mats)
    for g, builders in g_r.items():
        for b in builders:
            for ob in b.flush(mats):
                # 路的最左一小段和村子的寨墙重叠：只留寨墙右端以外的部分
                me = ob.data
                n = len(me.polygons)
                cx = np.empty(n * 3, dtype=np.float32)
                me.polygons.foreach_get("center", cx)
                drop = cx.reshape(-1, 3)[:, 0] + ROAD_DX < (39.4 if g == "front" else 41.0)
                if drop.any():
                    import bmesh
                    bm = bmesh.new()
                    bm.from_mesh(me)
                    bm.faces.ensure_lookup_table()
                    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(drop)[0]], context="FACES")
                    bm.to_mesh(me)
                    bm.free()
                ob.location = (ROAD_DX, 0.0, Z_C)
                layers[g].append(ob)
    lights = list(l_v)
    if VARIANT == "stage":
        lights.append(("keeper", 34.56, 0.62, Z_C + 1.02))
    return layers, lights


def light_it(sc, lights):
    vl = sc.view_layers[0]
    for name in ("sky", "rim", "warm"):
        try:
            vl.lightgroups.add(name=name)
        except Exception:
            bpy.ops.scene.view_layer_add_lightgroup(name=name)
    sc.world.lightgroup = "sky"
    stage = VARIANT == "stage"

    def lamp_ok(kind, p):
        if not stage:
            return True
        x, y, z = p
        if kind == "back":
            return 37.0 <= x <= 41.5 and y > 9.0
        if 30.2 <= x <= 33.6:                    # 灯笼铺
            return True
        if 35.6 <= x <= 37.6:                    # 寨门
            return True
        if kind == "keeper":
            return True
        return kind == "dim" and 28.8 <= x <= 29.6 and z < Z_C + 2.0     # 石阶上方那串灯脚下的一小圈

    for L in lights:
        pre = ""
        kind = L[0] if isinstance(L[0], str) else "lamp"
        if kind == "back":
            pre, L = "bk_", L[1]
            k2 = L[0] if isinstance(L[0], str) else "lamp"
            p = L[1:] if isinstance(L[0], str) else L
            if not lamp_ok("back", p):
                continue
            kind = k2
        else:
            p = L[1:] if isinstance(L[0], str) else L
            if not lamp_ok(kind, p):
                continue
        dim = 0.55 if (stage and 35.6 <= p[0] <= 37.6) else 1.0
        if kind == "spill":
            o = S.point(pre + "spill", p, 22 * dim, (1.0, 0.55, 0.22), 0.4)
        elif kind == "dim":
            o = S.point(pre + "dim", p, 4.5, (1.0, 0.6, 0.3), 0.3)
        elif kind == "keeper":
            o = S.point(pre + "keeper", p, 13, (1.0, 0.58, 0.27), 0.12)
        elif kind == "shop":
            o = S.point(pre + "shop", p, 90 * (1.5 if stage else 1.0), (1.0, 0.66, 0.38), 0.3)
        else:
            o = S.point(pre + "lamp", p, 120, (1.0, 0.6, 0.3), 0.15)
        o.lightgroup = "warm"

    bg = sc.world.node_tree.nodes["Background"]
    suns = []
    if stage:
        # 天是一整片亮的雨雾（强度 1 时，镜面映出来的天正好是远景板的雾色），光只从两处来：
        #   sky  雨雾本身：湿石板几乎平视着看，像镜子一样映着天，所以路面亮、立面暗；
        #   rim  画面后上方压过来的一道逆光：只给屋脊、檐口上沿、墙头勾一线湿光。
        # 没有正面补光。暗处的层次留给后期按“雾和距离”去托，不靠把所有面照成一个灰
        bg.inputs["Color"].default_value = (0.262, 0.272, 0.292, 1)
        back_lit_world(sc.world, 1.0, 0.16)
        o = S.sun("wet", (math.radians(-74), 0, math.radians(-22)), 2.9, (0.80, 0.86, 1.0), angle=0.5)
        o.lightgroup = "rim"
    else:
        bg.inputs["Color"].default_value = (0.225, 0.26, 0.335, 1)
        bg.inputs["Strength"].default_value = 1.15
        suns.append(S.sun("wet", (math.radians(-78), 0, math.radians(-18)), 2.0, (0.80, 0.86, 1.0), angle=0.5))
        suns.append(S.sun("key", (math.radians(45), 0, math.radians(-30)), 1.7, (0.80, 0.86, 1.0), angle=0.35))
        suns.append(S.sun("fill", (math.radians(72), 0, math.radians(-35)), 1.4, (0.84, 0.88, 1.0), angle=0.5))
    for o in suns:
        o.lightgroup = "sky"
    if stage:        # 压暗一档的灯（寨门那对、雾里那扇窗）
        m = bpy.data.materials["glow_dim"]
        m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.5
        wet_materials()


def back_lit_world(world, bright, dark):
    """亮的雨雾在画面后方和头顶，镜头这一侧是屋檐和山坡、是暗的：朝镜头的立面自然落进暗里，朝天、朝后的面和地上的水膜是亮的。"""
    nt = world.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])

    def ramp(sock, a, b, lo=0.0, hi=1.0):
        m = nt.nodes.new("ShaderNodeMapRange")
        m.interpolation_type = "SMOOTHSTEP"
        m.inputs["From Min"].default_value, m.inputs["From Max"].default_value = a, b
        m.inputs["To Min"].default_value, m.inputs["To Max"].default_value = lo, hi
        nt.links.new(sock, m.inputs["Value"])
        return m.outputs["Result"]

    mx = nt.nodes.new("ShaderNodeMath")
    mx.operation = "MAXIMUM"
    nt.links.new(ramp(sep.outputs["Y"], -0.30, 0.35), mx.inputs[0])       # 朝画面里：亮
    nt.links.new(ramp(sep.outputs["Z"], 0.55, 0.95), mx.inputs[1])        # 正头顶：亮
    nt.links.new(ramp(mx.outputs[0], 0.0, 1.0, dark, bright), bg.inputs["Strength"])


def wet_materials():
    """突破版才用：把“湿”做成真的湿——底色压暗、表面变滑，亮是映出来的不是照出来的。只在渲染时改，不动构件库。"""
    def tune(name, rough, k_base=1.0, bump=None):
        m = bpy.data.materials.get(name)
        if not m:
            return
        nt = m.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Roughness"].default_value = rough
        for n in nt.nodes:
            if n.bl_idname == "ShaderNodeMix":
                c = n.inputs["A"].default_value
                n.inputs["A"].default_value = (c[0] * k_base, c[1] * k_base, c[2] * k_base, 1)
        if bump:
            scale, strength = bump
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            noi = nt.nodes.new("ShaderNodeTexNoise")
            noi.inputs["Scale"].default_value = scale
            noi.inputs["Detail"].default_value = 3.0
            bmp = nt.nodes.new("ShaderNodeBump")
            bmp.inputs["Strength"].default_value = strength
            bmp.inputs["Distance"].default_value = 0.02
            nt.links.new(geo.outputs["Position"], noi.inputs["Vector"])
            nt.links.new(noi.outputs["Fac"], bmp.inputs["Height"])
            nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])

    tune("path", 0.10, 0.50, bump=(2.4, 0.16))      # 湿石板：暗底 + 起伏的水膜，映天、映灯、映屋脚
    tune("path_v", 0.10, 0.40, bump=(2.4, 0.16))
    tune("deck", 0.22, 0.70, bump=(5.0, 0.10))
    tune("puddle", 0.04)
    tune("tile", 0.22, 0.85)
    tune("stone", 0.32, 0.80)
    tune("wood", 0.42)
    tune("wood_old", 0.46)
    tune("plank", 0.46)


def main():
    out_dir = os.path.abspath(sys.argv[1])
    os.makedirs(out_dir, exist_ok=True)
    want = sys.argv[3:] or ["back", "front", "over", "fg"]
    scale = float(os.environ.get("SCALE", "1"))
    sc = S.reset()
    kit.MATS["glow_dim"] = dict(kit.MATS["glow"])
    layers, lights = build()
    light_it(sc, lights)
    for lst in layers.values():
        for ob in lst:
            if ob.data.materials and ob.data.materials[0].name in ("glow", "glow_dim", "flame"):
                ob.lightgroup = "warm"
    sc.render.film_transparent = True
    vl = sc.view_layers[0]
    vl.use_pass_normal = True
    vl.use_pass_diffuse_color = True
    for g in want:
        for gg, lst in layers.items():
            for o in lst:
                o.hide_render = gg != g
        for o in bpy.data.objects:
            if o.type == "LIGHT" and o.name.startswith("bk_"):
                o.hide_render = g != "back"
        add_camera(sc, g != "back")
        path = os.path.join(out_dir, f"{VARIANT}_{g}.exr")
        S.setup_render(sc, path, W, H, int(os.environ.get("SAMPLES", "64")))
        sc.render.resolution_percentage = int(round(100 * scale))
        sc.cycles.filter_width = 1.5
        sc.render.image_settings.exr_codec = "ZIP"
        bpy.ops.render.render(write_still=True)
        print("[painter]", path, flush=True)
    meta = dict(variant=VARIANT, W=W, H=H, ppm=PPM, x0=X0, feet_row=FEET_ROW, z_street=Z_C, pitch_deg=6.0,
                mat_ids=MAT_IDS, glow_seen=Policy.glow_seen, glow_kept=Policy.glow_kept, scale=scale)
    with open(os.path.join(out_dir, f"{VARIANT}_meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
