"""荆棘：一根根带锥度的弯枝在体素里融成一整块，再直接减到游戏里用的面数。刺根自己会鼓出来，没有互相插着的面。
坐标由用的人定，最后一维 e 是离镜头远近；sym=True 时前后两面一样，只算一半。"""
import numpy as np, numba as nb
from kit import *
@nb.njit(cache=True, fastmath=True, parallel=True)
def _add(D, o, h, P, R, k, q, p, f, g, tw):
    n = len(P); lo = np.empty(3); hi = np.empty(3); m = R.max()*max(1., q)*1.3+k+3*h
    for a in range(3): lo[a] = P[:, a].min()-m; hi[a] = P[:, a].max()+m
    i0 = max(int((lo[0]-o[0])/h), 0); i1 = min(int((hi[0]-o[0])/h)+2, D.shape[0]); j0 = max(int((lo[1]-o[1])/h), 0); j1 = min(int((hi[1]-o[1])/h)+2, D.shape[1]); l0 = max(int((lo[2]-o[2])/h), 0); l1 = min(int((hi[2]-o[2])/h)+2, D.shape[2])
    for i in nb.prange(i0, i1):
        x = o[0]+i*h
        for j in range(j0, j1):
            y = o[1]+j*h
            for l in range(l0, l1):
                z = o[2]+l*h; b = 1e9
                for s in range(n-1):
                    ax, ay, az = P[s, 0], P[s, 1], P[s, 2]; ex, ey, ez = P[s+1, 0]-ax, P[s+1, 1]-ay, P[s+1, 2]-az; L = ex*ex+ey*ey+ez*ez+1e-9; t = ((x-ax)*ex+(y-ay)*ey+(z-az)*ez)/L; t = 0. if t < 0 else (1. if t > 1 else t)
                    vx, vy, vz = x-ax-t*ex, y-ay-t*ey, z-az-t*ez; r = R[s]+(R[s+1]-R[s])*t; c = vx*f[0]+vy*f[1]+vz*f[2]; u = abs(c)/q; w = vx*vx+vy*vy+vz*vz-c*c; w = np.sqrt(w) if w > 0 else 0.
                    if g > 0: r *= 1+g*np.cos(3*np.arctan2(vx, vz)+(s+t)*tw)
                    d = (u**p+w**p)**(1/p)-r
                    if d < b: b = d
                q0 = D[i, j, l]; e = k-abs(q0-b); e = e/k if e > 0 else 0.; D[i, j, l] = min(q0, b)-e*e*k*.25
class Bush:
    def __init__(s, lo, hi, h=1., sym=True): s.h, s.sym = h, sym; s.lo = np.asarray(lo, float); hi = np.asarray(hi, float); s.lo[2] = 0. if sym else s.lo[2]; s.D = np.full(np.ceil((hi-s.lo)/h).astype(int)+1, 60.)
    def add(s, P, R, k=2.4, q=1., p=1.35, n=3, f=(0, 0, 1.), g=0., tw=.9, both=False):
        """P 一串点，R 每点半径；k 和别的枝融得多开，q 沿 f 压扁多少，p 越小截面越像菱形（棱越利）。both：左右各来一份。"""
        P = np.array([(*v, 0.) if len(v) == 2 else v for v in P], float); R = np.broadcast_to(np.asarray(R, float), len(P)); m = len(P); Q = spl(P, n) if m > 2 else P; r = np.interp(np.linspace(0, m-1, len(Q)), np.arange(m), R); f = unit(np.asarray(f, float))
        for sg in ((1, -1) if both else (1,)): _add(s.D, s.lo, s.h, np.ascontiguousarray(Q*[sg, 1, 1]), r.copy(), float(k), float(q), float(p), f*[sg, 1, 1], float(g), float(tw))
        return s
    def horn(s, a, b, r, k=4., bend=(0, 0, 0), q=.85, **o): a, b = (np.array([*v, 0.] if len(v) == 2 else v, float) for v in (a, b)); t = np.array([0, .3, .65, 1.])[:, None]; return s.add(a+(b-a)*t+np.asarray(bend, float)*4*t*(1-t)*.5, r*np.array([1., .74, .36, .02]), k, q, n=2, **o)
    def mesh(s, n, place, ang=32., keep=1):
        import fast_simplification as fs; from skimage.measure import marching_cubes as mc, label
        D = s.D; o = s.lo.copy()
        if s.sym: D = np.concatenate([D[:, :, :0:-1], D], 2); o[2] = -(s.D.shape[2]-1)*s.h
        D = np.pad(D, 1, constant_values=9.); lb, m = label(D < 0, return_num=True)
        if m > keep: c = np.bincount(lb.ravel())[1:]; ok = np.argsort(-c)[:keep]+1; D = np.where((lb > 0) & ~np.isin(lb, ok), .5, D)      # 碎渣扔掉
        V, F, _, _ = mc(D.astype(np.float32), 0.); V = (V-1)*s.h+o; V, F = fs.simplify(V.astype(np.float32), F.astype(np.int32), target_count=int(n)); V = V.astype(float); W = place(V); a = W[F]; vol = np.einsum('ij,ij->i', a[:, 0], np.cross(a[:, 1], a[:, 2])).sum(); F = F if vol > 0 else F[:, ::-1]
        return Mesh(W, F, V[:, :2], None, ang, np.full(len(F), 3)).clean()
