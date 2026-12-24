"""噪声、碎裂胞格、折线距离场（numba）。坐标单位都是“三视图像素”。"""
import numpy as np, numba as nb

@nb.njit(cache=True, inline='always')
def _h(i, j, s):
    n = np.uint32(i*374761393+j*668265263+s*362437); n = (n ^ (n >> np.uint32(13)))*np.uint32(1274126177); n ^= n >> np.uint32(16); return np.float32(n & np.uint32(0xffffff))/np.float32(16777215.0)
@nb.njit(cache=True, fastmath=True, parallel=True)
def _val(X, Y, s, O):
    for k in nb.prange(X.size):
        x = X.flat[k]; y = Y.flat[k]; i = int(np.floor(x)); j = int(np.floor(y)); f = x-i; g = y-j; f = f*f*f*(f*(f*6-15)+10); g = g*g*g*(g*(g*6-15)+10)
        O.flat[k] = ((_h(i, j, s)*(1-f)+_h(i+1, j, s)*f)*(1-g)+(_h(i, j+1, s)*(1-f)+_h(i+1, j+1, s)*f)*g)*2-1
def fbm(X, Y, size, seed=0, octv=4, gain=.5):
    """-1..1 左右的分形噪声；size = 最大一层的格子大小。"""
    X = np.ascontiguousarray(X, np.float32); Y = np.ascontiguousarray(Y, np.float32); r = np.zeros(X.shape, np.float32); a = 1.; tot = 0.; f = 1./size; O = np.empty(X.shape, np.float32)
    for o in range(octv): _val(X*np.float32(f)+np.float32(17.3*o), Y*np.float32(f)-np.float32(9.1*o), seed*31+o, O); r += O*np.float32(a); tot += a*a; a *= gain; f *= 2.03
    return r/np.float32(np.sqrt(tot)*.62)

@nb.njit(cache=True, fastmath=True, parallel=True)
def _vor(X, Y, s, jit, D, C, E):
    h, w = X.shape
    for a in nb.prange(h):
        for b in range(w):
            x = X[a, b]; y = Y[a, b]; i = int(np.floor(x)); j = int(np.floor(y)); best = 1e9; bi = 0; bj = 0; bx = 0.; by = 0.
            for q in range(-2, 3):
                for p in range(-2, 3):
                    cx = i+p+.5+jit*(_h(i+p, j+q, s)-.5)-x; cy = j+q+.5+jit*(_h(i+p, j+q, s+7)-.5)-y; d = cx*cx+cy*cy
                    if d < best: best = d; bi = i+p; bj = j+q; bx = cx; by = cy
            e = 1e9; oi = 0; oj = 0
            for q in range(-3, 4):
                for p in range(-3, 4):
                    ii = i+p; jj = j+q
                    if ii == bi and jj == bj: continue
                    cx = ii+.5+jit*(_h(ii, jj, s)-.5)-x; cy = jj+.5+jit*(_h(ii, jj, s+7)-.5)-y; dx = cx-bx; dy = cy-by; l = np.sqrt(dx*dx+dy*dy)
                    if l < 1e-6: continue
                    t = ((cx+bx)*dx+(cy+by)*dy)*.5/l
                    if t < e: e = t; oi = ii; oj = jj
            D[a, b] = e; C[a, b] = _h(bi, bj, s+13); u = min(bi*7919+bj, oi*7919+oj); v = max(bi*7919+bj, oi*7919+oj); E[a, b] = _h(u, v, s+29)
def cells(X, Y, size, seed=0, jit=.95, warp=0., wsize=None, asp=1.):
    """碎裂胞格。返回：到最近裂边的距离、每块的随机数、每条边的随机数（用来去掉一部分边或变粗细）。asp>1 = 胞格竖着拉长。"""
    X = np.asarray(X, np.float32); Y = np.asarray(Y, np.float32)
    if warp: ws = wsize or size*.6; X, Y = X+warp*fbm(X, Y, ws, seed+101, 4, .55), Y+warp*fbm(X, Y, ws, seed+202, 4, .55)
    D = np.empty(X.shape, np.float32); C = np.empty_like(D); E = np.empty_like(D); _vor(np.ascontiguousarray(X/np.float32(size)), np.ascontiguousarray(Y/np.float32(size*asp)), seed, jit, D, C, E); return D*size, C, E

@nb.njit(cache=True, fastmath=True)
def _seg(P, A, off, D, B, T, R, y0, x0, tpu):
    h, w = D.shape
    for l in range(len(off)-1):
        for k in range(off[l], off[l+1]-1):
            ax, ay, bx, by = P[k, 0], P[k, 1], P[k+1, 0], P[k+1, 1]; wa, wb = A[k], A[k+1]; m = R+max(wa, wb); dx = bx-ax; dy = by-ay; L2 = dx*dx+dy*dy+1e-12
            X0 = max(int((min(ax, bx)-m-x0)*tpu), 0); X1 = min(int((max(ax, bx)+m-x0)*tpu)+1, w-1); Y0 = max(int((min(ay, by)-m-y0)*tpu), 0); Y1 = min(int((max(ay, by)+m-y0)*tpu)+1, h-1)
            for j in range(Y0, Y1+1):
                y = (j+.5)/tpu+y0
                for i in range(X0, X1+1):
                    x = (i+.5)/tpu+x0; t = ((x-ax)*dx+(y-ay)*dy)/L2; t = min(max(t, 0.), 1.); ex = x-ax-t*dx; ey = y-ay-t*dy; d = np.sqrt(ex*ex+ey*ey)-(wa+(wb-wa)*t)
                    if d < D[j, i]: D[j, i] = d; B[j, i] = l; T[j, i] = k+t
def lines(Ls, shape, tpu, org=(0, 0), R=6.0):
    """折线组 → 画布上每个像素到线边的距离（减去半宽，线里为负）、线号、线上位置。Ls=[(点(m,2) 单位, 半宽(m))]。"""
    D = np.full(shape, R, np.float32); B = np.full(shape, -1, np.int32); T = np.zeros(shape, np.float32)
    Ls = [(np.asarray(p, float), np.broadcast_to(np.asarray(w, float), (len(p),))) for p, w in Ls if len(p) > 1]
    if not Ls: return D, B, T
    P = np.vstack([p for p, _ in Ls]); A = np.concatenate([w for _, w in Ls]); off = np.r_[0, np.cumsum([len(p) for p, _ in Ls])]; _seg(np.ascontiguousarray(P), np.ascontiguousarray(A), off.astype(np.int64), D, B, T, R, org[1], org[0], float(tpu)); T = np.where(B >= 0, T-off[np.maximum(B, 0)], 0).astype(np.float32); return D, B, T
def resample(P, step, closed=False):
    P = np.asarray(P, float); P = np.vstack([P, P[:1]]) if closed else P; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(2, int(round(s[-1]/step))+1); u = np.linspace(0, s[-1], n); Q = np.stack([np.interp(u, s, P[:, k]) for k in range(P.shape[1])], 1); return Q[:-1] if closed else Q
def rough(P, amp, step=.5, seed=0, big=6.):
    """把一条折线加上碎裂的小折：先重取样，再沿法向抖（大折 + 小折）。"""
    Q = resample(P, step); n = len(Q)
    if n < 4: return Q
    r = np.random.default_rng(seed); T = np.gradient(Q, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9); N = np.stack([-T[:, 1], T[:, 0]], 1); s = np.arange(n)*step; d = np.zeros(n)
    for f, a in ((big, 1.), (big*.42, .55), (big*.17, .30)): k = int(s[-1]/f)+3; d += np.interp(s/f+r.random(), np.arange(k+1), r.uniform(-1, 1, k+1))*a
    e = np.minimum(np.minimum(s, s[-1]-s)/(big*.4), 1); return Q+N*(d*amp*e)[:, None]

@nb.njit(cache=True, inline='always')
def _h3(i, j, k, s):
    n = np.uint32(i*374761393+j*668265263+k*1440662683+s*362437); n = (n ^ (n >> np.uint32(13)))*np.uint32(1274126177); n ^= n >> np.uint32(16); return np.float32(n & np.uint32(0xffffff))/np.float32(16777215.0)
@nb.njit(cache=True, fastmath=True, parallel=True)
def _val3(P, fx, fy, fz, s, O):
    h, w = O.shape
    for a in nb.prange(h):
        for b in range(w):
            x = P[a, b, 0]*fx; y = P[a, b, 1]*fy; z = P[a, b, 2]*fz; i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); f = x-i; g = y-j; e = z-k; f = f*f*(3-2*f); g = g*g*(3-2*g); e = e*e*(3-2*e); r = 0.
            for p in range(2):
                for q in range(2):
                    for t in range(2): r += _h3(i+p, j+q, k+t, s)*(f if p else 1-f)*(g if q else 1-g)*(e if t else 1-e)
            O[a, b] = r*2-1
def fbm3(P, size, seed=0, octv=3, gain=.5, asp=1.):
    """按空间位置取的噪声：相邻两片在接缝处取到同一个值，拼起来没有台阶。asp：竖向拉长。"""
    P = np.ascontiguousarray(P, np.float32)
    if P.ndim == 2: return fbm3(P[:, None], size, seed, octv, gain, asp)[:, 0]
    O = np.empty(P.shape[:2], np.float32); r = np.zeros_like(O); a = 1.; tot = 0.; f = 1./size
    for o in range(octv): _val3(P+np.float32(37.7*o+500), f, f, f/asp, seed*31+o, O); r += O*np.float32(a); tot += a*a; a *= gain; f *= 2.03
    return r/np.float32(np.sqrt(tot)*.55)

@nb.njit(cache=True, fastmath=True, parallel=True)
def _vor3(P, s, jit, D, C, E):
    for a in nb.prange(P.shape[0]):
        x = P[a, 0]; y = P[a, 1]; z = P[a, 2]; i = int(np.floor(x)); j = int(np.floor(y)); k = int(np.floor(z)); best = 1e9; bi = bj = bk = 0; bx = by = bz = 0.
        for p in range(-1, 2):
            for q in range(-1, 2):
                for r in range(-1, 2):
                    cx = i+p+.5+jit*(_h3(i+p, j+q, k+r, s)-.5)-x; cy = j+q+.5+jit*(_h3(i+p, j+q, k+r, s+7)-.5)-y; cz = k+r+.5+jit*(_h3(i+p, j+q, k+r, s+11)-.5)-z; d = cx*cx+cy*cy+cz*cz
                    if d < best: best = d; bi = i+p; bj = j+q; bk = k+r; bx = cx; by = cy; bz = cz
        e = 1e9; oi = oj = ok = 0
        for p in range(-2, 3):
            for q in range(-2, 3):
                for r in range(-2, 3):
                    ii = i+p; jj = j+q; kk = k+r
                    if ii == bi and jj == bj and kk == bk: continue
                    cx = ii+.5+jit*(_h3(ii, jj, kk, s)-.5)-x; cy = jj+.5+jit*(_h3(ii, jj, kk, s+7)-.5)-y; cz = kk+.5+jit*(_h3(ii, jj, kk, s+11)-.5)-z; dx = cx-bx; dy = cy-by; dz = cz-bz; l = np.sqrt(dx*dx+dy*dy+dz*dz)
                    if l < 1e-6: continue
                    t = ((cx+bx)*dx+(cy+by)*dy+(cz+bz)*dz)*.5/l
                    if t < e: e = t; oi = ii; oj = jj; ok = kk
        D[a] = e; C[a] = _h3(bi, bj, bk, s+13); u = bi*7919+bj*104729+bk*1299709; v = oi*7919+oj*104729+ok*1299709; E[a] = _h3(min(u, v), max(u, v), 3, s+29)
def cells3(P, size, seed=0, jit=.95, warp=0., wsize=None):
    """空间里的碎裂胞格（曲面切过去就是裂纹网）。P 任意形状 (...,3)。返回 到裂边的距离、每块随机数、每条边随机数。"""
    sh = P.shape[:-1]; Q = np.ascontiguousarray(P, np.float32).reshape(-1, 3)
    if warp:
        w = wsize or size*.8; Q = Q+np.stack([fbm3(Q+np.float32(91.7*k), w, seed+40+k, 3, .55) for k in range(3)], 1)*np.float32(warp)
    Q = Q/np.float32(size)+np.float32(200.); n = len(Q); D, C, E = (np.empty(n, np.float32) for _ in range(3)); _vor3(Q, seed, float(jit), D, C, E); return (D*np.float32(size)).reshape(sh), C.reshape(sh), E.reshape(sh)
