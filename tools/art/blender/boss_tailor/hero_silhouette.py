"""主角的几个姿势，只用来比大小、标距离（纯黑剪影，用他自己的模型和刀）。输出 hero_poses.npz。

要主角那套 body3.py（分支 claude/project-thread-4fwzq1 的 tools/art/blender/anim/）；用环境变量 HERO_ANIM 指过去。
只在主角模型换了以后才需要重跑。"""

import os, sys

sys.path.insert(0, os.environ["HERO_ANIM"])
import numpy as np, body3 as B
from paths import DATA
from body3 import Feet, wheel

HL = ((0.15, 0.19, -0.41), (0.42, 0, -0.9), (0, -1, 0.1))


def _m(b, **kw):
    m = B.Move(b, "p", 20)
    m.hand_free("L", [(0, *HL)])
    k = dict(
        yaw=0,
        lean=2,
        roll=0,
        flip=0,
        tilt=0,
        spin=0,
        torso=(0, 0, 0),
        look=(0, 0, 1),
        lw=0,
        rw=1,
        neck=0,
        pel=(0.007, 0, 0.895),
        grip=(0.10, -0.19, -0.46),
        th=-46,
        n=wheel(),
    )
    k.update(kw)
    m.key(0, **k)
    return m


def poses():
    r = B.Rig3()
    b = B.Body(r)
    out = {}
    m = _m(b)
    m.feet["R"] = Feet(0.164, -0.108).plant(20)
    m.feet["L"] = Feet(-0.03, 0.097).plant(20)
    out["ready"] = m
    m = _m(
        b, yaw=-18, lean=8, pel=(-0.04, 0, 0.72), torso=(10, 0, -8), grip=(0.40, -0.10, -0.10), th=66, n=wheel(16), lw=1
    )
    m.feet["R"] = Feet(0.34, -0.12).plant(20)
    m.feet["L"] = Feet(-0.42, 0.12, 20).plant(20)
    out["guard"] = m
    m = _m(
        b, yaw=10, lean=52, pel=(0.0, 0, 0.62), torso=(18, 0, 8), grip=(-0.02, -0.30, -0.34), th=-170, n=wheel(8), lw=0
    )
    m.feet["R"] = Feet(0.46, -0.10).plant(20)
    m.feet["L"] = Feet(-0.78, 0.10).plant(20, heel=40)
    out["dodge"] = m
    m = _m(
        b, yaw=-10, lean=-6, pel=(0.0, 0, 1.95), torso=(-6, 0, 0), grip=(0.20, -0.24, -0.06), th=130, n=wheel(10), lw=0
    )
    m.feet["R"] = Feet(0.2, -0.1).air(40, 0.2)
    m.feet["L"] = Feet(-0.1, 0.1).air(40, -0.1)
    m.key(5, legR=(48, 8, 86, 30))
    m.key(9, legL=(-6, 8, 46, 40))
    out["jump"] = m
    m = _m(b, yaw=-24, lean=-3, pel=(0.0, 0, 0.88), torso=(-6, 0, 0), look=(0, -20, 1), rw=0, lw=0)
    m.hand_free("R", [(0, (0.36, -0.16, 0.24), (0.6, 0, 0.8), (0, 0.6, -0.6))])
    m.feet["R"] = Feet(0.10, -0.10).plant(20)
    m.feet["L"] = Feet(-0.10, 0.10).plant(20)
    out["held"] = m
    m = _m(
        b,
        yaw=30,
        lean=30,
        pel=(-0.1, 0, 0.80),
        torso=(26, 0, 10),
        grip=(0.18, -0.20, -0.36),
        th=-30,
        n=wheel(8),
        look=(0, 20, 1),
    )
    m.feet["R"] = Feet(0.16, -0.10).plant(20)
    m.feet["L"] = Feet(-0.46, 0.10).plant(20, heel=20)
    out["hit"] = m
    res = {}
    F = np.concatenate([r.T, r.ST + len(r.V)])
    for k, m in out.items():
        m.build()
        st = m.frames[10]
        f = st["c"]["fist"]
        if k == "held":
            f = (0.0, 0.0)
        V, SV = r.skin(st, f)
        if k == "held":
            SV = SV * 0 - 50
        res[k] = np.concatenate([V, SV])
    np.savez(DATA / "hero_poses.npz", F=F, mats=np.concatenate([r.I, r.SI]), **res)
    print(
        {
            k: (
                v[:, 0].min().round(2),
                v[:, 0].max().round(2),
                v[v[:, 2] > -10][:, 2].min().round(2),
                v[:, 2].max().round(2),
            )
            for k, v in res.items()
        }
    )


if __name__ == "__main__":
    poses()
