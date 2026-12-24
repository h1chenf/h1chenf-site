"""搭入火世界用的小工具：攒面、车削、噪声、存取。攒面和噪声两样抄自 needle_lake/kit.py。
每个点除了位置，还带 C（缝里的深浅，1 = 材质原色）和 G（木纹坐标：顺纹、横纹、第几块料），材质靠 G 画木纹。"""
import ctypes as ct, math, os, subprocess, numpy as np
A = lambda *a: np.array(a, float)
def rng(s): return np.random.default_rng(s)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
_so = None
def _lib():
    global _so
    if _so is None:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'noise.c'); so = os.path.expanduser('~/.cache/taper_noise.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _so = ct.CDLL(so)
    return _so
def fbm(P, seed=0, oct=4, gain=.5):
    """三维平滑噪声叠几层，-1..1。"""
    P = np.ascontiguousarray(P, np.float64); out = np.empty(P.shape[:-1], np.float32); _lib().fbm3(P.ctypes.data_as(ct.c_void_p), ct.c_long(out.size), ct.c_long(int(seed)), int(oct), ct.c_double(gain), out.ctypes.data_as(ct.c_void_p)); return out.astype(float)
def noise1w(x, seed=0):
    """一维平滑噪声，-1..1。"""
    x = np.asarray(x, float); return fbm(np.stack([x, 0 * x + .37, 0 * x + seed * 1.7], -1), seed, 2)
class M:
    """攒面用。q 四边面、t 三角面。"""
    def __init__(s): s.V = []; s.Q = []; s.T = []; s.C = []; s.G = []; s.n = 0
    def add(s, V, F, c=1.0, g=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, int); (s.Q if F.shape[1] == 4 else s.T).append(F + s.n); s.V.append(V); s.C.append(np.broadcast_to(np.asarray(c, float), (len(V),)).copy()); s.G.append(V.copy() if g is None else np.broadcast_to(np.asarray(g, float), V.shape).copy()); s.n += len(V); return s
    def put(s, m, xf=None, c=1.0):
        if not m.n: return s
        V, Q, T, K, G = m.arrays(); flip = False
        if xf is not None: e = xf(np.vstack([np.zeros(3), np.eye(3)])); flip = np.linalg.det(e[1:] - e[0]) < 0; V = xf(V)
        if len(Q): s.Q.append((Q[:, ::-1] if flip else Q) + s.n)
        if len(T): s.T.append((T[:, ::-1] if flip else T) + s.n)
        s.V.append(V); s.C.append(K * c); s.G.append(G); s.n += len(V); return s
    def arrays(s): j = lambda L, k, t=float: np.vstack(L) if L else np.zeros((0, k), t); return j(s.V, 3), j(s.Q, 4, int), j(s.T, 3, int), np.concatenate(s.C) if s.C else np.zeros(0), j(s.G, 3)
    def tris(s): V, Q, T, K, G = s.arrays(); return V, np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int32), K, G
    def shift(s, k): s.G = [g + np.array([k * 3.7, k * 1.9, 0]) for g in s.G]; return s
    def __len__(s): return sum(len(t) for t in s.T) + 2 * sum(len(q) for q in s.Q)
def move(d, s=1.0, rz=0.0, rx=0.0, ry=0.0):
    c, k = math.cos(rz), math.sin(rz); R = np.array([[c, -k, 0], [k, c, 0], [0, 0, 1.0]]); c, k = math.cos(rx), math.sin(rx); R = R @ np.array([[1, 0, 0], [0, c, -k], [0, k, c]]); c, k = math.cos(ry), math.sin(ry); R = R @ np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]])
    d = np.asarray(d, float); s = np.asarray(s, float); return lambda V: (np.asarray(V, float) * s) @ R.T + d


def grid(X, c=1.0, g=None): X = np.asarray(X, float); a, b = X.shape[:2]; i = np.arange(a - 1)[:, None]; j = np.arange(b - 1)[None]; return M().add(X.reshape(-1, 3), np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], -1).reshape(-1, 4), np.asarray(c).ravel() if np.ndim(c) else c, None if g is None else np.asarray(g, float).reshape(-1, 3))
def lathe(prof, n=24, flute=None, seed=0, caps=True, arc=None):
    """prof: (r, z) 从下到上；flute(z, 角) 乘在半径上；arc=(从, 到) 只转一段。木纹顺着 z。"""
    prof = np.asarray(prof, float); a = np.linspace(*arc, n + 1) if arc else np.arange(n + 1) * 2 * np.pi / n; R = prof[:, :1] * (flute(prof[:, 1:2], a[None]) if flute else np.ones((1, n + 1))); X = np.stack([R * np.cos(a), R * np.sin(a), np.repeat(prof[:, 1:2], n + 1, 1)], -1); G = np.stack([X[..., 2], a[None] * prof[:, 0].max() + 0 * R, 0 * R + seed], -1)
    g = grid(X, g=G)
    if caps and not arc:
        for r, up in ((0, False), (len(prof) - 1, True)):
            if prof[r, 0] > 1e-4: W = np.vstack([X[r, :n], [0, 0, prof[r, 1]]]); T = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); g.add(W, T if up else T[:, ::-1], g=np.c_[W[:, :2], np.full(n + 1, seed)])
    return g
def ball(c, r, n=20, seed=0): a = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1); g = lathe(np.stack([np.cos(a) * r, np.sin(a) * r], 1), n, seed=seed, caps=False); o = M().put(g, move(c)); return o
def box(lo, hi, g=None): lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); x = np.stack([lo, hi]); return M().add(np.array([[x[i, 0], x[j, 1], x[k, 2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], g=g)
def normals(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return unit(np.stack([sum(np.bincount(F[:, j], n[:, i], len(V)) for j in range(3)) for i in range(3)], 1))
def save(path, parts):
    """{名字: M} → npz。"""
    o = {}
    for n, m in parts.items():
        if m.n: V, F, K, G = m.tris(); o.update({f'{n}|V': V.astype(np.float32), f'{n}|F': F, f'{n}|C': K.astype(np.float32), f'{n}|G': G.astype(np.float32)})
    np.savez(path, **o); print(path.split('/')[-1], {n.split('|')[0]: len(o[n]) for n in o if n.endswith('|F')}, '共', sum(len(o[n]) for n in o if n.endswith('|F')), flush=True)
def load(path): Z = np.load(path); return {n[:-2]: tuple(Z[n[:-1] + q] for q in 'VFCG') for n in Z.files if n.endswith('|V')}
