"""垂蜡檐羽的动作引擎：一杆 3.5 米的长枪，单手双手都能握，能扎在地上当支点，能让尾环挂在黑绳上，连人带枪当钟摆荡。

时间线、落脚、斜面、腿的解法沿用主角 body3 和裁缝那套（分支 claude/project-thread-mm1if1），这里重写了：
  * 一杆枪两只手：th/n 是枪尖朝哪，grip 是握把中点离胸口多远；sR/sL 是两只手各握在枪杆哪一截；wR/wL 松手；rvR/rvL 反手。
  * lw=1 时枪钉在世界里（扎进石台、插着不动），身子围着它动，手自己去找枪杆。
  * hang()：尾环挂在绳上荡。绳子多长、荡到多少度写进去，胯、身子、枪一起跟着绳子转；松开以后按那一刻的速度飞出去。
  * 骨翼能张（wing），肩甲跟着大臂抬；面纱、披风、布尾是真算出来的（cloth.py）。
坐标：x 朝前（画面右），y 朝左（背离镜头），z 朝上，单位米；镜头在 -y 那一侧；一 tick = 1/60 秒。"""
from __future__ import annotations
import math, os
import numpy as np, numba as nb
from cloth import Cloth
from taper_math import X, Y, Z, Curve, Feet, between, rot, rx, ry, rz, segdist, slerp_m, smooth, soften, unit, wheel

RIG = os.environ.get("BOSS2_RIG", "/home/user/work/b2/rig/rig.npz")
LANCE = os.environ.get("BOSS2_LANCE", "/home/user/work/b2/pack/长枪.npz")
SC = 3.5 / 887.0
SIDE = {"R": -1.0, "L": 1.0}
PALM = np.array([0.052, 0.128, 0.0])  # 拳心在手的坐标系里哪儿（掌心那边、指尖那边）
S0 = 0.06  # grip 说的是枪杆上哪一点：握把正中
RING, TIP, BLADE0, GUARD = -0.445, 2.985, 0.55, 0.42  # 尾环心、枪尖、刃从哪开始、护手（离握把原点多远，往枪尖为正）
LENG = TIP - RING
MASS = {
    "hips": (0.142, 0.4), "spine": (0.139, 0.5), "chest": (0.216, 0.5), "neck": (0.02, 0.5), "head": (0.066, 0.5),
    "uarm_R": (0.028, 0.44), "uarm_L": (0.028, 0.44), "farm_R": (0.016, 0.43), "farm_L": (0.016, 0.43),
    "hand_R": (0.006, 0.5), "hand_L": (0.006, 0.5), "thigh_R": (0.10, 0.43), "thigh_L": (0.10, 0.43),
    "shin_R": (0.0465, 0.43), "shin_L": (0.0465, 0.43), "foot_R": (0.0145, 0.5), "foot_L": (0.0145, 0.5),
}
MLANCE = 0.16  # 枪多重（占全身的几成）：它很沉
# 手势（四指各三节弯多少、并拢张开；拇指：对掌、弯、弯）
HANDS = {
    "grip": dict(idx=(58, 70, 34, 0), mid=(62, 72, 36, 0), rng=(66, 74, 38, 0), pky=(70, 78, 40, 3), thb=(46, 14, 30, 22)),
    "fine": dict(idx=(30, 46, 22, 0), mid=(52, 64, 32, 0), rng=(62, 72, 36, 0), pky=(68, 76, 40, 3), thb=(40, 12, 24, 16)),
    "open": dict(idx=(8, 14, 8, -4), mid=(14, 18, 10, 0), rng=(20, 22, 12, 3), pky=(24, 24, 14, 8), thb=(8, 2, 8, 6)),
    "claw": dict(idx=(-6, 40, 34, -7), mid=(0, 44, 36, -1), rng=(4, 46, 36, 5), pky=(6, 48, 38, 12), thb=(0, -8, 22, 22)),
    "limp": dict(idx=(22, 30, 16, -2), mid=(28, 34, 18, 0), rng=(34, 38, 20, 2), pky=(38, 42, 22, 4), thb=(14, 6, 12, 10)),
}
WINGS = {"G1": (24.0, 10.0), "G3": (19.0, 8.0), "G4": (15.0, 6.0), "G5": (10.0, 4.0)}  # wing=1 时每片骨刃抬多少度、往后张多少度


@nb.njit(cache=True, fastmath=True, parallel=True)
def lbs(P, wi, ww, H, h, R):
    n = P.shape[0]
    out = np.zeros((n, 3))
    for v in nb.prange(n):
        for c in range(4):
            w = ww[v, c]
            if w <= 0:
                continue
            k = wi[v, c]
            d0, d1, d2 = P[v, 0] - H[k, 0], P[v, 1] - H[k, 1], P[v, 2] - H[k, 2]
            for a in range(3):
                out[v, a] += w * (h[k, a] + R[k, a, 0] * d0 + R[k, a, 1] * d1 + R[k, a, 2] * d2)
    return out


class Rig:
    """骨架和网格，加上解腿、解臂要的骨头长度、铰链方向、脚的尺寸和长枪模型。"""

    def __init__(self, path=RIG):
        d = np.load(path)
        self.P, self.F, self.UV, self.N, self.H, self.TT = [d[k] for k in ("P", "F", "UV", "N", "H", "TT")]
        self.mat, self.part, self.nbody = d["mat"], d["part"], int(d["nbody"])
        self.wi, self.ww = d["wi"].astype(np.int64), d["ww"].astype(float)
        self.names, self.par = [str(n) for n in d["bn"]], d["par"].astype(int)
        self.i = i = {n: k for k, n in enumerate(self.names)}
        self.hf = {"L": d["hfL"], "R": d["hfR"]}
        self.grid = {k[5:]: d[k] for k in d.files if k.startswith("grid_")}
        L = lambda a, b: float(np.linalg.norm(self.H[i[a]] - self.H[i[b]]))
        self.L_, self.frame0, self.geom, self.rest = {}, {}, {}, {}
        for k in "RL":
            for q, a, b in (("u", "farm_", "uarm_"), ("f", "hand_", "farm_"), ("t", "shin_", "thigh_"), ("s", "foot_", "shin_")):
                self.L_[q + k] = L(a + k, b + k)
            for a, b, c in (("uarm_", "farm_", "hand_"), ("thigh_", "shin_", "foot_")):
                p, q, r = self.H[i[a + k]], self.H[i[b + k]], self.H[i[c + k]]
                h = np.cross(q - p, X) if a == "thigh_" else np.cross(q - p, r - q)
                self.frame0[a + k], self.frame0[b + k] = self.basis(q - p, h), self.basis(r - q, h)
            f = np.array([1, SIDE[k], 1.0])
            ball, tip, heel, ank = d["ball"] * f, d["tip"] * f, d["heel"] * f, self.H[i["foot_" + k]]
            w = math.degrees(math.atan2((tip - ank)[1], (tip - ank)[0]))
            self.rest[k] = w  # 静止时脚尖本来就朝外这么多
            g = lambda p: rz(-w) @ (p - ball * [1, 1, 0])
            self.geom[k] = dict(ank=g(ank), toe=g(tip) * [1, 1, 0], heel=g(heel) * [1, 1, 0], ballz=float(ball[2]))
        self.CH = self.H[i["chest"]]
        self.CREF = np.array([self.H[i["uarm_L"]][0], 0.0, self.H[i["uarm_L"]][2]]) - self.CH  # 两肩正中，胸口坐标系：手和枪的位置从这里量
        z = np.load(LANCE)
        V = (z["V"].astype(float) - [0, 0, 953 - 160]) * 0.9 * SC
        self.LV = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)  # 局部：X 刃宽、Y 枪尖、Z 厚
        self.LF, self.LUV = z["F"], z["UV"]

    @staticmethod
    def basis(a, h):
        a = unit(a)
        h = unit(h - a * (h @ a))
        return np.stack([a, h, np.cross(a, h)], 1)

    def skin(self, st):
        return lbs(self.P.astype(float), self.wi, self.ww, self.H, st["h"], st["R"])

    def lance(self, st):
        L = st["lance"]
        return L["o"] + self.LV @ L["M"].T


class Body:
    """给一帧的控制量（胯、躯干、枪、手、脚），解出全身每根骨头的位置和朝向。"""

    def __init__(self, rig):
        self.r = rig

    def solve(self, c):
        r, i = self.r, self.r.i
        n = len(r.names)
        head, Rw = np.zeros((n, 3)), np.tile(np.eye(3), (n, 1, 1))
        Rw[i["hips"]], head[i["hips"]] = c["R"], c["pel"]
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
        # 头：看向 look（世界里的左右、上下），转不过去就只转到头
        f = Rc @ X
        cy = math.degrees(math.atan2(f[1], f[0]))
        ly, lp, lw = c["look"]
        a = (cy - ly + 180) % 360 - 180
        lim = 72.0
        yy = -a if abs(a) <= lim else -math.copysign(lim * (180 - abs(a)) / (180 - lim), a)
        cp = math.degrees(math.asin(np.clip(-f[2], -1, 1)))
        pp = float(np.clip(lp - cp * (1.0 if (Rc @ Z)[2] > 0 else 0.2), -46, 36))
        us = Rc.T @ Z
        rr = float(np.clip(math.degrees(math.atan2(us[1], max(0.25, us[2]))), -26, 26))
        yy, pp, rr = yy * lw, pp * lw, rr * lw * 0.8
        nk, tl = c["neck"], c["tiltH"]
        child("neck", Rc @ rz(yy * 0.4) @ ry(pp * 0.45 + nk) @ rx(-rr * 0.5 + tl * 0.4))
        child("head", Rc @ rz(yy) @ ry(pp + nk) @ rx(-rr + tl))
        # 枪和手：手够不着，枪就往身上让一点（扎在地上、挂在绳上的枪不让）
        L = c["lance"]
        d = L["d"]
        O = L["O"].copy()
        hold = [s for s in "RL" if c["hand"][s]["w"] > 0.5]
        base = {s: head[child("shoulder_" + s)].copy() for s in "RL"}
        arm, pull = {}, {"R": 0.0, "L": 0.0}
        for it in range(4):
            mv = np.zeros(3)
            for s in "RL":
                h = c["hand"][s]
                arm[s] = self._arm(c, s, base[s], Rc, h["at"] if h.get("at") is not None else O + d * h["s"], h)
                if s in hold and arm[s]["over"] > 1e-4:
                    pull[s] = max(pull[s], arm[s]["over"])
                    if h.get("at") is not None:
                        continue
                    mv = mv + arm[s]["pull"] * arm[s]["over"] * (1.05 if len(hold) == 1 else 0.75)
            if L["free"] <= 0 or np.linalg.norm(mv) < 1e-4:
                break
            O = O + mv * L["free"]
        for s in "RL":
            q, a_, h = i["shoulder_" + s], arm[s], c["hand"][s]
            Rw[q] = a_["Rcl"]
            for nm in ("uarm_", "farm_", "hand_"):
                child(nm + s, a_[nm])
            self._fingers(s, a_, h, head, Rw)
            # 肩甲跟着大臂抬三成，四片骨刃各张各的
            q = child("pauld_" + s)
            up = a_["Rcl"].T @ a_["uarm_"]
            Rw[q] = a_["Rcl"] @ slerp_m(np.eye(3), up, 0.26)
            g = SIDE[s]
            w = c["wing"]
            for nm, (u_, k_) in WINGS.items():
                q = child(f"{nm}_{s}")
                Rw[q] = Rw[q] @ rz(k_ * w[1] * g) @ rx(u_ * w[0] * g) * max(c["blades"], 1e-3)
        over_leg = {}
        for s in "RL":
            q = i["thigh_" + s]
            Hp = head[i["hips"]] + c["R"] @ (r.H[q] - r.H[i["hips"]])
            A = np.array(c["ank_" + s], float)
            L1, L2 = r.L_["t" + s], r.L_["s" + s]
            v = A - Hp
            D = np.linalg.norm(v)
            mx = (L1 + L2) * 0.9985
            over_leg[s] = max(0.0, D - mx)
            D2 = min(max(D, abs(L1 - L2) + 0.05), mx)
            nv = unit(v)
            pole = c["knee_" + s]
            pole = unit(pole - nv * (pole @ nv))
            a_ = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2)
            K = Hp + nv * a_ + pole * math.sqrt(max(0.0, L1 * L1 - a_ * a_))
            A2 = Hp + nv * D2
            hinge = np.cross(K - Hp, pole)
            for nm, vec in (("thigh_", K - Hp), ("shin_", A2 - K)):
                Rw[i[nm + s]] = r.basis(vec, hinge) @ r.frame0[nm + s].T
            head[i["thigh_" + s]], head[i["shin_" + s]], head[i["foot_" + s]] = Hp, K, A2
            Rw[i["foot_" + s]] = c["foot_" + s] @ rz(-r.rest[s])
            child("toe_" + s, c["toe_" + s] @ rz(-r.rest[s]))
        e = L["e"]
        M = np.stack([e, d, np.cross(e, d)], 1)
        return dict(
            h=head, R=Rw, over_leg=over_leg, pull=pull, chest=(head[i["chest"]], Rc),
            lance=dict(o=O, M=M, show=L["show"]), ring=O + d * RING, tip=O + d * TIP,
            roll={s: (arm[s]["twist"], unit(arm[s]["W"] - arm[s]["E"])) for s in "RL"},
            pole={s: arm[s]["pole"] for s in "RL"}, fp={s: arm[s]["fp"] for s in "RL"},
            fist={s: head[i["hand_" + s]] + Rw[i["hand_" + s]] @ r.hf[s] @ np.array([PALM[0] * (1.0 if s == "L" else -1.0), PALM[1], 0.0]) for s in "RL"},
        )

    def _arm(self, c, sd, base, Rc, Gs, h):
        """两节手臂的反解：手要去握枪杆，肩胛先跟着让一点；够不着的距离写在 over 里。"""
        r, i = self.r, self.r.i
        L1, L2 = r.L_["u" + sd], r.L_["f" + sd]
        sg = SIDE[sd]
        c0 = r.H[i["uarm_" + sd]] - r.H[i["shoulder_" + sd]]
        S = base + Rc @ c0
        bend = unit(np.array([-0.30, 0.62 * sg, -0.72]))
        E = S + unit(Gs - S) * L1 * 0.7 + Rc @ bend * 0.25
        d, w, free = unit(h["d"]), h["w"], h["free"]
        p = 1.0 if sd == "L" else -1.0
        for _ in range(4):
            fore = unit(Gs - E)
            cc = float(np.clip(fore @ d, -1, 1))
            fp = fore - d * cc
            N0 = Rc @ unit(np.array([-0.35, -sg, -0.25]))
            bias = np.cross(d, N0 * p)
            fp = unit(fp + bias * 0.42 * smooth((abs(cc) - 0.45) / 0.4)) if np.linalg.norm(fp) + abs(cc) > 0.05 else fp
            f0 = c.get("palm0_" + sd)
            if f0 is not None and np.linalg.norm(fp) > 1e-6:  # 枪和小臂快成一条线时手掌朝哪定不准：接着上一格，一格最多翻 30 度
                q0 = Rc @ f0
                q0 = q0 - d * (q0 @ d)
                if np.linalg.norm(q0) > 0.05:
                    q0, fp = unit(q0), unit(fp - d * (fp @ d))
                    g = math.degrees(math.atan2(np.cross(q0, fp) @ d, q0 @ fp))
                    fp = rot(d, float(np.clip(g, -30, 30))) @ q0
            tl = float(np.clip(math.degrees(math.asin(cc)) * 0.80, -30, 52))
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
            amt = 0.03 + 0.11 * smooth((ratio - 0.62) / 0.42)
            c1 = c0 + unit(v) * amt * np.array([1.0, 0.75, 1.0])
            Rcl = Rc @ between(c0, c1)
            S = base + Rcl @ c0
            v = Wt - S
            D = np.linalg.norm(v)
            mx = (L1 + L2) * 0.992
            over = max(0.0, D - mx)
            D2 = min(max(D, abs(L1 - L2) + 0.14), mx)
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
            E = S + nv * a + pole * math.sqrt(max(0.0, L1 * L1 - a * a))
            W = S + nv * D2
        hinge = np.cross(E - S, W - E)
        if np.linalg.norm(hinge) < 1e-6:
            hinge = -np.cross(nv, pole)
        U = r.basis(E - S, hinge) @ r.frame0["uarm_" + sd].T
        F = r.basis(W - E, hinge) @ r.frame0["farm_" + sd].T
        Hd = Rht @ r.hf[sd].T
        ax = unit(W - E)
        rel = F.T @ Hd
        q = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        tw = 2 * math.atan2(q @ (F.T @ ax), 1 + np.trace(rel))
        F = rot(ax, math.degrees(tw) * 0.5) @ F
        return dict(pole=Rc.T @ pole, fp=Rc.T @ fp, Rcl=Rcl, uarm_=U, farm_=F, hand_=Hd, over=over, pull=unit(S - Wt),
                    S=S, E=E, W=W, tl=tl, twist=math.degrees(tw))

    def _fingers(self, sd, a, h, head, Rw):
        r, i = self.r, self.r.i
        A = r.hf[sd]
        p = 1.0 if sd == "L" else -1.0
        tot = sum(h["shape"].values()) or 1.0
        g = smooth(h["w"])
        k = smooth((a["tl"] - 18) / 30)  # 握得越顺着小臂，食指越往前伸
        mix = {n: w / tot * (1 - g) for n, w in h["shape"].items()}
        for n, w in (("grip", g * (1 - k)), ("fine", g * k)):
            mix[n] = mix.get(n, 0.0) + w
        for f in ("idx", "mid", "rng", "pky", "thb"):
            v = sum(np.array(HANDS[n][f], float) * w for n, w in mix.items())
            if f == "thb":
                L = [rot(A[:, 1], p * v[0]) @ rot(A[:, 2], -p * v[1]), rot(A[:, 2], -p * v[2]), rot(A[:, 2], -p * v[3])]
            else:
                L = [rot(A[:, 0], v[3] * p) @ rot(A[:, 2], -p * v[0]), rot(A[:, 2], -p * v[1]), rot(A[:, 2], -p * v[2])]
            for j in range(3):
                q = i[f"{f}{j+1}_{sd}"]
                P = r.par[q]
                head[q] = head[P] + Rw[P] @ (r.H[q] - r.H[P])
                Rw[q] = Rw[P] @ L[j]

    def com(self, st):
        """全身加枪的重心（腾空时要让它走抛物线）。"""
        r, i = self.r, self.r.i
        tot, acc = 0.0, np.zeros(3)
        for nm, (m, u) in MASS.items():
            k = i[nm]
            acc += (st["h"][k] + st["R"][k] @ ((r.TT[k] - r.H[k]) * u)) * m
            tot += m
        if st["lance"]["show"]:
            acc += (st["lance"]["o"] + st["lance"]["M"][:, 1] * 0.95) * MLANCE
            tot += MLANCE
        return acc / tot


class Move:
    """一招：给胯、躯干、枪、两只手、两只脚各排一条时间线，build() 出每个 tick 的全身。"""

    LAG = dict(torso=0.8, look=-1.0)
    SIG = dict(pel=1.6, turn=1.3, torso=1.3, grip=0.8, blade=0.55)
    LOOK3 = 22.0  # 脸往镜头这边让多少度：露出骨冠和面纱的宽面

    def __init__(self, body, name, n, hits=()):
        self.b, self.r = body, body.r
        self.name, self.n, self.hits = name, int(n), list(hits)
        self.c, self.keys, self.feet, self.airc, self.free, self.wfree = {}, {}, {}, {}, {}, {}
        self.flights, self.stops, self.br, self.hangs, self.lhangs, self.ropes, self.grabs, self.pins, self.notes = [], [], [], [], [], [], [], [], []
        self.drag = self.wind = self.limp = None
        D = dict(
            yaw=0.0, lean=0.0, roll=0.0, flip=0.0, tilt=0.0, spin=0.0, pel=(0.0, 0.0, 1.93), torso=(0.0, 0.0, 0.0),
            look=(0.0, 0.0, 1.0), neck=0.0, tiltH=0.0, elbR=0.0, elbL=0.0, legR=(0.0, 0.0, 0.0, 0.0), legL=(0.0, 0.0, 0.0, 0.0),
            kneeR=10.0, kneeL=10.0, fzR=0.0, fzL=0.0,
            grip=(0.42, 0.0, -0.55), th=0.0, n=wheel(), edge=0.0, sR=0.28, sL=-0.16, wR=1.0, wL=1.0, rvR=0.0, rvL=0.0,
            lw=0.0, lpos=(0.0, 0.0, 0.0), wing=(0.0, 0.0), blades=1.0,
        )
        for k, v in D.items():
            self.c[k] = Curve([(0, v)])
        self.shape = {"R": [(0, {"open": 1.0})], "L": [(0, {"open": 1.0})]}
        self.show = [(0, 1)]

    # ---- 写时间线 ----
    def key(self, t, **kw):
        """在第 t tick 写一组姿势；没写的那几项由前后的 key 接过去。值写成 ("v", 值, 速度) 可以指定穿过去的速度。"""
        for k, v in kw.items():
            if k not in self.c:
                raise KeyError(k)
            q = (t, v[1], v[2]) if isinstance(v, tuple) and len(v) == 3 and v[0] == "v" else (t, v)
            self.keys[k] = [p for p in self.keys.get(k, []) if p[0] != t] + [q]
            self.c[k] = Curve(self.keys[k])
        return self

    def yawf(self, t):
        return float(soften(self.c["yaw"], t, self.SIG["turn"]))

    def stop(self, t, hold, slope=0.10):
        """砍中顿一下：第 t tick 停 hold 个 tick，停的时候仍以 slope 的速度往前蹭，披风照飘。"""
        self.stops.append((float(t), float(hold), float(slope)))
        return self

    def breath(self, t0, t1, bend=1.2, dz=0.008, period=96.0):
        self.br.append((float(t0), float(t1), bend, dz, period))
        return self

    def fly(self, t0, t1, h, hang=2.0):
        """t0 到 t1 腾空，重心顶点抬 h 米；hang > 2 在顶上多飘一会儿。"""
        self.flights.append((float(t0), float(t1), float(h), float(hang)))
        return self

    def hang(self, t0, t1, anchor, L, th, off, blend=(4.0, 4.0), lance=True):
        """t0 到 t1 尾环挂在绳上：anchor 挂点 (x, y, z)；L 绳长；th 荡到多少度（往 +x 为正）；off 胯离尾环多远（绳子的坐标系，z 往下为负）。
        L、th、off 都写成 [(tick, 值), …]。这一段里 flip、th（枪）都是相对绳子写的。
        lance=False：绳头不系着枪（它自己拽着绳子挂着，手用 grab 去抓）。"""
        self.hangs.append(dict(t0=float(t0), t1=float(t1), A=np.array(anchor, float), L=Curve(L), th=Curve(th), off=Curve(off), b=blend, lance=lance))
        return self

    def lhang(self, t0, t1, anchor, L, th, lag=((0, 0.0),), blend=(4.0, 4.0)):
        """t0 到 t1 枪自己挂在绳上荡（人松了手）：th 绳子荡到多少度，lag 枪身比绳子再歪多少度（枪沉，起荡时总要慢半拍）。"""
        self.lhangs.append(dict(t0=float(t0), t1=float(t1), A=np.array(anchor, float), L=Curve(list(L)), th=Curve(list(th)), lag=Curve(list(lag)), b=blend))
        return self

    def grab(self, sd, t0, t1, at, blend=(4.0, 4.0)):
        """t0 到 t1 这只手去抓别的东西（绳子、柱子）：at(t) 回 (抓哪一点, 那根东西朝哪)。前后要留几个 tick 让手松开枪再抓过去。"""
        self.grabs.append((sd, float(t0), float(t1), at, blend))
        return self

    def pin(self, sd, t0, t1, at, blend=(4.0, 5.0)):
        """腾空的那段里，把这只脚按在世界里的某处（蹬柱子、点在绳上）：at(t) 回 (前脚掌在哪, 脚尖朝哪, 脚底背对的方向[, 膝盖朝哪])。"""
        self.pins.append((sd, float(t0), float(t1), at, blend))
        return self

    def rope(self, t0, t1, pts, slack=0.0):
        """画一根绳：pts 是一串点，可以写坐标、函数 t → 坐标，或者 "ring"（枪尾铁环）、"R"/"L"（拳心）、"waist"（后腰）。slack 每一段往下垂多少（段长的几成）。"""
        self.ropes.append((float(t0), float(t1), list(pts), slack))
        return self

    def _hang(self, t):
        """这一刻绳子的状态：(有多少是挂着的, 绳子转了多少度, 尾环在哪, 胯在哪)。"""
        for q in self.hangs:
            if q["t0"] <= t <= q["t1"]:
                w = min(smooth((t - q["t0"]) / max(q["b"][0], 1e-6)) if q["b"][0] else 1.0, smooth((q["t1"] - t) / max(q["b"][1], 1e-6)) if q["b"][1] else 1.0)
                a = float(soften(q["th"], t, 1.0))
                Rr = ry(-a)
                ring = q["A"] + Rr @ (-Z * float(soften(q["L"], t, 1.0)))
                return w, a, ring, ring + Rr @ np.asarray(soften(q["off"], t, 1.4)), q["lance"]
        return 0.0, 0.0, None, None, True

    def _lhang(self, t):
        for q in self.lhangs:
            if q["t0"] <= t <= q["t1"]:
                w = min(smooth((t - q["t0"]) / q["b"][0]) if q["b"][0] else 1.0, smooth((q["t1"] - t) / q["b"][1]) if q["b"][1] else 1.0)
                a, g = float(soften(q["th"], t, 1.0)), float(soften(q["lag"], t, 1.0))
                return w, q["A"] + ry(-a) @ (-Z * float(soften(q["L"], t, 1.0))), ry(-a - g) @ -Z
        return 0.0, None, None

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
        """松开的手放哪：[(tick, 位置, 指尖朝哪, 掌心朝哪)]，都是胸口坐标系，位置从两肩正中量。"""
        self.free[sd] = tuple(Curve([(k[0], k[j]) for k in keys]) for j in (1, 2, 3))
        return self

    def hand_world(self, sd, keys, w):
        self.wfree[sd] = tuple(Curve([(k[0], k[j]) for k in keys]) for j in (1, 2, 3)) + (Curve(w),)
        return self

    def _trunk(self, pel, R, bst):
        r, i = self.r, self.r.i
        b, sd, t = bst
        Rs = R @ rz(t * 0.4) @ ry(b * 0.45) @ rx(sd * 0.45)
        hs = pel + R @ (r.H[i["spine"]] - r.H[i["hips"]])
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(sd * 0.55)
        return hs + Rs @ (r.H[i["chest"]] - r.H[i["spine"]]), Rc

    def _R(self, g, extra=0.0):
        return rx(g("tilt")) @ ry(g("flip") + extra) @ rz(g("yaw")) @ ry(g("lean")) @ rx(g("roll")) @ rz(g("spin"))

    def _dir(self, t):
        """这一刻枪尖朝哪、刃面的宽边朝哪。刃面总是尽量对着镜头，不然只剩一条线。"""
        c, S = self.c, self.SIG
        n = unit(soften(c["n"], t, 1.0))
        u = unit(X - n * n[0]) if abs(n[0]) < 0.98 else Z
        v = np.cross(n, u)
        a = math.radians(soften(c["th"], t, S["blade"]))
        d = u * math.cos(a) + v * math.sin(a)
        return d, n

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
                o = {k: v * (1 - w) for k, v in a[1].items()}
                for k, v in b[1].items():
                    o[k] = o.get(k, 0) + v * w
                return o
        return L[-1][1] if t >= L[-1][0] else L[0][1]

    def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
        """把所有时间线在第 t tick 取出来，换成 Body.solve() 要的一帧控制量。"""
        c, S, r = self.c, self.SIG, self.r
        g = lambda k, sg=0.0, lag=0.0: soften(c[k], t - lag, sg)
        hw, ha, ring, hp, tied = self._hang(t)
        pel = np.asarray(g("pel", S["pel"])) + dpel
        if hw > 0:
            pel = pel * (1 - hw) + hp * hw
        R = self._R(lambda k: g(k, S["turn"]), -ha * hw)
        look = np.array(g("look", 1.0, self.LAG["look"]), float)
        bst = np.array(g("torso", S["torso"], self.LAG["torso"]), float)
        br = self._breath(t)
        bst[0] += br[0]
        pel = pel + Z * br[1]
        hc, Rc = self._trunk(pel, R, bst)
        d, n = self._dir(t)
        if hw > 0 and tied:
            q = ry(-ha * hw)
            d, n = q @ d, q @ n
        e = np.cross(-Y, d)
        e = unit(e) if np.linalg.norm(e) > 0.12 else unit(np.cross(n, d))
        e = rot(d, float(g("edge", 1.0))) @ e
        K = hc + Rc @ (r.CREF + np.asarray(g("grip", S["grip"])))
        lw = float(np.clip(g("lw", 0.8), 0, 1))
        if lw > 0:
            K = K * (1 - lw) + np.asarray(g("lpos", 0.8)) * lw
        O = K - d * S0
        if hw > 0 and tied:
            O = O * (1 - hw) + (ring - d * RING) * hw
        qw, qr, qd = self._lhang(t)
        if qw > 0:
            d = unit(slerp_m(np.eye(3), between(d, qd), qw) @ d)
            O = O * (1 - qw) + (qr - d * RING) * qw
            e = np.cross(-Y, d)
            e = rot(d, float(g("edge", 1.0))) @ (unit(e) if np.linalg.norm(e) > 0.12 else unit(np.cross(n, d)))
        out = dict(
            pel=pel, R=R, bend=bst[0], side=bst[1], twist=bst[2], neck=float(g("neck", 1.0)), tiltH=float(g("tiltH", 1.0)),
            look=(look[0] - self.LOOK3 * math.cos(math.radians(look[0])), look[1], look[2]), hand={},
            wing=np.asarray(g("wing", 2.0)), blades=float(c["blades"](t)), hang=(hw, ha, ring),
            lance=dict(O=O, d=d, e=e, free=(1 - lw) * (1 - hw * tied) * (1 - qw), show=self._pick(self.show, t)),
        )
        for sd in "RL":
            rv = float(g("rv" + sd, 0.7))
            dh = d if rv < 0.01 else (-d if rv > 0.99 else rot(e, 180 * rv) @ d)
            h = dict(s=float(g("s" + sd, 0.8)), d=dh, w=float(np.clip(g("w" + sd, 0.8), 0, 1)), elb=float(g("elb" + sd, 1.0)), shape=self._shape(sd, t), free=None)
            if sd in self.free:
                p, f, q = self.free[sd]
                h["free"] = (hc + Rc @ (r.CREF + soften(p, t, 1.0)), Rc @ unit(soften(f, t, 1.0)), Rc @ unit(soften(q, t, 1.0)))
            if sd in self.wfree:
                p, f, q, w = self.wfree[sd]
                w = soften(w, t, 1.0)
                if w > 0:
                    a_ = h["free"] or (p(t), unit(f(t)), unit(q(t)))
                    h["free"] = (a_[0] * (1 - w) + p(t) * w, unit(a_[1] * (1 - w) + unit(f(t)) * w), unit(a_[2] * (1 - w) + unit(q(t)) * w))
            for q_, t0, t1, at, bl in self.grabs:
                if q_ == sd and t0 <= t <= t1:
                    p_, d_ = at(t)
                    h["at"], h["d"] = np.asarray(p_, float), unit(np.asarray(d_, float))
                    h["w"] = min(smooth((t - t0) / bl[0]) if bl[0] else 1.0, smooth((t1 - t) / bl[1]) if bl[1] else 1.0)
            if h["free"] is None:
                h["w"] = 1.0
            out["hand"][sd] = h
        fwd = R @ X
        fwd = unit(np.array([fwd[0], fwd[1], 0.0])) if math.hypot(fwd[0], fwd[1]) > 0.2 else X
        for sd in "RL":
            f = self.feet[sd].at(t)
            ge, p, sg = self.r.geom[sd], f["pitch"], f["sg"]
            if sg.get("heel") is not None:
                p = min(p, -sg["heel"])
            if pitch is not None and (pitch.get("done") or f["kind"] in ("plant", "slide")):
                p = pitch[sd] if pitch.get("done") else min(p, pitch[sd])
            Rz, q = rz(f["yaw"]), -p
            if q > 0:  # 提跟：先在前脚掌上折，再往上就立到脚尖
                q1, q2 = min(q, 26.0), max(0.0, q - 26.0)
                piv1 = np.array([0, 0, ge["ballz"]])
                Rt = ry(q2)
                A_ = piv1 + ry(q1) @ (ge["ank"] - piv1)
                A_ = ge["toe"] + Rt @ (A_ - ge["toe"])
                Rf, toe = Rz @ Rt @ ry(q1), Rz @ Rt
            else:
                Rf = Rz @ ry(q)
                A_ = ge["heel"] + ry(q) @ (ge["ank"] - ge["heel"])
                toe = Rf
            A = np.array([f["pos"][0], f["pos"][1], f["lift"] + float(g("fz" + sd, 1.0))]) + Rz @ A_
            ff = Rz @ X
            pole = rz(g("knee" + sd, 1.0) * SIDE[sd]) @ unit(ff * 0.65 + fwd * 0.35 + Z * 0.12)
            if f["kind"] == "air" and not ground_only:
                Hp = pel + R @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]])
                cv = self.airc.get((sd, sg["t0"]))
                fl, ab, kf, pf = soften(cv, t, 0.6) if cv is not None else g("leg" + sd, 1.2)
                Q = R @ rx(ab * SIDE[sd]) @ ry(-fl)
                A = Hp + Q @ (-Z) * r.L_["t" + sd] + Q @ ry(kf) @ (-Z) * r.L_["s" + sd]
                w_ = min(smooth((t - sg["t0"]) / 4.0), smooth((sg["t1"] - t) / 5.0))
                if sg.get("ends"):  # 整招开头或结尾就在空中：那一头不用往地上揉
                    w_ = {"both": 1.0, "start": smooth((sg["t1"] - t) / 5.0), "end": smooth((t - sg["t0"]) / 4.0)}[sg["ends"]]
                pole = unit(pole * (1 - w_) + (Q @ X) * w_)
                Rf2 = Q @ ry(kf) @ ry(pf)
                Rf, toe = slerp_m(Rf, Rf2, w_), slerp_m(toe, Rf2, w_)
            for q_, t0, t1, at, bl in self.pins:
                if q_ == sd and t0 <= t <= t1:
                    p_, x_, z_, *kn = at(t)
                    z_ = unit(np.asarray(z_, float))
                    x_ = unit(np.asarray(x_, float) - z_ * (np.asarray(x_, float) @ z_))
                    R2 = np.stack([x_, np.cross(z_, x_), z_], 1)
                    w_ = min(smooth((t - t0) / bl[0]) if bl[0] else 1.0, smooth((t1 - t) / bl[1]) if bl[1] else 1.0)
                    A = A * (1 - w_) + (np.asarray(p_, float) + R2 @ ge["ank"]) * w_
                    Rf, toe = slerp_m(Rf, R2, w_), slerp_m(toe, R2, w_)
                    if kn:
                        pole = unit(pole * (1 - w_) + unit(np.asarray(kn[0], float)) * w_)
            out["ank_" + sd], out["foot_" + sd], out["toe_" + sd], out["knee_" + sd], out["st_" + sd] = A, Rf, toe, pole, f
        return out

    def _need_pitch(self, t, dpel):
        """脚踩着但腿不够长时，脚跟要提多高。"""
        out, r = {}, self.r
        for sd in "RL":
            f = self.feet[sd].at(t)
            if f["kind"] not in ("plant", "slide"):
                out[sd] = 0.0
                continue
            best = -60.0
            for p in range(0, -61, -4):
                c = self.control(t, dpel, {sd: float(p), ("L" if sd == "R" else "R"): 0.0})
                Hp = c["pel"] + c["R"] @ (r.H[r.i["thigh_" + sd]] - r.H[r.i["hips"]])
                A = c["ank_" + sd]
                D = np.linalg.norm(A - Hp)
                L1, L2 = r.L_["t" + sd], r.L_["s" + sd]
                if D > (L1 + L2) * 0.992:
                    continue
                nv = unit(A - Hp)
                pole = unit(c["knee_" + sd] - nv * (c["knee_" + sd] @ nv))
                a_ = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
                K = Hp + nv * a_ + pole * math.sqrt(max(0.0, L1 * L1 - a_ * a_))
                if math.degrees(math.acos(np.clip(unit(K - A) @ (c["foot_" + sd] @ X), -1, 1))) < 44.0:
                    continue  # 高跟的脚本来就绷着：小腿再往前压，跟就要离地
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
        out = np.array([fl, ab * SIDE[sd], k, math.degrees(math.atan2(-f[2], f[0]))])
        return out if prev is None else prev + (out - prev + 180) % 360 - 180

    def _air_curves(self):
        for sd in "RL":
            ks = self.keys.get("leg" + sd, [])
            for sg in self.feet[sd].segs:
                if sg["kind"] != "air":
                    continue
                t0, t1, en = sg["t0"], sg["t1"], sg.get("ends")
                mid = [(k[0], k[1]) for k in ks if t0 - (0.5 if en in ("both", "start") else -1.5) < k[0] < t1 + (0.5 if en in ("both", "end") else -1.5)]
                K = list(mid)
                if en not in ("both", "start"):
                    a0 = self._leg_angles(t0 - 1e-3, sd)
                    K = [(t0, tuple(a0), tuple(np.clip(a0 - self._leg_angles(t0 - 1.0, sd, a0), -16, 16)))] + K
                if en not in ("both", "end"):
                    a1 = self._leg_angles(t1, sd)
                    K = K + [(t1, tuple(a1), tuple(np.clip(self._leg_angles(t1 + 1.0, sd, a1) - a1, -16, 16)))]
                self.airc[(sd, t0)] = Curve(K or [(t0, tuple(self.c["leg" + sd](t0)))])

    def build(self, cloth=True):
        """算出整招：重心抛物线、提跟、手肘方向揉匀、逐 tick 解全身、最后算布。"""
        W = self.W = self.warp()
        N = len(W)
        dp = {}
        self.dpc = lambda t: np.zeros(3)
        self._air_curves()
        com_at = lambda t, d: self.b.com(self.b.solve(self.control(t, d)))
        for t0, t1, h, hang in self.flights:
            c0, c1 = com_at(t0, np.zeros(3)), com_at(t1, np.zeros(3))
            for k in np.arange(math.floor(t0) + 1, math.ceil(t1), 1.0):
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
            ker = np.array([1, 2, 3, 2, 1.0]) / 9
            pit[sd] = self._heel(sd, W, np.convolve(np.pad(b, 2, mode="edge"), ker, mode="valid"), kinds)
        self.pitch = pit
        cs = [self.control(float(t), self.dpc(t), {"done": True, "R": pit["R"][k], "L": pit["L"][k]}) for k, t in enumerate(W)]
        for a, b in zip(cs[:-1], cs[1:]):  # 枪转过正对镜头的方向时，刃面别突然翻个儿（前后两面一样）
            if a["lance"]["e"] @ b["lance"]["e"] < 0:
                b["lance"]["e"] = -b["lance"]["e"]
        poles = {sd: [] for sd in "RL"}
        r, i = self.r, self.r.i
        for c in cs:
            hc, Rc = self._trunk(c["pel"], c["R"], (c["bend"], c["side"], c["twist"]))
            for sd in "RL":
                h = c["hand"][sd]
                poles[sd].append(self.b._arm(c, sd, hc + Rc @ (r.H[i["shoulder_" + sd]] - r.CH), Rc, h["at"] if h.get("at") is not None else c["lance"]["O"] + c["lance"]["d"] * h["s"], h)["pole"])
        ker = np.exp(-0.5 * (np.arange(-5, 6) / 1.7) ** 2)
        ker /= ker.sum()
        for sd in "RL":
            a = np.array(poles[sd])
            a = np.stack([np.convolve(np.pad(a[:, j], 5, mode="edge"), ker, mode="valid") for j in range(3)], 1)
            for c, v in zip(cs, a):
                c["pole_" + sd] = unit(v)
        cl = Cloth(self.r) if cloth else None
        out = []
        for k, t in enumerate(W):
            c = cs[k]
            if out:
                for sd in "RL":
                    c["pole0_" + sd], c["palm0_" + sd] = out[-1]["pole"][sd], out[-1]["fp"][sd]
            st = self.b.solve(c)
            st["c"], st["t"] = c, float(t)
            st["rope"] = self._rope(float(t), st)
            if cl:
                if k == 0:
                    for _ in range(80):
                        cl.step(st["h"], st["R"])
                cl.step(st["h"], st["R"], drag=self.drag(t) if self.drag else 1.0, wind=self.wind(t) if self.wind else (0.0, 0.0, 0.0), stiff=self.limp(t) if self.limp else 1.0)
            out.append(st)
        for sd in "RL":
            self._unroll(sd, out)
        self.frames = out
        return out

    def _rope(self, t, st):
        i, o = self.r.i, []
        for t0, t1, pts, slack in self.ropes:
            if not t0 <= t <= t1:
                continue
            P = []
            for p in pts:
                if isinstance(p, str):
                    p = {"ring": lambda: st["ring"], "R": lambda: st["fist"]["R"], "L": lambda: st["fist"]["L"], "waist": lambda: st["h"][i["hips"]] + st["R"][i["hips"]] @ np.array([-0.17, 0.0, 0.12])}[p]()
                P.append(np.array(p(t) if callable(p) else p, float))
            o.append((P, float(slack(t)) if callable(slack) else float(slack)))
        return o

    def _unroll(self, sd, out):
        """小臂跟着手腕拧一半。手腕拧过 180 度时“一半”会从 +90 跳到 -90：先把整条线接顺，拧过头了再挑一段慢慢转回来。"""
        q = self.r.i["farm_" + sd]
        tw = np.array([st["roll"][sd][0] for st in out])
        u = np.degrees(np.unwrap(np.radians(tw)))
        n, K = len(u), np.arange(-2, 3)
        cost = np.maximum(np.abs(u[:, None] + 360 * K) - 100, 0) ** 2 / 3600
        best, frm = cost[0].copy(), np.zeros((n, len(K)), int)
        for t in range(1, n):
            step = best[None, :] + 6.0 * np.abs(K[:, None] - K[None, :])
            frm[t] = step.argmin(1)
            best = cost[t] + step.min(1)
        k, j = np.zeros(n), int(best.argmin())
        for t in range(n - 1, -1, -1):
            k[t] = K[j]
            j = frm[t, j]
        ker = np.exp(-0.5 * (np.arange(-9, 10) / 3.2) ** 2)
        k = np.convolve(np.pad(k, 9, mode="edge"), ker / ker.sum(), mode="valid")
        for t, st in enumerate(out):
            st["R"][q] = rot(st["roll"][sd][1], (u[t] + 360 * k[t] - tw[t]) * 0.5) @ st["R"][q]

    # ---- 自检 ----
    def check(self):
        """自检：滑脚、腿和手够不着、枪尖入地、枪穿身、关节一跳。单位都是厘米和成片 tick。"""
        i, fr = self.r.i, self.frames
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
                if last is not None and last[0] == f["sg"]["t0"] and self.pitch[sd][k] > -26:
                    slip[sd] = max(slip[sd], float(np.linalg.norm((b - last[1])[:2])) * 100)
                last = (f["sg"]["t0"], b)
        rep["踩住的脚一tick最多挪"] = {k: round(v, 2) for k, v in slip.items()}
        on = lambda st, q: st["c"]["st_" + q]["kind"] != "air"
        rep["腿够不着"] = {k: {q: round(v * 100, 1) for q, v in st["over_leg"].items() if v > 0.008 and on(st, q)} for k, st in enumerate(fr) if any(v > 0.008 and on(st, q) for q, v in st["over_leg"].items())}
        rep["手够不着"] = {k: {q: round(v * 100) for q, v in st["pull"].items() if v > 0.06} for k, st in enumerate(fr) if max(st["pull"].values()) > 0.06}
        self.tip = np.array([st["tip"] for st in fr])
        rep["枪尖入地"] = {k: round(-p[2] * 100) for k, p in enumerate(self.tip) if p[2] < -0.03 and self.frames[k]["c"]["lance"]["free"] > 0.5}
        cut = {}
        caps = [("hips", "chest", 0.15), ("chest", "neck", 0.15), ("neck", "head", 0.08)]
        for k, st in enumerate(fr):
            segs = [(st["h"][i[a]], st["h"][i[b]], rad, a) for a, b, rad in caps]
            hd = i["head"]
            segs.append((st["h"][hd], st["h"][hd] + st["R"][hd] @ np.array([0.02, 0, 0.34]), 0.13, "head"))
            for q in "RL":
                segs += [(st["h"][i["thigh_" + q]], st["h"][i["shin_" + q]], 0.09, "thigh_" + q), (st["h"][i["shin_" + q]], st["h"][i["foot_" + q]], 0.07, "shin_" + q)]
            L = st["lance"]
            if L["show"]:
                a0, a1 = L["o"] + L["M"][:, 1] * RING, L["o"] + L["M"][:, 1] * TIP
                for p, q, rad, nm in segs:
                    dd = rad + 0.03 - segdist(a0, a1, p, q)
                    if dd > 0.04:
                        cut.setdefault("枪穿" + nm, []).append((k, round(dd * 100)))
        rep["枪穿身"] = {k: (v if len(v) < 6 else f"{v[0][0]}..{v[-1][0]} 最深{max(q[1] for q in v)}") for k, v in cut.items()}
        jump = {}
        for nm in ("farm_R", "farm_L", "hand_R", "hand_L", "shin_R", "shin_L", "foot_R", "foot_L", "head"):
            base = "chest" if nm[:4] in ("farm", "hand", "head") else "hips"
            q = np.array([st["R"][i[base]].T @ (st["h"][i[nm]] - st["h"][i[base]]) for st in fr])
            a2 = np.linalg.norm(q[2:] - 2 * q[1:-1] + q[:-2], axis=1) * 100
            for k in np.where(a2 > 15.0)[0]:
                jump.setdefault(int(k + 1), {})[nm] = round(float(a2[k]), 1)
        rep["关节一跳"] = jump
        return rep
