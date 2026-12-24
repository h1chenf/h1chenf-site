"""一块壳：底面摊成画布 → 压褶子和片层 → 按图上描的边切出形状 → 给厚度、断口、内侧 → 出网格。
画布 (u 向右, v 向下) 从外面看是正的；法线 = 下 × 右，朝外。"""
import numpy as np, cv2, triangle as tr
from scipy import ndimage as ndi
from scipy.interpolate import RectBivariateSpline
from skimage.measure import find_contours, approximate_polygon
import raster, flat, noise, ref
PAD = 5.0
def unit(v): return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def mblur(I, M, s):
    """只在有效区里抹匀。"""
    W = cv2.GaussianBlur(M.astype(np.float32), (0, 0), s); r = cv2.GaussianBlur(np.where(M[..., None] if I.ndim == 3 else M, I, 0).astype(np.float32), (0, 0), s); return r/np.maximum(W, 1e-4)[..., None] if I.ndim == 3 else r/np.maximum(W, 1e-4)
def refine(G, step=1.0):
    """网格按双三次样条加密。"""
    ni, nj = G.shape[:2]; a = np.linalg.norm(np.diff(G[..., :3], axis=0), axis=2).max(1); b = np.linalg.norm(np.diff(G[..., :3], axis=1), axis=2).max(0)
    f = lambda d: np.concatenate([np.linspace(k, k+1, max(1, int(np.ceil(x/step))), endpoint=False) for k, x in enumerate(d)]+[[len(d)]]); u, v = f(a), f(b)
    return np.stack([RectBivariateSpline(np.arange(ni), np.arange(nj), G[..., k], kx=min(3, ni-1), ky=min(3, nj-1), s=0)(u, v) for k in range(G.shape[2])], -1)

class Patch:
    def __init__(s, name, G, tpu=6.0, thick=4.0, smooth=.6, it=12, c=None, rot=0, old=None):
        """G (ni,nj,3)：i 往下，j 往右（从外面看）。old：同样的网格在三视图上原来的位置（放长、放宽过的片才给），对图、描边都用它。"""
        s.name, s.tpu, s.thick0 = name, float(tpu), thick; U = flat.flatten(G, it, c)
        if rot: a = np.radians(rot); U = U@np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        s.org = U.reshape(-1, 2).min(0)-PAD; sz = U.reshape(-1, 2).max(0)+PAD-s.org; s.w, s.h = (np.ceil(sz*tpu).astype(int)+1); R = refine(np.concatenate([G, U] if old is None else [G, U, old], 2), 1.2); F = flat.grid_faces(*R.shape[:2])
        s.st = flat.stretch(G, U); out, t = raster.uv((R[..., 3:5].reshape(-1, 2)-s.org)*tpu-.5, F, np.concatenate([R[..., :3], R[..., 5:]], 2).reshape(R.shape[0]*R.shape[1], -1), s.h, s.w); s.ok = t >= 0; s.P0 = s._fill(out[..., :3], s.ok, smooth*tpu); s.N0 = s.normal(s.P0, 0.); s.Q0, s.M0 = s.P0, s.N0
        if old is not None: s.Q0 = s._fill(out[..., 3:], s.ok, smooth*tpu); s.M0 = s.normal(s.Q0, 0.)      # Q0、M0：对着三视图时用的位置和朝向
        s.H = np.zeros((s.h, s.w), np.float32); s.D = np.zeros_like(s.H); s.sd = None; s.t = np.full_like(s.H, thick); s.tags = {}
        s.u = ((np.arange(s.w)+.5)/tpu+s.org[0]).astype(np.float32)[None].repeat(s.h, 0); s.v = ((np.arange(s.h)+.5)/tpu+s.org[1]).astype(np.float32)[:, None].repeat(s.w, 1)
    def _fill(s, I, ok, sg):
        """有效区外按最近点往外平推，免得边上法线乱掉。"""
        d, (iy, ix) = ndi.distance_transform_edt(~ok, return_indices=True); J = I[iy, ix]
        # 沿边界处的切向外推：用往里镜像的点做线性外推
        yy, xx = np.nonzero((~ok) & (d < PAD*s.tpu*1.5)); my = np.clip(2*iy[yy, xx]-yy, 0, s.h-1); mx = np.clip(2*ix[yy, xx]-xx, 0, s.w-1); g = ok[my, mx]; J[yy[g], xx[g]] = 2*I[iy[yy[g], xx[g]], ix[yy[g], xx[g]]]-I[my[g], mx[g]]
        return cv2.GaussianBlur(J, (0, 0), sg) if sg > 0 else J
    def normal(s, P, sg=0.):
        if sg: P = cv2.GaussianBlur(P, (0, 0), sg*s.tpu)
        du = np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 1, 0, ksize=3) for k in range(3)], -1); dv = np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 0, 1, ksize=3) for k in range(3)], -1); return unit(np.cross(dv, du)).astype(np.float32)
    # ---------- 看图上的位置 ----------
    def xy(s, view): x, y, _ = ref.project(s.Q0, view); return x, y
    def facing(s, view): return s.M0@ref.viewdir(view)
    def poly(s, view, pts, side=None):
        """图上描的多边形（该视图像素坐标）落在画布上的遮罩。side：只取朝这一面的（点乘 > side）。"""
        x, y = s.xy(view); m = inpoly(x, y, np.asarray(pts, float)); return m if side is None else m & (s.facing(view) > side)
    def px(s, U): return (np.asarray(U, float)-s.org)*s.tpu-.5
    def at(s, I, U): q = s.px(U); return raster.sample(I, q[..., 0], q[..., 1])
    def find(s, view, pts, face=.02, near=None):
        """图上的点 → 画布坐标（取看得见的那一面）。找不到返回 nan。"""
        x, y = s.xy(view); f = (s.facing(view) > face) & s.ok; f &= (s.sd > -2) if s.sd is not None else True; P = np.asarray(pts, float).reshape(-1, 2); k = 3; X, Y, FF = x[::k, ::k], y[::k, ::k], f[::k, ::k]; iy, ix = np.nonzero(FF)
        if not len(iy): return np.full((len(P), 2), np.nan)
        from scipy.spatial import cKDTree
        T = cKDTree(np.stack([X[iy, ix], Y[iy, ix]], 1)); d, i = T.query(P); q = np.stack([ix[i]*k, iy[i]*k], 1).astype(float)
        for _ in range(4):           # 牛顿两步修到亚像素
            c = raster.sample(np.stack([x, y], -1), q[:, 0], q[:, 1]); e = 1.5; jx = (raster.sample(np.stack([x, y], -1), q[:, 0]+e, q[:, 1])-raster.sample(np.stack([x, y], -1), q[:, 0]-e, q[:, 1]))/(2*e); jy = (raster.sample(np.stack([x, y], -1), q[:, 0], q[:, 1]+e)-raster.sample(np.stack([x, y], -1), q[:, 0], q[:, 1]-e))/(2*e)
            r = P-c; det = jx[:, 0]*jy[:, 1]-jy[:, 0]*jx[:, 1]; g = np.abs(det) > 1e-4; det = np.where(g, det, 1); st = np.stack([(r[:, 0]*jy[:, 1]-jy[:, 0]*r[:, 1])/det, (jx[:, 0]*r[:, 1]-r[:, 0]*jx[:, 1])/det], 1); q += np.clip(np.where(g[:, None], st, 0), -4, 4)
        c = raster.sample(np.stack([x, y], -1), q[:, 0], q[:, 1]); bad = np.hypot(*(c-P).T) > (near or 1.5); u = (q+.5)/s.tpu+s.org; u[bad] = np.nan; return u
    # ---------- 切形状 ----------
    def cut(s, m): s.sd = sdist(m & s.ok, s.tpu)
    def chip(s, big=0., bsize=12., small=.9, ssize=3.4, seed=0, keep=None):
        """边上崩掉一块一块：以胞格为单位往里退。keep：0 处不崩（缝合边）。"""
        k = 1. if keep is None else keep
        if big: s.sd = s.sd-(noise.cells(s.u, s.v, bsize, seed, warp=1.2)[1]**1.6*big*k).astype(np.float32)
        if small: s.sd = s.sd-(noise.cells(s.u, s.v, ssize, seed+5, warp=.5)[1]*small*k).astype(np.float32)
    # ---------- 出网格 ----------
    def surf(s, extra=None): return s.P0+(s.H if extra is None else s.H+extra)[..., None]*s.N0
    def build(s, tol=.3, tolin=.55, bstep=.22, maxpts=6000, rim=(.45, (-.12, .48), (-.5, .35)), seed=0, minloop=26., grid=15., joint=None, isles=None):
        """返回 dict(V,N,F,UV,part)：part 0 外面 1 内侧 2 断口。UV：外面/内侧是画布坐标（单位），断口是 (沿边长度, 0..1)。"""
        t, r = s.tpu, np.random.default_rng(seed); P = s.surf().astype(np.float32); sd = cv2.GaussianBlur(s.sd.astype(np.float32), (0, 0), .8); L = []
        sd = sd.copy(); sd[0], sd[-1], sd[:, 0], sd[:, -1] = -1, -1, -1, -1
        for c in find_contours(sd, 0.):
            c = c[:, ::-1]; 
            if np.abs(np.diff(c, axis=0)).sum() < minloop*t or np.hypot(*(c[0]-c[-1])) > 1: continue
            q = approximate_polygon(c, bstep*t)[:-1]
            if len(q) >= 4: L.append(q)
        if not L: raise ValueError(s.name+' 没有轮廓')
        area = [abs(np.sum(q[:, 0]*np.roll(q[:, 1], -1)-np.roll(q[:, 0], -1)*q[:, 1]))/2 for q in L]; main = int(np.argmax(area)); keep = [main]; holes = []; within = lambda q, o: inpoly(q[:1, 0], q[:1, 1], L[o])[0]
        if isles: keep += [i for i, q in enumerate(L) if i != main and area[i] > isles*t*t and not any(within(q, o) for o in range(len(L)) if o != i)]      # 裂成几截的，大块都留着
        for i, q in enumerate(L):
            if i in keep: continue
            if any(within(q, o) for o in keep if o == main or isles): keep.append(i); holes.append(inner_point(q))        # 主轮廓里的洞；外面掉下来的小渣不要
        L = [L[i] for i in keep]; bn = [len(q) for q in L]; nb = sum(bn); off = np.r_[0, np.cumsum(bn)]; seg = np.vstack([np.stack([np.arange(n)+o, (np.arange(n)+1) % n+o], 1) for n, o in zip(bn, off)]); bp = np.vstack(L)
        def solve(PP, tl, g):
            gx, gy = np.meshgrid(np.arange(0, s.w, g*t), np.arange(0, s.h, g*t*.87)); gx = gx+(np.arange(gx.shape[0]) % 2)[:, None]*g*t*.5; c = np.stack([gx.ravel(), gy.ravel()], 1); c = c[(c[:, 0] < s.w-1) & (c[:, 1] < s.h-1)]; c = c[sd[c[:, 1].astype(int), c[:, 0].astype(int)] > g*.42]; pts = np.vstack([bp, c]); q2 = 2; hh, ww = (s.h+1)//q2, (s.w+1)//q2; PQ = PP[::q2, ::q2]
            for it in range(14):
                d = dict(vertices=pts, segments=seg); 
                if holes: d['holes'] = np.array(holes)
                T = tr.triangulate(d, 'pQ'); F = T['triangles'].astype(np.int64)
                if len(T['vertices']) != len(pts): pts = T['vertices']
                V = raster.sample(PP, pts[:, 0], pts[:, 1]); I, ti = raster.uv(pts/q2, F, V, hh, ww, 0.); m = ti >= 0; e = np.zeros((hh, ww), np.float32); e[m] = np.linalg.norm(I[m]-PQ[m], axis=1)
                y, x = np.nonzero(e > tl)
                if not len(y) or len(pts) >= maxpts: break
                k = ti[y, x]; o = np.lexsort((-e[y, x], k)); f = np.r_[True, k[o][1:] != k[o][:-1]]; o = o[f]; cand = np.stack([x[o], y[o]], 1)*q2+.0; ce = e[y[o], x[o]]; o = np.argsort(-ce)[:max(60, int(len(pts)*.7))]; cand = cand[o]
                from scipy.spatial import cKDTree
                md = 1.1*t; g_ = cKDTree(pts).query(cand)[0] > md; cand = cand[g_]; g_ = sd[cand[:, 1].astype(int), cand[:, 0].astype(int)] > .35; cand = cand[g_]
                if not len(cand): break
                acc = []; tree = {}
                for p in cand:       # 新点之间留开距离
                    b = (int(p[0]//md), int(p[1]//md))
                    if any((b[0]+i, b[1]+j) in tree and np.hypot(*(tree[(b[0]+i, b[1]+j)]-p)) < md for i in (-1, 0, 1) for j in (-1, 0, 1)): continue
                    tree[b] = p; acc.append(p)
                pts = np.vstack([pts, acc])
            a = pts[F]; ar = (a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 2, 0]-a[:, 0, 0])*(a[:, 1, 1]-a[:, 0, 1]); F = np.where((ar > 0)[:, None], F[:, ::-1], F); return pts, F      # 画布 v 向下，翻成从外面看逆时针
        Po, Fo = solve(P, tol, grid); No = s.normal(P, .55); Hs = mblur(s.H, s.ok, 2.2*t); Ns = unit(cv2.GaussianBlur(s.N0, (0, 0), 1.5*t)); tk = s.t; Pin = (s.P0+(np.minimum(Hs, s.H+.4*tk)-tk)[..., None]*Ns).astype(np.float32); Pi, Fi = solve(Pin, tolin, grid*1.35)
        Vo = raster.sample(P, Po[:, 0], Po[:, 1]); NNo = unit(raster.sample(No, Po[:, 0], Po[:, 1])); Vi = raster.sample(Pin, Pi[:, 0], Pi[:, 1]); Nin = -s.normal(Pin, .8); NNi = unit(raster.sample(Nin, Pi[:, 0], Pi[:, 1]))
        # 断口：外沿 → 中间 → 内沿，中间一圈往外鼓或往里缩，露出深色的胎
        g = np.stack([cv2.Sobel(sd, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(sd, cv2.CV_32F, 0, 1, ksize=5)], -1); g = cv2.GaussianBlur(g, (0, 0), 1.2*t); gb = unit(raster.sample(g, bp[:, 0], bp[:, 1])); e = 2.; d3 = unit(raster.sample(P, bp[:, 0]-gb[:, 0]*e, bp[:, 1]-gb[:, 1]*e)-raster.sample(P, bp[:, 0]+gb[:, 0]*e, bp[:, 1]+gb[:, 1]*e)); tb = raster.sample(tk, bp[:, 0], bp[:, 1]); nb3 = NNo[:nb]; VR, UR, FR = [], [], []; o0 = 0; nr = 3
        fr = np.ones(nb) if joint is None else np.clip((joint(Vo[:nb])-1.1)/1.6, 0, 1)      # 1 = 露在外面的断边，0 = 和邻片对缝（中间一圈顶到缝当中，不透光）
        bw = np.ones(nb) if 'clean' not in s.tags else 1-raster.sample(s.tags['clean'], bp[:, 0], bp[:, 1]); vn = []
        for n, o in zip(bn, off):
            ix = np.arange(o, o+n); q = bp[ix]/t; ln = np.r_[0, np.cumsum(np.hypot(*(np.roll(q, -1, 0)-q).T))]; ss = ln[:-1]
            def nz(per, lo, hi): m = max(3, int(ln[-1]/per)); a = r.random(m); u = ss/ln[-1]*m; i = u.astype(int); f = u-i; f = f*f*(3-2*f); return lo+(hi-lo)*(a[i % m]*(1-f)+a[(i+1) % m]*f)
            o1 = (.65*nz(9., *rim[1])+.35*nz(2.5, *rim[1]))*tb[ix]*bw[ix]*fr[ix]+.10*(1-bw[ix])*tb[ix]*fr[ix]+(.20-.04*nz(6., 0., 1.))*(1-fr[ix]); o2 = nz(7., *rim[2])*tb[ix]*bw[ix]*(.15+.85*fr[ix]); A = Vo[ix]; C = Vi[ix]+d3[ix]*o2[:, None]; Vi[ix] = C; M = A*(1-rim[0])+C*rim[0]+d3[ix]*(o1-rim[0]*o2)[:, None]
            rows = [A, M, C]; idx = np.arange(n+1) % n; base = o0
            for k, R in enumerate(rows): VR.append(R[idx]); UR.append(np.stack([ln, np.full(n+1, k/2.)], 1))
            a = np.arange(n); 
            for k in range(nr-1): i0 = base+k*(n+1)+a; i1 = i0+1; j0 = i0+n+1; j1 = j0+1; FR.append(np.stack([i0, j0, j1], 1)); FR.append(np.stack([i0, j1, i1], 1))
            o0 += nr*(n+1); vn += [bw[ix][idx]]*nr
        VR, UR, FR = np.vstack(VR), np.vstack(UR), np.vstack(FR); fn = np.cross(VR[FR[:, 1]]-VR[FR[:, 0]], VR[FR[:, 2]]-VR[FR[:, 0]]); mid = (VR[FR].mean(1)); 
        # 断口的朝向：应当背离壳体
        cw = 0.
        for n, o in zip(bn, off): cw += 0
        nvert = np.zeros_like(VR); 
        for k in range(3):
            for q in range(3): nvert[:, q] += np.bincount(FR[:, k], fn[:, q], len(VR))
        ref_ = np.vstack([np.vstack([d3[o:o+n][np.arange(n+1) % n]]*nr) for n, o in zip(bn, off)]); flip = (nvert*ref_).sum() < 0
        if flip: FR = FR[:, ::-1]; nvert = -nvert
        # 首尾两列是同一处，法线合起来
        j = 0
        for n in bn:
            for k in range(nr): a, b = j+k*(n+1), j+k*(n+1)+n; m = nvert[a]+nvert[b]; nvert[a] = nvert[b] = m
            j += nr*(n+1)
        Uo = (Po+.5)/t+s.org; Ui = (Pi+.5)/t+s.org; no, ni = len(Vo), len(Vi); s.bp = bp; s.bn = bn
        return dict(V=np.vstack([Vo, Vi, VR]).astype(np.float32), N=np.vstack([NNo, NNi, unit(nvert)]).astype(np.float32), UV=np.vstack([Uo, Ui, UR]).astype(np.float32), F=np.vstack([Fo, Fi[:, ::-1]+no, FR+no+ni]).astype(np.int32), part=np.r_[np.zeros(len(Fo)), np.ones(len(Fi)), np.full(len(FR), 2)].astype(np.int8), vpart=np.r_[np.zeros(no), np.ones(ni), np.full(len(VR), 2)].astype(np.int8), broken=np.r_[np.zeros(no+ni), np.concatenate(vn)].astype(np.float32), edge=Vo[:nb].astype(np.float32))

def inner_point(q):
    T = tr.triangulate(dict(vertices=q, segments=np.stack([np.arange(len(q)), (np.arange(len(q))+1) % len(q)], 1)), 'pQ'); a = T['vertices'][T['triangles']]; ar = np.abs((a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 2, 0]-a[:, 0, 0])*(a[:, 1, 1]-a[:, 0, 1])); return a[ar.argmax()].mean(0)
def sdist(m, tpu): return ((ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m))/tpu).astype(np.float32)
import numba as nb
@nb.njit(cache=True, fastmath=True, parallel=True)
def _inp(X, Y, P, O):
    n = len(P)
    for k in nb.prange(X.size):
        x = X.flat[k]; y = Y.flat[k]; c = False; j = n-1
        for i in range(n):
            if (P[i, 1] > y) != (P[j, 1] > y) and x < (P[j, 0]-P[i, 0])*(y-P[i, 1])/(P[j, 1]-P[i, 1])+P[i, 0]: c = not c
            j = i
        O.flat[k] = c
def inpoly(X, Y, P): X = np.ascontiguousarray(X, np.float64); O = np.zeros(X.shape, np.bool_); _inp(X, np.ascontiguousarray(Y, np.float64), np.ascontiguousarray(P, np.float64), O); return O
