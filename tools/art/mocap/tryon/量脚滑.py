"""脚踩着地还在挪，就是滑。每一段左右脚各滑了多少、一格最多滑多少、在第几格；再报哪根骨头哪一格快慢变得最急。
   python 量脚滑.py 文件夹 [从哪个动作起算]    （文件夹 = 演一遍.gd 的 --out；第二个比如 rest = 只算点灯、醒来那段起头以后）
脚尖离它最低的地方不到 1.2 厘米，算踩着。走路抬脚抬得低的那几格也会算进来，看图分得清。"""
import json, sys
import numpy as np

J = json.load(open(sys.argv[1] + "/记账.json", encoding="utf-8"))
D = np.fromfile(sys.argv[1] + "/记账.bin", np.float32).reshape(-1, J["each"])
bones, more, n = J["bones"], J["more"], len(J["bones"])
for s in J["segs"]:
    d = D[s["from"]:s["from"] + s["n"]]
    P = d[:, :n * 7].reshape(len(d), n, 7)[:, :, :3].copy()
    P[:, :, 0] = P[:, :, 0] * d[:, n * 7 + more.index("face")][:, None] + d[:, n * 7 + more.index("x")][:, None]
    since = next((k[0] for k in s["by"] if len(sys.argv) > 2 and k[1].startswith(sys.argv[2])), 1) - 1
    out = []
    for side in "LR":
        t = P[:, bones.index("toe_" + side)]
        low = t[:, 1] < np.percentile(t[:, 1], 10) + 0.012
        v = np.abs(np.diff(t[:, 0])) * 100 * (low[1:] & low[:-1])
        v[:since] = 0
        out.append("%s脚 %.1f（一格最多 %.1f，第 %d 格）" % ("左" if side == "L" else "右", v.sum(), v.max(), v.argmax() + 1))
    a = np.linalg.norm(np.diff(P, 2, axis=0), axis=2)[max(since - 1, 0):] * 100
    w = np.unravel_index(a.argmax(), a.shape)
    print("%s：滑了 %s；最急 %s 第 %d 格 %.1f 厘米/格²" % (s["name"], "，".join(out), bones[w[1]], w[0] + 1 + max(since - 1, 0), a.max()))
