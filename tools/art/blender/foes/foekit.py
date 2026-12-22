"""《烛城》洇影（杂兵 / 精英）通用工具：程序化建模 + 骨架 + 关键帧动作 + 弹簧随动 + 烘游戏帧。

从濡墨鹤（tools/art/blender/ruomohe）抽出来的同一套做法，给 12-18 这一批新怪共用：
  · 网格用管子（tube / path）、墨丝（strand）、墨团（blob）攒，每个顶点自带骨骼权重，不靠自动权重；
  · 所有骨头只在侧视平面（XZ）里转：姿势 = {骨: 相对父骨转多少度}（画面逆时针为正），
    这样一条链上的世界角度 = 静止角度 + 沿链各节的增量之和，弹簧随动可以直接按 2D 算；
  · 动作 = 时间轴上的关键姿势，按缓动插值；软的部位（袖、墨绦、伞骨上的破布）挂弹簧，跟着身子甩；
  · 烘帧：Cycles 正交侧视、残亭决斗镜头的灯（duel_light，和濡墨鹤同款），205.714 px/m（主角 360px），
    只渲包围盒那一块；每帧记关键点、包围盒，交给 pack_foe.py 打成图集和判定表。
坐标：米，X 右、Z 上、Y 纵深（正 = 往画里）。怪一律面朝 -X（左），游戏里按朝向翻。
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, noise

PPM_DUEL = 205.714          # 残亭决斗镜头：主角 1.75 米 = 360px（濡墨鹤同款）
SIM_FPS = 60


# ---------------------------------------------------------------- 网格
def catmull(ctrl, n):
    m = len(ctrl)
    if m == 1:
        return [ctrl[0]] * n
    out = []
    for i in range(n):
        u = i / (n - 1) * (m - 1)
        k = min(int(u), m - 2)
        t = u - k
        p0, p1, p2, p3 = ctrl[max(k - 1, 0)], ctrl[k], ctrl[k + 1], ctrl[min(k + 2, m - 1)]
        out.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    return out


def blend_chain(chain, u, width=0.6):
    """chain: [(骨名, 该骨管到第几个控制点为止)]；交界 ±width 个控制点内线性过渡。"""
    prev_end = 0.0
    for idx, (name, end) in enumerate(chain):
        if u <= end or idx == len(chain) - 1:
            w = {name: 1.0}
            if idx > 0 and u - prev_end < width:
                t = 0.5 + 0.5 * (u - prev_end) / width
                w = {name: t, chain[idx - 1][0]: 1 - t}
            elif idx < len(chain) - 1 and end - u < width:
                t = 0.5 + 0.5 * (end - u) / width
                w = {name: t, chain[idx + 1][0]: 1 - t}
            return w
        prev_end = end
    return {chain[-1][0]: 1.0}


class Mesh:
    """攒顶点 / 面 / 材质号 / 骨骼权重。"""
    MATS = ["ink", "ink_edge", "ink_wet", "paper", "glint", "core"]

    def __init__(self):
        self.v, self.f, self.fm, self.w = [], [], [], []
        self.extra_bones = []      # 墨丝等自己挂的小骨：(名, 头, 尾, 父骨)

    def _mi(self, mat):
        return self.MATS.index(mat)

    def tube(self, pts, seg=8, mat="ink", weights=None, rough=0.0, seed=0.0, cap=(True, True), groove=0.0, up=(0, 1, 0)):
        """pts: [(x, y, z, rn, rs)]：rn = 侧视平面里的半径，rs = 纵深半径（rs 很小 = 一片布）。
        weights: 每个环一个 {骨: 权重}，或单个 dict。"""
        n = len(pts)
        base = len(self.v)
        S = Vector(up)
        for i, (x, y, z, rn, rs) in enumerate(pts):
            p = Vector((x, y, z))
            a = Vector(pts[max(i - 1, 0)][:3])
            b = Vector(pts[min(i + 1, n - 1)][:3])
            T = (b - a)
            T = T.normalized() if T.length > 1e-9 else Vector((0, 0, 1))
            s = (S - T * S.dot(T))
            s = s.normalized() if s.length > 1e-6 else Vector((1, 0, 0))
            N = T.cross(s)
            w = weights[i] if isinstance(weights, list) else weights
            for j in range(seg):
                th = 2 * math.pi * j / seg
                k = 1.0
                if rough:
                    k += rough * noise.noise(Vector((x * 9 + seed, z * 9 + j * 1.9, y * 9 + seed * 3)))
                if groove:
                    k += groove * math.sin(j * 2.6 + seed) * (0.6 + 0.4 * noise.noise(Vector((z * 4, j, seed))))
                self.v.append(p + N * (math.cos(th) * rn * k) + s * (math.sin(th) * rs * k))
                self.w.append(w)
        mi = self._mi(mat)
        for i in range(n - 1):
            for j in range(seg):
                q = base + i * seg + j
                r = base + i * seg + (j + 1) % seg
                self.f.append((q, r, r + seg, q + seg))
                self.fm.append(mi)
        if cap[0]:
            self.f.append(tuple(base + j for j in reversed(range(seg))))
            self.fm.append(mi)
        if cap[1]:
            self.f.append(tuple(base + (n - 1) * seg + j for j in range(seg)))
            self.fm.append(mi)

    def path(self, ctrl, n, seg=8, mat="ink", chain=None, weights=None, **kw):
        """ctrl: [(x, y, z, rn, rs)] 控制点（Catmull-Rom 重采样成 n 环）；chain: [(骨, 管到第几个控制点)]。"""
        pts = catmull(ctrl, n)
        if chain:
            m = len(ctrl) - 1
            ws = [blend_chain(chain, i / (n - 1) * m) for i in range(n)]
        else:
            ws = weights
        self.tube(pts, seg=seg, mat=mat, weights=ws, **kw)

    def strand(self, start, length, r0, bone, rng, sway=0.02, seg=4, bead=False, mat="ink_edge", lean=0.0, n=6, own_bone=True):
        """一缕往下滴的墨丝：上粗下尖、略弯；bead 末端坠一滴。own_bone：自己挂一根小骨（做动作时按重力垂）。"""
        x, y, z = start
        ph = rng.uniform(0, 6.28)
        pts = []
        for i in range(n):
            t = i / (n - 1)
            r = r0 * (1 - t ** 2.2) ** 0.6 + 0.0025
            if bead and i == n - 2:
                r = r0 * 0.8
            pts.append((x + lean * t * length + sway * math.sin(ph + t * 3.3) * t, y + sway * 0.5 * math.cos(ph + t * 2.1) * t,
                        z - length * t, r, r * 0.8))
        if own_bone:
            name = "drip%02d" % len(self.extra_bones)
            self.extra_bones.append((name, (x, y, z), (x + lean * length, y, z - length), bone))
            w = {name: 1.0}
        else:
            w = {bone: 1.0}
        self.tube(pts, seg=seg, mat=mat, weights=w)

    def blob(self, c, r, bone, rng, mat="ink", squash=(1, 1, 1), rough=0.25, rings=5, seg=8):
        base = len(self.v)
        w = bone if isinstance(bone, dict) else {bone: 1.0}
        for i in range(rings + 1):
            phi = math.pi * i / rings
            for j in range(seg):
                th = 2 * math.pi * j / seg
                k = 1 + rough * noise.noise(Vector((c[0] * 5 + math.cos(th) * 1.7 + rng.random() * 0.3, c[2] * 5 + phi, j * 0.7)))
                self.v.append(Vector(c) + Vector((math.sin(phi) * math.cos(th) * r * squash[0] * k,
                                                  math.sin(phi) * math.sin(th) * r * squash[1] * k,
                                                  math.cos(phi) * r * squash[2] * k)))
                self.w.append(w)
        mi = self._mi(mat)
        for i in range(rings):
            for j in range(seg):
                a = base + i * seg + j
                b = base + i * seg + (j + 1) % seg
                self.f.append((a, b, b + seg, a + seg))
                self.fm.append(mi)

    def slab(self, pts, seg=12, mat="ink", weights=None, sq=0.22, rough=0.0, seed=0.0):
        """硬东西（箱笼、门板、担子、伞柄）：截面是圆角矩形的管子，棱是倒过角的，不出现直角色块。
        pts: [(x, y, z, 半宽(侧视平面), 半厚(纵深))]；sq：圆角占半边的比例（0 = 菱形 … 0.5 = 椭圆）。"""
        n = len(pts)
        base = len(self.v)
        S = Vector((0, 1, 0))
        for i, (x, y, z, hw, hd) in enumerate(pts):
            p = Vector((x, y, z))
            a = Vector(pts[max(i - 1, 0)][:3])
            b = Vector(pts[min(i + 1, n - 1)][:3])
            T = (b - a)
            T = T.normalized() if T.length > 1e-9 else Vector((0, 0, 1))
            s = (S - T * S.dot(T))
            s = s.normalized() if s.length > 1e-6 else Vector((1, 0, 0))
            N = T.cross(s)
            w = weights[i] if isinstance(weights, list) else weights
            for j in range(seg):
                th = 2 * math.pi * (j + 0.5) / seg
                c, si = math.cos(th), math.sin(th)
                # 圆角矩形：超椭圆 |c|^p + |s|^p = 1，p 大 = 方
                pw = 2.0 / max(sq, 0.02)
                k = (abs(c) ** pw + abs(si) ** pw) ** (-1.0 / pw)
                kk = 1.0 + (rough * noise.noise(Vector((x * 7 + seed, z * 7 + j, y * 7))) if rough else 0.0)
                self.v.append(p + N * (c * k * hw * kk) + s * (si * k * hd * kk))
                self.w.append(w)
        mi = self._mi(mat)
        for i in range(n - 1):
            for j in range(seg):
                q = base + i * seg + j
                r = base + i * seg + (j + 1) % seg
                self.f.append((q, r, r + seg, q + seg))
                self.fm.append(mi)
        self.f.append(tuple(base + j for j in reversed(range(seg))))
        self.fm.append(mi)
        self.f.append(tuple(base + (n - 1) * seg + j for j in range(seg)))
        self.fm.append(mi)


# ---------------------------------------------------------------- 材质 / 场景 / 灯
INK_SPEC = {
    # 明度按 docs/08 §2.1：洇影主体 0.4–1.4、晕边 1.8–2.8、眼/核微光 6.5–8.0
    "ink":      dict(base=(0.0045, 0.0050, 0.0062), rough=0.38),
    "ink_edge": dict(base=(0.010, 0.011, 0.014), rough=0.6),
    "ink_wet":  dict(base=(0.003, 0.0035, 0.0045), rough=0.08),
    "paper":    dict(base=(0.055, 0.054, 0.050), rough=0.8),      # 封条、灯纸残片：洇过墨的旧纸（压到晕边那档）
    "glint":    dict(base=(0.20, 0.21, 0.22), rough=0.2),
    "core":     dict(base=(0.30, 0.29, 0.26), rough=0.5, emit=(0.55, 0.52, 0.45), emit_s=0.6),
}


def make_materials(prefix):
    out = {}
    for name, s in INK_SPEC.items():
        m = bpy.data.materials.new(prefix + "_" + name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*s["base"], 1)
        b.inputs["Roughness"].default_value = s["rough"]
        if "emit" in s:
            b.inputs["Emission Color"].default_value = (*s["emit"], 1)
            b.inputs["Emission Strength"].default_value = s["emit_s"]
        out[name] = m
    return out


def new_scene(samples=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = int(samples or os.environ.get("SAMPLES", "16"))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.filter_width = 1.5
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.color_depth = "16"
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.26, 0.28, 0.31, 1)
    bg.inputs["Strength"].default_value = 0.85
    for name, rot, e, col, ang in (("rim", (math.radians(-60), 0, math.radians(200)), 1.2, (0.75, 0.8, 0.9), 0.2),
                                   ("top", (math.radians(18), math.radians(-10), 0), 2.6, (0.8, 0.86, 0.95), 0.6)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy, ld.color, ld.angle = e, col, ang
        o = bpy.data.objects.new(name, ld)
        o.rotation_euler = rot
        sc.collection.objects.link(o)
    return sc


def ortho_camera(sc, view, ppm, yaw=0.0, pitch=0.0):
    """view = (x0, x1, z0, z1) 米；正交侧视（从 -Y 往里看）。ortho_scale 管长边。"""
    x0, x1, z0, z1 = view
    w, h = x1 - x0, z1 - z0
    cd = bpy.data.cameras.new("cam")
    cd.type = "ORTHO"
    cd.ortho_scale = max(w, h)
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    center = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * 30
    cam.location = center + d
    cam.rotation_euler = (math.radians(90) - pitch, 0, yaw)
    sc.render.resolution_x, sc.render.resolution_y = round(w * ppm), round(h * ppm)
    sc.render.resolution_percentage = 100
    return cam


def render(sc, path):
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- 骨架
def build(M, bones, name, stretch=(), col=None):
    """M: Mesh；bones: {名: (头, 尾, 父)}。返回 (网格对象, 骨架对象)。"""
    col = col or bpy.context.scene.collection
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in M.v], [], M.f)
    mats = make_materials(name)
    for n in Mesh.MATS:
        me.materials.append(mats[n])
    me.polygons.foreach_set("material_index", M.fm)
    for p in me.polygons:
        p.use_smooth = True
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    ad = bpy.data.armatures.new(name + "_rig")
    arm = bpy.data.objects.new(name + "_rig", ad)
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    allb = dict(bones)
    for (bn, h, t, parent) in M.extra_bones:
        allb[bn] = (h, t, parent)
    for bn, (h, t, parent) in allb.items():
        eb = ad.edit_bones.new(bn)
        eb.head, eb.tail = h, t
    for bn, (h, t, parent) in allb.items():
        if parent:
            eb = ad.edit_bones[bn]
            eb.parent = ad.edit_bones[parent]
            eb.use_connect = False
            if parent in stretch:
                eb.inherit_scale = "NONE"
    bpy.ops.object.mode_set(mode="OBJECT")
    groups = {n: ob.vertex_groups.new(name=n) for n in allb}
    for i, w in enumerate(M.w):
        tot = sum(w.values())
        for n, val in w.items():
            groups[n].add([i], val / tot, "REPLACE")
    ob.parent = arm
    mod = ob.modifiers.new("rig", "ARMATURE")
    mod.object = arm
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob, arm, allb


def rest_angle(allb, bn):
    h, t, _ = allb[bn]
    return math.degrees(math.atan2(t[2] - h[2], t[0] - h[0]))


def ancestors(allb, bn):
    out = []
    p = allb[bn][2]
    while p:
        out.append(p)
        p = allb[p][2]
    return out


class Poser:
    """姿势 = {骨: 度 或 (度, 拉长倍数)}；"root" 另有 root_xz=(dx, dz) 和 root_rot（整体转，度）。"""

    def __init__(self, arm, allb, stretch=()):
        self.arm, self.allb, self.stretch = arm, allb, stretch
        self.rest = {bn: arm.pose.bones[bn].bone.matrix_local.to_3x3() for bn in allb}
        self.root = [bn for bn, v in allb.items() if not v[2]]

    def apply(self, ang, root_xz=(0.0, 0.0), root_rot=0.0, scales=None):
        scales = scales or {}
        for bn in self.allb:
            pb = self.arm.pose.bones[bn]
            deg = ang.get(bn, 0.0) + (root_rot if bn in self.root else 0.0)
            r = self.rest[bn]
            q = (r.inverted() @ Matrix.Rotation(math.radians(-deg), 3, "Y") @ r).to_quaternion()
            pb.rotation_quaternion = q
            s = scales.get(bn, 1.0)
            pb.scale = (1.0, s, 1.0)
            if bn in self.root:
                # 根骨平移：世界 (dx, 0, dz) 换到骨的静止坐标
                pb.location = r.inverted() @ Vector((root_xz[0], 0.0, root_xz[1]))
            else:
                pb.location = (0, 0, 0)


# 注：Matrix.Rotation(θ, "Y") 在 XZ 平面里是顺时针（从 -Y 往里看），所以“画面逆时针为正”要取负号。


# ---------------------------------------------------------------- 动作
EASE = {
    "lin": lambda u: u,
    "io": lambda u: u * u * (3 - 2 * u),
    "in": lambda u: u * u * u,                 # 慢起快落（蓄力 → 出手）
    "out": lambda u: 1 - (1 - u) ** 3,         # 快出慢收（出手后的余势）
    "snap": lambda u: 1 - (1 - u) ** 5,        # 出手：几乎一下到位
    "hold": lambda u: 0.0,
    "back": lambda u: 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2,   # 过冲再回
}


def angdiff(a, b):
    return (a - b + 180.0) % 360.0 - 180.0


def sample_clip(clip, t):
    """clip["keys"]: [{t, pose{骨:度}, root(dx,dz), rot, scale{骨:倍}, ease}] → 这一刻的 (ang, root_xz, rot, scales)。
    每个 key 的 ease 管“从上一个 key 到它”的那一段。缺的骨按 0。"""
    keys = clip["keys"]
    if t <= keys[0]["t"]:
        k = keys[0]
        return dict(k["pose"]), tuple(k.get("root", (0, 0))), k.get("rot", 0.0), dict(k.get("scale", {}))
    for a, b in zip(keys, keys[1:]):
        if t <= b["t"]:
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            e = EASE[b.get("ease", "io")](u)
            names = set(a["pose"]) | set(b["pose"])
            ang = {n: a["pose"].get(n, 0.0) + angdiff(b["pose"].get(n, 0.0), a["pose"].get(n, 0.0)) * e for n in names}
            ra, rb = a.get("root", (0, 0)), b.get("root", (0, 0))
            root = (ra[0] + (rb[0] - ra[0]) * e, ra[1] + (rb[1] - ra[1]) * e)
            rot = a.get("rot", 0.0) + (b.get("rot", 0.0) - a.get("rot", 0.0)) * e
            sn = set(a.get("scale", {})) | set(b.get("scale", {}))
            sc = {n: a.get("scale", {}).get(n, 1.0) + (b.get("scale", {}).get(n, 1.0) - a.get("scale", {}).get(n, 1.0)) * e for n in sn}
            return ang, root, rot, sc
    k = keys[-1]
    return dict(k["pose"]), tuple(k.get("root", (0, 0))), k.get("rot", 0.0), dict(k.get("scale", {}))


class Springs:
    """软的骨链跟着身子甩：每节的世界角度是个阻尼弹簧，目标 = 关键姿势的世界角度往“垂下来”拉 g。
    根骨平移的加速度也会把它们甩起来（往前扑时袖子往后飘）。"""

    def __init__(self, allb, chains):
        self.allb = allb
        self.chains = chains            # [{"bones": [...], "hz": 1.6, "zeta": 0.35, "g": 0.5, "drag": 1.0}]
        self.th, self.om = {}, {}
        self.prev_root = None
        self.vel = Vector((0.0, 0.0))

    def world(self, ang, bn, root_rot):
        return rest_angle(self.allb, bn) + ang.get(bn, 0.0) + sum(ang.get(a, 0.0) for a in ancestors(self.allb, bn)) + root_rot

    def step(self, ang, root_xz, root_rot, dt, settle=False):
        rv = Vector(root_xz)
        if self.prev_root is None or settle:
            acc = Vector((0.0, 0.0))
            self.vel = Vector((0.0, 0.0))
        else:
            v = (rv - self.prev_root) / dt
            acc = (v - self.vel) / dt
            self.vel = v
        self.prev_root = rv
        out = dict(ang)
        for ch in self.chains:
            w0 = 2 * math.pi * ch.get("hz", 1.6)
            z = ch.get("zeta", 0.35)
            g = ch.get("g", 0.5)
            drag = ch.get("drag", 1.0)
            for bn in ch["bones"]:
                rigid = self.world(out, bn, root_rot)
                tgt = rigid + angdiff(-90.0, rigid) * g
                # 根加速度 → 往反方向甩（a 的侧向分量 / 长度）
                h, t, _ = self.allb[bn]
                L = max(math.dist(h, t), 0.05)
                d = math.radians(rigid)
                perp = Vector((-math.sin(d), math.cos(d)))
                tgt += math.degrees(-acc.dot(perp) * drag * 0.012 / L)
                if bn not in self.th or settle:
                    self.th[bn], self.om[bn] = tgt, 0.0
                else:
                    th = self.th[bn]
                    a = w0 * w0 * angdiff(tgt, th) - 2 * z * w0 * self.om[bn]
                    self.om[bn] += a * dt
                    self.th[bn] = th + self.om[bn] * dt
                lim = ch.get("limit", 75.0)
                self.th[bn] = rigid + max(-lim, min(lim, angdiff(self.th[bn], rigid)))
                out[bn] = ang.get(bn, 0.0) + angdiff(self.th[bn], rigid)
        return out


# ---------------------------------------------------------------- 烘帧
def keypoints(arm, KP):
    """KP: {名: (骨, 0..1 沿骨的位置)} → {名: [x, z]}（世界，米）。"""
    mw = arm.matrix_world
    out = {}
    for n, (bn, f) in KP.items():
        pb = arm.pose.bones[bn]
        p = mw @ (pb.head + (pb.tail - pb.head) * f)
        out[n] = [round(p.x, 3), round(p.z, 3)]
    return out


def mesh_bbox(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ob.matrix_world
    xs = [(mw @ v.co).x for v in me.vertices]
    zs = [(mw @ v.co).z for v in me.vertices]
    ev.to_mesh_clear()
    return [round(min(xs), 3), round(min(zs), 3), round(max(xs), 3), round(max(zs), 3)]


def bake(sc, ob, arm, allb, clips, names, out, KP, view, springs=None, fps=12, render_on=True, pad=0.12, stretch=()):
    """把 clips 里的 names 逐帧烘到 out/：名字_###.png + 名字.json（每帧 t、关键点、包围盒）。"""
    P = Poser(arm, allb, stretch)
    os.makedirs(out, exist_ok=True)
    x0, x1, z0, z1 = view
    metas = {}
    for name in names:
        clip = clips[name]
        L = clip["len"]
        loop = clip.get("loop", False)
        f = clip.get("fps", fps)
        dt = 1.0 / SIM_FPS
        every = max(1, round(SIM_FPS / f))
        n_cycle = int(round(L * SIM_FPS))
        if loop:
            pre, n_out = n_cycle, int(round(L * f))
        else:
            pre, n_out = int(0.5 * SIM_FPS), int(math.floor(L * f + 1e-6)) + 1
        sp = Springs(allb, springs or [])
        meta = {"name": name, "fps": f, "px_per_m": PPM_DUEL if sc.render.resolution_x else 0, "view": view, "loop": loop,
                "move": clip.get("move", 0.0), "len": round(L, 4),
                "events": [{"t": t, "name": n, "frame": int(round(t * f))} for t, n in clip.get("events", ())],
                "hits": clip.get("hits", []), "frames": []}
        total = pre + (n_out - 1) * every + 1
        for s in range(total):
            if loop:
                t = (s % n_cycle) * dt
            else:
                t = max(0.0, (s - pre) * dt)
            ang, root, rot, scales = sample_clip(clip, t)
            # 循环位移的动作（走、滑）：根本身不往前走（游戏里推节点），但弹簧要感受到这份速度
            drift = -clip.get("move", 0.0) * (s / n_cycle) if (loop and n_cycle) else 0.0
            ang2 = sp.step(ang, (root[0] + drift, root[1]), rot, dt, settle=(s == 0)) if springs else ang
            if s < pre or (s - pre) % every:
                continue
            fi = (s - pre) // every
            P.apply(ang2, root, rot, scales)
            bpy.context.view_layer.update()
            kp = keypoints(arm, KP)
            box = mesh_bbox(ob)
            meta["frames"].append({"i": fi, "t": round(t, 4), "keypoints": kp, "bbox": box})
            if render_on:
                r = sc.render
                bx0, bz0 = max(box[0] - pad, x0), max(box[1] - pad, z0)
                bx1, bz1 = min(box[2] + pad, x1), min(box[3] + pad, z1)
                r.use_border, r.use_crop_to_border = True, False
                r.border_min_x, r.border_max_x = (bx0 - x0) / (x1 - x0), (bx1 - x0) / (x1 - x0)
                r.border_min_y, r.border_max_y = (bz0 - z0) / (z1 - z0), (bz1 - z0) / (z1 - z0)
                render(sc, os.path.join(out, "%s_%03d.png" % (name, fi)))
            print(name, fi, "t=%.3f" % t, flush=True)
        json.dump(meta, open(os.path.join(out, name + ".json"), "w"), ensure_ascii=False, indent=1)
        metas[name] = meta
    return metas


def pose_still(sc, ob, arm, allb, pose, path, view=None, ppm=None, stretch=(), root_xz=(0, 0), rot=0.0, scales=None):
    P = Poser(arm, allb, stretch)
    P.apply(pose, root_xz, rot, scales)
    bpy.context.view_layer.update()
    sc.render.use_border = False
    render(sc, path)
