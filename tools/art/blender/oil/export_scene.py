"""油画样片 · 活的 3D 版：把残亭场景整个导出成 GLB，给 Godot 实时渲染（不烘图、不让 AI 画）。

和 render_layers.py 是同一个场景（ruomohe/scene.py 的残亭、条石墙、湿石台、针塔 + 这里的近景框），
另外把远山从“一张 2D 远景板”换成真的 3D 峰林（几层纵深，镜头一动就有视差，雾由 shader 按距离算）。

用法：blender-py export_scene.py 输出目录/
出：scene.glb（对象名 = 组_材质，组：mid 中景 / roof 檐顶 / near 近景框 / tower 针塔 / far 远山）
    scene.json（相机、主角和鹤的站位、黑雨线、材质底色表）
"""
import importlib.util
import json
import math
import os
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("oil_render_layers", os.path.join(HERE, "render_layers.py"))
rl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rl)
rs, kit, alley, crane = rl.rs, rl.kit, rl.alley, rl.crane

W, H = 1920, 1080

# 远山：屏幕位置照濡墨鹤场景的远景板（640x360 屏幕坐标：中心列、峰顶行、宽度），纵深分四层。
# 真实尺度：峰高 100–250 米，最近一层在 1.4 公里外，所以镜头平移时它们几乎不动（这是对的）。
PEAKS = [
    # (px, 峰顶行, 宽px, 层)
    (15, 120, 44, 0), (157, 100, 46, 0), (605, 68, 48, 0), (572, 142, 30, 0), (-40, 150, 50, 0), (668, 110, 46, 0),
    (103, 103, 34, 1), (122, 196, 26, 1), (437, 195, 44, 0), (477, 213, 38, 1), (409, 219, 22, 1), (287, 221, 30, 1),
    (218, 216, 28, 1), (540, 172, 26, 1), (560, 120, 30, 1), (40, 226, 30, 1),
    (62, 140, 30, 2), (497, 186, 22, 2), (520, 140, 28, 2),
    (200, 232, 24, 2), (640, 170, 30, 2), (-10, 190, 30, 2),
    (85, 190, 24, 3), (180, 196, 30, 3), (262, 206, 28, 3), (428, 202, 30, 3), (470, 188, 32, 3), (600, 190, 24, 3),
]
# 塔周围留空：针塔是画面里唯一的“针”，山都比它矮、比它宽（塔在第 351 列，塔顶约第 186 行）
LAYER_D = (1400.0, 3000.0, 5200.0, 7400.0)
BASE_ROW = 300                                   # 峰脚沉在石台后沿以下，被谷雾吃掉


def build_far(mats, rng):
    """远山：喀斯特峰丛。每座峰 = 一根主峰 + 一两根贴着它的矮峰；每根都是“直壁 + 几道台阶 + 偏向一边的尖顶”，
    截面不圆（有削平的崖面），所以轮廓一边陡一边缓，不是对称的子弹头。"""
    B = kit.Builder("far")
    seg, rings = 11, 16

    def spire(cx, cy, z0, z1, rad, depth=0):
        hgt = z1 - z0
        a = rng.uniform(0.03, 0.14)                       # 直壁段总共收多少
        t_sh = rng.uniform(0.58, 0.80)                    # 肩膀在多高
        top_r = rng.uniform(0.24, 0.46)                   # 顶不收成针尖，留一个台
        top_pow = rng.uniform(0.8, 1.5)
        ledges = [(rng.uniform(0.3, 0.9), rng.uniform(0.86, 0.96)) for _ in range(rng.choice((0, 1, 1, 2)))]
        lean = rng.choice((-1, 1)) * rng.uniform(0.05, 0.42) * rad     # 峰顶往一边偏
        ang = [rng.uniform(0.70, 1.18) for _ in range(seg)]
        for _ in range(2):                                # 两个削平的崖面
            ang[rng.randrange(seg)] *= 0.78
        twist = rng.uniform(-0.5, 0.5)
        col_tint = [rng.uniform(0.82, 1.18) for _ in range(seg)]       # 崖壁上的竖向水痕

        def prof(t):
            if t < t_sh:
                r = 1.0 - a * t / t_sh
            else:
                r = (1.0 - a) - (1.0 - a - top_r) * ((t - t_sh) / (1.0 - t_sh)) ** top_pow
            for lt, lf in ledges:
                if t > lt:
                    r *= lf
            return r

        def ctr(t):
            return cx + lean * t ** 1.7

        verts, faces, tints = [], [], []
        for i in range(rings + 1):
            t = i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg + twist * t
                r = rad * prof(t) * ang[j] * rng.uniform(0.93, 1.07)
                verts.append(Vector((ctr(t) + r * math.cos(th), cy + r * math.sin(th) * 0.7, z0 + hgt * t + rng.uniform(-0.012, 0.012) * hgt)))
        for i in range(rings):
            for j in range(seg):
                q = i * seg + j
                r_ = i * seg + (j + 1) % seg
                faces.append((q, r_, r_ + seg, q + seg))
                tints.append(col_tint[j] * rng.uniform(0.9, 1.1) * (1.10 - 0.26 * (i / rings)))     # 顶上有树，暗一点
        top = len(verts)
        verts.append(Vector((ctr(1.0) + rng.uniform(-0.7, 0.7) * rad * top_r, cy, z1 + rad * rng.uniform(0.15, 0.45))))
        for j in range(seg):
            faces.append((rings * seg + j, rings * seg + (j + 1) % seg, top))
            tints.append(0.82)
        bk = B._bucket("mountain")
        off = len(bk[0])
        bk[0].extend(verts)
        for f, tt in zip(faces, tints):
            bk[1].append([k + off for k in f])
            bk[2].append(tt)
        # 树：长在台阶、肩膀和峰顶上，个头小（峰高的 1.2–3%），远看是轮廓上一撮一撮的毛边，不是一圈均匀的锯齿
        for _ in range(int(30 + rad * 0.7)):
            t = 1.0 - abs(rng.gauss(0, 0.28))
            if t < 0.35:
                continue
            th = (rng.choice((0.0, math.pi)) + rng.gauss(0, 0.6)) if rng.random() < 0.65 else rng.uniform(0, 2 * math.pi)
            j = int(round((th - twist * t) / (2 * math.pi) * seg)) % seg
            r = rad * prof(t) * ang[j] * 0.95
            px_, py_, pz_ = ctr(t) + r * math.cos(th), cy + r * math.sin(th) * 0.7, z0 + hgt * t
            th_ = rng.uniform(0.008, 0.020) * hgt
            tw_ = th_ * rng.uniform(0.35, 0.7)
            B.cyl("mountain", (px_, py_, pz_ - th_ * 0.3), (px_ + rng.uniform(-0.2, 0.2) * th_, py_, pz_ + th_), tw_, seg=4, r2=tw_ * 0.15,
                  tint=rng.uniform(0.66, 0.9))
        # 贴着主峰的矮峰：连成“峰丛”
        if depth == 0:
            for _ in range(rng.choice((0, 1, 1, 2))):
                sgn = rng.choice((-1, 1))
                spire(cx + sgn * rad * rng.uniform(0.8, 1.3), cy + rng.uniform(-0.5, 0.5) * rad, z0,
                      z0 + hgt * rng.uniform(0.35, 0.72), rad * rng.uniform(0.5, 0.8), depth=1)

    for px, top_row, w_px, layer in PEAKS:
        D = LAYER_D[layer] * rng.uniform(0.92, 1.08)
        x, y, z1 = rs.sp(D, px, top_row)
        _, _, z0 = rs.sp(D, px, BASE_ROW)
        rad = w_px / 640 * 18.8 * D / rs.CAM_DIST / 2
        spire(x, y, z0 - (z1 - z0) * 0.25, z1, rad)
    return B


def shade_far(objs):
    """远山的明暗：朝天的面亮、竖直的崖壁暗一档，再带一点左右差别（光从右后上方的亮雾来），山才有体积。"""
    for ob in objs:
        if "sky" not in ob.data.uv_layers:
            ob.data.uv_layers.new(name="sky")
        uv = ob.data.uv_layers["sky"].data
        for p in ob.data.polygons:
            n = (ob.matrix_world.to_3x3() @ p.normal).normalized()
            u = 0.44 + 0.46 * max(n.z, 0.0) + 0.14 * n.x
            for li in p.loop_indices:
                uv[li].uv = (u, 0.0)


def bake_sky(occluders, targets, n=20, seed=3, default=None):
    """每个面能照到多少天光（顶上开阔的亮、檐下和石缝里的暗），存进 UV 的 u 里给 shader 当光照用。
    这是场景自己算出来的明暗层次，不用逐个场景手调。天不是均匀的：往里（亮雾那边）更亮。"""
    for ob in targets:
        if "sky" not in ob.data.uv_layers:
            ob.data.uv_layers.new(name="sky")
    if default is not None:
        for ob in targets:
            for d in ob.data.uv_layers["sky"].data:
                d.uv = (default, 0.0)
        return
    verts, polys = [], []
    for ob in occluders:
        off = len(verts)
        verts.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        polys.extend([off + i for i in p.vertices] for p in ob.data.polygons)
    bvh = BVHTree.FromPolygons(verts, polys)
    rng = random.Random(seed)
    dirs = []
    for k in range(n):
        u = (k + rng.random()) / n
        r, th = math.sqrt(u), 2 * math.pi * rng.random()
        dirs.append((r * math.cos(th), r * math.sin(th), math.sqrt(1 - u)))
    up = Vector((0, 0, 1))
    for ob in targets:
        uv = ob.data.uv_layers["sky"].data
        for p in ob.data.polygons:
            nrm = p.normal.normalized()
            c = p.center + nrm * 0.03
            t = nrm.cross(up)
            t = Vector((1, 0, 0)) if t.length < 1e-3 else t.normalized()
            b = nrm.cross(t)
            acc = 0.0
            for dx, dy, dz in dirs:
                d = t * dx + b * dy + nrm * dz
                if d.z <= 0.02:
                    continue
                if bvh.ray_cast(c, d, 60.0)[0] is None:
                    acc += 1.0 + 0.9 * max(d.y, 0.0)
            irr = acc / n
            for li in p.loop_indices:
                uv[li].uv = (irr, 0.0)


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    sc = alley.reset()
    mats = kit.make_materials()
    groups = {}
    for name, fn, seed in (("mid", rs.build_mid, 7), ("roof", rs.build_roof, 21), ("tower", rs.build_tower, 3)):
        groups[name] = fn(mats, random.Random(seed)).flush(mats)
    groups["far"] = build_far(mats, random.Random(11)).flush(mats)
    cr, arm, puddle = crane.build()
    for o in (arm, puddle):
        o.location = (rs.CRANE_X, rs.PLAY_Y, 0)
    puddle.name = "mid_puddle"

    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.lens = 36 * rs.CAM_DIST / 18.8
    cam_d.clip_end = 20000
    cam.location = (0.0, -rs.CAM_DIST, rs.CAM_Z)
    cam.rotation_euler = (math.radians(90) - rs.CAM_PITCH, 0, 0)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    bpy.context.view_layer.update()

    def scr(p):
        v = world_to_camera_view(sc, cam, Vector(p))
        return [round(v.x * W, 2), round((1 - v.y) * H, 2)]

    o = scr((0, rl.NEAR_Y, 0)); ax = scr((1, rl.NEAR_Y, 0)); az = scr((0, rl.NEAR_Y, 1))
    kx, kz = ax[0] - o[0], az[1] - o[1]
    groups["near"] = rl.build_near(mats, random.Random(5), lambda px, py: ((px - o[0]) / kx, (py - o[1]) / kz)).flush(mats)

    import time
    t0 = time.time()
    bake_sky(groups["mid"] + groups["roof"], groups["mid"] + groups["roof"])
    bake_sky(groups["near"], groups["near"])
    shade_far(groups["far"])
    bake_sky([], groups["tower"] + [puddle], default=1.0)
    print("sky bake %.1fs" % (time.time() - t0), flush=True)

    # 对象名统一成 组_材质；塔上的线太细（实时渲染会闪），不导
    keep = []
    for g, objs in groups.items():
        for ob in objs:
            mat = ob.data.materials[0].name
            if "thread" in mat:
                continue
            ob.name = f"{g}_{mat}"
            ob.data.color_attributes.active_color = ob.data.color_attributes["tint"]
            ob.data.color_attributes.render_color_index = 0
            keep.append(ob)
    keep.append(puddle)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in keep:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, "scene.glb"), export_format="GLB", use_selection=True,
                              export_apply=True, export_yup=True, export_vertex_color="ACTIVE",
                              export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True,
                              export_materials="EXPORT", export_texcoords=True, export_cameras=False, export_lights=False, export_animations=False)

    PPMc = crane.PX_PER_M_CONCEPT
    json.dump({
        # Blender 坐标（x 右、y 纵深往里、z 上）；Godot 里 = (x, z, -y)
        "cam": {"dist": rs.CAM_DIST, "z": rs.CAM_Z, "pitch_deg": math.degrees(rs.CAM_PITCH), "view_w_game": 18.8,
                "view_w_duel": 1536 / PPMc, "duel_ground_row": rl.DUEL_GROUND_ROW},
        "play_y": rs.PLAY_Y, "hero_x": rs.HERO_X, "crane_x": rs.CRANE_X, "crane_h": crane.HEIGHT_M,
        "rain_line": {"x": (825 - 768) / PPMc, "top_z": rs.ZT - 0.5, "bead_z": 3.08, "end_z": 2.66},
        "floor_front_y": -2.6, "floor_back_y": 1.7,
        "mats": {k: {"base": list(v.get("base", (0, 0, 0))), "emit": list(v["emit"]) if "emit" in v else None,
                     "strength": v.get("strength", 0.0)} for k, v in kit.MATS.items()},
        "layer_d": list(LAYER_D),
        "tris": {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in keep},
    }, open(os.path.join(out, "scene.json"), "w"), indent=1)
    print("exported", len(keep), "objects", sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in keep), "tris")


if __name__ == "__main__":
    main()
