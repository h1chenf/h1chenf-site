"""主角 v4：给用户的 Tripo 模型（已去发髻）绑骨、分材质、配一把直的环首刀。

    blender-py rig_hero.py [hero_debun.glb] [输出目录]

产出（默认写到本目录）：
    hero_rigged.glb      带骨架和蒙皮的主角 + 挂在手上的刀（无动作，静止站姿）
    huanshoudao.glb      环首刀单独一个文件（独立道具）
    hero_rig.json        骨头名表（给 planar_pose.RigSpec 用）+ 材质编号表

做法（不用 Tripo，不花积分）：
  - 模型高 1.0、朝 +X、右手在 -Y；整体放大到 1.75 米（60px = 1.75 米）。
  - 骨架按量出来的关节位置手工搭；上半身用 Blender 自动权重（骨热扩散），
    腿（独立零件）和袍子下摆的权重按规则手写：下摆分前/后/近/远四片各两节骨头，
    动作里由 planar_pose 的布料规则驱动（被前腿顶起、后片自然垂，带一帧拖尾）。
  - 模型没有贴图：按位置把面分成 头发/无面/皮肤/外褂/内袍/腰带/袖/护臂/引线臂/靴，
    每块一个材质编号，烘精灵时按编号上色（色板在 anim/hero_palette.py，可调）。
"""
from __future__ import annotations

import json
import math
import os
import sys

import bpy  # bpy 模块版：必须先 import bpy 再 import bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
args = [a for a in sys.argv[1:] if not a.startswith("-")]
SRC = args[0] if len(args) > 0 else os.path.join(HERE, "hero_debun.glb")
OUT = args[1] if len(args) > 1 else HERE

HEIGHT_M = 1.75
SRC_H = 0.9756
K = HEIGHT_M / SRC_H          # 模型单位 → 米

# ---------------------------------------------------------------- 关节（模型原始单位，高 1.0）
# R = 角色右侧 = -Y = 朝镜头那侧（握刀手）
J = {
    "root": (0.0, 0.0, 0.0),
    "hips": (0.004, 0.0, 0.505),
    "spine": (0.002, 0.0, 0.575),
    "chest": (0.0, 0.0, 0.665),
    "neck": (0.002, 0.0, 0.805),
    "head": (0.012, 0.0, 0.858),
    "head_top": (0.022, 0.0, 0.977),
    "shoulder_R": (0.0, -0.034, 0.775), "shoulder_L": (0.0, 0.034, 0.775),
    "uarm_R": (-0.002, -0.108, 0.782), "uarm_L": (-0.002, 0.108, 0.782),
    # 模型左右不对称（左手更靠前、更贴身），两边分别量
    "farm_R": (-0.008, -0.122, 0.628), "farm_L": (-0.002, 0.118, 0.628),
    "hand_R": (0.030, -0.140, 0.492), "hand_L": (0.045, 0.127, 0.492),
    "tip_R": (0.044, -0.130, 0.398), "tip_L": (0.054, 0.113, 0.398),
    "thigh_R": (0.012, -0.060, 0.500), "thigh_L": (0.018, 0.054, 0.500),
    "shin_R": (0.000, -0.060, 0.272), "shin_L": (0.007, 0.054, 0.272),
    "foot_R": (-0.024, -0.062, 0.072), "foot_L": (-0.016, 0.058, 0.072),
    "toe_R": (0.082, -0.070, 0.012), "toe_L": (0.092, 0.063, 0.012),
}
BELT_Z = 0.60                # 腰带高度：往下是下摆
SKIRT_TOP = 0.555            # 下摆骨头的根
SKIRT_MID = 0.415
SKIRT_END = 0.265
SKIRT_C = (0.006, 0.0)       # 骨盆中心 (x, y)
SKIRT_R = 0.075              # 下摆骨头离中心多远
SKIRT_DIRS = {"F": (1, 0), "B": (-1, 0), "R": (0, -1), "L": (0, 1)}

# 材质编号（0 = 空）
MAT = ["hair", "face", "skin", "vest", "robe", "belt", "sleeve", "guard", "thread_arm", "boot",
       "blade", "blade_edge", "hilt"]
MID = {n: i + 1 for i, n in enumerate(MAT)}
# 预览用的颜色（glb 里的材质色；正式色板在 anim/hero_palette.py）
PREVIEW_RGB = {
    "hair": (0.030, 0.032, 0.040), "face": (0.070, 0.074, 0.088), "skin": (0.060, 0.062, 0.074),
    "vest": (0.052, 0.060, 0.082), "robe": (0.085, 0.088, 0.104), "belt": (0.120, 0.105, 0.090),
    "sleeve": (0.075, 0.078, 0.092), "guard": (0.110, 0.108, 0.104), "thread_arm": (0.036, 0.036, 0.042),
    "boot": (0.034, 0.036, 0.044), "blade": (0.200, 0.215, 0.240), "blade_edge": (0.520, 0.540, 0.560),
    "hilt": (0.090, 0.075, 0.060),
}


def v3(name):
    return Vector(J[name]) * K


def smooth(a, b, x):
    """a→b 之间 0→1 的平滑台阶（a 可以大于 b）。"""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def seg_dist(P, a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


# ---------------------------------------------------------------- 导入、放大
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
body = [o for o in bpy.data.objects if o.type == "MESH"][0]
body.name = "hero_body"
body.data.name = "hero_body"
for v in body.data.vertices:
    v.co = v.co * K
body.data.update()
mesh = body.data
nv = len(mesh.vertices)
U = np.array([v.co for v in mesh.vertices]) / K        # 原始单位坐标（规则都按这个写）

# ---------------------------------------------------------------- 把手从袍子上切开
# Tripo 把垂着的两只手和旁边的下摆糊在了一起（共用面），不切开的话一抬手就把下摆扯成一张膜。
# 先按位置认出小臂和手上的点，再删掉"一头在手上、一头在布上"的面，并把留下的洞补平。
HAND_YCUT = {"R": 0.118, "L": 0.104}      # 手所在高度上，|y| 超过这个数的是手（两边不对称，各自量的）
arm_cand = {}
for s in "RL":
    side = (U[:, 1] < 0) if s == "R" else (U[:, 1] > 0)
    d_fore = seg_dist(U, J[f"farm_{s}"], J[f"hand_{s}"])
    zc = U[:, 2]
    wrist_z = J[f"hand_{s}"][2]
    fore = (zc >= wrist_z) & (zc < 0.66) & (d_fore < 0.033)
    hand = (zc < wrist_z) & (zc > 0.385) & (np.abs(U[:, 1]) > HAND_YCUT[s])
    arm_cand[s] = side & (fore | hand)
any_arm = arm_cand["R"] | arm_cand["L"]

bm = bmesh.new()
bm.from_mesh(mesh)
bm.verts.ensure_lookup_table()
comp_pre = {}
leg_comps = set()
_c = 0
for vv in bm.verts:
    if vv.index in comp_pre:
        continue
    _c += 1
    st = [vv]
    comp_pre[vv.index] = _c
    members = [vv]
    while st:
        x = st.pop()
        for e in x.link_edges:
            w = e.other_vert(x)
            if w.index not in comp_pre:
                comp_pre[w.index] = _c
                st.append(w)
                members.append(w)
    if len(members) > 100 and sum(m.co.z for m in members) / len(members) / K < 0.35:
        leg_comps.add(_c)
# 做法是"撕开"而不是删面：糊在一起的那些面留给袍子（面上属于手的点复制一份、留在原地跟布走），
# 这样下摆不会留洞；手这边少掉贴着布的几片面，60px 下看不见。
mixed = []
for f in bm.faces:
    k = sum(any_arm[v.index] for v in f.verts)
    if 0 < k < len(f.verts) and f.calc_center_median().z / K < 0.56:
        mixed.append(f)
dup = {}
for f in mixed:
    vs = []
    for v in f.verts:
        if any_arm[v.index]:
            if v.index not in dup:
                dup[v.index] = bm.verts.new(v.co)
            vs.append(dup[v.index])
        else:
            vs.append(v)
    bm.faces.remove(f)
    try:
        bm.faces.new(vs)
    except ValueError:
        pass
print("ripped hand/skirt faces", len(mixed), "new verts", len(dup))
bm.verts.index_update()
# 大腿在下摆里面本来就贴着布，右腿外侧还顶出布面一块（原模型里被垂着的手挡住了）。
# 大腿反正全程藏在下摆里，把膝盖以上往腿的中轴收细一些，动起来就不会从布里戳出来。
for v in bm.verts:
    uz = v.co.z / K
    if comp_pre.get(v.index) not in leg_comps or uz < 0.30:
        continue
    sfx = "R" if v.co.y < 0 else "L"
    hip, knee = np.array(J[f"thigh_{sfx}"]), np.array(J[f"shin_{sfx}"])
    t = np.clip((uz - knee[2]) / (hip[2] - knee[2]), 0, 1.2)
    axis = (knee + (hip - knee) * t)[:2] * K
    f = 1.0 - 0.30 * float(smooth(0.30, 0.38, uz))
    v.co.x = axis[0] + (v.co.x - axis[0]) * f
    v.co.y = axis[1] + (v.co.y - axis[1]) * f
bm.verts.ensure_lookup_table()
bm.normal_update()
bm.to_mesh(mesh)
mesh.update()
nv = len(mesh.vertices)
U = np.array([v.co for v in mesh.vertices]) / K
for s in "RL":
    arm_cand[s] = np.concatenate([arm_cand[s], np.zeros(nv - len(arm_cand[s]), bool)])

# 连通块
comp = np.zeros(nv, int)
nc = 0
for vv in bm.verts:
    if comp[vv.index]:
        continue
    nc += 1
    st = [vv]
    comp[vv.index] = nc
    while st:
        x = st.pop()
        for e in x.link_edges:
            w = e.other_vert(x)
            if not comp[w.index]:
                comp[w.index] = nc
                st.append(w)
nbrs = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
bm.free()
sizes = np.bincount(comp)
main_c = int(np.argmax(sizes))
is_main = comp == main_c
leg_R = np.zeros(nv, bool)
leg_L = np.zeros(nv, bool)
strand = np.zeros(nv, bool)
cap = np.zeros(nv, bool)
for c in range(1, nc + 1):
    if c == main_c:
        continue
    sel = comp == c
    cz = U[sel, 2].mean()
    if sizes[c] > 100 and cz < 0.35:
        (leg_R if U[sel, 1].mean() < 0 else leg_L)[sel] = True
    elif sizes[c] < 60 and cz > 0.86:
        strand[sel] = True
    elif sizes[c] < 60 and 0.48 < cz < 0.62 and np.abs(U[sel, 1]).max() < 0.1:
        cap[sel] = True
is_main_like = ~(leg_R | leg_L | strand | cap)
print("parts: main", is_main.sum(), "legR", leg_R.sum(), "legL", leg_L.sum(), "strand", strand.sum(), "cap", cap.sum())

# ---------------------------------------------------------------- 骨架
arm_data = bpy.data.armatures.new("hero_rig")
rig = bpy.data.objects.new("hero_rig", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones


def bone(name, head, tail, parent=None, deform=True, connect=False):
    b = eb.new(name)
    b.head, b.tail = head, tail
    b.use_deform = deform
    if parent:
        b.parent = eb[parent]
        b.use_connect = connect
    # 统一 roll：骨头的 Z 轴尽量朝角色前方（+X）
    b.align_roll(Vector((1, 0, 0)) if abs((tail - head).normalized().x) < 0.9 else Vector((0, 0, 1)))
    return b


bone("root", v3("root"), v3("root") + Vector((0, 0, 0.12)), deform=False)
bone("hips", v3("hips"), v3("spine"), "root")
bone("spine", v3("spine"), v3("chest"), "hips", connect=True)
bone("chest", v3("chest"), v3("neck"), "spine", connect=True)
bone("neck", v3("neck"), v3("head"), "chest", connect=True)
bone("head", v3("head"), v3("head_top"), "neck", connect=True)
for s in "RL":
    bone(f"shoulder_{s}", v3(f"shoulder_{s}"), v3(f"uarm_{s}"), "chest")
    bone(f"uarm_{s}", v3(f"uarm_{s}"), v3(f"farm_{s}"), f"shoulder_{s}", connect=True)
    bone(f"farm_{s}", v3(f"farm_{s}"), v3(f"hand_{s}"), f"uarm_{s}", connect=True)
    bone(f"hand_{s}", v3(f"hand_{s}"), v3(f"tip_{s}"), f"farm_{s}", connect=True)
    bone(f"thigh_{s}", v3(f"thigh_{s}"), v3(f"shin_{s}"), "hips")
    bone(f"shin_{s}", v3(f"shin_{s}"), v3(f"foot_{s}"), f"thigh_{s}", connect=True)
    bone(f"foot_{s}", v3(f"foot_{s}"), v3(f"toe_{s}"), f"shin_{s}", connect=True)
for d, (dx, dy) in SKIRT_DIRS.items():
    base = Vector((SKIRT_C[0] + dx * SKIRT_R, SKIRT_C[1] + dy * SKIRT_R, 0.0)) * K
    out = Vector((dx, dy, 0.0)) * (0.012 * K)          # 下摆略微外张
    p0 = base + Vector((0, 0, SKIRT_TOP * K))
    p1 = base + out + Vector((0, 0, SKIRT_MID * K))
    p2 = base + out * 2 + Vector((0, 0, SKIRT_END * K))
    bone(f"skirt_{d}1", p0, p1, "hips")
    bone(f"skirt_{d}2", p1, p2, f"skirt_{d}1", connect=True)
# 刀的挂点：在右手掌心，静止时顺着手往下指（动作里刀的角度单独给）
palm = v3("hand_R").lerp(v3("tip_R"), 0.42) + Vector((0.004, 0.0, 0.0)) * K
bone("sword", palm, palm + Vector((0.0, 0.0, -0.30)), "hand_R", deform=False)
eb["sword"].roll = 0.0
bpy.ops.object.mode_set(mode="OBJECT")

# ---------------------------------------------------------------- 自动权重（骨热扩散）
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
deform_bones = [b.name for b in arm_data.bones if b.use_deform]
gidx = {g.name: g.index for g in body.vertex_groups}
Wt = np.zeros((nv, len(deform_bones)))
col = {n: i for i, n in enumerate(deform_bones)}
for v in mesh.vertices:
    for g in v.groups:
        name = body.vertex_groups[g.group].name
        if name in col:
            Wt[v.index, col[name]] = g.weight
unweighted = (Wt.sum(1) < 1e-6)
print("auto weights: unweighted verts", int(unweighted.sum()), "of", nv)


def W(name):
    return Wt[:, col[name]]


def set_only(mask, weights: dict):
    """把 mask 里的点的权重整个换成 weights（{骨头: 数组或数}）。"""
    Wt[mask] = 0.0
    for n, w in weights.items():
        Wt[mask, col[n]] = np.broadcast_to(w, (nv,))[mask] if np.ndim(w) else w


# ---------------------------------------------------------------- 手臂上的点：离手臂骨近、且沿网格连着手臂
arm_mask = {}
for s in "RL":
    d_low = np.minimum(seg_dist(U, J[f"farm_{s}"], J[f"hand_{s}"]), seg_dist(U, J[f"hand_{s}"], J[f"tip_{s}"]))
    cand = is_main_like & arm_cand[s]
    seed = cand & (d_low < 0.024)
    seen = seed.copy()
    st = list(np.nonzero(seed)[0])
    while st:
        i = st.pop()
        for j in nbrs[i]:
            if cand[j] and not seen[j]:
                seen[j] = True
                st.append(j)
    arm_mask[s] = seen
    print("arm", s, "verts", int(seen.sum()), "of candidates", int(cand.sum()))
lower_arm = arm_mask["R"] | arm_mask["L"]

# 小臂/手：按高度手写（自动权重在袖口和下摆贴得近的地方容易串）
for s in "RL":
    m = arm_mask[s]
    z = U[:, 2]
    elbow_z, wrist_z = J[f"farm_{s}"][2], J[f"hand_{s}"][2]
    w_hand = smooth(wrist_z + 0.012, wrist_z - 0.012, z)
    w_uarm = smooth(elbow_z - 0.018, elbow_z + 0.022, z)
    w_farm = np.clip(1 - w_hand - w_uarm, 0, 1)
    set_only(m, {f"hand_{s}": w_hand, f"farm_{s}": w_farm, f"uarm_{s}": w_uarm})

# ---------------------------------------------------------------- 下摆
skirt = is_main_like & ~lower_arm & (U[:, 2] < BELT_Z)
z = U[:, 2]
t_sk = smooth(BELT_Z, 0.505, z)                      # 腰带处跟胯，往下交给下摆骨
s_lo = smooth(0.47, 0.36, z)                         # 上节 → 下节
phi = np.arctan2(U[:, 1] - SKIRT_C[1], U[:, 0] - SKIRT_C[0])
lobes = {}
for d, (dx, dy) in SKIRT_DIRS.items():
    c = np.cos(phi - math.atan2(dy, dx))
    lobes[d] = np.clip(c, 0, 1) ** 2
keep = Wt[skirt].copy()
hip_like = keep.copy()
# 腰带以下原来的自动权重里，只留躯干骨（胯/脊），去掉串进来的腿、手
for n in deform_bones:
    if not (n in ("hips", "spine", "chest")):
        hip_like[:, col[n]] = 0
ssum = hip_like.sum(1)
hip_like[ssum < 1e-6, col["hips"]] = 1.0
hip_like /= hip_like.sum(1, keepdims=True)
new = hip_like * (1 - t_sk[skirt])[:, None]
for d in SKIRT_DIRS:
    new[:, col[f"skirt_{d}1"]] += (t_sk * lobes[d] * (1 - s_lo))[skirt]
    new[:, col[f"skirt_{d}2"]] += (t_sk * lobes[d] * s_lo)[skirt]
Wt[skirt] = new
print("skirt verts", int(skirt.sum()))

# ---------------------------------------------------------------- 腿（独立零件）
for s, m in (("R", leg_R), ("L", leg_L)):
    knee_z, ankle_z = J[f"shin_{s}"][2], J[f"foot_{s}"][2]
    ax = J[f"foot_{s}"][0]
    w_thigh = smooth(knee_z - 0.03, knee_z + 0.035, z)
    w_foot = np.maximum(smooth(ankle_z + 0.02, ankle_z - 0.025, z),
                        smooth(ax + 0.03, ax + 0.055, U[:, 0]) * (z < ankle_z + 0.035))
    w_foot = np.where(w_thigh > 0, 0, w_foot)
    w_shin = np.clip(1 - w_thigh - w_foot, 0, 1)
    set_only(m, {f"thigh_{s}": w_thigh, f"shin_{s}": w_shin, f"foot_{s}": w_foot})
set_only(strand, {"head": 1.0})
set_only(cap, {"hips": 1.0})

# 头：整个跟头骨走（脖子处平滑过渡），免得自动权重把后脑勺分给肩
head_m = is_main_like & (z > 0.875)
set_only(head_m, {"head": 1.0})
neck_m = is_main_like & (z > 0.835) & (z <= 0.875) & (np.abs(U[:, 1]) < 0.06)
wh = smooth(0.84, 0.875, z)
set_only(neck_m, {"head": wh, "neck": 1 - wh})

# 上半身其余的点：自动权重里别带腿和下摆
upper = is_main_like & ~skirt & ~lower_arm
for n in deform_bones:
    if n.startswith(("thigh", "shin", "foot", "skirt")):
        Wt[upper, col[n]] = 0
# 左右手臂的权重不许跨到另一侧
for s, sgn in (("R", -1), ("L", 1)):
    wrong = upper & (U[:, 1] * sgn < -0.01)
    for n in (f"shoulder_{s}", f"uarm_{s}", f"farm_{s}", f"hand_{s}"):
        Wt[wrong, col[n]] = 0
    for n in (f"farm_{s}", f"hand_{s}"):
        Wt[upper & (z > 0.70), col[n]] = 0

# 没权重的点：取邻居平均；再整体做两遍轻度平滑（只在上半身），最后归一
for _ in range(60):
    bad = np.nonzero(Wt.sum(1) < 1e-6)[0]
    if len(bad) == 0:
        break
    for i in bad:
        if nbrs[i]:
            Wt[i] = Wt[nbrs[i]].mean(0)
bad = Wt.sum(1) < 1e-6
if bad.any():
    Wt[bad, col["chest"]] = 1.0
for _ in range(2):
    avg = np.array([Wt[nbrs[i]].mean(0) if nbrs[i] else Wt[i] for i in range(nv)])
    sm = upper & ~head_m
    Wt[sm] = 0.5 * Wt[sm] + 0.5 * avg[sm]
Wt[Wt < 0.02] = 0
# 每个点最多 4 根骨头（游戏引擎的常规上限）
order = np.argsort(-Wt, axis=1)
for i in range(nv):
    Wt[i, order[i, 4:]] = 0
Wt /= Wt.sum(1, keepdims=True)

for g in list(body.vertex_groups):
    body.vertex_groups.remove(g)
for n in deform_bones:
    g = body.vertex_groups.new(name=n)
    ci = col[n]
    for i in np.nonzero(Wt[:, ci] > 0)[0]:
        g.add([int(i)], float(Wt[i, ci]), "REPLACE")

# ---------------------------------------------------------------- 材质分区（按面）
mesh.materials.clear()
mats = {}
for n in MAT:
    mt = bpy.data.materials.new(n)
    mt.diffuse_color = (*PREVIEW_RGB[n], 1.0)
    mt.use_nodes = True
    bsdf = mt.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*PREVIEW_RGB[n], 1.0)
        bsdf.inputs["Roughness"].default_value = 0.9
    mats[n] = mt
    mesh.materials.append(mt)
FN = np.array([p.normal for p in mesh.polygons])
FC = np.array([p.center for p in mesh.polygons]) / K
fv = [list(p.vertices) for p in mesh.polygons]
face_mat = np.zeros(len(fv), int)
for fi, vs in enumerate(fv):
    cx, cy, cz = FC[fi]
    nx = FN[fi][0]
    if all(leg_R[i] or leg_L[i] for i in vs):
        name = "boot"
    elif all(strand[i] for i in vs):
        name = "hair"
    elif all(cap[i] for i in vs):
        name = "robe"
    elif sum(arm_mask["R"][i] for i in vs) >= 2 or sum(arm_mask["L"][i] for i in vs) >= 2:
        right = cy < 0
        wrist_z = J["hand_R"][2]
        if cz < wrist_z + 0.004:
            name = "skin"
        elif cz < 0.588:
            name = "thread_arm" if right else "guard"
        else:
            name = "sleeve"
    elif cz > 0.846 and abs(cy) < 0.062 and cx > -0.045 and (cz > 0.868 or cx > 0.028):
        # 脸：朝前的那块面具（发际线以下，含下巴）
        if cx > 0.046 and nx > 0.2 and cz < 0.945 and abs(cy) < 0.042:
            name = "face"
        elif cz < 0.868:
            name = "face" if nx > -0.2 else "skin"
        else:
            name = "hair"
    elif cz > 0.868:
        name = "hair"
    elif cz > 0.822 and abs(cy) < 0.045 and abs(cx - 0.01) < 0.05:
        name = "skin"
    elif cz < 0.552:
        name = "robe"
    elif cx > 0.035 and abs(cy) < 0.034 and cz < 0.80:
        name = "belt" if 0.585 < cz < 0.622 else "robe"
    else:
        name = "vest"
    face_mat[fi] = MID[name] - 1
for p in mesh.polygons:
    p.material_index = int(face_mat[p.index])
    p.use_smooth = True
mesh.update()

# ---------------------------------------------------------------- 环首刀（直刀，独立道具）
def build_sword():
    """沿 +Y（骨头方向）伸出去的直身单刃刀。原点 = 握把中心。
    刀身平面 = 骨头的 Y-Z 面… 这里用局部坐标：Y 刀尖方向，X 刃口方向（刃在 -X），Z 厚度。
    像素下要比真实比例略长略宽（03-角色）：刃长 0.98 米、宽 5.5 厘米。"""
    sm = bpy.data.meshes.new("huanshoudao")
    b = bmesh.new()
    GRIP = 0.21            # 握把长
    BL = 0.98              # 刃长
    BW = 0.055             # 刃宽
    TH = 0.012             # 厚
    y0 = GRIP * 0.42       # 握把在手上方露出的一段后开始出刃
    global SWORD_TIP, SWORD_BLADE0
    SWORD_TIP, SWORD_BLADE0 = y0 + BL, y0
    yb = -GRIP * 0.58      # 握把尾
    ids = []

    def quad_prism(pts, th, mid):
        """pts：XY 平面里的多边形（逆时针），沿 Z 挤出 ±th/2。"""
        top = [b.verts.new((x, y, th / 2)) for x, y in pts]
        bot = [b.verts.new((x, y, -th / 2)) for x, y in pts]
        fs = [b.faces.new(top), b.faces.new(list(reversed(bot)))]
        n = len(pts)
        for i in range(n):
            fs.append(b.faces.new([top[i], bot[i], bot[(i + 1) % n], top[(i + 1) % n]]))
        for f in fs:
            ids.append((f, mid))

    hb = BW * 0.5
    edge_w = BW * 0.36
    tip = 0.060            # 斜切刀尖：刀背比刃口长出这么多
    # 刀背那条（深色刀身）：x 从 -hb+edge_w 到 +hb
    quad_prism([(-hb + edge_w, y0), (hb, y0), (hb, y0 + BL), (-hb + edge_w, y0 + BL - tip * 0.64)], TH, "blade")
    # 刃口那条（亮钢）：x 从 -hb 到 -hb+edge_w
    quad_prism([(-hb, y0), (-hb + edge_w, y0), (-hb + edge_w, y0 + BL - tip * 0.64), (-hb, y0 + BL - tip)], TH * 0.6, "blade_edge")
    # 握把（缠绳）+ 小护手箍
    gw = 0.030
    quad_prism([(-gw / 2, yb), (gw / 2, yb), (gw / 2, y0), (-gw / 2, y0)], 0.022, "hilt")
    quad_prism([(-hb - 0.004, y0 - 0.012), (hb + 0.004, y0 - 0.012), (hb + 0.004, y0 + 0.012), (-hb - 0.004, y0 + 0.012)], 0.026, "hilt")
    # 环首：握把尾的一个扁环（12 段）
    R_out, R_in, cyc = 0.046, 0.026, yb - 0.040
    N = 12
    ring = []
    for i in range(N):
        a = 2 * math.pi * i / N
        ring.append(((R_out * math.cos(a), cyc + R_out * math.sin(a)), (R_in * math.cos(a), cyc + R_in * math.sin(a))))
    for i in range(N):
        (o0, i0), (o1, i1) = ring[i], ring[(i + 1) % N]
        quad_prism([o0, o1, i1, i0], 0.014, "hilt")
    b.normal_update()
    b.to_mesh(sm)
    name_of = {f.index: mid for f, mid in ids}
    b.free()
    for n in ("blade", "blade_edge", "hilt"):
        sm.materials.append(mats[n])
    slot = {"blade": 0, "blade_edge": 1, "hilt": 2}
    for p in sm.polygons:
        p.material_index = slot[name_of[p.index]]
    return sm


sword_mesh = build_sword()
sword = bpy.data.objects.new("huanshoudao", sword_mesh)
bpy.context.scene.collection.objects.link(sword)
sword.parent = rig
sword.parent_type = "BONE"
sword.parent_bone = "sword"
# 骨头挂接的原点在骨尾，挪回骨头的头；刀的局部 Y = 骨头 Y
sb = arm_data.bones["sword"]
sword.matrix_parent_inverse = Matrix.Identity(4)
sword.location = (0.0, -sb.length, 0.0)
bpy.context.view_layer.update()
# 让刀面正对镜头（法线朝 ±世界Y）、刃口朝身后（世界 -X）：静止时刀尖朝下，转到朝前时刃口就朝下
mw = sword.matrix_world.to_3x3()
print("sword axes (world): tip", tuple(round(x, 2) for x in mw.col[1]), "edge(-x)", tuple(round(-x, 2) for x in mw.col[0]),
      "flat", tuple(round(x, 2) for x in mw.col[2]))

# ---------------------------------------------------------------- 导出
spec = {
    "armature": "hero_rig",
    "forward": [1, 0, 0], "up": [0, 0, 1],
    "px_per_m": 60 / HEIGHT_M,
    "height_m": HEIGHT_M,
    "bones": {
        "root": "hips", "spine": "spine", "chest": "chest", "neck": "neck", "head": "head",
        "uarm_n": "uarm_R", "farm_n": "farm_R", "hand_n": "hand_R", "sword": "sword",
        "uarm_f": "uarm_L", "farm_f": "farm_L", "hand_f": "hand_L",
        "thigh_n": "thigh_R", "shin_n": "shin_R", "foot_n": "foot_R",
        "thigh_f": "thigh_L", "shin_f": "shin_L", "foot_f": "foot_L",
        "skirt_f1": "skirt_F1", "skirt_f2": "skirt_F2", "skirt_b1": "skirt_B1", "skirt_b2": "skirt_B2",
        "skirt_n1": "skirt_R1", "skirt_n2": "skirt_R2", "skirt_s1": "skirt_L1", "skirt_s2": "skirt_L2",
    },
    "materials": MID,
    "objects": {"body": "hero_body", "sword": "huanshoudao"},
    "sword": {"bone": "sword", "tip_m": round(SWORD_TIP, 3), "blade_from_m": round(SWORD_BLADE0, 3)},
}
with open(os.path.join(OUT, "hero_rig.json"), "w", encoding="utf-8") as f:
    json.dump(spec, f, ensure_ascii=False, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_rigged.blend"))
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hero_rigged.glb"), export_format="GLB",
                          export_animations=False, export_yup=True)
bpy.ops.object.select_all(action="DESELECT")
sword.select_set(True)
keep_parent = (sword.parent, sword.parent_type, sword.parent_bone, sword.location.copy())
sword.parent = None
sword.matrix_world = Matrix.Identity(4)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "huanshoudao.glb"), export_format="GLB",
                          use_selection=True, export_animations=False, export_yup=True)
print("done", OUT)
