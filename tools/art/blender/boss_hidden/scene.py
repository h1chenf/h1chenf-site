"""整身的公用数据：各视图的深度图（谁挡着谁）、从三视图取的裂纹距离场。结果存缓存。"""
import numpy as np, os, pickle, glob, cv2
from scipy import ndimage as ndi
import raster, ref, noise
from ref import CACHE
from pieces import OUT
from shell import inpoly
import lines_coat as LC
import form
K = 4                          # 深度图每单位像素
BOX = dict(front=(145, 8, 503, 745), side=(690, 8, 862, 745), back=(1042, 8, 1398, 745)); BOX['right'] = BOX['side']
def names(): return sorted(os.path.basename(f)[:-4] for f in glob.glob(OUT+'*.pkl'))
def load(n): return pickle.load(open(OUT+n+'.pkl', 'rb'))
OPEN = np.vstack([LC.SLIT_R, LC.SLIT_L[::-1]])      # 三视图上长衣敞着、露出腿的那一片（正视图）
def in_open(x, y): return inpoly(np.atleast_2d(x), np.atleast_2d(y), OPEN)[0] & (np.ravel(y) > 301)
def as_drawn(n, m):
    """一块壳在三视图上的样子：放长过的收回原来的尺寸；照成图添出来、三视图上没有的布去掉。返回 顶点、面。"""
    V, F = form.short(n, m['V'].astype(float)), m['F']
    if n.endswith('里衬'): return V, F[:0]
    if n.endswith('内襟'): c = V[F].mean(1); x, y, _ = ref.project(c, 'front'); F = F[~in_open(x, y)]
    return V, F
def depth(force=False):
    """{视图: (深度, 片号)}，另返回片名表。深度是到看的人的距离（越小越近）。"""
    fn = CACHE+'depth.pkl'
    if os.path.exists(fn) and not force: return pickle.load(open(fn, 'rb'))
    Z = {}; N = names(); M = {n: as_drawn(n, load(n)['mesh']) for n in N}
    for v, (x0, y0, x1, y1) in BOX.items():
        z = raster.ZBuf((y1-y0)*K, (x1-x0)*K)
        for n in N: x, y, d = ref.project(M[n][0], v); z.add(np.stack([(x-x0)*K-.5, (y-y0)*K-.5, d], 1), M[n][1])
        id_ = np.full(z.T.shape, -1, np.int16)
        for i, (a, F, _) in enumerate(z.parts): id_[(z.T >= a) & (z.T < a+len(F))] = i
        Z[v] = (z.Z, id_)
    pickle.dump((Z, N), open(fn, 'wb'), 4); return Z, N
SF = 6                         # 距离场每图像素格数
def traced(view):
    """拆缝时描过的线，按所在的图分开。"""
    x0, _, x1, _ = BOX[view]; return [L for k, L in LC.R_.items() if L[:, 0].mean() > x0-40 and L[:, 0].mean() < x1+40 and k not in ('col_in',)]
def ends(L, r=.8):
    """每条裂纹的两头是不是断头（旁边没有别的裂纹接着）。"""
    from scipy.spatial import cKDTree
    P = np.vstack([p for p, _, _ in L]); own = np.concatenate([np.full(len(p), i) for i, (p, _, _) in enumerate(L)]); T = cKDTree(P); return [[not any(own[k] != i for k in T.query_ball_point(p[e], r)) for e in (0, -1)] for i, (p, _, _) in enumerate(L)]
def keep(L, r=.9, strong=.10, long=9.):
    """挑裂纹：够深或够长的留下；浅的只留两头都接在留下的裂纹上的（它们是同一道裂纹里浅下去的那截）。"""
    from scipy.spatial import cKDTree
    n = len(L); m = np.array([w.mean() for _, w, _ in L]); ln = np.array([np.hypot(*np.diff(p, axis=0).T).sum() for p, _, _ in L]); ok = (m >= strong) & (ln >= 3) | (ln >= long) & (m >= .045); E = np.array([[p[0], p[-1]] for p, _, _ in L]).reshape(-1, 2); T = cKDTree(E); nb = [[[k//2 for k in T.query_ball_point(E[2*i+e], r) if k//2 != i] for e in (0, 1)] for i in range(n)]
    for lim, both in ((.09, False), (.05, True), (.05, True), (.022, True), (.022, True)):
        add = [i for i in range(n) if not ok[i] and m[i] >= lim and (all if both else any)(any(ok[k] for k in q) for q in nb[i])]; ok[add] = True
    return [L[i] for i in range(n) if ok[i]]
def sides(L):
    """裂纹两边都得是亮的瓷面。一边亮一边暗，那是影子的边、前后两片的交界；两边都暗，那是在阴影里；一边是背景，那是轮廓。按这个给每一点打分，0 就不是裂纹。"""
    ss = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); g = cv2.medianBlur(cv2.cvtColor(ref.sheet(), cv2.COLOR_RGB2GRAY), 3).astype(np.float32)/255; g[ref.outside()] = 0; f = lambda x: x.astype(np.float32); out = []
    for p, w, _ in L:
        t = np.gradient(ndi.gaussian_filter1d(p, 3, axis=0, mode='nearest'), axis=0); t /= np.maximum(np.hypot(*t.T), 1e-6)[:, None]; h = np.minimum(w, 3)/2; S = [np.max([raster.sample(g, f(p[:, 0]-k*t[:, 1]*(h+o)), f(p[:, 1]+k*t[:, 0]*(h+o))) for o in (1.2, 2., 2.9)], 0) for k in (-1, 1)]; a, b = np.minimum(*S), np.maximum(*S); out.append(ndi.gaussian_filter1d(ss(a/np.maximum(b, .02), .55, .75)*ss(a, .34, .50), 5, mode='nearest'))
    return out
def grow(L, fr, seed=0):
    """裂纹没接上的头，顺着走向再细细裂出去一段，碰到别的裂纹就停。"""
    from scipy.spatial import cKDTree
    P = np.vstack([noise.resample(p, .5) for p, _, _ in L]); own = np.concatenate([np.full(len(noise.resample(p, .5)), i) for i, (p, _, _) in enumerate(L)]); T = cKDTree(P); r = np.random.default_rng(seed); out = []
    for i, (p, w, d) in enumerate(L):
        for e in (0, 1):
            m = min(len(p)-1, 16); a, b = (p[0], p[m]) if e == 0 else (p[-1], p[-1-m]); wm = float(np.mean(w[:m] if e == 0 else w[-m:]))
            if not fr[i][e] or wm < .14: continue
            v = (a-b)/max(np.hypot(*(a-b)), 1e-6); th = np.arctan2(v[1], v[0]); n = int((3+9*r.random()*min(wm/.5, 1.3))/.5); q = [a]; k = 0.; nx = r.integers(4, 9)
            for j in range(n):
                if j == nx: th += r.choice((-1, 1))*r.uniform(.35, .8); nx += r.integers(5, 11)
                th += r.normal(0, .07); c = q[-1]+.5*np.array([np.cos(th), np.sin(th)]); q.append(c); z = [g for g in T.query_ball_point(c, .7) if own[g] != i]
                if z and j > 1: q.append(P[z[0]]); break
            q = np.array(q); t = np.linspace(0, 1, len(q)); w0 = min(wm*.75, .55); out.append((q, w0*(1-.75*t)+.05, .5*(1-.5*t)))
    return out
# 图上的明暗交界、五官折线，不是裂纹：(视图, x0, y0, x1, y1)
NOT = [('front', 383, 150, 398, 206), ('front', 319, 65, 328, 106), ('front', 344, 40, 363, 82), ('side', 716, 166, 740, 202)]      # 最后一处：正视图上已经缝过的那道，侧视图上又看见一次
# 正好落在拆片缝上的几个大破口，留着
TORN = [('front', 236, 466, 260, 508), ('front', 380, 462, 394, 492), ('front', 406, 396, 418, 442), ('front', 410, 558, 428, 626)]
# 图上有、但是压在明暗交界上取不干净的裂纹，手描：(视图, 点, 宽)
_m = lambda w, *p: ('front', list(p), w)
DRAW = [_m(.62, (323.2,37),(323.6,41),(324,45)), _m(.30, (324,45),(324.2,49),(323.9,54)), _m(.62, (323.9,54),(323.7,59.6),(323.1,60.7)),      # 面罩：正中一道，下面几道细的
        _m(.42, (322.6,65.4),(324.1,67.6),(324.4,71.5)), _m(.34, (349.6,71.6),(346.2,74),(343.2,76.5),(338.4,78.4),(335.7,80.7),(334.6,82.9),(330.7,86.2),(327.3,88.4)), _m(.38, (327.3,88.4),(327.6,84),(328.4,81.2),(330,79.4)), _m(.46, (335.2,75.6),(336.7,75),(336.5,73.2)), _m(.06, (336.5,73.2),(334.8,70.1),(333.2,66)),
        _m(.10, (330.1,61.4),(332.3,64),(335.1,64.6),(336.4,63.9)), _m(.30, (336.4,63.9),(336.6,60.2)), _m(.40, (341,61.4),(344.8,58.2)), _m(.40, (332.2,46),(330.9,49),(330.3,51.6)), _m(.22, (333.8,91),(333.6,96.8),(332.8,100.2)), _m(.10, (318.4,78.4),(321.8,79.8),(323.6,81.9),(325.1,83)), _m(.36, (323.5,96.4),(323.4,101.4)), _m(.05, (323.8,96.2),(328.6,95.3)),
        _m(.05, (305.1,48.6),(306.4,53),(308.6,57)), _m(.06, (311.4,71.5),(312,75.4),(314,80.6)), _m(.05, (310,87),(312.4,90.4)), _m(.12, (316.6,90.6),(318.6,90.2)), _m(.05, (315,95.4),(318,99.2)), _m(.14, (319.8,53.2),(322,54.8))]
FACE = np.array(LC.MASK_O, float)      # 面罩上自动取的裂纹又碎又乱（图上那里全是光影过渡），一律不要，只用手描的
# 图上釉面整块崩掉、露出灰褐胎子的地方
CHIP = [('front', [(373.6,157.2),(375.4,154.2),(377.4,153.4),(379.0,151.8),(381.4,154.6),(383.4,157.2),(384.2,160.4),(381.8,161.2),(379.0,161.6),(376.2,160.6)]), ('front', [(382.4,112.2),(385.0,111.6),(387.4,114.6),(388.8,118.6),(386.6,119.0),(384.4,116.8)])]
def crackfield(force=False):
    """{视图: (到最近裂纹的距离, 宽, 深浅, 是不是缝着线的大缝, 这里图上看不看得清)}，单位图像素，左上角 BOX，SF 格一像素。拆片的缝和针脚已经剔掉。"""
    fn = CACHE+'cracks.pkl'
    if os.path.exists(fn) and not force: return pickle.load(open(fn, 'rb'))
    from scipy.spatial import cKDTree
    import stitch
    R = {}
    for v in ('front', 'side', 'back'):
        x0, y0, x1, y1 = BOX[v]; T = cKDTree(np.vstack([noise.resample(q, .5) for q in traced(v)])); st = stitch.marks(v); S = cKDTree(st) if len(st) else None; sm = [s.line for s in stitch.all_() if s.view == v]; Q = cKDTree(np.vstack(sm)) if sm else None; h, w = (y1-y0)*SF, (x1-x0)*SF; M = np.zeros((h, w), bool); W, D, G = (np.zeros((h, w), np.float32) for _ in range(3)); L = []
        raw = ref.cracks(BOX[v])
        for (p, wd, dk), ok in zip(raw, sides(raw)):
            ln = np.hypot(*np.diff(p, axis=0).T).sum(); torn = any(b[0] == v and ((p[:, 0] > b[1]) & (p[:, 0] < b[3]) & (p[:, 1] > b[2]) & (p[:, 1] < b[4])).mean() > .5 for b in TORN)
            if S is not None and ln < 13 and (S.query(p)[0] < 2.6).mean() > .5: continue      # 针脚的短横，另外当线做
            if Q is not None and (Q.query(p)[0] < 1.6).mean() > .6: continue                   # 缝本身，下面照描的线画
            if v == 'front' and inpoly(p[:, 0][None], p[:, 1][None], FACE).mean() > .55: continue
            if any(v == b[0] and ((p[:, 0] > b[1]) & (p[:, 0] < b[3]) & (p[:, 1] > b[2]) & (p[:, 1] < b[4])).mean() > .6 for b in NOT): continue
            if not torn:
                if ok.mean() < .45: continue
                wd = wd*ok
            if wd.mean() >= .022: L.append((p, np.maximum(wd, .03), dk))
        L = keep(L); n = len(L); fr = ends(L); G_ = grow(L, fr, n)
        def put(p, a, b, g, ends, free=False):
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1]*SF*1.6))); q = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1); a, b = np.interp(t, s, a), np.interp(t, s, b); f = np.ones(len(t)); m = min(3.5, s[-1]*.4)
            if ends[0]: f = np.minimum(f, .10+.90*np.clip(t/m, 0, 1))
            if ends[1]: f = np.minimum(f, .10+.90*np.clip((s[-1]-t)/m, 0, 1))
            dd = T.query(q)[0]; lim = 1.4+.7*np.minimum(a, 2.5); k = (dd > lim) | free
            if not free: f = f*(.12+.88*np.clip((dd-lim)/(1.2+1.6*np.minimum(a, 2.)), 0, 1))      # 快碰到拆片的缝时收尖，不要一刀平的头
            for b_ in TORN:
                if b_[0] == v: k |= (q[:, 0] > b_[1]) & (q[:, 0] < b_[3]) & (q[:, 1] > b_[2]) & (q[:, 1] < b_[4]) & (a > .9)
            q, a, b = q[k], np.minimum(a*f, 2.8)[k], b[k]
            if len(q) < 8: return
            ix = np.round((q[:, 0]-x0+.5)*SF-.5).astype(int); iy = np.round((q[:, 1]-y0+.5)*SF-.5).astype(int); k = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h); M[iy[k], ix[k]] = True; W[iy[k], ix[k]] = a[k]; D[iy[k], ix[k]] = b[k]; G[iy[k], ix[k]] = g
        for p, a, b in G_: put(p, a, b, 0., (False, True))
        for (p, a, b), e in zip(L, fr): put(p, a, b, 0., (e[0] and a[:9].mean() < .14, e[1] and a[-9:].mean() < .14))
        for u, l, a in DRAW:
            if u == v: q = noise.rough(np.array(l, float), .30, .3, 5, 6.); put(q, np.full(len(q), a), np.full(len(q), .8), 0., (False, True), True)
        for s in stitch.all_():
            if s.view == v: q = noise.rough(s.line, .55, .3, int(s.t[0]*100) % 997, 7.); put(q, np.full(len(q), .55), np.full(len(q), .8), 1., (True, True), s.name in ('后缝_后垂', '右前摆侧缝', '左前摆缝'))      # 这几道缝在一整片当中，得画出来；别的缝就是片和片的交界
        sm_ = cv2.GaussianBlur(np.where(M, W, 0), (0, 0), 2.2*SF)/np.maximum(cv2.GaussianBlur(M.astype(np.float32), (0, 0), 2.2*SF), 1e-4); W = np.where(M, .55*W+.45*np.minimum(sm_, W+.35), 0); d, (iy, ix) = ndi.distance_transform_edt(~M, return_indices=True); bl = lambda I: cv2.GaussianBlur(I[iy, ix], (0, 0), SF*.22).astype(np.float32); b_ = cv2.GaussianBlur(cv2.morphologyEx(cv2.medianBlur(cv2.cvtColor(ref.sheet(), cv2.COLOR_RGB2GRAY), 3), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))[y0:y1, x0:x1].astype(np.float32)/255, (0, 0), 3.); lit = cv2.resize(np.clip((b_-.42)/.14, 0, 1), (w, h), interpolation=cv2.INTER_LINEAR); R[v] = (np.minimum(d/SF, 60).astype(np.float32), bl(W), bl(D), bl(G), lit); print(v, '裂纹', n, '段，断头', sum(map(sum, fr)), '，续了', len(G_), '头', flush=True)
    pickle.dump(R, open(fn, 'wb'), 4); return R
