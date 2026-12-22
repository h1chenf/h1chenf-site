"""把 loco.py 的全套基础动作摊成一格一格的库，再配一套“随按随接”的规则。短片和烘图都从这里拿。

  * 每一格 = 一个 tick（1/60 秒）的身子；每段动作自己记根走了多远。
  * 段和段之间：正常播完就接到指定的下一段；半路上按了别的键，就查一张事先算好的表（Lib.table），
    表里写着“现在这一格，最像哪一段的哪一格，要不要再等一两格”。等不了几格，所以手感是跟手的，也不会一跳。
  * 朝左走不另做：整个人左右镜像。转身是真的转过去，在正好背对 / 正对镜头的那一格换成镜像。
"""
from __future__ import annotations

import math
import os
import pickle

import numpy as np

import loco as LO

PX = LO.PX
RUN_Q = [0.02, 0.10, 0.18, 0.26, 0.34, 0.42]                    # 从跑的哪几格能刹（另一半圈对称，加 0.5）
WALK_STOP_Q = [0.0, 0.08, 0.16, 0.26, 0.36, 0.46, 0.52, 0.60, 0.70, 0.80, 0.90]
WALK_TURN_Q = [0.02, 0.10, 0.18, 0.26, 0.34, 0.42]
SWITCH_Q = [0.0, 0.1, 0.2, 0.3, 0.4]
DODGE_Q = [0.0, 0.1, 0.2, 0.3, 0.4]
half = lambda qs: list(qs) + [q + 0.5 for q in qs]


class Clip:
    def __init__(self, name, sts, root, goal, loop=False, end=None, seq=None):
        self.name, self.sts, self.goal, self.loop, self.end, self.seq = name, sts, goal, loop, end, seq
        self.root = np.asarray(root, float) / PX                # 每一格根走到哪（像素）
        self.n = len(sts)


def feats(man, st, x0):
    """一格的特征点：相对根的位置（画面里的 x、z）。"""
    i, H, R = man.r.i, st["head"], st["Rw"]
    P = [H[i["hips"]], H[i["chest"]], H[i["head"]] + R[i["head"]] @ np.array([0, 0, 0.12]), st["G"], st["wrist"]["L"],
         st["elbow"]["L"], st["elbow"]["R"], st["G"] + st["d"] * man.r.blade_tip * 0.6]
    for s in "RL":
        ge = man.k.geom[s]
        A, Rf = H[i["foot_" + s]], R[i["foot_" + s]]
        P += [H[i["shin_" + s]], A, A + Rf @ (ge["toe"] - ge["ank"])]
    for s in "FB":
        k = i["skirt_%s2" % s]
        P.append(H[k] + R[k] @ (man.r.rt[k] - man.r.rh[k]))
    P = np.array(P)
    P[:, 0] -= x0
    return P[:, [0, 2]]


LEGSWAP = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 8, 9, 10, 14, 15]
WEIGHT = np.array([3, 3, 3, 1.2, 0.8, 0.5, 0.5, 0.7] + [1.6, 2.2, 1.6] * 2 + [0.5, 0.5])


class Lib:
    """全部动作。clips[名字]；frame(名字, 第几格)。"""

    def __init__(self, S=None, log=False):
        S = S or LO.Set()
        self.S, self.m, self.clips = S, S.m, {}
        self._loops()
        self._shots()
        self._index()

    @classmethod
    def cached(cls):
        """算一遍要十几秒：脚本没改过就直接读上次的。"""
        here = os.path.dirname(os.path.abspath(__file__))
        key = tuple(os.path.getmtime(os.path.join(here, f)) for f in ("loco.py", "loco_lib.py", "body3.py"))
        p = os.path.join(os.path.expanduser("~"), ".cache", "taper_loco_lib.pkl")
        if os.path.exists(p):
            with open(p, "rb") as f:
                k, d = pickle.load(f)
            if k == key:
                L = cls.__new__(cls)
                L.__dict__.update(d)
                L.m = LO.Man()
                return L
        L = cls()
        d = {k: v for k, v in L.__dict__.items() if k not in ("S", "m")}
        for c in L.clips.values():
            c.seq = None
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            pickle.dump((key, d), f, 4)
        return L

    def add(self, name, seq, goal, end, upto=None):
        n = seq.n if upto is None else int(upto)
        self.clips[name] = Clip(name, seq.frames[:n + 1], seq.roots[:n + 1], goal, end=end, seq=seq)

    def _loops(self):
        S = self.S
        for k, L in (("walk", S.walk), ("run", S.run)):
            n = int(round(L.g.g["ticks"]))
            n = L.n
            self.clips[k] = Clip(k, [L.frame(j / n, 0.0) for j in range(n)], [L.C * j / n for j in range(n)], k, loop=True)
            self.clips[k].cycle = L.C / PX
        n = S.idle.n
        self.clips["idle"] = Clip("idle", [S.idle.frame(j / n, 0.0) for j in range(n)], [0.0] * n, "idle", loop=True)
        self.clips["idle"].cycle = 0.0

    def _shots(self):
        S, add = self.S, self.add
        B = lambda s: s if hasattr(s, "frames") else (s.build(), s)[1]
        add("起步走", B(S.start_walk()), "walk", ("walk", 0.5))
        add("起步跑", B(S.start_run()), "run", ("run", 0.5))
        for N in "RL":
            add("刹" + N, S.brake(N), "idle", ("idle", 0.0))
        for q in half(RUN_Q):
            s = S.brake_in(q)
            N = "R" if q >= 0.5 else "L"
            add("刹入%.2f" % q, s, "stop", ("刹" + N, S.brake(N).land))
        for q in WALK_STOP_Q:
            add("走停%.2f" % q, S.stop_walk(q), "idle", ("idle", 0.0))
        for q in half(SWITCH_Q):
            s = S.walk_run(q)
            add("走跑%.2f" % q, s, "run", ("run", s.pb % 1.0))
            s = S.run_walk(q)
            add("跑走%.2f" % q, s, "walk", ("walk", s.pb % 1.0))
        add("站转", S.turn_idle(), "back", ("half", +1))
        for q in half(WALK_TURN_Q):
            s = S.turn_walk(q)
            add("走转%.2f" % q, s, "back", ("half", s.sg))
        for N in "RL":
            s = S.turn_run(N)
            add("跑转" + N, s, "back", ("half", "跑转接跑" + N))
            add("跑转接跑" + N, S.turned_run2(N), "run", ("run", 0.25 if N == "R" else 0.75))
        add("转后站", S.turned_idle(), "idle", ("idle", 0.0))
        for sg, k in ((1, "左"), (-1, "右")):
            add("转后走" + k, S.turned_walk(sg), "walk", ("walk", 0.5 if sg > 0 else 0.0))
            add("转后跑" + k, S.turned_run(sg), "run", ("run", 0.5 if sg > 0 else 0.0))
        add("影穿", S.dodge_s, "dodge", ("idle", 0.0))
        add("影穿左", S.dodge_left(), "dodge", ("刹L", S.brake("L").land + 5))
        add("影穿接跑", B(S.dodge_run()), "run", ("run", 0.5))
        add("影穿左接跑", S.dodge_left_run(), "run", ("run", 0.0))
        for ld in "RL":
            s = S.dodge_walk(ld)
            add("影穿%s接走" % ("" if ld == "R" else "左"), s, "walk", ("walk", s.pb % 1.0))
        add("反身影穿前", S.dodge_back(), "dodge", ("half", "反身影穿后"))
        add("反身影穿后", S.dodge_back2(), "dodge", ("影穿", LO.Set.GLIDE))
        for N in "RL":
            for at in (1, 4, 8):
                s = S.dodge_brake(N, at)
                add("刹%s闪%d" % (N, at), s, "dodge", ("影穿" if N == "R" else "影穿左", int(s.into)))
        for kind, nm in (("run", "跑"), ("walk", "走")):
            for q in half(DODGE_Q):
                add("%s反身%.1f" % (nm, q), S.dodge_back_in(kind, q), "dodge", ("half", "反身影穿后"))
            for q in half(DODGE_Q):
                s = S.dodge_in(kind, q)
                add("%s闪%.1f" % (nm, q), s, "dodge", ("影穿" if s.lead == "R" else "影穿左", int(s.into)))

    # ---- 特征和跳转表 ----
    def _index(self):
        self.ids, self.F, self.V, self.goal = [], [], [], []
        man = self.m
        for c in self.clips.values():
            f = np.array([feats(man, st, r * PX if not c.loop else 0.0) for st, r in zip(c.sts, c.root)])
            if c.loop:
                p = np.roll(f, 1, axis=0)
                step = c.cycle / c.n * PX
                v = f - p
                v[:, :, 0] += step
                c.adv = np.full(c.n, c.cycle / c.n)
            else:
                v = np.zeros_like(f)
                d = np.diff(c.root) * PX
                v[1:] = f[1:] - f[:-1]
                v[1:, :, 0] += d[:, None]
                v[0] = self._v0(c.seq, f[0])
                c.adv = np.concatenate([[d[0] / PX], d / PX])
            c.base = len(self.ids)
            self.ids += [(c.name, k) for k in range(c.n)]
            self.F.append(f)
            self.V.append(v)
        self.F, self.V = np.concatenate(self.F), np.concatenate(self.V)
        self.X = self._x(self.F, self.V)
        sw = self.F[:, LEGSWAP], self.V[:, LEGSWAP]
        self.Xs = self._x(*sw)                                  # 左右腿对调
        fl = np.array([-1.0, 1.0])
        self.Xm, self.Xms = self._x(self.F * fl, self.V * fl), self._x(sw[0] * fl, sw[1] * fl)    # 左右镜像

    @staticmethod
    def _x(F, V):
        w = np.sqrt(WEIGHT / WEIGHT.sum())
        return np.concatenate([(F * w[None, :, None]).reshape(len(F), -1), 2.2 * (V * w[None, :, None]).reshape(len(F), -1)], axis=1)

    def _v0(self, s, f0):
        """第 0 格的速度要从上一段里拿（是怎么走到这一格的）。"""
        a, m = s.a, self.m
        if isinstance(a, LO.Mirror):
            A = a.s
            p = [feats(m, A.frames[k], A.roots[k]) for k in (A.n - 1, A.n)]
            v = p[1] - p[0]
            v[:, 0] += A.roots[A.n] - A.roots[A.n - 1]
            v[:, 0] *= -1
            return v[[0, 1, 2, 4, 3, 6, 5, 7, 11, 12, 13, 8, 9, 10, 14, 15]]
        d = a.speed(s.pa)
        ph = a.ahead(s.pa, -1.0, -d)
        v = f0 - feats(m, a.frame(ph, 0.0), 0.0)
        v[:, 0] += d
        return v

    def fid(self, name, k):
        return self.clips[name].base + k

    def dist(self, i, js, flip=False):
        """第 i 格和一批格子差多少（米，加权的均方根，位置 + 速度）。纯黑剪影里左右腿分不出来，对调着像也算像。"""
        A, B = (self.Xm, self.Xms) if flip else (self.X, self.Xs)
        a = np.sqrt(((self.X[js] - A[i]) ** 2).sum(1))
        b = np.sqrt(((self.X[js] - B[i]) ** 2).sum(1)) + 0.012
        return np.minimum(a, b)


# ================================================================ 随按随接
WAIT = 0.0045                                                   # 多等一个 tick 相当于多差多少米（越大越跟手，越小越顺）
MAXWAIT = 8


class Player:
    """和游戏里同一套规则：每个 tick 给方向、跑不跑、闪不闪，告诉你画哪一格、根在哪、要不要镜像。"""

    def __init__(self, lib: Lib, x=0.0, face=1):
        self.L, self.x, self.face = lib, x, face
        self.name, self.k, self.ask = "idle", 0, None
        self.log = []
        self.sets = {g: self._set(g) for g in ("idle", "walk", "run", "back", "dodge", "backdodge")}

    def _set(self, g):
        L, js = self.L, []
        for c in L.clips.values():
            r = None
            if c.goal == g:
                r = range(c.n - (0 if c.loop else 1))
            if c.goal == "stop" and g in ("idle", "back"):
                r = range(c.n - 1)
            if g == "idle" and c.name == "影穿":
                r = range(13, c.n - 1)
            if g == "idle" and c.name == "影穿左":
                r = range(11, c.n - 1)
            if g == "dodge" and c.goal == g:
                r = range(0, 4) if c.name == "影穿" else range(0, 3) if c.name == "反身影穿后" else None if c.name == "影穿左" or "反身" in c.name else range(0, 2)
            if g == "backdodge" and "反身" in c.name and c.name != "反身影穿后":
                r = range(0, 3)
            if r is not None:
                js += [c.base + k for k in r]
        return np.array(js)

    def ok(self, goal, want):
        c = self.L.clips[self.name]
        if c.goal == "dodge":
            land = {"影穿": 13, "影穿左": 11}.get(self.name)
            if want == "dodge-new":
                return land is not None and self.k > land + 4    # 刚闪完要缓一口气（冷却）才能再闪
            if land is None or self.k < land:
                return True                                     # 蹬出去了就不能改
            return want in ("idle", "dodge")
        if want == "dodge-new":
            return True
        if c.goal == "stop":
            return want in ("idle", "back")
        return c.goal == want or c.goal == "back"               # 开始转身了就转完（朝向在按下的时候已经算换过来了）

    def best(self, want, flip=False):
        """从现在这一格起，最多等 MAXWAIT 格：什么时候跳、跳到哪一格，最不显。闪最多等两格。
        往身后闪：要么接“反身影穿”（人转过去），要么（正转到一半的时候）直接翻成镜像。"""
        L, c, b = self.L, self.L.clips[self.name], (9e9, 0, 0, 0.0, False)
        for js, fl in ((self.sets["backdodge"], False), (self.sets["dodge"], True)) if flip else ((self.sets[want], False),):
            for w in range((2 if want == "dodge" else MAXWAIT) + 1):
                k = self.k + w
                if c.loop:
                    k %= c.n
                elif k >= c.n:
                    break
                if c.goal == "dodge" and k < {"影穿": 13, "影穿左": 11}.get(self.name, 999):
                    continue
                d = L.dist(c.base + k, js, fl)
                j = int(d.argmin())
                q = float(d[j]) + (2.5 if want == "dodge" else 1.0) * WAIT * w + (0.10 if fl else 0.0)
                if q < b[0]:
                    b = (q, w, int(js[j]), float(d[j]), fl)
        return b

    def tick(self, dir=0, run=False, dodge=False):
        L = self.L
        want = "idle" if dir == 0 else ("run" if run else "walk") if dir == self.face else "back"
        c = L.clips[self.name]
        if dodge and self.ok(c.goal, "dodge-new"):
            self.ask = dir if dir else self.face                # 记住要往哪边闪
        flip = False
        if self.ask is not None:
            want, flip = "dodge", self.ask != self.face
        jumped = None
        if want == "dodge" or not self.ok(c.goal, want):
            b = self.best(want, flip)
            if b[1] == 0:
                jumped = (self.name, self.k, L.ids[b[2]], b[3], want + ("翻" if flip else ""))
                self.name, self.k = L.ids[b[2]]
                c = L.clips[self.name]
                self.log.append(jumped)
                if want == "dodge":
                    self.ask = None
                    if b[4]:
                        self.face = -self.face
        # 往前走一格
        self.k += 1
        if self.k >= c.n:
            if c.loop:
                self.k = 0
            else:
                self._end(c, dir, run, want)
                c = L.clips[self.name]
        self.x += self.face * float(c.adv[self.k])
        return c.sts[self.k], c.name, self.k, jumped

    def _end(self, c, dir, run, want):
        """一段播完：接指定的下一段。落点是下一段的“这一格 + 1”（最后一格和下一段的起点是同一个姿势）。"""
        e = c.end
        if c.goal == "stop" and want == "back":
            e = ("跑转" + e[0][-1], 0)
        if e[0] == "half":
            self.face = -self.face
            sg = e[1]
            if isinstance(sg, str):
                e = (sg, 0)
            elif dir == self.face:
                e = (("转后跑" if run else "转后走") + ("左" if sg > 0 else "右"), 0)
            else:
                e = ("转后站", 0) if sg > 0 else ("转后走右", 0)
        n = self.L.clips[e[0]]
        k = e[1] * n.n if n.loop else e[1]
        self.name, self.k = e[0], int(round(k + 1)) % n.n


if __name__ == "__main__":
    import time
    t = time.time()
    L = Lib()
    tot = 0
    for c in L.clips.values():
        tot += c.n
        print("%-10s %3d 格 %6.1f px  目标 %-6s 之后 %s" % (c.name, c.n, c.root[-1], c.goal, c.end))
    print("一共", tot, "格，用时 %.1f 秒" % (time.time() - t))
