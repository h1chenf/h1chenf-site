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
import math
import os

import numpy as np

from body3 import PALM, SIDE, X, Y, Z, Body, Curve, Rig3, Skirt, between, foot_geom, rx, ry, rz, smooth, soften, unit

PX = 1.75 / 60.0                                                # 像素世界里一个像素多少米
TOE = 3.0                                                       # 脚尖往外撇多少度（全套动作统一，踩住的脚换动作时才不会拧一下）
TAU = 2 * math.pi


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
        """脚掌踩在 pos（x, y），脚底俯仰 pitch（负 = 提脚跟，绕脚尖；正 = 翘脚尖，绕脚跟）时脚踝在哪。"""
        ge = self.geom[sd]
        Rz = F @ rz(yaw)
        piv = ge["toe"] if pitch < 0 else ge["heel"]
        return np.array([pos[0], pos[1], lift]) + Rz @ piv + Rz @ ry(-pitch) @ (ge["ank"] - piv)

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
        self.r = rig or Rig3()
        self.b = Body(self.r)
        self.k = Kin(self.r)

    def trunk(self, p, root, yaw0=0.0):
        r, i = self.r, self.r.i
        F0 = rz(yaw0)
        F = F0 @ rz(p["rot"][0])
        R = F @ ry(p["rot"][1]) @ rx(p["rot"][2])
        pel = np.asarray(root, float) + F0 @ p["pel"]
        b, s, t = p["tor"]
        Rs = R @ rz(t * 0.4) @ ry(b * 0.45) @ rx(s * 0.45)
        hs = pel + R @ (r.rh[i["spine"]] - r.rh[i["hips"]])
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(s * 0.55)
        hc = hs + Rs @ (r.rh[i["chest"]] - r.rh[i["spine"]])
        return F0, F, R, pel, hc, Rc

    def control(self, p, legs, root=(0.0, 0.0, 0.0), yaw0=0.0):
        """legs[sd] = dict(ank, foot, pole)（世界坐标）。yaw0 = 人朝哪（转身用）。"""
        F0, F, R, pel, hc, Rc = self.trunk(p, root, yaw0)
        c = dict(pel=pel, R=R, bend=p["tor"][0], side=p["tor"][1], twist=p["tor"][2],
                 look=(yaw0 + p["look"][0], p["look"][1], 1.0), neck=float(p["neck"][0]), lw=0.0, rw=1.0,
                 fist=(float(p["fist"][0]), float(p["fist"][1])))
        # 右手：先按角度算手腕，刀的方向单独给，拳心 = 手腕再往前一掌
        W, pole, f, P = self.k.arm_pos("R", p["armR"])
        th, out = math.radians(p["bl"][0]), math.radians(p["bl"][1])
        d = F0 @ np.array([math.cos(th) * math.cos(out), -math.sin(out), math.sin(th) * math.cos(out)])
        fw = Rc @ f
        fp = fw - d * (fw @ d)
        ref = F0 @ np.array([0.0, 0.0, -1.0])
        fp = fp + (ref - d * (ref @ d)) * 0.25                  # 刃朝小臂伸出去的那一侧（正常握法），小臂和刀快成一条线时朝下
        c["G"] = G = hc + Rc @ W + unit(fw * 0.8 + unit(fp) * 0.35) * PALM
        # 刀尖快碰到地就往镜头这边撇开：画面里看是刀尖贴着地面扫过去，不会插进地里
        m = max(0.0, (G[2] - 0.035) / self.r.blade_tip)
        q = -d[2] - m
        if q > -0.03:
            z = -m + (0.0 if q > 0.03 else (0.03 - q) ** 2 / 0.12)
            x = d - Z * d[2]
            nx = F0 @ X
            along = float(x @ nx)
            y = math.sqrt(max(0.0, 1.0 - along * along - z * z))
            d = unit(nx * along - (F0 @ Y) * y + Z * z)
            fp = fw - d * (fw @ d)
            fp = fp + (ref - d * (ref @ d)) * 0.25
        c["d"], c["e"], c["pole_R"] = d, unit(fp), pole
        # 左手空着：手指顺着小臂，手腕可以勾一点
        W, pole, f, P = self.k.arm_pos("L", p["armL"])
        H = P @ ry(-p["wl"][0]) @ rx(p["wl"][1])
        c["Lfree"] = (hc + Rc @ W, -(Rc @ H @ Z), -(Rc @ H @ Y))
        c["pole_L"] = pole
        c["Rfree"] = None
        for sd in "RL":
            g = legs[sd]
            c["ank_" + sd], c["foot_" + sd], c["knee_" + sd] = g["ank"], g["foot"], g["pole"]
        return c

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
        d = 0.012
        T, V = [], []
        for j in (3, 2, 1, 0):                                  # 顺着蹬地最后那几下的劲出去
            T.append(self.duty - j * d)
            V.append(self._stance(sd, self.duty - j * d)[0])
        for s, fl, k, pf in g["swing"]:                         # 半空：大腿、膝、脚腕（绷脚为正）
            u = self.duty + (1 - self.duty) * s
            ab = g.get("swing_out", 2.0)
            T.append(u)
            V.append(np.array([fl, ab, k, fl - k - pf]))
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
            A, pole = self.m.k.leg_pos(sd, H, F, *a[:3])
        return dict(ank=A, foot=self.m.k.foot_rot(F, yw, a[3]), pole=pole, on=on, ball=self.ball(sd, s), ang=a, over=over, s=s)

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


def simulate(man, sts, roots, warm=0, init=None, carry=0.0, **kw):
    """按顺序推一遍下摆，返回每一格的节点（相对根）。warm = 先在第一格原地垂多少下；
    init = (上一 tick 的节点, 上一 tick 的根, 这一 tick 的节点)：接着别的动作里布的位置和速度往下推；
    carry = 身边的空气跟着人走几成（影穿一瞬间 12 米/秒，风全算上布会翻到背上去）。"""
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
            return np.array(simulate(self.m, [gait.frame(j / n, gait.C * j / n) for j in k], [X * gait.C * j / n for j in k], warm=30)[-1 - n:])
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


class Stand:
    """站着：一个姿势 + 两只踩死的脚 + 喘气。和 Loop 用法一样，phi = 喘到第几分之几口气。"""
    C = math.inf
    v = 0.0

    def __init__(self, man: Man, pose, feet, ticks=144, breath=None):
        self.m, self.p, self.feet, self.ticks, self.breath = man, pose, feet, ticks, breath or {}
        self.g = dict(ticks=ticks)
        n = self.n = ticks
        nd = cached(("stand", ticks, sorted(pose.items()), str(feet), str(self.breath)),
                    lambda: np.array(simulate(man, [self._raw(j / n) for j in range(n * 2 + 1)], [Z * 0] * (n * 2 + 1), warm=160)[-1 - n:]))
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
        return dict(ank=A, foot=self.m.k.foot_rot(I3, f["yaw"], f["pitch"]), pole=pole, on=True, ball=np.array(f["ball"], float),
                    ang=np.array([fl, ab, k, f["pitch"]]), over=over, s=0.0)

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


class Seq:
    """一段过渡（起步、刹停、影穿……），一共 n 个 tick，第 0 格 = 从 a 的 phi_a 接过来，第 n 格 = 正好是 b 的 phi_b。

    vel      根的速度（像素/tick）随时间：[(tick, 速度), ...]，积分就是走了多远
    dist     一共要走多远（像素）：踩住的脚要正好接上 b，就按这个数把中间的速度匀一匀
    blend    哪组通道在哪几个 tick 里从 a 换到 b：{通道名: (从, 到)}，"*" = 其余的
    inert    另一种接法：一上来就按 b 走，把 a 和 b 的差（连同速度）在几个 tick 里化掉：{通道名: 几个 tick, "*": …}
    accent   加在上面的动作：[(通道名, 第几个数, [(tick, 值), ...])]，两头写 0
    keys     动作大的（影穿、刹车）直接写姿势：{通道名: [(tick, (数, ...)), ...]}，开头结尾自动接 a 和 b 的位置和速度
    脚       foot["R"].on(...).off(...).on(...)：见 Steps"""

    def __init__(self, man: Man, name, n, a, phi_a, b, phi_b, vel, blend=None, accent=(), turn_bl=0.0, yaw=None, dist=None, keys=None, inert=None):
        self.m, self.name, self.n = man, name, int(n)
        self.a, self.pa, self.b, self.pb = a, phi_a, b, phi_b
        self.blend, self.accent = blend or {"*": (0, n)}, [(k, j, Curve(q)) for k, j, q in accent]
        self.turn_bl = turn_bl
        self.yaw = Curve(yaw) if yaw else (lambda t: 0.0)
        v = Curve([(t, x * PX) for t, x in vel])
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
        self.pose_c = {}
        self.keys = {}
        e = 0.25
        for k, ks in (keys or {}).items():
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

    # ---- 根、相位、姿势 ----
    def root(self, t):
        if t <= 0:
            return self.v0 * t
        if t >= self.n:
            return self.X + self.v1 * (t - self.n)
        q = t / self.dt
        k = int(q)
        return float(self.xs[k] + (self.xs[min(k + 1, len(self.xs) - 1)] - self.xs[k]) * (q - k))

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
        self.pose_c[key] = out
        return out

    def _hip(self, sd, t):
        F0, F, R, pel, hc, Rc = self.m.trunk(self.pose(t), (self.root(t), 0, 0), self.yaw(t))
        return self.m.hip(sd, R, pel)

    # ---- 出整段 ----
    def raw(self, t):
        legs = {sd: self.foot[sd].at(t) for sd in "RL"}
        c = self.m.control(self.pose(t), legs, (self.root(t), 0, 0), self.yaw(t))
        c["st"] = {s: dict(on=legs[s]["on"], ball=legs[s]["ball"], pitch=float(legs[s]["ang"][3])) for s in "RL"}
        c["root"], c["phi"], c["over"] = self.root(t), t, {s: legs[s]["over"] for s in "RL"}
        return self.m.solve(c)

    cloth_kw = {}

    def build(self, settle=10):
        for sd in "RL":
            self.foot[sd].finish()
        ts = list(range(self.n + 1))
        sts = [self.raw(float(t)) for t in ts]
        roots = [X * self.root(t) for t in ts]
        back = X * (-self.a.speed(self.pa))                     # 布接着 a 里的位置和速度往下推
        init = (self.a.cloth(self.a.ahead(self.pa, -1.0, back[0])), back, self.a.cloth(self.pa))
        nd = simulate(self.m, sts, roots, init=init, **self.cloth_kw)
        for k, (st, x) in enumerate(zip(sts, roots)):           # 最后几格把布慢慢交给下一个动作，接上去不会一跳
            w = smooth((k - (self.n - settle)) / settle)
            nd[k] = nd[k] * (1 - w) + self.b.cloth(self.phi_b(k)) * w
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
        x = X * self.root(t)
        q["ank"], q["ball"] = q["ank"] - x, q["ball"] - x[:2]
        return q

    def frame(self, t, x=0.0):
        """第 t 格，根挪到 x。"""
        c = dict(self.raw(t)["c"])
        d = X * (x - self.root(t))
        c = dict(c, pel=c["pel"] + d, G=c["G"] + d, ank_R=c["ank_R"] + d, ank_L=c["ank_L"] + d, root=x,
                 Lfree=(c["Lfree"][0] + d,) + tuple(c["Lfree"][1:]), st={s: dict(q, ball=q["ball"] + d[:2]) for s, q in c["st"].items()})
        st = self.m.solve(c)
        orient(self.m, st, self.cloth(t), X * x)
        return st


class Steps:
    """一只脚在一段过渡里的安排，一段接一段：
      on(到第几个 tick, 脚掌踩在哪, [(tick, 脚底俯仰[, 速度])...])   踩住。脚底俯仰：负 = 提脚跟，正 = 翘脚尖
      off(到第几个 tick, [(tick, 大腿, 屈膝, 绷脚)...])               离地。开头结尾的角度和速度自动从前后两段取
    第一段如果接着 a 里踩着的脚：on_a(到, ...)；最后一段如果落在 b 里踩着的脚：on_b()。
    slide = [(tick, (往前, 往里))...]：踩着的时候还在地上蹭（刹车时的一小段滑步）"""

    def __init__(self, seq: Seq, sd):
        self.q, self.sd, self.segs, self.t = seq, sd, [], 0.0

    def on(self, t1, ball, keys, yaw=None, slide=None):
        self.segs.append(dict(on=True, t0=self.t, t1=float(t1), ball=np.asarray(ball, float), pitch=Curve(keys),
                              yaw=self._toe() if yaw is None else yaw, slide=Curve(slide) if slide else None))
        self.t = float(t1)
        return self

    def off(self, t1, keys=(), out=2.0, yaw=None):
        self.segs.append(dict(on=False, t0=self.t, t1=float(t1), keys=list(keys), out=out, yaw=yaw))
        self.t = float(t1)
        return self

    def _toe(self):
        return TOE * SIDE[self.sd]

    def _loop_foot(self, L, phi):
        """循环里这只脚此刻：角度、脚掌在根前面多远、脚底俯仰变得多快（每 tick）。"""
        e = 0.25
        f = lambda t: L.leg(self.sd, L.ahead(phi, t, t * L.speed(phi)))
        return f(0.0), (f(e)["ang"][3] - f(-e)["ang"][3]) / (2 * e)

    def on_a(self, t1, keys):
        """接着 a 里踩着的这只脚，踩到 t1。keys 只写后面的俯仰，开头自动接上。"""
        g, sl = self._loop_foot(self.q.a, self.q.pa)
        assert g["on"], "a 里这只脚此刻不在地上"
        return self.on(t1, g["ball"], [(0.0, g["ang"][3], sl)] + list(keys))

    def on_b(self, keys, y0=None):
        """踩到最后，正好是 b 里踩着的这只脚。keys 写落地那几下的俯仰，结尾自动接上。
        y0 = 开头这只脚偏里 / 偏外多少（站着比走着脚分得开，慢慢收过去；镜头从侧面看不见）。"""
        q = self.q
        g, sl = self._loop_foot(q.b, q.pb)
        assert g["on"], "b 里这只脚此刻不在地上"
        ks = [k for k in keys if k[0] < q.n - 0.01]
        dy = None if y0 is None else [(self.t, (0.0, y0 - g["ball"][1])), (q.n, (0.0, 0.0))]
        return self.on(q.n, g["ball"] + np.array([q.X, 0.0]), ks + [(q.n, g["ang"][3], sl)], slide=dy)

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
        A = k.ankle_on(self.sd, ball, np.eye(3), sg["yaw"], p)
        fl, ab, kn, over = k.leg_angles(self.sd, H, A, F)
        return np.array([fl, ab, kn, p]), over, A, ball

    def finish(self):
        q = self.q
        d = 0.5
        for j, sg in enumerate(self.segs):
            if sg["on"]:
                continue
            T, V = [], []
            for e in (3, 2, 1, 0):
                t = sg["t0"] - e * d
                T.append(t)
                V.append(self._stance(self.segs[j - 1], t)[0] if j else q.a.leg(self.sd, q.phi_a(t))["ang"])
            for k in sg["keys"]:
                out = k[4] if len(k) > 4 else sg["out"]
                T.append(float(k[0]))
                V.append(np.array([k[1], out, k[2], k[1] - k[2] - k[3]]))
            for e in (0, 1, 2, 3):
                t = sg["t1"] + e * d
                T.append(t)
                V.append(self._stance(self.segs[j + 1], t)[0] if j + 1 < len(self.segs) else q.b.leg(self.sd, q.phi_b(t))["ang"])
            sg["f"] = spline(T, V)
        return self

    def at(self, t):
        q, k = self.q, self.q.m.k
        for sg in self.segs:
            if t < sg["t1"] or sg is self.segs[-1]:
                break
        F, H = rz(q.yaw(t)), q._hip(self.sd, t)
        if sg["on"]:
            a, over, A, ball = self._stance(sg, t)
            _, pole = k.leg_pos(self.sd, H, F, *a[:3])
            return dict(ank=A, foot=k.foot_rot(np.eye(3), sg["yaw"], a[3]), pole=pole, on=True, ball=ball, ang=a, over=over)
        a = sg["f"](t)
        A, pole = k.leg_pos(self.sd, H, F, *a[:3])
        yw = sg["yaw"] if sg["yaw"] is not None else self._toe()
        return dict(ank=A, foot=k.foot_rot(F, yw, a[3]), pole=pole, on=False, ball=np.array([A[0], A[1]]), ang=a, over=0.0)


# ================================================================ 走、跑
WALK = dict(
    cycle=60 * PX, ticks=52.94, duty=0.575, land=0.505, foot_y=0.062, toe_out=TOE,
    x=0.0, z=0.864, surge=(0.010, 0.46), sway=(-0.018, 0.30), bob=(0.021, 0.29),
    yaw=(8.5, 0.99), list=(-3.6, 0.13), shoulder=(-7.5, 0.03), lean=3.0, nod=(0.8, 0.10), bend=1.5, curl=(1.2, 0.14), dip=(0.0, 0.0),
    gaze=(0.0, 0.0), gaze_pitch=2.0, neck=0.0, bobble=(1.0, 0.12),
    heel=[(0.0, 20.0, -70.0), (0.16, 0.0, 0.0), (0.50, 0.0, 0.0), (0.74, -13.0), (1.0, -50.0, -170.0)],
    swing=[(0.251, -5.6, 62.6, 2.8), (0.468, 27.0, 65.4, -12.2), (0.669, 35.5, 28.8, -6.8), (0.875, 34.1, 8.5, 0.2)],
    armL=dict(flex=(2.0, 21.0, 0.53), abd=(9.0, 2.0, 0.5), elbow=(24.0, 10.0, 0.58), inward=(14.0, 6.0, 0.55)),
    armR=dict(flex=(4.0, 9.0, 0.54), abd=(9.0, 1.0, 0.5), elbow=(20.0, 4.0, 0.60), inward=(6.0, 2.0, 0.5)),
    blade=(-38.0, 6.0), blade_swing=(4.0, 0.62), blade_out=(1.5, 0.6), wristL=(4.0, 9.0, 0.70, 0.0), fistL=0.45,
)

RUN = dict(
    cycle=105 * PX, ticks=42.0, duty=0.292, land=0.319, foot_y=0.035, toe_out=TOE,
    x=-0.05, z=0.8443, surge=(0.006, 0.30), sway=(-0.008, 0.14), bob=(0.027, 0.407),
    yaw=(-9.0, 0.34), list=(-4.5, 0.12), shoulder=(11.0, 0.37), lean=15.0, nod=(2.0, 0.08), bend=12.0, curl=(2.0, 0.12), dip=(0.0, 0.0),
    gaze=(0.0, 0.0), gaze_pitch=-2.0, neck=0.0, bobble=(1.5, 0.10),
    heel=[(0.0, 2.0, -10.0), (0.15, 0.0, 0.0), (0.40, 0.0, 0.0), (0.66, -16.0), (1.0, -58.5, -170.0)],
    swing=[(0.197, -16.7, 50.2, 20.6), (0.314, 10.5, 90.1, 16.0), (0.41, 32.3, 104.9, 9.9), (0.57, 52.8, 89.9, 3.2),
           (0.709, 51.3, 57.1, -0.9), (0.809, 44.1, 31.6, 8.2)],
    armL=dict(flex=(-6.0, 42.0, 0.33), abd=(10.0, 2.0, 0.3), elbow=(84.0, 14.0, 0.42), inward=(20.0, 14.0, 0.36)),
    armR=dict(flex=(-34.0, 10.0, 0.36), abd=(16.0, 2.0, 0.3), elbow=(34.0, 8.0, 0.42), inward=(-4.0, 2.0, 0.4)),
    blade=(194.0, 8.0), blade_swing=(5.0, 0.55), blade_out=(2.0, 0.5), wristL=(6.0, 6.0, 0.6, 0.0), fistL=0.95,
)

# 站着：就是游戏里现在的待战姿势（招式都从这里起、回到这里），只是会喘气、重心会慢慢挪
IDLE = dict(pel=(0.007, 0.0, 0.886), rot=(0.0, 2.0, 0.0), tor=(0.0, 0.0, 0.0), look=(0.0, 0.0), neck=(0.0,),
            armR=(-7.0, 23.0, 51.0, 44.0), armL=(2.0, 15.0, 45.0, 44.0), bl=(-46.0, 0.0), wl=(0.0, 0.0), fist=(1.0, 1.0))
IDLE_FEET = dict(R=dict(ball=(0.164, -0.108), yaw=-TOE, pitch=0.0), L=dict(ball=(-0.030, 0.097), yaw=TOE, pitch=0.0))
IDLE_BREATH = dict(pel=[(2, 0.004, 0.36, 1), (0, 0.004, 0.70, 1), (1, 0.006, 0.55, 1)], tor=[(0, -1.6, 0.40, 1), (1, 0.6, 0.60, 1)],
                   rot=[(1, -0.4, 0.45, 1)], neck=[(0, 1.2, 0.48, 1)], armR=[(1, 1.6, 0.42, 1), (0, 0.8, 0.5, 1)], armL=[(1, 2.0, 0.42, 1), (0, 1.0, 0.5, 1)],
                   bl=[(0, 1.3, 0.52, 1)])


class Set:
    """全套基础动作：循环 + 站姿 + 过渡。"""

    def __init__(self, man=None):
        self.m = man or Man()
        self.walk = Loop(Gait(self.m, **WALK))
        self.run = Loop(Gait(self.m, **RUN))
        self.idle = Stand(self.m, IDLE, IDLE_FEET, 160, IDLE_BREATH)
        self._d = None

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
        s = Seq(self.m, "起步走", 21, self.idle, 0.0, self.walk, 0.5, [(0, 0.12), (4, 0.55), (10, v), (21, v)],
                {"*": (0, 14), "armR": (1, 18), "armL": (1, 18), "bl": (2, 20), "look": (0, 8)},
                accent=[("rot", 1, [(0, 0), (6, 3.0), (18, 0)]), ("pel", 2, [(0, 0), (4, -0.012), (12, 0)]), ("tor", 0, [(0, 0), (6, 2.0), (18, 0)])], dist=d)
        s.foot["R"].on_b([(0, 0, 0), (9, 0, 0)], y0=IDLE_FEET["R"]["ball"][1])
        s.foot["L"].on(4, IDLE_FEET["L"]["ball"], [(0, 0, 0), (4, -34, -9)]).off(21, [(8, 8, 60, 0), (12.5, 29, 62, -12), (17, 34, 22, -7)])
        return s

    def start_run(self):
        """站着 → 跑：人先往前栽、沉一下，右脚（前脚）钉住往后蹬到底，左膝提上去；刀被甩在身后，沿着镜头这边的地面扫半圈。"""
        L, n = self.run, 22
        v, a = L.v / PX, IDLE_FEET["R"]["ball"][0]
        s = Seq(self.m, "起步跑", n, self.idle, 0.0, L, 0.5, [(0, 0.5), (3, 1.5), (8, 2.4), (12, v), (n, v)],
                {"*": (0, 14), "rot": (0, 12), "tor": (1, 14), "armR": (0, 15), "armL": (0, 12), "bl": (1, 17), "look": (0, 8), "fist": (0, 8)},
                accent=[("rot", 1, [(0, 0), (5, 14.0), (11, 11.0), (n, 0)]), ("tor", 0, [(0, 0), (3.5, 7.0), (11, 3.0), (n, 0)]),
                        ("pel", 2, [(0, 0), (3.5, -0.070), (10, -0.045), (n, 0)]), ("pel", 0, [(0, 0), (5, 0.03), (15, 0.0)]),
                        ("bl", 1, [(0, 0), (4, 30.0), (8, 46.0), (17, 0)]), ("armR", 2, [(0, 0), (4, 16.0), (13, 0)])], turn_bl=-360.0,
                dist=(a - L.g.ball("R", 0.5)[0]) / PX)
        to = s.when(a - L.g.ball("R", L.g.duty)[0])                # 右脚蹬到和跑起来一样远的地方才离地
        s.foot["R"].on(to, IDLE_FEET["R"]["ball"], [(0, 0, 0), (4, 0, 0), (to, -58.0, -7.5)]).off(n, [(to + 3.5, -17, 45, 20)])
        s.foot["L"].on(1.8, IDLE_FEET["L"]["ball"], [(0, 0, 0), (1.8, -20, -12)]).off(n, [(6, 16, 84, 6), (9.5, 46, 92, 2), (14, 60, 76, 0), (18, 49, 40, 2)])
        return s

    # ---- 影穿 ----
    DODGE_V = [(0, 0.6), (1, 1.2), (2, 2.6), (3, 5.0), (4, 6.6), (5, 7.0), (6, 6.9), (8, 5.8), (10, 4.6), (12, 3.45), (14, 2.4), (16, 1.35), (18, 0.55), (20, 0.0), (30, 0.0)]

    def dodge(self):
        """影穿：沉身收住 → 左脚（后脚）一蹬到底 → 人放平贴着地掠出去，左小臂护在脸前、刀留在身后 → 右脚前面落地刹住，左脚尖拖着地收回来 → 站回来。"""
        n = 30
        s = Seq(self.m, "影穿", n, self.idle, 0.0, self.idle, 0.0, self.DODGE_V, keys=dict(
            pel=[(2.3, (-0.02, 0, 0.715)), (4.5, (0.05, 0, 0.690)), (7, (0.04, 0, 0.700)), (10, (0.0, 0, 0.690)), (13, (-0.07, 0, 0.660)), (16, (-0.10, 0, 0.640)), (20, (-0.05, 0, 0.73)), (25, (0.0, 0, 0.865))],
            rot=[(2.3, (-4, 24, 0)), (4.5, (2, 40, 0)), (7, (7, 46, 2)), (10, (8, 43, 2)), (13, (8, 26, 0)), (15.5, (6, 5, 0)), (19, (3, -1, 0)), (25, (1, 2, 0))],
            tor=[(2.3, (24, 0, -16)), (4.5, (16, 0, -24)), (7, (10, 0, -30)), (10, (14, 0, -28)), (13, (25, 0, -14)), (15.5, (28, 0, 4)), (19, (15, 0, 6)), (25, (2, 0, 0))],
            look=[(2.3, (0, 4)), (8, (0, 6)), (16, (0, 4)), (25, (0, 0))],
            neck=[(2.3, (0,)), (25, (0,))],
            armR=[(2.3, (-10, 24, 40, 20)), (5, (-6, 22, 24, 6)), (8, (2, 20, 14, 0)), (12, (-2, 20, 18, 0)), (16, (-10, 24, 38, 14)), (20, (10, 24, 44, 34)), (25, (-3, 23, 50, 42))],
            armL=[(2.3, (40, 18, 80, 40)), (5, (84, 12, 104, 54)), (8, (96, 10, 112, 58)), (12, (82, 12, 104, 56)), (16, (40, 20, 74, 48)), (21, (4, 18, 50, 44))],
            bl=[(2.3, (-58, 10)), (5, (-104, 20)), (8, (-160, 12)), (11, (-172, 6)), (14, (-166, 8)), (17.5, (-112, 20)), (21, (-52, 10)), (24, (-38, 4))],
            wl=[(5, (0, 0)), (25, (0, 0))], fist=[(5, (1, 1)), (25, (1, 1))]))
        s.cloth_kw = dict(stiff=0.022, drag=0.030, carry=0.55)
        R, L, E = IDLE_FEET["R"], IDLE_FEET["L"], X[:2] * s.X
        s.foot["L"].on(5.6, L["ball"], [(0, 0, 0), (1.5, -8), (3, -26), (5.6, -62, -14)]).off(14, [(8, -38, 42, 25), (11, -30, 56, 28)])
        s.foot["L"].on(n, E + L["ball"], [(14, -72, 0), (19, -40), (23, 0, 0)], slide=[(14, (-0.66, 0)), (17, (-0.40, 0)), (22, (0.0, 0))])
        s.foot["R"].on(1.8, R["ball"], [(0, 0, 0), (1.8, -14, -10)]).off(13, [(4, 70, 106, -8), (7, 74, 80, -4), (10, 66, 50, -6)])
        s.foot["R"].on(n, E + R["ball"], [(13, 14, -8), (15.5, 0, 0)], slide=[(13, (-0.12, 0), (0.045, 0)), (18, (0, 0), (0, 0))])
        return s

    def dodge_run(self):
        """影穿落地不刹，右脚一沾地就接着跑。"""
        d, t0, L, n = self.dodge_s, 13.0, self.run, 19
        R0 = d.leg("R", t0)["ball"]
        s = Seq(self.m, "影穿接跑", n, d, t0, L, 0.5, [(0, d.speed(t0) / PX), (5, 2.7), (n, L.v / PX)],
                inert={"*": 14, "rot": 16, "tor": 16, "pel": 14, "bl": 12, "armL": 13}, turn_bl=-360.0,
                accent=[("pel", 2, [(0, 0), (4, -0.02), (13, 0)])], dist=(R0[0] - L.g.ball("R", 0.5)[0]) / PX)
        to = s.when(R0[0] - L.g.ball("R", L.g.duty)[0])
        s.foot["R"].on(to, R0, [(0, 14, -8), (2.5, 0, 0), (5, 0, 0), (to, -58, -8)]).off(n, [(to + 3.5, -17, 45, 20)])
        s.foot["L"].off(n, [(4, -4, 92, 14), (7.5, 34, 106, 6), (11.5, 57, 82, 0), (15.5, 49, 42, 0)])
        return s

    # ---- 刹停 ----
    def stop_run(self, phi):
        """跑 → 站住：不管跑到哪一步都能刹。下一只要落地的脚伸到身前先蹬住，人往后坐、往下沉，刀被惯性甩到前面，另一只脚跟上来站稳。"""
        L, q = self.run, phi % 1.0
        P, N = ("R", "L") if q < 0.5 else ("L", "R")             # P 刚才那只脚，N 下一只落地的脚（刹车靠它）
        sg = q % 0.5
        tl = 1.6 + (0.5 - sg) / 0.5 * 7.0                       # N 几个 tick 后落地
        n = int(math.ceil(tl + 17))
        vl = 1.75
        v = [(0, L.v / PX), (tl, vl), (tl + 4, vl * 0.62), (tl + 8, vl * 0.24), (tl + 12, 0.0), (n, 0.0)]
        s = Seq(self.m, "跑刹停%.2f" % q, n, L, q, self.idle, 0.0, v, turn_bl=360.0, keys=dict(
            pel=[(tl, (-0.09, 0, 0.800)), (tl + 4, (-0.11, 0, 0.765)), (tl + 9, (-0.03, 0, 0.835)), (tl + 13, (0.012, 0, 0.885))],
            rot=[(tl, (0, 4, 0)), (tl + 3, (2, -7, 0)), (tl + 8, (1, -2, 0)), (tl + 12, (0, 3, 0))],
            tor=[(tl, (15, 0, 0)), (tl + 3, (15, 0, 4)), (tl + 8, (6, 0, 2)), (tl + 12, (-1, 0, 0))],
            look=[(tl, (0, 2)), (tl + 8, (0, 2))], neck=[(tl, (0,)), (tl + 4, (3,)), (tl + 10, (0,))],
            armR=[(tl, (-24, 20, 34, 8)), (tl + 5, (0, 24, 36, 24)), (tl + 9, (8, 25, 42, 34)), (tl + 13, (-5, 23, 50, 43))],
            armL=[(tl + 1, (22, 28, 62, 30)), (tl + 5, (30, 26, 56, 36)), (tl + 11, (6, 17, 46, 42))],
            bl=[(tl, (202, 10)), (tl + 4, (244, 12)), (tl + 7, (292, 10)), (tl + 10, (323, 6)), (tl + 13, (320, 2))],
            wl=[(tl + 4, (-6, 0)), (tl + 11, (0, 0))], fist=[(tl + 4, (1, 0.7)), (tl + 11, (1, 1))]))
        E, F = X[:2] * s.X, IDLE_FEET
        # 刹车的那只脚
        s.foot[N].off(tl, self._reach(L, N, q, tl)).on(n, E + F[N]["ball"], [(tl, 16, -9), (tl + 3, 0, 0)],
                                                       slide=[(tl, (-0.07, 0), (0.028, 0)), (tl + 5, (0, 0), (0, 0))])
        # 另一只跟上来
        tp = tl + (9.5 if N == "L" else 10.5)
        self._follow(s, L, P, q, tl, tp, E + F[P]["ball"], n)
        return s

    def _reach(self, L, sd, phi, tl):
        """离地的这只脚往前伸出去、准备落地：半路的大腿 / 膝。离落地越近，路上写得越少。"""
        a = L.leg(sd, phi)["ang"]
        ks = []
        if tl > 5:
            ks.append((tl * 0.42, max(a[0], 0) * 0.35 + 30, max(60, min(a[2], 96)), 2))
        if tl > 2.6:
            ks.append((tl * 0.74, 42, 42 if tl > 5 else 34, -4))
        return ks

    def _follow(self, s, L, sd, phi, tl, tp, end, n):
        """后面那只脚：踩着就先蹬到够不着，再贴着地收到最后的位置。"""
        g = L.leg(sd, phi)
        ft = s.foot[sd]
        if g["on"]:
            reach = s.when(g["ball"][0] + 0.50)                 # 身子走出去这么远就够不着了
            to = min(max(1.2, reach), tl + 2.0)
            back = (s.root(to) - g["ball"][0]) / 0.50           # 0–1：脚落在身后多远
            p = -12 - 40 * smooth(back)
            ft.on_a(to, [(to, p, -6.0)])
        else:
            to = 0.0
        T = tp - to
        ks = []
        if T > 6:
            ks = [(to + T * 0.36, -8, 66, 16), (to + T * 0.70, 12 if sd == "L" else 24, 54, 2)]
        else:
            ks = [(to + T * 0.55, 8, 60, 8)]
        ft.off(tp, ks).on(n, end, [(tp, -8 if sd == "L" else 6, 2 if sd == "L" else -2), (tp + 3, 0, 0)])
