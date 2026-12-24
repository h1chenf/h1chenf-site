"""底面：各部位的大形，一律写成网格 G(i 往下, j 往右)（从外面看）。数都是从三视图上量的，行号 y 用三视图像素。"""
import numpy as np
from scipy.interpolate import PchipInterpolator, CubicSpline
def key(ks, y):
    """按 (y, 值...) 关键点平滑插值，不过冲。"""
    K = np.array(sorted(ks), float); y = np.asarray(y, float); f = PchipInterpolator(K[:, 0], K[:, 1:], axis=0, extrapolate=True); r = f(np.clip(y, K[0, 0], K[-1, 0])); return r[..., 0] if K.shape[1] == 2 else r
def dome(ks, y, top):
    """横截面表，顶端按 sqrt(y-top) 插值，收成圆顶。"""
    K = np.array(ks, float); return key([(np.sqrt(max(k[0]-top, 0)), *k[1:]) for k in K], np.sqrt(np.maximum(np.asarray(y, float)-top, 0)))
def spline(P, n=None, step=2., closed=False):
    """过点的光滑曲线，等弧长取样。"""
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]) if closed else P; t = np.r_[0, np.cumsum(np.sqrt(np.linalg.norm(np.diff(Q, axis=0), axis=1))+1e-9)]; c = CubicSpline(t, Q, bc_type='periodic' if closed else 'natural')(np.linspace(0, t[-1], 60*len(Q)))
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; n = n or max(3, int(np.ceil(s[-1]/step))+1); u = np.linspace(0, s[-1], n); r = np.stack([np.interp(u, s, c[:, k]) for k in range(c.shape[1])], 1); return r[:-1] if closed else r
def gauss(d, s): return np.exp(-.5*(d/s)**2)

# ---------- 长衣：一圈一圈的横截面 ----------
# y: 右半宽(-X) 左半宽(+X) 前(没开襟时的最前) 后 前半圈方度 后半圈方度
COAT = [(100, 24, 24, -14, 16, 2.0, 2.0), (106, 33, 34, -18, 22, 2.0, 2.0), (112, 47, 49, -22, 28, 2.0, 2.0), (118, 60, 62, -26, 33, 2.05, 2.05), (127, 69, 72, -33, 37, 2.1, 2.1), (140, 70, 74, -41, 40, 2.15, 2.15), (150, 68, 73, -46, 41, 2.2, 2.2), (166, 66, 71, -52, 41, 2.25, 2.2), (182, 65.5, 70, -56, 40, 2.3, 2.2), (196, 65, 69, -56.5, 38, 2.3, 2.2), (208, 63.5, 68.5, -56, 36, 2.3, 2.2), (225, 59, 62, -54.5, 33, 2.25, 2.2), (240, 54.5, 57, -53.5, 31, 2.2, 2.2), (260, 56, 60, -55, 31, 2.2, 2.2), (286, 65, 67.5, -58, 33, 2.25, 2.25), (320, 74, 77, -60, 37, 2.3, 2.3), (357, 81.5, 86, -62.5, 44, 2.35, 2.35), (423, 99, 101, -58, 56, 2.45, 2.45), (490, 114.5, 116, -49, 69, 2.5, 2.5), (557, 131.5, 131.5, -37.5, 80, 2.5, 2.5), (623, 149, 147, -29, 88.5, 2.5, 2.5), (693, 161.5, 159.5, -25, 98, 2.5, 2.5), (725, 167, 165, -23.5, 102, 2.5, 2.5)]
def coat(s, y, off=0.):
    """s：绕身一圈的角参数（0=正前，.25=他的左侧，.5=背后，.75=右侧）；y：三视图行号。返回世界坐标。"""
    s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); R, L, f, b, nf, nb_ = np.moveaxis(key(COAT, y), -1, 0); a = 2*np.pi*s; sx, cy = np.sin(a), -np.cos(a); w = np.where(sx < 0, R, L)+off; f = f-off; b = b+off; c = (f+b)/2; d = (b-f)/2; n = np.where(cy < 0, nf, nb_); m = 1-np.abs(cy)
    n = nf+(nb_-nf)*(.5+.5*cy); X = w*np.sign(sx)*np.abs(sx)**(2/n); Y = c+d*np.sign(cy)*np.abs(cy)**(2/n)
    # 胸肌：两边各鼓一块，正中略收；腹部正中一条浅沟
    front = np.clip(-cy, 0, 1)**1.5; Y = Y-front*(3.2*gauss(X-30, 17)*gauss(y-186, 20)+3.2*gauss(X+30, 17)*gauss(y-186, 20)-2.0*gauss(X, 9)*gauss(y-188, 26))
    back = np.clip(cy, 0, 1)**1.5; Y = Y+back*(3.0*gauss(np.abs(X)-30, 16)*gauss(y-165, 22)-2.5*gauss(X, 8)*gauss(y-200, 60))
    return np.stack([X, Y, 738.-y], -1)
def knee(X, y): return 7.6*gauss(y-505, 28)*gauss(np.abs(X)-52, 21)       # 前襟盖在膝盖上，往外让一点
def coat_grid(s0, s1, y0, y1, off=0., nj=None, dy=6.):
    """从外面看 j 往右。s 沿一圈按弧长匀开。off 可以是函数 (s,y)。"""
    ni = max(4, int((y1-y0)/dy)+1); nj = nj or max(8, int((s1-s0)*96)); y = np.linspace(y0, y1, ni); G = np.empty((ni, nj, 3))
    for i, v in enumerate(y):
        t = np.linspace(s0, s1, 200); o = off(t, v) if callable(off) else off; P = coat(t, v, o); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; u = np.interp(np.linspace(0, l[-1], nj), l, t); G[i] = coat(u, v, off(u, v) if callable(off) else off)
    return G

# ---------- 长衣下半截照成图放长：一直拖到地上，底边往外铺开，竖着一道道深褶。三视图上那件短，腿露着 ----------
# 三视图上的行号 y：离地多高 右半宽 左半宽 前 后（方度照 COAT）
ROBE = [(320, 418, 74, 77, -60, 37), (357, 379, 82, 86, -63.5, 45), (400, 330, 94, 96, -67.5, 53), (450, 272, 107, 108.5, -71.5, 63), (500, 213, 120.5, 121, -73, 72), (550, 155, 134, 133, -73, 80), (600, 96, 147, 145.5, -75, 87), (640, 49.5, 160, 157.5, -83, 93), (660, 27.5, 171, 168, -91, 97), (680, 13.5, 186, 182.5, -104, 104.5), (690, 9.3, 195, 191.5, -112, 109.5), (700, 6.9, 204.7, 201, -121, 115), (710, 5.6, 214.5, 211, -130.5, 121), (726, 5., 230.5, 226.5, -145.5, 130)]
FOLD = [(.074, 340, 1.0, 9.), (.128, 455, .8, 12.), (.176, 560, .55, 8.), (.232, 400, 1.15, 13.), (.292, 520, .7, 10.), (.338, 610, .5, 8.), (.388, 380, 1.1, 12.), (.447, 500, .8, 10.), (.500, 420, .9, 11.), (.561, 540, .7, 9.), (.604, 390, 1.05, 13.), (.668, 590, .55, 8.), (.722, 470, .8, 10.), (.763, 400, 1.1, 13.), (.832, 530, .65, 9.), (.871, 450, .9, 12.), (.924, 340, 1.0, 9.)]      # 褶沟：在绕身一圈的哪儿 s、从多高起、多深、半宽。疏密深浅都不匀，不是百褶裙
def robe_fold(s, y):
    """竖着的深褶：一道道尖沟，沟两边鼓起来，越往下越深，摊到地上又浅一半。沟会歪一点。"""
    O = 1.8*np.sin(2*np.pi*(5*s+.17))+1.3*np.sin(2*np.pi*(8*s+.61)); O = O*np.interp(y, [380, 560, 690], [0, .7, 1.4]); C = np.interp(y, [320, 490, 640, 726], [430, 640, 800, 1080])
    for a, y0, d, w in FOLD: g = np.clip((y-y0)/190, 0, 1); g = g*g*(3-2*g); q = np.abs((s-a-.006*np.sin(y*.017+40*a)+.5) % 1.-.5)*C/w; O = O-9.5*d*g*(np.exp(-q**1.35)-.42*np.exp(-((q-1.9)/1.15)**2))
    return O*np.interp(y, [640, 690, 726], [1, .75, .4])
def robe_spread(s): return .075*np.sin(2*np.pi*(4*s+.33))+.06*np.sin(2*np.pi*(9*s+.08))+.03*np.sin(2*np.pi*(17*s+.5))      # 底边铺在地上，有的地方淌得远，有的近
def robe_grid(s0, s1, y0, y1, off=0., dy=7., nj=None):
    """拖地那件的网格，每排按弧长匀开。返回 (放长以后的, 三视图上原来的)。"""
    ni = max(4, int((y1-y0)/dy)+1); nj = nj or max(12, int((s1-s0)*150)); G, O = np.empty((ni, nj, 3)), np.empty((ni, nj, 3)); f = off if callable(off) else lambda s, y: off
    for i, v in enumerate(np.linspace(y0, y1, ni)): t = np.linspace(s0, s1, 400); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(robe(t, v, f(t, v)), axis=0), axis=1))]; u = np.interp(np.linspace(0, l[-1], nj), l, t); G[i], O[i] = robe(u, v, f(u, v)), coat(u, v, f(u, v))
    return G, O
_RB = {}
def _robe0(s, y):
    K = key([(a, *r) for a, _, *r in ROBE], y); C = key(COAT, y); R, L, f, b = np.moveaxis(K, -1, 0); nf, nb_ = C[..., 4], C[..., 5]; a = 2*np.pi*s; sx, cy = np.sin(a), -np.cos(a); n = nf+(nb_-nf)*(.5+.5*cy); X = np.where(sx < 0, R, L)*np.sign(sx)*np.abs(sx)**(2/n); Y = (f+b)/2+(b-f)/2*np.sign(cy)*np.abs(cy)**(2/n); k = 1+robe_spread(s)*np.clip((y-630)/70, 0, 1)**1.5; return np.stack([X*k, (f+b)/2+(Y-(f+b)/2)*k, key([r[:2] for r in ROBE], y)], -1)
def robe(s, y, off=0.):
    """拖地的那件：s、y、off 和 coat 一个意思，y 还是三视图上的行号，所以描好的缝和边都照用。320 往上和 coat 一样。"""
    s, y, off = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float), np.asarray(off, float)); C = coat(s, y, off); w = np.clip((y-300)/45, 0, 1); w = w*w*(3-2*w)
    if not w.any(): return C
    yy = np.maximum(y, 320.); P = _robe0(s, yy); u = _robe0(s+.0015, yy)-_robe0(s-.0015, yy); v = _robe0(s, np.minimum(yy+1., 726))-_robe0(s, np.maximum(yy-1., 320)); N = np.cross(v, u); N /= np.linalg.norm(N, axis=-1, keepdims=True)+1e-9; P = P+N*(off+robe_fold(s, yy)*np.clip((y-350)/60, 0, 1))[..., None]; z = P[..., 2]; P[..., 2] = np.where(z < 7, .5+6.5*np.exp((np.minimum(z, 7)-7)/6.5), z); return C*(1-w[..., None])+P*w[..., None]
def _sheet(f):
    """把一张面撒密了，好反查一个点在面上哪儿。"""
    if f not in _RB:
        from scipy.spatial import cKDTree
        s, y = np.meshgrid(np.linspace(0, 1, 1441)[:-1], np.linspace(290, 726, 437)); P = f(s, y, 0.); _RB[f] = (cKDTree(P.reshape(-1, 3)), s.ravel(), y.ravel())
    return _RB[f]
def locate(f, P):
    """点 → (s, y, 离面多远)。f 是 coat 或者 robe。"""
    T, S, Y = _sheet(f); P = np.asarray(P, float); q = P.reshape(-1, 3); i = T.query(q, workers=4)[1]; s, y = S[i].copy(), Y[i].copy()
    for _ in range(2):
        a, b = 2e-4, .25; p = f(s, y, 0.); u = (f(s+a, y, 0.)-f(s-a, y, 0.))/(2*a); y0, y1 = np.maximum(y-b, 290), np.minimum(y+b, 726); v = (f(s, y1, 0.)-f(s, y0, 0.))/(y1-y0)[:, None]; d = q-p; uu, vv, uv = (u*u).sum(1), (v*v).sum(1), (u*v).sum(1); du, dv = (d*u).sum(1), (d*v).sum(1); D = np.maximum(uu*vv-uv*uv, 1e-9); s = s+np.clip((du*vv-dv*uv)/D, -.004, .004); y = np.clip(y+np.clip((dv*uu-du*uv)/D, -2., 2.), 290, 726)
    p = f(s, y, 0.); u = f(s+2e-4, y, 0.)-f(s-2e-4, y, 0.); v = f(s, np.minimum(y+.25, 726), 0.)-f(s, np.maximum(y-.25, 290), 0.); n = np.cross(v, u); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-9; return s.reshape(P.shape[:-1]), y.reshape(P.shape[:-1]), ((q-p)*n).sum(1).reshape(P.shape[:-1])
SKIRT = tuple(a+b for a in '右左' for b in ('前摆', '内襟', '里衬', '侧摆'))+('后摆左', '后摆右', '缝线_右侧缝', '缝线_左侧缝')
def long(name, P):
    """三视图上的位置 → 模型上的位置（长衣下摆、披风放长放宽过；别的不动）。"""
    if name in SKIRT:
        m = 738-P[..., 2] > 300; Q = np.array(P, float)
        if m.any(): Q[m] = robe(*locate(coat, P[m]))
        return Q
    return sweep(P) if name in ('披风左', '披风右') else P
def short(name, P):
    """反过来：模型上的位置 → 三视图上的位置。找图上的裂纹、褶子、针脚都要用它。"""
    if name in SKIRT:
        m = 738-P[..., 2] > 300; Q = np.array(P, float)
        if m.any(): Q[m] = coat(*locate(robe, P[m]))
        return Q
    return unsweep(P) if name in ('披风左', '披风右') else P

# ---------- 兜帽：和长衣一样按横截面 ----------
# y: 右半宽 左半宽 前 后
HOOD = [(16.5, .4, .4, -9.4, -8.6), (18, 8.5, 9.5, -18, -.5), (20, 13, 14.5, -22.5, 4), (24, 17.2, 20, -29, 10), (28, 20.5, 24, -35, 18), (33, 24, 28, -40.5, 22), (41, 27.2, 31.5, -47, 26), (50, 28.8, 34, -49, 28), (60, 29.8, 35.5, -49, 28.5), (72, 32, 38, -44, 29.5), (80, 34, 40, -39.5, 31), (92, 39.5, 45.5, -37, 35), (100, 41.5, 48, -36, 39), (108, 43, 52, -34, 42), (116, 46, 57, -32.5, 46), (126, 50, 62, -32, 50)]
def hood(a, y, off=0.):
    """a：绕头的角参数（0=正前 .25=左 .5=后）。"""
    a, y = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float)); R, L, f, b = np.moveaxis(dome(HOOD, y, 16.5), -1, 0); t = 2*np.pi*a; sx, cy = np.sin(t), -np.cos(t); w = np.where(sx < 0, R, L)+off; f, b = f-off, b+off; c, d = (f+b)/2, (b-f)/2; n = 2.08
    return np.stack([w*np.sign(sx)*np.abs(sx)**(2/n), c+d*np.sign(cy)*np.abs(cy)**(2/n), 738.-y], -1)
def hood_half(left, rim, neck, n=44, m=40, off=0.):
    """半边兜帽：四条边 = 帽檐、顶缝、后缝、颈线，中间按横截面鼓起来。rim、neck 是侧视图里 (Y,y) 的折线。"""
    sg = 1. if left else -1.; K = dome(HOOD, np.linspace(16.6, 126, 400), 16.5); ys = np.linspace(16.6, 126, 400); front = np.stack([K[:, 2]-off, ys], 1); back = np.stack([K[:, 3]+off, ys], 1)
    rim = np.asarray(rim, float); neck = np.asarray(neck, float); y0 = rim[0, 1]; y1 = neck[-1, 1]       # rim 自上而下；neck 自前往后
    crown = 27.; T = np.vstack([front[front[:, 1] < y0][::-1], back[back[:, 1] < crown]]); Bk = np.vstack([[np.interp(crown, ys, back[:, 0]), crown], back[(back[:, 1] > crown) & (back[:, 1] < y1)], [np.interp(y1, ys, back[:, 0]), y1]]); T = np.vstack([rim[:1], T, Bk[:1]])
    rs = lambda P, k: np.stack([np.interp(np.linspace(0, 1, k), np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]/np.hypot(*np.diff(P, axis=0).T).sum(), P[:, q]) for q in range(2)], 1)
    top, bot, lf, rt = rs(T, m), rs(neck, m), rs(rim, n), rs(Bk, n); u, v = np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n)); u, v = u[..., None], v[..., None]
    C = (1-v)*top[None]+v*bot[None]+(1-u)*lf[:, None]+u*rt[:, None]-((1-u)*(1-v)*top[0]+u*(1-v)*top[-1]+(1-u)*v*bot[0]+u*v*bot[-1]); Y, y = C[..., 0], np.clip(C[..., 1], 16.6, 126)
    k = dome(HOOD, y, 16.5); w = (k[..., 1] if left else k[..., 0])+off; f, b = k[..., 2]-off, k[..., 3]+off; c, d = (f+b)/2, (b-f)/2; q = np.clip(1-np.abs((Y-c)/d)**2.08, 0, 1)**(1/2.08); G = np.stack([sg*w*q, Y, 738-y-neck_b(sg*w*q, Y, False)*v[..., 0]**2], -1); return G if left else G[:, ::-1]        # 左半从外面看前在左后在右，右半反过来
# ---------- 手臂：横截面 ----------
# y: 中心X 半宽X 中心Y 半宽Y
ARM_L = [(126.2, 68, .5, 17, .5), (128, 69, 12, 18, 11), (130, 70, 17, 18, 16), (135, 73, 23.5, 19, 22), (144, 75.5, 27.5, 19, 27), (155, 78.5, 28.5, 19, 30), (165, 81.5, 28.5, 18, 31), (176, 84, 27.5, 18, 30), (188, 86.5, 26.5, 17, 27.5), (198, 90, 25.6, 16.5, 25), (205, 92.5, 24.5, 16.5, 24.5), (222, 98.5, 22.5, 15.5, 23.5), (234, 102.5, 20.8, 15, 22), (248, 109.5, 21.5, 14, 23), (262, 119, 25, 13, 24), (278, 125.5, 23.5, 9.5, 22.5), (294, 131, 21, 5, 21.5), (308, 138, 17.6, 0, 19.8), (322, 145, 15.2, -3.5, 18.5), (334, 149, 14.2, -6, 18), (344, 151, 14, -7.5, 17.5), (352, 152.5, 14, -9, 17)]
ARM_R = [(126.2, -68, .5, 17, .5), (128, -69, 12, 18, 11), (130, -70, 17, 18, 16), (135, -73, 23, 19, 22), (144, -75.5, 26, 19, 26), (155, -78, 26.5, 19, 28), (165, -80, 26, 18, 28), (176, -82.5, 25.5, 18, 27), (188, -85, 25, 17, 26), (200, -87, 24.6, 16.5, 25), (212, -89.5, 24.5, 16, 24.5), (228, -96, 22.3, 15, 23.5), (240, -103, 22.2, 14.5, 22.5), (256, -109.5, 24.5, 13.5, 24), (270, -116, 24, 11, 23.5), (284, -121.5, 22.5, 8, 22), (300, -126.5, 20.5, 3, 20.5), (313, -134, 17.4, -1.5, 19), (326, -139, 15.4, -4.5, 18), (340, -143.5, 14.6, -7, 17.5), (352, -146, 14.4, -9, 17)]
def arm(right, a, y, off=0.):
    """a：绕臂一圈，0=正前(-Y) .25=+X .5=后 .75=-X。"""
    a, y = np.broadcast_arrays(np.asarray(a, float), np.asarray(y, float)); X, hx, Y, hy = np.moveaxis(dome(ARM_R if right else ARM_L, y, 126.2), -1, 0); t = 2*np.pi*a; return np.stack([X+(hx+off)*np.sin(t), Y-(hy+off)*np.cos(t), 738.-y], -1)
def lap(a0, off=0., k=.028, up=1.3, dn=1.2, ramp=.07, first=False):
    """从 a0 起绕一整圈，首尾压着多绕一点：起头那头往里沉，收尾那头抬起来盖在上面（first：反过来，起头的在上面）。返回 (起, 止, 离身多远)。只绕到刚好一圈的话，背后会留一道笔直的缝，露出底下的黑影。"""
    up, dn = (-dn, -up) if first else (up, dn); s = lambda t: (lambda t: t*t*(3-2*t))(np.clip(t, 0, 1)); return a0-k, a0+1+k, lambda a, y: (off(a, y) if callable(off) else off)+up*s((a-(a0+1-k-ramp))/ramp)-dn*s((a0+k+ramp-a)/ramp)
def arm_grid(right, a0, a1, y0, y1, off=0., dy=4., nj=None):
    n = max(4, int((y1-y0)/dy)+1); y = np.linspace(y0, y1, n) if y0 > 128 else 126.2+np.linspace(np.sqrt(max(y0-126.2, 1e-4)), np.sqrt(y1-126.2), n+8)**2; a = np.linspace(a0, a1, nj or max(8, int(abs(a1-a0)*44))); A, Y = np.meshgrid(a, y); return arm(right, A, Y, off(A, Y) if callable(off) else off)
def loft(rows, n=60, cols=True, k=None):
    """几条控制曲线（各自是 (m,3) 的点）光滑地连成一张面。每条先按弧长取 n 点，再沿另一向过样条。"""
    C = np.stack([spline(r, n) for r in rows]); 
    if k is None: return C
    t = np.linspace(0, len(rows)-1, k); f = CubicSpline(np.arange(len(rows)), C, axis=0, bc_type='natural') if len(rows) > 2 else (lambda x: C[0]+(C[1]-C[0])*x[:, None, None]); return f(t)
def pt(x, Y, y, view='front'): return (x-324., Y, 738.-y) if view == 'front' else (1221.-x, Y, 738.-y)

# ---------- 面罩 ----------
MASK = [(28, 24, 12, -40, 2.0), (36, 24.5, 13, -45, 2.0), (45, 25, 15, -48, 1.95), (55, 25.5, 17, -49.3, 1.8), (62, 25.5, 18.5, -49.8, 1.5), (72, 25, 20, -49.8, 1.36), (80, 23.5, 20.5, -49.2, 1.32), (88, 20.5, 20, -47.6, 1.3), (95, 16.5, 17, -45.6, 1.28), (101, 12.5, 14, -43.6, 1.26), (107, 9.5, 11, -41.4, 1.25), (116, 8, 9, -38, 1.25)]
def mask(n=64, m=56, y0=28., y1=114.):
    """上半截跟兜帽前额平，下半截收成正中一道棱的两块平面。"""
    y = np.linspace(y0, y1, n); a = np.linspace(-1.3, 1.3, m)[None]; w, D, yk, p = [q[:, None] for q in np.moveaxis(key(MASK, y), -1, 0)]; X = a*w; kn = np.interp(y, [50, 60, 68, 100, 114], [0, .25, .66, .72, .6])[:, None]; aa = np.sqrt(a*a+.0009)-.03; Y = yk+D*(kn*aa+(1-kn)*np.abs(a)**np.maximum(p, 1.7));      # kn：正中那道棱有多利
    k = dome(HOOD, y, 16.5); W = np.where(X > 0, k[:, 1:2], k[:, :1]); c, d = (k[:, 2:3]+k[:, 3:4])/2, (k[:, 3:4]-k[:, 2:3])/2
    H = c-d*np.clip(1-np.abs(X/W)**2.08, 0, 1)**(1/2.08); t = np.clip((y-50)/16, 0, 1)[:, None]; t = t*t*(3-2*t); return np.stack([X, H*(1-t)+Y*t+.4*(1-t), np.repeat(738-y[:, None], m, 1)], -1)
# ---------- 围领：上沿、鼓、下鼓、下沿四条线，从他右后绕到前面再到左后 ----------
COLLAR = [
 [(-37,11,108),(-34,0,113),(-31,-11,117),(-26,-22,120),(-21,-30,122),(-15,-37,127),(-8,-42,131),(0,-44.5,133.5),(8,-43,133),(14,-39.5,130),(18,-35,127),(23,-28,123),(28,-21,117),(34,-10,114),(39,1,110),(42,11,105)],
 [(-42,13,103),(-40,2,109),(-37,-10,114),(-31.5,-23,117),(-26,-32,119.5),(-19,-40,125),(-11,-46,129),(0,-49,131),(8,-47.5,130.5),(16,-44,128),(21,-40,125),(28,-32,120.5),(33,-24,114),(40,-10,111),(45,2,107),(48,13,101)],
 [(-47,15,106),(-45,3,113),(-41,-12,119),(-35,-27,122.5),(-28.5,-37,125),(-20,-45.5,131),(-11,-51,135),(0,-53.5,136),(9,-52,136),(18,-48,133),(24,-43,130),(31,-34,125),(37,-25,119),(45,-10,115),(51,3,110),(54,15,104)],
 [(-49,16,110),(-47,4,117),(-43,-12,123),(-36,-27,127),(-28,-37,131.5),(-19,-45,138),(-10,-50,142),(0,-52,144),(10,-50.5,144.5),(20,-46,140),(27,-41,134.5),(35,-32,129),(42,-22,123),(49,-8,118.5),(55,4,113.5),(58,16,107)],
 [(-48,17,114),(-46,5,121),(-42,-10,127),(-34,-24,132),(-25,-33,136),(-16,-39.5,143),(-8,-43.5,147.5),(0,-45.5,150),(13,-44.5,151),(23,-41,146),(30,-36,139),(39,-27,132),(46,-18,127),(52,-4,119),(57,6,115),(60,17,110)]]
def collar():
    R = [np.array([(x*1.03, Y-1.6*(k > 0)*np.clip((12-Y)/40, 0, 1), 738-y) for x, Y, y in r], float) for k, r in enumerate(COLLAR)]; G = loft(R, 90, k=30); u = np.linspace(0, 1, 30)[:, None]; r = np.sin(np.pi*np.clip(u*1.05, 0, 1))**.8; X = G[..., 0]; w = np.clip((-G[..., 1]-20)/18, 0, 1); G[..., 1] -= r*w*(3.4*np.exp(-np.abs(X)/7)-1.6); return G       # 正中一道棱，两边收平
# ---------- 兜帽后垂连着两肩：贴着长衣往外抬 ----------
MANT = [(.5,92,19),(.5,97,20),(.5,100,24),(.5,108,22.5),(.5,120,18),(.5,138,18),(.5,160,21.5),(.5,185,27),(.5,210,33.5),(.4,94,20),(.4,100,22),(.4,110,15),(.4,120,13),(.4,137,13),(.4,155,17),(.4,182,23),(.6,94,20),(.6,100,22),(.6,110,15),(.6,120,13),(.6,137,13),(.6,155,17),(.6,182,23),
 (.33,94,22),(.33,100,22),(.33,108,15),(.33,115,9.5),(.33,125,7.5),(.33,137,8),(.67,94,20),(.67,100,20),(.67,108,14),(.67,115,11),(.67,125,10),(.67,137,10),(.25,94,20),(.25,100,21),(.25,104,18),(.25,108,14.5),(.25,112,9.5),(.25,118,5.5),(.25,124,4.8),(.25,134,4.8),(.75,94,16),(.75,100,15),(.75,104,12),(.75,108,8),(.75,112,9),(.75,116,14),(.75,120,14),(.75,130,12),(.18,100,17),(.18,108,13),(.18,116,9),(.18,126,6.4),(.18,140,5.4),(.10,100,11),(.10,108,10),(.10,116,8),(.10,140,5.6),(.05,120,5.2),(.05,140,5.),(.06,100,7),(.82,100,10),(.82,112,8),(.82,120,10),(.82,130,9),(.82,145,8)]
_mant = None
def mant(s, y):
    global _mant
    if _mant is None:
        from scipy.interpolate import RBFInterpolator
        M = np.array(MANT, float); _mant = RBFInterpolator(M[:, :2]*[260, 1], M[:, 2], smoothing=3., kernel='thin_plate_spline')
    s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); return _mant(np.stack([s.ravel()*260, y.ravel()], 1)).reshape(s.shape)
def neck_y(Y):
    """兜帽和后垂的交线：侧视图里 Y 处的行号。"""
    from lines_coat import NECK_S
    return np.interp(Y, NECK_S[:, 0]-760, NECK_S[:, 1])
def neck_b(X, Y, jag=True):
    """交线到了后脑勺不是一条平线：照背视图，正中高、两边搭下去，再带点裂口的毛茬。X、Y 是模型坐标，返回要往下挪几行（兜帽、后垂两边用同一套数才对得上）；jag=False 不带毛茬，铺底面用。"""
    X, Y = np.asarray(X, float), np.asarray(Y, float); t = np.clip((Y-6)/20, 0, 1); K = np.array([(-46,.2),(-41,-.7),(-37.5,.8),(-31,-.3),(-27,-.9),(-23.5,.7),(-17,.1),(-14,-.8),(-9.5,.5),(-4,-.3),(0,.2),(3.5,.9),(8,-.5),(13,-.9),(16.5,.6),(22,-.1),(25.5,.9),(29,-.7),(35,.2),(39,-.8),(43,.6),(47,0)])
    return t*t*(3-2*t)*(-2.2+5.4*(np.minimum(np.abs(X), 44)/36)**1.6+(np.interp(X, K[:, 0], K[:, 1]) if jag else 0))
def mantle_grid(s0, s1, ni=44, nj=110, y1=214.):
    """后垂的底面：上沿就是兜帽的颈线，往下一掌宽的地方从兜帽面过渡到披在长衣上的面。"""
    s = np.linspace(s0, s1, nj); G = np.empty((ni, nj, 3)); yn = np.full(nj, 105.)
    for _ in range(12): h_ = hood(s, yn); yn = neck_y(h_[:, 1])+neck_b(h_[:, 0], h_[:, 1], False)
    from scipy.ndimage import gaussian_filter1d
    fr = np.clip((s-.15)/.09, 0, 1); fr = fr*fr*(3-2*fr); yn = gaussian_filter1d(yn, 2.)-3.2; yn = yn*fr+110.*(1-fr); t = np.linspace(0, 1, ni)[:, None]; y = yn[None]+(y1-yn[None])*t**1.35; S = np.repeat(s[None], ni, 0); w = np.clip((y-yn[None]-2.7)/np.interp(s, [0, .2, .3, .5, .7, .8, 1], [9, 9, 12, 16, 12, 9, 9])[None], 0, 1); w = w*w*(3-2*w); w = np.maximum(w, 1-fr[None])[..., None]; a = hood(S, np.minimum(y, 126.)); a[..., 2] = 738-y; return a*(1-w)+coat(S, y, mant(S, y))*w
# ---------- 斜襟：领下贴着胸，往外沿渐渐抬高，压住护肩 ----------
SASH = [(324,150,2.6),(310,142,1.4),(296,130,1.0),(285,118,2.0),(276,110,5.0),(268,104,8.0),(338,150,2.9),(350,146,2.9),(332,168,2.6),(320,165,3.4),(306,152,3.5),(292,140,4.0),(280,128,6.0),(268,118,10.),(258,110,13.),(252,116,14.5),(260,124,11.),(268,137,8.),(280,150,6.4),(298,165,6.),(314,180,5.6),(326,189,4.2),(338,196,1.9),(335,182,2.3),(341,162,2.7),(350,156,2.8),(355,146,2.9),(240,100,15.),(262,96,13.),(356,135,2.9)]
_sash = None
def sash_off(s, y):
    global _sash
    if _sash is None:
        from scipy.interpolate import RBFInterpolator
        M = np.array(SASH, float); _sash = RBFInterpolator(M[:, :2], M[:, 2], smoothing=2., kernel='thin_plate_spline')
    s, y = np.broadcast_arrays(np.asarray(s, float), np.asarray(y, float)); P = coat(s, y, 5.); return np.clip(_sash(np.stack([P[..., 0].ravel()+324, y.ravel()], 1)).reshape(s.shape), .8, 15.5)
# ---------- 披风 ----------
CAPE = [(118, 74, -66, 35, 14), (130, 76, -66, 43, 10), (146, 77.5, -67, 51, 6.5), (162, 78, -67, 56, 6.5), (188, 79, -68, 61, 8), (210, 80, -69, 66, 11), (270, 87, -73, 69, 12), (328, 93, -77, 72, 12), (395, 99, -80, 76, 10.5), (445, 99, -82, 79, 8.5), (545, 96, -87, 85.5, 4), (620, 97, -92, 94.5, 4), (700, 98, -94, 107.5, 6), (724, 98, -94, 111, 7)]
# 他右边那半幅在腰上往身前兜得深：从左侧看过去，后背和披风之间露出来的是里子，不是一条空
CAPE_WRAP = [(118, 14), (130, 10), (146, 6.5), (162, 6.5), (180, 9), (196, 17), (212, 33), (230, 44), (255, 48), (280, 48), (310, 43), (340, 34), (370, 28), (400, 22), (430, 18), (460, 14), (500, 9), (545, 5), (620, 4), (700, 6), (724, 7)]
CAPE_IN = [(160, 0), (180, 5), (196, 9), (210, 12), (230, 18), (250, 21), (270, 19), (290, 12), (310, 9.5), (350, 9.5), (390, 9), (410, 8.4), (430, 7.6), (450, 7), (470, 6.6), (490, 6), (510, 5.2), (530, 4), (550, 2.6), (580, .9), (605, 0), (724, 0)]      # 前沿再往里掖多少，掖到长衣后背的边线里头
CAPE_EDGE = [(118, 60), (190, 58.5), (210, 58.5), (230, 56), (250, 52.5), (270, 58), (290, 63), (330, 67.5), (390, 70.5), (450, 74.3), (530, 76), (724, 88)]      # 腰上收过以后前沿的 X
_SY = np.linspace(0, 760, 1521)
def _swell(y): t = np.clip((y-350)/354, 0, 1.06); return t, 1+1.7*t**1.25, y+27*t**1.6
def sweep(P):
    """披风下半截照成图放宽、拖到地上：三视图上 350 以下越往下越宽，正中往后拖得最远，再起几道竖褶。"""
    X, Y, y = P[..., 0], P[..., 1], 738-P[..., 2]; t, k, v = _swell(y); u = np.minimum(np.abs(X)/95, 1.1); return np.stack([X*k, Y+t**2*(40-24*u**2)+t**1.5*8*np.sin(6.283*(X/95*1.55+.12*np.sign(X))), 738-v], -1)
def unsweep(P):
    """放宽以后的点 → 三视图上原来的位置。"""
    y = np.interp(738-P[..., 2], _swell(_SY)[2], _SY); t, k, _ = _swell(y); X = P[..., 0]/k; u = np.minimum(np.abs(X)/95, 1.1); return np.stack([X, P[..., 1]-t**2*(40-24*u**2)-t**1.5*8*np.sin(6.283*(X/95*1.55+.12*np.sign(X))), 738-y], -1)
def cape(left, nj=26, dy=8.):
    y = np.linspace(118, 722, int(604/dy)+1); K = key(CAPE, y); K[:, 3] = K[:, 3] if left else key(CAPE_WRAP, y).reshape(-1); X0 = 3. if left else -3.; e = K[:, 0] if left else K[:, 1]; u = np.linspace(0, 1, nj); X = -X0+(e[:, None]+X0)*u[None]; t = np.abs(X)/np.abs(e)[:, None]; G = np.stack([X, K[:, 2:3]-K[:, 3:4]*t**2.4, 738-y[:, None].repeat(nj, 1)], -1)
    if not left: q = np.clip((np.abs(X)/key(CAPE_EDGE, y).reshape(-1, 1)-.42)/.58, 0, 1.25); G[..., 1] -= key(CAPE_IN, y).reshape(-1, 1)*q**1.7
    G = sweep(G); return G[:, ::-1] if left else G      # 从背后看，画面左是他的左手
# ---------- 右护肩：从颈边扇形铺开，过棱再垂下去 ----------
PAUL = [  # 棱(X,Y,y) 垂面中段 下沿 起点
 [(-47,44,132),(-46.5,51,141),(-46,55,151),(-44,34,121)], [(-60,46,139),(-60,54,150),(-60,58.5,162),(-44,31,119)], [(-74,48,145),(-75,55,155),(-76,59.5,166),(-44,28,117.5)], [(-88,46,142.5),(-89,52,154),(-91,57.5,168.5),(-44,25,116.5)], [(-99,41,138.5),(-100,47,153),(-104,54,173),(-44,22,115.5)], [(-109,35,135.5),(-109,40,152),(-117,47,174.5),(-44,18,114.5)],
 [(-116,25,133.5),(-114.5,30,150),(-128,38,180),(-44,14,114)], [(-117.5,12,132.5),(-115,13,149),(-123.5,14,172),(-44,10,113.5)], [(-116,0,132),(-114.5,-2,148),(-124.5,-9,179),(-44,6,114)], [(-109.5,-12,133),(-110.5,-15,151),(-113,-22,175),(-44,1,115)], [(-101,-20,136.5),(-101.5,-24,153),(-104,-30,175),(-44,-4,116.5)], [(-92.5,-25,141),(-93,-28.5,155),(-94,-33,170),(-44,-8,118.5)], [(-80,-28,144.5),(-80,-31.5,153),(-80,-34,163),(-44,-12,121)], [(-66,-28,146),(-66,-31,152),(-66,-33,160),(-44,-15,124)], [(-48,-26,143),(-48,-28,147),(-48,-30,154),(-44,-17,127)]]
def pauldron(n=54, m=84):
    D = np.array(PAUL, float); R, A, B, P = D[:, 0], D[:, 1], D[:, 2], D[:, 3]; h = np.interp(np.arange(len(D)), [0, 4, 7, 10, 14], [2.5, 5.5, 2.2, 6.5, 3.5]); rows = [P]
    for t in (.3, .6, .86): r = P+(R-P)*t; r[:, 2] -= h*np.sin(np.pi*t*.96); rows.append(r)
    rows += [R, R+(A-R)*.35, A, A+(B-A)*.55, B, B+(B-A)*.25]; C = np.stack(rows); C[..., 2] = 738-C[..., 2]; t = np.r_[0, np.cumsum([np.linalg.norm(C[i+1]-C[i], axis=1).mean()**.5 for i in range(len(C)-1)])]; f = CubicSpline(t, C, axis=0, bc_type='natural')(np.linspace(0, t[-1], n)); u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[4], axis=0), axis=1)**.7)]; return CubicSpline(u, f, axis=1, bc_type='natural')(np.linspace(0, u[-1], m))

# ---------- 小腿、颈：横截面同手臂 ----------
CALF_R = [(530, -46, 21.5, -21, 22.5), (552, -48.5, 21, -15.5, 22), (575, -54, 20.3, -10.5, 21.6), (600, -61, 19.6, -6, 21), (620, -64.2, 19.6, -2.2, 20.6), (640, -67.6, 19.4, .8, 20.4), (660, -70.6, 19.4, 3.2, 20.6), (680, -74, 20, 5.6, 21.6), (696, -75.6, 21, 7.6, 23)]
CALF_L = [(530, 49, 21.5, -21, 22.5), (552, 51, 21, -15.5, 22), (575, 56.5, 20.3, -10.5, 21.6), (600, 62, 19.8, -6, 21), (620, 67, 19.8, -2.2, 20.6), (640, 70.8, 18.8, .8, 20.4), (660, 73.4, 18.2, 3.2, 20.6), (680, 75, 19, 5.6, 21.6), (696, 76.4, 21, 7.6, 23)]
NECK = [(72, 1.5, 19, -2, 20), (84, 1.5, 20.5, -4, 22), (95, 1.5, 22.5, -6.5, 24.5), (108, 1.5, 25.5, -9, 28.5), (120, 1, 28.5, -11, 32), (134, 1, 31.5, -10, 34.5)]
def tube(K, a0, a1, y0, y1, off=0., dy=5., nj=44):
    y = np.linspace(y0, y1, max(4, int((y1-y0)/dy)+1)); a = np.linspace(a0, a1, nj); A, Y = np.meshgrid(a, y); o = off(A, Y) if callable(off) else off; X, hx, yc, hy = np.moveaxis(key(K, Y), -1, 0); t = 2*np.pi*A; return np.stack([X+(hx+o)*np.sin(t), yc-(hy+o)*np.cos(t), 738.-Y], -1)
