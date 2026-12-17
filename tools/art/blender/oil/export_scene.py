"""油画样片 · 活的 3D 版：把残亭场景整个导出成 GLB，给 Godot 实时渲染（不烘图、不让 AI 画）。

场景在 stage.py 里（返工版：亭子是唯一的框、垒石、高度场远山），针塔沿用 ruomohe/scene.py 的。
这里只管：建场景 → 给每个顶点 / 面烘“能照到多少天光” → 导出。

用法：blender-py export_scene.py 输出目录/ [--ext] [--pile 石堆.glb [--pile-rot 度] [--pile-depth 倍]]
  --ext   残亭左右各接一屏（stage_ext.py：地面、残墙、土地龛、前景枯树），镜头可以在三屏里卷动
  --pile  验证 2 的石堆模型（Tripo 出的 GLB），按 stage_ext.PILE_X 摆在右屏的台沿后面，进 mid 组
出：scene.glb（对象名 = 组_材质，组：mid 石台和石堆 / roof 亭子 / tower 针塔 / far 远山 / fg 前景剪影）
    scene.json（相机、主角和鹤的站位、黑雨线、材质底色表）
"""
import importlib.util
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rl = _load("oil_render_layers", os.path.join(HERE, "render_layers.py"))
stage = _load("oil_stage", os.path.join(HERE, "stage.py"))
stage_ext = _load("oil_stage_ext", os.path.join(HERE, "stage_ext.py"))
rs, kit, alley, crane = rl.rs, rl.kit, rl.alley, rl.crane

# 这一版新加的材质底色（线性）。木头偏暖褐、石头中性灰、苔是偏黄的橄榄绿（照参考图 B1 取）
EXTRA_MATS = {
    "deck": (0.020, 0.018, 0.016),       # 屋面底板
    "rafter": (0.040, 0.034, 0.028),     # 椽、檩、枋
    "post": (0.062, 0.047, 0.035),       # 柱
    "rock": (0.050, 0.050, 0.048),
    "rock_dark": (0.022, 0.023, 0.024),  # 台沿和挡墙（压暗）
    "flag": (0.040, 0.043, 0.046),       # 石台的石板
    "moss_y": (0.105, 0.095, 0.030),
    "grass": (0.120, 0.110, 0.045),
    "canopy": (0.030, 0.036, 0.034),     # 远山上的树
    "ink": (0.045, 0.045, 0.050),        # 前景剪影（枯树）：不是平涂纯黑，shader 里还有笔触和一点天光
    "pile": (0.050, 0.050, 0.048),       # 验证 2 的石堆模型（Tripo）
}


def bake_sky(occluders, targets, n=20, seed=3):
    """每个顶点（平滑网格）或每个面（平直网格）能照到多少天光：顶上开阔的亮、檐下和石缝里的暗，
    存进 UV 的 u 里给 shader 当光照用。这是场景自己算出来的明暗层次，不用逐个场景手调。
    天不是均匀的：往里（亮雾那边）更亮。"""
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

    def irradiance(c, nrm):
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
        return acc / n

    for ob in targets:
        me = ob.data
        if "sky" not in me.uv_layers:
            me.uv_layers.new(name="sky")
        uv = me.uv_layers["sky"].data
        if len(me.polygons) and me.polygons[0].use_smooth:
            irr = [irradiance(v.co + v.normal * 0.03, v.normal.normalized()) for v in me.vertices]
            for lp in me.loops:
                uv[lp.index].uv = (irr[lp.vertex_index], 0.0)
        else:
            for p in me.polygons:
                nrm = p.normal.normalized()
                e = irradiance(p.center + nrm * 0.03, nrm)
                for li in p.loop_indices:
                    uv[li].uv = (e, 0.0)


def set_sky(objs, value):
    for ob in objs:
        if "sky" not in ob.data.uv_layers:
            ob.data.uv_layers.new(name="sky")
        for d in ob.data.uv_layers["sky"].data:
            d.uv = (value, 0.0)


def load_pile(path, x0, x1, rng, rot_z=0.0, depth_k=1.0):
    """Tripo 出的石堆：绕竖轴转 rot_z 度（让长边朝镜头）、纵深压到 depth_k 倍、缩到 x0..x1 宽，放在台沿后面；
    顶点色给一层轻微的每面明暗（和垒石一样）"""
    from mathutils import Matrix
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    for o in bpy.data.objects:
        if o not in before and o.type != "MESH":
            bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    for o in objs:
        o.matrix_world = Matrix.Diagonal((1.0, depth_k, 1.0, 1.0)) @ Matrix.Rotation(math.radians(rot_z), 4, "Z") @ o.matrix_world
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    k = (x1 - x0) / max(hi.x - lo.x, 1e-6)
    import bmesh
    bm = bmesh.new()
    for o in objs:
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(o.matrix_world)
        me_t = bpy.data.meshes.new("t")
        tmp.to_mesh(me_t)
        bm.from_mesh(me_t)
        bpy.data.meshes.remove(me_t)
        tmp.free()
        bpy.data.objects.remove(o)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    for v in bm.verts:
        v.co = Vector(((v.co.x - cx) * k + (x0 + x1) / 2, (v.co.y - cy) * k + stage_ext.PILE_Y, (v.co.z - lo.z) * k - 0.04))
    me = bpy.data.meshes.new("mid_pile")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = False
    attr = me.color_attributes.new("tint", "FLOAT_COLOR", "CORNER")
    for p in me.polygons:
        t = rng.uniform(0.8, 1.2)
        for li in p.loop_indices:
            attr.data[li].color = (t, t, t, 1.0)
    me.materials.clear()
    me.materials.append(bpy.data.materials.get("pile") or bpy.data.materials.new("pile"))
    ob = bpy.data.objects.new("mid_pile", me)
    bpy.context.scene.collection.objects.link(ob)
    print("pile: %d tris, %.2f x %.2f x %.2f m" % (sum(len(p.vertices) - 2 for p in me.polygons), (hi.x - lo.x) * k, (hi.y - lo.y) * k, (hi.z - lo.z) * k))
    return ob


def main():
    args = sys.argv[1:]
    out = os.path.abspath(args[0])
    ext = "--ext" in args
    pile = args[args.index("--pile") + 1] if "--pile" in args else None
    pile_rot = float(args[args.index("--pile-rot") + 1]) if "--pile-rot" in args else 0.0
    pile_k = float(args[args.index("--pile-depth") + 1]) if "--pile-depth" in args else 1.0
    os.makedirs(out, exist_ok=True)
    sc = alley.reset()
    for k, v in EXTRA_MATS.items():
        kit.MATS[k] = dict(base=v, rough=0.6)
    mats = kit.make_materials()
    t0 = time.time()
    groups = {}
    Bm, Sm = kit.Builder("mid"), stage.SB("mid")
    stage.build_ground(Bm, Sm, random.Random(7))
    stage.build_stones(Bm, Sm, random.Random(19))
    if ext:
        stage_ext.build_ext_ground(Bm, Sm, random.Random(71))
        stage_ext.build_ext_stones(Bm, Sm, random.Random(73))
    groups["mid"] = Bm.flush(mats) + Sm.flush()
    if pile:
        groups["mid"].append(load_pile(pile, stage_ext.PILE_X[0], stage_ext.PILE_X[1], random.Random(5), pile_rot, pile_k))
    if ext:
        Bf = kit.Builder("fg")
        stage_ext.build_fg_tree(Bf, random.Random(5))
        groups["fg"] = Bf.flush(mats)
    Br, Sr = kit.Builder("roof"), stage.SB("roof")
    stage.build_pavilion(Br, Sr, random.Random(21))
    groups["roof"] = Br.flush(mats) + Sr.flush()
    groups["tower"] = rs.build_tower(mats, random.Random(3)).flush(mats)
    Sf = stage.SB("far")
    stage.build_far(Sf, random.Random(11), rs.sp)
    groups["far"] = Sf.flush()
    cr, arm, puddle = crane.build()
    for o in (arm, puddle):
        o.location = (rs.CRANE_X, rs.PLAY_Y, 0)
    puddle.name = "mid_puddle"
    bpy.context.view_layer.update()
    print("build %.1fs" % (time.time() - t0), flush=True)

    t0 = time.time()
    near = groups["mid"] + groups["roof"]
    bake_sky(near, near)
    stage.shade_by_normal(groups["far"])
    set_sky(groups["tower"] + [puddle], 1.0)
    if "fg" in groups:
        set_sky(groups["fg"], 0.35)
    print("sky bake %.1fs" % (time.time() - t0), flush=True)

    # 塔上的线太细（实时渲染会闪），不导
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
        "rain_line": {"x": (825 - 768) / PPMc, "top_z": 3.85, "bead_z": 3.08, "end_z": 2.66},
        "floor_front_y": stage.FLOOR_FRONT, "floor_back_y": stage.FLOOR_BACK,
        "film_x": [stage.bx(258) + 0.1, stage.bx(1262) - 0.1],
        "mats": {k: {"base": list(v.get("base", (0, 0, 0)))} for k, v in kit.MATS.items()},
        "layer_d": list(stage.LAYER_D),
        "ext": ext, "x_range": [-28.2, 28.2] if ext else [-9.4, 9.4], "film_x_ext": [-31.0, 31.0] if ext else None,
        "tris": {ob.name: sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in keep},
    }, open(os.path.join(out, "scene.json"), "w"), indent=1)
    print("exported", len(keep), "objects", sum(sum(len(p.vertices) - 2 for p in ob.data.polygons) for ob in keep), "tris")


if __name__ == "__main__":
    main()
