"""真人片子和我们编的段子，用同一把尺量重心和两只脚：谁先动、落在哪、脚跟先还是脚尖先、膝盖弯多少。
编挨打、往后退、抢步这种手上没有现成底子的段子时，找一条差不多的真人片子，两张表对着看。

    python 量重心和脚.py 片子.bvh 从 到 [隔几格] [走]      真人的，60 格一秒。写“走”就按人往哪走看，不写按脸朝哪看（侧着走、被人拽着走的要写）
    python 量重心和脚.py 段.npz …                          编的（总包 数据/ 里那种），一格一行

x 朝脸的方向（米），真人的从第一格的胯算起，编的从人站的那个点算起。掌仰：脚尖翘起来是正的，脚跟抬起来是负的。
真人片子的“从 到”里，两只脚都得有几格是踩平的（多带上站稳以后那一段），不然掌仰会偏十几度。"""
import sys
import numpy as np
W = dict(hip=.14, chest=.22, neck=.08, head=.08, ual=.027, uar=.027, fal=.022, far=.022, thl=.05, thr=.05, kl=.10, kr=.10, al=.045, ar=.045)          # 身上各处占几成重量
CMU = dict(hip="Hips", chest="Spine1", neck="Neck1", head="Head", ual="LeftArm", uar="RightArm", fal="LeftForeArm", far="RightForeArm", hl="LeftHand", hr="RightHand", thl="LeftUpLeg", thr="RightUpLeg", kl="LeftLeg", kr="RightLeg", al="LeftFoot", ar="RightFoot", bl="LeftToeBase", br="RightToeBase")
US = dict(hip="hips", chest="chest", neck="neck", head="head", ual="uarm_L", uar="uarm_R", fal="farm_L", far="farm_R", hl="hand_L", hr="hand_R", thl="thigh_L", thr="thigh_R", kl="shin_L", kr="shin_R", al="foot_L", ar="foot_R", bl="toe_L", br="toe_R")
FLAT = (0.129, 0.016, 0.115)          # 我们的骨架脚踩平时：踝多高、掌多高、两处隔多远


def feet(d, flat=None):
    """添上脚跟、脚尖和脚掌斜几度。没给踩平的样子，就拿整段里踩得最低的几格当踩平。"""
    for s in "lr":
        a, b = d["a" + s], d["b" + s]
        k = np.argsort(b[:, 1] + a[:, 1])[:max(3, len(a) // 8)]
        ha, hb, ln = flat or (float(np.median(a[k, 1])), float(np.median(b[k, 1])), float(np.median(np.linalg.norm((b - a)[k][:, [0, 2]], axis=1))))
        f = (b - a) / np.linalg.norm(b - a, axis=1)[:, None]
        side = np.cross(f, [0, 1, 0]); side /= np.linalg.norm(side, axis=1)[:, None]
        u = np.cross(side, f); c, q = ln / np.hypot(ln, ha - hb), (ha - hb) / np.hypot(ln, ha - hb)
        F, U = f * c + u * q, u * c - f * q
        d["heel" + s], d["toe" + s], d["pit" + s] = a - F * 0.05 - U * ha, b + F * 0.07 - U * hb, np.degrees(np.arcsin(np.clip(F[:, 1], -1, 1)))
    return d


def real(path, a, b, go=False):
    import fkv
    B, P, _ = fkv.load(path); P = P[::2]; i = B.idx; h = P[:, i["Hips"]]
    f = h[b - 1] - h[a] if go else np.cross((P[a:b, i["LeftUpLeg"]] - P[a:b, i["RightUpLeg"]]).mean(0), [0, 1, 0])
    f = f * [1, 0, 1]; f /= np.linalg.norm(f)
    Q = np.stack([P @ f, P[..., 1], P @ np.cross([0, 1, 0], f)], -1)[a:b]
    Q[..., 0] -= Q[0, i["Hips"], 0]; Q[..., 1] -= min(np.percentile(Q[:, i[k], 1], 5) for k in ("LeftToeBase", "RightToeBase")) - 0.015
    return feet({k: Q[:, i[v]] for k, v in CMU.items()})


def ours(path):
    z = np.load(path, allow_pickle=False); H = z["head"].astype(float); n = [str(x) for x in z["names"]]
    Q = np.stack([H[..., 0], H[..., 2], H[..., 1]], -1)
    return feet({k: Q[:, n.index(v)] for k, v in US.items()}, FLAT)


def com(d):
    return sum(d[k] * w for k, w in W.items()) / sum(W.values())


def knee(d, s):
    u, v = d["th" + s] - d["k" + s], d["a" + s] - d["k" + s]
    return 180 - np.degrees(np.arccos(np.clip((u * v).sum(1) / np.linalg.norm(u, axis=1) / np.linalg.norm(v, axis=1), -1, 1)))


def show(d, every=1, first=0):
    c = com(d)[:, 0]; v = np.gradient(c) * 60; k = {s: knee(d, s) for s in "lr"}
    lean = np.degrees(np.arctan2(d["neck"][:, 0] - d["hip"][:, 0], d["neck"][:, 1] - d["hip"][:, 1]))
    print("  格 重心x 米每秒  胯高 前倾 | 左：踝x 跟高 尖高 掌仰 | 右：踝x 跟高 尖高 掌仰 | 膝弯 左 右")
    foot = lambda s, t: "%5.2f %5.2f %5.2f %4.0f" % (d["a" + s][t, 0], d["heel" + s][t, 1], d["toe" + s][t, 1], d["pit" + s][t])
    for t in range(0, len(c), every):
        print("%4d %5.2f  %5.2f  %5.2f %4.0f | %s | %s | %3.0f %3.0f" % (t + first, c[t], v[t], d["hip"][t, 1], lean[t], foot("l", t), foot("r", t), k["l"][t], k["r"][t]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("-"): print(__doc__)
    elif a[0].endswith(".bvh"): show(real(a[0], int(a[1]), int(a[2]), "走" in a), int(a[3]) if len(a) > 3 and a[3].isdigit() else 4, int(a[1]))
    else:
        for p in a: print(p); show(ours(p))
