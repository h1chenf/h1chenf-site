"""把光算到每个点上：头顶漏下来的天光、烛火、发光的东西，再弹一次。
一间一两分钟。石头的细纹、缝、湿光不在这儿算，由游戏里的着色器按每个像素现画，凑多近都是清楚的。
每个点存两样：照到多少光（红绿蓝），光主要从哪边来（着色器拿它给细纹打明暗、出湿光）。

两种算法。bake 一次算完：灯照、天光、弹一次，灯不多、东西不透光的时候用。
要细就分三步：shine 一盏一盏照（软影子，还能从蜡和壳里透出来），bake 只管天光和弹光（把 shine 的结果交给它去弹），mix 合起来。"""
import multiprocessing as mp, time, numpy as np
from kit import ss, unit
LUM = np.array([.2126, .7152, .0722])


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


def carve(V, F, C, limit, push):
    """石壁要有起伏，光才有地方落：先把大面切细，再按 push(点, 朝向) 推出去几米（负的是凿进去）。挨着的面一起动，不会裂。"""
    V, F, C = refine(V, F, C, limit); W, G, ok, i = weld(V, F); G = G[ok]; n = np.cross(W[G[:, 1]] - W[G[:, 0]], W[G[:, 2]] - W[G[:, 0]]); N = np.stack([np.bincount(G.ravel(), np.repeat(n[:, q], 3), len(W)) for q in range(3)], 1); N = unit(N + 1e-12); return (W + N * push(W, N)[:, None])[i], F, C
def pieces(V, F):
    """每个点属于第几件东西（连在一起的算一件）。返回 (几件, 每点的号)。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, i = np.unique(np.round(V / 1e-3).astype(np.int64), axis=0, return_inverse=True); i = i.ravel(); H = i[F]; m = i.max() + 1; n, q = connected_components(coo_matrix((np.ones(2 * len(H)), (np.r_[H[:, 0], H[:, 1]], np.r_[H[:, 1], H[:, 2]])), (m, m)), False); return n, q[i]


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


def scene(meshes):
    """一批 (点, 面) → 能拿来打光线的场景，和引擎给的朝向是正是反。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    S = rs.EmbreeScene(); [TriangleMesh(S, V[F].astype(np.float32)) for V, F in meshes]; V, F = meshes[0]; q = V[F[0]]; n = unit(np.cross(q[1] - q[0], q[2] - q[0])); h = S.run(np.array([q.mean(0) + n * .001], np.float32), -n[None].astype(np.float32), output=1); return S, 1.0 if float(h['Ng'][0] @ n) > 0 else -1.0
def thick(O, D, far, wax, sign, hits=6):
    """从蜡里头的 O 往 D 那边走 far 米，一路上有几米是在蜡里。wax：只有蜡的场景。"""
    n = len(O); at = np.full(n, .003); deep = np.ones(n); last = np.zeros(n); out = np.zeros(n); live = np.arange(n)
    for _ in range(hits):
        if not len(live): break
        d = D[live].astype(np.float32); h = wax.run((O[live] + D[live] * at[live, None]).astype(np.float32), d, output=1); t = np.where(h['primID'] >= 0, h['tfar'], 1e9) + at[live]; end = np.minimum(t, far[live]); out[live] += np.where(deep[live] > 0, end - last[live], 0); deep[live] = np.maximum(deep[live] + np.where((h['Ng'] * d).sum(1) * sign > 0, -1, 1), 0); last[live] = end; at[live] = end + .003; live = live[t < far[live]]
    return out
def _shine(j):
    P, N, S, K, lift, through, front = (_S[x] for x in ('P', 'N', 'scene', 'rays', 'lift', 'through', 'front')); at, col, size, reach = _S['lamps'][j][:4]; d = at - P; r2 = (d * d).sum(1); s = np.nonzero(r2 < reach * reach)[0]
    if not len(s): return j, None
    r = np.sqrt(r2[s]); u = d[s] / np.maximum(r, 1e-6)[:, None]; c = (N[s] * u).sum(1); fall = (1 - (r / reach) ** 4) ** 2 / (r2[s] + size * size * 2); g = np.random.default_rng(j); f = c > 0; a = s[f]; v = np.zeros(len(a)); O = (P[a] + N[a] * lift).astype(np.float32)
    for q in np.vstack([np.zeros(3), unit(g.normal(0, 1, (K - 1, 3)))]) * size: t = at + q - O; m = np.linalg.norm(t, axis=1); v += S.run(O, (t / m[:, None]).astype(np.float32), dists=(m - .02).astype(np.float32), query='OCCLUDED') < 0
    e = np.zeros(len(s)); e[f] = c[f] * fall[f] * v / K; e = e if front is None else front(j, s, u, r, c, e); return j, (s.astype(np.int32), e.astype(np.float32), None if through is None else through(j, s, u, r, c, fall).astype(np.float32), u.astype(np.float32))
def shine(P, N, lamps, S, rays=9, lift=.02, through=None, log=True, front=None):
    """一盏一盏照。lamps：[(位置, 颜色×强度, 多大, 照多远, …)]，灯越大影子边越虚；rays：每盏往几处打光线看影子；through(第几盏, 哪些点, 往灯的方向, 多远, 夹角, 按距离剩几成) → 从背后透过来几成；front(第几盏, 哪些点, 往灯的方向, 多远, 夹角, 正面照到多少) → 改过的正面照到多少。
    返回 (照到的光, 透过来的光, 光从哪边来 × 多亮)。"""
    t = time.time(); _S.update(P=P, N=N, scene=S, rays=rays, lift=lift, through=through, front=front, lamps=[(np.asarray(q[0], float), np.asarray(q[1], float), *q[2:]) for q in lamps]); E, X, M = (np.zeros((len(P), 3), np.float32) for _ in range(3))
    with mp.get_context('fork').Pool(4) as pool:
        for j, z in pool.imap_unordered(_shine, range(len(lamps)), 2):
            if z is None: continue
            s, e, x, u = z; col = _S['lamps'][j][1].astype(np.float32); E[s] += e[:, None] * col; M[s] += (e * float(col @ LUM))[:, None] * u
            if x is not None: X[s] += (x if x.ndim > 1 else x[:, None]) * col
    if log: print('照完', len(lamps), '盏灯', round(time.time() - t, 1), 's', flush=True)
    return E, X, M
def _tight(job):
    P, N, S, D, far = (_S[x] for x in ('P', 'N', 'scene', 'D', 'far')); a = np.zeros(len(P), np.float32); w = np.zeros(len(P), np.float32)
    for i in job: d = D[i].astype(np.float32); c = N @ D[i]; s = np.nonzero(c > .05)[0]; O = (P[s] + N[s] * .006).astype(np.float32); a[s] += c[s] * (S.run(O, np.broadcast_to(d, O.shape).copy(), dists=np.full(len(s), far, np.float32), query='OCCLUDED') >= 0); w[s] += c[s]
    return a, w
def tight(P, N, S, far=.30, n=72):
    """每个点有多挤：far 米以内四周有几成被挡住。缝底接近 1，外头是 0。"""
    _S.update(P=P, N=N, scene=S, D=ball(n), far=far)
    with mp.get_context('fork').Pool(4) as pool: r = pool.map(_tight, [range(i, n, 12) for i in range(12)])
    return sum(x[0] for x in r) / np.maximum(sum(x[1] for x in r), 1e-6)
def _seen(j):
    P, N, S = (_S[x] for x in ('P', 'N', 'scene')); e, d, wide = _S['eyes'][j]; v = P - e; r = np.linalg.norm(v, axis=1); u = v / r[:, None]; s = np.nonzero((u @ d > wide) & ((u * N).sum(1) < .15))[0]; h = S.run(np.broadcast_to(e.astype(np.float32), (len(s), 3)).copy(), u[s].astype(np.float32), dists=(r[s] - .06).astype(np.float32), query='OCCLUDED'); return s[h < 0].astype(np.int32)
def grow(V, F, a, rings=2):
    """看得见的点往外多带几圈面：一大块面三个角都挡在别的东西后头、当中却露出来的，别漏掉。转角两边各有一份的点当成同一个。"""
    q = np.round((V - V.min(0)) * 1000).astype(np.int64); i = np.unique((q[:, 0] << 42) + (q[:, 1] << 21) + q[:, 2], return_inverse=True)[1]; b = np.zeros(i.max() + 1, bool); b[i[a]] = True; T = i[F]
    for _ in range(rings): b[T[b[T].any(1)]] = True
    return b[i]
def seen(P, N, S, eyes):
    """走一路过来哪些点看得见。eyes：[(眼睛在哪, 朝哪看, 夹角的余弦)]。一直看不见的面不用给显卡。"""
    _S.update(P=P, N=N, scene=S, eyes=eyes); a = np.zeros(len(P), bool)
    with mp.get_context('fork').Pool(4) as pool:
        for s in pool.imap_unordered(_seen, range(len(eyes)), 2): a[s] = True
    return a
def soften(V, F, X, n, keep=.35):
    """顺着面把一样东西抹开 n 回：蜡里的光会往旁边走。"""
    from scipy.sparse import coo_matrix, diags
    X = X if X.ndim > 1 else X[:, None]; W, G, ok, i = weld(V, F); G = G[ok]; m = len(W); a = np.r_[G[:, 0], G[:, 1], G[:, 2]]; b = np.r_[G[:, 1], G[:, 2], G[:, 0]]; M = coo_matrix((np.ones(2 * len(a)), (np.r_[a, b], np.r_[b, a])), (m, m)).tocsr(); M.data[:] = 1; M = diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M; Y = np.stack([np.bincount(i, X[:, q], m) for q in range(X.shape[1])], 1) / np.maximum(np.bincount(i, minlength=m), 1)[:, None]
    for _ in range(n): Y = keep * Y + (1 - keep) * (M @ Y)
    return Y[i]
def calm(a, top): """亮到头慢慢收住，不一下子变成一片白：乘上去的倍数。"""; return np.where(a > 1e-6, top * (1 - np.exp(-a / top)) / np.maximum(a, 1e-6), 1)
def mix(e, q, L, M):
    """四面来的光 (e, 从哪边来 q) 加上灯照的 (L, M) → (光, 从哪边来 × 有多集中)。"""
    m = q * (e @ LUM)[:, None] + M; k = np.linalg.norm(m, axis=1) / np.maximum((e + L) @ LUM, 1e-9); return e + L, unit(m + 1e-12) * np.clip(k, 0, 1)[:, None]


def bake(parts, lamps, sky, albedo, n=220, glow=None, block=None, off=(), log=True, lit=None, only=None):
    """parts：{名字: (点, 面, 深浅, 朝向)}；lamps：[(位置, 颜色×强度, 多大, 照多远)]；sky(方向) → 颜色；albedo：{名字: 底色}；glow：{名字: 自己发多少光}，会照到别处；block：哪些东西不挡光；off：哪些东西不吃灯，只吃天光（空壳、蜡：灯在它们肚子里，亮不亮另外算）；lit：{名字: 每个点另外已经有多少光}（shine 算的），不算进结果，只拿去照亮旁边；only：只要这几件的结果，别的只当挡光、反光的东西（它们有多亮听 lit 的）。
    返回 {名字: (光, 光从哪边来 × 有多集中, 多敞亮)}。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    t = time.time(); names = [x for x in parts if len(parts[x][1])]; solid = [x for x in names if not (block and x.startswith(tuple(block)))]; S = rs.EmbreeScene(); [TriangleMesh(S, parts[x][0][parts[x][1]].astype(np.float32)) for x in solid]; names = [x for x in names if only is None or x in only]; P = np.vstack([parts[x][0] for x in names]); N = np.vstack([parts[x][3] for x in names]); st = np.r_[0, np.cumsum([len(parts[x][0]) for x in names])]; one = parts[solid[0]]; q = one[0][one[1][0]]
    h = S.run(np.array([q.mean(0) + unit(np.cross(q[1] - q[0], q[2] - q[0])) * .001], np.float32), -unit(np.cross(q[1] - q[0], q[2] - q[0]))[None].astype(np.float32), output=1); sign = 1.0 if float(h['Ng'][0] @ unit(np.cross(q[1] - q[0], q[2] - q[0]))) > 0 else -1.0          # 引擎给的朝向是正是反
    _S.update(off=np.concatenate([np.full(len(parts[x][0]), x.startswith(tuple(off)) if off else False) for x in names]), P=P, N=N, scene=S, lamps=[(np.asarray(a, float), np.asarray(c, float), float(z), float(r)) for a, c, z, r in lamps], sign=sign); E = np.zeros((len(P), 3), np.float32); M = np.zeros((len(P), 3), np.float32); lum = np.array([.2126, .7152, .0722], np.float32)
    with mp.get_context('fork').Pool(4) as pool:
        for j, s, c, _ in pool.imap_unordered(_point, range(len(lamps)), 1):
            if c is None: continue
            at, col = _S['lamps'][j][:2]; E[s] += c[:, None] * col.astype(np.float32); M[s] += (c * float(col @ lum))[:, None] * unit(at - P[s]).astype(np.float32)
    if log: print('灯', len(lamps), '盏，点', len(P), round(time.time() - t, 1), 's', flush=True)
    rad = []
    for x in solid: V, F, C, _ = parts[x]; a = st[names.index(x)] if x in names else 0; have = (E[a:a + len(V)] if x in names else np.zeros((len(V), 3), np.float32)) + (lit[x] if lit and x in lit else 0); q = (have[F].mean(1) * C[F].mean(1)[:, None]) * np.asarray(albedo[next(y for y in sorted(albedo, key=len, reverse=True) if x.startswith(y))], np.float32) / np.pi; g = next((np.asarray(v, np.float32) for y, v in (glow or {}).items() if x.startswith(y)), None); rad.append(q if g is None else q + g)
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
