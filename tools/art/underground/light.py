"""把光算到每个点上：头顶漏下来的天光、烛火、发光的东西，再弹一次。
一间一两分钟。石头的细纹、缝、湿光不在这儿算，由游戏里的着色器按每个像素现画，凑多近都是清楚的。
每个点存两样：照到多少光（红绿蓝），光主要从哪边来（着色器拿它给细纹打明暗、出湿光）。"""
import multiprocessing as mp, time, numpy as np
from kit import ss, unit


# ---------- 整理网格 ----------
def weld(V, F):
    """位置一样的点并成一个。"""
    u, i = np.unique(np.round(np.asarray(V) / 1e-3).astype(np.int64), axis=0, return_inverse=True); i = i.ravel(); W = np.zeros((len(u), 3)); W[i] = V; F = i[F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0]); return W, F, ok, i
def refine(V, F, C, limit, rounds=6):
    """边太长的三角切开，光才有地方落。limit(点) 给每个地方最长多少米。两个三角共用的边一起切，不会裂。"""
    V, F, C = np.asarray(V, float), np.asarray(F, np.int64), np.asarray(C, float)
    for _ in range(rounds):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, ix = np.unique(E[:, 0] * len(V) + E[:, 1], return_inverse=True); a, b = u // len(V), u % len(V); m = (V[a] + V[b]) / 2; cut = np.linalg.norm(V[a] - V[b], axis=1) > limit(m)
        if not cut.any(): break
        new = np.full(len(u), -1); new[cut] = len(V) + np.arange(cut.sum()); V = np.vstack([V, m[cut]]); C = np.concatenate([C, (C[a[cut]] + C[b[cut]]) / 2]); n = len(F); e = new[ix].reshape(3, n).T; c = (e >= 0).sum(1); out = [F[c == 0]]
        for k in range(3):          # 把切开的边转到前头
            r = np.roll(np.arange(3), -k); f, g = F[:, r], e[:, r]
            s = (c == 1) & (g[:, 0] >= 0); out += [np.stack([f[s, 0], g[s, 0], f[s, 2]], 1), np.stack([g[s, 0], f[s, 1], f[s, 2]], 1)]
            s = (c == 2) & (g[:, 0] >= 0) & (g[:, 1] >= 0); out += [np.stack([g[s, 0], f[s, 1], g[s, 1]], 1), np.stack([f[s, 0], g[s, 0], g[s, 1]], 1), np.stack([f[s, 0], g[s, 1], f[s, 2]], 1)]
        s = c == 3; f, g = F[s], e[s]; out += [np.stack([f[:, 0], g[:, 0], g[:, 2]], 1), np.stack([g[:, 0], f[:, 1], g[:, 1]], 1), np.stack([g[:, 2], g[:, 1], f[:, 2]], 1), g]; F = np.concatenate(out)
    return V, F, C
def corners(V, F, C, angle=36.0):
    """棱上的点拆开，各用各的朝向；平缓的地方抹圆。返回 (点, 面, 深浅, 朝向)。"""
    W, G, ok, i = weld(V, F); F, G = np.asarray(F)[ok], G[ok]; n = np.cross(W[G[:, 1]] - W[G[:, 0]], W[G[:, 2]] - W[G[:, 0]]); l = np.linalg.norm(n, axis=1); ok = l > 1e-9; F, G, n, l = F[ok], G[ok], n[ok], l[ok]; u = n / l[:, None]; m = len(F); cv, cf = G.T.ravel(), np.tile(np.arange(m), 3); o = np.argsort(cv, kind='stable'); cv, cf = cv[o], cf[o]; st = np.searchsorted(cv, np.arange(len(W) + 1)); k = np.diff(st); N = np.zeros((3 * m, 3)); cos = np.cos(np.radians(angle))
    top = int(k.max()); base = st[cv]; have = k[cv]
    for j in range(top):          # 每个角和同一点上的第 j 个面比
        s = have > j; q = cf[base[s] + j]; same = (u[cf[s]] * u[q]).sum(1) > cos; ix = np.nonzero(s)[0][same]; N[ix] += n[q[same]]
    N = unit(N); src = F.T.ravel()[o].astype(np.int64); C = np.asarray(C, float); key = np.concatenate([cv[:, None], np.round(N * 60).astype(np.int64)] + ([np.round(C[src, 1:] * 200).astype(np.int64)] if C.ndim > 1 else []), 1); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); FF = np.empty(3 * m, np.int64); FF[o] = inv; return W[cv[first]], FF.reshape(3, m).T, C[src[first]], N[first]


def worn(V, F, N):
    """棱磨得多亮：鼓出来的棱、角接近 1，平的 0.5，凹进去的缝接近 0。"""
    W, G, ok, i = weld(V, F); G = G[ok]; n = len(W); e = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); d = W[e[:, 1]] - W[e[:, 0]]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-6); c = np.bincount(np.r_[e[:, 0], e[:, 1]], minlength=n); u = d / l[:, None]; s = np.stack([np.bincount(e[:, 0], u[:, k], n) - np.bincount(e[:, 1], u[:, k], n) for k in range(3)], 1) / np.maximum(c, 1)[:, None]; m = np.zeros((n, 3)); np.add.at(m, i, N); return np.clip(.5 - (s[i] * unit(m)[i]).sum(1) * 1.1, 0, 1)


# ---------- 光 ----------
def ball(n):
    """球面上铺匀的 n 个方向。"""
    i = np.arange(n) + .5; z = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)
_S = {}
def _point(j):
    """一盏灯照到各点：带影子，灯有一点大小，影子边是虚的。"""
    P, N, S = _S['P'], _S['N'], _S['scene']; at, col, size, reach = _S['lamps'][j]; d = at - P; r2 = (d * d).sum(1); s = np.nonzero((r2 < reach * reach) & ((N * d).sum(1) > 0) & ~_S['off'])[0]
    if not len(s): return j, s, None, None
    r = np.sqrt(r2[s]); fall = (1 - (r / reach) ** 4) ** 2 / (r2[s] + size * size * 2); g = np.random.default_rng(j); v = np.zeros(len(s)); O = (P[s] + N[s] * .025).astype(np.float32)
    for q in np.vstack([np.zeros(3), unit(g.normal(0, 1, (4, 3)))]) * size: t = at + q - O; l = np.linalg.norm(t, axis=1); h = S.run(O, (t / l[:, None]).astype(np.float32), dists=(l - .02).astype(np.float32), query='OCCLUDED'); v += h < 0
    c = ((N[s] * d[s]).sum(1) / r).clip(0) * fall * v / 5; return j, s.astype(np.int32), c.astype(np.float32), None
def _dirs(job):
    """一批方向：每个点往这些方向看，看到天就加天光，看到别的东西就加它反过来的光。"""
    P, N, S, D, sky, rad, w = (_S[x] for x in ('P', 'N', 'scene', 'D', 'sky', 'rad', 'w')); a = np.zeros((len(P), 3), np.float32); m = np.zeros((len(P), 3), np.float32); open_ = np.zeros(len(P), np.float32)
    for i in job:
        d = D[i]; c = (N @ d); s = np.nonzero(c > .02)[0]; O = (P[s] + N[s] * .03).astype(np.float32); h = S.run(O, np.broadcast_to(d.astype(np.float32), (len(s), 3)).copy(), output=1); id_ = h['primID']; hit = id_ >= 0; L = np.where(hit[:, None], rad[_S['first'][h['geomID'].clip(0)] + id_.clip(0)], sky[i]); back = hit & ((h['Ng'] @ d) * _S['sign'] > 0); L[back] = 0; k = (c[s] * w)[:, None].astype(np.float32); a[s] += k * L; m[s] += (k * L @ np.array([.2126, .7152, .0722], np.float32)[:, None]) * d.astype(np.float32); open_[s] += k[:, 0] * np.clip(np.where(hit, h['tfar'], 1e9) / 3.0, 0, 1)
    return a, m, open_


def bake(parts, lamps, sky, albedo, n=220, glow=None, block=None, off=(), log=True):
    """parts：{名字: (点, 面, 深浅, 朝向)}；lamps：[(位置, 颜色×强度, 多大, 照多远)]；sky(方向) → 颜色；albedo：{名字: 底色}；glow：{名字: 自己发多少光}，会照到别处；block：哪些东西不挡光；off：哪些东西不吃灯，只吃天光（空壳、蜡：灯在它们肚子里，亮不亮另外算）。
    返回 {名字: (光, 光从哪边来 × 有多集中, 多敞亮)}。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    t = time.time(); names = [x for x in parts if len(parts[x][1])]; solid = [x for x in names if not (block and x.startswith(tuple(block)))]; S = rs.EmbreeScene(); [TriangleMesh(S, parts[x][0][parts[x][1]].astype(np.float32)) for x in solid]; P = np.vstack([parts[x][0] for x in names]); N = np.vstack([parts[x][3] for x in names]); st = np.r_[0, np.cumsum([len(parts[x][0]) for x in names])]; one = parts[solid[0]]; q = one[0][one[1][0]]
    h = S.run(np.array([q.mean(0) + unit(np.cross(q[1] - q[0], q[2] - q[0])) * .001], np.float32), -unit(np.cross(q[1] - q[0], q[2] - q[0]))[None].astype(np.float32), output=1); sign = 1.0 if float(h['Ng'][0] @ unit(np.cross(q[1] - q[0], q[2] - q[0]))) > 0 else -1.0          # 引擎给的朝向是正是反
    _S.update(off=np.concatenate([np.full(len(parts[x][0]), x.startswith(tuple(off)) if off else False) for x in names]), P=P, N=N, scene=S, lamps=[(np.asarray(a, float), np.asarray(c, float), float(z), float(r)) for a, c, z, r in lamps], sign=sign); E = np.zeros((len(P), 3), np.float32); M = np.zeros((len(P), 3), np.float32); lum = np.array([.2126, .7152, .0722], np.float32)
    with mp.get_context('fork').Pool(4) as pool:
        for j, s, c, _ in pool.imap_unordered(_point, range(len(lamps)), 1):
            if c is None: continue
            at, col = _S['lamps'][j][:2]; E[s] += c[:, None] * col.astype(np.float32); M[s] += (c * float(col @ lum))[:, None] * unit(at - P[s]).astype(np.float32)
    if log: print('灯', len(lamps), '盏，点', len(P), round(time.time() - t, 1), 's', flush=True)
    rad = []
    for x in solid: V, F, C, _ = parts[x]; a = st[names.index(x)]; q = (E[a + F].mean(1) * C[F].mean(1)[:, None]) * np.asarray(albedo[next(y for y in sorted(albedo, key=len, reverse=True) if x.startswith(y))], np.float32) / np.pi; g = next((np.asarray(v, np.float32) for y, v in (glow or {}).items() if x.startswith(y)), None); rad.append(q if g is None else q + g)
    D = ball(n); _S.update(D=D, sky=np.array([sky(d) for d in D], np.float32), rad=np.vstack(rad).astype(np.float32), first=np.r_[0, np.cumsum([len(parts[x][1]) for x in solid])][:-1], w=4 * np.pi / n); O = np.zeros(len(P), np.float32)
    with mp.get_context('fork').Pool(4) as pool:
        for a, m, o in pool.imap_unordered(_dirs, [range(i, n, 16) for i in range(16)]): E += a; M += m; O += o
    k = np.linalg.norm(M, axis=1) / np.maximum(E @ lum, 1e-9); Q = unit(M) * np.clip(k, 0, 1)[:, None]
    if log: print('天光和反光', round(time.time() - t, 1), 's', flush=True)
    return {x: (E[a:b], Q[a:b], np.clip(O[a:b] / np.pi, 0, 1)) for x, a, b in zip(names, st[:-1], st[1:])}


def unbury(V, E, D, O, lim=.10, reach=.45, keep=.5):
    """埋在别的东西里头的点是全黑的，带着它的三角面露在外头的那半边会黑成一个星形。
    这些点改用旁边露在外头的点的光（打个折）。返回新的 (光, 向, 敞)。"""
    from scipy.spatial import cKDTree
    a = O < lim; b = O > lim * 2
    if not a.any() or b.sum() < 8: return E, D, O
    d, i = cKDTree(V[b]).query(V[a], 6, distance_upper_bound=reach); ok = np.isfinite(d); w = np.where(ok, 1 / (np.where(ok, d, 1) + .02), 0); n = w.sum(1); hit = n > 0; w = w[hit] / n[hit, None]; i = np.where(ok, i, 0)[hit]; j = np.nonzero(a)[0][hit]
    E, D, O = E.copy(), D.copy(), O.copy(); E[j] = np.maximum(E[j], keep * (E[b][i] * w[..., None]).sum(1)); D[j] = (D[b][i] * w[..., None]).sum(1); O[j] = np.maximum(O[j], keep * (O[b][i] * w).sum(1)); return E, D, O
