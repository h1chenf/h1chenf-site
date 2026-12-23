"""大壳：半埋在灰丘里、斜着裂开的巨壳。外形、豁口、大裂口、缝线都照图上描的线（plan.py），再按龟裂的片断开。
一眼看是只破蛋；左边那一条其实是兜帽的边，压在右边那张没有五官的脸上，和隐藏 BOSS 头上是同一种壳。
用法：husk.py [格子多细(米)]     算好存进 WORK/壳.npz；格子 .05 约一分钟，试形状用 .12"""
import ctypes as C, os, subprocess, sys, time, numpy as np
import plan as p
from plan import ss
HERE = os.path.dirname(os.path.abspath(__file__)); FILE = f'{p.WORK}/壳.npz'
THICK = 1.05                                    # 壳有多厚（米）
Z0, Z1, DZ = -2.6, 29.4, .1                     # 外形表从哪到哪
NPHI, NZ = 1536, 768                            # 绕一圈的图多大
q = lambda a: a.ctypes.data_as(C.c_void_p)


class Seeds(C.Structure): _fields_ = [('P', C.c_void_p), ('start', C.c_void_p), ('idx', C.c_void_p), ('org', C.c_float * 3), ('cell', C.c_float), ('dim', C.c_int * 3)]
class Husk(C.Structure): _fields_ = [('prof', C.c_void_p), ('np', C.c_int), ('z0', C.c_float), ('dz', C.c_float), ('map', C.c_void_p), ('nphi', C.c_int), ('nz', C.c_int), ('mz0', C.c_float), ('mdz', C.c_float), ('big', Seeds), ('small', Seeds), ('binfo', C.c_void_p), ('sinfo', C.c_void_p), ('thick', C.c_float)]


def lib():
    src = f'{HERE}/husk.c'; so = os.path.expanduser('~/.cache/taper_husk.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so, src, '-lm'])
    L = C.CDLL(so); L.husk_mesh.restype = C.c_void_p; L.mesh_nv.restype = L.mesh_nq.restype = C.c_long; L.mesh_nv.argtypes = L.mesh_nq.argtypes = [C.c_void_p]; L.mesh_copy.argtypes = [C.c_void_p] * 3; return L


# ---------- 外形 ----------
def profile():
    """每一层的圆心和半宽。图上看到的外形是从镜头打过去的切线，不是正中的截面，要换算。"""
    d = p.HUSK + p.D; z = np.arange(Z0, Z1 + DZ / 2, DZ); near = np.zeros(len(z)); k = .95
    for _ in range(4):
        row = p.HY - (z - p.HC) * p.F / (d - near); f = lambda T: (np.interp(row, *np.array(T, float).T) - 672) / p.F
        l, r = f(p.LEFT), f(p.RIGHT); sl, sr = np.sqrt(1 + (l * k) ** 2), np.sqrt(1 + (r * k) ** 2); a = np.maximum((r - l) * d / (sl + sr), .02); near = (k * a) ** 2 / d
    top = p.HC - (-5 - p.HY) / p.F * d; a = a * np.sqrt(np.clip((top - z) / .9, 0, 1)) + .02; cx = l * d + a * sl
    from scipy.ndimage import gaussian_filter1d as g
    a, cx = (np.where(z > top - 1.2, u, g(u, 4)) for u in (a, cx)); return np.stack([cx, p.HUSK + 1.2 * ss(4, 28, z), a, a * k], 1).astype(np.float32), top
PROF, TOP = profile()
ZS = np.arange(len(PROF)) * DZ + Z0


def skin(phi, z):
    """没碎的壳面上一点。phi=0 正对镜头，往右为正。"""
    phi, z = np.broadcast_arrays(np.asarray(phi, float), np.asarray(z, float)); cx, cy, a, b = (np.interp(z, ZS, PROF[:, i]) for i in range(4)); return np.stack([cx + a * np.sin(phi), cy - b * np.cos(phi), z], -1)
def normal(phi, z, e=.02): n = np.cross(skin(phi + e, z) - skin(phi - e, z), skin(phi, z + .1) - skin(phi, z - .1)); return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
def cast(x, y, out=0.0):
    """图上的一点打到壳的正面上：返回 (点, 朝外的方向)。"""
    x, y = np.broadcast_arrays(np.atleast_1d(np.asarray(x, float)), np.asarray(y, float)); D = np.stack([(x - 672) / p.F, np.ones_like(x), -(y - p.HY) / p.F], -1); t = np.full(x.shape, 30.0)
    for _ in range(60):
        P = p.EYE + D * t[..., None]; cx, cy, a, b = (np.interp(P[..., 2], ZS, PROF[:, i]) for i in range(4)); r = np.hypot((P[..., 0] - cx) / a, (P[..., 1] - cy) / b); t = t + np.maximum((r - 1) * np.minimum(a, b) * .8, 0)
    P = p.EYE + D * t[..., None]; cx, cy, a, b = (np.interp(P[..., 2], ZS, PROF[:, i]) for i in range(4)); phi = np.arctan2((P[..., 0] - cx) / a, -(P[..., 1] - cy) / b); n = normal(phi, P[..., 2]); return P + n * out, n


# ---------- 绕一圈的图：挖、鼓、缝、薄 ----------
def maps():
    from PIL import Image, ImageDraw
    from scipy.spatial import cKDTree
    phi = (np.arange(NPHI) + .5) / NPHI * 2 * np.pi - np.pi; z = np.linspace(Z0, TOP + .3, NZ); ph, zz = np.meshgrid(phi, z); P = skin(ph, zz); n = normal(ph, zz); front = (n * (p.EYE - P)).sum(-1) > 0; u = p.px(P); S = 2; ox, oy = 700, -80
    def inside(poly):
        im = Image.new('L', (700 * S, 800 * S), 0); ImageDraw.Draw(im).polygon([((x - ox) * S, (y - oy) * S) for x, y in poly], fill=1); m = np.asarray(im) > 0; i = np.clip(((u[..., 0] - ox) * S).astype(int), 0, 700 * S - 1); j = np.clip(((u[..., 1] - oy) * S).astype(int), 0, 800 * S - 1); return m[j, i]
    up = [(1121, -70), (1121, 14)]; gone = front & (inside(p.CRACK_L + p.CRACK_R) | inside(p.CAVE) | inside(up + p.CRACK_L[1:8] + p.TOP_F + [(1390, 318), (1390, -70)])) | ~front & inside(p.TOP_B + [(1390, 318), (1390, -70), (1121, -70)])
    e = np.zeros_like(gone); e[:, :] |= gone != np.roll(gone, 1, 1); e[1:] |= gone[1:] != gone[:-1]; dist = cKDTree(P[e]).query(P, workers=-1)[0]; cut = np.where(gone, dist, -dist)
    L, Rr = np.array(p.CRACK_L, float), np.array(sorted(p.CRACK_R, key=lambda a: a[1]), float); mid = np.interp(u[..., 1], L[:, 1], L[:, 0]) * .5 + .5 * np.interp(u[..., 1], Rr[:, 1], Rr[:, 0], left=1150); left = (u[..., 0] < mid) & front;          # 高低错开的那条线走在裂口正中，不然断面上会有一格一格的台阶
    c = cast(*L[1:].T)[0]; dl = cKDTree(dense(c)).query(P, workers=-1)[0]; hood = np.where(left | ~front, .95 * np.exp(-(dl / 3.6)), -.30 * np.exp(-(dl / 1.6)))          # 兜帽的边翘起来，压在脸上
    s = dense(cast(*np.array(p.SEAM, float).T)[0], 400); d, i = cKDTree(s).query(P, workers=-1); i = i / 399; seam = np.where(front, d + .10 * ss(.55, 1, i), 9)
    thin = .55 + .45 * ss(27, 15, zz)
    from scipy.ndimage import maximum_filter
    wide = np.clip(maximum_filter(cut, size=(int(2.4 / (z[1] - z[0])), int(NPHI * 2.4 / 60)), mode=('nearest', 'wrap')), 0, 1.4); return np.stack([cut, hood, seam, thin, wide], -1).astype(np.float32), z
def dense(P, n=300):
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, s[-1], n); return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)


# ---------- 龟裂的种子 ----------
def seeds():
    r = p.rng(5); phi = r.uniform(-np.pi, np.pi, 60000); z = r.uniform(Z0, TOP - .1, 60000); a = np.interp(z, ZS, PROF[:, 2]); keep = r.random(60000) < a / a.max(); P = skin(phi, z)[keep]; me = cast(*np.array(p.PLATES, float).T)[0]; me = me[me[:, 2] > .4]
    def pick(P, R, first=()):
        out = [*first]; cell = {}
        def ok(x, R):
            k = tuple((x // 3).astype(int)); return all(np.linalg.norm(x - o) > R for i in (-1, 0, 1) for j in (-1, 0, 1) for l in (-1, 0, 1) for o in cell.get((k[0] + i, k[1] + j, k[2] + l), ()))
        def put(x): cell.setdefault(tuple((x // 3).astype(int)), []).append(x)
        [put(x) for x in first]
        for x, R_ in zip(P, np.broadcast_to(R, len(P))):
            if ok(x, R_): out.append(x); put(x)
        return np.array(out)
    big = pick(P, r.uniform(1.9, 2.9, len(P)), me); small = pick(P[:40000], .72); return big, small
def merge(P, share=.40, most=3):
    """挑一些相邻的片并成一整片：全是一格一格的闭合小块会像鹅卵石。返回每片跟着哪一片走。"""
    from scipy.spatial import cKDTree
    r = p.rng(13); lead = np.arange(len(P)); size = np.ones(len(P), int); E = np.array(sorted(cKDTree(P).query_pairs(3.3))); E = E[r.permutation(len(E))]; want = int(share * len(P))
    for i, j in E:
        a, b = lead[i], lead[j]
        if want and a != b and size[a] + size[b] <= most: lead[lead == b] = a; size[a] += size[b]; want -= 1
    return lead
def pack(P, cell):
    P = np.ascontiguousarray(P, np.float32); lo = P.min(0) - cell; dim = np.ceil((P.max(0) - lo) / cell).astype(int) + 1; k = ((P - lo) // cell).astype(int); g = (k[:, 2] * dim[1] + k[:, 1]) * dim[0] + k[:, 0]; o = np.argsort(g, kind='stable').astype(np.int32); st = np.searchsorted(g[o], np.arange(dim.prod() + 1)).astype(np.int32); return P, st, o, lo, cell, dim


class Shell:
    """整只壳的场。mesh() 出网格，eval() 问任意一点。"""
    def __init__(s):
        s.L = lib(); s.map, s.mz = maps(); big, small = seeds(); r = p.rng(8); s.big = big; s.keep = [PROF, s.map]
        def cut_at(P): d = np.zeros((len(P), 2), np.float32); s.L.husk_base(C.byref(s.H), q(np.ascontiguousarray(P, np.float32)), len(P), q(d)); i = ((d[:, 1] / (2 * np.pi) + .5) * NPHI).astype(int) % NPHI; j = np.clip(np.searchsorted(s.mz, P[:, 2]), 0, NZ - 1); return s.map[j, i, 0]
        s.H = Husk(q(PROF), len(PROF), Z0, DZ, q(s.map), NPHI, NZ, s.mz[0], s.mz[1] - s.mz[0]); s.H.thick = THICK
        lead = merge(big)
        for name, P, cell in (('big', big, 2.6), ('small', small, .8)):
            a = pack(P, cell); s.keep.append(a); setattr(s.H, name, Seeds(q(a[0]), q(a[1]), q(a[2]), (C.c_float * 3)(*a[3]), a[4], (C.c_int * 3)(*map(int, a[5])))); f = np.stack([r.normal(0, .045, len(P)), cut_at(P), r.random(len(P)), r.random(len(P)), *([lead] if name == 'big' else [])], 1).astype(np.float32); s.keep.append(f); setattr(s.H, name[0] + 'info', q(f))
    def eval(s, P): P = np.ascontiguousarray(P, np.float32); o = np.zeros((len(P), 7), np.float32); s.L.husk_eval(C.byref(s.H), q(P), len(P), q(o)); return o
    def mesh(s, h, lo=None, hi=None):
        a = PROF[:, 2].max() + 1.6; lo = np.array([(PROF[:, 0] - PROF[:, 2]).min() - 1.4, p.HUSK - a, Z0]) if lo is None else np.asarray(lo, float); hi = np.array([(PROF[:, 0] + PROF[:, 2]).max() + 1.4, p.HUSK + a + 1, TOP + 1]) if hi is None else np.asarray(hi, float); dim = np.ceil((hi - lo) / h).astype(np.int32) + 1
        m = s.L.husk_mesh(C.byref(s.H), q(np.ascontiguousarray(lo, np.float32)), q(np.ascontiguousarray(dim)), C.c_float(h)); V = np.zeros((s.L.mesh_nv(m), 3), np.float32); Q = np.zeros((s.L.mesh_nq(m), 4), np.int32); s.L.mesh_copy(m, q(V), q(Q)); return V, Q


# ---------- 贴图：细裂纹、掉釉、积灰、烟熏 ----------
def bake(S, W=4096, H=2048):
    """照同一套龟裂画出颜色和起伏两张图，横着绕一圈，竖着从 Z0 到顶。模型里只挖宽的缝，细的全在这儿。"""
    phi = (np.arange(W) + .5) / W * 2 * np.pi - np.pi; z = Z0 + (np.arange(H) + .5) / H * (TOP + .3 - Z0); ph, zz = np.meshgrid(phi, z); P = skin(ph, zz).reshape(-1, 3).astype(np.float32); n = normal(ph, zz).reshape(-1, 3).astype(np.float32); o = np.zeros((len(P), 7), np.float32); S.L.husk_tex(C.byref(S.H), q(P), q(n), len(P), q(o)); return P.reshape(H, W, 3), n.reshape(H, W, 3), o.reshape(H, W, 7)


if __name__ == '__main__':
    t = time.time(); h = float(sys.argv[1]) if len(sys.argv) > 1 else .05; S = Shell(); print('种子', len(S.big), round(time.time() - t, 1), 's', flush=True); V, Q = S.mesh(h); print('网格', len(V), '点', len(Q), '面', round(time.time() - t, 1), 's', flush=True); A = S.eval(V); np.savez(FILE, V=V, Q=Q, A=A); print('存好', round(time.time() - t, 1), 's', V.min(0), V.max(0))
