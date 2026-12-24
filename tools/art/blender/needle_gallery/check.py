"""出大图、打包前查模型：里外反的面、悬空的小件、挡在人前头的东西。约半分钟。
用法：check.py"""
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import plan as p
import scene
from tone import tris, world


def pieces(V, F):
    """一件里连在一起的块：每点属于哪一块。先把重在一处的点并起来。"""
    _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    w = w.ravel()
    G = w[F]
    n = w.max() + 1
    A = coo_matrix((np.ones(len(G) * 2), (np.r_[G[:, 0], G[:, 1]], np.r_[G[:, 1], G[:, 2]])), shape=(n, n))
    k, lab = connected_components(A, directed=False)
    return k, lab[w]


def inside_out(V, F, k, lab):
    """块的有向体积是负的就是里外反了。只看差不多封口的。"""
    f = lab[F[:, 0]]
    c = np.stack([np.bincount(lab, V[:, i], k) for i in range(3)], 1) / np.bincount(lab, minlength=k)[:, None]
    P = V[F] - c[f][:, None]
    vol = np.bincount(f, np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])) / 6, k)
    area = np.bincount(f, np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2, k)
    return vol < -.02 * area ** 1.5 / 6, vol, area


def faces_in(S, W, G, f):
    """这一块的面，朝外 25 厘米内碰到东西的比朝里的还多：多半反了。S 是只有这一件的场景。"""
    a = W[G[f]].astype(float)
    N = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
    A = np.linalg.norm(N, axis=1)
    f = np.flatnonzero(A > 1e-9)
    f = np.random.default_rng(0).choice(f, min(800, len(f)), replace=False)
    N, C = (N[f] / A[f][:, None]).astype(np.float32), a[f].mean(1).astype(np.float32)
    hit = [(S.run(C + s * N * .004, s * N, query='DISTANCE') < .25).mean() for s in (1, -1)]
    return hit[0] > hit[1]


def cloud(W, G, step=.05):
    """件的表面上撒点，大面撒得多。"""
    a = W[G]
    A = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) / 2
    n = np.minimum(np.ceil(A / step ** 2).astype(int), 4000)
    i = np.repeat(np.arange(len(G)), n)
    r = np.random.default_rng(1).random((len(i), 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    return a[i, 0] + (a[i, 1] - a[i, 0]) * r[:, :1] + (a[i, 2] - a[i, 0]) * r[:, 1:], i


def main():
    P = scene.gather(tone=False)
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    items = []
    for n, q in P.items():
        for m, x in q.meshes:
            if not m.n:
                continue
            V, F = tris(m)
            for j, T in enumerate(q.at or [None]):
                G = F[:, ::-1] if T is not None and np.linalg.det(np.asarray(T)[:3, :3]) < 0 else F
                items.append((n, x, j, world(V, T).astype(np.float32), G))
    print('== 里外反的')
    bad = 0
    for n, x, j, W, G in items:
        if j or x in ('黑线', '灰线', '白线', '碎屑', '拱面', '火'):
            continue
        k, lab = pieces(W, G)
        r, vol, area = inside_out(W, G, k, lab)
        if not r.any():
            continue
        S = rs.EmbreeScene()
        TriangleMesh(S, W, G)
        i = [c for c in np.flatnonzero(r) if faces_in(S, W, G, lab[G[:, 0]] == c)]
        bad += len(i)
        if i:
            c = max(i, key=lambda c: area[c])
            print(f'  {n} {x}：{len(i)}/{k} 块，最大的 {area[c]:.3f} 平方米，在', W[lab == c].mean(0).round(2))
    print('== 悬空的（离别的块都超过 7 厘米）')
    X, L, o, own = [], [], 0, []
    for n, x, j, W, G in items:
        if x in ('碎屑', '火'):
            continue
        k, lab = pieces(W, G)
        C, f = cloud(W, G)
        X += [C, W]
        L += [o + lab[G[f, 0]], o + lab]
        own += [(n, x, j)] * k
        o += k
    X, L = np.vstack(X), np.concatenate(L)
    i = np.argsort(L, kind='stable')
    X, L = X[i], L[i]
    at = np.searchsorted(L, np.arange(o + 1))
    from scipy.spatial import cKDTree
    t = cKDTree(X)
    for c in range(o):
        if at[c + 1] - at[c] > 30000 or at[c + 1] == at[c]:                                          # 这么大的不会悬空
            continue
        Q = X[at[c]:at[c + 1]]
        Q = Q[np.random.default_rng(2).choice(len(Q), min(400, len(Q)), replace=False)]
        near = t.query_ball_point(Q, .07, return_length=False)
        if not any((L[np.asarray(q)] != c).any() for q in near if len(q)):
            print('  ', *own[c], f'{len(Q)} 点，在', Q.mean(0).round(2), '大小', np.ptp(Q, axis=0).round(2))
    print('== 侧面看挡在人前头的（人那条线往镜头这边，1.8 米以下）')
    for n, x, j, W, G in items:
        T = P[n].at[j] if P[n].at else np.eye(4)
        name = n + ('_右' if P[n].at and np.asarray(T)[1, 3] < -1 else '')
        if any(s in name for s in scene.NEAR_SIDE) or n in ('地面', '楼板边', '沿蜡'):
            continue
        if any(s in n for s in ('线轴_远', '针_远')) and np.asarray(T)[1, 3] < scene.IN_FRONT:
            continue
        f = (W[:, 1] < p.LANE - .1) & (W[:, 2] < 1.8) & (W[:, 0] > 0) & (W[:, 0] < 57)
        if f.any():
            print(f'  {n} {x}：X', W[f, 0].min().round(1), '到', W[f, 0].max().round(1), ' 最高', W[f, 2].max().round(2))
    print('里外反的一共', bad, '块')


if __name__ == '__main__':
    main()
