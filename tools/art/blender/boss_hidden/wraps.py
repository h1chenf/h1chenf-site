"""缠带：一条条窄布带一圈圈压着绕上去，每条鼓成一道圆棱，上面有几道时有时无的皱沟；头尾钻到别的布带底下。
叠在一起取最高的那条，垫底的几条宽一点、低一点，露出来的都是布，不留空洞。"""
import numpy as np, numba as nb
@nb.njit(cache=True, fastmath=True)
def _paint(H, I, E, G, V, W, L, HT, SK, O, A, S, tpu, v0):
    h, w = H.shape
    for k in range(V.shape[0]):
        for x in range(w):
            c = V[k, x]; r = W[k, x]
            if r <= .2: continue
            a = max(int((c-r-v0)*tpu), 0); b = min(int((c+r-v0)*tpu)+1, h-1)
            for y in range(a, b+1):
                d = ((y+.5)/tpu+v0-c)/r; q = d*d
                if q >= 1: continue
                e = d+SK[k, x]*(1-q); dome = (1-e*e) if e*e < 1 else 0.; z = L[k, x]+HT[k]*(.35*(1-q*q*q)+.65*dome**.75); g = 0.
                for j in range(O.shape[1]):
                    t = A[k, j, x]
                    if t <= 0: continue
                    s = (d-O[k, j, x])*r/S[k, j]; f = t*np.exp(-s*s)
                    if f > g: g = f
                z -= .55*g*HT[k]
                if z > H[y, x]: H[y, x] = z; I[y, x] = k; E[y, x] = d; G[y, x] = g
def strands(u, v, tpu, n, slope=.15, dslope=.085, wid=(1.1, 2.7), lift=1.25, wob=2., seed=0, curve=None, cross=.10, vr=None, creases=3, ht=(.9, 1.7), under=.75):
    """u、v：画布坐标（单位）；n 条布带，半宽 wid，鼓 ht 高，最多 creases 道皱沟。curve(u)->竖向偏移：整圈的弯（比如领口的 U 形）。
    返回 高度、第几条、条内位置(-1 上沿..1 下沿)、皱沟深浅(0..1)。"""
    from noise import fbm
    r = np.random.default_rng(seed); U = u[0]; lo, hi = (v[0, 0], v[-1, 0]) if vr is None else vr; m = len(U); span = U[-1]-U[0]; um = (U[0]+U[-1])/2; v0 = lo-8+(hi-lo+16)*(np.arange(n)+r.uniform(0, 1, n))/n; s = slope+r.normal(0, dslope, n); x = r.random(n) < cross; s[x] = -s[x]*r.uniform(.2, 1.1, x.sum())-r.uniform(.02, .10, x.sum()); un = (np.arange(n) % 3 == 0)*1.
    N = lambda per, sd, c=1: fbm(np.repeat(U[None], n*c, 0).astype(np.float32), np.repeat(np.arange(n*c)[:, None]*37.3+sd*11.1, m, 1).astype(np.float32), per, seed+sd, 3, .5)
    V = v0[:, None]+s[:, None]*(U-um)[None]+wob*N(34., 1)+.35*N(9., 2)+(curve(U)[None] if curve is not None else 0); wd = wid[0]+(wid[1]-wid[0])*r.random(n)**1.4; W = wd[:, None]*np.clip(1+.30*N(20., 3)+.13*N(6., 7), .4, 1.7)*(1+.5*un[:, None])
    # 有的布带绕到一半就钻到别的下面去了
    e0, e1 = r.uniform(-.55, .25, n), r.uniform(.75, 1.55, n); t = (U-U[0])[None]/span; en = np.clip((t-e0[:, None])/.09, 0, 1)*np.clip((e1[:, None]-t)/.09, 0, 1); W = W*np.clip(en*6, 0, 1)**.5
    O = r.uniform(-.62, .62, (n, creases))[..., None]+.30*N(16., 5, creases).reshape(n, creases, m); A = np.clip(.15+1.7*N(13., 6, creases).reshape(n, creases, m), 0, 1)*r.uniform(.35, 1., (n, creases, 1)); S = r.uniform(.13, .34, (n, creases)); SK = np.clip(.18+.35*N(18., 8), -.35, .6); L = lift*(.62*N(26., 4)+.25*N(9., 9)+r.uniform(0, 1, n)[:, None]*.9-under*un[:, None])-1.9*(1-en)**2; HT = r.uniform(*ht, n)
    H = np.full(u.shape, -9., np.float32); I = np.full(u.shape, -1, np.int32); E = np.zeros(u.shape, np.float32); G = np.zeros(u.shape, np.float32); f = lambda a: a.astype(np.float32)
    _paint(H, I, E, G, f(V), f(W), f(L), f(HT), f(SK), f(O), f(A), f(S), float(tpu), float(v[0, 0])); b = float(np.percentile(H[I >= 0], 2)); return np.where(I < 0, b-.4, np.maximum(H, b-.4)), I, E, G
def hollow(H, tpu, k=1.):
    """两种凹：紧贴着上面那条布带的窄缝；大一圈的凹坑。"""
    import cv2
    from scipy import ndimage as ndi
    a = cv2.GaussianBlur(ndi.maximum_filter(H, size=max(3, int(1.6*tpu))), (0, 0), .55*tpu); b = cv2.GaussianBlur(ndi.maximum_filter(H, size=int(4*tpu)), (0, 0), 1.5*tpu); return np.clip(((a-H)/k-.12)/1.15, 0, 1).astype(np.float32), np.clip(((b-H)/k-.6)/1.9, 0, 1).astype(np.float32)
