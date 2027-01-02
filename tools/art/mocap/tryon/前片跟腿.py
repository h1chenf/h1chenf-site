"""腿抬高了，前片那两节骨头（skirt_F1、skirt_F2）跟不上：算布的那一套（body3.Skirt）只会顺着胯的正前方推布，大腿一过八十几度就推不动，
再高布就掉回去直着垂，腿从布里穿出来。这里把前片重新搭到抬得高的那条腿上：上节盖住大腿，下节过了膝盖往下垂。

    python 前片跟腿.py 看 数据文件夹                 列出哪几段、哪几格要改，不写
    python 前片跟腿.py 改 数据文件夹 出文件夹         写一份 poses.bin.gz，moves.json、loco.json 原样抄过去；两个文件夹可以是同一个，改过的再改一遍不会再动
    python 前片跟腿.py 改 … --段 new/back.json        按 B 换着看那四段（back.bin.gz 跟 back.json），写到出文件夹里

数据文件夹 = taper/hero/data，或者动作总包打出来的那一包。只动 skirt_F1、skirt_F2 两根骨头，别的骨头、格数、节奏一个数不改。
腿抬得不高、布本来就跟得住的格（站、走、跑一圈）也不动：要改的角度全照那一格的姿势算，头尾两格不匀，所以一段接一段的地方还是接得上。"""
import gzip, json, os, shutil, sys
import numpy as np

THICK, CAP, LEAD = 0.125, 135.0, 25.0        # 上节的头离大腿中线多远（米）；最多抬到几度；最多比大腿多抬几度
SHIN, HEM, KNEE = 0.07, 0.29, 0.05           # 下节的边离小腿中线多远；下节多长；膝盖多厚（米）
SLACK, RAMP = 4.0, 8.0                       # 差几度以内算跟住了，不管；再差几度就管足
FALL, RISE = 18.0, 30.0                      # 腿落得快、抬得急的时候，上节一格最多转几度
ASIDE = 0.65, 0.9                            # 大腿往旁边劈开多少就不归前片管了：侧面看还剩大腿的几成长，六成五以下不管，九成以上全管


# ---------------- 转来转去 ----------------

def mat(q):
    x, y, z, w = np.moveaxis(q / np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1), np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1), np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1)], -2)


def mul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)


def inv(q): return q * np.array([-1.0, -1, -1, 1])
def lean(deg): h = np.radians(deg) / 2; return np.stack([-np.sin(h), 0 * h, 0 * h, np.cos(h)], -1)          # 绕胯的左右那根轴，往前抬 deg 度


# 下面都在胯自己的侧面里算：一个点 = (往前, 往上)，一个方向 = 几度：0 顺着胯往下，90 平着往前，180 朝头
def side(v): return np.stack([v[..., 2], v[..., 1]], -1)
def angle(p): a = np.degrees(np.arctan2(p[..., 0], -p[..., 1])); return np.where(a < -100, a + 360, a)
def along(a): a = np.radians(a); return np.stack([np.sin(a), -np.cos(a)], -1)
def front(a): a = np.radians(a); return np.stack([np.cos(a), np.sin(a)], -1)                                # 这个方向的腿，朝前（抬起来就是朝上）的那一面
def asin(x): return np.degrees(np.arcsin(np.clip(x, -1, 1)))
def soft(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def dot(a, b): return (a * b).sum(-1)


def spread(f, g, fall, rise):
    """f 原来几度，g 要抬到几度。抬得太急就早一点起来，落得太急就晚一点落，一格最多转这么多。头尾两格不动：那儿要接住别的段。"""
    n = len(g); top = np.where(g - f > 0, g, -999.0); up = g.copy()
    for k in range(1, min(n, 12)): up[k:] = np.maximum(up[k:], top[:-k] - fall * k); up[:-k] = np.maximum(up[:-k], top[k:] - rise * k)
    up[0], up[-1] = g[0], g[-1]; return up


def blur(c, keep=3):
    n = len(c); k = np.array([1, 3, 4, 3, 1]) / 12.0; t = np.arange(n); return c + (np.convolve(np.pad(c, 2, mode="edge"), k, mode="valid") - c) * np.clip(np.minimum(t, n - 1 - t) / keep, 0, 1)


# ---------------- 搭 ----------------

def drape(L, names, parents):
    """L：[格, 骨头, 7]，相对父骨头的位置和四元数，一段接着放的格。给回改过的，和一张账：大腿、上节前后、下节前后各几度。"""
    i = names.index; hip = L[:, i("hips"), 3:]; p = parents[i("hips")]
    while p >= 0: hip = mul(L[:, p, 3:], hip); p = parents[p]
    q1 = L[:, i("skirt_F1"), 3:]; q2 = mul(q1, L[:, i("skirt_F2"), 3:]); f1, f2 = angle(side(mat(q1)[:, :, 1])), angle(side(mat(q2)[:, :, 1])); A = side(L[:, i("skirt_F1"), :3]); long = np.linalg.norm(L[0, i("skirt_F2"), :3])
    legs, floor = [], f1.copy()
    for s in "RL":
        T = mat(L[:, i("thigh_" + s), 3:]); S = T @ mat(L[:, i("shin_" + s), 3:]); k = np.einsum("nij,nj->ni", T, L[:, i("shin_" + s), :3]); f = np.einsum("nij,nj->ni", S, L[:, i("foot_" + s), :3]); H = side(L[:, i("thigh_" + s), :3])
        th, sh = angle(side(k)), angle(side(f)); mine = soft((np.linalg.norm(side(k), axis=-1) / np.linalg.norm(k, axis=-1) - ASIDE[0]) / (ASIDE[1] - ASIDE[0])) * soft((th - 45) / 15)          # 往旁边劈开的腿归左右两片管
        floor = np.maximum(floor, np.minimum(th + np.minimum(asin((THICK - dot(A - H, front(th))) / long), LEAD), CAP) - 90 * (1 - mine)); legs.append((H + side(k), th, sh))
    c1 = np.maximum((floor - f1) * soft((floor - f1 - SLACK) / RAMP) - 1.0, 0)
    if c1.max() <= 0: return L, None
    g1 = spread(f1, f1 + c1, FALL, RISE); c1 = g1 - f1; tip = A + long * along(g1); w = mat(hip); down = angle(side(-w[:, 1, :])); down = g1 + (down - g1 + 180) % 360 - 180          # 胯坐标里，地在哪个方向
    hang = np.clip(f2, down - 30, down + 60); want = np.full(len(L), -999.0)                                                                                              # 没东西托着的时候：照原来那份布的晃法往下垂
    for K, th, sh in legs:
        on = th > 45; rest = np.clip((dot(K - tip, along(th)) + KNEE) / HEM, 0, 1)                                                                                         # 下节有几成还搭在大腿上，就往大腿那边抬几成
        b = sh + asin((SHIN - dot(tip - K, front(sh))) / HEM); hit = dot(tip + HEM * along(b) - K, along(sh)) > 0                                                          # 小腿踢直了，下节得躺在小腿上
        want = np.where(on, np.maximum(want, np.maximum(hang + rest * np.maximum(th - hang, 0), np.where(hit, b, -999.0))), want)
    c2 = blur(np.where(want > -900, np.clip(want, g1 - 130, g1 + 5) - f2, 0) * soft(c1 / 15)); out = L.copy(); a, b = c1 > 0.02, (c1 > 0.02) | (np.abs(c2) > 0.02)
    n1 = np.where(a[:, None], mul(lean(c1), q1), q1); out[a, i("skirt_F1"), 3:] = n1[a]; out[b, i("skirt_F2"), 3:] = mul(inv(n1 / np.linalg.norm(n1, axis=-1, keepdims=True)), mul(lean(c2), q2))[b]
    return out, (np.maximum(legs[0][1], legs[1][1]), f1, g1, f2, f2 + c2)


# ---------------- 读写 ----------------

def load(d, part=None):
    """→ moves.json、所有的格、一段一段 [(编号, 名字, 从哪一格, 几格)]。走跑跳那张表是好多小段接着放的，一小段算一段。"""
    J = json.load(open(os.path.join(d, "moves.json"), encoding="utf-8")); seg = []
    if part:
        at = 0
        for c in json.load(open(part, encoding="utf-8"))["clips"]: seg.append((c["id"], c["id"], at, c["n"])); at += c["n"]
    else:
        t = os.path.join(d, "loco.json"); rows = json.load(open(t, encoding="utf-8"))["clips"] if os.path.exists(t) else None
        for k, c in J["clips"].items(): seg += [(k, r[0], c["start"] + r[1], r[2]) for r in rows] if rows and k in ("loco", "loco_back") else [(k, c.get("title", ""), c["start"], c["n"])]
    return J, np.frombuffer(gzip.open(part[:-5] + ".bin.gz" if part else os.path.join(d, "poses.bin.gz")).read(), "<f4").reshape(-1, J["floats"]).copy(), seg


def main(a):
    part = a[a.index("--段") + 1] if "--段" in a else None; J, P, seg = load(a[1], part); n = len(J["bones"]) * 7; done, low = 0, []
    for k, t, s, m in seg:
        L = P[s:s + m, :n].reshape(m, -1, 7).astype(float); new, r = drape(L, J["bones"], J["parents"])
        if r is None: continue
        hit = np.abs(new - L).max((1, 2)) > 1e-7; P[s:s + m, :n] = np.where(hit[:, None], new.reshape(m, -1), P[s:s + m, :n]); done += int(hit.sum()); th, f1, g1, f2, g2 = r; w = int((g1 - f1).argmax()); turn = lambda f: np.abs(np.diff(f)).max() if len(f) > 1 else 0.0
        low.append((g1[w] - f1[w], k.startswith("loco"), "%-12s %-8s 改 %3d 格；第 %3d 格大腿 %3.0f 度，上节 %3.0f → %3.0f，下节 %3.0f → %3.0f；一格最多转：上节 %3.0f → %3.0f，下节 %3.0f → %3.0f" % (k, str(t)[:8], hit.sum(), w, th[w], f1[w], g1[w], f2[w], g2[w], turn(f1), turn(g1), turn(f2), turn(g2))))
    for x in [x for x in low if not x[1]] + sorted((x for x in low if x[1]), reverse=True)[:6]: print(x[2])
    print("一共 %d 格，改了 %d 格；走跑跳里改了 %d 小段，只列改得最多的六段" % (len(P), done, sum(x[1] for x in low)))
    if a[0] == "改":
        os.makedirs(a[2], exist_ok=True); raw = gzip.compress(P.astype("<f4").tobytes(), 9, mtime=0); open(os.path.join(a[2], os.path.basename(part)[:-5] + ".bin.gz" if part else "poses.bin.gz"), "wb").write(raw)
        for x in ("moves.json", "loco.json"):
            if not part and os.path.exists(os.path.join(a[1], x)) and os.path.abspath(a[1]) != os.path.abspath(a[2]): shutil.copyfile(os.path.join(a[1], x), os.path.join(a[2], x))


if __name__ == "__main__":
    main(sys.argv[1:]) if len(sys.argv) > 2 and sys.argv[1] in ("看", "改") else print(__doc__)
