"""裁缝的动作引擎：双手各拿一片剪刃（也能合成一把大剪），高跟、长发、长裙。

时间线、落脚、斜面这些写法沿用主角那套 body3（m.key 写姿势，Feet 写落脚点），这里换成她的骨架，并加上：
  * 两只手各走各的刀路：thR/nR/gripR 和 thL/nL/gripL；twR/twL 是刃在手里转多少度，180 = 反手握（刃从小指那头出来）。
  * joint=1 时两片在铆钉处合成一把大剪：gripR 当铆钉位置，thR/nR 当朝向，open 是张开多少度，手自己去找指环。
  * 手指会握、会伸、会邀请（hand=grip/open/invite/point 之间混）。
  * 裙摆和头发是真算出来的布（cloth.py）。
坐标：x 朝前，y 朝左（背离镜头），z 朝上，单位米。镜头在 -y 那一侧。"""

from __future__ import annotations
import math
import numpy as np
from boots import BALL, Boots
from cloth import Cloth
from paths import DATA
from skeleton import Skel
from taper_math import X, Z, Curve, between, rot, rx, ry, rz, segdist, slerp_m, smooth, soften, unit, wheel

SIDE = {"R": -1.0, "L": 1.0}
CHEST_REF = np.array([0.130, 0.0, 2.05])  # 手的位置从这里量：两肩中间，胸口坐标系
PALM = np.array([0.030, 0.092, 0.0])  # 拳心在手的坐标系里哪儿（掌心那边、指尖那边）
GRIP_Y = -0.235  # 握在剪刃局部坐标的哪一截（0 是铆钉）
TIP_Y = 1.045
BLADE0 = 0.14  # 从铆钉往前多远开始是刃
GRIP2_Y = -0.385  # 合剪时手握在指环中间
MASS = {
    "hips": (0.142, 0.4),
    "spine": (0.139, 0.5),
    "chest": (0.216, 0.5),
    "neck": (0.02, 0.5),
    "head": (0.066, 0.5),
    "uarm_R": (0.028, 0.44),
    "uarm_L": (0.028, 0.44),
    "farm_R": (0.016, 0.43),
    "farm_L": (0.016, 0.43),
    "hand_R": (0.006, 0.5),
    "hand_L": (0.006, 0.5),
    "thigh_R": (0.10, 0.43),
    "thigh_L": (0.10, 0.43),
    "shin_R": (0.0465, 0.43),
    "shin_L": (0.0465, 0.43),
    "foot_R": (0.0145, 0.5),
    "foot_L": (0.0145, 0.5),
}
# 手指（四指各三节弯多少、并拢张开；拇指：对掌、弯、弯）
HANDS = {
    "grip": dict(
        idx=(62, 78, 40, 0), mid=(70, 84, 45, 0), rng=(76, 86, 48, 0), pky=(80, 88, 50, 4), thb=(48, 18, 34, 26)
    ),
    "fine": dict(
        idx=(28, 46, 24, 0), mid=(56, 74, 40, 0), rng=(72, 84, 46, 0), pky=(78, 88, 50, 4), thb=(40, 14, 26, 18)
    ),
    "open": dict(idx=(8, 14, 8, -3), mid=(14, 18, 10, 0), rng=(20, 22, 12, 2), pky=(24, 24, 14, 6), thb=(10, 4, 8, 6)),
    "invite": dict(idx=(-4, 8, 4, -4), mid=(10, 16, 8, 0), rng=(16, 20, 10, 2), pky=(6, 12, 6, 9), thb=(4, -6, 4, 2)),
    "pinch": dict(
        idx=(46, 42, 20, 0), mid=(40, 46, 22, 0), rng=(24, 30, 14, 3), pky=(12, 20, 10, 8), thb=(46, 20, 16, 10)
    ),
}


class Rig(Skel):
    """她的骨架和网格，加上解腿、解臂要的骨头长度、铰链方向、脚的尺寸和剪刃模型。"""

    def __init__(self, path=DATA / "tailor_rig.npz"):
        super().__init__(path)
        i = self.i
        self.L_ = {}
        d = lambda a, b: np.linalg.norm(self.H[i[a]] - self.H[i[b]])
        for k in "RL":
            self.L_["u" + k] = d("farm_" + k, "uarm_" + k)
            self.L_["f" + k] = d("hand_" + k, "farm_" + k)
            self.L_["t" + k] = d("shin_" + k, "thigh_" + k)
            self.L_["s" + k] = d("foot_" + k, "shin_" + k)
        self.frame0 = {}
        for k in "RL":
            for a, b, c in (("uarm_", "farm_", "hand_"), ("thigh_", "shin_", "foot_")):
                p, q, r = self.H[i[a + k]], self.H[i[b + k]], self.H[i[c + k]]
                # 模型的腿几乎是直的、膝往前；臂往后弯：铰链方向按人体给，不靠那一点点弯
                if a == "thigh_":
                    h = np.cross(q - p, X)
                    h = unit(h) * 1.0
                else:
                    h = unit(np.cross(q - p, r - q))
                self.frame0[a + k] = self.basis(q - p, h)
                self.frame0[b + k] = self.basis(r - q, h)
        self.geom = {}
        for k in "RL":
            a = self.H[i["foot_" + k]]
            ball = np.array([0.220, 0.222 * SIDE[k], 0.0])
            tip = np.array([0.330, 0.235 * SIDE[k], 0.0])
            heel = np.array([0.067, 0.207 * SIDE[k], 0.0])
            self.geom[k] = dict(ank=a - ball, toe=tip - ball, heel=heel - ball, ballz=0.030)
        d0 = np.load(DATA / "shear_low.npz")
        self.SV, self.SF, self.SUV = d0["V"].astype(float), d0["F"], d0["FUV"]
        # 脸朝哪、眉高
        self.brow = np.array([0.24, 0, 2.47])

    @staticmethod
    def basis(a, h):
        a = unit(a)
        h = unit(h - a * (h @ a))
        return np.stack([a, h, np.cross(a, h)], 1)


class Body:
    """给一帧的控制量（胯、躯干、手、脚），解出全身每根骨头的位置和朝向。"""

    def __init__(self, rig):
        self.r = rig

    def solve(self, c):
        """c 是 Move.control() 出的一帧控制量；返回 h（每根骨头的头）、R（朝向）、blade（两片剪刃）和够不着的量。"""
        r, i = self.r, self.r.i
        n = len(r.names)
        head = np.zeros((n, 3))
        Rw = np.tile(np.eye(3), (n, 1, 1))
        k = i["hips"]
        Rw[k], head[k] = c["R"], c["pel"]
        head[i["root"]] = c["pel"] * [1, 1, 0]

        def child(nm, R=None):
            q = i[nm]
            p = r.par[q]
            head[q] = head[p] + Rw[p] @ (r.H[q] - r.H[p])
            Rw[q] = Rw[p] if R is None else R
            return q

        b, sd_, t = c["bend"], c["side"], c["twist"]
        Rs = c["R"] @ rz(t * 0.4) @ ry(b * 0.45) @ rx(sd_ * 0.45)
        child("spine", Rs)
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(sd_ * 0.55)
        child("chest", Rc)
        f = Rc @ X
        cy = math.degrees(math.atan2(f[1], f[0]))
        ly, lp, lw = c.get("look", (0.0, 0.0, 1.0))
        a = (cy - ly + 180) % 360 - 180
        lim = 74.0
        ry_ = -a if abs(a) <= lim else -math.copysign(lim * (180 - abs(a)) / (180 - lim), a)
        cp = math.degrees(math.asin(np.clip(-f[2], -1, 1)))
        rp = float(np.clip(lp - cp * (1.0 if (Rc @ Z)[2] > 0 else 0.2), -46, 36))
        us = Rc.T @ Z
        rr = float(np.clip(math.degrees(math.atan2(us[1], max(0.25, us[2]))), -26, 26))
        ry_, rp, rr = ry_ * lw, rp * lw, rr * lw * 0.8
        tl = c.get("tiltH", 0.0)
        child("neck", Rc @ rz(ry_ * 0.4) @ ry(rp * 0.45 + c.get("neck", 0.0)) @ rx(-rr * 0.5 + tl * 0.4))
        child("head", Rc @ rz(ry_) @ ry(rp + c.get("neck", 0.0)) @ rx(-rr + tl))
        out_arm = {}
        pull = {}
        for sd in "RL":
            q = child("shoulder_" + sd)
            base = head[q].copy()
            h = c["hand"][sd]
            G = np.array(h["G"], float)
            pl = 0.0
            for it in range(3):
                a_ = self._arm(c, sd, base, Rc, G, h)
                if h["w"] > 0.5 and a_["over"] > 1e-4:
                    G = G + a_["pull"] * a_["over"] * (1.08 if it == 0 else 1.0)
                    pl += a_["over"]
                else:
                    break
            pull[sd] = pl
            a_["G"] = G
            out_arm[sd] = a_
            Rw[q] = a_["Rcl"]
            for nm in ("uarm_", "farm_", "hand_"):
                q = i[nm + sd]
                p = r.par[q]
                head[q] = head[p] + Rw[p] @ (r.H[q] - r.H[p])
                Rw[q] = a_[nm]
            self._fingers(sd, a_, h, head, Rw)
        over_leg = {}
        for sd in "RL":
            q = i["thigh_" + sd]
            H = head[i["hips"]] + c["R"] @ (r.H[q] - r.H[i["hips"]])
            A = np.array(c["ank_" + sd], float)
            K, A2, over_leg[sd], Rw[i["thigh_" + sd]], Rw[i["shin_" + sd]] = self.leg(sd, H, A, c["knee_" + sd])
            head[i["thigh_" + sd]], head[i["shin_" + sd]], head[i["foot_" + sd]] = H, K, A2
            Rw[i["foot_" + sd]] = c["foot_" + sd]
            q = i["toe_" + sd]
            p = i["foot_" + sd]
            head[q] = head[p] + Rw[p] @ (r.H[q] - r.H[p])
            Rw[q] = c["toe_" + sd]
        st = dict(h=head, R=Rw, over_leg=over_leg, pull=pull, chest=(head[i["chest"]], Rc), blade={})
        for sd in "RL":
            h = c["hand"][sd]
            a_ = out_arm[sd]
            G = a_["G"] if h["w"] > 0.5 else a_["palm"]
            d, e = unit(h["d"]), h["e"]
            e = unit(e - d * (e @ d))
            if abs(h["tw"]) > 0.01:
                Q = rot((a_["hand_"] @ r.hf[sd])[:, 0], h["tw"])
                d, e = Q @ d, Q @ e  # 刃在手里转（反手握 = 转 180 度）
            M = np.stack([e, d, np.cross(e, d)], 1)  # 局部 +X 刃口, +Y 刀尖, Z 厚
            o = h["O"] if h["jw"] > 0.999 else G - M[:, 1] * h["gy"]  # 合成一把以后，剪子跟着铆钉走，哪只手松开都不散
            st["blade"][sd] = dict(o=o, M=M, G=G, show=h["show"], s=h["sz"])
        st["wrist"] = {sd: head[i["hand_" + sd]].copy() for sd in "RL"}
        st["roll"] = {sd: (out_arm[sd]["twist"], unit(out_arm[sd]["W"] - out_arm[sd]["E"])) for sd in "RL"}
        st["pole"] = {sd: out_arm[sd]["pole"] for sd in "RL"}
        st["fp"] = {sd: out_arm[sd]["fp"] for sd in "RL"}
        return st

    def leg(self, sd, H, A, pole):
        """两节腿的反解：胯 H、脚踝 A、膝盖朝 pole 那边。返回膝盖、够得着的脚踝、差多少够不着、大腿和小腿的朝向。"""
        r = self.r
        L1, L2 = r.L_["t" + sd], r.L_["s" + sd]
        v = A - H
        D = np.linalg.norm(v)
        mx = (L1 + L2) * 0.9985
        D2 = min(max(D, abs(L1 - L2) + 0.05), mx)
        nv = unit(v)
        pole = unit(pole - nv * (pole @ nv))
        a_ = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2)
        K = H + nv * a_ + pole * math.sqrt(max(0.0, L1 * L1 - a_ * a_))
        A2 = H + nv * D2
        hinge = np.cross(nv, pole)  # 不能用大腿的方向叉：蹲到底时膝盖比胯还高，会反过来，整条腿拧半圈
        Rt, Rs = (r.basis(q, hinge) @ r.frame0[nm + sd].T for nm, q in (("thigh_", K - H), ("shin_", A2 - K)))
        return K, A2, max(0.0, D - mx), Rt, Rs

    def _arm(self, c, sd, base, Rc, Gs, h):
        """两节手臂的反解：手要去握刃，肩胛先跟着让一点；够不着的距离写在 over 里。"""
        r, i = self.r, self.r.i
        L1, L2 = r.L_["u" + sd], r.L_["f" + sd]
        sg = SIDE[sd]
        c0 = r.H[i["uarm_" + sd]] - r.H[i["shoulder_" + sd]]
        S = base + Rc @ c0
        bend = unit(np.array([-0.30, 0.62 * sg, -0.72]))
        E = S + unit(Gs - S) * L1 * 0.7 + Rc @ bend * 0.2
        d = unit(h["d"])
        w = h["w"]
        free = h["free"]
        p = 1.0 if sd == "L" else -1.0
        for _ in range(4):
            fore = unit(Gs - E)
            cc = float(np.clip(fore @ d, -1, 1))
            fp = fore - d * cc
            N0 = Rc @ unit(np.array([-0.35, -sg, -0.25]))
            bias = np.cross(d, N0 * p)
            fp = (
                unit(fp + bias * 0.42 * smooth((abs(cc) - 0.45) / 0.4)) if np.linalg.norm(fp) + abs(cc) > 0.05 else fp
            )  # 刃顺着小臂时，掌心朝里（人手自然的样子），免得手翻过去
            f0 = c.get("palm0_" + sd)
            if (
                f0 is not None and np.linalg.norm(fp) > 1e-6
            ):  # 刃和小臂快成一条线时手掌朝哪定不准：接着上一格，一格最多翻 30 度
                q0 = Rc @ f0
                q0 = q0 - d * (q0 @ d)
                if np.linalg.norm(q0) > 0.05:
                    q0, fp = unit(q0), unit(fp - d * (fp @ d))
                    g = math.degrees(math.atan2(np.cross(q0, fp) @ d, q0 @ fp))
                    fp = rot(d, float(np.clip(g, -30, 30))) @ q0
            tl = float(np.clip(math.degrees(math.asin(cc)) * 0.80, -26, 58))
            f = unit(fp * math.cos(math.radians(tl)) + d * math.sin(math.radians(tl)))
            zz = unit(d - f * (d @ f))
            Rh = np.stack([np.cross(f, zz), f, zz], 1)
            gc = np.array([p * PALM[0], PALM[1], 0.0])
            Wg = Gs - Rh @ gc
            Wt, Rht = Wg, Rh
            if w < 0.999 and free is not None:
                Wf, ff, pf = free
                ff = unit(ff)
                pf = unit(pf - ff * (pf @ ff))
                xx = pf * p
                Rf = np.stack([xx, ff, np.cross(xx, ff)], 1)
                Wt = Wg * w + Wf * (1 - w)
                Rht = slerp_m(Rf, Rh, w)
            v = Rc.T @ (Wt - S)
            ratio = np.linalg.norm(v) / (L1 + L2)
            amt = 0.02 + 0.085 * smooth((ratio - 0.62) / 0.42)
            c1 = c0 + unit(v) * amt * np.array([1.0, 0.75, 1.0])
            Rcl = Rc @ between(c0, c1)
            S = base + Rcl @ c0
            v = Wt - S
            D = np.linalg.norm(v)
            mx = (L1 + L2) * 0.992
            over = max(0.0, D - mx)
            D2 = min(max(D, abs(L1 - L2) + 0.10), mx)
            nv = unit(v)
            pole = Rc @ bend
            pole = pole - nv * (pole @ nv)
            alt = Rc @ unit(np.array([0.2, 0.9 * sg, 0.3]))
            alt = alt - nv * (alt @ nv)
            m = np.linalg.norm(pole)
            if m < 0.45:
                pole = pole + alt * (0.45 - m) * 2.0
            pole = unit(pole)
            pv = c.get("pole_" + sd)
            if pv is not None:
                pole = Rc @ pv
                pole = pole - nv * (pole @ nv)
                pole = unit(pole) if np.linalg.norm(pole) > 0.05 else unit(alt)
                p0 = c.get("pole0_" + sd)
                if p0 is not None:  # 胳膊顺着肘的方向时方向定不准：接着上一格的来，一格最多转 26 度
                    q0 = Rc @ p0
                    q0 = q0 - nv * (q0 @ nv)
                    if np.linalg.norm(q0) > 0.05:
                        q0 = unit(q0)
                        g = math.degrees(math.atan2(np.cross(q0, pole) @ nv, q0 @ pole))
                        pole = rot(nv, float(np.clip(g, -26, 26))) @ q0
            tw = h["elb"]
            if tw and pv is None:
                pole = rot(nv, tw * -sg) @ pole
            a = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2)
            hh = math.sqrt(max(0.0, L1 * L1 - a * a))
            E = S + nv * a + pole * hh
            W = S + nv * D2
        hinge = np.cross(E - S, W - E)
        if np.linalg.norm(hinge) < 1e-6:
            hinge = -np.cross(nv, pole)
        U = r.basis(E - S, hinge) @ r.frame0["uarm_" + sd].T
        F = r.basis(W - E, hinge) @ r.frame0["farm_" + sd].T
        H = Rht @ r.hf[sd].T
        ax = unit(W - E)
        rel = F.T @ H
        q = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        al = F.T @ ax
        tw = 2 * math.atan2(q @ al, 1 + np.trace(rel))
        F = rot(ax, math.degrees(tw) * 0.5) @ F
        return dict(
            pole=Rc.T @ pole,
            fp=Rc.T @ fp,
            Rcl=Rcl,
            uarm_=U,
            farm_=F,
            hand_=H,
            over=over,
            pull=unit(S - Wt),
            S=S,
            E=E,
            W=W,
            tl=tl,
            palm=W + Rht @ np.array([p * PALM[0], PALM[1], 0.0]),
            twist=math.degrees(tw),
            bendw=math.degrees(math.acos(np.clip(Rht[:, 1] @ ax, -1, 1))),
        )

    def _fingers(self, sd, a, h, head, Rw):
        """按手势表混出十根手指；握得越顺着小臂，食指伸得越直。"""
        r, i = self.r, self.r.i
        A = r.hf[sd]
        p = 1.0 if sd == "L" else -1.0
        tot = sum(h["shape"].values()) or 1.0
        g = smooth(h["w"])
        k = smooth((a["tl"] - 18) / 34)  # 握得越顺着小臂，食指越往前伸
        mix = {n: w / tot * (1 - g) for n, w in h["shape"].items()}
        for n, w in (("grip", g * (1 - k)), ("fine", g * k)):
            mix[n] = mix.get(n, 0.0) + w
        tot = 1.0
        for f in ("idx", "mid", "rng", "pky", "thb"):
            v = sum(np.array(HANDS[n][f], float) * w for n, w in mix.items()) / tot
            if f == "thb":
                L = [rot(A[:, 1], p * v[0]) @ rot(A[:, 2], -p * v[1]), rot(A[:, 2], -p * v[2]), rot(A[:, 2], -p * v[3])]
            else:
                L = [rot(A[:, 0], v[3] * p) @ rot(A[:, 2], -p * v[0]), rot(A[:, 2], -p * v[1]), rot(A[:, 2], -p * v[2])]
            for k in range(3):
                q = i[f"{f}{k+1}_{sd}"]
                P = r.par[q]
                head[q] = head[P] + Rw[P] @ (r.H[q] - r.H[P])
                Rw[q] = Rw[P] @ L[k]

    def com(self, st):
        """全身重心（腾空时要让它走抛物线）。"""
        r, i = self.r, self.r.i
        tot, acc = 0.0, np.zeros(3)
        for nm, (m, u) in MASS.items():
            k = i[nm]
            acc += (st["h"][k] + st["R"][k] @ ((r.TT[k] - r.H[k]) * u)) * m
            tot += m
        for sd in "RL":
            b = st["blade"][sd]
            if b["show"]:
                acc += (b["o"] + b["M"][:, 1] * 0.2) * 0.02
                tot += 0.02
        return acc / tot


class Move:
    """一招：给胯、躯干、两只手、两只脚各排一条时间线，build() 出每个 tick 的全身。"""

    LAG = dict(torso=0.8, look=-1.0, sw=1.6)
    SIG = dict(pel=1.6, turn=1.3, torso=1.3, grip=0.8, blade=0.55)

    def __init__(self, body, name, n, hits=()):
        self.b, self.r = body, body.r
        self.name, self.n, self.hits = name, int(n), list(hits)
        self.c = {}
        self.feet = {}
        self.flights = []
        self.stops = []
        self.br = []
        self.keys = {}
        self.drag = None
        self.silk = 0.0  # 衣摆有多像丝绸，见 cloth.py
        self.airc = {}
        self.free = {}
        self.wfree = {}
        self.geom = self.r.geom
        self.boots = Boots(self.r)
        self.notes = []
        self.props = None
        self.turn = None  # about() 用：(第 t 格多转多少度, 绕着哪一点)
        D = dict(
            yaw=0.0,
            lean=0.0,
            roll=0.0,
            flip=0.0,
            tilt=0.0,
            spin=0.0,
            pel=(0.17, 0.0, 1.60),
            torso=(0.0, 0.0, 0.0),
            look=(0.0, 0.0, 1.0),
            neck=0.0,
            tiltH=0.0,
            elbR=0.0,
            elbL=0.0,
            legR=(0.0, 0.0, 0.0, 0.0),
            legL=(0.0, 0.0, 0.0, 0.0),
            outR=0.0,
            outL=0.0,
            kneeR=8.0,
            kneeL=8.0,
            gripR=(0.30, -0.25, -0.4),
            gripL=(0.30, 0.25, -0.4),
            thR=0.0,
            thL=0.0,
            nR=wheel(),
            nL=wheel(),
            wR=1.0,
            wL=1.0,
            joint=0.0,
            open=0.0,
            edgeR=0.0,
            edgeL=0.0,
            ptR=0.0,
            ptL=0.0,
            fzR=0.0,
            fzL=0.0,
            twR=0.0,
            twL=0.0,
            swR=0.0,
            swL=0.0,
            size=1.0,
            jyR=GRIP2_Y,
            jyL=GRIP2_Y,
        )
        for k, v in D.items():
            self.c[k] = Curve([(0, v)])
        self.shape = {"R": [(0, {"open": 1.0})], "L": [(0, {"open": 1.0})]}
        self.show = {"R": [(0, 1)], "L": [(0, 1)]}

    def key(self, t, **kw):
        """在第 t tick 写一组姿势；没写的那几项由前后的 key 接过去。同一个 tick 又写一遍 = 改掉前面写的。"""
        for k, v in kw.items():
            q = (t, v[1], v[2]) if isinstance(v, tuple) and len(v) == 3 and v[0] == "v" else (t, v)
            self.keys[k] = [p for p in self.keys.get(k, []) if p[0] != t] + [q]
            self.c[k] = Curve(self.keys[k])
        return self

    def yawf(self, t):
        return float(soften(self.c["yaw"], t, self.SIG["turn"])) + (self.turn[0](t) if self.turn else 0.0)

    def stop(self, t, hold, slope=0.10):
        """砍中顿一下：第 t tick 停 hold 个 tick，停的时候仍以 slope 的速度往前蹭，衣摆照飘。"""
        self.stops.append((float(t), float(hold), float(slope)))
        return self

    def breath(self, t0, t1, bend=1.2, dz=0.006, period=72.0):
        self.br.append((float(t0), float(t1), bend, dz, period))
        return self

    def shorter(self, k):
        """同一招走小步：胯往前走的路缩到 k 倍，每只脚踩下去的地方跟着往回挪，脚照样踩实不打滑。
        主角贴着她、或者前面没地方了，用这个版本，她就不会从人身上穿过去。排完招、build() 之前调。"""
        go = self.c["pel"]
        lose = lambda t: (1 - k) * float(go(t)[0])
        for f in self.feet.values():
            still = ("plant", "slide")
            at = [0.0] * (len(f.segs) + 1)  # 每个落脚点：踩着的那一段的正中间，少走了多少
            for j in range(len(at)):
                t0 = (
                    f.segs[j - 1]["t0"] if j and f.segs[j - 1]["kind"] in still else (f.segs[j - 1]["t1"] if j else 0.0)
                )
                t1 = (
                    f.segs[j]["t1"]
                    if j < len(f.segs) and f.segs[j]["kind"] in still
                    else (f.segs[j - 1]["t1"] if j else 0.0)
                )
                at[j] = lose((t0 + min(t1, self.n)) / 2)
            for j in range(1, len(f.segs)):  # 连着踩住不动的几段算同一个落脚点
                if f.segs[j - 1]["kind"] == "plant":
                    at[j] = at[j - 1]
            for j, sg in enumerate(f.segs):
                x, y, w = sg["a"]
                sg["a"] = (x - at[j], y, w)
                x, y, w = sg["b"]
                sg["b"] = (x - (at[j] if sg["kind"] == "plant" else at[j + 1]), y, w)
                mid = (at[j] + at[j + 1]) / 2
                for q in ("via", "center"):
                    if sg.get(q) is not None:
                        sg[q] = (sg[q][0] - mid, sg[q][1])
        self.keys["pel"] = [(q[0], (q[1][0] * k, *q[1][1:]), *q[2:]) for q in self.keys["pel"]]
        self.c["pel"] = Curve(self.keys["pel"])
        return self

    def about(self, t0, t1):
        """中间转整圈的招，改成只转半圈：从第 t0 格起慢下来，到第 t1 格正好面朝原来的身后，后面的全部跟着掉头。
        绕着那会儿踩实的轴脚转。排完招、build() 之前调（要走小步的，先 shorter）。"""
        half = lambda t: -180.0 * smooth((t - t0) / (t1 - t0))
        axis = next(
            q for f in self.feet.values() for q in f.segs if q["kind"] == "plant" and q.get("yawf") and q["t1"] > t0
        )
        px, py = axis["a"][:2]
        back = lambda q: (2 * px - q[0], 2 * py - q[1], q[2] - 180.0)
        mid = (t0 + t1) / 2
        for f in self.feet.values():
            for j, sg in enumerate(f.segs):
                if sg is axis:
                    continue
                if j and f.segs[j - 1] is axis:  # 轴脚拧到头，从那个朝向接着迈
                    sg["a"] = (px, py, sg["a"][2] + half(sg["t0"]))
                elif sg["t0"] >= mid:
                    sg["a"] = back(sg["a"])
                if sg["t1"] >= mid:
                    sg["b"] = back(sg["b"])
                if sg["kind"] == "orbit":
                    sg["center"], sg["turn"] = (px, py), sg["turn"] - 180.0
        self.turn = (half, np.array([px, py, 0.0]))
        return self

    LOOK3 = 26.0  # 脸往镜头这边让多少度：侧视图里不让就只看得见头发

    def _look(self, v):
        return (float(v[0]) - self.LOOK3 * math.cos(math.radians(float(v[0]))), float(v[1]), float(v[2]))

    def _breath(self, t):
        b, z = 0.0, 0.0
        for t0, t1, bend, dz, per in self.br:
            w = smooth((t - t0) / 10.0) * smooth((t1 - t) / 10.0)
            p = math.sin(2 * math.pi * (t - t0) / per)
            b, z = b + bend * p * w, z - dz * p * w
        return b, z

    def warp(self):
        """把顿帧算进去：成片第 k 格对应招式里的哪个时刻。"""
        out, T, q = [], 0.0, sorted(self.stops)
        while T <= self.n - 1 + 1e-6:
            out.append(T)
            sp = 1.0
            for t, hold, sl in q:
                if t <= T < t + hold * sl - 1e-9:
                    sp = sl
                elif T < t < T + 1.0:
                    sp = t - T
            T += sp
        return np.array(out)

    def real(self, t):
        return int(np.searchsorted(self.W, t - 1e-6))

    def hand_free(self, sd, keys):
        self.free[sd] = tuple(Curve([(k[0], k[j]) for k in keys]) for j in (1, 2, 3))

    def hand_world(self, sd, keys, w):
        self.wfree[sd] = tuple(Curve([(k[0], k[j]) for k in keys]) for j in (1, 2, 3)) + (Curve(w),)

    def fly(self, t0, t1, h, hang=2.0):
        """t0 到 t1 腾空，重心顶点抬 h 米；hang > 2 在顶上多飘一会儿。"""
        self.flights.append((float(t0), float(t1), float(h), float(hang)))

    def _trunk(self, pel, R, bst):
        r, i = self.r, self.r.i
        b, sd, t = bst
        Rs = R @ rz(t * 0.4) @ ry(b * 0.45) @ rx(sd * 0.45)
        hs = pel + R @ (r.H[i["spine"]] - r.H[i["hips"]])
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(sd * 0.55)
        return hs + Rs @ (r.H[i["chest"]] - r.H[i["spine"]]), Rc

    def _R(self, g):
        return rx(g("tilt")) @ ry(g("flip")) @ rz(g("yaw")) @ ry(g("lean")) @ rx(g("roll")) @ rz(g("spin"))

    def hands_at(self, t, sd, x, y, z, ref="pel"):
        """把 t 这一张的握点按“离胯多远（世界坐标）”来摆，换算成胸口坐标系。躯干先写好。"""
        g = lambda k: self.c[k](t)
        pel = np.asarray(g("pel"))
        hc, Rc = self._trunk(pel, self._R(g), g("torso"))
        q = Rc.T @ (pel + np.array([x, y, z], float) - hc) + self.r.H[self.r.i["chest"]] - CHEST_REF
        k = "grip" + sd
        self.keys[k] = [a for a in self.keys.get(k, []) if abs(a[0] - t) > 1e-6]
        self.key(t, **{k: tuple(float(v) for v in q)})
        return self

    def _dir(self, sd, t):
        """这一刻刃尖朝哪、刃口朝哪、在哪个平面里转。"""
        c, S = self.c, self.SIG
        g = lambda k, sg=0.0, lag=0.0: soften(c[k], t - lag, sg)
        n = unit(g("n" + sd, 1.0))
        u = unit(X - n * n[0])
        v = np.cross(n, u)
        th = g("th" + sd, S["blade"])
        a = math.radians(th)
        d = u * math.cos(a) + v * math.sin(a)
        w = float(np.interp(t, np.arange(len(self.edg[sd])), self.edg[sd]))
        e = rot(d, 180 * w + g("edge" + sd, 1.0)) @ np.cross(n, d)
        sw = float(g("sw" + sd, S["turn"], self.LAG["sw"]))
        if sw:  # 刀轮整个跟着身子转过去多少度：打转的时候，刃在她身上看是不动的
            q = rz(sw)
            d, e, n = q @ d, q @ e, q @ n
        if self.turn:
            q = rz(self.turn[0](t))
            d, e, n = q @ d, q @ e, q @ n
        return d, e, n

    def _edges(self):
        """刃口朝哪边：跟着刀走的方向翻；停住的时候保持上一次的朝向（不然会侧过来，只剩一条线）。"""
        self.edg = {}
        for sd in "RL":
            n = self.n + 4
            c = self.c["th" + sd]
            om = np.array([soften(c, t + 0.5, 0.8) - soften(c, t - 0.5, 0.8) for t in range(n)])
            sg = np.sign(om) * (np.abs(om) > 1.2)
            k = np.nonzero(sg)[0]
            last = sg[k[0]] if len(k) else -1.0
            for t in range(n):
                last = sg[t] if sg[t] else last
                sg[t] = last
            ker = np.exp(-0.5 * (np.arange(-6, 7) / 2.2) ** 2)
            ker /= ker.sum()
            self.edg[sd] = 0.5 - 0.5 * np.convolve(np.pad(sg, 6, mode="edge"), ker, mode="valid")

    def _pick(self, L, t):
        a = L[0]
        for k in L:
            if k[0] <= t + 1e-6:
                a = k
        return a[1]

    def _shape(self, sd, t):
        L = sorted(self.shape[sd], key=lambda k: k[0])
        for a, b in zip(L[:-1], L[1:]):
            if a[0] <= t < b[0]:
                w = smooth((t - a[0]) / (b[0] - a[0]))
                o = {}
                for k, v in a[1].items():
                    o[k] = o.get(k, 0) + v * (1 - w)
                for k, v in b[1].items():
                    o[k] = o.get(k, 0) + v * w
                return o
        return L[-1][1] if t >= L[-1][0] else L[0][1]

    def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
        """把所有时间线在第 t tick 取出来，换成 Body.solve() 要的一帧控制量。"""
        c, S, r = self.c, self.SIG, self.r
        g = lambda k, sg=0.0, lag=0.0: soften(c[k], t - lag, sg)
        pel = np.asarray(g("pel", S["pel"])) + dpel
        R = self._R(lambda k: g(k, S["turn"]))
        look = np.array(g("look", 1.0, self.LAG["look"]), float)
        if self.turn:
            q, P = rz(self.turn[0](t)), self.turn[1]
            pel, R = P + q @ (pel - P), q @ R
            look[0] += self.turn[0](t)
        bst = np.array(g("torso", S["torso"], self.LAG["torso"]), float)
        br = self._breath(t)
        bst[0] += br[0]
        pel = pel + Z * br[1]
        hc, Rc = self._trunk(pel, R, bst)
        ch = r.H[r.i["chest"]]
        out = dict(
            pel=pel,
            R=R,
            bend=bst[0],
            side=bst[1],
            twist=bst[2],
            look=self._look(look),
            neck=g("neck", 1.0),
            tiltH=g("tiltH", 1.0),
            hand={},
        )
        jw = smooth(float(g("joint", 0.6)))
        if jw > 0:
            dJ, eJ, nJ = self._dir("R", t)
            O = hc + Rc @ (CHEST_REF + np.asarray(g("gripR", S["grip"])) - ch)
            op = float(g("open", 0.5))
        sz = float(g("size", 1.0))
        for sd in "RL":
            d, e, n = self._dir(sd, t)
            G = hc + Rc @ (CHEST_REF + np.asarray(g("grip" + sd, S["grip"])) - ch)
            gy = GRIP_Y
            if jw > 0:
                a = op / 2 * (1 if sd == "R" else -1)
                dj = rot(nJ, a) @ dJ
                ej = np.cross(nJ, dj) * (-1 if sd == "R" else 1)
                jy = float(g("jy" + sd, 0.8)) * sz
                Gj = O + dj * jy
                gy = GRIP_Y * sz * (1 - jw) + jy * jw
                G = G * (1 - jw) + Gj * jw
                d = unit(d * (1 - jw) + dj * jw)
                e = unit(e * (1 - jw) + ej * jw)
            h = dict(
                G=G,
                d=d,
                e=e,
                w=float(np.clip(g("w" + sd, 0.8), 0, 1)),
                tw=float(g("tw" + sd, 0.7)),
                elb=float(g("elb" + sd, 1.0)),
                shape=self._shape(sd, t),
                free=None,
                gy=gy if jw > 0 else GRIP_Y * sz,
                sz=sz,
                jw=jw,
                O=O if jw > 0 else None,
                show=self._pick(self.show[sd], t),
            )
            if sd in self.free:
                p, f, q = self.free[sd]
                h["free"] = (
                    hc + Rc @ (CHEST_REF + soften(p, t, 1.0) - ch),
                    Rc @ unit(soften(f, t, 1.0)),
                    Rc @ unit(soften(q, t, 1.0)),
                )
            if sd in self.wfree:
                p, f, q, w = self.wfree[sd]
                w = soften(w, t, 1.0)
                if w > 0:
                    a_ = h["free"] or (p(t), unit(f(t)), unit(q(t)))
                    h["free"] = (
                        a_[0] * (1 - w) + p(t) * w,
                        unit(a_[1] * (1 - w) + unit(f(t)) * w),
                        unit(a_[2] * (1 - w) + unit(q(t)) * w),
                    )
            out["hand"][sd] = h
        fwd = R @ X
        fwd = unit(np.array([fwd[0], fwd[1], 0.0])) if math.hypot(fwd[0], fwd[1]) > 0.2 else X
        for sd in "RL":
            f = self.feet[sd].at(t)
            p = f["pitch"]
            sg = f["sg"]
            if sg.get("heel") is not None:
                p = min(p, -sg["heel"])
            if pitch is not None and (pitch.get("done") or f["kind"] in ("plant", "slide")):
                p = pitch[sd] if pitch.get("done") else min(p, pitch[sd])
            Rz = rz(f["yaw"])
            hz = f["lift"] + float(g("fz" + sd, 1.0))
            Rf = Rz @ ry(-p)  # 招式想要的靴子朝向；弯不弯得到，下面交给 boots.py
            pt = float(np.clip(g("pt" + sd, 1.0), 0, 1))
            if pt > 0:  # 立起来：脚踝压到前脚掌正上方
                Rf = slerp_m(Rf, Rz @ ry(BALL), pt)
            H = pel + R @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]])
            pole = unit(Rz @ X * 0.85 + fwd * 0.15 + Z * 0.12)  # 膝盖对着脚尖
            pole = rz(g("knee" + sd, 1.0) * SIDE[sd]) @ pole
            shin = lambda sd, H, A, pole: self.b.leg(sd, H, A, pole)[4]
            bend = pitch["bend"][sd] if pitch and "bend" in pitch else None
            stand = lambda Q: self.boots.stand(sd, Q, f["pos"], f["yaw"], hz)
            if f["kind"] == "air" and not ground_only:
                cv = self.airc.get((sd, sg["t0"]))
                q = soften(cv, t, 0.6) if cv is not None else g("leg" + sd, 1.2)
                kf, pf = float(q[2]), float(q[3])
                Q = R @ rz(g("out" + sd, 1.2) * SIDE[sd]) @ self._thigh(sd, q)
                A = H + Q @ (-Z) * r.L_["t" + sd] + Q @ ry(kf) @ (-Z) * r.L_["s" + sd]
                w_ = min(smooth((t - sg["t0"]) / 4.0), smooth((sg["t1"] - t) / 5.0))
                if sg.get("stay"):
                    w_ = smooth((t - sg["t0"]) / 4.0) if t < (sg["t0"] + sg["t1"]) / 2 else smooth((sg["t1"] - t) / 5.0)
                pole = unit(pole * (1 - w_) + (Q @ ry(kf * 0.5) @ X) * w_)  # 膝盖折到底时，大腿的正面跟胯到脚踝那条线平行，得跟着折一半
                Rf = slerp_m(Rf, Q @ ry(kf) @ ry(pf), w_)

                up = pitch["lift"][sd] if pitch and "lift" in pitch else 0.0

                def hang(Q, A=A + Z * up, w_=w_):  # 腾空：脚踝在哪由腿定，鞋底别扎进地里
                    toe = slerp_m(stand(Q)[1], Q, w_)
                    return A + Z * max(0.0, -self.boots.lowest(sd, A, Q, toe)), toe

                A0 = A

                A, Rf, toe = self.boots.fit(sd, H, pole, Rf, hang, shin, bend)
                out["lift_" + sd] = float(A[2] - A0[2])
            else:
                A, Rf, toe = self.boots.fit(sd, H, pole, Rf, stand, shin, bend)
            out["ank_" + sd], out["foot_" + sd], out["toe_" + sd], out["knee_" + sd] = A, Rf, toe, pole
            out["st_" + sd] = f
        return out

    def _need_pitch(self, t, dpel):
        """脚踩着但腿不够长时，脚跟要提多高。"""
        out = {}
        r = self.r
        for sd in "RL":
            f = self.feet[sd].at(t)
            if f["kind"] not in ("plant", "slide") or self.c["pt" + sd](t) > 0.3:
                out[sd] = 0.0
                continue
            best = -60.0
            for p in range(0, -61, -4):
                c = self.control(t, dpel, {sd: float(p), ("L" if sd == "R" else "R"): 0.0})
                H = c["pel"] + c["R"] @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]])
                A = c["ank_" + sd]
                D = np.linalg.norm(A - H)
                L1, L2 = r.L_["t" + sd], r.L_["s" + sd]
                if D > (L1 + L2) * 0.992:
                    continue
                nv = unit(A - H)
                pole = unit(c["knee_" + sd] - nv * (c["knee_" + sd] @ nv))
                a_ = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
                K = H + nv * a_ + pole * math.sqrt(max(0.0, L1 * L1 - a_ * a_))
                sh = unit(K - A)
                ff = c["foot_" + sd] @ X
                # 高跟的脚本来就绷着：静止时小腿和脚底夹角按鞋跟算
                if math.degrees(math.acos(np.clip(sh @ ff, -1, 1))) < 46.0:
                    continue
                best = float(p)
                break
            out[sd] = best
        return out

    def _heel(self, sd, W, need, down):
        """每个 tick 脚跟提多高：踩着的时候按腿够不够长，迈出去、落下来时从这头揉到那头，不会猛地一抬。"""
        n = len(W)
        out = np.zeros(n)
        for k, t in enumerate(W):
            f = self.feet[sd].at(float(t))
            sg, p = f["sg"], f["pitch"]
            if sg.get("heel") is not None:
                p = min(p, -sg["heel"])
            if down[k]:
                p = min(p, need[k])
            else:
                a, b = k, k
                while a > 0 and not down[a]:
                    a -= 1
                while b < n - 1 and not down[b]:
                    b += 1
                u = (k - a) / max(b - a, 1)
                if down[a]:
                    p = min(p, need[a] * (1 - smooth(u / 0.4)))
                if down[b]:
                    p = min(p, need[b] * smooth((u - 0.55) / 0.45))
            out[k] = p
        ker = np.array([1, 2, 3, 2, 1.0]) / 9
        return np.convolve(np.pad(out, 2, mode="edge"), ker, mode="valid")

    def _clear(self, sd, W, cs):
        """腾空的脚要蹭到地的那几格，得往上收腿。提前几格慢慢收起来，不是快挨着地了才一弹。"""
        up = np.array([c.get("lift_" + sd, 0.0) for c in cs])
        n, r = len(up), 3
        top = np.array([up[max(0, k - r) : k + r + 1].max() for k in range(n)])
        ker = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
        top = np.convolve(np.pad(top, 6, mode="edge"), ker / ker.sum(), mode="valid")
        for k, t in enumerate(W):
            sg = self.feet[sd].at(float(t))["sg"]
            top[k] *= smooth((t - sg["t0"]) / 3.0) * smooth((sg["t1"] - t) / 3.0) if sg["kind"] == "air" else 0.0
        return top

    def _ankle(self, sd, c):
        """这一格脚踝弯多少：前压、往外歪、拧（度）。"""
        r = self.r
        H = c["pel"] + c["R"] @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]])
        Rs = self.b.leg(sd, H, np.array(c["ank_" + sd], float), c["knee_" + sd])[4]
        return self.boots.split(sd, Rs, c["foot_" + sd])

    def _thigh(self, sd, q):
        """腾空的腿：大腿相对胯转了多少（q = 前抬、外张、膝弯、脚背绷）。整条腿往外转开多少另写 outR / outL，离地和落地那两格要写回 0。"""
        return rx(float(q[1]) * SIDE[sd]) @ ry(-float(q[0]))

    def _leg_angles(self, t, sd, prev=None):
        r = self.r
        c = self.control(t, self.dpc(t), ground_only=True)
        R, L1, L2 = c["R"], r.L_["t" + sd], r.L_["s" + sd]
        v = R.T @ (c["ank_" + sd] - c["pel"] - R @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]]))
        D = min(np.linalg.norm(v), (L1 + L2) * 0.998)
        v = unit(v) * D
        k = 180 - math.degrees(math.acos(np.clip((L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2), -1, 1)))
        ab = math.degrees(math.atan2(v[1], -v[2]))
        psi = math.degrees(math.atan2(v[0], math.hypot(v[1], v[2])))
        fl = psi + math.degrees(math.atan2(L2 * math.sin(math.radians(k)), L1 + L2 * math.cos(math.radians(k))))
        Q = R @ rx(ab) @ ry(-fl) @ ry(k)
        f = Q.T @ c["foot_" + sd] @ X
        pf = math.degrees(math.atan2(-f[2], f[0]))
        out = np.array([fl, ab * SIDE[sd], k, pf])
        if prev is not None:
            out = prev + (out - prev + 180) % 360 - 180
        return out

    def _air_curves(self):
        for sd in "RL":
            ks = self.keys.get("leg" + sd, [])
            for sg in self.feet[sd].segs:
                if sg["kind"] != "air":
                    continue
                t0, t1 = sg["t0"], sg["t1"]
                mid = [(k[0], k[1]) for k in ks if t0 + 1.5 < k[0] < t1 - 1.5]
                a0 = self._leg_angles(t0 - 1e-3, sd)
                a0b = self._leg_angles(t0 - 1.0, sd, a0)
                if sg.get("stay"):
                    self.airc[(sd, t0)] = Curve([(t0, tuple(a0), tuple(np.clip(a0 - a0b, -16, 16)))] + mid)
                    continue
                a1 = self._leg_angles(t1, sd)
                a1b = self._leg_angles(t1 + 1.0, sd, a1)
                self.airc[(sd, t0)] = Curve(
                    [(t0, tuple(a0), tuple(np.clip(a0 - a0b, -16, 16)))]
                    + mid
                    + [(t1, tuple(a1), tuple(np.clip(a1b - a1, -16, 16)))]
                )

    def build(self, cloth=True):
        """算出整招：重心抛物线、提跟、手肘方向揉匀、逐 tick 解全身、最后算布。"""
        self._edges()
        W = self.W = self.warp()
        N = len(W)
        dp = {}
        self.dpc = lambda t: np.zeros(3)
        self._air_curves()
        com_at = lambda t, d: self.b.com(self.b.solve(self.control(t, d)))
        for t0, t1, h, hang in self.flights:
            ks = np.arange(math.floor(t0) + 1, math.ceil(t1), 1.0)
            c0, c1 = com_at(t0, np.zeros(3)), com_at(t1, np.zeros(3))
            for k in ks:
                u = (k - t0) / (t1 - t0)
                tgt = c0 + (c1 - c0) * u + Z * h * (1 - abs(2 * u - 1) ** hang)
                d = np.zeros(3)
                for _ in range(2):
                    d = d + tgt - com_at(k, d)
                dp[k] = d
            dp[t0], dp[t1] = np.zeros(3), np.zeros(3)
        if dp:
            ts = np.array(sorted(dp))
            vs = np.array([dp[t] for t in ts])
            self.dpc = lambda t: np.array([np.interp(t, ts, vs[:, j], left=0, right=0) for j in range(3)])
            self._air_curves()
        need = [self._need_pitch(float(t), self.dpc(t)) for t in W]
        pit = {}
        for sd in "RL":
            a = np.array([q[sd] for q in need])
            kinds = [self.feet[sd].at(float(t))["kind"] in ("plant", "slide") for t in W]
            b = a.copy()
            for k in range(N):
                w = [a[j] for j in range(max(0, k - 2), min(N, k + 3)) if kinds[j]]
                b[k] = min(w) if w else 0.0
            ker = np.array([1, 2, 3, 2, 1.0])
            ker /= ker.sum()
            pit[sd] = self._heel(sd, W, np.convolve(np.pad(b, 2, mode="edge"), ker, mode="valid"), kinds)
        self.pitch = pit
        ps = [{"done": True, "R": pit["R"][k], "L": pit["L"][k]} for k in range(N)]
        cs = [self.control(float(t), self.dpc(t), p) for t, p in zip(W, ps)]
        lift = {sd: self._clear(sd, W, cs) for sd in "RL"}
        ps = [dict(p, lift={sd: lift[sd][k] for sd in "RL"}) for k, p in enumerate(ps)]
        cs = [self.control(float(t), self.dpc(t), p) for t, p in zip(W, ps)]
        bend = {sd: self.boots.even(np.array([self._ankle(sd, c) for c in cs])) for sd in "RL"}
        cs = [
            self.control(float(t), self.dpc(t), dict(p, bend={sd: bend[sd][k] for sd in "RL"}))
            for k, (t, p) in enumerate(zip(W, ps))
        ]
        poles = {sd: [] for sd in "RL"}
        for c in cs:
            for sd in "RL":
                r, i = self.r, self.r.i
                hc, Rc = self._trunk(c["pel"], c["R"], (c["bend"], c["side"], c["twist"]))
                base = hc + Rc @ (r.H[i["shoulder_" + sd]] - r.H[i["chest"]])
                poles[sd].append(self.b._arm(c, sd, base, Rc, np.array(c["hand"][sd]["G"]), c["hand"][sd])["pole"])
        ker = np.exp(-0.5 * (np.arange(-5, 6) / 1.7) ** 2)
        ker /= ker.sum()
        for sd in "RL":
            a = np.array(poles[sd])
            a = np.stack([np.convolve(np.pad(a[:, j], 5, mode="edge"), ker, mode="valid") for j in range(3)], 1)
            for c, v in zip(cs, a):
                c["pole_" + sd] = unit(v)
        cl = Cloth(self.r, self.silk) if cloth else None
        out = []
        for k, t in enumerate(W):
            c = cs[k]
            if out:
                for sd in "RL":
                    c["pole0_" + sd], c["palm0_" + sd] = out[-1]["pole"][sd], out[-1]["fp"][sd]
            st = self.b.solve(c)
            st["c"], st["t"] = c, float(t)
            if cl:
                if k == 0:
                    for _ in range(70):
                        cl.step(st["h"], st["R"])
                cl.step(st["h"], st["R"], drag=self.drag(t) if self.drag else 1.1)
            out.append(st)
        for sd in "RL":
            self._unroll(sd, out)
        self.frames = out
        return out

    def _unroll(self, sd, out):
        """小臂跟着手腕拧一半。手腕拧过 180 度时“一半”会从 +90 跳到 -90：先把整条线接顺，拧过头了再挑一段慢慢转回来。"""
        q = self.r.i["farm_" + sd]
        tw = np.array([st["roll"][sd][0] for st in out])
        u = np.degrees(np.unwrap(np.radians(tw)))
        n = len(u)
        K = np.arange(-2, 3)
        cost = np.maximum(np.abs(u[:, None] + 360 * K) - 100, 0) ** 2 / 3600
        best, frm = cost[0].copy(), np.zeros((n, len(K)), int)
        for t in range(1, n):
            step = best[None, :] + 6.0 * np.abs(K[:, None] - K[None, :])
            frm[t] = step.argmin(1)
            best = cost[t] + step.min(1)
        k = np.zeros(n)
        j = int(best.argmin())
        for t in range(n - 1, -1, -1):
            k[t] = K[j]
            j = frm[t, j]
        ker = np.exp(-0.5 * (np.arange(-9, 10) / 3.2) ** 2)
        k = np.convolve(np.pad(k, 9, mode="edge"), ker / ker.sum(), mode="valid")
        for t, st in enumerate(out):
            st["R"][q] = rot(st["roll"][sd][1], (u[t] + 360 * k[t] - tw[t]) * 0.5) @ st["R"][q]

    # ---- 自检 ----
    def check(self):
        """自检：滑脚、腿和手够不着、刀尖入地、剪刃穿身、关节一跳。单位都是厘米和成片 tick。"""
        i = self.r.i
        fr = self.frames
        rep = {"成片tick": len(fr), "砍中": {h: self.real(h) for h in self.hits}}
        slip = {"R": 0.0, "L": 0.0}
        for sd in "RL":
            last = None
            for k, st in enumerate(fr):
                f = st["c"]["st_" + sd]
                if f["kind"] != "plant":
                    last = None
                    continue
                b = st["h"][i["toe_" + sd]]
                if last is not None and last[0] == f["sg"]["t0"] and self.pitch[sd][k] > -34:
                    slip[sd] = max(slip[sd], float(np.linalg.norm((b - last[1])[:2])) * 100)
                last = (f["sg"]["t0"], b)
        rep["踩住的脚一tick最多挪_cm"] = {k: round(v, 2) for k, v in slip.items()}
        rep["腿够不着_cm"] = {
            k: {
                q: round(v * 100, 1)
                for q, v in st["over_leg"].items()
                if v > 0.006 and st["c"]["st_" + q]["kind"] != "air"
            }
            for k, st in enumerate(fr)
            if any(v > 0.006 and st["c"]["st_" + q]["kind"] != "air" for q, v in st["over_leg"].items())
        }
        rep["手够不着让了_cm"] = {
            k: {q: round(v * 100) for q, v in st["pull"].items() if v > 0.04}
            for k, st in enumerate(fr)
            if max(st["pull"].values()) > 0.04
        }
        tip = {
            sd: np.array(
                [st["blade"][sd]["o"] + st["blade"][sd]["M"][:, 1] * TIP_Y * st["blade"][sd]["s"] for st in fr]
            )
            for sd in "RL"
        }
        self.tip = tip
        rep["刀尖入地_cm"] = {
            sd: {k: round(-p[2] * 100) for k, p in enumerate(tip[sd]) if p[2] < -0.02 and fr[k]["blade"][sd]["show"]}
            for sd in "RL"
        }
        cut = {}
        caps = [("hips", "chest", 0.125), ("chest", "neck", 0.12), ("neck", "head", 0.06)]
        for k, st in enumerate(fr):
            segs = [(st["h"][i[a]], st["h"][i[b]], rad, a) for a, b, rad in caps]
            hd = i["head"]
            segs.append((st["h"][hd], st["h"][hd] + st["R"][hd] @ np.array([0.02, 0, 0.27]), 0.10, "head"))
            for q in "RL":
                segs += [
                    (st["h"][i["thigh_" + q]], st["h"][i["shin_" + q]], 0.08, "thigh_" + q),
                    (st["h"][i["shin_" + q]], st["h"][i["foot_" + q]], 0.06, "shin_" + q),
                ]
            for sd in "RL":
                b = st["blade"][sd]
                if not b["show"]:
                    continue
                a0, a1 = b["o"] + b["M"][:, 1] * 0.02, b["o"] + b["M"][:, 1] * TIP_Y * b["s"]
                for p, q, rad, nm in segs + [
                    (
                        st["h"][i["farm_" + ("L" if sd == "R" else "R")]],
                        st["h"][i["hand_" + ("L" if sd == "R" else "R")]],
                        0.05,
                        "小臂",
                    )
                ]:
                    dd = rad - segdist(a0, a1, p, q)
                    if dd > 0.03:
                        cut.setdefault(f"{sd}穿{nm}", []).append((k, round(dd * 100)))
        rep["剪刃穿身_tick_cm"] = {
            k: (v if len(v) < 8 else f"{v[0][0]}..{v[-1][0]} 最深{max(q[1] for q in v)}") for k, v in cut.items()
        }
        jump = {}
        for nm in ("farm_R", "farm_L", "hand_R", "hand_L", "shin_R", "shin_L", "foot_R", "foot_L", "head"):
            base = "chest" if nm[:4] in ("farm", "hand", "head") else "hips"
            q = np.array([st["R"][i[base]].T @ (st["h"][i[nm]] - st["h"][i[base]]) for st in fr])
            a2 = np.linalg.norm(q[2:] - 2 * q[1:-1] + q[:-2], axis=1) * 100
            for k in np.where(a2 > 12.0)[0]:
                jump.setdefault(int(k + 1), {})[nm] = round(float(a2[k]), 1)
        rep["关节一跳_cm"] = jump
        return rep
