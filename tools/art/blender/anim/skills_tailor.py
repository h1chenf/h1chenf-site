"""裁缝自己的三招（12-22，灰模，等用户点头）：圆规 / 开剪 / 谢幕。

用户 12-22：“给裁缝加一些独属于她的非常优雅利落的攻击动作，先做三个，然后我再做决定。一定要注意她的脚踝和靴子的表现”。
身段从芭蕾、花样滑冰里来（燕式旋转、大跳、屈膝礼、控腿），打法从裁缝的手艺里来：
    圆规  一只脚钉在地上当圆心，另一条腿和刃当笔，低、中、高裁三圈，越转越快、越收越细，人一停、刃甩出去
    开剪  大跳，两条腿是一把剪子，两片刃是另一把；到人跟前一起合上，剪出个口子，推着走两步，两手一分撕开
    谢幕  屈膝一礼，交叉的腿一松，人自己就转起来，一左一右两刀；膝盖提着不放，腿慢慢展到头顶，靴跟砸下来
每招从架子 N 起，落到架子 A（见 ../boss_tailor/moves_flow1.py），能接进她现在的打法。

写法和 skills5.py 一样是一个台子，但直接用她的尺寸（米），手、腿、刃都按世界方向给：
az 朝哪边（0 = 对着主角，90 = 背离镜头，-90 = 朝镜头，转过几圈就接着往上加），el 往上抬多少度。
"""
from __future__ import annotations

import math

import numpy as np

from body3 import Curve, X, Z, rot, ry, rz, smooth
from score import TailorStage, plane, unit, wheel  # noqa: F401


SIDE = {"R": -1.0, "L": 1.0}


def way(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])


def ray(az, el):
    """刃指向 (az, el)，并且正绕着人横着转：返回（在哪个斜面里转，转到多少度）。"""
    a, e = math.radians(az), math.radians(el)
    n = np.array([-math.sin(e) * math.cos(a), -math.sin(e) * math.sin(a), math.cos(e)])
    u = unit(np.array([1.0, 0, 0]) - n * n[0])
    v = np.cross(n, u)
    d = way(az, el)
    th = math.degrees(math.atan2(d @ v, d @ u))
    return tuple(n), th + 360.0 * round((az - th) / 360.0)


def swing(p):
    """大腿从垂着转到方向 p 要怎么摆：绕左右轴、前后轴各几度（一下子转到，不带拧）。抬到哪都不打结，除非正对头顶。"""
    c = np.cross(-Z, p)
    n = float(np.linalg.norm(c))
    a = math.degrees(math.atan2(n, float(-Z @ p)))
    return (a * c[0] / n, a * c[1] / n) if n > 1e-9 else (0.0, 0.0)


class Line:
    """一段时间里刃直接按方向走，不经过“在哪个斜面里、转到多少度”：转着圈又抬过头顶时，斜面的写法会打结。
    刃口跟着刀走的方向翻；停住、慢下来就保持原样。"""
    DT = 0.25

    def __init__(self, t0, t1, f, e):
        self.t0, self.t1 = float(t0), float(t1)
        T = np.linspace(self.t0, self.t1, int(round((self.t1 - self.t0) / self.DT)) + 1)
        self.dt = T[1] - T[0]
        self.D = np.array([f(t) for t in T])
        self.w = np.zeros(len(T))                       # 每 tick 转几度
        E = np.zeros_like(self.D)
        for k, d in enumerate(self.D):
            e = unit(e - d * (e @ d))
            a, b = self.D[max(0, k - 1)], self.D[min(len(T) - 1, k + 1)]
            v = (b - a) / (self.dt * (min(len(T) - 1, k + 1) - max(0, k - 1)))
            v = v - d * (v @ d)
            sp = float(np.linalg.norm(v))
            self.w[k] = math.degrees(sp)
            if sp > 0.02:
                g = math.degrees(math.atan2(np.cross(e, v) @ d, e @ v))
                e = rot(d, float(np.clip(g, -1, 1) * min(abs(g), 30.0 * self.dt * smooth((self.w[k] - 2) / 8.0)))) @ e
            E[k] = e
        self.E = E

    def __call__(self, t, late=None):
        g = lambda A, t: A[int(np.clip(round((t - self.t0) / self.dt), 0, len(A) - 1))]
        if late:
            t = t + late(t, float(g(self.w, t)))
        u = float(np.clip((t - self.t0) / self.dt, 0, len(self.D) - 1.0001))
        k = int(u)
        mix = lambda A: A[k] * (1 - (u - k)) + A[k + 1] * (u - k)
        d = unit(mix(self.D))
        e = mix(self.E)
        return d, unit(e - d * (e @ d))


class Own(TailorStage):
    """她自己的台子：尺寸不换算，手脚按世界方向摆。"""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.x0 = 0.0

    def fx(self, x):
        return x

    def fy(self, y):
        return y

    def fl(self, v):
        return v

    def ppel(self, p):
        return tuple(p)

    def pgrip(self, g):
        return tuple(float(v) for v in g)

    def follow(self, t, A):
        pass

    def make(self, name, n):
        m, stage = super().make(name, n), self
        self.rays, self.lines_ = {"R": [], "L": []}, {"R": [], "L": []}

        class M(type(m)):
            def _edges(self):
                super()._edges()
                stage.lines_ = {"R": [], "L": []}
                for sd in "RL":
                    stage.lines_[sd] = [Line(a, b, f, super(M, self)._dir(sd, a)[1]) for a, b, f in stage.rays[sd]]

            def _dir(self, sd, t):
                q = next((q for q in stage.lines_[sd] if q.t0 <= t <= q.t1), None)
                if q is None:
                    return super()._dir(sd, t)
                d, e = q(t, stage.force.late if stage.force else None)
                return d, e, np.cross(d, e)

            # 腾空的腿：引擎原来先外张再前抬，大腿抬平时会自己拧起来，这里改成一下子摆过去，再单独写往外翻多少
            def _thigh(self, sd, q):
                a = math.hypot(q[1], q[0])
                S = rot(unit(np.array([q[1] * SIDE[sd], -q[0], 0.0])), a) if a > 1e-6 else np.eye(3)
                return S @ rz(float(q[4]) if len(q) > 4 else 0.0)

            def _leg_angles(self, t, sd, prev=None):
                r, i = self.r, self.r.i
                c = self.control(t, self.dpc(t), ground_only=True)
                R = c["R"]
                H = c["pel"] + R @ (r.H[i["thigh_" + sd]] - r.H[i["hips"]])
                K, A, _, _, _ = self.b.leg(sd, H, np.array(c["ank_" + sd], float), c["knee_" + sd])
                p, q = unit(K - H), unit(A - K)
                x = np.asarray(c["knee_" + sd], float)
                x = x - unit(A - H) * (x @ unit(A - H))
                x = unit(x - p * (x @ p))
                kn = math.degrees(math.atan2(float(np.linalg.norm(np.cross(p, q))), float(p @ q)))
                Q = R.T @ np.stack([x, np.cross(-p, x), -p], 1)
                a, b = swing(-Q[:, 2])
                T = self._thigh(sd, (-b, a * SIDE[sd])).T @ Q
                f = (R @ Q @ ry(kn)).T @ c["foot_" + sd] @ X
                out = np.array([-b, a * SIDE[sd], kn, math.degrees(math.atan2(-f[2], f[0])), math.degrees(math.atan2(T[1, 0], T[0, 0]))])
                if prev is not None:
                    out = prev + (out - prev + 180) % 360 - 180
                return out
        m.__class__ = M
        return m

    def build(self, aim=True):
        """腾空的腿，刚离地、快落地那几格膝盖还听脚尖的；脚尖的朝向跟着身子一起转，转着圈抬腿时膝盖才不会先愣住再赶上去。"""
        for F in self.m.feet.values():
            def at(t, raw=F.at):
                o = raw(t)
                if o["kind"] == "air":
                    q = o["sg"]
                    o["yaw"] += self.m.yawf(t) - self.m.yawf(q["t0"] if t - q["t0"] < (q["t1"] - q["t0"]) / 2 else q["t1"])
                return o
            F.at = at
        return super().build(aim)

    def pinned(self, out, t, geom):                     # 腾空的脚离地多高，靴子那一层（boots.py）已经管了
        return out

    def aim(self, rounds=3):                            # 招是照着 1.75 米的主角编的，不用再压高矮；只让对方站到挨得着的地方
        self.refit()

    def frame(self, t):
        m = self.m
        g = lambda k: m.c[k](t)
        R = m._R(g)
        pel = np.asarray(g("pel"), float)
        return pel, R, *m._trunk(pel, R, g("torso"))

    def hand(self, t, w, az, el, r=0.66, blade=None):
        """w = A 右手、B 左手：从肩膀往 (az, el) 伸出去 r 米。blade = (az, el) 横着扫，或 (斜面, 角度) 竖着抡。身子要先摆好。"""
        sd = {"A": "R", "B": "L"}[w]
        H, i = self.r.H, self.r.i
        pel, R, hc, Rc = self.frame(t)
        S = hc + Rc @ (H[i["uarm_" + sd]] - H[i["chest"]])
        n, th = None, None
        if blade is not None:
            n, th = blade if np.ndim(blade[0]) else ray(*blade)
        self.arm(w, t, None, n, th, at=tuple((S + way(az, el) * r - pel) / self.karm))
        return self

    def leg(self, t, sd, az, el, knee=0.0, foot=18.0, turn=0.0):
        """腾空的那条腿：大腿指向 (az, el)，膝盖弯 knee 度，脚背绷 foot 度（靴子最多再绷 20），turn = 膝盖往外翻几度。身子要先摆好。"""
        _, R, _, _ = self.frame(t)
        a, b = swing(R.T @ way(az, el))
        s = {"R": -1.0, "L": 1.0}[sd]
        self.m.key(t, **{"leg" + sd: (-b, a * s, float(knee), float(foot), turn * s)})
        return self

    def rivet(self, t, az, el, r, tilt, open_, lean=0.0):
        """两片刃合成一把大剪：铆钉在两肩中间往 (az, el) 伸出去 r 米的地方，剪尖朝哪（0 正前，90 正上，-90 正下），张开 open_ 度，
        剪子整个往镜头这边歪 lean 度。身子要先摆好。"""
        H, i = self.r.H, self.r.i
        pel, R, hc, Rc = self.frame(t)
        S = hc + Rc @ ((H[i["uarm_R"]] + H[i["uarm_L"]]) / 2 - H[i["chest"]])
        self.arm("A", t, None, wheel(-lean), tilt, at=tuple((S + way(az, el) * r - pel) / self.karm))
        self.m.key(t, open=float(open_))
        return self

    # ---- 一路转着打的那一段
    def dance(self, c, keys, step=2.0):
        """每张姿势都按“相对身子正面”写，身子转到哪，手、刃、腿跟到哪。c = 圆心（踩着的那只前脚掌）的 (x, y)。
        keys = [(tick, dict)]，没写的由前后自己连：
          yaw    身子朝哪（一路累计）；写 ("v", 度, 每 tick 几度) 定转速
          o      胯离圆心 (往前, 往左, 高)
          lean roll tor look neck elbR elbL
          A B    (手往哪边, 抬多高, 伸多长, 刃朝哪边, 刃抬多高)
          R L    腾空的那条腿 (往哪边, 抬多高, 膝盖弯, 脚背绷, 膝盖往外翻)，最后一个可以不写
        往哪边：0 = 身子正面，往左为正。抬过头顶、从身下绕过去就让抬多高越过 90 / -90。"""
        ks = {}
        for t, q in keys:
            for n, v in q.items():
                ks.setdefault(n, []).append((t, v[1], v[2]) if isinstance(v, tuple) and v[0] == "v" else (t, v))
        cur = {n: Curve(v) for n, v in ks.items()}
        t0, t1 = keys[0][0], keys[-1][0]
        ts = sorted({float(t) for t, _ in keys} | set(np.arange(t0, t1, step)))
        ts = [t for j, t in enumerate(ts) if j == 0 or t - ts[j - 1] > 0.6 or any(t == k[0] for k in keys)]
        for t in ts:
            on = {n: f(t) for n, f in cur.items() if ks[n][0][0] - 1e-6 <= t <= ks[n][-1][0] + 1e-6}
            w = float(cur["yaw"](t))
            if "o" in on:
                f, l, z = on["o"]
                a = math.radians(w)
                self.k(t, pel=(c[0] + f * math.cos(a) - l * math.sin(a), c[1] + f * math.sin(a) + l * math.cos(a), z))
            self.k(t, yaw=w, **{n: (tuple(v) if np.ndim(v) else v) for n, v in on.items() if n != "yaw" and (n in self.BODY or n == "tor")})
        for t in ts:                                    # 身子先全摆好，手和腿再按它换算
            w = float(cur["yaw"](t))
            on = {n: f(t) for n, f in cur.items() if ks[n][0][0] - 1e-6 <= t <= ks[n][-1][0] + 1e-6}
            for n in "AB":
                if n in on:
                    az, el, r, baz, bel = on[n]
                    self.hand(t, n, w + az, el, r, (w + baz, bel))
            for n in "RL":
                if n in on:
                    az, el, *q = on[n]
                    self.leg(t, n, w + az, el, *q)
        for n, sd in (("A", "R"), ("B", "L")):
            if n in cur:
                self.rays[sd].append((ks[n][0][0], ks[n][-1][0], lambda t, c=cur[n]: way(float(cur["yaw"](t)) + c(t)[3], c(t)[4])))
        return self


def yuangui(s):
    """「圆规」：左脚钉住当圆心。坐低了用右腿和右刃贴地扫一圈；人放平，刃在前、靴跟在后，一圈打两下；
    收成一根针，立在脚尖上越转越快；人忽然停住，刃甩出去。"""
    c = (0.50, 0.10)
    s.ready(0)
    s.k(10, lean=14, roll=0, look=(0, 2, 1))
    s.dance(c, [
        (12, dict(yaw=-86, o=(0.05, -0.40, 1.03), lean=16, tor=(14, 6, -16), A=(-66, -12, 0.60, -92, -10), B=(84, 34, 0.56, 96, 58))),
        (20, dict(yaw=("v", -92, 1.0), o=(0.02, -0.20, 0.96), lean=18, tor=(18, 6, -24), A=(-72, -14, 0.62, -104, -14), B=(92, 44, 0.58, 108, 72))),
        (24.5, dict(R=(-66, -36, 50, 14))),
        (30, dict(yaw=("v", -58, 8.0), o=(-0.03, -0.03, 0.84), lean=26, tor=(22, 4, -14), A=(-70, -24, 0.64, -98, -24), B=(124, 30, 0.60, 138, 46), R=(-74, -30, 4, 18))),
        (38, dict(yaw=("v", 14, 16.5), o=(-0.08, 0.0, 0.75), lean=32, tor=(22, -2, 10), A=(-12, -22, 0.65, -14, -22), B=(158, 18, 0.62, 168, 26), R=(-12, -26, 0, 20))),
        (46, dict(yaw=("v", 158, 19.0), o=(-0.10, 0.0, 0.90), lean=36, tor=(22, -4, 14), A=(-6, -22, 0.62, -8, -20), B=(166, 16, 0.62, 174, 22), R=(-60, -16, 0, 20))),
        (56, dict(yaw=("v", 368, 22.0), o=(-0.12, 0.0, 1.34), lean=58, tor=(18, 0, 6), A=(-6, -24, 0.54, -8, -17), B=(170, 14, 0.62, 176, 17), R=(-172, 12, 0, 20))),
        (64, dict(yaw=("v", 540, 22.5), o=(-0.08, 0.0, 1.38), lean=64, tor=(14, 0, 4), A=(-4, -16, 0.60, -6, -12), B=(166, 10, 0.62, 172, 12), R=(-180, 7, 0, 20))),
        (71, dict(yaw=("v", 712, 27.0), o=(-0.03, 0.0, 1.50), lean=26, tor=(6, 0, 2), A=(-24, 30, 0.58, -20, 40), B=(110, 34, 0.56, 110, 44), R=(-180, -70, 70, 20))),
        (78, dict(yaw=("v", 912, 31.0), o=(0.0, 0.0, 1.58), lean=2, tor=(-6, 0, 0), A=(-34, 78, 0.60, 60, 86), B=(34, 78, 0.60, -60, 86), R=(-180, -164, 118, 20))),
        (90, dict(yaw=("v", 1290, 30.0), o=(0.02, 0.0, 1.58), lean=0, tor=(-8, 0, -6), A=(-40, 77, 0.60, 40, 85), B=(40, 76, 0.60, -40, 85), R=(-180, -160, 112, 20))),
        (95, dict(yaw=("v", 1410, 18.0), o=(0.36, 0.0, 1.42), lean=8, tor=(0, 6, -26), look=(0, 2, 1), A=(-104, 24, 0.62, -128, 40), B=(96, 20, 0.58, 110, 34))),
        (99, dict(yaw=("v", 1450, 6.0), o=(0.62, 0.0, 1.22), lean=20, tor=(10, -2, 6), look=(0, 4, 1), A=("v", (-8, -6, 0.66, -10, -8), (16, -6.5, 0, 14, -9)), B=(130, 14, 0.58, 150, 30))),
        (103, dict(yaw=("v", 1463, 1.0), o=(0.72, 0.0, 1.05), lean=24, tor=(18, -6, 22), look=(0, 6, 1), A=(14, -40, 0.60, 16, -42), B=(136, 20, 0.58, 156, 36))),
    ])
    s.ready(113, 1.22, 1440)
    s.foot("L").plant(16).pivot(97, 0.0, heel=22).plant(102, yaw=1490)
    s.foot("R").plant(18).air(98, 1.84, -0.10, 1440)
    s.foe((0, 2.0), (38, 2.0), (56, 2.06), (64, 2.15), (80, 2.6), (99, 2.8), (120, 3.4))
    s.hit(38, "A", at=0.25, react="trip", push=0.1)
    s.hit(56, "A", at=0.60, react="gut", push=0.1)
    s.hit(64, "foot_R", at=0.92, react="head", push=0.5)
    s.hit(99, "A", at=0.84, react="down", push=1.0, stop=5)


def kaijian(s):
    """「开剪」：两片刃在胯边合成一把大剪，大跳过去，腿在空中劈成一条线，剪口张着；落地一合，剪出个口子，
    单脚推着人滑出去（裁缝推剪子的走法），两手一分，撕开。"""
    s.ready(0)
    s.k(8, yaw=-74, lean=12, roll=0, pel=(0.04, 0, 1.06), tor=(16, 6, -22), look=(0, 2, 1))
    s.k(16, yaw=-88, lean=24, roll=-4, pel=(0.18, 0, 0.88), tor=(26, 6, -34), look=(0, 0, 1))
    s.k(22, yaw=-44, lean=18, roll=0, pel=(0.44, 0, 1.00), tor=(14, 4, -20), look=(0, 0, 1))
    s.k(26, yaw=-14, lean=2, pel=(0.86, 0, 1.40), tor=(-2, 0, -6), look=(0, 4, 1))
    s.k(35, yaw=0, lean=-4, pel=(1.46, 0, 1.54), tor=(-10, 0, 4), look=(0, 8, 1))
    s.k(44, yaw=6, lean=10, pel=(2.00, 0, 1.24), tor=(8, 0, 8), look=(0, 8, 1))
    s.k(48, yaw=10, lean=26, pel=(2.24, 0, 1.02), tor=(20, 0, 8), look=(0, 4, 1))
    s.k(57, yaw=6, lean=34, pel=(2.60, 0, 0.90), tor=(18, 0, 0), look=(0, 0, 1))
    s.k(66, yaw=-6, lean=36, pel=(2.86, 0, 0.82), tor=(28, 0, -16), look=(0, 0, 1))
    s.k(70, yaw=10, lean=10, pel=(3.00, 0, 1.08), tor=(-2, -2, 10), look=(0, 4, 1))
    s.k(75, yaw=26, lean=0, pel=(3.05, 0, 1.24), tor=(-12, -4, 28), look=(0, 4, 1))
    X = 3.02
    s.ready(90, X)
    # 大剪：铆钉离肩膀多远，朝哪，张多大
    s.rivet(8, -112, -46, 0.52, -122, 10, 26)
    s.rivet(16, -150, -34, 0.56, -166, 5, 26)
    s.rivet(21, -84, -58, 0.58, ("v", -92, 17.0), 14, 26)
    s.rivet(27, -4, -2, 0.94, 8, 84)
    s.rivet(35, 0, 4, 0.98, 2, 104)
    s.rivet(43, 0, -8, 0.96, -10, 98)
    s.rivet(48, 0, -26, 0.94, -4, 9)
    s.rivet(57, 0, -28, 0.90, 0, 12)
    s.rivet(66, 0, -30, 0.74, 6, 14)
    s.m.key(0, joint=0.0, open=10.0)
    s.m.key(2, joint=0.0)
    s.m.key(9, joint=1.0)
    s.m.key(66, joint=1.0)
    s.m.key(68.5, joint=0.0)
    # 撕开：右刃往前下按，左刃往后上扬，拉成一条斜线
    s.hand(67.5, "A", 0, -34, 0.60, (wheel(8), 1))
    s.hand(67.5, "B", 6, -30, 0.60, (wheel(-4), 12))
    s.hand(70, "A", -6, -40, 0.66, (wheel(18), ("v", -14, -10.0)))
    s.hand(70, "B", 24, -8, 0.64, (wheel(-8), ("v", 28, 20.0)))
    s.hand(75, "A", -8, -46, 0.66, (wheel(32), -50))
    s.hand(75, "B", 120, 36, 0.64, (wheel(-16), 142))
    for t, q in ((19.5, (-80, -44, 98, 10, -10)), (23, (-38, -47, 88, 14, -28)), (25.5, (-14, -38, 70, 16, -14)), (28, (0, -20, 42, 18)), (33.5, (0, 5, 2, 20)), (39, (0, 0, 0, 20)), (42.5, (0, -32, 10, 10))):
        s.leg(t, "R", *q)
    for t, q in ((30, (180, -30, 12, 20)), (35, (180, 0, 4, 20)), (41, (180, 6, 2, 20)), (49, (180, 5, 2, 20)), (56, (180, -10, 2, 20))):
        s.leg(t, "L", *q)
    s.foot("R").plant(15).air(45, 2.66, -0.10, 0).plant(47).slide(67, X + 0.62, -0.10, 0, heel=16, p=1.8).plant(120)
    s.foot("L").plant(26).air(64, X - 1.28, 0.12, 20).plant(65.5, heel=34).slide(84, X - 0.72, 0.12, 50).plant(120)
    s.fly(26, 45, 0.46, 2.4)
    s.foe((0, 3.95), (48, 3.95), (53, 4.05), (66, 4.55), (70, 4.60), (90, 5.4))
    s.hit(48, "A", at=0.60, react="snip", push=0.1, stop=5)
    s.hit(70, "B", at=0.80, react="rip", push=0.8, stop=5)


def xiemu(s):
    """「谢幕」：右脚往左脚后面一叉，屈膝到底，两片刃像翅膀一样往后上方张开；交叉的腿一松，人往右转起来，
    左刃、右刃一前一后从下往上撩；膝盖提着不放，腿慢慢展到头顶，靴跟砸下来。"""
    c = (0.50, 0.10)
    s.ready(0)
    s.dance(c, [
        (13, dict(yaw=-16, o=(-0.26, -0.02, 1.00), lean=12, tor=(8, 0, 4), look=(0, 6, 1), A=(-112, -16, 0.60, -128, 0), B=(104, -14, 0.60, 124, 2))),
        (24, dict(yaw=6, o=(-0.24, 0.05, 0.76), lean=30, tor=(26, 0, 12), look=(0, 30, 1), A=(-134, 2, 0.62, -152, 24), B=(134, 0, 0.62, 154, 24))),
        (33, dict(yaw=("v", 14, -1.0), o=(-0.20, 0.04, 0.68), lean=36, tor=(32, 0, 16), look=(0, 16, 1), A=(-140, 12, 0.62, -160, 38), B=(142, 8, 0.62, 162, 36))),
        (38, dict(yaw=("v", -34, -14.0), o=(-0.12, 0.02, 0.76), lean=30, tor=(24, 0, -4), look=(0, 0, 1), A=(-120, -18, 0.60, -124, -8), B=(124, -34, 0.62, 140, -34))),
        (43, dict(yaw=("v", -110, -16.0), o=(-0.06, 0.0, 1.02), lean=18, tor=(10, 0, -14), look=(0, 0, 1), A=(-76, -46, 0.58, -72, -42), B=(100, -26, 0.66, 110, -17), R=(-8, -34, 126, 18, 5))),
        (48, dict(yaw=("v", -188, -15.0), o=(-0.04, 0.0, 1.24), lean=12, tor=(6, 0, -8), look=(0, 0, 1), A=(-62, -50, 0.58, -62, -46), B=(84, 22, 0.62, 78, 34), R=(-32, -25, 122, 20, 24))),
        (53, dict(yaw=("v", -262, -14.0), o=(-0.02, 0.0, 1.38), lean=6, tor=(2, 0, -10), look=(0, 0, 1), A=(-94, -22, 0.66, -98, -18), B=(92, 42, 0.60, 96, 54), R=(-48, -16, 120, 20, 34))),
        (60, dict(yaw=("v", -336, -6.0), o=(0.0, 0.0, 1.46), lean=0, tor=(0, 0, 0), look=(0, 2, 1), A=(-112, 40, 0.62, -118, 50), B=(100, 40, 0.60, 104, 48), R=(-14, -4, 116, 20, 14))),
        (68, dict(yaw=("v", -360, -0.6), o=(0.02, 0.0, 1.50), lean=-4, tor=(2, 0, 0), look=(0, 6, 1), A=(-108, 6, 0.62, -116, -8), B=(104, 6, 0.62, 112, -8), R=(0, 40, 104, 20, 0))),
        (78, dict(yaw=-362, o=(0.05, 0.0, 1.54), lean=-10, tor=(4, 0, 0), look=(0, 10, 1), A=(-106, -26, 0.62, -116, -44), B=(104, -26, 0.62, 114, -44), R=(0, 66, 34, 20, 0))),
        (86.5, dict(yaw=-362, o=(0.14, 0.0, 1.57), lean=-13, tor=(4, 0, 0), look=(0, 12, 1), A=(-112, -26, 0.62, -126, -34), B=(110, -26, 0.62, 124, -34), R=(0, 80, 4, 20, 0))),
        (92, dict(yaw=-360, o=(0.46, 0.0, 1.42), lean=8, tor=(18, 0, 4), look=(0, 14, 1), A=(-96, -40, 0.62, -104, -44), B=(126, 16, 0.62, 146, 30), R=("v", (0, 13, 0, -12, 0), (0, -17, 0, 0, 0)))),
        (92.8, dict(R=("v", (0, 6, 0, -12, 0), (0, -5, 0, 0, 0)))),
        (94.6, dict(R=(-5, 0, 3, -10, 2))),
        (96.6, dict(R=(-13, -7, 28, -6, 8))),
        (98.2, dict(R=(-17, -10, 56, -4, 14))),
        (99.5, dict(yaw=-350, o=(0.66, 0.0, 1.06), lean=28, tor=(22, -2, 12), look=(0, 6, 1), A=(-46, -48, 0.60, -40, -46), B=(130, 28, 0.62, 158, 48))),
    ])
    s.ready(112, 1.22, -360)
    s.foot("L").plant(33).pivot(64, 0.0, heel=16).plant(93, heel=14).plant(127, yaw=-310)
    s.foot("R").plant(3).step(14, 0.06, 0.40, -30, lift=0.10).plant(33, heel=30).pivot(39, 0.0, heel=34).air(100.5, 1.84, -0.10, -360)
    s.foe((0, 2.0), (43, 2.0), (53, 2.1), (62, 2.3), (92, 2.3), (100, 2.4))
    s.hit(43, "B", at=0.55, react="gut", push=0.1)
    s.hit(53, "A", at=0.75, react="chest", push=0.2)
    s.hit(92, "foot_R", at=0.86, react="slam", push=0.0, stop=6)


MOVES = dict(yuangui=(yuangui, 126, "圆规"), kaijian=(kaijian, 104, "开剪"), xiemu=(xiemu, 126, "谢幕"))
SAY = dict(yuangui="一只脚钉在地上当圆心，低、中、高裁三圈，越收越细，忽然停住，刃甩出去",
           kaijian="两片刃合成一把大剪，大跳过去一合，单脚推着人滑出去，两手一分撕开",
           xiemu="屈膝一礼，转起来左右各撩一刀，腿慢慢展到头顶，靴跟砸下来")


def perform(move, power=1.0, build=True, tail=0, **k):
    """tail：收势以后再站几个 tick，人还在喘气（出短片用，免得最后几格定住不动）。"""
    f, n, _ = MOVES[move]
    tm = TIMING.get(move)
    s = Own(move, n + tail, tm and tm + [(n + tail, tm[-1][1] + tail)] * bool(tail), **k)
    s.power = power
    f(s)
    if tail:
        s.breath(s.m.keys["pel"][-1][0] - 5, n + tail + 12, bend=2.0, dz=0.012, period=66)
    if build:
        s.build()
    return s


# 快慢表：招谱第几 tick = 真实第几 tick。只把蓄势和腾空放慢一点，出手照原速
TIMING = {
    "kaijian": [(0, 0), (15, 17), (26, 28), (35, 39), (45, 50), (48, 53), (66, 71), (104, 111)],
}
