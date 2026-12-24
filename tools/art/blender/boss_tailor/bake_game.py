"""把裁缝的动作、模型、判定框导成游戏直接读的数据（game/ 里的脚本读它）。

用法：bake_game.py [clips|mesh|pack|all] [招名 ...]
  clips  每段动作一个 clips/<名>.npz（四个进程一起跑，全部约一分钟）
  mesh   皮肤网格、剪刃网格、缩好的贴图
  pack   合成 tailor.json + tailor_pose.bin.gz + tailor_lines.bin.gz
环境变量同 paths.py；输出在 TAILOR_OUT/game。

坐标：引擎里 x 前、y 左（背离镜头）、z 上；这里全换成 Godot 的 x 右、y 上、z 朝镜头（x, z, -y）。
每段动作都不带顿帧（顿帧由游戏在砍中时自己停）；胯在哪，根就在哪：root[t] 是胯的 x，别的都相对它存。

一个 tick 存这些数（float32）：
  胯的高、深（2）；身子每根骨头相对父骨的四元数（nb×4）；布骨头相对“挂点”（裙摆挂胯、头发挂头）的位置和四元数（nc×7）；
  两片剪刃各 9 个数：挂在哪（-1 看不见，0 世界，1 右手，2 左手）、位置、四元数、大小。挂世界的，位置相对这段动作的起点。
"""

import gzip, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from make_sfx import write as sfx
from paths import DATA, OUT
from taper_math import rot

GAME = OUT / "game"
C = np.array([[1.0, 0, 0], [0, 0, 1.0], [0, -1.0, 0]])  # 引擎 → Godot
PX_PER_M = 34.285714


def quat(M):
    """旋转矩阵（…×3×3）→ 四元数 xyzw。"""
    M = np.asarray(M)
    m = M.reshape(-1, 3, 3)
    t = np.trace(m, axis1=1, axis2=2)
    q = np.empty((len(m), 4))
    # 四个分量里挑最大的那个开方，数值稳
    v = np.stack([1 + t, 1 + 2 * m[:, 0, 0] - t, 1 + 2 * m[:, 1, 1] - t, 1 + 2 * m[:, 2, 2] - t], 1)
    k = v.argmax(1)
    s = np.sqrt(np.maximum(v[np.arange(len(m)), k], 1e-12)) * 2
    d = lambda a, b, sg: (m[:, a, b] + sg * m[:, b, a]) / s
    w = [d(2, 1, -1), d(0, 2, -1), d(1, 0, -1)]
    xy, yz, zx = d(0, 1, 1), d(1, 2, 1), d(0, 2, 1)
    r = s / 4
    opts = np.stack(
        [
            np.stack([w[0], w[1], w[2], r], 1),
            np.stack([r, xy, zx, w[0]], 1),
            np.stack([xy, r, yz, w[1]], 1),
            np.stack([zx, yz, r, w[2]], 1),
        ],
        1,
    )
    q = opts[np.arange(len(m)), k]
    return (q / np.linalg.norm(q, axis=1, keepdims=True)).reshape(M.shape[:-2] + (4,))


def steady(q):
    """同一根骨头前后两个 tick 的四元数取同一边，插值时不绕远路。"""
    q = q.copy()
    for t in range(1, len(q)):
        s = (q[t] * q[t - 1]).sum(-1, keepdims=True) < 0
        q[t] = np.where(s, -q[t], q[t])
    return q


def carriers(rig):
    return np.array([rig.i["head"] if n.startswith("hr_") else rig.i["hips"] for n in rig.names[rig.nbody :]])


def swept(st0, st1, segs, w=0.05):
    """两格之间剪刃扫过的地方，拆成一条条 0.2 米宽的小竖框 [x0, z0, x1, z1]。segs 是取线段的函数。"""
    P = []
    a, b = segs(st0), segs(st1)
    for (p0, p1), (q0, q1) in zip(a, b):
        for u in (0.25, 0.5, 0.75, 1.0):
            A, B = p0 * (1 - u) + q0 * u, p1 * (1 - u) + q1 * u
            n = max(2, int(np.linalg.norm(B - A) / 0.05))
            P += [A + (B - A) * v for v in np.linspace(0, 1, n)]
    if not P:
        return []
    P = np.array(P)[:, [0, 2]]
    out = []
    for k in np.unique(np.floor(P[:, 0] / 0.2)):
        z = P[np.floor(P[:, 0] / 0.2) == k]
        out.append([z[:, 0].min() - w, z[:, 1].min() - w, z[:, 0].max() + w, z[:, 1].max() + w])
    return out


def blades_of(m, t):
    """这一格两片剪刃：[(挂在哪, o, M, 大小)]，手里没有的那只先拿飞着、插着的补上。"""
    st = m.frames[t]
    pr = m.props(t) if m.props else {}
    free = list(pr.get("blades", []))
    H = st["c"]["hand"]
    out = []
    for sd in "RL":
        b = st["blade"][sd]
        if b["show"]:
            own = 1 if sd == "R" else 2
            hold = own if H[sd]["w"] > 0.5 else 0
            if H["R"]["jw"] > 0.5:  # 合成一把：两片都跟着握剪的那只手
                hold = 1 if H["R"]["w"] > 0.5 else (2 if H["L"]["w"] > 0.5 else 0)
            out.append((hold, b["o"], b["M"], b["s"]))
        elif free:
            q = free.pop(0)
            out.append((0, np.asarray(q[0], float), np.asarray(q[1], float), q[2] if len(q) > 2 else 1.0))
        else:
            out.append((-1, np.zeros(3), np.eye(3), 1.0))
    return out


def square(BL):
    """剪刃的三个轴理成右手系的正交架（刃尖方向不动），不然转不成四元数；刃口方向没了的那一格沿用上一格的。"""
    for t, two in enumerate(BL):
        for k, (at, o, M, s) in enumerate(two):
            if at < 0:
                continue
            d = M[:, 1] / np.linalg.norm(M[:, 1])
            for e in [M[:, 0]] + [BL[j][k][2][:, 0] for j in (t - 1, t + 1) if 0 <= j < len(BL)]:
                e = e - d * (e @ d)
                if np.linalg.norm(e) > 0.2:
                    break
            e = e / np.linalg.norm(e)
            two[k] = (at, o, np.stack([e, d, np.cross(e, d)], 1), s)
    return BL


def mixed(A, B, w, last=None):
    """从 A 的朝向往 B 转 w 成，返回 (朝向, 差多少)。last 是上一格的差：差到快 180 度时照上一格那边转，不来回翻。"""
    d = quat(B @ A.T)
    if d[3] < 0 if last is None else d @ last < 0:
        d = -d
    ax, g = d[:3], 2 * np.arctan2(np.linalg.norm(d[:3]), d[3])
    return (rot(ax, np.degrees(g) * w) if np.linalg.norm(ax) > 1e-6 else np.eye(3)) @ A, d


def settle(BL, wrist):
    """剪刃一格之内换了手、换了握法、脱了手，画面上会瞬移一下：把它揉进前后几格。
    前半段照原来的挂法往后延，后半段照新的挂法往前延，从这头慢慢转到那头。wrist(t, 1右 / 2左) → 手的 (位置, 朝向)。"""
    n = len(BL)
    log = []
    for k in (0, 1):
        q = [BL[t][k] for t in range(n)]
        v, a = np.zeros(n + 1), np.zeros(n + 1)
        for t in range(1, n):
            if q[t - 1][0] >= 0 and q[t][0] >= 0:
                (_, o0, M0, s0), (_, o1, M1, s1) = q[t - 1], q[t]
                v[t] = np.linalg.norm(o1 + M1[:, 1] * 1.1 * s1 - o0 - M0[:, 1] * 1.1 * s0)
                a[t] = np.degrees(np.arccos(np.clip((np.trace(M0.T @ M1) - 1) / 2, -1, 1)))
        bad = [
            t
            for t in range(1, n)
            if a[t] > 70 or a[t] > 25 + 2.5 * max(a[t - 1], a[t + 1]) or v[t] > 0.12 + 2.5 * max(v[t - 1], v[t + 1])
        ]
        while bad:
            t0 = t1 = bad.pop(0)
            while bad and bad[0] <= t1 + 3:
                t1 = bad.pop(0)
            far = np.linalg.norm(q[t1][1] - q[t0 - 1][1]) + 0.55 * np.linalg.norm(q[t1][2][:, 1] - q[t0 - 1][2][:, 1])
            w = int(np.clip(round(4 + 3 * far), 5, 10))
            lo, hi = max(t0 - w, 0), min(t1 + w, n)

            def hung(src, t):  # src 那一格的挂法，放到第 t 格
                at, o, M, s = q[src]
                if at == 0:
                    return o, M, s
                (p0, R0), (p1, R1) = wrist(src, at), wrist(t, at)
                return p1 + R1 @ R0.T @ (o - p0), R1 @ R0.T @ M, s

            d = None
            for t in range(lo, hi):
                u = (t - lo + 1) / (hi - lo + 1)
                u = u * u * (3 - 2 * u)
                A = q[t][1:] if t < t0 else hung(t0 - 1, t)
                B = q[t][1:] if t >= t1 else hung(t1, t)
                at = q[min(t, t0 - 1)][0] if u < 0.5 else q[max(t, t1)][0]
                M, d = mixed(A[1], B[1], u, d)
                BL[t][k] = (at, A[0] * (1 - u) + B[0] * u, M, A[2] * (1 - u) + B[2] * u)
            log.append(("RL"[k], t0, t1, w))
    return log


def tied(p, body, blades, near=0.14):
    """线头系在哪：离哪只手、哪只脚、哪片剪刃最近，就记在它身上（接动作时手挪到哪，线头跟到哪）。
    返回 [系在哪, 在它自己坐标里的 x, y, z]：0 没系着，1、2 右左手，3、4 右左脚，5、6 第一、二片刃。"""
    best = [near, [0, 0.0, 0.0, 0.0]]
    for k, (at, R, tips) in enumerate(body):
        d = min(np.linalg.norm(p - q) for q in tips)
        if d < best[0]:
            best = [d, [k + 1, *((C @ R @ C.T).T @ (C @ (p - at)))]]
    for k, (at, o, M, s) in enumerate(blades):
        if at >= 0:
            v = M.T @ (p - o) / s
            d = np.linalg.norm(v - [0, np.clip(v[1], -0.75, 1.0), 0]) * s
            if d < best[0]:
                best = [d, [k + 5, *v]]
    return best[1]


def tread(m, sd, t):
    """这只脚这一格怎么放着：0 抬着，1 踩实，2 贴着地自己滑，3 踩着线、跟着胯一起滑。"""
    f = m.feet[sd].at(t)
    return {"plant": 1, "slide": 3 if f["sg"].get("along") else 2}.get(f["kind"], 0)


def clip(nm):
    from engine import Body, Rig, TIP_Y
    from fight_table import HITS
    from move_list import MOVES

    rig = Rig()
    i, nb = rig.i, int(rig.nbody)
    m = MOVES[nm](Body(rig))
    m.stops = []
    m.build()
    fr = m.frames
    n = len(fr)
    h = np.array([s["h"] for s in fr])
    R = np.array([s["R"] for s in fr])
    car = carriers(rig)
    hips = i["hips"]
    root = h[:, hips, 0].copy()
    x0 = root[0]
    RG = C @ R @ C.T
    par = rig.par[:nb]
    loc = np.einsum("tnji,tnjk->tnik", RG[:, np.maximum(par, 0)], RG[:, :nb])
    loc[:, 0] = np.eye(3)  # root 不用
    loc[:, hips] = RG[:, hips]
    qb = steady(quat(loc))
    Rc = RG[:, car]
    qc = steady(quat(np.einsum("tnji,tnjk->tnik", Rc, RG[:, nb:])))
    pc = np.einsum("tnji,tnj->tni", Rc, (h[:, nb:] - h[:, car]) @ C.T)
    hp = np.stack([h[:, hips, 2], -h[:, hips, 1]], 1)
    BL = square([blades_of(m, t) for t in range(n)])
    hw = [None, i["hand_R"], i["hand_L"]]
    soft = settle(BL, lambda t, at: (h[t, hw[at]], R[t, hw[at]]))
    B = np.zeros((n, 2, 9))
    for t in range(n):
        for k, (at, o, M, s) in enumerate(BL[t]):
            G, p = C @ M, C @ o
            if at > 0:
                q = i["hand_" + ("R" if at == 1 else "L")]
                G, p = RG[t, q].T @ G, RG[t, q].T @ (C @ (o - h[t, q]))
            else:
                p = p - [x0, 0, 0]
            B[t, k] = [at, *p, *quat(G), s]
    for k in range(2):  # 同一个挂法连着的几格里，四元数取同一边
        for t in range(1, n):
            if B[t, k, 0] == B[t - 1, k, 0] and B[t, k, 4:8] @ B[t - 1, k, 4:8] < 0:
                B[t, k, 4:8] *= -1
    pose = np.concatenate([hp, qb.reshape(n, -1), np.concatenate([pc, qc], -1).reshape(n, -1), B.reshape(n, -1)], 1)
    # 线、粉线：都是画面里的折线（x 相对起点，z 高）
    lines = []
    for t in range(n):
        pr = m.props(t) if m.props else {}
        parts = [
            (h[t, i[a + sd]], R[t, i[a + sd]], [h[t, i[b + sd]] for b in (a, *more)])
            for a, more in (("hand_", ("idx3_", "thb3_", "mid2_")), ("foot_", ("toe_",)))
            for sd in "RL"
        ]
        out = [
            (0, [[p[0] - x0, p[2], *tied(np.array(p, float), parts, BL[t])] for p in q]) for q in pr.get("threads", [])
        ]
        lines.append(out + [(1, [[p[0] - x0, p[2], 0, 0, 0, 0] for p in q]) for q in pr.get("chalk", [])])
    # 她手里、脚下的裙子：每件一格 7 个数（离胯多远、往里多深、颈口多高、转到多少度、前后歪、左右歪、裙摆撑开几成）
    gown = []
    for t in range(n):
        pr = m.props(t) if m.props else {}
        gown.append(
            [[round(float(v) - (root[t] if k == 0 else 0.0), 3) for k, v in enumerate(pr[q])] for q in ("dress", "dress2") if q in pr]
        )
    # 挨打的框：身子、头、膝盖围出来的那一块，相对胯
    hurt = []
    for t in range(n):
        top = h[t, i["head"]] + R[t, i["head"]] @ np.array([0.02, 0, 0.22])
        P = np.array([h[t, i[q]] for q in ("hips", "spine", "chest", "neck", "head", "shin_R", "shin_L")] + [top])
        z0 = min(h[t, i["toe_R"], 2], h[t, i["toe_L"], 2])
        x = P[:, 0] - root[t]
        hurt.append([x.min() - 0.11, max(0.0, min(P[:, 2].min() - 0.12, z0)), x.max() + 0.11, P[:, 2].max() + 0.04])
    # 伤害框：两格之间刃扫过的地方
    hits = []
    for q in HITS.get(nm, []):
        q = dict(q)
        a, b = q["win"]
        src = q["src"]
        abs_ = bool(q.get("abs"))

        def segs(t):
            out = []
            if src in ("R", "L", "RL"):
                for sd in src:
                    at, o, M, s = BL[t]["RL".index(sd)]
                    if at >= 0:
                        out.append((o + M[:, 1] * 0.06 * s, o + M[:, 1] * TIP_Y * s))
                    if at > 0 and not abs_:  # 抡过来的是整条小臂带着剪子：贴在她身上的人也躲不进刃的里圈
                        arm = "RL"[at - 1]
                        out.append((h[t, i["farm_" + arm]], o + M[:, 1] * 0.06 * s))
            elif src == "body":  # 人就是刀：从脚到剪尖一整条
                pts = [h[t, i[k]] for k in ("foot_R", "hips", "chest", "head")]
                out = list(zip(pts[:-1], pts[1:]))
                for at, o, M, s in BL[t]:
                    if at >= 0:
                        out.append((o - M[:, 1] * 0.3 * s, o + M[:, 1] * TIP_Y * s))
            elif src in ("footR", "footL"):  # 踢：从膝盖到鞋尖
                sd = src[-1]
                out += [(h[t, i["shin_" + sd]], h[t, i["foot_" + sd]]), (h[t, i["foot_" + sd]], h[t, i["toe_" + sd]])]
            elif src == "hands":
                for sd in "RL":
                    out.append((h[t, i["farm_" + sd]], h[t, i["mid2_" + sd]]))
                out.append((h[t, hips], h[t, i["chest"]]))
            return out

        bx = []
        for t in range(a, b):
            L = swept(max(t - 1, 0), t, segs, q.get("fat", 0.05))
            if "rect" in q:
                bx.append([[float(v) for v in q["rect"]]])
                continue
            r = x0 if abs_ else root[t]
            L = [[v[0] - r, max(v[1], 0.0), v[2] - r, max(v[3], 0.05)] for v in L]
            if "lim" in q:  # 只留身前（或身后）这一截，免得收回来的刃在背后也伤人
                lo, hi = q["lim"]
                L = [[max(v[0], lo), v[1], min(v[2], hi), v[3]] for v in L if v[2] > lo and v[0] < hi]
            bx.append([[round(float(c), 3) for c in v] for v in L])
        q["box"] = bx
        if not q["glint"]:  # 同一组里后面的刀不再预警
            hits.append(q)
            continue
        t, at = q["glint"]
        if at[0] == "C":
            g = np.mean(m.props(t)["chalk"][int(at[1:])], 0)
        elif at == "H":
            g = max((h[t, i["mid2_" + sd]] for sd in "RL"), key=lambda v: v[0])
        elif at == "F":
            g = max((h[t, i["toe_" + sd]] for sd in "RL"), key=lambda v: v[2])
        else:
            _, o, M, s = BL[t]["RL".index(at) if at in "RL" else 0]
            g = o + (M[:, 1] * 0.95 * s if at in "RL" else 0)
        q["glint"] = [t, round(float(g[0] - root[t]), 3), round(float(g[2]), 3), at[0]]
        hits.append(q)
    tip = np.array([[b[1] + b[2][:, 1] * TIP_Y * b[3] - [x0, 0, 0] for b in q] for q in BL])
    low = lambda t, sd: m.boots.lowest(sd, h[t, i["foot_" + sd]], R[t, i["foot_" + sd]], R[t, i["toe_" + sd]])
    foot = [[v for sd in "RL" for v in (tread(m, sd, t), round(max(float(low(t, sd)), 0.0), 3))] for t in range(n)]
    os.makedirs(GAME / "clips", exist_ok=True)
    meta = dict(
        n=n,
        root=[round(float(v - x0), 4) for v in root],
        loop=getattr(m, "loop", None),
        hurt=[[round(float(v), 3) for v in q] for q in hurt],
        hits=hits,
        foot=foot,
        lines=[[(k, [[round(float(v), 3) for v in p] for p in q]) for k, q in L] for L in lines],
        gown=gown if any(gown) else [],
        tip=[[[round(float(p[0]), 3), round(float(p[2]), 3)] for p in q] for q in tip],
    )
    np.savez(GAME / "clips" / (nm + ".npz"), pose=pose.astype(np.float32), meta=json.dumps(meta, ensure_ascii=False))
    return nm, n, soft


def loopify(pose, meta, nb, nc):
    """循环的站架：取中间一小节，最后 24 个 tick 揉进上一小节同一拍，头尾就接上了。"""
    a, b = meta["loop"]
    P = pose[a:b].copy()
    k = 24
    for j in range(k):
        w = (j + 1) / k
        w = w * w * (3 - 2 * w)
        P[-k + j] = P[-k + j] * (1 - w) + pose[a - k + j] * w
    q0 = 2
    for s, e in [(q0 + 4 * v, q0 + 4 * v + 4) for v in range(nb)] + [
        (q0 + 4 * nb + 7 * v + 3, q0 + 4 * nb + 7 * v + 7) for v in range(nc)
    ]:
        P[:, s:e] /= np.linalg.norm(P[:, s:e], axis=1, keepdims=True)
    M = dict(meta, n=b - a)
    for key in ("hurt", "lines", "tip", "foot", "gown"):
        M[key] = meta.get(key, [])[a:b]
    r = meta["root"]
    go = round(r[b] - r[a], 3)  # 一圈走多远；只在原地晃的站架不算走
    M["pace"] = go if abs(go) > 0.1 else 0.0
    M["root"] = [round(v - r[a], 4) for v in r[a:b]] if M["pace"] else [0.0] * (b - a)
    M["loop"] = True
    return P, M


def gz(p, b):
    with gzip.GzipFile(p, "wb", 6, mtime=0) as f:
        f.write(b)


def boots(rig):
    """靴子能弯多少、鞋底什么轮廓，给 tailor_boots.gd 用。"""
    from boots import BACK, BALL, Boots, FWD, TILT, TWIST

    k = Boots(rig).k
    at = lambda P: [[round(float(v), 4) for v in C @ p] for p in P]
    return dict(
        most=[FWD[1], BACK[1], TILT[1], TWIST[1]],
        ball=BALL,
        sole=[at(k[sd]["foot"] - k[sd]["ank"]) for sd in "RL"],
        tip=[at(k[sd]["tip"] - k[sd]["joint"]) for sd in "RL"],
    )


def pack():
    from engine import Rig
    from fight_table import CLIPS, FIGHT, SOUND_LEAD, SOUNDS

    rig = Rig()
    nb = int(rig.nbody)
    nc = len(rig.names) - nb
    P, K, L, at = [], {}, [], 0
    off = 0
    for nm in CLIPS:
        d = np.load(GAME / "clips" / (nm + ".npz"))
        pose, meta = d["pose"], json.loads(str(d["meta"]))
        if meta["loop"]:
            pose, meta = loopify(pose, meta, nb, nc)
        idx = []
        for q in meta.pop("lines"):
            idx.append(off)
            rec = [len(q)]
            for k, pts in q:
                rec += [k, len(pts)] + [v for p in pts for v in p]
            L += rec
            off += len(rec)
        meta["lines"] = idx if any(L[k] for k in idx) else []
        meta["at"] = at
        meta["loop"] = bool(meta["loop"])
        # 头一回有剪刃脱手是第几格：从上一段接过来必须在这之前接完
        own = pose[:, [-18, -9]]
        out = np.nonzero(((own[1:] == 0) & (own[:-1] > 0)).any(1))[0]
        meta["let"] = int(out[0]) + 1 if len(out) else meta["n"]
        meta["snd"] = sorted([max(t - SOUND_LEAD.get(s, 0), 0), s, db] for t, s, db in SOUNDS.get(nm, []))
        meta.update(CLIPS[nm])
        at += meta["n"]
        P.append(np.round(pose * 16384) / 16384)
        K[nm] = meta
    P = np.concatenate(P).astype("<f4")
    My = np.array([1, -1, 1.0])
    H = rig.H
    mir = [int(np.argmin(np.linalg.norm(H - H[k] * My, axis=1))) for k in range(len(H))]
    J = dict(
        px_per_m=PX_PER_M,
        stride=int(P.shape[1]),
        frames=int(P.shape[0]),
        nb=nb,
        nc=nc,
        names=rig.names,
        par=[int(v) for v in rig.par[:nb]],
        car=[int(v) for v in carriers(rig)],
        mirror=mir,
        rest=[[round(float(v), 6) for v in C @ p] for p in H],
        boots=boots(rig),
        clips=K,
        fight=FIGHT,
    )
    json.dump(J, open(GAME / "tailor.json", "w"), ensure_ascii=False, separators=(",", ":"))
    gz(GAME / "tailor_pose.bin.gz", P.tobytes())
    gz(GAME / "tailor_lines.bin.gz", np.array(L, "<f4").tobytes())
    sfx(GAME / "sfx")
    print("pack", P.shape, {k: v["n"] for k, v in K.items()})
    for q in ("tailor.json", "tailor_pose.bin.gz", "tailor_lines.bin.gz"):
        print(q, os.path.getsize(GAME / q) // 1024, "KB")


def reach():
    """每一刀，主角站在她面前（背刺是背后）多远会挨着：# 挨得着，. 挨不着。一格 10 厘米，从贴身数到 3 米。"""
    J = json.load(open(GAME / "tailor.json"))
    w, tall = 7 / PX_PER_M, 54 / PX_PER_M  # 主角挨打的框（player.gd 的 hurt_rect）
    for nm, c in J["clips"].items():
        for q in c["hits"]:
            if q.get("abs"):
                continue
            a, back = q["win"][0], q.get("lim", [0, 1])[1] <= 0
            row = ""
            for k in range(31):
                d = c["root"][a] + (-0.1 if back else 0.1) * k
                at = [(b, c["root"][a + t]) for t, bs in enumerate(q["box"]) for b in bs]
                row += "#" if any(b[0] + r < d + w and b[2] + r > d - w and b[1] < tall for b, r in at) else "."
            print("%-12s %s %-4s %s" % (nm, q["id"], q["kind"], row))


def mesh():
    from comb_hair import comb
    from engine import Rig
    from export_godot import crease, vnorm
    from fast_simplification import simplify
    from PIL import Image
    from scipy.spatial import cKDTree

    os.makedirs(GAME, exist_ok=True)
    rig = Rig()
    F = rig.F
    c = np.concatenate([F.reshape(-1, 1).astype(np.int64), np.round(rig.FUV.reshape(-1, 2) * 8192).astype(np.int64)], 1)
    u, ix, inv = np.unique(c, axis=0, return_index=True, return_inverse=True)
    vid = u[:, 0]
    uv = rig.FUV.reshape(-1, 2)[ix].copy()
    uv[:, 1] = 1.0 - uv[:, 1]
    N = vnorm(rig.P, F)
    ao = np.clip(np.load(DATA / "ao.npy"), 0, 1)
    idx = inv.reshape(-1, 3)[:, [0, 2, 1]]
    ww = rig.ww / rig.ww.sum(1, keepdims=True)
    part = [
        ("pos", (rig.P @ C.T)[vid], "<f4"),
        ("nor", (N @ C.T)[vid], "<f4"),
        ("uv", uv, "<f4"),
        ("ao", ao[vid], "<f4"),
        ("bone", rig.wi[vid], "<i4"),
        ("weight", ww[vid], "<f4"),
        ("idx", idx, "<i4"),
    ]
    # 影子用的粗身子：一万二千面，外形对就行，省得十二万面为了影子再画两遍
    RP, RF = simplify(rig.P.astype(np.float32), F.astype(np.int32), target_count=12000)
    near = cKDTree(rig.P).query(RP)[1]
    part += [
        ("c_pos", RP @ C.T, "<f4"),
        ("c_bone", rig.wi[near], "<i4"),
        ("c_weight", ww[near], "<f4"),
        ("c_idx", RF[:, [0, 2, 1]], "<i4"),
    ]
    SN = (
        np.load(DATA / "shear_nor.npy")
        if os.path.exists(DATA / "shear_nor.npy")
        else crease(rig.SV, rig.SF, rig.SUV, 32)
    )
    part += [
        ("s_pos", rig.SV[rig.SF].reshape(-1, 3), "<f4"),
        ("s_nor", SN.reshape(-1, 3), "<f4"),
        ("s_uv", rig.SUV.reshape(-1, 2), "<f4"),
        ("s_idx", np.arange(len(rig.SF) * 3).reshape(-1, 3)[:, [0, 2, 1]], "<i4"),
    ]
    T, b, at = {}, b"", 0
    for k, a, t in part:
        q = np.ascontiguousarray(a).astype(t).tobytes()
        T[k] = [at, len(q)]
        b += q
        at += len(q)
    gz(GAME / "tailor_mesh.bin.gz", b)
    json.dump(T, open(GAME / "tailor_mesh.json", "w"))
    im = Image.open(DATA / "tex0.jpeg").convert("RGB").resize((2048, 2048), Image.LANCZOS)
    head = np.where(rig.wi[vid] == rig.names.index("head"), ww[vid], 0).sum(1) > 0.4
    im = comb(np.asarray(im), (rig.P @ C.T)[vid], (N @ C.T)[vid], uv, idx, head)
    Image.fromarray(im).save(GAME / "tailor_skin.png")
    Image.open(DATA / "tex2.png").convert("RGB").resize((2048, 2048), Image.LANCZOS).save(GAME / "tailor_bump.png")
    Image.open(DATA / "half_shear_tex.png").convert("RGB").save(GAME / "tailor_shear.png")
    print(
        "mesh",
        len(vid),
        "点",
        len(F),
        "面，影子用",
        len(RF),
        "面;",
        os.path.getsize(GAME / "tailor_mesh.bin.gz") // 1024,
        "KB",
    )


def main():
    from fight_table import CLIPS

    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = sys.argv[2:] or list(CLIPS)
    if what in ("clips", "all"):
        with ProcessPoolExecutor(4) as ex:
            for nm, n, soft in ex.map(clip, names):
                print(nm, n, " ".join("%s%d-%d±%d" % q for q in soft), flush=True)
    if what in ("mesh", "all"):
        mesh()
    if what in ("pack", "clips", "all"):
        pack()
    if what in ("reach", "clips", "all"):
        reach()


if __name__ == "__main__":
    main()
