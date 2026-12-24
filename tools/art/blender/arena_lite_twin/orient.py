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
    """parts：{名字: (点, 面)}。返回 {名字: 每个面要不要翻}。配置里写了 closed（每一块都是封口的、本来就朝外），就不用翻。"""
    if a.conf.get('closed'):
        return {n: np.zeros(len(t), bool) for n, (_, t) in parts.items()}
    global _all, _parts, _arena
    _arena, _parts, _all = a, parts, lite.rays(list(parts.values()))
    with Pool() as p:
        return dict(p.imap_unordered(one, sorted(parts, key=lambda n: -len(parts[n][1])), chunksize=1))


def both(job):
    """每个面：(正面有没有镜头看得见, 背面有没有)。"""
    A, N = job
    front, back = np.zeros(len(A), bool), np.zeros(len(A), bool)
    for eye in _arena.reach():
        for P in lite.corners(A, .93):
            see, d = lite.seen_from(_all, eye, P, 2e-4, 1.2e-5)
            s = (N * d).sum(1)
            front |= see & (s < -.01)
            back |= see & (s > .01)
    return front, back


def sides(a, parts):
    """写了 closed 的场地：封口的件不动；没封口的薄片，只看得见背面的翻过来，两面都看得见的背后再贴一张。"""
    global _all, _arena
    _arena, _all, jobs, owner = a, lite.rays(list(parts.values())), [], []
    for n, (V, T) in parts.items():
        q = lite.spots(V)[1].ravel()[T]
        e = np.sort(np.concatenate([q[:, [0, 1]], q[:, [1, 2]], q[:, [2, 0]]]), axis=1).astype(np.int64)
        _, i, c = np.unique(e[:, 0] * (e.max() + 1) + e[:, 1], return_inverse=True, return_counts=True)
        rim = (c[i.ravel()] == 1).reshape(3, -1).any(0)                     # 挨着敞口的面
        piece = lite.pieces(np.zeros((q.max() + 1, 3)), q)[1][q[:, 0]]
        k = np.flatnonzero(np.bincount(piece, rim, piece.max() + 1)[piece] > 0)
        A = V[T[k]].astype(float)
        N = lite.face_normals(V, T[k])
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20)
        for j in range(0, len(k), 6000):
            jobs.append((A[j:j + 6000], N[j:j + 6000]))
            owner.append((n, k[j:j + 6000]))
    with Pool() as p:
        got = p.map(both, jobs, chunksize=1)
    out, turn, twin = dict(parts), 0, 0
    for n in {n for n, _ in owner}:
        V, T = parts[n]
        f, b = np.zeros(len(T), bool), np.zeros(len(T), bool)
        for (m, k), (x, y) in zip(owner, got):
            if m == n:
                f[k], b[k] = x, y
        if b.any():
            flip, more = b & ~f, b & f
            V2, T2 = turned(V, T, flip)
            u, i = np.unique(T[more], return_inverse=True)
            out[n] = (np.concatenate([V2, V[u]]), np.concatenate([T2, i.reshape(-1, 3)[:, ::-1] + len(V2)]).astype(np.int32))
            turn, twin = turn + int(flip.sum()), twin + int(more.sum())
    print('敞口的薄片：翻过来', turn, '个面，背后补', twin, '个面')
    return out


def turned(V, T, f):
    """翻过来的面用自己的点，不和没翻的共点。"""
    if f.any():
        T = T.copy()
        T[f] = T[f][:, ::-1]
        u, i = np.unique(T[f], return_inverse=True)
        T[f] = i.reshape(-1, 3) + len(V)
        V = np.concatenate([V, V[u]])
    return lite.used(V, T)
