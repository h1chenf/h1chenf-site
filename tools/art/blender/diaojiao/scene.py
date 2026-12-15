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

GLB = os.environ.get("TAPER_HERO_GLB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "protagonist", "protagonist_v1.glb"))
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


def karst_ridge(B, D, row_base, peaks, rng, base_rows=6, x_px=(-40, 700), arch_at=None):
    """一层喀斯特山影（西南峰林 / 峰丛），按屏幕像素设计再换算到世界坐标。

    不是正弦山：每座峰是“陡壁 + 圆顶”的塔形或笋形，两侧坡度不对称，带肩台；
    峰与峰之间留出低谷让雾坐进去。peaks: [(中心px, 半宽px, 高rows, 形状指数, 偏斜)]
      形状指数 p：3–4 = 塔形（壁陡顶圆）；1.2–1.6 = 笋形（尖）
    arch_at: (中心px, 半宽px, 高rows) 加一座天生桥（山体上透天的洞）。
    """
    k = D / CAM_DIST
    m = 5.3 * k / 180                       # 1 屏幕像素 = 多少米（该距离上）
    y = D - CAM_DIST
    zc = CAM_Z - D * math.tan(CAM_PITCH)

    def Z(row):
        return zc + (180 - row) * m

    def X(px):
        return (px - 320) * m

    def height(px):
        h = base_rows * (0.6 + 0.4 * noise.noise(Vector((px / 90.0, D * 0.01, 0))))
        for (pc, pw, ph, p, skew) in peaks:
            u = (px - pc) / (pw * (1 + skew if px > pc else 1 - skew))
            if abs(u) < 1:
                # 每座峰自己的起伏：壁上有凹凸、顶不是正圆
                wob = 1 + 0.10 * noise.noise(Vector((px / 6.0, pc, 5))) + 0.08 * noise.noise(Vector((px / 2.5, pc, 9)))
                v = ph * (1 - abs(u) ** p) * wob
                # 肩台：半山腰一小段平台
                if 0.45 < abs(u) < 0.62 and p > 2:
                    v = ph * (1 - 0.45 ** p) * 0.98 - (abs(u) - 0.45) * ph * 0.25
                h = max(h, v + base_rows * 0.5)
        return h + 0.6 * noise.noise(Vector((px / 7.0, D * 0.02, 3)))

    verts, faces = [], []
    a, b = x_px
    n = b - a
    for i in range(n + 1):
        px = a + i
        verts.append(Vector((X(px), y, Z(row_base) - 400 * m)))
        verts.append(Vector((X(px), y, Z(row_base - height(px)))))
    for i in range(n):
        q = 2 * i
        faces.append((q, q + 2, q + 3, q + 1))
    B.poly("mountain", verts, faces, tint=1.0)
    if arch_at:      # 天生桥：两条石腿 + 一道拱，中间透天
        pc, pw, ph = arch_at
        for sgn in (-1, 1):
            B.poly("mountain", [Vector((X(pc + sgn * pw), y - 1, Z(row_base + 4))), Vector((X(pc + sgn * pw * 0.55), y - 1, Z(row_base + 4))),
                                Vector((X(pc + sgn * pw * 0.45), y - 1, Z(row_base - ph * 0.7))), Vector((X(pc + sgn * pw * 0.9), y - 1, Z(row_base - ph * 0.8)))],
                   [(0, 1, 2, 3)])
        B.poly("mountain", [Vector((X(pc - pw * 0.95), y - 1, Z(row_base - ph * 0.72))), Vector((X(pc + pw * 0.95), y - 1, Z(row_base - ph * 0.72))),
                            Vector((X(pc + pw * 0.6), y - 1, Z(row_base - ph))), Vector((X(pc - pw * 0.3), y - 1, Z(row_base - ph * 1.08)))],
               [(0, 1, 2, 3)])


def terrace_hill(B, village, D, pts, rng, clusters=(), step=3.0, bottom=314, s_rng=(0.05, 0.075)):
    """一面梯田山坡（视差卡片，但有真台阶）：pts 是山脊线的屏幕控制点 [(px,row)…]。
    田埂沿等高线走：靠近山脊的几级跟着山脊弯，越往下越平 → 斜坡读得出来，不再是一片平地。
    田面朝天受光、田坎朝相机背光。clusters: [(中心px, 中心级, 栋数, px散布, 级散布)] 寨子成簇贴坡。"""
    m = 5.3 * D / CAM_DIST / 180
    yD = D - CAM_DIST
    zc = CAM_Z - D * math.tan(CAM_PITCH)
    dy = 10 * m

    def top(px):
        for (p0, r0), (p1, r1) in zip(pts, pts[1:]):
            if p0 <= px <= p1:
                u = (px - p0) / (p1 - p0)
                u = u * u * (3 - 2 * u)
                r = r0 + (r1 - r0) * u
                break
        else:
            r = pts[0][1] if px < pts[0][0] else pts[-1][1]
        return r + 2.5 * noise.noise(Vector((px / 40.0, D * 0.01, 2))) + 0.8 * noise.noise(Vector((px / 9.0, D * 0.01, 7)))

    N = max(4, int((bottom - min(r for _, r in pts)) / step))

    def row(px, n):
        t = top(px)
        f = n / N
        return t + (bottom - t) * (0.55 * f + 0.45 * f * f)

    def P(px, n, back=0):
        return Vector(((px - 320) * m, yD + (N - n + back) * dy, zc + (180 - row(px, n)) * m))

    a, b = int(pts[0][0]), int(pts[-1][0])
    cols = list(range(a, b + 1, 2))
    for n in range(N):
        tv, tf, rv, rf = [], [], [], []
        for px in cols:
            p = P(px, n)
            tv += [p, P(px, n, 1)]
            q = P(px, n + 1)
            rv += [p, Vector((p.x, p.y, q.z))]
        for i in range(len(cols) - 1):
            k = 2 * i
            tf.append((k, k + 2, k + 3, k + 1))
            rf.append((k, k + 1, k + 3, k + 2))
        B.poly("terrace", tv, tf, tint=rng.choice((0.8, 0.95, 1.1, 1.5)))   # 有的田蓄着水，亮一档
        B.poly("terrace", rv, rf, tint=0.55)
    hn = 0
    for (cpx, cn, count, spx, sn) in clusters:
        for _ in range(count):
            px = min(max(cpx + rng.gauss(0, spx), a + 4), b - 4)
            n = min(max(int(round(cn + rng.gauss(0, sn))), 1), N - 1)
            p = P(px, n, 0.5)
            kit.far_house(village, p.x, p.y, p.z, rng, s=D / CAM_DIST * rng.uniform(*s_rng), lit=(hn % 9 == 4))
            hn += 1


def needle_tower(B, x, y, z0, H, rng):
    """烛塔 = 针塔（12-15 用户定）：一根扎在大地上的白蜡石巨针，略向右倾；
    火在针眼里（塔顶圆台就架在针眼底）；黑线把它和四周群山缝在一起，有两根断了垂着；
    断开的灯骨环被线穿着悬在针身周围。H = 塔高（米）。

    尺度线索（防止读成桌上的一根针）：塔腰一列风廊小洞、塔脚往上爬的影痕（低处密、高处稀）。
    """
    seg = 14

    def lean(t):                         # 中心线：向右倾并微弯
        return (0.085 * t + 0.035 * t * t) * H

    def radius(t):
        if t < 0.78:
            return (0.056 - 0.036 * (t / 0.78)) * H
        if t < 0.94:
            return (0.020 + 0.022 * math.sin(math.pi * (t - 0.78) / 0.16)) * H
        return max(0.0008, 0.020 * max(0.0, 1 - (t - 0.94) / 0.06) ** 0.8) * H

    def tube(mat, ts, center, rad, depth_k=1.0, tint_fn=None):
        """沿 ts 放一串截面环连成管。center(t) → x 偏移；rad(t) → 半径。"""
        verts, faces, tints = [], [], []
        for t in ts:
            cx, r = x + center(t), rad(t)
            for j in range(seg):
                th = 2 * math.pi * j / seg
                verts.append(Vector((cx + r * math.cos(th), y + r * depth_k * math.sin(th), z0 + t * H)))
        n = len(ts)
        for i in range(n - 1):
            for j in range(seg):
                q = i * seg + j
                r_ = i * seg + (j + 1) % seg
                faces.append((q, r_, r_ + seg, q + seg))
                tints.append(tint_fn(ts[i], j) if tint_fn else 1.0)
        b = B._bucket(mat)
        off = len(b[0])
        b[0].extend(verts)
        for f, tt in zip(faces, tints):
            b[1].append([k + off for k in f])
            b[2].append(tt)

    def stain(t, j):
        # 影痕：死者的影子贴着塔壁往上爬——塔脚近乎被染灰，越高越稀，成竖向条痕
        dens = max(0.0, (0.75 - t) / 0.75) ** 1.1
        streak = 0.5 + 0.5 * noise.noise(Vector((j * 1.7, t * 5.0, 2.0)))
        fine = 0.5 + 0.5 * noise.noise(Vector((j * 3.1, t * 40.0, 7.0)))
        return 1.0 - 0.72 * dens * (0.35 + 0.65 * streak) - 0.12 * fine * (1 - t)

    # 针身（到针眼下沿）
    ts = [i / 100 for i in range(0, 81)]
    tube("wax", ts, lean, radius, tint_fn=stain)
    # 针眼：两股细壁围出一个透天的长孔
    e0, e1 = 0.80, 0.925
    def eye_w(t):
        u = (t - e0) / (e1 - e0)
        return 0.0165 * H * math.sin(math.pi * min(max(u, 0.0), 1.0)) ** 0.55
    leg_r = lambda t: 0.0085 * H
    ts_e = [e0 + (e1 - e0) * i / 24 for i in range(25)]
    for sgn in (-1, 1):
        tube("wax", ts_e, lambda t, s=sgn: lean(t) + s * (eye_w(t) + 0.0085 * H), leg_r, depth_k=1.6)
    # 针尖
    ts_t = [0.92 + 0.08 * i / 16 for i in range(17)]
    tube("wax", ts_t, lean, radius)
    # 针眼底的圆台 + 那一点静火（只有油灯大小，不晃）
    tp = 0.812
    B.cyl("wax", (x + lean(tp), y, z0 + tp * H), (x + lean(tp), y, z0 + (tp + 0.006) * H), 0.019 * H, seg=10)
    B.blob("flame", (x + lean(0.84), y - 0.02 * H, z0 + 0.842 * H), 0.0075 * H, rng, squash=(0.75, 0.75, 1.5), rough=0.0)
    # 塔腰风廊：一列透黑的小洞（像针脚），给巨大感
    for i in range(13):
        t = 0.36 + i * 0.021
        if i in (4, 9):
            continue
        r = radius(t)
        B.box("dark_in", (r * 0.42, r * 0.3, 0.0075 * H), (x + lean(t) - r * 0.15, y - r * 0.95, z0 + t * H))
    # 塔脚石座
    B.cyl("wax", (x, y, z0 - 0.02 * H), (x + lean(0.07), y, z0 + 0.07 * H), 0.11 * H, seg=12, r2=0.05 * H, tint=0.45)

    # 线：从针身拉向四周山头。和主角的引线是同一种东西：绷紧的发亮，断了的是黑的
    lr = 0.0019 * H
    def P(t):
        return Vector((x + lean(t), y, z0 + t * H))
    for (t, dx, dz) in ((0.80, -1.3, 0.02), (0.80, 0.9, 0.10), (0.62, -1.3, 0.12)):
        B.cyl("thread_taut", P(t), (x + dx * H, y - 0.05 * H, z0 + dz * H), lr, seg=4)
    # 断线：垂下来，线头散着
    for (t, dx, drop) in ((0.72, 0.10, 0.30), (0.50, -0.09, 0.26)):
        pts = [P(t) + Vector((dx * H * u, -0.03 * H, -(drop * u ** 0.6 + 0.02 * math.sin(u * 6)) * H)) for u in [i / 14 for i in range(15)]]
        for p0, p1 in zip(pts, pts[1:]):
            B.cyl("thread", p0, p1, lr * 1.5, seg=4)
    # 断开的灯骨环：悬在针身周围，各缺一段、各有倾角
    for (t, rr, a0, a1, tilt) in ((0.52, 0.085, 30, 170, 0.25), (0.40, 0.12, 200, 300, -0.15)):
        c = P(t)
        prev = None
        for a in range(a0, a1 + 1, 6):
            th = math.radians(a)
            p = c + Vector((rr * H * math.cos(th), rr * H * math.sin(th), rr * H * math.cos(th) * tilt))
            if prev is not None:
                B.cyl("wax", prev, p, 0.0050 * H * (0.5 + 0.5 * math.sin(math.radians((a - a0) * 180 / max(1, a1 - a0)))) + 0.002 * H, seg=5, tint=0.8)
            prev = p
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

    # ---- 中景：寄居巷顺着崖往谷里跌下去的几栋（只露屋顶和上层，一栋比一栋低、远）
    kit.house(B, 2.2, 4.6, 13.0, rng, stilt=5.0, floors=(2.2, 2.3), decay=0.7, lit=(False, False),
              ground=-11.5, props=False, door=False, balcony=False, light_out=lights)
    kit.house(B, -2.4, 4.2, 22.0, rng, stilt=6.0, floors=(2.1, 2.4), decay=0.5, lit=(False, False),
              ground=-14.6, props=False, door=False, light_out=lights)
    kit.house(B, 3.4, 4.4, 32.0, rng, stilt=6.0, floors=(2.2, 2.2), decay=0.8, lit=(False, False),
              ground=-15.2, props=False, door=False, balcony=False, light_out=lights)
    # ---- 前景：右下一根歪灯杆挂着没点的灯笼，压住右下角
    B.beam("wood_old", (9.6, -6.0, -1.5), (9.2, -6.0, 3.4), 0.16)
    B.beam("wood_old", (9.25, -6.0, 3.1), (7.9, -6.0, 3.35), 0.09)
    kit.lantern(B, 8.0, -6.0, 3.3, rng)
    kit.chest(B, 9.3, -6.3, -0.6, rng, w=1.0, d=0.6, h=0.6)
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
    B2 = kit.Builder("ridges")
    # 河谷是个“V”：左坡从主楼后面往右下跌，对岸的坡往右上爬，谷底坐雾；后面再垫一道缓肩
    terrace_hill(B2, village, 880, [(180, 236), (300, 224), (400, 233), (520, 222), (700, 228)], rng,
                 clusters=((330, 2, 8, 14, 1), (480, 2, 6, 12, 1)), s_rng=(0.03, 0.042))
    terrace_hill(B2, village, 620, [(250, 286), (330, 268), (420, 246), (520, 226), (700, 214)], rng,
                 clusters=((450, 4, 12, 14, 1.5), (500, 7, 7, 12, 1.5), (385, 3, 5, 9, 1)), s_rng=(0.04, 0.055))
    terrace_hill(B2, village, 400, [(120, 204), (240, 218), (320, 246), (400, 278), (470, 300)], rng,
                 clusters=((268, 6, 10, 11, 2), (322, 6, 6, 9, 1.5)), s_rng=(0.045, 0.065))

    def mk(n, px_rng, w_rng, h_rng, p_rng):
        out = []
        for _ in range(n):
            out.append((rng.uniform(*px_rng), rng.uniform(*w_rng), rng.uniform(*h_rng), rng.uniform(*p_rng), rng.uniform(-0.3, 0.3)))
        return out
    # 近：梯田坡后面的缓肩；中：峰丛（连座、密）；远：峰林（孤峰、疏，谷里坐雾）
    karst_ridge(B2, 1000, 216, mk(6, (200, 700), (40, 80), (6, 14), (1.6, 2.2)), rng, base_rows=8)
    karst_ridge(B2, 1500, 208, mk(10, (180, 700), (12, 24), (14, 30), (2.4, 3.4)) + mk(3, (200, 700), (6, 9), (22, 34), (1.2, 1.5)),
                rng, base_rows=14)
    karst_ridge(B2, 2400, 198, mk(9, (150, 700), (10, 18), (20, 42), (2.8, 3.8)) + mk(3, (150, 700), (5, 8), (28, 48), (1.2, 1.5)),
                rng, base_rows=12)
    karst_ridge(B2, 3600, 188, mk(8, (120, 700), (8, 14), (22, 52), (3.0, 4.0)), rng, base_rows=9)
    karst_ridge(B2, 5400, 180, mk(7, (100, 700), (7, 11), (20, 58), (3.2, 4.2)), rng, base_rows=6)
    tower = kit.Builder("tower")
    Dt = 8000
    xt, yt, zb = sp(Dt, 462, 218)
    _, _, ztop = sp(Dt, 462, 52)
    needle_tower(tower, xt, yt, zb, ztop - zb, rng)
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
    crop = os.environ.get("CROP")        # "x0,y0,x1,y1"（0–1，y 从上往下）：只渲染画面的一块，用来出局部特写
    if crop:
        x0, y0, x1, y1 = (float(v) for v in crop.split(","))
        sc.render.use_border = True
        sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = x0, x1
        sc.render.border_min_y, sc.render.border_max_y = 1 - y1, 1 - y0
    bpy.ops.render.render(write_still=True)
    bpy.ops.wm.save_as_mainfile(filepath=out.rsplit(".", 1)[0] + ".blend")


if __name__ == "__main__":
    main()
