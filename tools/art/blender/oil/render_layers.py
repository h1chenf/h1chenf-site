"""《烛城》油画样片 · 残亭一屏按 1920×1080 原生重渲（不缩像素）

复用 ruomohe/scene.py 的场景（残亭、苔石墙、湿石台、针塔、濡墨鹤），镜头不变（活动层 18.8 m 宽），
只把分辨率从 640×360 提到 1920×1080（102 px/米，主角 180px），抗锯齿打开。
出的图给 Qwen Image 2.1 当结构底图，透明通道当分层遮罩。

用法：blender-py render_layers.py 输出目录/ [pass ...]   # pass: mid fg tower crane；不写 = 全出
环境变量：SAMPLES（默认 24，开降噪）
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

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("ruo_scene", os.path.join(HERE, "..", "ruomohe", "scene.py"))
rs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rs)
kit, alley, crane = rs.kit, rs.alley, rs.crane

W, H = 1920, 1080


def main():
    out = os.path.abspath(sys.argv[1])
    passes = sys.argv[2:] or ["mid", "fg", "tower", "crane"]
    os.makedirs(out, exist_ok=True)
    sc = alley.reset()
    sc.render.film_transparent = True
    mats = kit.make_materials()
    mats["moss"].node_tree.nodes["Mix"].inputs["A"].default_value = (0.026, 0.078, 0.020, 1)
    mats["stone"].node_tree.nodes["Mix"].inputs["A"].default_value = (0.052, 0.057, 0.064, 1)
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85
    groups = {}
    for name, fn, seed in (("mid", rs.build_mid, 7), ("fg", rs.build_roof, 21), ("tower", rs.build_tower, 3)):
        groups[name] = fn(mats, random.Random(seed)).flush(mats)
    cr, arm, puddle = crane.build()
    for o in (arm, puddle):
        o.location = (rs.CRANE_X, rs.PLAY_Y, 0)
    groups["crane"] = [cr]
    groups["mid"].append(puddle)

    alley.sun("rim", (math.radians(-60), 0, math.radians(200)), 1.2, (0.75, 0.8, 0.9), angle=0.2)
    alley.sun("top", (math.radians(18), math.radians(-10), 0), 2.6, (0.8, 0.86, 0.95), angle=0.6)
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam_d.lens = 36 * rs.CAM_DIST / 18.8
    cam_d.clip_end = 20000
    cam.location = (0.0, -rs.CAM_DIST, rs.CAM_Z)
    cam.rotation_euler = (math.radians(90) - rs.CAM_PITCH, 0, 0)

    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.cycles.samples = int(os.environ.get("SAMPLES", "24"))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.filter_width = 1.5
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "16"
    bpy.context.view_layer.update()

    def scr(p):
        v = world_to_camera_view(sc, cam, Vector(p))
        return [round(v.x * W, 2), round((1 - v.y) * H, 2)]

    json.dump({
        "px_per_m": W / 18.8,
        "hero_feet": scr((rs.HERO_X, rs.PLAY_Y, 0)), "crane_feet": scr((rs.CRANE_X, rs.PLAY_Y, 0)),
        "crane_top": scr((rs.CRANE_X - 0.33, rs.PLAY_Y, crane.HEIGHT_M)),
        "rain_line_top": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, rs.ZT - 0.5)),
        "rain_line_bead": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, 3.08)),
        "rain_line_end": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, 2.66)),
        "floor_back": scr((0, 1.7, 0)), "floor_front": scr((0, -2.6, 0)), "curb_top": scr((0, 1.85, 0.3)),
        "eave_row": scr((0, rs.TAIL[0], rs.TAIL[1]))[1], "col_l": scr((rs.COL_L, rs.BACK_Y, 0.3)),
        "col_r": scr((rs.COL_R, rs.BACK_Y, 0.3)),
        "tower": [rs.TOWER_PX * 3, rs.TOWER_BASE_ROW * 3, rs.TOWER_TOP_ROW * 3],
    }, open(os.path.join(out, "layout.json"), "w"), indent=1)

    for name in passes:
        for g, objs in groups.items():
            for o in objs:
                o.visible_camera = (g == name)
                o.hide_render = ("thread" in o.name) or ((g == "tower") != (name == "tower"))
        sc.render.filepath = os.path.join(out, name + ".png")
        bpy.ops.render.render(write_still=True)
        print("pass", name, "done", flush=True)


if __name__ == "__main__":
    main()
