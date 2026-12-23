"""实心件（手、靴、壳底下的身子、战裤）：隐式曲面堆形 → 出网格 → 布尔。单位同三视图像素。"""
import numpy as np, numba as nb, manifold3d as m3, form
from skimage.measure import marching_cubes
from scipy import ndimage as ndi

@nb.njit(cache=True, fastmath=True, parallel=True)
def _cones(X, Y, Z, C, O):
    nx, ny, nz = len(X), len(Y), len(Z)
    for i in nb.prange(nx):
        for j in range(ny):
            for l in range(nz):
                f = 1e3; x, y, z = X[i], Y[j], Z[l]
                for c in range(C.shape[0]):
                    ax, ay, az, ra, bx, by, bz, rb, k, sx, sy, sz = C[c]
                    dx, dy, dz = (bx-ax)*sx, (by-ay)*sy, (bz-az)*sz; px, py, pz = (x-ax)*sx, (y-ay)*sy, (z-az)*sz; L = dx*dx+dy*dy+dz*dz+1e-9; t = min(max((px*dx+py*dy+pz*dz)/L, 0.), 1.); t2 = t*t*(3-2*t)
                    d = np.sqrt((px-t*dx)**2+(py-t*dy)**2+(pz-t*dz)**2)-(ra+(rb-ra)*(.5*t+.5*t2)); h = max(k-abs(f-d), 0.)/k; f = min(f, d)-h*h*h*k/6.
                O[i, j, l] = f
class Blob:
    """圆锥段光滑相连。seg(a, ra, b, rb, k 融合宽度, s 各轴缩放：<1 = 那个方向更胖)。"""
    def __init__(s): s.C = []
    def seg(s, a, ra, b, rb, k=3., sc=(1, 1, 1)): s.C.append([*a, ra, *b, rb, k, *sc]); return s
    def ball(s, c, r, k=3., sc=(1, 1, 1)): return s.seg(c, r, (c[0], c[1], c[2]+.01), r, k, sc)
    def chain(s, P, R, k=3.):
        for i in range(len(P)-1): s.seg(P[i], R[i], P[i+1], R[i+1], k)
        return s
    def field(s, h, pad=6., box=None):
        C = np.array(s.C, float); lo = np.minimum((C[:, :3]-C[:, 3:4]/C[:, 9:12]).min(0), (C[:, 4:7]-C[:, 7:8]/C[:, 9:12]).min(0))-pad; hi = np.maximum((C[:, :3]+C[:, 3:4]/C[:, 9:12]).max(0), (C[:, 4:7]+C[:, 7:8]/C[:, 9:12]).max(0))+pad; lo, hi = (lo, hi) if box is None else np.array(box, float); ax = [np.arange(lo[i], hi[i]+h, h) for i in range(3)]; O = np.empty([len(a) for a in ax], np.float32); _cones(*ax, C, O); return O, lo, h
def iso(fld, level=0.): O, lo, h = fld; V, F, _, _ = marching_cubes(np.pad(O, 1, constant_values=50.), level); return (V-1)*h+lo, F[:, ::-1].astype(np.int64) if vol(V, F) < 0 else F.astype(np.int64)
def vol(V, F): a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; return np.einsum('ij,ij->i', a, np.cross(b, c)).sum()/6
def man(V, F):
    if vol(V, F) < 0: F = F[:, ::-1]
    M = m3.Manifold(m3.Mesh(vert_properties=np.asarray(V, np.float32), tri_verts=np.asarray(F, np.uint32)))
    if M.status() != m3.Error.NoError: raise ValueError('不是闭合网格 '+str(M.status()))
    return M
def mesh(M): m = M.to_mesh(); return np.asarray(m.vert_properties)[:, :3].astype(np.float64), np.asarray(m.tri_verts).astype(np.int64)
def tube_solid(G):
    """一圈一圈的截面（ni 圈 × nj 点，首尾不重复）→ 两头封口的闭合网格。"""
    ni, nj = G.shape[:2]; a = np.arange(ni*nj).reshape(ni, nj); b = np.roll(a, -1, 1); q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], -1).reshape(-1, 4); F = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; V = [G.reshape(-1, 3), G[0].mean(0)[None], G[-1].mean(0)[None]]; n = ni*nj; F += [np.stack([np.full(nj, n), a[0], b[0]], 1), np.stack([np.full(nj, n+1), b[-1], a[-1]], 1)]; return np.vstack(V), np.vstack(F)
def normals(V, F):
    n = np.cross(V[F[:, 1]]-V[F[:, 0]], V[F[:, 2]]-V[F[:, 0]]); N = np.zeros_like(V)
    for k in range(3):
        for q in range(3): N[:, q] += np.bincount(F[:, k], n[:, q], len(V))
    return N/np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
def smooth(V, F, it=5, lam=.5, w=None):
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = len(V); deg = np.bincount(E.ravel(), minlength=n).clip(1); V = V.copy()
    for i in range(it):
        for s in (lam, -lam*1.04):        # Taubin：抹匀但不缩
            S = np.stack([np.bincount(E[:, 0], V[E[:, 1], k], n)+np.bincount(E[:, 1], V[E[:, 0], k], n) for k in range(3)], 1)/deg[:, None]; V += (S-V)*s*(1. if w is None else w[:, None])
    return V
# ---------- 手 ----------
def P(X, Y, y): return np.array([X, Y, 738.-y], float)
FING = [((163, -36.5, 377), (15, 11, 9), (2, 20, 38), (4.7, 4.5, 4.1, 3.3)), ((166, -26, 377.5), (17, 12, 9.5), (3, 20, 36), (4.9, 4.7, 4.3, 3.5)), ((166, -15, 377), (16, 11.5, 9), (5, 26, 44), (4.6, 4.4, 4., 3.2)), ((163, -5, 375.5), (12.5, 9, 7.5), (8, 32, 52), (4., 3.8, 3.4, 2.8))]
THUMB = [(145, -20.5, 350), (142.4, -29.5, 361.5), (140.6, -33.5, 374.5), (141.2, -34.5, 386.5)]
def hand(grow=0.):
    """他的左手；右手镜过去。返回隐式体和每根手指的关节点（绑骨、画缠痕都用）。"""
    B = Blob(); J = []
    for (b, ls, an, rr), w in zip(FING, ((154, -22, 348), (155, -17, 347), (154, -12, 347), (152, -5, 348))):
        p = [P(*b)]
        for l, a in zip(ls, an): a = np.radians(a); p.append(p[-1]+np.array([-np.sin(a)*l, 0, -np.cos(a)*l]))
        J.append(np.array(p)); B.seg(P(*w), 7.4+grow, p[0]+[-.8, 0, 1.], 6.1+grow, 5.)
        for i in range(3): B.seg(p[i], rr[i]+grow, p[i+1], rr[i+1]+grow, 1.6)
    T = np.array([P(*q) for q in THUMB]); J.append(T); B.chain(T, [8.2+grow, 6.9+grow, 5.5+grow, 4.4+grow], 2.6); B.seg(P(152, -16, 354), 7+grow, P(158, -20, 371), 6.5+grow, 6.); B.seg(P(151, -5, 354), 6.6+grow, P(157, -7, 369), 6.2+grow, 5.); B.seg(P(150.5, -8.2, 334), 11.4+grow, P(151., -8.8, 341.5), 12.3+grow, 5., (1., .86, 1.)); B.seg(P(151., -8.8, 341.5), 12.3+grow, P(151.6, -11.4, 350), 12.4+grow, 5., (1., .88, 1.)); return B, J
def mirror_hand(V): V = np.array(V, float); V[..., 0] = -V[..., 0]+6.5; return V
# ---------- 靴 ----------
FOOT = [(0, 17, 17), (5, 18.5, 18), (11.5, 21, 20), (20, 23.3, 23), (28, 24, 28), (36, 23.3, 34), (43, 22.2, 39), (50, 21, 43.5), (60, 19.6, 47), (75, 19, 49), (88, 19.2, 46), (98, 19.2, 40), (108, 19., 35)]      # 离脚尖多远 半宽 高
FLEN = 107.5
def foot_wh(f):
    """脚的半宽和高：两头按椭圆收。"""
    f = np.clip(f, 0, FLEN); q = form.key(FOOT, np.linspace(0, FLEN, 600)); x = np.linspace(0, FLEN, 600); w, H = np.interp(f, x, q[:, 0]), np.interp(f, x, q[:, 1]); a = np.sqrt(np.clip(1-np.clip((13-f)/13, 0, 1)**2, 0, 1)); b = np.sqrt(np.clip(1-np.clip((f-(FLEN-15))/15, 0, 1)**2.2, 0, 1)); return w*a*b, 9+(H-9)*a**.9
def sole_top(f): return np.interp(f, [-2, 0, 55, 68, 80, 108], [8.2, 8., 8., 9.5, 12., 13.])
def foot_frame(right): H, T = (np.array([-69., 41.]), np.array([-95.5, -63.])) if right else (np.array([68., 41.]), np.array([91.5, -63.])); d = (H-T)/np.linalg.norm(H-T); return T, d
def foot_local(P, right):
    """世界坐标 → (离脚尖多远 f, 横向 s（正 = 往外侧）, 高 z)。"""
    T, d = foot_frame(right); x, y = P[..., 0]-T[0], P[..., 1]-T[1]; s = -x*d[1]+y*d[0]; return x*d[0]+y*d[1], (s if right else -s), P[..., 2]
def foot_world(f, s, z, right): T, d = foot_frame(right); s = s if right else -s; return np.stack([T[0]+f*d[0]-s*d[1], T[1]+f*d[1]+s*d[0], z+0*f], -1)
def boot_upper(right, grow=0., h=.7, top=58., ank=None, floor=0.):
    """靴面（不带底）：楦形截面上圆下直，到脚踝并进靴筒。floor：底面往下放多少（内腔放低一点，掏出来底下就是敞开的）。"""
    T, d = foot_frame(right); K = form.CALF_R if right else form.CALF_L; lo = np.array([min(T[0], -100. if right else 40)-40, -78, -4.]); hi = np.array([max(T[0], 100. if not right else -40)+40, 62, top+3]); X, Y, Z = [np.arange(lo[i], hi[i], h) for i in range(3)]; x, y, z = np.meshgrid(X, Y, Z, indexing='ij'); f, s, _ = foot_local(np.stack([x, y, z], -1), right); fg = np.clip(f, 0, 107.5)
    w, H = foot_wh(fg); w = np.maximum(w+grow, .3); H = H+grow
    r = np.sqrt((np.abs(s)/w)**2.5+(np.clip(z-6, 0, None)/np.maximum(H-6, 1))**2.4); A = (r-1)*np.minimum(np.maximum(w, 1), 20)*.8; A = np.maximum(A, np.maximum(-f-grow, f-FLEN-grow))
    c = form.key(K, np.linspace(676, 696, 60)); yy = 738-np.clip(z, 42, 62); X0, hx, Y0, hy = [np.interp(yy, np.linspace(676, 696, 60), c[:, i]) for i in range(4)]; hx, hy = (hx, hy) if ank is None else (ank[0]+1.6-grow+0*hx, ank[1]+1.6-grow+0*hy); t = np.clip((46-z)/40, 0, 1); hyk = hy+6*t**1.5; Y0k = Y0+7*t**1.2; ts = t*t*(3-2*t); hxk = hx-1.6-(hx-15)*ts; S = (np.sqrt(((x-X0)/(hxk+grow))**2+((y-Y0k)/(hyk-1.6+grow))**2)-1)*20; S = np.maximum(S, 14-z); k = 13.; u = np.clip(k-np.abs(A-S), 0, None)/k; U = np.minimum(A, S)-u**3*k/6
    return (np.maximum(U, np.maximum(z-top, sole_top(f)-1.6-floor-z)).astype(np.float32), lo, h)
def prism(G):
    """一串截面多边形（ni 层 × nj 点，点一一对应）→ 闭合网格；两头按多边形剖分，凹的也行。"""
    import triangle as tr
    ni, nj = G.shape[:2]; a = np.arange(ni*nj).reshape(ni, nj); b = np.roll(a, -1, 1); q = np.stack([a[:-1], a[1:], b[1:], b[:-1]], -1).reshape(-1, 4); F = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    for i in (0, ni-1):
        P = G[i]; c = P-P.mean(0); _, _, vt = np.linalg.svd(c, full_matrices=False); t = tr.triangulate(dict(vertices=c@vt[:2].T, segments=np.stack([np.arange(nj), (np.arange(nj)+1) % nj], 1)), 'pQ')['triangles'].astype(np.int64); fw = any((((t[:, (k+1) % 3]-t[:, k]) % nj) == 1).any() for k in range(3)); t = t if fw == (i == 0) else t[:, ::-1]; F.append(t+i*nj)      # 封口的绕向要和侧面接得上
    return G.reshape(-1, 3), np.vstack(F)
def sole_mesh(right, seed=0):
    """靴底：前掌一整片、足弓抬起、后跟一块；边是磕过的。"""
    import triangle as tr, noise
    F_ = np.linspace(-.7, FLEN+.8, 500); x = (F_+.7)/(FLEN+1.5)*FLEN; w = foot_wh(x)[0]; w = w+.7*np.clip(w/6, 0, 1); w *= 1-.10*np.exp(-((F_-68)/13)**2); O = np.vstack([np.stack([F_, w], 1), np.stack([F_, -w], 1)[::-1][1:-1]]); O = form.spline(O[::3], 104, closed=True)
    n = np.roll(O, -1, 0)-np.roll(O, 1, 0); n = np.stack([n[:, 1], -n[:, 0]], 1)/np.hypot(*n.T)[:, None]; n *= np.sign((n*(O-[54, 0])).sum()); bot = lambda f: np.interp(f, [-2, 0, 5, 11, 18, 26, 50, 60, 70, 80, 120], [4.6, 3.7, 2., .85, .2, 0, 0, 1.5, 6.2, 9., 9.5]); top = sole_top
    def ring(ins, z): return foot_world(O[:, 0]-n[:, 0]*ins, O[:, 1]-n[:, 1]*ins, z, right)
    j = lambda k: noise.fbm(O[:, 0].astype(np.float32), (O[:, 1]+k*31).astype(np.float32), 7., seed+k, 3, .6)
    f = O[:, 0]; H = top(f)-bot(f); R = [ring(8., bot(f)), ring(4.4, bot(f)+.05*H), ring(2.3+.3*j(1), bot(f)+.17*H), ring(.95+.35*j(2), bot(f)+.36*H), ring(.25+.35*j(3), bot(f)+.56*H), ring(.1+.35*j(4), bot(f)+.74*H), ring(.75+.4*j(5), top(f)-.9+.4*j(6)), ring(2.2, top(f)-.1+.25*j(6)), ring(6., top(f)+.2)]; A = np.stack(R)
    k = (F_ > 83.5)*1.; h0, h1 = 84., 108.6; P = O[(O[:, 0] > h0)]; P = P[np.argsort(np.arctan2(P[:, 1], P[:, 0]-h0+1))]; P = np.vstack([P, [[h0, y] for y in np.linspace(P[-1, 1], P[0, 1], 14)[1:-1]]]); cc = P.mean(0); 
    def r2(sc, z, s_, am=.016): jj = noise.fbm(P[:, 0].astype(np.float32), (P[:, 1]+s_*17).astype(np.float32), 5., seed+20+s_, 3, .6); o = cc+(P-cc)*(sc+am*jj)[:, None]; return foot_world(o[:, 0], o[:, 1], z+0*o[:, 0], right)
    nick = 1.5*np.clip(noise.fbm(P[:, 0].astype(np.float32), P[:, 1].astype(np.float32), 3.6, seed+40, 3, .6)-.15, 0, 1); B = np.stack([r2(.80, 0., 0), r2(.90, .35+.5*nick, 1), r2(.955, 1.5+nick, 2, .02), r2(.988, 3.1+nick, 3, .02), r2(1.0, 4.9, 4), r2(.972, 5.7, 5), r2(1.0, 6.5, 6), r2(.985, 10.5, 7)]); return man(*prism(A))+man(*prism(B))
