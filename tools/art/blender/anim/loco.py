"""主角的基础动作（12-22）：走、跑、站着、起步、刹停、转身、影穿。身子、腿的反解和下摆都用 body3.py。

和招式（skills3.py）的写法不一样：招式是一张张姿势，走跑是循环，所以这里先写“步态”：

  * 步态（Gait）写的是关节怎么摆：胯的高低 / 前后 / 左右 / 转 / 歪、上身反着拧、两条胳膊前后摆、刀跟着晃，
    每一样有自己的幅度和“比脚落地晚多少”，所以不会全身同起同停。
  * 踩在地上的那只脚钉死在世界里，腿反解；离地以后按大腿、膝盖、脚的角度走（顺着蹬地的劲出去，再接回落地），
    两头的位置和速度都对得上。
  * 所有姿势都能拆成同一组通道（Pose），起步、刹停、转身、影穿就是在两个步态 / 站姿之间排这组通道，
    开头结尾的位置和速度从步态里直接取，接上去不会一跳。

坐标同 body3：x 朝前，y 朝里（角色左手边），z 朝上，米；镜头在 -y。根（root）= 游戏里主角节点站的地方。
"""
from __future__ import annotations

import hashlib
import json
import math
import os

import numpy as np

from body3 import PALM, SIDE, X, Y, Z, Curve, Rig3, Skirt, between, foot_geom, rot, rx, ry, rz, smooth, soften, unit
from toes import TOE_Z, ToeBody, ToeRig, bent

PX = 1.75 / 60.0                                                # 像素世界里一个像素多少米
TOE = 3.0                                                       # 走跑的时候脚尖往外撇多少度；站着撇得多，写在 IDLE_FEET，起步、停下时顺着转过去
TAU = 2 * math.pi
HUMAN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "loco_human.json"), encoding="utf-8"))      # 真人走、跑叠成的一圈（human_gait.py 出的）
EMPTY = os.environ.get("LOCO_HANDS") == "empty"                 # 刀背在背上、两手空着的那一套：身子一格不差，只有胳膊不同
TOE_BEND = 58.0                                                 # 脚趾最多往上折多少度
LIMP = 8.0                                                      # 迈着步的脚，脚趾是松的、跟脚掌一条线：量它离地多高的时候只许折这么多度
TIP = 0.02                                                      # 迈着步的脚，脚尖一路上至少离地这么多米（真人走路最低的那一格将近三厘米），见 Steps._tip
PALM_TURN = 35.0                                                # 胳膊垂着时手心往后偏多少度（真人垂着手，侧面看见的是手背）；屈起肘来就转正
KNEE_MIN = 7.0                                                  # 走跑时腿在半空最直留几度弯
ROLL_K = 4.0                                                    # 从“绕脚掌根”过到“绕脚尖”有多缓（度）
ROLL = 43.0                                                     # 脚跟抬过这么多度，脚掌根也跟着离地，只剩脚尖蹬着


# ================================================================ 小工具
def spline(t, v, m0=None, m1=None):
    """过所有点、加速度也连续的三次样条。t (n,)，v (n,k)。m0/m1 = 两头的速度（不写 = 两头自然）。返回函数。"""
    t, v = np.asarray(t, float), np.asarray(v, float)
    if v.ndim == 1:
        v = v[:, None]
    n = len(t)
    h = np.diff(t)
    A = np.zeros((n, n))
    b = np.zeros((n, v.shape[1]))
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i], 2 * (h[i - 1] + h[i]), h[i - 1]
        b[i] = 3 * (h[i] * (v[i] - v[i - 1]) / h[i - 1] + h[i - 1] * (v[i + 1] - v[i]) / h[i])
    if m0 is None:
        A[0, 0], A[0, 1], b[0] = 2, 1, 3 * (v[1] - v[0]) / h[0]
    else:
        A[0, 0], b[0] = 1, m0
    if m1 is None:
        A[-1, -1], A[-1, -2], b[-1] = 2, 1, 3 * (v[-1] - v[-2]) / h[-1]
    else:
        A[-1, -1], b[-1] = 1, m1
    m = np.linalg.solve(A, b)

    def f(x):
        x = min(max(x, t[0]), t[-1])
        i = min(int(np.searchsorted(t, x, side="right") - 1), n - 2)
        u = (x - t[i]) / h[i]
        return ((2 * u ** 3 - 3 * u ** 2 + 1) * v[i] + (u ** 3 - 2 * u ** 2 + u) * h[i] * m[i]
                + (-2 * u ** 3 + 3 * u ** 2) * v[i + 1] + (u ** 3 - u ** 2) * h[i] * m[i + 1])
    return f


def wave(phi, amp, at, k=1, sharp=0.0):
    """一圈里起伏 k 次的波，最高点在 at（圈的几分之几）。sharp > 0：高的那头更尖（多加一点二次谐波）。"""
    a = TAU * k * (phi - at)
    return amp * (math.cos(a) + sharp * math.cos(2 * a)) / (1 + sharp)


# ================================================================ 姿势通道
# 一个姿势 = 这些数。位置都相对根，方向都相对“人朝哪”（yaw 单独记在 rot[0] 里，转身时整个人一起转）
CHANNELS = dict(pel=3,                                         # 胯在哪
                rot=3,                                         # 胯：往左转、前倾、往右歪（度）
                tor=3,                                         # 躯干：弯、侧、拧（度）
                look=2, neck=1,                                # 头看哪（相对人朝的方向）、脖子多低一点
                armR=4, armL=4,                                # 胳膊：往前抬、往外张、屈肘、小臂往里收（度，相对胸口）
                bl=2,                                          # 刀：画面里指向多少度（0 正前，-90 正下，180 正后）、往镜头这边撇多少度
                wl=2,                                          # 左手腕：往前勾多少、往掌心勾多少
                fist=2)                                        # 右手、左手握多紧


def vec(p):
    return np.concatenate([np.atleast_1d(np.asarray(p[k], float)) for k in CHANNELS])


def unvec(v):
    o, i = {}, 0
    for k, n in CHANNELS.items():
        o[k] = v[i:i + n].copy()
        i += n
    return o


# ================================================================ 正反解的小块
class Kin:
    """一条腿 / 一条胳膊的角度和位置怎么互相换算。"""

    def __init__(self, rig: Rig3):
        self.r = rig
        i = rig.i
        self.geom = {s: foot_geom(rig, s) for s in "RL"}
        self.hipoff = {s: rig.rh[i["thigh_" + s]] - rig.rh[i["hips"]] for s in "RL"}

    # ---- 腿：角度 = (大腿往前抬, 往外张, 屈膝, 脚底俯仰)，都相对“人朝哪”的竖直坐标，和胯怎么歪没关系 ----
    def foot_rot(self, F, yaw, pitch):
        return F @ rz(yaw) @ ry(-pitch)

    def ankle_on(self, sd, pos, F, yaw, pitch, lift=0.0):
        """脚掌踩在 pos（x, y），脚底俯仰 pitch 时脚踝在哪。
        负 = 提脚跟：先绕脚掌根，脚趾平贴在地上；抬过 ROLL 度，脚趾折够了，再绕脚尖。正 = 翘脚尖，绕脚跟。"""
        ge = self.geom[sd]
        Rz = F @ rz(yaw)
        if pitch < 0:
            r = -ROLL_K * math.log1p(math.exp((-pitch - ROLL) / ROLL_K)) if -pitch < ROLL + 40 else pitch + ROLL     # 脚趾自己立起来多少度，慢慢开始
            r = r + ROLL_K * math.log1p(math.exp(-ROLL / ROLL_K))
            q = ge["toe"] + ry(-r) @ (Z * TOE_Z - ge["toe"])        # 脚趾根这个关节在哪
            return np.array([pos[0], pos[1], lift]) + Rz @ (q + ry(-pitch) @ (ge["ank"] - Z * TOE_Z))
        return np.array([pos[0], pos[1], lift]) + Rz @ ge["heel"] + Rz @ ry(-pitch) @ (ge["ank"] - ge["heel"])

    def leg_angles(self, sd, H, A, F):
        r = self.r
        L1, L2 = r.L["t" + sd], r.L["s" + sd]
        v = F.T @ (A - H)
        D = np.linalg.norm(v)
        over = max(0.0, D - (L1 + L2) * 0.9985)
        D = min(D, (L1 + L2) * 0.9985)
        v = unit(v) * D
        k = 180.0 - math.degrees(math.acos(np.clip((L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2), -1, 1)))
        ab = math.degrees(math.atan2(v[1], -v[2]))
        psi = math.degrees(math.atan2(v[0], math.hypot(v[1], v[2])))
        fl = psi + math.degrees(math.atan2(L2 * math.sin(math.radians(k)), L1 + L2 * math.cos(math.radians(k))))
        return fl, ab * SIDE[sd], k, over

    def leg_pos(self, sd, H, F, fl, ab, k):
        r = self.r
        Q = F @ rx(ab * SIDE[sd]) @ ry(-fl)
        K = H - Q @ Z * r.L["t" + sd]
        return K - Q @ ry(k) @ Z * r.L["s" + sd], Q @ X

    # ---- 胳膊：角度 = (往前抬, 往外张, 屈肘, 小臂往里收)，相对胸口 ----
    def arm_pos(self, sd, a):
        """返回胸口坐标里的 (手腕, 肘的方向, 小臂方向, 小臂坐标系)。"""
        r, i = self.r, self.r.i
        S = r.rh[i["uarm_" + sd]] - r.rh[i["chest"]]
        Q = rx(a[1] * SIDE[sd]) @ ry(-a[0])
        E = S - Q @ Z * r.L["u" + sd]
        P = Q @ rz(-a[3] * SIDE[sd]) @ ry(-a[2])
        W = E - P @ Z * r.L["f" + sd]
        n = unit(W - S)
        pole = (E - S) - n * ((E - S) @ n)
        if np.linalg.norm(pole) < 0.01:                         # 胳膊快伸直了：肘朝后
            pole = -(Q @ X)
        return W, unit(pole), -(P @ Z), P

    def arm_angles(self, sd, W, E):
        """胸口坐标里的手腕、肘 → 角度（把别处的姿势拆成通道时用）。"""
        r, i = self.r, self.r.i
        S = r.rh[i["uarm_" + sd]] - r.rh[i["chest"]]
        u, f = unit(E - S), unit(W - E)
        fl = math.degrees(math.asin(np.clip(u[0], -1, 1)))
        a = math.degrees(math.atan2(u[1], -u[2]))
        q = (rx(a) @ ry(-fl)).T @ f
        el = math.degrees(math.acos(np.clip(-q[2], -1, 1)))
        inw = math.degrees(math.atan2(q[1], q[0])) if el > 3 else 0.0
        return np.array([fl, a * SIDE[sd], el, -inw * SIDE[sd]])


class Man:
    """把一个姿势（通道）+ 两只脚，变成 body3 的控制量，再解出全身。"""

    def __init__(self, rig=None):
        self.r = rig or ToeRig()
        self.b = ToeBody(self.r)
        self.k = Kin(self.r)

    def trunk(self, p, root, yaw0=0.0, world=False):
        """world = 胯相对根的位置按画面坐标写（转身时用），不跟着人转。"""
        r, i = self.r, self.r.i
        F0 = rz(yaw0)
        F = F0 @ rz(p["rot"][0])
        R = F @ ry(p["rot"][1]) @ rx(p["rot"][2])
        pel = np.asarray(root, float) + (p["pel"] if world else F0 @ p["pel"])
        b, s, t = p["tor"]
        Rs = R @ rz(t * 0.4) @ ry(b * 0.45) @ rx(s * 0.45)
        hs = pel + R @ (r.rh[i["spine"]] - r.rh[i["hips"]])
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(s * 0.55)
        hc = hs + Rs @ (r.rh[i["chest"]] - r.rh[i["spine"]])
        return F0, F, R, pel, hc, Rc

    def control(self, p, legs, root=(0.0, 0.0, 0.0), yaw0=0.0, world=False, ground=0.0):
        """legs[sd] = dict(ank, foot, pole)（世界坐标）。yaw0 = 人朝哪（转身用）。ground = 地面多高（腾空时很低）。"""
        F0, F, R, pel, hc, Rc = self.trunk(p, root, yaw0, world)
        c = dict(pel=pel, R=R, bend=p["tor"][0], side=p["tor"][1], twist=p["tor"][2],
                 look=(yaw0 + p["look"][0], p["look"][1], 1.0), neck=float(p["neck"][0]), lw=0.0, rw=1.0,
                 fist=(float(p["fist"][1 if EMPTY else 0]), float(p["fist"][1])))
        # 右手：先按角度算手腕，刀的方向单独给，拳心 = 手腕再往前一掌
        W, pole, f, P = self.k.arm_pos("R", p["armR"])
        c["clav_R"], freeR = self.hang("R", W, P), self.free("R", p, W, P, hc, Rc)
        th, out = math.radians(p["bl"][0]), math.radians(p["bl"][1])
        d = F0 @ np.array([math.cos(th) * math.cos(out), -math.sin(out), math.sin(th) * math.cos(out)])
        fw = Rc @ f
        fp = fw - d * (fw @ d)
        ref = F0 @ np.array([0.0, 0.0, -1.0])
        fp = fp + (ref - d * (ref @ d)) * 0.25                  # 刃朝小臂伸出去的那一侧（正常握法），小臂和刀快成一条线时朝下
        c["G"] = G = hc + Rc @ W + unit(fw * 0.8 + unit(fp) * 0.35) * PALM
        # 刀尖快碰到地就往镜头这边撇开：画面里看是刀尖贴着地面扫过去，不会插进地里
        m = max(0.0, (G[2] - ground - 0.035) / self.r.blade_tip)
        q = -d[2] - m
        if q > -0.03:
            z = -m + (0.0 if q > 0.03 else (0.03 - q) ** 2 / 0.12)
            x = d - Z * d[2]
            nx = F0 @ X
            along = float(x @ nx)
            y = math.sqrt(max(0.0, 1.0 - along * along - z * z))
            y = y if float(d @ (F0 @ Y)) > 0.30 else -y          # 平时往镜头这边撇；人侧过去、刀本来就在里侧时顺着它
            d = unit(nx * along + (F0 @ Y) * y + Z * z)
            fp = fw - d * (fw @ d)
            fp = fp + (ref - d * (ref @ d)) * 0.25
        c["d"], c["e"], c["pole_R"] = d, unit(fp), pole
        # 左手空着：手指顺着小臂，手腕可以勾一点
        W, pole, f, P = self.k.arm_pos("L", p["armL"])
        c["clav_L"], c["Lfree"] = self.hang("L", W, P), self.free("L", p, W, P, hc, Rc)
        c["pole_L"] = pole
        c["Rfree"] = None
        if EMPTY:
            c["Rfree"], c["rw"] = freeR, 0.0
        for sd in "RL":
            g = legs[sd]
            c["ank_" + sd], c["foot_" + sd], c["knee_" + sd] = g["ank"], g["foot"], g["pole"]
            ge = self.k.geom[sd]
            c["toe_" + sd] = bent(g["foot"], float((g["ank"] - g["foot"] @ (ge["ank"] - Z * TOE_Z))[2]) - TOE_Z - ground, float(np.linalg.norm(ge["toe"])))      # 脚趾只让地面顶着折
        return c

    def free(self, sd, p, W, P, hc, Rc):
        """空着的手：(手腕, 手指朝哪, 手心朝哪)。"""
        s = SIDE[sd]
        H = P @ ry(-p["wl"][0]) @ rx(p["wl"][1] * s)
        fg = -(Rc @ H @ Z)
        return hc + Rc @ W, fg, rot(fg, PALM_TURN * s * (1 - smooth((p["arm" + sd][2] - 35.0) / 50.0))) @ (Rc @ H @ Y) * -s

    def hang(self, sd, W, P):
        """胳膊垂着的时候肩头就在原处：body3 会把肩头往手那边拽（够东西用的），垂着时把那一截减掉；胳膊抬起来以后照旧。"""
        r, i = self.r, self.r.i
        S = r.rh[i["uarm_" + sd]] - r.rh[i["chest"]]
        L1, L2 = r.L["u" + sd], r.L["f" + sd]
        v = W - S
        u = (v + P @ Z * L2) / L1                               # 上臂朝哪
        h = 1 - smooth((math.degrees(math.asin(float(np.clip(u[2], -1, 1)))) + 50.0) / 60.0)
        return -unit(v) * (0.018 + 0.062 * smooth((np.linalg.norm(v) / (L1 + L2) - 0.66) / 0.42)) * np.array([1.0, 0.75, 1.0]) * h

    def sole(self, sd, ank, foot, bend=TOE_BEND):
        """鞋底最低的地方离 0 多高：脚跟、脚掌根，脚尖能往上折 bend 度。"""
        ge = self.k.geom[sd]
        ball = ank - foot @ ge["ank"]
        J = ball + foot @ (Z * TOE_Z)
        down = math.degrees(math.asin(float(np.clip(-(foot @ X)[2], -1, 1))))
        tip = J[2] - math.sin(math.radians(max(0.0, down - bend))) * 0.08 - TOE_Z if down > 0 else (ball + foot @ ge["toe"])[2]
        return min(float((ball + foot @ ge["heel"])[2]), float(ball[2]), float(tip))

    def solve(self, c):
        st = self.b.solve(c)
        st["c"] = c
        return st

    def hip(self, sd, R, pel):
        return pel + R @ self.k.hipoff[sd]


# ================================================================ 步态
class Gait:
    """一圈 = 右脚落地到下一次右脚落地。phi 从 0（右脚落地）到 1，左脚差半圈。根匀速往前，一圈走 cycle 米。"""

    def __init__(self, man: Man, **g):
        self.m, self.g = man, g
        self.C, self.duty = g["cycle"], g["duty"]
        self.swing = {}
        for sd in "RL":
            self._build_swing(sd)

    # ---- 上身和胯 ----
    def pose(self, phi):
        g = self.g
        if "human" in g:
            return self._human(phi)
        w = lambda k, n=1: wave(phi, *(g[k] + (0.0,) * (2 - len(g[k])))[:2], k=n, sharp=(g[k][2] if len(g[k]) > 2 else 0.0))
        p = {}
        p["pel"] = np.array([g["x"] + w("surge", 2), g.get("y", 0.0) + w("sway"), g["z"] + w("bob", 2)])
        yaw, lst = w("yaw"), w("list")
        p["rot"] = np.array([yaw, g["lean"] + w("nod", 2), lst])
        cy = w("shoulder")                                      # 肩线自己朝哪（世界里），拧 = 肩线 - 胯
        p["tor"] = np.array([g["bend"] + w("curl", 2), -lst * g.get("level", 0.8) + w("dip"), cy - yaw])
        p["look"] = np.array([w("gaze"), g.get("gaze_pitch", 0.0)])
        p["neck"] = np.array([g.get("neck", 0.0) + w("bobble", 2)])
        for sd in "RL":
            q = phi if sd == "R" else phi + 0.5                 # 左胳膊和右胳膊差半圈
            a = g["arm" + sd]
            am = lambda k: wave(q, *a[k][1:3], sharp=(a[k][3] if len(a[k]) > 3 else 0.0)) + a[k][0]
            p["arm" + sd] = np.array([am("flex"), am("abd"), am("elbow"), am("inward")])
        p["bl"] = np.array([g["blade"][0] + w("blade_swing"), g["blade"][1] + w("blade_out")])
        p["wl"] = np.array([g["wristL"][0] + wave(phi, *g["wristL"][1:3]), g["wristL"][3]])
        p["fist"] = np.array([1.0, g.get("fistL", 0.6)])
        return p

    def _human(self, phi):
        """身子、胳膊照真人；拿着刀的那一套，右胳膊和刀还照自己写的。"""
        g, d = self.g, HUMAN[self.g["human"]]
        a = TAU * phi
        b = np.array([1.0] + [f(a * k) for k in range(1, d["K"] + 1) for f in (math.cos, math.sin)])
        p = {k: np.asarray(v, float) @ b for k, v in d["pose"].items()}
        for k, dv in g.get("add", {}).items():
            p[k] = p[k] + np.asarray(dv, float)
        am = lambda q, r: wave(q, *r[1:3], sharp=(r[3] if len(r) > 3 else 0.0)) + r[0]
        if not EMPTY:
            p["armR"] = np.array([am(phi, g["armR"][k]) for k in ("flex", "abd", "elbow", "inward")])
        p["bl"] = np.array([g["blade"][0] + wave(phi, *g["blade_swing"][:2]), g["blade"][1] + wave(phi, *g["blade_out"][:2])])
        p["wl"] = np.array([g["wristL"][0] + wave(phi, *g["wristL"][1:3]), g["wristL"][3]])
        p["fist"] = np.array([1.0, g.get("fistL", 0.6)])
        return p

    # ---- 腿 ----
    def _phi(self, sd, phi):
        return (phi - (0.0 if sd == "R" else 0.5)) % 1.0

    def _hip(self, sd, phi):
        p = self.pose(phi)
        F0, F, R, pel, hc, Rc = self.m.trunk(p, (0, 0, 0))
        return self.m.hip(sd, R, pel)

    def ball(self, sd, s):
        """踩着的时候脚掌相对根在哪（s = 落地以后过了几分之几圈）。"""
        g = self.g
        return np.array([g["land"] + g.get("land" + sd, 0.0) - self.C * s, g["foot_y"] * SIDE[sd]])

    def _stance(self, sd, s):
        """踩着：脚掌钉在地上，脚跟按 roll 曲线落下、再提起来。返回四个角度。"""
        phi = s + (0.0 if sd == "R" else 0.5)
        H = self._hip(sd, phi)
        pitch = float(self.roll(np.clip(s / self.duty, 0, 1)))
        F, yw = np.eye(3), self.g["toe_out"] * SIDE[sd]
        A = self.m.k.ankle_on(sd, self.ball(sd, s), F, yw, pitch)
        fl, ab, k, over = self.m.k.leg_angles(sd, H, A, F)
        return np.array([fl, ab, k, pitch]), over

    def _build_swing(self, sd):
        g = self.g
        self.roll = Curve(g["heel"])                             # 踩着的那段：脚底俯仰随进度怎么变
        if "heel_v" in g:
            f = spline([q[0] for q in g["heel"]], [q[1] for q in g["heel"]], *g["heel_v"])
            self.roll = lambda u: f(u)[0]
        d = 0.012
        T, V = [], []
        for j in (3, 2, 1, 0):                                  # 顺着蹬地最后那几下的劲出去
            T.append(self.duty - j * d)
            V.append(self._stance(sd, self.duty - j * d)[0])
        rows = [(s, np.array([fl, ab[0] if ab else g.get("swing_out", 2.0), k, fl - k - pf])) for s, fl, k, pf, *ab in g["swing"]]      # 半空：大腿、往外张、膝、脚底俯仰（表里第四个数是绷脚，绷着为正）
        e0, e1 = np.zeros(4), np.zeros(4)
        if rows[0][0] < 0.02 and rows[-1][0] > 0.98:            # 表里连离地、落地那一下都有（真人的）：主角踩着的腿和真人差几度，差的那点慢慢化掉
            e0, e1 = V[-1] - rows[0][1], self._stance(sd, 0.0)[0] - rows[-1][1]
        for s, v in rows:
            if 0.02 < s < 0.98:
                T.append(self.duty + (1 - self.duty) * s)
                V.append(v + e0 * (1 - smooth(s / 0.45)) + e1 * smooth((s - 0.55) / 0.45))
        for j in (0, 1, 2, 3):                                  # 接到下一次落地
            T.append(1.0 + j * d)
            V.append(self._stance(sd, j * d)[0])
        self.swing[sd] = spline(T, V)

    def leg(self, sd, phi):
        """相对根的一条腿：dict(ank, foot, pole, on, ball, ang)。"""
        s = self._phi(sd, phi)
        H = self._hip(sd, phi)
        F, yw = np.eye(3), self.g["toe_out"] * SIDE[sd]
        on = s <= self.duty
        if on:
            a, over = self._stance(sd, s)
            A = self.m.k.ankle_on(sd, self.ball(sd, s), F, yw, a[3])
            _, pole = self.m.k.leg_pos(sd, H, F, *a[:3])
        else:
            a, over = self.swing[sd](s), 0.0
            if "human" in self.g:                                # 刚离地那两格腿还在往后伸，别绷死：膝盖最直留 KNEE_MIN 度
                k = KNEE_MIN + 2.0 * math.log1p(math.exp((a[2] - KNEE_MIN) / 2.0)) if a[2] < KNEE_MIN + 40 else a[2]
                a[2] += (k - a[2]) * smooth((s - self.duty) / 0.03)
            A, pole = self.m.k.leg_pos(sd, H, F, *a[:3])
        return dict(ank=A, foot=self.m.k.foot_rot(F, yw, a[3]), pole=pole, on=on, ball=self.ball(sd, s), ang=a, over=over, s=s, yaw=yw)

    def frame(self, phi, x=0.0):
        """整个身子（根在 x）。"""
        legs = {}
        for sd in "RL":
            q = self.leg(sd, phi)
            q["ank"] = q["ank"] + X * x
            legs[sd] = q
        c = self.m.control(self.pose(phi), legs, (x, 0, 0))
        c["st"] = {s: dict(on=legs[s]["on"], ball=legs[s]["ball"] + np.array([x, 0]), pitch=float(legs[s]["ang"][3])) for s in "RL"}
        c["root"], c["phi"] = x, phi
        return self.m.solve(c)


# ================================================================ 下摆
CLOTH = dict(stiff=0.016, drag=0.040)                           # 比招式那边软：跑起来要能拖在后面


def cached(key, make):
    """循环的下摆要空跑好几圈才稳，算一次存起来（~/.cache，改了参数会自动重算）。"""
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "body3.py"), "rb").read()
    h = hashlib.md5(repr((key, sorted(CLOTH.items()))).encode() + src).hexdigest()[:16]
    p = os.path.join(os.path.expanduser("~"), ".cache", "taper_loco", h + ".npy")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        a = make()
        np.save(p + ".%d.npy" % os.getpid(), a)
        os.replace(p + ".%d.npy" % os.getpid(), p)
    return np.load(p)


def nodes_of(sk, root):
    """四片布八个节点相对根的位置，拼成一个数组，好混合、好按相位取。"""
    return np.array([q - root for s in "FBRL" for q in sk.p[s][:2]])


def orient(man, st, nodes, root):
    """按节点位置把布的骨头摆好（body3.Skirt.step 最后那一步，单独拿出来用）。"""
    r, i = man.r, man.r.i
    hp = st["Rw"][i["hips"]]
    for j, s in enumerate("FBRL"):
        a = st["head"][i["hips"]] + hp @ (r.rh[i["skirt_%s1" % s]] - r.rh[i["hips"]])
        p1 = a + unit(nodes[2 * j] + root - a) * np.linalg.norm(r.rh[i["skirt_%s2" % s]] - r.rh[i["skirt_%s1" % s]])
        p2 = p1 + unit(nodes[2 * j + 1] + root - p1) * float(r.len[i["skirt_%s2" % s]])
        for nm, A, B in (("skirt_%s1" % s, a, p1), ("skirt_%s2" % s, p1, p2)):
            q = i[nm]
            st["head"][q] = A
            st["Rw"][q] = between(hp @ unit(r.rt[q] - r.rh[q]), unit(B - A)) @ hp


def simulate(man, sts, roots, warm=0, init=None, carry=0.0, drift=None, **kw):
    """按顺序推一遍下摆，返回每一格的节点（相对根）。warm = 先在第一格原地垂多少下；
    init = (上一 tick 的节点, 上一 tick 的根, 这一 tick 的节点)：接着别的动作里布的位置和速度往下推；
    carry = 身边的空气跟着人走几成（影穿一瞬间 12 米/秒，风全算上布会翻到背上去）；
    drift = 直接给空气每一格挪到哪儿（最前面多一格：上一 tick 的），跳起来、落下去用。"""
    if drift is not None:
        d0, drift = drift[0], drift[1:]
        sts = [dict(st, head=st["head"] - d, Rw=st["Rw"].copy()) for st, d in zip(sts, drift)]
        roots = [np.asarray(x, float) - d for x, d in zip(roots, drift)]
        if init is not None:
            init = (init[0], init[1] - d0, init[2])
    if carry:
        roots = [np.asarray(x, float) for x in roots]
        sts = [dict(st, head=st["head"] - x * carry, Rw=st["Rw"].copy()) for st, x in zip(sts, roots)]
        roots = [x * (1 - carry) for x in roots]
        if init is not None:
            init = (init[0], init[1] * (1 - carry), init[2])
    sk = Skirt(man.r, **dict(CLOTH, **kw))
    if init is not None:
        sk.reset(sts[0])
        n0, x0, n1 = init
        for j, s in enumerate("FBRL"):
            p = [n1[2 * j + q] + roots[0] for q in (0, 1)]
            v = [(p[q] - n0[2 * j + q] - x0) / sk.sub for q in (0, 1)]
            sk.p[s] = [p[0], p[1], p[0] - v[0], p[1] - v[1], sk.p[s][4]]
        out = [n1]
    else:
        for _ in range(warm):
            sk.step(sts[0], sts[0])
        sk.step(sts[0], sts[0])
        out = [nodes_of(sk, roots[0])]
    for a, b, x in zip(sts[:-1], sts[1:], roots[1:]):
        sk.step(a, b)
        out.append(nodes_of(sk, x))
    return out


class Loop:
    """一个循环动作跑稳以后的样子：随便给一个相位，都能拿到整个身子（带下摆）。"""

    def __init__(self, gait: Gait, cycles=6):
        self.g, self.m = gait, gait.m
        n = self.n = int(round(gait.g["ticks"]))

        def settle():
            k = range(n * cycles + 1)
            return np.array(simulate(self.m, [gait.frame(j / n, gait.C * j / n) for j in k], [X * gait.C * j / n for j in k], warm=30, **gait.g.get("cloth", {}))[-1 - n:])
        nd = cached(("loop", cycles, sorted(gait.g.items(), key=str)), settle)
        self.seam = float(np.abs(nd[-1] - nd[0]).max())         # 相邻两圈还差多少（米），越小越稳
        self.nodes = nd[:-1]
        self.v = gait.C / gait.g["ticks"]                       # 每 tick 走多少米
        self.C = gait.C

    def speed(self, phi):
        return self.v

    def ahead(self, phi, dt, dx):
        """再过 dt 个 tick、又走了 dx 米以后是哪个相位（循环按走了多远算，脚才钉得住）。"""
        return phi + dx / self.C

    def cloth(self, phi):
        x = (phi % 1.0) * self.n
        k = int(math.floor(x))
        u = x - k
        P = [self.nodes[(k + j) % self.n] for j in (-1, 0, 1, 2)]
        return (P[1] + 0.5 * u * (P[2] - P[0] + u * (2 * P[0] - 5 * P[1] + 4 * P[2] - P[3] + u * (3 * (P[1] - P[2]) + P[3] - P[0]))))

    def pose(self, phi):
        return self.g.pose(phi)

    def leg(self, sd, phi):
        return self.g.leg(sd, phi)

    def frame(self, phi, x=0.0):
        st = self.g.frame(phi, x)
        orient(self.m, st, self.cloth(phi), X * x)
        return st


def over_toe(sd, pole, foot, body):
    """膝盖跟着脚尖走：脚比平时多撇出去多少度，膝盖就一起往外开多少，不会脚朝外、膝盖朝前拧着。
    人侧过去以后不跟：那时候膝盖往外开，侧面看就是罗圈腿。"""
    return rz((foot - body - TOE * SIDE[sd]) * (1.0 - smooth(abs(body) / 40.0))) @ pole


class Stand:
    """站着：一个姿势 + 两只踩死的脚（+ 喘气）。和 Loop 用法一样，phi = 喘到第几分之几口气。"""
    C = math.inf
    v = 0.0

    def __init__(self, man: Man, pose, feet, ticks=144, breath=None):
        self.m, self.p, self.feet, self.ticks, self.breath = man, pose, feet, ticks, breath or {}
        self.g = dict(ticks=ticks)
        n = self.n = ticks
        if self.breath:
            nd = cached(("stand", ticks, sorted(pose.items()), str(feet), str(self.breath)),
                        lambda: np.array(simulate(man, [self._raw(j / n) for j in range(n * 2 + 1)], [Z * 0] * (n * 2 + 1), warm=160)[-1 - n:]))
        else:                                                   # 一动不动：下摆垂稳了就一个样
            nd = np.repeat(cached(("still", sorted(pose.items()), str(feet)), lambda: np.array(simulate(man, [self._raw(0.0)] * 2, [Z * 0] * 2, warm=400)[-1:])), n + 1, 0)
        self.seam = float(np.abs(nd[-1] - nd[0]).max())
        self.nodes = nd[:-1]

    cloth, speed = Loop.cloth, Loop.speed

    def ahead(self, phi, dt, dx):
        return phi

    def pose(self, phi):
        p = {k: np.array(v, float) for k, v in self.p.items()}
        for k, rows in self.breath.items():                     # (第几个数, 幅度, 最高点在哪, 一圈几次)
            for j, amp, at, n in rows:
                p[k][j] += amp * (math.cos(TAU * n * (phi - at)) - math.cos(TAU * n * at))
        return p

    def leg(self, sd, phi):
        f = self.feet[sd]
        F0, F, R, pel, hc, Rc = self.m.trunk(self.pose(phi), (0, 0, 0))
        H = self.m.hip(sd, R, pel)
        I3 = np.eye(3)
        A = self.m.k.ankle_on(sd, f["ball"], I3, f["yaw"], f["pitch"])
        fl, ab, k, over = self.m.k.leg_angles(sd, H, A, I3)
        _, pole = self.m.k.leg_pos(sd, H, I3, fl, ab, k)
        pole = over_toe(sd, pole, f["yaw"], 0.0)
        return dict(ank=A, foot=self.m.k.foot_rot(I3, f["yaw"], f["pitch"]), pole=pole, on=True, ball=np.array(f["ball"], float),
                    ang=np.array([fl, ab, k, f["pitch"]]), over=over, s=0.0, yaw=f["yaw"])

    def _raw(self, phi, x=0.0):
        legs = {}
        for sd in "RL":
            q = self.leg(sd, phi)
            q["ank"] = q["ank"] + X * x
            legs[sd] = q
        c = self.m.control(self.pose(phi), legs, (x, 0, 0))
        c["st"] = {s: dict(on=True, ball=legs[s]["ball"] + np.array([x, 0]), pitch=float(legs[s]["ang"][3])) for s in "RL"}
        c["root"], c["phi"] = x, phi
        return self.m.solve(c)

    def frame(self, phi, x=0.0):
        st = self._raw(phi, x)
        orient(self.m, st, self.cloth(phi), X * x)
        return st


# ================================================================ 过渡：从一个循环 / 站姿到另一个
def climb(a, phi):
    """这一刻根每 tick 往上走多少米（贴着地的都是 0）。"""
    return a.rise(phi + 0.5) - a.rise(phi - 0.5) if hasattr(a, "rise") else 0.0


def fade(x0, v0, T):
    """带着 v0 的速度从 x0 出发，T 个 tick 里平顺地归零（位置、速度、加速度都到 0，不来回晃）。"""
    if abs(x0) < 1e-9 and abs(v0) < 1e-9:
        return lambda t: 0.0
    if x0 * v0 < 0:                                             # 本来就在往回走：别冲过头
        T = min(T, max(2.0, -5.0 * x0 / v0))
    elif abs(v0) * T > 2.5 * abs(x0) + 1e-9:
        v0 = math.copysign(2.5 * abs(x0) / T, v0)
    a0 = 0.0
    A = -(a0 * T * T + 6 * v0 * T + 12 * x0) / (2 * T ** 5)
    B = (3 * a0 * T * T + 16 * v0 * T + 30 * x0) / (2 * T ** 4)
    C = -(3 * a0 * T * T + 12 * v0 * T + 20 * x0) / (2 * T ** 3)

    def f(t):
        if t <= 0:
            return x0 + v0 * t
        if t >= T:
            return 0.0
        return A * t ** 5 + B * t ** 4 + C * t ** 3 + a0 / 2 * t * t + v0 * t + x0
    return f


def turning(a, t):
    """a 的第 t 个 tick 人还侧着多少度、每 tick 转多少度。循环和站姿都是正的。"""
    return (a.yaw(t), (a.yaw(t + 0.25) - a.yaw(t - 0.25)) / 0.5) if isinstance(a, Seq) else (0.0, 0.0)


class Seq:
    """一段过渡（起步、刹停、影穿……），一共 n 个 tick，第 0 格 = 从 a 的 phi_a 接过来，第 n 格 = 正好是 b 的 phi_b。

    vel      根的速度（像素/tick）随时间：[(tick, 速度), ...]，积分就是走了多远
    dist     一共要走多远（像素）：踩住的脚要正好接上 b，就按这个数把中间的速度匀一匀
    blend    哪组通道在哪几个 tick 里从 a 换到 b：{通道名: (从, 到)}，"*" = 其余的
    inert    另一种接法：一上来就按 b 走，把 a 和 b 的差（连同速度）在几个 tick 里化掉：{通道名: 几个 tick, "*": …}
    accent   加在上面的动作：[(通道名, 第几个数, [(tick, 值), ...])]，两头写 0
    keys     动作大的（影穿、刹车）直接写姿势：{通道名: [(tick, (数, ...)), ...]}，开头结尾自动接 a 和 b 的位置和速度
    脚       foot["R"].on(...).off(...).on(...)：见 Steps
    tip      迈着步的脚，脚尖一路上至少离地多少米，见 Steps._tip；半空里不管、闪是贴着地掠的，写 0"""
    tip = TIP

    def __init__(self, man: Man, name, n, a, phi_a, b, phi_b, vel, blend=None, accent=(), turn_bl=0.0, yaw=None, dist=None, keys=None, inert=None, near=(0.40, 0.82)):
        self.m, self.name, self.n = man, name, int(n)
        self.a, self.pa, self.b, self.pb = a, phi_a, b, phi_b
        self.blend, self.accent = blend or {"*": (0, n)}, [(k, j, Curve(q)) for k, j, q in accent]
        self.turn_bl = turn_bl
        y0, dy = turning(a, phi_a)
        if yaw is None and abs(y0) > 1.0:                       # 接的那一段还没转正：接着转完，别一下子摆正
            yaw = [(0, y0, dy), (min(5.0, n * 0.6), 0, 0), (n, 0, 0)]
        self.world = yaw is not None                            # 转身：胯的偏移按画面坐标写
        self.yaw = Curve(yaw) if yaw is not None else (lambda t: 0.0)
        v = Curve([(q[0],) + tuple(x * PX for x in q[1:]) for q in vel])
        self.dt = 0.05
        ts = np.arange(0, n + self.dt / 2, self.dt)
        vs = np.array([v(t) for t in ts])
        if dist is not None:
            u = np.sin(np.pi * ts / n) ** 2
            vs = vs + u * (dist * PX - np.sum((vs[1:] + vs[:-1]) / 2) * self.dt) / (np.sum((u[1:] + u[:-1]) / 2) * self.dt)
        self.vs = vs
        self.xs = np.concatenate([[0.0], np.cumsum((vs[1:] + vs[:-1]) / 2 * self.dt)])
        self.v0, self.v1 = vs[0], vs[-1]
        self.X = float(self.xs[-1])
        self.foot = {sd: Steps(self, sd) for sd in "RL"}
        self.pose_c, self.sink = {}, None
        self.keys = {}
        e = 0.25
        for k, ks in (keys or {}).items():
            ks = [(q[0], self._stood(k, q[0], q[1], near)) + tuple(q[2:]) for q in ks]
            va = np.asarray(a.pose(self.phi_a(0.0))[k], float)
            ma = (np.asarray(a.pose(self.phi_a(e))[k]) - np.asarray(a.pose(self.phi_a(-e))[k])) / (2 * e)
            vb = np.array(b.pose(self.phi_b(self.n))[k], float)
            mb = (np.asarray(b.pose(self.phi_b(self.n + e))[k]) - np.asarray(b.pose(self.phi_b(self.n - e))[k])) / (2 * e)
            if k == "bl":
                vb[0] += turn_bl
            self.keys[k] = Curve([(0.0, va, ma)] + [(t, tuple(v)) + tuple(q) for t, v, *q in ks] + [(float(n), vb, mb)])
        self.off = {}
        for k in CHANNELS if inert else ():
            pa = [np.asarray(a.pose(self.phi_a(t))[k], float) for t in (-e, 0.0, e)]
            pb = [np.array(b.pose(self.phi_b(t))[k], float) for t in (-e, 0.0, e)]
            if k == "bl":
                for q in pb:
                    q[0] += turn_bl
            x0, v0 = pa[1] - pb[1], (pa[2] - pa[0] - pb[2] + pb[0]) / (2 * e)
            self.off[k] = [fade(x, v, inert.get(k, inert["*"])) for x, v in zip(x0, v0)]

    def _stood(self, k, t, v, near):
        """keys 里的姿势是照老站姿（STOOD）编的。站姿换了，离站着那一头近的几格跟着挪同样多，不用一段段重写。
        从站着起：头 6 个 tick 里慢慢不跟；停到站着：过了 near[0] 开始跟，到 near[1] 全跟上（一段的几分之几）。"""
        w = max(1.0 - smooth(t / min(6.0, self.n * 0.5)) if isinstance(self.a, Stand) else 0.0,
                smooth((t / self.n - near[0]) / (near[1] - near[0])) if isinstance(self.b, Stand) else 0.0)
        return tuple(float(x) + w * (float(p) - float(q)) for x, p, q in zip(v, IDLE[k], STOOD[k])) if w > 0 else v

    # ---- 根、相位、姿势 ----
    def root(self, t):
        if t <= 0:
            return self.v0 * t
        if t >= self.n:
            return self.X + self.v1 * (t - self.n)
        q = t / self.dt
        k = int(q)
        return float(self.xs[k] + (self.xs[min(k + 1, len(self.xs) - 1)] - self.xs[k]) * (q - k))

    def rise(self, t):
        """根离地多高（米）。走跑停转闪都贴着地；起跳、落地见 loco_air.py。"""
        return 0.0

    def ground(self, t):
        """脚和刀尖不能低过哪儿（世界里多高）。"""
        return 0.0

    def at_root(self, t):
        return np.array([self.root(t), 0.0, self.rise(t)])

    def when(self, x):
        """根走到 x 米是第几个 tick。"""
        return float(np.interp(x, self.xs, np.arange(len(self.xs)) * self.dt))

    def phi_a(self, t):
        return self.a.ahead(self.pa, t, self.root(t))

    def phi_b(self, t):
        return self.b.ahead(self.pb, t - self.n, self.root(t) - self.X)

    def pose(self, t):
        key = round(t, 4)
        if key in self.pose_c:
            return self.pose_c[key]
        A, B = self.a.pose(self.phi_a(t)), self.b.pose(self.phi_b(t))
        out = {}
        for k in CHANNELS:
            t0, t1 = self.blend.get(k, self.blend["*"])
            w = smooth((t - t0) / (t1 - t0))
            b = np.array(B[k], float)
            if k == "bl":
                b[0] += self.turn_bl
            if k in self.keys:                                  # 揉一下，折角不生硬；两头不揉，免得接不上
                sg = 0.7 * min(1.0, max(0.0, t) / 1.5, max(0.0, self.n - t) / 1.5)
                out[k] = np.array(soften(self.keys[k], t, sg), float)
            elif k in self.off:
                out[k] = b + np.array([f(t) for f in self.off[k]])
            else:
                out[k] = np.asarray(A[k], float) * (1 - w) + b * w
        for k, j, c in self.accent:
            out[k][j] += c(t)
        if self.sink is not None:
            out["pel"][2] -= float(np.interp(t, *self.sink))
        self.pose_c[key] = out
        return out

    SINK, REACH = 4.0, 0.025

    def _sink(self):
        """踩着地的腿差一大截够不着的时候（超过 REACH），胯提前几格慢慢往下让，让到够得着，再慢慢回去（人跨大步都会沉一下）。
        差一点点的不管，脚自己会顺过去；两头不让，免得接不上。"""
        L = {sd: (self.m.r.L["t" + sd] + self.m.r.L["s" + sd]) * 0.9985 for sd in "RL"}
        ts = np.arange(0.0, self.n + 0.01, 0.5)
        need, worst = np.zeros(len(ts)), 0.0
        for i, t in enumerate(ts):
            for sd in "RL":
                over = (g := self.foot[sd].at(t))["over"]
                worst = max(worst, over)
                if over > 5e-4:
                    v = self._hip(sd, t) - g["ank"]
                    flat = math.hypot(v[0], v[1])
                    if flat < L[sd] * 0.75:                     # 腿斜得太厉害的（影穿一蹬到底）往下让没用
                        need[i] = max(need[i], v[2] - math.sqrt(L[sd] ** 2 - flat ** 2))
        if worst < self.REACH or need.max() < 1e-3:
            return
        w = lambda d: 1.0 - smooth((abs(d) - 0.5) / self.SINK)
        ends = lambda t: smooth(t / 2.0) * smooth((self.n - t) / 2.0)
        self.sink = (ts, np.array([max(need[j] * w(t - ts[j]) for j in range(len(ts))) * ends(t) for t in ts]))
        self.pose_c.clear()
        for sd in "RL":
            self.foot[sd].finish()

    def _hip(self, sd, t):
        F0, F, R, pel, hc, Rc = self.m.trunk(self.pose(t), self.at_root(t), self.yaw(t), self.world)
        return self.m.hip(sd, R, pel)

    # ---- 出整段 ----
    def raw(self, t):
        legs = {sd: self.foot[sd].at(t) for sd in "RL"}
        c = self.m.control(self.pose(t), legs, self.at_root(t), self.yaw(t), self.world, self.ground(t))
        c["st"] = {s: dict(on=legs[s]["on"], ball=legs[s]["ball"], pitch=float(legs[s]["ang"][3])) for s in "RL"}
        c["root"], c["phi"], c["over"] = self.root(t), t, {s: legs[s]["over"] for s in "RL"}
        return self.m.solve(c)

    cloth_kw = {}

    def build(self, settle=10):
        for sd in "RL":
            self.foot[sd].finish()
        self._sink()
        ts = list(range(self.n + 1))
        settle = min(settle, self.n)
        sts = [self.raw(float(t)) for t in ts]
        roots = [self.at_root(t) for t in ts]
        back = X * (-self.a.speed(self.pa)) - Z * climb(self.a, self.pa)     # 布接着 a 里的位置和速度往下推
        init = (self.a.cloth(self.a.ahead(self.pa, -1.0, back[0])), roots[0] + back, self.a.cloth(self.pa))
        nd = simulate(self.m, sts, roots, init=init, **self.cloth_kw)
        for k, (st, x) in enumerate(zip(sts, roots)):           # 最后几格把布慢慢交给下一个动作，接上去不会一跳
            w = smooth((k - (self.n - settle)) / settle)
            q = self.b.cloth(self.phi_b(k)) if w > 0 else None
            nd[k] = nd[k] if q is None else nd[k] * (1 - w) + q * w
            orient(self.m, st, nd[k], x)
        self.frames, self.roots, self.nodes = sts, np.array([r[0] for r in roots]), np.array(nd)
        return sts

    # ---- 让别的过渡能从这段中间接出去 / 接进来：相位 = 第几个 tick ----
    C = math.inf

    def speed(self, t):
        return (self.root(t + 0.5) - self.root(t - 0.5))

    def ahead(self, phi, dt, dx):
        return phi + dt

    def cloth(self, t):
        t = min(max(t, 0.0), float(self.n))
        k = min(int(t), self.n - 1)
        return self.nodes[k] + (self.nodes[k + 1] - self.nodes[k]) * (t - k)

    def leg(self, sd, t):
        q = dict(self.foot[sd].at(t))
        x = self.at_root(t)
        q["ank"], q["ball"] = q["ank"] - x, q["ball"] - x[:2]
        return q

    def frame(self, t, x=0.0):
        """第 t 格，根挪到 x。"""
        c = dict(self.raw(t)["c"])
        d = X * (x - self.root(t))
        c = dict(c, pel=c["pel"] + d, G=c["G"] + d, ank_R=c["ank_R"] + d, ank_L=c["ank_L"] + d, root=x,
                 Lfree=(c["Lfree"][0] + d,) + tuple(c["Lfree"][1:]), st={s: dict(q, ball=q["ball"] + d[:2]) for s, q in c["st"].items()})
        st = self.m.solve(c)
        orient(self.m, st, self.cloth(t), X * x + Z * self.rise(t))
        return st


class Steps:
    """一只脚在一段过渡里的安排，一段接一段：
      on(到第几个 tick, 脚掌踩在哪, [(tick, 脚底俯仰[, 速度])...])   踩住。脚底俯仰：负 = 提脚跟，正 = 翘脚尖
      off(到第几个 tick, [(tick, 大腿, 屈膝, 绷脚)...])               离地，按关节角度走（迈大步）。开头结尾的角度和速度自动从前后两段取
      arc(到第几个 tick, [(tick, 脚掌离胯往前多少, 鞋底离地多高, 脚底俯仰[, 往里])...])   离地，按位置走（贴着地收脚、转身挪脚，离地多高好控制）
    第一段如果接着 a 里踩着的脚：on_a(到, ...)；最后一段如果落在 b 里踩着的脚：on_b()。
    slide = [(tick, (往前, 往里))...]：踩着的时候还在地上蹭（刹车时的一小段滑步）"""

    def __init__(self, seq: Seq, sd):
        self.q, self.sd, self.segs, self.t = seq, sd, [], 0.0

    def on(self, t1, ball, keys, yaw=None, slide=None):
        """yaw = 脚尖朝哪（度，画面坐标）；写成 [(tick, 度)...] 就是绕着脚掌碾。不写：头一段照 a 里那只脚，最后一段照 b 里那只脚。"""
        if yaw is None:
            yaw = self._turnout(float(t1))
        self.segs.append(dict(on=True, t0=self.t, t1=float(t1), ball=np.asarray(ball, float), pitch=Curve(keys),
                              yaw=Curve(yaw) if isinstance(yaw, list) else yaw, slide=Curve(slide) if slide else None))
        self.t = float(t1)
        return self

    def off(self, t1, keys=(), out=2.0, yaw=None, clear=None, tip=None):
        """clear = 人可能还蹲着：头一个、第二个……关节角那一格，鞋底至少离地多高（米，最后一个数管到底），见 _tuck。
        tip = 一路上脚尖至少离地多少米，见 _tip：不写照这一段的（Seq.tip）；0 = 就是要拖着地的。"""
        self.segs.append(dict(on=False, t0=self.t, t1=float(t1), keys=list(keys), out=out, yaw=yaw, clear=clear, tip=tip))
        self.t = float(t1)
        return self

    def arc(self, t1, keys=(), yaw=None, tip=None):
        self.segs.append(dict(on=False, arc=True, t0=self.t, t1=float(t1), keys=list(keys), yaw=yaw, tip=tip))
        self.t = float(t1)
        return self

    def home(self, up=6.0, tip=None):
        """离地，照 b 那个循环里这只脚自己的路子迈（真人的），到最后正好接上。从圈里脚也在身后这么远的那一格接起，快慢匀着放；
        跟它差多远，往前那份一路化到底，高低和脚底俯仰 up 个 tick 就化掉。人还蹲着、脚还拖在身后的时候用：脚先提起来再往前带，不贴着地刮。"""
        self.segs.append(dict(on=False, arc=True, home=float(up), tip=tip, t0=self.t, t1=float(self.q.n), keys=[], yaw=None))
        self.t = float(self.q.n)
        return self

    def _toe(self):
        return TOE * SIDE[self.sd]

    def _turnout(self, t1):
        """没写脚尖朝哪的时候：接着上一个动作里踩着的那只脚，慢慢转成下一个动作要的。站着脚尖撇得开，走跑收得直。"""
        q = self.q
        first, last = self.t <= 0.0, t1 >= q.n - 0.01
        ya = q.a.leg(self.sd, q.pa)["yaw"] if first else None
        yb = q.b.leg(self.sd, q.pb)["yaw"] if last else None
        if ya is None or yb is None:
            return self._toe() if ya is None and yb is None else yb if ya is None else ya
        return ya if abs(ya - yb) < 0.01 else [(0.0, ya, 0.0), (min(9.0, t1 * 0.6), yb, 0.0), (t1, yb, 0.0)]

    def _loop_foot(self, L, phi):
        """循环里这只脚此刻：角度、脚掌在根前面多远、脚底俯仰变得多快（每 tick）。"""
        e = 0.25
        f = lambda t: L.leg(self.sd, L.ahead(phi, t, t * L.speed(phi)))
        return f(0.0), (f(e)["ang"][3] - f(-e)["ang"][3]) / (2 * e)

    def _yw(self, sg, t):
        y = sg["yaw"]
        if y is None:                                           # 半空：从上一段的朝向慢慢转到下一段的
            y0, y1 = sg["y01"]
            return y0 + (y1 - y0) * smooth((t - sg["t0"]) / max(sg["t1"] - sg["t0"], 1e-6))
        return float(y(t)) if callable(y) else y

    def on_a(self, t1, keys, yaw=None, slide=None):
        """接着 a 里踩着的这只脚，踩到 t1。keys 只写后面的俯仰，开头自动接上；yaw 同理。"""
        g, sl = self._loop_foot(self.q.a, self.q.pa)
        assert g["on"], "a 里这只脚此刻不在地上"
        return self.on(t1, g["ball"], [(0.0, g["ang"][3], sl)] + list(keys), slide=slide,
                       yaw=g["yaw"] if yaw is None else [(0.0, g["yaw"], yaw[0])] + yaw[1:] if not isinstance(yaw[0], tuple) else [(0.0, g["yaw"], 0.0)] + yaw)

    def on_b(self, keys, y0=None, yaw=None, x0=None):
        """踩到最后，正好是 b 里踩着的这只脚。keys 写落地那几下的俯仰，结尾自动接上。
        y0 = 开头这只脚偏里 / 偏外多少（站着比走着脚分得开，慢慢收过去；镜头从侧面看不见）。
        x0 = (开头这只脚比最后靠前多少米, 到第几个 tick 挪完)：脚正绕着脚掌碾，顺势蹭过去的那一点。"""
        q = self.q
        g, sl = self._loop_foot(q.b, q.pb)
        assert g["on"], "b 里这只脚此刻不在地上"
        ks = [k for k in keys if k[0] < q.n - 0.01]
        t = (ks[-1][0] if ks else self.t) + 3.0
        while isinstance(q.b, Loop) and t <= q.n - 2.5:         # 落稳以后脚跟几时抬，照循环自己的来。不然脚一直平踩到最后，膝盖要绷直好几格
            h = q.b.leg(self.sd, q.phi_b(t))
            if h["on"]:
                ks.append((t, float(h["ang"][3])))
            t += 3.0
        dy = None if y0 is None else [(self.t, (0.0, y0 - g["ball"][1])), (q.n, (0.0, 0.0))]
        if x0 is not None:
            dy = [(self.t, (x0[0], (y0 or g["ball"][1]) - g["ball"][1]), (0.0, 0.0)), (x0[1], (0.0, 0.0), (0.0, 0.0)), (q.n, (0.0, 0.0))]
        return self.on(q.n, g["ball"] + np.array([q.X, 0.0]), ks + [(q.n, g["ang"][3], sl)], slide=dy, yaw=yaw)

    def ball_b(self):
        """b 里这只脚踩在世界里哪儿。"""
        return self.q.b.leg(self.sd, self.q.pb)["ball"] + np.array([self.q.X, 0.0])

    # ---- 算 ----
    def _stance(self, sg, t):
        q, k = self.q, self.q.m.k
        F = rz(q.yaw(t))
        H = q._hip(self.sd, t)
        p = float(sg["pitch"](t))
        ball = sg["ball"] + (sg["slide"](t) if sg["slide"] is not None else 0.0)
        A = k.ankle_on(self.sd, ball, np.eye(3), self._yw(sg, t), p)
        fl, ab, kn, over = k.leg_angles(self.sd, H, A, F)
        return np.array([fl, ab, kn, p]), over, A, ball

    def finish(self):
        q = self.q
        d = 0.5
        for j, sg in enumerate(self.segs):
            if sg["on"]:
                continue
            if sg["yaw"] is None:
                sg["y01"] = (self._yw(self.segs[j - 1], sg["t0"]) if j else q.a.leg(self.sd, q.phi_a(0.0))["yaw"],
                             self._yw(self.segs[j + 1], sg["t1"]) if j + 1 < len(self.segs) else q.b.leg(self.sd, q.phi_b(sg["t1"]))["yaw"])
            if sg.get("arc"):
                self._finish_arc(j, sg, d)
                continue
            T, V = [], []
            for e in (3, 2, 1, 0):
                t = sg["t0"] - e * d
                T.append(t)
                V.append(self._stance(self.segs[j - 1], t)[0] if j else q.a.leg(self.sd, q.phi_a(t))["ang"])
            clear, back = list(sg["clear"] or ()), self._stance(self.segs[j - 1], sg["t0"])[3][0] if j else -math.inf
            for k in sg["keys"]:
                out = k[4] if len(k) > 4 else sg["out"]
                fl, kn, pl = k[1:4] if sg["clear"] is None else self._tuck(sg, float(k[0]), k[1:4], out, clear.pop(0) if len(clear) > 1 else clear[0], back)
                T.append(float(k[0]))
                V.append(np.array([fl, out, kn, fl - kn - pl]))
            for e in (0, 1, 2, 3):
                t = sg["t1"] + e * d
                T.append(t)
                V.append(self._stance(self.segs[j + 1], t)[0] if j + 1 < len(self.segs) else q.b.leg(self.sd, q.phi_b(t))["ang"])
            sg["f"] = spline(T, V)
        return self

    TUCK = (92.0, 144.0, -14.0)                                 # 收到底：大腿抬平，膝盖弯到底，脚尖勾着

    def _tuck(self, sg, t, a, out, clear, back):
        """迈步的关节角是照站直的胯编的。人还蹲着就照着走，脚会伸进地里，被地面顶着往后蹭：
        脚尖勾一点，大腿多抬、膝盖多弯一点，正好让鞋底离地 clear 米，脚掌也不比离地那一下更靠后（back）。本来就够的不动。"""
        q, k = self.q, self.q.m.k
        H, F, yw, ge = q._hip(self.sd, t), rz(q.yaw(t)), self._yw(sg, t), self.q.m.k.geom[self.sd]

        def at(w):
            b = [x + (y - x) * min(1.0, w * g) for x, y, g in zip(a, self.TUCK, (1.0, 1.0, 4.0))]      # 先勾脚尖，还不够再收腿
            A, _ = k.leg_pos(self.sd, H, F, b[0], out, b[1])
            foot = k.foot_rot(np.eye(3), yw, b[0] - b[1] - b[2])
            return b, min(q.m.sole(self.sd, A, foot) - q.ground(t) - clear, (A - foot @ ge["ank"])[0] - back) >= 0.0
        if at(0.0)[1]:
            return a
        lo, hi = 0.0, 1.0
        for _ in range(20):
            w = (lo + hi) / 2
            lo, hi = (lo, w) if at(w)[1] else (w, hi)
        return at(hi)[0]

    def _finish_arc(self, j, sg, d):
        q, k = self.q, self.q.m.k

        def side(L, phi, t):                                    # 循环 / 别的过渡里这只脚：脚踝位置 + 俯仰
            g = L.leg(self.sd, phi(t))
            return np.append(g["ank"] + q.at_root(t), g["ang"][3])

        def stance(p, t):
            a, over, A, ball = self._stance(p, t)
            return np.append(A, a[3])
        if "home" in sg:
            L, t0, t1 = q.b, sg["t0"], sg["t1"]
            n = t1 - t0
            of = (lambda t: stance(self.segs[j - 1], t)) if j else (lambda t: side(q.a, q.phi_a, t))

            def path(s):                                        # 圈里第 s 格（几分之几圈）：脚踝在根前面哪儿、离地多高，脚底俯仰
                g = L.leg(self.sd, s if self.sd == "R" else s + 0.5)
                return np.append(g["ank"], g["ang"][3])
            end = L.g._phi(self.sd, q.pb) or 1.0                # 放完的时候走到圈里哪一格（1 = 正好落地）
            ss = np.linspace(L.g.duty, end, 80)
            s0 = float(ss[np.argmin([abs(path(s)[0] - of(t0)[0] + q.root(t0)) for s in ss])])         # 从圈里脚也在身后这么远的那一格接起
            rate, mean = q.speed(q.n) / L.C, (end - s0) / n
            s = Curve([(t0 - 9.0, s0 - 9.0 * mean, mean), (t0, s0, mean), (t1, end, rate), (t1 + 9.0, end + 9.0 * rate, rate)])
            to = lambda t: path(s(t)) + np.array([q.root(t), 0.0, 0.0, 0.0])
            gap = lambda t: of(t) - to(t)
            x0, v0 = gap(t0), (gap(t0 + d) - gap(t0 - d)) / (2 * d)
            left = [fade(x, u, sg["home"]) for x, u in zip(x0, v0)]
            left[0] = lambda t: x0[0] * (1 - smooth(t / n)) + v0[0] * 0.75 * n * (lambda u: u - 6 * u ** 3 + 8 * u ** 4 - 3 * u ** 5)(min(max(t, 0.0) / (0.75 * n), 1.0)) + v0[0] * min(t, 0.0)
            sg["f"] = lambda t: to(t) + np.array([f(t - t0) for f in left])
            return
        T, V = [], []
        for e in (3, 2, 1, 0):
            t = sg["t0"] - e * d
            T.append(t)
            V.append(stance(self.segs[j - 1], t) if j else side(q.a, q.phi_a, t))
        for key in sg["keys"]:
            t, x, z, pitch = key[:4]
            h = q._hip(self.sd, t)
            pel = q.pose(t)["pel"]
            y = key[4] if len(key) > 4 else 0.045 * SIDE[self.sd] + pel[1]
            T.append(float(t))
            V.append(np.append(k.ankle_on(self.sd, (q.root(t) + pel[0] + x, y), np.eye(3), self._yw(sg, t), pitch, z), pitch))
        for e in (0, 1, 2, 3):
            t = sg["t1"] + e * d
            T.append(t)
            V.append(stance(self.segs[j + 1], t) if j + 1 < len(self.segs) else side(q.b, q.phi_b, t))
        sg["f"] = spline(T, V)

    def _floor(self, A, foot, edge, ground=0.0):
        """半空的脚离地太低就往上让多少（米）。edge 0–1：两头（刚离地 / 快落地）不让，免得接不上。"""
        z = self.q.m.sole(self.sd, A, foot) - ground
        e = 0.012 * edge
        return 0.5 * (math.sqrt(z * z + e * e) - z) if z < 0.05 else 0.0

    def _tip(self, sg, t, A, foot):
        """迈步的路上脚尖太低，脚再提多少（米）：松着的脚尖至少离地 sg["tip"]。刚离地、快落地的三格里慢慢来；本来就高出一厘米以上的不动。"""
        w, h = smooth((t - sg["t0"]) / 3.0) * smooth((sg["t1"] - t) / 3.0), self.q.tip if sg["tip"] is None else sg["tip"]
        if h <= 0.0 or w <= 0.0:
            return 0.0
        z, e = self.q.m.sole(self.sd, A, foot, LIMP) - self.q.ground(t) - h, 0.01
        return w * (0.0 if z >= e else -z if z <= -e else (e - z) ** 2 / (4 * e))

    def at(self, t):
        q, k = self.q, self.q.m.k
        for sg in self.segs:
            if t < sg["t1"] or sg is self.segs[-1]:
                break
        F, H, yw, I3 = rz(q.yaw(t)), q._hip(self.sd, t), self._yw(sg, t), np.eye(3)
        knee = lambda pole: over_toe(self.sd, pole, yw, q.yaw(t))
        if sg["on"]:
            a, over, A, ball = self._stance(sg, t)
            _, pole = k.leg_pos(self.sd, H, F, *a[:3])
            return dict(ank=A, foot=k.foot_rot(I3, yw, a[3]), pole=knee(pole), on=True, ball=ball, ang=a, over=over, yaw=yw)
        edge = min(1.0, max(0.0, t - sg["t0"]) / 1.5, max(0.0, sg["t1"] - t) / 1.5)
        if sg.get("arc"):
            v = sg["f"](t)
            foot = k.foot_rot(I3, yw, v[3])
            A = v[:3] + Z * self._floor(v[:3], foot, edge, q.ground(t))
            A = A + Z * self._tip(sg, t, A, foot)
            fl, ab, kn, over = k.leg_angles(self.sd, H, A, F)
            _, pole = k.leg_pos(self.sd, H, F, fl, ab, kn)
            return dict(ank=A, foot=foot, pole=knee(pole), on=False, ball=A[:2].copy(), ang=np.array([fl, ab, kn, v[3]]), over=over, yaw=yw)
        a = sg["f"](t)
        A, pole = k.leg_pos(self.sd, H, F, *a[:3])
        foot = k.foot_rot(I3, yw, a[3])
        up = self._floor(A, foot, edge, q.ground(t))
        up += self._tip(sg, t, A + Z * up, foot)
        if up > 1e-4:                                           # 快蹭到地了：脚抬一点，膝盖跟着弯
            A = A + Z * up
            fl, ab, kn, _ = k.leg_angles(self.sd, H, A, F)
            _, pole = k.leg_pos(self.sd, H, F, fl, ab, kn)
            a = np.array([fl, ab, kn, a[3]])
        return dict(ank=A, foot=foot, pole=knee(pole), on=False, ball=np.array([A[0], A[1]]), ang=a, over=0.0, yaw=yw)


class Pin:
    """转身转到一半的那一格：姿势、两只脚踩在哪直接写。phi = 离这一格几个 tick。rate = {通道: 每 tick 变多少}。"""
    C = math.inf

    def __init__(self, man, pose, feet, v=0.0, rate=None):
        self.m, self.p, self.feet, self.v, self.rate = man, pose, feet, v, rate or {}

    def speed(self, phi):
        return self.v

    def ahead(self, phi, dt, dx):
        return phi + dt

    def pose(self, phi):
        p = {k: np.array(v, float) for k, v in self.p.items()}
        for k, r in self.rate.items():
            p[k] = p[k] + np.asarray(r, float) * phi
        return p

    def cloth(self, phi):
        return None                                             # 布飘到哪算哪

    def leg(self, sd, phi):
        f = self.feet[sd]
        if "lift" in f:                                         # 这只脚在半空：离地多高、相对根每 tick 挪多少
            b = np.array(f["ball"], float) + np.array([f.get("dx", 0.0) * phi, 0.0])
            return dict(ank=self.m.k.ankle_on(sd, b, np.eye(3), f["yaw"], f.get("pitch", 0.0), f["lift"] + f.get("dz", 0.0) * phi),
                        ang=np.array([0.0, 0.0, 0.0, f.get("pitch", 0.0)]), on=False, yaw=f["yaw"], over=0.0, ball=b)
        return dict(ball=np.array(f["ball"], float) - np.array([self.v * phi, 0.0]), ang=np.array([0.0, 0.0, 0.0, f.get("pitch", 0.0)]), on=True, yaw=f["yaw"], over=0.0)


class Mirror:
    """转身的后半段：画出来是镜像的，所以从前半段的最后一格左右对调着接。右脚变左脚，右手变左手。"""
    C = math.inf

    def __init__(self, seq: Seq):
        self.s, self.m = seq, seq.m

    def speed(self, t):
        return -self.s.speed(t)

    def ahead(self, phi, dt, dx):
        return phi + dt

    def yaw(self, t):
        y = self.s.yaw(t)
        return (180.0 if y > 0 else -180.0) - y

    def pose(self, t):
        p = self.s.pose(t)
        o = {k: np.array(v, float) for k, v in p.items()}
        o["pel"][0] *= -1
        o["rot"][0] *= -1
        o["rot"][2] *= -1
        o["tor"][1:] *= -1
        o["look"][0] *= -1
        o["bl"][1] *= -1
        o["armR"], o["armL"] = np.array(p["armL"], float), np.array(p["armR"], float)
        return o

    def leg(self, sd, t):
        q = dict(self.s.leg("L" if sd == "R" else "R", t))
        M = np.array([-1.0, 1.0, 1.0])
        q["ank"], q["ball"], q["pole"] = q["ank"] * M, q["ball"] * M[:2], q["pole"] * M
        q["foot"] = np.diag(M) @ q["foot"] @ np.diag([1.0, -1.0, 1.0]) @ np.diag([1.0, 1.0, 1.0])
        q["yaw"] = (180.0 if self.s.yaw(t) > 0 else -180.0) - q["yaw"]
        return q

    def cloth(self, t):
        n = self.s.cloth(t) * np.array([-1.0, 1.0, 1.0])
        return n[[0, 1, 2, 3, 6, 7, 4, 5]]


# ================================================================ 走、跑
def human(name, **g):
    """真人那一圈 + 拿着刀时右胳膊和刀怎么摆（自己写的）。"""
    d = HUMAN[name]
    return dict({k: d[k] for k in ("cycle", "ticks", "duty", "land", "foot_y")}, human=name, stamp=hashlib.md5((json.dumps(d, sort_keys=True) + repr((ROLL, ROLL_K, KNEE_MIN))).encode()).hexdigest()[:10],
                heel=[tuple(q) for q in d["heel"]], heel_v=tuple(d["heel_v"]), swing=[tuple(q) for q in d["swing"]], toe_out=TOE, **g)


# 走：真人快走（CMU 动作捕捉 07_12，一秒 1.94 米，一圈 53 格），上身是直的。12-30 飞宇：“真人打底”“不要让主角罗锅”。
WALK = human("walk",
    armR=dict(flex=(4.0, 9.0, 0.54), abd=(9.0, 1.0, 0.5), elbow=(20.0, 4.0, 0.60), inward=(6.0, 2.0, 0.5)),
    blade=(-38.0, 6.0), blade_swing=(4.0, 0.62), blade_out=(1.5, 0.6), wristL=(-3.0, 4.0, 0.70, 0.0), fistL=0.62,
)
# 跑：同一个人跑了九趟（CMU 09_01–06、09_09–11，一秒 3.55 米）叠成的一圈，步子按游戏的一秒 4.375 米放大。
# 用户以前点过头的几条照旧：身子从后脚到头一条斜线往前倒（胯和躯干一样斜，不从腰上折），后腿蹬直了才离地，脚落在身子底下，下巴收着看前面的地。
RUN = human("run",
    armR=dict(flex=(-27.0, 13.0, 0.36), abd=(15.0, 2.0, 0.3), elbow=(16.0, 8.0, 0.40), inward=(-2.0, 2.0, 0.4)),
    blade=(203.0, 8.0), blade_swing=(5.0, 0.55), blade_out=(2.0, 0.5), wristL=(4.0, 3.0, 0.6, 0.0), fistL=0.95,
    cloth=dict(drag=dict(F=0.066, B=0.040, R=0.050, L=0.050), stiff=0.022),      # 后片少飘一点，顺着身子那条斜线搭下去；前片迎着风贴腿
)

# 站着：放松地站。飞宇 12-30：“站的有点太直了，跟当兵的一样立正了，我要自然点”，先前还说过不许罗锅、伸脖子。
# 是动捕师从真人站着等车里挑的一格（project-files art-tools/动捕_12-30/放松站/ 的“站定”）拆成的数：重心八成在左腿，右脚在前、膝盖松着，
# 两只脚尖往外撇，胳膊自己垂着，背是直的。真人那段轻轻的晃动 390 格，打包时整段换进去（见那边的 说明.md），所以这里一动不动。
IDLE = dict(pel=(-0.030, 0.018, 0.8838), rot=(5.0, 1.0, 3.0), tor=(-1.9, -3.5, -6.0), look=(0.0, 4.5), neck=(0.0,),
            armR=(-8.2, 8.9, 27.4, 10.2), armL=(6.0, 7.0, 21.0, 10.0), bl=(-43.4, 0.0), wl=(0.0, 0.0), fist=(1.0, 0.62))
IDLE_FEET = dict(R=dict(ball=(0.225, -0.125), yaw=-10.0, pitch=0.0), L=dict(ball=(-0.030, 0.085), yaw=26.0, pitch=0.0))
IDLE_TICKS = 390
# 过渡里那些写死的中间姿势（keys）是照这个老站姿编的，见 Seq._stood
STOOD = dict(pel=(0.007, 0.0, 0.886), rot=(0.0, 2.0, 0.0), tor=(0.0, 0.0, 0.0), look=(0.0, 0.0), neck=(0.0,),
             armR=(-7.0, 23.0, 51.0, 44.0), armL=(2.0, 15.0, 45.0, 44.0), bl=(-46.0, 0.0), wl=(0.0, 0.0), fist=(1.0, 1.0))


class Set:
    """全套基础动作：循环 + 站姿 + 过渡。"""

    def __init__(self, man=None):
        self.m = man or Man()
        self.walk = Loop(Gait(self.m, **WALK))
        self.run = Loop(Gait(self.m, **RUN))
        self.idle = Stand(self.m, IDLE, IDLE_FEET, IDLE_TICKS)
        self._d, self._b = None, {}

    @property
    def dodge_s(self):
        if self._d is None:
            self._d = self.dodge()
            self._d.build()
        return self._d

    # ---- 起步 ----
    def start_walk(self):
        """站着 → 走：左脚（后脚）迈出去，右脚蹬。到左脚跟落地正好接上走路的半圈处。"""
        v = self.walk.v / PX
        d = (IDLE_FEET["R"]["ball"][0] - self.walk.leg("R", 0.5)["ball"][0]) / PX
        s = Seq(self.m, "起步走", 23, self.idle, 0.0, self.walk, 0.5, [(0, 0.12), (4, 0.55), (10, v), (23, v)],
                {"*": (0, 14), "armR": (1, 18), "armL": (1, 18), "bl": (2, 20), "look": (0, 8)},
                accent=[("rot", 1, [(0, 0), (6, 3.0), (18, 0)]), ("pel", 2, [(0, 0), (4, -0.012), (12, 0)]), ("tor", 0, [(0, 0), (6, 2.0), (18, 0)])], dist=d)
        s.foot["R"].on_b([(0, 0, 0), (9, 0, 0)], y0=IDLE_FEET["R"]["ball"][1])
        s.foot["L"].on(4.4, IDLE_FEET["L"]["ball"], [(0, 0, 0), (4.4, -34, -9)]).off(23, [(8.8, 8, 60, 0), (13.7, 29, 62, -12), (18.6, 34, 22, -7)])
        return s

    def start_run(self):
        """站着 → 跑：人先往前栽、沉一下，右脚（前脚）钉住往后蹬到底，左膝提上去；刀被甩在身后，沿着镜头这边的地面扫半圈。
        前几步比跑起来压得更低，但还是从脚跟到头一条斜线：躯干和胯一起倒，不从腰上折。"""
        L, n = self.run, 21
        v, a = L.v / PX, IDLE_FEET["R"]["ball"][0]
        s = Seq(self.m, "起步跑", n, self.idle, 0.0, L, 0.5, [(0, 0.5), (3, 1.5), (8, 2.4), (12, v), (n, v)],
                {"*": (0, 14), "rot": (0, 12), "tor": (1, 14), "armR": (0, 15), "armL": (0, 12), "bl": (1, 17), "look": (0, 8), "fist": (0, 8)},
                accent=[("rot", 1, [(0, 0), (4.5, 9.0), (10, 8.0), (n, 0)]),
                        ("pel", 2, [(0, 0), (3.5, -0.050), (10, -0.024), (n, 0)]), ("pel", 0, [(0, 0), (5, 0.03), (15, 0.0)]),
                        ("bl", 1, [(0, 0), (4, 30.0), (8, 46.0), (17, 0)]), ("armR", 2, [(0, 0), (4, 16.0), (13, 0)])], turn_bl=-360.0,
                dist=(a - L.g.ball("R", 0.5)[0]) / PX)
        s.cloth_kw = self.FLOW
        to = s.when(a - L.g.ball("R", L.g.duty)[0])                # 右脚蹬到和跑起来一样远的地方才离地
        s.foot["R"].on(to, IDLE_FEET["R"]["ball"], [(0, 0, 0), (4, 0, 0), (to, -62.0, -9.0)]).off(n, [])
        s.foot["L"].on(1.8, IDLE_FEET["L"]["ball"], [(0, 0, 0), (1.8, -20, -12)]).off(n, [(5.9, 12, 82, 8), (9.7, 44, 101, -2), (13.5, 60, 88, -9), (17.2, 56, 67, -12)])
        return s

    # ---- 影穿 ----
    FLOW = dict(stiff=0.026, drag=dict(F=0.052, B=0.026, R=0.040, L=0.040))      # 起步、接着跑：后片跟着身子那条斜线走，别翘在屁股后面
    DASH = dict(stiff=0.034, drag=0.030, carry=0.92)            # 一瞬间 12 米/秒：风只算一点点，不然后摆会翻到背上
    DODGE_V = [(0, 0.6), (1, 1.2), (2, 2.6), (3, 5.0), (4, 6.6), (5, 7.0), (6, 6.9), (8, 5.8), (10, 4.6), (12, 3.45), (14, 2.4), (16, 1.35), (18, 0.55), (20, 0.0), (30, 0.0)]

    def dodge(self):
        """影穿：沉身收住 → 左脚（后脚）一蹬到底 → 人放平贴着地掠出去，左拳护在胸前（别挡着脸，剪影要留空）、刀留在身后 → 右脚前面落地刹住，左脚尖拖着地收回来 → 站回来。"""
        n = 30
        s = Seq(self.m, "影穿", n, self.idle, 0.0, self.idle, 0.0, self.DODGE_V, keys=dict(
            pel=[(2.3, (-0.02, 0, 0.715)), (4.5, (0.05, 0, 0.690)), (7, (0.04, 0, 0.700)), (10, (0.0, 0, 0.690)), (13, (-0.07, 0, 0.660)), (16, (-0.10, 0, 0.640)), (20, (-0.05, 0, 0.73)), (25, (0.0, 0, 0.865))],
            rot=[(2.3, (-4, 24, 0)), (4.5, (2, 40, 0)), (7, (7, 46, 2)), (10, (8, 43, 2)), (13, (8, 26, 0)), (15.5, (6, 5, 0)), (19, (3, -1, 0)), (25, (1, 2, 0))],
            tor=[(2.3, (24, 0, -16)), (4.5, (16, 0, -24)), (7, (10, 0, -30)), (10, (14, 0, -28)), (13, (25, 0, -14)), (15.5, (28, 0, 4)), (19, (15, 0, 6)), (25, (2, 0, 0))],
            look=[(2.3, (0, 9)), (8, (0, 15)), (16, (0, 7)), (25, (0, 0))],
            neck=[(2.3, (0,)), (25, (0,))],
            armR=[(2.3, (-10, 24, 40, 20)), (5, (-6, 22, 24, 6)), (8, (2, 20, 14, 0)), (12, (-2, 20, 18, 0)), (16, (-10, 24, 38, 14)), (20, (10, 24, 44, 34)), (25, (-3, 23, 50, 42))],
            armL=[(2.3, (40, 18, 80, 40)), (5, (78, 13, 82, 36)), (8, (90, 11, 64, 28)), (12, (80, 13, 66, 32)), (16, (40, 20, 62, 42)), (21, (4, 18, 50, 44))],
            bl=[(2.3, (-58, 10)), (5, (-104, 20)), (8, (-160, 12)), (11, (-172, 6)), (14, (-166, 8)), (17.5, (-112, 20)), (21, (-52, 10)), (24, (-38, 4))],
            wl=[(5, (0, 0)), (25, (0, 0))], fist=[(5, (1, 1)), (25, (1, 1))]))
        s.cloth_kw, s.tip = self.DASH, 0.0
        R, L, E = IDLE_FEET["R"], IDLE_FEET["L"], X[:2] * s.X
        s.foot["L"].on(5.6, L["ball"], [(0, 0, 0), (1.5, -8), (3, -26), (5.6, -62, -14)]).off(14, [(8, -38, 42, 25), (11, -30, 56, 28)])
        s.foot["L"].on(n, E + L["ball"], [(14, -72, 0), (19, -40), (23, 0, 0)], slide=[(14, (-0.66, 0)), (17, (-0.40, 0)), (22, (0.0, 0))])
        s.foot["R"].on(1.8, R["ball"], [(0, 0, 0), (1.8, -14, -10)]).off(13, [(4, 70, 106, -8), (7, 74, 80, -4), (10, 66, 50, -6)])
        s.foot["R"].on(n, E + R["ball"], [(13, 14, -8), (15.5, 0, 0)], slide=[(13, (-0.12, 0), (0.045, 0)), (18, (0, 0), (0, 0))])
        return s

    @staticmethod
    def STEP(n):
        """闪完接着跑，身后那条腿怎么收上来：脚跟先跟着往上收，膝盖再往前提，小腿垂着带过去（和跑起来一样，不踢直）。"""
        return [(n * 0.21, -6, 88, 14), (n * 0.395, 30, 107, 2), (n * 0.595, 57, 92, -8), (n * 0.805, 56, 67, -12)]

    def dodge_run(self):
        """影穿落地不刹，右脚一沾地就接着跑。"""
        d, t0, L, n = self.dodge_s, 13.0, self.run, 17
        R0 = d.leg("R", t0)["ball"]
        s = Seq(self.m, "影穿接跑", n, d, t0, L, 0.5, [(0, d.speed(t0) / PX), (5, 2.7), (n, L.v / PX)],
                inert={"*": 14, "rot": 13, "tor": 10, "pel": 14, "bl": 12, "armL": 13}, turn_bl=-360.0,
                accent=[("pel", 2, [(0, 0), (4, -0.02), (13, 0)])], dist=(R0[0] - L.g.ball("R", 0.5)[0]) / PX)
        to = s.when(R0[0] - L.g.ball("R", L.g.duty)[0])
        s.foot["R"].on(to, R0, [(0, 14, -8), (2.5, 0, 0), (5, 0, 0), (to, -62, -9)]).off(n, [])
        s.foot["L"].off(n, self.STEP(n))
        s.cloth_kw = self.FLOW
        return s

    # ---- 刹停 ----
    BRAKE = dict(R=(0.76, 6), L=(0.26, 6))                      # 两种刹法的样板从跑的哪一格切出来、几个 tick 后刹车脚落地

    def brake(self, N):
        """跑 → 站住。N 脚伸到身前先落地蹬住、蹭一小段，人往后坐、往下沉，后脚脚尖拖着地，刀被惯性从身后贴着地甩到前面，后脚再跟上来站稳。
        别的相位都先接到这一段落地那一格（brake_in），所以后半段只有左右两份。"""
        if N in self._b:
            return self._b[N]
        L, (q, tl) = self.run, self.BRAKE[N]
        P = "L" if N == "R" else "R"
        k = 1.0 if N == "R" else 1.22                           # 左脚刹：身子要多往前走一截、右脚再迈到前面，长一点
        n = int(math.ceil(tl + (16 if N == "R" else 20)))
        vl = 1.40                                               # 松了键就得马上慢下来：滑远了打架时站不准
        t = lambda x: tl + x * k
        v = [(0, L.v / PX), (tl, vl), (t(3), vl * 0.76), (t(6), vl * 0.44), (t(9), vl * 0.13), (t(11), 0.0), (n, 0.0)]
        s = Seq(self.m, "跑刹停" + N, n, L, q, self.idle, 0.0, v, turn_bl=360.0, keys=dict(
            pel=[(tl, (-0.17, 0, 0.785)), (t(3.5), (-0.215, 0, 0.725)), (t(6.5), (-0.17, 0, 0.735)), (t(10), (-0.06, 0, 0.82)), (t(13.5), (0.010, 0, 0.885))],
            rot=[(tl, (0, 2, 0)), (t(3.5), (4, -13, 0)), (t(6.5), (4, -10, 0)), (t(10), (2, -1, 0)), (t(13.5), (0, 3, 0))],
            tor=[(tl, (-1, 0, 2)), (t(3.5), (3, 0, 8)), (t(6.5), (4, 0, 6)), (t(10), (1, 0, 0)), (t(13.5), (-1, 0, 0))],
            look=[(tl, (0, 9)), (t(4), (0, 3)), (t(11), (0, 0))], neck=[(tl, (-3,)), (t(4), (2,)), (t(9), (1,))],
            armR=[(tl, (-32, 18, 30, 0)), (t(4), (-8, 22, 26, 10)), (t(8), (18, 24, 34, 28)), (t(12.5), (-2, 23, 49, 42))],
            armL=[(tl, (27, 18, 98, 30)), (t(2.5), (26, 20, 108, 44)), (t(5), (14, 19, 92, 52)), (t(8), (2, 17, 60, 50)), (t(12.5), (2, 16, 46, 43))],
            bl=[(tl, (200, 10)), (t(3), (212, 12)), (t(6), (246, 14)), (t(9), (304, 10)), (t(11.5), (326, 4)), (t(14), (318, 1))],
            wl=[(t(4), (-10, 0)), (t(10), (0, 0))], fist=[(tl, (1, 0.9)), (t(4), (1, 0.5)), (t(10), (1, 1))]))
        E, F = X[:2] * s.X, IDLE_FEET
        s.foot[N].off(tl, self._swing_keys(L, N, q, tl)).on(n, E + F[N]["ball"], [(tl, 19, -7), (tl + 3.5, 0, 0)], slide=[(tl, (-0.10, 0), (0.040, 0)) if N == "R" else (tl, (-0.02, 0), (0.008, 0)), (tl + 5, (0, 0), (0, 0))])
        to = 1.4
        s.foot[P].on_a(to, [(to, -57, -8)]) if L.leg(P, q)["on"] else None
        if P == "L":
            tp = t(12.0)
            s.foot[P].arc(tp, [(tl - 1, -0.50, 0.110, -62), (t(3.5), -0.47, 0.012, -56), (t(6.5), -0.36, 0.010, -48), (t(9.5), -0.17, 0.030, -24)], tip=0.0)
            s.foot[P].on(n, E + F[P]["ball"], [(tp, -8, 3), (tp + 3, 0, 0)])
        else:
            tp = t(12.0)
            s.foot[P].arc(tp, [(tl - 1, -0.50, 0.110, -62), (t(3.5), -0.47, 0.012, -56), (t(6.0), -0.34, 0.020, -46), (t(9.0), -0.03, 0.060, -12)], tip=0.0)
            s.foot[P].on(n, E + F[P]["ball"], [(tp, 7, -3), (tp + 3, 0, 0)])
        s.land = tl
        s.build()
        self._b[N] = s
        return s

    def _swing_keys(self, L, sd, phi, n, up=5.0):
        """离地的脚提前落地：还是跑（走）那条腿的路子，只是走得快一点、最后伸得高一点（人在往下坐，不抬高会蹭地）。"""
        end = math.floor(phi) + (1.0 if sd == "R" else 0.5)
        end += 1.0 if end <= phi else 0.0
        ks = []
        for f in ((0.30, 0.56, 0.80) if n > 6.5 else (0.40, 0.74) if n > 3.4 else (0.55,)):
            a = L.leg(sd, phi + (end - phi) * f)["ang"]
            u = up * smooth((f - 0.3) / 0.4)
            ks.append((n * f, a[0] + u, a[2] + u * 0.7, a[0] - a[2] - a[3]))
        return ks

    def brake_in(self, phi):
        """跑到 phi 这一格松了键：接到上面两种刹法的落地那一格。"""
        L, q = self.run, phi % 1.0
        N = "R" if q >= 0.5 else "L"
        P = "L" if N == "R" else "R"
        T, sg = self.brake(N), q % 0.5
        n = int(np.clip(math.ceil(2.0 + (0.5 - sg) * L.n * 0.31), 4, 8))
        s = Seq(self.m, "跑刹停接%.2f" % q, n, L, q, T, T.land, [(0, L.v / PX), (n * 0.5, 1.82), (n, T.speed(T.land) / PX)], inert={"*": n})
        s.foot[N].off(n, self._swing_keys(L, N, q, n))
        g = L.leg(P, q)
        if g["on"]:
            to = min(max(1.0, s.when(g["ball"][0] + 0.44)), n - 1.2)
            if T.leg(P, T.land)["ball"][0] + s.X < g["ball"][0] - 0.05:      # 样板里这只脚还要再靠后：早点离地，慢慢挪过去
                to = min(to, max(1.0, n - 5.0))
            back = np.clip((s.root(to) - g["ball"][0]) / 0.50, 0, 1)
            s.foot[P].on_a(to, [(to, min(g["ang"][3], -14) if to < 1.6 else -10 - 46 * smooth(back * 1.1), -7)])
            s.foot[P].arc(n, [])
        else:
            s.foot[P].arc(n, [])
        s.build()
        return s

    # ---- 转身 ----
    # 人真的转过去：前半段转到侧面看是背影（或正面），刀和两只手收在身子中线上；后半段画出来左右镜像，接着转到另一边。
    # 中间那一格两半的剪影是一样的，所以右手刀换到“另一边”看不出来。
    MID = dict(pel=(0.0, -0.06, 0.862), rot=(0.0, 5.0, 0.0), tor=(4.0, 0.0, 12.0), look=(36.0, 0.0), neck=(0.0,),
               armR=(14.0, 10.0, 62.0, 45.0), armL=(14.0, 10.0, 62.0, 69.0), bl=(-49.0, 0.0), wl=(0.0, 0.0), fist=(1.0, 1.0))
    SPIN = 15.0                                                 # 转到一半时一个 tick 转多少度
    # 真人走着、站着掉头（CMU 38_04、39_11）：里侧那只脚先张开，在半空转好了再落地，落地时比胯多转三四十度；
    # 外侧那只钉着的脚让人从它上面转过去，自己碾得很少，胯转过它五十来度就提起来，跟着迈出去。所以转到一半时两只脚是张着的，不是并排拧着的。
    PLANTED, OPENED = 42.0, 130.0                               # 转到一半时：钉着的那只、先张开的那只，脚尖各朝哪（0 = 原来的方向，180 = 新方向）

    def _off_yaw(self, t, y, sg, n, sd, end=None):
        """钉着的那只脚提起来以后，在半空跟着人转正：t 离地、那时朝 y；end = 落地时朝哪。"""
        e, T = TOE * SIDE[sd] if end is None else end, min(9.0, n - t)
        return Curve([(t, y, -7.0 * sg), (t + T * 0.33, e + (y - e) * 0.53), (t + T * 0.72, e + (y - e) * 0.10), (t + T, e, 0)] + ([(n, e, 0)] if n > t + T + 0.1 else []))

    def _all(self, **keys):
        """没写的通道也按“开头结尾接上”走（不和 b 混）。"""
        return {**{k: [] for k in CHANNELS}, **keys}

    def turn_idle(self):
        """站着转身的前半：头先转，左脚往后让开半步，右脚绕着脚掌碾过去。"""
        if "ti" in self._b:
            return self._b["ti"]
        n, W, h, y = 7, self.SPIN, self.HALF, -0.108
        R = IDLE_FEET["R"]["ball"]
        mid = Pin(self.m, self.MID, dict(R=dict(ball=(h, y), yaw=self.PLANTED), L=dict(ball=(-h, y), yaw=self.OPENED)))
        s = Seq(self.m, "站着转身前", n, self.idle, 0.0, mid, 0.0, [(0, 0), (n, 0)], yaw=[(0, 0, 0), (2.5, 16), (n, 90, W)], keys=self._all(
            pel=[(3, (-0.005, 0.0, 0.858))], look=[(2.5, (34, 0))], tor=[(3, (3, 0, 13))], bl=[(3, (-52, 0))]))
        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 2), (n, self.PLANTED, 9)], slide=[(0, (0.0, 0.0), (0.0, 0.0)), (n, (h - R[0], y - R[1]), (0.0, 0.0))])
        s.foot["L"].on_a(1.2, [(1.2, -16, -9)]).arc(6.0, [(3.4, -0.10, 0.045, -22, 0.0)]).on(n, (-h, y), [(6.0, -8, 4), (n, -5, 3)], yaw=[(6.0, self.OPENED - 4, 4), (n, self.OPENED, 4)])
        s.cloth_kw = self.SPUN
        s.build()
        self._b["ti"] = s
        return s

    def turned_idle(self):
        """站着转身的后半：转正、站稳。"""
        A, n, W = self.turn_idle(), 11, self.SPIN
        M = Mirror(A)
        s = Seq(self.m, "站着转身后", n, M, A.n, self.idle, 0.0, [(0, 0), (n, 0)], yaw=[(0, M.yaw(A.n), -W), (5, 14), (8.5, 0, 0), (n, 0, 0)], keys=self._all(
            pel=[(4, (0.0, -0.01, 0.868)), (8, (0.006, 0, 0.886))], look=[(3, (-22, 0)), (6.5, (0, 0))], tor=[(4, (4, 0, -9)), (8, (0, 0, 1))],
            armR=[(5, (0, 19, 55, 48))], armL=[(5, (6, 14, 50, 48))], bl=[(5, (-50, 0))]), near=(0.0, 0.75))
        r, yw = M.leg("R", A.n), IDLE_FEET["R"]["yaw"]
        s.foot["R"].on_b([(0, -5, 3), (3, 0, 0)], y0=r["ball"][1], x0=(r["ball"][0] - IDLE_FEET["R"]["ball"][0], 6.0), yaw=[(0, r["yaw"], -4), (5, yw + 20), (9, yw, 0), (n, yw, 0)])
        l, end = M.leg("L", A.n)["yaw"], IDLE_FEET["L"]["yaw"]
        s.foot["L"].on_a(1.0, [(1.0, -16, -5)], yaw=[(1.0, l - 10, -12)]).arc(7.0, [(4, -0.08, 0.040, -18, 0.0)], yaw=Curve([(1.0, l - 10, -12), (5.0, end + 26), (7.0, end + 4, -3)])).on(
            n, IDLE_FEET["L"]["ball"], [(7.0, -5, 3), (9, 0, 0)], yaw=[(7.0, end + 4, -3), (9.0, end, 0), (n, end, 0)])
        s.cloth_kw = self.SPUN
        s.build()
        return s

    def _mid(self, sg):
        """转到一半的姿势。sg = +1：往左转（背影），右脚在前；−1：往右转（正面），左脚在前。"""
        p = {k: list(v) for k, v in self.MID.items()}
        if sg < 0:
            p["tor"][2] *= -1
            p["look"][0] *= -1
            p["armR"][3], p["armL"][3] = p["armL"][3], p["armR"][3]
        return p

    SPUN = dict(stiff=0.060, drag=0.060)                        # 站着、走着转身时下摆硬一点，不然会被甩成一条横着的尾巴
    SPUN_RUN = dict(stiff=0.090, drag=0.040)                    # 跑着转：人快，后摆扬起来，但一直是张开的裙摆，别翘成一条横着的尾巴
    FLOW_SPUN = dict(stiff=0.120, drag=dict(F=0.050, B=0.0, R=0.020, L=0.020))      # 转过来冲出去那几格：后片一扬就落回身后那条斜线，别横着翘在屁股上
    HALF = 0.164                                                # 转到一半时两只脚各离根多远

    def turn_walk(self, phi):
        """走着转身的前半。踩着的那只脚钉住，人绕着它拧；右脚在前往左转（背影），左脚在前往右转（正面），腿才不会绞在一起。
        返回接到共用的“转到一半”那一格的过渡。"""
        q = phi % 1.0
        W, C, h = self.walk, self.walk.C, self.HALF
        A = "R" if q < 0.5 else "L"                             # 正踩着的脚
        B = "L" if A == "R" else "R"
        u = q % 0.5
        at = W.g.ball(A, u)[0]                                  # 它现在在根前面多远
        front = u <= 0.19                                       # 它还在身前：它就是转身时的前脚；不然让另一只脚先落到前面
        sg = 1 if (A == "R") == front else -1
        if front:
            X0 = at - h
        else:                                                   # 半空那只脚顺势往前落，落得越晚伸得越远
            now = W.leg(B, q)
            now = now["ank"][0] + 0.115
            X0 = max(at + h, float(np.clip(now + 0.10, 0.0, 0.42)) - h)
        slip = 0.0 if front else (X0 - h) - at                  # 后脚要往前挪多少
        n = int(np.clip(round(8 + max(0.0, X0 / PX - 3.0) * 0.45), 8, 12))
        ref = self.turn_idle() if sg > 0 else self._ref_toward() if not (q == 0.66) else None
        W0 = self.SPIN * sg
        yaw = [(0, 0, 0), (n - 4.6, 15 * sg), (n, 90 * sg, W0)]
        kw = dict(yaw=yaw, dist=X0 / PX)
        vel = [(0, W.v / PX), (n * 0.5, 0.75 * X0 / PX / n), (n, 0.0)]
        if ref is None:                                         # 正面那一种的样板：自己写姿势
            s = Seq(self.m, "走转身%.2f" % q, n, W, q, Pin(self.m, self._mid(sg), dict(R=dict(ball=(-h, -0.10), yaw=-self.OPENED), L=dict(ball=(h, -0.10), yaw=-self.PLANTED))), 0.0, vel,
                    keys=self._all(pel=[(n * 0.5, (0.0, 0.0, 0.852))], look=[(3, (34 * sg, 0))], tor=[(3.5, (3, 0, 11 * sg))], bl=[(n * 0.5, (-46, 0))]), **kw)
        else:
            s = Seq(self.m, "走转身%.2f" % q, n, W, q, ref, float(ref.n), vel, inert={"*": n, "look": n * 0.6}, **kw)
        ya, yb = self.PLANTED * sg, self.OPENED * sg            # 转到一半时：前脚、后脚朝哪
        FR, BK = (A, B) if front else (B, A)
        E = np.array([s.X, 0.0])
        yF, yB = 0.10 * SIDE[FR], 0.10 * SIDE[FR]
        toe = lambda sd: TOE * SIDE[sd]
        if front:
            s.foot[A].on_a(n, [(n * 0.4, 0, 0), (n - 2, -9), (n, -10, 0)], yaw=[(n * 0.35, toe(A) + 2 * sg), (n, ya, 8 * sg)],
                           slide=[(0, (0.0, 0.0)), (n, (0.0, yF - W.leg(A, q)["ball"][1]))])
            g = W.leg(B, q)
            f = s.foot[B]
            t0 = 0.0
            if g["on"]:
                t0 = 1.2
                f.on_a(t0, [(t0, min(g["ang"][3], -20) - 6, -8)])
            f.arc(n - 1.2, [(t0 + (n - 1.2 - t0) * 0.55, -0.12, 0.060, -26, yB * 0.4)])
            f.on(n, E + np.array([-h, yB]), [(n - 1.2, -9, 4), (n, -5, 3)], yaw=[(n - 1.2, yb - 5 * sg, 4 * sg), (n, yb, 4 * sg)])
        else:
            tl = 3.6 if u > 0.38 else 4.6 if u > 0.30 else 5.4
            g = W.leg(B, q)
            s.foot[B].arc(tl, [(tl * 0.55, 0.02, 0.050, 4, yF * 0.5)] if u < 0.30 else [])
            s.foot[B].on(n, E + np.array([h, yF]), [(tl, 7, -4), (tl + 1.8, 0, 0), (n - 1.5, -7), (n, -10, 0)], yaw=[(tl, ya - 16 * sg, 2 * sg), (n, ya, 6 * sg)])      # 往前落的这只脚落地前就先撇过来
            s.foot[A].on_a(tl - 1.0, [(tl - 1.0, -30, -5)], yaw=[(tl - 1.0, 14 * sg, 11 * sg)])
            tm = (tl - 1.0 + n - 0.6) / 2                       # 在半空转过去：提起来三四厘米，别贴着地拖
            s.foot[A].arc(n - 0.6, [(tm, (at + X0 - h) / 2 - s.root(tm) - s.pose(tm)["pel"][0], 0.038, -24, (yB + W.leg(A, q)["ball"][1]) / 2)]).on(n, E + np.array([-h, yB]), [(n - 0.6, -8, 4), (n, -5, 3)], yaw=[(n - 0.6, yb - 3 * sg, 4 * sg), (n, yb, 4 * sg)])
        s.cloth_kw = self.SPUN
        s.build()
        s.sg = sg
        return s

    def _ref_toward(self):
        if "tw" not in self._b:
            self._b["tw"] = self.turn_walk(0.66)
        return self._b["tw"]

    def turned_walk(self, sg):
        """转身的后半，接着就走：钉着的脚在身后蹬，另一只迈出去，落地正好接上走路。sg 同上。"""
        A = self.turn_idle() if sg > 0 else self._ref_toward()
        M, W, n = Mirror(A), self.walk, 20
        P, O, pb = ("R", "L", 0.5) if sg > 0 else ("L", "R", 1.0)       # 镜像以后哪只脚踩在前面
        r0 = M.leg(P, A.n)["ball"][0]
        v = W.v / PX
        s = Seq(self.m, "转身接走" + ("左" if sg > 0 else "右"), n, M, float(A.n), W, pb, [(0, 0), (4, 0.62), (9, v), (n, v)],
                yaw=[(0, M.yaw(A.n), -self.SPIN * sg), (4.6, 17 * sg), (8.5, 0, 0), (n, 0, 0)], inert={"*": 13, "look": 8, "tor": 9, "rot": 12},
                accent=[("rot", 1, [(0, 0), (6, 2.5), (17, 0)])], dist=(r0 - W.g.ball(P, 0.5)[0]) / PX)
        heel = [(t, W.leg(P, s.phi_b(t))["ang"][3]) for t in (9.0, 12.0, 15.0)]      # 脚跟什么时候抬，照走路自己的来，不然膝盖要绷直好几格
        s.foot[P].on_b([(0, M.leg(P, A.n)["ang"][3], 3), (3, 0, 0)] + heel, y0=M.leg(P, A.n)["ball"][1], yaw=[(0, M.leg(P, A.n)["yaw"], -4 * sg), (6, 20 * sg), (12, TOE * SIDE[P] + 4 * sg), (16, TOE * SIDE[P], 0), (n, TOE * SIDE[P], 0)])
        yo = M.leg(O, A.n)["yaw"] - 26 * sg
        s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, yo, -13 * sg)]).off(n, [(7, 8, 60, 0), (11.5, 29, 62, -12), (16, 34, 22, -7)], yaw=self._off_yaw(3.0, yo, sg, n, O))
        s.cloth_kw = self.SPUN
        s.build()
        return s

    def turned_run(self, sg):
        """转身的后半，接着就跑（站着 / 走着时按反方向跑）。"""
        A = self.turn_idle() if sg > 0 else self._ref_toward()
        M, L, n = Mirror(A), self.run, 22
        P, O, pb = ("R", "L", 0.5) if sg > 0 else ("L", "R", 1.0)
        g, r = M.leg(P, A.n), M.leg(O, A.n)
        v = L.v / PX
        s = Seq(self.m, "转身接跑" + ("左" if sg > 0 else "右"), n, M, float(A.n), L, pb, [(0, 0), (4, 1.3), (9, 2.3), (13, v), (n, v)],
                {"*": (0, 14), "rot": (0, 13), "tor": (0, 14), "armR": (1, 16), "armL": (0, 13), "bl": (3, 19), "look": (0, 8), "fist": (0, 8)},
                yaw=[(0, M.yaw(A.n), -self.SPIN * sg), (4.6, 17 * sg), (8.5, 0, 0), (n, 0, 0)],
                accent=[("rot", 1, [(0, 0), (6, 9.0), (12, 7.0), (n, 0)]),
                        ("pel", 2, [(0, 0), (4.5, -0.046), (11, -0.024), (n, 0)]), ("bl", 1, [(0, 0), (6, 30.0), (10, 46.0), (19, 0)]), ("armR", 2, [(0, 0), (6, 16.0), (15, 0)])],
                turn_bl=-360.0, dist=(g["ball"][0] - L.g.ball(P, 0.5)[0]) / PX)
        to = s.when(g["ball"][0] - L.g.ball(P, L.g.duty)[0])
        s.foot[P].on_a(to, [(3, 0, 0), (6, 0, 0), (to, -62.0, -9.0)], yaw=[(5, 22 * sg, -5 * sg), (10, TOE * SIDE[P] + 2 * sg), (max(to, 11.0), TOE * SIDE[P], 0)]).off(n, [])
        yo = r["yaw"] - 22 * sg
        s.foot[O].on_a(2.2, [(2.2, -24, -11)], yaw=[(2.2, yo, -13 * sg)]).off(n, [(6.6, 12, 82, 8), (10.6, 44, 101, -2), (14.6, 60, 88, -9), (18.4, 56, 67, -12)], yaw=self._off_yaw(2.2, yo, sg, n, O))
        s.cloth_kw = self.FLOW_SPUN
        s.build()
        return s

    # ---- 跑着转身 ----
    # 用户 12-22：“玩家在跑步状态下转向的时候动作可以更干脆利落点（动作和性能上都是如此）”。
    # 不再先刹几步再拧：按下那一格头和肩就往回转，前面那只脚同时蹬到身前，PIVOT 格侧过身、人正好停住；再蹬一脚，5 格回到全速。
    # 不管跑到哪一步，冲出去的距离都一样（0.2 米上下），手上才有数。
    PIVOT, PIVOT_REF = 5, dict(R=32, L=14)
    PIVOT_V = [(0, 0.0), (1, 2.34), (2, 1.92), (3, 1.26), (4, 0.52), (5, 0.0, -0.50)]       # 第一格的速度从接过来的那一段拿
    # 真人全速跑着掉头（CMU 动作捕捉 143_42，掉头前 4.8 米一秒，掉完 4.6）量出来、这里照着做的：
    #   头领着肩、肩领着胯：胯转到四十几度时头已经九十多度、肩五十度；胯转到一百四十度时头已经朝着新方向了。
    #   蹬死的那只脚在半空就先转好了再落地，落地已经朝外五十度；踩着的时候只再碾几十度，剩下的离了地在半空转完。
    PLANT, TUCK, SPIN_RUN = 0.375, -0.030, 23.0                 # 侧过身那一格：蹬死的脚在根前面多远、另一只脚收在哪、一个 tick 转多少度
    MID_RUN = dict(MID, pel=(0.000, -0.06, 0.765), rot=(0.0, 3.0, -20.0), tor=(-1.0, -5.0, 15.0), look=(44.0, 8.0), neck=(-3.0,),
                   armR=(12.0, 26.0, 84.0, 58.0), armL=(12.0, 26.0, 84.0, 72.0), bl=(-70.0, -33.0))      # 刀一直拖在原来的身后那一侧，转过来以后正好在新的身前往后荡，只荡一下

    CLEAR = dict(R=[(0, 0), (14, 0)], L=[(0, 0), (3.5, 34.0), (7, 26.0), (14, 0)])      # 正面转过来的，刀先绕到镜头这一侧再收，不从腿里穿过去

    def _mid_run(self, N):
        """跑着转到一半：蹬死的腿伸直，人和这条腿连成一条往新方向倒的斜线；另一条腿收在身下、脚离了地，等着迈出去。"""
        sg = 1 if N == "R" else -1
        p = {c: list(v) for c, v in self.MID_RUN.items()}
        if sg < 0:
            p["tor"][1] *= -1
            p["tor"][2] *= -1
            p["rot"][2] *= -1
            p["look"][0] *= -1
            p["bl"][1] *= -1
            p["armR"][3], p["armL"][3] = p["armL"][3], p["armR"][3]
        O = "L" if N == "R" else "R"
        return Pin(self.m, p, {N: dict(ball=(self.PLANT, -0.10), yaw=60.0 * sg, pitch=-3.0), O: dict(ball=(self.TUCK, -0.10), yaw=98.0 * sg, pitch=-34.0, lift=0.060, dx=0.0, dz=0.004)})

    def pivot(self, N, A, pa, name, n=None):
        """跑着转身的前半，从 A 的 pa 接出去。N 脚蹬在前面：右脚蹬往左转（背影），左脚蹬往右转（正面），两条腿才不会绞在一起。"""
        sg, O = (1, "L") if N == "R" else (-1, "R")
        ref = None if name == "跑转身" + N else self.turn_run(N)
        n = n or self.PIVOT
        k = n / self.PIVOT
        v0 = A.speed(pa) / PX
        vel = [(0, v0)] + [(t * k, v * v0 / 2.5) + tuple(q) for t, v, *q in self.PIVOT_V[1:]]
        y0, dy = turning(A, pa)                                 # 上一次还没转正就又往回拧：从侧着的样子接着来
        yaw = [(0, y0, dy * 0.6)] + [(t * k, a * sg + y0 * (1 - t / 5) ** 2) for t, a in ((1.0, 5), (2.5, 32))] + [(n, 90 * sg, self.SPIN_RUN * sg)]
        if ref is None:
            s = Seq(self.m, name, n, A, pa, self._mid_run(N), 0.0, vel, turn_bl=360.0, yaw=yaw, keys=self._all(
                pel=[(2.5, (-0.060, -0.02, 0.785))], rot=[(2.5, (0, -8, -12 * sg))], tor=[(2.5, (-2, -2 * sg, 18 * sg))], look=[(2.0, (46 * sg, 8))], neck=[(2.5, (-3,))],
                armR=[(2.5, (-2, 22, 52, 28))], armL=[(2.5, (14, 24, 88, 46))], bl=[(2.5, (224, -20) if N == "R" else (228, 14))]))
        else:
            b0, b1 = A.pose(pa)["bl"][0], ref.pose(float(ref.n))["bl"][0]
            s = Seq(self.m, name, n, A, pa, ref, float(ref.n), vel, inert={"*": n, "look": n * 0.5}, yaw=yaw, turn_bl=self._down(b1) - self._down(b0) + b0 - b1)
        E = np.array([s.X, 0.0])
        # 蹬死的那只脚：本来就踩在身前的，顺着地往前蹭一小段；在半空的，赶紧往前踏下去，落地再蹭一点点停住
        g, plant = A.leg(N, pa), E + np.array([self.PLANT, -0.10])
        step = plant[0] - g["ball"][0]
        if g["on"] and abs(step) < 0.14:
            s.foot[N].on_a(n, [(n * 0.4, 3), (n * 0.7, 0, 0), (n, -3, -2)], yaw=[(n * 0.36, 34 * sg, 16 * sg), (n * 0.7, 53 * sg, 4 * sg), (n, 60 * sg, 6 * sg)],
                           slide=[(0, (0.0, 0.0), (0.030, 0)), (n * 0.86, tuple(plant - g["ball"]), (0, 0)), (n, tuple(plant - g["ball"]), (0, 0))])
        else:
            far = 2.7 * k if g["on"] else float(np.clip((plant[0] - g["ank"][0] - 0.12) / 0.19, 1.6, 3.6)) * k
            if g["on"]:                                         # 已经踩到身下了，够不着刹车的地方：点一下地，往前再踏一步
                s.foot[N].on_a(0.5, [(0.5, g["ang"][3] - 3, 3)], yaw=[(0.5, g["yaw"] + 3 * sg)])
            s.foot[N].arc(far, [(1.6 * k, s.root(1.6 * k) * 0 + 0.30, 0.035, 9, -0.09)] if g["on"] else []).on(n, plant, [(far, 9, -7), (far + 1.2 * k, 0, 0), (n, -3, -2)], yaw=[(far, 50 * sg, 2 * sg), (n, 60 * sg, 6 * sg)],
                                      slide=[(far, (-0.05, 0), (0.030, 0)), (n * 0.96, (0, 0), (0, 0)), (n, (0, 0), (0, 0))])
        # 另一只脚：踩着就点地离开，收到身下
        r, t0 = A.leg(O, pa), 0.0
        if r["on"]:
            t0 = float(np.clip(1.0 + (r["ball"][0] + 0.15) / 0.12, 0.7, n - 1.6 * k))
            s.foot[O].on_a(t0, [(t0, min(r["ang"][3], -12) - 14, -9)], yaw=[(t0, r["yaw"] + 22 * sg * t0 / n)])
        s.foot[O].arc(n, [])
        s.cloth_kw = self.SPUN_RUN
        s.build()
        s.sg = sg
        return s

    def turn_run(self, N):
        """样板：从跑到半空、N 脚正要落地那一格转。别的步点（pivot）都接到它最后那一格。"""
        k = "tr" + N
        if k not in self._b:
            self._b[k] = self.pivot(N, self.run, self.PIVOT_REF[N] / self.run.n, "跑转身" + N)
        return self._b[k]

    def pivot_run(self, j):
        """跑到第 j 格按了反方向。"""
        q = j / self.run.n % 1.0
        N = "R" if (q - 0.55) % 1.0 < 0.5 else "L"
        s = self.turn_run(N) if j == self.PIVOT_REF[N] else self.pivot(N, self.run, q, "跑拧%d" % j)
        s.N = N
        return s

    def pivot_brake(self, N, at):
        """松了方向键、刹到一半才按反方向（落地后第 at 个 tick）：前面那只脚本来就蹬着，直接拧。"""
        A = self.brake(N)
        return self.pivot(N, A, float(A.land + at), "刹%s转%d" % (N, at))

    def turned_run2(self, N):
        """跑着转身的后半：身后蹬死的脚把人一把推出去、腿蹬直，身下那只脚提膝往新方向迈、马上落到身子底下接着蹬（别在半空飘着），接上跑。"""
        A, L, n, tl = self.turn_run(N), self.run, 12, 10.0      # tl = 第几个 tick 落地
        M, sg = Mirror(A), A.sg
        P, O = ("L", "R") if N == "R" else ("R", "L")           # 镜像以后：P 蹬的脚，O 迈出去的脚
        pb = (0.0 if O == "R" else 0.5) + (n - tl) / L.n
        r = M.leg(P, A.n)
        s = Seq(self.m, "跑转身接跑" + N, n, M, float(A.n), L, pb, [(0, 0, 0.50), (2, 1.18), (4, 2.10), (6, 2.46), (8, L.v / PX), (n, L.v / PX)],
                yaw=[(0, M.yaw(A.n), -self.SPIN_RUN * sg), (2.6, 28 * sg), (5.5, 0, 0), (n, 0, 0)],
                inert={"*": 11, "rot": 10, "tor": 9, "look": 6, "bl": 11, "pel": 9, "armR": 10, "armL": 9},
                accent=[("rot", 1, [(0, 0), (3.0, 16.0), (6.5, 11.0), (n, 0)]), ("pel", 0, [(0, 0), (3.5, 0.020), (9, 0.0)]), ("pel", 2, [(0, 0), (2.4, -0.040), (4.2, -0.052), (9.4, 0.0)]),
                        ("bl", 1, [(0, 0), (4, 10.0), (7, 10.0), (11, 0)])])
        to = s.when(r["ball"][0] + (0.51 if N == "R" else 0.53))
        # 蹬出去的时候脚还横着一半，离了地再在半空转正；全在地上碾完，看着像站在转盘上
        s.foot[P].on_a(to, [(2.0, -12, -9), (to, -64, -9)], yaw=[(to, 46 * sg, -14 * sg)]).off(n, [(to + 1.5, -42, 14, 24), (to + 4.0, -31, 48, 26)],
                       yaw=Curve([(to, 46 * sg, -14 * sg), (to + 2.5, 16 * sg), (to + 5.0, TOE * SIDE[P], 0), (n, TOE * SIDE[P], 0)]))
        s.foot[O].off(tl, [(3.0, 34, 97, 4), (5.6, 55, 96, -6), (8.0, 52, 66, -12)]).on_b([(tl, 5, -3.5), (tl + 1.5, 0, 0)])
        s.cloth_kw = self.FLOW_SPUN
        s.build()
        return s

    def turned_run_walk(self, N):
        """跑着转身的后半，跑键已经松了：蹬死的脚把人送出去，身下那只脚往前落一小步踩住，正好接上走路。"""
        A, W, n = self.turn_run(N), self.walk, 24
        M, sg, v = Mirror(A), A.sg, W.v / PX
        P, O, pb = ("R", "L", 0.5) if sg > 0 else ("L", "R", 1.0)       # 镜像以后：P 身下那只脚，先落住；O 后面蹬死的，接着迈
        tl = 4.0
        s = Seq(self.m, "跑转身接走" + N, n, M, float(A.n), W, pb, [(0, 0, 0.45), (3, 1.05), (7, 1.22), (14, v), (n, v)],
                yaw=[(0, M.yaw(A.n), -self.SPIN_RUN * sg), (2.8, 28 * sg), (6.0, 0, 0), (n, 0, 0)], inert={"*": 16, "look": 7, "tor": 11, "rot": 13, "bl": 14, "pel": 14}, turn_bl=360.0,
                accent=[("rot", 1, [(0, 0), (5, 3.0), (15, 0)]), ("bl", 1, self.CLEAR[N])])
        s.foot[P].arc(tl, []).on_b([(tl, 7, -5), (tl + 2.5, 0, 0), (tl + 7, 0, 0)], yaw=[(tl, 12 * sg), (8, TOE * SIDE[P], 0), (n, TOE * SIDE[P], 0)])
        to = 4.6
        s.foot[O].on_a(to, [(to, -52, -9)], yaw=[(to, 52 * sg, -12 * sg)]).off(n, [(9, 2, 66, 4), (14.5, 28, 64, -11), (19.8, 34, 22, -7)], yaw=self._off_yaw(to, 52 * sg, sg, n, O))
        s.cloth_kw = self.SPUN
        s.build()
        return s

    def turned_run_stop(self, N):
        """跑着转身的后半，方向键也松了：转过来就站住。身下那只脚落住，蹬死的那只收回来 / 上半步，右脚在前站稳。"""
        A = self.turn_run(N)
        M, sg, F = Mirror(A), A.sg, IDLE_FEET
        P, O, n = ("R", "L", 18) if sg > 0 else ("L", "R", 22)
        vel = [(0, 0, 0.30), (3, 0.62), (8, 0.24), (12, 0), (n, 0)] if sg > 0 else [(0, 0, 0.38), (4, 0.95), (9, 0.90), (14, 0.30), (18, 0), (n, 0)]
        s = Seq(self.m, "跑转身接站" + N, n, M, float(A.n), self.idle, 0.0, vel,
                yaw=[(0, M.yaw(A.n), -self.SPIN_RUN * sg), (2.8, 28 * sg), (6.5, 0, 0), (n, 0, 0)], inert={"*": n - 2, "look": 8, "tor": 13, "bl": 14, "rot": 13}, turn_bl=360.0, accent=[("bl", 1, self.CLEAR[N])])
        E, tl = X[:2] * s.X, 3.6
        s.foot[P].arc(tl, []).on_b([(tl, 5, -4), (tl + 2.5, 0, 0), (tl + 6, 0, 0)], y0=F[P]["ball"][1], yaw=[(tl, 14 * sg), (8, F[P]["yaw"], 0), (n, F[P]["yaw"], 0)])
        if sg > 0:
            s.foot[O].on_a(3.0, [(3.0, -34, -9)], yaw=[(3.0, 66 * sg, -13 * sg)]).arc(11.5, [(7.0, -0.22, 0.050, -26)], yaw=self._off_yaw(3.0, 66 * sg, sg, 11.5, O, F[O]["yaw"])).on(n, E + F[O]["ball"], [(11.5, -8, 4), (14, 0, 0)])
        else:
            s.foot[O].on_a(4.0, [(4.0, -48, -9)], yaw=[(4.0, 56 * sg, -12 * sg)]).arc(15.0, [(8.0, -0.10, 0.085, -26), (11.8, 0.13, 0.060, 4)], yaw=self._off_yaw(4.0, 56 * sg, sg, 15.0, O, F[O]["yaw"])).on(n, E + F[O]["ball"], [(15.0, 8, -4), (17.5, 0, 0)])
        s.cloth_kw = self.SPUN
        s.build()
        return s

    # ---- 走着停下 ----
    def stop_walk(self, phi):
        """走 → 站住，不管走到哪一步。该哪只脚踩着就让它踩着，另一只脚跟上来；最后都回到待战的站法（右脚在前）。"""
        q = phi % 1.0
        W, C = self.walk, self.walk.C
        A = "R" if q < 0.5 else "L"
        B = "L" if A == "R" else "R"
        u = q % 0.5
        F = {k: v["ball"] for k, v in IDLE_FEET.items()}
        at = W.g.ball(A, u)[0]
        now = W.leg(B, q)
        nx = now["ank"][0] + 0.115                              # 另一只脚现在在哪
        v = W.v / PX
        step = lambda f, t0, t1, end, first=None: None
        if A == "R" and u <= 0.17:                              # 右脚就踩在前面：不动，左脚收上来
            X0, plan = at - F["R"][0], "close"
        elif A == "R":                                          # 左脚先短短地落一步，右脚再迈到前面
            xl = float(np.clip(nx + 0.05, 0.10, 0.34))
            X0, plan = xl - F["L"][0], "two"
        elif u <= 0.28:                                         # 左脚踩着：右脚从后面迈到前面站住
            X0, plan = min(at - F["L"][0], 0.36), "pass"
        else:                                                   # 右脚快落地了：落短一点，左脚收上来
            xr = float(np.clip(nx + 0.06, F["R"][0] + 0.076, 0.46))
            X0, plan = xr - F["R"][0], "land"
        d = X0 / PX
        tl = {"close": 0.0, "two": 4.5 + 5.0 * max(0.0, 0.42 - u), "pass": 0.0, "land": 4.0 + 5.5 * max(0.0, 0.46 - u)}[plan]
        tm = tl + {"close": 11.0, "two": 10.5, "pass": 11.0 + 1.5 * max(0.0, d - 8.0) / 4.0, "land": 9.5}[plan]      # 第二只脚落地
        re = plan == "pass" and at - F["L"][0] > X0 + 0.012     # 左脚太靠前：等右脚站稳再撤半步
        n = int(math.ceil(tm + (8.0 if re else 5.0)))
        stop = min(n - 2.0, max(3.0, 2.1 * d / v))              # 多久停下来（匀减速）
        vel = [(0, v), (stop * 0.5, v * 0.52), (stop, 0.0), (n, 0.0)] if stop < n - 0.1 else [(0, v), (n * 0.5, v * 0.5), (n, 0.0)]
        s = Seq(self.m, "走停%.2f" % q, n, W, q, self.idle, 0.0, vel, dist=d, inert={"*": min(n - 1.0, 15.0), "look": 8, "bl": min(n - 1.0, 14.0)},
                accent=[("rot", 1, [(0, 0), (min(5.0, n * 0.35), -2.6), (n - 2, 0.0), (n, 0)]), ("tor", 0, [(0, 0), (5, 2.2), (n - 3, -0.8), (n, 0)]),
                        ("pel", 2, [(0, 0), (tl + 3.0, -0.012), (n - 3, 0.0), (n, 0)]), ("bl", 0, [(0, 0), (5, 5.0), (n - 4, -2.0), (n, 0)])])
        E = np.array([s.X, 0.0])
        slide = lambda sd, t0, t1, x=0.0: [(t0, (-x, W.g.g["foot_y"] * SIDE[sd] - F[sd][1])), (t1, (0.0, 0.0))]
        if plan in ("close", "pass"):
            g = W.leg(A, q)
            dx = at - (s.X + F[A][0])
            if re:                                              # 踩着，等另一只落地后再撤回来
                s.foot[A].on_a(tm - 0.5, [(3, 0, 0), (tm - 0.5, -10, -5)])
                s.foot[A].arc(n - 2.0, [((tm + n - 2.5) / 2, 0.02, 0.030, -10, F[A][1])]).on(n, E + F[A], [(n - 2.0, -5, 3), (n, 0, 0)])
            else:
                s.foot[A].on(n, E + F[A], [(0, g["ang"][3], self._slope(W, A, q)), (max(2.0, 3.5 * (1 - u / 0.2)), 0, 0)], slide=slide(A, 0.0, n - 1.0, -dx))
            t0 = 0.0
            g = now
            if g["on"]:
                t0 = 1.0 + 2.0 * max(0.0, 0.075 - u) / 0.075
                s.foot[B].on_a(t0, [(t0, min(g["ang"][3], -30) - 8, -6)])
            T = tm - t0
            s.foot[B].arc(tm, [(t0 + T * 0.42, -0.16, 0.075, -30), (t0 + T * 0.75, 0.0 if B == "L" else 0.11, 0.045, -8 if B == "L" else 2)])
            s.foot[B].on(n, E + F[B], [(tm, -5 if B == "L" else 7, 3 if B == "L" else -4), (min(n, tm + 3), 0, 0)])
        else:
            g = W.leg(A, q)
            s.foot[B].arc(tl, [(tl * 0.5, (nx - s.pose(tl * 0.5)["pel"][0] + s.X + F[B][0] - s.root(tl * 0.5)) * 0.5, 0.040, 4)] if tl > 4.6 else [])
            s.foot[B].on(n, E + F[B], [(tl, 9, -5), (tl + 2.5, 0, 0)], slide=slide(B, tl, n - 1.0))
            t0 = tl + 0.8
            reach = s.when(at + 0.42) if at + 0.42 < s.X else t0
            t0 = float(np.clip(min(t0, reach), 0.8, tl + 0.8))
            s.foot[A].on_a(t0, [(t0, -40 if at < 0 else -26, -6)])
            T = tm - t0
            s.foot[A].arc(tm, [(t0 + T * 0.40, -0.17, 0.080, -34), (t0 + T * 0.74, 0.0 if A == "L" else 0.10, 0.050, -8 if A == "L" else 2)])
            s.foot[A].on(n, E + F[A], [(tm, -5 if A == "L" else 7, 3 if A == "L" else -4), (min(n, tm + 3), 0, 0)])
        s.plan = plan
        s.build()
        return s

    def _slope(self, L, sd, phi):
        """循环里这只脚的脚底俯仰此刻一个 tick 变多少。"""
        e = 0.25
        f = lambda t: L.leg(sd, L.ahead(phi, t, t * L.speed(phi)))["ang"][3]
        return (f(e) - f(-e)) / (2 * e)

    # ---- 走跑互换 ----
    def walk_run(self, phi):
        """走着走着跑起来：人先往前栽，踩着的脚多蹬一段，另一只脚提膝往前。"""
        W, L = self.walk, self.run
        q = phi % 1.0
        A = "R" if q < 0.5 else "L"
        B = "L" if A == "R" else "R"
        u, h = q % 0.5, 0.0 if A == "R" else 0.5
        at = W.g.ball(A, u)[0]
        late = u > 0.33                                         # 另一只脚已经伸到前面了：让它落地，从它那一步开始跑
        if late:
            pb = 0.5 + 0.09 + h
            tl = 2.2 + (0.5 - u) * 20
            xl = 0.36
            n = int(math.ceil(tl + 5.5))
            vel = [(0, W.v / PX), (tl, 1.75), (n, L.v / PX)]
            v_mean = None
        else:
            pb = 0.20 + 0.20 * u + h
            X0 = at - (L.g.ball(A, pb - h)[0])
            n = int(round(X0 / PX / 1.88))
            vel = [(0, W.v / PX), (n * 0.5, 1.9), (n, L.v / PX)]
        s = Seq(self.m, "走接跑%.2f" % q, n, W, q, L, pb, vel, inert={"*": n, "look": min(n, 8)}, turn_bl=-360.0,
                dist=None if late else X0 / PX,
                accent=[("rot", 1, [(0, 0), (n * 0.45, 4.0), (n, 0)]), ("pel", 2, [(0, 0), (n * 0.4, -0.016), (n, 0)]), ("bl", 1, [(0, 0), (n * 0.35, 26.0), (n * 0.62, 26.0), (n, 0)])])
        return self._wr(s, W, L, q, pb, n, A, B, u, at, late, locals())

    def _wr(self, s, W, L, q, pb, n, A, B, u, at, late, env):
        g = W.leg(B, q)
        if not late:
            s.foot[A].on(n, L.g.ball(A, 0.0) * 0 + np.array([s.X, 0.0]) + L.leg(A, pb)["ball"],
                         [(0, W.leg(A, q)["ang"][3], self._slope(W, A, q))] + ([(3, 0, 0)] if u < 0.12 else []) + [(n, L.leg(A, pb)["ang"][3], self._slope(L, A, pb))],
                         slide=[(0, (0.0, W.leg(A, q)["ball"][1] - L.leg(A, pb)["ball"][1])), (n, (0.0, 0.0))])
            t0 = 0.0
            if g["on"]:
                t0 = 1.5
                s.foot[B].on_a(t0, [(t0, min(g["ang"][3], -30) - 12, -8)])
            a = L.leg(B, pb)["ang"]
            T = n - t0
            ks = [(t0 + T * 0.36, -2 + 18 * min(1, u / 0.2), 78, 10), (t0 + T * 0.70, 34, 96, 4)] if u < 0.18 else [(t0 + T * 0.5, max(30.0, a[0] * 0.8), 88, 2)]
            s.foot[B].off(n, ks)
        else:
            tl, xl = env["tl"], env["xl"]
            end = s.X + L.leg(B, pb)["ball"][0]                 # 另一只脚落地以后一直踩到最后
            s.foot[B].arc(tl, []).on_b([(tl, 6, -5), (min(n - 0.5, tl + 2), 0, 0)], y0=W.leg(B, q)["ball"][1])
            to = min(tl + 1.0, 4.0)
            s.foot[A].on_a(to, [(to, -52, -8)]).off(n, [(to + (n - to) * 0.5, -10, 62, 18)])
        s.build()
        return s

    def run_walk(self, phi):
        """跑慢下来变走：下一只落地的脚往前多伸一点、蹬住，上身直起来，刀从身后荡回身侧。"""
        W, L = self.walk, self.run
        q = phi % 1.0
        A = "R" if q < 0.5 else "L"                             # 刚才那只脚
        B = "L" if A == "R" else "R"                            # 下一只落地的脚
        u, h = q % 0.5, 0.0 if A == "R" else 0.5
        tl = 1.8 + (0.5 - u) * 17.0
        pb = 0.5 + 0.20 + h                                     # 接到走路里 B 踩了一会儿的地方
        n = int(math.ceil(tl + 7))
        xl = 0.36                                               # 落在根前面多远
        d1 = xl - W.g.ball(B, 0.20)[0]                          # 落地以后根还要走多远
        v1 = 2 * d1 / PX / (n - tl) - W.v / PX                  # 落地时的速度
        v1 = float(np.clip(v1, W.v / PX, 2.1))
        s = Seq(self.m, "跑接走%.2f" % q, n, L, q, W, pb, [(0, L.v / PX), (tl, v1), (n, W.v / PX)], inert={"*": n, "look": min(n, 9)}, turn_bl=360.0,
                accent=[("rot", 1, [(0, 0), (tl + 2, -6.0), (n, 0)]), ("pel", 2, [(0, 0), (tl + 2.5, -0.022), (n, 0)]), ("pel", 0, [(0, 0), (tl + 1, -0.03), (n, 0)]),
                        ("bl", 1, [(0, 0), (n * 0.35, 14.0), (n * 0.7, 14.0), (n, 0)])])
        s.foot[B].off(tl, self._swing_keys(L, B, q, tl, 3.0)).on_b([(tl, 14, -8), (tl + 3, 0, 0)])
        g = L.leg(A, q)
        if g["on"]:
            to = float(np.clip(s.when(g["ball"][0] + 0.50), 1.0, tl + 1.0))
            s.foot[A].on_a(to, [(to, -52, -8)]).off(n, [(to + (n - to) * 0.45, -14, 62, 14)] if n - to > 4 else [])
        else:
            s.foot[A].off(n, [(n * 0.5, -10, 70, 14)])
        s.build()
        return s

    # ---- 跑着 / 走着直接影穿 ----
    GLIDE = 7                                                   # 影穿第几格算“已经掠出去”，别的步点都接到这一格

    def dodge_left(self):
        """左脚在前的影穿：右脚正踩着的时候按闪，就用右脚蹬、左脚往前掠。落地以后接“左脚刹住”那一段的后半，或者接着跑。"""
        if "dl" in self._b:
            return self._b["dl"]
        L, T, n, q = self.run, self.brake("L"), 17, 0.13
        pb = float(T.land + 5)
        s = Seq(self.m, "影穿左", n, L, q, T, pb, [(0, L.v / PX), (1, 3.9), (2.4, 6.4), (3.8, 7.0), (5.5, 6.4), (8, 4.9), (11, 3.3), (13.5, 2.1), (n, T.speed(pb) / PX)], keys=dict(
            pel=[(1.6, (-0.03, 0, 0.765)), (3.6, (0.05, 0, 0.700)), (6, (0.03, 0, 0.700)), (8.5, (-0.02, 0, 0.690)), (11, (-0.12, 0, 0.675)), (13.8, (-0.20, 0, 0.690))],
            rot=[(1.6, (-3, 31, 0)), (3.6, (-3, 43, -1)), (6, (-6, 45, -2)), (8.5, (-6, 40, -2)), (11, (-3, 21, 0)), (13.5, (2, -3, 0))],
            tor=[(1.6, (17, 0, -10)), (3.6, (14, 0, -18)), (6, (10, 0, -20)), (8.5, (14, 0, -18)), (11, (23, 0, -8)), (13.8, (20, 0, 4))],
            look=[(6, (0, 15)), (13, (0, 5))], neck=[(6, (0,)), (13, (4,))],
            armR=[(2, (-24, 20, 26, 2)), (6, (2, 20, 14, 0)), (9, (0, 20, 16, 0)), (13, (-14, 22, 26, 6))],
            armL=[(2, (44, 16, 90, 40)), (4, (78, 13, 82, 36)), (6.5, (90, 11, 64, 28)), (9.5, (78, 14, 66, 32)), (13.5, (34, 22, 72, 30))],
            bl=[(3, (206, 16)), (6, (200, 12)), (9, (189, 8)), (12, (196, 9)), (14.5, (212, 12))],
            wl=[(6, (0, 0)), (13, (-6, 0))], fist=[(6, (1, 1)), (13, (1, 0.7))]))
        s.cloth_kw, s.tip = self.DASH, 0.0
        g = L.leg("R", q)
        to = float(s.when(g["ball"][0] + 0.60))
        s.foot["R"].on_a(to, [(1.2, -12), (to, -62, -14)]).off(n, [(to + 2.6, -34, 40, 26), (to + 6.0, -28, 58, 24)])
        end = T.leg("L", pb)["ball"] + np.array([s.X, 0.0])
        s.foot["L"].off(11, [(2.0, 58, 104, -2), (5.0, 74, 82, -4), (8.2, 66, 50, -6)])
        s.foot["L"].on(n, end, [(11, 14, -8), (13.5, 0, 0)], slide=[(11, (-0.13, 0), (0.050, 0)), (15.8, (0, 0), (0, 0))])
        s.land = 11
        s.build()
        self._b["dl"] = s
        return s

    def dodge_left_run(self):
        """左脚落地不刹，接着跑。"""
        d, t0, L, n = self.dodge_left(), 11.0, self.run, 17
        R0 = d.leg("L", t0)["ball"]
        s = Seq(self.m, "影穿左接跑", n, d, t0, L, 1.0, [(0, d.speed(t0) / PX), (5, 2.7), (n, L.v / PX)],
                inert={"*": 14, "rot": 16, "tor": 16, "pel": 14, "bl": 12, "armL": 13},
                accent=[("pel", 2, [(0, 0), (4, -0.02), (13, 0)])], dist=(R0[0] - L.g.ball("L", 0.5)[0]) / PX)
        to = s.when(R0[0] - L.g.ball("L", L.g.duty)[0])
        s.foot["L"].on(to, R0, [(0, 14, -8), (2.5, 0, 0), (5, 0, 0), (to, -62, -9)]).off(n, [])
        s.foot["R"].off(n, self.STEP(n))
        s.cloth_kw = self.FLOW
        s.build()
        return s

    def dodge_in(self, kind, phi):
        """走 / 跑到 phi 这一格按了闪：正踩着的脚蹬到底，另一条腿往前掠，四到六个 tick 接进影穿的“掠出去”那一格。"""
        L, q = getattr(self, kind), phi % 1.0
        if kind == "run":
            lead = "R" if 0.42 <= q < 0.92 else "L"
        else:
            lead = "L" if 0.12 <= q < 0.62 else "R"
        P = "L" if lead == "R" else "R"
        T, te = (self.dodge_s, float(self.GLIDE)) if lead == "R" else (self.dodge_left(), 5.0)
        g, v0, v1 = L.leg(P, q), L.v / PX, T.speed(te) / PX
        if g["on"]:
            need = max(0.10, g["ball"][0] + 0.56) / PX          # 根还要走多远，这只脚才蹬到底
            n = int(np.clip(round(need / (0.42 * v0 + 0.58 * v1) + 0.6), 4, 6))
        else:
            n = 4
        vel = [(0, v0)] + ([(1, v0 + 0.8)] if n > 3 else []) + [(n * 0.62, v0 + (v1 - v0) * 0.86), (n, v1)]
        s = Seq(self.m, ("跑" if kind == "run" else "走") + "接影穿%.2f" % q, n, L, q, T, te, vel, inert={"*": n},
                turn_bl=(360.0 if lead == "R" else 0.0) if kind == "run" else (0.0 if lead == "R" else -360.0),
                accent=[("pel", 2, [(0, 0), (n * 0.45, -0.035), (n, 0)])] if n > 3 else [])
        s.cloth_kw, s.tip = T.cloth_kw, 0.0
        if g["on"]:
            to = float(np.clip(s.when(g["ball"][0] + 0.55), 1.2, n - 1.7 if n > 3 else 1.5))
            s.foot[P].on_a(to, [(to, -58, -12)]).off(n, [])
        else:
            s.foot[P].off(n, [])
        o = L.leg(lead, q)
        if o["on"]:
            s.foot[lead].on_a(1.0, [(1.0, min(o["ang"][3], -8) - 8, -8)]).off(n, [])
        else:
            s.foot[lead].off(n, [])
        s.lead, s.into = lead, te
        s.build()
        return s

    def dodge_from(self, A, t0, name):
        """刚起跑、刚转过来还没跑开的时候按了闪：踩着的那只脚接着蹬到底，正往前收的那条腿掠出去。A = 起步那一段，t0 = 第几个 tick。"""
        if not hasattr(A, "frames"):
            A.build()
        P = max((sd for sd in "RL" if A.leg(sd, t0)["on"]), key=lambda sd: A.leg(sd, t0)["ball"][0])
        lead = "L" if P == "R" else "R"
        T, te = (self.dodge_s, float(self.GLIDE)) if lead == "R" else (self.dodge_left(), 5.0)
        g, v0, v1 = A.leg(P, t0), A.speed(t0) / PX, T.speed(te) / PX
        n = int(np.clip(round(max(0.10, g["ball"][0] + 0.56) / PX / (0.42 * v0 + 0.58 * v1) + 0.8), 4, 6))
        b0, b1 = A.pose(t0)["bl"][0], T.pose(te)["bl"][0]
        s = Seq(self.m, name, n, A, t0, T, te, [(0, v0), (1, v0 + 0.9), (n * 0.62, v0 + (v1 - v0) * 0.82), (n, v1)], inert={"*": n},
                turn_bl=self._down(b1) - self._down(b0) + b0 - b1, accent=[("pel", 2, [(0, 0), (n * 0.45, -0.035), (n, 0)])])
        s.cloth_kw, s.tip = T.cloth_kw, 0.0
        to = float(np.clip(s.when(g["ball"][0] + 0.57), 1.5, n - 1.4))
        s.foot[P].on_a(to, [(to, -58, -12)]).off(n, [])
        o = A.leg(lead, t0)
        if o["on"]:
            s.foot[lead].on_a(1.0, [(1.0, min(o["ang"][3], -8) - 8, -8)]).off(n, [])
        else:
            s.foot[lead].off(n, [])
        s.lead, s.into = lead, te
        s.build()
        return s

    # ---- 半路改主意：从任何一段的中间接着跑 / 接着走 / 站住 ----
    @staticmethod
    def _down(a):
        """刀的角度绕到 [-270, 90)：换来换去都从身下过，不从头顶绕。"""
        return (a + 270.0) % 360.0 - 270.0

    def _mid_of(self, A, t0, b, pb):
        """A 走到第 t0 个 tick：(踩在前面的脚, 另一只, 它的样子, 速度, 刀要补的圈数)。"""
        if not hasattr(A, "frames"):
            A.build()
        P = max((sd for sd in "RL" if A.leg(sd, t0)["on"]), key=lambda sd: A.leg(sd, t0)["ball"][0])
        b0, b1 = A.pose(t0)["bl"][0], b.pose(pb)["bl"][0]
        return P, "L" if P == "R" else "R", A.leg(P, t0), A.speed(t0) / PX, self._down(b1) - self._down(b0) + b0 - b1

    def run_from(self, A, t0, name):
        """刹到一半、闪完刚落地又按了跑：踩在前面的脚钉住，人往前栽过去把它蹬到底，后面那条腿提膝就是第一步。"""
        L, v = self.run, self.run.v / PX
        P, O, g, v0, tb = self._mid_of(A, t0, L, 0.5)
        pb = 0.5 if P == "R" else 1.0
        dist = (g["ball"][0] - L.g.ball(P, 0.5)[0]) / PX
        n = int(np.clip(round((dist + max(v - v0, 0.4) * 4.6) / v), 16, 25))
        o = A.leg(O, t0)
        s = Seq(self.m, name, n, A, t0, L, pb, [(0, v0), (3, max(v0 * 0.9, 1.15)), (8, 2.25), (12, v), (n, v)], turn_bl=tb, dist=dist,
                inert={"*": 15, "rot": 13, "tor": 14, "pel": 15, "look": 8, "bl": 16, "armL": 14},
                accent=[("rot", 1, [(0, 0), (5, 9.0), (12, 6.0), (n, 0)]), ("pel", 2, [(0, 0), (4, -0.018), (11, -0.026), (n, 0)]),
                        ("bl", 1, [(0, 0), (4, 16.0), (9, 30.0), (16, 0)])])
        to = min(s.when(g["ball"][0] - L.g.ball(P, L.g.duty)[0]), n - 5.0)
        s.foot[P].on_a(to, [(2.5, 0, 0), (5, 0, 0), (to, -62, -9)]).off(n, [])
        k = n / 22.0
        keys = [(6.3 * k, 8, 84, 10), (10.2 * k, 42, 101, -1), (14.2 * k, 59, 89, -9), (18.2 * k, 56, 66, -12)]
        if o["on"]:
            s.foot[O].on_a(1.2, [(1.2, min(o["ang"][3], -14) - 10, -9)])
        s.foot[O].off(n, keys, clear=(0.03, 0.08), tip=0.03)
        s.cloth_kw = self.FLOW
        s.build()
        return s

    def walk_from(self, A, t0, name):
        """刹到一半、闪完刚落地改成走：踩在前面的脚钉住，冲劲收成走路的快慢，后面那条腿提上来就是下一步。"""
        W, v = self.walk, self.walk.v / PX
        P, O, g, v0, tb = self._mid_of(A, t0, W, 0.5)
        pb = 0.5 if P == "R" else 1.0
        dist = (g["ball"][0] - W.g.ball(P, 0.5)[0]) / PX
        n = int(np.clip(round((dist - (v0 - v) * 3.0) / v + 0.5), 15, 24))
        o = A.leg(O, t0)
        s = Seq(self.m, name, n, A, t0, W, pb, [(0, v0), (3, v0 + (v - v0) * 0.55), (8, v), (n, v)], turn_bl=tb, dist=dist, inert={"*": min(16, n - 1), "look": 8, "bl": min(16, n - 1)},
                accent=[("rot", 1, [(0, 0), (6, 3.0), (n - 3, 0), (n, 0)])])
        s.foot[P].on_b([(0, g["ang"][3], 0), (3, 0, 0), (min(9, n * 0.5), 0, 0)], y0=g["ball"][1])
        if o["on"]:
            s.foot[O].on_a(1.8, [(1.8, min(o["ang"][3], -20) - 12, -8)])
        s.foot[O].home()
        s.cloth_kw = dict(stiff=0.030, drag=0.045)
        s.build()
        return s

    def turn_from(self, A, t0, name, n=8):
        """刚落地、人还蹲着就往回按：不等站直，腿往上撑的同时就拧过去，到共用的“转到一半”。A = 落地站住的那几段（右脚已经踩住了）。"""
        ref, F = self.turn_idle(), (self.HALF, -0.108)
        g, o, tb = A.leg("R", t0), A.leg("L", t0), self._down(ref.pose(ref.n)["bl"][0]) - self._down(A.pose(t0)["bl"][0]) + A.pose(t0)["bl"][0] - ref.pose(ref.n)["bl"][0]
        X0 = g["ball"][0] - F[0]                                # 右脚钉着不动：转到一半时根在它后面多远，和站着转身一样
        s = Seq(self.m, name, n, A, t0, ref, float(ref.n), [(0, A.speed(t0) / PX), (n, 0.0)], dist=X0 / PX, turn_bl=tb, yaw=[(0, 0, 0), (n - 4.8, 15), (n, 90, self.SPIN)],
                inert={"*": n, "look": n * 0.6})
        s.foot["R"].on_a(n, [(2.5, -9), (n, -10, 0)], yaw=[(2, 2), (n, self.PLANTED, 9)])
        if o["on"]:
            s.foot["L"].on_a(1.2, [(1.2, min(o["ang"][3], -8) - 6, -7)])
        s.foot["L"].arc(n - 1.0, [(n * 0.52, -0.12, 0.045, -22, 0.0)]).on(n, (X0 - F[0], F[1]), [(n - 1.0, -8, 4), (n, -5, 3)], yaw=[(n - 1.0, self.OPENED - 4, 4), (n, self.OPENED, 4)])
        s.cloth_kw = self.SPUN
        s.build()
        return s

    def stop_from(self, A, t0, name):
        """刚起跑就松手：蹬着的脚把人送出去一点，另一只脚往前短短一落、把人接住，后面那只再上来站到前面。"""
        I, F = self.idle, IDLE_FEET
        P, O, g, v0, tb = self._mid_of(A, t0, I, 0.0)
        o = A.leg(O, t0)
        v = v0 * PX
        if O == "L":                                            # 左脚往前落住，右脚跟上来站到它前面
            X0 = float(np.clip(v * 5.4, 0.20, 0.44))
            tl = float(np.clip((F["L"]["ball"][0] + X0 - 0.17 + 0.05) / max(v, 0.02), 4.5, 7.5))
            tm = tl + 7.5
        else:                                                   # 右脚往前落住，左脚收上来
            X0 = float(np.clip(v * 5.4, 0.20, 0.44))
            tl = float(np.clip((X0 - 0.02) / max(v, 0.02), 4.5, 7.5))
            tm = tl + 7.5
        n = int(math.ceil(tm + 5))
        s = Seq(self.m, name, n, A, t0, I, 0.0, [(0, v0), (tl * 0.55, v0 * 0.86), (tl + 1.5, v0 * 0.42), (tm - 0.5, 0.0), (n, 0.0)], turn_bl=tb, dist=X0 / PX,
                inert={"*": min(n - 1.0, 15.0), "look": 8, "rot": 11, "bl": min(n - 1.0, 14.0)},
                accent=[("rot", 1, [(0, 0), (tl + 1, -5.0), (n - 2, 0), (n, 0)]), ("pel", 2, [(0, 0), (tl + 1.5, -0.040), (n - 2, 0), (n, 0)]), ("tor", 0, [(0, 0), (tl + 1, 3.0), (n - 2, 0), (n, 0)])])
        E = X[:2] * s.X
        now = o["ang"]
        s.foot[O].on_a(0.8, [(0.8, min(now[3], -14) - 8, -8)]) if o["on"] else None
        t1 = s.foot[O].t
        s.foot[O].off(tl, [(t1 + (tl - t1) * 0.52, 24, 62, -4)])
        s.foot[O].on(n, E + F[O]["ball"], [(tl, 11, -6), (tl + 2.5, 0, 0)], slide=[(tl, (-0.035, 0), (0.016, 0)), (tl + 3.5, (0, 0), (0, 0))])
        to = float(np.clip(s.when(g["ball"][0] + 0.40), 1.5, tl + 1.0))
        s.foot[P].on_a(to, [(to, -44, -7)])
        T = tm - to
        s.foot[P].arc(tm, [(to + T * 0.42, -0.20, 0.080, -34), (to + T * 0.76, 0.09 if P == "R" else -0.02, 0.045, 0 if P == "R" else -8)])
        s.foot[P].on(n, E + F[P]["ball"], [(tm, 7 if P == "R" else -5, -4 if P == "R" else 3), (min(n, tm + 3), 0, 0)])
        s.cloth_kw = dict(stiff=0.026, drag=0.040)
        s.build()
        return s

    # ---- 影穿落地接着走 ----
    def dodge_walk(self, lead):
        """闪完按着方向走：落地那只脚蹬住，速度从一瞬间的快落回走路，人直起来，后面那条腿迈出去正好是走路的下一步。"""
        d, t0 = (self.dodge_s, 13.0) if lead == "R" else (self.dodge_left(), 11.0)
        W, n = self.walk, 18
        pb, O = (0.5, "L") if lead == "R" else (1.0, "R")
        R0 = d.leg(lead, t0)["ball"]
        s = Seq(self.m, "影穿接走" + lead, n, d, t0, W, pb, [(0, d.speed(t0) / PX), (3.5, 1.45), (8, W.v / PX * 0.95), (n, W.v / PX)],
                inert={"*": 16, "bl": 17, "pel": 14, "rot": 14}, turn_bl=0.0 if lead == "R" else 360.0, dist=(R0[0] - W.leg(lead, pb)["ball"][0]) / PX,
                accent=[("pel", 2, [(0, 0), (3.5, -0.035), (11, 0)]), ("rot", 1, [(0, 0), (4, -8.0), (11, 0), (n, 0)]), ("bl", 1, [(0, 0), (5, 16.0), (11, 14.0), (n, 0)])])
        s.foot[lead].on(n, R0, [(0, 14, -8), (2.5, 0, 0)] + [(t, W.leg(lead, s.phi_b(t))["ang"][3]) for t in (9.0, 12.0, 15.0)] + [(n, W.leg(lead, pb)["ang"][3], self._slope(W, lead, pb))],
                        slide=[(0, (0, 0)), (n, (0.0, W.leg(lead, pb)["ball"][1] - R0[1]))])
        s.foot[O].home()
        s.build()
        return s

    # ---- 往身后闪 ----
    BACK_V = [(0, -0.8), (1, -1.9), (2, -3.6), (3, -5.2, -1.3)]

    def _back_mid(self, front="R"):
        """反身闪拧到侧过去的那一格。front = 蹬地的是哪只脚（纯黑剪影里左右腿分不出来，后半段都当右脚接）。"""
        push, fly = dict(ball=(0.409, -0.108), yaw=60.0, pitch=-26.0), dict(ball=(-0.13, 0.02), lift=0.09, yaw=118.0, pitch=-20.0, dx=-0.085)
        return Pin(self.m, dict(pel=(0.03, -0.03, 0.735), rot=(0.0, 14.0, -20.0), tor=(14.0, -6.0, 8.0), look=(48.0, 10.0), neck=(0.0,),
                                armR=(14.0, 10.0, 62.0, 45.0), armL=(20.0, 10.0, 74.0, 69.0), bl=(-90.0, 46.0), wl=(0.0, 0.0), fist=(1.0, 1.0)),
                   dict(R=push, L=fly) if front == "R" else dict(L=push, R=fly), v=self.BACK_V[-1][1] * PX)

    def dodge_back(self):
        """按着反方向闪的前半：前脚一蹬，人已经往身后走了，身子在三个 tick 里拧到侧过去；刀留在原地指着对手，是人绕着刀转。
        后半段（dodge_back2）画出来左右镜像，拧完正好是影穿“掠出去”那一格。"""
        if "db" in self._b:
            return self._b["db"]
        n, mid = 3, self._back_mid()
        s = Seq(self.m, "反身影穿前", n, self.idle, 0.0, mid, 0.0, self.BACK_V, dist=(IDLE_FEET["R"]["ball"][0] - 0.03 - mid.feet["R"]["ball"][0]) / PX, yaw=[(0, 0, 9), (1.6, 34), (n, 90, 33)], keys=self._all(
            bl=[(1.6, (-54, 24))], look=[(1.2, (40, 5))]))
        s.foot["R"].on_a(n, [(1.5, -8), (n, -26, -14)], yaw=[(1.4, 12), (n, 60, 24)], slide=[(0, (0.0, 0.0), (0.0, 0.0)), (n, (-0.03, 0.017))])      # 前脚站得靠前，蹬的时候被带着蹭 3 厘米
        s.foot["L"].on_a(0.7, [(0.7, -14, -16)]).arc(n, [])
        s.cloth_kw, s.tip = self.DASH, 0.0
        s.build()
        self._b["db"] = s
        return s

    def dodge_back2(self):
        """往身后闪的后半：转过来、前脚（现在在身后）蹬到底，接“掠出去”。"""
        A, D, n = self.dodge_back(), self.dodge_s, 4
        M, te = Mirror(A), float(self.GLIDE)
        s = Seq(self.m, "反身影穿后", n, M, float(A.n), D, te, [(0, M.speed(A.n) / PX, 1.2), (1.5, 6.6), (n, D.speed(te) / PX)],
                yaw=[(0, 90, -33), (2.0, 27), (n, 0, 0)], inert={"*": n}, keys=dict(bl=[(1, (-118, -38)), (2, (-138, -20)), (3, (-147, -2))]))
        g = M.leg("L", A.n)
        to = float(np.clip(s.when(g["ball"][0] + 0.60), 0.8, 2.4))
        s.foot["L"].on_a(to, [(to, -62, -14)], yaw=[(to, 30, -26)]).off(n, [])
        s.foot["R"].arc(n, [])
        s.cloth_kw, s.tip = self.DASH, 0.0
        s.build()
        return s

    def dodge_back_in(self, kind, phi):
        """走 / 跑着往身后闪：在前面的那只脚一撑，人顶着惯性往回蹬，三四个 tick 拧到侧过去，接后半段。"""
        L, q = getattr(self, kind), phi % 1.0
        F = ("R" if 0.42 <= q < 0.92 else "L") if kind == "run" else ("L" if 0.22 <= q < 0.72 else "R")
        B, n = "L" if F == "R" else "R", 4 if kind == "run" else 3
        mid, v0, v1 = self._back_mid(F), L.v / PX, self.BACK_V[-1][1]
        vel = [(0, v0), (1, 0.9), (2, -1.5), (3, -3.8), (n, v1, -1.2)] if kind == "run" else [(0, v0), (1, -0.6), (2, -3.0), (n, v1, -1.4)]
        s = Seq(self.m, ("跑" if kind == "run" else "走") + "反身%.2f" % q, n, L, q, mid, 0.0, vel, yaw=[(0, 0, 6), (n * 0.53, 34), (n, 90, 33)],
                turn_bl=360.0 if kind == "run" else 0.0,
                keys=self._all(bl=[(n * 0.5, (236, 30) if kind == "run" else (-56, 24))], look=[(1.2, (38, 10))], pel=[(n * 0.5, (-0.05, -0.01, 0.76))]))
        E = np.array([s.X + 0.409, -0.108])
        g, f = L.leg(F, q), s.foot[F]
        if g["on"] and abs(g["ball"][0] - E[0]) < 0.30:         # 正踩着：就用它，差的那点让它蹭过去
            d = E - g["ball"]
            f.on_a(n, [(n * 0.5, 0), (n, -26, -14)], yaw=[(n * 0.47, 12), (n, 60, 24)], slide=[(0, (0.0, 0.0)), (n * 0.7, tuple(d))])
        else:
            tl = 1.5 if kind == "run" else 1.2
            f = f.on_a(0.5, [(0.5, min(g["ang"][3], -10))]) if g["on"] else f
            f.arc(tl, []).on(n, E, [(tl, 6, -8), (tl + 0.9, 0, 0), (n, -26, -14)], yaw=[(tl, 10), (n, 60, 24)], slide=[(tl, (-0.10, 0.0), (0.08, 0.0)), (n - 0.6, (0.0, 0.0), (0.0, 0.0))])
        o = s.foot[B]
        if L.leg(B, q)["on"]:
            o.on_a(0.7, [(0.7, min(L.leg(B, q)["ang"][3], -10) - 8, -10)])
        o.arc(n, [])
        s.cloth_kw, s.tip = self.DASH, 0.0
        s.build()
        return s

    def dodge_turned(self, A, sg, name):
        """转身转到一半按了闪：身子已经朝着新方向歪过去了，后面那只脚直接一蹬到底，接“掠出去”。A = 转身的前半。"""
        M, n = Mirror(A), 5
        lead, P = ("R", "L") if sg > 0 else ("L", "R")
        T, te = (self.dodge_s, float(self.GLIDE)) if lead == "R" else (self.dodge_left(), 5.0)
        s = Seq(self.m, name, n, M, float(A.n), T, te, [(0, M.speed(A.n) / PX), (1.0, 1.3), (2.3, 4.4), (3.7, 6.8), (n, T.speed(te) / PX)],
                yaw=[(0, M.yaw(A.n), -self.SPIN * sg * 1.3), (2.6, 24 * sg), (n, 0, 0)], inert={"*": n}, turn_bl=(0.0 if lead == "R" else -360.0) + (360.0 if M.pose(A.n)["bl"][0] > 180 else 0.0),
                accent=[("pel", 2, [(0, 0), (n * 0.45, -0.035), (n, 0)])])
        s.cloth_kw, s.tip = self.DASH, 0.0
        g, r = M.leg(P, A.n), M.leg(lead, A.n)
        to = float(np.clip(s.when(g["ball"][0] + 0.60), 1.5, n - 1.3))
        s.foot[P].on_a(to, [(to, -60, -14)], yaw=[(to, 26 * sg, -18 * sg)]).off(n, [])
        if r["on"]:
            s.foot[lead].on_a(1.0, [(1.0, -14, -10)], yaw=[(1.0, r["yaw"] - 14 * sg, -14 * sg)]).off(n, [])
        else:                                                   # 跑着转的时候这只脚本来就收在身下
            s.foot[lead].off(n, [])
        s.lead, s.into = lead, te
        s.build()
        return s

    def dodge_back_brake(self, N, at):
        """刹到一半往身后闪：前面那只脚本来就在刹，正好一撑往回蹬；人三四个 tick 里拧到侧过去，接后半段（dodge_back2）。"""
        A, B = self.brake(N), "L" if N == "R" else "R"
        t0, n = float(A.land + at), 4 if at < 4 or N == "L" else 3
        mid, v0, v1 = self._back_mid(N), A.speed(float(A.land + at)) / PX, self.BACK_V[-1][1]
        g = A.leg(N, t0)
        dist = float(np.clip((g["ball"][0] - 0.409) / PX, -0.24 / PX, 0.02 / PX))
        s = Seq(self.m, "刹%s反身%d" % (N, at), n, A, t0, mid, 0.0, [(0, v0), (n * 0.3, v0 * 0.35 - 0.3), (n * 0.62, -2.4), (n, v1, -1.3)], dist=dist,
                yaw=[(0, 0, 7), (n * 0.53, 34), (n, 90, 33)], turn_bl=360.0, keys=self._all(look=[(1.2, (38, 10))], pel=[(n * 0.5, (-0.08, -0.01, 0.735))]))
        d = np.array([s.X + 0.409, -0.108]) - g["ball"]
        s.foot[N].on_a(n, [(n * 0.5, 0), (n, -26, -14)], yaw=[(n * 0.47, 12), (n, 60, 24)], slide=[(0, (0.0, 0.0)), (n * 0.7, tuple(d))])
        o = s.foot[B]
        if A.leg(B, t0)["on"]:
            o.on_a(0.7, [(0.7, min(A.leg(B, t0)["ang"][3], -10) - 8, -10)])
        o.arc(n, [])
        s.cloth_kw, s.tip = self.DASH, 0.0
        s.build()
        return s

    # ---- 刹到一半又闪 ----
    def dodge_brake(self, N, at):
        """刹停刹到一半（落地后第 at 个 tick）又按了闪：人正坐在后面那条腿上，后脚尖一蹬，前脚提起来往前掠。"""
        A, P = self.brake(N), "L" if N == "R" else "R"
        T, te = (self.dodge_s, float(self.GLIDE)) if N == "R" else (self.dodge_left(), 5.0)
        t0, n, v1 = float(A.land + at), 5, T.speed(te) / PX
        s = Seq(self.m, "刹%s闪%d" % (N, at), n, A, t0, T, te, [(0, A.speed(t0) / PX), (1.5, 2.6), (3.2, 5.8), (n, v1)], inert={"*": n},
                turn_bl=360.0 if N == "R" else 0.0, accent=[("pel", 2, [(0, 0), (2, -0.035), (n, 0)])])
        s.cloth_kw, s.tip = T.cloth_kw, 0.0
        s.foot[N].on_a(0.9, [(0.9, -18, -16)]).off(n, []) if A.leg(N, t0)["on"] else s.foot[N].off(n, [])
        s.foot[P].on_a(1.6, [(1.6, -58, -12)]).arc(n, []) if A.leg(P, t0)["on"] else s.foot[P].arc(n, [])
        s.lead, s.into = N, te
        s.build()
        return s
