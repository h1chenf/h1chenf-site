"""缝里压暗、棱上提亮：全白的场景靠这一步才分得出一件件东西。从每个点往四面八方打射线，近处挡住多少、凹得多深、棱多突出，算成一个深浅系数；
蜡还要算离火苗多近，挨着火的那一圈透亮、发暖。算好存成 scene.pkl，scene.py 直接读。换灯、换渲染器、导出 glb 都还在。
用法：tone.py      只重算改过的件（全部重算约一两分钟）"""
import importlib, multiprocessing as mp, os, pickle, sys, time, zlib, numpy as np
import plan as p, kit as k
from shade import normals as _n, sphere
OUT, CACHE = f'{k.WORK}/scene.pkl', f'{k.WORK}/tone.npz'
MODULES = ('court', 'portal', 'melt', 'locks', 'glow')
CUT = {'地面': 0, '台阶': .5, '拱廊': .6, '高窗': .9, '侧廊': 1.1, '尽头': .6, '穹顶': 0, '巨门': .5, '锁': .25}          # 各组把长边切到多长（米），平面上才有点存深浅
AIR = {'雾片', '侧雾', '光片', '烛晕', '窗晕', '廊窗晕'}
SKIP = AIR | {'孔光', '孔壁', '雾底', '火', '窗光', '廊窗光', '芯', '主角'}                                                 # 不用算的
BLOCK = AIR | {'孔光', '雾底', '火', '窗光', '廊窗光'}                                                             # 不算遮挡的
# 缝里压多少、大凹处压多少、棱上提多少
AMT = {'石': (.42, .40, .17), '石阶': (.42, .16, .26), '廊石': (.42, .36, .10), '石暗': (.40, .40, 0), '膏': (.45, .34, .10), '银': (.98, .40, .95), '银底': (.62, .20, 0), '蜡': (.50, .34, .14), '烛': (.46, .30, .10), '冰地': (.42, .30, 0), '窗棂': (.40, .20, .20)}
NEAR, FAR, LIFT = .22, 1.9, .05


def tris(m): V, Q, T, _ = m.arrays(); return V, (np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T).astype(np.int32)
def world(V, T): return V if T is None else V @ T[:3, :3].T + T[:3, 3]
def normals(V, Q, T, X=None): N = _n(V, Q, T); return -N if X is not None and np.linalg.det(X[:3, :3]) < 0 else N


def shade(ray, V, N, amt):
    """所有点用同一组方向，只按法线给权重：不出噪点。"""
    D = sphere(80); a, b, c = amt; near, big, w, free = (np.zeros(len(V)) for _ in range(4)); O, O2 = (V + N * .008).astype(np.float32), (V + N * LIFT).astype(np.float32)
    for d in D:
        q = N @ d; ix = np.flatnonzero(q > .02)
        if len(ix): t = np.minimum(ray.run(O[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'), 50.); near[ix] += q[ix] * np.exp(-(t / NEAR) ** 2); big[ix] += q[ix] * np.exp(-(t / FAR) ** 2); w[ix] += q[ix]
        if c:
            ix = np.flatnonzero(q < -.05)
            if len(ix): free[ix] += ray.run(O2[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE') > .36
    near /= np.maximum(w, 1e-6); big /= np.maximum(w, 1e-6); e = np.clip(free / (len(D) * .47) * 1.6, 0, 1); return ((1 - a * near ** .8) * (1 - b * big) * (1 + c * e * (1 - near))).astype(np.float32)


def rays(P):
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, q in P.items():
        for m, x in q.meshes:
            if x in BLOCK or not m.n: continue
            V, F = tris(m); [TriangleMesh(S, world(V, T).astype(np.float32), F) for T in (q.at or [None])]
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE'); return S


CHUNK = 100000
def job(a): n, i, u = a; q = PARTS[n]; m, x = q.meshes[i]; T = q.at[0] if q.at else None; V, Q, F, _ = m.arrays(); W = world(V, T); N = normals(W, Q, F, T); s = slice(u, u + CHUNK); return (n, i, u), shade(RAY, W[s], N[s], AMT.get(x, AMT['石']))
def key(m, at): V, Q, T, _ = m.arrays(); V = V if not at else world(V, at[0]); return zlib.crc32(np.vstack([Q[:1], Q[-1:]]).tobytes() + T[-1:].tobytes(), zlib.crc32(np.round(V, 4).astype(np.float32).tobytes()))


def gather(only=None):
    P = {}
    for n in MODULES:
        if not only or n in only: m = importlib.import_module(n); P |= m.parts(np.vstack([q.fires for q in P.values() if len(getattr(q, 'fires', ()))])) if n == 'glow' and not only else m.parts()
    for q in P.values():
        L = CUT.get(q.group, 0)
        if L: q.meshes = [(k.refine(m, L) if x not in SKIP else m, x) for m, x in q.meshes]
    return P


def run(only=None, every=False):
    global PARTS, RAY
    t = time.time(); PARTS = gather(only); old = dict(np.load(CACHE)) if os.path.exists(CACHE) and not every else {}; K = {(n, i): key(m, q.at) for n, q in PARTS.items() for i, (m, x) in enumerate(q.meshes) if x not in SKIP and m.n}; J = [a for a, h in K.items() if f'{a[0]}|{a[1]}|{h}' not in old]; J.sort(key=lambda a: -PARTS[a[0]].meshes[a[1]][0].n); print('网格', round(time.time() - t, 1), 's，要算', len(J), '件', flush=True)
    if J:
        RAY = rays(PARTS)
        with mp.get_context('fork').Pool(4) as pool: got = dict(pool.imap_unordered(job, [(n, i, u) for n, i in J for u in range(0, PARTS[n].meshes[i][0].n, CHUNK)], chunksize=1))
        keep = {f'{a[0]}|{a[1]}|{h}' for a, h in K.items()}; old = {s: v for s, v in old.items() if s in keep or only}
        for n, i in J: old[f'{n}|{i}|{K[n, i]}'] = np.concatenate([got[n, i, u] for u in range(0, PARTS[n].meshes[i][0].n, CHUNK)])
        np.savez(CACHE, **old)
    for (n, i), h in K.items(): m = PARTS[n].meshes[i][0]; m.C = [np.concatenate(m.C) * old[f'{n}|{i}|{h}']]
    tmp = f'{OUT}.{os.getpid()}'; pickle.dump(PARTS, open(tmp, 'wb'), 4); os.replace(tmp, OUT); print('深浅', sum(PARTS[n].meshes[i][0].n for n, i in K), '点', round(time.time() - t, 1), 's', flush=True)


if __name__ == '__main__': a = sys.argv[1:]; run([x for x in a if x != '全'] or None, '全' in a)
