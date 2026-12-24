"""搭裁缝戏台用的小工具：车削、扫掠、开洞的板、融蜡、布 → 网格 → Blender 物体。
单位米。X 向右，Y 往台里，Z 向上；人在 Y=0 这条线上走，镜头在 -Y。"""
import ctypes as C, math, os, subprocess, numpy as np
import sdfkit as sk
from sdfkit import unit, curve, lerpk
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('STAGE_WORK', '/home/user/work/stage'); os.makedirs(WORK, exist_ok=True)
A = lambda *a: np.array(a, float)
def rng(s): return np.random.default_rng(s)
def ss(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def noise1(x, seed=0):
    """一维平滑噪声，-1..1。"""
    x = np.asarray(x, float); i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
    h = lambda k: (np.sin((k + seed * 57.31) * 127.1 + 311.7) * 43758.5453) % 1 * 2 - 1
    return h(i) * (1 - f) + h(i + 1) * f

# ---------- 网格 ----------
class M:
    """攒面用。q 四边面、t 三角面；c 每点的深浅系数（1 = 材质原色）。"""
    def __init__(s): s.V = []; s.Q = []; s.T = []; s.C = []; s.n = 0
    def add(s, V, F, c=1.0, xf=None):
        V = np.asarray(V, float).reshape(-1, 3)
        if xf is not None: V = xf(V)
        F = np.asarray(F, int); (s.Q if F.shape[1] == 4 else s.T).append(F + s.n)
        s.V.append(V); s.C.append(np.broadcast_to(np.asarray(c, float), (len(V),)).copy()); s.n += len(V); return s
    def put(s, m, xf=None, c=1.0):
        V, Q, T, K = m.arrays(); V = V if xf is None else xf(V); flip = False
        if xf is not None:
            e = xf(np.vstack([np.zeros(3), np.eye(3)])); flip = np.linalg.det(e[1:] - e[0]) < 0
        if len(Q): s.Q.append((Q[:, ::-1] if flip else Q) + s.n)
        if len(T): s.T.append((T[:, ::-1] if flip else T) + s.n)
        s.V.append(V); s.C.append(K * c); s.n += len(V); return s
    def arrays(s):
        V = np.vstack(s.V) if s.V else np.zeros((0, 3)); Q = np.vstack(s.Q) if s.Q else np.zeros((0, 4), int); T = np.vstack(s.T) if s.T else np.zeros((0, 3), int)
        return V, Q, T, (np.concatenate(s.C) if s.C else np.zeros(0))
    def quads(s):
        V, Q, T, K = s.arrays(); return V, np.vstack([Q, np.c_[T, T[:, 2]]]) if len(T) else Q
def mirror_x(V): V = np.array(V, float); V[:, 0] *= -1; return V
def mirrored(m): return M().put(m, mirror_x)
def move(d, s=1.0, rz=0.0, rx=0.0, ry=0.0):
    c, k = math.cos(rz), math.sin(rz); R = np.array([[c, -k, 0], [k, c, 0], [0, 0, 1.0]])
    c, k = math.cos(rx), math.sin(rx); R = R @ np.array([[1, 0, 0], [0, c, -k], [0, k, c]])
    c, k = math.cos(ry), math.sin(ry); R = R @ np.array([[c, 0, k], [0, 1, 0], [-k, 0, c]])
    d = np.asarray(d, float); return lambda V: (np.asarray(V, float) * s) @ R.T + d
def frame(o, ex, ey, ez): B = np.stack([ex, ey, ez]); o = np.asarray(o, float); return lambda V: np.asarray(V, float) @ B + o

# ---------- 截面 ----------
def circle(r, n=12, ry=None): a = np.arange(n) * 2 * np.pi / n; return np.stack([r * np.cos(a), (ry or r) * np.sin(a)], 1)
def rect(w, h, b=0.0, k=2):
    """倒圆角的方截面，逆时针。"""
    if b <= 0: return A([w, h], [-w, h], [-w, -h], [w, -h]) / 2
    out = []
    for cx, cy, a0 in ((w / 2 - b, h / 2 - b, 0), (-w / 2 + b, h / 2 - b, 90), (-w / 2 + b, -h / 2 + b, 180), (w / 2 - b, -h / 2 + b, 270)):
        for i in range(k + 1): a = math.radians(a0 + 90 * i / k); out.append((cx + b * math.cos(a), cy + b * math.sin(a)))
    return np.array(out)

# ---------- 扫掠 / 车削 ----------
def sweep(P, sec, up=(0, 0, 1), scale=1.0, closed=False, caps=True, twist=0.0):
    """沿折线 P 扫一个截面。截面 x 朝 T×up，y 朝 up。折角按斜接处理。"""
    P = np.asarray(P, float); n = len(P); sec = np.asarray(sec, float); k = len(sec)
    d = np.roll(P, -1, 0) - P if closed else np.diff(P, axis=0); d = unit(d)
    t1 = np.roll(d, 1, 0) if closed else np.vstack([d[:1], d]); t2 = d if closed else np.vstack([d, d[-1:]])
    nb = unit(t1 + t2); up = np.broadcast_to(np.asarray(up, float), (n, 3))
    sc = np.asarray(scale, float); sc = np.broadcast_to(sc if sc.ndim == 2 else sc.reshape(-1, 1) if sc.ndim else sc, (n, 2)) if sc.ndim != 1 or len(sc) != 2 or n == 2 else np.broadcast_to(sc, (n, 2))
    if np.ndim(scale) == 1 and len(np.atleast_1d(scale)) == n: sc = np.repeat(np.asarray(scale, float)[:, None], 2, 1)
    u = up - (up * t1).sum(1, keepdims=True) * t1; u = unit(u); s = np.cross(t1, u)
    if np.any(twist): a = np.broadcast_to(twist, (n,)); c, z = np.cos(a)[:, None], np.sin(a)[:, None]; u, s = u * c - s * z, s * c + u * z
    o = s[:, None, :] * (sec[None, :, 0:1] * sc[:, None, 0:1]) + u[:, None, :] * (sec[None, :, 1:2] * sc[:, None, 1:2])
    o = o - t1[:, None, :] * ((o * nb[:, None, :]).sum(2, keepdims=True) / np.maximum((t1 * nb).sum(1), .3)[:, None, None])
    V = (P[:, None, :] + o).reshape(-1, 3); m = n if closed else n - 1
    i = np.arange(m)[:, None]; j = np.arange(k)[None]; i2 = (i + 1) % n; j2 = (j + 1) % k
    F = np.stack([i * k + j, i * k + j2, i2 * k + j2, i2 * k + j], -1).reshape(-1, 4); g = M().add(V, F[:, ::-1])
    if caps and not closed:
        for r, rev in ((0, False), (n - 1, True)):
            c = P[r]; W = np.vstack([V[r * k:(r + 1) * k], c]); T = np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k)], 1); g.add(W, T[:, ::-1] if rev else T)
    return g
def tube(P, r, n=8, up=None, **kw):
    P = np.asarray(P, float); T = unit(P[-1] - P[0]); up = (0, 0, 1) if up is None and abs(T[2]) < .9 else (0, 1, 0) if up is None else up
    r = np.asarray(r, float); return sweep(P, circle(1.0, n), up=up, scale=np.broadcast_to(r, (len(P),)).copy(), **kw)
def lathe(prof, n=24, phase=0.0, close=False):
    """prof: (r,z) 从下到上；n 边。close：轮廓自己是一圈（轮圈、环），两头不封口。"""
    prof = np.asarray(prof, float); k = len(prof); a = np.arange(n) * 2 * np.pi / n + phase
    V = np.stack([prof[:, 0:1] * np.cos(a), prof[:, 0:1] * np.sin(a), np.repeat(prof[:, 1:2], n, 1)], -1).reshape(-1, 3)
    i = np.arange(k - 1)[:, None]; j = np.arange(n)[None]; j2 = (j + 1) % n
    F = np.stack([i * n + j, i * n + j2, (i + 1) * n + j2, (i + 1) * n + j], -1).reshape(-1, 4); g = M().add(V, F)
    for r, rev in () if close else ((0, True), (k - 1, False)):
        if prof[r, 0] > 1e-4: W = np.vstack([V[r * n:(r + 1) * n], [0, 0, prof[r, 1]]]); T = np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1); g.add(W, T[:, ::-1] if rev else T)
    return g
def grid(X, c=1.0):
    """(a,b,3) 的点阵 → 面。"""
    X = np.asarray(X, float); a, b = X.shape[:2]; i = np.arange(a - 1)[:, None]; j = np.arange(b - 1)[None]
    return M().add(X.reshape(-1, 3), np.stack([i * b + j, i * b + j + 1, (i + 1) * b + j + 1, (i + 1) * b + j], -1).reshape(-1, 4), c)
def box(lo, hi, bevel=0.0, seg=1):
    """带倒角的方块。"""
    lo, hi = np.minimum(lo, hi).astype(float), np.maximum(lo, hi).astype(float); b = min(bevel, .49 * float((hi - lo).min()))
    if b <= 0:
        x = np.stack([lo, hi]); V = np.array([[x[i, 0], x[j, 1], x[k, 2]] for i in (0, 1) for j in (0, 1) for k in (0, 1)])
        return M().add(V, [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])
    s = rect(hi[0] - lo[0], hi[1] - lo[1], b, seg); c = (lo + hi) / 2; k = len(s); t = np.linspace(0, np.pi / 2, seg + 1)
    rows = [(1 - 0 * x, lo[2] + b - b * math.cos(x), b - b * math.sin(x)) for x in t] + [(1, hi[2] - b + b * math.sin(x), b - b * math.cos(x)) for x in t]
    V = []
    for _, z, ins in rows: r = s - np.sign(s) * np.minimum(ins, np.abs(s)); V.append(np.c_[r + c[:2], np.full(k, z)])
    V = np.vstack(V); n = len(rows); i = np.arange(n - 1)[:, None]; j = np.arange(k)[None]; j2 = (j + 1) % k
    g = M().add(V, np.stack([i * k + j, i * k + j2, (i + 1) * k + j2, (i + 1) * k + j], -1).reshape(-1, 4))
    for r, rev in ((0, True), (n - 1, False)): W = np.vstack([V[r * k:(r + 1) * k], [c[0], c[1], rows[r][1]]]); T = np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k)], 1); g.add(W, T[:, ::-1] if rev else T)
    return g

# ---------- 烛焰形：这座塔所有开口的样子 ----------
def flame(w, h, n=22, c=(0, 0), lean=0.0):
    """一朵烛焰的轮廓，底在 c，逆时针。"""
    t = np.r_[0, np.linspace(0.02, 1, n) ** 1.0]; f = t ** .5 * (1 - t) ** 1.12; f = f / f.max() * w / 2
    x = lean * h * t ** 2; R = np.stack([x + f, t * h], 1); Lf = np.stack([x - f, t * h], 1)[1:-1][::-1]
    return np.vstack([R, Lf]) + np.asarray(c, float)
def flame_arch(w, z0, zs, zt, n=18, c=0.0):
    """直边到 zs，再收成焰尖到 zt 的拱。逆时针，从左下角起。"""
    h = zt - zs; t = np.linspace(0, 1, n)[:, None]; P0, P1, P2, P3 = A(w / 2, zs), A(w / 2 * 1.02, zs + .52 * h), A(w * .10, zs + .60 * h), A(0, zt)
    R = (1 - t) ** 3 * P0 + 3 * (1 - t) ** 2 * t * P1 + 3 * (1 - t) * t * t * P2 + t ** 3 * P3; Lf = R[:-1][::-1] * [-1, 1]
    return np.vstack([[[-w / 2, z0], [w / 2, z0]], R, Lf]) + [c, 0]
def resample(P, step, closed=True):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]) if closed else P; out = []
    for a, b in zip(Q[:-1], Q[1:]): k = max(1, int(round(np.linalg.norm(b - a) / step))); out.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.vstack(out + ([] if closed else [Q[-1:]]))
def offset(P, d):
    """闭合轮廓往外（d>0）偏一圈。逆时针。"""
    P = np.asarray(P, float); e1 = unit(P - np.roll(P, 1, 0)); e2 = unit(np.roll(P, -1, 0) - P); n1 = np.stack([e1[:, 1], -e1[:, 0]], 1); n2 = np.stack([e2[:, 1], -e2[:, 0]], 1)
    b = unit(n1 + n2); return P + b * (d / np.maximum((b * n1).sum(1), .45))[:, None]
def tri2d(outline, holes=(), area=None, minang=0):
    import triangle
    V = [np.asarray(outline, float)]; S = []; n = 0; H = []
    for k, L in enumerate([outline] + list(holes)):
        L = np.asarray(L, float); m = len(L); S.append(np.stack([np.arange(m), (np.arange(m) + 1) % m], 1) + n); n += m
        if k: V.append(L); H.append(inside_pt(L))
    d = dict(vertices=np.vstack(V), segments=np.vstack(S))
    if H: d['holes'] = np.array(H)
    r = triangle.triangulate(d, 'p' + (f'q{minang}' if minang else '') + (f'a{area:.6f}' if area else '')); return r['vertices'], r['triangles']
def inside_pt(L):
    from matplotlib.path import Path  # 只在形心落到外面时才用得上
    c = L.mean(0)
    if Path(L).contains_point(c): return c
    for i in range(len(L)):
        c = (L[i - 1] + L[i] + L[(i + 1) % len(L)]) / 3
        if Path(L).contains_point(c): return c
    return L.mean(0)
def plate(outline, holes=(), th=0.05, area=None, minang=0, back=True):
    """开了洞的板：在 (x,z) 平面里，厚度沿 y，正面朝 -y。"""
    outline = np.asarray(outline, float); holes = [np.asarray(h, float) for h in holes]; V, T = tri2d(outline, holes, area, minang); a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    s = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); T = np.where((s < 0)[:, None], T[:, ::-1], T)
    g = M().add(np.c_[V[:, 0], np.full(len(V), -th / 2), V[:, 1]], T)
    if back: g.add(np.c_[V[:, 0], np.full(len(V), th / 2), V[:, 1]], T[:, ::-1])
    # 边：用三角网里只出现一次的边，细分出来的点也不会漏
    E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); key = np.sort(E, 1); _, ix, cnt = np.unique(key, axis=0, return_index=True, return_counts=True); B = E[ix[cnt == 1]]
    P = V[B]; k = len(B); W = np.vstack([np.c_[P[:, 0, 0], np.full(k, -th / 2), P[:, 0, 1]], np.c_[P[:, 1, 0], np.full(k, -th / 2), P[:, 1, 1]], np.c_[P[:, 1, 0], np.full(k, th / 2), P[:, 1, 1]], np.c_[P[:, 0, 0], np.full(k, th / 2), P[:, 0, 1]]])
    i = np.arange(k); return g.add(W, np.stack([i, i + 3 * k, i + 2 * k, i + k], 1))
def rim(loop, r, y=0.0, n=8, sec=None):
    """沿 (x,z) 里的闭合轮廓走一圈线脚。"""
    L = np.asarray(loop, float); P = np.c_[L[:, 0], np.full(len(L), y), L[:, 1]]; return sweep(P, circle(r, n) if sec is None else sec, up=(0, -1, 0), closed=True)

# ---------- 融蜡（隐式体，单位厘米） ----------
def wax(chains, h=1.4, k=3.0):
    """chains: [(点(米), 半径(厘米), 半径2 或 None, 横向 或 None)] → 网格。"""
    f = sk.Field()
    for P, r, r2, side in chains:
        P = np.asarray(P, float) * 100; f.chain(P, r, r2, side=side, k=k)
    V, Q = f.mesh(h=h); return M().add(V / 100, Q)
def drip(p, L, r, seed=0, sway=.01, n=14, drop=1.25):
    """一根往下挂的蜡。上粗、中间略细、末端坠着圆圆一滴（收成尖就像冰凌了）。r 厘米。"""
    u = np.linspace(0, 1, n); P = np.asarray(p, float) + np.c_[sway * L * noise1(u * 2.3, seed), sway * L * noise1(u * 2.1, seed + 9), -L * u]
    R = r * (1 - .46 * ss(0, .55, u)) * (1 + .08 * noise1(u * 6, seed + 3)); R[-4:] = np.array([.60, .78, .90, .74]) * r * drop * .82; return P, R, None, None
# ---------- 布 ----------
class _P(C.Structure):
    _fields_ = [(k, C.c_int) for k in ('frames', 'sub', 'npin', 'nring', 'ntri', 'self_every', 'nbox', 'grab')] + [('dt', C.c_float), ('g', C.c_float * 3)] + [(k, C.c_float) for k in ('damp', 'floor_z', 'floor_mu', 'thick', 'self_mu', 'col_mu')] + [('wind', C.c_float * 3)] + [(k, C.c_float) for k in ('gust', 'gust_len', 'drag')] + [('sd', C.c_int * 3), ('so', C.c_float * 3), ('sh', C.c_float), ('cloth_col', C.c_float)]
_so = None
def _lib():
    global _so
    if _so is None:
        src = os.path.join(HERE, 'cloth.c'); so = os.path.expanduser('~/.cache/taper_cloth.so'); os.makedirs(os.path.dirname(so), exist_ok=True)
        if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src): subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, src, '-lm'])
        _so = C.CDLL(so)
    return _so
class Cloth:
    """一场布的模拟：先 add 几片裁片，再 pin / ring / sew，最后 run。"""
    def __init__(s): s.X = []; s.UV = []; s.rest = []; s.L = []; s.T = []; s.E = []; s.R = []; s.K = []; s.n = 0; s.pins = []; s.rings = []; s.m = []; s.nl = 0
    def add(s, UV, T, X, stretch=1e-7, bend=3e-4, dens=.25, shape=False):
        """UV 裁片平面坐标（米），T 三角，X 起始位置。shape=True：起始的样子就是布本来的样子；shape='褶'：长短照裁片，弯折记住起始时折好的褶。返回点号起点。"""
        UV = np.asarray(UV, float); T = np.asarray(T, int); X = np.asarray(X, float); W = X if shape is True else UV; W2 = X if shape else UV; o = s.n; E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); E, inv = np.unique(E, axis=0, return_inverse=True); inv = inv.reshape(-1)
        s.E.append(E + o); s.R.append(np.linalg.norm(W[E[:, 0]] - W[E[:, 1]], axis=1)); s.K.append(np.full(len(E), stretch))
        # 隔一条边对着的两个点：管弯
        opp = np.concatenate([T[:, 2], T[:, 0], T[:, 1]]); od = np.argsort(inv, kind='stable'); si = inv[od]; same = np.flatnonzero(si[1:] == si[:-1]); B = np.stack([opp[od[same]], opp[od[same + 1]]], 1)
        s.E.append(B + o); s.R.append(np.linalg.norm(W2[B[:, 0]] - W2[B[:, 1]], axis=1)); s.K.append(np.full(len(B), bend))
        a = W[T[:, 1]] - W[T[:, 0]]; b = W[T[:, 2]] - W[T[:, 0]]; ar = (np.linalg.norm(np.cross(a, b), axis=1) if shape is True else np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])) / 2; m = np.zeros(len(UV))
        for k in range(3): m += np.bincount(T[:, k], ar / 3, len(UV))
        s.m.append(np.maximum(m * dens, 1e-6)); s.X.append(X); s.UV.append(UV); s.rest.append(X if shape is True else np.c_[UV, 0 * UV[:, 0]]); s.L.append(np.full(len(UV), s.nl)); s.T.append(T + o); s.nl += 1; s.n += len(UV); return o
    def pin(s, idx, a=None, b=None, t0=0, t1=0, off=-1):
        """把点钉住：从 a 走到 b（第 t0 到 t1 帧），第 off 帧松手（-1 不松）。"""
        idx = np.asarray(idx, int); X = np.vstack(s.X); a = X[idx] if a is None else np.broadcast_to(np.asarray(a, float), (len(idx), 3)); b = a if b is None else np.broadcast_to(np.asarray(b, float), (len(idx), 3)); s.pins.append((idx, a, b, np.tile([t0, t1, off], (len(idx), 1))))
    def ring(s, idx, c0, c1, r0, r1, t0, t1): s.rings.append((np.asarray(idx, int), [*c0, *c1, r0, r1, t0, t1]))
    def tether(s, i, j, rest, k=1e-8):
        """点 i 离钉子 j 最多 rest 远（只拉不推），免得长布越挂越长。"""
        s.E.append(np.stack([np.asarray(i, int), np.asarray(j, int)], 1)); s.R.append(np.asarray(rest, float)); s.K.append(np.full(len(i), -k))
    def sew(s, i, j, k=1e-7): i = np.asarray(i, int); j = np.asarray(j, int); s.E.append(np.stack([i, j], 1)); s.R.append(np.full(len(i), .002)); s.K.append(np.full(len(i), k))
    def run(s, frames=160, sub=16, dt=1 / 30, g=9.8, damp=1.2, floor=-1e3, floor_mu=.5, thick=.03, self_every=4, self_mu=.12, wind=(0, 0, 0), gust=0, gust_len=1.5, drag=.6, sdf=None, col=.02, col_mu=.4, boxes=()):
        X = np.ascontiguousarray(np.vstack(s.X), np.float32).copy(); n = len(X); w = np.ascontiguousarray(1 / np.concatenate(s.m), np.float32); UV = np.ascontiguousarray(np.vstack(s.rest), np.float32); L = np.ascontiguousarray(np.concatenate(s.L), np.int32)
        E = np.vstack(s.E); R = np.concatenate(s.R); K = np.concatenate(s.K); o = rng(1).permutation(len(E)); E = np.ascontiguousarray(E[o], np.int32); R = np.ascontiguousarray(R[o], np.float32); K = np.ascontiguousarray(K[o], np.float32); T = np.ascontiguousarray(np.vstack(s.T), np.int32)
        cat = lambda q, d: np.ascontiguousarray(np.vstack(q) if q else np.zeros((1, d)), np.float32)
        pi = np.ascontiguousarray(np.concatenate([p[0] for p in s.pins]) if s.pins else np.zeros(1), np.int32); pa = cat([p[1] for p in s.pins], 3); pb = cat([p[2] for p in s.pins], 3); pf = cat([p[3] for p in s.pins], 3)
        ri = np.ascontiguousarray(np.concatenate([r[0] for r in s.rings]) if s.rings else np.zeros(1), np.int32); ro = np.ascontiguousarray(np.r_[0, np.cumsum([len(r[0]) for r in s.rings])], np.int32); rp = cat([np.array(r[1])[None] for r in s.rings], 10); bx = cat([np.array(b, float).reshape(1, 6) for b in boxes], 6)
        p = _P(frames, sub, len(pi) if s.pins else 0, len(s.rings), len(T), self_every, len(boxes), 0, dt, (0, 0, -g), damp, floor, floor_mu, thick, self_mu, col_mu, tuple(wind), gust, gust_len, drag)
        D = np.zeros(1, np.float32)
        if sdf is not None: D, org, h = sdf; p.sd = (C.c_int * 3)(*D.shape[::-1]); p.so = (C.c_float * 3)(*org); p.sh = h; p.cloth_col = col; D = np.ascontiguousarray(D, np.float32)
        q = lambda a: a.ctypes.data_as(C.c_void_p); _lib().cloth_run(C.byref(p), n, q(X), q(w), q(UV), q(L), len(E), q(E), q(R), q(K), q(pi), q(pa), q(pb), q(pf), q(ro), q(ri), q(rp), q(T), q(D), q(bx))
        out = []; o = 0
        for u in s.UV: out.append(X[o:o + len(u)].astype(float)); o += len(u)
        return out
def cut(outline, holes=(), h=.05, edge=1.0):
    """把裁片切成大小均匀的三角。outline/holes 是裁片平面里的轮廓（米）。edge<1：边上切得更细，撕口才看得清。"""
    O = resample(outline, h * edge); return tri2d(O, [resample(q, h) for q in holes], area=h * h * .5, minang=28)

# ---------- 出 Blender 物体 ----------
TONE_K = .6                                     # 深浅存进顶点色时乘的数，材质里再除回来（顶点色最多到 1）
def to_mesh(name, m, smooth=35):
    """m：一个网格，或 [(网格, 材质号, 平滑角)]，拼成一个物体。深浅存成顶点色 tone。"""
    import bpy
    L = m if isinstance(m, list) else [(m, 0, smooth)]; W = [(x.arrays(), i, a) for x, i, a in L]; o = np.r_[0, np.cumsum([len(w[0][0]) for w in W])]; V = np.vstack([w[0][0] for w in W]); K = np.concatenate([w[0][3] for w in W]); idx, start, mat, ang = [], [], [], []; at = 0
    for (v, Q, T, _), i, a in W:
        b = o[len(ang)]
        for F, n in ((Q, 4), (T, 3)):
            if len(F): idx.append((np.asarray(F) + b).ravel()); start.append(at + np.arange(len(F)) * n); at += len(F) * n; mat.append(np.full(len(F), i))
        ang.append(a)
    me = bpy.data.meshes.new(name); np_ = sum(map(len, start)); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(at); me.polygons.add(np_); me.loops.foreach_set('vertex_index', np.concatenate(idx).astype(np.int32)); me.polygons.foreach_set('loop_start', np.concatenate(start).astype(np.int32)); me.polygons.foreach_set('material_index', np.concatenate(mat).astype(np.int32)); me.update(calc_edges=True); me.validate(clean_customdata=False)
    c = me.color_attributes.new('tone', 'BYTE_COLOR', 'POINT')
    if len(me.vertices) == len(K): q = np.clip(K * TONE_K, 0, 1).astype(np.float32); c.data.foreach_set('color', np.stack([q, q, q, np.ones_like(q)], 1).ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); hard = {i: a for _, i, a in L if a and a < 180}
    if hard:
        me.set_sharp_from_angle(angle=math.radians(min(hard.values())))
        if len(hard) < len(L):                                                                                       # 布和蜡不留硬边
            mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi); tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot); e = np.empty(len(me.loops), np.int32); me.loops.foreach_get('edge_index', e); soft = ~np.isin(np.repeat(mi, tot), list(hard)); s = me.attributes.get('sharp_edge')
            if s: q = np.empty(len(me.edges), bool); s.data.foreach_get('value', q); q[e[soft]] = False; s.data.foreach_set('value', q)
    return me
def simplify(m, keep):
    """减面，留 keep 成；深浅从最近的原来的点抄过来。远处的东西和化开的蜡用。"""
    import fast_simplification as fs
    from scipy.spatial import cKDTree
    V, Q, T, K = m.arrays(); F = np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int32); P, G = fs.simplify(V.astype(np.float32), F, 1 - keep); return M().add(P, G, K[cKDTree(V).query(P)[1]])
def refine(m, L, where=None):
    """把长过 L 米的边对半切，直到都不长过它：大平面上有了点，才存得下缝里的暗和棱上的亮。形状不变。where(边的中点) 说哪里才切。"""
    V, Q, T, K = m.arrays(); F = np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int64)
    for _ in range(14):
        n = len(V); E = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), -1); long = np.linalg.norm(V[E[..., 0]] - V[E[..., 1]], axis=-1) > L
        if where: long &= where((V[E[..., 0]] + V[E[..., 1]]) / 2)
        if not long.any(): break
        key, inv = np.unique(E[long] @ np.array([n, 1]), return_inverse=True); a, b = key // n, key % n; V = np.vstack([V, (V[a] + V[b]) / 2]); K = np.r_[K, (K[a] + K[b]) / 2]; N = np.full(F.shape, -1); N[long] = n + inv.reshape(-1); c = long.sum(1); out = [F[c == 0]]
        for k in range(3):                                                                                              # 转一转，让被切的边落到固定的位置
            f, q, w = np.roll(F, -k, 1), np.roll(N, -k, 1), np.roll(long, -k, 1); s = (c == 1) & w[:, 0]; f1, q1 = f[s], q[s]; out += [np.c_[f1[:, 0], q1[:, 0], f1[:, 2]], np.c_[q1[:, 0], f1[:, 1], f1[:, 2]]]
            s = (c == 2) & ~w[:, 2]; f1, q1 = f[s], q[s]; out += [np.c_[q1[:, 0], f1[:, 1], q1[:, 1]], np.c_[f1[:, 0], q1[:, 0], q1[:, 1]], np.c_[f1[:, 0], q1[:, 1], f1[:, 2]]]
        s = c == 3; f1, q1 = F[s], N[s]; out += [np.c_[f1[:, 0], q1[:, 0], q1[:, 2]], np.c_[q1[:, 0], f1[:, 1], q1[:, 1]], np.c_[q1[:, 2], q1[:, 1], f1[:, 2]], q1]; F = np.vstack(out)
    g = M(); g.V = [V]; g.T = [F]; g.C = [K]; g.n = len(V); return g
def weld(m, d=1e-4):
    """把重合的点并掉（倒角前用）。"""
    from scipy.spatial import cKDTree
    V, Q, T, K = m.arrays(); k = np.round(V / d).astype(np.int64); _, ix, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); g = M(); g.V = [V[ix]]; g.C = [K[ix]]; g.n = len(ix)
    if len(Q): g.Q = [inv[Q]]
    if len(T): t = inv[T]; g.T = [t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]]
    return g
