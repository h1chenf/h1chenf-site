"""洇影通用：把模型和动作打成新工程（taper/）直接吃的一份，每 1/60 秒一格。做法和濡墨鹤的 ruomohe/engine_pack.py 一样：骨头拆成平级的，存骨头不存图。

    ../../bin/blender-py engine_pack.py qingdan [输出目录，默认 taper/foes/<名字>/data/]

动作还是怪自己脚本里那张表，补帧、弹簧还是 foekit 那一套，只是把一秒 12 张换成一秒 60 格。出三个文件：
  <名字>.glb     模型，两种料：ink 身子，paper 灯笼纸。点颜色：红 = 这块墨多浅，绿 = 多湿；蓝：灯笼纸上 = 哪一头的（0 前 1 后），墨上 = 是不是灯笼的骨架（1 是，边就不洇开）
  poses.bin.gz   每格一行 float32：[关键点 x y…][挨打的框 x0 y0 x1 y1…][每根骨头 x y 角 长]
                   x y = 骨头头端在哪；角 = 比站着时多转多少弧度（画面逆时针为正）；长 = 沿骨头拉长几倍（whole 里的骨头是整个放大）
  <名字>.json    每段从第几行起、几格、循环不循环、放完挪几米、第几格起什么效果、出手的框一格一个
坐标：米，x 往右、y 往上，原点是它脚下，它朝左。往里往外（z）骨头从来不动，所以没存。
"""
import gzip
import importlib
import json
import math
import os
import random
import sys

import bpy
import bmesh  # noqa: E402  要排在 bpy 后面，不然找不到
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import foekit as K  # noqa: E402
from pack_foe import box_of  # noqa: E402

FPS = 60
SEED = 20261217                                # 和烘旧图集时一个数，形状才一样
SHADE = {"ink": (0.35, 0.25), "ink_edge": (0.70, 0.10), "ink_wet": (0.25, 1.0), "flow": (0.20, 1.0)}       # 多浅、多湿
STEP_POS, STEP_ANG, STEP_LEN = 4096, 8192, 4096    # 存到这么细：再细只会让文件变大


def wrap(d):
    return (d + 180.0) % 360.0 - 180.0


def screen(v):
    return math.degrees(math.atan2(v.z, v.x))


def frames(mod, P, allb, name):
    """一段动作，一格一格摆好骨架往外交。循环的先空跑一圈让弹簧稳下来；走路的弹簧要感受到往前走的速度。"""
    clip = mod.CLIPS[name]
    sp = K.Springs(allb, mod.springs_for(name, allb))
    loop, move = clip.get("loop", False), clip.get("move", 0.0)
    n = round(clip["len"] * FPS) if loop else int(math.floor(clip["len"] * FPS + 1e-6)) + 1
    pre = n if loop else FPS // 2
    for s in range(pre + n):
        t = (s % n) / FPS if loop else max(0.0, (s - pre) / FPS)
        ang, root, rot, sc = K.sample_clip(clip, t)
        ang = sp.step(ang, (root[0] + (-move * s / n if loop else 0.0), root[1]), rot, 1.0 / FPS, settle=(s == 0))
        if s >= pre:
            P.apply(ang, root, rot, sc)
            bpy.context.view_layer.update()
            yield s - pre


def flat_model(ob, arm, used, path):
    """骨头拆成平级的再导出：每根骨头站着时在哪、朝哪都不变，只是谁也不带着谁。只留真的带着肉的那些。"""
    ad = bpy.data.armatures.new("rig")
    flat = bpy.data.objects.new("rig", ad)
    bpy.context.scene.collection.objects.link(flat)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = flat
    bpy.ops.object.mode_set(mode="EDIT")
    for n in used:
        b = arm.data.bones[n]
        eb = ad.edit_bones.new(n)
        eb.head, eb.tail = b.head_local, b.tail_local
        eb.matrix = b.matrix_local
    bpy.ops.object.mode_set(mode="OBJECT")
    me = ob.data.copy()
    names = [m.name.split("_", 1)[1] for m in me.materials]
    me.materials.clear()                                         # 清掉的时候会把每个面用哪样料也归零，所以先清，下面再按旧的编号重新分
    for n in ("ink", "paper"):
        me.materials.append(bpy.data.materials.new(n))
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)           # 攒网格的时候有的面朝里，统一朝外：外头那圈洇开的边要照着它往外鼓
    lay, skin_w = bm.loops.layers.float_color.new("shade"), bm.verts.layers.deform.verify()
    cage = {g.index for g in ob.vertex_groups if g.name.startswith("lant_")}
    for f in bm.faces:
        k = names[f.material_index]
        ribs = all(any(i in cage and w > 0.5 for i, w in v[skin_w].items()) for v in f.verts)
        c = (*SHADE[k], float(ribs), 1.0) if k in SHADE else (1.0, 0.0, float(f.calc_center_median().x > 0.0), 1.0)
        for lo in f.loops:
            lo[lay] = c
        f.material_index = 0 if k in SHADE else 1
        f.smooth = True
    bm.to_mesh(me)
    bm.free()
    me.color_attributes.active_color = me.color_attributes["shade"]
    skin = bpy.data.objects.new("body", me)
    bpy.context.scene.collection.objects.link(skin)
    for g in [g for g in skin.vertex_groups if g.name not in used]:
        skin.vertex_groups.remove(g)
    skin.parent = flat
    skin.modifiers.new("rig", "ARMATURE").object = flat
    flat.select_set(True)
    skin.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_yup=True, export_animations=False, export_texcoords=False, export_materials="PLACEHOLDER",
                              export_vertex_color="ACTIVE", export_all_influences=False, export_def_bones=False)
    print("面", len(me.polygons), "点", len(me.vertices), "骨头", len(used))


def main():
    name = sys.argv[1]
    mod = importlib.import_module(name)
    out = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "../../../../taper/foes", name, "data"))
    os.makedirs(out, exist_ok=True)
    K.new_scene()
    M = mod.build_mesh(random.Random(SEED))
    ob, arm, allb = K.build(M, mod.BONES, mod.NAME, stretch=mod.STRETCH)
    P = K.Poser(arm, allb, mod.STRETCH)
    with_meat = {n for w in M.w for n in w}
    used = [b.name for b in arm.data.bones if b.name in with_meat]
    flat_model(ob, arm, used, os.path.join(out, name + ".glb"))
    ob.hide_viewport = True                    # 摆骨头时别顺带算网格，快得多
    rest = {n: screen(arm.data.bones[n].matrix_local.col[1].to_3d()) for n in used}
    keep, hurt = mod.SPEC["kp_keep"], mod.SPEC["hurt"]
    rows, table = [], {}
    for clip, src in mod.CLIPS.items():
        start, kps = len(rows), []
        for _ in frames(mod, P, allb, clip):
            kp = K.keypoints(arm, mod.KP)
            kps.append(kp)
            r = [v for k in keep for v in kp[k]] + [v for h in hurt.values() for v in box_of(h, kp)]
            for n in used:
                m = arm.pose.bones[n].matrix
                y = m.col[1].to_3d()
                r += [round(m.translation.x * STEP_POS) / STEP_POS, round(m.translation.z * STEP_POS) / STEP_POS,
                      round(math.radians(wrap(screen(y) - rest[n])) * STEP_ANG) / STEP_ANG, round(y.length * STEP_LEN) / STEP_LEN]
            rows.append(r)
        hits = []
        for h in src.get("hits", []):
            a, b = math.ceil(h["t0"] * FPS - 1e-6), min(int(h["t1"] * FPS + 1e-6), len(kps) - 1)
            hits.append({"id": h["id"], "t": a, "n": b - a + 1, "dmg": h["dmg"], "heavy": h["heavy"], "rects": [box_of(h["box"], kps[i]) for i in range(a, b + 1)]})
        table[clip] = {"start": start, "n": len(kps), "loop": bool(src.get("loop", False)), "move": src.get("move", 0.0),
                       "events": [[round(t * FPS), e] for t, e in src.get("events", ())], "hits": hits}
        print("%-10s %3d 格" % (clip, len(kps)), flush=True)
    d = np.asarray(rows, "<f4")
    with open(os.path.join(out, "poses.bin.gz"), "wb") as f:
        f.write(gzip.compress(d.tobytes(), 9, mtime=0))
    json.dump({"fps": FPS, "row": d.shape[1], "kp": keep, "parts": list(hurt), "bones": used, "whole": [n for n in mod.UNIFORM if n in used], "clips": table},
              open(os.path.join(out, name + ".json"), "w"), ensure_ascii=False, separators=(",", ":"))
    print("共 %d 格，一格 %d 个数" % d.shape, {f: os.path.getsize(os.path.join(out, f)) for f in sorted(os.listdir(out))})


if __name__ == "__main__":
    main()
