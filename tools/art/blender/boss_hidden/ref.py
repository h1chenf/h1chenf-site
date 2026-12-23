"""参考图：三视图的坐标换算、裂纹走向（取成折线）、褶皱起伏。
单位：1 = 三视图上的 1 像素。X 朝角色左手（正视图里画面右），角色脸朝 -Y，Z 向上，脚底 Z=0。"""
import numpy as np, os, cv2
from scipy import ndimage as ndi
from skimage.morphology import skeletonize, remove_small_objects
REF = os.environ.get('HB_REF', '/home/user/work/hb/ref/')
CACHE = os.environ.get('HB_CACHE', '/home/user/work/hb/cache/'); os.makedirs(CACHE, exist_ok=True)
FX, BX, SX, ZY = 324.0, 1221.0, 760.0, 738.0       # 正、背、侧三视图的中线；地面所在行
VIEWS = ('front', 'side', 'back')

def project(P, view):
    """世界坐标 → 三视图像素 (x, y) 和朝看的人的距离（越小越近）。"""
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    if view == 'front': return X+FX, ZY-Z, Y
    if view == 'back': return BX-X, ZY-Z, -Y
    if view == 'side': return Y+SX, ZY-Z, -X
    if view == 'right': return Y+SX, ZY-Z, X           # 图上没有右侧面：镜过来用左侧图，同一个 Y 取同一个像素
    raise KeyError(view)
def viewdir(view):
    """从表面指向看的人。"""
    return np.array(dict(front=(0, -1, 0), back=(0, 1, 0), side=(1, 0, 0), right=(-1, 0, 0))[view], float)
def F(x, y): return np.stack([np.asarray(x, float)-FX, ZY-np.asarray(y, float)], -1)      # 正视图像素 → (X, Z)
def B(x, y): return np.stack([BX-np.asarray(x, float), ZY-np.asarray(y, float)], -1)      # 背视图像素 → (X, Z)
def S(x, y): return np.stack([np.asarray(x, float)-SX, ZY-np.asarray(y, float)], -1)      # 侧视图像素 → (Y, Z)

_im = None
def sheet():
    global _im
    if _im is None: _im = cv2.cvtColor(cv2.imread(REF+'sheet.png'), cv2.COLOR_BGR2RGB)
    return _im
def gray(): return cv2.cvtColor(sheet(), cv2.COLOR_RGB2GRAY).astype(np.float32)/255.

def outside():
    """图上哪儿是背景：一大片很平的灰（脚边的地影不算在内）。"""
    f = gray()*255; m = cv2.blur(f, (5, 5)); sd = np.sqrt(np.maximum(cv2.blur(f*f, (5, 5))-m*m, 0)); n, lab, st, _ = cv2.connectedComponentsWithStats((sd < 1.6).astype(np.uint8), connectivity=4); big = np.nonzero(st[:, cv2.CC_STAT_AREA] > 1500)[0]; return cv2.dilate(np.isin(lab, big[big > 0]).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
def ridge(g, sigmas):
    """暗线强度：Hessian 大特征值，按尺度归一后取最大。返回强度、线的走向角、尺度。"""
    R = np.zeros_like(g); A = np.zeros_like(g); W = np.zeros_like(g)
    for s in sigmas:
        xx = ndi.gaussian_filter(g, s, order=(0, 2))*s**2; yy = ndi.gaussian_filter(g, s, order=(2, 0))*s**2; xy = ndi.gaussian_filter(g, s, order=(1, 1))*s**2
        d = np.sqrt(((xx-yy)/2)**2+xy**2); l1 = (xx+yy)/2+d; l2 = (xx+yy)/2-d
        r = np.clip(l1-.6*np.abs(l2), 0, None); th = .5*np.arctan2(2*xy, xx-yy)+np.pi/2      # 走向垂直于最大曲率方向
        m = r > R; R[m] = r[m]; A[m] = th[m]; W[m] = s
    return R, A, W

def cover(box, S_=4, rad=9):
    """每个像素被裂纹盖住多少：除以周围最亮的瓷面，裂纹处 <1。返回 (放大的图, 左上角图像素)。"""
    x0, y0, x1, y1 = box; g = gray(); H, W = g.shape; pad = 8; X0, Y0, X1, Y1 = max(x0-pad, 0), max(y0-pad, 0), min(x1+pad, W), min(y1+pad, H); c = g[Y0:Y1, X0:X1]
    m = cv2.medianBlur((c*255).astype(np.uint8), 3).astype(np.float32)/255; bg = cv2.GaussianBlur(cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (rad, rad))), (0, 0), 1.8)
    return cv2.resize(c/np.maximum(bg, .06), None, fx=S_, fy=S_, interpolation=cv2.INTER_CUBIC), (X0, Y0)
def cracks(box, S_=4, lo=.012, hi=.040, minlen=2.5, sig=(.45, .70, 1.0), h=.0075, tiny=7.):
    """把图上 box=(x0,y0,x1,y1) 里的裂纹取成一张连着的网：[(点(m,2) 图像素, 宽(m), 深浅(m))]。
    瓷面当成一格格洼地，暗线是洼地之间的脊（分水岭），所以浅得快看不见的裂纹也接得上，不会断成一截截。
    宽 = 横着量过去暗掉的总量，比像素还细的裂纹也量得准。"""
    import raster
    from skimage.filters import apply_hysteresis_threshold as hyst
    from skimage.segmentation import watershed
    from skimage.morphology import h_minima, remove_small_holes
    n, (X0, Y0) = cover(box, S_); R, A, _ = ridge(n, [q*S_ for q in sig]); cv = np.clip(1-n, 0, 1).astype(np.float32); G = lambda I, s: ndi.gaussian_filter(I, s*S_); L_ = G((R+.10*G(cv, .5)).astype(np.float32), .42); q = 2; Lq = L_[::q, ::q]; mk = ndi.label(h_minima(Lq, h), np.ones((3, 3)))[0]; ar = np.bincount(watershed(Lq, mk).ravel(), minlength=mk.max()+1); bad = ar < tiny*(S_/q)**2; bad[0] = False; mk = np.where(bad[mk], 0, mk); big = np.zeros(L_.shape, np.int32); big[::q, ::q] = mk; W_ = watershed(L_, big, watershed_line=True) == 0
    M = W_ | skeletonize(remove_small_objects(hyst(R, lo, hi), max_size=int(3.5*S_*S_))); M = remove_small_holes(ndi.binary_dilation(M, np.ones((3, 3))), max_size=int(2.5*S_*S_)); L = trace(skeletonize(M)); out = []; of = np.arange(-2.6, 2.61, .1); mid = len(of)//2; g1 = lambda a, s: ndi.gaussian_filter1d(a, s, axis=0, mode='nearest')
    for P in L:
        p = P[:, ::-1].astype(float)
        if len(p) > 6: q_ = g1(p, 1.5); q_[0], q_[-1] = p[0], p[-1]; p = q_
        if np.hypot(*np.diff(p, axis=0).T).sum()/S_ < minlen: continue
        t = np.gradient(g1(p, 2.5), axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; c = raster.sample(cv, p[:, 0, None]-t[:, 1, None]*of*S_, p[:, 1, None]+t[:, 0, None]*of*S_); w = sum(np.clip(np.minimum.accumulate(c[:, i], 1)-.05, 0, 1).sum(1) for i in (slice(mid, None), slice(mid, None, -1)))*.1
        out.append(((p+.5)/S_-.5+[X0, Y0], g1(w, S_*.8), g1(c[:, mid], S_*.8)))
    return out

def trace(sk):
    """骨架 → 一段段像素链（在岔口断开）。"""
    sk = sk.astype(np.uint8); H, W = sk.shape; k = np.ones((3, 3)); k[1, 1] = 0; nb = ndi.convolve(sk, k, mode='constant')*sk
    pts = {(y, x) for y, x in zip(*np.nonzero(sk))}; node = {p for p in pts if nb[p] != 2}; used = set(); out = []
    def nbrs(p):
        y, x = p; r = [(y+a, x+b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))]; return [q for q in r if q in pts]
    for s in node:
        for q in nbrs(s):
            if (s, q) in used: continue
            c = [s, q]; used.add((s, q)); used.add((q, s)); pr, cu = s, q
            while cu not in node:
                nx = [r for r in nbrs(cu) if r != pr and (cu, r) not in used]
                if not nx: break
                nx = min(nx, key=lambda r: abs(r[0]-cu[0])+abs(r[1]-cu[1])); used.add((cu, nx)); used.add((nx, cu)); pr, cu = cu, nx; c.append(cu)
            out.append(np.array(c))
    return out

def relief(poly, clean=2.2, low=14.0, high=1.1, light=(1.0, .55), gain=9.0, K=2, lim=2.5):
    """由明暗推起伏（图里光从画面右上来）：poly 圈出的那一片里，先抹掉裂纹，再沿光的方向积分。
    返回 (高度图, 有效遮罩, 左上角图像素, 每像素格数)，高度单位同图像素，朝看的人为正。"""
    from PIL import Image, ImageDraw
    P = np.asarray(poly, float); g = gray(); H, W = g.shape; pad = 30; x0, y0 = np.maximum(np.floor(P.min(0)).astype(int)-pad, 0); x1, y1 = np.minimum(np.ceil(P.max(0)).astype(int)+pad, [W, H]); c = g[y0:y1, x0:x1]
    m = Image.new('L', ((x1-x0)*K, (y1-y0)*K), 0); ImageDraw.Draw(m).polygon([tuple(q) for q in (P-[x0, y0]+.5)*K], fill=1); m = np.asarray(m) > 0; m = ndi.binary_erosion(m, iterations=int(1.5*K))
    c = cv2.resize(c, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); bh = cv2.morphologyEx(c, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5*K+1, 5*K+1)))-c; q = cv2.dilate((bh > .05).astype(np.uint8), np.ones((K+1, K+1), np.uint8)) > 0
    good = m & ~q; w = ndi.gaussian_filter(good.astype(np.float32), high*K); l = np.log(np.clip(c, .02, 1)+.10); base = ndi.gaussian_filter(np.where(good, l, 0), high*K)/np.maximum(w, 1e-3)
    d, (iy, ix) = ndi.distance_transform_edt(w < .08, return_indices=True); l = base[iy, ix]; wl = ndi.gaussian_filter(m.astype(np.float32), low*K); lo_ = ndi.gaussian_filter(np.where(m, l, 0), low*K)/np.maximum(wl, 1e-3); d2 = ndi.distance_transform_edt(~m); l = (l-lo_)*np.exp(-d2/(3*K))
    h, w_ = l.shape; ph, pw = h*2, w_*2; fy = np.fft.fftfreq(ph)[:, None]*2*np.pi*K; fx = np.fft.fftfreq(pw)[None]*2*np.pi*K; lx, ly = np.array(light)/np.hypot(*light)
    T = 1j*(-lx*fx+ly*fy); f2 = fx**2+fy**2; E = .55*np.sqrt(f2)+.02; Q = np.fft.fft2(l, (ph, pw))*np.conj(T)/(np.abs(T)**2+E**2); r = np.real(np.fft.ifft2(Q))[:h, :w_]; r = np.where(m, r, 0); r = r-ndi.gaussian_filter(r, low*K)/np.maximum(wl, 1e-3); r = np.where(m, r*gain, 0)
    return (lim*np.tanh(r/lim)).astype(np.float32), m, np.array([x0, y0]), K
