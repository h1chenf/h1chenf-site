"""缝里压暗、棱上提亮：灰白的场景靠这一步才分得出一件件东西。从每个点往四面八方打射线，看近处被挡住多少、凹得多深、棱多突出，乘进每点的深浅。
算法是 keyhole_gate/tone.py 的，这里只管这个场景有哪些件、各压多少。结果存在 WORK/深浅.npz，形状没变的件不重算。"""
import multiprocessing as mp
import os
import sys
import time
import zlib

import numpy as np

import plan as p                                # noqa: F401
import kit as k
from tone import shade, tris, normals, world
FILE = f'{k.WORK}/深浅.npz'
SKIP = {'黑线', '灰线', '白线', '火', '碎屑', '坠子', '暗'}
# 缝里压多少、大凹处压多少、棱上提多少
AMT = {'石': (.62, .34, .34), '花格': (.50, .25, .40), '蜡': (.62, .30, .20), '肋': (.62, .30, .40), '拱面': (.50, .20, .0), '顶花': (.5, .15, .3), '凹': (.6, .3, .1), '钢': (.40, .10, .20), '旧铁': (.6, .2, .4), '线轴线': (.55, .2, .1), '黑线轴': (.55, .2, .3), '牙白': (.5, .2, .15), '地': (.55, .30, 0)}
CUT = {'栏杆': .30, '柱': .55, '顶': .9, '地': .45}                                                 # 平面上切出点来，才存得下深浅
CHUNK = 120000
ALONE = ('楼板边', '沿蜡')                                                                         # 只在侧面看得到，那时靠镜头那排已经藏了，别留着它们压出来的暗


def rays(P, gone=lambda n, q, T: False):
    """gone：哪些不算进去。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, q in P.items():
        for m, x in q.meshes:
            if x in SKIP - {'暗'} or not m.n:
                continue
            V, F = tris(m)
            for T in q.at or [None]:
                if not gone(n, q, np.eye(4) if T is None else T):
                    TriangleMesh(S, world(V, T).astype(np.float32), F)
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE')
    return S


def job(a):
    n, i, bare, u = a
    q = PARTS[n]
    m, x = q.meshes[i]
    T = q.at[len(q.at) // 2] if q.at else None
    V, Q, F, _ = m.arrays()
    W = world(V, T)
    N = normals(W, Q, F, T)
    s = slice(u, u + CHUNK)
    return a, shade(RAY[bare], W[s], N[s], AMT.get(x, AMT['石']))


def key(m, at):
    V, Q, T, _ = m.arrays()
    return zlib.crc32(np.round(world(V, at[len(at) // 2] if at else None), 3).astype(np.float32).tobytes(), zlib.crc32(Q.tobytes() + T.tobytes()))


def apply(P, gone, every=False):
    """把深浅乘进每件的顶点里。gone(名字, 件, 摆在哪)：转到侧面时藏起来的那些。
    地面有两份：一份全都在，乘进顶点；一份是靠镜头那排藏了以后的，放在 .side 里，侧面看的时候用。"""
    global PARTS, RAY
    t = time.time()
    for q in P.values():
        L = CUT.get(q.group)
        if L:
            q.meshes = [(k.refine(m, L) if x not in SKIP and m.n else m, x) for m, x in q.meshes]
    old = dict(np.load(FILE)) if os.path.exists(FILE) and not every else {}
    K = {(n, i, bare): f'{n}|{i}|{key(m, q.at)}' + '|侧' * bare for n, q in P.items() for i, (m, x) in enumerate(q.meshes) if x not in SKIP and m.n
         for bare in ((False, True) if n == '地面' else (n.startswith(ALONE),))}
    J = [a for a, h in K.items() if h not in old]
    size = lambda a: P[a[0]].meshes[a[1]][0].n
    if J:
        PARTS, RAY = P, {b: rays(P, *[gone] * b) for b in {a[2] for a in J}}
        L = [(*a, u) for a in J for u in range(0, size(a), CHUNK)]
        with mp.get_context('fork').Pool(4) as pool:
            got = dict(pool.imap_unordered(job, sorted(L, key=lambda a: -size(a)), chunksize=1))
        for a in J:
            old[K[a]] = np.concatenate([got[(*a, u)] for u in range(0, size(a), CHUNK)])
        np.savez(FILE, **{h: old[h] for h in K.values()})
        print('深浅：算了', len(J), '件', round(time.time() - t, 1), 's', flush=True)
    for (n, i, bare), h in K.items():
        m = P[n].meshes[i][0]
        if n == '地面' and bare:
            m.side = old[h]
        else:
            m.C = [np.concatenate(m.C) * old[h]]
    return P
