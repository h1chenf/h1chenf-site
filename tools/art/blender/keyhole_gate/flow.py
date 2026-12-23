"""一缸蜡：先把石头和一支支大蜡烛放进格子里，再从烛口、柱头、门脚一股股往外倒，倒完出网格。
蜡怎么走在 flow.c 里：贴着面往下爬，立面上收细，平面上摊开，出了檐就挂下来或掉到下一层接着走；后倒的顺着先凝住的沟走，自己并成绺。
所以不用一根根去摆淌痕，只管从哪儿倒、倒多少。单位米。"""
import ctypes as C, math, os, subprocess, numpy as np
import kit as k
from kit import A, M, rng, ss, noise1
HERE = os.path.dirname(os.path.abspath(__file__)); BIG = 1e3; TAU = 2 * math.pi
KEYS = ('x', 'y', 'z', 'r', 'L', 'k', 'seed', 'dx', 'dy', 'dz', 'wob', 'flat', 'hang', 'bx', 'by', 'neck', 'tip', 'wide')        # 一股蜡的各项，顺序和 flow.c 的 SRC 一致
_L = None


def _lib():
    global _L
    if _L is None:
        src, so = os.path.join(HERE, 'flow.c'), os.path.expanduser('~/.cache/taper_flow.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _L = C.CDLL(so)
    return _L
def _p(a): return a.ctypes.data_as(C.c_void_p)


def smin(a, b, q): h = np.maximum(q - np.abs(a - b), 0); return np.minimum(a, b) - h * h / (4 * q)
def smax(a, b, q): return -smin(-a, -b, q)

class Vat:
    def __init__(s, lo, hi, h=.03):
        s.lo, s.h = np.array(lo, float), h; s.n = np.ceil((np.array(hi, float) - s.lo) / h).astype(int) + 1; s.W = np.full(s.n[::-1], BIG, np.float32); s.S = s.W.copy(); s.R = s.W.copy(); s.dim = np.array(s.n, np.int32); s.org = np.array([*s.lo, h], np.float32)
    def _at(s, lo, hi, pad):
        """这一小块的格子：(切片, X, Y, Z)。"""
        a = np.clip(np.floor((np.array(lo, float) - pad - s.lo) / s.h).astype(int), 0, s.n); b = np.clip(np.ceil((np.array(hi, float) + pad - s.lo) / s.h).astype(int) + 1, 0, s.n); x, y, z = (np.float32(s.lo[i] + s.h * np.arange(a[i], b[i])) for i in range(3)); return (slice(a[2], b[2]), slice(a[1], b[1]), slice(a[0], b[0])), x[None, None], y[None, :, None], z[:, None, None]

    # ---------- 石头：不出网格，只让蜡知道该贴着哪儿走 ----------
    def _stone(s, sl, d): s.R[sl] = np.minimum(s.R[sl], d); s.S[sl] = np.minimum(s.S[sl], d); return s
    def box(s, lo, hi, r=.03):
        lo, hi = np.array(lo, float), np.array(hi, float); sl, X, Y, Z = s._at(lo, hi, .5); c, e = (lo + hi) / 2, (hi - lo) / 2 - r; q = [np.abs(v - c[i]) - e[i] for i, v in enumerate((X, Y, Z))]; m = [np.maximum(v, 0) for v in q]; return s._stone(sl, (np.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r).astype(np.float32))
    def lathe(s, x, y, prof, r=0.0):
        """车出来的石头（柱头、托座）：prof 半径、高，从下到上。"""
        P = np.array(prof, float); R = P[:, 0].max(); sl, X, Y, Z = s._at((x - R, y - R, P[:, 1].min()), (x + R, y + R, P[:, 1].max()), .5); rad = np.hypot(X - x, Y - y); z = Z.ravel(); q = np.linspace(0, float(rad.max()) + .01, int(rad.max() / s.h) + 2); T = table(P, q, z); i = np.clip(rad / (q[1] - q[0]), 0, len(q) - 1.001); j = i.astype(int); f = i - j; d = np.stack([T[:, a] for a in range(len(q))], 0); return s._stone(sl, (d[j[0], np.arange(len(z))[:, None, None]] * (1 - f) + d[np.minimum(j[0] + 1, len(q) - 1), np.arange(len(z))[:, None, None]] * f - r).astype(np.float32))
    def ground(s, fn):
        """高低起伏的地：fn(X, Y) 给出每处多高（台阶这种陡的也行，另外算横着离多远）。"""
        from scipy.ndimage import distance_transform_edt as edt
        x, y = (s.lo[i] + s.h * np.arange(s.n[i]) for i in (0, 1)); H = fn(*np.meshgrid(x, y)); z = (s.lo[2] + s.h * np.arange(s.n[2]))[:, None, None]; m = z < H[None]; d = (edt(~m) - edt(m)).astype(np.float32) * s.h; d = np.where(np.abs(d) < s.h * 1.5, np.clip(z - H[None], -s.h * 1.5, s.h * 1.5) * .5 + d * .5, d); s.R[:] = np.minimum(s.R, d); s.S[:] = np.minimum(s.S, d); return s
    def soften(s, w=.03):
        """石头的棱抹圆一点，蜡过沿的时候才不会断。"""
        from scipy.ndimage import gaussian_filter
        s.R = gaussian_filter(np.clip(s.R, -.5, .5), w / s.h, mode='nearest'); s.S = np.minimum(s.R, s.W); return s

    # ---------- 蜡 ----------
    def _wax(s, sl, d, q): s.W[sl] = smin(s.W[sl], d.astype(np.float32), q); s.S[sl] = np.minimum(s.S[sl], s.W[sl]); return s
    def candle(s, x, y, z0, r, h, seed=0, cap=.38, taper=.16, dish=.30, lean=(0, 0), q=.08, rough=.035, sag=.16, foot=.0):
        """一支粗蜡烛的身子：越往下越粗，肩是圆的，口沿烧塌得一边高一边低，当中一个窝。q：和挨着的蜡化开多少。"""
        c = np.array([x, y, z0, r, h, cap, taper, dish, *lean, q, rough, sag, foot, seed], np.float32); _lib().candle(_p(s.W), _p(s.S), _p(s.dim), _p(s.org), _p(c)); return s
    def slab(s, fn, lo, hi, q=.05):
        """盖着的一层蜡：fn(X, Y, Z) 给距离。"""
        sl, X, Y, Z = s._at(lo, hi, 0); return s._wax(sl, np.broadcast_to(fn(X, Y, Z), np.broadcast_shapes(X.shape, Y.shape, Z.shape)), q)
    def film(s, fn, w=.07):
        """一层贴着石头走的薄蜡，过棱的地方是圆的。fn(X, Y) 给出每处多厚（米），负的就是没有。"""
        from scipy.ndimage import gaussian_filter
        x, y = (s.lo[i] + s.h * np.arange(s.n[i]) for i in (0, 1)); D = gaussian_filter(np.clip(s.R, -.4, .4), w / s.h, mode='nearest') - np.float32(fn(*np.meshgrid(x, y)))[None]; s.W = smin(s.W, D, .05); s.S = np.minimum(s.S, s.W); return s
    def blobs(s, B): B = np.array(B, np.float32); _lib().blobs(_p(s.W), _p(s.S), _p(s.dim), _p(s.org), _p(B), len(B)); return s
    def pour(s, L):
        """倒一批。L：[dict(x, y, z, r, L, ...)...]，没写的用默认。返回每股停在哪、走了多远。"""
        D = dict(dx=0, dy=-1, dz=0, wob=.22, flat=.66, hang=.0, bx=0, by=0, neck=.36, tip=.26, wide=1.6, seed=0); src = np.array([[({**D, **q} | ({} if 'k' in q else {'k': q['r'] * .55}))[n] for n in KEYS] for q in L], np.float32).reshape(-1, len(KEYS)); end = np.zeros((len(src), 4), np.float32)
        if len(src): _lib().pour(_p(s.W), _p(s.S), _p(s.dim), _p(s.org), _p(src), len(src), _p(end))
        return end
    def lip(s, x, y, z, r, n, seed, L=(.5, 2.0), w=(.09, .16), face=None, spread=TAU, top=.62, **kw):
        """从一支烛的口沿往外倒 n 股。L 长短、w 半宽（米）。face：主要朝哪边倒（弧度），spread 张开多大。"""
        g = rng(seed * 31 + 7); o = []
        for i in range(n):
            a = (face if face is not None else g.uniform(0, TAU)) + spread * ((i + g.uniform(.1, .9)) / n - .5); q = r * top * g.uniform(.75, 1.05); w_ = g.uniform(*w); o.append(dict(x=x + q * math.cos(a), y=y + q * math.sin(a), z=z + w_ * .3, r=w_, L=q * 0 + r * (1 - top) + g.uniform(0, 1) ** 1.4 * (L[1] - L[0]) + L[0], dx=math.cos(a), dy=math.sin(a), seed=int(g.integers(1, 90000)), **kw))
        g.shuffle(o); return o

    def top(s, x, y):
        """(x, y) 这里最上面的面有多高。"""
        i, j = (int(np.clip(round((v - s.lo[a]) / s.h), 0, s.n[a] - 1)) for a, v in ((0, x), (1, y))); c = s.S[:, j, i]; q = np.flatnonzero(c < 0); q = q[-1] if len(q) else 0; return float(s.lo[2] + s.h * (q + (c[q] / (c[q] - c[q + 1]) if q + 1 < len(c) and c[q] < 0 else 0)))

    def foot(s, x, y, z0=0.0):
        """从 z0 往上数，头一层空着的地方有多高：头顶有蜡檐的时候用，top 会落到檐上去。"""
        i, j = (int(np.clip(round((v - s.lo[a]) / s.h), 0, s.n[a] - 1)) for a, v in ((0, x), (1, y))); c = s.S[:, j, i]; q = max(int((z0 - s.lo[2]) / s.h) - 1, 0); q += int(np.argmax(c[q:] > 0)); return float(s.lo[2] + s.h * (q - (c[q] / (c[q] - c[q - 1]) if q and c[q - 1] < 0 else 0)))

    # ---------- 出网格 ----------
    def mesh(s, keep=.35, blur=1, hide=True, loose=.40):
        """蜡的面。藏在石头里头的丢掉；keep：平的地方少用点面，只留几成；loose：比这小、又挨不着石头的碎块丢掉。"""
        from scipy.ndimage import convolve1d
        from skimage.measure import marching_cubes
        import fast_simplification as fs
        D = np.clip(s.W, -4 * s.h, 4 * s.h); D[0] = D[-1] = D[:, 0] = D[:, -1] = D[:, :, 0] = D[:, :, -1] = s.h                     # 缸边封上口
        for _ in range(blur):
            for a in range(3): D = convolve1d(D, np.float32([.25, .5, .25]), axis=a, mode='nearest')
        V, F, *_ = marching_cubes(D, 0.0, allow_degenerate=False); F = F.astype(np.int64); a, b, c = V[F[:2000, 0]], V[F[:2000, 1]], V[F[:2000, 2]]
        if hide: i = np.clip(np.round(V).astype(int), 0, np.array(s.R.shape) - 1); deep = s.R[i[:, 0], i[:, 1], i[:, 2]] < -1.6 * s.h; F = F[~deep[F].all(1)]
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), shape=(len(V),) * 2), directed=False)[1]; i = np.clip(np.round(V).astype(int), 0, np.array(s.R.shape) - 1); m = l.max() + 1; near = np.full(m, 9.); np.minimum.at(near, l, s.R[i[:, 0], i[:, 1], i[:, 2]]); size = np.zeros(m)
        for a in range(3): lo, hi = np.full(m, 1e9), np.full(m, -1e9); np.minimum.at(lo, l, V[:, a]); np.maximum.at(hi, l, V[:, a]); size = np.maximum(size, (hi - lo) * s.h)
        F = F[~((size < loose) & (near > .05))[l[F[:, 0]]]]                                                              # 挨不着石头的小碎块不要，会悬空
        u = np.zeros(len(V), bool); u[F] = True; n = np.cumsum(u) - 1; V, F = V[u][:, ::-1] * s.h + s.lo, n[F]
        if keep < 1: V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), 1 - keep)
        g = np.stack([np.clip(np.round((V[:, i] - s.lo[i]) / s.h).astype(int), 1, s.n[i] - 2) for i in range(3)], 1); T = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); j = np.clip(np.round((T - s.lo) / s.h).astype(int), 1, s.n - 2); G = np.stack([D[j[:, 2], j[:, 1], j[:, 0] + 1] - D[j[:, 2], j[:, 1], j[:, 0] - 1], D[j[:, 2], j[:, 1] + 1, j[:, 0]] - D[j[:, 2], j[:, 1] - 1, j[:, 0]], D[j[:, 2] + 1, j[:, 1], j[:, 0]] - D[j[:, 2] - 1, j[:, 1], j[:, 0]]], 1)
        if (N * G).sum(1).mean() < 0: F = F[:, ::-1]                                                                  # 面一律朝外
        return M().add(V, F)


def table(P, q, z):
    """轮廓绕轴转出来的东西，在 (半径 q, 高 z) 上离面多远。"""
    X, Z = np.meshgrid(q, z); d = np.full(X.shape, 1e9); L = np.vstack([[0, P[0, 1]], P, [0, P[-1, 1]]]); inn = np.zeros(X.shape, bool)
    for a, b in zip(L[:-1], L[1:]):
        e = b - a; t = np.clip(((X - a[0]) * e[0] + (Z - a[1]) * e[1]) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, np.hypot(X - a[0] - t * e[0], Z - a[1] - t * e[1]))
        if abs(e[1]) > 1e-9: c = ((a[1] > Z) != (b[1] > Z)) & (X < a[0] + (Z - a[1]) / e[1] * e[0]); inn ^= c
    return np.where(inn, -d, d)
