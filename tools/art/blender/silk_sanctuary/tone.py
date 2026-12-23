"""缝里压暗、棱上提亮：全白的场景全靠这一步才看得清形。从每个点往四面八方射线，近处被挡住多少、大凹处多深、棱多突出，算成一个系数存进顶点色 tone。
换灯、换渲染器、导出 glb 都还在。用法：tone.py      读各模块的网格，长边切细，算好存成 scene.pkl（约一分钟）；view.py 会自己叫它。"""
import multiprocessing as mp, os, pickle, sys, time, zlib, numpy as np
import bake, plan as p, kit as k
OUT = f'{k.WORK}/scene.pkl'; CACHE = f'{k.WORK}/tone.npz'
CUT = {'后殿': .9, '前拱': .45, '地面': 0, '雕像': 0}                                                    # 各组把长边切到多长（米）
LONG = {'后殿_帷幔墙': .7, '后殿_窗间墙': .8, '高窗_花': 0, '台面': .6, '踏步': .6, '台沿': .5}
SKIP = {'窗', '光柱', '雾片', '银线', '经线', '断线'}                                                           # 不用算的材质
BLOCK = {'窗', '光柱', '雾片', '银线', '经线', '断线'}                                                          # 不算遮挡的
SELF = ('布山_', '线轴_')                                                                     # 摆很多份的小件：自己的褶子里已经算过明暗，不再按摆的位置算
AMT = {'像': (.46, .20, .16), '像裙': (.62, .24, .20), '积线': (.30, .34, .05), '白绸': (.42, .32, .1), '灰绸': (.42, .32, .1), '蓝灰绸': (.42, .32, .1), '黑石地': (.40, .30, .10), '拱面': (.4, .3, .1)}; STONE = (.60, .40, .42)     # 缝里压多少、大凹处压多少、棱上提多少
NEAR, FAR, LIFT = .16, 1.5, .03


def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for j in range(3):
        for a in range(3): N[:, a] += np.bincount(F[:, j], n[:, a], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def tris(m): V, Q, T, _ = m.arrays(); return V, (np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T).astype(np.int32)
def world(V, T): return V if T is None else V @ T[:3, :3].T + T[:3, 3]
def sphere(n=72): i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1).astype(np.float32)


def shade(ray, V, N, amt):
    """所有点用同一组方向，只按法线给权重：不出噪点。"""
    D = sphere(); a, b, c = amt; near = np.zeros(len(V)); big = np.zeros(len(V)); w = np.zeros(len(V)); free = np.zeros(len(V)); O = (V + N * .006).astype(np.float32); O2 = (V + N * LIFT).astype(np.float32)
    for d in D:
        q = N @ d; ix = np.flatnonzero(q > .02)
        if len(ix): t = np.minimum(ray.run(O[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'), 20.); near[ix] += q[ix] * np.exp(-(t / NEAR) ** 2); big[ix] += q[ix] * np.exp(-(t / FAR) ** 2); w[ix] += q[ix]
        ix = np.flatnonzero(q < -.05) if c >= .15 else ()                                                                   # 布的棱本来就不怎么提亮，这一半射线省掉
        if len(ix): free[ix] += ray.run(O2[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE') > .24
    near /= np.maximum(w, 1e-6); big /= np.maximum(w, 1e-6); edge = np.clip(free / (len(D) * .47) * 1.6, 0, 1); return ((1 - a * near ** .8) * (1 - b * big) * (1 + c * edge * (1 - near))).astype(np.float32)


def coarse(V, F, g=.05):
    """只拿来挡光的粗样子：落在同一小格里的点并成一个，面少到十分之一。"""
    q = np.round(V / g).astype(np.int64); _, ix, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); f = inv.ravel()[F]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]; n = np.bincount(inv.ravel()); C = np.stack([np.bincount(inv.ravel(), V[:, a]) / n for a in range(3)], 1); return C, np.unique(np.sort(f, 1), axis=0, return_index=True)[1], f


def scene(P):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, q in P.items():
        for m, x in q.meshes:
            if x in BLOCK: continue
            V, F = tris(m)
            if len(q.at or ()) > 3 and n.startswith(SELF): V, ix, f = coarse(V, F, .055 / np.median([np.linalg.norm(T[:3, 2]) for T in q.at])); F = f[ix].astype(np.int32)      # 摆很多份的碎布
            [TriangleMesh(S, world(V, T).astype(np.float32), F) for T in (q.at or [None])]
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE'); return S


CHUNK = 120000                                 # 一件的点太多就切成几段分给几个进程，不然全在等最大的那一件
def job(a): n, i, u = a; q = PARTS[n]; m, x = q.meshes[i]; V, F = tris(m); W = world(V, q.at[len(q.at) // 2] if q.at else None); N = normals(W, F); s = slice(u, u + CHUNK); return (n, i, u), shade(RAY, W[s], N[s], AMT.get(x, STONE))
def key(m): return zlib.crc32(np.round(m.arrays()[0], 4).astype(np.float32).tobytes())


def run():
    global PARTS, RAY
    t = time.time(); PARTS = bake.load(); old = dict(np.load(CACHE)) if os.path.exists(CACHE) else {}
    for n, q in PARTS.items():
        L = LONG.get(n, CUT.get(q.group, 0))
        if L and not n.startswith(SELF): q.meshes = [(k.refine(m, L) if x not in SKIP else m, x) for m, x in q.meshes]
    K = {(n, i): key(m) for n, q in PARTS.items() for i, (m, x) in enumerate(q.meshes) if x not in SKIP and m.n and not n.startswith(SELF)}; J = [a for a, h in K.items() if f'{a[0]}|{a[1]}|{h}' not in old]; J.sort(key=lambda a: -PARTS[a[0]].meshes[a[1]][0].n)
    if J:
        RAY = scene(PARTS)
        with mp.get_context('fork').Pool(4) as pool: got = dict(pool.imap_unordered(job, [(n, i, u) for n, i in J for u in range(0, PARTS[n].meshes[i][0].n, CHUNK)], chunksize=1))
        new = {f'{n}|{i}': np.concatenate([got[n, i, u] for u in range(0, PARTS[n].meshes[i][0].n, CHUNK)]) for n, i in J}
        old = {s: v for s, v in old.items() if s in {f'{a[0]}|{a[1]}|{h}' for a, h in K.items()}} | {f'{n}|{K[tuple([n.split("|")[0], int(n.split("|")[1])])]}': v for n, v in new.items()}; np.savez(CACHE, **old)
    for (n, i), h in K.items(): m = PARTS[n].meshes[i][0]; m.C = [np.concatenate(m.C) * old[f'{n}|{i}|{h}']]
    tmp = f'{OUT}.{os.getpid()}'; pickle.dump(PARTS, open(tmp, 'wb'), 4); os.replace(tmp, OUT); print('深浅', len(J), '件重算', sum(PARTS[n].meshes[i][0].n for n, i in K), '点', round(time.time() - t, 1), 's', flush=True)


def load(only=None):
    """给 view.py、package.py 用：过期了先重算，再读。only：只要哪几个模块。"""
    import subprocess
    bake.refresh(); src = [bake.file(n) for n in bake.have()] + [f'{p.HERE}/tone.py']
    if not os.path.exists(OUT) or os.path.getmtime(OUT) < max(map(os.path.getmtime, src)): subprocess.run([sys.executable, f'{p.HERE}/tone.py'], check=True)
    P = pickle.load(open(OUT, 'rb')); keep = set().union(*(pickle.load(open(bake.file(n), 'rb')) for n in only)) if only else set(P); return {n: q for n, q in P.items() if n in keep}


if __name__ == '__main__': run()
