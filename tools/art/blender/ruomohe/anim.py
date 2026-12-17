"""《烛城》城外精英「濡墨鹤」· 动作：关键姿势之间补帧，出逐帧图

关键姿势在 poses.py（POSES）。这里把它们排成一段段动作（CLIPS），在中间补帧：
  - 每一段从上一个关键到下一个关键按缓动曲线走（慢入慢出、快出、回弹……），不是匀速直线；
  - 身子、颈、喙、两腿各自的关键时间可以错开（off）：喙先到 = 眼睛领路；颈和喙晚到 = 惯性甩出去再落下（跟随动作）；
  - 髋走的路可以是样条（spline）或带弧（arc），落地的脚在两拍都踩地时原地不动、换位置时抬脚走弧（lift），
    离地的脚按“相对髋的角度 + 距离”插值，所以腿是扫过去的弧，不是直线滑；
  - 墨丝和长绦是弹簧：朝“重力 + 惯性”合成的方向垂，身子一快一停它们就甩、就晃，慢半拍才落定。
角度、坐标规矩同 poses.py：画面逆时针度数，0 = 朝右（鹤背后），180 = 朝左（鹤面朝的方向）；米，x 以静止两脚中点为 0。

用法：
  blender-py anim.py 输出目录/ 动作名 [--fps 12] [--ppm 110]      # 每帧一张透明图 + <动作名>.json（每帧关键点、外框、事件）
  python3 anim_strip.py 输出目录/ 动作名 逐帧图.png                 # 拼成逐帧胶片图（看节奏和弧线）
"""
import json
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import crane  # noqa: E402
import poses  # noqa: E402
from poses import ANK_B, ANK_F, NECK, POSES, Poser, ascr, wrap  # noqa: E402

SIM_FPS = 24            # 弹簧按这个帧率算（出图帧率是它的约数）
G = 9.8
REST_HIPS = (-0.12, 1.85)
REST_TORSO = 92.97
GROUND_Z = 0.2          # 脚踝低于这个高度算踩在地上


# ---------------------------------------------------------------- 缓动
def cubic_bezier(x1, y1, x2, y2):
    """CSS 那种 cubic-bezier(x1, y1, x2, y2)：u（时间进度）→ 值进度。"""
    def bx(t):
        return 3 * (1 - t) ** 2 * t * x1 + 3 * (1 - t) * t * t * x2 + t ** 3

    def by(t):
        return 3 * (1 - t) ** 2 * t * y1 + 3 * (1 - t) * t * t * y2 + t ** 3

    def f(u):
        if u <= 0.0:
            return 0.0
        if u >= 1.0:
            return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if bx(mid) < u:
                lo = mid
            else:
                hi = mid
        return by((lo + hi) / 2)
    return f


def out_back(s=1.70158):
    """快到、冲过头一点再退回来（勾住檐后那一下荡）。"""
    def f(u):
        u = min(max(u, 0.0), 1.0) - 1.0
        return 1.0 + (s + 1.0) * u ** 3 + s * u ** 2
    return f


EASE = {
    "lin": lambda u: min(max(u, 0.0), 1.0),
    "io": cubic_bezier(0.42, 0.0, 0.58, 1.0),        # 慢起慢停
    "in": cubic_bezier(0.55, 0.0, 0.85, 0.45),       # 越来越快（往下落、蓄满后松手）
    "out": cubic_bezier(0.15, 0.55, 0.35, 1.0),      # 一下出去、越来越慢（往上冲到顶）
    "snap": cubic_bezier(0.05, 0.85, 0.15, 1.0),     # 爆发：几乎第一帧就到
    "soft": cubic_bezier(0.3, 0.0, 0.2, 1.0),        # 起步稍慢、收得长
    "back": out_back(),
    "back_s": out_back(0.9),
}


# ---------------------------------------------------------------- 姿势 → 可插值的参数
class Rest:
    """静止时各骨在画面上的角度（插值要用“世界角度”，姿势表里没写的部位按身子带着转来补）。"""

    def __init__(self, P):
        self.neck = [P.rest_a(n) for n in NECK]
        h, _ = P.rest["head"]
        _, t = P.rest["beak2"]
        self.beak = ascr(t.x - h.x, t.z - h.z)


def resolve(spec, R):
    """姿势表的一条（可能缺项）→ 全部参数都有的字典。"""
    hips = tuple(spec.get("hips", REST_HIPS))
    torso = spec.get("torso", REST_TORSO)
    d_chest = (torso - REST_TORSO) + spec.get("spine", 0.0) + spec.get("chest", 0.0)
    neck = list(spec["neck"]) if spec.get("neck") else [a + d_chest for a in R.neck]
    st = spec.get("stretch", 1.0)
    st = list(st) if isinstance(st, (list, tuple)) else [st] * 4
    beak = spec["beak"] if "beak" in spec else R.beak + (neck[3] - R.neck[3])
    ankF, ankB = tuple(spec.get("ankF", ANK_F)), tuple(spec.get("ankB", ANK_B))
    on_ground = ankF[1] < GROUND_Z and ankB[1] < GROUND_Z
    return {
        "hips": hips, "torso": torso, "spine": spec.get("spine", 0.0), "chest": spec.get("chest", 0.0),
        "neck": neck, "stretch": st, "beak": beak,
        "ankF": ankF, "ankB": ankB, "footF": spec.get("footF", 0.0), "footB": spec.get("footB", 0.0),
        "bendF": float(spec.get("bendF") or 1), "bendB": float(spec.get("bendB") or 1),
        "rag": spec.get("rag", 0.5), "wind": spec.get("wind", 0.0),
        "splash": 1.0 if spec.get("splash", on_ground) else 0.0,
    }


def key_spec(k):
    """动作里的一拍：pose = 姿势表里的名字（或直接一个字典），set = 在它上面改几项。"""
    base = dict(POSES[k["pose"]]) if isinstance(k["pose"], str) else dict(k["pose"])
    base.update(k.get("set", {}))
    return base


# ---------------------------------------------------------------- 插值
PARTS = ("pos", "rot", "neck", "beak", "legF", "legB", "fx")


def unwrap_to(a, ref):
    return ref + wrap(a - ref)


def lerp(a, b, e):
    return a + (b - a) * e


class Track:
    """一个部位的一串（时间, 值, 缓动）。值是 resolve() 的字典（只取这个部位要的项）。"""

    def __init__(self, keys, part):
        self.part = part
        self.keys = []
        last = -1e9
        for k in keys:
            t = k["t"] + k.get("off", {}).get(part, 0.0)
            t = max(t, last + 1e-4)            # 错开后不能倒过来
            last = t
            self.keys.append((t, k))

    def seg(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return 0, 0, 0.0
        for i in range(len(ks) - 1):
            if t < ks[i + 1][0]:
                t0, t1 = ks[i][0], ks[i + 1][0]
                k1 = ks[i + 1][1]
                u = (t - t0) / (t1 - t0)
                ease = k1.get("ease", "io")
                if isinstance(ease, dict):
                    ease = ease.get(self.part, ease.get("*", "io"))
                return i, i + 1, EASE[ease](u)
        return len(ks) - 1, len(ks) - 1, 0.0


def hips_at(keys, i, j, e):
    """髋：直线、带弧（arc：往行进方向左侧鼓多少米，负数往右）或样条（两头的拍都写 spline）。"""
    a, b = keys[i]["R"]["hips"], keys[j]["R"]["hips"]
    if i == j:
        return a
    kb = keys[j]
    if keys[i].get("spline") and kb.get("spline"):
        p0 = keys[i - 1]["R"]["hips"] if i > 0 else a
        p3 = keys[j + 1]["R"]["hips"] if j + 1 < len(keys) else b
        m1 = ((b[0] - p0[0]) * 0.5, (b[1] - p0[1]) * 0.5)
        m2 = ((p3[0] - a[0]) * 0.5, (p3[1] - a[1]) * 0.5)
        t = e
        h00, h10, h01, h11 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
        return tuple(h00 * a[c] + h10 * m1[c] + h01 * b[c] + h11 * m2[c] for c in (0, 1))
    x, z = lerp(a[0], b[0], e), lerp(a[1], b[1], e)
    arc = kb.get("arc", 0.0)
    if arc:
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        s = math.sin(math.pi * e) * arc
        x, z = x - dz / L * s, z + dx / L * s
    return (x, z)


def foot_at(keys, i, j, e, sfx, hips_now):
    """脚踝：两拍都踩地且没挪 = 不动；都踩地但挪了 = 抬脚走一道弧（lift）或贴地滑（slide）；有一拍离地 = 相对髋按角度 + 距离扫过去。"""
    ka, kb = keys[i], keys[j]
    a, b = ka["R"]["ank" + sfx[-1]], kb["R"]["ank" + sfx[-1]]
    if i == j:
        return a
    ga, gb = a[1] < GROUND_Z, b[1] < GROUND_Z
    if ga and gb:
        if math.dist(a, b) < 0.02:
            return a
        lift = kb.get("lift", {}).get(sfx[-1], 0.0 if kb.get("slide") else 0.22)
        return (lerp(a[0], b[0], e), lerp(a[1], b[1], e) + lift * math.sin(math.pi * e))
    ha, hb = ka["R"]["hips"], kb["R"]["hips"]
    ra = (a[0] - ha[0], a[1] - ha[1])
    rb = (b[0] - hb[0], b[1] - hb[1])
    aa, ab = ascr(*ra), ascr(*rb)
    ab = aa + wrap(ab - aa) if not kb.get("spin_" + sfx[-1]) else aa + kb["spin_" + sfx[-1]]
    ang = math.radians(lerp(aa, ab, e))
    r = lerp(math.hypot(*ra), math.hypot(*rb), e)
    return (hips_now[0] + math.cos(ang) * r, hips_now[1] + math.sin(ang) * r)


def sample(clip, t):
    """动作在 t 秒时的全部参数（墨丝、长绦的弹簧另算）。"""
    keys = clip["_keys"]
    out = {}
    tr = clip["_tracks"]
    # 身子：位置和转向分开走
    out["hips"] = hips_at(keys, *tr["pos"].seg(t))
    i, j, e = tr["rot"].seg(t)
    a, b = keys[i]["R"], keys[j]["R"]
    out["torso"] = lerp(a["torso"], unwrap_to(b["torso"], a["torso"]) if not keys[j].get("spin") else a["torso"] + keys[j]["spin"], e)
    out["spine"] = lerp(a["spine"], b["spine"], e)
    out["chest"] = lerp(a["chest"], b["chest"], e)
    # 颈：每一节比上一节再晚一点（off["neck"] 是第四节的错开量，前面几节按比例）
    out["neck"], out["stretch"] = [], []
    for n in range(4):
        tn = t - clip.get("neck_wave", 0.0) * n
        i2, j2, e2 = tr["neck"].seg(tn)
        a2, b2 = keys[i2]["R"], keys[j2]["R"]
        out["neck"].append(lerp(a2["neck"][n], unwrap_to(b2["neck"][n], a2["neck"][n]), e2))
        out["stretch"].append(lerp(a2["stretch"][n], b2["stretch"][n], e2))
    i3, j3, e3 = tr["beak"].seg(t)
    a3, b3 = keys[i3]["R"], keys[j3]["R"]
    out["beak"] = lerp(a3["beak"], unwrap_to(b3["beak"], a3["beak"]), e3)
    for sfx in ("F", "B"):
        i4, j4, e4 = tr["leg" + sfx].seg(t)
        hips_now = out["hips"]
        out["ank" + sfx] = foot_at(keys, i4, j4, e4, "." + sfx, hips_now)
        a4, b4 = keys[i4]["R"], keys[j4]["R"]
        out["foot" + sfx] = lerp(a4["foot" + sfx], unwrap_to(b4["foot" + sfx], a4["foot" + sfx]), e4)
        out["bend" + sfx] = lerp(a4["bend" + sfx], b4["bend" + sfx], e4)
    i5, j5, e5 = tr["fx"].seg(t)
    a5, b5 = keys[i5]["R"], keys[j5]["R"]
    for k in ("rag", "wind", "splash"):
        out[k] = lerp(a5[k], b5[k], e5)
    # 呼吸：整段叠一点很慢的起伏（只在写了 breath 的动作里）
    br = clip.get("breath", 0.0)
    if br:
        ph = 2 * math.pi * t / clip.get("breath_t", 2.4)
        out["hips"] = (out["hips"][0], out["hips"][1] + br * 0.02 * math.sin(ph))
        out["neck"] = [a_ + br * 2.0 * math.sin(ph - 0.6 - k * 0.35) for k, a_ in enumerate(out["neck"])]
        out["beak"] += br * 2.5 * math.sin(ph - 2.0)
    return out


def prepare(clip, R):
    keys = []
    for k in clip["keys"]:
        k = dict(k)
        k["R"] = resolve(key_spec(k), R)
        keys.append(k)
    clip["_keys"] = keys
    clip["_tracks"] = {p: Track(keys, p) for p in PARTS}
    clip["_len"] = max(t for tr in clip["_tracks"].values() for t, _ in tr.keys)
    return clip


# ---------------------------------------------------------------- 墨丝、长绦：弹簧
RAG_CHAINS = (("rag.B1", "rag.B2", "rag.B3"), ("rag.F1", "rag.F2"))


class Springs:
    """每根墨丝一个角度弹簧，长绦每一节一个。目标方向 = 重力减去挂点加速度（等效重力）+ 风，
    所以身子往上一冲它们往下拽、往左一冲往右甩，停住后晃几下才落定。"""

    def __init__(self, P, drip_hz=1.6, drip_zeta=0.32, rag_hz=1.1, rag_zeta=0.38):
        self.P = P
        self.drips = [p.name for p in P.pb if p.name.startswith("drip")]
        self.w = {}
        for n in self.drips:
            self.w[n] = (2 * math.pi * drip_hz, drip_zeta)
        for ch in RAG_CHAINS:
            for i, n in enumerate(ch):
                self.w[n] = (2 * math.pi * rag_hz * (1.0 - 0.12 * i), rag_zeta)
        self.phi, self.vel = {}, {}
        self.hist = {}            # 挂点位置的最近三帧（算加速度）

    def _accel_tilt(self, name, dt):
        h = self.hist.get(name, [])
        if len(h) < 3:
            return 0.0
        (x0, z0), (x1, z1), (x2, z2) = h[-3:]
        ax, az = (x2 - 2 * x1 + x0) / dt / dt, (z2 - 2 * z1 + z0) / dt / dt
        d = wrap(math.degrees(math.atan2(-G - az, -ax)) + 90.0)
        return max(-70.0, min(70.0, d))

    def step(self, prm, dt, settle=False):
        """prm = sample() 的结果（身子、颈、腿已经摆好之后调）。settle：直接放到目标上（动作开头）。"""
        P = self.P
        wind, g = prm["wind"], prm["rag"]
        bpy.context.view_layer.update()
        for n in self.drips + [x for ch in RAG_CHAINS for x in ch]:
            hd = P.pb[n].head
            self.hist.setdefault(n, []).append((hd.x, hd.z))
            self.hist[n] = self.hist[n][-3:]
        targets = {}
        for n in self.drips:
            targets[n] = (wind + self._accel_tilt(n, dt), None)
        for ch in RAG_CHAINS:
            for i, n in enumerate(ch):
                targets[n] = (wind * 0.6 * (i + 1) / len(ch) + self._accel_tilt(n, dt) * (0.6 + 0.4 * g), i)
        # 墨丝：世界偏角 phi（相对静止时的垂向）
        for n in self.drips:
            self._spring(n, targets[n][0], dt, settle)
            P.rot(n, wrap(self.phi[n] - P.D(P.pb[n].parent.name)))
        for ch in RAG_CHAINS:
            for i, n in enumerate(ch):
                par = P.pb[n].parent.name
                d_par = P.D(par)
                tgt = (1.0 - g) * d_par + targets[n][0]
                self._spring(n, tgt, dt, settle)
                P.rot(n, wrap(self.phi[n] - d_par))

    def _spring(self, n, tgt, dt, settle):
        if settle or n not in self.phi:
            self.phi[n], self.vel[n] = tgt, 0.0
            return
        w, z = self.w[n]
        sub = 4
        h = dt / sub
        for _ in range(sub):
            acc = w * w * wrap(tgt - self.phi[n]) - 2 * z * w * self.vel[n]
            self.vel[n] += acc * h
            self.phi[n] += self.vel[n] * h


def pose_frame(P, prm):
    """把 sample() 的参数摆到骨架上（墨丝、长绦之外）。"""
    P.reset()
    P.body(prm["hips"], prm["torso"])
    if prm["spine"]:
        P.rot("spine", prm["spine"])
    if prm["chest"]:
        P.rot("chest", prm["chest"])
    P.neck(prm["neck"], prm["stretch"])
    P.beak(prm["beak"])
    P.leg(".F", prm["ankF"], prm["footF"], prm["bendF"])
    P.leg(".B", prm["ankB"], prm["footB"], prm["bendB"])
    dx = (prm["ankF"][0] + prm["ankB"][0] - ANK_F[0] - ANK_B[0]) / 2
    p = P.pb["ground"]
    from mathutils import Vector
    p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, 0))
    s = max(prm["splash"], 0.001)
    p.scale = (s, s, s)


# ---------------------------------------------------------------- 动作表
# 每拍：t 秒、pose（POSES 的名字或字典）、set（在它上面改几项）、
#       ease（从上一拍到这一拍的缓动；可以按部位给 {"pos": .., "rot": .., "*": 其余}）、
#       off（这一拍各部位提前 / 推后多少秒：pos rot neck beak legF legB fx）、arc / spline（髋走的路）、lift / slide（脚怎么挪）
CLIPS = {
    # 悬针 · 上檐：站定 → 蓄力（眼睛先到：喙先抬起来指檐口，身子再沉）→ 蹬地（爆发）→ 空中翻身（越来越慢到顶）
    #              → 勾檐（颈和喙晚到，甩出去）→ 回荡落成倒挂
    "xuanzhen_up": dict(fps=12, neck_wave=0.025, keys=[
        dict(t=0.00, label="站定", pose="xuanzhen_0"),
        dict(t=0.50, label="蓄力", pose="xuanzhen_1a", ease="io", off=dict(beak=-0.14, neck=-0.08)),
        dict(t=0.667, label="沉到底", pose="xuanzhen_1a", ease="io", set=dict(hips=(0.36, 1.32))),
        dict(t=0.75, label="蹬地", pose="xuanzhen_1b", ease="snap", off=dict(beak=-0.02, legF=0.02, legB=0.03), spline=True),
        # 往上冲：身子还没翻，腿往后下拖，头先往前探（领着翻）
        dict(t=0.917, label="往上冲", pose="xuanzhen_1b", spline=True, ease={"pos": "out", "rot": "in", "*": "io"},
             set=dict(hips=(0.06, 2.72), torso=130, neck=[122, 128, 135, 142], stretch=1.45, beak=140,
                      ankF=(0.36, 1.47), ankB=(0.58, 1.10), footF=40, footB=30)),
        dict(t=1.167, label="翻身", pose="xuanzhen_1c", ease={"pos": "out", "rot": "io", "*": "io"},
             off=dict(neck=0.03, beak=0.05, legF=0.02, legB=0.05), spline=True),
        dict(t=1.33, label="勾檐", pose="xuanzhen_1d", ease="io", off=dict(neck=0.06, beak=0.10), spline=True),
        # 勾住后颈和喙像钟摆回荡一下：往左过头一点，再垂直
        dict(t=1.583, label="回荡", pose="xuanzhen_2", ease="io", set=dict(neck=[256, 259, 263, 266], beak=262), off=dict(neck=0.04, beak=0.07)),
        dict(t=1.833, label="停稳", pose="xuanzhen_2", ease="io", off=dict(neck=0.03, beak=0.05)),
        dict(t=2.083, label="倒挂", pose="xuanzhen_2"),
    ]),
}


# ---------------------------------------------------------------- 出图
def run(out, name, fps=None, ppm=None, render=True):
    clip = dict(CLIPS[name])
    fps = fps or clip.get("fps", 12)
    ppm = ppm or poses.PX_PER_M
    sc = crane._scene()
    crane._rim(sc)
    x0, x1, z0, z1 = poses.VIEW
    w, h = x1 - x0, z1 - z0
    crane._ortho(sc, ((x0 + x1) / 2, 0, (z0 + z1) / 2), max(w, h), (round(w * ppm), round(h * ppm)))
    ob, arm, _ = crane.build(with_puddle=False)
    P = Poser(arm)
    R = Rest(P)
    prepare(clip, R)
    spr = Springs(P)
    dt = 1.0 / SIM_FPS
    every = max(1, round(SIM_FPS / fps))
    n_sim = int(math.ceil(clip["_len"] * SIM_FPS + 1e-6)) + 1
    meta = {"name": name, "fps": fps, "px_per_m": ppm, "view": poses.VIEW, "eave_z": poses.EAVE_Z, "beam_z": poses.BEAM_Z,
            "keys": [round(k["t"], 3) for k in clip["_keys"]], "frames": []}
    os.makedirs(out, exist_ok=True)
    for s in range(n_sim):
        t = s * dt
        prm = sample(clip, t)
        pose_frame(P, prm)
        spr.step(prm, dt, settle=(s == 0))
        if s % every:
            continue
        fi = s // every
        bpy.context.view_layer.update()
        kp = P.keypoints()
        dg = bpy.context.evaluated_depsgraph_get()
        me = ob.evaluated_get(dg).to_mesh()
        xs = [v.co.x for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        box = [round(min(xs), 3), round(min(zs), 3), round(max(xs), 3), round(max(zs), 3)]
        ob.evaluated_get(dg).to_mesh_clear()
        near = [k for k in clip["_keys"] if abs(t - k["t"]) < 0.5 / fps]
        label = near[0].get("label", "") if near else ""
        meta["frames"].append({"i": fi, "t": round(t, 4), "key": bool(near), "label": label, "keypoints": kp, "bbox": box})
        if render:
            crane._render(sc, os.path.join(out, "%s_%03d.png" % (name, fi)))
        print(name, fi, "t=%.3f" % t, "hips", kp["hips"], "tip", kp["tip"], flush=True)
    json.dump(meta, open(os.path.join(out, name + ".json"), "w"), ensure_ascii=False, indent=1)
    return meta


def main():
    args = sys.argv[1:]
    out = os.path.abspath(args[0])
    name = args[1]
    fps = int(args[args.index("--fps") + 1]) if "--fps" in args else None
    ppm = float(args[args.index("--ppm") + 1]) if "--ppm" in args else None
    run(out, name, fps, ppm)


if __name__ == "__main__":
    main()
