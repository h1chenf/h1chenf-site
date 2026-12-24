"""去噪点。只抹光，不抹底色，所以布纹、木纹、滚边都还清楚。

每像素才几次采样，烘出来像撒了盐。现成的去噪网络在有些褶子上会把盐粒当成花纹留下来，所以先自己抹一遍：
1. 同一块上的邻居，按朝向、远近、亮度差加权（spread.c）。
2. 块边和小块：贴图上旁边没有邻居，改成到模型表面上找最近的三十来个。
   比一格还窄的条（stray）也这么办：它在贴图上最近的是别的件，照贴图往外抹会借错颜色，画面上就是零星的亮点、黑点。
剩下的一点花斑再交给网络（tex.py）。
"""
import ctypes
import os
import subprocess

import numpy as np
from scipy.ndimage import distance_transform_edt, uniform_filter
from scipy.spatial import cKDTree

import lite

NEAR = 32                                       # 块边找几个邻居
TOUCH = [(x, y) for d in (.3, .5, .7) for x in (-d, 0, d) for y in (-d, 0, d) if x or y]     # 格子正中没踩在面上，往旁边挪这么多再试（格）
STEP = 400000
LUM = np.float32([.2126, .7152, .0722])


class Sheet:
    """一张图：每个贴图像素落在模型的哪里、属于哪一块、离块边多远。baked：哪些格子烘到了颜色。"""

    def __init__(self, blocks, texels, size, baked):
        V, T, U, B, o = [], [], [], [], 0
        for j, ((_, v, t, uv), k) in enumerate(zip(blocks, texels)):
            V.append(v * k)                                                 # 乘上密度，一格正好是 1
            T.append(t + o)
            U.append(uv)
            B.append(np.full(len(t), j))
            o += len(v)
        V, T, U, B = np.concatenate(V).astype(np.float32), np.concatenate(T).astype(np.int32), np.concatenate(U), np.concatenate(B).astype(np.int32)
        self.size = size
        face, at, self.on = self.landing(U, T, baked)
        known = face >= 0
        island = lite.pieces(V, T)[1][T[:, 0]]
        self.island = np.where(known, island[face], -1).astype(np.int32)
        self.block = np.where(known, B[face], 0)
        f, (u, v) = face[known], at[known].T[:, :, None]
        self.place = np.zeros(known.shape + (3,), np.float32)
        self.place[known] = V[T[f, 0]] * (1 - u - v) + V[T[f, 1]] * u + V[T[f, 2]] * v
        del face, at, f, u, v
        near = distance_transform_edt(~self.on, return_distances=False, return_indices=True)
        self.stray = known & ~self.on & (self.island[near[0], near[1]] != self.island)       # 整条都没有一格正中踩在面上
        self.island[known & ~self.on] = -1
        edge = np.zeros(self.on.shape, bool)
        for a, b in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[1:], np.s_[:-1])):
            cut = self.island[a] != self.island[b]
            edge[a] |= cut
            edge[b] |= cut
        self.inside = distance_transform_edt(~edge).astype(np.float32)      # 离块边几格
        self.radius = np.zeros(island.max() + 1, np.float32)
        np.maximum.at(self.radius, self.island[self.on], self.inside[self.on])

    def landing(self, U, T, baked):
        """每个贴图像素落在哪个三角面上（-1 = 空）、在面里的位置、是不是正中踩着。把贴图坐标当成平面模型，从上往下打射线。"""
        size = self.size
        scene = lite.rays([(np.c_[U * size, np.zeros(len(U))], T)])

        def down(x, y):
            o = np.stack([x, y, np.ones(len(x))], 1).astype(np.float32)
            r = scene.run(o, np.repeat(np.float32([[0, 0, -1]]), len(o), 0), output=1)
            return r['primID'], np.stack([r['u'], r['v']], -1)

        face, at = np.empty((size, size), np.int32), np.empty((size, size, 2), np.float32)
        x = np.arange(size) + .5
        for y in range(0, size, 16):
            rows = np.arange(y, min(size, y + 16)) + .5
            p, uv = down(np.tile(x, len(rows)), np.repeat(rows, size))
            face[y:y + 16], at[y:y + 16] = p.reshape(-1, size), uv.reshape(-1, size, 2)
        on = face >= 0
        for dx, dy in TOUCH:                                                # 烘到了颜色、但只沾着边的
            y, x = np.nonzero(baked & (face < 0))
            p, uv = down(x + .5 + dx, y + .5 + dy)
            hit = p >= 0
            face[y[hit], x[hit]], at[y[hit], x[hit]] = p[hit], uv[hit]
        return face, at, on


def spread(a, light, normal, place, island, turns=5, sharp=20., reach=1.3, keep=6.):
    so, src = a.path('spread.so'), f'{lite.HERE}/spread.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'], check=True)
    f, i = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float32, np.int32))
    go = ctypes.CDLL(so).spread
    go.argtypes, go.restype = [f, f, f, i, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float, ctypes.c_float, ctypes.c_float, f], None
    out = np.empty_like(light)
    go(light, normal, place, island, *light.shape[:2], turns, sharp, reach, keep, out)
    return out


def calm(light, full):
    """冒尖的亮点（周围 7x7 的平均加三倍半起伏还多）压下来。"""
    l, m = light @ LUM, full.astype(np.float32)
    n = uniform_filter(m, 7) + 1e-6
    mid = uniform_filter(l * m, 7) / n
    top = mid + 3.5 * np.sqrt(np.maximum(uniform_filter(l * l * m, 7) / n - mid * mid, 0))
    return light * np.where(l > top, top / np.maximum(l, 1e-6), 1)[..., None].astype(np.float32)


def query(tree, F, k):
    """一批一批找邻居：(在第几个, 多远, 是谁)。"""
    for s in range(0, len(F), STEP):
        yield (np.s_[s:s + STEP], *tree.query(F[s:s + STEP], k=k, workers=-1, eps=.4))


def tidy(a, sheet, light, normal, full, paint):
    """light：烘出来的光，已经除掉底色。paint：底色。返回抹匀的光；paint 里打到缝里头变黑的边就地改好。"""
    normal = normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    light = np.ascontiguousarray(calm(light, full), np.float32)
    island = np.where(full, sheet.island, -1).astype(np.int32)
    light = spread(a, light, np.ascontiguousarray(normal, np.float32), sheet.place, island)
    y, x = np.nonzero(full)
    inside = sheet.inside[y, x]

    def key(y, x):
        F = np.concatenate([sheet.place[y, x], normal[y, x] * 5], 1).astype(np.float64)
        F[:, 0] += sheet.block[y, x] * 1e5                                  # 不同的块离得远远的，不互相串
        return F

    F = key(y, x)
    tree = cKDTree(F, leafsize=24, balanced_tree=False, compact_nodes=False)

    small = (inside < 4) | (sheet.radius[island[y, x]] < 12)
    todo, I, weight = np.flatnonzero(small), light[y, x], np.where(small, 1., 8.)
    sy, sx = np.nonzero(sheet.stray)
    stray = key(sy, sx)
    for ty, tx, G in ((y[todo], x[todo], F[todo]), (sy, sx, stray)):
        r = np.empty((len(G), 3), np.float32)
        for part, d, n in query(tree, G, NEAR):
            w = (np.exp(-(d / 4.) ** 2 / 2) + 1e-6) * weight[n]
            r[part] = np.einsum('nkc,nk->nc', I[n], w) / w.sum(1)[:, None]
        light[ty, tx] = r

    rim, P = np.flatnonzero(inside < 2.5), paint[y, x]                      # 最外一圈有时会打到缝里头，底色突然变黑：换成周围的中位数
    tone = P @ LUM
    for ty, tx, G in ((y[rim], x[rim], F[rim]), (sy, sx, stray)):
        for part, d, n in query(tree, G, 16):
            t, qy, qx = tone[n], ty[part], tx[part]
            mid = np.median(t, 1)
            bad = np.flatnonzero(paint[qy, qx] @ LUM < .55 * mid)
            paint[qy[bad], qx[bad]] = P[n[bad, np.argmin(np.abs(t[bad] - mid[bad, None]), 1)]]
    return light
