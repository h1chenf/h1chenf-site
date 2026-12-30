"""刀背在背上哪儿：换算、换位置、量它离头多远。

    python 背刀.py 数                              这个位置在游戏里怎么写（moves.json 里 carry 那七个数）
    python 背刀.py 换 进.bin 出.bin                 把一条现成动作里背着的刀换到这个位置，别的骨头一格不动
    python 背刀.py 量 模型.glb 动作.bin [动作.bin …]  刀背着的每一格，从侧面看刀柄连刀环离头、头发、脖子的影子最近多少（负 = 叠上了，看着像辫子）、
                                                 刀斜几度、刀环多高、刀尖多高、刀尖伸到胯后头多远

位置写在 刀背在哪.json（想试别的位置：STOW=别的.json），主角站直的样子，米，x 前 y 左 z 上：护手底下那一点、刀尖方向、刃朝哪。位置跟 chest 走，朝向照 spine 走（全跟 chest，跑起来刀尖前后甩，像拖条尾巴）。
人转到侧着的时候（掉头），刀顺着脊梁竖起来，免得一格从左边跳到右边；游戏里真正怎么转以 taper/hero/figure.gd 为准，这里只是照着算个大概。"""
import importlib, json, os, struct, sys
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOL = next(p for p in (os.path.join(HERE, "..", q) for q in ("reskin", "换模型")) if os.path.exists(os.path.join(p, "换模型.py"))); sys.path.insert(0, TOOL); K = importlib.import_module("换模型")
STOW = json.load(open(next(p for p in (os.environ.get("STOW"), os.path.join(HERE, "刀背在哪.json"), os.path.join(HERE, "..", "..", "hero-blade-moves", "重排总包_12-25", "导进引擎", "刀背在哪.json")) if p and os.path.exists(p)), encoding="utf-8")); BACK = tuple(tuple(STOW[k]) for k in ("mouth", "d", "e"))          # 三个岗位只认这一份（仓库里这份照总包 导进引擎/刀背在哪.json 抄的）。从右肩胛斜到左胯后头，柄不过肩（用户 12-30：再高，跑起来刀和头连成一条，像长辫子）
GRIP, BLADE = 0.088, 0.98                                                                  # 刀骨头（手心）到护手、护手到刀尖
C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]]); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v); up_ = lambda t: t * t * (3 - 2 * t)


def bone(d, e):
    """刀骨头三根轴：x 刃的反面，y 刀尖，z 侧面。引擎坐标。"""
    d = unit(d); e = unit(np.asarray(e, float) - d * (np.asarray(e, float) @ d)); return C @ np.stack([-e, d, np.cross(d, e)], 1)


def carry(sk, place=BACK):
    M, d, e = place; c = sk.i["chest"]; q = sk.r[c].T; o = C @ (np.asarray(M, float) - unit(d) * GRIP); return [round(float(v), 5) for v in q @ (o - sk.p[c])] + [round(float(v), 6) for v in K.quat((q @ bone(d, e))[None])[0]]


def back(sk, P, Q, place=BACK, left=0.40, lo=0.30, hi=0.60, drop=0.09, lift=0.05):
    """每一格：背着的刀的护手在哪、三根轴。left 竖起来时往纵深里仰多少，drop 竖起来时低多少，lift 刀尖快扎地时顺着自己最多提多少。"""
    M, d, e = np.asarray(place[0], float), unit(place[1]), place[2]; c, s = sk.i["chest"], sk.i["spine"]; Ds = Q[:, s] @ sk.r[s].T
    w = up_(np.clip((np.abs(Ds[:, 0, 2]) - lo) / (hi - lo), 0, 1)); B = Ds @ K.slerp(np.broadcast_to(bone(d, e), Ds.shape), np.broadcast_to(bone([d[0] - left, 0, d[2]], [0, 1.0, 0]), Ds.shape), w)
    m = M * (1 - w)[:, None] + np.array([M[0], 0, M[2] - drop]) * w[:, None]; g = P[:, c] + K.mv(Ds, m @ C.T - sk.p[c]); t = B[:, :, 1]; g = g - t * np.clip(-(g + t * BLADE)[:, 1] / np.maximum(-t[:, 1], 0.2), 0, lift)[:, None]; return g, B


def read(sk, path):
    n = len(sk.names); D = np.fromfile(path, np.float32).reshape(-1, n * 7 + 2); J = json.load(open(path[:-4] + ".json", encoding="utf-8")); L = D[:, :n * 7].reshape(-1, n, 7).astype(float); held = np.zeros(len(D), int)
    for a, v in J.get("held", [[0, 1]]): held[int(a):] = v
    return D.astype(float), J, L, held == 0, *sk.fk(L[..., :3], K.mat(L[..., 3:]))


def swap(sk, a, b):
    D, J, L, on, P, Q = read(sk, a); g, B = back(sk, P, Q); h, s = sk.i["hand_R"], sk.i["sword"]; q = np.swapaxes(Q[:, h], 1, 2); p = K.mv(q, g - B[:, :, 1] * GRIP - P[:, h]); L[on, s, :3] = p[on]; L[on, s, 3:] = K.quat(q @ B)[on]
    D[:, :len(sk.names) * 7] = L.reshape(len(D), -1); D.astype(np.float32).tofile(b); c = carry(sk); J.update(stow=dict(bone="chest", at=c[:3], quat=c[3:]))
    if J.get("sheath"): M, d, e = BACK; k = sk.i["chest"]; at = lambda v: [round(float(t), 5) for t in sk.r[k].T @ v]; d = unit(d); J["sheath"].update(at=at(C @ np.array(M) - sk.p[k]), dir=at(C @ d), edge=at(C @ unit(np.array(e) - d * (np.array(e) @ d))))      # 背上扣着刀的那一小截
    json.dump(J, open(b[:-4] + ".json", "w", encoding="utf-8"), ensure_ascii=False); print(b, "%d 格里换了 %d 格" % (len(D), on.sum()))


def mesh(path, sk):
    """模型上头、脖子、刀的点：原来站着时在哪，跟哪几根骨头走几成。"""
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n].decode("utf-8")); B = b[28 + n:]; V, W, I = [], [], []
    def acc(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; T = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}[a["componentType"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); z = np.dtype(T).itemsize * k; st = v.get("byteStride") or z
        q = np.stack([np.frombuffer(B, T, k, o + st * r) for r in range(a["count"])]) if st != z else np.frombuffer(B, T, a["count"] * k, o).reshape(a["count"], k); return q / np.iinfo(T).max if a.get("normalized") else q
    for q in g["nodes"]:
        if "mesh" in q and "skin" in q:
            for p in g["meshes"][q["mesh"]]["primitives"]: t = p["attributes"]; V.append(acc(t["POSITION"]).astype(float)); W.append(acc(t["WEIGHTS_0"]).astype(float)); I.append(acc(t["JOINTS_0"]).astype(int))
    V, W, I = np.concatenate(V), np.concatenate(W), np.concatenate(I); return V, W / np.maximum(W.sum(1, keepdims=True), 1e-9), I, np.array(sk.names)[I[np.arange(len(V)), W.argmax(1)]]


def hull(p):
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(p):
        o = []
        for q in p:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (q[1] - o[-1][1]) - (o[-1][1] - o[-2][1]) * (q[0] - o[-1][0]) <= 0: o.pop()
            o.append(q)
        return o
    return np.array(half(p)[:-1] + half(p[::-1])[:-1])


def far(p, h):
    """平面上的点离一块凸的影子多远，在里头是负的。"""
    a, ab = h, np.roll(h, -1, 0) - h; n = np.stack([ab[:, 1], -ab[:, 0]], 1); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; r = p[:, None] - a[None]; ins = (r * n[None]).sum(2).max(1); t = np.clip((r * ab[None]).sum(2) / np.maximum((ab * ab).sum(1), 1e-12), 0, 1); return np.where(ins <= 0, ins, np.linalg.norm(r - ab[None] * t[..., None], axis=2).min(1))


def look(glb, paths):
    sk = K.Skel.load(glb); V, W, I, lab = mesh(glb, sk); s = sk.i["sword"]; sv = (V[lab == "sword"] - sk.p[s]) @ sk.r[s]; hilt = sv[sv[:, 1] < GRIP - 0.005]
    for path in paths:
        src = K.Skel.load(os.path.join(TOOL, "骨架_母本.json")) if sk.names != json.load(open(path[:-4] + ".json", encoding="utf-8")).get("bones", sk.names) else sk; D, J, L, on, P, Q = read(src, path); gap, ln, ring, tip, out = [], [], [], [], []
        for f in np.flatnonzero(on):
            h = P[f, s] + hilt @ Q[f, s].T; g = 9.0; M = np.stack([Q[f, k] @ sk.r[k].T for k in range(len(sk.names))])
            for b in ("head", "neck"): m = lab == b; v = sum(W[m][:, k:k + 1] * (P[f][I[m][:, k]] + np.einsum("nij,nj->ni", M[I[m][:, k]], V[m] - sk.p[I[m][:, k]])) for k in range(4)); g = min(g, far(h[:, :2], hull(v[:, :2])).min())
            t = Q[f, s][:, 1]; e = P[f, s] + t * (GRIP + BLADE); fw = 1.0 if M[sk.i["hips"]][0, 0] >= 0 else -1.0; gap.append(g); ln.append(np.degrees(np.arctan2(-t[0] * fw, -t[1]))); ring.append(h[:, 1].max()); tip.append(e[1]); out.append((P[f, sk.i["hips"], 0] - e[0]) * fw)
        if not gap: print(os.path.basename(path), "刀一直在手里"); continue
        q = np.array(gap) * 100; j = int(q.argmin()); print("%s：背着 %d 格，柄离头颈最近 %.1f 厘米（第 %d 格），叠上的 %d 格，不到 5 厘米的 %d 格；刀斜 %.0f 到 %.0f 度；刀环最高 %.2f 米；刀尖最低 %.0f 厘米，伸到胯后头最多 %.0f 厘米" % (os.path.basename(path), len(q), q[j], np.flatnonzero(on)[j], (q <= 0).sum(), (q < 5).sum(), min(ln), max(ln), max(ring), min(tip) * 100, max(out) * 100))


if __name__ == "__main__":
    a = sys.argv[1:]; sk = K.Skel.load(os.path.join(TOOL, "骨架_母本.json"))
    if a[:1] == ["换"]: swap(sk, a[1], a[2])
    elif a[:1] == ["量"]: look(a[1], a[2:])
    else: print(json.dumps(carry(sk)))
