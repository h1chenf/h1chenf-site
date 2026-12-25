"""主角：模型、权重、每一格的骨架，打成 Godot 读的数据。骨架动画当场算，不烘图。
用法：blender-py hero.py 重排总包目录 输出目录
输出 hero.json（骨头、每段动作在表里的位置、打到哪几格）、hero_mesh.bin、hero_pose.bin（都是 float32/int32 小端）。

一格一行：每根骨头 [相对父骨的转动 xyzw]，胯的位置（相对根，米），刀 [握点 相对右手骨 xyz, 转动 xyzw 相对右手骨]。
坐标换成 Godot 的：x 朝前，y 朝上，z 朝镜头（原来 y 往画面里头、z 往上）。"""
import json, os, pickle, sys
import numpy as np
from scipy.spatial.transform import Rotation as Q

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "anim"))
from toes import ToeRig                                                             # noqa: E402

PACK, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
r = ToeRig()
C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)                             # 换坐标
n = len(r.names)
par = np.array(r.par)
MOVES = {"duanshui": "断水", "nilin": "逆鳞", "huifeng": "回风", "chansi": "缠丝", "lueying": "掠影"}
rows, clips = [], {}


def add(name, head, Rw, so, sR, root, fist, **k):
    """head [格,骨,3] 世界；root [格,2] 根走到哪（x、离地）。"""
    f = len(head)
    H, R = head @ C.T, C @ Rw @ C.T
    out = np.zeros((f, n * 4 + 3 + 7 + 2), np.float32)
    for b in range(n):
        L = R[:, b] if par[b] < 0 or b == HIP else np.swapaxes(R[:, par[b]], 1, 2) @ R[:, b]
        out[:, b * 4:b * 4 + 4] = Q.from_matrix(L).as_quat()
    hip = H[:, HIP].copy()
    hip[:, 0] -= root[:, 0]
    hip[:, 1] -= root[:, 1]
    out[:, n * 4:n * 4 + 3] = hip
    h, hr = H[:, r.i["hand_R"]], R[:, r.i["hand_R"]]
    out[:, n * 4 + 3:n * 4 + 6] = np.einsum("fji,fj->fi", hr, so @ C.T - h)
    out[:, n * 4 + 6:n * 4 + 10] = Q.from_matrix(np.swapaxes(hr, 1, 2) @ (C @ sR @ C.T)).as_quat()
    out[:, n * 4 + 10:] = fist
    for a in range(1, f):                                                            # 四元数前后同号，取两格中间才不绕远
        for b in list(range(0, n * 4, 4)) + [n * 4 + 6]:
            if (out[a, b:b + 4] * out[a - 1, b:b + 4]).sum() < 0:
                out[a, b:b + 4] *= -1
    clips[name] = dict(at=sum(len(x) for x in rows), n=f, root=np.round(root[:, 0], 4).tolist(), lift=np.round(root[:, 1], 4).tolist(), **k)
    rows.append(out)


HIP = r.i["hips"]
for key, zh in MOVES.items():
    z = np.load(f"{PACK}/数据/{key}.npz")
    names = [str(a) for a in z["names"]]
    ix = [names.index(a) if a in names else None for a in r.names]
    head, Rw = z["head"].astype(float), z["Rw"].astype(float)
    if None in ix:                                                                   # 没有脚趾那一节的：脚趾跟脚
        Hh, RR = np.zeros((len(head), n, 3)), np.zeros((len(head), n, 3, 3))
        for b, a in enumerate(ix):
            if a is None:
                p = par[b]
                RR[:, b] = RR[:, p]
                Hh[:, b] = Hh[:, p] + np.einsum("fij,j->fi", RR[:, p], r.rh[b] - r.rh[p])
            else:
                Hh[:, b], RR[:, b] = head[:, a], Rw[:, a]
        head, Rw = Hh, RR
    # 根：胯的 x 抹匀。胯本来就跟着招往前走，根跟着它，换招时才接得上
    x = head[:, HIP, 0]
    root = np.stack([x - x[0], 0 * x], 1)
    add(key, head, Rw, z["sword_o"].astype(float), z["sword_R"].astype(float), root, z["fist"], hits=[float(t) for t in z["hits"]], press=int(z["press"]), zh=zh)


def loco(f, a=0, b=None):
    d = pickle.load(open(f"{PACK}/游戏里的跑跳闪/{f}.pkl", "rb"))["frames"][a:b]
    g = lambda k: np.array([np.asarray(q[k], float) for q in d])
    head, Rw = g("head"), g("Rw")
    if head.shape[1] < n:                                                            # 跑跳闪那几段没有脚趾
        m = head.shape[1]
        Hh, RR = np.zeros((len(d), n, 3)), np.zeros((len(d), n, 3, 3))
        Hh[:, :m], RR[:, :m] = head, Rw
        for b_ in range(m, n):
            q = par[b_]
            RR[:, b_] = Rw[:, q]
            Hh[:, b_] = head[:, q] + np.einsum("fij,j->fi", Rw[:, q], r.rh[b_] - r.rh[q])
        head, Rw = Hh, RR
    return head, Rw, g("sword_o"), g("sword_R"), g("root"), g("fist")


add("run", *loco("loco_run", 0, 36), hits=[], loop=True, stride=2.625)
add("dodge", *loco("loco_dodge"), hits=[])
hop = loco("loco_hop")
k = int(np.argmax(hop[4][:, 1] < 0))                                                 # 脚回到地面那一格
add("jump", *loco("loco_hop", 0, k), hits=[])

# 模型：手照握刀的样子卷好，权重每点留四根
V = (r.V + r.dVfist * ((r.W[:, r.i["hand_R"]] > 0.35)[:, None] * 1.0 + (r.W[:, r.i["hand_L"]] > 0.35)[:, None])) @ C.T
top = np.argsort(-r.W, 1)[:, :4]
w = np.take_along_axis(r.W, top, 1)
print("权重丢掉最多", (1 - w.sum(1)).max())
w /= w.sum(1, keepdims=True)


def normals(P, T):
    f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    o = np.zeros_like(P)
    for a in range(3):
        np.add.at(o, T[:, a], f)
    return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-12)


def split(P, T, I):
    """不同料子的面不共用点，点上才记得住自己是什么料子。"""
    N = normals(P, T)
    k = T.ravel() * 100 + np.repeat(I, 3)
    u, inv = np.unique(k, return_inverse=True)
    return u // 100, u % 100, inv.reshape(-1, 3), N[u // 100]


vi, mi, T, N = split(V, r.T, r.I)
SV = (r.SV - r.s0) @ C.T
si, sm, ST, SN = split(SV, r.ST, r.SI)
blob, table = b"", {}
for k, a, t in (("pos", V[vi], "f4"), ("nor", N, "f4"), ("mat", mi, "i4"), ("bone", top[vi], "i4"), ("weight", w[vi], "f4"), ("idx", T[:, ::-1], "i4"),
                ("s_pos", SV[si], "f4"), ("s_nor", SN, "f4"), ("s_mat", sm, "i4"), ("s_idx", ST[:, ::-1], "i4")):      # Godot 顺时针是正面
    a = np.ascontiguousarray(a, dtype="<" + t).tobytes()
    table[k] = [len(blob), len(a)]
    blob += a
open(f"{OUT}/hero_mesh.bin", "wb").write(blob)
P = np.concatenate(rows).astype("<f4")
open(f"{OUT}/hero_pose.bin", "wb").write(P.tobytes())
json.dump(dict(names=r.names, par=par.tolist(), rest=(r.rh @ C.T).round(6).tolist(), stride=P.shape[1], mats=r.mid, mesh=table, tip=r.blade_tip, clips=clips),
          open(f"{OUT}/hero.json", "w"), ensure_ascii=False)
print({k: (v["n"], v["hits"], v["root"][-1]) for k, v in clips.items()}, P.shape, len(vi), len(T))
