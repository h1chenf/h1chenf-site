"""走、跑、影穿全套动作自检：每一段（连同前后接缝）查滑脚、够不着、脚陷地、刀尖入地、刀穿身子、哪个关节一跳。

  python loco_check.py            # 只列超标的
  python loco_check.py --all      # 每段一行
"""
from __future__ import annotations

import argparse

import numpy as np

import loco as LO
import loco_lib as LL

LIM = dict(slip=0.4, over=2.5, low=-0.6, tip=1.0)            # 厘米
JERK = dict(hip=6, chest=8, head=12, hand=26, foot=30)       # 每 tick² 几厘米；影穿和转身是爆发动作，放宽一倍


def points(man, st):
    i, H, R = man.r.i, st["head"], st["Rw"]
    q = dict(hip=H[i["hips"]], chest=H[i["chest"]], head=H[i["head"]] + R[i["head"]] @ np.array([0, 0, 0.12]), handR=st["G"], handL=st["wrist"]["L"],
             tip=st["G"] + st["d"] * man.r.blade_tip)
    for s in "RL":
        ge, A, Rf = man.k.geom[s], H[i["foot_" + s]], R[i["foot_" + s]]
        q["foot" + s], q["toe" + s], q["heel" + s] = A, A + Rf @ (ge["toe"] - ge["ank"]), A + Rf @ (ge["heel"] - ge["ank"])
    return q


def seg_dist(p, q, a, b):
    """两条线段最近多远。"""
    best = 9.0
    for u in np.linspace(0, 1, 15):
        x = p + (q - p) * u
        t = np.clip((x - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
        best = min(best, float(np.linalg.norm(x - a - (b - a) * t)))
    return best


def ends(c, S, pre=2, post=3):
    """前后各接几格它该接的动作。转身后半段接的是镜像，单独看自己就行。"""
    s, fr = c.seq, []
    if not isinstance(s.a, LO.Mirror):
        for k in range(-pre, 0):
            x = s.a.speed(s.pa) * k
            ph = s.a.ahead(s.pa, k, x)
            if isinstance(s.a, LO.Seq):
                if ph < 0:
                    continue
                x = s.a.root(ph) - s.a.root(s.pa)
            fr.append(("前%d" % -k, s.a.frame(ph, x)))
    fr += [(str(k), st) for k, st in enumerate(s.frames)]
    if not isinstance(s.b, LO.Pin):
        for k in range(1, post + 1):
            x = s.b.speed(s.pb) * k
            ph = s.b.ahead(s.pb, k, x)
            if isinstance(s.b, LO.Seq):
                if ph > s.b.n:
                    break
                x = s.b.root(ph) - s.b.root(s.pb)
            fr.append(("后%d" % k, s.b.frame(ph, s.X + x)))
    return fr


def skid(q, sd):
    """这一段（或者它接的上一段、下一段）里这只脚是不是故意蹭地：刹车那几格。"""
    if not isinstance(q, LO.Seq):
        return False
    return any(g["on"] and g["slide"] is not None and abs(np.ptp([g["slide"](t)[0] for t in np.linspace(g["t0"], g["t1"], 9)])) > 0.004 for g in q.foot[sd].segs)


def report(c, S):
    man, fr = S.m, ends(c, S)
    P = [points(man, st) for _, st in fr]
    r = dict(slip=(0, ""), skid=(0, ""), over=(0, ""), low=(9, ""), tip=(9, ""), blade=(9, ""))
    skids = {sd: any(skid(q, sd) for q in (c.seq, c.seq.a, c.seq.b)) for sd in "RL"}
    for j, ((t, st), p) in enumerate(zip(fr, P)):
        for sd in "RL":
            z = min(p["toe" + sd][2], p["heel" + sd][2]) * 100
            r["low"] = min(r["low"], (z, t))
            f = st["c"]["st"][sd]
            if j and f["on"] and fr[j - 1][1]["c"]["st"][sd]["on"]:
                d = abs(f["ball"][0] - fr[j - 1][1]["c"]["st"][sd]["ball"][0]) * 100
                k = "skid" if skids[sd] else "slip"
                r[k] = max(r[k], (d, t))
        r["over"] = max(r["over"], (max(st["c"].get("over", {"R": 0}).values()) * 100, t))
        r["tip"] = min(r["tip"], (p["tip"][2] * 100, t))
        a = st["G"] + st["d"] * 0.30                           # 刀离开手 30 厘米以外的那段，离脊柱多远
        r["blade"] = min(r["blade"], (seg_dist(a, p["tip"], p["hip"], p["head"]) * 100, t))
    J = {}
    for k in P[0]:
        v = np.array([p[k] for p in P])[:, [0, 2]]
        if len(v) > 2:
            a = np.linalg.norm(v[2:] - 2 * v[1:-1] + v[:-2], axis=1) * 100
            j = int(a.argmax())
            J[k] = (float(a[j]), fr[j + 1][0])
    return r, J


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    L = LL.Lib()
    bad = 0
    for c in L.clips.values():
        if c.seq is None:
            continue
        r, J = report(c, L.S)
        k2 = 2.2 if c.goal in ("dodge", "back") or "影穿" in c.name or "转" in c.name else 1.0
        w = []
        for k in ("slip", "over"):
            if r[k][0] > LIM[k]:
                w.append("%s %.1f@%s" % (dict(slip="滑脚", over="够不着")[k], *r[k]))
        for k, n in (("low", "脚陷地"), ("tip", "刀尖入地")):
            if r[k][0] < LIM[k]:
                w.append("%s %.1f@%s" % (n, *r[k]))
        if r["blade"][0] < 9:
            w.append("刀离身子 %.0f@%s" % r["blade"])
        for k, (v, t) in J.items():
            if k == "tip" or k[:3] == "toe" or k[:4] == "heel":
                continue
            lim = JERK["hand" if k[:4] == "hand" else "foot" if k[:4] == "foot" else k] * k2
            if v > lim:
                w.append("%s 一跳 %.0f@%s" % (k, v, t))
        bad += bool(w)
        if w or a.all:
            print("%-10s %2d 格 蹭地 %.1f | %s" % (c.name, c.n - 1, r["skid"][0], "；".join(w) if w else "过（头 %.0f 手 %.0f 脚 %.0f）" % (J["head"][0], max(J["handR"][0], J["handL"][0]), max(J["footR"][0], J["footL"][0]))))
    print("一共 %d 段，要看的 %d 段" % (sum(c.seq is not None for c in L.clips.values()), bad))


if __name__ == "__main__":
    main()
