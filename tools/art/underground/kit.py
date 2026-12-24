"""几间地底场景共用的小工具。攒面、车削、噪声、减面这些沿用黑湖那间的 kit.py，这里再加几样。"""
import importlib.util, math, os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); _lake = os.path.join(HERE, '..', 'blender', 'needle_lake'); sys.path.append(_lake)
_s = importlib.util.spec_from_file_location('lake_kit', os.path.join(_lake, 'kit.py')); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
globals().update({n: v for n, v in vars(_m).items() if not n.startswith('__')})


def spline(K, n=40, closed=False):
    """过这些点的光滑线（按弦长取参数的三次样条）。"""
    from scipy.interpolate import CubicSpline
    K = np.asarray(K, float); K = np.vstack([K, K[:1]]) if closed else K; t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(K, axis=0), axis=1)) + 1e-9)]; return CubicSpline(t, K, bc_type='periodic' if closed else 'not-a-knot' if len(K) > 3 else 'natural')(np.linspace(0, t[-1], n * (len(K) - 1) + 1))
def even(P, step):
    """沿线每隔差不多 step 米取一点。返回 (点, 走了几米)。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(2, round(s[-1] / step) + 1)); return np.stack([np.interp(e, s, P[:, i]) for i in range(P.shape[1])], -1), e


def block(lo, hi, e=.02):
    """倒了边的方块。"""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); c, h = (lo + hi) / 2, (hi - lo) / 2; e = min(e, h.min() * .45); V, F = [], []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1): q = np.zeros((4, 3)); q[:, a] = s * h[a]; q[:, b] = np.array([-1, 1, 1, -1]) * (h[b] - e) * s; q[:, d] = np.array([-1, -1, 1, 1]) * (h[d] - e); F.append(np.arange(4) + len(V) * 4); V.append(q)
    V = np.concatenate(V); g = M().add(V + c, F); K = {}
    for i, s in enumerate(np.sign(V)): K.setdefault(tuple(s.astype(int)), []).append(i)
    for a in range(3):          # 十二条棱
        b, d = (a + 1) % 3, (a + 2) % 3
        for sb in (-1, 1):
            for sd in (-1, 1): I = np.eye(3, dtype=int); q = [min(K[tuple(I[a] * sa + I[b] * sb + I[d] * sd)], key=lambda i: -abs(V[i, m])) for sa in (-1, 1) for m in (b, d)]; q = [q[0], q[1], q[3], q[2]]; n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]); o = np.zeros(3); o[b], o[d] = sb, sd; g.add(V[q] + c, [[0, 1, 2, 3] if n @ o > 0 else [3, 2, 1, 0]])
    for s, q in K.items(): n = np.cross(V[q[1]] - V[q[0]], V[q[2]] - V[q[0]]); g.add(V[q] + c, [[0, 1, 2] if n @ np.array(s) > 0 else [2, 1, 0]])
    return g


def crag(seed, size, tris=170, rough=1.0):
    """一块嶙峋的石头：圆球按噪声、劈面推出高低，再并掉平的地方。size：三个方向的半径。底是平的，脚在原点往下一点。"""
    n, m = 26, 34; t = np.linspace(.02, np.pi - .02, n); a = np.linspace(0, 2 * np.pi, m + 1); T, P = np.meshgrid(t[::-1], a, indexing='ij'); d = np.stack([np.sin(T) * np.cos(P), np.sin(T) * np.sin(P), np.cos(T)], -1); g = rng(seed); q = d * np.asarray(size, float) / min(size); r = 1 + rough * (.30 * fbm(q * .9 + 9, seed, 3) + .10 * fbm(q * 3.1, seed + 1, 2)); D = unit(g.normal(0, 1, (40, 3))); h = g.uniform(.60, 1.05, 40); k_ = (d @ D.T); r = np.minimum(r, np.where(k_ > .15, h / np.maximum(k_, .15), 9.0).min(-1) * (1 + .05 * fbm(q * 2.2, seed + 2, 2)))          # 拿一堆斜面切它
    V = d * r[..., None] * np.asarray(size, float); V[:, -1] = V[:, 0]; V[..., 2] = np.maximum(V[..., 2], -.35 * size[2]); g_ = grid(V); W, F, _ = g_.tris(); W, F, _ = slim(W, F, tris, agg=3); return M().add(W, F)


def join(L):
    """[(点, 面, 深浅)...] 并成一份。"""
    V, F, C, c = [], [], [], 0
    for v, f, q in L: V.append(np.asarray(v, float)); F.append(np.asarray(f, np.int64)); C.append(np.broadcast_to(np.asarray(q, float), (len(v),))); F[-1] = F[-1] + c; c += len(v)
    return np.vstack(V), np.vstack(F), np.concatenate(C)


def nets(D):
    """一块格子里的距离（负的在里头）→ 沿着 0 的地方蒙一层面。返回 (点，按第几格算, 三角)。"""
    S = D < 0; n = np.array(D.shape); c = sum(S[tuple(slice(a, m - 1 + a) for a, m in zip(q, n))].astype(np.int8) for q in np.ndindex(2, 2, 2)); hit = (c > 0) & (c < 8); I = np.argwhere(hit); at = np.full(hit.shape, -1); at[hit] = np.arange(len(I)); P, W = np.zeros((len(I), 3)), np.zeros(len(I)); E = np.eye(3, dtype=int); F = []
    for x in range(3):          # 每格十二条边，穿过去的地方取平均
        u, v = (x + 1) % 3, (x + 2) % 3
        for a, b in np.ndindex(2, 2): q = I + a * E[u] + b * E[v]; p0, p1 = D[tuple(q.T)], D[tuple((q + E[x]).T)]; w = (p0 < 0) != (p1 < 0); P[w] += (a * E[u] + b * E[v]) + np.divide(p0, p0 - p1, where=w, out=np.zeros(len(I)))[w, None] * E[x]; W += w
        A_, B_ = S.take(range(n[x] - 1), x), S.take(range(1, n[x]), x); J = np.argwhere(A_ != B_); J = J[(J[:, u] > 0) & (J[:, v] > 0) & (J[:, u] < n[u] - 1) & (J[:, v] < n[v] - 1)]; q = np.stack([at[tuple((J - a * E[u] - b * E[v]).T)] for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1); f = A_[tuple(J.T)]; q[~f] = q[~f][:, ::-1]; F += [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    return I + P / W[:, None], np.concatenate(F)
def melt(D, at, d, k):
    """往距离场 D 的 at 那一块里并进一样东西 d，接的地方化开 k 米。"""
    q = D[at]; h = np.clip(k - np.abs(q - d), 0, None) / k; D[at] = np.minimum(q, d) - h * h * k * .25
def ridges(P, seed, size=1.0, long=3.0, lean=(0, 0, 1)):
    """石壁上一道道脊和沟：0 是脊，-1 是沟底；脊窄、沟宽，大的当中套着小的。size：隔几米一道；long：顺着 lean 那个方向拉长几倍。"""
    a = unit(np.array(lean, float)); t = P @ a; q = (P - t[:, None] * a) / size + a * (t / (size * long))[:, None]; q = q + .30 * np.stack([fbm(q * .8 + 17 * i, seed + i, 2) for i in range(3)], -1); f = lambda w, n: np.clip(np.abs(fbm(q * w + 5 * n, seed + 5 + n, 2)) * 3.0, 0, 1) ** .62; return -(.70 * f(1.0, 0) + .30 * f(2.4, 1))
