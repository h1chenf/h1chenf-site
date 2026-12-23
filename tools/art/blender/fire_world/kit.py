"""搭入火世界用的小工具：攒面、木条、车削、扫掠、石头、噪声、存取。攒面和噪声两样抄自 needle_lake/kit.py。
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
def ridge(P, seed=0, oct=4, gain=.5):
    """起棱的噪声，0..1，棱在 1。"""
    P = np.asarray(P, float); s = 0; w = 1; t = 0
    for k in range(oct): s = s + w * (1 - np.abs(fbm(P * 2.03 ** k, seed + 11 * k, 1))) ** 2; t += w; w *= gain
    return s / t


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
def frame(o, x, y, z): o, B = np.asarray(o, float), np.stack([x, y, z]).astype(float); return lambda V: np.asarray(V, float) @ B + o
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
def beam(a, b, up, w, t, seed=0, ch=.12, cut=None):
    """从 a 到 b 的木条：宽 w、厚 t（顺 up），棱上削掉一点。cut：两头各往里斜多少。"""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); d = d / L; up = unit(np.asarray(up, float) - np.dot(up, d) * d); sd = np.cross(d, up); k = ch * min(w, t); x, y = w / 2, t / 2
    P = np.array([(-x, -y + k), (-x, y - k), (-x + k, y), (x - k, y), (x, y - k), (x, -y + k), (x - k, -y), (-x + k, -y)]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(np.vstack([P, P[:1]]), axis=0).T))]; P9 = np.vstack([P, P[:1]]); X = np.stack([a + d * ((cut[0] * (P9[:, 0:1] / w + .5) if cut else 0)) + sd * P9[:, :1] + up * P9[:, 1:], b - d * ((cut[1] * (P9[:, 0:1] / w + .5) if cut else 0)) + sd * P9[:, :1] + up * P9[:, 1:]]); G = np.stack([np.stack([np.full(9, q), s, np.full(9, float(seed))], -1) for q in (0, L)]) + np.array([seed * 1.37 % 5, seed * .73 % 3, 0])
    g = grid(X, g=G); c = np.arange(8)
    for r, up_ in ((0, False), (1, True)): W = np.vstack([X[r, :8], X[r, :8].mean(0)]); T = np.stack([c, (c + 1) % 8, np.full(8, 8)], 1); g.add(W, T if up_ else T[:, ::-1], .8, np.c_[W @ sd, W @ up, np.full(9, seed)])
    return g
def tube(P, r, n=6, seed=0, caps=True, flat=1.0, up=(0, 0, 1)):
    """顺着一条线的管子；r 可以每点不同；flat 压扁多少。"""
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); T = unit(np.gradient(P, axis=0)); S = np.zeros_like(P); u = np.asarray(up, float); s = np.cross(T[0], u); s = s if np.linalg.norm(s) > 1e-3 else np.cross(T[0], [1, .2, 0])
    for i in range(len(P)): s = s - s @ T[i] * T[i]; s = unit(s); S[i] = s
    B = np.cross(S, T); a = np.arange(n + 1) * 2 * np.pi / n; X = P[:, None] + r[:, None, None] * (S[:, None] * np.cos(a)[None, :, None] + B[:, None] * (np.sin(a) * flat)[None, :, None]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; G = np.stack([np.repeat(l[:, None], n + 1, 1), a[None] * r[:, None], np.full(X.shape[:2], float(seed))], -1); g = grid(X, g=G); g.Q = [q[:, ::-1] for q in g.Q]
    if caps:
        for q, up_ in ((0, False), (len(P) - 1, True)):
            if r[q] > 1e-4: W = np.vstack([X[q, :n], P[q]]); T_ = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); g.add(W, T_[:, ::-1] if up_ else T_, g=np.c_[W[:, :2] - P[q, :2], np.full(n + 1, seed)])
    return g
def ball(c, r, n=20, seed=0): a = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1); g = lathe(np.stack([np.cos(a) * r, np.sin(a) * r], 1), n, seed=seed, caps=False); o = M().put(g, move(c)); return o
def box(lo, hi, g=None): lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); x = np.stack([lo, hi]); return M().add(np.array([[x[i, 0], x[j, 1], x[k, 2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)]), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]], g=g)
def sweep(prof, a, b, inn, up=(0, 0, 1), seed=0, mitre=(0.0, 0.0), n=1, caps=True):
    """线脚：断面 prof（往里、往上）从 a 拉到 b。mitre：两头每往里 1 米缩多少（1 = 45 度对角）。inn：往里的方向。"""
    a, b, inn, up = (np.asarray(v, float) for v in (a, b, inn, up)); prof = np.asarray(prof, float); d = b - a; L = np.linalg.norm(d); d = d / L; t = np.linspace(0, 1, n + 1); l = np.r_[0, np.cumsum(np.hypot(*np.diff(prof, axis=0).T))]; s0 = prof[:, 0] * mitre[0]; s1 = L - prof[:, 0] * mitre[1]; S = s0[None] * (1 - t[:, None]) + s1[None] * t[:, None]; X = a + S[..., None] * d + prof[None, :, :1] * inn + prof[None, :, 1:] * up; G = np.stack([S + seed * 1.37 % 5, np.repeat(l[None], n + 1, 0) + seed * .73 % 3, np.full(S.shape, float(seed))], -1); g = grid(X, g=G)
    if np.dot(np.cross(d, inn), up) < 0: g.Q = [q[:, ::-1] for q in g.Q]
    if caps:
        for q, sg in ((0, 1), (n, -1)): m = len(prof); W = np.vstack([X[q], X[q].mean(0)]); T = np.stack([np.arange(m), (np.arange(m) + 1) % m, np.full(m, m)], 1); fl = np.dot(np.cross(d, inn), up) * sg > 0; g.add(W, T[:, ::-1] if fl else T, .75, np.c_[prof[:, 0].tolist() + [prof[:, 0].mean()], prof[:, 1].tolist() + [prof[:, 1].mean()], np.full(m + 1, seed)])
    return g


def rock(seed, size=(1, 1, 1), cuts=11, flat=.0, div=2, rough=.03):
    """一块断石：一个盒子被几刀斜着切，切面是平的，再细分几遍、面上抖一点。中心在原点，C 里 0 = 在棱上。"""
    from scipy.spatial import ConvexHull, HalfspaceIntersection
    q = rng(seed); n = unit(q.normal(size=(cuts, 3)) + [0, 0, flat]); d = q.uniform(.55, .95, cuts); H = np.vstack([np.c_[n, -d], np.c_[np.vstack([np.eye(3), -np.eye(3)]), -np.ones(6)]]); P = HalfspaceIntersection(H, np.zeros(3)).intersections; P = P[np.unique(np.round(P, 4), axis=0, return_index=True)[1]]; h = ConvexHull(P); F = h.simplices.copy(); c = P.mean(0); w = np.einsum('ij,ij->i', np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), P[F].mean(1) - c) < 0; F[w] = F[w][:, ::-1]
    V, F = P, F; lab = np.unique(np.round(h.equations, 3), axis=0, return_inverse=True)[1].ravel()          # 同一刀切出来的三角算一个面
    for _ in range(div):
        E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); u, k = np.unique(E, axis=0, return_inverse=True); k = k.ravel(); m = len(F); W = (V[u[:, 0]] + V[u[:, 1]]) / 2; a, b, c_ = (k[i * m:(i + 1) * m] + len(V) for i in range(3)); F = np.vstack([np.stack([F[:, 0], a, c_], 1), np.stack([a, F[:, 1], b], 1), np.stack([c_, b, F[:, 2]], 1), np.stack([a, b, c_], 1)]); V = np.vstack([V, W]); lab = np.tile(lab, 4)
    cnt = np.zeros(len(V)); s = np.unique(np.c_[F.ravel(), np.repeat(lab, 3)], axis=0); np.add.at(cnt, s[:, 0], 1); edge = cnt > 1; V = V + unit(V) * (fbm(V * 1.7 + seed, seed, 3) * rough * np.where(edge, 1.6, 1.0))[:, None]
    return M().add(V * np.asarray(size, float), F, np.where(edge, 0.0, 1.0))
def heights(X, Y, Z, c=1.0): return grid(np.stack([X, Y, Z], -1), c)


def normals(V, F): n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return unit(np.stack([sum(np.bincount(F[:, j], n[:, i], len(V)) for j in range(3)) for i in range(3)], 1))
def save(path, parts):
    """{名字: M} → npz。"""
    o = {}
    for n, m in parts.items():
        if m.n: V, F, K, G = m.tris(); o.update({f'{n}|V': V.astype(np.float32), f'{n}|F': F, f'{n}|C': K.astype(np.float32), f'{n}|G': G.astype(np.float32)})
    np.savez(path, **o); print(path.split('/')[-1], {n.split('|')[0]: len(o[n]) for n in o if n.endswith('|F')}, '共', sum(len(o[n]) for n in o if n.endswith('|F')), flush=True)
def load(path): Z = np.load(path); return {n[:-2]: tuple(Z[n[:-1] + q] for q in 'VFCG') for n in Z.files if n.endswith('|V')}
