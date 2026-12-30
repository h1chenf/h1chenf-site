"""把裁缝第一幕那一个来回导成新工程直接读的数据（taper/foes/tailor/data/act1.json、act1_pose.bin.gz）。

用法：bake_act1.py [clips|pack|all]
  clips  四种走法各一个 clips/<名>.npz（四个进程一起跑，约一分钟，布也一起算）
  pack   把前面重复的截掉，合成两个文件，放进 taper/foes/tailor/data/
坐标、每一格存哪些数，和 bake_game.py 一样；网格（tailor_mesh）也是它导的那一份。

伤害框的规矩和旧招不同：拍子是准的，所以每一刀只在碰上的那几格是活的，从碰上前一格算起，贴得再近也不会早挨。
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import bake_game
import fight_table
import move_list
import moves_act1 as A
from paths import DATA  # noqa: F401  没设好数据在哪，早点报

OUT = Path(__file__).resolve().parents[4] / "taper" / "foes" / "tailor" / "data"
F = lambda t: int(round(A.S(t)))


def _hit(id, t, src, kind, before=1, after=3, lim=(-0.2, 2.9), glint=None, **more):
    return dict(id=id, win=(F(t) - before, F(t) + after), src=src, kind=kind, dmg=1, lim=lim, glint=glint, **more)


## 哪几下、什么时候碰上、哪片刃。gold 能架，red 架不住；sao 是拿腿扫，谁站在哪边都扫得着，只能跳
HITS = [
    _hit("1", 0, "L", "gold"),
    _hit("2", 40, "R", "gold"),
    _hit("3", 80, "L", "gold"),
    _hit("sao", 160, "footL", "red", before=F(160) - F(138), after=4, lim=(-2.0, 2.0)),
    _hit("4", 200, "R", "gold"),
    _hit("jia", 320, "RL", "red", before=3, after=7, lim=(0.0, 2.9)),
]
move_list.MOVES.update(A.MOVES)
fight_table.HITS.update({way: HITS for way in A.MOVES})

## 留哪几段：名字 → (哪种走法, 从第几格, 到第几格)。挨刀那三段，头一格就是刀碰上的那一格
CLIPS = {
    "lai": ("lai", -A.LEAD, A.END["lai"]),
    "hui": ("hui", 334, A.END["hui"]),
    "zhuan": ("zhuan", 334, A.END["zhuan"]),
    "ai1": ("ai", 360, 387),
    "ai2": ("ai", 387, 413),
    "ai3": ("ai", 413, 438),
}


def cut(way, t0, t1):
    """从一种走法里截一段：根从 0 重新数。"""
    d = np.load(bake_game.GAME / "clips" / (way + ".npz"))
    m = json.loads(str(d["meta"]))
    a, b = F(t0), min(F(t1), m["n"] - 1) + 1
    pose = d["pose"][a:b].copy()
    assert (pose[:, [-18, -9]] > 0).all(), "刃得一直在手里"
    k = dict(n=b - a, from_=a, loop=False, root=[round(v - m["root"][a], 4) for v in m["root"][a:b]])
    k["hurt"], k["foot"] = m["hurt"][a:b], m["foot"][a:b]
    k["tip"] = [[[round(p[0] - m["root"][a], 3), p[1]] for p in q] for q in m["tip"][a:b]]
    k["hits"] = []
    for h in m["hits"]:
        if a <= h["win"][0] and h["win"][1] <= b:
            k["hits"].append(dict(id=h["id"], src=h["src"], kind=h["kind"], dmg=h["dmg"], win=[h["win"][0] - a, h["win"][1] - a], box=h["box"]))
    k["lines"], k["let"] = [], k["n"]
    return pose, k


def pack():
    from engine import Rig

    rig = Rig()
    nb = int(rig.nbody)
    P, K, at = [], {}, 0
    for nm, (way, t0, t1) in CLIPS.items():
        pose, k = cut(way, t0, t1)
        k["at"] = at
        at += k["n"]
        P.append(np.round(pose * 16384) / 16384)
        K[nm] = k
    P = np.concatenate(P).astype("<f4")
    My = np.array([1, -1, 1.0])
    H = rig.H
    J = dict(
        stride=int(P.shape[1]),
        frames=int(P.shape[0]),
        nb=nb,
        nc=len(rig.names) - nb,
        names=rig.names,
        par=[int(v) for v in rig.par[:nb]],
        car=[int(v) for v in bake_game.carriers(rig)],
        mirror=[int(np.argmin(np.linalg.norm(H - H[k] * My, axis=1))) for k in range(len(H))],
        rest=[[round(float(v), 6) for v in bake_game.C @ p] for p in H],
        boots=bake_game.boots(rig),
        clips=K,
        beat=dict(lead=A.LEAD, len=A.BEAT, frame=[round(A.S(t), 3) for t in range(-A.LEAD, A.END["lai"] + 1)]),
    )
    os.makedirs(OUT, exist_ok=True)
    with open(OUT / "act1.json", "w") as f:
        json.dump(J, f, ensure_ascii=False, separators=(",", ":"))
    bake_game.gz(OUT / "act1_pose.bin.gz", P.tobytes())
    print("pack", P.shape, {k: v["n"] for k, v in K.items()})
    for q in ("act1.json", "act1_pose.bin.gz"):
        print(q, os.path.getsize(OUT / q) // 1024, "KB")


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("clips", "all"):
        with ProcessPoolExecutor(4) as ex:
            for nm, n, soft in ex.map(bake_game.clip, list(A.MOVES)):
                print(nm, n, soft, flush=True)
    if what in ("pack", "all"):
        pack()


if __name__ == "__main__":
    main()
