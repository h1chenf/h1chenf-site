"""连续运动层：把“几张关键姿势”连成每个 tick（1/60 秒）都在动的一整段，给主角刀法用（12-21 试做）。

为什么要有它：moves_blade_anim.py 的做法是“关键姿势 + 两张之间按同一个进度混出来的过程图 + 每张停几个 tick”。
量下来九招有六成时间画面是一张静止的图，脚贴着地往前滑，全身关节同时起、同时停——看着像僵尸。
这里换成三件事（参考暗影格斗的做法：手工关键姿势 + 重心 / 支点约束，不用动捕）：

  1. 脚有落点。每只脚是一条“踩住 / 迈步”的时间线：踩住的时候脚尖钉在世界坐标里一个点上不动，
     要挪位置就抬脚迈过去；腿怎么弯由胯和脚踝的位置反解（两骨 IK），够不着就先提脚跟。
     人往前走多少不再查位移表，是胯沿着一条平滑的线走出来的。
  2. 身体各部分错开时间。关键姿势是同一张，但胯最先到，然后腰、胸、上臂、前臂、手、刀依次晚一点到
     （DELAY，单位 tick）。出刀时胯和腰先转过去、快到位了刀才甩出来；收的时候也是身子先停、刀后停。
  3. 没有死停。到位用“先快后慢”的曲线（到了以后还在一点点往里沉），下摆是弹簧（人停了布还会荡一下）。

关键姿势本身不改：还是 moves_blade.py 里用户验收过的那些，角度原样拿来当锚点。

12-21 第二版加（用户看完第一版说“躯干、脖子、头完全不动”）：
  4. 躯干和头有自己的戏。关键姿势里三刀的躯干姿态本来就差不多（硬约束把前倾、拧转框死了），光靠在关键姿势
     之间插值，躯干就是一块不动的板。所以多了一层“加在上面的小动作”（accent）：背的弯曲、整个上身的起伏、
     肩线侧倾、点头 / 抬头、胯的缓冲。它们在判定那一 tick 都是 0（砍中那一下还是验收过的姿势），
     只在关键姿势之间和前后起作用。头比胯还早一点到（先看，身子再跟上）。停住以后有呼吸。

用法见 flow_jjj.py（断水 → 逆鳞 → 折竹 三连）。
"""
from __future__ import annotations

import math

from mathutils import Vector

from planar_pose import NEUTRAL, full_pose

TICK_HZ = 60

# 画面里的角度（要走“最短的那边”）
ANGLE = ["spine", "chest", "neck", "head", "uarm_n", "farm_n", "hand_n", "sword", "uarm_f", "farm_f", "hand_f"]
# 普通的数（直接插值）
LINEAR = ["twist", "hip_twist", "tilt", "sword_roll", "head_yaw", "dz", "foot_n", "foot_f",
          "uarm_n_z", "farm_n_z", "hand_n_z", "sword_z", "uarm_f_z", "farm_f_z", "hand_f_z", "head_z"]
CHANNELS = ANGLE + LINEAR

# 每个部分比胯晚几个 tick 到（“胯先动，刀最后到”）。scale() 可以整体放大（重招拖得更开）
DELAY = {
    "dz": 0.0, "hip_twist": 0.0, "tilt": 0.0, "foot_n": 0.0, "foot_f": 0.0,
    # 腰、胸一节比一节晚：胯先走，背就会自己弯一下再跟上。头反过来，比胯还早（先看过去，身子再跟上）
    "spine": 0.8, "twist": 1.4, "chest": 1.6, "neck": -0.3, "head": -1.0, "head_yaw": -1.0, "head_z": -1.0,
    # 握刀的手臂整条比身子晚 2 个多 tick，手臂里面只错开一点点：出刀到位那一下上臂、前臂、刀要是一条线
    "uarm_n": 2.3, "uarm_n_z": 2.3, "farm_n": 2.6, "farm_n_z": 2.6, "hand_n": 2.8, "hand_n_z": 2.8,
    "sword": 3.0, "sword_z": 3.0, "sword_roll": 3.0,
    "uarm_f": 1.4, "uarm_f_z": 1.4, "farm_f": 2.0, "farm_f_z": 2.0, "hand_f": 2.4, "hand_f_z": 2.4,
}


# 加在关键姿势上面的小动作（度；dz 是米）。每一种会按比例加到几个部分上：
#   lean  整个上身的起伏（> 0 = 直起来一点，< 0 = 再压下去一点）
#   curl  背的弯曲（> 0 = 挺胸、背往后张开，< 0 = 含胸、往前卷）
#   nod   头（> 0 = 抬头，< 0 = 收下巴、点头）
#   roll  肩线侧倾（> 0 = 握刀那侧的肩往下沉）
#   dz    胯上下的缓冲（米）
#   yaw   头转向（< 0 = 脸转向镜头）
ACCENTS = {
    "lean": {"spine": 1.0, "chest": 1.0, "neck": 0.5},
    "curl": {"chest": 1.0, "neck": 0.5},
    "nod": {"head": 1.0, "neck": 0.4},
    "roll": {"roll": 1.0},
    "dz": {"dz": 1.0},
    "yaw": {"head_yaw": 1.0},
}


GROUPS = {
    "arm": ["uarm_n", "farm_n", "hand_n", "sword", "uarm_n_z", "farm_n_z", "hand_n_z", "sword_z", "sword_roll"],
    "off": ["uarm_f", "farm_f", "hand_f", "uarm_f_z", "farm_f_z", "hand_f_z"],
    "trunk": ["spine", "chest", "neck", "head", "twist", "head_yaw", "head_z"],
    "pelvis": ["dz", "hip_twist", "tilt", "foot_n", "foot_f"],
}
GROUP_OF = {c: g for g, cs in GROUPS.items() for c in cs}


def ease(u: float, kind) -> float:
    u = max(0.0, min(1.0, u))
    if isinstance(kind, tuple):                  # ("in", 指数) / ("out", 指数)
        k, p = kind
        return u ** p if k == "in" else 1.0 - (1.0 - u) ** p
    if kind == "in":                             # 越走越快，到位那一下是“甩到头”
        return u ** 2.2
    if kind == "out":                            # 先快后慢：大部分路一开始就走完，剩下的慢慢沉进去（不死停）
        return 1.0 - (1.0 - u) ** 3
    if kind == "io":
        return u * u * (3.0 - 2.0 * u)
    if kind == "io2":
        return u * u * u * (u * (6.0 * u - 15.0) + 10.0)
    return u


def _short(d: float) -> float:
    return (d + 180.0) % 360.0 - 180.0


class Track:
    """一个部分（一个关节角度或一个数）的时间线：[(时间, 值, 怎么走到这里)]。"""

    def __init__(self, name: str, angle: bool):
        self.name, self.angle = name, angle
        self.keys: list[tuple[float, float, object]] = []

    def add(self, t: float, v: float, kind="io", turn: int = 0):
        """turn：角度强制往哪边转（+1 逆时针 / -1 顺时针 / 0 走最短的那边）。"""
        if self.keys and self.angle:
            pv = self.keys[-1][1]
            d = _short(v - pv)
            if turn > 0 and d < 0:
                d += 360.0
            elif turn < 0 and d > 0:
                d -= 360.0
            v = pv + d
        self.keys.append((t, v, kind))

    def at(self, t: float) -> float:
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0, _), (t1, v1, k1) in zip(ks, ks[1:]):
            if t < t1:
                return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0), k1)
        return ks[-1][1]


def pchip(knots: list[tuple[float, float]]):
    """过一串点的平滑曲线，不来回晃（单调三次）。胯的前后位置用它：速度连续，不会每到一个姿势就顿一下。"""
    xs = [k[0] for k in knots]
    ys = [k[1] for k in knots]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])

    def f(x: float) -> float:
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(j for j in range(n - 1) if xs[j] <= x)
        t = (x - xs[i]) / h[i]
        h00 = 2 * t ** 3 - 3 * t ** 2 + 1
        h10 = t ** 3 - 2 * t ** 2 + t
        h01 = -2 * t ** 3 + 3 * t ** 2
        h11 = t ** 3 - t ** 2
        return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]
    return f


class Foot:
    """一只脚的落点时间线。plant(到什么时候, 脚尖在世界里的 x)；step(到什么时候落地, 新的 x, 抬多高, 脚尖怎么带)。"""

    def __init__(self, x0: float):
        self.segs: list[dict] = []
        self.x, self.t = x0, 0.0

    def plant(self, until: float):
        self.segs.append(dict(kind="plant", t0=self.t, t1=until, x=self.x))
        self.t = until
        return self

    def step(self, until: float, x: float, lift: float = 0.05, dip: float = 25.0, bias: float = 1.0, hang: float = 0.0):
        """dip：迈步半路脚尖往下耷多少度；bias < 1 = 前半程走得多（踏步），> 1 = 后半程才甩出去；
        hang：0..1，半路在身下多悬一会儿（提膝蓄着再踏出去）。"""
        self.segs.append(dict(kind="step", t0=self.t, t1=until, x0=self.x, x1=x, lift=lift, dip=dip, bias=bias, hang=hang))
        self.t, self.x = until, x
        return self

    def at(self, t: float) -> dict:
        for s in self.segs:
            if t < s["t1"] or s is self.segs[-1]:
                if s["kind"] == "plant":
                    return dict(planted=True, x=s["x"], z=0.0, u=0.0, seg=s)
                u = max(0.0, min(1.0, (t - s["t0"]) / (s["t1"] - s["t0"])))
                e = ease(u ** s["bias"], "io")
                if s["hang"] > 0.0:                    # 中间那段走得慢：两头照常，半路悬住
                    k = s["hang"]
                    e = (1 - k) * e + k * (0.5 + 4.0 * (ease(u, "io") - 0.5) ** 3)
                z = s["lift"] * math.sin(math.pi * u) ** 0.85
                return dict(planted=False, x=s["x0"] + (s["x1"] - s["x0"]) * e, z=z, u=u, seg=s)
        raise RuntimeError


class Flow:
    """一段连续动作。先 key() 放关键姿势、给两只脚排落点、给胯排前后位置，再 build() 得到每个 tick 的完整姿势。"""

    def __init__(self, R):
        self.R, self.P = R, R.poser
        b = R.spec.bones
        bones = self.P.arm.data.bones
        self.L1 = {s: bones[b["thigh_" + s]].length for s in "nf"}
        self.L2 = {s: bones[b["shin_" + s]].length for s in "nf"}
        self.LF = {s: bones[b["foot_" + s]].length for s in "nf"}
        self.cal = {s: R.spec.calib["foot_" + s] for s in "nf"}
        self.tracks = {c: Track(c, c in ANGLE) for c in CHANNELS}
        self.feet: dict[str, Foot] = {}
        self.root_x = None
        self.scale_knots = [(0.0, 1.0)]
        self.grip_knots = [(0.0, 0.0)]
        self.grip_len = 0.15
        self.grip_pull = False                      # True = 远侧手够不着刀柄时，握刀的手连刀一起让过去（折竹锁版不开）
        self.fist = 1.0                             # <1 = 双手握刀时两只手缩到这个比例（握拳的剪影）
        self.sword_paths: list[dict] = []
        self.acc_keys: dict[str, list[tuple[float, float]]] = {k: [] for k in ACCENTS}
        self._acc_fn = None
        self.breath = None
        self.yaw_fn = None                  # 整个人绕竖轴转（旋身）：tick → 度
        self.yaw_about: list[tuple[float, str]] = []    # [(从哪个 tick 起, 绕哪只脚 "n"/"f"/"" = 胯)]
        self.log: list[str] = []

    # ---- 关键姿势 ----
    def measure(self, pose: dict) -> dict:
        """把一张关键姿势踩到地上，量出：胯离地多高（dz）、两只脚尖相对根骨在前后方向的位置。"""
        p = self.R.prepare([pose], ground=True, plant=True)[0]
        mats = self.P.solve(p)
        out = {"dz": p["root"][1], "pose": p}
        for s in "nf":
            fb = self.P.arm.data.bones[self.R.spec.bones["foot_" + s]]
            toe = mats[fb.name] @ Vector((0.0, fb.length, 0.0))
            out["toe_" + s] = toe.dot(self.P.fwd) - p["root"][0]
        return out

    def key(self, t: float, pose: dict, kind="io", turn: dict | None = None, only: list | None = None):
        """在“胯的时间”t 放一张关键姿势（别的部分按 DELAY 晚到）。only：只给这几个部分加（半路修路线用）。
        kind 可以是一个字典，按组给不同的走法：{"*": "in", "arm": ("in", 1.6)}，组见 GROUPS。"""
        if only is None:
            m = self.measure(pose)
            p = m["pose"]
            vals = {c: p.get(c, 0.0) for c in CHANNELS}
            vals["dz"] = m["dz"]
        else:
            vals = {c: pose[c] for c in only}
        for c, v in vals.items():
            k = kind
            if isinstance(kind, dict):
                k = kind.get(c, kind.get(GROUP_OF.get(c, ""), kind.get("*", "io")))
            self.tracks[c].add(t, float(v), k, (turn or {}).get(c, 0))

    def sword_via(self, t0: float, t1: float, via: tuple[float, float], kind="io"):
        """刀在 t0 → t1（胯的时间，和 key() 一样）之间不按“画面角度”直着插，而是在空间里绕一条弧：
        从 t0 的方向出发，半路经过 via =（画面角度, 朝镜头多少度），到 t1 的方向。
        横斩、把刀从身前带到身后都要用它：这类动作刀是绕着身子在水平面里扫的，侧面看应该是“变短再变长”，
        按画面角度直着插会变成刀尖朝下从脚边捅过去。"""
        self.sword_paths.append(dict(t0=t0, t1=t1, via=via, kind=kind))

    def accent(self, name: str, keys: list[tuple[float, float]]):
        """给一种小动作（见 ACCENTS）排时间线：[(tick, 值), ...]，这里的 tick 是真实时间（不再按 DELAY 晚到）。
        中间用不来回晃的平滑曲线连起来：到了最大的地方自然慢下来，经过 0 的地方不停。
        规矩：判定那一 tick 一定写成 0——砍中那一下的姿势不许被它改掉。"""
        self.acc_keys[name] = sorted(self.acc_keys[name] + [(float(t), float(v)) for t, v in keys])
        self._acc_fn = None

    def yaw(self, keys: list[tuple[float, float]], about: list[tuple[float, str]] | None = None):
        """旋身：整个人绕竖轴转的时间线 [(tick, 度)]（真实时间，平滑曲线连；> 0 = 近侧往前、后背转向镜头）。
        about = [(从哪个 tick 起, "n"/"f"/"")]：绕哪只脚的脚尖拧（那只脚要正踩着），"" = 绕胯（腾空时）。
        转的那只脚不挪地方；另一只脚照 Foot 的时间线迈，被身子带着划一个圈。转满 360 的整数倍就回到正常。"""
        self.yaw_fn = pchip([(float(t), float(v)) for t, v in keys])
        self.yaw_about = sorted(about or [(0.0, "")])

    def breathe(self, t0: float, period: float = 84.0, chest: float = 2.0, dz: float = 0.006, fade: float = 18.0):
        """从 t0 起有呼吸：胸口一张一合（度）、胯跟着微微起伏（米），period 是一口气多少个 tick。"""
        self.breath = dict(t0=t0, period=period, chest=chest, dz=dz, fade=fade)

    def _accents(self, t: float) -> dict:
        if self._acc_fn is None:
            self._acc_fn = {}
            for k, ks in self.acc_keys.items():
                if len(ks) >= 2:
                    self._acc_fn[k] = pchip(ks)
        out = {k: f(t) for k, f in self._acc_fn.items()}
        br = self.breath
        if br and t > br["t0"]:
            w = ease((t - br["t0"]) / br["fade"], "io")
            ph = 2.0 * math.pi * (t - br["t0"]) / br["period"]
            out["curl"] = out.get("curl", 0.0) + w * br["chest"] * math.sin(ph)
            out["roll"] = out.get("roll", 0.0) - w * br["chest"] * 0.35 * math.sin(ph - 0.5)
            out["dz"] = out.get("dz", 0.0) + w * br["dz"] * math.sin(ph - 0.9)
            out["nod"] = out.get("nod", 0.0) - w * br["chest"] * 0.3 * math.sin(ph - 0.6)
        return out

    @staticmethod
    def _dir3(a: float, z: float) -> tuple[float, float, float]:
        ar, zr = math.radians(a), math.radians(z)
        return math.cos(ar) * math.cos(zr), math.sin(ar) * math.cos(zr), math.sin(zr)      # (前, 上, 朝镜头)

    def _sword_dir(self, tau: float):
        for sp in self.sword_paths:
            if sp["t0"] <= tau <= sp["t1"]:
                A = self._dir3(self.tracks["sword"].at(sp["t0"]), self.tracks["sword_z"].at(sp["t0"]))
                B = self._dir3(self.tracks["sword"].at(sp["t1"]), self.tracks["sword_z"].at(sp["t1"]))
                V = self._dir3(*sp["via"])
                C = [2 * v - (a + b) / 2 for a, b, v in zip(A, B, V)]       # 控制点：让弧线在半路正好经过 via
                e = ease((tau - sp["t0"]) / (sp["t1"] - sp["t0"]), sp["kind"])
                d = [(1 - e) ** 2 * a + 2 * e * (1 - e) * c + e * e * b for a, b, c in zip(A, B, C)]
                n = math.sqrt(sum(v * v for v in d)) or 1.0
                d = [v / n for v in d]
                return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.asin(max(-1.0, min(1.0, d[2]))))
        return None

    def scale(self, t: float) -> float:
        ks = self.scale_knots
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t < t1:
                return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
        return ks[-1][1]

    def grip(self, t: float) -> float:
        ks = self.grip_knots
        if t <= ks[0][0]:
            return ks[0][1]
        for (t0, v0), (t1, v1) in zip(ks, ks[1:]):
            if t < t1:
                return v0 + (v1 - v0) * ease((t - t0) / (t1 - t0), "io")
        return ks[-1][1]

    # ---- 每个 tick ----
    def _xz(self, v: Vector) -> tuple[float, float]:
        return v.dot(self.P.fwd), v.dot(self.P.up) - self.P.ground_z

    def _ankle(self, s: str, toe: tuple[float, float], pitch: float) -> tuple[float, float]:
        a = math.radians(pitch + self.cal[s])
        return toe[0] - self.LF[s] * math.cos(a), toe[1] - self.LF[s] * math.sin(a)

    def _ik(self, s: str, hip, ank):
        dx, dz = ank[0] - hip[0], ank[1] - hip[1]
        l1, l2 = self.L1[s], self.L2[s]
        d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-5, math.hypot(dx, dz)))
        a = math.atan2(dz, dx)
        al = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
        be = math.acos(max(-1.0, min(1.0, (l2 * l2 + d * d - l1 * l1) / (2 * l2 * d))))
        return math.degrees(a + al), math.degrees(a - be)       # 膝盖朝前

    def _pull_near(self, pose: dict, g: float) -> dict:
        """双手握刀时远侧手够不着刀柄：握刀的手（连刀一起）朝远侧肩让过去一点，刚好让远侧手握得上。
        只挪手的位置，刀的指向不变；握刀臂按原来肘的朝向重解两骨 IK。"""
        P, b = self.P, self.R.spec.bones
        m = P.solve(pose)
        sw = m[b["sword"]]
        tgt = sw.translation - sw.to_3x3().col[1].normalized() * self.grip_len
        sf = m[b["uarm_f"]].translation
        bones = P.arm.data.bones
        reach = (bones[b["uarm_f"]].length + bones[b["farm_f"]].length) * 0.985
        v = tgt - sf
        if v.length <= reach:
            return pose
        shift = -v.normalized() * (v.length - reach) * g
        S, E, W = m[b["uarm_n"]].translation, m[b["farm_n"]].translation, m[b["hand_n"]].translation
        l1, l2 = (E - S).length, (W - E).length
        w = W + shift - S
        d = max(abs(l1 - l2) + 1e-4, min(l1 + l2 - 1e-4, w.length))
        n = w.normalized()
        a = (l1 * l1 - l2 * l2 + d * d) / (2.0 * d)
        h = math.sqrt(max(0.0, l1 * l1 - a * a))
        pole = (E - S) - n * (E - S).dot(n)
        pole = pole.normalized() if pole.length > 1e-5 else -P.up
        elbow = S + n * a + pole * h
        out = dict(pose)
        out["_dir_hand_n"] = m[b["hand_n"]].to_3x3().col[1].normalized()
        out["_dir_uarm_n"] = (elbow - S).normalized()
        out["_dir_farm_n"] = (S + n * d - elbow).normalized()
        return out

    def frame(self, t: float) -> dict:
        P, b = self.P, self.R.spec.bones
        sc = self.scale(t)
        pose = dict(NEUTRAL)
        for c in CHANNELS:
            pose[c] = self.tracks[c].at(t - DELAY.get(c, 0.0) * sc)
        sv = self._sword_dir(t - DELAY["sword"] * sc)
        if sv is not None:
            pose["sword"], pose["sword_z"] = sv
        for name, v in self._accents(t).items():
            for c, k in ACCENTS[name].items():
                pose[c] = pose.get(c, 0.0) + k * v
        dz = pose.pop("dz")
        pose["root"] = (self.root_x(t), dz)
        pose = full_pose(pose)
        # 远侧手握刀柄：按 g 在“自己摆的位置”和“握到柄上”之间过渡，免得一下子吸过去
        g = self.grip(t)
        if g > 0.0:
            if self.fist < 1.0:                     # 握拳：两只手握上刀柄时缩成拳头大小（模型的手是张开的五指，没有指骨）
                pose["_size_hand_n"] = pose["_size_hand_f"] = 1.0 - (1.0 - self.fist) * g
            if self.grip_pull:
                pose = self._pull_near(pose, g)
            q = dict(pose)
            q["grip2"] = self.grip_len
            mi = P.solve(q)
            mf = P.solve(pose)
            for j in ("uarm_f", "farm_f"):
                di = mi[b[j]].to_3x3().col[1].normalized()
                df = mf[b[j]].to_3x3().col[1].normalized()
                pose["_dir_" + j] = (df.lerp(di, g)).normalized()
            pose["_dir_hand_f"] = pose["_dir_farm_f"]
        mats = P.solve(pose)
        slip = {}
        for s in "nf":
            ft = self.feet[s].at(t)
            hip = self._xz(mats[b["thigh_" + s]].translation)
            reach = (self.L1[s] + self.L2[s]) * 0.992
            pitch = pose["foot_" + s]
            if not ft["planted"]:
                sg, u = ft["seg"], ft["u"]
                p0 = min(self.tracks["foot_" + s].at(sg["t0"]), -18.0)      # 离地那一下脚跟已经提着
                p1 = self.tracks["foot_" + s].at(sg["t1"])
                pitch = p0 + (p1 - p0) * ease(u, "io") - sg["dip"] * math.sin(math.pi * u) ** 1.2
            else:
                # 踩着的脚：胯还没越过脚尖时脚掌是平的（它在承重）；胯越到前面去了，脚跟才允许提起来
                ahead = hip[0] - ft["x"]
                allow = 75.0 * max(0.0, min(1.0, (ahead + 0.05) / 0.5))
                pitch = max(pitch, -allow)
            toe = (ft["x"], ft["z"])
            ank = self._ankle(s, toe, pitch)
            if math.dist(hip, ank) > reach:
                # 够不着：踩着的脚先把脚跟提起来（脚尖不动）；还不够，迈着的脚就少伸一点
                lo, hi = -88.0, pitch
                if math.dist(hip, self._ankle(s, toe, lo)) <= reach:
                    for _ in range(20):
                        mid = (lo + hi) / 2
                        if math.dist(hip, self._ankle(s, toe, mid)) <= reach:
                            lo = mid
                        else:
                            hi = mid
                    pitch = lo
                    ank = self._ankle(s, toe, pitch)
                else:
                    pitch = lo if ft["planted"] else pitch
                    ank = self._ankle(s, toe, pitch)
                    v = (ank[0] - hip[0], ank[1] - hip[1])
                    k = reach / math.hypot(*v)
                    ank2 = (hip[0] + v[0] * k, hip[1] + v[1] * k)
                    slip[s] = math.dist(ank, ank2)
                    ank = ank2
            th, sh = self._ik(s, hip, ank)
            pose["thigh_" + s], pose["shin_" + s], pose["foot_" + s] = th, sh, pitch
        pose["_slip"] = slip
        if self.yaw_fn is not None:
            y = self.yaw_fn(t)
            if abs(y) > 1e-4:
                pose["yaw"] = y
                ab = ""
                for t0, a in self.yaw_about:
                    if t >= t0:
                        ab = a
                if ab:
                    pose["yaw_about"] = ab
        return pose

    def build(self, n_ticks: int) -> list[dict]:
        frames = [self.frame(float(i)) for i in range(n_ticks)]
        cloth(frames)
        for p in frames:                                  # 刀尖不许扎进地里：真扎了就把刀往水平抬到刚好离地
            q = self.probe(p)
            if q["tip"][1] < 0.02:
                zc = math.cos(math.radians(p.get("sword_z", 0.0))) or 1e-3
                s = max(-1.0, min(1.0, (0.02 - q["hilt"][1]) / (self.R.blade_len * zc)))
                lim = math.degrees(math.asin(s))
                p["sword"] = lim if math.cos(math.radians(p["sword"])) >= 0 else 180.0 - lim
                p["_lifted"] = True
        return frames

    # ---- 量 ----
    def probe(self, pose: dict) -> dict:
        """这一帧里脚尖、脚踝、刀柄、刀尖、胯在世界里的位置（前后, 高度），自检用。"""
        P, b = self.P, self.R.spec.bones
        mats = P.solve(pose)
        bones = P.arm.data.bones
        out = {}
        for s in "nf":
            fb = bones[b["foot_" + s]]
            out["toe_" + s] = self._xz(mats[fb.name] @ Vector((0.0, fb.length, 0.0)))
            out["ank_" + s] = self._xz(mats[fb.name].translation)
        sw = mats[b["sword"]]
        out["hilt"] = self._xz(sw.translation)
        out["tip"] = self._xz(sw.translation + sw.to_3x3().col[1].normalized() * self.R.blade_len)
        out["hips"] = self._xz(mats[b["root"]].translation)
        return out


def cloth(frames: list[dict]) -> None:
    """下摆：四片布各两节，都是弹簧。上节被腿顶着走，下节拖在上节后面；人往前冲布往后拖，人一停布还会往前荡一下。"""
    dt = 1.0 / TICK_HZ
    n = len(frames)
    xs = [p["root"][0] for p in frames]
    state = {}
    for i, p in enumerate(frames):
        vx = (xs[min(i + 1, n - 1)] - xs[max(i - 1, 0)]) / (dt * (min(i + 1, n - 1) - max(i - 1, 0)) or dt)
        drag = max(-30.0, min(45.0, vx * 6.5))
        tn, tf = p["thigh_n"], p["thigh_f"]
        # 旋身：转得越快下摆甩得越开（前后两片一起张开）
        ya, yb = frames[max(i - 1, 0)].get("yaw", 0.0), frames[min(i + 1, n - 1)].get("yaw", 0.0)
        spin = min(26.0, abs(yb - ya) / (min(i + 1, n - 1) - max(i - 1, 0) or 1) * 1.1)
        tgt1 = {
            "f": -90.0 + max(0.0, max(tn, tf) + 90.0) - drag * 0.15 + spin,
            "b": -90.0 + min(0.0, min(tn, tf) + 90.0) - drag * 0.5 - spin,
            "n": -90.0 + (tn + 90.0) * 0.95 - drag * 0.25,
            "s": -90.0 + (tf + 90.0) * 0.95 - drag * 0.25,
        }
        for k in "fbns":
            a1 = _spring(state, k + "1", tgt1[k], w=2 * math.pi * 5.0, z=0.7, dt=dt)
            extra = {"f": drag * 0.2, "b": drag * 0.6}.get(k, drag * 0.4)
            t2 = a1 + (-90.0 - a1) * 0.28 - extra
            a2 = _spring(state, k + "2", t2, w=2 * math.pi * 2.8, z=0.38, dt=dt)
            p[f"skirt_{k}1"], p[f"skirt_{k}2"] = a1, a2


def _spring(state: dict, key: str, target: float, w: float, z: float, dt: float) -> float:
    if key not in state:
        state[key] = [target, 0.0]
    x, v = state[key]
    for _ in range(2):                                   # 半步两次，稳一点
        h = dt / 2
        v += (w * w * (target - x) - 2 * z * w * v) * h
        x += v * h
    state[key] = [x, v]
    return x


def trunk_report(R, frames: list[dict], t_end: int, hits=()) -> dict:
    """躯干和头动了多少（自检用）。只看“相对胯”的运动：人整体往前走不算。
    用户看第一版时指出躯干、脖子、头完全不动——以后每做一招都量这个。"""
    P, b = R.poser, R.spec.bones
    bones = P.arm.data.bones

    def xz(v):
        return v.dot(P.fwd), v.dot(P.up)

    rows = []
    for p in frames:
        q = dict(p)
        for k in list(q):
            if k.startswith("_dir_") and not isinstance(q[k], Vector):
                q[k] = Vector(q[k])
        m = P.solve(q)
        root = xz(m[b["root"]].translation)
        hb = bones[b["head"]]
        top = xz(m[hb.name] @ Vector((0.0, hb.length, 0.0)))
        sn, sf = xz(m[b["uarm_n"]].translation), xz(m[b["uarm_f"]].translation)
        hd = m[b["head"]].to_3x3().col[1]
        rows.append(dict(
            lean=90.0 - p["spine"], curl=p["chest"] - p["spine"],
            head=math.degrees(math.atan2(hd.dot(P.up), hd.dot(P.fwd))),
            head_rel=(top[0] - root[0], top[1] - root[1]),
            sh_rel=((sn[0] + sf[0]) / 2 - root[0], (sn[1] + sf[1]) / 2 - root[1]),
            sh_slope=sn[1] - sf[1]))

    def rng(key, a, c):
        vs = [r[key] for r in rows[a:c]]
        return max(vs) - min(vs)

    def path(key, a, c):
        return round(sum(math.dist(rows[i][key], rows[i - 1][key]) for i in range(a + 1, c)) * 100, 1)

    def span(a, c):
        return {"上身前倾变化_度": round(rng("lean", a, c), 1), "背的弯曲变化_度": round(rng("curl", a, c), 1),
                "头俯仰变化_度": round(rng("head", a, c), 1), "肩线高低变化_cm": round(rng("sh_slope", a, c) * 100, 1),
                "头相对胯走过_cm": path("head_rel", a, c), "肩相对胯走过_cm": path("sh_rel", a, c)}

    out = {"整段（到收势前）": span(0, t_end)}
    cuts = [0] + list(hits) + [t_end]
    for i in range(len(cuts) - 1):
        out[f"tick {cuts[i]}–{cuts[i + 1]}"] = span(cuts[i], cuts[i + 1] + 1)
    frozen, run, worst = 0, 0, 0
    for i in range(1, t_end):
        still = math.dist(rows[i]["head_rel"], rows[i - 1]["head_rel"]) < 0.002 and \
            math.dist(rows[i]["sh_rel"], rows[i - 1]["sh_rel"]) < 0.002
        run = run + 1 if still else 0
        frozen += still
        worst = max(worst, run)
    out["头和肩相对胯几乎没动的tick（每tick不到2毫米）"] = frozen
    out["其中最长连续"] = worst
    tail = rows[t_end:]
    if len(tail) > 2:
        out["收势以后头相对胯走过_cm"] = path("head_rel", t_end, len(rows))
    return out
