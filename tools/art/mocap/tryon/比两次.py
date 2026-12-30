"""两次演的一格一格比：改了一处，别的动作有没有跟着变；两种换身子的办法，出来的是不是一样。
   python 比两次.py 甲文件夹 乙文件夹    （文件夹 = 演一遍.gd 的 --out，两边演的得是同一套）
哪一段、第几格、哪根骨头差多少，都报出来。朝向差 0.1 度以内是算出来的零头，不算。"""
import json, sys
import numpy as np

a, b = sys.argv[1:3]
J, K = [json.load(open(x + "/记账.json", encoding="utf-8")) for x in (a, b)]
A, B = [np.fromfile(x + "/记账.bin", np.float32).reshape(-1, J["each"]) for x in (a, b)]
assert [(s["name"], s["n"]) for s in J["segs"]] == [(s["name"], s["n"]) for s in K["segs"]], "两边演的不是同一套"
n = len(J["bones"])
Pa, Pb = [x[:, :n * 7].reshape(-1, n, 7) for x in (A, B)]
at = np.linalg.norm(Pa[:, :, :3] - Pb[:, :, :3], axis=2) * 100
turn = np.degrees(2 * np.arccos(np.clip(np.abs((Pa[:, :, 3:] * Pb[:, :, 3:]).sum(2)), 0, 1)))
more = np.abs(A[:, n * 7:] - B[:, n * 7:])
bad = (at.max(1) > 0.01) | (turn.max(1) > 0.1) | (more.max(1) > 1e-3)
print("%d 段 %d 格，不一样的 %d 格；位置最多差 %.2f 厘米，朝向最多差 %.1f 度" % (len(J["segs"]), len(A), bad.sum(), at.max(), turn.max()))
for s in J["segs"]:
    k = np.where(bad[s["from"]:s["from"] + s["n"]])[0]
    if len(k):
        w = k[at[s["from"] + k].max(1).argmax()]
        i = s["from"] + w
        print("  %s：%d 格不一样，第 %d 到 %d 格，最糟第 %d 格 %s 差 %.2f 厘米" % (s["name"], len(k), k[0], k[-1], w, J["bones"][at[i].argmax()], at[i].max()))
