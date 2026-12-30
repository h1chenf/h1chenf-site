"""走跑跳闪那一整套（loco），每一段里脚贴着地往前、往后蹭了多远。改了 loco.py、loco_air.py，重出数据以后跑一遍，跟改以前的比。

    python 量贴地滑.py 数据文件夹（taper/hero/data，或者总包的 出/） [列几行，默认 30] [段名]

脚跟、脚掌、脚尖里最低的那一点离地不到 0.8 厘米算贴着地。写了段名的，把那一段每一格两只脚在哪都列出来。
有些是本来就该有的，不用管：跳反闪、跨反闪（人在半空，没有地）；刹R 右脚踩下去往前搓的十厘米、停下来后脚收拢；刚蹬起来那一两格脚尖往后带一下。
要紧的是：踩稳了又往回溜；往前迈的脚一路拖着脚尖，或者先往后退一大截。"""
import gzip, json, os, sys
import numpy as np
from scipy.spatial.transform import Rotation as R
NEAR, HEEL, TIP = 0.8, 0.165, 0.08                              # 离地多少厘米算贴着；脚掌往后到脚跟、往前到脚尖多少米


def load(d):
    m = json.load(open(os.path.join(d, "moves.json"), encoding="utf-8")); lo = json.load(open(os.path.join(d, "loco.json"), encoding="utf-8")); bn, par = m["bones"], m["parents"]; n = len(bn)
    D = np.frombuffer(gzip.open(os.path.join(d, "poses.bin.gz")).read(), "<f4").reshape(-1, m["floats"]).astype(float); P, W = [None] * n, [None] * n
    for i in range(n):
        p, q = D[:, i * 7:i * 7 + 3], R.from_quat(D[:, i * 7 + 3:i * 7 + 7])
        P[i], W[i] = (p, q) if par[i] < 0 else (P[par[i]] + W[par[i]].apply(p), W[par[i]] * q)
    return m, lo, {b: (P[i], W[i]) for i, b in enumerate(bn)}


def soles(pack, clip):
    """这一段每一格，右脚、左脚的脚跟、脚掌、脚尖在哪（厘米，x 往前，从这一段的头一格算起）。"""
    m, lo, B = pack; s0 = m["clips"]["loco"]["start"]; still = s0 + next(int(c[1]) for c in lo["clips"] if c[0] == "idle"); a, n = int(clip[1]), int(clip[2]); go = np.array(lo["adv"][a:a + n]); x = np.cumsum(go) - go[0]; out = {}
    for sd in "RL":
        (pf, wf), (pt, wt) = B["foot_" + sd], B["toe_" + sd]; flat = np.array([1.0, 0, 1]); ball = pt[still] * flat; ahead = ball - pf[still] * flat; ahead /= np.linalg.norm(ahead); q = []
        for p, w, at in ((pf, wf, ball - ahead * HEEL), (pt, wt, ball), (pt, wt, ball + ahead * TIP)):
            v = (p + (w * w[still].inv()).apply(at - p[still]))[s0 + a:s0 + a + n] * 100; q.append(v + np.c_[x * 100, x * 0, x * 0])
        out[sd] = np.stack(q, 1)
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    pack = load(sys.argv[1]); rows = []; one = sys.argv[3] if len(sys.argv) > 3 else ""
    for c in pack[1]["clips"]:
        if c[4] == "air" or one and c[0] != one: continue
        for sd, q in soles(pack, c).items():
            if one: print("%s脚  脚跟、脚掌、脚尖各在前面多远、离地多高（厘米）" % "右左"["RL".index(sd)]); [print("  %2d  " % t + "   ".join("%6.1f %5.1f" % (v[0], v[1]) for v in q[t])) for t in range(len(q))]
            go = back = 0.0
            for t in range(1, len(q)):
                j = q[t, :, 1].argmin()
                if q[t, j, 1] < NEAR and q[t - 1, j, 1] < NEAR: v = q[t, j, 0] - q[t - 1, j, 0]; go += max(v, 0.0); back += max(-v, 0.0)
            rows.append((back, go, c[0], sd))
    for b, g, nm, sd in sorted(rows, key=lambda r: -(r[0] * 2 + r[1]))[:int(sys.argv[2]) if len(sys.argv) > 2 else 30]: print("%s：%s脚贴着地往后 %.0f 厘米，往前 %.0f 厘米" % (nm, "右左"["RL".index(sd)], b, g))
