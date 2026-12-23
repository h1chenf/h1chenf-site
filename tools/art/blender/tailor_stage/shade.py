"""缝里压暗、棱上提亮：从每个点四面八方射线，看近处被挡住多少、棱离得多近，结果乘进每点的深浅（顶点色 tone）。
这样换灯、换渲染器、导出 glb，每条缝和每道棱都还分得出暗、灰、亮。
用法：shade.py [名字开头...|全]    算好存进 WORK/shade.npz，build.parts() 会自己乘上。只算点数对不上的和点了名的；“全”是全部重算，约一分钟。"""
import multiprocessing as mp, os, sys, time, numpy as np
import kit as k
FILE = f'{k.WORK}/shade.npz'
SPLIT = dict(台前=.26, 后厅=.5, 八音盒=.12, 裁衣台=.12)                  # 各处把长边切到多长（米），平面上才有点可以存深浅
WHOLE = ('乐池_地', '地面_底', '八音盒_吊索')                          # 看不见的底、细绳，不切
LONG = {'台口_压边': .6, '台沿_木': .4, '台沿_线脚': .5}               # 又长又直的，切稀一点
# 缝里压多少、大凹处压多少、棱上提多少
AMOUNT = {'蜡': (.34, .22, .10), '布': (.42, .40, .10), '裙': (.30, .20, .12), '地': (.40, .30, 0), '银': (.60, .25, .45), '骨': (.62, .42, .55)}
KIND = {x: '布' for x in ('花边', '拉绳', '黑幕', '灰幕', '白幕')} | {x: '裙' for x in ('白布', '灰布', '黑布')} | {x: '银' for x in ('旧银', '旧银深', '旧铜', '厅线脚', '台线脚', '滚边')} | {'蜡': '蜡', '大理石': '地', '石缝': '地'}
SKIP = {'窗纸', '光', '玻璃', '火', '线', '芯', '暗处', '门后', '主角', '裁缝', '雾片'}
NEAR, FAR, LIFT = .10, .70, .022                                       # 近处的缝、远处的凹、看棱时把点抬起多高（米）


def refine(P):
    """给大平面加点。P 是 build 的 {名字: Part}。"""
    for n, p in P.items():
        if p.group in SPLIT and n not in WHOLE: p.meshes = [(k.refine(m, .32, lambda c: c[..., 1] < 9) if n.startswith('地砖') else k.refine(m, LONG.get(n, SPLIT[p.group])), x) for m, x in p.meshes]
    return P


def world(p, V, i=0):
    if p.frame: B, o = p.frame; return V @ np.asarray(B, float) + o
    return V + np.asarray(p.at[i], float) if p.at else V


def normals(V, Q, T):
    F = np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V)
    for j in range(3):
        for a in range(3): N[:, a] += np.bincount(F[:, j], n[:, a], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def sphere(n=96): i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1).astype(np.float32)


def shade(ray, V, N, amt, far):
    """所有点用同一组方向，只按法线给权重：不出噪点。"""
    D = sphere(); a, b, c = amt; near = np.zeros(len(V)); big = np.zeros(len(V)); w = np.zeros(len(V)); free = np.zeros(len(V)); down = 0; O = (V + N * .003).astype(np.float32); O2 = (V + N * LIFT).astype(np.float32)
    for d in D:
        q = N @ d; up = q > .02; ix = np.flatnonzero(up)
        if len(ix): t = ray.run(O[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'); t = np.minimum(t, 9.); near[ix] += q[ix] * np.exp(-(t / NEAR) ** 2); big[ix] += q[ix] * np.exp(-(t / far) ** 2); w[ix] += q[ix]
        dn = q < -.05; ix = np.flatnonzero(dn)
        if len(ix) and c: t = ray.run(O2[ix], np.broadcast_to(d, (len(ix), 3)).copy(), query='DISTANCE'); free[ix] += (t > .16)
    near /= np.maximum(w, 1e-6); big /= np.maximum(w, 1e-6); edge = np.clip(free / (len(D) * .47) * 1.6, 0, 1); return ((1 - a * near ** .8) * (1 - b * big) * (1 + c * edge * (1 - near))).astype(np.float32)


def build_all(P):
    """全台的三角面放进一个射线场景。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene()
    for n, p in P.items():
        for m, x in p.meshes:
            if x in ('玻璃', '火', '线', '雾片'): continue
            V, Q, T, _ = m.arrays(); F = (np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]) if len(Q) else T).astype(np.int32)
            for i in range(len(p.at) if p.at else 1): TriangleMesh(S, world(p, V, i).astype(np.float32), F)
    S.run(np.zeros((1, 3), np.float32), np.ones((1, 3), np.float32), query='DISTANCE'); return S


def job(a):
    n, i = a; p = PARTS[n]; m, x = p.meshes[i]; V, Q, T, _ = m.arrays(); W = world(p, V, len(p.at) // 2 if p.at else 0); N = normals(W, Q, T); return f'{n}|{i}', shade(RAY, W, N, AMOUNT[KIND.get(x, '骨')], .35 if KIND.get(x) in ('布', '裙') else FAR)


def apply(P):
    """把算好的乘上去。"""
    if not os.path.exists(FILE): print('还没跑 shade.py，缝和棱先不分深浅'); return P
    Z = np.load(FILE); miss = []
    for n, p in P.items():
        for i, (m, x) in enumerate(p.meshes):
            if x in SKIP: continue
            q = Z[f'{n}|{i}'] if f'{n}|{i}' in Z.files else np.zeros(0)
            if len(q) == m.n: m.C = [np.concatenate(m.C) * q]
            else: miss.append(n)
    if miss: print('这几件改过，要重跑 shade.py：', *miss)
    return P


if __name__ == '__main__':
    import build
    t = time.time(); a = sys.argv[1:]; PARTS = build.parts(False); old = dict(np.load(FILE)) if os.path.exists(FILE) and a != ['全'] else {}
    J = [(n, i) for n, p in PARTS.items() for i, (m, x) in enumerate(p.meshes) if x not in SKIP and m.n and (len(old.get(f'{n}|{i}', ())) != m.n or any(n.startswith(q) for q in a))]; J.sort(key=lambda a: -PARTS[a[0]].meshes[a[1]][0].n)
    print('要算', len(J), '件', sum(PARTS[n].meshes[i][0].n for n, i in J), '点', round(time.time() - t, 1), 's', flush=True)
    if J:
        RAY = build_all(PARTS)
        with mp.get_context('fork').Pool(4) as pool: old.update(pool.imap_unordered(job, J, chunksize=1))
        np.savez(FILE, **old)
    print('算完', round(time.time() - t, 1), 's')
