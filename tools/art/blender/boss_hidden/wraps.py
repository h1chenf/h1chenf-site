"""缠带：一股一股压着绕上去的线缕。每股有自己的走向、粗细和高低，叠在一起取最高的那股，缝里是空的。"""
import numpy as np, numba as nb
@nb.njit(cache=True, fastmath=True)
def _paint(H, I, E, V, W, L, sl, tpu, v0):
    h, w = H.shape
    for k in range(V.shape[0]):
        for x in range(w):
            c = V[k, x]; r = W[k, x]
            if r <= .05: continue
            a = max(int((c-r-v0)*tpu), 0); b = min(int((c+r-v0)*tpu)+1, h-1)
            for y in range(a, b+1):
                d = ((y+.5)/tpu+v0-c)/r
                if d*d >= 1: continue
                z = L[k, x]+.62*r*np.sqrt(1-d*d)*(1-.25*d)          # 上缘薄、下缘鼓，像往下搭着
                if z > H[y, x]: H[y, x] = z; I[y, x] = k; E[y, x] = d
def strands(u, v, tpu, n, slope=.15, dslope=.12, wid=(1.3, 2.6), lift=1.3, wob=2.2, seed=0, curve=None, cross=.12, vr=None):
    """u、v：画布坐标（单位）。curve(u)->竖向偏移：整圈的弯（比如领口的 U 形）。返回 高度、股号、股内位置(-1..1，上到下)。"""
    from noise import fbm
    r = np.random.default_rng(seed); U = u[0]; lo, hi = (v[0, 0], v[-1, 0]) if vr is None else vr; m = len(U); span = U[-1]-U[0]; um = (U[0]+U[-1])/2; q = np.linspace(0, 1, n)+r.uniform(-.7, .7, n)/n; v0 = lo-8+(hi-lo+16)*q; s = slope+r.normal(0, dslope, n); x = r.random(n) < cross; s[x] = -s[x]*r.uniform(.4, 1.2, x.sum())-.05
    N = lambda per, sd: fbm(np.repeat(U[None], n, 0).astype(np.float32), np.repeat(np.arange(n)[:, None]*37.3+sd*11.1, m, 1).astype(np.float32), per, seed+sd, 3, .5)
    V = v0[:, None]+s[:, None]*(U-um)[None]+wob*N(26., 1)+.55*N(7., 2)+(curve(U)[None] if curve is not None else 0); wd = r.uniform(*wid, n)*np.where(r.random(n) < .18, 1.5, 1.); W = wd[:, None]*(1+.28*N(18., 3)); 
    # 有的股绕到一半就压到别的下面去了
    e0, e1 = r.uniform(-.25, .25, n), r.uniform(.75, 1.25, n); t = (U-U[0])[None]/span; W = W*np.clip((t-e0[:, None])/.05, 0, 1)**.5*np.clip((e1[:, None]-t)/.05, 0, 1)**.5
    L = lift*(.5*N(40., 4)+.35*N(14., 5)+r.uniform(0, 1, n)[:, None]); H = np.full(u.shape, -9., np.float32); I = np.full(u.shape, -1, np.int32); E = np.zeros(u.shape, np.float32); _paint(H, I, E, V.astype(np.float32), W.astype(np.float32), L.astype(np.float32), s.astype(np.float32), float(tpu), float(v[0, 0])); b = float(np.percentile(H[I >= 0], 4)); H = np.where(I < 0, b-.9, np.maximum(H, b-.9)); return H, I, E
