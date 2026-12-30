"""主角的脚多一节脚趾（12-24）。

原来的骨架脚是一整块硬板，脚跟一抬就是绕脚尖转。这里在脚掌根（脚踝往前 11.5 厘米）加一个关节：
脚跟抬起来的时候，脚掌绕着这个关节立起来，脚趾压在地上不动。

只有用 `ToeStage` 写的招有这一节。`body3.Rig3`、`score.HeroStage` 都没改，原来的招烘出来和以前一样。
`../protagonist/v4/` 里的骨架文件也没动：脚趾是读进骨架以后在这里分出来的（脚上的点按在脚掌根前面多远，从脚那根骨头分给脚趾）。

    s = ToeStage("招名", 格数, 快慢表)      # 和 HeroStage 一样用；toes=False 时脚趾不折（还是一块板）
    s.force = Designed()                    # 脚跟什么时候抬、抬多少度自己写：s.force.h["R"] = lambda t: 度数
    s.blade = lambda t: (刀身指哪, 刃朝哪, 听它几成)    # 不经过“斜面 + 角度”，直接给刀的朝向（retime.py 用）

落地：`step(…, land=角度)` 的脚先落脚跟、脚尖翘着，`roll` 格以后滚平。

脚趾只让地面顶着折：脚尖够得着地才折，够不着就和脚掌一条线。
离地：引擎迈步、腾空的脚都是按“一块硬板绕脚尖”排的，踩着的时候这里改成了绕脚掌根，两边差着几厘米。
  迈步（step、orbit）：离地以后 `LIFT_OFF` 格里慢慢过到引擎那条路上；脚尖先着地的，落地前 `TOUCH` 格再过回来。
  腾空（air）：两头从那一刻脚真的斜度接上（引擎是按离地时脚尖耷 45 度、落地时放平接的），
               也不按硬板脚把脚尖抬离地面，只看脚掌根和脚跟。
"""
from __future__ import annotations

import math

import numpy as np

import body3 as B
from body3 import X, Z, ry, rz, slerp_m, smooth, unit
from score import HeroStage, forced

TOE_Z = 0.016                                                    # 脚趾根这个关节离鞋底多高
BALL = 0.115                                                     # 脚掌根在脚踝前面多远（米）
BLEND = 0.022                                                    # 关节前后这么宽的一段，点一半跟脚、一半跟脚趾
LIFT_OFF = 4.0                                                   # 迈步：离地以后几格里，脚踝从“绕脚掌根”过到“绕脚尖”
TOUCH = 3.0                                                      # 脚尖先着地的迈步：落地前几格过回“绕脚掌根”
FLOOR = 0.02                                                     # 腾空的脚：脚掌根、脚跟离地至少这么高（米；离地、落地那三格慢慢接上）
CHIP = 12                                                        # 不到这么多面、又不跟别处连着的，算小碎片
NECK_BACK, FACE_DOWN = 22.0, 16.0                                # 只归现在这个模型：它的脖子和头长得往前探，骨架本身是直的。换了新模型，这两个数归零


class ToeRig(B.Rig3):
    """主角骨架，多两根骨头：toe_R、toe_L。"""

    def __init__(self):
        super().__init__()
        self.mend()
        self.geom = {s: B.foot_geom(self, s) for s in "RL"}
        add = []
        for s in "RL":
            k = self.i["foot_" + s]
            a, tip = self.rh[k], self.rt[k]
            fw = unit(np.array([tip[0] - a[0], tip[1] - a[1], 0.0]))
            ball = np.array([a[0], a[1], 0.0]) + fw * BALL
            t = np.clip(((self.V - ball) @ fw + BLEND) / (2 * BLEND), 0, 1)
            w = self.W[:, k] * (t * t * (3 - 2 * t))
            self.W[:, k] -= w
            add.append((s, w, ball + Z * TOE_Z, np.array([a[0], a[1], 0.0]) + fw * 0.195 + Z * TOE_Z, k))
        self.W = np.concatenate([self.W] + [q[1][:, None] for q in add], axis=1)
        for s, w, h, t, k in add:
            self.names.append("toe_" + s)
            self.i["toe_" + s] = len(self.names) - 1
            self.par = np.append(self.par, k)
            self.rh = np.vstack([self.rh, h])
            self.rt = np.vstack([self.rt, t])
            self.rr = np.concatenate([self.rr, self.rr[k][None]])
            self.len = np.append(self.len, np.linalg.norm(t - h))
        self.straighten()

    def mend(self):
        """左手虎口那一小片（八个面）在模型里错跟了下摆：一转身、一跃起，它就飘在外头，手上还缺一块（12-30）。
        不跟别处连着的小碎片，贴着哪只手就归哪只手。"""
        near = list(range(len(self.V)))                         # 顺着面把连着的点认成一家

        def home(v):
            while near[v] != v:
                near[v] = near[near[v]]
                v = near[v]
            return v
        for a, b, c in self.T:
            near[home(b)] = near[home(c)] = home(a)
        piece = np.array([home(v) for v in range(len(self.V))])
        faces = np.bincount(piece[self.T[:, 0]], minlength=len(piece))
        for q in np.where((faces > 0) & (faces < CHIP))[0]:
            on = np.where(piece == q)[0]
            for h in ("hand_R", "hand_L"):
                hand = self.W[:, self.i[h]] > 0.35
                if (np.linalg.norm(self.V[on][:, None] - self.V[hand], axis=2).min(1) < 1e-4).sum() * 2 > len(on):
                    self.I[piece[self.T[:, 0]] == q] = np.bincount(self.I[hand[self.T].all(1)]).argmax()          # 颜色也跟手
                    self.W[on] = np.eye(len(self.names))[self.i[h]]
        self.dVfist = self._fists()

    def straighten(self, back=NECK_BACK, down=FACE_DOWN):
        """不许罗锅（12-30）：站姿里把脖子往后收 back 度、脸再低回来 down 度，头就落在肩膀正上方。
        只挪网格上的点，骨头不动，所以动作数据里没有这一条，换了模型照样用。"""
        i, V = self.i, self.V
        T, F = ry(-back), ry(down)
        neck, head = self.rh[i["neck"]], self.rh[i["head"]]
        to = neck + T @ (head - neck)
        self.V = V + self.W[:, i["neck"]:i["neck"] + 1] * ((V - neck) @ T.T - (V - neck)) \
            + self.W[:, i["head"]:i["head"] + 1] * (to + (V - head) @ (F @ T).T - V)


class ToeBody(B.Body):
    def solve(self, c):
        st = super().solve(c)
        r, i = self.r, self.r.i
        for sd in "RL":
            q, f = i["toe_" + sd], i["foot_" + sd]
            Rt = c.get("toe_" + sd)
            st["Rw"][q] = st["Rw"][f] if Rt is None else Rt
            st["head"][q] = st["head"][f] + st["Rw"][f] @ (r.rh[q] - r.rh[f])
        return st


class Designed:
    """自己写的发力：脚跟抬多少度、肩头往前送多少，一条线一条线给（force.py 那层是照砍中的时刻自动加的，这里不用它）。"""

    def __init__(self):
        self.h, self.sh = {}, {}

    def heel(self, sd, t):
        f = self.h.get(sd)
        return float(f(t)) if f else 0.0

    def shoulder(self, sd, t):
        f = self.sh.get(sd)
        return f(t) if f else np.zeros(3)

    def leg(self, sd, c, t0, t1):
        return c


def bent(Rf, ball_z, toe_len):
    """脚趾的朝向。只让地面顶着折：脚尖够不着地，就和脚掌一条线；够得着，折到脚尖刚好贴地。ball_z = 脚掌根离地多高。"""
    fx = Rf @ X
    down = math.asin(float(np.clip(-fx[2], -1.0, 1.0)))             # 脚尖朝下多少
    if down <= 1e-4:
        return Rf
    free = math.asin(float(np.clip(ball_z / toe_len, 0.0, 1.0)))    # 脚掌根这么高时，脚趾最多能朝下多少
    if free >= down:
        return Rf
    return slerp_m(Rf, rz(math.degrees(math.atan2(fx[1], fx[0]))), 1.0 - free / down)


def press(sg, t):
    """迈步的脚：脚踝有几成还按“绕脚掌根立着”算（1 = 刚离地或马上落地，0 = 在半空，照引擎绕脚尖）。"""
    if "press" in sg:                                               # 自己写的（tempo.track 按离地多高算）
        return sg["press"](t)
    n = max(1e-6, sg["t1"] - sg["t0"])
    n0, n1 = min(LIFT_OFF, 0.4 * n), min(TOUCH, 0.3 * n)
    return max(1.0 - smooth((t - sg["t0"]) / n0), smooth((t - sg["t1"] + n1) / n1))


class ToeStage(HeroStage):
    _toe_rig = None

    def __init__(self, *a, toes=True, **k):
        self.toes = toes
        self.roll = 3.0                                             # 脚跟着地到踩平几格
        self.blade = None
        if ToeStage._toe_rig is None:
            ToeStage._toe_rig = ToeRig()
        keep, HeroStage._rig = HeroStage._rig, ToeStage._toe_rig    # 只在搭这个台子的时候换成带脚趾的骨架，别的招照旧
        try:
            super().__init__(*a, **k)
        finally:
            HeroStage._rig = keep

    def make(self, name, n):
        Bm, stage = self.B, self

        class M(forced(Bm.Move, self)):
            def control(self, t, dpel=np.zeros(3), pitch=None, ground_only=False):
                out = super().control(t, dpel + stage.layer(stage.sink, t), pitch, ground_only)
                out["G"] = out["G"] + stage.layer(stage.shift, t)
                if stage.blade is not None:
                    d_, e_, w_ = stage.blade(t)
                    if w_ > 0:
                        fr = lambda d, e: np.stack([d, e, np.cross(d, e)], 1)
                        e0 = out["e"] - out["d"] * (out["e"] @ out["d"])
                        R_ = fr(d_, e_) if w_ >= 1 else slerp_m(fr(unit(out["d"]), unit(e0)), fr(d_, e_), w_)
                        out["d"], out["e"] = R_[:, 0], R_[:, 1]
                        out["dg"] = out["d"]
                out["d"], out["e"] = stage.off_ground(out["G"], *stage.dipped(t, out["d"], out["e"]), stage.r.blade_tip)
                if stage.drags:
                    out["d"], out["e"] = stage.dragged(t, out["G"], out["d"], out["e"], stage.r.blade_tip)
                if stage.stakes:
                    out["G"], out["d"], out["e"], _ = stage.staked(t, out["G"], unit(np.asarray(out["d"])), out["e"])
                air = {}
                if stage.toes and not ground_only:
                    for sd in "RL":
                        f = out["st_" + sd]
                        q = self._air(out, t, sd) if f["kind"] == "air" else None
                        if q is not None:
                            out["ank_" + sd], out["foot_" + sd] = q
                            air[sd], out["st_" + sd] = f, dict(f, kind="air_")   # pinned 开头那段“抬到刚好离地”也是按硬板脚算的，这一下不让它认出来
                out = stage.pinned(out, t, self.geom)
                for sd, f in air.items():                           # 腾空的脚别进地里：只看脚掌根和脚跟（脚趾会折），离地、落地那三格慢慢接上
                    out["st_" + sd] = f
                    A, Rf, ge, sg = out["ank_" + sd], out["foot_" + sd], self.geom[sd], f["sg"]
                    ball = A - Rf @ ge["ank"]
                    low = min(float(ball[2]), float((ball + Rf @ ge["heel"])[2]))
                    e = FLOOR - low
                    up = e if e > 0.05 else (e + 0.05) ** 2 / 0.20 if e > -0.05 else 0.0
                    up *= min(smooth((t - sg["t0"]) / 3.0), smooth((sg["t1"] - t) / 3.0))
                    out["ank_" + sd] = A + Z * max(up, -low)
                for sd in "RL":                                     # 迈大步落地：脚跟先着地、脚尖翘着，再滚平
                    f = out["st_" + sd]
                    sg = f["sg"]
                    segs = self.feet[sd].segs
                    q = segs.index(sg)
                    if f["kind"] == "plant" and q and segs[q - 1]["kind"] == "step" and segs[q - 1].get("land", 0) > 0 and (pitch is None or pitch[sd] > -1e-6):
                        u = (t - sg["t0"]) / stage.roll
                        if 0 <= u < 1:
                            p = segs[q - 1]["land"] * (1 - Bm.smooth(u))
                            ge = self.geom[sd]
                            Rz_ = rz(f["yaw"])
                            Rf = Rz_ @ Bm.ry(-p)
                            out["foot_" + sd] = Rf
                            out["ank_" + sd] = np.array([f["pos"][0], f["pos"][1], 0.0]) + Rz_ @ ge["heel"] + Rf @ (ge["ank"] - ge["heel"])
                for sd in "RL":
                    Rf, f, ge = out["foot_" + sd], out["st_" + sd], self.geom[sd]
                    Rt = Rf
                    if stage.toes:
                        if sd not in air and -(Rf @ X)[2] > 1e-4:   # 脚跟抬着、脚在地上或刚离地：脚掌绕脚掌根立起来（引擎是绕脚尖）
                            w = press(f["sg"], t) if f["kind"] in ("step", "orbit") else 1.0
                            if w > 0:
                                out["ank_" + sd] = out["ank_" + sd] + w * ((Rf - rz(f["yaw"])) @ ge["toe"])
                        Rt = bent(Rf, float((out["ank_" + sd] - Rf @ ge["ank"])[2]), float(np.linalg.norm(ge["toe"])))
                    out["toe_" + sd] = Rt
                return out

            # ---- 腾空的脚 ----
            def _real(self, t, sd):
                """这一刻这只踩着的脚，脚尖真的朝下多少度（够不着、往前压得狠、自己写的蹬地，都算上）。"""
                f = self.feet[sd].at(t)
                return -min(f["pitch"], -(f["sg"].get("heel") or 0.0), float(self._need_pitch(t, self.dpc(t))[sd]))

            def _leg_angles(self, t, sd, prev=None):
                """引擎算离地、落地那一刻的腿角时，当脚是放平的；脚跟提着的时候脚踝其实在别处，接上去那一格会跳。这里按真的斜度算。"""
                if not stage.toes:
                    return super()._leg_angles(t, sd, prev)
                need, ctl, own = self._need_pitch(t, self.dpc(t)), self.control, self.__dict__.get("control")
                self.control = lambda t_, dp=np.zeros(3), pitch=None, ground_only=False: ctl(t_, dp, need if pitch is None else pitch, ground_only)
                try:                                                # 引擎那段算法不动，只是它要“这一刻的姿势”时给它带上真的斜度
                    return super()._leg_angles(t, sd, prev)
                finally:
                    if own is None:
                        del self.control
                    else:
                        self.control = own

            def _air_curves(self):
                super()._air_curves()
                if not stage.toes:
                    return
                for sd in "RL":
                    segs = self.feet[sd].segs
                    for q, sg in enumerate(segs):
                        if sg["kind"] == "air":                     # 两头接的是踩着的脚：记下那一刻脚真的斜度；不是的照引擎的（45、放平）
                            on = lambda j: 0 <= j < len(segs) and segs[j]["kind"] in ("plant", "slide")
                            sg["p0"] = self._real(sg["t0"] - 1e-3, sd) if on(q - 1) else 45.0
                            sg["p1"] = self._real(sg["t1"], sd) if on(q + 1) else 0.0

            def _air(self, out, t, sd):
                """腾空的脚在哪、朝哪。照引擎的排法重算：腿按曲线摆，脚的朝向在两头各用几格从踩着时的样子过到曲线上。
                和引擎差两处：两头踩着时的斜度用真的（p0、p1）；不做“脚尖低了就把整只脚抬起来”那一步。"""
                r, sg = self.r, out["st_" + sd]["sg"]
                cv = self.airc.get((sd, sg["t0"]))
                if cv is None or "p0" not in sg:                    # 曲线还没排出来（build 头一遍）
                    return None
                H = out["pel"] + out["R"] @ (r.rh[r.i["thigh_" + sd]] - r.rh[r.i["hips"]])
                fl, ab, kf, pf = Bm.soften(cv, t, 0.6)
                Q = out["R"] @ Bm.rx(ab * Bm.SIDE[sd]) @ Bm.ry(-fl)
                A = H + Q @ (-Z) * r.L["t" + sd] + Q @ Bm.ry(kf) @ (-Z) * r.L["s" + sd]
                b0, b1 = sg["blend"]
                if (t - sg["t0"]) < (sg["t1"] - sg["t0"]) / 2:
                    p = sg["p0"] * (1 - smooth((t - sg["t0"]) / b0))
                else:
                    p = sg["p1"] + (30.0 - sg["p1"]) * smooth((sg["t1"] - t) / b1)
                w = min(smooth((t - sg["t0"]) / 4.0), smooth((sg["t1"] - t) / 5.0))
                return A, slerp_m(rz(out["st_" + sd]["yaw"]) @ Bm.ry(p), Q @ Bm.ry(kf) @ Bm.ry(pf), w)
        m = M(ToeBody(self.r), name, n)
        m.peel = True
        from skills3 import HANG_L
        m.hand_free("L", [(0, *HANG_L)])
        return m
