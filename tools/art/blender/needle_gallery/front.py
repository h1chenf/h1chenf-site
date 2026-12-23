"""每片面朝哪边：镜头看得见的那一面算正面。

Blender 直接渲看不出里外反的面，可是缝里压暗（depth.py）和烘光（light_bake.py）都认正面，反了就是一块黑。
先把连着的面理成同一个朝向。封得住口的一片，里外自己就算得出来；敞着口的，站到各个镜头里看：看见背面的多，就整片翻过来。
哪儿都看不见的，挑空的那一边当正面。"""
import multiprocessing as mp
import os
import time
import zlib

import numpy as np

import plan as p
import kit as k
from tone import tris, world
FILE = f'{k.WORK}/朝向.npz'
SKIP = {'蜡', '黑线', '灰线', '白线', '火', '碎屑', '坠子', '地'}                                  # 自己就不会反的
PICK, SPOTS = (40, 600), 5                                                                        # 每片挑几个面看（面多的片多挑），一件摆了好几处的看几处
CORRIDOR = np.array([(0, .8, 1.6), (.3, .5, 1.7), (-1.0, -2.0, 1.7)])                             # 进门、刚开始转的时候
SIDE = np.array([(-4, -14, 1.9)] + [(x, p.LANE - p.SIDE_D, 2.05) for x in np.linspace(9.3, 46.7, 9)])


def patches(V, F):
    """连着的面理顺：返回 (每个面属于哪一片, 要不要先翻才跟同片的一致, 每片封没封口)。只有正好两个面共用的边才算连着。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, w = np.unique(np.round(V, 4), axis=0, return_inverse=True)
    G = w.ravel()[F].astype(np.int64)
    n = len(G)
    ok = np.flatnonzero((G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2]))
    a, b = np.concatenate([G[ok][:, [0, 1]], G[ok][:, [1, 2]], G[ok][:, [2, 0]]]).T
    f = np.tile(ok, 3)
    key = np.minimum(a, b) * (G.max() + 1) + np.maximum(a, b)
    i = np.argsort(key, kind='stable')
    key, f, up = key[i], f[i], (a < b)[i]
    start = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    two = start[np.diff(np.r_[start, len(key)]) == 2]
    x, y, same = f[two], f[two + 1], up[two] != up[two + 1]                                       # 同一条边两个面走的方向相反，才是同一个朝向
    X, Y = np.r_[x, x + n], np.where(np.r_[same, same], np.r_[y, y + n], np.r_[y + n, y])
    lab = connected_components(coo_matrix((np.ones(len(X), bool), (X, Y)), shape=(2 * n, 2 * n)), directed=False)[1]
    turn = lab[:n] > lab[n:]
    part = np.unique(np.minimum(lab[:n], lab[n:]), return_inverse=True)[1].ravel()
    edges, met = np.bincount(part[f], minlength=part.max() + 1), np.bincount(part[np.r_[x, y]], minlength=part.max() + 1)
    return part, turn, (edges > 0) & (met > .98 * edges)


def rays(P, gone=lambda n, q, T: False):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, q in P.items():
        for m, x in q.meshes:
            if x not in ('黑线', '灰线', '白线', '火', '碎屑') and m.n:
                V, F = tris(m)
                for T in q.at or [np.eye(4)]:
                    if not gone(n, q, T):
                        TriangleMesh(S, world(V, T).astype(np.float32), F)
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE')
    return S


def job(a):
    """这一件里哪些面要翻。返回 (哪一件, 四边面, 三角面, 翻了多少平方米)。"""
    n, i = a
    q = PARTS[n]
    m = q.meshes[i][0]
    V, Q, F, _ = m.arrays()
    E = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], F])
    part, turn, shut = patches(V, E)
    own = np.r_[np.arange(len(Q)), np.arange(len(Q)), len(Q) + np.arange(len(F))]
    r = np.random.default_rng(0)
    many = [np.asarray(T, float) for T in q.at or [np.eye(4)]]
    many = [many[j] for j in np.unique(np.linspace(0, len(many) - 1, SPOTS).round().astype(int))]        # 摆了好几处的，多站几处看，免得正好有一处被蜡挡着
    k_ = part.max() + 1
    vote, blind, area = np.zeros(k_), np.zeros(k_), None
    for T in many:
        c = world(V, T)[E]
        N = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]) * (-1 if np.linalg.det(T[:3, :3]) < 0 else 1)
        N[turn] *= -1
        A = np.linalg.norm(N, axis=1)
        if area is None:
            area = A / 2
            key = np.where(A > 1e-10, r.random(len(A)) ** (1 / np.maximum(A, 1e-10) ** .5), -1)            # 大面多挑
            o = np.lexsort((-key, part))
            s = np.r_[0, np.flatnonzero(np.diff(part[o])) + 1]
            size = np.diff(np.r_[s, len(o)])
            f = o[(np.arange(len(o)) < np.repeat(s + np.clip(size // 8, *PICK), size)) & (key[o] > 0)]
            w = area[f] / np.maximum(np.bincount(part[f], area[f], k_), 1e-12)[part[f]]
        C, N = c[f].mean(1), N[f] / A[f][:, None]
        for S, eyes in ((RAY[0], CORRIDOR), (RAY[1], () if GONE(n, q, T) else SIDE)):
            for eye in eyes:
                d = eye - C
                L = np.linalg.norm(d, axis=1)
                d /= L[:, None]
                e = (N * d).sum(1)
                O = C + N * np.sign(e)[:, None] * .002 + d * .001
                vote += np.bincount(part[f], w * e * (S.run(O.astype(np.float32), d.astype(np.float32), query='DISTANCE') > L - .05), k_)
        for g in (1, -1) if T is many[0] else ():                                                  # 哪边空
            for _ in range(6):
                d = N + .7 * r.normal(size=(len(f), 3))
                d *= g * np.sign((d * N).sum(1))[:, None]
                d /= np.linalg.norm(d, axis=1, keepdims=True)
                blind += np.bincount(part[f], g * w * np.minimum(RAY[0].run((C + g * N * .002).astype(np.float32), d.astype(np.float32), query='DISTANCE'), 1.5), k_)
    c = V[E]
    c = c - (np.stack([np.bincount(part, c[:, :, j].mean(1), k_) for j in range(3)], 1) / np.bincount(part, minlength=k_)[:, None])[part][:, None]
    vol = np.bincount(part, np.einsum('ij,ij->i', c[:, 0], np.cross(c[:, 1], c[:, 2])) * np.where(turn, -1, 1), k_)      # 封了口的：体积是负的就是反了
    flip = turn ^ (np.where(shut, vol, np.where(np.abs(vote) < .01, blind, vote)) < 0)[part]
    out = np.zeros(len(Q) + len(F), bool)
    out[own] = flip                                                                                # 一个四边面的两半总在一片里
    return a, out[:len(Q)], out[len(Q):], area[flip].sum()


def settle(P, gone):
    """把里外反的面翻过来。gone(名字, 件, 摆在哪)：转到侧面时藏起来的那些。"""
    global PARTS, RAY, GONE
    t = time.time()
    old = dict(np.load(FILE)) if os.path.exists(FILE) else {}
    K = {}
    for n, q in P.items():
        for i, (m, x) in enumerate(q.meshes):
            if m.n and x not in SKIP:
                V, Q, F, _ = m.arrays()
                K[n, i] = f'{n}|{i}|{zlib.crc32(np.round(world(V, q.at[len(q.at) // 2] if q.at else None), 3).astype(np.float32).tobytes(), zlib.crc32(Q.tobytes() + F.tobytes()))}'
    J = [a for a, h in K.items() if h not in old]
    if J:
        PARTS, GONE, RAY = P, gone, (rays(P), rays(P, gone))
        with mp.get_context('fork').Pool(4) as pool:
            for a, x, y, area in pool.imap_unordered(job, sorted(J, key=lambda a: -P[a[0]].meshes[a[1]][0].n), chunksize=1):
                old[K[a]] = np.r_[x, y]
                if area > .02:
                    print(f'  翻过来 {a[0]} {P[a[0]].meshes[a[1]][1]} {area:.2f} 平方米')
        np.savez_compressed(FILE, **{h: old[h] for h in K.values()})
        print('朝向：看了', len(J), '件', round(time.time() - t, 1), 's', flush=True)
    for (n, i), h in K.items():
        m = P[n].meshes[i][0]
        V, Q, F, C = m.arrays()
        f = old[h]
        Q, F = np.where(f[:len(Q), None], Q[:, ::-1], Q), np.where(f[len(Q):, None], F[:, ::-1], F)
        m.Q, m.T = [Q] * (len(Q) > 0), [F] * (len(F) > 0)
        m.V, m.C = [V], [C]
    return P
