"""侧视平面摆姿势：用“画面里的角度”给任意人形骨架摆 pose。

横版游戏里角色几乎只在侧视平面里动，所以动作只写成每个关节在画面里的绝对角度
（度，0 = 朝前，90 = 朝上，-90 = 朝下，逆时针为正，角色朝画面右），外加根骨位移。
同一份动作可以套到不同骨架上（占位模型、Tripo 自动绑骨的模型、以后的 NPC / 敌人），
每副骨架只需要一张“关节名 → 骨头名”的表（RigSpec）。

做法：按层级从父到子算每根骨头在骨架空间的新矩阵。
  - 写了角度的关节：骨头方向直接转到画面里那个角度（最小旋转，不加扭转）；
  - 没写的骨头：保持和父骨头的静止相对关系（手指、辅助骨都跟着走）；
  - 根骨：静止位置 + 位移。
最后换算成 pose_bone.matrix_basis 并打关键帧，导出 glb 时就是普通骨骼动画。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import bpy
from mathutils import Matrix, Vector

# 关节语义名。n = 靠近镜头那侧（右侧，握刀手），f = 远侧（左侧）
JOINTS = [
    "spine", "chest", "neck", "head",
    "uarm_n", "farm_n", "hand_n", "sword",
    "uarm_f", "farm_f", "hand_f",
    "thigh_n", "shin_n", "foot_n",
    "thigh_f", "shin_f", "foot_f",
]

# 站直时的画面角度。手默认跟前臂同向，脚 0 = 踩平，刀默认跟手同向。
NEUTRAL = {
    "spine": 90.0, "chest": 90.0, "neck": 90.0, "head": 90.0,
    "uarm_n": -90.0, "farm_n": -90.0,
    "uarm_f": -90.0, "farm_f": -90.0,
    "thigh_n": -90.0, "shin_n": -90.0, "foot_n": 0.0,
    "thigh_f": -90.0, "shin_f": -90.0, "foot_f": 0.0,
}


@dataclass
class RigSpec:
    armature: str                       # 骨架对象名
    bones: dict[str, str]               # 关节语义名 → 骨头名；外加 "root"（整体位移、俯仰）
    forward: tuple = (1.0, 0.0, 0.0)    # 角色在骨架空间里朝哪
    up: tuple = (0.0, 0.0, 1.0)
    calib: dict[str, float] = field(default_factory=dict)  # 某关节“画面角度 0”对应骨头方向要再加多少度（自动算脚）


def full_pose(p: dict) -> dict:
    """补齐默认值：没写的手跟前臂、刀跟手。"""
    out = dict(NEUTRAL)
    out.update({k: v for k, v in p.items()})
    out.setdefault("hand_n", out["farm_n"])
    out.setdefault("hand_f", out["farm_f"])
    out.setdefault("sword", out["hand_n"])
    out.setdefault("root", (0.0, 0.0))
    out.setdefault("tilt", 0.0)          # 根骨整体俯仰（度，逆时针为正 = 后仰）
    return out


def lerp_pose(a: dict, b: dict, t: float) -> dict:
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, tuple):
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
        else:
            d = (vb - va + 180.0) % 360.0 - 180.0   # 走最短的角度
            out[k] = va + d * t
    return out


def ease(t: float, kind: str) -> float:
    if kind == "in":
        return t * t
    if kind == "out":
        return 1 - (1 - t) * (1 - t)
    if kind == "smooth":
        return t * t * (3 - 2 * t)
    if kind == "step":
        return 0.0
    return t


def sample_keys(keys: list, n_frames: int, loop: bool) -> list[dict]:
    """keys: [(帧号, pose dict, 缓动)]，返回每帧的完整 pose。"""
    keys = sorted(((f, full_pose(p), e) for f, p, e in keys), key=lambda k: k[0])
    frames = []
    for i in range(n_frames):
        prev = keys[0]
        nxt = None
        for k in keys:
            if k[0] <= i:
                prev = k
            elif nxt is None:
                nxt = k
        if nxt is None:
            if loop:
                nxt = (keys[0][0] + n_frames, keys[0][1], keys[0][2])
            else:
                frames.append(dict(prev[1]))
                continue
        span = nxt[0] - prev[0]
        t = (i - prev[0]) / span if span else 0.0
        frames.append(lerp_pose(prev[1], nxt[1], ease(t, prev[2])))
    return frames


class PlanarPoser:
    def __init__(self, spec: RigSpec):
        self.spec = spec
        self.arm = bpy.data.objects[spec.armature]
        f = Vector(spec.forward).normalized()
        u = Vector(spec.up).normalized()
        self.fwd, self.up = f, u
        self.right = f.cross(u).normalized()   # 角色右侧 = 朝镜头
        self.rest = {b.name: b.matrix_local.copy() for b in self.arm.data.bones}
        self.order = []
        def walk(b):
            self.order.append(b)
            for c in b.children:
                walk(c)
        for b in self.arm.data.bones:
            if b.parent is None:
                walk(b)
        self.joint_of = {v: k for k, v in spec.bones.items()}
        # 脚：静止时骨头方向在画面里的角度，当成“踩平 = 0”
        for j in ("foot_n", "foot_f"):
            if j in spec.bones and j not in spec.calib:
                spec.calib[j] = self.screen_angle(self.rest[spec.bones[j]].col[1].xyz)

    def screen_angle(self, v: Vector) -> float:
        return math.degrees(math.atan2(v.dot(self.up), v.dot(self.fwd)))

    def dir_of(self, deg: float) -> Vector:
        r = math.radians(deg)
        return (self.fwd * math.cos(r) + self.up * math.sin(r)).normalized()

    def solve(self, pose: dict) -> dict[str, Matrix]:
        new: dict[str, Matrix] = {}
        root_bone = self.spec.bones.get("root")
        for b in self.order:
            rest = self.rest[b.name]
            if b.parent is None:
                m = rest.copy()
            else:
                pr = self.rest[b.parent.name]
                m = new[b.parent.name] @ pr.inverted() @ rest
            if b.name == root_bone:
                dx, dz = pose["root"]
                rot = Matrix.Rotation(math.radians(pose["tilt"]), 4, self.right)
                head = rest.translation + self.fwd * dx + self.up * dz
                m = Matrix.Translation(head) @ rot @ Matrix.Translation(-rest.translation) @ rest
                m.translation = head
            j = self.joint_of.get(b.name)
            if j in pose and j != "root":
                head = m.translation.copy()
                rest_rot = rest.to_3x3()
                cur_dir = rest_rot.col[1].normalized()
                target = self.dir_of(pose[j] + self.spec.calib.get(j, 0.0))
                # 在静止方向的基础上，先绕“朝镜头轴”把骨头放回侧视平面里再转到目标角度：
                # 用最小旋转，扭转保持静止时的样子
                q = cur_dir.rotation_difference(target)
                m = Matrix.Translation(head) @ (q.to_matrix() @ rest_rot).to_4x4()
            new[b.name] = m
        return new

    def grounded(self, pose: dict) -> dict:
        """把根骨上下挪动，让最低的脚尖/脚跟正好落在静止时的地面高度上（落地帧、跑步都用）。"""
        feet = [self.spec.bones[j] for j in ("foot_n", "foot_f", "shin_n", "shin_f") if j in self.spec.bones]
        def lowest(mats):
            zs = []
            for name in feet:
                b = self.arm.data.bones[name]
                m = mats[name]
                zs.append(m.translation.dot(self.up))
                zs.append((m @ Vector((0.0, b.length, 0.0))).dot(self.up))
            return min(zs)
        rest_min = lowest(self.rest)
        cur = lowest(self.solve(pose))
        out = dict(pose)
        dx, dz = pose["root"]
        out["root"] = (dx, dz + rest_min - cur)
        return out

    def apply(self, pose: dict) -> None:
        new = self.solve(pose)
        pbs = self.arm.pose.bones
        for b in self.order:
            rest = self.rest[b.name]
            if b.parent is None:
                basis = rest.inverted() @ new[b.name]
            else:
                pr = self.rest[b.parent.name]
                basis = rest.inverted() @ pr @ new[b.parent.name].inverted() @ new[b.name]
            pbs[b.name].matrix_basis = basis

    def bake_action(self, name: str, frames: list[dict], start: int = 0) -> bpy.types.Action:
        """把逐帧 pose 写成一个 Action（每帧都打关键帧，插值设为常量 = 跳帧动画）。"""
        arm = self.arm
        if arm.animation_data is None:
            arm.animation_data_create()
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        for pb in arm.pose.bones:
            pb.rotation_mode = "QUATERNION"
        for i, p in enumerate(frames):
            self.apply(p)
            for pb in arm.pose.bones:
                pb.keyframe_insert("location", frame=start + i, group=pb.name)
                pb.keyframe_insert("rotation_quaternion", frame=start + i, group=pb.name)
        _constant_interp(act)
        return act


def _constant_interp(act) -> None:
    curves = []
    if hasattr(act, "fcurves"):
        try:
            curves = list(act.fcurves)
        except Exception:
            curves = []
    if not curves and hasattr(act, "layers"):    # Blender 4.4+ 分层 Action
        for layer in act.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    curves.extend(bag.fcurves)
    for fc in curves:
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT"
