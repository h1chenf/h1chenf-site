"""缠带：一条条布带一圈圈压着绕上去，每条布带皱成几道细棱。叠在一起取最高的那条，露出来的都是布，不留空洞。"""
import numpy as np, numba as nb
@nb.njit(cache=True, fastmath=True)
def _paint(H, I, E, V, W, L, nf, PH, FA, tpu, v0):
    h, w = H.shape
    for k in range(V.shape[0]):
        for x in range(w):
            c = V[k, x]; r = W[k, x]
            if r <= .25: continue
            a = max(int((c-r-v0)*tpu), 0); b = min(int((c+r-v0)*tpu)+1, h-1); m = nf[k]
            for y in range(a, b+1):
                d = ((y+.5)/tpu+v0-c)/r
                if d*d >= 1: continue
                p = (d*.5+.5)*m+PH[k, x]*(1-d*d); j = min(max(int(np.floor(p)), 0), m-1); e = 2*(p-j)-1; e = min(max(e, -1.), 1.); f = FA[k, j]
                z = L[k, x]+.62*(1-d**4)*(1-.22*d)+f*np.sqrt(1-e*e)          # 上缘薄、下缘鼓，像往下搭着；棱是布皱起来的
                if z > H[y, x]: H[y, x] = z; I[y, x] = k*8+j; E[y, x] = e
def strands(u, v, tpu, n, slope=.15, dslope=.06, wid=(1.9, 3.6), lift=1.0, wob=1.8, seed=0, curve=None, cross=.10, vr=None, per=1.75):
    """u、v：画布坐标（单位）；n 条布带，半宽 wid，每条皱成宽约 per 的细棱。curve(u)->竖向偏移：整圈的弯（比如领口的 U 形）。
    返回 高度、棱号、棱内位置(-1..1，上到下)。"""
    from noise import fbm
    r = np.random.default_rng(seed); U = u[0]; lo, hi = (v[0, 0], v[-1, 0]) if vr is None else vr; m = len(U); span = U[-1]-U[0]; um = (U[0]+U[-1])/2; q = np.linspace(0, 1, n)+r.uniform(-.5, .5, n)/n; v0 = lo-8+(hi-lo+16)*q; s = slope+r.normal(0, dslope, n); x = r.random(n) < cross; s[x] = -s[x]*r.uniform(.2, .9, x.sum())-.04
    N = lambda per, sd: fbm(np.repeat(U[None], n, 0).astype(np.float32), np.repeat(np.arange(n)[:, None]*37.3+sd*11.1, m, 1).astype(np.float32), per, seed+sd, 3, .5)
    V = v0[:, None]+s[:, None]*(U-um)[None]+wob*N(30., 1)+.30*N(8., 2)+(curve(U)[None] if curve is not None else 0); wd = r.uniform(*wid, n); W = wd[:, None]*(1+.24*N(22., 3))
    # 有的布带绕到一半就压到别的下面去了
    e0, e1 = r.uniform(-.30, .12, n), r.uniform(.88, 1.3, n); t = (U-U[0])[None]/span; W = W*np.clip((t-e0[:, None])/.06, 0, 1)**.5*np.clip((e1[:, None]-t)/.06, 0, 1)**.5
    nf = np.clip(np.round(2*wd/per), 2, 6).astype(np.int64); FA = r.uniform(.12, .46, (n, 8)); L = lift*(.42*N(44., 4)+.30*N(15., 5)+r.uniform(0, 1, n)[:, None]); H = np.full(u.shape, -9., np.float32); I = np.full(u.shape, -1, np.int32); E = np.zeros(u.shape, np.float32)
    _paint(H, I, E, V.astype(np.float32), W.astype(np.float32), L.astype(np.float32), nf, (.55*N(17., 6)).astype(np.float32), FA.astype(np.float32), float(tpu), float(v[0, 0])); b = float(np.percentile(H[I >= 0], 2)); H = np.where(I < 0, b-.5, np.maximum(H, b-.5)); return H, I, E
