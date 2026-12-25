"""把一招现成的招谱按“力从地起”重排：姿势走的路不改，只改每一节什么时候走（12-24）。

招谱原来的写法：第几格全身到什么姿势，所以胯、胸、手、刀同一格起、同一格到。
这里把全身分成五组，每组一张自己的快慢表（真实第几格 ↔ 招谱第几格）：
`go` 胯往前走，`turn` 胯转，`chest` 胸（连往前俯），`hand` 握刀点和头，`blade` 刀身怎么转。
五张表完全一样 = 原来的做法；按真人出拳量出来的先后错开 = 脚、胯、胸、胳膊、刀尖一节带一节。

  Source(招谱函数, 格数)                  照原样把招谱读进来（不出骨头）
  Clocks(总格数, {组: 对照点})            每一组的快慢表。对照点 = [(招谱格, 真实格), …]，中间连成只增不减的滑线
  plan(src, 总格数, 每一下, 共用的点)      按“比刀尖最快那一格早几格起、早几格最快、晚几格到头”排出每一组的快慢表
  retime(src, 名字, 总格数, 表)            出一个新台子（toes.ToeStage）：通道全换成按各自的表取出来的值；胸在世界里朝哪照原样，腰自己补

脚不能照搬（原来的脚也是跟着全身同一格到位的）：哪只脚什么时候落、什么时候蹬，要自己排，见 skills_force.py。
`python retime.py` 是验算：五张表都用招谱自己那张，出来的应该和招谱原样一模一样（上半身差不到 2 毫米）。
要 scipy（tools/art/setup.sh 装的环境里有）。
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from toes import ToeStage, Designed
from body3 import X, Y, Z, rx, ry, rz, rot, unit, soften, CHEST_REF
from force import Sampled, Force
import skills5

DT = 0.25
# 每一节：比刀尖最快那一格早几格开始使劲、早几格最快、晚几格到头。真人 49 拳量的（整条链 14 格）；一下的链长 = 14 × k。
# go 胯往前走，turn 胯转，chest 胸（连往前俯），hand 手（握点在胸前怎么走 = 胳膊伸出去），blade 刀身怎么转。
# 砍：刀甩出去以后还要走一大段。扎：胳膊最后三四格才弹直，到头就停（真人的肘也是最后才伸）。
LINK = {
    "砍": dict(go=(-14.0, -8.5, 3.0), turn=(-14.0, -6.5, 3.0), chest=(-11.5, -4.0, 5.5), hand=(-8.0, 0.0, 8.0), blade=(-7.5, 0.0, 8.0)),
    "扎": dict(go=(-14.0, -8.5, 3.0), turn=(-14.0, -6.5, 3.0), chest=(-11.5, -4.0, 4.0), hand=(-6.0, -0.5, 2.5), blade=(-6.0, -0.5, 2.5)),
}
GROUPS = ("go", "turn", "chest", "hand", "blade")
LO, HI = np.array([-34.0, -34.0, -62.0]), np.array([52.0, 34.0, 62.0])     # 腰最多弯、侧、拧多少度（同 force.py）


def S(t0, tp, t1):
    """0 到 1 的一条线：t0 开始动、tp 最快、t1 停（同样片里那条）。"""
    L1, L2 = tp - t0, t1 - tp
    vp = 2.0 / (t1 - t0)

    def f(t):
        if t <= t0:
            return 0.0
        if t >= t1:
            return 1.0
        if t < tp:
            x = t - t0
            return vp * (x / 2 - L1 / (2 * math.pi) * math.sin(math.pi * x / L1))
        x = t - tp
        return vp * (L1 / 2 + x / 2 + L2 / (2 * math.pi) * math.sin(math.pi * x / L2))
    return f


def TR(b):
    """腰两节合起来把胸转了多少（同 body3.Move._trunk）。b = (弯, 侧, 拧)。"""
    return rz(b[2] * 0.4) @ ry(b[0] * 0.45) @ rx(b[1] * 0.45) @ rz(b[2] * 0.6) @ ry(b[0] * 0.55) @ rx(b[1] * 0.55)


def angle(A, B_):
    return math.degrees(math.acos(float(np.clip((np.trace(A.T @ B_) - 1) / 2, -1, 1))))


class Source:
    """原样的招谱：每条线在招谱第 t 格是多少（揉法和引擎出骨头时一样）。"""

    def __init__(self, fn, n, who="hero"):
        s = skills5.stage(who, "src", n, None)
        s.power, s.quiet = 0.0, True
        fn(s)
        self.s, self.m, self.c, self.n = s, s.m, dict(s.m.c), n
        self.SIG, self.LAG = dict(s.m.SIG), dict(s.m.LAG)

    def g(self, k, t, sig=0.0, lag=0.0):
        return soften(self.c[k], t - lag, sig)

    def pel(self, t):
        return np.asarray(self.g("pel", t, self.SIG["pel"]), float)

    def R(self, t, lean=None):
        """胯朝哪。lean：往前俯的那一项另按哪一格取（它跟着胸走）。"""
        g, q = self.g, self.SIG["turn"]
        return rx(g("tilt", t, q)) @ ry(g("flip", t, q)) @ rz(g("yaw", t, q)) @ ry(g("lean", t if lean is None else lean, q)) @ rx(g("roll", t, q)) @ rz(g("spin", t, q))

    def torso(self, t):
        return np.array(self.g("torso", t, self.SIG["torso"], self.LAG["torso"]), float)

    def chest(self, t):
        """胸在世界里朝哪。"""
        return self.R(t) @ TR(self.torso(t))

    def grip(self, t):
        return np.asarray(self.g("grip", t, self.SIG["grip"]), float)

    def blade(self, t):
        """刀身指哪、刃朝哪（同 body3.Move.control 里那几行）。"""
        g = self.g
        n = unit(np.asarray(g("n", t, 1.0), float))
        u = unit(X - n * n[0])
        v = np.cross(n, u)
        a = math.radians(g("theta", t, self.SIG["blade"]))
        d = u * math.cos(a) + v * math.sin(a)
        om = g("theta", t, 0.8, -0.5) - g("theta", t, 0.8, 0.5)
        w = 0.5 - 0.5 * math.tanh(om / 2.2)
        return d, rot(d, 180.0 * w) @ np.cross(n, d)

    def progress(self, group, a, b):
        """这一节在招谱第 a 到 b 格之间走的路：回 (招谱格, 走了几成)。路 = 胯挪了多远 / 转了多少度 / 握点在胸前挪了多远 / 刀身转了多少度。"""
        ts = np.arange(a, b + 1e-6, 0.05)
        if group == "go":
            v = np.linalg.norm(np.diff([self.pel(t) for t in ts], axis=0), axis=1)
        elif group == "hand":
            v = np.linalg.norm(np.diff([self.grip(t) for t in ts], axis=0), axis=1)
        elif group == "blade":
            Ds = [self.blade(t)[0] for t in ts]
            v = np.array([math.degrees(math.acos(float(np.clip(p @ q, -1, 1)))) for p, q in zip(Ds[:-1], Ds[1:])])
            if v.sum() < 25.0:                                  # 扎：刀身几乎不转，刀跟着手走
                return self.progress("hand", a, b)
        else:
            f = {"turn": lambda t: self.R(t, a), "chest": self.chest}[group]
            Rs = [f(t) for t in ts]
            v = np.array([angle(p, q) for p, q in zip(Rs[:-1], Rs[1:])])
        c = np.concatenate([[0.0], np.cumsum(v)])
        lin = (ts - a) / (b - a)
        frac = lin if c[-1] < 1e-6 else 0.997 * c / c[-1] + 0.003 * lin
        return ts, frac, float(c[-1])


class Clocks:
    """每一节的快慢表：真实第 t 格，这一节走到招谱的第几格。"""

    def __init__(self, n, marks, sigma=0.75):
        self.n = n
        self.tt = tt = np.arange(-6.0, n + 8.0, DT)
        self.tab, self.pts = {}, {}
        for g, pts in marks.items():
            if callable(pts):
                v = np.array([pts(t) for t in tt])
            else:
                pts = sorted(set((float(a), float(b)) for a, b in pts), key=lambda p: p[1])
                tau, t = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
                if not ((np.diff(t) > 0.3).all() and (np.diff(tau) >= 0).all()):
                    raise ValueError("%s 的对照点倒着走了：%s" % (g, pts))
                v = PchipInterpolator(t, tau)(np.clip(tt, t[0], t[-1]))
                v = v + np.where(tt < t[0], tt - t[0], 0.0) + np.where(tt > t[-1], tt - t[-1], 0.0)
                if sigma > 0:                                   # 表在对照点上有折角，揉一下，速度才不会一顿
                    v = gaussian_filter1d(v, sigma / DT, mode="nearest")
                self.pts[g] = pts
            self.tab[g] = Sampled(tt, v)

    def __call__(self, g, t):
        return self.tab[g](t)

    def when(self, g, tau):
        """这一节走到招谱第 tau 格，是真实第几格。"""
        v = self.tab[g].v
        return float(np.interp(tau, v, self.tt))


# 真人后手拳 37 下（CMU 13_17、14_01）：拳头在最快那一格前后各格的速度，占最快时的几成。扎的时候刀尖照这条曲线走
BELL = ((-10, 0.17), (-8, 0.25), (-6, 0.41), (-4, 0.62), (-2, 0.84), (0, 1.0), (1, 0.95), (2, 0.79), (3, 0.58), (4, 0.40))


def stroke(src, g, q, ape):
    """一下里这一节的对照点：从蓄到头走到打到头，“走了几成路”照 S(起, 最快, 到头)。"""
    t0, tp, t1 = (q["T"] + v * q["k"] for v in ape)
    w, x = span(q, g)
    taus, frac, _ = src.progress(g, w, x)
    f = S(t0, tp, t1)
    ts = list(np.arange(t0, t1 - 0.45, 0.5)) + [t1]            # 最后一个点别贴着终点（两个对照点挨得太近，表会抖）
    return [(float(np.interp(f(t), frac, taus)), float(t)) for t in ts]


def span(q, g):
    """这一下里这一节从招谱第几格走到第几格。一般就是 (w, x)；q["wx"] = {节: (w, x)} 可以单给某一节另写
    （招谱里胸是滞后的，它真转到头比摆姿势那一格晚一格左右，见 zouzhen.chest_turn）。"""
    return q.get("wx", {}).get(g, (q["w"], q["x"]))


def between(src, g, a, b, ta, tb, mid=0.5):
    """两下之间这一节的对照点：上一下到头（招谱 a 格、真实 ta 格）走到下一下蓄到头（招谱 b 格、真实 tb 格），
    “走了几成路”照一条两头慢、中间快的线。不加这些点，两下之间就按招谱自己的快慢走：先猛甩回去、再停着等，收回来会比打出去还快。"""
    if tb - ta < 2.0 or b - a < 1e-6:
        return []
    taus, frac, _ = src.progress(g, a, b)
    f = S(ta, ta + mid * (tb - ta), tb)
    return [(float(np.interp(f(t), frac, taus)), float(t)) for t in np.arange(ta + 0.5, tb - 0.45, 0.5)]


def body_tables(src, ck, tt):
    """胯和胸按各自的表走出来是什么样：每一格胯在哪、朝哪，腰要补多少（弯、侧、拧），胸口在哪、朝哪。"""
    S0, g = src.SIG, src.g
    col = {k: [] for k in ("pel", "yaw", "lean", "roll", "tilt", "flip", "spin", "torso", "wind", "hc", "Rc")}
    x = None
    for t in tt:
        tg, tu, tc = ck("go", t), ck("turn", t), ck("chest", t)
        tl = ck("lean", t) if "lean" in ck.tab else tc         # 胯往前俯：一般跟着胸走，单写了 lean 那张表就听它的
        pel = src.pel(tg)
        col["pel"].append(pel)
        for k in ("yaw", "roll", "tilt", "flip", "spin"):
            col[k].append(g(k, tu, S0["turn"]))
        col["lean"].append(g("lean", tl, S0["turn"]))
        Rn = src.R(tu, tl)
        Q = Rn.T @ src.chest(tc)                               # 胸在世界里朝哪照原样（按胸的表）；胯先走掉的那一截由腰补上
        x = src.torso(tc) if x is None else x
        for _ in range(3):
            Ex = TR(x)
            J = np.stack([Force.vee(Ex.T @ TR(x + d)) / 2.0 for d in np.eye(3) * 2.0], 1)
            x = x + np.linalg.solve(J, Force.vee(Ex.T @ Q))
        b = np.clip(x, LO, HI)
        col["torso"].append(b)
        col["wind"].append(x.copy())
        hc, Rc = src.m._trunk(pel, Rn, b)
        col["hc"].append(hc)
        col["Rc"].append(Rc)
    return {k: np.array(v, float) for k, v in col.items()}


def fit_hand(src, q, tt, body):
    """扎：胳膊什么时候开始伸、什么时候伸得最快、什么时候到头。身子已经排好了，挨个试，挑刀尖的快慢曲线最像真人拳头的那一组
    （刀尖在 T 那一格最快，前头慢慢起、后头别一下停死）。回 (起, 最快, 到头)、刀尖最快多少米每秒、最快那格离 T 几格。"""
    T, k = q["T"], q["k"]
    taus, frac, _ = src.progress("hand", q["w"], q["x"])
    r = src.m.r
    off = CHEST_REF - r.rh[r.i["chest"]]
    P = np.array([off + src.grip(t) for t in taus])
    D = np.array([src.blade(t)[0] * r.blade_tip for t in taus])
    ts = np.arange(T - 16.0 * k, T + 9.0 * k + 1e-6, 0.5)
    hc = np.array([np.interp(ts, tt, body["hc"][:, j]) for j in range(3)]).T
    Rc = body["Rc"][np.clip(np.round((ts - tt[0]) / DT).astype(int), 0, len(tt) - 1)]
    idx = np.arange(len(taus))
    want = np.array([b for _, b in BELL])
    at = np.array([T + d * k for d, _ in BELL])
    best = None
    for a in np.arange(-9.0, -1.9, 1.0):
        for p in np.arange(-0.5, 3.1, 0.5):                   # 胳膊最快的那一格不许比 T 早过半格：早了等于身子还没使完劲就打到了
            for e in np.arange(2.0, 10.1, 1.0):
                if p - a < 2.5 or e - p < 2.0:
                    continue
                f = S(T + a * k, T + p * k, T + e * k)
                u = np.interp([f(t) for t in ts], frac, idx)
                i = np.minimum(u.astype(int), len(taus) - 2)
                w = (u - i)[:, None]
                loc = P[i] * (1 - w) + P[i + 1] * w
                tip = hc + np.einsum("nij,nj->ni", Rc, loc) + D[i] * (1 - w) + D[i + 1] * w
                v = np.linalg.norm(np.gradient(tip, 0.5, axis=0), axis=1)
                j0 = int(np.argmax(v))
                prof = np.interp(at, ts, v) / v[j0]
                err = float(((prof - want) ** 2).sum() + 0.25 * ((ts[j0] - T) / k) ** 2 + 4.0 * max(0.0, 0.72 - np.interp(ts[j0] + 2.0, ts, v) / v[j0]) ** 2 * 25)      # 刀过了人要接着走：从真正最快的那一格往后数 2 格
                if best is None or err < best[0]:
                    best = (err, (float(a), float(p), float(e)), float(v[j0] * 60), float(ts[j0] - T))
    return best[1], best[2], best[3]


def plan(src, n, strikes, shared, extra=None, sigma=0.75, ease=()):
    """排出每一节的快慢表。
    strikes = [dict(w=蓄到头的招谱格, x=打到头的招谱格, T=刀尖最快在真实第几格, k=链长是 14 格的几倍, kind="扎"|"砍", 可选 节名=(起, 最快, 到头) 自己改)]。
    shared = 所有节共用的对照点（两下之间、收招）；extra = {节: [多加的点]}。
    ease = 第几下打完到下一下之间，胯转、胸、手、刀也照“两头慢中间快”排（见 between）。
    先排胯和胸；扎的那几下，胳膊的时刻由 fit_hand 照真人拳头的快慢曲线挑（自己写了 hand= 就不挑）。"""
    extra = extra or {}
    mk = {g: list(shared) + list(extra.get(g, [])) for g in GROUPS}
    link = lambda q, g: q.get(g, LINK[q.get("kind", "砍")][g])

    def gap(g, j):
        a, b = strikes[j], strikes[j + 1]
        return between(src, g, span(a, g)[1], span(b, g)[0], a["T"] + link(a, g)[2] * a["k"], b["T"] + link(b, g)[0] * b["k"])
    for q in strikes:
        for g in ("go", "turn", "chest"):
            mk[g] += stroke(src, g, q, q.get(g, LINK[q.get("kind", "砍")][g]))
    for j in ease:
        for g in ("turn", "chest"):
            mk[g] += gap(g, j)
    body = Clocks(n, {g: mk[g] for g in ("go", "turn", "chest")}, sigma)
    tab = body_tables(src, body, body.tt)
    for q in strikes:
        if q.get("kind") == "扎" and "hand" not in q:
            q["hand"], q["tip"], q["late"] = fit_hand(src, q, body.tt, tab)
            q["blade"] = q["hand"]
        for g in ("hand", "blade"):
            mk[g] += stroke(src, g, q, q.get(g, LINK[q.get("kind", "砍")][g]))
    for j in ease:
        for g in ("hand", "blade"):
            mk[g] += gap(g, j)
    ck = Clocks(n, mk, sigma)
    ck.body = tab
    return ck


def retime(src, name, n, ck, toes=True):
    """出新台子。只把通道填好；脚、判定、对方站哪由调用的人接着写，再 s.build()。"""
    s = ToeStage(name, n, toes=toes)
    s.power, s.quiet = 0.0, True
    m, tt = s.m, ck.tt
    S0, g = src.SIG, src.g
    body = getattr(ck, "body", None)
    if body is None:
        body = body_tables(src, ck, tt)
    raw = ("look", "lw", "rw", "neck", "elbR", "elbL", "fistR", "fistL", "rev")     # 这几条引擎自己还会揉，这里取原值
    col = {k: [] for k in ("grip", "theta", "n", "kneeR", "kneeL") + raw}
    D, E = [], []
    for t in tt:
        tg, th, tb = ck("go", t), ck("hand", t), ck("blade", t)
        col["grip"].append(src.grip(th))
        for k in raw:
            col[k].append(np.asarray(src.c[k](th), float))
        col["theta"].append(g("theta", tb, S0["blade"]))
        col["n"].append(np.asarray(src.c["n"](tb), float))
        for k in ("kneeR", "kneeL"):
            col[k].append(src.c[k](tg))
        d, e = src.blade(tb)
        D.append(d)
        E.append(e)
    for k in ("pel", "yaw", "lean", "roll", "tilt", "flip", "spin", "torso"):
        m.c[k] = Sampled(tt, body[k])
    for k, v in col.items():
        m.c[k] = Sampled(tt, np.array(v, float))
    m.SIG = dict(m.SIG, pel=0.0, turn=0.0, torso=0.0, grip=0.0, blade=0.0)
    m.LAG = dict(m.LAG, torso=0.0)
    Dt, Et = Sampled(tt, np.array(D)), Sampled(tt, np.array(E))

    def blade(t):
        d = unit(Dt(t))
        e = Et(t)
        return d, unit(e - d * (e @ d)), 1.0
    s.blade = blade
    s.force = Designed()
    s.ck, s.src, s.wind = ck, src, Sampled(tt, body["wind"])
    return s


def copy_feet(s, src, T):
    """脚照原样搬过来，只把每一段的时间换成 T(招谱格)。"""
    for sd in "RL":
        f = s.foot(sd).f
        for sg in src.m.feet[sd].segs:
            (x, y, w), t1, k = sg["b"], T(sg["t1"]), sg["kind"]
            if k == "plant":
                if sg.get("yawf") is not None:
                    raise NotImplementedError("跟着身子拧的脚还没接")
                f.plant(t1, yaw=w, heel=sg.get("heel"))
            elif k == "slide":
                f.slide(t1, x, y, w, heel=sg.get("heel"), p=sg["p"])
            elif k == "step":
                f.step(t1, x, y, w, lift=sg["lift"], via=sg["via"], toe=sg["toe"], land=sg["land"], bias=sg["bias"], off=sg["off"])
            elif k == "air":
                f.air(t1, x, y, w, blend=sg["blend"])
            else:
                raise NotImplementedError(k)
    for sd in "RL":
        for key in src.m.keys.get("leg" + sd, []):
            s.m.key(T(key[0]), **{"leg" + sd: key[1]})


def copy_hits(s, src, T):
    for q in src.s.hits:
        k = {a: b for a, b in q.items() if a not in ("t", "group")}
        s.hit(T(q["t"]), k.pop("part"), group=q["group"], **k)


def as_written(move, power=1.0, name=None):
    """招谱原样打一遍：招谱 + 主角的快慢表 + force.py 那层发力（power=0 不加），不写顿帧。
    台子用带脚趾骨架的那种、脚趾不折，好和重排的画在一起比。"""
    f, n, _ = skills5.MOVES[move]
    s = ToeStage(name or move, n, skills5.TIMING.get((move, "hero")), toes=False)
    s.power, s.quiet = power, True
    f(s)
    s.build()
    return s


def same(move="zouzhen"):
    """验算：几张表都用招谱自己那张，出来的应该和招谱原样（不加发力层）一模一样。"""
    f, n, _ = skills5.MOVES[move]
    a = as_written(move, 0.0)
    src = Source(f, n)
    tm = a.tm
    N = len(a.m.frames)
    ck = Clocks(N, {g: tm.back for g in GROUPS})
    b = retime(src, move + "_same", N, ck, toes=False)
    b.force = None
    copy_feet(b, src, tm)
    copy_hits(b, src, tm)
    for t0, t1, *k in src.m.br:
        b.m.breath(tm(t0), tm(t1), *k)
    b.build()
    Ha, Hb = (np.array([st["head"] for st in q.m.frames]) for q in (a, b))
    Ta, Tb = (np.array([st["G"] + st["d"] * q.r.blade_tip for st in q.m.frames]) for q in (a, b))
    k = min(len(Ha), len(Hb))
    d = np.linalg.norm(Ha[:k] - Hb[:k], axis=2) * 100
    i = a.r.i
    print("格数", len(Ha), len(Hb), "；关节最多差 %.1f 厘米（第 %d 格 %s），平均 %.2f；刀尖最多差 %.1f 厘米" % (
        d.max(), int(d.max(1).argmax()), a.r.names[int(d.max(0).argmax())], d.mean(), np.linalg.norm(Ta[:k] - Tb[:k], axis=1).max() * 100))
    for nm in ("hips", "chest", "hand_R", "hand_L", "foot_R", "foot_L", "head"):
        print("   %-7s 最多差 %.1f 厘米，在第 %d 格" % (nm, d[:, i[nm]].max(), int(d[:, i[nm]].argmax())))
    return a, b


if __name__ == "__main__":
    same(*sys.argv[1:2])
