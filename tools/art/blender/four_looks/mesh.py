"""轻量场地的 glb → 每个面记着自己是哪一类料子，好让着色器按料子上色。
用法：blender-py mesh.py 场地.glb 几何通道目录 输出目录      出 stage.bin、stage.json，Godot 那边 build.gd 读它拼成场景。"""
import json, struct, sys
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Q
from common import *

GLB, GEO, OUT = sys.argv[1:4]
b = open(GLB, "rb").read()
n = struct.unpack("<I", b[12:16])[0]
j, B = json.loads(b[20:20 + n]), b[28 + n:]
CT = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def acc(i):
    a = j["accessors"][i]
    v = j["bufferViews"][a["bufferView"]]
    k, t = NC[a["type"]], np.dtype(CT[a["componentType"]])
    o, st = v.get("byteOffset", 0) + a.get("byteOffset", 0), v.get("byteStride", 0)
    if st and st != k * t.itemsize:
        q = np.lib.stride_tricks.as_strided(np.frombuffer(B, "u1", offset=o), (a["count"], k * t.itemsize), (st, 1)).copy()
        x = q.view(t).reshape(-1, k)
    else:
        x = np.frombuffer(B, t, a["count"] * k, o).reshape(-1, k)
    return x.astype("f4") / np.iinfo(t).max if a.get("normalized") else x


MI, _ = names(GEO)
lut = np.zeros(256, int)
for m, k in KIND.items():
    lut[MI[m]] = k
P, K = [], []
for x in (0, -3, 3):
    p, _, m, _, _ = geo(GEO, x)
    s = (m > 0) & ~np.isin(m, [MI[a] for a in LINE])
    s[1::2] = False
    P.append(p[s]); K.append(lut[m[s]])
tree, K = cKDTree(to_gd(np.concatenate(P))), np.concatenate(K)
blob, nodes, parent = bytearray(), [], {}
for i, nd in enumerate(j["nodes"]):
    for c in nd.get("children", []):
        parent[c] = i
cnt = np.zeros(5, int)


def put(a, t):
    a = np.ascontiguousarray(a, dtype=t).tobytes()
    blob.extend(a)
    return [len(blob) - len(a), len(a)]


def world(i):
    m = np.eye(4)
    nd = j["nodes"][i]
    m[:3, :3] = Q.from_quat(nd.get("rotation", [0, 0, 0, 1])).as_matrix() * np.array(nd.get("scale", [1, 1, 1]))
    m[:3, 3] = nd.get("translation", [0, 0, 0])
    return world(parent[i]) @ m if i in parent else m


for i, nd in enumerate(j["nodes"]):
    if "mesh" not in nd:
        continue
    M, sf = world(i), []
    for p in j["meshes"][nd["mesh"]]["primitives"]:
        a, name = p["attributes"], j["materials"][p["material"]]["name"]
        V, N, U, T = acc(a["POSITION"]), acc(a["NORMAL"]), acc(a["TEXCOORD_0"]), acc(p["indices"]).reshape(-1, 3).astype(np.int64)
        if name.startswith("图"):
            _, q = tree.query((V[T].mean(1) @ M[:3, :3].T + M[:3, 3]), workers=-1)
            k = K[q]
            cnt += np.bincount(k, minlength=5)
            u, inv = np.unique(T.ravel() * 8 + np.repeat(k, 3), return_inverse=True)
            V, N, U, T = V[u // 8], N[u // 8], U[u // 8], inv.reshape(-1, 3)
            C = np.zeros((len(V), 4), "f4")
            C[:, 0], C[:, 3] = (u % 8) / 8.0, 1
        else:
            C = acc(a["COLOR_0"])
            C = np.c_[C, np.ones(len(C))] if C.shape[1] == 3 else C
        sf.append(dict(mat=name, pos=put(V, "<f4"), nor=put(N, "<f4"), uv=put(U, "<f4"), col=put(C, "<f4"), idx=put(T[:, [0, 2, 1]], "<i4")))
    nodes.append(dict(name=nd["name"], t=M[:3, 3].tolist(), b=M[:3, :3].T.ravel().tolist(), surfaces=sf))
open(f"{OUT}/stage.bin", "wb").write(blob)
json.dump(nodes, open(f"{OUT}/stage.json", "w"), ensure_ascii=False)
print("每类几个面", cnt, len(blob) >> 20, "MB")
