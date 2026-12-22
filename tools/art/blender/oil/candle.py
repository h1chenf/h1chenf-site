"""《烛城》油画房间 · 残烛（12-17）：几支粗矮的白蜡残烛，放在偏黑的墙脚，给主角背后一点暖光。

    blender-py candle.py 输出目录/ [组名 ...]      # 不写组名 = 全出

每组出 <组名>.png（RGBA，蜡烛本体，火苗不在图里：火苗在 Godot 里实时画，会微微晃）和 candles.json：
  px_per_m  图上每米多少像素（= 推近镜头密度的 2 倍，游戏里缩着用）
  base      这组蜡烛的落地点（组原点）在图上的像素
  flames    每支点着的蜡烛：烛芯尖在图上的像素、相对组原点的米数（x 右、y 往里、z 上）

做法：真建模（蜡身不规则、顶上化出一个小窝、蜡泪、底下一摊烛油），Cycles 渲染，蜡用次表面散射，
唯一的光是烛芯上方那一点暖光（外加一点场景里的冷灰环境光），所以蜡顶透亮、往下很快暗下去。
镜头和游戏一样：正对、俯 6 度，正交（游戏镜头离 60 米，等于正交）。
规范：docs/08 §2.2 极亮值只给火和灯；蜡身颜色取色板 wax_husk；不画“烧尽自毁”的夸张化蜡（NEVER 曲解世界观材质）。
"""
import json
import math
import os
import random
import sys

import bpy  # noqa: I001  先 bpy，bmesh 才找得到
import bmesh
from mathutils import Vector

PX_PER_M = 288 / 1.75 * 1.25 * 2      # B1 密度 164.57 → 推近镜头 205.7 → 2 倍
SS = 4                                 # 渲染超采样倍数
FRAME_M = (0.56, 0.40)                 # 画幅（米）
CENTER_Z = 0.12                        # 画幅中心离地
PITCH = math.radians(6.0)
WAX = (0.78, 0.76, 0.71)               # 色板 wax_husk
FLAME_RGB = (1.0, 0.56, 0.22)          # 烛火照到蜡上的颜色（约 1900K）

# 每组：[(x, y, 半径, 高, 点着?)]，x 右、y 往里（米）
GROUPS = {
    "floor3": [(0.0, 0.0, 0.028, 0.120, True), (-0.078, 0.025, 0.024, 0.070, True), (0.072, -0.018, 0.022, 0.042, False)],
    "floor2": [(0.0, 0.0, 0.027, 0.100, True), (0.070, 0.022, 0.023, 0.052, False)],
    "niche2": [(0.0, 0.0, 0.025, 0.085, True), (-0.062, 0.020, 0.022, 0.048, False)],
}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(os.environ.get("SAMPLES", "96"))
    sc.cycles.use_denoising = False
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.resolution_x = int(round(FRAME_M[0] * PX_PER_M * SS))
    sc.render.resolution_y = int(round(FRAME_M[1] * PX_PER_M * SS))
    sc.render.resolution_percentage = 100
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.30, 0.34, 0.40, 1.0)      # 雨雾的冷灰
    bg.inputs[1].default_value = float(os.environ.get("AMBIENT", "0.035"))
    sc.world = world
    return sc


def wax_material(name, color, sss=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = 0.5
    for key, val in (("Subsurface Weight", sss), ("Subsurface Radius", (1.0, 0.55, 0.28)), ("Subsurface Scale", 0.018)):
        if key in b.inputs:
            b.inputs[key].default_value = val
    return m


def stub_mesh(bm, x, y, r, h, rng, seg=28, rings=7):
    """一支残烛：不规则的蜡身，顶上化出一个小窝，边沿高低不齐"""
    lump = [1.0 + rng.uniform(-0.07, 0.07) for _ in range(seg)]
    rim = [rng.uniform(-0.006, 0.005) for _ in range(seg)]
    for k in range(seg):               # 邻近的边沿高度别跳
        rim[k] = (rim[k - 1] + rim[k] + rim[(k + 1) % seg]) / 3.0
    loops = []
    for j in range(rings + 1):
        t = j / rings
        z = h * t
        flare = 1.0 + 0.16 * (1.0 - t) ** 3        # 底下被烛油糊住，略粗
        loop = []
        for k in range(seg):
            a = math.tau * k / seg
            rr = r * lump[k] * flare * (1.0 + 0.03 * math.sin(3 * a + 7 * t + rng.random() * 0.2))
            zz = z + (rim[k] if j == rings else 0.0)
            loop.append(bm.verts.new((x + rr * math.cos(a), y + rr * math.sin(a), zz)))
        loops.append(loop)
    for j in range(rings):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((loops[j][k], loops[j][k2], loops[j + 1][k2], loops[j + 1][k]))
    # 顶：往里一圈矮下去（化出来的小窝）
    inner = [bm.verts.new((x + r * 0.55 * math.cos(math.tau * k / seg), y + r * 0.55 * math.sin(math.tau * k / seg),
                           h - 0.007)) for k in range(seg)]
    top = loops[-1]
    for k in range(seg):
        k2 = (k + 1) % seg
        bm.faces.new((top[k], top[k2], inner[k2], inner[k]))
    c = bm.verts.new((x, y, h - 0.009))
    for k in range(seg):
        bm.faces.new((inner[k], inner[(k + 1) % seg], c))
    b = bm.verts.new((x, y, 0.0))
    for k in range(seg):
        bm.faces.new((loops[0][(k + 1) % seg], loops[0][k], b))


def blob(bm, center, scale, rng, seg=10):
    """一团蜡（蜡泪、烛油）：压扁或拉长的球"""
    ret = bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=1.0)
    for v in ret["verts"]:
        v.co = Vector((center[0] + v.co.x * scale[0], center[1] + v.co.y * scale[1], center[2] + v.co.z * scale[2]))


def build_group(name, stubs, seed):
    rng = random.Random(seed)
    bm = bmesh.new()
    flames = []
    wick_bm = bmesh.new()
    for (x, y, r, h, lit) in stubs:
        stub_mesh(bm, x, y, r, h, rng)
        # 蜡泪：朝镜头这半边多挂几道
        for _ in range(rng.randint(2, 4)):
            a = -math.pi / 2 + rng.uniform(-1.3, 1.3)
            ln = rng.uniform(0.25, 0.7) * h
            cx, cy = x + r * 0.97 * math.cos(a), y + r * 0.97 * math.sin(a)
            blob(bm, (cx, cy, h - ln * 0.5 - 0.004), (r * 0.20, r * 0.20, ln * 0.5), rng)
            blob(bm, (cx, cy, h - ln - 0.002), (r * 0.26, r * 0.26, r * 0.30), rng)
        # 底下一摊烛油
        for _ in range(5):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(0.6, 1.25) * r
            blob(bm, (x + d * math.cos(a), y + d * math.sin(a), 0.0), (r * rng.uniform(0.7, 1.1), r * rng.uniform(0.6, 0.9), 0.006), rng)
        # 烛芯
        wh = 0.011 if lit else 0.006
        ret = bmesh.ops.create_cone(wick_bm, cap_ends=True, segments=6, radius1=0.0016, radius2=0.0012, depth=wh)
        for v in ret["verts"]:
            v.co = Vector((x + v.co.x + (0.0 if lit else 0.002), y + v.co.y, h - 0.008 + wh / 2 + v.co.z))
        if lit:
            flames.append((x, y, h - 0.008 + wh))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = sub.render_levels = 2
    ob.data.materials.append(wax_material("wax", WAX))
    wm = bpy.data.meshes.new(name + "_wick")
    wick_bm.to_mesh(wm)
    wick_bm.free()
    wo = bpy.data.objects.new(name + "_wick", wm)
    bpy.context.collection.objects.link(wo)
    wo.data.materials.append(wax_material("wick", (0.02, 0.018, 0.015), sss=0.0))
    return flames


def add_lights(flames):
    for i, (x, y, z) in enumerate(flames):
        ld = bpy.data.lights.new("flame%d" % i, "POINT")
        ld.color = FLAME_RGB
        ld.energy = float(os.environ.get("FLAME_W", "0.035"))
        ld.shadow_soft_size = 0.006
        lo = bpy.data.objects.new("flame%d" % i, ld)
        lo.location = (x, y, z + 0.016)                # 火苗中心在烛芯尖上面 1.6 厘米
        bpy.context.collection.objects.link(lo)


def add_camera(sc):
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = FRAME_M[0]                        # 管长边
    co = bpy.data.objects.new("cam", cd)
    f = Vector((0.0, math.cos(PITCH), -math.sin(PITCH)))            # 看过去的方向：往里、略俯
    co.location = Vector((0.0, 0.0, CENTER_Z)) - f * 3.0
    co.rotation_euler = (math.pi / 2 - PITCH, 0.0, 0.0)
    bpy.context.collection.objects.link(co)
    sc.camera = co


def to_px(p, w, h):
    """世界坐标（米）→ 最终图上的像素（和相机同一套正交投影）"""
    up = Vector((0.0, math.sin(PITCH), math.cos(PITCH)))
    d = Vector(p) - Vector((0.0, 0.0, CENTER_Z))
    return [w / 2 + d.x * PX_PER_M, h / 2 - d.dot(up) * PX_PER_M]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    out = args[0]
    names = args[1:] or list(GROUPS)
    os.makedirs(out, exist_ok=True)
    from PIL import Image
    meta_path = os.path.join(out, "candles.json")
    meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}
    for n, name in enumerate(names):
        sc = reset()
        flames = build_group(name, GROUPS[name], seed=20261217 + list(GROUPS).index(name))
        add_lights(flames)
        add_camera(sc)
        raw = os.path.join(out, "_raw_%s.png" % name)
        sc.render.filepath = raw
        bpy.ops.render.render(write_still=True)
        im = Image.open(raw).convert("RGBA")
        w, h = im.size[0] // SS, im.size[1] // SS
        # 先乘透明度再缩，免得边上带进黑边
        import numpy as np
        a = np.asarray(im).astype(np.float32) / 255.0
        a[..., :3] *= a[..., 3:4]
        a = a[: h * SS, : w * SS].reshape(h, SS, w, SS, 4).mean((1, 3))
        a[..., :3] /= np.maximum(a[..., 3:4], 1e-4)
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(out, name + ".png"))
        os.remove(raw)
        meta[name] = {
            "px_per_m": PX_PER_M,
            "size": [w, h],
            "base": [round(v, 2) for v in to_px((0, 0, 0), w, h)],
            "flames": [{"px": [round(v, 2) for v in to_px((x, y, z), w, h)], "m": [round(x, 4), round(y, 4), round(z, 4)]}
                       for (x, y, z) in flames],
        }
        print("[candle]", name, (w, h), "flames", len(flames))
    json.dump(meta, open(meta_path, "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
