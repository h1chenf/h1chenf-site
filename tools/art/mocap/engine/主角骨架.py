"""主角的模型和骨架换到引擎坐标，写成一个不带动画的 glb；把 npz 里每格的骨架换成 glb 骨头的局部变换。打包.py 用它。

    python 主角骨架.py hero.glb [--repo 仓库在哪]        只出模型

引擎坐标：x 往右（敌人那边）、y 往上、z 朝镜头，米；人面朝 +x。编排里是 z 往上、y 往画面里，差一个 C。
模型分三块：m_body（身子）、m_hands（两只手，带 fist_R、fist_L 两个形变：0 张开，1 握住）、m_sword（刀，跟着 sword 这根骨头）。
名字前面带 m_ 是因为 Godot 不许节点和骨头重名：重了它会自己把骨头改名，表里就对不上了。
每块按材质分开（hair、robe、blade……）。刀：sword 骨头自己的 y 轴就是刀身。
蒙皮是普通的线性蒙皮，每个点最多跟 4 根骨头，所以和编排时算出来的模型是同一个，不是近似。"""
import json
import os
import struct
import sys

import numpy as np

C = np.array([[1.0, 0, 0], [0, 0, 1], [0, -1, 0]])


def quat(R):
    """一串旋转矩阵 → 四元数 (x, y, z, w)，前后两格不翻正负号。"""
    R = np.asarray(R, float).reshape(-1, 3, 3)
    K = np.empty((len(R), 4, 4))
    xx, yy, zz = R[:, 0, 0], R[:, 1, 1], R[:, 2, 2]
    K[:, 0, 0], K[:, 1, 1], K[:, 2, 2], K[:, 3, 3] = xx - yy - zz, yy - xx - zz, zz - xx - yy, xx + yy + zz
    K[:, 0, 1] = K[:, 1, 0] = R[:, 0, 1] + R[:, 1, 0]
    K[:, 0, 2] = K[:, 2, 0] = R[:, 0, 2] + R[:, 2, 0]
    K[:, 1, 2] = K[:, 2, 1] = R[:, 1, 2] + R[:, 2, 1]
    K[:, 0, 3] = K[:, 3, 0] = R[:, 2, 1] - R[:, 1, 2]
    K[:, 1, 3] = K[:, 3, 1] = R[:, 0, 2] - R[:, 2, 0]
    K[:, 2, 3] = K[:, 3, 2] = R[:, 1, 0] - R[:, 0, 1]
    q = np.linalg.eigh(K / 3.0)[1][:, :, 3]
    s = np.sign(np.einsum("ij,ij->i", q[1:], q[:-1]))
    q[1:] *= np.cumprod(np.where(s == 0, 1, s))[:, None]
    return q * (1.0 if q[0, 3] >= 0 else -1.0)


class Buf:
    """glb 里那一大块二进制，和指着它的几张表。"""

    def __init__(self):
        self.b, self.views, self.acc = bytearray(), [], []

    def add(self, a, kind, target=None, bounds=False):
        a = np.ascontiguousarray(a)
        while len(self.b) % 4:
            self.b.append(0)
        v = dict(buffer=0, byteOffset=len(self.b), byteLength=a.nbytes)
        if target:
            v["target"] = target
        self.b += a.tobytes()
        self.views.append(v)
        q = dict(bufferView=len(self.views) - 1, componentType={"float32": 5126, "uint16": 5123, "uint8": 5121}[a.dtype.name], count=len(a), type=kind)
        if bounds:
            f = a.reshape(len(a), -1)
            q["min"], q["max"] = [float(x) for x in f.min(0)], [float(x) for x in f.max(0)]
        self.acc.append(q)
        return len(self.acc) - 1


class Rig:
    """带脚趾那副，31 根骨头。"""

    def __init__(self, repo):
        sys.path.append(os.path.join(repo, "tools/art/blender/anim"))
        import hero_palette as PAL
        from toes import ToeRig
        r = self.r = ToeRig()
        self.names, self.par = list(r.names), [int(p) for p in r.par]
        self.rh = r.rh @ C.T                                        # 原来站姿，每根骨头的头
        self.rr = np.einsum("ij,njk->nik", C, r.rr)                 # 原来站姿，每根骨头的朝向（自己的 y 轴 = 骨头指的方向）
        k = range(len(self.names))
        self.loc_r = [self.rr[i] if self.par[i] < 0 else self.rr[self.par[i]].T @ self.rr[i] for i in k]
        self.loc_t = [self.rh[i] if self.par[i] < 0 else self.rr[self.par[i]].T @ (self.rh[i] - self.rh[self.par[i]]) for i in k]
        self.mats = {int(v): q for q, v in r.mid.items()}
        self.color = {n: PAL.RAMPS[n][1] for n in self.mats.values()}
        self.fist = [r.dVfist * (r.W[:, r.i[h]] > 0.35)[:, None] @ C.T for h in ("hand_R", "hand_L")]
        V, T = r.V @ C.T, r.T
        inh = ((np.abs(self.fist[0]) + np.abs(self.fist[1])).sum(1) > 0)[T].any(1)
        W = np.zeros((len(r.SV), len(self.names)))
        W[:, r.i["sword"]] = 1
        self.parts = {"m_body": (V, T[~inh], r.I[~inh], r.W, False), "m_hands": (V, T[inh], r.I[inh], r.W, True), "m_sword": (r.SV @ C.T, r.ST, r.SI, W, False)}      # 顶点、三角、材质号、权重、有没有形变
        _, w = np.unique(np.round(V, 5), axis=0, return_inverse=True)           # 平滑法线：位置一样的点并在一起算，接缝处不断
        w = w.ravel()
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        a = np.zeros((w.max() + 1, 3))
        for j in range(3):
            np.add.at(a, w[T[:, j]], f)
        self.normal = (a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12))[w]
        self.blade = (float(r.blade_from), float(r.blade_tip))

    def glb(self, path):
        B, k = Buf(), len(self.names)
        nodes = []
        for i in range(k):
            q = dict(name=self.names[i], translation=[float(v) for v in self.loc_t[i]], rotation=[float(v) for v in quat(self.loc_r[i])[0]])
            kids = [j for j in range(k) if self.par[j] == i]
            nodes.append(dict(q, children=kids) if kids else q)
        inv = np.zeros((k, 4, 4), np.float32)
        for i in range(k):
            inv[i, :3, :3], inv[i, :3, 3], inv[i, 3, 3] = self.rr[i].T, -self.rr[i].T @ self.rh[i], 1
        skins = [dict(name="hero", joints=list(range(k)), skeleton=0, inverseBindMatrices=B.add(inv.transpose(0, 2, 1).reshape(k, 16), "MAT4"))]
        order = sorted(self.mats)
        mats = [dict(name=self.mats[m], pbrMetallicRoughness=dict(baseColorFactor=[float(c) for c in self.color[self.mats[m]]] + [1.0], metallicFactor=0.0, roughnessFactor=0.9)) for m in order]
        meshes = []
        for nm, (V, T, I, W, morph) in self.parts.items():
            prims = []
            for m in sorted(set(int(x) for x in I)):
                F = T[I == m]
                if nm == "m_sword":                                   # 刀的每个面平着打光：点不共用
                    use, F2 = F.ravel(), np.arange(F.size).reshape(-1, 3)
                    P = V[F]
                    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                    N = np.repeat(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12), 3, 0)
                else:
                    use, F2 = np.unique(F, return_inverse=True)
                    N = self.normal[use]
                w = W[use]
                j = np.argsort(-w, 1)[:, :4]
                ww = np.take_along_axis(w, j, 1)
                j = np.where(ww > 0, j, 0)
                p = dict(attributes=dict(POSITION=B.add(V[use].astype(np.float32), "VEC3", 34962, bounds=True), NORMAL=B.add(N.astype(np.float32), "VEC3", 34962),
                                         JOINTS_0=B.add(j.astype(np.uint8), "VEC4", 34962), WEIGHTS_0=B.add((ww / ww.sum(1, keepdims=True)).astype(np.float32), "VEC4", 34962)),
                         indices=B.add(F2.astype(np.uint16).ravel(), "SCALAR", 34963), material=order.index(m))
                if morph:
                    p["targets"] = [dict(POSITION=B.add(d[use].astype(np.float32), "VEC3", 34962, bounds=True)) for d in self.fist]
                prims.append(p)
            q = dict(name=nm, primitives=prims)
            if morph:
                q["weights"], q["extras"] = [1.0, 1.0], dict(targetNames=["fist_R", "fist_L"])
            meshes.append(q)
            nodes.append(dict(name=nm, mesh=len(meshes) - 1, skin=0))
        nodes.append(dict(name="hero", children=[0] + list(range(k, len(nodes)))))
        while len(B.b) % 4:
            B.b.append(0)
        g = dict(asset=dict(version="2.0", generator="zhucheng"), scene=0, scenes=[dict(name="scene", nodes=[len(nodes) - 1])], nodes=nodes, meshes=meshes, skins=skins,
                 materials=mats, accessors=B.acc, bufferViews=B.views, buffers=[dict(byteLength=len(B.b))])
        j = json.dumps(g, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        j += b" " * (-len(j) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(B.b)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(B.b), b"BIN\0") + bytes(B.b))

    def world(self, z):
        """一份 npz → 编排坐标里每格每根骨头的头和朝向（乘在原来站姿上），31 根；没有脚趾的旧骨架，脚趾跟着脚走；刀照它自己的位置。"""
        n, r = len(z["names"]), self.r
        if [str(q) for q in z["names"]] != self.names[:n]:
            raise ValueError("骨架对不上")
        H, R = z["head"].astype(float), z["Rw"].astype(float)
        for i in range(n, len(self.names)):
            p = self.par[i]
            H = np.concatenate([H, (H[:, p] + np.einsum("tij,j->ti", R[:, p], r.rh[i] - r.rh[p]))[:, None]], 1)
            R = np.concatenate([R, R[:, p][:, None]], 1)
        s = self.names.index("sword")
        H[:, s], R[:, s] = z["sword_o"], z["sword_R"]
        return H, R

    def local(self, H, R):
        """编排坐标的骨架（已经减掉人站在哪）→ [格, 骨头, 7]：glb 里每根骨头相对父骨头的位置 xyz、四元数 xyzw。"""
        H = np.einsum("ij,tkj->tki", C, H)
        Q = np.einsum("ij,tkjl,klm->tkim", C, R, self.r.rr)
        out = np.empty((len(H), len(self.names), 7))
        for i, p in enumerate(self.par):
            if p < 0:
                T, L = H[:, i], Q[:, i]
            else:
                T, L = np.einsum("tji,tj->ti", Q[:, p], H[:, i] - H[:, p]), np.einsum("tji,tjk->tik", Q[:, p], Q[:, i])
            out[:, i, :3], out[:, i, 3:] = T, quat(L)
        return out

    def fk(self, L):
        """local 的反过来：[格, 骨头, 7] → 引擎坐标里每根骨头的位置和朝向。"""
        n = len(L)
        P, Q = np.empty((n, len(self.par), 3)), np.empty((n, len(self.par), 3, 3))
        for i, p in enumerate(self.par):
            T, q = L[:, i, :3].astype(float), L[:, i, 3:].astype(float)
            x, y, z, w = (q / np.linalg.norm(q, axis=1, keepdims=True)).T
            R = np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], 1).reshape(-1, 3, 3)
            P[:, i], Q[:, i] = (T, R) if p < 0 else (P[:, p] + np.einsum("tij,tj->ti", Q[:, p], T), Q[:, p] @ R)
        return P, Q

    def carry(self, mouth, d, e, guard):
        """背着的时候，刀那根骨头相对 chest 在哪、朝哪：站姿里扣口在哪（相对 chest 的头）、往刀尖的方向、刃那边、拳心在扣口往上多少。
        跟着 chest 走就行，换了模型只改这几个数。"""
        d = np.asarray(d, float) / np.linalg.norm(d)
        e = np.asarray(e, float) - d * (np.asarray(e, float) @ d)
        e /= np.linalg.norm(e)
        c, s = self.names.index("chest"), self.names.index("sword")
        S = np.stack([d, e, np.cross(d, e)], 1) @ self.r.sB0.T
        return self.r.rr[c].T @ (np.asarray(mouth, float) - d * guard), self.r.rr[c].T @ S @ self.r.rr[s]


if __name__ == "__main__":
    a = sys.argv[1:]
    rig = Rig(a[a.index("--repo") + 1] if "--repo" in a else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..")))
    rig.glb(a[0])
    print(a[0], os.path.getsize(a[0]) // 1024, "KB，", len(rig.names), "根骨头，刀刃从 %.3f 到 %.3f 米" % rig.blade)
