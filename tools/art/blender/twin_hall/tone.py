"""缝里压暗、棱上提亮：全白的场景靠这一步才分得出一件件东西。从每个点往四面八方打射线，近处挡住多少、凹得多深、棱多突出，算成一个深浅系数。
云另算一套：一团一团之间的沟要深、要宽。算好存成 scene.pkl，scene.py 直接读。换灯、换渲染器、导出 glb 都还在。
用法：tone.py              只重算改过的件
      tone.py 全            全部重算（出成图前跑这个）
      tone.py 只=shrine,sky  只搭这几个模块，看形状用"""
import importlib, multiprocessing as mp, os, pickle, sys, time, zlib, numpy as np
import plan as p, kit as k
from shade import normals as _n, sphere
OUT, CACHE = f'{k.WORK}/scene.pkl', f'{k.WORK}/tone.npz'
MODULES = ('shrine', 'steps', 'apse', 'strings', 'sky', 'pour', 'ends', 'glow')
CUT = {'门': .9, '门洞': 1.0, '台阶': .9, '外拱': 1.5, '尽头': 1.6}                                                        # 各组把长边切到多长（米），平面上才有点存深浅
AIR = {'光柱', '雾片', '冷雾', '烛晕', '光团'}
SKIP = AIR | {'火', '芯', '主角', '银亮', '银细', '地', '天'}                                                        # 不用算的
BLOCK = AIR | {'火', '银细', '银亮', '天'}                                                                              # 不算遮挡的
# 缝里压多少、大凹处压多少、棱上提多少；后面两个：近处、远处各看多远（米）
AMT = {'石': (.70, .44, .30, .26, 2.4), '石阶': (.62, .20, .26, .16, 1.6), '蜡': (.86, .34, .24, .24, 1.8), '蜡近': (.86, .34, .24, .16, 1.2), '蜡_里': (.62, .22, .24, .24, 1.8), '烛': (.46, .30, .10, .16, 1.0), '柱': (.70, .40, .24, .36, 2.6), '墙石': (.48, .44, .10, .30, 2.4), '墙暗': (.4, .4, 0, .4, 3.0), '洞暗': (.4, .5, 0, .4, 3.0), '帘': (.50, .20, .16, .34, 1.6), '暗帘': (.50, .20, .16, .34, 1.6), '外石': (.46, .42, .16, .30, 2.4), '矮台': (.4, .1, .1, .1, .6), '银': (.4, .2, 0, .1, .6), '云': (.42, .12, .04, .9, 3.0), '暗云': (.50, .20, .04, 1.2, 4.0), '冰棱': (.50, .30, .10, .30, 2.4), '暗棱': (.50, .30, .10, .30, 2.4)}
LIFT = .06                                                                                                                 # AMT 里写件名的（蜡_里）只管那一件，别的按材质


def tris(m): V, Q, T, _ = m.arrays(); return V, (np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T).astype(np.int32)
def world(V, T): return V if T is None else V @ T[:3, :3].T + T[:3, 3]
def normals(V, Q, T, X=None): N = _n(V, Q, T); return -N if X is not None and np.linalg.det(X[:3, :3]) < 0 else N


def shade(ray, V, N, amt):
    """所有点用同一组方向，只按法线给权重：不出噪点。"""
    D = sphere(80); a, b, c, NEAR, FAR = amt; near, big, w, free = (np.zeros(len(V)) for _ in range(4)); O, O2 = (V + N * .012).astype(np.float32), (V + N * LIFT).astype(np.float32)
    for d in D:
        q = N @ d; ix = np.flatnonzero(q > .02)
        if len(ix): t = np.minimum(ray.run(O[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'), 90.); near[ix] += q[ix] * np.exp(-(t / NEAR) ** 2); big[ix] += q[ix] * np.exp(-(t / FAR) ** 2); w[ix] += q[ix]
        if c:
            ix = np.flatnonzero(q < -.05)
            if len(ix): free[ix] += ray.run(O2[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE') > NEAR * 1.6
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


CHUNK = 60000
def job(a): n, i, u = a; q = PARTS[n]; m, x = q.meshes[i]; T = q.at[0] if q.at else None; V, Q, F, _ = m.arrays(); W = world(V, T); N = normals(W, Q, F, T); s = slice(u, u + CHUNK); return (n, i, u), shade(RAY, W[s], N[s], AMT.get(n, AMT.get(x, AMT['石'])))
def key(m, at): V, Q, T, _ = m.arrays(); V = V if not at else world(V, at[0]); return zlib.crc32(np.vstack([Q[:1], Q[-1:]]).tobytes() + T[-1:].tobytes(), zlib.crc32(np.round(V, 4).astype(np.float32).tobytes()))


USES = {'steps': ('shrine',), 'apse': ('shrine', 'sky'), 'pour': ('shrine', 'steps'), 'ends': ('pour',)}
def saved(n):
    """一个模块搭出来的件。源文件没改就用上回存的。"""
    crc = 0
    for f in (n, 'plan', *USES.get(n, ())): crc = zlib.crc32(open(os.path.join(p.HERE, f + '.py'), 'rb').read(), crc)
    path = f'{k.WORK}/件_{n}.pkl'
    if os.path.exists(path):
        c, P = pickle.load(open(path, 'rb'))
        if c == crc: return P
    P = importlib.import_module(n).parts(); pickle.dump((crc, P), open(path, 'wb'), 4); return P


def gather(only=None):
    P = {}; J = [mp.get_context('fork').Process(target=saved, args=(n,)) for n in MODULES if n != 'glow' and (not only or n in only)]; [j.start() for j in J]; [j.join() for j in J]                     # 各模块同时搭，搭好各自存盘，下面再读
    for n in MODULES:
        if (only and n not in only) or not os.path.exists(os.path.join(p.HERE, n + '.py')): continue
        P |= importlib.import_module(n).parts(np.vstack([q.fires for q in P.values() if len(getattr(q, 'fires', ()))] or [np.zeros((0, 4))])) if n == 'glow' else saved(n)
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
    tmp = f'{OUT}.{os.getpid()}'; pickle.dump(PARTS, open(tmp, 'wb'), 4); os.replace(tmp, OUT); count = sum((sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) * len(q.at or [0]) for q in PARTS.values() for m, x in q.meshes); print('深浅', sum(PARTS[n].meshes[i][0].n for n, i in K), '点', round(time.time() - t, 1), 's，全场', round(count / 1e4), '万三角', flush=True)


if __name__ == '__main__': a = sys.argv[1:]; o = next((x[2:].split(',') for x in a if x.startswith('只=')), None); run(o, '全' in a); '全' in a and importlib.import_module('check').floating(cut=True)
