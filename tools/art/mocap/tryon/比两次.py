"""两次演的一格一格比：改了一处，别的动作有没有跟着变；两种换身子的办法，出来的是不是一样。
   python 比两次.py 甲文件夹 乙文件夹    （文件夹 = 演一遍.gd 的 --out）
哪一段、第几格、哪根骨头差多少，都报出来。朝向差 0.1 度以内是算出来的零头，不算。
两边的段对不上的（多出来的、长短不一样的）比不了，单列一行，别当成没变。"""
import json, sys
import numpy as np

a, b = sys.argv[1:3]
J, K = [json.load(open(x + "/记账.json", encoding="utf-8")) for x in (a, b)]
assert J["bones"] == K["bones"] and J["each"] == K["each"], "两边的骨架不一样"
A, B = [np.fromfile(x + "/记账.bin", np.float32).reshape(-1, J["each"]) for x in (a, b)]
other = {s["name"]: s for s in K["segs"]}
both = [(s, other[s["name"]]) for s in J["segs"] if s["name"] in other and other[s["name"]]["n"] == s["n"]]
assert both, "两边没有一段对得上"
n = len(J["bones"])
rows, far, spin, frames, worse = [], 0.0, 0.0, 0, 0
for s, t in both:
    P, Q = A[s["from"]:s["from"] + s["n"]], B[t["from"]:t["from"] + t["n"]]
    p, q = [x[:, :n * 7].reshape(-1, n, 7) for x in (P, Q)]
    at = np.linalg.norm(p[:, :, :3] - q[:, :, :3], axis=2) * 100
    turn = np.degrees(2 * np.arccos(np.clip(np.abs((p[:, :, 3:] * q[:, :, 3:]).sum(2)), 0, 1)))
    k = np.where((at.max(1) > 0.01) | (turn.max(1) > 0.1) | (np.abs(P[:, n * 7:] - Q[:, n * 7:]).max(1) > 1e-3))[0]
    far, spin, frames, worse = max(far, at.max()), max(spin, turn.max()), frames + s["n"], worse + len(k)
    if len(k):
        w = k[at[k].max(1).argmax()]
        rows.append("  %s：%d 格不一样，第 %d 到 %d 格，最糟第 %d 格 %s 差 %.2f 厘米" % (s["name"], len(k), k[0], k[-1], w, J["bones"][at[w].argmax()], at[w].max()))
print("%d 段 %d 格，不一样的 %d 格；位置最多差 %.2f 厘米，朝向最多差 %.1f 度" % (len(both), frames, worse, far, spin))
print("\n".join(rows)) if rows else None
done = {s["name"] for s, _ in both}
for who, segs in (("甲", J["segs"]), ("乙", K["segs"])):
    left = [s["name"] for s in segs if s["name"] not in done]
    if left: print("  没比（对不上）%s：%s" % (who, "、".join(left)))
