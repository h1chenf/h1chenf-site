"""《烛城》油画样片 · 残亭一屏按 1920×1080 原生重渲（不缩像素）

复用 ruomohe/scene.py 的场景（残亭、苔石墙、湿石台、针塔、濡墨鹤），镜头不变（活动层 18.8 m 宽），
只把分辨率从 640×360 提到 1920×1080（102 px/米，主角 180px），抗锯齿打开。
出的图给 Qwen Image 2.1 当结构底图，透明通道当分层遮罩。

用法：blender-py render_layers.py 输出目录/ [pass ...]   # pass: mid fg near tower crane；不写 = 全出
环境变量：SAMPLES（默认 24，开降噪）
          VIEW=game（默认，18.8 m 宽，主角 180px）| duel（精英战近镜头 = 参考图 B1 的取景，9.33 m 宽，主角 360px）
near = 近景框（只在 game 镜头里搭）：贴着屏幕上沿的一道黑檐（额枋 + 烂椽尾 + 挂瓦）、屏幕两边的粗柱和斜撑、
       底角的条石。它在角色前面，只占屏幕四边，中间留给打斗。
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
VIEW = os.environ.get("VIEW", "game")
VIEW_W = {"game": 18.8, "duel": 1536 / crane.PX_PER_M_CONCEPT}[VIEW]
# duel：参考图 B1（1536x768）上下各补 48 行成 16:9，地面线落在 741/864
DUEL_GROUND_ROW = (693 + 48) / 864 * H
NEAR_Y = -9.0


def build_near(mats, rng, to_world):
    """近景框。to_world(px, py) → 近景深度上的世界 (x, z)。"""
    B = kit.Builder("near")
    J, T = rs.J, rs.T

    def P(px, py, dy=0.0):
        x, z = to_world(px, py)
        return (x, NEAR_Y + dy, z)

    def plank(mat, a, b, w_px, tint=1.0, thick=0.12):
        (x0, y0, z0), (x1, _, z1) = P(*a), P(*b)
        ln = math.hypot(x1 - x0, z1 - z0)
        ang = math.atan2(z1 - z0, x1 - x0)
        B.box(mat, (ln, thick, w_px / K), ((x0 + x1) / 2, y0, (z0 + z1) / 2), rot=(0, -ang, 0), tint=tint)

    K = W / VIEW_W * 1.18                      # 近景深度上的 px/米（比活动层大一点）
    # 檐底：屏幕上沿整片黑（望板 + 椽子的底面），下沿是一根粗额枋，略往右垂
    plank("dark_in", (-80, 40), (2000, 52), 190, thick=0.5)
    plank("wood_old", (-80, 146), (2000, 164), 62, tint=0.55, thick=0.4)
    plank("wood", (-80, 108), (2000, 124), 16, tint=0.4, thick=0.5)
    # 椽尾和挂瓦：从额枋底下参差地垂下来，靠柱子的地方密、长，中间稀、短
    x = -30.0
    while x < 1950:
        edge = min(abs(x - 120), abs(x - 1795)) / 800.0          # 离两根柱多远
        if rng.random() < 0.80 - 0.35 * min(edge, 1.0):
            ln = rng.uniform(14, 46) + (1.0 - min(edge, 1.0)) ** 2 * rng.uniform(10, 70)
            wd = rng.uniform(7, 15)
            tilt = J(rng, 5)
            plank("wood_old" if rng.random() < 0.6 else "tile", (x, 172), (x + tilt, 176 + ln), wd, tint=rng.uniform(0.35, 0.7), thick=0.1)
        x += rng.uniform(16, 44)
    # 几根断了斜挂着的挂瓦条
    for (xa, ya, xb, yb, w) in ((330, 176, 470, 238, 9), (1420, 180, 1310, 262, 10), (880, 178, 930, 226, 7), (1600, 178, 1668, 250, 8)):
        plank("wood_old", (xa, ya), (xb, yb), w, tint=0.5, thick=0.08)
    # 两根粗柱（下半截被底角的石头挡住）+ 柱头的替木 + 斜撑
    for cx, wd, lean, sgn in ((118, 60, 6, 1), (1795, 54, -5, -1)):
        plank("wood_old", (cx, 150), (cx + lean, 1130), wd, tint=0.5, thick=0.5)
        plank("wood", (cx - sgn * 20, 196), (cx + sgn * 120, 196), 22, tint=0.45, thick=0.45)          # 替木
        plank("wood_old", (cx + sgn * 14, 430), (cx + sgn * 170, 208), 20, tint=0.5, thick=0.2)          # 斜撑
        plank("wood_old", (cx - sgn * 70, 520), (cx + sgn * 44, 520), 18, tint=0.45, thick=0.2)          # 穿枋出头
    # 底角的条石：左边高、一级级往中间矮下去；右边矮一些。顶面长苔
    def steps(x0, x1, top_fn):
        px = x0
        while (px < x1) if x1 > x0 else (px > x1):
            w = rng.uniform(70, 120)
            top = top_fn(px)
            py = 1100.0
            while py > top:
                h = rng.uniform(40, 58)
                cx_, cz_ = (px + (w / 2 if x1 > x0 else -w / 2)) + J(rng, 6), py - h / 2
                x_, y_, z_ = P(cx_, cz_, dy=J(rng, 0.15))
                rs.stone_block(B, "stone_dark", ((w - 4) / K, 0.6, (h - 3) / K), (x_, y_, z_), rng, jit=0.05, tint=T(rng, 0.35))
                py -= h
            if rng.random() < 0.6:
                x_, y_, z_ = P(px + (w / 2 if x1 > x0 else -w / 2), py + 2, dy=-0.1)
                rs.stone_block(B, "moss", (w * rng.uniform(0.4, 0.9) / K, 0.5, 0.05), (x_, y_, z_), rng, jit=0.2, tint=T(rng, 0.3))
            px += w if x1 > x0 else -w
    steps(-40, 380, lambda px: 742 + max(0.0, px - 40) * 0.74 if px < 200 else 880 + (px - 200) * 0.62)
    steps(1960, 1560, lambda px: 800 + (1960 - px) * 0.52)
    return B



def main():
    out = os.path.abspath(sys.argv[1])
    passes = sys.argv[2:] or ["mid", "fg", "near", "tower", "crane"]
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
    cam_d.lens = 36 * rs.CAM_DIST / VIEW_W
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

    if VIEW == "duel":
        # 用镜头平移把地面线挪到参考图的位置（先量两次，线性解 shift_y）
        y0 = scr((0, rs.PLAY_Y, 0))[1]
        cam_d.shift_y = 0.1
        bpy.context.view_layer.update()
        y1 = scr((0, rs.PLAY_Y, 0))[1]
        cam_d.shift_y = 0.1 * (DUEL_GROUND_ROW - y0) / (y1 - y0)
        bpy.context.view_layer.update()

    if "near" in passes and VIEW == "game":
        # 屏幕像素 → 近景深度上的世界 (x, z)：在该深度取三点量出仿射再求逆
        o = scr((0, NEAR_Y, 0)); ax = scr((1, NEAR_Y, 0)); az = scr((0, NEAR_Y, 1))
        kx, kz = ax[0] - o[0], az[1] - o[1]

        def to_world(px, py):
            return (px - o[0]) / kx, (py - o[1]) / kz
        groups["near"] = build_near(mats, random.Random(5), to_world).flush(mats)
    passes = [p for p in passes if p in groups]

    json.dump({
        "px_per_m": W / VIEW_W,
        "hero_feet": scr((rs.HERO_X, rs.PLAY_Y, 0)), "crane_feet": scr((rs.CRANE_X, rs.PLAY_Y, 0)),
        "crane_top": scr((rs.CRANE_X - 0.33, rs.PLAY_Y, crane.HEIGHT_M)),
        "rain_line_top": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, rs.ZT - 0.5)),
        "rain_line_bead": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, 3.08)),
        "rain_line_end": scr(((825 - 768) / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, 2.66)),
        "floor_back": scr((0, 1.7, 0)), "floor_front": scr((0, -2.6, 0)), "curb_top": scr((0, 1.85, 0.3)),
        "eave_row": scr((0, rs.TAIL[0], rs.TAIL[1]))[1], "col_l": scr((rs.COL_L, rs.BACK_Y, 0.3)),
        "col_r": scr((rs.COL_R, rs.BACK_Y, 0.3)),
        "view": VIEW, "view_w_m": VIEW_W,
        "concept_frame": [scr((-768 / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, 700 / crane.PX_PER_M_CONCEPT)),
                          scr((768 / crane.PX_PER_M_CONCEPT, rs.PLAY_Y, -68 / crane.PX_PER_M_CONCEPT))],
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
