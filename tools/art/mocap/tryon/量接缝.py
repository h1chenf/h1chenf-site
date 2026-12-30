"""动作接动作的那一格，身子跳没跳、脚扎没扎进地：量“演一遍.gd”记下来的，主要给随手乱按那一套（SET=乱）用，别的套也能量。

    python 量接缝.py 记账文件夹 [跳过几厘米才算，默认 9] [扎进地几厘米才算，默认 2.5] [各列几行，默认 20]

跳：头、胸口、两条小腿和脚，这一格挪的跟前一格、后一格挪的比，偏出去平均几厘米。跟着前一下、后一下的势头走，或者在两样中间，都不算跳。
    全黑的影子分不出左右腿，对调着能对上的不算；照人自己算、照房间里的高低算，取小的（起跳、落地那一格，人自己就要变快慢）。
    换房间全黑的那几格不算。一格就掉头的（往身后闪、转身就砍）本来就要翻过来，会列出来，有十几二十厘米，不是毛病。
扎进地：脚尖那根骨头比人站的地低多少。只看平地上演的，石阶、窗台上量出来不算数。"""
import collections, json, os, re, sys
import numpy as np
SWAP = [2, 3, 0, 1, 4, 5]


def load(d):
    J = json.load(open(os.path.join(d, "记账.json"), encoding="utf-8")); D = np.fromfile(os.path.join(d, "记账.bin"), np.float32).reshape(-1, J["each"]).astype(float)
    n = len(J["bones"]); more = {k: D[:, n * 7 + i] for i, k in enumerate(J["more"])}; P = D[:, :n * 7].reshape(-1, n, 7)[:, :, :3] * 100
    return J, {b: P[:, i] for i, b in enumerate(J["bones"])}, more


def off(d, a, b):
    """这一下 d，离“前一下 a 到后一下 b”那条线多远。"""
    ab = b - a; t = np.clip(((d - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(d - a - ab * t[..., None], axis=-1).mean(-1)


def jumps(at, more):
    """每一格跳了几厘米。"""
    P = np.stack([at[b][:, :2] for b in ("shin_R", "foot_R", "shin_L", "foot_L", "chest", "head")], 1).copy(); P[:, :, 0] *= more["face"][:, None]; P[:, :, 1] += more["up"][:, None] * 100; best = None
    for own in (0, 1):
        Q = P.copy(); Q[:, :, 1] += more["y"][:, None] * 100 * own; same, other = Q[1:] - Q[:-1], Q[1:, SWAP] - Q[:-1]
        use = np.linalg.norm(other, axis=-1).sum(-1) < np.linalg.norm(same, axis=-1).sum(-1); d = np.where(use[:, None, None], other, same); a, b, c = d[:-2], d[1:-1], d[2:]; e = np.zeros(len(P))
        e[2:len(b) + 2] = np.min([off(b, x, y) for x in (a, a[:, SWAP]) for y in (c, c[:, SWAP])], axis=0); best = e if best is None else np.minimum(best, e)
    if "black" in more: dark = more["black"] > 0.9; best[1:][dark[1:] | dark[:-1]] = 0                      # 换房间全黑的那几格，看不见
    return best


def sinks(J, at, more):
    """每一格脚尖比地低几厘米。地多高照这一段里着地的时候人站的点算。"""
    low = np.minimum(at["toe_R"][:, 1], at["toe_L"][:, 1]) + (more["up"] + more["y"]) * 100; out = np.zeros(len(low))
    for s in J["segs"]:
        k = slice(s["from"], s["from"] + s["n"]); on = more["on_ground"][k] > 0.5
        if on.any(): out[k] = more["y"][k][on].min() * 100 - low[k]
    return out


def show(J, v, lim, top, what):
    """照“从哪一段接到哪一段的第几格”归堆，最糟的排前头。"""
    name = lambda s: re.sub(r"[\d.]+$", "", s.split(" ")[0]); G = collections.defaultdict(list)
    for s in J["segs"]:
        for t in range(3, s["n"] - 2):
            if v[s["from"] + t] > lim:
                now = [b for b in s["by"] if b[0] <= t]; k = t - now[-1][0]; G[name(now[-2][1]) if len(now) > 1 and k < 4 else "", name(now[-1][1]), min(k, 12)].append((v[s["from"] + t], s["name"], t))
    print("%s超过 %g 厘米的 %d 格，最糟 %.1f 厘米" % (what, lim, sum(map(len, G.values())), max([max(x)[0] for x in G.values()] or [0])))
    for (a, b, k), x in sorted(G.items(), key=lambda z: -max(z[1])[0])[:top]: print("  %5.1f 厘米，%d 回  %s → %s 第 %d 格%s   在 %s 第 %d 格" % (max(x)[0], len(x), a, b, k, "以后" if k == 12 else "", *max(x)[1:]))


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    q = [float(x) for x in sys.argv[2:]] + [9.0, 2.5, 20][len(sys.argv) - 2:]; J, at, more = load(sys.argv[1])
    show(J, jumps(at, more), q[0], int(q[2]), "身子一格跳"); show(J, sinks(J, at, more), q[1], int(q[2]), "脚扎进地")
