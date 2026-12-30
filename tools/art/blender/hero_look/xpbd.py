"""自己写的布：位置约束，一格 1/60 秒里分几小步。比 Blender 的快几十倍，好反复改样子。"""
import numpy as np, numba as nb, time
from scipy.spatial import cKDTree
def tris(F):
    T = []
    for f in (F.tolist() if isinstance(F, np.ndarray) else F):
        f = list(f)
        if len(f) == 4 and f[2] != f[3]: T += [[f[0], f[1], f[2]], [f[0], f[2], f[3]]]
        else: T.append(f[:3])
    return np.array(T, np.int64)
def edges(F):
    """边（经纬、斜）和隔一格的弯折对"""
    E, D, opp = set(), set(), {}
    for f in (F.tolist() if isinstance(F, np.ndarray) else F):
        f = list(f); f = f[:3] if len(f) == 4 and f[2] == f[3] else f; n = len(f)
        for i in range(n):
            a, b = f[i], f[(i+1) % n]; e = (min(a, b), max(a, b)); E.add(e); opp.setdefault(e, []).append((f[(i-1) % n], f[(i+2) % n]) if n == 4 else (f[(i+2) % 3],)*2)
        if n == 4: D.add((min(f[0], f[2]), max(f[0], f[2]))); D.add((min(f[1], f[3]), max(f[1], f[3])))
    B = set()
    for (a, b), o in opp.items():
        if len(o) == 2:
            p, q = o
            for u in p:
                for v in q:
                    if u != v: B.add((min(u, v), max(u, v)))
    return np.array(sorted(E)), np.array(sorted(D)) if D else np.zeros((0, 2), int), np.array(sorted(B)) if B else np.zeros((0, 2), int)
@nb.njit(cache=True, fastmath=True)
def vnormal(x, T, N, A):
    N[:] = 0.; A[:] = 0.
    for t in range(len(T)):
        a, b, c = T[t]; u = x[b]-x[a]; v = x[c]-x[a]; nx = u[1]*v[2]-u[2]*v[1]; ny = u[2]*v[0]-u[0]*v[2]; nz = u[0]*v[1]-u[1]*v[0]; ar = np.sqrt(nx*nx+ny*ny+nz*nz)/6
        for i in (a, b, c): N[i, 0] += nx; N[i, 1] += ny; N[i, 2] += nz; A[i] += ar
    for i in range(len(x)):
        l = np.sqrt(N[i, 0]**2+N[i, 1]**2+N[i, 2]**2)+1e-12; N[i] /= l
@nb.njit(cache=True, fastmath=True)
def frame(x, v, w, t0, t1, goal, C, L, K, T, bp0, bp1, bn0, bn1, gap, rad, nsub, iters, g, wind, drag, visc, fric, floor, N, A, mass):
    n = len(x); dt = 1/60/nsub; p = np.empty_like(x)
    for s in range(nsub):
        u = (s+1)/nsub; vnormal(x, T, N, A)
        for i in range(n):
            if w[i] == 0.: p[i] = x[i]; continue
            r = wind-v[i]; q = r[0]*N[i, 0]+r[1]*N[i, 1]+r[2]*N[i, 2]; sp = np.sqrt(r[0]*r[0]+r[1]*r[1]+r[2]*r[2]); f = drag*A[i]/mass[i]*abs(q)*q
            h = f*dt; lim = abs(q)*.8
            if h > lim: h = lim
            if h < -lim: h = -lim
            for c in range(3): v[i, c] += h*N[i, c]+visc*A[i]/mass[i]*r[c]*sp*dt
            v[i, 2] -= g*dt
            for c in range(3): p[i, c] = x[i, c]; x[i, c] += v[i, c]*dt
        for i in range(n):
            if goal[i] > 0:
                for c in range(3): tg = t0[i, c]*(1-u)+t1[i, c]*u; x[i, c] += (tg-x[i, c])*(1. if w[i] == 0. else goal[i])
        for it in range(iters):
            for e in range(len(C)):
                a, b = C[e, 0], C[e, 1]; ws = w[a]+w[b]
                if ws == 0.: continue
                dx = x[b, 0]-x[a, 0]; dy = x[b, 1]-x[a, 1]; dz = x[b, 2]-x[a, 2]; l = np.sqrt(dx*dx+dy*dy+dz*dz)+1e-9; k = K[e, 0] if l > L[e] else K[e, 1]; m = (l-L[e])/l*k/ws
                x[a, 0] += dx*m*w[a]; x[a, 1] += dy*m*w[a]; x[a, 2] += dz*m*w[a]; x[b, 0] -= dx*m*w[b]; x[b, 1] -= dy*m*w[b]; x[b, 2] -= dz*m*w[b]
            if it % 2 == 1 or it == iters-1:
                for i in range(n):
                    if w[i] == 0.: continue
                    for k in range(bp0.shape[1]):
                        d = 0.; r2 = 0.
                        for c in range(3): o = x[i, c]-(bp0[i, k, c]*(1-u)+bp1[i, k, c]*u); d += o*(bn0[i, k, c]*(1-u)+bn1[i, k, c]*u); r2 += o*o
                        if d < gap[i] and d > -rad and r2 < rad*rad*4:
                            h = gap[i]-d
                            for c in range(3): x[i, c] += h*(bn0[i, k, c]*(1-u)+bn1[i, k, c]*u)
                            for c in range(3): bv = (bp1[i, k, c]-bp0[i, k, c])/nsub; x[i, c] += (p[i, c]+bv-x[i, c])*fric*.25
                    if x[i, 2] < floor: x[i, 2] = floor; x[i, 0] += (p[i, 0]-x[i, 0])*.2; x[i, 1] += (p[i, 1]-x[i, 1])*.2
        for i in range(n):
            for c in range(3): v[i, c] = (x[i, c]-p[i, c])/dt*.9985
def run(body, bT, cl, wind=None, nsub=10, iters=6, g=9.81, keep=None, floor=.006, knn=3, rad=.05, seed=0):
    """body (格,点,3)、bT 三角；cl: dict(name, fr 每格跟着骨头走的位置, F, pin, mass kg/m², stretch, comp, bend, gap, slack, drag, visc)。wind(f)→(3,) 米/秒"""
    out = {}; nf = len(body); bn = []
    for f in range(nf): N = np.zeros((len(body[f]), 3)); A = np.zeros(len(body[f])); vnormal(np.ascontiguousarray(body[f], np.float64), bT, N, A); bn.append(N)
    trees = [cKDTree(b) for b in body]
    for c in cl:
        fr = np.asarray(c['fr'], np.float64); F = c['F']; T = tris(F); E, D, B = edges(F); R = np.asarray(c.get('rest', fr[0]), float); ln = lambda P: np.linalg.norm(R[P[:, 1]]-R[P[:, 0]], axis=1) if len(P) else np.zeros(0); sl = 1+np.asarray(c.get('slack', 0.), float); se = (lambda P: sl if sl.ndim == 0 else (sl[P[:, 0]]+sl[P[:, 1]])/2 if len(P) else np.zeros(0))
        C_ = np.vstack([E, D, B]).astype(np.int64); L = np.r_[ln(E)*se(E), ln(D)*se(D), ln(B)*se(B)]; k1, k2, k3 = c.get('stretch', .95), c.get('shear', .35), c.get('bend', .06); cp = c.get('comp', .6); K = np.vstack([np.tile([k1, k1*cp], (len(E), 1)), np.tile([k2, k2*cp], (len(D), 1)), np.tile([c.get('bmax', .3), k3], (len(B), 1))]); o = np.random.default_rng(1).permutation(len(C_)); C_, L, K = C_[o], L[o], K[o]
        pin = np.asarray(c['pin'], float); w = np.where(pin >= .999, 0., 1.); goal = np.where(pin >= .999, 1., pin*.25); n = len(pin); N = np.zeros((n, 3)); A = np.zeros(n); x = fr[0].copy(); v = np.zeros_like(x); vnormal(x, T, N, A); mass = A*c.get('mass', .3)+1e-6; gap = np.broadcast_to(np.asarray(c.get('gap', .006), float), (n,)).copy(); res = []
        for f in range(nf):
            a, b = max(f-1, 0), f; j = trees[b].query(x+(fr[b]-fr[a])*0, k=knn, workers=-1)[1]; W = np.zeros(3) if wind is None else np.asarray(wind(f), float)
            frame(x, v, w, fr[a], fr[b], goal, C_, L, K, T, body[a][j], body[b][j], bn[a][j], bn[b][j], gap, rad, nsub, iters, g, W, c.get('drag', 1.0), c.get('visc', .02), c.get('fric', .5), floor, N, A, mass)
            if f < c.get('calm', 0): v *= .04      # 头几格先把压进身子的布慢慢顶出来，别弹飞
            if keep is None or f in keep: res.append(x.copy())
        out[c['name']] = np.array(res)
    return out
