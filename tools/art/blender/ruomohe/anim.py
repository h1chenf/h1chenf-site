"""《烛城》城外精英「濡墨鹤」· 动作：关键姿势之间补帧，出逐帧图（动作表在 clips.py）

关键姿势在 poses.py（POSES）。clips.py 把它们排成一段段动作，这里在中间补帧：
  - 每一段从上一个关键到下一个关键按缓动曲线走（慢入慢出、快出、回弹……），不是匀速直线；
  - 身子、颈、喙、两腿各自的关键时间可以错开（off）：喙先到 = 眼睛领路；颈和喙晚到 = 惯性甩出去再落下（跟随动作）；
    只给某几个部位加的拍（only），比如走路时头一顿一顿往前送，只加在颈和喙上；
  - 髋走的路可以是样条（spline）或带弧（arc），落地的脚在两拍都踩地时原地不动、换位置时抬脚走弧（lift）或贴地滑（slide），
    离地的脚按“相对髋的角度 + 距离”插值，所以腿是扫过去的弧，不是直线滑；
  - 喙尖可以钉住（pin）：插进地里、拖着地走、走路时头稳在空中，颈自己弯折伸缩去够；
  - 墨丝和长绦是弹簧：朝“重力 + 惯性”合成的方向垂，身子一快一停它们就甩、就晃，慢半拍才落定；
  - 循环的动作（loop）先空跑一圈让弹簧进入稳态，再出一圈，首尾接得上；
  - 整段可以带位移（move，米，负数 = 往鹤面朝的方向走），游戏里放完一段把鹤挪过去。
角度、坐标规矩同 poses.py：画面逆时针度数，0 = 朝右（鹤背后），180 = 朝左（鹤面朝的方向）；米，x 以静止两脚中点为 0。

用法：
  blender-py anim.py 输出目录/ 动作名 [动作名 ...] [--fps 12] [--ppm 110] [--light duel]
      每帧一张透明图 <动作名>_000.png… + <动作名>.json（每帧关键点、外框；事件、出招时段、位移）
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
BEAM_MIN = 4.45                    # 脚踝高于这个高度算抓在挑梁上（倒挂）
BAKE_PAD = 0.12                    # 烘游戏帧：bbox 外再留多少米（墨丝甩出 bbox 的余量）
BAKE_Z0 = -0.10                    # 地面以下不渲（喙插地、墨丝落地的部分游戏里裁掉）
BAKE_Z1 = poses.EAVE_Z + 0.25      # 檐口以上不渲（藏进檐影；游戏里在檐口线再裁一次）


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
        self.beak_len = math.hypot(t.x - h.x, t.z - h.z)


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
    pin = spec.get("pin")
    return {
        "hips": hips, "torso": torso, "spine": spec.get("spine", 0.0), "chest": spec.get("chest", 0.0),
        "neck": neck, "stretch": st, "beak": beak,
        "ankF": ankF, "ankB": ankB, "footF": spec.get("footF", 0.0), "footB": spec.get("footB", 0.0),
        "bendF": float(spec.get("bendF") or 1), "bendB": float(spec.get("bendB") or 1),
        "rag": spec.get("rag", 0.5), "wind": spec.get("wind", 0.0),
        "splash": 1.0 if spec.get("splash", on_ground) else 0.0,
        "pin": tuple(pin) if pin else None, "yaw": spec.get("yaw", 0.0),
    }


def key_spec(k):
    """动作里的一拍：pose = 姿势表里的名字（或直接一个字典），set = 在它上面改几项。"""
    base = dict(POSES[k["pose"]]) if isinstance(k["pose"], str) else dict(k["pose"])
    base.update(k.get("set", {}))
    return base


def shifted(R, dx):
    """整个姿势往旁边平移 dx 米（走路、滑步之后接着用同一个姿势）。"""
    R = dict(R)
    for n in ("hips", "ankF", "ankB"):
        R[n] = (R[n][0] + dx, R[n][1])
    if R["pin"]:
        R["pin"] = (R["pin"][0] + dx, R["pin"][1])
    return R


# ---------------------------------------------------------------- 插值
PARTS = ("pos", "rot", "neck", "beak", "legF", "legB", "fx")


def unwrap_to(a, ref):
    return ref + wrap(a - ref)


def lerp(a, b, e):
    return a + (b - a) * e


class Track:
    """一个部位的一串（时间, 拍）。拍里的 R 是 resolve() 的字典（只取这个部位要的项）。"""

    def __init__(self, keys, part):
        self.part = part
        self.keys = []
        last = -1e9
        for k in keys:
            only = k.get("only")
            if only and part not in only:
                continue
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

    def pair(self, t):
        i, j, e = self.seg(t)
        return self.keys[i][1], self.keys[j][1], e


def hips_at(tr, t):
    """髋：直线、带弧（arc：往行进方向左侧鼓多少米，负数往右）或样条（两头的拍都写 spline）。"""
    i, j, e = tr.seg(t)
    keys = [k for _, k in tr.keys]
    a, b = keys[i]["R"]["hips"], keys[j]["R"]["hips"]
    if i == j:
        return a
    kb = keys[j]
    if keys[i].get("spline") and kb.get("spline"):
        p0 = keys[i - 1]["R"]["hips"] if i > 0 else a
        p3 = keys[j + 1]["R"]["hips"] if j + 1 < len(keys) else b
        m1 = ((b[0] - p0[0]) * 0.5, (b[1] - p0[1]) * 0.5)
        m2 = ((p3[0] - a[0]) * 0.5, (p3[1] - a[1]) * 0.5)
        h00, h10, h01, h11 = 2 * e ** 3 - 3 * e ** 2 + 1, e ** 3 - 2 * e ** 2 + e, -2 * e ** 3 + 3 * e ** 2, e ** 3 - e ** 2
        return tuple(h00 * a[c] + h10 * m1[c] + h01 * b[c] + h11 * m2[c] for c in (0, 1))
    x, z = lerp(a[0], b[0], e), lerp(a[1], b[1], e)
    arc = kb.get("arc", 0.0)
    if arc:
        dx, dz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dz) or 1.0
        s = math.sin(math.pi * e) * arc
        x, z = x - dz / L * s, z + dx / L * s
    return (x, z)


def foot_at(ka, kb, e, s, hips_now):
    """脚踝：两拍都踩地且没挪 = 不动；都踩地但挪了 = 抬脚走一道弧（lift）或贴地滑（slide）；有一拍离地 = 相对髋按角度 + 距离扫过去。"""
    a, b = ka["R"]["ank" + s], kb["R"]["ank" + s]
    if ka is kb:
        return a
    ga, gb = a[1] < GROUND_Z, b[1] < GROUND_Z
    if ga and gb:
        if math.dist(a, b) < 0.02:
            return a
        lift = kb.get("lift", {}).get(s, 0.0 if kb.get("slide") else 0.22)
        return (lerp(a[0], b[0], e), lerp(a[1], b[1], e) + lift * math.sin(math.pi * e))
    if a[1] > BEAM_MIN and b[1] > BEAM_MIN:     # 倒挂时两拍都抓着梁：不动，或贴着梁挪（往下让一点）
        if math.dist(a, b) < 0.02:
            return a
        lift = kb.get("lift", {}).get(s, -0.12)
        return (lerp(a[0], b[0], e), lerp(a[1], b[1], e) + lift * math.sin(math.pi * e))
    ha, hb = ka["R"]["hips"], kb["R"]["hips"]
    ra = (a[0] - ha[0], a[1] - ha[1])
    rb = (b[0] - hb[0], b[1] - hb[1])
    aa, ab = ascr(*ra), ascr(*rb)
    ab = aa + wrap(ab - aa) if not kb.get("spin_" + s) else aa + kb["spin_" + s]
    ang = math.radians(lerp(aa, ab, e))
    r = lerp(math.hypot(*ra), math.hypot(*rb), e)
    return (hips_now[0] + math.cos(ang) * r, hips_now[1] + math.sin(ang) * r)


def _rnd(q, salt):
    """确定的伪随机 0..1（抖腿：同一帧每次算都一样，循环首尾也一样）。"""
    v = math.sin(q * 12.9898 + salt * 78.233) * 43758.5453
    return v - math.floor(v)


def sample(clip, t):
    """动作在 t 秒时的全部参数（墨丝、长绦的弹簧另算）。"""
    tr = clip["_tracks"]
    out = {}
    out["hips"] = hips_at(tr["pos"], t)
    ka, kb, e = tr["rot"].pair(t)
    a, b = ka["R"], kb["R"]
    out["torso"] = lerp(a["torso"], unwrap_to(b["torso"], a["torso"]) if not kb.get("spin") else a["torso"] + kb["spin"], e)
    out["spine"] = lerp(a["spine"], b["spine"], e)
    out["chest"] = lerp(a["chest"], b["chest"], e)
    out["yaw"] = lerp(a["yaw"], b["yaw"], e)
    # 颈：每一节比上一节再晚一点（neck_wave 秒）
    nw = clip.get("neck_wave", 0.0)
    out["neck"], out["stretch"] = [], []
    for n in range(4):
        ka, kb, e = tr["neck"].pair(t - nw * n)
        a, b = ka["R"], kb["R"]
        out["neck"].append(lerp(a["neck"][n], unwrap_to(b["neck"][n], a["neck"][n]), e))
        out["stretch"].append(lerp(a["stretch"][n], b["stretch"][n], e))
    # 喙尖钉住：两拍都钉 = 钉点之间插值；一拍钉一拍不钉 = 慢慢放开 / 慢慢钉上（按颈根的时间走，不跟颈梢慢半拍：
    # 拔出来那一下要干脆，不然颈先甩了、喙还钉着，会扭成一个圈）
    ka, kb, e = tr["neck"].pair(t)
    pa, pb = ka["R"]["pin"], kb["R"]["pin"]
    out["pin_w"] = lerp(1.0 if pa else 0.0, 1.0 if pb else 0.0, e)
    out["pin"] = (lerp(pa[0], pb[0], e), lerp(pa[1], pb[1], e)) if (pa and pb) else (pa or pb)
    ka, kb, e = tr["beak"].pair(t)
    out["beak"] = lerp(ka["R"]["beak"], unwrap_to(kb["R"]["beak"], ka["R"]["beak"]), e)
    for s in ("F", "B"):
        ka, kb, e = tr["leg" + s].pair(t)
        ax, az = foot_at(ka, kb, e, s, out["hips"])
        out["ank" + s] = (ax, max(az, 0.07))          # 脚踝不往地里钻（扫过去的弧在落地前会往下兜一点）
        a, b = ka["R"], kb["R"]
        out["foot" + s] = lerp(a["foot" + s], unwrap_to(b["foot" + s], a["foot" + s]), e)
        out["bend" + s] = lerp(a["bend" + s], b["bend" + s], e)
    ka, kb, e = tr["fx"].pair(t)
    for k in ("rag", "wind", "splash"):
        out[k] = lerp(ka["R"][k], kb["R"][k], e)
    # 呼吸：整段叠一点很慢的起伏（只在写了 breath 的动作里）
    br = clip.get("breath", 0.0)
    if br:
        ph = 2 * math.pi * t / clip.get("breath_t", 2.4)
        out["hips"] = (out["hips"][0], out["hips"][1] + br * 0.02 * math.sin(ph))
        out["neck"] = [a_ + br * 2.0 * math.sin(ph - 0.6 - k * 0.35) for k, a_ in enumerate(out["neck"])]
        out["beak"] += br * 2.5 * math.sin(ph - 2.0)
    # 抖：腿发软时髋一帧一个小抖动，膝跟着一屈一伸（按出图的帧号取随机，循环首尾接得上）
    for t0, t1, amp in clip.get("shake", ()):
        if t0 <= t <= t1:
            q = int(t * clip["fps"] + 1e-6)
            out["hips"] = (out["hips"][0] + amp * 0.5 * (2 * _rnd(q, 1) - 1), out["hips"][1] + amp * (2 * _rnd(q, 2) - 1))
            out["neck"] = [a_ + amp / 0.02 * 1.5 * (2 * _rnd(q, 3 + k) - 1) for k, a_ in enumerate(out["neck"])]
            out["beak"] += amp / 0.02 * 2.0 * (2 * _rnd(q, 9) - 1)
    return out


def prepare(clip, R):
    keys = []
    for k in clip["keys"]:
        k = dict(k)
        k["R"] = resolve(key_spec(k), R)
        if k.get("shift"):
            k["R"] = shifted(k["R"], k["shift"])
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

    def shift(self, dx):
        """循环动作带位移：回到开头时整只鹤往回跳 dx，记下的挂点位置跟着挪，不当成一下猛加速。"""
        for n, h in self.hist.items():
            self.hist[n] = [(x + dx, z) for x, z in h]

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


def pin_neck(P, R, prm):
    """喙尖钉在 pin 上：把整条颈（保持弯法）绕颈根转、按比例伸缩，让头落到“钉点减去喙”的位置。"""
    a, s = list(prm["neck"]), list(prm["stretch"])
    w = prm.get("pin_w", 0.0)
    if not prm.get("pin") or w <= 1e-4:
        return a, s
    B = P.pos("neck1")
    L = [P.length(n) for n in NECK]
    vx = sum(L[i] * s[i] * math.cos(math.radians(a[i])) for i in range(4))
    vz = sum(L[i] * s[i] * math.sin(math.radians(a[i])) for i in range(4))
    hx = prm["pin"][0] - R.beak_len * math.cos(math.radians(prm["beak"]))
    hz = prm["pin"][1] - R.beak_len * math.sin(math.radians(prm["beak"]))
    wx, wz = hx - B.x, hz - B.y
    d = wrap(ascr(wx, wz) - ascr(vx, vz))
    k = min(max(math.hypot(wx, wz) / max(math.hypot(vx, vz), 1e-4), 0.55), 3.4)
    return [ai + w * d for ai in a], [si * (1.0 + w * (k - 1.0)) for si in s]


def pose_frame(P, R, prm):
    """把 sample() 的参数摆到骨架上（墨丝、长绦之外）。"""
    P.reset()
    P.obj.rotation_euler = (0.0, 0.0, math.radians(prm.get("yaw", 0.0)))
    P.body(prm["hips"], prm["torso"])
    if prm["spine"]:
        P.rot("spine", prm["spine"])
    if prm["chest"]:
        P.rot("chest", prm["chest"])
    neck, st = pin_neck(P, R, prm)
    P.neck(neck, st)
    P.beak(prm["beak"])
    P.leg(".F", prm["ankF"], prm["footF"], prm["bendF"])
    P.leg(".B", prm["ankB"], prm["footB"], prm["bendB"])
    dx = (prm["ankF"][0] + prm["ankB"][0] - ANK_F[0] - ANK_B[0]) / 2
    p = P.pb["ground"]
    from mathutils import Vector
    p.location = p.bone.matrix_local.to_3x3().inverted() @ Vector((dx, 0, 0))
    s = max(prm["splash"], 0.001)
    p.scale = (s, s, s)


def keypoints_world(P):
    """关键点（画面 x, z）：和 Poser.keypoints 同名，但按整只鹤的转向（转身时）算到世界里。"""
    mw = P.obj.matrix_world
    pts = {"tip": ("beak2", "tail"), "beak_root": ("beak1", "head"), "head": ("head", "head"), "neck_base": ("neck1", "head"),
           "shoulder": ("chest", "tail"), "hips": ("hips", "head"),
           "kneeF": ("shin.F", "head"), "ankF": ("shin.F", "tail"), "toeF": ("foot.F", "tail"),
           "kneeB": ("shin.B", "head"), "ankB": ("shin.B", "tail"), "toeB": ("foot.B", "tail")}
    out = {}
    for k, (b, end) in pts.items():
        v = mw @ getattr(P.pb[b], end)
        out[k] = [round(v.x, 3), round(v.z, 3)]
    return out


# ---------------------------------------------------------------- 灯光
def duel_light(sc):
    """油画残亭决斗镜头的灯（oil/render_layers.py 同款）：雨天灰天光 + 背后冷边光 + 顶上漫光。"""
    w = sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value = (0.26, 0.28, 0.31, 1)
    w.inputs["Strength"].default_value = 0.85
    for name, rot, e, col, ang in (("rim", (math.radians(-60), 0, math.radians(200)), 1.2, (0.75, 0.8, 0.9), 0.2),
                                   ("top", (math.radians(18), math.radians(-10), 0), 2.6, (0.8, 0.86, 0.95), 0.6)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy, ld.color, ld.angle = e, col, ang
        o = bpy.data.objects.new(name, ld)
        o.rotation_euler = rot
        sc.collection.objects.link(o)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.filter_width = 1.5
    sc.render.image_settings.color_depth = "16"


# ---------------------------------------------------------------- 出图
def setup(ppm, light="pose"):
    sc = crane._scene()
    if light == "duel":
        duel_light(sc)
    else:
        crane._rim(sc)
    x0, x1, z0, z1 = poses.VIEW
    w, h = x1 - x0, z1 - z0
    crane._ortho(sc, ((x0 + x1) / 2, 0, (z0 + z1) / 2), max(w, h), (round(w * ppm), round(h * ppm)))
    ob, arm, _ = crane.build(with_puddle=False)
    P = Poser(arm)
    return sc, ob, P, Rest(P)


def run(out, name, fps=None, ppm=None, render=True, ctx=None, bake=False):
    from clips import CLIPS
    clip = dict(CLIPS[name])
    fps = fps or clip.get("fps", 12)
    clip["fps"] = fps
    ppm = ppm or poses.PX_PER_M
    sc, ob, P, R = ctx
    prepare(clip, R)
    spr = Springs(P)
    dt = 1.0 / SIM_FPS
    every = max(1, round(SIM_FPS / fps))
    L = clip["_len"]
    loop = clip.get("loop", False)
    move = clip.get("move", 0.0)
    n_cycle = int(round(L * SIM_FPS))
    if loop:
        pre, n_out = n_cycle, int(round(L * fps))
    else:
        pre, n_out = 0, int(math.floor(L * fps + 1e-6)) + 1
    meta = {"name": name, "fps": fps, "px_per_m": ppm, "view": poses.VIEW, "eave_z": poses.EAVE_Z, "beam_z": poses.BEAM_Z,
            "loop": loop, "move": move, "len": round(L, 4),
            "keys": [{"t": round(k["t"], 3), "label": k.get("label", "")} for k in clip["_keys"] if k.get("label")],
            "events": [{"t": t, "name": n, "frame": int(round(t * fps))} for t, n in clip.get("events", ())],
            "hits": clip.get("hits", []), "frames": []}
    os.makedirs(out, exist_ok=True)
    for s in range(pre + (n_out - 1) * every + 1):
        if loop:
            t = (s % n_cycle) * dt
            if s and s % n_cycle == 0 and move:
                spr.shift(-move)
        else:
            t = s * dt
        prm = sample(clip, t)
        pose_frame(P, R, prm)
        spr.step(prm, dt, settle=(s == 0))
        if s < pre or (s - pre) % every:
            continue
        fi = (s - pre) // every
        bpy.context.view_layer.update()
        kp = keypoints_world(P)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ob.matrix_world
        pts = [mw @ v.co for v in me.vertices]
        box = [round(min(p.x for p in pts), 3), round(min(p.z for p in pts), 3),
               round(max(p.x for p in pts), 3), round(max(p.z for p in pts), 3)]
        ev.to_mesh_clear()
        near = [k for k in clip["_keys"] if k.get("label") and abs(t - k["t"]) < 0.5 / fps]
        label = near[0]["label"] if near else ""
        meta["frames"].append({"i": fi, "t": round(t, 4), "key": bool(near), "label": label, "keypoints": kp, "bbox": box,
                               "pin": [round(prm["pin"][0], 3), round(prm["pin"][1], 3)] if prm.get("pin") and prm["pin_w"] > 0.5 else None})
        if render:
            if bake:
                # 烘游戏帧：只渲 bbox 那一块（画布大小不变，坐标好对），地面以下和檐口以上游戏里看不见，不渲
                x0, z0, x1, z1 = poses.VIEW[0], poses.VIEW[2], poses.VIEW[1], poses.VIEW[3]
                bx0, bz0 = max(box[0] - BAKE_PAD, x0), max(box[1] - BAKE_PAD, BAKE_Z0, z0)
                bx1, bz1 = min(box[2] + BAKE_PAD, x1), min(box[3] + BAKE_PAD, BAKE_Z1, z1)
                r = sc.render
                r.use_border, r.use_crop_to_border = True, False
                r.border_min_x, r.border_max_x = (bx0 - x0) / (x1 - x0), (bx1 - x0) / (x1 - x0)
                r.border_min_y, r.border_max_y = (bz0 - z0) / (z1 - z0), (bz1 - z0) / (z1 - z0)
            crane._render(sc, os.path.join(out, "%s_%03d.png" % (name, fi)))
        print(name, fi, "t=%.3f" % t, "hips", kp["hips"], "tip", kp["tip"], flush=True)
    json.dump(meta, open(os.path.join(out, name + ".json"), "w"), ensure_ascii=False, indent=1)
    return meta


def main():
    args = sys.argv[1:]
    out = os.path.abspath(args[0])
    opts = {}
    names = []
    i = 1
    while i < len(args):
        if args[i].startswith("--"):
            opts[args[i][2:]] = args[i + 1]
            i += 2
        else:
            names.append(args[i])
            i += 1
    fps = int(opts["fps"]) if "fps" in opts else None
    ppm = float(opts["ppm"]) if "ppm" in opts else None
    ctx = setup(ppm or poses.PX_PER_M, opts.get("light", "pose"))
    from clips import CLIPS
    for name in names or list(CLIPS):
        run(out, name, fps, ppm, render=opts.get("render", "1") != "0", ctx=ctx, bake=opts.get("bake", "0") != "0")


if __name__ == "__main__":
    main()
