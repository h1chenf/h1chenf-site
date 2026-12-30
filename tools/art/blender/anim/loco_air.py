"""起跳、腾空、落地（12-22）。接在 loco.py 的站、走、跑上，写法一样：排通道、反解腿、推下摆。

  * 跳多高、多快是游戏里定死的（player.gd：起跳 340 像素/秒，重力 980，最快落 520），这里只管身子怎么动。
    根 = 游戏里的主角节点，按下跳的那个 tick 就往上走。身子不能跟着它凭空弹起来：头三四个 tick 脚还踩在地上，
    沉一下、把腿蹬直才离地，之后重心走抛物线，到最高点正好追上根。所以手感一点没慢，看着是蹬出去的。
  * 腾空只有两条长带子：跳（站着、走着起跳，刀在身前）和跨（跑着起跳，右腿在前、左腿在后，刀拖在身后）。
    带子按“这一刻往上 / 往下多快”取格，不管从多高落下来都对得上；快落地时脚正好在根的位置，伸着脚尖等地。
  * 从左脚蹬还是右脚蹬，剪影里分不出来，所以带子只做一份：另一只脚蹬的，接进去之前把两条腿对调（Swap）。
  * 落地：脚尖先沾地，胯接着往下沉五个 tick 才停住，再站起来 / 顺势迈出去。

坐标、单位、通道见 loco.py。"""
from __future__ import annotations

import math

import numpy as np

import loco as LO
from body3 import SIDE, X, Z, Curve, smooth
from loco import CHANNELS, IDLE_FEET, PX, TOE, Seq, climb, fade

# ================================================================ 根怎么飞（和 player.gd 一样，一个 tick 一个 tick 算）
UP, G, CAP = 340 / 60.0, 980 / 3600.0, 520 / 60.0               # 起跳、重力、最快落：像素 / tick
K_CAP = int(math.ceil((CAP + UP) / G)) + 1                       # 第几个 tick 起按最快落
APEX = UP / G + 0.5                                              # 最高点是第几个 tick
FLAT = 42                                                        # 平地上起跳：第 43 个 tick 落地，前一格是 42


def node(t):
    """按下跳以后第 t 个 tick，根比起跳的地方高多少像素。"""
    if t <= 0:
        return 0.0
    if t > K_CAP:
        return node(K_CAP) - CAP * (t - K_CAP)
    return UP * t - G * t * (t - 1) / 2


def speed_at(k):
    """第 k 格正往下多快（像素 / 秒，往上是负的）：游戏里的 velocity.y。"""
    return min(-340.0 + 980.0 / 60.0 * (k - 1), 520.0)


# ================================================================ 小工具
class Hang:
    """带子的尽头：一直往下落、姿势不变。腿按角度给。"""
    C = math.inf

    def __init__(self, man, pose, legs, v=0.0):
        self.m, self.p, self.legs, self.v = man, pose, legs, v

    def speed(self, phi):
        return self.v

    def ahead(self, phi, dt, dx):
        return phi + dt

    def pose(self, phi):
        return {k: np.array(v, float) for k, v in self.p.items()}

    def cloth(self, phi):
        return None

    def leg(self, sd, phi):
        return dict(ang=np.array(self.legs[sd], float), on=False, yaw=TOE * SIDE[sd], over=0.0, ank=np.zeros(3), ball=np.zeros(2))


class Swap:
    """同一条带子，两条腿对调（剪影一样）：换只脚蹬的起跳往这儿接。"""
    C = math.inf

    def __init__(self, s):
        self.s, self.m, self.n = s, s.m, s.n

    def __getattr__(self, k):                                   # pose、cloth、speed、rise……都用原来的
        return getattr(self.s, k)

    def leg(self, sd, t):
        o = "L" if sd == "R" else "R"
        q = dict(self.s.leg(o, t))
        q["yaw"] = TOE * SIDE[sd]
        return q


def ball_of(man, sd, g):
    """半空的一只脚：脚掌（ankle_on 里说的那个点）在根前面多远、偏里多少。"""
    ge = man.k.geom[sd]
    toe = np.asarray(g["ank"]) + g["foot"] @ (ge["toe"] - ge["ank"])
    return (toe - LO.rz(g["yaw"]) @ ge["toe"])[:2]


def lowest(man, sd, ank, foot):
    ge = man.k.geom[sd]
    return min(float((ank + foot @ (ge[p] - ge["ank"]))[2]) for p in ("toe", "heel"))


class Air(Seq):
    """根会离地的一段。zw = 胯在世界里的高度（米）随 tick 怎么变；写世界里的，脚踩着地时身子才不会跟着根飘起来。"""
    zw = None
    air = 0.88                                                  # 身边的空气上下跟着人走几成：全不跟的话，掉下来时下摆会翻到头上

    def drift(self, t):
        """空气挪到哪儿了（只管上下）。t < 0 = 上一段。"""
        z = self.zw(t) if t >= 0 else self.zw(0.0) + t * (climb(self.a, self.pa) + float(self.a.pose(self.a.ahead(self.pa, 0.0, 0.0))["pel"][2] - self.a.pose(self.a.ahead(self.pa, -1.0, -self.a.speed(self.pa)))["pel"][2]))
        return Z * self.air * (z - self.zw(0.0))

    def build(self, settle=10):
        self.cloth_kw = dict(self.cloth_kw, drift=[self.drift(-1.0)] + [self.drift(float(t)) for t in range(self.n + 1)])
        return Seq.build(self, settle)

    def pose(self, t):
        key = round(t, 4)
        if key in self.pose_c:
            return self.pose_c[key]
        p = Seq.pose(self, t)
        if self.zw is not None:
            p["pel"][2] = self.zw(t) - self.rise(t)
        return p

    def com(self, t):
        """重心在世界里多高。"""
        return float(self.m.b.com(self.raw(t))[2])

    def reach(self, sd, t, full=0.996):
        """脚按现在的安排踩着，胯最多能有多高，腿还够得着。"""
        q = self
        t = min(t, q.foot[sd].segs[0]["t1"] - 1e-3)
        lo, hi = 0.4, 1.2
        for _ in range(26):
            z = (lo + hi) / 2
            q.zw, old = (lambda u: z), q.zw
            q.pose_c.clear()
            g = q.foot[sd].at(t)
            H = q._hip(sd, t)
            q.zw = old
            L = (self.m.r.L["t" + sd] + self.m.r.L["s" + sd]) * full
            lo, hi = (z, hi) if np.linalg.norm(g["ank"] - H) < L else (lo, z)
        q.pose_c.clear()
        return lo


# ================================================================ 腾空的带子
class Flight(Air):
    """从 a（站着 / 跑到某一格）起跳，一直到按最快的速度往下落。按姿势关键点写；胯多高由重心决定：
    蹬离地以后重心走抛物线，最高点追上根，之后一直跟着根走；落地那一格脚正好在根的位置。
    push = {脚: 蹬到第几个 tick}，dip = (第几个 tick, 胯沉到多高)。legs = {脚: [(tick, 大腿, 屈膝, 绷脚), ...]}。"""

    def __init__(self, man, name, a, pa, vx, keys, legs, push, dip, n=K_CAP + 4, cloth=None, heel=-62.0):
        end = {k: v[-1][1] for k, v in keys.items()}
        end["pel"] = keys["pel"][-1][1]
        lg = {sd: (q[-1][1], 2.0, q[-1][2], q[-1][1] - q[-1][2] - q[-1][3]) for sd, q in legs.items()}
        Seq.__init__(self, man, name, n, a, pa, Hang(man, end, lg, vx * PX), 0.0, [(0, vx), (n, vx)], keys={**{k: [] for k in CHANNELS}, **keys})
        self.push, self.off_t, self.dip = push, max(push.values()), dip
        self.cloth_kw = cloth or {}
        for sd in "RL":
            f, g = self.foot[sd], a.leg(sd, pa)
            if sd in push:
                t1 = push[sd]
                f.on_a(t1, [(t1 * 0.45, min(0.0, g["ang"][3] * 0.6)), (t1, heel, -16)])
            f.off(n, [q for q in legs[sd] if q[0] > f.t + 0.8])
        self.fit()

    def rise(self, t):
        return node(t) * PX

    def ground(self, t):
        return 0.0 if t < 9 else self.rise(t) if t > 31 else -99.0

    def fit(self):
        """胯多高：先按关键点蹬到离地，再按重心走抛物线，来回算几遍对齐。"""
        a, t0, (td, zd) = self.a, self.off_t, self.dip
        z0 = float(a.pose(self.pa)["pel"][2])
        e = 0.25
        vz = (float(a.pose(a.ahead(self.pa, e, e * a.speed(self.pa)))["pel"][2]) - float(a.pose(a.ahead(self.pa, -e, -e * a.speed(self.pa)))["pel"][2])) / (2 * e)
        self.zw = Curve([(0.0, z0, vz), (td, zd, 0.0), (t0, 0.93, 0.18), (self.n, 0.93)])
        for f in self.foot.values():
            f.finish()
        zt = min(self.reach(sd, self.push[sd]) for sd in self.push)
        ts = np.arange(math.floor(t0 * 2) / 2, self.n + 0.26, 0.5)
        vt, tail = 0.19, None
        for it in range(4):
            def zw(t, v=vt, w=tail):
                if t <= t0 or w is None:
                    return float(Curve([(0.0, z0, vz), (td, zd, 0.0), (t0, zt, v), (t0 + 1, zt + v, v)])(min(t, t0 + 1)))
                return node(t) * PX + self.free - self.lag0 * max(0.0, 1 - (t - t0) / (APEX - t0)) ** 2 - w(t)
            self.zw = zw
            self.pose_c.clear()
            for f in self.foot.values():
                f.finish()
            rel = np.array([self.com(t) - zw(t) for t in ts])   # 重心比胯高多少：只看姿势
            c = LO.spline(ts, rel)
            w = lambda t, c=c: float(c(t)[0])
            q = {sd: self.foot[sd].at(float(FLAT)) for sd in "RL"}
            self.free = zw(FLAT) - min(lowest(self.m, sd, g["ank"], g["foot"]) for sd, g in q.items()) + w(FLAT)      # 落地前一格，脚尖正好在根的高度
            self.lag0 = node(t0) * PX + self.free - (zt + w(t0))
            h = 0.05
            vt = (node(t0 + h) - node(t0 - h)) / (2 * h) * PX + 2 * self.lag0 / (APEX - t0) - (w(t0 + h) - w(t0 - h)) / (2 * h)
            tail = w
        self.zw = lambda t, v=vt, w=tail: zw(t, v, w)
        self.pose_c.clear()
        for f in self.foot.values():
            f.finish()
        self.vt = vt


# ================================================================ 起跳：从走、跑、刹车、闪避落地的任何一格接进带子
class Takeoff(Air):
    """a 的 pa 那一格按了跳，n 个 tick 以后接上带子 b 的第 n 格。踩着的脚蹬到底，别的通道把差化掉。"""

    def __init__(self, man, name, a, pa, b, n, vx, T=None, cloth=None, turn_bl=0.0, accent=(), sink=0.0):
        """sink = 离地前再往下多沉多少米（跺脚起跳用）。"""
        T = T or {"*": n}
        va = a.speed(pa) / PX
        Seq.__init__(self, man, name, n, a, pa, b, float(n), [(0, va), (1.0, va + (vx - va) * 0.6), (2.5, vx), (n, vx)], inert=T, turn_bl=turn_bl, accent=accent)
        s = b.s if isinstance(b, Swap) else b
        e = 0.25
        z = lambda t: float(a.pose(a.ahead(pa, t, t * a.speed(pa)))["pel"][2])
        off = fade(z(0) - s.zw(0.0), (z(e) - z(-e)) / (2 * e) + climb(a, pa) - (s.zw(e) - s.zw(0.0)) / e, T.get("pel", T["*"]))
        dip = Curve([(0.0, 0.0, 0.0), (2.2, sink, 0.0), (7.5, 0.0, 0.0)])
        self.zw = lambda t: s.zw(t) + off(t) - dip(t)
        self.cloth_kw = cloth if cloth is not None else {k: v for k, v in s.cloth_kw.items() if k != "drift"}

    def rise(self, t):
        return node(t) * PX

    def ground(self, t):
        return 0.0 if t < 9 else -99.0

    def toe_off(self, sd, far=0.50, most=4.3, ball=None, t=1.0):
        """这只脚能蹬到第几个 tick：腿伸直了、或者甩到身后 far 米就离地。"""
        g = self.a.leg(sd, self.pa) if ball is None else dict(ball=ball, yaw=TOE * SIDE[sd])
        L = (self.m.r.L["t" + sd] + self.m.r.L["s" + sd]) * 0.997
        while t < most:
            u = t + 0.1
            H = self._hip(sd, u)
            A = self.m.k.ankle_on(sd, g["ball"], np.eye(3), g["yaw"], -58.0)
            if np.linalg.norm(A - H) > L or g["ball"][0] - self.root(u) < -far:
                break
            t = u
        return t


def under(S, a, pa, b, pb):
    """刀要补几圈，才会从身下过、不从头顶绕（同 loco.Set._down）。"""
    b0, b1 = a.pose(pa)["bl"][0], b.pose(pb)["bl"][0]
    return S._down(b1) - S._down(b0) + b0 - b1


def takeoff(S, name, a, pa, strip, lead=None, n=8, vx=0.0, both=False, stomp=None, **kw):
    """lead = 带子里右腿（在前的那条）这次由哪只脚来当。both = 两只脚一起蹬。
    stomp = (第几个 tick, 脚掌在根前面多远)：两只脚都在半空时按的跳，前面那只先跺到地上再蹬。"""
    legs = {sd: a.leg(sd, pa) for sd in "RL"}
    if lead is None:                                            # 踩着的那只蹬，另一只提膝；两只都踩着：靠后的蹬
        on = [sd for sd in "RL" if legs[sd]["on"]]
        push = min(on, key=lambda sd: legs[sd]["ball"][0]) if on else max("RL", key=lambda sd: legs[sd]["ank"][0]) if stomp else min("RL", key=lambda sd: legs[sd]["ank"][0])
        lead = "L" if push == "R" else "R"
    b = strip if lead == "R" else Swap(strip)
    s = Takeoff(S.m, name, a, pa, b, n, vx, turn_bl=under(S, a, pa, strip, float(n)), **kw)
    P = "L" if lead == "R" else "R"
    for sd in "RL":
        g, f = legs[sd], s.foot[sd]
        if g["on"]:
            if sd == P or both:
                t1 = s.toe_off(sd)
                f.on_a(t1, [(t1 * 0.45, min(0.0, g["ang"][3] * 0.6)), (t1, min(g["ang"][3], -30.0) if t1 < 1.6 else -60.0, -14)])
            else:
                f.on_a(1.0, [(1.0, min(g["ang"][3], -10) - 10, -10)])
        elif sd == P and stomp:
            t0, x = stomp
            at = np.array([s.root(t0) + x, 0.035 * SIDE[sd]])
            t1 = s.toe_off(sd, ball=at, t=t0 + 0.6)
            f.arc(t0).on(t1, at, [(t0, 4, -4), (t0 + (t1 - t0) * 0.45, -8), (t1, -60, -20)])
        f.off(n, [])
    s.lead = lead
    s.build(settle=n - 1)
    return s


# ================================================================ 落地
class Land(Air):
    """带子的第 pa 格之后落地：第 1 个 tick 根到地，脚尖沾地；胯带着往下掉的速度继续沉。zs = [(tick, 胯多高[, 速度]), ...]，结尾自动接 b。"""

    def __init__(self, man, name, n, a, pa, b, pb, vel, zs, gap=None, **kw):
        self.gap = (node(pa) - node(FLAT + 1) * 0) * PX if gap is None else gap
        self._pa, self._a = pa, a
        Seq.__init__(self, man, name, n, a, float(pa), b, pb, vel, **kw)
        e = 0.25
        z = lambda t: float(a.pose(pa + t)["pel"][2]) + a.rise(pa + t) - a.rise(pa)
        zb = lambda t: float(b.pose(self.phi_b(n + t))["pel"][2])
        self.zw = Curve([(0.0, self.gap + z(0.0), (z(0.0) - z(-e)) / e)] + [tuple(k) for k in zs] + [(float(n), zb(0.0), (zb(e) - zb(-e)) / (2 * e))])

    def rise(self, t):
        if t <= 0:
            return self.gap + self._a.rise(self._pa + t) - self._a.rise(self._pa)
        return self.gap * max(0.0, 1.0 - t)


# ================================================================ 半空掉头
class Spin(Air):
    """腾空的带子放到第 k0 格时掉头：人绕着自己转半圈，n 个 tick 转完，这中间带子照样往下放。sg = 往哪边转（1 = 背对镜头转过去，-1 = 正对镜头）。
    转完以后剪影和“镜像的带子第 k0 + n 格”一模一样（只是刀从身子这边到了那边），所以游戏里转完就换成镜像，看不出来。
    头先看过去，肩膀跟上，再到胯；转到一半手脚往里收一点，收着才转得快。
    strip 也可以是别的半空的段（往身后影穿：一边掠出去一边转）：src = (它是从哪一段, 第几格接进来的)，vel = 根怎么走（朝原来那边为正）。"""

    LEAD, TUCK = dict(look=42.0, twist=16.0), 0.30

    def __init__(self, man, name, strip, k0, n, sg, src=None, vel=None):
        self.strip, self.k0, self.sg = strip, float(k0), sg
        a, pa = src or (strip, float(k0))
        v = a.speed(pa) / PX
        Seq.__init__(self, man, name, n, a, pa, strip, float(k0 + n), vel or [(0, v), (n * 0.5, 0.0), (n, -v)], yaw=[(0, 0, 0), (n * 0.5, 96 * sg), (n, 180 * sg, 0)])
        self.world = False
        self.off_z = strip.rise(self.k0)

    def rise(self, t):
        return self.strip.rise(self.k0 + t) - self.off_z

    def ground(self, t):
        return -99.0

    def w(self, t, at=0.5):
        """转到一半最大、两头是 0 的一个包。at = 最大的时候在哪。"""
        u = min(max(t / self.n, 0.0), 1.0)
        u = u ** (math.log(0.5) / math.log(at))
        return math.sin(math.pi * u) ** 2

    def pose(self, t):
        key = round(t, 4)
        if key in self.pose_c:
            return self.pose_c[key]
        p = {k: np.array(v, float) for k, v in self.strip.pose(self.k0 + t).items()}
        p["look"][0] += self.sg * self.LEAD["look"] * self.w(t, 0.36)
        p["tor"][2] += self.sg * self.LEAD["twist"] * self.w(t, 0.42)
        w = self.w(t)
        p["armL"][0] += (20.0 - p["armL"][0]) * 0.35 * w         # 左手收到身前
        p["armL"][1] *= 1 - 0.35 * w
        p["armL"][2] += 22.0 * w
        self.pose_c[key] = p
        return p

    def foot_at(self, sd, t):
        k, a = self.m.k, np.array(self.strip.leg(sd, self.k0 + t)["ang"], float)
        w = self.w(t) * self.TUCK
        m = np.mean([self.strip.leg(q, self.k0 + t)["ang"][0] for q in "RL"])
        kn = a[2] + 14.0 * w
        a = np.array([a[0] + (m - a[0]) * w, a[1], kn, a[3] + (a[0] + (m - a[0]) * w - kn) - (a[0] - a[2])])      # 绷脚的角度不变
        yw = self.yaw(t) + TOE * SIDE[sd]
        F, H = LO.rz(self.yaw(t)), self._hip(sd, t)
        A, pole = k.leg_pos(sd, H, F, *a[:3])
        return dict(ank=A, foot=k.foot_rot(np.eye(3), yw, a[3]), pole=pole, on=False, ball=A[:2].copy(), ang=a, over=0.0, yaw=yw)

    def raw(self, t):
        legs = {sd: self.foot_at(sd, t) for sd in "RL"}
        c = self.m.control(self.pose(t), legs, self.at_root(t), self.yaw(t), False, -99.0)
        c["st"] = {q: dict(on=False, ball=legs[q]["ball"], pitch=float(legs[q]["ang"][3])) for q in "RL"}
        c["root"], c["phi"], c["over"] = self.root(t), t, {q: 0.0 for q in "RL"}
        return self.m.solve(c)

    def zw(self, t):
        return float(self.strip.pose(self.k0 + t)["pel"][2]) + self.rise(t)

    def build(self, settle=4):
        ts = range(self.n + 1)
        sts = [self.raw(float(t)) for t in ts]
        roots = [self.at_root(float(t)) for t in ts]
        s, k = self.a, self.pa
        back = -X * s.speed(k) - Z * climb(s, k)
        drift = [self.drift(-1.0)] + [self.drift(float(t)) for t in ts]
        nd = LO.simulate(self.m, sts, roots, init=(s.cloth(k - 1), roots[0] + back, s.cloth(k)), drift=drift, **{q: v for q, v in self.strip.cloth_kw.items() if q != "drift"})
        end = self.strip.cloth(self.k0 + self.n) * np.array([-1.0, -1.0, 1.0])      # 转了半圈
        for j, (st, x) in enumerate(zip(sts, roots)):
            w = LO.smooth((j - (self.n - settle)) / settle)
            nd[j] = nd[j] + (end - nd[-1]) * w if j < self.n else end
            LO.orient(self.m, st, nd[j], x)
        self.frames, self.roots, self.nodes = sts, [self.root(float(t)) for t in ts], nd
        return self


class Jumps:
    """全套起跳、腾空、落地。S = loco.Set。"""

    def __init__(self, S):
        self.S, self.m, self._made = S, S.m, {}
        self.hop, self.leap = self._hop(), self._leap()

    # ---- 腾空 ----
    WIND = dict(drag=0.062, stiff=0.020)
    WIND_RUN = dict(drag=0.070, stiff=0.018)

    def _hop(self):
        """跳：站着原地起跳。沉一下、两脚蹬直，胸口往上拔、左手往上带；最高点右膝提到胸前、左小腿收在身后；往下掉时两腿伸下去找地。"""
        s = Flight(self.m, "跳", self.S.idle, 0.0, 0.0, push=dict(R=3.9, L=3.7), dip=(1.7, 0.800), cloth=self.WIND, keys=dict(
            pel=[(1.7, (-0.012, 0, 0)), (4, (0.012, 0, 0)), (10, (0.015, 0, 0)), (21, (-0.010, 0, 0)), (32, (0.0, 0, 0)), (42, (0.005, 0, 0)), (54, (0.0, 0, 0))],
            rot=[(1.7, (0, 19, 0)), (4, (0, 9, 0)), (8, (2, 3, 0)), (14, (5, 5, 0)), (21, (6, 11, 0)), (30, (3, 9, 0)), (38, (0, 8, 0)), (46, (0, 11, 0)), (54, (0, 15, 0))],
            tor=[(1.7, (3, 0, -5)), (4, (-4, 0, -2)), (8, (-8, 0, 3)), (14, (-1, 0, -4)), (21, (5, 0, -8)), (30, (2, 0, -3)), (38, (0, 0, 0)), (46, (1, 0, 0)), (54, (3, 0, 0))],
            look=[(2, (0, 3)), (6, (0, -5)), (14, (0, 0)), (22, (0, 8)), (34, (0, 13)), (54, (0, 14))], neck=[(20, (-2,)), (54, (-3,))],
            armL=[(1.7, (-30, 17, 40, 22)), (4, (10, 20, 84, 30)), (7.5, (46, 26, 100, 24)), (14, (34, 33, 92, 26)), (21, (16, 38, 78, 26)), (30, (18, 44, 56, 14)), (40, (26, 46, 48, 8)), (54, (46, 50, 46, 6))],
            armR=[(1.7, (-28, 24, 36, 22)), (4, (-24, 22, 24, 16)), (8, (-20, 26, 26, 14)), (14, (-16, 31, 42, 26)), (21, (-14, 35, 54, 32)), (30, (-18, 38, 46, 24)), (40, (-22, 39, 38, 16)), (54, (-30, 43, 32, 10))],
            bl=[(1.7, (-40, 3)), (4, (-50, 5)), (8, (-57, 7)), (14, (-49, 8)), (21, (-35, 8)), (30, (-21, 8)), (40, (-15, 8)), (54, (-4, 9))],
            wl=[(21, (0, 0)), (54, (0, 0))], fist=[(21, (1, 0.8)), (54, (1, 0.6))]), legs=dict(
            R=[(6.0, 12, 14, 40), (10, 38, 56, 30), (15, 66, 96, 18), (21, 76, 106, 12), (26, 67, 95, 10), (32, 45, 62, 13), (37, 30, 39, 16), (42, 23, 27, 16), (54, 27, 36, 12)],
            L=[(6.0, -11, 12, 44), (10, -11, 34, 40), (15, 2, 70, 32), (21, 13, 92, 26), (26, 14, 90, 22), (32, 4, 62, 22), (37, -4, 39, 24), (42, -8, 28, 24), (54, -4, 37, 20)]))
        s.build(settle=1)
        return s

    def _leap(self):
        """跨：跑着起跳（样板从左脚踩在身下那一格起）。左脚蹬到身后，右膝往前冲；半空两条腿劈开，左手往前送稳住，刀拖在身后；右脚往前伸下去找地。
        和跑一样，胯和躯干一起往前倾，后腿到头是一条斜线；别把上身立起来，不然看着像坐在半空。"""
        s = Flight(self.m, "跨", self.S.run, 0.62, 2.5, push=dict(L=3.6), dip=(1.2, 0.792), cloth=self.WIND_RUN, keys=dict(
            pel=[(4, (-0.030, 0, 0)), (10, (-0.015, 0, 0)), (21, (-0.020, 0, 0)), (32, (-0.035, 0, 0)), (42, (-0.055, 0, 0)), (54, (-0.05, 0, 0))],
            rot=[(4, (3, 22, 0)), (9, (8, 19, 0)), (15, (9, 18, 0)), (21, (8, 18, 0)), (30, (6, 19, 0)), (38, (4, 21, -1)), (43, (4, 22, -2)), (54, (3, 20, 0))],
            tor=[(4, (-3, 0, -8)), (9, (-5, 0, -14)), (15, (-4, 0, -15)), (21, (-2, 0, -14)), (30, (0, 0, -12)), (38, (0, 0, -12)), (43, (0, 2, -12)), (54, (1, 0, -8))],
            look=[(5, (0, 9)), (14, (0, 11)), (26, (0, 13)), (38, (0, 14)), (54, (0, 15))], neck=[(5, (-10,)), (20, (-8,)), (43, (-10,)), (54, (-7,))],
            armL=[(4, (46, 16, 74, 24)), (9, (74, 20, 50, 16)), (15, (70, 26, 42, 12)), (21, (59, 32, 44, 12)), (30, (50, 34, 56, 18)), (38, (42, 26, 74, 24)), (43, (35, 18, 88, 28)), (54, (48, 40, 62, 14))],
            armR=[(4, (-34, 17, 16, -3)), (9, (-42, 21, 12, 0)), (15, (-42, 25, 12, 0)), (21, (-39, 28, 15, 0)), (30, (-33, 28, 18, 0)), (38, (-30, 22, 18, -2)), (43, (-29, 17, 17, -5)), (54, (-31, 32, 24, 0))],
            bl=[(4, (203, 9)), (9, (206, 9)), (15, (202, 9)), (21, (195, 9)), (30, (187, 9)), (38, (185, 8)), (43, (187, 7)), (54, (182, 9))],
            wl=[(9, (4, 0)), (21, (0, 0)), (54, (0, 0))], fist=[(9, (1, 0.7)), (40, (1, 0.7)), (54, (1, 0.6))]), legs=dict(
            R=[(5, 66, 92, -2), (9.5, 75, 72, -2), (15, 72, 58, 2), (21, 64, 47, 5), (28, 52, 31, 8), (35, 38, 17, 8), (42, 29, 12, 4), (54, 26, 26, 8)],
            L=[(5.6, -30, 14, 34), (9.5, -36, 26, 36), (15, -35, 42, 36), (21, -28, 56, 34), (28, -15, 70, 30), (35, -2, 84, 24), (42, 10, 95, 20), (54, 2, 58, 24)]))
        s.build(settle=1)
        return s


    # ---- 落地 ----
    SOFT = dict(drag=0.045, stiff=0.026)

    def once(self, key, make):
        if key not in self._made:
            self._made[key] = make()
        return self._made[key]

    def _foot(self, strip, k, sd):
        """带子第 k 格这只脚：脚掌在根前面多远、偏里多少、鞋底离根多高、脚底俯仰。"""
        g = strip.leg(sd, float(k))
        return ball_of(self.m, sd, g), lowest(self.m, sd, g["ank"], g["foot"]), float(g["ang"][3])

    def _hop_stand(self, deep=False):
        """跳 → 站住。脚尖先沾地，胯沉下去把劲卸掉，刀尖跟着往下一点再抬回来；右脚落的地方就是待战时站的地方。"""
        F, I = IDLE_FEET, self.S.idle
        k0 = 50 if deep else FLAT
        n, lo, z = (32, 6.0, 0.520) if deep else (25, 5.0, 0.628)
        t = lambda x: x * (1.28 if deep else 1.0)
        b, _, p = self._foot(self.hop, k0, "R")
        E = np.array([b[0] - F["R"]["ball"][0], 0.0])
        q = 1.35 if deep else 1.0
        s = Land(self.m, "重落站" if deep else "跳落站", n, self.hop, k0, I, 0.0, [(0, 0), (n, 0)],
                 [(lo, z, 0.0), (t(8.5), z + 0.045), (t(14), 0.795), (t(19), 0.872)], gap=0.105, dist=E[0] / PX, keys=dict({k: [] for k in CHANNELS}, 
            pel=[(t(5), (-0.055 * q, 0, 0)), (t(9), (-0.045 * q, 0, 0)), (t(15), (-0.005, 0, 0))],
            rot=[(t(5), (2, 23 * q, 0)), (t(8.5), (2, 23 * q, 0)), (t(14), (1, 9, 0)), (t(19), (0, 2, 0))],
            tor=[(t(5), (3 * q, 0, -4)), (t(9), (3 * q, 0, -3)), (t(15), (0, 0, 0)), (t(20), (-1.5, 0, 0))],
            look=[(t(5), (0, 5)), (t(10), (0, 2)), (t(18), (0, 0))], neck=[(t(6), (-4,)), (t(14), (-1,))],
            armL=[(t(3), (34, 46, 44, 10)), (t(6.5), (14, 34, 66, 26)), (t(11), (-6, 20, 60, 40)), (t(17), (-1, 15, 48, 44))],
            armR=[(t(3), (-20, 41, 42, 18)), (t(6.5), (-22, 32, 42, 26)), (t(11), (-16, 25, 46, 38)), (t(17), (-9, 22, 50, 44))],
            bl=[(t(2.5), (-9, 8)), (t(6.5), (-33, 7)), (t(11), (-53, 4)), (t(16), (-49, 1))], fist=[(t(6), (1, 0.9)), (t(12), (1, 1))]))
        s.cloth_kw = self.SOFT
        s.foot["R"].arc(1.0).on(n, E + F["R"]["ball"], [(1.0, p + 5, 7), (3.2, 0, 0)])
        s.foot["L"].arc(1.9).on(n, E + F["L"]["ball"], [(1.9, -34, 9), (t(5), -21, 0), (t(9), -19, 0), (t(15), 0, 0)], yaw=[(1.9, TOE), (t(13), F["L"]["yaw"], 0), (n, F["L"]["yaw"], 0)])
        s.build(settle=12)
        return s

    def _leap_stand(self):
        """跨 → 站住（半空松了方向键）。右脚前面落住，胯往下沉、往前坐到它上面，左脚从身后收上来；刀贴着地从身后甩到身前。"""
        F, I, n = IDLE_FEET, self.S.idle, 27
        b, _, p = self._foot(self.leap, FLAT, "R")
        E = np.array([b[0] - F["R"]["ball"][0], 0.0])
        s = Land(self.m, "跨落站", n, self.leap, FLAT, I, 0.0, [(0, 0), (2, 0.7), (6, 0.75), (13, 0.1), (16, 0), (n, 0)],
                 [(5.0, 0.632, 0.0), (9, 0.668), (15, 0.800), (21, 0.874)], gap=0.105, dist=E[0] / PX, turn_bl=360.0, keys=dict({k: [] for k in CHANNELS}, 
            pel=[(5, (-0.115, 0, 0)), (10, (-0.075, 0, 0)), (16, (-0.010, 0, 0))],
            rot=[(5, (4, 19, 0)), (9, (4, 17, 0)), (15, (2, 7, 0)), (21, (0, 2, 0))], tor=[(5, (1, 0, -2)), (9, (2, 0, 3)), (15, (1, 0, 2)), (21, (-1.5, 0, 0))],
            look=[(5, (0, 10)), (12, (0, 3))], neck=[(6, (-4,)), (14, (-1,))],
            armL=[(4, (30, 24, 94, 36)), (8, (14, 20, 86, 46)), (13, (-2, 17, 60, 48)), (19, (0, 15, 47, 44))],
            armR=[(4, (-38, 20, 26, 2)), (8, (-14, 24, 28, 16)), (12, (8, 25, 38, 32)), (18, (-5, 23, 50, 43))],
            bl=[(3, (196, 10)), (7, (236, 13)), (10.5, (293, 11)), (14, (322, 5)), (19, (317, 1))], fist=[(6, (1, 0.8)), (13, (1, 1))]))
        s.cloth_kw = self.SOFT
        s.foot["R"].arc(1.0).on(n, E + F["R"]["ball"], [(1.0, p, -4), (2.8, 0, 0)])
        s.foot["L"].arc(11.0, [(4.0, -0.42, 0.090, -72), (7.5, -0.25, 0.060, -44)]).on(n, E + F["L"]["ball"], [(11, -13, 4), (14.5, 0, 0)])
        s.build(settle=12)
        return s

    def _hop_walk(self):
        """跳 → 接着走：右脚落住就是走路的支撑脚，胯沉一下，左腿从身后提上来迈出去。"""
        W, F = self.S.walk, IDLE_FEET
        v = W.v / PX
        b, _, p = self._foot(self.hop, FLAT, "R")
        d = (b[0] - W.g.ball("R", 0.5)[0]) / PX
        n = int(round(d / v))
        s = Land(self.m, "跳落走", n, self.hop, FLAT, W, 0.5, [(0, v), (n, v)], [(4.2, 0.700, 0.0), (n * 0.62, 0.815)], gap=0.105, dist=d, inert={"*": n - 1, "look": 9, "bl": n - 1},
                 accent=[("rot", 1, [(0, 0), (4.5, 11.0), (n - 3, 0), (n, 0)]), ("bl", 0, [(0, 0), (5, -14.0), (n - 3, 0), (n, 0)])])
        s.cloth_kw = self.SOFT
        s.foot["R"].arc(1.0).on_b([(1.0, p + 5, 7), (3.2, 0, 0), (n * 0.5, 0, 0)], y0=b[1])
        u = n / 17.0                                            # 人还蹲着：左脚跟着人往前带，一路离地两三厘米，不按站直的关节角走（那样脚尖一直拖在地上）
        s.foot["L"].arc(n, [(3.5 * u, -0.32, 0.045, -42), (7.0 * u, -0.16, 0.030, -34), (10.5 * u, 0.08, 0.025, -16), (14.0 * u, 0.36, 0.025, 6)])
        s.build(settle=10)
        return s

    def _hop_run(self):
        """跳 → 接着跑（原地跳起来、半空按了方向）：右脚落住就往后蹬到底，左膝提起来就是跑的第一步；刀贴着地从身前甩到身后。"""
        L, v = self.S.run, self.S.run.v / PX
        b, _, p = self._foot(self.hop, FLAT, "R")
        d = (b[0] - L.g.ball("R", 0.5)[0]) / PX
        n = int(round(d / v))
        s = Land(self.m, "跳落跑", n, self.hop, FLAT, L, 0.5, [(0, v), (n, v)], [(3.8, 0.705, 0.0), (n * 0.55, 0.800)], gap=0.105, dist=d, turn_bl=-360.0,
                 inert={"*": n - 2, "look": 8, "rot": 13, "bl": n - 2, "armL": 13},
                 accent=[("rot", 1, [(0, 0), (5, 8.0), (n - 4, 0), (n, 0)]), ("bl", 1, [(0, 0), (4, 24.0), (8, 40.0), (n - 3, 0), (n, 0)])])
        s.cloth_kw = self.S.FLOW
        to = s.when(b[0] - L.g.ball("R", L.g.duty)[0])
        s.foot["R"].arc(1.0).on(to, b, [(1.0, p + 5, 7), (3.0, 0, 0), (to * 0.62, 0, 0), (to, -62, -9)]).off(n, [])
        s.foot["L"].off(n, [(n * 0.24, 4, 80, 12), (n * 0.46, 42, 101, -1), (n * 0.66, 59, 89, -9), (n * 0.84, 55, 64, -12)])
        s.build(settle=10)
        return s

    def _leap_run(self):
        """跨 → 接着跑：右脚一沾地，胯顺势沉一下就接上跑的步子，不停。"""
        L, v, n = self.S.run, self.S.run.v / PX, 11
        b, _, p = self._foot(self.leap, FLAT, "R")
        pb = (L.g.ball("R", 0.0)[0] - b[0] + n * v * PX) / L.C
        s = Land(self.m, "跨落跑", n, self.leap, FLAT, L, pb, [(0, v), (n, v)], [(3.6, 0.728, 0.0)], gap=0.105, inert={"*": n},
                 accent=[("rot", 1, [(0, 0), (4, 5.0), (n, 0)]), ("bl", 0, [(0, 0), (4, 9.0), (n, 0)]), ("armR", 0, [(0, 0), (4, 6.0), (n, 0)])])
        s.cloth_kw = L.g.g["cloth"]
        q = L.leg("R", pb)
        if q["on"]:
            s.foot["R"].arc(1.0).on_b([(1.0, p, -4), (2.6, 0, 0), (n * 0.55, 0, 0)], y0=b[1])
        else:
            to = s.when(b[0] - L.g.ball("R", L.g.duty)[0])
            s.foot["R"].arc(1.0).on(to, b, [(1.0, p, -4), (2.6, 0, 0), (to * 0.6, 0, 0), (to, -60, -8)]).off(n, [])
        s.foot["L"].off(n, [])
        s.build(settle=9)
        return s

    def _leap_walk(self):
        """跨 → 接着走：右脚前面落住，人坐下去一点再直起来，左腿收上来迈出去；刀从身后落回身前。"""
        W, v = self.S.walk, self.S.walk.v / PX
        b, _, p = self._foot(self.leap, FLAT, "R")
        d = (b[0] - W.g.ball("R", 0.5)[0]) / PX
        n = int(round(d / v))
        s = Land(self.m, "跨落走", n, self.leap, FLAT, W, 0.5, [(0, v), (n, v)], [(4.4, 0.690, 0.0), (n * 0.62, 0.815)], gap=0.105, dist=d, turn_bl=360.0,
                 inert={"*": n - 2, "look": 9, "bl": n - 1}, accent=[("rot", 1, [(0, 0), (5, 6.0), (n - 4, 0), (n, 0)]),
                                                                 ("bl", 1, [(0, 0), (6, 12.0), (n - 3, 0), (n, 0)])])
        s.cloth_kw = self.SOFT
        s.foot["R"].arc(1.0).on_b([(1.0, p, -4), (2.8, 0, 0), (n * 0.5, 0, 0)], y0=b[1])
        u = n / 21.0
        s.foot["L"].off(n, [(6.0 * u, 2, 86, 22), (10.5 * u, 18, 72, -4), (14.5 * u, 33, 48, -11), (18.0 * u, 35, 18, -6)], clear=(0.01, 0.02))
        s.build(settle=10)
        return s


    def hop_stand(self, deep=False):
        return self.once(("hop_stand", deep), lambda: self._hop_stand(deep))

    leap_stand, hop_walk, hop_run, leap_run, leap_walk = (
        (lambda f: lambda self: self.once(f, getattr(self, "_" + f)))(f) for f in ("leap_stand", "hop_walk", "hop_run", "leap_run", "leap_walk"))

    # ---- 半空掉头 ----
    SPIN_K = (6, 9, 12, 18, 24, 30, 36)                         # 带子放到第几格的时候掉头：隔六格做一个，差的那两三格看不出来；刚离地时腿收得快，密一点

    def spins(self):
        """往哪边转看刀：跳的刀在身前，正对镜头转；跨的刀拖在身后，背对镜头转。这样刀一直从镜头这一侧扫过去，看得见。"""
        return [Spin(self.m, "%s转%d" % (st.name, k), st, k, n, sg).build() for st, n, sg in ((self.hop, 8, -1), (self.leap, 9, 1)) for k in self.SPIN_K]

    # ---- 半空的影穿：闪进去、闪完接着往下落 ----
    def dash_in(self, strip, k, n=4):
        """腾空的第 k 格按了影穿：人放平，四个 tick 接进掠出去的那一格。半空里影穿不往下掉，根的高度不变。"""
        D = self.S.dodge_s
        T1 = self.DASH_AT + n
        s = Air(self.m, "%s闪%d" % (strip.name, k), n, strip, float(k), D, T1, [(0, max(strip.speed(k) / PX, 0.6)), (1, 5.4), (2, 7.4), (n, 7.0)], inert={"*": n}, turn_bl=under(self.S, strip, float(k), D, T1))
        e = 0.25
        z = lambda t: float(strip.pose(k + t)["pel"][2])
        d = lambda t: float(D.pose(self.DASH_AT + t)["pel"][2])
        off = fade(z(0.0) - d(0.0), (z(e) - z(-e) - d(e) + d(-e)) / (2 * e) + climb(strip, float(k)), n)      # 根一下子就不升不降了，身子还带着原来往上 / 往下的劲
        s.zw = lambda t: d(t) + off(t)
        s.ground = lambda t: -99.0
        s.cloth_kw = self.S.DASH
        s.air = 0.0
        for sd in "RL":
            s.foot[sd].off(n, [])
        s.build(settle=3)
        s.into = T1
        return s

    DASH_AT = 4.0                                               # 接进影穿的第 4 + 4 = 8 格：人已经掠出去、放平了

    def dash_back(self, strip, k):
        """半空里往身后影穿：一边往回掠，一边把身子拧过去（背对镜头转，刀顺势甩到身后），拧完人也放平了。"""
        n = 5
        s = Spin(self.m, "%s反闪%d" % (strip.name, k), self.dash_in(strip, k, n), 0, n, 1, (strip, float(k)), [(0, strip.speed(k) / PX), (1, -3.4), (2, -6.8), (3, -7.4), (n, -7.0)])
        s.build()
        s.into = self.DASH_AT + n
        return s

    def dash_out(self):
        """半空影穿掠完：人从放平的样子直起来，右脚往下伸，接进跨的下落那半。"""
        D, t0, n = self.S.dodge_s, 12.0, 10
        k1 = APEX + n
        s = Air(self.m, "掠落", n, D, t0, self.leap, k1, [(0, 1.5), (5, 0.4), (n, 0.0)], inert={"*": n}, turn_bl=under(self.S, D, t0, self.leap, k1))
        rise = lambda t: (node(APEX + t) - node(APEX)) * PX if t > 0 else 0.0
        s.rise = rise
        s.ground = lambda t: -99.0
        off = fade(float(D.pose(t0)["pel"][2]) - float(self.leap.pose(APEX)["pel"][2]), 0.0, n)
        s.zw = lambda t: float(self.leap.pose(APEX + t)["pel"][2]) + rise(t) + off(t)
        s.cloth_kw = dict(self.WIND_RUN)
        for sd in "RL":
            s.foot[sd].off(n, [])
        s.build(settle=8)
        return s

    # ---- 全部 ----
    RUN_Q = (0.0, 0.1, 0.2, 0.3, 0.4)                           # 从跑的哪几格起跳（另一半圈加 0.5）
    WALK_Q = (0.02, 0.18, 0.34)

    def takeoffs(self):
        """[(名字, 段)]。跑跳、站跨 → 接进跨；其余接进跳。"""
        S, out = self.S, []
        add = lambda nm, a, pa, strip, **k: out.append(takeoff(S, nm, a, pa, strip, **k))
        B = lambda s: s if hasattr(s, "frames") else (s.build(), s)[1]
        for h in (0.0, 0.5):
            for q in self.RUN_Q:
                add("跑跳%.1f" % (q + h), S.run, q + h, self.leap, vx=2.5, **(dict(stomp=(1.8, 0.27), sink=0.05) if q > 0.35 else {}))
            for q in self.WALK_Q:
                add("走跳%.2f" % (q + h), S.walk, q + h, self.hop, vx=S.walk.v / PX, both=q < 0.1)
        add("站跨", S.idle, 0.0, self.leap, lead="L", vx=2.5)
        for N in "RL":                                          # 刹车刹到一半起跳
            b = S.brake(N)
            for at in (1, 6):
                add("刹%s跳%d" % (N, at), b, float(b.land + at), self.hop, both=True)
        for nm, d, t0 in (("影穿", S.dodge_s, 15.0), ("影穿左", S.dodge_left(), 13.0)):      # 闪完刚落地就起跳
            add(nm + "跳", d, t0, self.hop, both=True)
            add(nm + "跨", d, t0, self.leap, vx=2.5, lead="L" if nm == "影穿" else "R")      # 踩在前面的那只脚蹬
        for q in (0.02, 0.18, 0.52, 0.68):                       # 跑着刚松手就跳
            b = S.brake_in(q)
            add("刹入%.2f跳" % q, b, 5.0, self.hop, both=True)
        for q in (0.02, 0.18, 0.34):                            # 走着按住跑一起跳
            add("走跨%.2f" % q, S.walk, q, self.leap, vx=2.5, lead="L" if q < 0.1 else None)     # 两只脚都踩着：前面那只蹬
        # 刚落地又跳、刚起步就跳、转过来还没跑开就跳
        add("落站跳", self.hop_stand(), 5.0, self.hop, both=True)
        add("落站跳1", self.hop_stand(), 1.0, self.hop, both=True)
        add("落站跨1", self.hop_stand(), 1.0, self.leap, vx=2.5, lead="L")
        add("落站跨", self.hop_stand(), 5.0, self.leap, vx=2.5, lead="L")
        add("重落站跳1", self.hop_stand(True), 1.0, self.hop, both=True)
        add("重落站跨", self.hop_stand(True), 7.0, self.leap, vx=2.5, lead="L")
        add("跨落站跳1", self.leap_stand(), 1.0, self.hop, both=True, sink=-0.02)
        add("跨落站跳", self.leap_stand(), 9.0, self.hop, both=True)
        add("跨落站跨", self.leap_stand(), 9.0, self.leap, vx=2.5, lead="L")
        add("跨落跑跨1", self.leap_run(), 1.0, self.leap, vx=2.5)
        add("跨落跑跨", self.leap_run(), 4.0, self.leap, vx=2.5)
        add("跳落跑跨", self.hop_run(), 5.0, self.leap, vx=2.5, lead="L")
        add("跳落走跳", self.hop_walk(), 5.0, self.hop, vx=S.walk.v / PX)
        add("起步跑跨", B(S.start_run()), 6.0, self.leap, vx=2.5)
        add("影穿接跑跨", B(S.dodge_run()), 6.0, self.leap, vx=2.5)
        for N in "RL":
            for at in (0, 3):                                   # 0 = 人刚侧过来：一边起跳一边把剩下那一半转完
                add("跑转接跑%s跨%d" % (N, at), S.turned_run2(N), float(at), self.leap, vx=2.5, lead="R" if N == "R" else "L")
        return out


if __name__ == "__main__":
    import time
    t = time.time()
    J = Jumps(LO.Set())
    for s in (J.hop, J.leap):
        print(s.name, "离地 %.1f" % s.off_t, "离地时胯 %.3f 往上 %.3f 米/tick" % (s.zw(s.off_t), s.vt), "落后根最多 %.1f 像素" % (s.lag0 / PX))
        for k in (0, 1, 2, 3, 4, 6, 8, 10, 14, 18, 21, 26, 30, 34, 38, 42, 46, 54):
            f = {sd: s.foot[sd].at(float(k)) for sd in "RL"}
            print("  %2d 根 %5.1f 胯(相对根) %.3f 世界 %.3f 重心-根 %.3f 脚底 R %+.3f L %+.3f 够不着 %.1f" % (
                k, node(k), s.pose(float(k))["pel"][2], s.zw(float(k)), s.com(float(k)) - s.rise(k), *[lowest(s.m, sd, f[sd]["ank"], f[sd]["foot"]) - s.rise(k) for sd in "RL"],
                max(f[sd]["over"] for sd in "RL") * 100))
    print("%.1f 秒" % (time.time() - t))
