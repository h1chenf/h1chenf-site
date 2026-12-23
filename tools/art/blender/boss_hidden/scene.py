"""整身的公用数据：各视图的深度图（谁挡着谁）、从三视图取的裂纹距离场。结果存缓存。"""
import numpy as np, os, pickle, glob, cv2
from scipy import ndimage as ndi
import raster, ref, noise
from ref import CACHE
from pieces import OUT
import lines_coat as LC
K = 4                          # 深度图每单位像素
BOX = dict(front=(145, 8, 503, 745), side=(690, 8, 862, 745), back=(1042, 8, 1398, 745)); BOX['right'] = BOX['side']
def names(): return sorted(os.path.basename(f)[:-4] for f in glob.glob(OUT+'*.pkl'))
def load(n): return pickle.load(open(OUT+n+'.pkl', 'rb'))
def depth(force=False):
    """{视图: (深度, 片号)}，另返回片名表。深度是到看的人的距离（越小越近）。"""
    fn = CACHE+'depth.pkl'
    if os.path.exists(fn) and not force: return pickle.load(open(fn, 'rb'))
    Z = {}; N = names(); M = {n: load(n)['mesh'] for n in N}
    for v, (x0, y0, x1, y1) in BOX.items():
        z = raster.ZBuf((y1-y0)*K, (x1-x0)*K)
        for n in N: x, y, d = ref.project(M[n]['V'].astype(float), v); z.add(np.stack([(x-x0)*K-.5, (y-y0)*K-.5, d], 1), M[n]['F'])
        id_ = np.full(z.T.shape, -1, np.int16)
        for i, (a, F, _) in enumerate(z.parts): id_[(z.T >= a) & (z.T < a+len(F))] = i
        Z[v] = (z.Z, id_)
    pickle.dump((Z, N), open(fn, 'wb'), 4); return Z, N
SF = 6                         # 距离场每图像素格数
def traced(view):
    """拆缝时描过的线，按所在的图分开。"""
    x0, _, x1, _ = BOX[view]; return [L for k, L in LC.R_.items() if L[:, 0].mean() > x0-40 and L[:, 0].mean() < x1+40 and k not in ('col_in',)]
def link(L, R=9., ang=.45):
    """断成几截的裂纹接起来：头对头、方向顺的补一小段。返回 (线组, 每条两头是不是真的头)。"""
    from scipy.spatial import cKDTree
    E = []; V = []; own = []
    for i, (p, _, _) in enumerate(L):
        m = min(len(p)-1, 14)
        for e, a, b in ((0, p[0], p[m]), (1, p[-1], p[-1-m])): t = a-b; E.append(a); V.append(t/max(np.hypot(*t), 1e-6)); own.append((i, e))
    E, V = np.array(E), np.array(V); C = []
    for a, b in cKDTree(E).query_pairs(R):
        if own[a][0] == own[b][0]: continue
        v = E[b]-E[a]; l = np.hypot(*v)
        if l < .6: C.append((l, a, b)); continue
        c1, c2 = V[a]@v/l, -V[b]@v/l
        if c1 > ang and c2 > ang: C.append((l*(1+2*(1-c1)+2*(1-c2)), a, b))
    free = np.ones(len(E), bool); out = list(L); fr = [[True, True] for _ in L]
    for _, a, b in sorted(C):
        if not (free[a] and free[b]): continue
        free[a] = free[b] = False; (i, e), (j, f) = own[a], own[b]; fr[i][e] = fr[j][f] = False; l = np.hypot(*(E[b]-E[a]))
        if l < .6: continue
        t = np.linspace(0, 1, max(3, int(l*3)))[:, None]; q = E[a]*(1-t)**3+3*(E[a]+V[a]*l*.33)*t*(1-t)**2+3*(E[b]+V[b]*l*.33)*t*t*(1-t)+E[b]*t**3; wa, wb, ka, kb = L[i][1][-e], L[j][1][-f], L[i][2][-e], L[j][2][-f]; t = t[:, 0]; out.append((q, wa*(1-t)+wb*t, (ka*(1-t)+kb*t)*.8)); fr.append([False, False])
    return out, fr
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
NOT = [('front', 319, 65, 328, 106)]
# 正好落在拆片缝上的两个大破口，留着
TORN = [('front', 236, 466, 260, 508), ('front', 380, 462, 394, 492)]
def crackfield(force=False):
    """{视图: (到最近裂纹的距离, 宽, 深浅, 是不是缝着线的大缝)}，单位图像素，左上角 BOX，SF 格一像素。拆片的缝和针脚已经剔掉。"""
    fn = CACHE+'cracks.pkl'
    if os.path.exists(fn) and not force: return pickle.load(open(fn, 'rb'))
    from scipy.spatial import cKDTree
    import stitch
    R = {}
    for v in ('front', 'side', 'back'):
        x0, y0, x1, y1 = BOX[v]; T = cKDTree(np.vstack([noise.resample(q, .5) for q in traced(v)])); st = stitch.marks(v); S = cKDTree(st) if len(st) else None; sm = [s.line for s in stitch.all_() if s.view == v]; Q = cKDTree(np.vstack(sm)) if sm else None; h, w = (y1-y0)*SF, (x1-x0)*SF; M = np.zeros((h, w), bool); W, D, G = (np.zeros((h, w), np.float32) for _ in range(3)); L = []
        for p, wd, dk in ref.cracks(BOX[v]):
            ln = np.hypot(*np.diff(p, axis=0).T).sum()
            if S is not None and ln < 13 and (S.query(p)[0] < 2.6).mean() > .5: continue      # 针脚的短横，另外当线做
            if Q is not None and (Q.query(p)[0] < 1.6).mean() > .6: continue                   # 缝本身，下面照描的线画
            if any(v == b[0] and ((p[:, 0] > b[1]) & (p[:, 0] < b[3]) & (p[:, 1] > b[2]) & (p[:, 1] < b[4])).mean() > .6 for b in NOT): continue
            if wd.mean() < .10 or (ln < 7 and wd.mean() < .22): continue
            L.append((p, wd, dk))
        n = len(L); L, fr = link(L); G_ = grow(L, fr, n)
        def put(p, a, b, g, ends):
            s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, s[-1], max(2, int(s[-1]*SF*1.6))); q = np.stack([np.interp(t, s, p[:, k]) for k in (0, 1)], 1); a, b = np.interp(t, s, a), np.interp(t, s, b); f = np.ones(len(t)); m = min(3.5, s[-1]*.4)
            if ends[0]: f = np.minimum(f, .10+.90*np.clip(t/m, 0, 1))
            if ends[1]: f = np.minimum(f, .10+.90*np.clip((s[-1]-t)/m, 0, 1))
            k = T.query(q)[0] > 1.4+.7*np.minimum(a, 2.5)
            for b_ in TORN:
                if b_[0] == v: k |= (q[:, 0] > b_[1]) & (q[:, 0] < b_[3]) & (q[:, 1] > b_[2]) & (q[:, 1] < b_[4]) & (a > .9)
            q, a, b = q[k], np.minimum(a*f, 2.8)[k], b[k]
            if len(q) < 8: return
            ix = np.round((q[:, 0]-x0+.5)*SF-.5).astype(int); iy = np.round((q[:, 1]-y0+.5)*SF-.5).astype(int); k = (ix >= 0) & (ix < w) & (iy >= 0) & (iy < h); M[iy[k], ix[k]] = True; W[iy[k], ix[k]] = a[k]; D[iy[k], ix[k]] = b[k]; G[iy[k], ix[k]] = g
        for p, a, b in G_: put(p, a, b, 0., (False, True))
        for (p, a, b), e in zip(L, fr): put(p, a, b, 0., (e[0] and a[:9].mean() < .14, e[1] and a[-9:].mean() < .14))
        for s in stitch.all_():
            if s.view == v: q = noise.rough(s.line, .55, .3, int(s.t[0]*100) % 997, 7.); put(q, np.full(len(q), .55), np.full(len(q), .8), 1., (True, True))
        d, (iy, ix) = ndi.distance_transform_edt(~M, return_indices=True); bl = lambda I: cv2.GaussianBlur(I[iy, ix], (0, 0), SF*.22).astype(np.float32); R[v] = (np.minimum(d/SF, 60).astype(np.float32), bl(W), bl(D), bl(G)); print(v, '裂纹', n, '条，接了', len(L)-n, '处，续了', len(G_), '头')
    pickle.dump(R, open(fn, 'wb'), 4); return R
