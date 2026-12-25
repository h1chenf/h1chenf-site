"""整招按“力从地起”排：胯、胸、手、刀、脚各写各的线，格数直接写真实第几格（12-24）。

retime.py 是拿现成的招谱，只改每一节什么时候走，姿势走的路不变。跳起来的、整圈转身的、跪着滑的、刀脱手的招，
光改时间不够（蹬地、落地、转身的劲都要重新想），用这里的东西把姿势和时间一起写。例子见 skills_ground.py。

两种写法，可以混着用：
  1. Plan(招谱函数, 格数, 格数)   姿势还是一张张摆，每一节什么时候走到哪一张另写：
       P.at("all", (第几张, 第几格), …)                 这几节都在这一格走到这一张
       P.swing("turn", 蓄到头, 打到头, 起, 最快, 停)      一下：从停着起来，“最快”那一格最快，再停下
       P.rush("blade", 从, 到, 起, 到那一格)              只有前一半：越来越快，到的时候正是最快（出手、松手）
       s = P.stage("招名")
     组名：go 胯在哪，turn 胯朝哪，lean 往前俯，chest 胸，hand 握刀的手，blade 刀。
  2. s = blank("招名", 格数, …)   只有头尾两张站姿，中间全由下面这些写：
       spin(…)      朝哪、刀转到几度：直接写“每格转几度”的曲线。谁先快、谁先停，一眼看得出
       trunk(…)     胯和胸各写各的；“朝哪”和“往哪边歪”分开写，人一转身，歪的方向才不会跟着转走
然后写脚（s.foot("R").plant(…)…、track 照给的点走）、腾空的腿（legs）、判定（s.hit），最后三步：
     steady(s)      头端平，盯着 look 说的方向
     air_legs(s)    离地、落地那几格的腿接得上
     s.build()

排的时候要守的：
  * 重的一下从胯开始使劲到刀尖最快约 14 格，胯、胸、手依次最快；轻的补刀靠胸带着胳膊，不从胯起。
  * 人往前、往后的速度要在脚还踩着的时候攒够，腾空以后不能再加速。
  * 往后跳是前脚整只踩实了推，不提脚跟（一提，脚踝就离身子更远，腿够不着）。
要 scipy（tools/art/setup.sh 装的环境里有）。
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retime as RT                                       # noqa: E402
from body3 import Curve, SIDE, X, ry, rx, rz, smooth, unit  # noqa: E402,F401
from force import Force, Sampled                          # noqa: E402
from retime import DT, S, Source                          # noqa: E402

ALL = ("go", "turn", "lean", "chest", "hand", "blade")


# ================================================================ 快慢的形状
def pulse(a, b, c, d):
    """0 → 1 → 1 → 0：a 起、b 到、c 开始放、d 放完。"""
    up, dn = S(a, (a + b) / 2, b), S(c, (c + d) / 2, d)
    return lambda t: up(t) * (1.0 - dn(t))


def S2(a, p, b, v0=0.0, v1=0.0):
    """0 到 1 的一条线：a 开始、p 最快、b 停。同 retime.S，但两头可以不是停着的：
    v0、v1 = 那时的快慢占最快的几成（接着上一下的转劲走，不停）。"""
    L1, L2 = p - a, b - p
    area = L1 * (1 + v0) / 2 + L2 * (1 + v1) / 2

    def f(t):
        if t <= a:
            return 0.0
        if t >= b:
            return 1.0
        if t < p:
            x = t - a
            return (v0 * x + (1 - v0) * (x / 2 - L1 / (2 * math.pi) * math.sin(math.pi * x / L1))) / area
        x = t - p
        return (L1 * (1 + v0) / 2 + v1 * x + (1 - v1) * (x / 2 + L2 / (2 * math.pi) * math.sin(math.pi * x / L2))) / area
    return f


def spin(marks, om):
    """直接写转多快：om = [(格, 每格转几度)]，marks = [(格, 转到几度)]。
    照 om 积出角度，和两个 marks 之间差的那一点均匀补在中段（差得多说明 om 没写对，用 spin.off 看补了多少）。"""
    ts = np.arange(-6.0, marks[-1][0] + 12.0, DT)
    c = Curve(om)
    w = np.array([c(t) for t in ts])
    w[ts < om[0][0]], w[ts > om[-1][0]] = 0.0, 0.0
    spin.off = []
    for (ta, qa), (tb, qb) in zip(marks[:-1], marks[1:]):
        i = (ts >= ta) & (ts < tb)
        b = np.sin(np.pi * (ts[i] - ta) / (tb - ta)) ** 2
        add = (qb - qa - w[i].sum() * DT) / (b.sum() * DT)
        w[i] += add * b
        spin.off.append((ta, tb, round(float(add), 2)))
    th = np.concatenate([[0.0], np.cumsum(w)[:-1] * DT])
    return Sampled(ts, th + marks[0][1] - np.interp(marks[0][0], ts, th))


def smoothed(keys, sigma):
    """[(格, 值)] 连成的滑线，再揉一下。"""
    c = Curve(keys)
    ts = np.arange(-8.0, keys[-1][0] + 14.0, DT)
    v = np.array([np.atleast_1d(c(t)) for t in ts], float)
    if sigma > 0:
        v = gaussian_filter1d(v, sigma / DT, axis=0, mode="nearest")
    return Sampled(ts, v if v.shape[1] > 1 else v[:, 0])


# ================================================================ 写法一：姿势一张张摆，每一节各有快慢
class Plan:
    def __init__(self, fn, n0, n):
        self.src, self.n0, self.n = Source(fn, n0), n0, n
        self.mk = {g: [] for g in ALL}

    @staticmethod
    def _groups(g):
        return ALL if g == "all" else (g,) if isinstance(g, str) else g

    def at(self, g, *pts):
        for q in self._groups(g):
            self.mk[q] += [(float(a), float(b)) for a, b in pts]
        return self

    def _stroke(self, q, w, x, f, a, b):
        taus, frac, _ = self.src.progress({"lean": "chest"}.get(q, q), w, x)
        self.mk[q] += [(float(np.interp(f(t), frac, taus)), float(t)) for t in list(np.arange(a, b - 0.45, 0.5)) + [b]]

    def swing(self, g, w, x, a, p, b, v0=0.0, v1=0.0):
        for q in self._groups(g):
            self._stroke(q, w, x, S2(a, p, b, v0, v1), a, b)
        return self

    def rush(self, g, w, x, a, b):
        f = S(a, b, 2 * b - a)
        for q in self._groups(g):
            self._stroke(q, w, x, lambda t: min(1.0, 2 * f(t)), a, b)
        return self

    def clocks(self, sigma=0.75):
        mk = {}
        for g, pts in self.mk.items():
            out = []
            for a, b in sorted(pts, key=lambda p: p[1]):          # 两段接头处同一格写了两次的，留后写的；往回倒一点点的夹住
                if out and b - out[-1][1] < 0.35:
                    out[-1] = (max(a, out[-1][0]), out[-1][1])
                    continue
                if out and a < out[-1][0]:
                    if out[-1][0] - a > 0.6:
                        raise ValueError("%s 在第 %.1f 格倒着走了：从第 %.1f 张回到第 %.1f 张" % (g, b, out[-1][0], a))
                    a = out[-1][0]
                out.append((a, b))
            mk[g] = out
        ck = RT.Clocks(self.n, mk, sigma)
        ck.body = RT.body_tables(self.src, ck, ck.tt)
        return ck

    def stage(self, name, free=("chest", "hand"), sigma=0.75):
        """出台子。free = 空着的左手、右手各跟着哪一组走。"""
        ck, src = self.clocks(sigma), self.src
        s = RT.retime(src, name, self.n, ck)
        s.blade = None                                            # 刀的方向走 theta、n 两条线（抛出去的刀也用它们）
        s.steady = True
        for sd, g in zip("LR", free):
            if sd in src.m.free:
                s.m.free[sd] = tuple(Sampled(ck.tt, np.array([np.asarray(c(ck(g, t)), float) for t in ck.tt])) for c in src.m.free[sd])
        return s


# ================================================================ 写法二：每一节直接写
def blank(name, n, x1, yaw1, th1):
    """只有头尾两张站姿的台子：第 n−1 格站到 x1、朝 yaw1、刀转到 th1。别的线招里自己写。"""
    def fn(s):
        s.ready(0)
        s.ready(n - 1, x1, yaw1, th=th1)
    return Plan(fn, n, n).at("all", (0, 0), (n - 1, n - 1)).stage(name)


def _tilted(tx, ty):
    """脊柱往右歪 tx 度、往远处歪 ty 度（人朝哪另算）。"""
    a = math.hypot(tx, ty)
    return np.eye(3) if a < 1e-9 else RT.rot(np.array([-ty, tx, 0.0]) / a, a)


def trunk(s, hip, chest, hip_tilt, chest_tilt):
    """胯和胸各写各的。hip、chest = 人朝哪（度），*_tilt = 脊柱往哪边歪 (往右几度, 往远处几度)，都是格数的函数（spin、smoothed 出来的）。
    腰要弯、侧、拧多少由这里反算，超过腰的限度就夹住（最多超了多少记在 s.waist_over = (度, 第几格)）。"""
    m, tt = s.m, np.arange(-6.0, s.m.n + 8.0, DT)
    col = {k: [] for k in ("yaw", "lean", "roll", "torso")}
    x, near, worst = np.zeros(3), 0.0, (0.0, 0.0)
    for t in tt:
        R = _tilted(*hip_tilt(t)) @ rz(hip(t))
        Q = R.T @ _tilted(*chest_tilt(t)) @ rz(chest(t))
        y = math.degrees(math.atan2(R[1, 0], R[0, 0]))
        near = y = y + 360.0 * round((near - y) / 360.0)
        col["yaw"].append(y)
        col["lean"].append(-math.degrees(math.asin(float(np.clip(R[2, 0], -1, 1)))))
        col["roll"].append(math.degrees(math.atan2(R[2, 1], R[2, 2])))
        for _ in range(4):
            Ex = RT.TR(x)
            J = np.stack([Force.vee(Ex.T @ RT.TR(x + d)) / 2.0 for d in np.eye(3) * 2.0], 1)
            x = x + np.linalg.solve(J, Force.vee(Ex.T @ Q))
        b = np.clip(x, RT.LO, RT.HI)
        over = float(np.abs(x - b).max())
        if over > worst[0]:
            worst = (over, float(t))
        col["torso"].append(b)
        x = np.clip(x, RT.LO * 1.5, RT.HI * 1.5)
    s.waist_over = worst
    for k, v in col.items():
        m.c[k] = Sampled(tt, np.array(v, float))
    zero = Sampled(tt, np.zeros(len(tt)))
    for k in ("tilt", "flip", "spin"):
        m.c[k] = zero
    return s


def polar(keys, az=None):
    """[(格, (歪多少度, 往哪个方向))] → trunk 要的 [(格, (往右, 往远处))]；方向写 None 就用 az(格)（人朝哪就往哪歪）。"""
    out = []
    for t, (a, d) in keys:
        d = math.radians(az(t) if d is None else d)
        out.append((t, (a * math.cos(d), a * math.sin(d))))
    return out


# ================================================================ 脚和腿
def legs(s, sd, keys):
    """腾空时腿怎么摆：[(格, (大腿往前抬, 往外撇, 屈膝, 绷脚))]，都是相对胯的度数。"""
    s.m.keys["leg" + sd] = []
    for t, v in keys:
        s.k(t, **{"leg" + sd: v})


def track(foot, t1, pts, yaw, v0=0.0, v1=0.0, **k):
    """脚离地照给的点走：pts = [(格, x, y, 离地多高), …]，最后一个点是落地的地方。
    v0、v1 = 离地、落地那一刻在往 x 走多快（米/格）：前后接着滑的时候，不会先停一下再起步。"""
    f = foot.f
    x0, y0, t0 = f.x, f.y, f.t
    end = pts[-1]
    foot.step(t1, end[1], end[2], yaw, lift=0.01, **k)
    way = Curve([(t0, (x0, y0, 0.0), (v0, 0.0, 0.0))] + [(t, (x, y, z)) for t, x, y, z in pts[:-1]] + [(t1, (end[1], end[2], 0.0), (v1, 0.0, 0.0))])
    f.segs[-1].update(track=way, press=lambda t: float(np.clip(1.0 - way(t)[2] / 0.035, 0.0, 1.0)))      # 离地 3.5 厘米以内还绕着脚掌根立着
    if "at" not in f.__dict__:
        at0 = f.at

        def at(t):
            o = at0(t)
            sg = o["sg"]
            if "track" in sg:
                x, y, z = sg["track"](t)
                u = smooth(o["u"])
                o["pos"], o["lift"] = (float(x), float(y)), max(0.0, float(z))
                o["pitch"] = -sg["off"] * (1 - u) + sg["land"] * u - sg["toe"] * math.sin(math.pi * o["u"]) ** 1.3   # 脚掌从离地时的斜度直接走到落地时的，半路不先放平
            return o
        f.at = at
    return foot


def air_legs(s, top=30.0):
    """腾空的腿排得顺一点，写在 s.build() 前头。引擎那套有两处接不上：
      * 离地、落地那一刻腿正在怎么动，它最多认每格 16 度，转得快的时候脚会一跳；这里认到每格 top 度。
      * 两张腿的姿势之间它按大腿的角度走，膝盖一弯一伸，脚踝的路就拐来拐去；这里按“胯到脚踝那条线”走。"""
    m, r, base = s.m, s.r, s.m._air_curves

    def bend(k, sd):
        """膝弯 k 度时，大腿比“胯到脚踝那条线”多往前抬几度。"""
        L1, L2 = r.L["t" + sd], r.L["s" + sd]
        return math.degrees(math.atan2(L2 * math.sin(math.radians(k)), L1 + L2 * math.cos(math.radians(k))))

    def curves():
        base()
        for sd in "RL":
            line = lambda v: np.array([v[0] - bend(v[2], sd), v[1], v[2], v[3]])
            lim = lambda v: tuple(np.clip(v, -top, top))
            for sg in m.feet[sd].segs:
                if sg["kind"] != "air":
                    continue
                t0, t1 = sg["t0"], sg["t1"]
                a0, a1 = m._leg_angles(t0 - 1e-3, sd), m._leg_angles(t1, sd)
                b0, b1 = m._leg_angles(t0 - 1.0, sd, a0), m._leg_angles(t1 + 1.0, sd, a1)
                mid = [(k[0], tuple(line(k[1]))) for k in m.keys.get("leg" + sd, []) if t0 + 1.0 < k[0] < t1 - 1.0]
                c = Curve([(t0, tuple(line(a0)), lim(line(a0) - line(b0)))] + mid + [(t1, tuple(line(a1)), lim(line(b1) - line(a1)))])
                ts = np.append(np.arange(t0, t1, 0.25), t1)
                q = np.array([c(t) for t in ts])
                q[:, 2] = np.maximum(q[:, 2], 2.0)
                q[:, 0] += [bend(k, sd) for k in q[:, 2]]
                m.airc[(sd, t0)] = Sampled(ts, q)
    m._air_curves = curves
    return s


# ================================================================ 头和胳膊肘
def steady(s, yaw=(78.0, 78.0), pitch=(-58.0, 50.0), roll=42.0):
    """头一直端平、盯着 look 说的方向，写在 s.build() 前头。先算好头在世界里该朝哪，再拆到脖子上；脖子拧、仰、歪到头了才跟着身子走。
    （引擎自带的是拿胸口前倾多少去凑的，身子一歪一拧，头就跟着晃。）"""
    m, solve = s.m, s.m.b.solve
    i, rh = m.r.i, m.r.rh

    def soft(v, lo, hi):                                          # 快到头的时候慢慢停住，不硬撞
        k = 0.8
        if v > hi * k:
            return hi * k + (hi - hi * k) * math.tanh((v - hi * k) / (hi - hi * k))
        if v < lo * k:
            return lo * k + (lo - lo * k) * math.tanh((v - lo * k) / (lo - lo * k))
        return v

    def body(c):
        st = solve(c)
        ly, lp, w = c.get("look", (0.0, 0.0, 1.0))
        Rc = st["Rw"][i["chest"]]
        M = Rc.T @ rz(ly) @ ry(lp)
        a = math.degrees(math.atan2(M[1, 0], M[0, 0]))
        p = -math.degrees(math.asin(float(np.clip(M[2, 0], -1, 1))))
        r = math.degrees(math.atan2(M[2, 1], M[2, 2]))
        a, p, r = soft(a, -yaw[0], yaw[1]) * w, soft(p, *pitch) * w, soft(r, -roll, roll) * w
        for nm, k in (("neck", 0.45), ("head", 1.0)):
            st["Rw"][i[nm]] = Rc @ rz(a * k) @ ry(p * k) @ rx(r * k)
        st["head"][i["head"]] = st["head"][i["neck"]] + st["Rw"][i["neck"]] @ (rh[i["head"]] - rh[i["neck"]])
        return st
    m.b.solve = body
    return s


def elbows(s, want):
    """胳膊肘往哪边撇，写在 s.build() 前头：want = {"L": [(格, (前, 左, 上), 听几成), …], …}（胸前坐标，只有和肩到手那条线垂直的那一份算数）。
    没写到的格照引擎自己的。胳膊举过头、绕到身后的时候，引擎会让肘一格翻到另一边，用这个带过去。"""
    m = s.m
    P = {sd: (Curve([(k[0], k[1]) for k in ks]), Curve([(k[0], k[2]) for k in ks]), ks[0][0], ks[-1][0]) for sd, ks in want.items()}
    ctrl, solve = m.control, m.b.solve

    def control(t, *a, **k):
        out = ctrl(t, *a, **k)
        for sd, (p, w, t0, t1) in P.items():
            if t0 < t < t1:
                out["want_" + sd] = (unit(np.asarray(p(t), float)), float(w(t)))
        return out

    def body(c):
        q = {k: v for k, v in c.items() if k.startswith("want_") and "pole_" + k[5:] in c}
        if q:
            c = dict(c)
            for k, (p, w) in q.items():
                c["pole_" + k[5:]] = unit(np.asarray(c["pole_" + k[5:]]) * (1 - w) + p * w)
        return solve(c)
    m.control, m.b.solve = control, body
    return s
