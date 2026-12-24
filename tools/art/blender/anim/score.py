"""通用招谱（12-22）：一招只编一次，主角、裁缝、垂蜡檐羽，以后别的人形都能用。

三个角色的动作引擎是同一个祖宗（主角 body3.py；裁缝 ../boss_tailor/engine.py；垂蜡檐羽 ../boss2/anim/engine.py），
写法一样，差的是身材、兵器和快慢。这里在三个引擎前面各放一个“台子”（Stage），招谱只对着台子写：

    def cuzhu(s):                      # s 是谁的台子都行
        s.k(10, yaw=70, pel=(0.0, 0, 0.76), A=((0.2, -0.1, -0.3), plane(), 40), ...)
        s.foot("R").step(...)
        s.hit(10, "foot_R", at=0.30)   # 第 10 tick 右脚踢中，踢在对方身高的三成

招谱里的长度全按主角的身材写（米），台子换算：
  * 胯和脚按腿长放大，膝盖弯多少不变；手离胸口多远按胳膊长放大；角度不动。
  * 兵器分两路。A = 主兵器（主角的刀、裁缝右手那片刃、檐羽的枪），B = 副刃（只有双刃的人用，别人忽略）。
  * 快慢另有一张表（TimeMap）：BOSS 起手慢、两组之间隔开让人看得清，出手那一下和主角一样快。只改播多快，不改动作。
  * 发力（force.py）：胯先走、胸跟上、手和刀最后甩，腰拧开、肩送出去、脚蹬地，自动加在每一下上。power=0 关掉。
  * 够到目标（aim）：BOSS 比主角高，照搬会从头顶上砍过去。出伤害的那一格把胯、上身、手一起往下送一点，
    让刀真的压在对方身上，前后各几个 tick 揉进去。

坐标、角度、时间的规矩同 body3.py。
"""
from __future__ import annotations

import importlib
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from body3 import Curve, X, Y, Z, between, cwheel, plane, rot, slerp_m, smooth, unit, wheel  # noqa: E402,F401

from force import Force  # noqa: E402

HERO_H = 1.75
HERO_LEG = (0.138, 0.771)                               # 踝高加髋关节比胯低的那一点；大腿加小腿


class TimeMap:
    """快慢表：招谱走到第几 tick 时，真实时间过了几 tick。knots = [(招谱, 真实)]，中间连成一条只增不减的滑线，
    所以慢下来、快起来都是揉过去的，不会一顿一顿。动作本身（骨头走的路）一点不变，只改每一段走多快。"""

    def __init__(self, knots=((0, 0), (1, 1))):
        k = sorted(knots)
        x, y = np.array([q[0] for q in k], float), np.array([q[1] for q in k], float)
        h, d = np.diff(x), np.diff(y) / np.diff(x)
        m = np.empty(len(x))                            # 每个点的斜率：两边陡缓的调和平均（保证不会倒着走）
        m[0], m[-1] = d[0], d[-1]
        for i in range(1, len(x) - 1):
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
        self.g = np.arange(x[0], x[-1] + 0.01, 0.02)
        i = np.clip(np.searchsorted(x, self.g, side="right") - 1, 0, len(x) - 2)
        u = (self.g - x[i]) / h[i]
        self.f = (y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1))
        self.end = m[-1]

    def __call__(self, t):
        g, f = self.g, self.f
        if t > g[-1]:
            return float(f[-1] + (t - g[-1]) * self.end)
        return float(np.interp(t, g, f))

    def back(self, a):
        """真实 tick 换回招谱 tick。"""
        g, f = self.g, self.f
        if a > f[-1]:
            return float(g[-1] + (a - f[-1]) / self.end)
        return float(np.interp(a, f, g))


class Added:
    """在一条现成的时间线上再叠一层（够到目标用）。"""

    def __init__(self, base, bumps):
        self.base, self.bumps, self.scalar = base, bumps, base.scalar

    def __call__(self, t):
        v = self.base(t)
        for f, dv in self.bumps:
            w = f(t)
            if w:
                v = v + w * dv
        return v


def bump(t0, t1, t2, t3):
    """0 → 1 → 1 → 0：从 t0 起往上揉，t1 到 t2 之间全听它的，t3 收完。"""
    def f(t):
        if t <= t0 or t >= t3:
            return 0.0
        if t < t1:
            return smooth((t - t0) / (t1 - t0))
        return 1.0 if t <= t2 else smooth((t3 - t) / (t3 - t2))
    return f


class FootLine:
    """一只脚的时间线，照主角的尺寸写（写法同 body3.Feet），落到这个人的引擎里。"""

    def __init__(self, st, sd, x, y, yaw):
        self.s, self.sd = st, sd
        self.f = st.Feet(x, y, yaw)

    def _xy(self, x, y):
        s = self.s
        return (None if x is None else s.fx(x)), (None if y is None else s.fy(y))

    def _go(self, kind, t1, x=None, y=None, **k):
        for q in ("via", "center"):
            if k.get(q) is not None:
                k[q] = self._xy(*k[q])
        if k.get("lift") is not None:
            k["lift"] = self.s.fl(k["lift"])
        if k.get("r_mid") is not None:
            k["r_mid"] = self.s.fl(k["r_mid"])
        x, y = self._xy(x, y)
        a = [] if kind in ("plant", "pivot") else [x if x is not None else self.f.x]
        if y is not None:
            k["y"] = y
        getattr(self.f, kind)(t1, *a, **k)
        return self

    def plant(self, t1, **k):
        return self._go("plant", t1, **k)

    def slide(self, t1, x, y=None, yaw=None, **k):
        return self._go("slide", t1, x, y, yaw=yaw, **k)

    def step(self, t1, x, y=None, yaw=None, **k):
        k.setdefault("lift", 0.07)
        return self._go("step", t1, x, y, yaw=yaw, **k)

    def pivot(self, t1, off=0.0, **k):
        self.f.pivot(t1, off, self.s.m.yawf, **k)
        return self

    def orbit(self, t1, x, y, center, turn, yaw=None, spin=False, **k):
        """spin=True：绕的进度跟着身子转的进度走。"""
        k.setdefault("lift", 0.02)
        return self._go("orbit", t1, x, y, center=center, turn=turn, yaw=yaw, yawf=self.s.m.yawf if spin else None, **k)

    def air(self, t1, x, y=None, yaw=None, **k):
        return self._go("air", t1, x, y, yaw=yaw, **k)


class Stage:
    """一个台子 = 一个角色的引擎 + 它的身材和兵器。子类写清楚：role、kleg、karm、怎么把 A / B 写进引擎、站架长什么样。"""

    role = "two"                                        # two 一把刀两只手；twin 一手一片刃；pole 一杆长枪
    who = "hero"
    H = HERO_H                                          # 身高
    kleg = karm = 1.0
    hip0 = HERO_LEG[0]                                  # 胯在多高时两条腿的长度是零（踝高 + 髋关节比胯低多少）
    boss = False

    def __init__(self, name, n, tm=None, foe_h=HERO_H):
        self.name, self.n0 = name, n
        self.tm = tm if isinstance(tm, TimeMap) else TimeMap(tm or ((0, 0), (1, 1)))
        self.hits, self.lines, self.foe_h = [], {}, foe_h
        self.foes = []                                  # [(tick, x, y)] 对方站在哪（主角的尺寸）
        self.last = {}                                  # 每条线上一次写的值，接站架时挑最近的一圈
        self.pins, self.stakes = [], []
        self.drags = []                                 # 刀尖拖在地上的那几段（见 drag）
        self.sink, self.shift, self.dip = [], [], []    # 够到目标时叠上去的：胯往下沉、手挪、兵器尖往下压（见 aim）
        self.m = self.make(name, n)
        self.m.warp = self.warp
        self.turned = 0.0                               # 收招时朝哪（0 朝前，180 换了边）

    def warp(self):
        """成片第 k 格放的是招谱的哪一刻：照快慢表走，砍中那一下再顿几 tick。"""
        out, t, q = [], 0.0, sorted(self.m.stops)
        while t <= self.n0 - 1 + 1e-6:
            out.append(t)
            nx = self.tm.back(self.tm(t) + 1.0)
            for h, hold, sl in q:
                if h <= t < h + hold * sl - 1e-9:
                    nx = min(nx, t + sl)
                elif t < h < nx:                        # 正好踩在砍中那一下上
                    nx = h
            t = nx
        return np.array(out)

    CLEAR = 0.03                                        # 刃尖离地至少多高

    def off_ground(self, G, d, e, tip):
        """刃尖快要扎进地里时，把刀往上抬到刚好擦着地走。"""
        lo = (self.CLEAR - G[2]) / tip
        if d[2] >= lo or lo > 0.9:
            return d, e
        h = np.array([d[0], d[1], 0.0])
        h = unit(h) if np.linalg.norm(h) > 1e-3 else X
        lo = max(lo, -1.0)
        q = h * math.sqrt(1 - lo * lo) + Z * lo
        return q, between(d, q) @ e

    # ---- 尺寸 ----
    def fx(self, x):
        return x * self.kleg

    def fl(self, v):
        """离地多高、推出去多远这类长短。"""
        return v * self.kleg

    def fy(self, y):
        """脚的左右：站着的宽窄照抄（胯一样宽），绕出去的那部分才按腿长放大。"""
        a = abs(y)
        return math.copysign(a if a < 0.16 else 0.16 + (a - 0.16) * self.kleg, y)

    def ppel(self, p):
        x, y, z = p
        return (x * self.kleg, self.fy(y) if abs(y) > 0.16 else y, self.hip0 + (z - HERO_LEG[0]) * self.kleg)

    def pgrip(self, g):
        return tuple(float(v) * self.karm for v in g)

    # ---- 写时间线 ----
    BODY = ("yaw", "lean", "roll", "flip", "tilt", "spin", "neck", "look", "legR", "legL", "kneeR", "kneeL", "elbR", "elbL", "rev")

    def k(self, t, pel=None, tor=None, A=None, B=None, two=None, hand=None, handB=None, **kw):
        """第 t tick 的一张姿势。没写的由前后自己连过去。
        A / B = (握点离胸口多远, 在哪个斜面里转, 转到多少度)；角度写 ("v", 度, 每 tick 多少度) = 按这个速度穿过去。
        hand / handB = (x, y, z)：握点改按“离胯多远（世界方向）”写，写了它 A 里的握点填 None。two：左手握在刀柄上的比重（只有一把刀的人看）。"""
        m, out = self.m, {}
        for q, v in kw.items():
            if q not in self.BODY:
                raise KeyError(q)
            out[q] = v
        if pel is not None:
            out["pel"] = self.ppel(pel)
        if tor is not None:
            out["torso"] = tor
        m.key(t, **out)
        for w, v, h in (("A", A, hand), ("B", B, handB)):
            if v is not None or h is not None:
                self.arm(w, t, *(v or (None, None, None)), at=h)
        if A is not None and B is None and handB is None:
            self.follow(t, A)
        if two is not None:
            self.two(t, two)
        return self

    def follow(self, t, A):
        """没给副刃写动作时它干什么（只有双刃的人用）。"""

    way = "并"                                          # 副刃怎么跟：并 = 贴着主刃走；翼 = 往反方向张开；护 = 横在身前；写招谱时随时换

    def near(self, w, n, th):
        """站架要接在后面时用：同一个方向有很多种写法（多转几圈、反着数），挑离上一张最近的那种。"""
        q = self.last.get(w)
        if q is None:
            return n, th
        n0, th0 = q
        n = np.asarray(n, float)
        if n @ n0 < 0:
            n, th = -n, -th
        return n, th + 360.0 * round((th0 - th) / 360.0)

    def note(self, w, n, th):
        q = self.last.get(w, (None, None))
        self.last[w] = (np.asarray(n, float) if n is not None else q[0], (th[1] if isinstance(th, tuple) else th) if th is not None else q[1])

    def foot(self, sd, x=None, y=None, yaw=None):
        """拿这只脚的时间线；第一次拿 = 从站架里这只脚的位置起。"""
        if sd not in self.lines:
            x0, y0, w0 = self.stand[sd] if x is None else (self.fx(x), self.fy(y), yaw or 0.0)
            f = self.lines[sd] = FootLine(self, sd, x0, y0, w0)
            self.m.feet[sd] = f.f
        return self.lines[sd]

    def fly(self, t0, t1, h, hang=2.0):
        self.m.fly(t0, t1, self.fl(h), hang)
        return self

    def pin(self, sd, t0, t1, at, blend=(4.0, 5.0)):
        """腾空时把这只脚按在世界里的某处（踩在对方身上）：at(招谱 tick) 回 (前脚掌在哪, 脚尖朝哪, 脚底背对的方向)。
        踩的是对方，对方多高就是多高，所以这里直接写世界里的米（对方站在哪用 foe_at 拿）。"""
        self.pins.append((sd, t0, t1, at, blend))
        return self

    def stake(self, t0, t1, p, d, blend=(3.0, 4.0)):
        """刀钉在地里：从 t0 到 t1 刀柄（右拳心）停在世界里的 p（主角的尺寸，米），刀朝 d 指，人绕着它走，两只手一直握着柄。
        blend = 钉进去、拔出来各揉几个 tick。"""
        x, y, z = p
        self.stakes.append((float(t0), float(t1), np.array([self.fx(x), self.fy(y), self.fl(z)]), unit(np.asarray(d, float)), blend))
        return self

    def staked(self, t, G, d, e):
        """这一刻刀钉着没有：回（刀柄在哪，刀的方向，刃的方向，听它几成）。"""
        for t0, t1, p, q, bl in self.stakes:
            w = min(smooth((t - t0 + bl[0]) / bl[0]), smooth((t1 + bl[1] - t) / bl[1]))
            if w > 0:
                R = between(d, q)
                ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
                a = math.degrees(math.acos(float(np.clip(d @ q, -1, 1)))) * w
                R = rot(ax, a) if np.linalg.norm(ax) > 1e-6 else np.eye(3)
                d, e = R @ d, R @ e
                f = unit(np.cross(Y, d))                # 钉着的时候刀面朝镜头，不然只剩一条线
                e = unit(e * (1 - w) + (f if f @ e >= 0 else -f) * w)
                return G * (1 - w) + p * w, d, e, w
        return G, d, e, 0.0

    def drag(self, t0, t1, blend=(4.0, 4.0)):
        """刀尖拖在地上：从 t0 到 t1 刀往哪边指照写的来，高低自己压到刀尖刚好擦着地。"""
        self.drags.append((float(t0), float(t1), blend))
        return self

    def dragged(self, t, G, d, e, tip):
        for t0, t1, bl in self.drags:
            w = min(smooth((t - t0 + bl[0]) / bl[0]), smooth((t1 + bl[1] - t) / bl[1]))
            h = np.array([d[0], d[1], 0.0])
            if w > 0 and np.linalg.norm(h) > 0.1:
                lo = max(-0.96, (0.008 - G[2]) / tip)
                q = unit(d * (1 - w) + (unit(h) * math.sqrt(1 - lo * lo) + Z * lo) * w)
                return q, between(d, q) @ e
        return d, e

    def breath(self, t0, t1, **k):
        self.m.breath(t0, t1, **k)
        return self

    def stop(self, t, hold, slope=0.10):
        self.m.stop(t, hold, slope)
        return self

    def hit(self, t, part, at=0.6, group=None, react="gut", push=0.0, stop=3, slope=0.10, reach=0.72, aim=True, **k):
        """第 t tick 打中。part：A / B 刃，foot_R、knee_L、elbow_R… 身上哪里，hilt 刀柄尾。
        at：打在对方身高的几成；写 (低, 高) = 这个范围里都行，高个子就挑离自己最近的（裁缝的肘到主角那儿就是脸）；
        group：BOSS 用的时候同一组算一次架；react：对方怎么挨；push：把对方推多远；reach：刃上哪一截压着人（0 护手，1 刃尖）。"""
        q = dict(t=t, part=part, at=at, group=len(self.hits) + 1 if group is None else group, react=react, push=self.fl(push), stop=stop, reach=reach, aim=aim, **k)
        self.hits.append(q)
        self.m.hits.append(t)
        if stop and not self.quiet:
            self.stop(t, stop, slope)
        return self

    power = 1.0                                         # 发力那一层加多重（见 force.py）；0 = 不加
    ARMS = {"A": ("grip", "theta", "n")}                # 每件兵器在引擎里的三条线：握点、转到多少度、在哪个斜面里转
    force = None
    steady = False                                      # True：刀慢下来时刃不翻面（只有主角的引擎有）
    quiet = False                                       # True：不写顿帧（烘进游戏用，顿帧由游戏在真砍到时加）

    def foe(self, *keys):
        """对方的脚踩在哪：(tick, x) 或 (tick, x, y)，主角的尺寸。只用来量够不够得着和出短片。"""
        self.foes = [(k[0], k[1], k[2] if len(k) > 2 else 0.0) for k in keys]
        return self

    # ---- 子类填 ----
    def make(self, name, n):
        raise NotImplementedError

    def arm(self, w, t, grip, n, th, at=None):
        raise NotImplementedError

    def two(self, t, v):
        pass

    def ready(self, t, x=0.0, turn=0.0, **k):
        raise NotImplementedError

    # ---- 出成品 ----
    def build(self, aim=True):
        if self.power and self.hits:
            f = Force(self, self.power)
            f.apply()
            self.force = f
            self.carry()
        if aim and self.boss:
            self.aim()
        if self.steady:
            self.m.hold_edge()
        fr = self.m.build()
        self.real = {q["t"]: self.m.real(q["t"]) for q in self.hits}
        return fr

    def carry(self):
        """发力会让身子早转一点，跟着身子拧的脚（pivot）也早转了。把每一段脚尖的朝向重新接一遍，不然两段交接那一格会弹一下。"""
        for f in self.m.feet.values():
            w = f.segs[0]["a"][2] if f.segs else 0.0
            for q in f.segs:
                a, b = q["a"], q["b"]
                if q.get("yawf") is not None and "o1" in q:
                    q["o0"] = w - q["yawf"](q["t0"])
                    end = q["yawf"](q["t1"]) + q["o1"]
                else:
                    end = w if b[2] == a[2] else b[2]           # 没写新朝向 = 一直保持着
                q["a"], q["b"], w = (*a[:2], w), (*b[:2], end), end

    def where(self, st, part):
        """这一格里 part 在哪：一串世界坐标的点。"""
        raise NotImplementedError

    # ---- 够到目标 ----
    @staticmethod
    def layer(L, t):
        """叠上去的那几层在第 t tick（实际）合起来是多少。"""
        v = 0.0
        for f, x in L:
            w = f(t)
            if w:
                v = v + w * x
        return v

    def dipped(self, t, d, e):
        """兵器尖往下压几度（正 = 往下）。"""
        a = self.layer(self.dip, t)
        if not a or abs(d[2]) > 0.97:
            return d, e
        ax = unit(np.cross(d, -Z))
        return rot(ax, a) @ d, rot(ax, a) @ e

    AIM = dict(sink=(0.22, -0.55, 0.05), lean=(10.0, -4.0, 16.0), hand=(0.20, -0.42, 0.25), dip=(13.0, -14.0, 26.0), leg=(24.0, -52.0, 30.0))
    #  每一样挪多少算“一份力气”，最多往下、往上挪多少：米、度、米、度、度

    def aim(self, rounds=3):
        """把每一下送到对方身上该挨的地方：先照原样算一遍，看打人的那一截比该打的地方高多少，
        再把胯、上身、手、兵器尖（踢的话是那条腿）各挪一点凑上，谁挪着省事谁多挪。只在那一下前后十来个 tick 里生效。"""
        m = self.m
        low = lambda q: q["part"].startswith("foot") and m.feet[q["part"][-1]].at(q["t"])["kind"] != "air"    # 贴着地扫过去的腿，高低不归胯管
        todo = [q for q in self.hits if q["aim"] and not low(q)]
        if not todo:
            return
        lean0, keys0 = m.c["lean"], {sd: list(m.keys.get("leg" + sd, [])) for sd in "RL"}
        V = [dict.fromkeys(("sink", "lean", "hand", "dip", "leg"), 0.0) for _ in todo]
        W = []
        for q in todo:
            t = q["t"]
            fl = next((f for f in m.flights if f[0] < t < f[1]), None)
            near = [p["t"] for p in self.hits if p is not q]
            a, b = min([t - p for p in near if p < t] + [99]), min([p - t for p in near if p > t] + [99])
            up, dn = min(10.0, a * 0.62), min(14.0, b * 0.62)          # 别把前后那几下也带歪了
            W.append((bump(fl[0] - 9, fl[0] - 1, fl[1] + 1, fl[1] + 10) if fl else bump(t - up, t - 1, t + 2, t + 2 + dn), bump(t - min(up, 7), t, t + 1, t + 1 + min(dn, 9))))

        def lay():
            self.sink = [(w[0], np.array([0, 0, v["sink"]])) for v, w in zip(V, W) if v["sink"]]
            self.shift = [(w[1], np.array([0, 0, v["hand"]])) for v, w in zip(V, W) if v["hand"]]
            self.dip = [(w[1], v["dip"]) for v, w in zip(V, W) if v["dip"]]
            m.c["lean"] = Added(lean0, [(w[0], v["lean"]) for v, w in zip(V, W) if v["lean"]])
            for sd in "RL":
                if keys0[sd]:
                    ks = []
                    for k in keys0[sd]:
                        j = next((j for j, q in enumerate(todo) if q["part"] == "foot_" + sd and abs(q["t"] - k[0]) < 0.6), None)
                        ks.append(k if j is None else (k[0], self.kick(k[1], V[j]["leg"])))
                    m.keys["leg" + sd] = ks
                    m.c["leg" + sd] = Curve(ks)

        def height(q):
            st = m.b.solve(m.control(q["t"], m.dpc(q["t"])))
            P = self.where(st, q["part"])
            return float(P[self.at_point(P, q)][2])
        for _ in range(rounds):
            lay()
            self.quick()
            for j, q in enumerate(todo):
                kick = q["part"].startswith("foot")
                use = ("sink", "leg") if kick else ("sink", "lean") if q["part"][:4] in ("knee", "elbo") else ("sink", "lean", "hand", "dip")
                h0 = height(q)
                want = self.want(q, h0)
                g = {}
                for u in use:
                    s_, lo, hi = self.AIM[u]
                    keep = V[j][u]
                    V[j][u] = keep - 0.25 * s_ if u in ("sink", "hand") else keep + 0.25 * s_ * (-1 if u == "leg" else 1)
                    lay()
                    m._air_curves() if kick else None
                    g[u] = (height(q) - h0) / (V[j][u] - keep) * s_
                    V[j][u] = keep
                den = sum(v * v for v in g.values()) or 1.0
                for u in use:
                    s_, lo, hi = self.AIM[u]
                    V[j][u] = float(np.clip(V[j][u] + (want - h0) * g[u] / den * s_, lo, hi))
        lay()
        self.V = V
        self.refit()

    def want(self, q, z):
        """这一下该打在多高（米）；z = 照原样会打在多高。"""
        a = q["at"]
        return (float(np.clip(z / self.foe_h, *a)) if isinstance(a, tuple) else a) * self.foe_h

    def kick(self, v, a):
        """踢的那条腿整个压低 a 度（负 = 压低）：往前踢的收弯，往侧面踢的收撇，往后蹬的少往后抬。"""
        fl, ab, kn, ft = v
        side = min(1.0, max(0.0, (ab - 12) / 30.0))
        return (fl + a * (1 - side) * (1 if fl > 0 else -1), ab + a * side, kn, ft)

    def at_point(self, P, q):
        """打人的那一截里，哪一点算压着人：刃看 reach，手脚看最前面。"""
        if q["part"] in ("A", "B"):
            return int(round(q["reach"] * (len(P) - 1)))
        return int(np.argmax(P[:, 0]))

    def quick(self):
        """不算布，快快地过一遍（量高矮用）。"""
        self.m.build(cloth=False)

    def refit(self):
        """对方站在哪跟着改：每一下都站在正好挨得着的地方（往后退可以，不许自己往前凑）。"""
        if not self.foes:
            return
        self.quick()
        t, x, last = [], [], None
        for q in self.hits:
            st = self.m.frames[self.m.real(q["t"])]
            P = self.where(st, q["part"])
            p = P[self.at_point(P, q)][0]
            want = self.foe_at(q["t"])[0]
            if q["part"] in ("A", "B"):
                a, b = sorted((P[0][0], P[-1][0]))
                v = float(np.clip(want, a + 0.12, b - 0.10))
            else:
                v = float(p + (0.13 if q["part"][:4] in ("foot", "knee", "elbo") else 0.0))
            t.append(q["t"])
            x.append(v - want)
        self.fit = (t, x)

    def foe_at(self, t):
        """招谱第 t tick 对方站在哪（这个人的世界里，米）。"""
        if not self.foes:
            return 0.0, 0.0
        q = self.foes
        a = [k[0] for k in q]
        x, y = self.fx(float(np.interp(t, a, [k[1] for k in q]))), self.fy(float(np.interp(t, a, [k[2] for k in q])))
        if getattr(self, "fit", None):
            x += float(np.interp(t, *self.fit))
        return x, y

    def report(self):
        """每一下：出伤害那一格，打人的那一截在哪、离对方身子的中线多远、离地多高、正以多快在动。"""
        out, T = [], self.m.warp()
        for q in self.hits:
            k = self.m.real(q["t"])
            fr = self.m.frames
            P = self.where(fr[k], q["part"])
            fx, fy = self.foe_at(q["t"])
            j = int(np.argmin(np.hypot(P[:, 0] - fx, (P[:, 1] - fy) * 0.35)))
            P0 = self.where(fr[max(0, k - 1)], q["part"])
            dt = max(1e-3, float(T[k] - T[max(0, k - 1)]))        # 顿帧里一格走不满一个 tick，按真走了多少算
            v = np.linalg.norm(P[j] - P0[j]) * 60 / dt
            out.append(f"第 {q['t']:g} tick（成片 {k}）{q['part']}：离对方中线 前后 {P[j,0]-fx:+.2f} 左右 {P[j,1]-fy:+.2f} 米，高 {P[j,2]:.2f}（想打 {self.want(q, P[j,2]):.2f}），"
                       f"最前到 {P[:,0].max():.2f}，对方在 {fx:.2f}，速度 {v:.1f} 米/秒")
        return out

    def verts(self, k):
        """第 k 个成片 tick 的全部顶点（世界坐标，米）。"""
        raise NotImplementedError


def forced(Move, stage):
    """在引擎的 Move 上接好发力那一层：肩头、脚跟、踢出去的腿。"""
    class M(Move):
        def control(self, t, *a, **k):
            out = super().control(t, *a, **k)
            if stage.force:
                for sd in "RL":
                    out["clav_" + sd] = stage.force.shoulder(sd, t)
            return out

        def _need_pitch(self, t, dpel):
            out = super()._need_pitch(t, dpel)
            if stage.force:
                for sd in "RL":
                    if self.feet[sd].at(t)["kind"] in ("plant", "slide"):
                        out[sd] = min(out[sd], -stage.force.heel(sd, t))
            return out

        def _air_curves(self):
            super()._air_curves()
            if stage.force:
                for sd in "RL":
                    for sg in self.feet[sd].segs:
                        if sg["kind"] == "air":
                            self.airc[(sd, sg["t0"])] = stage.force.leg(sd, self.airc[(sd, sg["t0"])], sg["t0"], sg["t1"])
    return M


# ================================================================ 主角：一把环首刀，两只手
class HeroStage(Stage):
    _rig = None

    def __init__(self, *a, **k):
        import body3
        self.B = body3
        self.Feet = body3.Feet
        if HeroStage._rig is None:
            HeroStage._rig = body3.Rig3()
        self.r = HeroStage._rig
        self.stand = {"R": (0.164, -0.108, 0.0), "L": (-0.03, 0.097, 0.0)}
        super().__init__(*a, **k)

    def make(self, name, n):
        B, stage = self.B, self

        class M(forced(B.Move, self)):
            def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
                out = super().control(t, dpel + stage.layer(stage.sink, t), pitch, ground_only)
                out["G"] = out["G"] + stage.layer(stage.shift, t)
                out["d"], out["e"] = stage.off_ground(out["G"], *stage.dipped(t, out["d"], out["e"]), stage.r.blade_tip)
                if stage.drags:
                    out["d"], out["e"] = stage.dragged(t, out["G"], out["d"], out["e"], stage.r.blade_tip)
                if stage.stakes:
                    out["G"], out["d"], out["e"], _ = stage.staked(t, out["G"], unit(np.asarray(out["d"])), out["e"])
                return stage.pinned(out, t, self.geom)
        m = M(B.Body(self.r), name, n)
        m.peel = True
        from skills3 import HANG_L
        m.hand_free("L", [(0, *HANG_L)])
        return m

    def pinned(self, out, t, geom):
        for sd in "RL":                                 # 腿在空中按角度摆，个子高、胯又压低的人脚会钻进地里：抬到刚好离地
            if out["st_" + sd]["kind"] == "air":
                R, ge = out["foot_" + sd], geom[sd]
                e = 0.02 - min(float((out["ank_" + sd] + R @ (ge[q] - ge["ank"]))[2]) for q in ("heel", "toe"))
                if e > -0.05:
                    out["ank_" + sd] = out["ank_" + sd] + Z * (e if e > 0.05 else (e + 0.05) ** 2 / 0.20)
        for sd, t0, t1, at, bl in self.pins:
            if not t0 <= t <= t1:
                continue
            p, x, z = at(t)
            p = np.asarray(p, float)
            z = unit(np.asarray(z, float))
            x = unit(np.asarray(x, float) - z * (np.asarray(x, float) @ z))
            R = np.stack([x, np.cross(z, x), z], 1)
            w = min(smooth((t - t0) / bl[0]) if bl[0] else 1.0, smooth((t1 - t) / bl[1]) if bl[1] else 1.0)
            A = p + R @ geom[sd]["ank"]
            out["ank_" + sd] = out["ank_" + sd] * (1 - w) + A * w
            out["foot_" + sd] = slerp_m(out["foot_" + sd], R, w)
            if "toe_" + sd in out:
                out["toe_" + sd] = slerp_m(out["toe_" + sd], R, w)
        return out

    def arm(self, w, t, grip, n, th, at=None):
        if w != "A":
            return
        m, k = self.m, {}
        if grip is not None:
            k["grip"] = self.pgrip(grip)
        if n is not None:
            k["n"] = n
        if th is not None:
            k["th"] = th
        self.note(w, n, th)
        m.key(t, **k)
        if at is not None:
            m.hands_at(t, *at)

    def two(self, t, v):
        self.m.key(t, lw=v)

    def ready(self, t, x=0.0, turn=0.0, **k):
        from skills3 import READY
        n, th = self.near("A", wheel(), -46.0)
        q = dict(READY, yaw=turn, look=(turn, 0, 1), pel=(x + 0.007, 0, 0.895), grip=(0.10, -0.19, -0.46), th=th, n=n)
        q.update(k)
        self.m.key(t, **q)
        self.note("A", n, th)
        return self

    def where(self, st, part):
        i, H = self.r.i, st["head"]
        if part in "AB":
            return np.stack([st["G"] + st["d"] * u for u in np.linspace(0.12, self.r.blade_tip, 40)])
        if part == "hilt":
            return np.stack([st["G"] - st["d"] * u for u in (0.16, 0.20, 0.24)])
        nm, sd = part.split("_")
        if nm == "foot":
            ge, R, A = self.m.geom[sd], st["Rw"][i["foot_" + sd]], H[i["foot_" + sd]]
            return np.stack([A + R @ (ge[q] - ge["ank"]) for q in ("heel", "toe")] + [A])
        return H[i[{"knee": "shin_", "elbow": "farm_", "shoulder": "uarm_"}[nm] + sd]][None]

    def mesh(self):
        r = self.r
        return np.concatenate([r.T, r.ST + len(r.V)]), np.concatenate([r.I, r.SI])

    def verts(self, k):
        st = self.m.frames[k]
        return np.concatenate(self.r.skin(st, st["c"]["fist"]))

    def bones(self, st):
        return st["head"]


# ================================================================ 别的角色的引擎
def load(folder, *names):
    """装进 folder 里的引擎。几个角色的引擎文件同名（engine.py、cloth.py…），一个进程里只能装一个；要两个人一起出画面就各跑各的进程（见 duel_show.py）。"""
    folder = os.path.abspath(folder)
    old = sys.modules.get("engine")
    if old is not None and os.path.dirname(os.path.abspath(old.__file__)) != folder:
        raise RuntimeError(f"这个进程已经装了 {old.__file__}，换个进程再装 {folder}")
    if folder not in sys.path:
        sys.path.insert(0, folder)
    return [importlib.import_module(n) for n in names]


# ================================================================ 裁缝：右手一片刃（A）、左手一片刃（B），比主角高一半
class TailorStage(Stage):
    role, who, H, boss = "twin", "tailor", 2.62, True
    ARMS = {"A": ("gripR", "thR", "nR"), "B": ("gripL", "thL", "nL")}
    kleg, karm, hip0 = 1.337 / HERO_LEG[1], 0.670 / 0.533, 0.290
    FOLDER = os.environ.get("TAILOR_ENGINE", os.path.join(ROOT, "boss_tailor"))
    _mod = _rig = None
    FEET = {"N": {"R": (-0.66, -0.12, -70.0), "L": (0.50, 0.10, 0.0)}, "A": {"R": (0.62, -0.10, 0.0), "L": (-0.72, 0.12, 50.0)}}
    # 起手的架子、收手的架子：N 左脚在前，A 右脚在前（见 boss_tailor/moves_flow1.py）
    STANCE = {}

    def __init__(self, name, *a, **k):
        if TailorStage._mod is None:
            TailorStage._mod = load(self.FOLDER, "engine", "moves_flow1")
            TailorStage._rig = self._mod[0].Rig()
        self.E, self.F1 = self._mod
        self.r = self._rig
        self.Feet = self.F1.Feet
        self.st0, self.st1 = self.STANCE.get(name, ("N", "A"))
        self.stand = self.FEET[self.st0]
        # 招谱从两脚并着站起，她从弓步架子起：先踩实的那只脚对齐，整套招往前挪这么多
        lead = {"N": "L", "A": "R"}[self.st0]
        self.x0 = self.stand[lead][0] - {"R": 0.164, "L": -0.03}[lead] * self.kleg
        super().__init__(name, *a, **k)

    def fx(self, x):
        return x * self.kleg + self.x0

    def ppel(self, p):
        q = super().ppel(p)
        return (q[0] + self.x0, q[1], q[2])

    def make(self, name, n):
        stage = self

        E = self.E

        class Body(E.Body):
            def _arm(self, c, sd, *a):                   # 她的引擎没留肩头的口子：算锁骨时把要送的那点加进去
                off, keep = c.get("clav_" + sd), E.between
                if off is not None:
                    E.between = lambda p, q: keep(p, q + off)
                try:
                    return super()._arm(c, sd, *a)
                finally:
                    E.between = keep

        class M(forced(E.Move, self)):
            def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
                out = super().control(t, dpel + stage.layer(stage.sink, t), pitch, ground_only)
                for sd in "RL":
                    h = out["hand"][sd]
                    h["G"] = h["G"] + stage.layer(stage.shift, t)
                    h["d"], h["e"] = stage.off_ground(np.asarray(h["G"]), *stage.dipped(t, h["d"], h["e"]), stage.TIP)
                return stage.pinned(out, t, self.geom)
        return M(Body(self.r), name, n)

    pinned = HeroStage.pinned
    TIP = 1.28                                          # 握点到刃尖

    def arm(self, w, t, grip, n, th, at=None):
        sd = {"A": "R", "B": "L"}[w]
        m, k = self.m, {}
        if grip is not None:
            k["grip" + sd] = self.pgrip(grip)
        if n is not None:
            k["n" + sd] = n
        if th is not None:
            k["th" + sd] = th
        self.note(w, n, th)
        m.key(t, **k)
        if at is not None:
            m.hands_at(t, sd, *(v * self.karm for v in at))

    def follow(self, t, A):
        """副刃跟着主刃走（怎么跟看 way）。并：同一个斜面，左手在右手旁边，慢一点点；翼：左手甩到身子另一边，刃往后张；护：横在小腹前。"""
        m = self.m
        n, th = self.last["A"]
        if self.way == "并":
            x, y, z = m.c["gripR"](t)
            g, th = (float(x) - 0.10, min(float(y) + 0.34, 0.50), float(z) + 0.05), th - 16
        elif self.way == "翼":
            g, n, th = (-0.12, 0.42, -0.34), plane(-24, 30), self.near("B", plane(-24, 30), 150.0)[1]
        else:
            g, n, th = (0.34, 0.10, -0.42), wheel(-30), self.near("B", wheel(-30), 40.0)[1]
        self.note("B", n, th)
        m.key(t, gripL=g, nL=n, thL=th)

    def ready(self, t, x=0.0, turn=0.0, flip=0.0, **k):
        first = t == 0
        f = {"N": self.F1.N, "A": self.F1.A}[self.st0 if first else self.st1]
        m = self.m
        f(m, t, x=0.0 if first else self.fx(x), turn=turn, flip=flip, **k)
        for w, sd in (("A", "R"), ("B", "L")):          # 转过几圈以后，角度挑离上一张最近的那种写法
            n, th = m.keys["n" + sd][-1][1], m.keys["th" + sd][-1][1]
            if not first:
                n, th = self.near(w, n, th)
                m.key(t, **{"n" + sd: n, "th" + sd: th})
            self.note(w, n, th)
        return self

    def where(self, st, part):
        i, H = self.r.i, st["h"]
        if part in ("A", "B"):
            b = st["blade"][{"A": "R", "B": "L"}[part]]
            return np.stack([b["o"] + b["M"][:, 1] * u * b["s"] for u in np.linspace(self.E.BLADE0, self.E.TIP_Y, 40)])
        if part == "hilt":
            b = st["blade"]["R"]
            return np.stack([b["o"] + b["M"][:, 1] * u for u in (-0.40, -0.36, -0.32)])
        nm, sd = part.split("_")
        if nm == "foot":
            return np.stack([H[i["foot_" + sd]], H[i["toe_" + sd]], H[i["foot_" + sd]] + st["R"][i["foot_" + sd]] @ (np.array([-0.05, 0, -0.24]))])
        return H[i[{"knee": "shin_", "elbow": "farm_"}[nm] + sd]][None]

    def mesh(self):
        if not hasattr(self, "_mesh"):
            r = self.r
            n, m = len(r.P), len(r.SV)
            F = np.concatenate([r.F, r.SF + n, r.SF + n + m])
            C = np.clip(r.FC * 0.9 + 0.26, 0, 1) * 255
            g = np.full((len(r.SF), 3), 205.0)
            g[:15000] = 132.0
            self._mesh = F, np.concatenate([C, g, g])
        return self._mesh

    def verts(self, k):
        r, st = self.r, self.m.frames[k]
        V = [r.skin(st["h"], st["R"])]
        for sd in "RL":
            b = st["blade"][sd]
            V.append(b["o"] + r.SV * b["s"] @ b["M"].T if b["show"] else r.SV * 0 - 50)
        return np.concatenate(V)

    def bones(self, st):
        return st["h"]
