"""动作数据自己先查一遍，不用开引擎。打好的总包（导进引擎/）、游戏里的 taper/hero/data/ 都能查，几秒钟。
   python 查数据.py 数据文件夹 [转多少度才算抽，不写 = 25]
一格的抽动：骨头转过去又转回来，前后两格自己却差不多。放着看是闪一下，转身、接招的时候还会带着后头几格一起歪。
    走跑跳那张表（loco）里右胳膊三根骨头常报一百多度，是整条胳膊顺着自己拧了半圈，手和刀没动，画出来看不出，不用管；下摆、脚尖三四十度的也看不出。要紧的是招式里头的。
脚尖折多了：跟脚掌差 85 度以上，多半是折到脚后跟那头去了。
脚扎地：平地上的招，脚跟、脚掌、脚尖比地低出 1.5 厘米以上。走跑跳那张表和翻窗不查这样，脚底下不是同一块平地。"""
import gzip, json, sys
import numpy as np
from scipy.spatial.transform import Rotation as R

d = sys.argv[1].rstrip("/"); jerk = float(sys.argv[2]) if len(sys.argv) > 2 else 25.0
m = json.load(open(d + "/moves.json", encoding="utf-8")); lo = json.load(open(d + "/loco.json", encoding="utf-8"))["clips"]
D = np.frombuffer(gzip.open(d + "/poses.bin.gz").read(), np.float32).reshape(-1, m["floats"]).astype(float); bones, par = m["bones"], m["parents"]
Q = [R.from_quat(D[:, i * 7 + 3:i * 7 + 7]) for i in range(len(bones))]
deg = lambda a, b: np.degrees((a.inv() * b).magnitude())

segs = []                                                         # 一段一段连着放的：名字、从第几格、几格
for k, c in m["clips"].items():
    if k.startswith("loco"): segs += [(k + " " + q[0], c["start"] + int(q[1]), int(q[2])) for q in lo]
    else: segs.append((k, c["start"], c["n"]))
n = 0
for k, a, c in segs:
    for i, b in enumerate(bones):
        q = Q[i][a:a + c]; far = 0
        for w in (1, 2):                                          # 抽一格、抽两格
            if c < w + 2: continue
            go = deg(q[:-1], q[1:]); out = np.minimum(go[:c - 1 - w], go[w:]) - deg(q[:-(w + 1)], q[w + 1:])
            for t in np.where(out > jerk)[0]:
                if t + 1 <= far: continue
                far = t + w; n += 1; print("抽动  %s 第 %d 格 %s：转过去 %d 度，转回来 %d 度" % (k, t + 1, b, go[t], go[t + w]))
print("—— 抽动 %d 处" % n)

n = 0
for s in "RL":
    a = np.degrees(Q[bones.index("toe_" + s)].magnitude())
    for k, st, c in segs:
        t = np.where(a[st:st + c] > 85)[0]
        if len(t): n += 1; print("折多了  %s toe_%s：第 %s 格，最多 %d 度" % (k, s, "、".join(map(str, t[:12])) + ("……" if len(t) > 12 else ""), a[st:st + c].max()))
print("—— 脚尖折多了 %d 处" % n)

P, W = [None] * len(bones), [None] * len(bones)                   # 每根骨头在哪、朝哪（人站的那个点算 0）
for i, u in enumerate(par): P[i], W[i] = (D[:, i * 7:i * 7 + 3], Q[i]) if u < 0 else (P[u] + W[u].apply(D[:, i * 7:i * 7 + 3]), W[u] * Q[i])
idle = m["clips"]["loco"]["start"] + next(int(q[1]) for q in lo if q[0] == "idle"); n = 0
for s in "RL":
    f, t = bones.index("foot_" + s), bones.index("toe_" + s); flat = np.array([1.0, 0, 1]); ball = P[t][idle] * flat; ahead = ball - P[f][idle] * flat; ahead /= np.linalg.norm(ahead)
    low = np.stack([(P[b] + W[b].apply(W[b][idle].inv().apply(x - P[b][idle])))[:, 1] for b, x in ((f, ball - ahead * 0.165), (t, ball), (t, ball + ahead * 0.08))]) * 100          # 站着的时候鞋底贴着地，照这个量
    for k, c in m["clips"].items():
        if k.startswith("loco") or "sill" in c: continue
        z = low[:, c["start"]:c["start"] + c["n"]]; j = np.where(z.min(0) < -1.5)[0]
        if len(j): n += 1; w = int(z.min(0).argmin()); print("扎地  %s %s脚：第 %d 到 %d 格里 %d 格，最深第 %d 格 %s %.1f 厘米" % (k, "右" if s == "R" else "左", j[0], j[-1], len(j), w, ("脚跟", "脚掌", "脚尖")[z[:, w].argmin()], -z.min()))
print("—— 脚扎地 %d 处" % n)
