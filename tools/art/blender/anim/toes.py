"""主角的脚多一节脚趾（12-24）。

原来的骨架脚是一整块硬板，脚跟一抬就是绕脚尖转。这里在脚掌根（脚踝往前 11.5 厘米）加一个关节：
脚跟抬起来的时候，脚掌绕着这个关节立起来，脚趾压在地上不动。

只有用 `ToeStage` 写的招有这一节。`body3.Rig3`、`score.HeroStage` 都没改，原来的招烘出来和以前一样。
`../protagonist/v4/` 里的骨架文件也没动：脚趾是读进骨架以后在这里分出来的（脚上的点按在脚掌根前面多远，从脚那根骨头分给脚趾）。

    s = ToeStage("招名", 格数, 快慢表)      # 和 HeroStage 一样用；toes=False 时脚趾不折（还是一块板）
    s.force = Designed()                    # 脚跟什么时候抬、抬多少度自己写：s.force.h["R"] = lambda t: 度数
    s.blade = lambda t: (刀身指哪, 刃朝哪, 听它几成)    # 不经过“斜面 + 角度”，直接给刀的朝向（retime.py 用）

落地：`step(…, land=角度)` 的脚先落脚跟、脚尖翘着，`roll` 格以后滚平。
"""
from __future__ import annotations

import numpy as np

import body3 as B
from body3 import X, Z, rz, slerp_m, unit
from score import HeroStage, forced

TOE_Z = 0.016                                                    # 脚趾根这个关节离鞋底多高
BALL = 0.115                                                     # 脚掌根在脚踝前面多远（米）
BLEND = 0.022                                                    # 关节前后这么宽的一段，点一半跟脚、一半跟脚趾


class ToeRig(B.Rig3):
    """主角骨架，多两根骨头：toe_R、toe_L。"""

    def __init__(self):
        super().__init__()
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
                out = stage.pinned(out, t, self.geom)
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
                    Rf, f = out["foot_" + sd], out["st_" + sd]
                    Rt = Rf
                    if stage.toes and -(Rf @ X)[2] > 1e-4:          # 脚跟抬着：脚掌绕脚掌根立起来，脚趾留在地上
                        w = 1.0 if f["kind"] in ("plant", "slide") else float(np.clip(1.0 - f["lift"] / 0.035, 0.0, 1.0))
                        if w > 0:
                            Rz_ = rz(f["yaw"])
                            Rt = slerp_m(Rf, Rz_, w)
                            out["ank_" + sd] = out["ank_" + sd] + w * ((Rf - Rz_) @ self.geom[sd]["toe"])
                    out["toe_" + sd] = Rt
                return out
        m = M(ToeBody(self.r), name, n)
        m.peel = True
        from skills3 import HANG_L
        m.hand_free("L", [(0, *HANG_L)])
        return m
