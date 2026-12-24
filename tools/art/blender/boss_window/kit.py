"""造型小工具：放样曲面、甲片的厚度和压边、扫掠的线脚、尖刺、带破口的布片。全是 numpy，出来就是游戏里用的面数。

写形状用参考图的像素：点写成 (x, y, d)，x、y 就是图上的位置，d 是往镜头这边凸出来多少。
p3() 换成模型坐标：X 朝他的左手（图的右边），脸朝 -Y，Z 向上，地面是 0。换成米只在 export.py。"""
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
CX, GY = 405., 1135.
def p3(P): P = np.asarray(P, float); return np.stack([P[..., 0]-CX, -P[..., 2], GY-P[..., 1]], -1)
def px(V): V = np.asarray(V, float); return np.stack([V[..., 0]+CX, GY-V[..., 2], -V[..., 1]], -1)
def unit(v, ax=-1): return v/np.maximum(np.linalg.norm(v, axis=ax, keepdims=True), 1e-12)
def sm(x, a=0., b=1.): t = np.clip((np.asarray(x, float)-a)/(b-a), 0, 1); return t*t*(3-2*t)
def lerp(a, b, t): return a+(b-a)*t
def rot(ax, deg):
    a = np.radians(deg); x, y, z = unit(np.asarray(ax, float)); c, s = np.cos(a), np.sin(a); C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])

# ---------------------------------------------------------------- 网格
class Mesh:
    """V 点，F 三角面，uv 每个点在这片上的位置（像素单位，上色时画花纹用），e 离片边多远。"""
    def __init__(s, V, F, uv=None, e=None, ang=40., side=None):
        s.V = np.asarray(V, float).reshape(-1, 3); s.F = np.asarray(F, int).reshape(-1, 3); n = len(s.V)
        s.uv = np.zeros((n, 2)) if uv is None else np.asarray(uv, float).reshape(-1, 2); s.e = np.full(n, 99.) if e is None else np.asarray(e, float).ravel(); s.ang = ang
        s.side = np.zeros(len(s.F), np.int8) if side is None else np.asarray(side, np.int8)      # 0 外面 1 里面 2 边 3 体素融出来的荆棘
    def copy(s): return Mesh(s.V.copy(), s.F.copy(), s.uv.copy(), s.e.copy(), s.ang, s.side.copy())
    def mirror(s, x=0.): m = s.copy(); m.V[:, 0] = 2*x-m.V[:, 0]; m.F = m.F[:, ::-1].copy(); return m
    def move(s, d): m = s.copy(); m.V = m.V+np.asarray(d, float); return m
    def turn(s, R, c=(0, 0, 0)): m = s.copy(); c = np.asarray(c, float); m.V = (m.V-c)@np.asarray(R).T+c; return m
    def flip(s): m = s.copy(); m.F = m.F[:, ::-1].copy(); return m
    def clean(s, eps=1e-9):
        a = s.V[s.F]; ar = np.linalg.norm(np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]), axis=1); k = ar > eps; s.F = s.F[k]; s.side = s.side[k]; return s
def join(*ms):
    ms = [m for m in (ms[0] if len(ms) == 1 and isinstance(ms[0], (list, tuple)) else ms) if m is not None and len(m.F)]; o = np.r_[0, np.cumsum([len(m.V) for m in ms])]
    return Mesh(np.vstack([m.V for m in ms]), np.vstack([m.F+k for m, k in zip(ms, o)]), np.vstack([m.uv for m in ms]), np.concatenate([m.e for m in ms]), min(m.ang for m in ms), np.concatenate([m.side for m in ms]))
def weld(m, eps=1e-4):
    k = np.round(m.V/eps).astype(np.int64); _, i, r = np.unique(k, axis=0, return_index=True, return_inverse=True); r = r.ravel(); F = r[m.F]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); return Mesh(m.V[i], F[ok], m.uv[i], m.e[i], m.ang, m.side[ok])
def orient(m, eps=1e-3):
    """把面的正反理顺：连着的面朝同一边，封口的壳一律朝外（按体积的正负）。"""
    V = m.V; _, w = np.unique(np.round(V/eps).astype(np.int64), axis=0, return_inverse=True); f = w.ravel()[m.F]; K = f.max()+1; n = len(f); e = np.stack([f, np.roll(f, -1, 1)], -1).reshape(-1, 2); lo, hi = e.min(1), e.max(1); key = lo*K+hi; good = lo != hi; o = np.argsort(key, kind='stable'); o = o[good[o]]; k = key[o]; st = np.r_[0, np.flatnonzero(np.diff(k))+1, len(k)]; two = np.flatnonzero(np.diff(st) == 2); a, b = o[st[two]], o[st[two]+1]; fa, fb = a//3, b//3; odd = (e[a, 0] == e[b, 0]).astype(np.int8); nb = [[] for _ in range(n)]
    for i, j, p in zip(fa.tolist(), fb.tolist(), odd.tolist()): nb[i].append((j, p)); nb[j].append((i, p))
    fl = np.full(n, -1, np.int8); comp = np.zeros(n, int); c = 0
    for s0 in range(n):
        if fl[s0] >= 0: continue
        fl[s0] = 0; comp[s0] = c; q = [s0]
        while q:
            i = q.pop()
            for j, p in nb[i]:
                if fl[j] < 0: fl[j] = fl[i] ^ p; comp[j] = c; q.append(j)
        c += 1
    F = np.where((fl == 1)[:, None], m.F[:, ::-1], m.F); T = V[F]; ar = np.linalg.norm(np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]), axis=1)+1e-12; W = np.bincount(comp, ar, c); C = np.stack([np.bincount(comp, T.mean(1)[:, i]*ar, c)/W for i in range(3)], 1); q = T-C[comp][:, None]; vol = np.bincount(comp, np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])), c); r = m.copy(); r.F = np.where((vol[comp] < 0)[:, None], F[:, ::-1], F).copy(); return r
def normals(m):
    """每个角的法线：和相邻面夹角小于 m.ang 的合起来，按面积加权。返回拆开后的 V, N, F, uv, e。"""
    w = np.round(m.V*2e3).astype(np.int64); _, r = np.unique(w, axis=0, return_inverse=True); r = r.ravel(); a = m.V[m.F]; fn = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); ar = np.linalg.norm(fn, axis=1); nn = fn/np.maximum(ar, 1e-12)[:, None]; c = np.cos(np.radians(m.ang))
    fc = np.repeat(np.arange(len(m.F)), 3); vc = r[m.F.ravel()]; o = np.argsort(vc, kind='stable'); vs = vc[o]; st = np.r_[0, np.flatnonzero(np.diff(vs))+1, len(vs)]; N = np.zeros((len(vc), 3)); wt = np.minimum(ar, np.percentile(ar, 90) if len(ar) else 1)+1e-9
    for s, e in zip(st[:-1], st[1:]):
        k = o[s:e]; f = fc[k]; q = nn[f]; G = (q@q.T) > c; N[k] = (G*wt[f][None])@q
    N = unit(N); key = np.c_[m.F.ravel(), np.round(N*200).astype(int)]; _, i, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = m.F.ravel()[i]; return m.V[vi], N[i], inv.reshape(-1, 3), m.uv[vi], m.e[vi]

# ---------------------------------------------------------------- 曲线和放样
def spl(P, n, crease=(), k=.75, closed=False, kind='c'):
    """过点的样条。n：每段几格（数或列表）；crease：哪几个点是硬拐角。返回点列。"""
    P = np.asarray(P, float); m = len(P); 
    if closed: P = np.vstack([P, P[:1]]); m += 1
    n = [n]*(m-1) if np.isscalar(n) else list(n); br = sorted({0, m-1, *[c % (m if not closed else m-1) for c in crease]}); out = []
    if closed and not crease:
        t = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-9)**k)]; f = CubicSpline(t, P, bc_type='periodic'); return np.vstack([f(np.linspace(t[i], t[i+1], n[i], endpoint=False)) for i in range(m-1)])
    for a, b in zip(br[:-1], br[1:]):
        Q = P[a:b+1]; t = np.r_[0, np.cumsum(np.maximum(np.linalg.norm(np.diff(Q, axis=0), axis=1), 1e-9)**k)]
        f = (lambda x, Q=Q, t=t: Q[0]+(Q[1]-Q[0])*(x/t[-1])[:, None]) if len(Q) == 2 else (CubicSpline(t, Q, bc_type='natural') if kind == 'c' else PchipInterpolator(t, Q))
        for i in range(b-a): out.append(f(np.linspace(t[i], t[i+1], n[a+i], endpoint=False)))
    if not closed: out.append(P[-1:])
    return np.vstack(out)
def loft(C, nu, nv, cu=(), cv=(), closed=False, k=.75):
    """控制点 (行, 列, 3) → 细网格。行往下、列往右，从外面看。cu/cv：哪几行、哪几列是硬棱。"""
    C = np.asarray(C, float); A = np.stack([spl(C[:, j], nu, cu, k) for j in range(C.shape[1])], 1); return np.stack([spl(A[i], nv, cv, k, closed) for i in range(len(A))], 0)
def resample(P, n, t=None):
    """按弧长重新取 n 个点（或给定 0..1 的位置）。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.linspace(0, 1, n) if t is None else np.asarray(t, float); return np.stack([np.interp(u*s[-1], s, P[:, i]) for i in range(P.shape[1])], 1)
def gfaces(ni, nj, o=0, closed=False):
    i, j = np.mgrid[0:ni-1, 0:(nj if closed else nj-1)]; a = i*nj+j; b = i*nj+(j+1) % nj; c, d = a+nj, b+nj; return np.stack([np.stack([a, c, d], -1), np.stack([a, d, b], -1)], 2).reshape(-1, 3)+o      # 行往下、列往右 → 从外面看逆时针
def gridn(G, closed=False):
    """网格每点的外法线（下 × 右）。"""
    di = np.gradient(G, axis=0) if len(G) > 2 else np.repeat(G[-1:]-G[:1], len(G), 0); dj = (np.roll(G, -1, 1)-np.roll(G, 1, 1)) if closed else (np.gradient(G, axis=1) if G.shape[1] > 2 else np.repeat(G[:, -1:]-G[:, :1], G.shape[1], 1)); n = np.cross(di, dj); bad = np.linalg.norm(n, axis=-1) < 1e-9
    if bad.any():      # 收成尖的地方借旁边的
        for _ in range(6):
            if not bad.any(): break
            q = np.zeros_like(n); 
            for ax, s in ((0, 1), (0, -1), (1, 1), (1, -1)): q += np.where(np.roll(bad, s, ax)[..., None], 0, unit(np.roll(n, s, ax)))
            n = np.where(bad[..., None], q, n); bad = np.linalg.norm(n, axis=-1) < 1e-9
    return unit(n)
def arcs(G):
    """网格上每点的弧长坐标 (横, 竖)。"""
    a = np.concatenate([np.zeros((G.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2), 1)], 1); b = np.concatenate([np.zeros((1, G.shape[1])), np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2), 0)], 0); return a, b
def gmesh(G, closed=False, ang=40., uv=None, e=None):
    a, b = arcs(G); uv = np.stack([a, b], -1) if uv is None else uv
    if closed:      # 接缝处另起一列，免得花纹坐标跳回去
        G = np.concatenate([G, G[:, :1]], 1); a, b = arcs(G); uv = np.stack([a, b], -1); e = None if e is None else np.concatenate([e, e[:, :1]], 1)
    return Mesh(G.reshape(-1, 3), gfaces(*G.shape[:2]), uv.reshape(-1, 2), None if e is None else e.reshape(-1), ang)
def edgein(G, side, ds, hs):
    """在一条边里加几道线：ds 离边多远，hs 抬多高（压边的凸起）。side: t b l r。"""
    if side in 'lr': return edgein(G.swapaxes(0, 1), 't' if side == 'l' else 'b', ds, hs).swapaxes(0, 1)
    if side == 'b': return edgein(G[::-1], 't', ds, hs)[::-1]
    ds = np.asarray(ds, float); w = ds[-1]; out = np.zeros((len(ds)+len(G)-1, G.shape[1], 3))
    for j in range(G.shape[1]):
        P = G[:, j]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = max(s[-1], 1e-6); k = min(1., .45*L/w) if w else 1.; q = np.r_[ds*k, w*k+(L-w*k)*((s[1:])/L)]; out[:, j] = np.stack([np.interp(q, s, P[:, i]) for i in range(3)], 1)
    return out
def panel(G, t=4., rim=None, w=5., h=1.6, inner=True, closed=False, ang=40., back=None, walls='tblr'):
    """一块甲片：外面 + 压边 + 边厚 + 里面。
    G 外表面 (行, 列, 3)；rim 哪几条边有凸起的压边，如 'tb'；w、h 压边的宽和高；inner=False 里面看不见时只卷一道边；walls 哪几条边要边厚。"""
    rim = '' if rim is None else rim; R = G; H = None; prof = np.array([0, .16, .5, .84, 1.])*w; hp = np.array([.35, 1., 1.12, 1., 0.])*h
    order = [s for s in 'tblr' if s in rim]
    n0 = {}
    for s in order: R = edgein(R, s, prof, hp)
    a, b = arcs(R); La, Lb = a[:, -1:], b[-1:]; d = dict(t=b, b=Lb-b, l=a, r=La-a); hh = np.zeros(R.shape[:2])
    for s in order:
        k = 'tblr'.index(s); m = len(prof); q = np.zeros(R.shape[:2]); 
        if s == 't': q[:m] = hp[:, None]
        if s == 'b': q[-m:] = hp[::-1, None]
        if s == 'l': q[:, :m] = hp[None]
        if s == 'r': q[:, -m:] = hp[::-1][None]
        hh = np.maximum(hh, q)
    N = gridn(R, closed); O = R+N*hh[..., None]; sides = [s for s in ('tb' if closed else 'tblr')]; e = np.min([d[s] for s in sides], 0); ms = [gmesh(O, closed, ang, None, e)]
    if t:
        N2 = N if back is None else np.broadcast_to(unit(np.asarray(back, float)), N.shape); I = R-N2*t if inner is True else None
        ni, nj = R.shape[:2]; loop = [(0, j) for j in range(nj)]+[(i, nj-1) for i in range(1, ni)]+[(ni-1, j) for j in range(nj-2, -1, -1)]+[(i, 0) for i in range(ni-2, 0, -1)]
        def strip(ix, cl):
            ii, jj = np.array(ix).T; A = O[ii, jj]; B = R[ii, jj]-N2[ii, jj]*t; inn = unit((R[ii, jj]-R[np.clip(ii, 1, ni-2), np.clip(jj, 1, nj-2)] if not closed else R[ii, jj]-R[np.clip(ii, 1, ni-2), jj])+1e-9); M = (A+B)/2+inn*0
            rows = [A, B] if inner is True else [A, B, B-inn*min(6., 1.5*t)]
            return gmesh(np.stack(rows, 0)[:, ::-1], cl, ang)
        if closed: ms += [strip([(0, j) for j in range(nj)], True)]*('t' in walls)+[strip([(ni-1, j) for j in range(nj-1, -1, -1)], True)]*('b' in walls)
        elif len(walls) == 4: ms.append(strip(loop, True))
        else:
            E_ = dict(t=[(0, j) for j in range(nj)], r=[(i, nj-1) for i in range(ni)], b=[(ni-1, j) for j in range(nj-1, -1, -1)], l=[(i, 0) for i in range(ni-1, -1, -1)]); ms += [strip(E_[k], False) for k in 'trbl' if k in walls]
        for q in ms[1:]: q.side[:] = 2; q.e[:] = 0
        if I is not None:
            mi = gmesh(I, closed, ang).flip(); mi.side[:] = 1; mi.e = ms[0].e.copy(); ms.append(mi)
    r = join(ms); r.ang = ang; return r.clean()
def chamfer(G, cols=(), rows=(), w=1.6, k=.35):
    """硬棱倒一道窄边：把那一列换成三列，中间那列压下去一点，亮边就出来了。"""
    for ax, idx in ((1, cols), (0, rows)):
        if ax == 0: G = G.swapaxes(0, 1)
        out = []; n = G.shape[1]; idx = [i % n for i in idx]
        for j in range(n):
            if j in idx and 0 < j < n-1:
                a, c, b = G[:, j-1], G[:, j], G[:, j+1]; da, db = np.linalg.norm(a-c, axis=1, keepdims=True), np.linalg.norm(b-c, axis=1, keepdims=True); A = c+(a-c)*np.minimum(w/np.maximum(da, 1e-6), .45); B = c+(b-c)*np.minimum(w/np.maximum(db, 1e-6), .45); out += [A, c*(1-k)+(A+B)/2*k, B]
            else: out.append(G[:, j])
        G = np.stack(out, 1)
        if ax == 0: G = G.swapaxes(0, 1)
    return G

# ---------------------------------------------------------------- 线脚、管子、刺
def frames(P, up=None, closed=False):
    """沿线的坐标架：T 前进，U 侧，W 上。up 给定时 W 尽量朝 up。"""
    P = np.asarray(P, float); T = unit(np.roll(P, -1, 0)-np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); 
    if up is not None: up = np.broadcast_to(np.asarray(up, float), P.shape); U = unit(np.cross(T, up)); return T, U, unit(np.cross(U, T))
    U = np.zeros_like(P); r = np.array([0, -1., 0]) if abs(T[0][1]) < .9 else np.array([1., 0, 0]); U[0] = unit(np.cross(T[0], r))
    for i in range(1, len(P)): u = U[i-1]-T[i]*(U[i-1]@T[i]); U[i] = unit(u)
    return T, U, np.cross(U, T)
def sweep(P, prof, up=None, scale=None, closed=False, cap=True, ang=40., twist=None):
    """剖面 prof (k,2) 沿线走：第一列往侧，第二列往上。scale 每点放大多少（数或 (n,2)）。"""
    P = np.asarray(P, float); T, U, W = frames(P, up, closed); n = len(P); s = np.ones((n, 2)) if scale is None else np.broadcast_to(np.asarray(scale, float).reshape(n, -1), (n, 2)); prof = np.asarray(prof, float); Q = np.broadcast_to(prof, (n, *prof.shape)).copy()
    if twist is not None: a = np.radians(np.broadcast_to(twist, n)); c, si = np.cos(a), np.sin(a); Q = np.stack([Q[..., 0]*c[:, None]-Q[..., 1]*si[:, None], Q[..., 0]*si[:, None]+Q[..., 1]*c[:, None]], -1)
    G = P[:, None]+U[:, None]*(Q[..., :1]*s[:, None, :1])+W[:, None]*(Q[..., 1:]*s[:, None, 1:]); G = np.concatenate([G, G[:1]], 0) if closed else G
    A = np.sum(prof[:, 0]*np.roll(prof[:, 1], -1)-np.roll(prof[:, 0], -1)*prof[:, 1]); G = G if A > 0 else G[:, ::-1]; m = gmesh(G, True, ang)
    if cap and not closed:
        k = len(prof); ms = [m]
        for g, f in ((G[0], False), (G[-1], True)): 
            if np.linalg.norm(g-g.mean(0), axis=1).max() < .05: continue
            c = Mesh(np.vstack([g, g.mean(0)]), [[(i+1) % k, i, k] if f else [i, (i+1) % k, k] for i in range(k)], ang=ang); ms.append(c)
        m = join(ms); m.ang = ang
    m.e[:] = 99; return m.clean()
def ring(n, rx=1., ry=None, ph=0.): a = np.linspace(0, 2*np.pi, n, endpoint=False)+np.radians(ph); return np.stack([np.cos(a)*rx, np.sin(a)*(rx if ry is None else ry)], 1)
def tube(P, r, n=8, up=None, **k): P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), len(P)); return sweep(P, ring(n, 1., ph=180/n), up, np.stack([r, r], 1), **k)
def spike(a, b, w, th=None, bend=(0, 0, 0), up=(0, -1, 0), n=4, p=1.35, sides=4, base=1., ang=28.):
    """一根刺：从 a 到尖 b，根部半宽 w、半厚 th，bend 是中段往哪边鼓，p>1 时边往里凹（越大越像拔出来的尖）。"""
    a, b, bend = (np.asarray(q, float) for q in (a, b, bend)); t = np.linspace(0, 1, n+1); P = a+(b-a)*t[:, None]+bend*(4*t*(1-t))[:, None]*.5; th = w*.6 if th is None else th; s = (1-t)**p; s[-1] = 0; r = ring(sides, 1.) if sides != 3 else np.array([[1, -.5], [0, 1.], [-1, -.5]]); return sweep(P, r, up, np.stack([w*s*base, th*s], 1)+1e-5, cap=False, ang=ang)
def revolve(prof, n=16, ax=(0, 0, 1), c=(0, 0, 0), ang=35., sq=1.):
    """(半径, 高) 的剖面转一圈。"""
    prof = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, n, endpoint=False); ax = unit(np.asarray(ax, float)); u = unit(np.cross(ax, [0, 1, 0] if abs(ax[1]) < .9 else [1, 0, 0])); v = np.cross(ax, u)
    G = np.asarray(c, float)+ax*prof[:, None, 1:2]+(u*np.cos(a)[:, None]+v*np.sin(a)[:, None]*sq)[None]*prof[:, None, :1]; m = gmesh(G, True, ang); a0 = m.V[m.F]; 
    if ((np.cross(a0[:, 1]-a0[:, 0], a0[:, 2]-a0[:, 0])*(a0.mean(1)-m.V.mean(0))).sum()) < 0: m = m.flip()
    return m.clean()

# ---------------------------------------------------------------- 按轮廓切出来的片
def inpoly(q, P):
    q = np.asarray(q, float); x, y = q[:, 0], q[:, 1]; P = np.asarray(P, float); c = np.zeros(len(q), bool); j = len(P)-1
    for i in range(len(P)): 
        k = (P[i, 1] > y) != (P[j, 1] > y); 
        if k.any(): c ^= k & (x < (P[j, 0]-P[i, 0])*(y-P[i, 1])/((P[j, 1]-P[i, 1]) or 1e-12)+P[i, 0])
        j = i
    return c
def polydist(q, L, closed=True):
    """点到折线的距离。"""
    q = np.asarray(q, float); L = np.asarray(L, float); A = L if closed else L[:-1]; B = np.roll(L, -1, 0) if closed else L[1:]; d = np.full(len(q), 1e9)
    for a, b in zip(A, B): e = b-a; t = np.clip(((q-a)@e)/max(e@e, 1e-12), 0, 1); d = np.minimum(d, np.hypot(*(q-a-t[:, None]*e).T))
    return d
def cutmesh(outline, holes=(), lines=(), step=(8., 8.), pts=None, scale=(1., 1.), keep=.45):
    """平面轮廓（可带洞、带要压出来的线）切成三角。step 里面撒点的间距，scale 先把平面拉伸再连（竖着的褶子用）。返回 点, 面, 边上点的环。"""
    import triangle as tr
    sc = np.asarray(scale, float); O = [np.asarray(p, float) for p in (outline, *holes)]; P = []; S = []; o = 0; ringi = []
    for p in O: n = len(p); P.append(p); S.append(np.stack([np.arange(n), (np.arange(n)+1) % n], 1)+o); ringi.append(np.arange(n)+o); o += n
    for l in lines: l = np.asarray(l, float); n = len(l); P.append(l); S.append(np.stack([np.arange(n-1), np.arange(1, n)], 1)+o); o += n
    B = np.vstack(P); lo, hi = O[0].min(0), O[0].max(0)
    if pts is None:
        gx = np.arange(lo[0]+step[0]*.5, hi[0], step[0]); gy = np.arange(lo[1]+step[1]*.5, hi[1], step[1]); X, Y = np.meshgrid(gx, gy); X = X+(np.arange(len(gy)) % 2)[:, None]*step[0]*.5; pts = np.stack([X.ravel(), Y.ravel()], 1)
    pts = np.asarray(pts, float).reshape(-1, 2)
    if len(pts):
        k = inpoly(pts, O[0]); 
        for h in O[1:]: k &= ~inpoly(pts, h)
        pts = pts[k]; st = np.asarray(step, float); d = np.min([polydist(pts/st, l/st, c) for l, c in [(p, True) for p in O]+[(np.asarray(l, float), False) for l in lines]], 0) if len(pts) else np.zeros(0); pts = pts[d > keep]
    d = dict(vertices=np.vstack([B, pts])*sc, segments=np.vstack(S)); hs = []
    for h in O[1:]:
        import shapely.geometry as sg; hs.append(np.array(sg.Polygon(h).representative_point().coords[0])*sc)
    if hs: d['holes'] = np.array(hs)
    T = tr.triangulate(d, 'p'); V = T['vertices']/sc; F = T['triangles']; a = V[F]; ar = (a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 2, 0]-a[:, 0, 0])*(a[:, 1, 1]-a[:, 0, 1]); F = np.where((ar > 0)[:, None], F[:, ::-1], F); return V, F, ringi      # y 向下的平面：翻成从外面看逆时针
def slab(q, F, rings, S, t=3., N=None, inner=True, ang=40., bev=0., uv=None, holesides=True, taper=0.):
    """平面片 (q,F) 通过 S(q)->3D 弯起来，给厚度。N(q) 外法线（不给就从面上算）。"""
    V = S(q); m = Mesh(V, F, q if uv is None else uv, np.min([polydist(q, q[r]) for r in rings], 0), ang)
    if not t: return m
    if N is None:
        a = V[F]; fn = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); n = np.zeros_like(V)
        for i in range(3): np.add.at(n, F[:, i], fn)
        n = unit(n)
    else: n = N(q)
    B = V-n*(t*np.clip(m.e/taper, 0, 1)[:, None] if taper else t); ms = [m]
    for k, r in enumerate(rings):
        if taper or k and not holesides: continue      # taper：布，边上薄到两层合成一条线，不用封边
        a = q[r]; ar = np.sum(a[:, 0]*np.roll(a[:, 1], -1)-np.roll(a[:, 0], -1)*a[:, 1]); r2 = r if (ar < 0) == (k == 0) else r[::-1]; G = np.stack([V[r2], B[r2]], 0); w = gmesh(G[:, ::-1], True, ang); w.side[:] = 2; w.e[:] = 0; ms.append(w)
    if inner: b = Mesh(B, F[:, ::-1], m.uv, m.e, ang, np.ones(len(F))); ms.append(b)
    r = join(ms); r.ang = ang; return r.clean()
def surf(G):
    """密网格当成曲面：给 (u,v)∈[0,1]² 取点。u 横 v 竖。"""
    from scipy.ndimage import map_coordinates as mc
    ni, nj = G.shape[:2]
    def f(q): q = np.asarray(q, float); c = np.stack([np.clip(q[:, 1], 0, 1)*(ni-1), np.clip(q[:, 0], 0, 1)*(nj-1)]); return np.stack([mc(G[..., k], c, order=1, mode='nearest') for k in range(3)], 1)
    return f
def rng(s): return np.random.default_rng(int(s)+1000)
