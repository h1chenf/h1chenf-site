"""把 loco.py 的全套基础动作摊成一格一格的库，再配一套“随按随接”的规则。短片和烘图都从这里拿。

  * 每一格 = 一个 tick（1/60 秒）的身子；每段动作自己记根走了多远。
  * 段和段之间：正常播完就接到指定的下一段；半路上按了别的键，就查一张事先算好的表（Lib.table），
    表里写着“现在这一格，最像哪一段的哪一格，要不要再等一两格”。等不了几格，所以手感是跟手的，也不会一跳。
  * 朝左走不另做：整个人左右镜像。转身是真的转过去，在正好背对 / 正对镜头的那一格换成镜像。
  * 起跳、腾空、落地（loco_air.py）排在最后面：按了跳查 Rules.jump，脚沾地查 Rules.land，半空按影穿查 Rules.dash；
    腾空那两条带子不按 tick 走，按正往上 / 往下多快取格。
"""
from __future__ import annotations

import math
import os
import pickle

import numpy as np

import loco as LO
import loco_air as AIR

PX = LO.PX
RUN_Q = [0.02, 0.10, 0.18, 0.26, 0.34, 0.42]                    # 从跑的哪几格能刹（另一半圈对称，加 0.5）
PIVOT_J = range(0, 36, 2)                                       # 从跑的哪几格能直接拧过去往回跑：隔一格一份，按下最多等一格
WALK_STOP_Q = [0.0, 0.08, 0.16, 0.26, 0.36, 0.46, 0.52, 0.60, 0.70, 0.80, 0.90]
WALK_TURN_Q = [0.02, 0.10, 0.18, 0.26, 0.34, 0.42]
SWITCH_Q = [0.0, 0.1, 0.2, 0.3, 0.4]
DASH_K = [5, 11, 22, 36]                                        # 腾空到第几格按了影穿：一条带子做四种
DASH_BACK_K = [8, 22, 36]
DODGE_Q = [0.0, 0.1, 0.2, 0.3, 0.4]
half = lambda qs: list(qs) + [q + 0.5 for q in qs]


class Clip:
    def __init__(self, name, sts, root, goal, loop=False, end=None, seq=None):
        self.name, self.sts, self.goal, self.loop, self.end, self.seq = name, sts, goal, loop, end, seq
        self.root = np.asarray(root, float) / PX                # 每一格根走到哪（像素）
        self.n = len(sts)
        self.lift = np.array([seq.rise(k) for k in range(self.n)]) if seq is not None else np.zeros(self.n)      # 根离地多高（米）


def feats(man, st, x0, z0=0.0):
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
    P[:, 2] -= z0
    return P[:, [0, 2]]


LEGSWAP = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 13, 8, 9, 10, 14, 15]
TURNED = [0, 1, 2, 4, 3, 6, 5, 7, 11, 12, 13, 8, 9, 10, 14, 15]   # 转到一半换成镜像：左手变右手，左腿变右腿
WEIGHT = np.array([3, 3, 3, 1.2, 0.8, 0.5, 0.5, 0.7] + [1.6, 2.2, 1.6] * 2 + [0.5, 0.5])


class Lib:
    """全部动作。clips[名字]；frame(名字, 第几格)。"""

    def __init__(self, S=None, note=None):
        """note(这一段, 整套) = 每段刚算完、还带着 Seq 的时候顺手查点什么，结果记在 clip.note 里（loco_check.py 用）。"""
        S = S or LO.Set()
        self.S, self.m, self.clips, self.note = S, S.m, {}, note
        self._loops()
        self._parallel([self._shots, self._turns, self._dodges, self._air])
        self._index()

    def _parallel(self, parts):
        """几摊互不相干，各开一个进程同时算（一个个来要一分钟）。每摊只往 clips 里加东西，按这里的先后并回来。"""
        base = dict(self.clips)
        pipes = []
        for f in parts:
            r, w = os.pipe()
            pid = os.fork()
            if pid == 0:
                code = 1
                try:
                    os.close(r)
                    self.clips, self.lands, self.mind = {}, [], []
                    f()
                    for c in self.clips.values():               # 过渡本身带着一堆函数，传不回去：要用的先算好
                        c.v0 = self._v0(c.seq, feats(self.m, c.sts[0], c.root[0] * PX, c.lift[0]))
                        c.note = self.note(c, self.S) if self.note else None
                        c.seq = None
                    with os.fdopen(w, "wb") as o:
                        pickle.dump((self.clips, self.lands, self.mind), o, 4)
                    code = 0
                except BaseException:
                    import traceback
                    traceback.print_exc()
                finally:
                    os._exit(code)
            os.close(w)
            pipes.append((pid, os.fdopen(r, "rb"), f.__name__))
        bad = []
        for pid, r, nm in pipes:
            data = r.read()
            if os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) != 0:
                bad.append(nm)
                continue
            part, lands, mind = pickle.loads(data)
            if lands:
                self.ground, self.lands, self.mind = list(base), lands, mind      # 腾空落地排在最后：前面的都是贴着地的
            base.update(part)
        if bad:
            raise RuntimeError("这几摊没算出来：" + "、".join(bad))
        self.clips = base

    @classmethod
    def cached(cls):
        """算一遍要十几秒：脚本没改过就直接读上次的。"""
        here = os.path.dirname(os.path.abspath(__file__))
        key = tuple(os.path.getmtime(os.path.join(here, f)) for f in ("loco.py", "loco_air.py", "loco_lib.py", "body3.py", "toes.py", "loco_human.json"))
        p = os.path.join(os.path.expanduser("~"), ".cache", "taper_loco_lib%s.pkl" % ("_empty" if LO.EMPTY else ""))
        if os.path.exists(p):
            with open(p, "rb") as f:
                k, d = pickle.load(f)
            if k == key:
                L = cls.__new__(cls)
                L.__dict__.update(d)
                L.m = LO.Man()
                return L
        L = cls()
        d = {k: v for k, v in L.__dict__.items() if k not in ("S", "m", "note")}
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

    def _turns(self):
        S, add = self.S, self.add
        B = lambda s: s if hasattr(s, "frames") else (s.build(), s)[1]
        add("站转", S.turn_idle(), "back", ("half", +1))
        for q in half(WALK_TURN_Q):
            s = S.turn_walk(q)
            add("走转%.2f" % q, s, "back", ("half", s.sg))
        for N in "RL":
            add("跑转" + N, S.turn_run(N), "back", ("half", N))
            for at in (1, 5):                                   # 松了方向键、刹到一半才往回按
                add("刹%s转%d" % (N, at), S.pivot_brake(N, at), "back", ("half", N))
            for at in (2, 5):                                   # 刚拧过来又往回拧（左右来回按）；再往后和跑起来一样，用上面那些
                add("跑转接跑%s转%d" % (N, at), S.pivot(N, S.turned_run2(N), float(at), "跑转接跑%s转%d" % (N, at)), "back", ("half", N))
            s = S.turned_run2(N)
            add("跑转接跑" + N, s, "run", ("run", s.pb % 1.0))
            add("跑转接走" + N, S.turned_run_walk(N), "walk", ("walk", 0.5 if N == "R" else 0.0))
            add("跑转接站" + N, S.turned_run_stop(N), "idle", ("idle", 0.0))
        for q in half(RUN_Q):                                   # 键盘上往回跑，多半是先松开这边、隔几格才按下那边：刚开始刹就能拧
            N, s = "R" if q >= 0.5 else "L", S.brake_in(q)
            add("刹入%.2f转" % q, S.pivot(N, s, 3.0, "刹入%.2f转" % q), "back", ("half", N))
        for at in (4, 8, 12):                                   # 刚起跑就往回按
            add("起步跑转%d" % at, S.pivot("L", B(S.start_run()), float(at), "起步跑转%d" % at), "back", ("half", "L"))
        for nm, N, A, t0 in (("影穿", "R", S.dodge_s, 13), ("影穿左", "L", S.dodge_left(), 11)):      # 闪过去一落地就往回按：前面那只脚正蹬着，直接拧
            for at in (0, 3, 7):
                add("%s转%d" % (nm, at), S.pivot(N, A, float(t0 + at), "%s转%d" % (nm, at)), "back", ("half", N))
        for nm, A, ats in (("影穿接跑", B(S.dodge_run()), ((1, "R"), (6, "L"), (10, "L"))), ("影穿左接跑", B(S.dodge_left_run()), ((1, "L"), (6, "R"), (10, "R")))):      # 落地接着跑了几格才往回按
            for at, N in ats:
                add("%s转%d" % (nm, at), S.pivot(N, A, float(at), "%s转%d" % (nm, at)), "back", ("half", N))
        for j in PIVOT_J:
            if j not in S.PIVOT_REF.values():
                s = S.pivot_run(j)
                add("跑拧%d" % j, s, "back", ("half", s.N))
        add("转后站", S.turned_idle(), "idle", ("idle", 0.0))
        for sg, k in ((1, "左"), (-1, "右")):
            add("转后走" + k, S.turned_walk(sg), "walk", ("walk", 0.5 if sg > 0 else 0.0))
            add("转后跑" + k, S.turned_run(sg), "run", ("run", 0.5 if sg > 0 else 0.0))

    def _dodges(self):
        S, add = self.S, self.add
        B = lambda s: s if hasattr(s, "frames") else (s.build(), s)[1]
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
            for at in (0, 3, 7):
                add("刹%s反身%d" % (N, at), S.dodge_back_brake(N, at), "dodge", ("half", "反身影穿后"))
        for nm, A, sg in (("转后闪左", S.turn_idle(), 1), ("转后闪右", S._ref_toward(), -1), ("跑转接闪R", S.turn_run("R"), 1), ("跑转接闪L", S.turn_run("L"), -1)):
            s = S.dodge_turned(A, sg, nm)
            add(nm, s, "dodge", ("影穿" if s.lead == "R" else "影穿左", int(s.into)))
        for nm, A, at in (("起步跑", S.start_run(), 3), ("起步跑", S.start_run(), 7), ("跑转接跑R", S.turned_run2("R"), 3), ("转后跑右", S.turned_run(-1), 7)):
            s = S.dodge_from(A, float(at), "%s闪%d" % (nm, at))
            add("%s闪%d" % (nm, at), s, "dodge", ("影穿" if s.lead == "R" else "影穿左", int(s.into)))
        for N in "RL":                                          # 半路改主意：刹到一半又跑 / 改成走
            for at in (1, 5, 9):
                A = S.brake(N)
                add("刹%s又跑%d" % (N, at), S.run_from(A, float(A.land + at), "刹%s又跑%d" % (N, at)), "run", ("run", 0.5 if N == "R" else 0.0))
                add("刹%s改走%d" % (N, at), S.walk_from(A, float(A.land + at), "刹%s改走%d" % (N, at)), "walk", ("walk", 0.5 if N == "R" else 0.0))
        for at in (3, 6, 9):
            add("起步跑停%d" % at, S.stop_from(S.start_run(), float(at), "起步跑停%d" % at), "idle", ("idle", 0.0))
        for nm, A, pb in (("影穿", S.dodge_s, 0.5), ("影穿左", S.dodge_left(), 0.0)):      # 闪完晚一点才按方向
            t0 = LAND[nm] + 3.0
            add(nm + "晚跑", S.run_from(A, t0, nm + "晚跑"), "run", ("run", pb))
            add(nm + "晚走", S.walk_from(A, t0, nm + "晚走"), "walk", ("walk", pb))
        for kind, nm in (("run", "跑"), ("walk", "走")):
            for q in half(DODGE_Q):
                add("%s反身%.1f" % (nm, q), S.dodge_back_in(kind, q), "dodge", ("half", "反身影穿后"))
            for q in half(DODGE_Q):
                s = S.dodge_in(kind, q)
                add("%s闪%.1f" % (nm, q), s, "dodge", ("影穿" if s.lead == "R" else "影穿左", int(s.into)))

    # ---- 起跳、腾空、落地 ----
    def _air(self):
        J, add = AIR.Jumps(self.S), self.add
        top = AIR.K_CAP + 1                                     # 带子做到按最快速度往下落为止
        for s in (J.hop, J.leap):
            add(s.name, s, "air", (s.name, top - 1), upto=top - 1)
        for s in J.takeoffs():
            add(s.name, s, "air", ((s.b.s if isinstance(s.b, AIR.Swap) else s.b).name, s.n))
        s = J.dash_out()
        add(s.name, s, "air", ("跨", int(round(s.pb))))
        for s in J.spins():                                     # 半空掉头：最后一格 = 镜像的带子，直接换过去，不用另画
            add(s.name, s, "airturn", (s.strip.name, int(s.k0) + s.n), upto=s.n - 1)
        for st in (J.hop, J.leap):
            for k in DASH_K:
                s = J.dash_in(st, k)
                add(s.name, s, "airdash", ("影穿", int(s.into)))
        for st in (J.hop, J.leap):                              # 半空往身后闪
            for k in DASH_BACK_K:
                s = J.dash_back(st, k)
                add(s.name, s, "airback", ("half", ("影穿", int(s.into))))
        for g, ss in (("idle", (J.hop_stand(), J.hop_stand(True), J.leap_stand())), ("walk", (J.hop_walk(), J.leap_walk())), ("run", (J.hop_run(), J.leap_run()))):
            for s in ss:
                add(s.name, s, g, (g, s.pb % 1.0))
        self.lands = [n for n in self.clips if "落" in n and self.clips[n].goal in GOALS]
        B, S, self.mind = len(self.clips), self.S, []           # 落住了还蹲着，又想走、想跑：从蹲着的样子直接蹬出去
        for A, ats in ((J.hop_stand(), (3, 7)), (J.hop_stand(True), (4, 9))):
            for at in ats:
                for f, g, w in ((S.walk_from, "walk", "改走"), (S.run_from, "run", "又跑")):
                    nm = "%s%s%d" % (A.name, w, at)
                    add(nm, f(A, float(at), nm), g, (g, 0.5))
        self.mind = list(self.clips)[B:]
        for nm, A, at in (("落站", J.hop_stand(), 5), ("重落站", J.hop_stand(True), 8), ("跨落站", J.leap_stand(), 5)):      # 蹲着又闪
            s = S.dodge_from(A, float(at), nm + "闪")
            add(nm + "闪", s, "dodge", ("影穿" if s.lead == "R" else "影穿左", int(s.into)))
            self.mind.append(nm + "闪")
        for nm, A, ats, n in (("落站", J.hop_stand(), (2, 7, 12), 8), ("重落站", J.hop_stand(True), (3, 9, 15), 9), ("跨落站", J.leap_stand(), (3, 8, 13), 8)):      # 蹲着又往回
            for at in ats:
                add("%s转%d" % (nm, at), S.turn_from(A, float(at), "%s转%d" % (nm, at), n), "back", ("half", +1))
                self.mind.append("%s转%d" % (nm, at))
        for nm, A, ats in (("跨落跑", J.leap_run(), ((1, "R"), (5, "L"), (8, "L"))), ("跳落跑", J.hop_run(), ((3, "L"), (8, "L"), (12, "L")))):      # 落地正接着跑，又往回按
            for at, N in ats:
                add("%s转%d" % (nm, at), S.pivot(N, A, float(at), "%s转%d" % (nm, at)), "back", ("half", N))
                self.mind.append("%s转%d" % (nm, at))

    # ---- 特征和跳转表 ----
    def _index(self):
        self.ids, self.F, self.V, self.goal = [], [], [], []
        man = self.m
        for c in self.clips.values():
            f = np.array([feats(man, st, r * PX if not c.loop else 0.0, z) for st, r, z in zip(c.sts, c.root, c.lift)])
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
                v[0] = c.v0
                c.adv = np.concatenate([[d[0] / PX], d / PX])
            c.base = len(self.ids)
            self.ids += [(c.name, k) for k in range(c.n)]
            self.F.append(f)
            self.V.append(v)
        self.F, self.V = np.concatenate(self.F), np.concatenate(self.V)
        fl = np.array([-1.0, 1.0])
        self.X, self.Xs, self.Xm, self.Xms = self._rows(self.F, self.V)
        self.Xt = self._x(self.F[:, TURNED] * fl, self.V[:, TURNED] * fl)                          # 转到一半的那一格换成镜像

    @classmethod
    def _rows(cls, F, V):
        """拿来比的四种样子：原样、左右腿对调、左右镜像、镜像再对调腿。"""
        fl = np.array([-1.0, 1.0])
        sw = F[:, LEGSWAP], V[:, LEGSWAP]
        return cls._x(F, V), cls._x(*sw), cls._x(F * fl, V * fl), cls._x(sw[0] * fl, sw[1] * fl)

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
            return v[TURNED]
        d = a.speed(s.pa)
        ph = a.ahead(s.pa, -1.0, -d)
        v = f0 - feats(m, a.frame(ph, 0.0), 0.0, a.rise(ph) if hasattr(a, "rise") else 0.0)
        v[:, 0] += d
        return v

    def fid(self, name, k):
        return self.clips[name].base + k

    def dist(self, i, js, flip=False, half=False, rows=None):
        """第 i 格和一批格子差多少（米，加权的均方根，位置 + 速度）。纯黑剪影里左右腿分不出来，对调着像也算像。
        flip = 换成镜像再比；half = 这一格正好转到一半，两只手也对调；rows = 这一格另外算好的四种样子。"""
        if half:
            return np.sqrt(((self.X[js] - self.Xt[i]) ** 2).sum(1))
        q = rows or (self.X[i], self.Xs[i], self.Xm[i], self.Xms[i])
        A, B = q[2:] if flip else q[:2]
        a = np.sqrt(((self.X[js] - A) ** 2).sum(1))
        b = np.sqrt(((self.X[js] - B) ** 2).sum(1)) + 0.012
        return np.minimum(a, b)


# ================================================================ 随按随接
WAIT = 0.0045                                                   # 多等一个 tick 相当于多差多少米（越大越跟手，越小越顺）
MAXWAIT = 8
LAND = {"影穿": 13, "影穿左": 11}                               # 闪避落地是第几格：落地前不许改
DODGE_CD = 34                                                   # 蹬出去到能再闪隔几个 tick（和现行版本一样：0.22 秒 + 冷却 0.35 秒）
HEAVY = 49                                                      # 带子的第几格以后算从高处落（往下 440 像素/秒）
GOALS = ("idle", "walk", "run", "backwalk", "backrun", "dodge", "backdodge")


class Rules:
    """现在画着这一格、想换去做别的：等几个 tick、跳到哪一格最不显。只看这一格和想做什么，所以能事先算成一张表给游戏用。"""

    def __init__(self, lib: Lib):
        self.L, self.memo = lib, {}
        self.sets = {g: self._set(g) for g in ("idle", "walk", "run", "back", "dodge", "backdodge")}
        half = [(c.name, "run" if "跑" in n[2:] else "walk") for n, c in lib.clips.items() if n[:3] in ("转后走", "转后跑") or n[:4] in ("跑转接跑", "跑转接走")]
        self.lsets = {g: np.array([lib.clips[n].base + k for ns, k0 in ((lib.lands, 3), (lib.mind, 0)) for n in ns if lib.clips[n].goal == g for k in range(k0, lib.clips[n].n - 1 if g not in ("dodge", "back") else 2)])
                      for g in ("idle", "walk", "run", "dodge", "back")}
        self._air_sets()
        self.sets.update({"half" + g: np.array([lib.clips[n].base + k for n, w in half if w == g for k in range(3)]) for g in ("walk", "run")})

    def _set(self, g):
        """想做 g 的话，可以从哪些格子接进去。"""
        js = []
        for nm in self.L.ground:                                # 落地那几段只给落地的时候用：走着停下来不会变成“刚跳下来”
            c, r = self.L.clips[nm], None
            if c.goal == g:
                r = range(c.n - (0 if c.loop else 1))
            if c.goal == "stop" and g == "idle":
                r = range(c.n - 1)
            if g == "idle" and c.name in LAND:
                r = range(LAND[c.name], c.n - 1)
            if g == "dodge" and c.goal == g:
                r = range(0, 4) if c.name == "影穿" else range(0, 3) if c.name == "反身影穿后" else None if c.name == "影穿左" or "反身" in c.name else range(0, 2)
            if g == "backdodge" and "反身" in c.name and c.name != "反身影穿后":
                r = range(0, 3)
            if r is not None:
                js += [c.base + k for k in r]
        return np.array(js)

    def ok(self, name, k, want):
        """这一格本来就在做想做的事（或者还不能改），不用跳。"""
        c = self.L.clips[name]
        if c.goal in ("airdash", "airback"):                    # 半空影穿的头几格：贴着地了也先掠出去
            return want != "dodge-new"
        if c.goal == "dodge":
            land = LAND.get(name)
            if want == "dodge-new":
                return land is not None and k > land + 4        # 刚闪完要缓一口气（冷却）才能再闪
            if land is None or k < land:
                return True                                     # 蹬出去了就不能改
            return want in ("idle", "dodge")
        if want == "dodge-new":
            return True
        if c.goal == "stop":
            return want == "idle"
        return c.goal == want or c.goal == "back"               # 开始转身了就转完

    def after(self, name, want):
        """一段播完接哪：(名字, 第几格, 朝向翻不翻)。want = 播完时想做什么（转身以后按新朝向算）。"""
        c = self.L.clips[name]
        e, flip = c.end, False
        if e[0] == "half":
            flip, h = True, e[1]
            if h in ("R", "L"):
                e = ("跑转接" + dict(run="跑", walk="走").get(want, "站") + h, 0)
            elif isinstance(h, str):
                e = (h, 0)
            elif isinstance(h, tuple):
                e = h
            elif want in ("walk", "run"):
                e = (("转后跑" if want == "run" else "转后走") + ("左" if h > 0 else "右"), 0)
            else:
                e = ("转后站", 0) if h > 0 else ("转后走右", 0)
        n = self.L.clips[e[0]]
        return e[0], int(round(e[1] * n.n if n.loop else e[1])) % n.n, flip

    def best(self, name, k, want):
        """返回 (要等几个 tick, 跳到哪一格的编号, 差多少米, 朝向翻不翻)。最多等 MAXWAIT 格；闪最多等两格，
        往身后闪要是正在转身或者正要刹住，可以等到转到一半 / 脚落地（四格以内），那时候蹬才有根。
        往身后闪有两种：接“反身”（人转过去），或者正好转到一半的那一格直接按新朝向蹬出去。"""
        q = (name, k, want)
        if q in self.memo:
            return self.memo[q]
        L, c0, b = self.L, self.L.clips[name], (9e9, 0, 0, 0.0, False)
        dodge = want in ("dodge", "backdodge")
        fresh = lambda js, g: np.concatenate([js, self.lsets[g]]) if (name in L.lands or name in L.mind) and g in self.lsets else js      # 刚落地、人还蹲着，又改了主意
        low = self.low.get(c0.base + k)
        most = 0 if low else 4 if want == "backdodge" and c0.goal in ("back", "stop") else 2 if dodge else MAXWAIT
        wait = WAIT * (2.5 if dodge else 5.0 if want[:4] == "back" else 2.0 if c0.goal == "run" and want == "idle" else 1.0)     # 回头：宁可接得糙一点也别等，多等一格就多冲 7 厘米；跑着松手也别拖
        for w in range(most + 1):
            c = L.clips[name]
            if not (c.goal == "dodge" and k < LAND.get(name, 999)):
                half = not c.loop and k == c.n - 1 and c.end[0] == "half"
                if half and c.goal == "back":                    # 正好转到一半：换成新朝向再比
                    sets = ((self.sets["dodge"], True, 0.0),) if want == "backdodge" else ()
                elif want == "backdodge":
                    sets = ((self.sets["backdodge"], False, 0.0), (self.sets["dodge"], True, 0.10))
                elif want[:4] == "back":                        # 刚转过来又往回按：人还侧着，换成镜像就是往回转的后半
                    sets = ((fresh(self.sets["back"], "back"), False, 0.0), (self.sets["half" + want[4:]], True, 0.02))
                else:
                    sets = ((fresh(self.sets[want], want), False, 0.0),)
                for js, fl, more in sets:
                    d = L.dist(c.base + k, js, fl, half and fl, low)
                    j = int(d.argmin())
                    v = float(d[j]) + wait * w + more
                    if v < b[0]:
                        b = (v, w, int(js[j]), float(d[j]), fl)
                if half:                                        # 再往后就是转过来以后的事了
                    break
            k += 1
            if k >= c.n:
                if c.loop:
                    k = 0
                elif c.end[0] == "half":
                    break
                else:
                    name, k, _ = self.after(name, "idle")
                    k = (k + 1) % L.clips[name].n
        self.memo[q] = b[1:]
        return self.memo[q]


    # ---- 起跳、落地 ----
    def _air_sets(self):
        """起跳：头两三格都能接（按世界里的高度比：脚还踩着地）。落地：头三格。"""
        L, F = self.L, np.array([1.0, 1.0])
        self.jsets, self.jx, self.lands = {}, {}, {}
        fast = [n for n, c in L.clips.items() if c.goal == "air" and c.end[0] == "跨" and n not in ("跨", "掠落")]
        slow = ["跳"] + [n for n, c in L.clips.items() if c.goal == "air" and c.end[0] == "跳" and n != "跳"]
        for m, ns in (("hop", slow), ("leap", fast)):
            js = np.array([L.clips[n].base + k for n in ns for k in range(3)])
            z = np.array([L.clips[n].lift[k] for n in ns for k in range(3)])
            dz = np.array([L.clips[n].lift[k] - L.clips[n].lift[max(k - 1, 0)] for n in ns for k in range(3)])
            f, v = L.F[js].copy(), L.V[js].copy()
            f[:, :, 1] += z[:, None]
            v[:, :, 1] += dz[:, None]
            self.jsets[m], self.jx[m] = js, L._x(f, v)
        for g in ("idle", "walk", "run"):
            self.lands[g] = np.array([L.clips[n].base + k for n in L.lands if L.clips[n].goal == g and n != "重落站" for k in range(3)])
        self.heavy = np.array([L.clips["重落站"].base + k for k in range(3)])
        self.turns = np.array([c.base for c in L.clips.values() if c.goal == "airturn"])
        self.low = {}                                           # 起跳头几格脚还踩着地：这时候按影穿当贴着地闪，按离地多高比，不按离根多高
        for c in L.clips.values():
            for k in range(c.n if c.goal == "air" else 0):
                if any(q["on"] for q in c.sts[k]["c"]["st"].values()):
                    i, up = slice(c.base + k, c.base + k + 1), np.array([0.0, 1.0])
                    self.low[c.base + k] = [r[0] for r in L._rows(L.F[i] + up * c.lift[k], L.V[i] + up * (c.lift[k] - c.lift[max(k - 1, 0)]))]

    def jump(self, name, k, run, back=False):
        """这一格按了跳：从哪一格接起（返回的那一格 = 现在这一格的样子，下一个 tick 放它的后一格），差多少米，朝向翻不翻。
        back = 想往画的反方向跳：先照现在的朝向往上蹬，到了半空再掉头；转身转到一半的，有时候当场换成镜像更顺。"""
        if back:
            a, b = self._jump(name, k, False, False), self._jump(name, k, run, True)
            return a if a[1] + 0.10 < b[1] else b
        return self._jump(name, k, run, False)

    def _jump(self, name, k, run, flip):
        L, m = self.L, "leap" if run else "hop"
        i = L.fid(name, k)
        js, T = self.jsets[m], self.jx[m]
        late = 0.006 * np.array([L.ids[j][1] for j in js])      # 从第一格接最好：越往后，身子和根差得越多
        if not run:                                             # 跑着刚松手就跳：身子还在跑，直接跨起来比硬收成站姿顺
            js, T = np.concatenate([js, self.jsets["leap"]]), np.concatenate([T, self.jx["leap"]])
            late = np.concatenate([late, 0.06 + 0.006 * np.array([L.ids[j][1] for j in self.jsets["leap"]])])
        A, B = (L.Xm[i], L.Xms[i]) if flip else (L.X[i], L.Xs[i])
        if flip and L.clips[name].goal == "back" and k >= L.clips[name].n - 4:      # 贴着地转身，人已经侧过来了：和转到一半一样，两只手也对调
            A = L.Xt[i]
        d = np.minimum(np.sqrt(((T - A) ** 2).sum(1)), np.sqrt(((T - B) ** 2).sum(1)) + 0.012) + late
        j = int(d.argmin())
        return int(js[j]), float(d[j]), flip

    def land(self, name, k, want):
        """半空的这一格脚沾地了：接哪一格。掉头掉到一半的，按新朝向接。"""
        L = self.L
        js = self.heavy if want == "idle" and name == "跳" and k >= HEAVY else self.lands[want]
        d = L.dist(L.fid(name, k), js, L.clips[name].goal == "airturn")
        j = int(d.argmin())
        return int(js[j]), float(d[j])

    def dash(self, name, k, back):
        """半空的这一格按了影穿：接哪一格，差多少米，朝向翻不翻。back = 往画的反方向闪：一边掠一边拧过去；掉头已经快掉完的，直接按新朝向掠。"""
        L, i = self.L, self.L.fid(name, k)
        front = np.array([c.base for c in L.clips.values() if c.goal == "airdash"])
        turn = np.array([c.base + q for c in L.clips.values() if c.goal == "airback" for q in range(4 if L.clips[name].goal == "airturn" else 1)])
        b = (9e9, 0, False)
        for js, fl in (((turn, False), (front, True)) if back else ((front, False),)):
            d = L.dist(i, js, fl)
            j = int(d.argmin())
            b = min(b, (float(d[j]), int(js[j]), fl))
        return b[1], b[0], b[2]

    def turn(self, name, k):
        """半空的这一格想掉头：等几个 tick、从哪段掉头的第 0 格接起，差多少米。起跳蹬地那几格、闪完人还横着的时候，先等一等。"""
        L, b = self.L, (9e9, 0, 0, 0.0)
        for w in range(13):
            d = L.dist(L.fid(name, k), self.turns)
            j = int(d.argmin())
            v = float(d[j]) + WAIT * 3 * w                       # 人已经往回飞了，别磨蹭
            if v < b[0]:
                b = (v, w, int(self.turns[j]), float(d[j]))
            c = L.clips[name]
            name, k = (name, k + 1) if k + 1 < c.n else (c.end[0], min(c.end[1] + 1, L.clips[c.end[0]].n - 1))
        return b[1:]


class Player:
    """和游戏里（hero_loco.gd）同一套规则：每个 tick 给方向、跑不跑、闪不闪，告诉你画哪一格、根在哪、要不要镜像。
    face = 画出来朝哪边；look = 想朝哪边（按下就变，点一下反方向也会把身子转过去）。"""

    def __init__(self, lib: Lib, x=0.0, face=1):
        self.L, self.R, self.x, self.face, self.look = lib, Rules(lib), x, face, face
        self.name, self.k, self.ask, self.cd = "idle", 0, None, 0
        self.log = []

    def want(self, dir, run, face):
        if dir == 0:
            return "idle" if self.look == face else "backwalk"
        return ("" if dir == face else "back") + ("run" if run else "walk")

    def tick(self, dir=0, run=False, dodge=False):
        L, R = self.L, self.R
        if dir:
            self.look = dir
        self.cd = max(self.cd - 1, 0)
        if dodge and self.cd == 0 and R.ok(self.name, self.k, "dodge-new"):
            self.ask, self.cd = self.look, DODGE_CD             # 记住要往哪边闪
        want = self.want(dir, run, self.face)
        if self.ask is not None:
            want = "dodge" if self.ask == self.face else "backdodge"
        jumped = None
        if self.ask is not None or not R.ok(self.name, self.k, want):
            w, j, d, fl = R.best(self.name, self.k, want)
            if w == 0:
                jumped = (self.name, self.k, L.ids[j], d, want + ("翻" if fl else ""))
                self.name, self.k = L.ids[j]
                self.log.append(jumped)
                self.ask = None
                if fl:
                    self.face = -self.face
        # 往前走一格
        c = L.clips[self.name]
        self.k += 1
        if self.k >= c.n:
            if c.loop:
                self.k = 0
            else:                                               # 落点是下一段的“这一格 + 1”（最后一格和下一段的起点是同一个姿势）
                if c.end[0] == "half":                          # 转过来以后按新朝向算；还得再转回去的，先站住
                    want = self.want(dir, run, -self.face)
                    want = "idle" if want[:4] == "back" else want
                else:
                    want = "idle" if self.ask is not None else want
                self.name, k, fl = R.after(self.name, want)
                if fl:
                    self.face = -self.face
                c = L.clips[self.name]
                self.k = (k + 1) % c.n
        self.x += self.face * float(c.adv[self.k])
        return c.sts[self.k], c.name, self.k, jumped


if __name__ == "__main__":
    import time
    t = time.time()
    L = Lib()
    tot = 0
    for c in L.clips.values():
        tot += c.n
        print("%-10s %3d 格 %6.1f px  目标 %-6s 之后 %s" % (c.name, c.n, c.root[-1], c.goal, c.end))
    print("一共", tot, "格，用时 %.1f 秒" % (time.time() - t))
