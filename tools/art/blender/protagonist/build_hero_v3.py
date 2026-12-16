"""主角「无面送行人」0 死裸影 v3 模型（12-16）：纯黑、清瘦、站直、无脸、什么都不戴，右手一把长直刀。

造型来源：制作人 12-16 给的参考图（雨里残檐下那个垂长影、提长刀的黑色人形）+ Gemini 设计稿 d003 方案 A（垂摆静影）
+ 本机 Qwen 三视图 c005。第一、二轮那些带帽子、绳圈、墨尾的方案都作废（改作敌人备选）。

  blender -b --factory-startup --python build_hero_v3.py -- <输出目录> [--no-render]

产出：
  hero_v3.glb        模型 + 骨架（骨头名就是 anim/planar_pose.py 的关节语义名，RigSpec 见 hero_v3_rig.json）
  hero_v3.blend      方便以后改
  review_*.png       模型审阅图：正 / 右侧 / 背 / 四分之三、灯下 / 离灯、60px 侧面剪影（不进仓，拼成 hero_v3_review.png）
尺寸：身高 1.75 m（游戏里 60 px），朝 +X，上 +Z，右手（握刀、靠镜头那侧）在 -Y。

对 docs/08：肩宽（含手臂）约 14 px（§3.4 要 13–15 px）；全身约 1,450 面（§7.2 要 1,000–2,000）；
常态不镂空，胸口与双臂网格、骨骼完整；右小臂缠线只是材质 hero_thread（§3.4、§7.2）。
不做平涂纯黑（制作人 12-16）：灯下实、边缘锐、暖色轮廓光，离灯只去掉轮廓光、黑里偏冷，主体仍是深墨（V≈0.4–0.7），
不用墨洇边（那是洇影敌人的语言）。灯下 / 离灯的分级在游戏 shader 里做，这里的材质只负责能接住轮廓光。
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "hero_v3_out")
RENDER = "--no-render" not in argv
os.makedirs(OUT, exist_ok=True)

# ---------------- 尺寸（米） ----------------
H = 1.75
HEAD_C = Vector((0.014, 0.0, 1.652))     # 头心，略往前（低头）
HEAD_R = (0.086, 0.077, 0.097)            # 前后、左右、上下半径：小而略长的圆头（三视图 c005-3：宽 0.155 m、高 0.19 m）
NECK = (Vector((-0.004, 0, 1.49)), Vector((0.008, 0, 1.575)), 0.036)
SHOULDER_Z = 1.395
SHOULDER_HALF = 0.150                     # 肩关节；含手臂的肩宽约 0.36 m：清瘦、垂肩
HIP_Z, HIP_HALF = 0.90, 0.070
HEM_Z = 0.42                              # 长影下摆到小腿肚（距地 0.42 m ≈ 14 px）

# 长影（身体本身的垂形，不是衣服）：从肩到下摆的截面，(高度, 前后半径, 左右半径, 前后偏移)
# 量自三视图 c005-3：侧面很薄、正面从胸往下摆微微放开（A 字），下摆最后几厘米往里收一点，边缘干净
COLUMN = [
    (1.535, 0.038, 0.038, -0.004),       # 颈根
    (1.510, 0.056, 0.074, -0.005),       # 垂肩：从颈往两边慢慢斜下去，不做方肩
    (1.485, 0.074, 0.108, -0.006),
    (1.455, 0.088, 0.134, -0.008),
    (1.420, 0.097, 0.150, -0.008),       # 肩头（手臂从这下面出来）
    (1.370, 0.101, 0.146, -0.006),
    (1.280, 0.104, 0.134, -0.004),       # 胸：腋下以下手臂占了外沿，躯干收窄
    (1.100, 0.098, 0.130, 0.000),        # 腰：不勒细，顺下来
    (0.900, 0.102, 0.140, 0.004),        # 胯
    (0.700, 0.104, 0.148, 0.008),
    (0.500, 0.102, 0.155, 0.010),
    (0.445, 0.099, 0.154, 0.010),
    (HEM_Z, 0.092, 0.146, 0.010),        # 下摆边：往里收一点
]

# 关节（静止姿势：手臂自然下垂，刀斜指前下方）
J = {
    "root": Vector((0, 0, 0)),
    "spine": Vector((0, 0, 0.95)), "chest": Vector((0, 0, 1.22)), "neck": Vector((0, 0, 1.47)),
    "head": Vector((0.004, 0, 1.56)), "head_top": Vector((0.03, 0, 1.75)),
    # 右（靠镜头，握刀）在 -Y
    "sh_n": Vector((0.0, -SHOULDER_HALF, SHOULDER_Z)), "el_n": Vector((0.012, -0.172, 1.15)),
    "wr_n": Vector((0.055, -0.176, 0.895)), "hd_n": Vector((0.10, -0.176, 0.80)),
    "sh_f": Vector((0.0, SHOULDER_HALF, SHOULDER_Z)), "el_f": Vector((-0.004, 0.172, 1.15)),
    "wr_f": Vector((0.0, 0.176, 0.885)), "hd_f": Vector((0.012, 0.172, 0.74)),
    "hip_n": Vector((0, -HIP_HALF, HIP_Z)), "kn_n": Vector((0.012, -0.060, 0.48)),
    "an_n": Vector((0.0, -0.058, 0.075)), "toe_n": Vector((0.16, -0.062, 0.02)),
    "hip_f": Vector((0, HIP_HALF, HIP_Z)), "kn_f": Vector((-0.004, 0.060, 0.48)),
    "an_f": Vector((-0.03, 0.058, 0.075)), "toe_f": Vector((0.13, 0.062, 0.02)),
}

# 刀：总长 1.17 m（柄 0.20 + 刃 0.96），刃宽 3.2 cm，直背单刃，末段斜切刀尖，极薄小横挡
BLADE = dict(grip=0.20, length=0.96, width=0.032, spine=0.007, tip=0.12, guard=(0.012, 0.050, 0.020))
SWORD_DEG = -48.0        # 静止时刀在侧视画面里的角度（0 = 朝前，-90 = 朝下）


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat_black():
    """不是平涂纯黑（制作人 12-16）：深墨色、半哑光，能接住灯的轮廓光；灯下实、边缘锐，离灯靠游戏里的分级变淡变冷。
    不做墨洇的边（那是洇影敌人的语言），边缘就是干净的形体边。"""
    m = bpy.data.materials.new("hero_black")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.014, 0.014, 0.017, 1)
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.35
    if "Sheen Weight" in b.inputs:            # 掠射角多吃一点光：轮廓光更利落
        b.inputs["Sheen Weight"].default_value = 0.25
        b.inputs["Sheen Roughness"].default_value = 0.3
    return m


def mat_blade():
    m = bpy.data.materials.new("hero_blade")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.020, 0.021, 0.024, 1)
    b.inputs["Metallic"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.38
    return m


def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def loft(name, rings, segs=28, cap_top=True, cap_bot=True):
    """rings: [(z, rx, ry, dx)]，从上到下。椭圆截面放样。"""
    bm = bmesh.new()
    loops = []
    for z, rx, ry, dx in rings:
        loop = []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            loop.append(bm.verts.new((dx + rx * math.cos(a), ry * math.sin(a), z)))
        loops.append(loop)
    for a, b in zip(loops, loops[1:]):
        for i in range(segs):
            bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    if cap_top:
        bm.faces.new(list(reversed(loops[0])))
    if cap_bot:
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm)


def limb(name, pts, radii, segs=14):
    """沿折线放样的圆管（手臂、腿），两端封口。"""
    bm = bmesh.new()
    loops = []
    for k, (p, r) in enumerate(zip(pts, radii)):
        if k == 0:
            d = (pts[1] - pts[0]).normalized()
        elif k == len(pts) - 1:
            d = (pts[-1] - pts[-2]).normalized()
        else:
            d = ((pts[k] - pts[k - 1]).normalized() + (pts[k + 1] - pts[k]).normalized()).normalized()
        u = d.orthogonal().normalized()
        v = d.cross(u).normalized()
        loops.append([bm.verts.new(p + r * (math.cos(2 * math.pi * i / segs) * u + math.sin(2 * math.pi * i / segs) * v)) for i in range(segs)])
    for a, b in zip(loops, loops[1:]):
        for i in range(segs):
            bm.faces.new((a[i], a[(i + 1) % segs], b[(i + 1) % segs], b[i]))
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return new_obj(name, bm)


def head():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=18, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        # 后脑稍圆、下巴收：上半略大，下半往前收一点
        sx = HEAD_R[0] * (1.0 if x < 0 else 0.96)
        sz = HEAD_R[2] * (1.0 if z > 0 else 0.92)
        v.co = Vector((x * sx + (0.012 * (z < 0) * (1 + z)), y * HEAD_R[1], z * sz))
    bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-10), 3, "Y"))  # 低头 10°
    bmesh.ops.translate(bm, verts=bm.verts, vec=HEAD_C)
    return new_obj("head", bm)


def ball(name, c, r):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2])) + c
    return new_obj(name, bm)


def hand(name, wrist, tip, r=0.030):
    """手：一个扁的连指块，握刀那只稍收拢。"""
    return limb(name, [wrist, wrist.lerp(tip, 0.55), tip], [r * 0.95, r * 1.05, r * 0.6], segs=10)


def blade(hand_pt):
    """直刀：在侧视平面（XZ）里斜指前下方。局部坐标：沿刀身 +X，刃口朝 -Z（朝下），厚度沿 Y。"""
    g, L, w, t, tip = BLADE["grip"], BLADE["length"], BLADE["width"], BLADE["spine"], BLADE["tip"]
    bm = bmesh.new()

    def box(x0, x1, z0, z1, y):
        vs = [bm.verts.new((x, yy, z)) for x in (x0, x1) for yy in (-y, y) for z in (z0, z1)]
        bmesh.ops.convex_hull(bm, input=vs)

    # 柄（握点在柄中间）
    box(-g * 0.55, g * 0.45, -0.014, 0.014, 0.013)
    # 极薄小横挡
    gx, gh, gw = BLADE["guard"]
    box(g * 0.45, g * 0.45 + gx, -gh * 0.6, gh * 0.4, gw * 0.5)
    # 刃：直背（上沿 z=+w/2 处一条直线）、刃口在下，末段斜切成尖
    x0 = g * 0.45 + gx
    x1 = x0 + L
    prof = [(x0, w * 0.5), (x1, w * 0.5), (x1 - tip, -w * 0.5), (x0, -w * 0.5)]   # 刀背直到尖，刃口斜上去
    top = [bm.verts.new((x, -t * 0.5, z)) for x, z in prof]
    bot = [bm.verts.new((x, t * 0.5, z)) for x, z in prof]
    # 刃口磨薄：刃口那条边厚度收成 0
    for v in (top[2], top[3], bot[2], bot[3]):
        v.co.y *= 0.15
    bm.faces.new(top)
    bm.faces.new(list(reversed(bot)))
    for i in range(4):
        bm.faces.new((top[i], top[(i + 1) % 4], bot[(i + 1) % 4], bot[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = new_obj("sword", bm)
    ob.matrix_world = Matrix.Translation(hand_pt) @ Matrix.Rotation(math.radians(SWORD_DEG), 4, "Y").inverted()
    return ob


def build_body():
    parts = {}
    parts["column"] = loft("column", COLUMN, segs=32)
    parts["head"] = head()
    parts["neck"] = limb("neck", [NECK[0], NECK[1]], [NECK[2], NECK[2] * 0.9])
    for s in ("n", "f"):
        parts["shoulder_" + s] = ball("shoulder_" + s, J["sh_" + s] + Vector((0, 0, 0.005)), (0.050, 0.044, 0.046))
        parts["arm_" + s] = limb("arm_" + s, [J["sh_" + s] + Vector((0, 0, 0.01)), J["el_" + s], J["wr_" + s]],
                                 [0.040, 0.032, 0.026])
        parts["hand_" + s] = hand("hand_" + s, J["wr_" + s], J["hd_" + s])
        parts["leg_" + s] = limb("leg_" + s, [J["hip_" + s], J["kn_" + s], J["an_" + s]], [0.050, 0.036, 0.028])
        parts["foot_" + s] = limb("foot_" + s, [J["an_" + s] + Vector((-0.04, 0, 0.0)), J["toe_" + s]], [0.034, 0.020], segs=10)
    return parts


def build_armature():
    arm = bpy.data.armatures.new("hero_rig")
    ob = bpy.data.objects.new("hero_rig", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones

    def bone(name, head, tail, parent=None, connect=False):
        b = eb.new(name)
        b.head, b.tail = head, tail
        b.roll = 0.0
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    bone("root", Vector((0, 0, 0)), Vector((0, 0, 0.25)))
    bone("spine", J["spine"], J["chest"], "root")
    bone("chest", J["chest"], J["neck"], "spine", True)
    bone("neck", J["neck"], J["head"], "chest", True)
    bone("head", J["head"], J["head_top"], "neck", True)
    for s in ("n", "f"):
        bone("uarm_" + s, J["sh_" + s], J["el_" + s], "chest")
        bone("farm_" + s, J["el_" + s], J["wr_" + s], "uarm_" + s, True)
        bone("hand_" + s, J["wr_" + s], J["hd_" + s], "farm_" + s, True)
        bone("thigh_" + s, J["hip_" + s], J["kn_" + s], "spine")
        bone("shin_" + s, J["kn_" + s], J["an_" + s], "thigh_" + s, True)
        bone("foot_" + s, J["an_" + s], J["toe_" + s], "shin_" + s, True)
    grip = J["hd_n"]
    d = Vector((math.cos(math.radians(SWORD_DEG)), 0, math.sin(math.radians(SWORD_DEG))))
    bone("sword", grip, grip + d * 0.5, "hand_n")
    # 统一骨头的滚转：每根骨头的局部 X 轴都朝世界 ±Y（左右），绕局部 X 转就是在侧视平面里前后摆
    for b in eb:
        dvec = (b.tail - b.head).normalized()
        z = dvec.cross(Vector((0, 1, 0)))
        if z.length > 1e-4:
            b.align_roll(z.normalized())
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.dot(ab))))
    return (p - (a + ab * t)).length


def skin(ob, rig, allowed):
    """按到骨头线段的距离分权重，只在 allowed 这几根骨头里分（避免手臂吃到身体的权重）。"""
    bones = {b.name: (rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local) for b in rig.data.bones}
    for name in allowed:
        ob.vertex_groups.new(name=name)
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        ds = sorted(((seg_dist(p, *bones[n]), n) for n in allowed))
        ws = [(1.0 / max(d, 0.005) ** 4, n) for d, n in ds[:2]]
        tot = sum(w for w, _ in ws)
        for w, n in ws:
            ob.vertex_groups[n].add([v.index], w / tot, "REPLACE")
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    ob.parent = rig


def column_skin(ob, rig):
    """长影：上半跟脊柱和胸；胯以下渐渐分一部分给两条大腿（两腿各一半，不按左右劈开），
    迈步时整片下摆跟着两腿的平均方向轻轻摆，不会裂成两半；腿顶到前面就是长影被膝盖顶出一个包。"""
    for n in ("spine", "chest", "thigh_n", "thigh_f"):
        ob.vertex_groups.new(name=n)
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        legw = 0.6 * max(0.0, min(1.0, (0.95 - p.z) / 0.50))   # 胯以下渐渐分给腿，到下摆最多 0.6
        chest = max(0.0, min(1.0, (p.z - 1.20) / 0.15))
        body = 1.0 - legw
        ob.vertex_groups["spine"].add([v.index], body * (1 - chest), "REPLACE")
        ob.vertex_groups["chest"].add([v.index], body * chest, "REPLACE")
        ob.vertex_groups["thigh_n"].add([v.index], legw * 0.5, "REPLACE")
        ob.vertex_groups["thigh_f"].add([v.index], legw * 0.5, "REPLACE")
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = rig
    ob.parent = rig


def build():
    clear()
    black, steel = mat_black(), mat_blade()
    parts = build_body()
    sw = blade(J["hd_n"])
    rig = build_armature()
    for k, ob in parts.items():
        ob.data.materials.append(black)
        for p in ob.data.polygons:
            p.use_smooth = True
    sw.data.materials.append(steel)
    # 蒙皮
    column_skin(parts["column"], rig)
    skin(parts["head"], rig, ["head"])
    skin(parts["neck"], rig, ["neck", "head"])
    for s in ("n", "f"):
        skin(parts["shoulder_" + s], rig, ["chest", "uarm_" + s])
        skin(parts["arm_" + s], rig, ["uarm_" + s, "farm_" + s])
        skin(parts["hand_" + s], rig, ["hand_" + s])
        skin(parts["leg_" + s], rig, ["thigh_" + s, "shin_" + s])
        skin(parts["foot_" + s], rig, ["foot_" + s])
    skin(sw, rig, ["sword"])
    # 右小臂缠线：只留材质 ID（docs/08 §3.4、§7.2），形体不变；同样是黑，稍亮一点的高光，近看、受光时才看得出缠痕。
    # 挥刀闪亮、散线、影屑都交给 Godot VFX。
    thread = mat_black()
    thread.name = "hero_thread"
    thread.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32
    arm = parts["arm_n"]
    arm.data.materials.append(thread)
    zlo, zhi = J["wr_n"].z, J["el_n"].z
    for p in arm.data.polygons:
        if zlo - 0.01 <= p.center.z <= zhi - 0.02:
            p.material_index = 1
    # 身体合成一个网格（顶点组按骨头名合并），刀单独一个，方便以后换刀、藏刀
    bpy.ops.object.select_all(action="DESELECT")
    objs = list(parts.values())
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts["column"]
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = body.data.name = "hero_body"
    for m in list(body.modifiers)[1:]:
        body.modifiers.remove(m)
    rig_spec = {
        "armature": "hero_rig",
        "bones": {j: j for j in ["root", "spine", "chest", "neck", "head", "uarm_n", "farm_n", "hand_n", "sword",
                                 "uarm_f", "farm_f", "hand_f", "thigh_n", "shin_n", "foot_n", "thigh_f", "shin_f", "foot_f"]},
        "forward": [1, 0, 0], "up": [0, 0, 1],
        "说明": "n = 靠镜头的右侧（握刀手，在 -Y），f = 远侧。身高 1.75 m = 60 px。网格：hero_body（身体）、sword（刀）。",
    }
    with open(os.path.join(OUT, "hero_v3_rig.json"), "w", encoding="utf-8") as f:
        json.dump(rig_spec, f, ensure_ascii=False, indent=1)
    return rig, body, sw


def light(name, kind, energy, color, loc=None, rot=None, size=0.1):
    sc = bpy.context.scene
    ob = bpy.data.objects.new(name, bpy.data.lights.new(name, kind))
    ob.data.energy = energy
    ob.data.color = color
    if kind in ("POINT", "SPOT"):
        ob.data.shadow_soft_size = size
    if loc:
        ob.location = loc
    if rot:
        ob.rotation_euler = [math.radians(a) for a in rot]
    sc.collection.objects.link(ob)
    return ob


def review(rig):
    """审阅图。
    1) 正 / 右侧 / 背 / 四分之三：中性灰底、柔和主光 + 冷边缘光，看形体。
    2) 灯下 / 离灯（侧面）：同一个模型，演示「影子只在灯下有形」—— 灯下实、边缘锐、暖色轮廓光；离灯只剩冷的雨天光，发淡发冷。
       游戏里这层由分级 shader 做，这里只是给制作人看方向。
    3) 60 px 侧面：游戏比例下的剪影。"""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 64
    sc.cycles.device = "CPU"
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.1
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = 900, 1000

    def shoot(path, az):
        a = math.radians(az)
        d = Vector((math.sin(a), -math.cos(a), 0))
        cam.location = Vector((0, 0, 0.95)) + d * 6.0
        cam.rotation_euler = (math.radians(90), 0, math.atan2(d.x, -d.y))
        sc.render.filepath = os.path.join(OUT, path)
        bpy.ops.render.render(write_still=True)

    # 1) 看形体
    bg.inputs["Color"].default_value = (0.40, 0.42, 0.44, 1)
    bg.inputs["Strength"].default_value = 1.0
    ls = [light("key", "SUN", 2.2, (1, 1, 1), rot=(50, 0, -40)), light("rim", "SUN", 4.0, (0.82, 0.9, 1.0), rot=(70, 0, 160))]
    for name, az in (("front", 90), ("side", 0), ("back", -90), ("threequarter", 45)):
        shoot("review_%s.png" % name, az)
    for l in ls:
        bpy.data.objects.remove(l)

    # 2) 灯下：身后偏前一盏小油灯（暖），主角半边被勾出利落的暖边；环境是暗的雨夜
    bg.inputs["Color"].default_value = (0.20, 0.22, 0.25, 1)
    bg.inputs["Strength"].default_value = 0.55
    ls = [light("lamp", "POINT", 70.0, (1.0, 0.70, 0.36), loc=(-0.40, 0.95, 1.75), size=0.03),
          light("lamp2", "POINT", 28.0, (1.0, 0.74, 0.42), loc=(0.50, 0.95, 1.15), size=0.03),
          light("sky", "SUN", 0.35, (0.75, 0.82, 0.95), rot=(40, 0, 10))]
    shoot("review_lamp_near.png", 0)
    for l in ls:
        bpy.data.objects.remove(l)
    # 离灯：只有冷的雨天光，从上面漫下来，没有轮廓光
    bg.inputs["Color"].default_value = (0.30, 0.33, 0.37, 1)
    bg.inputs["Strength"].default_value = 0.8
    ls = [light("sky", "SUN", 1.4, (0.72, 0.80, 0.95), rot=(20, 0, 30))]
    shoot("review_lamp_far.png", 0)

    # 3) 60 px 侧面（离灯光照），按游戏比例
    sc.render.resolution_x, sc.render.resolution_y = 72, 72
    cam.data.ortho_scale = 72 / 60 * H
    cam.location = Vector((0.05, -6.0, 72 / 60 * H / 2 - 0.08))
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.cycles.samples = 16
    sc.render.filter_size = 0.01
    sc.render.filepath = os.path.join(OUT, "review_60px_side.png")
    bpy.ops.render.render(write_still=True)

rig, body, sw = build()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_v3.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hero_v3.glb"), export_format="GLB", use_selection=False,
                          export_skins=True, export_animations=False, export_apply=False)
if RENDER:
    review(rig)
print("[hero_v3] done", OUT)
