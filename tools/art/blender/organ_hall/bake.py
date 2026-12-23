"""缝里压暗、棱上提亮：和裁缝戏台的 shade.py 一个道理，只是这座殿大得多，看远近的尺子也放大了。
每个点往四面八方打 64 条射线，近处被挡得越多越暗，结果乘进顶点色 tone。用法：bake.py [名字开头...|全]"""
import multiprocessing as mp, os, sys, time, numpy as np
import plan as p, kit as k, shade
FILE = f'{k.WORK}/bake.npz'
SKIP = {'窗光', '光柱', '火', '丝', '芯', '暗', '主角', '缝', '银线'}
FINE = {'蜡', '烛', '管', '管口', '火', '丝', '芯', '光柱', '窗光', '银线', '缝'}                                   # 点够密，或者不用切
SOFT = {'石': (.30, .22, .12), '骨': (.30, .22, .10), '窗棂': (.20, .15, .05)}                                  # 殿的墙、柱、顶压轻一点，不跟琴抢眼
AMOUNT = {'蜡': (.46, .40, .10), '烛': (.44, .36, .10), '纸': (.35, .30, 0), '管': (.55, .30, .25), '银': (.45, .30, .30), '石阶': (.30, .18, .14), '地深': (.45, .22, 0), '地浅': (.45, .22, 0)}
NEAR, FAR, LIFT, OPEN = .32, 2.0, .06, .45
DIRS = shade.sphere(64)


def refine(P):
    """大平面和长柱子先切细，才有点可以存深浅。"""
    return {n: ([(m if x in FINE else k.refine(m, .22 if n.startswith(('祭台', '灯座', '落地', '琴_华盖', '琴_门', '琴_石墩')) else .45 if n.startswith('琴') else .9), x) for m, x in L], at) for n, (L, at) in P.items()}


def world(V, at): return V @ np.asarray(at[0], float).T + np.asarray(at[1], float)


def scene(P):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, (L, at) in P.items():
        for m, x in L:
            if x in ('光柱', '丝', '火'): continue
            V, Q, T, _ = m.arrays(); F = (np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T).astype(np.int32)
            for a in at: TriangleMesh(S, world(V, a).astype(np.float32), F)
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE'); return S


def tone(ray, V, N, amt):
    a, b, c = amt; near, big, w, free = (np.zeros(len(V)) for _ in range(4)); O = (V + N * .01).astype(np.float32); O2 = (V + N * LIFT).astype(np.float32)
    for d in DIRS:
        q = N @ d; ix = np.flatnonzero(q > .02)
        if len(ix): t = np.minimum(ray.run(O[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'), 99.); near[ix] += q[ix] * np.exp(-(t / NEAR) ** 2); big[ix] += q[ix] * np.exp(-(t / FAR) ** 2); w[ix] += q[ix]
        if c:
            ix = np.flatnonzero(q < -.05)
            if len(ix): free[ix] += ray.run(O2[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE') > OPEN
    near /= np.maximum(w, 1e-6); big /= np.maximum(w, 1e-6); e = np.clip(free / (len(DIRS) * .47) * 1.6, 0, 1); return ((1 - a * near ** .8) * (1 - b * big) * (1 + c * e * (1 - near))).astype(np.float32)


def job(a):
    n, i, s, e = a; L, at = PARTS[n]; m, x = L[i]; V, Q, T, _ = m.arrays(); B = at[len(at) // 2]; W = world(V, B); N = shade.normals(W, Q, T); return n, i, s, tone(RAY, W[s:e], N[s:e], SOFT[x] if x in SOFT and n.startswith(p.HALL) else AMOUNT.get(x, (.50, .42, .22)))


def apply(P):
    if not os.path.exists(FILE): print('还没跑 bake.py'); return P
    Z = np.load(FILE); miss = []
    for n, (L, at) in P.items():
        for i, (m, x) in enumerate(L):
            if x in SKIP: continue
            q = Z[f'{n}|{i}'] if f'{n}|{i}' in Z.files else np.zeros(0)
            if len(q) == m.n: m.C = [np.concatenate(m.C) * q]
            else: miss.append(n)
    if miss: print('这几件改过，要重跑 bake.py：', *dict.fromkeys(miss))
    return P


if __name__ == '__main__':
    import scene as sc
    t = time.time(); PARTS = refine(sc.everything()); RAY = scene(PARTS); old = dict(np.load(FILE)) if os.path.exists(FILE) else {}; want = sys.argv[1:]; todo = []; new = {}
    for n, (L, _) in PARTS.items():
        for i, (m, x) in enumerate(L):
            if x in SKIP: continue
            q = f'{n}|{i}'
            if q in old and len(old[q]) == m.n and '全' not in want and not any(n.startswith(w) for w in want): new[q] = old[q]; continue
            new[q] = np.ones(m.n, np.float32); todo += [(n, i, s, min(s + 40000, m.n)) for s in range(0, m.n, 40000)]
    print('要算', sum(e - s for *_, s, e in todo), '个点', round(time.time() - t, 1), 's', flush=True)
    with mp.get_context('fork').Pool(4) as pool:
        for n, i, s, r in pool.imap_unordered(job, todo): new[f'{n}|{i}'][s:s + len(r)] = r
    np.savez(FILE, **new); print('好了', round(time.time() - t, 1), 's')
