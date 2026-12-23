"""主角招谱的穿帮清单：哪一格、差多少，一套几行。不算布，一套几秒钟。摆完姿势先跑它，再看逐格图。

  python score_check.py                       # 单人的（skills_solo.py）全查
  python score_check.py yaozhu cuzhu          # 只查这几招

查：踩住的脚滑、腿够不着、刀尖入地、手腕高过额头、刀穿过身子、身子陷进地里、膝盖一格里翻面、膝盖和脚尖不朝一边、
全身几乎不动的格子。数是这一段里最糟的那一格。最后写每一下打中时，打人的那一截在哪、多快。
"""
from __future__ import annotations

import argparse
import functools

import numpy as np

import skills_solo
from score_view import book
from skills5 import TIMING, stage

SLIP, FAR, SUNK, FLIP, TWIST, STILL = 2.2, 2.5, 3.0, 32.0, 62.0, 0.5       # 超过多少才报：厘米/格、厘米、厘米、度/格、度、厘米/格
FLESH = dict(hips=.10, spine=.10, chest=.10, neck=.06, shin_R=.05, shin_L=.05, farm_R=.04, farm_L=.04, uarm_R=.06, uarm_L=.06, hand_R=.03, hand_L=.03)
#  从骨头节到皮肤大概多厚（米），看身子有没有陷进地里


def runs(d, f="{:.0f}"):
    """{格: 数} → "12-15:3 40:7"，连着的并成一段，写最大的。"""
    ks, out, i = sorted(d), [], 0
    while i < len(ks):
        j = i
        while j + 1 < len(ks) and ks[j + 1] - ks[j] <= 1:
            j += 1
        span = f"{ks[i]}" if i == j else f"{ks[i]}-{ks[j]}"
        out.append(span + ":" + f.format(max(d[k] for k in ks[i:j + 1])))
        i = j + 1
    return " ".join(out)


def make(move):
    """不算布、不写顿帧地算一遍，格数就是招谱的 tick 数。"""
    m = book(move)
    f, n, name = m.MOVES[move]
    s = stage("hero", move, n, None if m is skills_solo else TIMING.get((move, "hero")))
    s.quiet, s.steady = True, m is skills_solo
    f(s)
    s.m.build = functools.partial(s.m.build, cloth=False)
    s.build()
    return s, name


def slips(s, H, W):
    m, i, out = s.m, s.m.r.i, {}
    for sd in "RL":
        last = None
        for k, st in enumerate(m.frames):
            g = st["c"]["st_" + sd]
            if g["kind"] != "plant":
                last = None
                continue
            ge, toe, f = m.geom[sd], m.pitch[sd][k] < -4, i["foot_" + sd]      # 提着跟的时候量脚尖
            p = H[k][f] + W[k][f] @ ((ge["toe"] if toe else np.zeros(3)) - ge["ank"])
            if last and last[0] == g["sg"]["t0"] and last[2] == toe:
                v = np.linalg.norm((p - last[1])[:2]) * 100
                if v > SLIP:
                    out[k] = max(out.get(k, 0), v)
            last = (g["sg"]["t0"], p, toe)
    return out


def sunk(s, H, W):
    r, out = s.m.r, {}
    i, hd = r.i, r.i["head"]
    for k in range(len(H)):
        z = min(H[k][i[q]][2] - t for q, t in FLESH.items())
        z = min(z, (H[k][hd] + W[k][hd] @ (r.rt[hd] - r.rh[hd]) * 0.55)[2] - 0.09)
        if z * 100 < -SUNK:
            out[k] = -z * 100
    return out


def knee(s, H, W, sd):
    """膝盖朝哪边（绕着胯到脚踝那条线看）：一格转多少度；和脚尖差多少度。"""
    i, flip, off, was = s.m.r.i, {}, {}, None
    for k in range(len(H)):
        a, b, q = H[k][i["thigh_" + sd]], H[k][i["foot_" + sd]], H[k][i["shin_" + sd]]
        u = (b - a) / np.linalg.norm(b - a)
        v = q - a - u * ((q - a) @ u)
        if np.linalg.norm(v) < 0.05:                            # 腿快伸直了，说不清朝哪边
            was = None
            continue
        v = v / np.linalg.norm(v)
        now = W[k][i["hips"]].T @ v
        if was is not None:
            w = np.degrees(np.arccos(np.clip(now @ was, -1, 1)))
            if w > FLIP:
                flip[k] = w
        was = now
        x = W[k][i["foot_" + sd]] @ np.array([1.0, 0, 0])
        x = x - u * (x @ u)
        if np.linalg.norm(x) > 0.3:
            w = np.degrees(np.arccos(np.clip(v @ x / np.linalg.norm(x), -1, 1)))
            if w > TWIST:
                off[k] = w
    return flip, off


def look(move):
    s, name = make(move)
    m = s.m
    fr, c = m.frames, m.check()
    H, W = np.array([st["head"] for st in fr]), [st["Rw"] for st in fr]
    tip = np.array([st["G"] + st["d"] * m.r.blade_tip for st in fr])
    P = np.concatenate([H, tip[:, None]], 1)
    v = np.linalg.norm(np.diff(P, axis=0), axis=2).max(1) * 100
    held = [(a - 2, b + 4) for a, b, *_ in s.stakes]            # 刀钉在地里的那几段，刀尖本来就在地里
    rows = [("踩住的脚滑 厘米/格", slips(s, H, W), "{:.1f}")]
    rows += [(f"腿够不着 {sd} 厘米", {k: q[sd] for k, q in c["腿够不着的tick_cm"].items() if q.get(sd, 0) > FAR}, "{:.0f}") for sd in "RL"]
    rows += [("刀尖入地 厘米", {k: q for k, q in c["刀尖入地的tick_cm"].items() if not any(a <= k <= b for a, b in held)}, "{:.0f}"),
             ("手腕高过额头 格数", {k: 1 for k in c["手腕高过额头的tick"]}, "{:.0f}"),
             ("刀穿过身子 厘米", c["刀穿过身子的tick_cm"], "{:.0f}"),
             ("身子陷进地里 厘米", sunk(s, H, W), "{:.0f}")]
    for sd in "RL":
        flip, off = knee(s, H, W, sd)
        rows += [(f"膝盖一格里翻 {sd} 度", flip, "{:.0f}"), (f"膝盖和脚尖不朝一边 {sd} 度", off, "{:.0f}")]
    rows.append(("全身几乎不动 厘米/格", {k + 1: q for k, q in enumerate(v) if q < STILL}, "{:.1f}"))
    print(f"== {move} {name}  往前 {c['往前_m']} 米，刀尖最快 {c['刀尖最快_米每秒']} 米/秒")
    for what, d, f in rows:
        if d:
            print(f"  {what}  {runs(d, f)}")
    for q in s.hits:
        k = m.real(q["t"])
        a, b = s.where(fr[max(0, k - 1)], q["part"]), s.where(fr[k], q["part"])
        sp = np.linalg.norm(b - a, axis=1) * 60
        j = int(sp.argmax())
        print(f"  打中 第 {q['t']:g} tick {q['part']}：前 {b[j, 0]:.2f} 米、高 {b[j, 2]:.2f} 米，{sp[j]:.0f} 米/秒")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("move", nargs="*", default=list(skills_solo.MOVES))
    for q in ap.parse_args().move:
        look(q)
