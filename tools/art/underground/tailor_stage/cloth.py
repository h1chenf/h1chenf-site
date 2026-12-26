"""会动的布：一块真的布，算它怎么垂、怎么收、怎么甩（cloth.c），一格一格存下来，游戏里照着放。
布都是一张张格子网：n 行 m 列；wrap 是首尾接成一圈的（裙摆，列数要是 4 的倍数）。撕掉的地方是没有点，边上的齿由着色器照每个点离撕口多远来画。"""
import ctypes as ct, os, subprocess, numpy as np
import plan as p
A = p.A; HOME = f'{p.WORK}/cloth'; os.makedirs(HOME, exist_ok=True); SO = f'{HOME}/cloth.so'; SRC = os.path.join(p.HERE, 'cloth.c')
f32 = lambda a: np.ascontiguousarray(a, np.float32); i32 = lambda a: np.ascontiguousarray(a, np.int32); ptr = lambda a: a.ctypes.data_as(ct.c_void_p)


class Set(ct.Structure):
    _fields_ = [(k, ct.c_int) for k in ('n', 'nc', 'ncol', 'npin', 'subs', 'nx', 'nz', 'nb')] + [(k, ct.c_float) for k in ('dt', 'floor', 'rub', 'thick', 'reach', 'fast', 'cling', 'air', 'slip', 'g', 'fx0', 'fz0', 'fcell')] + [('ring', ct.c_float * 10), ('band', ct.c_float), ('bite', ct.c_float), ('grip', ct.c_float), ('now', ct.c_float), ('twist', ct.c_float), ('turn', ct.c_float * 2), ('axis', ct.c_float * 2), ('lift', ct.c_float * 2), ('wall', ct.c_float), ('gust', ct.c_float * 3)]
def lib():
    if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(SRC): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', SRC, '-o', SO, '-lm'], check=True)
    return ct.CDLL(SO)


class Panel:
    """一张格子布。X：(n, m, 3) 开头在哪；at：第一个点的编号；home：(n, m, 3) 摊平了什么样，不给就是方格子，原长都从它上头量；wrap：首尾接成一圈；cut：(n, m) 真的就把 (r, c) 和 (r, c+1) 之间剪开；hole：(n, m) 真的就没有这个点。"""
    def __init__(s, X, step=None, home=None, wrap=False, cut=None, hole=None, bend=2e-5, shear=1e-7, stretch=0.0):
        s.X, s.wrap, s.bend, s.shear, s.stretch = np.asarray(X, float), wrap, bend, shear, stretch; s.n, s.m = s.X.shape[:2]; s.cut = np.zeros((s.n, s.m), bool) if cut is None else cut; s.hole = np.zeros((s.n, s.m), bool) if hole is None else hole; s.at = 0
        r, c = np.mgrid[:s.n, :s.m]; s.home = np.stack([c * step, 0 * c, r * step], -1).astype(float) if home is None else np.asarray(home, float)
    def id(s, r, c): return s.at + r * s.m + (c % s.m if s.wrap else c)
    def lines(s):
        """[(哪些点, 哪些点, 原长, 软硬)…]，每一组里互不相干。"""
        o = []; r, c = np.mgrid[:s.n, :s.m]; H = s.home.reshape(-1, 3)
        def add(dr, dc, soft, key, split):
            R, C = r + dr, c + dc; ok = (R < s.n) & (R >= 0) & (s.wrap | (C < s.m) & (C >= 0)); C2 = C % s.m
            for q in range(1, abs(dc) + 1): a = (c + (q - 1 if dc > 0 else -q)) % s.m; ok &= ~s.cut[r, a] & ~s.cut[np.clip(R, 0, s.n - 1), a]
            ok &= ~s.hole & ~s.hole[np.clip(R, 0, s.n - 1), C2]
            L = np.linalg.norm(H[r * s.m + c] - H[np.clip(R, 0, s.n - 1) * s.m + C2], axis=-1)
            for j in range(split): g = ok & (key % split == j); o.append((s.id(r[g], c[g]), s.id(R[g], C2[g]), L[g], np.full(g.sum(), soft)))
        add(0, 1, s.stretch, c, 2); add(1, 0, s.stretch, r, 2); add(1, 1, s.shear, r, 2); add(1, -1, s.shear, r, 2); add(0, 2, s.bend, c // 2, 2); add(2, 0, s.bend, r // 2, 2)
        return o
    def side(s):
        """每个点左、右、上、下是谁，算朝向用；那边撕掉了就是自己。"""
        r, c = np.mgrid[:s.n, :s.m]; me = s.id(r, c); o = []
        for dr, dc in ((0, -1), (0, 1), (-1, 0), (1, 0)): R, C = np.clip(r + dr, 0, s.n - 1), (c + dc) % s.m if s.wrap else np.clip(c + dc, 0, s.m - 1); o.append(np.where(s.hole[R, C], me, s.id(R, C)))
        return np.stack(o, -1).reshape(-1, 4)
    def tris(s):
        """每个格子两个三角，剪开的、缺了的不要。编号从 0 起，只算自己这张。"""
        m = s.m if s.wrap else s.m - 1; r, c = np.mgrid[:s.n - 1, :m]; k = (c + 1) % s.m; ok = ~(s.cut[r, c] | s.cut[r + 1, c] | s.hole[r, c] | s.hole[r + 1, c] | s.hole[r, k] | s.hole[r + 1, k]); r, c, k = r[ok], c[ok], k[ok]; a, b, d, e = r * s.m + c, r * s.m + k, (r + 1) * s.m + c, (r + 1) * s.m + k; alt = ((r + c) % 2 == 0)[:, None]; return np.vstack([np.where(alt, np.c_[a, d, b], np.c_[a, d, e]), np.where(alt, np.c_[b, d, e], np.c_[a, e, b])])


class Cloth:
    def __init__(s, panels, extra=(), **kw):
        """extra：[(点, 点, 原长, 软硬)…]，把几张布缝到一起、拿线拴着。"""
        n = 0
        for q in panels: q.at = n; n += q.n * q.m
        s.P = panels; s.home = f32(np.vstack([q.home.reshape(-1, 3) for q in panels])); s.x = f32(np.vstack([q.X.reshape(-1, 3) for q in panels])); s.v = np.zeros_like(s.x); s.w = np.ones(n, np.float32); s.w[np.concatenate([q.hole.ravel() for q in panels])] = 0; s.side = i32(np.vstack([q.side() for q in panels])); s.island = i32(np.concatenate([np.where(q.hole.ravel(), -1, i) for i, q in enumerate(panels)])); I, J, L, S, col = [], [], [], [], [0]; G = [q.lines() for q in panels]
        for j in range(max(map(len, G))):            # 几张布的同一组可以并在一起
            for g in G:
                if j < len(g): I.append(g[j][0]); J.append(g[j][1]); L.append(g[j][2]); S.append(g[j][3])
            col.append(sum(map(len, I)))
        todo = list(extra)
        while todo:
            used, now, rest = set(), [], []
            for q in todo: (rest if q[0] in used or q[1] in used else now).append(q); used.update(q[:2])
            I.append(np.array([q[0] for q in now])); J.append(np.array([q[1] for q in now])); L.append(np.array([q[2] for q in now], float)); S.append(np.array([q[3] for q in now], float)); col.append(col[-1] + len(now)); todo = rest
        s.ij = i32(np.stack([np.concatenate(I), np.concatenate(J)], 1)); s.rest, s.soft, s.col = f32(np.concatenate(L)), f32(np.concatenate(S)), i32(col); s.lo = s.hi = np.zeros((1, 1), np.float32); s.body = np.zeros((1, 5), np.float32); s.hug = np.zeros(n, np.float32); s.shape = np.zeros((n, 3), np.float32); s.cord = np.zeros(n, np.float32); s.when = np.full(n, 1e9, np.float32); s.L = lib()
        s.set = Set(n=n, nc=len(s.rest), ncol=len(col) - 1, subs=16, dt=1 / 60, floor=.012, rub=.5, thick=.05, reach=.08, fast=12, cling=.15, air=2.5, slip=.35, g=9.81, fcell=1, band=.3, bite=.6, grip=0, wall=-1e9); [setattr(s.set, k, v) for k, v in kw.items()]; s.pin, s.pa = i32([]), np.zeros((0, 3), np.float32)
    def hold(s, pin, at): s.w[s.pin] = 1; s.pin, s.pa = i32(pin), f32(at); s.w[s.pin] = 0; s.set.npin = len(s.pin); s.x[s.pin] = s.pa
    def walls(s, lo, hi, x0, z0, cell): s.lo, s.hi = f32(lo), f32(hi); s.set.nz, s.set.nx = lo.shape; s.set.fx0, s.set.fz0, s.set.fcell = x0, z0, cell
    def solid(s, body, axis): s.body = f32(body); s.set.nb = len(body); s.set.axis[:] = axis
    def go(s, to=None, ring=None, turn=None, lift=None):
        """推一格。to：钉着的点这一格结尾在哪；ring：(x, y, z, 横半径, 纵半径)，没有就松开；turn、lift：身子转到几度、提多高。"""
        pb = s.pa if to is None else f32(to); r = s.set.ring; old = tuple(r[5:]); new = tuple(ring) if ring is not None else (0,) * 5; r[:] = (*(old if old[3] > 0 and new[3] > 0 else new), *new)
        if turn is not None: s.set.turn[0] = s.set.turn[1]; s.set.turn[1] = turn
        if lift is not None: s.set.lift[0] = s.set.lift[1]; s.set.lift[1] = lift
        s.L.frame(ct.byref(s.set), ptr(s.x), ptr(s.v), ptr(s.w), ptr(s.col), ptr(s.ij), ptr(s.rest), ptr(s.soft), ptr(s.pin), ptr(s.pa), ptr(pb), ptr(s.side), ptr(s.island), ptr(s.lo), ptr(s.hi), ptr(s.body), ptr(s.home), ptr(s.hug), ptr(s.shape), ptr(s.cord), ptr(s.when)); s.pa = pb.copy(); assert np.isfinite(s.x).all(), '布炸了'
    def grid(s, i=0): q = s.P[i]; return s.x[q.at:q.at + q.n * q.m].reshape(q.n, q.m, 3).copy()
