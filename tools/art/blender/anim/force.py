"""发力（12-22）：让一招看得出劲从脚底一节一节传到刀上。

用户看了五套通用技能的灰模后说：“动作可以但是有点僵硬，感觉发力过程不够明显，可能是几个关节几乎没有随着发力而活动”。
量了每个关节，再和真人的动作捕捉比（CMU 动捕库 79_01 劈柴、124_07 挥棒、135_04/07/11 前踢、旋踢、侧踢），差在三处：
  * 胯、胸、刀同一个 tick 到最快。真人是胯先到（早 2–6 tick），胸跟着，手和刀最后；踢腿是大腿早 5–7 tick，小腿最后甩出去。
  * 腰几乎不侧弯（我们 2–13 度，真人 12–43 度），背也不先弓后收。
  * 肩头只送了 2–4 厘米，蹬地那只脚的脚跟、砍中后往下沉的那一下都没有（这几样动捕的骨架量不出来，是按常识补的）。

招谱只写“第几个 tick 到什么姿势”，所有关节天然同起同停。这一层在招谱写完以后、出骨头以前，自动加上：
  错开  胯提前走，手和刀拖在后面，到砍中那一刻全部赶上（砍中那一格的姿势、位置跟招谱写的一样，不会打空）
  蓄放  砍之前胸口往反方向绷，砍过去再甩过头一点、收回来；肩头先往后收、再往前送；头跟着点一下
  蹬坐  蓄的时候胯往下、往后坐，砍出去往前顶，砍中再沉一下；后脚脚跟蹬起来
  甩腿  踢的时候大腿先到位，膝盖憋住、最后一刻弹开，弹完先收小腿；上身往反方向让
打得越重（顿帧越长），幅度越大。每一下可以自己改：s.hit(..., force=1.4) 整体加大；force=0 这一下不加；snap=(弯, 侧, 拧) 自己定胸口往哪甩。
"""
from __future__ import annotations

import math

import numpy as np

from body3 import X, Y, Z, Curve, rx, ry, rz, smooth, soften, unit


class Sampled:
    """把一条线按固定间隔记成表，取值快（控制量一秒要取上万次）。"""

    def __init__(self, t, v):
        self.t0, self.dt = float(t[0]), float(t[1] - t[0])
        self.scalar = v.ndim == 1
        self.v, self.n = v, len(v)

    def __call__(self, t):
        u = min(max((t - self.t0) / self.dt, 0.0), self.n - 1.000001)
        k = int(u)
        q = self.v[k] + (self.v[k + 1] - self.v[k]) * (u - k)
        return float(q) if self.scalar else q


def ramp(*knots):
    """过几个点的滑线（两头之外是 0）。"""
    c = Curve(list(knots))
    a, b = knots[0][0], knots[-1][0]
    return lambda t: c(t) if a < t < b else 0.0


# 各部分比招谱早几个 tick（负 = 晚）。胸口不动，当基准
LEAD = dict(hip=1.7, hand=-1.0, blade=-1.8)
# 蓄放的幅度：胸口弯 / 侧 / 拧（度），肩头（米），头（度）
CHEST = (11.0, 14.0, 12.0)
GIRDLE, NOD = 0.040, 7.0
# 蹬坐：蓄的时候沉多少、退多少，砍中往前顶多少、再沉多少（米，主角的尺寸）；脚跟蹬起来多少度
SIT, BACK, PUSH, SINK, HEEL = 0.050, 0.055, 0.035, 0.035, 34.0


class Force:
    def __init__(self, s, amount=1.0):
        self.s, self.m, self.amount = s, s.m, amount
        self.heels = {"R": [], "L": []}
        self.whip = {"R": [], "L": []}
        self.clav = {"R": [], "L": []}

    # ---- 先看清楚每一下是怎么打的 ----
    def read(self):
        s, m = self.s, self.m
        s.quick()
        hs = sorted(s.hits, key=lambda q: q["t"])
        out = []
        for j, q in enumerate(hs):
            t = q["t"]
            a = t - (hs[j - 1]["t"] if j else 0.0)
            b = (hs[j + 1]["t"] if j + 1 < len(hs) else m.n) - t
            k = m.real(t)
            st, pv = m.frames[k], m.frames[max(0, k - 1)]
            P, P0 = s.where(st, q["part"]), s.where(pv, q["part"])
            i = s.at_point(P, q)
            hc, Rc = st["chest"]
            v = P[i] - P0[i]
            sp = np.linalg.norm(v)
            r = P[i] - hc
            kick = q["part"][:4] in ("foot", "knee")
            fl = any(f[0] - 0.5 < t < f[1] + 0.5 for f in m.flights)
            pw = q.get("force")
            pw = self.amount * ((0.62 + 0.10 * q["stop"]) if pw is None else pw)
            along = 0.0
            if q["part"] in ("A", "B"):
                d = unit(P[-1] - P[0])
                along = abs(float(unit(v) @ d)) if sp > 1e-6 else 0.0
            out.append(dict(t=t, a=a, b=b, q=q, kick=kick, fly=fl, pw=pw, v=Rc.T @ unit(v), r=Rc.T @ unit(r), Rc=Rc, thrust=smooth((along - 0.62) / 0.25), st=st))
        return out

    def snap(self, h):
        """砍过去以后胸口往哪边甩：(弯, 侧, 拧)，每一项 -1 到 1。"""
        if h["q"].get("snap") is not None:
            return np.array(h["q"]["snap"], float)
        v, r = h["v"], h["r"]
        part = h["q"]["part"]
        right = part == "A" or part.endswith("R")
        sd = 1.0 if right else -1.0
        if h["kick"]:                                   # 腿往哪边抡，上身就往反方向让
            w = np.cross(r, v)
            return np.array([-0.55, -0.9 * sd, float(np.clip(-1.1 * w[2], -0.9, 0.9))])
        w = np.cross(r, v)
        cut = np.array([0.35 * abs(v[0]) + 0.9 * w[1], np.clip(2.2 * v[1] * v[2], -1, 1) + 0.35 * sd * np.sign(v[2] + 1e-9) * min(1.0, 2 * abs(v[2])), 1.1 * w[2]])
        stab = np.array([0.45, -0.25 * sd, 0.95 * sd])  # 扎：出刀那边的肩膀顶出去
        return np.clip(cut * (1 - h["thrust"]) + stab * h["thrust"], -1, 1)

    # ---- 加上去 ----
    def apply(self):
        s, m = self.s, self.m
        H = self.read()
        base = dict(m.c)
        n = m.n
        T = np.arange(-6.0, n + 8.0, 0.25)
        ends = np.array([smooth(t / 5.0) * smooth((n - 3 - t) / 6.0) for t in T])

        # 错开：平时差着，砍中那一刻对齐
        def gap(before, after):
            w = np.ones(len(T))
            for h in H:
                b0, a0 = min(before, 0.42 * h["a"]), min(after, 0.42 * h["b"])
                for k, t in enumerate(T):
                    d = t - h["t"]
                    if -b0 < d < a0:
                        w[k] = min(w[k], smooth(-d / b0) if d < 0 else smooth(d / a0))
            return w * ends * min(1.0, self.amount)
        w_hip, w_arm = gap(3.0, 4.0), gap(3.4, 5.0)
        t_hip, t_hand, t_blade = T + LEAD["hip"] * w_hip, T + LEAD["hand"] * w_arm, T + LEAD["blade"] * w_arm
        self.w_arm = Sampled(T, w_arm)
        at = lambda name, tt: np.array([base[name](t) for t in tt])

        def shift(name, tt, top):                       # 转得飞快时差得别太多：最多差 top 度
            v = at(name, T)
            return v + top * np.tanh((at(name, tt) - v) / top)
        new = {}
        for nm, top in (("yaw", 30.0), ("lean", 12.0), ("roll", 12.0)):
            new[nm] = Sampled(T, shift(nm, t_hip, top))
        for w, names in s.ARMS.items():
            grip, th, pl = names
            new[grip] = Sampled(T, at(grip, t_hand))
            new[th] = Sampled(T, shift(th, t_blade, 55.0))
            new[pl] = Sampled(T, at(pl, t_blade))

        # 蓄放：一下一条波，先往反方向绷，砍过去甩过头，再收回来
        chest, pel, nod = np.zeros((len(T), 3)), np.zeros((len(T), 3)), np.zeros(len(T))
        for h in H:
            t, pw = h["t"], h["pw"]
            if pw <= 0:
                continue
            on, pk = min(11.0, 0.92 * h["a"]), min(5.0, 0.5 * h["a"])
            of, up = min(13.0, 0.92 * h["b"]), min(2.2, 0.3 * h["b"])
            if h["kick"]:
                wv = ramp((t - on, 0.0), (t - pk, -0.65), (t + 0.5, 1.0), (t + 0.45 * of, 0.35), (t + of, 0.0))
            else:
                wv = ramp((t - on, 0.0), (t - pk, -0.95), (t + up, 1.0), (t + 0.55 * of, 0.12), (t + of, 0.0))
            sn = self.snap(h) * CHEST * pw
            q = np.array([wv(x) for x in T])
            chest += q[:, None] * sn
            nod += NOD * pw * q * (0.4 if h["kick"] else 1.0)
            self.girdle(h, on, pk, of)
            self.legs(h, on, pk, of, T, pel)
        # 胸口在世界里朝哪照招谱（加上蓄放），胯提前走的那点差由腰补上：腰就真的拧开了
        g0 = lambda k, t, sg=0.0, lag=0.0: soften(base[k], t - lag, sg)
        g1 = lambda k, t, sg=0.0, lag=0.0: soften(new.get(k, base[k]), t - lag, sg)
        S = m.SIG["turn"]
        rot_ = lambda g, t: rx(g("tilt", t, S)) @ ry(g("flip", t, S)) @ rz(g("yaw", t, S)) @ ry(g("lean", t, S)) @ rx(g("roll", t, S)) @ rz(g("spin", t, S))
        tr = lambda b: rz(b[2] * 0.4) @ ry(b[0] * 0.45) @ rx(b[1] * 0.45) @ rz(b[2] * 0.6) @ ry(b[0] * 0.55) @ rx(b[1] * 0.55)
        lag = m.LAG["torso"]
        B = np.zeros((len(T), 3))
        x = None
        for k, t in enumerate(T):
            b0 = np.array(g0("torso", t, m.SIG["torso"], lag), float)
            Q = rot_(g1, t).T @ rot_(g0, t) @ tr(b0) @ rz(chest[k, 2]) @ ry(chest[k, 0]) @ rx(chest[k, 1])
            x = b0 + chest[k] if x is None else x + (b0 + chest[k] - last)
            last = b0 + chest[k]
            for _ in range(2):
                E = tr(x)
                e = self.vee(E.T @ Q)
                J = np.stack([self.vee(E.T @ tr(x + d)) / 2.0 for d in np.eye(3) * 2.0], 1)
                x = x + np.linalg.solve(J, e)
            B[k] = np.clip(x, (-34, -34, -62), (52, 34, 62))
        new["torso"] = Sampled(T - lag, B)
        m.SIG = dict(m.SIG, torso=0.5)
        P = at("pel", T)
        new["pel"] = Sampled(T, P + pel * s.kleg)
        new["neck"] = Sampled(T, at("neck", T) + nod)
        m.c.update(new)

    @staticmethod
    def vee(R):
        """小转动写成三个角（度）。"""
        w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / 2
        n = np.linalg.norm(w)
        a = math.atan2(n, (np.trace(R) - 1) / 2)
        return np.degrees(w * (a / n if n > 1e-9 else 1.0))

    def girdle(self, h, on, pk, of):
        """肩头：砍之前往后收，砍的时候往前送到底。"""
        t = h["t"]
        f = ramp((t - on, 0.0), (t - pk, -0.8), (t + 0.8, 1.0), (t + 0.5 * of, 0.25), (t + of, 0.0))
        part = h["q"]["part"]
        k = GIRDLE * h["pw"] * self.s.karm
        for sd in "RL":
            if h["kick"]:
                amp = -0.6 * k * h["v"]
            elif part in ("A", "B", "hilt"):
                own = (part != "B") == (sd == "R")
                amp = (1.0 if own else 0.35 if self.s.role == "twin" else 0.7) * k * h["v"]
            else:
                amp = (1.0 if part.endswith(sd) else -0.6) * k * h["v"]
            self.clav[sd].append((f, amp))

    def legs(self, h, on, pk, of, T, pel):
        s, m, t, pw = self.s, self.m, h["t"], h["pw"]
        Rc = h["Rc"]
        f = Rc @ X
        f = unit(np.array([f[0], f[1], 0.0]))
        z = (h["st"]["c"]["pel"][2] - s.hip0) / s.kleg + 0.138
        low = float(np.clip((z - 0.30) / 0.28, 0.0, 1.0))
        plant = {sd: m.feet[sd].at(t)["kind"] in ("plant", "slide") for sd in "RL"}
        if h["kick"]:
            sd = h["q"]["part"][-1]
            self.whip[sd].append((t, h["a"], h["b"], pw))
            o = "L" if sd == "R" else "R"
            if plant[o] and not h["fly"]:
                dz = ramp((t - on, 0.0), (t - pk, -SIT * 1.1), (t + 0.5, 0.025), (t + of, 0.0))
                pel[:, 2] += [dz(x) * pw * low for x in T]
                self.heels[o].append(ramp((t - pk, 0.0), (t - 0.5, 20.0 * pw), (t + 2.5, 14.0 * pw), (t + min(9.0, of), 0.0)))
            return
        if h["fly"]:
            return
        dz = ramp((t - on, 0.0), (t - pk, -SIT), (t, -0.012), (t + min(3.0, 0.4 * of), -SINK), (t + of, 0.0))
        dx = ramp((t - on, 0.0), (t - pk, -BACK), (t + 0.8, PUSH), (t + of, 0.0))
        for k, x in enumerate(T):
            pel[k] += (Z * dz(x) + f * dx(x)) * pw * low
        # 后脚蹬地：哪只脚在后面哪只蹬
        pos = {sd: np.array(m.feet[sd].at(t)["pos"]) @ f[:2] for sd in "RL"}
        back = "R" if pos["R"] < pos["L"] else "L"
        if plant[back] and abs(pos["R"] - pos["L"]) > 0.25 * s.kleg:
            self.heels[back].append(ramp((t - min(6.0, 0.6 * h["a"]), 0.0), (t - 0.8, HEEL * pw), (t + 3.0, HEEL * 0.8 * pw), (t + min(12.0, of), 0.0)))

    # ---- 出骨头时用 ----
    def late(self, t, turn=0.0, top=55.0):
        """这一刻刃晚几个 tick（直接按方向走的刃用）；turn = 它这会儿每 tick 转几度，最多落后 top 度。"""
        dt = LEAD["blade"] * self.w_arm(t)
        a = abs(dt) * turn
        return dt * (top * math.tanh(a / top) / a if a > 1e-6 else 1.0)

    def heel(self, sd, t):
        return max([f(t) for f in self.heels[sd]] + [0.0])

    def shoulder(self, sd, t):
        v = np.zeros(3)
        for f, a in self.clav[sd]:
            w = f(t)
            if w:
                v = v + a * w
        return v

    def leg(self, sd, c, t0, t1):
        """踢出去的那条腿：大腿早一点到，膝盖晚一点、最后一刻弹开；踢完先收膝盖，大腿慢慢放。"""
        H = [h for h in self.whip[sd] if t0 < h[0] < t1]
        if not H:
            return c

        def lag(t):
            th = kn = 0.0
            for h, a, b, pw in H:
                d = t - h
                p, q = min(7.0, 0.7 * a), min(8.0, 0.8 * b)
                if -p < d < 0:
                    w = smooth((d + p) / (0.45 * p)) * smooth(-d / (0.45 * p))
                    th, kn = th + 1.3 * w, kn - 2.0 * w
                elif 0 <= d < q:
                    w = smooth(d / (0.3 * q)) * smooth((q - d) / (0.6 * q))
                    th, kn = th - 1.0 * w, kn + 1.2 * w
            e = smooth((t - t0) / 3.0) * smooth((t1 - t) / 3.0)
            return th * e, kn * e

        def f(t):
            a, b = lag(t)
            u, v = np.asarray(c(t + a)), np.asarray(c(t + b))
            return np.array([u[0], u[1], v[2], v[3], *u[4:]])
        f.scalar = False
        return f
