"""搭这间用的小工具：攒面、车削、扫掠、开洞的板、噪声、减面。从 tailor_stage/kit.py 里挑出来的，去掉了布和蜡。"""
import ctypes as C, math, os, subprocess, numpy as np
from sdfkit import unit
A = lambda *a: np.array(a, float)
def rng(s): return np.random.default_rng(s)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise1(x, seed=0):
    x = np.asarray(x, float); i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f); h = lambda k: (np.sin((k + seed * 57.31) * 127.1 + 311.7) * 43758.5453) % 1 * 2 - 1; return h(i) * (1 - f) + h(i + 1) * f
_so = None
def _lib():
    global _so
    if _so is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'noise.c'); so = os.path.expanduser('~/.cache/taper_noise.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _so = C.CDLL(so)
    return _so
def fbm(P, seed=0, oct=4, gain=.5):
    """三维平滑噪声叠几层，-1..1。"""
    P = np.ascontiguousarray(P, np.float64); out = np.empty(P.shape[:-1], np.float32); _lib().fbm3(P.ctypes.data_as(C.c_void_p), C.c_long(out.size), C.c_long(int(seed)), int(oct), C.c_double(gain), out.ctypes.data_as(C.c_void_p)); return out.astype(float)
def noise3(P, seed=0): return fbm(P, seed, 1)


class M:
    """攒面用。q 四边面、t 三角面；c 每点的深浅系数（1 = 材质原色）。"""
    def __init__(s): s.V = []; s.Q = []; s.T = []; s.C = []; s.n = 0
    def add(s, V, F, c=1.0, xf=None):
        V = np.asarray(V, float).reshape(-1, 3); V = xf(V) if xf is not None else V; F = np.asarray(F, int); (s.Q if F.shape[1] == 4 else s.T).append(F + s.n); s.V.append(V); s.C.append(np.broadcast_to(np.asarray(c, float), (len(V),)).copy()); s.n += len(V); return s
    def put(s, m, xf=None, c=1.0):
        V, Q, T, K = m.arrays(); flip = False
        if xf is not None: e = xf(np.vstack([np.zeros(3), np.eye(3)])); flip = np.linalg.det(e[1:] - e[0]) < 0; V = xf(V)
        if len(Q): s.Q.append((Q[:, ::-1] if flip else Q) + s.n)
        if len(T): s.T.append((T[:, ::-1] if flip else T) + s.n)
        s.V.append(V); s.C.append(K * c); s.n += len(V); return s
    def arrays(s): return (np.vstack(s.V) if s.V else np.zeros((0, 3)), np.vstack(s.Q) if s.Q else np.zeros((0, 4), int), np.vstack(s.T) if s.T else np.zeros((0, 3), int), np.concatenate(s.C) if s.C else np.zeros(0))
    def tris(s): V, Q, T, K = s.arrays(); return V, np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int32), K
    def __len__(s): return sum(len(t) for t in s.T) + 2 * sum(len(q) for q in s.Q)
def move(d, s=1.0, rz=0.0, rx=0.0, ry=0.0):
    c, k = math.cos(rz), math.sin(rz); R = np.array([[c, -k, 0], [k, c, 0], [0, 0, 1.0]]); c, k = math.cos(rx), math.sin(rx); R = R @ np.array([[1, 0, 0], [0, c, -k], [0, k, c]]); c, k = math.cos(ry), math.sin(ry); R = R @ np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]])
    d = np.asarray(d, float); s = np.asarray(s, float); return lambda V: (np.asarray(V, float) * s) @ R.T + d


def lathe(prof, n=24, phase=0.0, caps=True):
    """prof: (r,z) 从下到上；n 边。"""
    prof = np.asarray(prof, float); k = len(prof); a = np.arange(n) * 2 * np.pi / n + phase; V = np.stack([prof[:, 0:1] * np.cos(a), prof[:, 0:1] * np.sin(a), np.repeat(prof[:, 1:2], n, 1)], -1).reshape(-1, 3); i = np.arange(k - 1)[:, None]; j = np.arange(n)[None]; j2 = (j + 1) % n; g = M().add(V, np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4))
    for r, rev in ((0, True), (k - 1, False)) if caps else ():
        if prof[r, 0] > 1e-4: W = np.vstack([V[r * n:(r + 1) * n], [0, 0, prof[r, 1]]]); T = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); g.add(W, T[:, ::-1] if rev else T)
    return g
def grid(X, c=1.0): X = np.asarray(X, float); a, b = X.shape[:2]; i = np.arange(a - 1)[:, None]; j = np.arange(b - 1)[None]; return M().add(X.reshape(-1, 3), np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], -1).reshape(-1, 4), c)
def box(lo, hi): lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); x = np.stack([lo, hi]); return M().add(np.array([[x[i, 0], x[j, 1], x[k, 2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


def tri2d(outline, holes=(), area=None):
    import triangle          # 和 bpy 不能在同一个进程里
    V, S, H, n = [], [], [], 0
    for k, L in enumerate([outline, *holes]): L = np.asarray(L, float); m = len(L); S.append(np.stack([np.arange(m), (np.arange(m) + 1) % m], 1) + n); n += m; V.append(L); H += [L.mean(0)] if k else []
    d = dict(vertices=np.vstack(V), segments=np.vstack(S)); d.update(holes=np.array(H)) if H else None; r = triangle.triangulate(d, 'p' + (f'qa{area:.5f}' if area else '')); return r['vertices'], r['triangles']
def plate(outline, holes=(), th=.4, back=False, area=None):
    """开了洞的板：在 (x,z) 平面里，正面朝 -y，厚度往 +y。洞口的侧面都有。"""
    V, T = tri2d(outline, holes, area); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); T = np.where((s < 0)[:, None], T[:, ::-1], T); g = M().add(np.c_[V[:, 0], 0 * V[:, 0], V[:, 1]], T)
    if back: g.add(np.c_[V[:, 0], 0 * V[:, 0] + th, V[:, 1]], T[:, ::-1])
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, ix, cnt = np.unique(np.sort(E, 1), axis=0, return_index=True, return_counts=True); P = V[E[ix[cnt == 1]]]; k = len(P); o = np.zeros(k); W = np.vstack([np.c_[P[:, 0, 0], o, P[:, 0, 1]], np.c_[P[:, 1, 0], o, P[:, 1, 1]], np.c_[P[:, 1, 0], o + th, P[:, 1, 1]], np.c_[P[:, 0, 0], o + th, P[:, 0, 1]]]); i = np.arange(k); return g.add(W, np.stack([i, i + 3 * k, i + 2 * k, i + k], 1))


def normals(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); o = np.stack([sum(np.bincount(F[:, j], n[:, i], len(V)) for j in range(3)) for i in range(3)], 1); return unit(o)
def slim(V, F, n, agg=5):
    """减到 n 个三角。返回 (点, 三角, 每个点原来离哪个点最近)。"""
    import fast_simplification as fs
    from scipy.spatial import cKDTree
    F = np.asarray(F, np.int32); a, b = fs.simplify(np.asarray(V, np.float32), F, max(0.0, 1 - n / len(F)), agg=agg); e = np.linalg.norm(np.cross(a[b[:, 1]] - a[b[:, 0]], a[b[:, 2]] - a[b[:, 0]]), axis=1) > 1e-9; b = b[e]; b = b[np.unique(np.sort(b, 1), axis=0, return_index=True)[1]]; u, b = np.unique(b, return_inverse=True); a = a[u]; return a.astype(float), b.reshape(-1, 3).astype(np.int32), cKDTree(V).query(a, workers=-1)[1]
def lumps(V, F):
    """每个三角属于第几小块：挨着的点并到一起再数。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    w = np.unique(np.round(np.asarray(V) / 2e-3).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[F]; l = connected_components(coo_matrix((np.ones(2 * len(w)), (np.r_[w[:, 0], w[:, 1]], np.r_[w[:, 1], w[:, 2]])), shape=(w.max() + 1,) * 2), directed=False)[1][w[:, 0]]; return np.unique(l, return_inverse=True)[1].ravel()
def volumes(V, F, l): T = np.asarray(V, float)[F]; m = l.max() + 1; c = np.stack([np.bincount(l, T.mean(1)[:, i], m) for i in range(3)], 1) / np.bincount(l, minlength=m)[:, None]; X = T - c[l][:, None]; return np.bincount(l, (X[:, 0] * np.cross(X[:, 1], X[:, 2])).sum(1), m)
def outward(V, F): l = lumps(V, F); F = np.array(F); b = (volumes(V, F, l) < 0)[l]; F[b] = F[b][:, ::-1]; return F
def save(path, parts):
    """{名字: M 或 (点, 三角, 深浅, 法线或 None)} → npz。"""
    o = {}
    for n, m in parts.items():
        V, F, K, N = (*m.tris(), None) if isinstance(m, M) else m; F = outward(V, F) if isinstance(m, M) else F; o.update({f'{n}|V': np.asarray(V, np.float32), f'{n}|F': np.asarray(F, np.int32), f'{n}|C': np.asarray(K, np.float32)}); N is None or o.update({f'{n}|N': np.asarray(N, np.float32)})
    np.savez(path, **o); print(path.split('/')[-1], {n.split('|')[0]: len(o[n]) for n in o if n.endswith('|F')}, '共', sum(len(o[n]) for n in o if n.endswith('|F')), flush=True)
def load(path): Z = np.load(path); return {n[:-2]: (Z[n], Z[n[:-1] + 'F'], Z[n[:-1] + 'C'], Z[n[:-1] + 'N'] if n[:-1] + 'N' in Z else None) for n in Z.files if n.endswith('|V')}
