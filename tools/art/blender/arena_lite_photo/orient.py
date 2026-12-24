"""每个三角面该朝哪边：镜头看得见的那一面算正面。

烘图只认面的正面。原来的件有里外反的（白幕、黑幕的右半边），也有一张薄片两面都露的（幕布翻过来的边）。
Blender 直接渲看不出来，烘出来却是黑的，所以得先翻正。
"""
from multiprocessing import Pool

import numpy as np

import lite

AROUND = np.array([(0, 1, 0), (.8, .6, 0), (-.8, .6, 0), (.9, -.4, .1), (-.9, -.4, .1), (0, .5, .85), (0, .4, -.9), (0, -.5, .85), (0, -.4, -.9)])
SPOTS = ((.8, .1, .1), (.1, .8, .1), (.1, .1, .8), (.5, .4, .1), (.1, .5, .4), (.4, .1, .5), (.6, .2, .2), (.2, .6, .2), (.2, .2, .6), (.34, .56, .1), (.1, .34, .56), (.56, .1, .34))
_all = _parts = _arena = None


def votes(scene, eyes, P, N, weight):
    """正的 = 看得见而且朝着镜头，负的 = 看得见但是背朝镜头，零 = 看不见。"""
    v = np.zeros(len(P))
    for eye, w in zip(eyes, weight):
        see, d = lite.seen_from(scene, eye, P, 2e-4, 1.2e-5)
        v -= w * see * (N * d).sum(1)
    return v


def one(name):
    V, T = _parts[name]
    V = V.astype(float)
    A = V[T]
    N = lite.face_normals(V, T)
    area = np.linalg.norm(N, axis=1)
    N /= np.maximum(area, 1e-20)[:, None]
    eyes = np.concatenate([_arena.eye()[0][None], _arena.reach()[::4]])
    weight = [6] + [1] * (len(eyes) - 1)                                    # 主镜头说了算
    v = votes(_all, eyes, A.mean(1), N, weight)
    big = np.flatnonzero(area > 2e-3)                                       # 大块的面多看几处，正中可能刚好被栏杆挡住
    if len(big):
        for b in SPOTS:
            v[big] += votes(_all, eyes, np.einsum('nij,i->nj', A[big], np.array(b)), N[big], weight)
    unsure = np.abs(v) < .02
    if name.startswith(_arena.moving) and unsure.any():                     # 会转的件，背面从四周单独看
        m = V.mean(0)
        around = m + (np.linalg.norm(V - m, axis=1).max() * 3 + 2) * AROUND
        v[unsure] = votes(lite.rays([(V, T)]), around, A[unsure].mean(1), N[unsure], [1] * len(around))
        unsure = np.abs(v) < .02
    k, piece = lite.pieces(V, T)                                            # 哪儿都看不见的，跟着同一块里的多数走
    piece = piece[T[:, 0]]
    most = np.bincount(piece, weights=np.sign(v) * ~unsure * area, minlength=k)
    return name, np.where(unsure, most[piece] < 0, v < 0)


def flips(a, parts):
    """parts：{名字: (点, 面)}。返回 {名字: 每个面要不要翻}。"""
    global _all, _parts, _arena
    _arena, _parts, _all = a, parts, lite.rays(list(parts.values()))
    with Pool() as p:
        return dict(p.imap_unordered(one, sorted(parts, key=lambda n: -len(parts[n][1])), chunksize=1))


def turned(V, T, f):
    """翻过来的面用自己的点，不和没翻的共点。"""
    if f.any():
        T = T.copy()
        T[f] = T[f][:, ::-1]
        u, i = np.unique(T[f], return_inverse=True)
        T[f] = i.reshape(-1, 3) + len(V)
        V = np.concatenate([V, V[u]])
    return lite.used(V, T)
