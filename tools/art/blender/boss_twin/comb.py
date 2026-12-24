"""把 1024 的造型图梳成清楚的线：放大后顺着局部走向抹平、横着走向磨锐，得到能当浮雕底稿的高分辨率明暗。
布褶、发丝、皮革的起伏都从这里取，所以沟脊和图上一致，又没有放大的糊和锯齿。（从 boss2 的 comb.py 改来）"""
import numpy as np, os, hashlib, cv2
from scipy import ndimage as ndi
from refs import gray, CACHE
def comb(c, v, box, S=4, it=2, run=2.2, sig=.55, rho=1.3, sharp=.8):
    """box=(x0,y0,x1,y1) 图上像素；返回 (明暗 0..1 放大 S 倍, 走向角)。"""
    fn = CACHE+'comb_'+hashlib.md5(repr((c, v, box, S, it, run, sig, rho, sharp)).encode()).hexdigest()[:12]+'.npz'
    if os.path.exists(fn): z = np.load(fn); return z['L'].astype(np.float32), z['a'].astype(np.float32)
    g = gray(c, v); x0, y0, x1, y1 = box; pad = 8; q = np.pad(g, pad, mode='edge')[y0:y1+2*pad, x0:x1+2*pad]; L = cv2.resize(q, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC); H, W = L.shape; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
    def orient(L):
        g = G(L, sig*S); gx = cv2.Sobel(g, cv2.CV_32F, 1, 0); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1); n = np.sqrt(gx*gx+gy*gy)+1e-4; gx, gy = gx/n**.5, gy/n**.5; a, b, d = G(gx*gx, rho*S), G(gy*gy, rho*S), G(gx*gy, rho*S); return .5*np.arctan2(2*d, a-b)+np.pi/2
    for k in range(it):
        an = orient(L); dx, dy = np.cos(an), np.sin(an); n = 7; st = run*S/n*2.; acc = L.copy(); tw = 1.
        for sg in (1, -1):      # 顺走向一步步走，累加
            X, Y = xx.copy(), yy.copy(); px, py = dx*sg, dy*sg
            for i in range(1, n+1):
                X += px*st/2; Y += py*st/2; qx, qy = cv2.remap(dx, X, Y, cv2.INTER_NEAREST), cv2.remap(dy, X, Y, cv2.INTER_NEAREST); f = np.where(qx*px+qy*py < 0, -1, 1); px, py = (qx*f).astype(np.float32), (qy*f).astype(np.float32); w = np.exp(-.5*(i/n*2)**2); acc += w*cv2.remap(L, X, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); tw += w
        L = (acc/tw).astype(np.float32)
        if k < it-1 or it == 1: L = np.clip(L+sharp*(L-G(L, .75*S)), 0, 1.05)
    p = pad*S; L, an = L[p:H-p, p:W-p], an[p:H-p, p:W-p]; np.savez(fn, L=L.astype(np.float16), a=an.astype(np.float16)); return L, an
def whole(c, v, S=4, **k): return comb(c, v, (0, 0, 1024, 1024), S, **k)[0]
_h = {}
def height(c, v, lo=5., hi=.5, base=.12, mask=None, S=4, tag=''):
    """明暗 → 起伏（-1..1）：暗的是沟，亮的是脊。mask（原图大小的布尔图）外面不算进去。"""
    k = (c, v, lo, hi, base, tag)
    if k in _h: return _h[k]
    L = whole(c, v, S); l = np.log(L+base); G = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s*S)
    m = np.ones(L.shape, np.float32) if mask is None else (cv2.resize(mask.astype(np.float32), None, fx=S, fy=S, interpolation=cv2.INTER_LINEAR) > .5).astype(np.float32)
    n = lambda s: G(l*m, s)/np.maximum(G(m, s), 1e-3); a = np.where(m > 0, G(l, hi), n(max(hi, 1.))); h = a-n(lo); h = np.where(m > 0, h, h*np.exp(-ndi.distance_transform_edt(m == 0)/(1.5*S))); s = np.percentile(np.abs(h[m > 0]), 85)+1e-6; _h[k] = np.tanh(h/s/1.4).astype(np.float32); return _h[k]
def at(M, x, y, S=4):
    """放大图上取样；x、y 是原图像素。"""
    from refs import sample
    return sample(M, (np.asarray(x)+.5)*S-.5, (np.asarray(y)+.5)*S-.5)
