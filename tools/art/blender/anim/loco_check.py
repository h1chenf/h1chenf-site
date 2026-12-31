"""走、跑、影穿、起跳落地全套动作自检：每一段（连同前后接缝）查滑脚、够不着、脚陷地、刀尖入地、刀穿身子、哪个关节一跳；最后查每段播完接的那一格对不对得上。

  python loco_check.py            # 只列超标的
  python loco_check.py --all      # 每段一行
  python loco_check.py 跳转 跨落   # 只查名字里带这些字的
"""
from __future__ import annotations

import argparse

import numpy as np

import loco as LO
import loco_air as AIR
import loco_lib as LL

LIM = dict(slip=0.4, over=2.5, low=-0.6, tip=1.0)            # 厘米
SEAM = (5, 10, 35)                                           # 接头两边最远的关节差几厘米以内算同一个姿势：直接接；翻了朝向的（刀柄对手腕，本来就差 8）；衣摆
JERK = dict(hip=6, chest=8, head=12, hand=26, foot=30)       # 每 tick² 几厘米；影穿、转身、起跳是爆发动作，放宽一倍；半空的影穿没地可蹬，四个 tick 就要掠出去，再宽一点


def points(man, st):
    i, H, R = man.r.i, st["head"], st["Rw"]
    q = dict(hip=H[i["hips"]], chest=H[i["chest"]], head=H[i["head"]] + R[i["head"]] @ np.array([0, 0, 0.12]), handR=st["G"], handL=st["wrist"]["L"],
             tip=st["G"] + st["d"] * man.r.blade_tip)
    for s in "RL":
        ge, A, Rf = man.k.geom[s], H[i["foot_" + s]], R[i["foot_" + s]]
        q["foot" + s], q["toe" + s], q["heel" + s] = A, H[i["toe_" + s]] + R[i["toe_" + s]] @ (ge["toe"] - LO.Z * LO.TOE_Z), A + Rf @ (ge["heel"] - ge["ank"])      # 脚尖：脚趾那节折起来以后在哪
    return q


def seg_dist(p, q, a, b):
    """两条线段最近多远。"""
    best = 9.0
    for u in np.linspace(0, 1, 15):
        x = p + (q - p) * u
        t = np.clip((x - a) @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
        best = min(best, float(np.linalg.norm(x - a - (b - a) * t)))
    return best


def height(q, t):
    return q.rise(t) if hasattr(q, "rise") else 0.0


def floor_at(q, t):
    return q.ground(t) if hasattr(q, "ground") else 0.0


def ends(c, S, pre=2, post=3):
    """前后各接几格它该接的动作：[(第几格, 身子, 各关节和脚, 地面多高), ...]，都换到这一段自己的坐标里。
    转身后半段接的是镜像，单独看自己就行；半空的带子播到头就一直那个姿势，后面不用看。"""
    s, fr = c.seq, []

    def put(t, q, ph, x, dz, st=None):
        sw = isinstance(q, AIR.Swap)                            # 两条腿对调着接的
        st = st if st is not None else (q.s if sw else q).frame(ph, x)
        P, on = points(S.m, st), st["c"]["st"]
        if sw:
            P = {k[:-1] + "LR"["RL".index(k[-1])] if k[:3] in ("foo", "toe", "hee") else k: v for k, v in P.items()}
            on = dict(R=on["L"], L=on["R"])
        fr.append((t, st, {k: v + [0, 0, dz] for k, v in P.items()}, on, floor_at(q, ph) + dz))
    if not isinstance(s.a, LO.Mirror):
        dz = height(s, 0.0) - height(s.a, s.pa)
        for k in range(-pre, 0):
            x = s.a.speed(s.pa) * k
            ph = s.a.ahead(s.pa, k, x)
            if isinstance(s.a, LO.Seq):
                if ph < 0:
                    continue
                x = s.a.root(ph) - s.a.root(s.pa)
            put("前%d" % -k, s.a, ph, x, dz)
    for k in range(c.n):
        put(str(k), s, float(k), 0.0, 0.0, s.frames[k])
    if not isinstance(s.b, (LO.Pin, AIR.Hang)):
        q, ph0 = (s.b.b, s.b.pb) if c.goal == "airback" else (s.b, s.pb)      # 往身后闪：拧完接的是影穿
        dz = height(s, float(s.n)) - height(q, ph0)
        for k in range(0 if c.goal == "airturn" else 1, post + 1):      # 半空掉头的最后一格不另画，直接接带子
            x = q.speed(ph0) * k
            ph = q.ahead(ph0, k, x)
            if isinstance(q, (LO.Seq, AIR.Swap)):
                if ph > q.n:
                    break
                x = q.root(ph) - q.root(ph0)
            put("后%d" % k, q, ph, x if isinstance(s, AIR.Spin) else s.X + x, dz)
            if isinstance(s, AIR.Spin):                         # 拧完接的是镜像
                fr[-1] = fr[-1][:2] + ({k: v * [-1, 1, 1] + [s.X, 0, 0] for k, v in fr[-1][2].items()},) + fr[-1][3:]
    return fr


def skid(q, sd):
    """这一段（或者它接的上一段、下一段）里这只脚是不是故意蹭地：刹车那几格。"""
    if not isinstance(q, LO.Seq):
        return False
    return any(g["on"] and g["slide"] is not None and abs(np.ptp([g["slide"](t)[0] for t in np.linspace(g["t0"], g["t1"], 9)])) > 0.004 for g in q.foot[sd].segs)


def report(c, S):
    fr = ends(c, S)
    r = dict(slip=(0, ""), skid=(0, ""), over=(0, ""), low=(9, ""), tip=(9, ""), blade=(9, ""))
    skids = {sd: any(skid(q, sd) for q in (c.seq, c.seq.a, c.seq.b)) for sd in "RL"}
    for j, (t, st, p, on, g) in enumerate(fr):
        for sd in "RL":
            z = (min(p["toe" + sd][2], p["heel" + sd][2]) - g) * 100
            r["low"] = min(r["low"], (z, t))
            if j and on[sd]["on"] and fr[j - 1][3][sd]["on"]:
                d = abs(on[sd]["ball"][0] - fr[j - 1][3][sd]["ball"][0]) * 100
                k = "skid" if skids[sd] else "slip"
                r[k] = max(r[k], (d, t))
        r["over"] = max(r["over"], (max(st["c"].get("over", {"R": 0}).values()) * 100, t))
        r["tip"] = min(r["tip"], ((p["tip"][2] - g) * 100, t))
        e = p["tip"] - st["d"] * (S.m.r.blade_tip - 0.30)       # 刀离开手 30 厘米以外的那段，离脊柱多远
        r["blade"] = min(r["blade"], (seg_dist(e, p["tip"], p["hip"], p["head"]) * 100, t))
    J = {}
    for k in fr[0][2]:
        v = np.array([q[2][k] for q in fr])[:, [0, 2]]
        if len(v) > 2:
            a = np.linalg.norm(v[2:] - 2 * v[1:-1] + v[:-2], axis=1) * 100
            j = int(a.argmax())
            J[k] = (float(a[j]), fr[j + 1][0])
    return r, J


def joints(L):
    """每一段播完，表里写的下一格和这一段的最后一格是不是同一个姿势（登记错了相位，游戏里接过去那一格手脚会一跳）。返回 [(段, 接到哪, 最远的关节差几厘米, 是不是对不上)]。"""
    R, out = LL.Rules(L), {}
    for c in L.clips.values():
        if c.loop:
            continue
        P, air = L.F[c.base + c.n - 1], c.goal in ("airturn", "airback")
        for want in ("idle", "walk", "run"):
            nm, k, flip = R.after(c.name, want)
            flip = flip or c.goal == "airturn"                  # 半空掉头的朝向由游戏在交接那一格翻；最后一格没画，差着一个 tick
            A = P if not flip else P * [-1, 1] if air else P[LL.TURNED] * [-1, 1]      # 贴着地转身是转到一半换镜像，两只手也对调
            d = [np.linalg.norm(L.F[L.fid(nm, k)] - A[o], axis=1) * 100 for o in (np.arange(len(A)), LL.LEGSWAP)]
            d = min(d, key=lambda q: q[:14].max())
            out[c.name, nm, k] = (float(d[:14].max()), bool(d[:14].max() > (SEAM[1] if flip else SEAM[0]) or d[14:].max() > SEAM[2]))
    return [(a, "%s 第 %d 格" % (b, k), d, bad) for (a, b, k), (d, bad) in out.items()]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    want = lambda c: not a.names or any(n in c.name for n in a.names)
    L = LL.Lib(note=lambda c, S: report(c, S) if want(c) else None)
    bad = 0
    for c in L.clips.values():
        if c.loop or c.note is None:
            continue
        r, J = c.note
        k2 = 3.0 if c.goal in ("airdash", "airback") else 2.2 if c.goal in ("dodge", "back", "air") or any(w in c.name for w in ("影穿", "转", "落")) else 1.0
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
    J = [j for j in joints(L) if not a.names or any(n in j[0] for n in a.names)]
    for nm, to, d, off in J:
        if off or a.all:
            print("%-10s 播完接 %s：最远的关节差 %.1f 厘米%s" % (nm, to, d, "，对不上" if off else ""))
    print("一共 %d 段，要看的 %d 段；%d 个接头，对不上的 %d 个" % (sum(not c.loop for c in L.clips.values()), bad, len(J), sum(j[3] for j in J)))


if __name__ == "__main__":
    main()
