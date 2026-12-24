"""把三视图“照”回模型上：每个点问一遍正、侧、背（右侧面用左侧镜过来），朝得正、没被挡住的那张说了算。
取回来的东西分开存：底色的明暗（去掉了大片光影）、哪里是裂开露出来的黑、浮雕的起伏方向。烘贴图和快看用的是同一套。"""
import numpy as np, cv2, os
from scipy import ndimage as ndi
from sdfkit import *
from refs import *
import comb
S = 4
G = lambda a, s: cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), s)
YAWS = dict(front=0, side=90, back=180)
AXES = dict(front=((1, 0, 0), (0, 0, -1)), back=((-1, 0, 0), (0, 0, -1)), side=((0, 1, 0), (0, 0, -1)), right=((0, 1, 0), (0, 0, -1)))      # 图上往右、往下对应的模型方向
def up4(a, inter=cv2.INTER_CUBIC): return cv2.resize(np.asarray(a, np.float32), None, fx=S, fy=S, interpolation=inter)
def big(a, s):
    """大半径的模糊先缩小再算。"""
    k = max(1, int(s/4)); h, w = a.shape; return G(a, s) if k == 1 else cv2.resize(G(cv2.resize(a, (w//k, h//k), interpolation=cv2.INTER_AREA), s/k), (w, h), interpolation=cv2.INTER_LINEAR)
def islands(b, area, keep=True):
    """黑块里面小于 area 的亮斑（反光）算作黑。b: 布尔图。"""
    L, n = ndi.label(~b); sz = np.bincount(L.ravel(), minlength=n+1); sm = sz < area; sm[0] = False; return b | sm[L]
class View:
    """一张视图里用得着的几张图，都是 4 倍大小。"""
    def __init__(s, c, v, face=None, thr=.25, white=True):
        """第一次算要半分钟，算完存着；下回直接读。"""
        import hashlib, inspect
        s.c, s.v = c, v; s.m = mask(c, v); fn = CACHE+f'view_{c}_{v}_'+hashlib.md5((repr((face, thr, white))+inspect.getsource(View._make)).encode()).hexdigest()[:10]+'.npz'
        if not os.path.exists(fn): s._make(face, thr, white); np.savez(fn, sd=s.sd.astype(np.float16), flat=s.flat.astype(np.float16), H=s.H.astype(np.float16), HW=s.HW.astype(np.float16), B=s.B.astype(np.float16), L=s.L.astype(np.float16), lo=s.lo.astype(np.float16), ok=s.ok)
        z = np.load(fn); s.sd, s.flat, s.H, s.HW, s.lo, s.B, s.L = (z[k].astype(np.float32) for k in ('sd', 'flat', 'H', 'HW', 'lo', 'B', 'L')); s.ok = z['ok']
    def _make(s, face, thr, white):
        c, v = s.c, s.v; s.L = comb.whole(c, v, S); g = s.L
        if white:
            b = g < thr; b = islands(b, 26*S*S); s.poly = None
            if face is not None: F = np.zeros(g.shape, np.uint8); cv2.fillPoly(F, [np.round((np.asarray(face)+.5)*S).astype(np.int32)], 1); b |= F > 0
            b &= up4(s.m, cv2.INTER_LINEAR) > .5; d = cv2.distanceTransform(b.astype(np.uint8), cv2.DIST_L2, 5)-cv2.distanceTransform((~b).astype(np.uint8), cv2.DIST_L2, 5); s.sd = G(d, .8)/S      # 正数 = 在黑里头，单位是原图像素
            K_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7*S+1, 7*S+1)); cl = cv2.morphologyEx(g, cv2.MORPH_CLOSE, K_); rel = G((cl-g)/np.maximum(cl, .25), .3*S); s.sd = np.maximum(s.sd, np.clip((rel-.30)*3., -9, .9)*np.where(rel > .1, 1, 9))      # 细裂线：比旁边暗三成以上的窄线也算黑
            ok = (s.sd < -.9) & (up4(cv2.erode(s.m.astype(np.uint8), np.ones((3, 3), np.uint8)), cv2.INTER_LINEAR) > .5)
        else:      # 黑衣：细的亮线是缝线；贴着剪影边的亮边是抠图的白边，不要
            K_ = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (6*S+1, 6*S+1)); th = g-cv2.morphologyEx(g, cv2.MORPH_OPEN, K_); di = cv2.distanceTransform(s.m.astype(np.uint8), cv2.DIST_L2, 5); mx = G(cv2.dilate(th, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3*S+1, 3*S+1))), .5*S); s.sd = np.clip((th-.05)/.50, 0, 1)*np.clip((mx-.15)/.14, 0, 1)*np.clip((up4(di, cv2.INTER_LINEAR)-3.2)/1.2, 0, 1)      # 图上多亮就盖多少线色，灰的地方不会糊成一条白带
            ok = up4(cv2.erode(s.m.astype(np.uint8), np.ones((5, 5), np.uint8)), cv2.INTER_LINEAR) > .5
        s.ok = ok; w = ok.astype(np.float32); l = np.log(np.clip(g, .02, 1.2)); f = lambda q, sg: big(q*w, sg*S)/np.maximum(big(w, sg*S), 1e-3); lo = f(l, 16.); near = np.where(ok, l, f(l, 1.2)); s.flat = near-lo      # 去掉大片光影以后剩的细明暗（对数）；贴着黑裂口的那一圈拿旁边的补，不然会亮出一道白边
        def rel_(sg): h = G(near, .45*S)-f(l, sg); q = np.percentile(np.abs(h[ok]), 88)+1e-6; return G(np.where(ok | ((s.sd > -1.6) & white), np.tanh(h/q/1.5), 0.).astype(np.float32), .25*S)
        s.HW = rel_(6.); s.H = rel_(3.) if white else s.HW      # H 细的，瓷壳用；HW 宽的，布褶和头发用
        s.lo = lo; h = big(near, 1.7*S)-f(l, 17.); q = np.percentile(np.abs(h[ok]), 85)+1e-6; s.B = np.tanh(h/q/1.3).astype(np.float32)      # 大褶：拿来真的推动网格
class Paint:
    """parts: [dict(name, V, Q, grp)]；grp 相同的零件当成一回事（比如头发里的几块）。"""
    def __init__(s, c, parts, views, ss=2, need=None, rim=3, alt=None):
        """need: {组: 哪些像素许用}；alt: {(组, 视图): (换成哪张图, 算遮挡时哪几组不算)}。"""
        s.c, s.views = c, views; s.alt = {k: a[0] for k, a in (alt or {}).items()}; s.grps = sorted({p['grp'] for p in parts}); Vs, Qs, Is, o = [], [], [], 0
        for p in parts: Vs.append(p['V']); Qs.append(p['Q']+o); Is.append(np.full(len(p['Q']), s.grps.index(p['grp']))); o += len(p['V'])
        V, Q, I = np.vstack(Vs), np.vstack(Qs), np.concatenate(Is); k = VIEW[c]; s.val = {}
        for v in views:
            x = {'front': k['FX'], 'side': k['SX'], 'back': k['BX']}[v]; s.val[v] = {}
            def seen(on): sh = Shot(V, Q[on], yaw=YAWS[v], W=1024, H=1024, cx=511.5-x, cz=k['GZ']-511.5, scale=1., ss=ss); d = np.full(sh.hit.shape, -1); d[sh.hit] = I[on][sh.T[sh.hit]//2]; return d
            id_ = seen(np.ones(len(Q), bool))
            for gi, g in enumerate(s.grps):
                X = s.alt.get((g, v), views[v]); m = (seen(~np.isin(I, [s.grps.index(q) for q in alt[(g, v)][1]])) if (g, v) in s.alt else id_) == gi; m = m.reshape(1024, ss, 1024, ss).mean((1, 3)) > .74; m = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0; m &= cv2.erode(X.m.astype(np.uint8), np.ones((rim, rim), np.uint8)) > 0
                if need and g in need: m &= need[g](X)
                if m.sum() < 12: s.val[v][g] = None; continue
                d, (iy, ix) = ndi.distance_transform_edt(~m, return_indices=True); s.val[v][g] = (G(d, .7), G(ix, .8), G(iy, .8), np.minimum(ndi.distance_transform_edt(m), 12).astype(np.float32))
    def look(s, P, N, g, pw=3., reach=5., only=None, bias=None, wide=False, full=.10, soft=None):
        """返回 dict：flat 细明暗、sd 黑的带号距离、gn 浮雕把法线推向哪、w 总把握（0..1；离看得见的地方太远、太斜的地方是 0，退回素的，不拿旁边的硬抹过去）。full: 分量到多少算有把握。soft: 离看得见的边多少像素以内慢慢松手（每个点一个数，0 = 不松），接别的图时就没有一道齐边。"""
        n = len(P); W = np.zeros(n, np.float32); F = np.zeros(n, np.float32); D = np.zeros(n, np.float32); GN = np.zeros((n, 3), np.float32); Hh = np.zeros(n, np.float32); BB = np.zeros(n, np.float32); LL = np.zeros(n, np.float32)
        for v in ('front', 'back', 'side', 'right'):
            if (only and v not in only) or ('side' if v == 'right' else v) not in s.val: continue
            q = 'side' if v == 'right' else v; val = s.val[q].get(g); X = s.alt.get((g, q), s.views[q])
            if val is None: continue
            f = N@np.array(DIR[v], np.float32); i = np.flatnonzero(f > .02)
            if not len(i): continue
            x, y = project(s.c, P[i], 'side' if v == 'right' else v); x = x.astype(np.float32); y = y.astype(np.float32); d, tx, ty, di = (sample(a, x, y) for a in val); q_ = np.clip(d/1.2, 0, 1); x = x+(tx-x)*q_; y = y+(ty-y)*q_; b_ = 1. if bias is None else bias.get(v, 1.); w = f[i]**pw*np.exp(-(d/(reach[i] if np.ndim(reach) else reach))**2)*(b_[i] if np.ndim(b_) else b_); w = w if soft is None else w*np.where(soft[i] > 0, np.clip(di/np.maximum(soft[i], 1e-3), .02, 1), 1); XH = X.HW if wide else X.H
            j = w > 1e-4; i, x, y, w = i[j], x[j], y[j], w[j]
            if not len(i): continue
            at = lambda M: comb.at(M, x, y, S); e = .5; gx = (at4(XH, x+e, y)-at4(XH, x-e, y))/(2*e); gy = (at4(XH, x, y+e)-at4(XH, x, y-e))/(2*e); ax, ay = (np.array(a, np.float32) for a in AXES[v]); W[i] += w; F[i] += w*at(X.flat); D[i] += w*at(X.sd); Hh[i] += w*at(XH); BB[i] += w*at(X.B); LL[i] += w*at(X.L); GN[i] += w[:, None]*(gx[:, None]*ax+gy[:, None]*ay)
        k = np.maximum(W, 1e-6); return dict(flat=F/k, sd=np.where(W > 1e-6, D/k, -9.), H=Hh/k, B=BB/k, L=LL/k, gn=GN/k[:, None], w=np.clip(W/full, 0, 1))
def at4(M, x, y): return comb.at(M, x, y, S)
def bump(N, gn, a):
    """法线按起伏的坡度推一把。"""
    t = gn-(gn*N).sum(1, keepdims=True)*N; return unit(N-a*t)
