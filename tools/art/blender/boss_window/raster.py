"""软光栅（numba）：把网格画进贴图画布，或者按正、侧、背三个方向看过去，记下每个像素落在哪一片、哪一点。"""
import numpy as np, numba as nb

@nb.njit(cache=True, fastmath=True)
def _uv(U, F, A, out, tid, eps):
    h, w, k = out.shape
    for t in range(len(F)):
        a, b, c = F[t]; ax, ay, bx, by, cx, cy = U[a, 0], U[a, 1], U[b, 0], U[b, 1], U[c, 0], U[c, 1]
        D = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(D) < 1e-9: continue
        x0 = max(int(np.floor(min(ax, bx, cx)-.5)), 0); x1 = min(int(np.ceil(max(ax, bx, cx)+.5)), w-1); y0 = max(int(np.floor(min(ay, by, cy)-.5)), 0); y1 = min(int(np.ceil(max(ay, by, cy)+.5)), h-1); iD = 1/D
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))*iD; q = ((bx-ax)*(y-ay)-(x-ax)*(by-ay))*iD; u = 1-v-q
                if u < -eps or v < -eps or q < -eps: continue
                if tid[y, x] >= 0 and (u < 0 or v < 0 or q < 0): continue
                tid[y, x] = t
                for i in range(k): out[y, x, i] = u*A[a, i]+v*A[b, i]+q*A[c, i]
def uv(U, F, A, h, w, eps=1e-4):
    """U：每个点在画布上的像素坐标（像素中心为整数）；A：每个点的属性。返回 (h,w,k) 和三角号（-1 为空）。"""
    A = np.ascontiguousarray(A, np.float32); A = A[:, None] if A.ndim == 1 else A; out = np.zeros((h, w, A.shape[1]), np.float32); tid = np.full((h, w), -1, np.int32)
    _uv(np.ascontiguousarray(U, np.float64), np.ascontiguousarray(F, np.int64), A, out, tid, eps); return out, tid

@nb.njit(cache=True, fastmath=True)
def _z(S, F, Z, T, B, base, cull):
    h, w = Z.shape
    for t in range(len(F)):
        a, b, c = F[t]; ax, ay, az, bx, by, bz, cx, cy, cz = S[a, 0], S[a, 1], S[a, 2], S[b, 0], S[b, 1], S[b, 2], S[c, 0], S[c, 1], S[c, 2]
        D = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(D) < 1e-9: continue
        if cull and D > 0: continue
        x0 = max(int(np.ceil(min(ax, bx, cx))), 0); x1 = min(int(np.floor(max(ax, bx, cx))), w-1); y0 = max(int(np.ceil(min(ay, by, cy))), 0); y1 = min(int(np.floor(max(ay, by, cy))), h-1); iD = 1/D
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                v = ((x-ax)*(cy-ay)-(cx-ax)*(y-ay))*iD; q = ((bx-ax)*(y-ay)-(x-ax)*(by-ay))*iD
                if v < 0 or q < 0 or v+q > 1: continue
                z = az+v*(bz-az)+q*(cz-az)
                if z < Z[y, x]: Z[y, x] = z; T[y, x] = base+t; B[y, x, 0] = v; B[y, x, 1] = q
class ZBuf:
    """正交相机的深度图。画布像素 (x,y) 由调用者给；z 越小越近。"""
    def __init__(s, h, w): s.Z = np.full((h, w), np.inf, np.float32); s.T = np.full((h, w), -1, np.int64); s.B = np.zeros((h, w, 2), np.float32); s.n = 0; s.parts = []
    def add(s, S, F, tag=None, cull=False):
        F = np.ascontiguousarray(F, np.int64); _z(np.ascontiguousarray(S, np.float64), F, s.Z, s.T, s.B, s.n, cull); s.parts.append((s.n, F, tag)); s.n += len(F)
    def pixels(s, k):
        """第 k 件可见的像素：(y, x), 三个顶点号, 三个重心权。"""
        if getattr(s, '_n', None) != s.n:      # 全图只扫一遍，按件分好
            y, x = np.nonzero(s.T >= 0); t = s.T[y, x]; o = np.argsort(t, kind='stable'); s._y, s._x, s._t, s._n = y[o], x[o], t[o], s.n
        n0, F, _ = s.parts[k]; a, b = np.searchsorted(s._t, [n0, n0+len(F)]); y, x, t = s._y[a:b], s._x[a:b], s._t[a:b]-n0; b = s.B[y, x]; return (y, x), F[t], np.stack([1-b[:, 0]-b[:, 1], b[:, 0], b[:, 1]], 1)

@nb.njit(cache=True, fastmath=True, parallel=True)
def bilin(I, X, Y):
    """双线性取样，I (h,w,k)，超界夹到边。"""
    h, w, k = I.shape; n = len(X); O = np.zeros((n, k), np.float32)
    for i in nb.prange(n):
        x = min(max(X[i], 0.0), w-1.001); y = min(max(Y[i], 0.0), h-1.001); a = int(x); b = int(y); f = x-a; g = y-b
        for j in range(k): O[i, j] = (I[b, a, j]*(1-f)+I[b, a+1, j]*f)*(1-g)+(I[b+1, a, j]*(1-f)+I[b+1, a+1, j]*f)*g
    return O
def sample(I, X, Y):
    I = np.ascontiguousarray(I, np.float32); one = I.ndim == 2; X = np.asarray(X, np.float64); sh = X.shape; r = bilin(I[..., None] if one else I, X.ravel(), np.asarray(Y, np.float64).ravel()); return r.reshape(sh) if one else r.reshape(*sh, I.shape[2])
@nb.njit(cache=True, fastmath=True)
def drop(sky, bot, top, H):
    """俄罗斯方块：找一个横向位置，落下去顶最低、底下空得最少。"""
    W = len(sky); w = len(bot); best = 1e18; bx = -1; by = 0
    for x in range(W-w+1):
        y = 0
        for c in range(w):
            if top[c] > 0 and sky[x+c]-bot[c] > y: y = sky[x+c]-bot[c]
        if y+H > best: continue
        waste = 0; t = 0
        for c in range(w):
            if top[c] > 0: waste += y+bot[c]-sky[x+c]; t = max(t, y+top[c])
        s = t+.9*waste/w
        if s < best: best = s; bx = x; by = y
    return best, bx, by
