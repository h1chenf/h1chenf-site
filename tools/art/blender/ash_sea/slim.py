"""减面。最低要在 GTX 1060 上跑 1080p 60 帧，整间不能超过一百万个三角。
碎石、壳片、线、外头那圈地在各自的文件里就做得省；这里只管大壳、地、灰山这几件一整片的：弯得多的地方留密，平的地方抽稀，再把没减之前的法线抄过来，看着还是光滑的。
用法：slim.py      读 WORK/壳.npz、四周.npz，存 壳_省.npz、四周_省.npz"""
import time, numpy as np
import plan as p
KEEP = {'大壳': 262000, '灰海近': 52000, '灰海远': 96000, '灰山': 42000, '灰山_远': 7000, '孤门': 18000, '蜃楼': 11000}          # 每件留多少个三角
FLAT = ('孤门', '蜃楼')          # 有棱有角的，不抄法线


def tri(Q, T=()): Q = np.asarray(Q, int).reshape(-1, 4); return np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], np.asarray(T, int).reshape(-1, 3)]).astype(np.int32)
def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); o = np.stack([sum(np.bincount(F[:, j], n[:, i], len(V)) for j in range(3)) for i in range(3)], 1); return o / np.maximum(np.linalg.norm(o, axis=1, keepdims=True), 1e-12)
def slim(V, F, n):
    """返回 (点, 三角, 每个点原来离哪个点最近)。"""
    import fast_simplification as fs
    from scipy.spatial import cKDTree
    a, b = fs.simplify(V.astype(np.float32), F, max(0.0, 1 - n / len(F)), agg=5); e = np.linalg.norm(np.cross(a[b[:, 1]] - a[b[:, 0]], a[b[:, 2]] - a[b[:, 0]]), axis=1) > 1e-9; b = b[e]; b = b[np.unique(np.sort(b, 1), axis=0, return_index=True)[1]]; used = np.unique(b); m = np.full(len(a), -1); m[used] = np.arange(len(used)); a, b = a[used], m[b]; return a.astype(np.float32), b.astype(np.int32), cKDTree(V).query(a, workers=-1)[1]


def lumps(V, F):
    """每个三角属于第几小块：挨着的点并到一起再数。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    w = np.unique(np.round(V / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[F]; l = connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(w.max() + 1,) * 2), directed=False)[1][w[:, 0]]; return np.unique(l, return_inverse=True)[1].ravel()
def volume(V, F, l): W = V[F].astype(float); m = l.max() + 1; c = np.stack([np.bincount(l, W.mean(1)[:, i], m) for i in range(3)], 1) / np.bincount(l, minlength=m)[:, None]; X = W - c[l][:, None]; return np.bincount(l, (X[:, 0] * np.cross(X[:, 1], X[:, 2])).sum(1) / 6, m)
def outward(Z, *names):
    """里外朝反的小块翻过来，不然放进游戏里会看穿过去。几件合起来才是一整块的（壳片和它的断口）一起算。"""
    V, F, k, n0 = [], [], [], 0
    for i, n in enumerate(names):
        for a in 'QT': q = np.asarray(Z[f'{n}|{a}'], int).reshape(-1, 4 if a == 'Q' else 3); V += [Z[f'{n}|V']] if a == 'Q' else []; t = tri(q) if a == 'Q' else q; F.append(t + n0); k.append(np.c_[np.full(len(t), i), np.full(len(t), a == 'T'), np.tile(np.arange(len(q)), 2) if a == 'Q' else np.arange(len(q))])
        n0 += len(V[-1])
    V, F, k = np.vstack(V), np.vstack(F).astype(np.int64), np.vstack(k); l = lumps(V, F); bad = volume(V, F, l) < 0; turn = bad[l]
    for i, n in enumerate(names):
        for j, a in enumerate('QT'): w = np.unique(k[turn & (k[:, 0] == i) & (k[:, 1] == j), 2]); q = np.array(Z[f'{n}|{a}'], int).reshape(-1, 4 if a == 'Q' else 3); q[w] = q[w][:, ::-1]; Z[f'{n}|{a}'] = q
    if bad.any(): print('翻过来', *names, int(bad.sum()), '块 / 一共', len(bad))


def drop(Z, n, gone):
    """去掉一件里的几小块，顺手把没人用的点也清掉。"""
    V, Q, T, C = (np.asarray(Z[f'{n}|{a}']) for a in 'VQTC'); Q, T = Q.reshape(-1, 4).astype(int), T.reshape(-1, 3).astype(int); k = ~np.isin(lumps(V, tri(Q, T)), gone); Q, T = Q[k[:len(Q)]], T[k[2 * len(Q):]]; u = np.unique(np.r_[Q.ravel(), T.ravel()]); m = np.full(len(V), -1); m[u] = np.arange(len(u)); Z.update({f'{n}|V': V[u], f'{n}|Q': m[Q], f'{n}|T': m[T], f'{n}|C': C[u]}); f'{n}|N' in Z and Z.update({f'{n}|N': Z[f'{n}|N'][u]})


if __name__ == '__main__':
    import husk
    t = time.time(); W = p.WORK; Z = np.load(f'{W}/壳.npz'); V, F = Z['V'], tri(Z['Q']); a, b, i = slim(V, F, KEEP['大壳']); l = lumps(a, b); b = b[l == np.bincount(l).argmax()]; u, b = np.unique(b, return_inverse=True); a, b, i = a[u], b.reshape(-1, 3).astype(np.int32), i[u]          # 裂口里悬着的碎粒、壁里头的空泡都不要
    np.savez(f'{W}/壳_省.npz', V=a, T=b, A=husk.Shell().eval(a), N=normals(V, F)[i].astype(np.float32)); print('大壳', len(F), '→', len(b), round(time.time() - t, 1), 's', flush=True)
    Z = np.load(f'{W}/四周.npz'); O = dict(Z); total = len(b)
    for n in dict.fromkeys(q.split('|')[0] for q in Z.files):
        F = tri(Z[f'{n}|Q'], Z[f'{n}|T'])
        if n in KEEP: V = Z[f'{n}|V']; a, b, i = slim(V, F, KEEP[n]); O.update({f'{n}|V': a, f'{n}|Q': np.zeros((0, 4), int), f'{n}|T': b, f'{n}|C': Z[f'{n}|C'][i]}); print(n, len(F), '→', len(b), flush=True); F = b
        if n in KEEP and n not in FLAT: O[f'{n}|N'] = normals(V, tri(Z[f'{n}|Q'], Z[f'{n}|T']))[i].astype(np.float32)
        total += len(F)
    [outward(O, *n) for n in (('焦块',), ('焦屑',), ('碎碴',), ('余烬',), ('壳片', '壳片断口'), ('灰壳板',), ('孤门',), ('蜃楼',))]; np.savez(f'{W}/四周_省.npz', **O)
    import check
    for _ in range(3):          # 什么都没挨着的小渣子不要；去掉一层，可能又露出一层
        P = check.pieces(); size = lambda n, j: np.ptp(P[n][0][P[n][1][P[n][2] == j]].reshape(-1, 3), axis=0).max(); bad = {n: q for n, g in check.loose(P).items() if f'{n}|V' in O and (q := [j for j in g if size(n, j) < 1.5])}; [drop(O, n, g) for n, g in bad.items()]; np.savez(f'{W}/四周_省.npz', **O)
        if not bad: break
    Z = np.load(f'{W}/针线.npz'); total += sum(len(Z[q]) * (2 if q.endswith('Q') else 1) for q in Z.files if q[-2:] in ('|Q', '|T')); print('整间', total, '个三角', round(time.time() - t, 1), 's')
