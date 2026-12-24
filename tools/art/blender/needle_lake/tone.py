"""缝里压暗、棱上提亮：从每个点往四面八方打射线，看它被挡住多少，存进 WORK/深浅.npz，view.py 摆场景时乘到顶点色 tone 上。换灯、导 glb 都还在。
用法：tone.py [件名开头...]      写了件名就只算这几件，别的用上回的"""
import os, sys, time, numpy as np
import plan as p, kit as k
# 每件：看多远（米）、最暗、最亮、棱上再提多少
SET = {'白针': (.6, .15, 1.06, .72), '大空壳': (1.1, .30, 1.04, .12), '小空壳': (.3, .5, 1.04, .1), '碎蜡礁': (.7, .40, 1.06, .18), '岸边碎块': (.8, .4, 1.05, .15), '旧城': (1.7, .16, 1.20, .55), '岸': (3, .4, 1.05, .1), '穹顶': (2.2, .22, 1.12, .70), '石钟乳': (3.5, .28, 1.10, .55), '石柱': (3, .3, 1.1, .4), '岩幕': (4, .35, 1.1, .4)}


def dirs(n): i = np.arange(n) + .5; z = 1 - i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
def bend(V, F, N):
    """每个点是鼓的还是凹的：和邻居的平均比，除以边长。"""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = len(V); c = np.bincount(E[:, 0], minlength=n) + np.bincount(E[:, 1], minlength=n); S = np.stack([np.bincount(E[:, 0], V[E[:, 1], i], n) + np.bincount(E[:, 1], V[E[:, 0], i], n) for i in range(3)], 1) / np.maximum(c, 1)[:, None]; L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); l = (np.bincount(E[:, 0], L, n) + np.bincount(E[:, 1], L, n)) / np.maximum(c, 1); return ((V - S) * N).sum(1) / np.maximum(l, 1e-6)
def occ(scene, V, N, far, n=40):
    """每个点看得见多少天：余弦分布的 n 条线，far 米以内碰到东西就算挡住，越近挡得越狠。"""
    D = dirs(n); D[:, 2] = np.sqrt(D[:, 2] ** 1.0); D[:, :2] *= (np.sqrt(1 - D[:, 2] ** 2) / np.maximum(np.linalg.norm(D[:, :2], axis=1), 1e-9))[:, None]; t = k.unit(np.cross(N, np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]))); b = np.cross(N, t); s = np.zeros(len(V)); O = (V + N * .012 + 0).astype(np.float32); rot = (np.sin(V @ [12.98, 78.23, 37.71]) * 43758.5) % 6.283
    for d in D: c, z = np.cos(rot) * d[0] - np.sin(rot) * d[1], np.sin(rot) * d[0] + np.cos(rot) * d[1]; q = t * c[:, None] + b * z[:, None] + N * d[2]; h = scene.run(O, q.astype(np.float32), dists=np.full(len(V), far, np.float32), query='DISTANCE'); s += np.clip(h / far, 0, 1) ** .7
    return s / n


def part(job): V, N, far = job; return occ(SCENE, V, N, far)
SCENE = None


if __name__ == '__main__':
    from multiprocessing import get_context
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    want = tuple(sys.argv[1:]); FILE = f'{p.WORK}/深浅.npz'; P = {n: v for f in ('针', '洞', '城', '壳') for n, v in k.load(f'{p.WORK}/{f}.npz').items()}; old = dict(np.load(FILE)) if want and os.path.exists(FILE) else {}; SCENE = rs.EmbreeScene(); t = time.time(); [TriangleMesh(SCENE, V[F].astype(np.float32)) for V, F, C, N in P.values()]; out = {n: v for n, v in old.items() if n in P and len(v) == len(P[n][0])}
    with get_context('fork').Pool() as pool:          # 场景在分身之前搭好，大家共用
        for n, (V, F, C, N) in P.items():
            s = next((v for a, v in SET.items() if n.startswith(a)), None)
            if s is None or (want and not n.startswith(want) and n in out): continue
            V = V.astype(float); M = k.normals(V, F) if N is None else N.astype(float); far, lo, hi, edge = s; a = np.concatenate(pool.map(part, [(V[i:i + 20000], M[i:i + 20000], far) for i in range(0, len(V), 20000)])); T = lo + (hi - lo) * k.ss(.12, .95, a) + edge * np.clip(bend(V, F, M) * 2.2, -.5, .6); out[n] = np.clip(T, .08, 1.5).astype(np.float32); print(n, len(V), '点', f'中位 {np.median(T):.2f}', round(time.time() - t, 1), 's', flush=True)
    np.savez(FILE, **out)
