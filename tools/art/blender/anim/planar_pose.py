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

12-17 加：刀法要拧腰、横斩，光有侧面角度摆不出来，所以多了几样“出画面”的量（都可以不写，默认 0）：
  twist       胸口绕脊柱拧多少度。> 0 = 握刀那侧（近侧）的肩往前送、后背转向镜头；
              < 0 = 近侧肩往后拉、胸口亮给镜头。腰那节跟四成，头和脖子不跟（脸始终看着前面）。
  hip_twist   胯绕竖轴拧多少度，方向同上（> 0 = 近侧胯往前）。
  <关节>_z     这根骨头往镜头方向翘多少度（> 0 朝镜头，< 0 背离镜头）。横斩时刀和手臂要从身后
              经过“指向镜头”扫到身前，只在侧视平面里转的话会变成竖着抡。
  sword_roll  刀绕自己的轴滚多少度（横斩时让刃口领着走）。
  head_yaw    头绕脖子转多少度，方向同 twist（< 0 = 脸转向镜头，再大就是回头看身后）。
  roll        肩线侧倾多少度（胸口绕“朝前”的轴转）。> 0 = 握刀那侧（近侧）的肩往下沉、远侧肩抬起来；
              < 0 反过来。劈下去沉肩、撩上去提肩用它：拧着身子时两个肩在画面里一前一后，侧倾在剪影上看得见。
  grip2       > 0 = 远侧手也握到刀柄上：数值是远侧手握在近侧手后面多少米（两骨 IK，肘朝下朝外）。

12-21 加（旋身、回身用）：
  yaw         整个人绕竖轴转多少度，方向同 twist（> 0 = 近侧往前送、后背转向镜头；-180 / 180 = 脸朝身后）。
              别的角度照旧按“人自己朝前”写，摆完以后整个人一起转。
  yaw_about   绕着谁转："n" / "f" = 绕那只脚的脚尖（踩在地上拧的那只脚，转的时候它不挪地方），
              不写 = 绕胯。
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
    # 袍子下摆：前 f / 后 b / 近侧 n / 远侧 s 四片，各两节。动作表里不用写，由 add_cloth() 按腿自动算
    "skirt_f1", "skirt_f2", "skirt_b1", "skirt_b2", "skirt_n1", "skirt_n2", "skirt_s1", "skirt_s2",
]

# 可以写 <关节>_z 的关节
Z_JOINTS = ["head", "uarm_n", "farm_n", "hand_n", "sword", "uarm_f", "farm_f", "hand_f",
            "thigh_n", "shin_n", "foot_n", "thigh_f", "shin_f", "foot_f"]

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
    out.setdefault("drag", 0.0)          # 布往身后拖多少度（跑、前冲时给正数）
    out.setdefault("flare", 0.0)         # 下摆前后一起张开多少度（下落兜风时给正数）
    out.setdefault("floor", 0.0)         # 这一帧地面相对脚底原点的高度（米），见 grounded()
    out.setdefault("twist", 0.0)         # 胸口拧身（度），见文件头
    out.setdefault("hip_twist", 0.0)
    out.setdefault("sword_roll", 0.0)
    out.setdefault("grip2", 0.0)
    for j in Z_JOINTS:
        if j == "hand_n":
            out.setdefault("hand_n_z", out.get("farm_n_z", 0.0))
        elif j == "hand_f":
            out.setdefault("hand_f_z", out.get("farm_f_z", 0.0))
        elif j == "sword":
            out.setdefault("sword_z", out.get("hand_n_z", out.get("farm_n_z", 0.0)))
        else:
            out.setdefault(j + "_z", 0.0)
    return out


def lerp_pose(a: dict, b: dict, t: float) -> dict:
    out = {}
    for k in a:
        va, vb = a[k], b[k]
        if isinstance(va, tuple):
            out[k] = tuple(x + (y - x) * t for x, y in zip(va, vb))
        elif isinstance(va, (str, bool)):           # support / lift 这类开关：不插值，过半再换
            out[k] = va if t < 0.5 else vb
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


def add_cloth(frames: list[dict], loop: bool, stiff: float = 1.0, lag: float = 0.55) -> list[dict]:
    """给每帧补上袍子下摆的角度（已经手写了 skirt_* 的帧不动）。

    规则是"布被腿顶着走，没被顶的地方自己垂着"：
      前片上节 = 两条大腿里更靠前的那条（腿往前迈才顶起来，否则垂直）；后片同理取更靠后的那条；
      近/远侧片各跟自己那条腿（打八折）；下节在上节基础上往垂直方向回一点，
      并且慢半拍（取上一帧和这一帧之间），甩刀、落地时下摆会晚一点跟上。
    drag = 整体往身后拖；flare = 前后一起张开。
    """
    n = len(frames)
    first = []
    for p in frames:
        tn, tf = p["thigh_n"], p["thigh_f"]
        drag, flare = p.get("drag", 0.0), p.get("flare", 0.0)
        f1 = -90.0 + max(0.0, max(tn, tf) + 90.0) * stiff + flare * 0.6 - drag * 0.15
        b1 = -90.0 + min(0.0, min(tn, tf) + 90.0) * stiff - flare * 0.6 - drag * 0.5
        n1 = -90.0 + (tn + 90.0) * 0.95 - drag * 0.25
        s1 = -90.0 + (tf + 90.0) * 0.95 - drag * 0.25
        first.append({"f": f1, "b": b1, "n": n1, "s": s1})
    out = []
    for i, p in enumerate(frames):
        q = dict(p)
        prev = first[i - 1] if (i > 0 or loop) else first[i]
        drag, flare = p.get("drag", 0.0), p.get("flare", 0.0)
        for k in "fbns":
            a1 = first[i][k]
            late = prev[k] + (a1 - prev[k]) * (1.0 - lag)           # 慢半拍
            a2 = late + (-90.0 - late) * 0.28                       # 往垂直回一点
            if k == "f":
                a2 += flare * 0.5 - drag * 0.2
            elif k == "b":
                a2 -= flare * 0.5 + drag * 0.6
            else:
                a2 -= drag * 0.4
            q.setdefault(f"skirt_{k}1", a1)
            q.setdefault(f"skirt_{k}2", a2)
        out.append(q)
    return out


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
        self.ground_z = min(min(b.head_local.dot(u), b.tail_local.dot(u)) for b in self.arm.data.bones if b.use_deform)
        # 脚：静止时骨头方向在画面里的角度，当成“踩平 = 0”
        for j in ("foot_n", "foot_f"):
            if j in spec.bones and j not in spec.calib:
                spec.calib[j] = self.screen_angle(self.rest[spec.bones[j]].col[1].xyz)

    def screen_angle(self, v: Vector) -> float:
        return math.degrees(math.atan2(v.dot(self.up), v.dot(self.fwd)))

    def dir_of(self, deg: float, z: float = 0.0) -> Vector:
        r = math.radians(deg)
        d = (self.fwd * math.cos(r) + self.up * math.sin(r)).normalized()
        if z:
            zr = math.radians(z)
            d = (d * math.cos(zr) + self.right * math.sin(zr)).normalized()
        return d

    def solve(self, pose: dict) -> dict[str, Matrix]:
        new = self._solve(pose)
        yaw = pose.get("yaw", 0.0)
        if abs(yaw) > 1e-6:
            about = pose.get("yaw_about")
            if about in ("n", "f"):
                fb = self.arm.data.bones[self.spec.bones["foot_" + about]]
                piv = new[fb.name] @ Vector((0.0, fb.length, 0.0))
            else:
                piv = new[self.spec.bones["root"]].translation.copy()
            M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(yaw), 4, self.up) @ Matrix.Translation(-piv)
            new = {k: M @ m for k, m in new.items()}
        return new

    def _solve(self, pose: dict) -> dict[str, Matrix]:
        new = self._fk(pose)
        g = pose.get("grip2", 0.0)
        need = ("sword", "uarm_f", "farm_f", "hand_f")
        if g > 0.0 and all(k in self.spec.bones for k in need):
            # 远侧手握刀柄：先正常摆一遍拿到刀的位置，再给远侧手臂解两骨 IK，带着方向重摆一遍
            sw = new[self.spec.bones["sword"]]
            target = sw.translation - sw.to_3x3().col[1].normalized() * g
            ua, fa = self.spec.bones["uarm_f"], self.spec.bones["farm_f"]
            S = new[ua].translation
            l1 = self.arm.data.bones[ua].length
            l2 = self.arm.data.bones[fa].length
            v = target - S
            d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, v.length))
            n = v.normalized()
            a = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
            h = math.sqrt(max(0.0, l1 * l1 - a * a))
            pole = -self.up * 0.8 - self.right * 0.45 - self.fwd * 0.25
            pole = pole - n * pole.dot(n)
            pole = pole.normalized() if pole.length > 1e-6 else -self.up
            elbow = S + n * a + pole * h
            p2 = dict(pose)
            p2["_dir_uarm_f"] = (elbow - S).normalized()
            p2["_dir_farm_f"] = (S + n * d - elbow).normalized()
            p2["_dir_hand_f"] = p2["_dir_farm_f"]
            new = self._fk(p2)
        return new

    def _fk(self, pose: dict) -> dict[str, Matrix]:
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
                rot = Matrix.Rotation(math.radians(pose.get("hip_twist", 0.0)), 4, self.up) \
                    @ Matrix.Rotation(math.radians(pose["tilt"]), 4, self.right)
                head = rest.translation + self.fwd * dx + self.up * dz
                m = Matrix.Translation(head) @ rot @ Matrix.Translation(-rest.translation) @ rest
                m.translation = head
            j = self.joint_of.get(b.name)
            if j in pose and j != "root":
                head = m.translation.copy()
                rest_rot = rest.to_3x3()
                cur_dir = rest_rot.col[1].normalized()
                target = pose.get("_dir_" + j)
                if target is None:
                    cal = self.spec.calib.get(j, 0.0)
                    back_foot = j in ("foot_n", "foot_f") and math.cos(math.radians(pose[j])) < -0.5
                    if back_foot:
                        cal = -cal                  # 脚尖朝身后（写 180 上下 60° 以内）：“踩平”的角度也镜像，180 = 朝后踩平
                    target = self.dir_of(pose[j] + cal, pose.get(j + "_z", 0.0))
                # 在静止方向的基础上，先绕“朝镜头轴”把骨头放回侧视平面里再转到目标角度：
                # 用最小旋转，扭转保持静止时的样子
                pre = None
                if target is not None and pose.get("_dir_" + j) is None and j in ("foot_n", "foot_f") \
                        and math.cos(math.radians(pose[j])) < -0.5:
                    # 脚尖朝身后（和静止时反向）：最小旋转会把脚翻成脚底朝天，
                    # 所以先绕竖轴把脚掉个头（脚底还朝下），再补剩下的俯仰
                    ch = cur_dir - self.up * cur_dir.dot(self.up)
                    th = target - self.up * target.dot(self.up)
                    if ch.length > 1e-4 and th.length > 1e-4 and ch.dot(th) < 0.0:
                        ch.normalize(); th.normalize()
                        yaw = math.atan2(ch.cross(th).dot(self.up), ch.dot(th))
                        pre = Matrix.Rotation(yaw, 3, self.up)
                if pre is not None:
                    q = (pre @ cur_dir).rotation_difference(target)
                    rot3 = q.to_matrix() @ pre @ rest_rot
                else:
                    q = cur_dir.rotation_difference(target)
                    rot3 = q.to_matrix() @ rest_rot
                tw = 0.0
                if j == "chest":
                    tw = pose.get("twist", 0.0)
                elif j == "spine":
                    tw = pose.get("twist", 0.0) * 0.4
                elif j == "sword":
                    tw = pose.get("sword_roll", 0.0)
                elif j == "head":
                    tw = pose.get("head_yaw", 0.0)
                if tw:
                    rot3 = Matrix.Rotation(math.radians(tw), 3, target) @ rot3
                if j == "chest" and pose.get("roll", 0.0):
                    rot3 = Matrix.Rotation(math.radians(pose["roll"]), 3, self.fwd) @ rot3
                m = Matrix.Translation(head) @ rot3.to_4x4()
                k = pose.get("_size_" + j)
                if k and abs(k - 1.0) > 1e-4:
                    m = m @ Matrix.Scale(k, 4)      # 握拳：手没有指骨，握住东西时整只手缩小一些代替张开的五指
            new[b.name] = m
        return new

    def grounded(self, pose: dict) -> dict:
        """把根骨上下挪动，让最低的脚尖/脚跟正好落在地面上（落地帧、跑步都用）。
        pose 里可以写 floor（米）：这一帧"地面"相对脚底原点的高度，翻窗这种从高处落下的动作用它
        一帧帧把脚往下放；root 里的上下位移当作"离地多高"（跑步腾空那几帧）。"""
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
        out["root"] = (dx, dz + rest_min - cur + pose.get("floor", 0.0))
        return out

    def _foot_low(self, mats: dict, side: str) -> float:
        """这条腿（n 近侧 / f 远侧）的脚踝、脚尖里最低的那个点离脚底原点多高。"""
        zs = []
        for j in ("foot_" + side, "shin_" + side):
            name = self.spec.bones[j]
            m = mats[name]
            zs.append((m @ Vector((0.0, self.arm.data.bones[name].length, 0.0))).dot(self.up))
            if j.startswith("foot"):
                zs.append(m.translation.dot(self.up))
        return min(zs)

    def planted(self, pose: dict, support: str = "n", lift: bool = False) -> dict:
        """两只脚都踩实（grounded() 只保证最低的那只脚着地，另一只可能悬着几厘米）。

        身子的高度由支撑腿（默认近侧 = 前腿）决定：前腿怎么弯是摆姿势的人写死的，骨盆沉多少看它。
        另一条腿整条绕胯转（大腿、小腿加同一个角度，膝盖弯多少不变，蹬直的还是蹬直的），
        转到脚刚好落地：往后蹬的腿会顺势再往后滑出去一点。
        support="f" = 远侧腿（左腿）是支撑腿：上步换了前脚、或者重心坐在后腿上的姿势用。
        lift=True = 另一只脚是有意离地的（跑动中的后脚），只按支撑腿定身高，不去转另一条腿。"""
        other = "f" if support == "n" else "n"
        feet = [self.spec.bones[j] for j in ("foot_n", "foot_f", "shin_n", "shin_f")]

        def rest_low():
            zs = []
            for name in feet:
                bn = self.arm.data.bones[name]
                m = self.rest[name]
                zs.append(m.translation.dot(self.up))
                zs.append((m @ Vector((0.0, bn.length, 0.0))).dot(self.up))
            return min(zs)
        base = rest_low()
        out = dict(pose)
        dx, dz = out["root"]
        cur = self._foot_low(self.solve(out), support)
        out["root"] = (dx, dz + base - cur + out.get("floor", 0.0))
        floor = base + out.get("floor", 0.0)
        if lift:
            return out

        def gap(delta):
            q = dict(out)
            q["thigh_" + other] = out["thigh_" + other] + delta
            q["shin_" + other] = out["shin_" + other] + delta
            return self._foot_low(self.solve(q), other) - floor, q
        g0, _ = gap(0.0)
        if abs(g0) < 0.004:
            return out
        # 腿在身后（角度 < -90）：角度再减 = 更平 = 脚更高。腿在身前则相反。
        back = out["thigh_" + other] + out["shin_" + other] < -180.0
        lo, hi = (-45.0, 0.0) if (g0 < 0) == back else (0.0, 45.0)
        glo, _ = gap(lo)
        ghi, _ = gap(hi)
        if glo * ghi > 0:                      # 转到头也够不着 / 抬不起来：保持原样
            return out
        for _ in range(18):
            mid = (lo + hi) / 2.0
            gm, q = gap(mid)
            if gm * glo <= 0:
                hi = mid
            else:
                lo, glo = mid, gm
        return gap((lo + hi) / 2.0)[1]

    def keep_blade_up(self, pose: dict, blade_len: float, margin: float = 0.04) -> dict:
        """刀尖不许扎进地里：如果这一帧刀尖低于地面，就把刀往水平方向抬到刚好离地。"""
        name = self.spec.bones.get("sword")
        if not name or "sword" not in pose:
            return pose
        head = self.solve(pose)[name].translation
        h0 = head.dot(self.up) - self.ground_z - pose.get("floor", 0.0)
        a = math.radians(pose["sword"])
        if h0 + blade_len * math.sin(a) >= margin:
            return pose
        s = max(-1.0, min(1.0, (margin - h0) / blade_len))
        lim = math.degrees(math.asin(s))
        out = dict(pose)
        out["sword"] = lim if math.cos(a) >= 0 else 180.0 - lim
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
