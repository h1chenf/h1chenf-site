"""《烛城》开局寄居巷 · 3D 场景搭建与渲染

用法（tools/art/setup.sh 装好的 bpy）：
  python scene.py house  out.exr [宽 高]   # 单栋吊脚楼 3/4 视角模型图
  python scene.py alley  out.exr [宽 高]   # 开局雨巷游戏镜头（640×360 = 像素原生）

输出多层 EXR（Combined + Depth），雾、雨、分色在 pixelize.py 里做。
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402

GLB = os.environ.get("TAPER_HERO_GLB", "/mnt/project-files/art-tools/protagonist-v1/protagonist_v1.glb")
PX_PER_M = 640 / 18.8          # 约 34 px/m（尺度表）
CAM_DIST = 60.0                # 相机离活动层距离（长焦近似正交，远景自然缩小 → 视差）
CAM_PITCH = math.radians(6)    # 略俯视：看得到湿路面和瓦面
CAM_Z = 3.54 + CAM_DIST * math.tan(CAM_PITCH)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "Standard"
    sc.render.film_transparent = False
    w = bpy.data.worlds.new("rain")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.26, 0.28, 0.31, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.15
    return sc


def setup_render(sc, out, W, H, samples):
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    # 像素原生：不做像素滤波抗锯齿（W=640 时每个像素就是游戏里一个像素）
    sc.cycles.filter_width = 0.01 if W <= 640 else 1.0
    sc.view_layers[0].use_pass_z = True
    sc.view_layers[0].use_pass_position = True
    sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
    sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    sc.render.image_settings.color_depth = "32"
    sc.render.filepath = out


def sun(name, rot, strength, color, angle=0.3):
    l = bpy.data.lights.new(name, "SUN")
    l.energy = strength
    l.color = color
    l.angle = angle
    o = bpy.data.objects.new(name, l)
    o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


def point(name, loc, power, color, radius=0.3):
    l = bpy.data.lights.new(name, "POINT")
    l.energy = power
    l.color = color
    l.shadow_soft_size = radius
    o = bpy.data.objects.new(name, l)
    o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o


def hero(mats, x, y, facing=1, frame=1, action="idle"):
    bpy.ops.import_scene.gltf(filepath=GLB)
    rig = None
    for o in bpy.context.selected_objects:
        if o.type == "ARMATURE":
            rig = o
        if o.type == "MESH":
            o.data.materials.clear()
            o.data.materials.append(mats["ink"])
    root = rig or bpy.context.selected_objects[0]
    root.location = (x, y, 0)
    root.rotation_euler = (0, 0, 0 if facing > 0 else math.pi)
    if rig and rig.animation_data:
        act = bpy.data.actions.get(action)
        if act:
            rig.animation_data.action = act
    bpy.context.scene.frame_set(frame)
    return root


# ---------------------------------------------------------------- 远景

def mountain_ridge(B, y, z_base, height, x0, x1, seed, step):
    """一层山脊：沿 X 的噪声轮廓，做成竖立的厚片。"""
    verts, faces = [], []
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        x = x0 + i * step
        h = height * (0.55 + 0.45 * noise.noise(Vector((x / (height * 2.5), seed, 0)))
                      + 0.18 * noise.noise(Vector((x / (height * 0.6), seed + 3, 0))))
        verts.append(Vector((x, y, z_base - height * 10)))
        verts.append(Vector((x, y + noise.noise(Vector((x / 50, seed, 1))) * step, z_base + h)))
    for i in range(n):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    B.poly("mountain", verts, faces, tint=1.0)


def candle_tower(B, x, y, z0, H, rng):
    """烛塔：巨大白烛烧穿残破纸灯罩。H = 塔高（米）。
    剪影三段：略收分白柱 / 腰上一圈宽的残破笼环 / 顶上一圈窄沿 + 一点静火。"""
    R = H * 0.05
    segs = 16
    # 烛身（略收分 + 轻微起伏）
    rings = 24
    verts, faces = [], []
    for i in range(rings + 1):
        t = i / rings
        z = z0 + H * t
        r = R * (1.0 - 0.18 * t) * (1 + 0.03 * math.sin(t * 17))
        for j in range(segs):
            th = 2 * math.pi * j / segs
            verts.append(Vector((x + r * math.cos(th), y + r * math.sin(th), z)))
    for i in range(rings):
        for j in range(segs):
            a = i * segs + j
            b = i * segs + (j + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    B.poly("wax", verts, faces, tint=1.0)
    top_r = R * 0.82
    # 烛顶：烧凹的蜡沿（不平整）
    for j in range(segs):
        th = 2 * math.pi * j / segs
        hh = H * rng.uniform(0.004, 0.02)
        B.box("wax", (top_r * 0.4, top_r * 0.3, hh), (x + top_r * math.cos(th), y + top_r * math.sin(th), z0 + H + hh / 2),
              rot=(0, 0, th))
    # 蜡泪：顺着塔身淌下（朝相机一侧多）
    for k in range(22):
        th = rng.uniform(-math.pi * 0.95, -math.pi * 0.05)  # 前半圈
        zt = z0 + H * rng.uniform(0.55, 1.0)
        L = H * rng.uniform(0.05, 0.3)
        r = R * (1.0 - 0.18 * (zt - z0) / H) * 1.02
        B.cyl("wax", (x + r * math.cos(th), y + r * math.sin(th), zt),
              (x + r * math.cos(th) * 1.03, y + r * math.sin(th) * 1.03, zt - L), H * 0.006, seg=5, r2=H * 0.004)
    # 残破灯罩：几圈断开的竹骨环 + 斜挂的竖骨 + 纸片
    for (tz, rr, keep) in ((0.42, 2.3, 0.6), (0.49, 2.65, 0.5), (0.565, 2.9, 0.55), (0.64, 2.5, 0.55), (0.71, 1.9, 0.75)):
        zc = z0 + H * tz
        n = 28
        for i in range(n):
            if rng.random() > keep:
                continue
            a0 = 2 * math.pi * i / n
            a1 = 2 * math.pi * (i + 1) / n
            sag = H * 0.01 * rng.random()
            B.cyl("bamboo", (x + R * rr * math.cos(a0), y + R * rr * math.sin(a0), zc - sag),
                  (x + R * rr * math.cos(a1), y + R * rr * math.sin(a1), zc - sag * 1.5), H * 0.0035, seg=4)
    for i in range(18):  # 竖骨：鼓肚灯笼形（上收、中鼓、下收），有的断了往下耷拉
        th = 2 * math.pi * i / 18 + rng.uniform(-0.08, 0.08)
        if rng.random() < 0.25:
            continue
        pts = [(1.9, 0.71), (2.9, 0.565), (2.3, 0.42)]
        if rng.random() < 0.35:   # 断骨：下半截斜垂出去
            pts[2] = (rng.uniform(3.0, 3.6), rng.uniform(0.3, 0.45))
        for (ra, ta), (rb, tb) in zip(pts, pts[1:]):
            B.cyl("bamboo", (x + R * ra * math.cos(th), y + R * ra * math.sin(th), z0 + H * ta),
                  (x + R * rb * math.cos(th), y + R * rb * math.sin(th), z0 + H * tb), H * 0.003, seg=4)
        if rng.random() < 0.8:  # 残纸：挂在骨上的大片破纸
            t0 = rng.uniform(0.47, 0.66)
            rp = R * (2.9 - abs(t0 - 0.565) * 6) * 1.02
            w = H * rng.uniform(0.03, 0.07)
            hgt = H * rng.uniform(0.05, 0.13)
            c = Vector((x + rp * math.cos(th), y + rp * math.sin(th), z0 + H * t0))
            tvec = Vector((-math.sin(th), math.cos(th), 0)) * w
            B.poly("paper_lit", [c - tvec, c + tvec, c + tvec * 0.6 + Vector((0, 0, -hgt)), c - tvec + Vector((0, 0, -hgt * 1.3))],
                   [(0, 1, 2, 3)], tint=kit.tint_of(rng, 0.2))
    # 顶上窄沿（灯罩口的残环）
    for i in range(20):
        if rng.random() < 0.3:
            continue
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        zr = z0 + H * 0.93
        B.cyl("bamboo", (x + R * 1.25 * math.cos(a0), y + R * 1.25 * math.sin(a0), zr),
              (x + R * 1.25 * math.cos(a1), y + R * 1.25 * math.sin(a1), zr), H * 0.004, seg=4)
    # 塔顶静火：只有油灯大小（相对塔极小），不晃
    B.blob("flame", (x, y, z0 + H * 1.035), H * 0.009, rng, squash=(0.7, 0.7, 1.4), rough=0.0)
    return z0 + H


# ---------------------------------------------------------------- 场景

def build_alley(mats, rng):
    B = kit.Builder("alley")
    lights = []
    # 活动层：湿青石板路（y -2.6 … +1.2），石板大小不一
    y = -2.6
    while y < 1.2:
        d = rng.uniform(0.45, 0.8)
        x = -12.0
        while x < 14:
            w = rng.uniform(0.6, 1.3)
            B.box("path", (w - 0.03, d - 0.03, 0.25), (x + w / 2, y + d / 2, -0.125 + kit.jit(rng, 0.008)),
                  rot=(kit.jit(rng, 0.004), kit.jit(rng, 0.004), 0), tint=kit.tint_of(rng, 0.3))
            x += w
        y += d
    # 路面下的泥缝底（石板缝里黑）
    B.box("dark_in", (30, 4, 0.1), (1, -0.7, -0.2))
    # 路的前沿：石砌挡土墙（画面最底下的那一条）
    x = -12
    while x < 14:
        w = rng.uniform(0.7, 1.4)
        for row in range(4):
            hh = rng.uniform(0.32, 0.42)
            B.box("stone_dark", (w - 0.04, 0.5, hh - 0.04), (x + w / 2 + (0.3 if row % 2 else 0), -2.85, -0.3 - row * 0.4),
                  tint=kit.tint_of(rng, 0.35))
        if rng.random() < 0.3:
            kit.moss_clump(B, x + w / 2, -3.05, -0.35, rng, n=3, size=0.08)
        x += w
    # 路后沿（右半）：矮石栏 + 断口，后面是河谷
    x = 0.8
    while x < 14:
        if rng.random() < 0.18:
            x += rng.uniform(0.6, 1.4)
            continue
        w = rng.uniform(0.5, 1.0)
        h = rng.uniform(0.35, 0.6)
        B.box("stone", (w - 0.05, 0.35, h), (x + w / 2, 1.35, h / 2), rot=(0, 0, kit.jit(rng, 0.05)),
              tint=kit.tint_of(rng, 0.3))
        if rng.random() < 0.5:
            kit.moss_clump(B, x + w / 2, 1.3, h, rng, n=3, size=0.07)
        x += w
    # 河谷边：坡面（路后面往下掉的山崖）
    B.poly("stone", [Vector((0.5, 1.6, 0)), Vector((16, 1.6, 0)), Vector((16, 40, -30)), Vector((0.5, 40, -30))],
           [(0, 1, 2, 3)], tint=0.6)

    # ---- 左：主楼（近、老、亮一扇格窗）
    kit.house(B, -9.6, 5.6, 1.2, rng, stilt=1.3, floors=(2.1, 2.5), decay=0.55, lit=(True, False),
              light_out=lights, lantern_lit=False)
    # 主楼右侧的油布雨棚（棚下堆箱笼）
    kit.awning(B, -4.1, -2.2, 1.6, 2.9, 1.6, 0.5, rng)
    kit.chest(B, -3.5, 0.9, 0, rng, w=0.8)
    kit.chest(B, -3.4, 0.95, 0.48, rng, w=0.6, h=0.38, rot=0.15)
    kit.chest(B, -2.6, 1.0, 0, rng, w=0.6, h=0.4, rot=-0.1)
    # 后排地形：三级台地（石砌挡土墙 + 顶面），后排楼站在上面
    for (xa, xb, ya, yb, zt) in ((-14, -4.3, 5.6, 9.0, 2.0), (-14, -3.2, 9.0, 15.0, 3.4), (-16, -5.5, 15.0, 40.0, 7.5)):
        B.box("stone_dark", (xb - xa, yb - ya, zt + 12), ((xa + xb) / 2, (ya + yb) / 2, zt - (zt + 12) / 2), tint=1.0)
        xx = xa
        while xx < xb:     # 挡土墙面：大小不一的毛石
            ww = rng.uniform(0.6, 1.2)
            zz = -0.2
            while zz < zt - 0.1:
                hh = rng.uniform(0.3, 0.5)
                B.box("stone", (ww - 0.05, 0.2, hh - 0.05), (xx + ww / 2, ya - 0.08, zz + hh / 2), tint=kit.tint_of(rng, 0.3))
                zz += hh
            if rng.random() < 0.5:
                kit.moss_clump(B, xx + ww / 2, ya - 0.15, zt, rng, n=4, size=0.1)
            xx += ww
    # 后排：坡往上走，两栋叠在主楼后面
    kit.house(B, -11.5, 5.0, 7.5, rng, stilt=2.6, floors=(2.2, 2.4), decay=0.7, lit=(False, False),
              ground=2.0, props=False, door=False, light_out=lights)
    kit.house(B, -7.6, 4.4, 9.5, rng, stilt=3.2, floors=(2.3, 2.3), decay=0.4, lit=(False, True),
              ground=3.4, props=False, door=False, balcony=False, light_out=lights)
    kit.house(B, -13, 6.0, 16, rng, stilt=2.0, floors=(2.2, 2.6), decay=0.8, lit=(False, False),
              ground=7.5, props=False, door=False, light_out=lights)
    # 右：一栋吊脚扎在崖下的楼，只露出屋顶和上层（从路边往下长）
    kit.house(B, 7.6, 5.0, 5.0, rng, stilt=7.0, floors=(2.2, 2.4), decay=0.6, lit=(False, False),
              ground=-10.5, props=False, door=False, balcony=False, light_out=lights)

    # ---- 前景框（离相机更近、背光压暗）：左下一摞箱笼，右上一角檐口
    kit.chest(B, -9.0, -6.5, -0.6, rng, w=1.2, d=0.7, h=0.7)
    kit.chest(B, -8.8, -6.4, 0.1, rng, w=0.9, d=0.6, h=0.55, rot=0.2)
    kit.roof(B, 6.5, 14.0, -9.0, -5.0, 8.1, 0.45, rng, decay=0.6)
    kit.lantern(B, 7.6, -9.6, 8.0, rng)

    # ---- 远景：按“屏幕位置 + 距离”摆放（远处自然缩小，Godot 里拆成视差层）
    # sp(D, 屏幕x, 屏幕行) → 世界坐标；D 是离相机的距离，k = D/60 是相对活动层的放大倍数
    def sp(D, px, row):
        return ((px - 320) / 320 * 9.4 * D / CAM_DIST, D - CAM_DIST,
                CAM_Z - D * math.tan(CAM_PITCH) + (180 - row) / 180 * 5.3 * D / CAM_DIST)

    village = kit.Builder("village")
    n = 0
    for tier in range(5):                     # 对岸坡地：五级台地，越高越远
        D = 420 + tier * 90
        k = D / CAM_DIST
        row0 = 276 - tier * 9
        px = rng.uniform(250, 300)
        while px < 700:
            x, y, z = sp(D, px, row0 + rng.uniform(-3, 3))
            kit.far_house(village, x, y + rng.uniform(-20, 20), z, rng, s=k * rng.uniform(0.11, 0.17),
                          lit=(n % 9 == 4 and tier < 3))
            n += 1
            px += rng.uniform(14, 30) * (1 - tier * 0.08)
        # 台地挡土（一条暗坡，房子站在上面）
        xa, ya, za = sp(D, 240, row0 + 2)
        xb, _, zb = sp(D, 720, row0 + 2)
        village.poly("mountain", [Vector((xa, ya + 30, za)), Vector((xb, ya + 30, za)),
                                  Vector((xb, ya + 30, za - 60 * k)), Vector((xa, ya + 30, za - 60 * k))],
                     [(0, 1, 2, 3)], tint=1.0)
    B2 = kit.Builder("ridges")
    for i, (D, row, amp) in enumerate(((900, 246, 10), (1400, 232, 14), (2200, 218, 18), (3400, 204, 20), (5200, 190, 24))):
        k = D / CAM_DIST
        _, y, z = sp(D, 320, row)
        pxm = 5.3 * D / CAM_DIST / 180       # 1 屏幕行 = 多少米
        mountain_ridge(B2, y, z, amp * pxm, -11 * k, 11 * k, i + 1.0, 2.5 * pxm)
    tower = kit.Builder("tower")
    Dt = 8000
    xt, yt, zb = sp(Dt, 470, 250)
    _, _, ztop = sp(Dt, 470, 22)
    candle_tower(tower, xt, yt, zb, ztop - zb, rng)
    return [B, village, B2, tower], lights


def build_house_sheet(mats, rng):
    B = kit.Builder("sheet")
    lights = []
    kit.house(B, -2.8, 5.6, 0.0, rng, stilt=1.3, floors=(2.1, 2.5), decay=0.55, lit=(True, False),
              light_out=lights)
    B.box("stone", (14, 10, 0.2), (0, 3, -0.1), tint=0.7)
    return [B], lights


def main():
    mode = sys.argv[1]
    out = os.path.abspath(sys.argv[2])
    W = int(sys.argv[3]) if len(sys.argv) > 3 else 640
    H = int(sys.argv[4]) if len(sys.argv) > 4 else 360
    samples = int(os.environ.get("SAMPLES", "48"))
    sc = reset()
    mats = kit.make_materials()
    rng = random.Random(7)
    if mode == "alley":
        builders, lights = build_alley(mats, rng)
    else:
        builders, lights = build_house_sheet(mats, rng)
    for b in builders:
        b.flush(mats)
    # 屋内暖光（从格窗与板缝漏出来）
    for L in lights:
        if L[0] == "spill":     # 窗外溢光：照亮窗台、栏杆和窗下路面一小片
            point("spill", L[1:], 25, (1.0, 0.55, 0.22), 0.4)
        else:
            point("lamp", L, 120, (1.0, 0.6, 0.3), 0.15)
    # 阴天：天光为主 + 身后一道冷边缘光（给纯黑主角和屋檐勾边）
    sun("rim", (math.radians(-60), 0, math.radians(200)), 1.2, (0.75, 0.8, 0.9), angle=0.2)
    cam_d = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    if mode == "alley":
        hero(mats, -0.6, -1.0, facing=1)
        cam_d.lens = 36 * CAM_DIST / 18.8   # 活动层（y≈0）画面宽 18.8 m = 640 px
        cam_d.clip_end = 20000
        cam.location = (0.0, -CAM_DIST, CAM_Z)
        cam.rotation_euler = (math.radians(90) - CAM_PITCH, 0, 0)
    else:
        cam_d.lens = 50
        cam.location = (12.5, -17.0, 6.5)
        cam.rotation_euler = (math.radians(84), 0, math.radians(36))
        point("key", (6, -6, 9), 800, (0.85, 0.88, 0.95), 3)
    setup_render(sc, out, W, H, samples)
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=out.rsplit(".", 1)[0] + ".blend")


if __name__ == "__main__":
    main()
