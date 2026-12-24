"""全身三维动作引擎（12-22，参考《影之刃零》做三版技能时写的）。

为什么要有它：planar_pose / flow 那套只能在侧视平面里写角度，人只能“侧着摆”，再加一个整体绕竖轴转。
那套做不了：身子歪着转、倒过来、双脚离地翻身、刀绕着身子走一条斜着的螺旋、脚在地上真的拧转和绕步。
这里换成“真的有一副三维身子”：

  * 胯有位置和朝向（转身 yaw、前倾 lean、侧倾 roll、翻 flip），躯干分三节弯 / 侧 / 拧，头自己盯着目标
    （转圈时先不动、再甩过去）。
  * 刀是主角：刀走一条空间里的路（在哪个斜面里转、转到多少度），手去够刀柄，胳膊反解出来。
    两只手都握在刀柄上，够不着就把刀往身子这边让，不会悬空。
  * 脚是世界坐标里的落点（踩、拧、滑、迈、腾空），腿反解。腾空那一段重心走抛物线，身子绕着重心翻。
  * 下摆是挂在胯上的四条布，按重力、惯性和腿的碰撞一格一格算出来，转起来自己会张开。
  * 刀锋永远朝着刀走的方向。

坐标：x 朝前（画面右），y 朝里（背离镜头，角色的左手边），z 朝上，单位米；镜头在 -y 那一侧。
角度：yaw > 0 = 往左转（后背转向镜头）；lean > 0 = 前倾；roll > 0 = 往右（镜头这边）歪；
      flip > 0 = 往前滚（画面里顺时针）。
"""
from __future__ import annotations

import json
import math
import os

import numpy as np

TICK = 1.0 / 60.0
HERE = os.path.dirname(os.path.abspath(__file__))
X, Y, Z = np.eye(3)


# ================================================================ 小工具
def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v * 0.0


def rot(axis, deg):
    a = unit(np.asarray(axis, float))
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)


def rx(d):
    return rot(X, d)


def ry(d):
    return rot(Y, d)


def rz(d):
    return rot(Z, d)


def between(a, b):
    """最小旋转：把方向 a 转到方向 b。"""
    a, b = unit(a), unit(b)
    c = float(np.clip(a @ b, -1, 1))
    ax = np.cross(a, b)
    if np.linalg.norm(ax) < 1e-8:
        if c > 0:
            return np.eye(3)
        ax = np.cross(a, X if abs(a[0]) < 0.9 else Y)
    return rot(ax, math.degrees(math.acos(c)))


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def slerp_m(A, B, w):
    R = A.T @ B
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    ang = math.acos(c)
    if ang < 1e-6:
        return A
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(ax) < 1e-8:                       # 正好 180 度
        ax = np.sqrt(np.maximum(np.diag(R) + 1, 0))
    return A @ rot(ax, math.degrees(ang) * w)


# ================================================================ 时间线
class Curve:
    """过一串点的平滑线（每个分量单独做单调三次：不来回晃；到了最远的地方自然慢下来，路过的点不停）。

    knots = [(tick, 值 或 (值, 值, ...)[, 速度])]。速度（每 tick 多少）可以不写；写 0 = 到这里停一下，
    写数字 = 按这个速度穿过去。"""

    def __init__(self, knots):
        ks = sorted(knots, key=lambda k: k[0])
        self.t = np.array([float(k[0]) for k in ks])
        self.v = np.array([np.atleast_1d(np.asarray(k[1], float)) for k in ks])
        n = len(ks)
        self.m = np.zeros_like(self.v)
        if n >= 2:
            h = np.maximum(np.diff(self.t), 1e-6)[:, None]
            d = np.diff(self.v, axis=0) / h
            for i in range(1, n - 1):
                w1, w2 = 2 * h[i, 0] + h[i - 1, 0], h[i, 0] + 2 * h[i - 1, 0]
                s = d[i - 1] * d[i] > 0
                with np.errstate(divide="ignore", invalid="ignore"):
                    self.m[i] = np.where(s, (w1 + w2) / (w1 / np.where(s, d[i - 1], 1) + w2 / np.where(s, d[i], 1)), 0.0)
        for i, k in enumerate(ks):
            if len(k) > 2 and k[2] is not None:
                self.m[i] = np.atleast_1d(np.asarray(k[2], float))
        self.scalar = np.ndim(ks[0][1]) == 0

    def __call__(self, t):
        T, V, M = self.t, self.v, self.m
        if t <= T[0]:
            out = V[0]
        elif t >= T[-1]:
            out = V[-1]
        else:
            i = int(np.searchsorted(T, t, side="right") - 1)
            h = T[i + 1] - T[i]
            u = (t - T[i]) / h
            out = ((2 * u ** 3 - 3 * u ** 2 + 1) * V[i] + (u ** 3 - 2 * u ** 2 + u) * h * M[i]
                   + (-2 * u ** 3 + 3 * u ** 2) * V[i + 1] + (u ** 3 - u ** 2) * h * M[i + 1])
        return float(out[0]) if self.scalar else out


def soften(f, t, sigma):
    """把一条线在时间上揉一下（加速度不再有折角）。sigma 单位 tick。"""
    if sigma <= 0:
        return f(t)
    off = np.array([-1.5, -0.75, 0, 0.75, 1.5]) * sigma
    w = np.exp(-0.5 * (off / sigma) ** 2)
    w /= w.sum()
    return sum(a * np.asarray(f(t + o)) for a, o in zip(w, off))


# ================================================================ 骨架和模型
def rig_cache(path=None):
    """从 hero_rigged.blend 把骨架、网格、权重导成 npz（只在缓存没有时跑一次，要 bpy）。"""
    path = path or os.path.join(os.path.expanduser("~"), ".cache", "taper_hero_rig3.npz")
    src = os.path.join(HERE, "..", "protagonist", "v4", "hero_rigged.blend")
    if os.path.exists(path) and os.path.getmtime(path) > os.path.getmtime(src):
        return path
    from hero_render import HeroRenderer
    R = HeroRenderer()
    import bpy
    arm = R.rig
    bones = list(arm.data.bones)
    names = [b.name for b in bones]
    par = [names.index(b.parent.name) if b.parent else -1 for b in bones]
    rest = np.array([np.array(b.matrix_local) for b in bones])
    body, sword = R.objs
    for pb in arm.pose.bones:
        pb.matrix_basis.identity()
    bpy.context.view_layer.update()

    def mesh(ob):
        me = ob.data
        me.calc_loop_triangles()
        mw = np.array(ob.matrix_world)
        V = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
        T = np.array([t.vertices[:] for t in me.loop_triangles])
        mats = [m.name for m in me.materials]
        return V, T, np.array([R.mid[mats[t.material_index]] for t in me.loop_triangles])
    V, T, I = mesh(body)
    W = np.zeros((len(V), len(names)))
    gn = {g.index: g.name for g in body.vertex_groups}
    for v in body.data.vertices:
        for g in v.groups:
            if gn[g.group] in names:
                W[v.index, names.index(gn[g.group])] = g.weight
    W /= W.sum(1, keepdims=True)
    SV, ST, SI = mesh(sword)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez(path, names=np.array(names), par=np.array(par), rest=rest,
             length=np.array([b.length for b in bones]), V=V, T=T, I=I, W=W, SV=SV, ST=ST, SI=SI,
             mid=json.dumps(R.mid), blade=np.array([R.spec_j["sword"]["blade_from_m"], R.blade_len]))
    return path


# 各段重量占全身多少（算重心用），以及这一段的重心在骨头上多远（0 = 头，1 = 尾）
MASS = {"hips": (0.142, 0.4), "spine": (0.139, 0.5), "chest": (0.216, 0.5), "neck": (0.02, 0.5), "head": (0.066, 0.5),
        "uarm_R": (0.028, 0.44), "uarm_L": (0.028, 0.44), "farm_R": (0.016, 0.43), "farm_L": (0.016, 0.43),
        "hand_R": (0.006, 0.5), "hand_L": (0.006, 0.5), "thigh_R": (0.10, 0.43), "thigh_L": (0.10, 0.43),
        "shin_R": (0.0465, 0.43), "shin_L": (0.0465, 0.43), "foot_R": (0.0145, 0.5), "foot_L": (0.0145, 0.5)}
SWORD_MASS = (0.020, 0.30)                      # 刀占多少、重心在护手前多远（米）

SIDE = {"R": -1.0, "L": 1.0}                    # 右手边是 -y（镜头这边）
CHEST_REF = np.array([0.0, 0.0, 1.30])          # 手的位置都从这里量：两肩中间往下一掌（胸口坐标系）
GRIP_L = -0.115                                 # 左拳在右拳后面多远（沿刀身）
PALM = 0.088                                    # 手腕到拳心
RING = 0.195                                    # 刀环在右拳后面多远（线拴在环上）


class Rig3:
    def __init__(self, path=None):
        d = np.load(rig_cache(path), allow_pickle=False)
        self.names = [str(n) for n in d["names"]]
        self.i = {n: k for k, n in enumerate(self.names)}
        self.par, self.rest, self.len = d["par"], d["rest"], d["length"]
        self.rh = self.rest[:, :3, 3].copy()                   # 静止时每根骨头的头
        self.rr = self.rest[:, :3, :3].copy()
        self.rt = self.rh + self.rr[:, :, 1] * self.len[:, None]
        self.V, self.T, self.I, self.W = d["V"], d["T"], d["I"], d["W"]
        self.SV, self.ST, self.SI = d["SV"], d["ST"], d["SI"]
        self.mid = json.loads(str(d["mid"]))
        self.blade_from, self.blade_tip = (float(v) for v in d["blade"])
        i = self.i
        self.L = {}
        for s in "RL":
            self.L["u" + s] = np.linalg.norm(self.rh[i["farm_" + s]] - self.rh[i["uarm_" + s]])
            self.L["f" + s] = np.linalg.norm(self.rh[i["hand_" + s]] - self.rh[i["farm_" + s]])
            self.L["t" + s] = np.linalg.norm(self.rh[i["shin_" + s]] - self.rh[i["thigh_" + s]])
            self.L["s" + s] = np.linalg.norm(self.rh[i["foot_" + s]] - self.rh[i["shin_" + s]])
        self.frame0 = {}
        for s in "RL":
            for a, b, c in (("uarm_", "farm_", "hand_"), ("thigh_", "shin_", "foot_")):
                p, q, r = self.rh[i[a + s]], self.rh[i[b + s]], self.rh[i[c + s]]
                h = unit(np.cross(q - p, r - q))
                self.frame0[a + s] = self._basis(q - p, h)
                self.frame0[b + s] = self._basis(r - q, h)
        self.dVfist = self._fists()
        # 刀：静止时刀尖朝下、刃朝 -x，握点在 sword 骨的头上
        k = i["sword"]
        self.s0 = self.rh[k]
        self.sB0 = np.stack([-Z, -X, np.cross(-Z, -X)], axis=1)

    @staticmethod
    def _basis(a, h):
        a = unit(a)
        h = unit(h - a * (h @ a))
        return np.stack([a, h, np.cross(a, h)], axis=1)

    # ---- 拳头：模型的手是张开的，没有指骨；把四指绕着刀柄卷起来、拇指压过去，做成一个“握住”的形状 ----
    def _fists(self):
        dV = np.zeros_like(self.V)
        r = 0.023
        for s in "RL":
            k = self.i["hand_" + s]
            idx = np.where(self.W[:, k] > 0.35)[0]
            P = (self.V[idx] - self.rh[k]) @ self.rr[k]        # 手的坐标：x 掌背 / 掌心，y 指尖方向，z 拇指那侧
            p = -1.0 if s == "R" else 1.0                      # 掌心朝 x 的哪边
            Q = P.copy()
            y0 = 0.083
            thumb = (P[:, 2] > 0.030) & (P[:, 1] > 0.025) & (P[:, 1] < 0.115)
            fin = (P[:, 1] > y0) & ~thumb
            # 手指中线（按 y 分段取平均），先拉直再卷
            ys = np.linspace(y0, P[:, 1].max(), 6)
            cx = np.array([P[fin & (np.abs(P[:, 1] - y) < 0.02), 0].mean() if (fin & (np.abs(P[:, 1] - y) < 0.02)).any() else 0
                           for y in ys])
            xk = cx[0]
            for j in np.where(fin)[0]:
                x, y, z = P[j]
                h = -(x - np.interp(y, ys, cx)) * p            # 离中线多远（> 0 = 手背那边）
                phi = min((y - y0) / r, 3.5)
                Q[j, 0] = xk + p * r - p * (r + h) * math.cos(phi)
                Q[j, 1] = y0 + (r + h) * math.sin(phi)
                Q[j, 2] = z * 0.92
            b = np.array([p * 0.004, 0.040, 0.026])            # 拇指根
            for j in np.where(thumb)[0]:
                v = P[j] - b
                v = rot([0, 1, 0], -p * 62) @ v * 0.8
                Q[j] = b + v + np.array([p * 0.004, 0.012, -0.004])
            dV[idx] = (Q - P) @ self.rr[k].T
        return dV

    # ---- 正解：从每根骨头的“相对静止转了多少”和根位置，到全身 ----
    def skin(self, st, fist=(1.0, 1.0)):
        """st = solve() 的结果。返回身子和刀的顶点（世界坐标）。"""
        head, Rw = st["head"], st["Rw"]
        V = self.V
        wr = self.W[:, self.i["hand_R"]] > 0.35
        wl = self.W[:, self.i["hand_L"]] > 0.35
        V = V + self.dVfist * (wr[:, None] * fist[0] + wl[:, None] * fist[1])
        out = np.zeros_like(V)
        for k in range(len(self.names)):
            w = self.W[:, k]
            m = w > 1e-6
            if m.any():
                out[m] += w[m, None] * (head[k] + (V[m] - self.rh[k]) @ Rw[k].T)
        S = st["sword_R"]
        sv = st["sword_o"] + (self.SV - self.s0) @ S.T
        return out, sv


# ================================================================ 反解：控制量 → 全身
class Body:
    def __init__(self, rig: Rig3):
        self.r = rig
        self.prev_pole = {}

    def solve(self, c: dict) -> dict:
        """c（一个 tick 的控制量，世界坐标）：
        pel 胯的位置，R 胯的朝向（3x3），bend/side/twist 躯干三节合计弯多少（度），look=(目标的 yaw, pitch) 或 None，
        G 右拳心，d 刀的方向，e 刃的方向，lw / rw 左右手握在刀柄上的比重，Lfree / Rfree 空手时手腕去哪（世界）及手的朝向，
        ank_R/L 脚踝位置，foot_R/L 脚的朝向（3x3），knee_R/L 膝盖朝哪，elb_R/L 肘绕手臂轴再转多少度。"""
        r, i = self.r, self.r.i
        n = len(r.names)
        head = np.zeros((n, 3))
        Rw = np.tile(np.eye(3), (n, 1, 1))
        k = i["hips"]
        Rw[k], head[k] = c["R"], c["pel"]
        Rw[i["root"]] = np.eye(3)

        def child(name, R=None):
            q = i[name]
            p = r.par[q]
            head[q] = head[p] + Rw[p] @ (r.rh[q] - r.rh[p])
            Rw[q] = Rw[p] if R is None else R
            return q
        b, s, t = c["bend"], c["side"], c["twist"]
        Rs = c["R"] @ rz(t * 0.4) @ ry(b * 0.45) @ rx(s * 0.45)
        child("spine", Rs)
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(s * 0.55)
        child("chest", Rc)
        # 头：盯着目标。转身时先赖着不动，再从另一边甩过去
        f = Rc @ X
        cy = math.degrees(math.atan2(f[1], f[0]))
        ly, lp, lw = c.get("look", (0.0, 0.0, 1.0))
        a = (cy - ly + 180.0) % 360.0 - 180.0
        lim = 72.0
        ry_ = -a if abs(a) <= lim else -math.copysign(lim * (180.0 - abs(a)) / (180.0 - lim), a)
        cp = math.degrees(math.asin(np.clip(-f[2], -1, 1)))    # 胸口前倾多少
        rp = float(np.clip(lp - cp * (1.0 if (Rc @ Z)[2] > 0 else 0.2), -48, 40))
        up_side = Rc.T @ Z                                    # 让头尽量别跟着歪
        rr = float(np.clip(math.degrees(math.atan2(up_side[1], max(0.25, up_side[2]))), -28, 28))
        ry_, rp, rr = ry_ * lw, rp * lw, rr * lw * 0.8
        child("neck", Rc @ rz(ry_ * 0.4) @ ry(rp * 0.45 + c.get("neck", 0.0)) @ rx(-rr * 0.5))
        child("head", Rc @ rz(ry_) @ ry(rp + c.get("neck", 0.0)) @ rx(-rr))
        # ---- 两条胳膊 ----
        G, d, e = np.array(c["G"], float), unit(c["d"]), c["e"]
        blade, gl, rv = None, GRIP_L, c.get("rev", 0.0)
        if abs(rv) > 1e-3:                                      # 刀在手里转了 rv 度（180 = 反握，刀从小指那边出来）：手按刀柄的方向握，刀按自己的方向画
            blade = d, e
            d = unit(rot(np.cross(d, unit(e - d * (e @ d))), -rv) @ d)
            gl = GRIP_L * math.cos(math.radians(rv))            # 反握时左拳叠在右拳上头，还是握着柄
        S0 = {}
        for sd in "RL":
            q = child("shoulder_" + sd)
            S0[sd] = head[q].copy()
        w_on = {"R": c.get("rw", 1.0), "L": c.get("lw", 1.0)}
        slack = {}
        for it in range(3):
            over = np.zeros(3)
            res = {}
            for sd in "RL":
                Gs = G + d * (0.0 if sd == "R" else gl)
                res[sd] = self._arm(c, sd, S0[sd], Rc, Gs, d, w_on[sd])
                if w_on[sd] > 0.5 and res[sd]["over"] > 1e-4:
                    over += res[sd]["pull"] * res[sd]["over"]
            m = np.linalg.norm(over)
            slack["pull"] = slack.get("pull", 0.0) + m
            if m < 1e-4:
                break
            G = G + over * (1.08 if it == 0 else 1.0)
        for sd in "RL":
            a_ = res[sd]
            q = i["shoulder_" + sd]
            Rw[q] = a_["Rclav"]
            for nm in ("uarm_", "farm_", "hand_"):
                q = i[nm + sd]
                p = r.par[q]
                head[q] = head[p] + Rw[p] @ (r.rh[q] - r.rh[p])
                Rw[q] = a_[nm]
        # ---- 腿 ----
        over_leg = {}
        for sd in "RL":
            q = i["thigh_" + sd]
            H = head[i["hips"]] + c["R"] @ (r.rh[q] - r.rh[i["hips"]])
            A = np.array(c["ank_" + sd], float)
            L1, L2 = r.L["t" + sd], r.L["s" + sd]
            v = A - H
            D = np.linalg.norm(v)
            mx = (L1 + L2) * 0.9985
            over_leg[sd] = max(0.0, D - mx)
            D2 = min(max(D, abs(L1 - L2) + 0.02), mx)
            nv = unit(v)
            pole = c["knee_" + sd]
            pole = unit(pole - nv * (pole @ nv))
            a_ = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2)
            hh = math.sqrt(max(0.0, L1 * L1 - a_ * a_))
            K = H + nv * a_ + pole * hh
            A2 = H + nv * D2
            hinge = np.cross(K - H, A2 - K)
            if np.linalg.norm(hinge) < 1e-6:
                hinge = np.cross(nv, pole) * -1.0
            for nm, vec in (("thigh_", K - H), ("shin_", A2 - K)):
                Rw[i[nm + sd]] = r._basis(vec, hinge) @ r.frame0[nm + sd].T
            head[i["thigh_" + sd]], head[i["shin_" + sd]], head[i["foot_" + sd]] = H, K, A2
            Rw[i["foot_" + sd]] = c["foot_" + sd]
        # 刀（甩出去的时候不在手里：手里握的是线，刀按自己的位置和朝向画）
        fly = c.get("fly")
        Gh, dh = G, d
        if blade is not None:
            d, e = blade
        if fly is not None:
            G, d, e = fly
        e = unit(e - d * (e @ d))
        SR = np.stack([d, e, np.cross(d, e)], axis=1) @ r.sB0.T
        q = i["sword"]
        head[q], Rw[q] = G, SR
        return dict(head=head, Rw=Rw, sword_o=G - d * 0.0, sword_R=SR, G=G, d=d, e=e, Gh=Gh, dh=dh, fly=fly is not None, over_leg=over_leg,
                    pole={s: res[s]["pole"] for s in "RL"}, pull=slack.get("pull", 0.0), chest=(head[i["chest"]], Rc),
                    wrist={s: head[i["hand_" + s]].copy() for s in "RL"},
                    elbow={s: head[i["farm_" + s]].copy() for s in "RL"})

    def _arm(self, c, sd, base, Rc, Gs, d, w):
        r, i = self.r, self.r.i
        L1, L2 = r.L["u" + sd], r.L["f" + sd]
        sg = SIDE[sd]
        c0 = r.rh[i["uarm_" + sd]] - r.rh[i["shoulder_" + sd]]
        S = base + Rc @ c0
        bend = unit(np.array([-0.28, 0.55 * sg, -0.79]))
        E = S + unit(Gs - S) * L1 * 0.7 + Rc @ bend * 0.15
        free = c.get(("Rfree" if sd == "R" else "Lfree"))
        for _ in range(4):
            # 手的朝向：刀柄横穿掌心；胳膊伸直时手腕往前送，刀和小臂的夹角张开
            fore = unit(Gs - E)
            cc = float(np.clip(fore @ d, -1, 1))
            fp = fore - d * cc
            fp = unit(fp) if np.linalg.norm(fp) > 0.05 else unit(np.cross(np.cross(d, Rc @ X), d))
            tl = float(np.clip(math.degrees(math.asin(cc)) * 0.65, -22, 38))
            f = unit(fp * math.cos(math.radians(tl)) + d * math.sin(math.radians(tl)))
            zz = unit(d - f * (d @ f))
            Rh = np.stack([np.cross(f, zz), f, zz], axis=1)
            gc = np.array([-0.020 if sd == "R" else 0.020, PALM, 0.0])
            Wg = Gs - Rh @ gc
            Wt, Rht = Wg, Rh
            if w < 0.999 and free is not None:
                Wf, ff, pf = free                               # 手腕位置、指尖方向、掌心方向（世界）
                ff = unit(ff)
                pf = unit(pf - ff * (pf @ ff))
                xx = -pf if sd == "R" else pf
                Rf = np.stack([xx, ff, np.cross(xx, ff)], axis=1)
                Wt = Wg * w + Wf * (1 - w)
                Rht = slerp_m(Rf, Rh, w)
            ck = c.get("crook") if sd == "L" else None          # 左臂弯夹着刀：肘和小臂按给的方向摆
            if ck is not None:
                Wt = Wt * (1 - ck[2]) + (ck[0] + ck[1] * L2) * ck[2]
            # 锁骨：手往哪边够，肩膀就往哪边送一点
            v = Rc.T @ (Wt - S)
            ratio = np.linalg.norm(v) / (L1 + L2)
            amt = 0.018 + 0.062 * smooth((ratio - 0.66) / 0.42)
            c1 = c0 + unit(v) * amt * np.array([1.0, 0.75, 1.0]) + c.get("clav_" + sd, 0.0)      # clav：发力时肩头自己往后收、往前送（force.py）
            Rcl = Rc @ between(c0, c1)
            S = base + Rcl @ c0
            v = Wt - S
            D = np.linalg.norm(v)
            mx = (L1 + L2) * 0.992
            over = max(0.0, D - mx)
            D2 = min(max(D, abs(L1 - L2) + 0.03), mx)
            nv = unit(v)
            pole = Rc @ bend
            pole = pole - nv * (pole @ nv)
            alt = Rc @ unit(np.array([0.2, 0.9 * sg, 0.3]))
            alt = alt - nv * (alt @ nv)
            m = np.linalg.norm(pole)
            if m < 0.45:                                        # 手往斜后下方伸：肘的方向换个基准，免得突然翻
                pole = pole + alt * (0.45 - m) * 2.0
            pole = unit(pole)
            if ck is not None:
                q = ck[0] - S
                pole = unit(pole * (1 - ck[2]) + unit(q - nv * (q @ nv)) * ck[2])
            pv = c.get("pole_" + sd)
            if pv is not None:
                pole = Rc @ pv
                pole = unit(pole - nv * (pole @ nv))
            tw = c.get("elb_" + sd, 0.0)
            if tw:
                pole = rot(nv, tw * -sg) @ pole
            a = (L1 * L1 - L2 * L2 + D2 * D2) / (2 * D2)
            h = math.sqrt(max(0.0, L1 * L1 - a * a))
            E = S + nv * a + pole * h
            W = S + nv * D2
        hinge = np.cross(E - S, W - E)
        if np.linalg.norm(hinge) < 1e-6:
            hinge = -np.cross(nv, pole)
        U = r._basis(E - S, hinge) @ r.frame0["uarm_" + sd].T
        F = r._basis(W - E, hinge) @ r.frame0["farm_" + sd].T
        H = Rht @ r.rr[i["hand_" + sd]].T
        # 手腕拧的那部分，小臂分一半去（不然袖口会拧成麻花）
        ax = unit(W - E)
        rel = F.T @ H
        q = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        al = F.T @ ax
        tw = 2 * math.atan2(q @ al, 1 + np.trace(rel))
        F = rot(ax, math.degrees(tw) * 0.5) @ F
        return dict(pole=Rc.T @ pole, Rclav=Rcl, uarm_=U, farm_=F, hand_=H, over=over, pull=unit(S - Wt), S=S, E=E, W=W)

    # ---- 重心 ----
    def com(self, st):
        r, i = self.r, self.r.i
        tot, acc = 0.0, np.zeros(3)
        for nm, (m, u) in MASS.items():
            k = i[nm]
            p = st["head"][k] + st["Rw"][k] @ ((r.rt[k] - r.rh[k]) * u)
            acc += p * m
            tot += m
        m, u = SWORD_MASS
        if st["fly"]:
            return acc / tot
        acc += (st["G"] + st["d"] * u) * m
        return acc / (tot + m)


# ================================================================ 下摆
class Skirt:
    """四片下摆（前 F / 后 B / 右 R / 左 L），每片两节，挂在胯上。按世界坐标里的重力、惯性、空气阻力推进，
    再被大腿和小腿顶开。drag 可以写成 {片: 值}：迎着风的前片贴腿、背着风的后片少飘一点。"""

    def __init__(self, rig: Rig3, stiff=0.055, drag=0.040, sub=4, grav=9.8):
        self.r, self.stiff, self.drag, self.sub, self.g = rig, stiff, drag, sub, grav
        self.p = None
        i = rig.i
        self.L1 = np.linalg.norm(rig.rh[i["skirt_F2"]] - rig.rh[i["skirt_F1"]])
        self.L2 = float(rig.len[i["skirt_F2"]])
        self.out = {"F": X, "B": -X, "R": -Y, "L": Y}

    def _anchor(self, st, s):
        r, i = self.r, self.r.i
        h = i["hips"]
        a = st["head"][h] + st["Rw"][h] @ (r.rh[i["skirt_%s1" % s]] - r.rh[h])
        d1 = st["Rw"][h] @ unit(r.rh[i["skirt_%s2" % s]] - r.rh[i["skirt_%s1" % s]])
        return a, d1, st["Rw"][h] @ self.out[s]

    def reset(self, st):
        self.p = {}
        for s in "FBRL":
            a, d1, o = self._anchor(st, s)
            p1 = a + d1 * self.L1
            p2 = p1 + d1 * self.L2
            self.p[s] = [p1.copy(), p2.copy(), p1.copy(), p2.copy(), a]

    def _collide(self, P, s, legs, o, lat):
        """布被腿顶开。前后两片横跨两条腿，所以只看侧面那个平面（不管腿偏左偏右）；左右两片只管自己那条腿。"""
        for (A, B, ra, rb) in legs:
            if s in "FB":
                P0, A0, B0 = P - lat * (P @ lat), A - lat * (A @ lat), B - lat * (B @ lat)
            else:
                P0, A0, B0 = P, A, B
            ab = B0 - A0
            t = np.clip((P0 - A0) @ ab / max(1e-9, ab @ ab), 0, 1)
            c = A0 + ab * t
            rad = ra + (rb - ra) * t
            v = P0 - c
            along = v @ o
            pp = np.linalg.norm(v - o * along)
            if pp < rad:
                need = math.sqrt(rad * rad - pp * pp)
                if along < need:                                # 只往这片布该在的那一侧顶
                    P = P + o * (need - along) * 0.9
        return P

    def step(self, st0, st1):
        """从上一 tick 的身子 st0 推进到 st1，返回四片八节的朝向。"""
        r, i = self.r, self.r.i
        if self.p is None:
            self.reset(st1)
        n = self.sub
        dt = TICK / n
        for q in range(1, n + 1):
            u = q / n
            for s in "FBRL":
                a0, d0, o0 = self._anchor(st0, s)
                a1, d1, o1 = self._anchor(st1, s)
                a, d, o = a0 + (a1 - a0) * u, unit(d0 + (d1 - d0) * u), unit(o0 + (o1 - o0) * u)
                p1, p2, q1, q2, _ = self.p[s]
                lat = unit(st0["Rw"][i["hips"]] @ Y * (1 - u) + st1["Rw"][i["hips"]] @ Y * u)
                legs = []
                for sd in "RL":
                    if s in "RL" and s != sd:
                        continue
                    H = st0["head"][i["thigh_" + sd]] * (1 - u) + st1["head"][i["thigh_" + sd]] * u
                    K = st0["head"][i["shin_" + sd]] * (1 - u) + st1["head"][i["shin_" + sd]] * u
                    A = st0["head"][i["foot_" + sd]] * (1 - u) + st1["head"][i["foot_" + sd]] * u
                    legs.append((H, K, 0.120, 0.095))
                    legs.append((K, A, 0.090, 0.060))
                k = 1.0 - (self.drag[s] if isinstance(self.drag, dict) else self.drag)
                v1, v2 = (p1 - q1) * k, (p2 - q2) * k
                n1 = p1 + v1 - Z * self.g * dt * dt
                n2 = p2 + v2 - Z * self.g * dt * dt
                st_ = self.stiff
                if s in "RL":                                   # 左右两片裹着自己那条腿走
                    H, K = legs[0][0], legs[0][1]
                    d = unit(d * 0.35 + unit(K - H) * 0.65)
                    st_ = 0.16
                n1 = n1 + (a + d * self.L1 - n1) * st_         # 布有一点挺，往原来的样子回
                n2 = n2 + (n1 + unit(n1 - a) * self.L2 - n2) * st_ * 0.45
                for _ in range(2):
                    n1 = self._collide(n1, s, legs, o, lat)
                    n1 = a + unit(n1 - a) * self.L1
                    n2 = self._collide(n2, s, legs, o, lat)
                    n2 = n1 + unit(n2 - n1) * self.L2
                    n1 = n1 + Z * max(0.0, 0.07 - n1[2])
                    n2 = n2 + Z * max(0.0, 0.07 - n2[2])
                self.p[s] = [n1, n2, p1, p2, a]
        for s in "FBRL":
            a, d, o = self._anchor(st1, s)
            p1, p2 = self.p[s][0], self.p[s][1]
            hp = st1["Rw"][i["hips"]]
            for nm, A, B in (("skirt_%s1" % s, a, p1), ("skirt_%s2" % s, p1, p2)):
                q = i[nm]
                st1["head"][q] = A
                st1["Rw"][q] = between(hp @ unit(r.rt[q] - r.rh[q]), unit(B - A)) @ hp


# ================================================================ 脚
class Feet:
    """一只脚的时间线。每一段都是接着上一段来的：
      plant(到)                     踩住不动（可以写 yaw=，在脚掌上拧到新的朝向；heel= 脚跟提多高，度）
      slide(到, x, y)               贴着地滑过去（先快后慢）
      step(到, x, y, lift, ...)     迈过去。via=(x, y) 半路绕到哪（扫腿、绕步）；toe 半路脚尖耷多少度
      pivot(到, off)                踩在脚掌上跟着身子一起拧（转身时的轴脚），到头时脚尖比胯多朝左 off 度
      orbit(到, x, y, turn, ...)    绕着 center 扫过去（扫堂腿、绕步）：角度跟着身子转的进度走，lift 离地多高
      air(到)                       腾空：这段里腿由 legs 曲线按“相对胯的角度”摆
    位置都是脚掌（前脚掌中心）在地上的 x、y；yaw 是脚尖朝哪。"""

    def __init__(self, x, y, yaw=0.0):
        self.t, self.x, self.y, self.w = 0.0, x, y, yaw
        self.segs = []

    def _add(self, kind, t1, x, y, yaw, **k):
        yaw = self.w if yaw is None else yaw
        self.segs.append(dict(kind=kind, t0=self.t, t1=float(t1), a=(self.x, self.y, self.w), b=(x, y, yaw), **k))
        self.t, self.x, self.y, self.w = float(t1), x, y, yaw
        return self

    def plant(self, t1, yaw=None, heel=None):
        return self._add("plant", t1, self.x, self.y, yaw, heel=heel)

    def slide(self, t1, x, y=None, yaw=None, heel=None, p=2.4):
        return self._add("slide", t1, x, self.y if y is None else y, yaw, heel=heel, p=p)

    def step(self, t1, x, y=None, yaw=None, lift=0.07, via=None, toe=18.0, land=0.0, bias=1.0, off=28.0):
        return self._add("step", t1, x, self.y if y is None else y, yaw, lift=lift, via=via, toe=toe, land=land, bias=bias, off=off)

    def pivot(self, t1, off=0.0, yawf=None, heel=None):
        """yawf = 身子的 yaw 曲线（函数）。"""
        w0, w1 = yawf(self.t), yawf(t1)
        return self._add("plant", t1, self.x, self.y, w1 + off, heel=heel, yawf=yawf, o0=self.w - w0, o1=off)

    def orbit(self, t1, x, y, center, turn, yawf=None, yaw=None, lift=0.02, r_mid=None, heel=None, toe=0.0, lag=0.0, ease=0.0):
        """turn：一共绕过多少度（往左为正）；r_mid：半路离 center 多远（不写就两头平均）；ease：0 = 匀速绕，1 = 两头慢中间快。"""
        return self._add("orbit", t1, x, y, yaw, center=center, turn=turn, yawf=yawf, lift=lift, r_mid=r_mid, heel=heel, toe=toe, lag=lag, ease=ease)

    def air(self, t1, x, y=None, yaw=None, blend=(5.0, 6.0)):
        return self._add("air", t1, x, self.y if y is None else y, yaw, blend=blend)

    def at(self, t):
        for sg in self.segs:
            if t < sg["t1"] or sg is self.segs[-1]:
                break
        u = min(1.0, max(0.0, (t - sg["t0"]) / max(1e-6, sg["t1"] - sg["t0"])))
        a, b = np.array(sg["a"], float), np.array(sg["b"], float)
        k = sg["kind"]
        o = dict(kind=k, u=u, sg=sg, lift=0.0, pitch=0.0, air=0.0, grounded=True)
        if k == "plant":
            o["pos"] = (a[0], a[1])
            if sg.get("yawf") is not None:
                o["yaw"] = sg["yawf"](min(max(t, sg["t0"]), sg["t1"])) + sg["o0"] + (sg["o1"] - sg["o0"]) * smooth(u)
            else:
                o["yaw"] = a[2] + (b[2] - a[2]) * smooth(u)
        elif k == "orbit":
            c = np.array(sg["center"], float)
            va, vb = a[:2] - c, b[:2] - c
            ra, rb = np.linalg.norm(va), np.linalg.norm(vb)
            f = u
            if sg["yawf"] is not None:
                q = [sg["yawf"](min(max(z, sg["t0"]), sg["t1"])) for z in (sg["t0"], t - sg["lag"] * math.sin(math.pi * u), sg["t1"])]
                f = float(np.clip((q[1] - q[0]) / (q[2] - q[0]), 0, 1)) if abs(q[2] - q[0]) > 1e-6 else u
            f += (smooth(f) - f) * sg["ease"]
            pa = math.degrees(math.atan2(va[1], va[0]))
            pb = math.degrees(math.atan2(vb[1], vb[0]))
            tot = sg["turn"] + ((pb - pa - sg["turn"] + 180) % 360 - 180)
            ang = math.radians(pa + tot * f)
            rm = sg["r_mid"] if sg["r_mid"] is not None else (ra + rb) / 2
            rad = (1 - f) * (1 - 2 * f) * ra + 4 * f * (1 - f) * rm + f * (2 * f - 1) * rb
            o["pos"] = (c[0] + rad * math.cos(ang), c[1] + rad * math.sin(ang))
            o["yaw"] = a[2] + (b[2] - a[2]) * f
            o["lift"] = sg["lift"] * min(1.0, 4 * u * (1 - u) * 1.6)
            o["pitch"] = -sg["toe"] * math.sin(math.pi * u) - sg.get("off", 0.0) * (1 - smooth(u / 0.4)) + sg.get("land", 0.0) * smooth((u - 0.6) / 0.4)
            o["grounded"] = False
        elif k == "slide":
            e = 1 - (1 - u) ** sg["p"]
            o["pos"] = tuple((a + (b - a) * e)[:2])
            o["yaw"] = a[2] + (b[2] - a[2]) * smooth(min(1, u * 1.4))
        elif k == "step":
            e = smooth(u ** sg["bias"])
            p = a + (b - a) * e
            if sg["via"] is not None:                          # 半路绕一下：二次曲线正好经过 via
                m = np.array(sg["via"], float)
                cpt = 2 * m - (a[:2] + b[:2]) / 2
                q = (1 - e) ** 2 * a[:2] + 2 * e * (1 - e) * cpt + e * e * b[:2]
                p[:2] = q
            o["pos"] = (p[0], p[1])
            o["yaw"] = p[2]
            o["lift"] = sg["lift"] * math.sin(math.pi * u ** 0.9) ** 0.9
            off = -sg["off"] * (1 - smooth(u / 0.35)) if u < 0.35 else 0.0
            o["pitch"] = off - sg["toe"] * math.sin(math.pi * u) ** 1.3 + sg["land"] * smooth((u - 0.6) / 0.4)
            o["grounded"] = False
        else:
            b0, b1 = sg["blend"]
            T = sg["t1"] - sg["t0"]
            w = min(smooth((t - sg["t0"]) / b0), smooth((sg["t1"] - t) / b1))
            first = (t - sg["t0"]) < T / 2
            o["pos"] = (a[0], a[1]) if first else (b[0], b[1])
            o["yaw"] = a[2] if first else b[2]
            o["air"] = w
            o["pitch"] = -45.0 * (1 - smooth((t - sg["t0"]) / b0)) if first else -30.0 * smooth((sg["t1"] - t) / b1)
            o["grounded"] = False
        return o


# 脚：静止时脚踝在哪、脚掌中心和脚尖在哪（脚的坐标，朝 +x 踩平）
def foot_geom(rig: Rig3, sd):
    a = rig.rh[rig.i["foot_" + sd]]
    tip = rig.rt[rig.i["foot_" + sd]]
    fw = unit(np.array([tip[0] - a[0], tip[1] - a[1], 0.0]))
    ball = np.array([a[0], a[1], 0.0]) + fw * 0.115
    toe = np.array([a[0], a[1], 0.0]) + fw * 0.195
    heel = np.array([a[0], a[1], 0.0]) - fw * 0.055
    return dict(ank=a - ball, toe=toe - ball, heel=heel - ball)


# ================================================================ 一招
def plane(front=0.0, left=0.0):
    """刀在哪个斜面里转（往左转的方向为正，0 度 = 指向正前）：front = 前面比后面高多少度，left = 左边（背离镜头）比右边高多少度。"""
    a, b = math.tan(math.radians(front)), math.tan(math.radians(left))
    return unit(np.array([-a, -b, 1.0]))


def wheel(toward=0.0, fwd=0.0):
    """竖着的刀轮（画面里逆时针为正，0 度 = 指向正前，90 = 正上）：toward = 上半圈往镜头这边歪多少度，fwd = 前半圈往镜头这边歪多少度。"""
    a, b = math.tan(math.radians(toward)), math.tan(math.radians(fwd))
    return unit(np.array([-b, -1.0, -a]))


def cwheel(toward=0.0, fwd=0.0):
    """反着转的刀轮：画面里顺时针为正，0 度 = 指向正前，90 = 正下（往下劈用这个）。"""
    return -wheel(toward, fwd)


class Move:
    """一招：给胯、躯干、刀、手、脚各排一条时间线，build() 出每个 tick 的全身。时间线的写法见 Curve。"""

    # 各部分比胯晚几个 tick（人是一节一节带出去的）；刀和手的时间线写的就是真实时间，不再加
    LAG = dict(torso=0.8, look=-1.0)
    SIG = dict(pel=1.6, turn=1.3, torso=1.3, grip=0.8, blade=0.55)

    def __init__(self, body: Body, name, n, hits=()):
        self.b, self.r = body, body.r
        self.name, self.n, self.hits = name, int(n), list(hits)
        self.c = {}
        self.feet = {}
        self.flights = []
        self.geom = {s: foot_geom(self.r, s) for s in "RL"}
        self.stops = []
        self.br = []
        self.keys = {}
        self.set(yaw=[(0, 0.0)], lean=[(0, 0.0)], roll=[(0, 0.0)], flip=[(0, 0.0)], tilt=[(0, 0.0)], spin=[(0, 0.0)], pel=[(0, (0.0, 0.0, 0.9))],
                 torso=[(0, (0.0, 0.0, 0.0))], grip=[(0, (0.3, -0.1, -0.3))], theta=[(0, 0.0)], n=[(0, plane())],
                 look=[(0, (0.0, 0.0, 1.0))], lw=[(0, 1.0)], rw=[(0, 1.0)], neck=[(0, 0.0)],
                 elbR=[(0, 0.0)], elbL=[(0, 0.0)], legR=[(0, (0, 0, 0, 0))], legL=[(0, (0, 0, 0, 0))],
                 kneeR=[(0, 14.0)], kneeL=[(0, 14.0)], fistR=[(0, 1.0)], fistL=[(0, 1.0)], rev=[(0, 0.0)])
        self.free = {}
        self.wfree = {}
        self.palm = {}
        self.airc = {}
        self.loose = None
        self.tossed = []
        self.dpc = lambda t: np.zeros(3)
        self.rope = None
        self.crook = None
        self.edge = None
        self.peel = False                                       # True：抬脚从踩着时脚跟的角度接着抬、落脚接上落地后的角度（新招都开）

    def set(self, **kw):
        for k, v in kw.items():
            self.c[k] = Curve(v)
        return self

    def key(self, t, **kw):
        """一次写一张姿势：m.key(14, yaw=25, pel=(..), th=0, ...)。没写的通道就由前后两张自己连过去。
        值写成 ("v", 值, 速度) 可以指定穿过去的速度。"""
        for k, v in kw.items():
            k = {"th": "theta"}.get(k, k)
            if isinstance(v, tuple) and len(v) == 3 and v[0] == "v":
                self.keys.setdefault(k, []).append((t, v[1], v[2]))
            else:
                self.keys.setdefault(k, []).append((t, v))
            self.c[k] = Curve(self.keys[k])
        return self

    def yawf(self, t):
        return float(soften(self.c["yaw"], t, self.SIG["turn"]))

    def stop(self, t, hold, slope=0.10):
        """砍中顿一下：从编排里的第 t tick 起，接下来 hold 个真实 tick 里时间只走 slope 那么慢（下摆照常飘）。"""
        self.stops.append((float(t), float(hold), float(slope)))
        return self

    def breath(self, t0, t1, bend=1.6, dz=0.006, period=64.0):
        """停住的那一段还在喘气：背一鼓一收、胯一起一落。"""
        self.br.append((float(t0), float(t1), bend, dz, period))
        return self

    def _breath(self, t):
        b, z = 0.0, 0.0
        for t0, t1, bend, dz, per in self.br:
            w = smooth((t - t0) / 10.0) * smooth((t1 - t) / 10.0)
            p = math.sin(2 * math.pi * (t - t0) / per)
            b, z = b + bend * p * w, z - dz * p * w
        return b, z

    def warp(self):
        """真实 tick 到编排 tick 的对照表。"""
        out, T, q = [], 0.0, sorted(self.stops)
        while T <= self.n - 1 + 1e-6:
            out.append(T)
            sp = 1.0
            for t, hold, sl in q:
                if t <= T < t + hold * sl - 1e-9:
                    sp = sl
                elif T < t < T + 1.0:                           # 正好踩在砍中那一下上
                    sp = t - T
            T += sp
        return np.array(out)

    def real(self, t):
        """编排里的第 t tick 出现在成片的第几个 tick。"""
        return int(np.searchsorted(self.W, t - 1e-6))

    def hand_free(self, side, keys):
        """空着的手去哪（胸口坐标系）：[(tick, 手腕位置, 指尖方向, 掌心方向)]。"""
        self.free[side] = (Curve([(k[0], k[1]) for k in keys]), Curve([(k[0], k[2]) for k in keys]), Curve([(k[0], k[3]) for k in keys]))

    def hand_world(self, side, keys, w):
        """空着的手按世界坐标走（撑地）：keys = [(tick, 手腕位置, 指尖方向, 掌心方向)]，w = [(tick, 0..1)] 多大程度听它的。"""
        self.wfree[side] = (Curve([(k[0], k[1]) for k in keys]), Curve([(k[0], k[2]) for k in keys]), Curve([(k[0], k[3]) for k in keys]), Curve(w))

    def hand_blade(self, side, w, s=0.48, push=False):
        """空着的手按在刀背上（离握刀手 s 米）：w = [(tick, 0..1)]。push=True：手掌顶在刀环后头往前推。
        一招里可以写几段，时间别叠着。"""
        self.palm.setdefault(side, []).append((Curve(w), s, push))

    def hold_edge(self, slow=2.5):
        """刀走得慢（每 tick 不到 slow 度）的时候，刃保持上一次用力砍的朝向。不开的话，刀一停刃就转到侧面，看着只剩一条线。
        所有姿势写完再调。"""
        th = self.c["theta"]
        ts = np.arange(-4.0, self.n + 4.0, 0.5)
        om = np.array([(th(t + 0.5) - th(t - 0.5)) for t in ts])
        big = np.where(np.abs(om) > slow)[0]
        if not len(big):
            return self
        s = np.where(om > 0, 0.0, 1.0)
        near = np.array([big[np.argmin(np.where(big <= k, k - big, 1e6 + big - k))] for k in range(len(ts))])     # 先看前面最近的一下，前面没有才看后面
        w = s[near]
        ker = np.exp(-0.5 * (np.arange(-6, 7) / 2.4) ** 2)
        w = np.convolve(np.pad(w, 6, mode="edge"), ker / ker.sum(), mode="valid")
        self.edge = lambda t: float(np.interp(t, ts, w))
        return self

    def wipe(self, t0, t1, s, up, fore, blend=(5.0, 3.0)):
        """拿左臂弯夹着刀往外抽（拭刀）：s = [(tick, 握刀手离臂弯几米)]；up / fore = [(tick, 方向)]，左大臂、左小臂各朝哪（胸口坐标系）。
        刀的方向照样由 th / n 定，握刀点自动摆到“刀正好从臂弯里过”的地方；blend = 搭上去、松开各用几个 tick。"""
        self.crook = dict(t0=float(t0), t1=float(t1), s=Curve(list(s)), up=Curve(list(up)), fore=Curve(list(fore)), blend=blend)
        return self

    def toss(self, t0, t1, knots, mid=0.40):
        """刀脱手自己转着飞：t0 离手、t1 接回手里；中间刀的重心（离握把 mid 米）在世界里走 knots = [(tick, (x, y, z)[, 速度])]，两头自己接上手；
        刀朝哪、转多快照 th / n 写的来。手里没有线，右手另外安排（rw=0 加 hand_free 或 hand_world）。一招里可以抛几次。"""
        self.tossed.append(dict(t0=float(t0), t1=float(t1), knots=list(knots), mid=mid, path=None))
        return self

    def _toss(self, t, d):
        """这一刻刀在空中的哪儿（握把）；在手里就是 None。"""
        for q in self.tossed:
            if q["t0"] < t < q["t1"]:
                if q["path"] is None:
                    def mid(u):
                        c = self.control(u, self.dpc(u))
                        return np.asarray(c["Gg"]) + np.asarray(c["dg"]) * q["mid"]
                    a, b = mid(q["t0"]), mid(q["t1"])
                    q["path"] = Curve([(q["t0"], tuple(a), tuple((a - mid(q["t0"] - 0.5)) / 0.5))] + q["knots"] + [(q["t1"], tuple(b))])
                return np.asarray(q["path"](t)) - d * q["mid"]
        return None

    def throw(self, t0, t1, knots, slack=((0, 1.0),), tail=(1.3, 18.0), flat=0.75):
        """刀脱手：t0 离手、t1 接回手里，中间刀柄（右拳那一点）在世界里走 knots = [(tick, (x, y, z)[, 速度])]，两头自己接上手。
        刀环上拴着线：刀尖永远背着手；手里握的换成线，所以 grip 照样写（两只拳头在胸前哪里拽着线）。
        slack = [(tick, 倍数)]：线比两头的直线长多少（1 = 绷直）；tail = (接回来那一刻手边还剩几米线, 几个 tick 收完)；
        flat：刀面朝镜头的程度（0 = 刃顺着走的方向，侧面看只剩一条线）。"""
        self.loose = dict(t0=float(t0), t1=float(t1), knots=list(knots), slack=Curve(list(slack)), tail=tail, flat=flat, path=None)
        return self

    def _fly(self, t, G, d, e):
        """这一刻刀在外面：返回 (手里那根线的方向, (刀柄位置, 刀的方向, 刃的方向))；没甩出去返回 None。"""
        L = self.loose
        if L is None or not L["t0"] < t < L["t1"]:
            return None
        if L["path"] is None:
            L["path"] = True                                    # 先占住：算两头的手在哪时别再绕回来
            keep, self.loose = self.loose, None
            a, b = self.control(L["t0"]), self.control(L["t1"])
            a1, b1 = self.control(L["t0"] - 0.5), self.control(L["t1"] + 0.5)
            self.loose = keep
            L["ends"] = (a, b)
            L["path"] = Curve([(L["t0"], tuple(a["G"]))] + L["knots"] + [(L["t1"], tuple(b["G"]), tuple((b1["G"] - b["G"]) / 0.5))])
        P = np.asarray(L["path"](t))
        v = np.asarray(L["path"](t + 0.4)) - np.asarray(L["path"](t - 0.4))
        a, b = L["ends"]
        near = a if t < (L["t0"] + L["t1"]) / 2 else b          # 刚离手 / 快接到手的时候，朝向跟着手里那一下
        far = np.linalg.norm(P - G)
        w = smooth((far - 0.15) / 0.9)
        out = unit(P - G) if far > 0.05 else near["d"]
        D = unit(near["d"] * (1 - w) + out * w)
        edge = unit(unit(v - D * (v @ D)) * (1 - L["flat"]) - Z * L["flat"]) if np.linalg.norm(v) > 1e-6 else -Z
        edge = unit(near["e"] * (1 - w) + edge * w)
        k = min(smooth((t - L["t0"]) / 4.0), smooth((L["t1"] - t) / 4.0))
        return unit(d * (1 - k) + out * k), (P, D, edge)

    def _ropes(self):
        """线：从右拳到刀环，一串点，按重力和惯性推进（两头钉住，只许弯不许拉长）。"""
        L = self.loose
        out = [None] * len(self.frames)
        if L is None:
            return out
        n, p, q = 26, None, None
        t_end = L["t1"] + L["tail"][1]
        for k, st in enumerate(self.frames):
            t = st["t"]
            if not L["t0"] < t < t_end:
                continue
            A, B = st["Gh"], st["G"] - st["d"] * RING
            dist = np.linalg.norm(B - A)
            if t <= L["t1"]:
                length = max(0.02, dist * L["slack"](t))
            else:
                length = dist + L["tail"][0] * (1 - smooth((t - L["t1"]) / L["tail"][1]))
            if t <= L["t1"] and t > L["t1"] - 8:                # 刀飞回来比收线快：线松下来，接到手时还剩一段
                length = max(length, dist + L["tail"][0] * smooth((t - L["t1"] + 8) / 8.0))
            u = np.linspace(0, 1, n)[:, None]
            if p is None:
                p = A + (B - A) * u
                q = p.copy()
            seg = length / (n - 1)
            for _ in range(4):
                v = (p - q) * 0.975
                q = p.copy()
                p = p + v - Z * 9.8 * (TICK / 4) ** 2
                p[0], p[-1] = A, B
                for _ in range(24):
                    d = p[1:] - p[:-1]
                    m = np.linalg.norm(d, axis=1, keepdims=True)
                    ex = np.where(m > seg, (m - seg) / np.maximum(m, 1e-9), 0.0) * d * 0.5
                    p[:-1] += ex
                    p[1:] -= ex
                    p[0], p[-1] = A, B
                p[:, 2] = np.maximum(p[:, 2], 0.015)
            out[k] = p.copy()
        return out

    def hands_at(self, t, x, y, z):
        """把 t 这一张的握刀点直接按“离胯多远（世界坐标）”来摆，自动换算成胸口坐标系里的 grip。躯干的 key 要先写好。"""
        pel, R = np.asarray(self.c["pel"](t)), None
        g = lambda k: self.c[k](t)
        R = rx(g("tilt")) @ ry(g("flip")) @ rz(g("yaw")) @ ry(g("lean")) @ rx(g("roll")) @ rz(g("spin"))
        hc, Rc = self._trunk(pel, R, self.c["torso"](t))
        q = Rc.T @ (pel + np.array([x, y, z], float) - hc) + self.r.rh[self.r.i["chest"]] - CHEST_REF
        self.keys["grip"] = [k for k in self.keys.get("grip", []) if abs(k[0] - t) > 1e-6]
        self.key(t, grip=tuple(float(v) for v in q))
        return self

    def fly(self, t0, t1, h, hang=2.0):
        """腾空：t0 离地、t1 落地，重心比两头连线多抬 h 米。hang > 2 = 顶上多飘一会儿（吊威亚那种）。"""
        self.flights.append((float(t0), float(t1), float(h), float(hang)))

    # ---- 一个 tick 的控制量 ----
    def _trunk(self, pel, R, bst):
        r, i = self.r, self.r.i
        b, s, t = bst
        Rs = R @ rz(t * 0.4) @ ry(b * 0.45) @ rx(s * 0.45)
        hs = pel + R @ (r.rh[i["spine"]] - r.rh[i["hips"]])
        Rc = Rs @ rz(t * 0.6) @ ry(b * 0.55) @ rx(s * 0.55)
        hc = hs + Rs @ (r.rh[i["chest"]] - r.rh[i["spine"]])
        return hc, Rc

    def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
        c, S, r = self.c, self.SIG, self.r
        g = lambda k, s=0.0, lag=0.0: soften(c[k], t - lag, s)
        pel = np.asarray(g("pel", S["pel"])) + dpel
        R = rx(g("tilt", S["turn"])) @ ry(g("flip", S["turn"])) @ rz(g("yaw", S["turn"])) @ ry(g("lean", S["turn"])) @ rx(g("roll", S["turn"])) @ rz(g("spin", S["turn"]))
        bst = np.array(g("torso", S["torso"], self.LAG["torso"]), float)
        br = self._breath(t)
        bst[0] += br[0]
        pel = pel + Z * br[1]
        hc, Rc = self._trunk(pel, R, bst)
        G = hc + Rc @ (CHEST_REF + np.asarray(g("grip", S["grip"])) - r.rh[r.i["chest"]])
        n = unit(g("n", 1.0))
        u = unit(X - n * n[0])
        v = np.cross(n, u)
        th = g("theta", S["blade"])
        a = math.radians(th)
        d = u * math.cos(a) + v * math.sin(a)
        om = g("theta", 0.8, -0.5) - g("theta", 0.8, 0.5)
        w = 0.5 - 0.5 * math.tanh(om / 2.2)                    # 0 = 正着走，1 = 反着走
        if self.edge is not None:                               # 刀慢下来时刃别自己翻过去（见 hold_edge）
            w = self.edge(t)
        tang = np.cross(n, d)
        e = rot(d, 180.0 * w) @ tang
        out = dict(pel=pel, R=R, bend=bst[0], side=bst[1], twist=bst[2], look=tuple(g("look", 1.0, self.LAG["look"])),
                   G=G, d=d, e=e, lw=g("lw", 0.8), rw=g("rw", 0.8), neck=g("neck", 1.0), elb_R=g("elbR", 1.0), elb_L=g("elbL", 1.0),
                   fist=(g("fistR"), g("fistL")), theta=th, rev=g("rev", 0.6))
        cr = self.crook
        if cr is not None and cr["t0"] - cr["blend"][0] < t < cr["t1"] + cr["blend"][1]:
            w = smooth((t - cr["t0"] + cr["blend"][0]) / cr["blend"][0]) * smooth((cr["t1"] + cr["blend"][1] - t) / cr["blend"][1])
            uu, vv = Rc @ unit(cr["up"](t)), Rc @ unit(cr["fore"](t))
            E = hc + Rc @ (r.rh[r.i["uarm_L"]] - r.rh[r.i["chest"]]) + uu * r.L["uL"]
            C = E + unit(vv - uu) * 0.05
            G = G * (1 - w) + (C - d * cr["s"](t)) * w
            out["G"], out["crook"] = G, (E, vv, w)
        out["Gg"], out["dg"] = G, d
        fl = self._fly(t, G, d, e)
        if fl is not None:
            out["d"], out["fly"] = fl
        P = self._toss(t, d) if self.tossed else None
        if P is not None:
            out["fly"] = (P, d, e)
        for sd, key in (("R", "Rfree"), ("L", "Lfree")):
            if sd in self.free:
                p, f, q = self.free[sd]
                out[key] = (hc + Rc @ (CHEST_REF + soften(p, t, 1.0) - r.rh[r.i["chest"]]), Rc @ unit(soften(f, t, 1.0)), Rc @ unit(soften(q, t, 1.0)))
            else:
                out[key] = None
            if sd in self.wfree:
                p, f, q, w = self.wfree[sd]
                w = soften(w, t, 1.0)
                if w > 0:
                    a_ = out[key] or (p(t), f(t), q(t))
                    out[key] = (a_[0] * (1 - w) + p(t) * w, unit(a_[1] * (1 - w) + unit(f(t)) * w), unit(a_[2] * (1 - w) + unit(q(t)) * w))
            for w, s_, push in self.palm.get(sd, ()):
                w = soften(w, t, 1.0)
                if w > 0:
                    a_ = out[key]
                    P = G + d * (s_ - 0.075) + Z * 0.035
                    f1, q1 = unit(d - Z * 0.25), -Z
                    if push:                                    # 掌根对着刀环，手指朝上
                        f1, q1 = unit(Z - d * (d @ Z) + Y * 0.25), unit(d)
                        P = G - d * (RING + 0.035) - f1 * 0.05
                    out[key] = (P, f1, q1) if a_ is None else (a_[0] * (1 - w) + P * w, unit(a_[1] * (1 - w) + f1 * w), unit(a_[2] * (1 - w) + q1 * w))
        fwd = R @ X
        fwd = unit(np.array([fwd[0], fwd[1], 0.0])) if math.hypot(fwd[0], fwd[1]) > 0.2 else X
        for sd in "RL":
            f = self.feet[sd].at(t)
            ge = self.geom[sd]
            p = f["pitch"]
            sg = f["sg"]
            if sg.get("heel") is not None:
                p = min(p, -sg["heel"])
            if pitch is not None and f["kind"] in ("plant", "slide"):
                p = min(p, pitch[sd])
            Rz = rz(f["yaw"])
            Rf = Rz @ ry(-p)
            piv = ge["toe"] if p < 0 else ge["heel"]
            A = np.array([f["pos"][0], f["pos"][1], f["lift"]]) + Rz @ piv + Rf @ (ge["ank"] - piv)
            kn = g("knee" + sd, 1.0)
            ff = Rz @ X
            pole = unit(ff * 0.65 + fwd * 0.35 + Z * 0.12)
            pole = rz(kn * SIDE[sd]) @ pole
            if f["kind"] == "air" and not ground_only:
                H = pel + R @ (r.rh[r.i["thigh_" + sd]] - r.rh[r.i["hips"]])
                cv = self.airc.get((sd, sg["t0"]))
                fl, ab, kf, pf = soften(cv, t, 0.6) if cv is not None else g("leg" + sd, 1.2)
                Q = R @ rx(ab * SIDE[sd]) @ ry(-fl)
                A = H + Q @ (-Z) * r.L["t" + sd] + Q @ ry(kf) @ (-Z) * r.L["s" + sd]
                w_ = min(smooth((t - sg["t0"]) / 4.0), smooth((sg["t1"] - t) / 5.0))
                pole = unit(pole * (1 - w_) + (Q @ X) * w_)
                Rf = slerp_m(Rf, Q @ ry(kf) @ ry(pf), w_)
                if self.peel:                                   # 腾空时脚也别陷进地里：低了就提，膝盖自己多弯一点
                    low = min(float((A + Rf @ (ge[q_] - ge["ank"]))[2]) for q_ in ("toe", "heel"))
                    if low < 0.012:
                        A = A + Z * (0.012 - low)
            out["ank_" + sd], out["foot_" + sd], out["knee_" + sd] = A, Rf, pole
            out["st_" + sd] = f
        return out

    def _need_pitch(self, t, dpel):
        """踩着的脚：够不着、或者小腿往前压得太狠时，脚跟要提多少（度，负数）。"""
        out = {}
        r = self.r
        for sd in "RL":
            f = self.feet[sd].at(t)
            if f["kind"] not in ("plant", "slide"):
                out[sd] = 0.0
                continue
            best = -78.0
            for p in range(0, -79, -3):
                c = self.control(t, dpel, {sd: float(p), ("L" if sd == "R" else "R"): 0.0})
                H = c["pel"] + c["R"] @ (r.rh[r.i["thigh_" + sd]] - r.rh[r.i["hips"]])
                A = c["ank_" + sd]
                D = np.linalg.norm(A - H)
                L1, L2 = r.L["t" + sd], r.L["s" + sd]
                if D > (L1 + L2) * 0.990:
                    continue
                nv = unit(A - H)
                pole = unit(c["knee_" + sd] - nv * (c["knee_" + sd] @ nv))
                a_ = (L1 * L1 - L2 * L2 + D * D) / (2 * D)
                K = H + nv * a_ + pole * math.sqrt(max(0.0, L1 * L1 - a_ * a_))
                sh = unit(K - A)
                ff = c["foot_" + sd] @ X
                if math.degrees(math.acos(np.clip(sh @ ff, -1, 1))) < 58.0:
                    continue
                best = float(p)
                break
            out[sd] = best
        return out

    # ---- 腾空的腿 ----
    def _leg_angles(self, t, sd, prev=None):
        """按踩地的解法，这一刻这条腿相对胯是什么角度（弯、撇、膝、绷脚）。"""
        r = self.r
        c = self.control(t, self.dpc(t), ground_only=True)
        R, L1, L2 = c["R"], r.L["t" + sd], r.L["s" + sd]
        v = R.T @ (c["ank_" + sd] - c["pel"] - R @ (r.rh[r.i["thigh_" + sd]] - r.rh[r.i["hips"]]))
        D = min(np.linalg.norm(v), (L1 + L2) * 0.998)
        v = unit(v) * D
        k = 180.0 - math.degrees(math.acos(np.clip((L1 * L1 + L2 * L2 - D * D) / (2 * L1 * L2), -1, 1)))
        ab = math.degrees(math.atan2(v[1], -v[2]))
        psi = math.degrees(math.atan2(v[0], math.hypot(v[1], v[2])))
        fl = psi + math.degrees(math.atan2(L2 * math.sin(math.radians(k)), L1 + L2 * math.cos(math.radians(k))))
        Q = R @ rx(ab) @ ry(-fl) @ ry(k)
        f = Q.T @ c["foot_" + sd] @ X
        pf = math.degrees(math.atan2(-f[2], f[0]))
        out = np.array([fl, ab * SIDE[sd], k, pf])
        if prev is not None:
            out = prev + (out - prev + 180.0) % 360.0 - 180.0
        return out

    def _air_curves(self):
        for sd in "RL":
            ks = self.keys.get("leg" + sd, [])
            segs = self.feet[sd].segs
            for q, sg in enumerate(segs):
                if sg["kind"] != "air":
                    continue
                t0, t1 = sg["t0"], sg["t1"]
                a0 = self._leg_angles(t0 - 1e-3, sd)
                a0b = self._leg_angles(t0 - 1.0, sd, a0)
                a1 = self._leg_angles(t1, sd)
                a1b = self._leg_angles(t1 + 1.0, sd, a1)
                mid = [(t, v) for t, v in ((k[0], k[1]) for k in ks) if t0 + 1.5 < t < t1 - 1.5]
                self.airc[(sd, t0)] = Curve([(t0, tuple(a0), tuple(np.clip(a0 - a0b, -16, 16)))] + mid + [(t1, tuple(a1), tuple(np.clip(a1b - a1, -16, 16)))])

    # ---- 出整段 ----
    def build(self, cloth=True):
        W = self.W = self.warp()
        N = len(W)
        dp = {}                                                 # 编排整 tick 上的胯位修正（腾空时让重心走抛物线）
        self.dpc = lambda t: np.zeros(3)
        self._air_curves()
        for q in self.tossed:
            q["path"] = None

        def com_at(t, d):
            return self.b.com(self.b.solve(self.control(t, d)))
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
            for q in self.tossed:
                q["path"] = None
        need = [self._need_pitch(float(t), self.dpc(t)) for t in W]
        pit = {}
        for sd in "RL":
            a = np.array([q[sd] for q in need])
            kinds = [self.feet[sd].at(float(t))["kind"] in ("plant", "slide") for t in W]
            b = a.copy()
            for k in range(N):                                  # 先往两边各撑开 2 tick，再揉平：脚跟不会一跳
                w = [a[j] for j in range(max(0, k - 2), min(N, k + 3)) if kinds[j]]
                b[k] = min(w) if w else 0.0
            ker = np.array([1, 2, 3, 2, 1.0])
            ker /= ker.sum()
            pit[sd] = np.convolve(np.pad(b, 2, mode="edge"), ker, mode="valid")
        self.pitch = pit
        if self.peel:
            for sd in "RL":
                sgs = self.feet[sd].segs
                for q, sg in enumerate(sgs):
                    if sg["kind"] not in ("step", "orbit"):
                        continue
                    if q and sgs[q - 1]["kind"] in ("plant", "slide"):
                        sg["off"] = -float(pit[sd][max(0, int(np.searchsorted(W, sg["t0"], side="right")) - 1)])
                    if q + 1 < len(sgs) and sgs[q + 1]["kind"] in ("plant", "slide") and not sg.get("land"):
                        sg["land"] = float(pit[sd][min(N - 1, int(np.searchsorted(W, sg["t1"])))])
        cs = [self.control(float(t), self.dpc(t), {s: pit[s][k] for s in "RL"}) for k, t in enumerate(W)]
        raw = [self.b.solve(c)["pole"] for c in cs]
        ker = np.exp(-0.5 * (np.arange(-5, 6) / 1.7) ** 2)
        ker /= ker.sum()
        for sd in "RL":
            a = np.array([p[sd] for p in raw])
            a = np.stack([np.convolve(np.pad(a[:, j], 5, mode="edge"), ker, mode="valid") for j in range(3)], axis=1)
            for c, v in zip(cs, a):
                c["pole_" + sd] = unit(v)
        sk = Skirt(self.r) if cloth else None                   # cloth=False：只量骨头，不算布
        out = []
        prev = None
        for k, t in enumerate(W):
            c = cs[k]
            st = self.b.solve(c)
            st["c"], st["t"] = c, float(t)
            if sk is not None:
                if prev is None:                                # 开头让布先垂稳
                    for _ in range(40):
                        sk.step(st, st)
                sk.step(prev if prev is not None else st, st)
            out.append(st)
            prev = st
        self.frames = out
        self.rope = self._ropes()
        return out

    # ---- 自检 ----
    def check(self):
        r, i = self.r, self.r.i
        fr = self.frames
        rep = {"成片tick数": len(fr), "砍中（编排tick→成片tick）": {h: self.real(h) for h in self.hits}}
        slip = {"R": 0.0, "L": 0.0}
        for sd in "RL":
            last = None
            for k, st in enumerate(fr):
                f = st["c"]["st_" + sd]
                if f["kind"] != "plant":
                    last = None
                    continue
                ge = self.geom[sd]
                b = st["head"][i["foot_" + sd]] + st["Rw"][i["foot_" + sd]] @ ((ge["toe"] if self.pitch[sd][k] < -4 else np.zeros(3)) - ge["ank"])
                if last is not None and last[0] == f["sg"]["t0"] and last[2] == (self.pitch[sd][k] < -4):
                    slip[sd] = max(slip[sd], float(np.linalg.norm((b - last[1])[:2])) * 100)
                last = (f["sg"]["t0"], b, self.pitch[sd][k] < -4)
        rep["踩住的脚一tick最多挪_cm"] = {k: round(v, 2) for k, v in slip.items()}
        far = {k: {s: round(v * 100, 1) for s, v in st["over_leg"].items() if v > 0.004 and st["c"]["st_" + s]["kind"] != "air"}
               for k, st in enumerate(fr)}                      # 腾空那段本来就不落地，不算
        rep["腿够不着的tick_cm"] = {k: v for k, v in far.items() if v}
        rep["刀往身子让了多少_cm"] = {k: round(st["pull"] * 100, 1) for k, st in enumerate(fr) if st["pull"] > 0.03}
        tip = np.array([st["G"] + st["d"] * r.blade_tip for st in fr])
        rep["刀尖入地的tick_cm"] = {k: round(-float(p[2]) * 100, 1) for k, p in enumerate(tip) if p[2] < -0.01}
        over = []
        for k, st in enumerate(fr):
            h = i["head"]
            up = st["Rw"][h] @ Z
            brow = st["head"][h] + st["Rw"][h] @ (np.array([0.03, 0, 1.66]) - r.rh[h])
            for s in "RL":
                if (st["wrist"][s] - brow) @ up > 0.0 and up[2] > 0.3:
                    over.append(k)
                    break
        rep["手腕高过额头的tick"] = over
        # 刀有没有从自己身上穿过去
        caps = [("hips", "chest", 0.135), ("chest", "neck", 0.135), ("neck", "head", 0.075)]
        cut = {}
        for k, st in enumerate(fr):
            a, bb = st["G"] + st["d"] * 0.14, st["G"] + st["d"] * r.blade_tip
            worst = 0.0
            if st["fly"] and np.linalg.norm((st["G"] - st["Gh"])[:2]) > 0.5 and abs(st["G"][1] - st["Gh"][1]) > 0.3:
                continue                                        # 刀在外面绕：画面里从身子前后过去是正常的
            segs = [(st["head"][i[p]], st["head"][i[q]], rad) for p, q, rad in caps]
            hd = i["head"]
            segs.append((st["head"][hd], st["head"][hd] + st["Rw"][hd] @ (r.rt[hd] - r.rh[hd]), 0.085))
            for sd in "RL":
                segs.append((st["head"][i["thigh_" + sd]], st["head"][i["shin_" + sd]], 0.075))
                segs.append((st["head"][i["shin_" + sd]], st["head"][i["foot_" + sd]], 0.05))
            for p, q, rad in segs:
                dd = _segdist(a, bb, p, q)
                worst = max(worst, rad - dd)
            if worst > 0.015:
                cut[k] = round(worst * 100, 1)
        rep["刀穿过身子的tick_cm"] = cut
        jump = {}
        for nm in ("farm_R", "farm_L", "hand_R", "hand_L", "shin_R", "shin_L", "foot_R", "foot_L", "head"):
            base = "chest" if nm[0] == "f" and nm[1] == "a" or nm[0] == "h" else "hips"
            q = np.array([st["Rw"][i[base]].T @ (st["head"][i[nm]] - st["head"][i[base]]) for st in fr])
            a2 = np.linalg.norm(q[2:] - 2 * q[1:-1] + q[:-2], axis=1) * 100
            for k in np.where(a2 > 9.0)[0]:
                jump.setdefault(int(k + 1), {})[nm] = round(float(a2[k]), 1)
        rep["关节一跳的tick_cm"] = jump
        v = np.linalg.norm(np.diff(tip, axis=0), axis=1) * 60
        rep["刀尖最快_米每秒"] = round(float(v.max()), 1)
        rep["判定时刀尖_米每秒"] = {h: round(float(v[max(0, self.real(h) - 1)]), 1) for h in self.hits}
        com = np.array([self.b.com(st) for st in fr])
        rep["往前_m"] = round(float(com[-1, 0] - com[0, 0]), 2)
        self.tip, self.comp = tip, com
        return rep


def _segdist(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1 @ d1, d2 @ d2, d2 @ r
    c, b = d1 @ r, d1 @ d2
    den = a * e - b * b
    s = np.clip((b * f - c * e) / den, 0, 1) if den > 1e-9 else 0.0
    t = (b * s + f) / e
    if t < 0:
        t, s = 0.0, np.clip(-c / a, 0, 1)
    elif t > 1:
        t, s = 1.0, np.clip((b - c) / a, 0, 1)
    return float(np.linalg.norm(p1 + d1 * s - p2 - d2 * t))
