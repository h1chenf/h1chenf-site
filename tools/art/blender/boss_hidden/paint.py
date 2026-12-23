"""上色：每块壳摊平的画布上，一层层画裂纹、细纹、崩口、污渍、缠带、断口；同时算出法线、粗糙和裂纹遮罩。
  python paint.py [名字…]      结果存到 tex/<名字>.pkl，给 atlas.py 拼贴图用"""
import os, sys
if __name__ == '__main__' and len(sys.argv) != 2: os.environ['NUMBA_NUM_THREADS'] = '1'
import numpy as np, cv2, time, pickle
from scipy import ndimage as ndi
import raster, noise, ref, scene, stitch
from noise import cells3, fbm3, fbm
from shell import unit
TEX = os.environ.get('HB_TEX', '/home/user/work/hb/tex/'); os.makedirs(TEX, exist_ok=True)
lin = lambda *c: (np.array(c, np.float32)/255.)**2.2
IVORY = lin(206, 203, 198); CLAY = np.array([.30, .283, .262], np.float32); INK = np.array([.016, .0155, .016], np.float32); ROCK = np.array([.062, .059, .057], np.float32)
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def mix(a, b, t): return a+(b-a)*(t[..., None] if np.ndim(a) > np.ndim(t) or np.ndim(b) > np.ndim(t) else t)

# ---------- 工作画布 ----------
def patch_planes(d):
    """壳片：外面、内侧各一张画布，断口一条长带。返回 [(画布, 网格)]。"""
    M, t, org = d['mesh'], d['tpu'], d['org']; sd = d['sd']; y, x = np.nonzero(sd > -1.6); y0, y1, x0, x1 = max(y.min()-2, 0), y.max()+3, max(x.min()-2, 0), x.max()+3; c = (slice(y0, y1), slice(x0, x1)); P0 = d['P0'][c]; N0 = d['N0'][c].astype(np.float32); H = d['H'][c]; vp, F, part = M['vpart'], M['F'], M['part']; out = []
    def sub(k, tp, o): i = np.nonzero(vp == k)[0]; r = np.full(len(vp), -1); r[i] = np.arange(len(i)); uv = (M['UV'][i]-o)*tp-.5; return dict(V=M['V'][i], N=M['N'][i], F=r[F[part == k]], uv=uv.astype(np.float32))
    o0 = org+np.array([x0, y0])/t; tags = {k: v[c] for k, v in d['tags'].items()}
    A = dict(kind='out', tpu=t, P=P0, N0=N0, H=H, D=d['D'][c], sd=sd[c], ok=sd[c] > -1.6, tags=tags, org=o0); out.append((A, sub(0, t, o0)))
    q = 2; tk = d['t'][c].astype(np.float32); Hs = cv2.GaussianBlur(H, (0, 0), 2.2*t); Pin = P0+(np.minimum(Hs, H+.4*tk)-tk)[..., None]*N0; h2, w2 = (P0.shape[0]+q-1)//q, (P0.shape[1]+q-1)//q; rs = lambda I: cv2.resize(I[:h2*q, :w2*q], (w2, h2), interpolation=cv2.INTER_AREA)
    B = dict(kind='in', tpu=t/q, P=rs(Pin), N0=-rs(N0), sd=rs(sd[c]), ok=rs(sd[c]) > -1.6, org=o0); out.append((B, sub(1, t/q, o0)))
    m = sub(2, 1., np.zeros(2)); U = (m['uv']+.5); K = 26; tp = 6.
    # 几圈边首尾相接排成一条
    lab = loops(m['F'], len(m['V'])); off = 0.; L = np.zeros(len(U))
    for l in range(lab.max()+1): i = lab == l; L[i] = U[i, 0]+off; off += U[i, 0].max()+2.
    m['uv'] = np.stack([L*tp+3, U[:, 1]*(K-7)+3], 1).astype(np.float32); out.append((plane_from(m, K, int(off*tp)+6, 'rim', tp), m)); return out
def loops(F, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([F[:, :2], F[:, 1:]]); return connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]
def plane_from(m, h, w, kind, tpu, dense=None):
    """由带 UV 的网格反推画布上每个像素的位置和朝向。"""
    I, t = raster.uv(m['uv'], m['F'], np.hstack([m['V'], m['N']]), h, w, .02); hit = t >= 0; d, (iy, ix) = ndi.distance_transform_edt(~hit, return_indices=True); ok = d < 5; I = I[iy, ix]; P = I[..., :3]; N = unit(I[..., 3:]).astype(np.float32)
    if dense is not None:
        from scipy.spatial import cKDTree
        V, Nd = dense; q = P[hit]; dd, i = cKDTree(V).query(q, k=4); wt = 1/(dd+.08)**2; n = unit((Nd[i]*wt[..., None]).sum(1)); g = (n*N[hit]).sum(1) > .2; nn = N[hit]; nn[g] = n[g]; N2 = np.zeros_like(N); N2[hit] = nn; N = N2[iy, ix]
    return dict(kind=kind, tpu=tpu, P=P, N0=N, sd=None, ok=ok, hit=hit)
def solid_planes(d, tpu=(6., 3., 5.)):
    import xatlas
    M = d['mesh']; out = []
    for k, kind in enumerate(('out', 'in', 'rim')):
        f = M['F'][M['part'] == k]
        if not len(f): continue
        i, r = np.unique(f, return_inverse=True); f = r.reshape(-1, 3); V, N = M['V'][i], M['N'][i]; at = xatlas.Atlas(); at.add_mesh(V, f.astype(np.uint32), N); co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 4.; co.normal_deviation_weight = 1.2 if k < 2 else .5; po = xatlas.PackOptions(); po.padding = 6; po.texels_per_unit = tpu[k]; po.bilinear = True; po.resolution = 0; at.generate(co, po); vm, F, uv = at[0]; w, h = at.width, at.height; m = dict(V=V[vm], N=N[vm], F=F.astype(np.int64), uv=(uv*[w, h]-.5).astype(np.float32)); out.append((plane_from(m, h, w, kind, tpu[k], d['dense'] if k == 0 else None), m))
    return out
# ---------- 三视图上的裂纹 ----------
def imgcracks(P, N, name, group, seed):
    """看得见的那几面，把图上的裂纹、崩口搬过来。返回 裂纹强度、到裂边距离、强弱、覆盖率。"""
    Z, names = scene.depth(); C = scene.crackfield(); n = len(P); I = np.zeros(n, np.float32); D = np.full(n, 60., np.float32); S = np.zeros(n, np.float32); cov = np.zeros(n, np.float32); jx, jy = (.26*fbm3(P, 1.7, seed+k, 2, .6)+.30*fbm3(P, 7., seed+k+2, 2, .5) for k in (11, 12))
    views = ['front', 'side', 'back']+(['right'] if ('臂' not in group or '手' in name) else [])
    if group.endswith('臂') and '右' in group: views = [v for v in views if v != 'side']
    G = []; best = np.zeros(n, np.float32); wob = .07*fbm3(P, 13., 5, 2)
    for v in views:
        src = 'side' if v == 'right' else v; x0, y0, x1, y1 = scene.BOX[v]; x, y, dp = ref.project(P, v); f = N@ref.viewdir(v).astype(np.float32)
        if f.max() <= .22: continue
        z = Z[v][0]; rad = 13 if v in ('side', 'right') else 5; zmin = cv2.erode(np.where(np.isfinite(z), z, 1e4).astype(np.float32), np.ones((rad, rad), np.uint8)); zz = raster.sample(zmin, (x-x0)*scene.K-.5, (y-y0)*scene.K-.5); slope = np.sqrt(np.clip(1/np.maximum(f, .25)**2-1, 0, 9)); vis = ss(f, .22, .42)*ss(zz-dp, -(1.6+slope*rad/scene.K*.75)-1.2, -(1.6+slope*rad/scene.K*.75))
        if vis.max() <= 0: continue
        e = (f+(wob if v in ('front', 'back') else -wob))*vis; best = np.maximum(best, e); G.append((src, x0, y0, x, y, vis, e))
    for src, x0, y0, x, y, vis, e in G:      # 每一处只用看得最正的那张图，免得两张图的裂纹叠在一起
        a = vis*ss(e-best, -.12, -.01)
        if a.max() <= 0: continue
        d, w, k, r = C[src]; q = scene.SF; X, Y = (x+jx-x0+.5)*q-.5, (y+jy-y0+.5)*q-.5; s = raster.sample(np.stack([d, w, k, r], -1), X, Y); g3 = s[:, 3]; w0 = s[:, 1]; br = fbm3(P, 2.6, seed+17, 3); st = ss(w0, .12, .75); wd = np.clip(.62*w0+.20*g3, .10, 1.6)*(1+.40*br)+.30*g3*np.clip(br-.10, 0, 1)**1.5; c = ss(s[:, 0], wd/2+.09, wd/2-.09)*np.clip(.36+w0*1.7, 0, 1); g = c*a > I; I = np.where(g, c*a, I); dd = np.maximum(s[:, 0]-wd/2, 0); g = (dd < D) & (a > .3); D = np.where(g, dd, D); S = np.where(g, np.maximum(st, g3)*a, S); cov = np.maximum(cov, a)
    return I, D, S, cov
# ---------- 料子 ----------
def ceramic(P, N, sd, name, group, seed, opt):
    """素白瓷：返回 底色、粗糙、裂纹遮罩、起伏（单位）。"""
    n = len(P); I3, D3, S3, cov = imgcracks(P, N, name, group, seed) if opt.get('img', True) else (np.zeros(n, np.float32), np.full(n, 60., np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)); ds = opt.get('dens', 1.)
    P2 = P+.19*np.stack([fbm3(P, 1.7, seed+60+k, 2, .5) for k in range(3)], 1); d2, c2, e2 = cells3(P2, 17.*opt.get('big', 1.), seed, warp=2.6, wsize=11.); amt = ds*mix(np.full(n, .74, np.float32), np.full(n, .20, np.float32), cov); r2 = (e2*7.31) % 1; k2 = ss(e2, amt+.02, amt-.02); w2 = (.08+.42*r2**3)*(1+.7*fbm3(P, 4., seed+21, 3)); I2 = ss(d2, w2/2+.10, w2/2-.10)*k2*(.45+.55*r2)*(.55+.45*ss(fbm3(P, 8., seed+35, 2), -.8, .3)); near2 = np.exp(-d2/1.7)*k2
    d1, c1, e1 = cells3(P, 3.7, seed+1, warp=.42, wsize=2.8); ar = ss(fbm3(P, 34., seed+22, 3), -.75, .55); I1 = ss(d1, .145, .03)*(.10+.90*ss(e1, .25, .85))*(.35+.65*ar); d15, _, e15 = cells3(P2, 8.2, seed+2, warp=1.0, wsize=6.); k15 = ss(e15, .50, .46)*(.35+.65*ar); I15 = ss(d15, .17, .04)*k15*(.35+.65*((e15*5.7) % 1))
    cc, cr, _ = cells3(P, 2.3, seed+3, warp=.5, wsize=2.); chip = ss(.95*cr**2.5*ss(S3, .45, .95)*ss(fbm3(P, 5., seed+36, 2), -.35, .5)*ss(cov, .5, .95)-D3, 0, .16)
    tone = 1+.045*fbm3(P, 46., seed+23, 3)+.030*fbm3(P, 10., seed+24, 3)+.055*(c2-.5)+.050*(c1-.5); wm = .5+.5*fbm3(P, 60., seed+25, 2); alb = IVORY*tone[:, None]*mix(np.array([.992, 1., 1.010], np.float32)[None], np.array([1.006, 1., .986], np.float32)[None], np.clip(wm, 0, 1))
    z = P[:, 2]; dirt = .30*ss(.5+.5*fbm3(P, 24., seed+26, 4, .6), .52, 1.05)+.42*np.exp(-D3/2.6)*S3*ss(fbm3(P, 5., seed+34, 3), -.9, .5)+.22*near2+.30*ss(z, 90, 6)*ss(fbm3(P, 15., seed+27, 3), -.9, .9)+.10*ss(fbm3(P, 3.2, seed+28, 3), .1, .9); dirt = np.clip(dirt*opt.get('dirt', 1.), 0, .8); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.50, .46, .41]], np.float32), dirt)
    h = .11*fbm3(P, 9., seed+30, 3)+.030*fbm3(P, 2.4, seed+31, 3)+.05*(c2-.5)*k2+.010*(c1-.5)
    alb = mix(alb, alb*np.array([.44, .395, .345], np.float32), .50*I1); alb = mix(alb, np.array([.115, .100, .085], np.float32), .55*I15); alb = mix(alb, alb*np.array([.42, .375, .33], np.float32)*(.65+.75*c1)[:, None], .9*chip); alb = mix(alb, np.array([.040, .034, .030], np.float32), .94*I2); alb = mix(alb, mix(np.array([[.075, .058, .045]], np.float32), INK[None], ss(S3, .25, .7)), np.clip(I3*1.05, 0, 1)); h = h-.012*I1-.030*I15-.11*chip-.15*I2-.24*I3
    rough = .56+.05*fbm3(P, 12., seed+32, 2)+.22*dirt+.28*np.maximum(chip, np.maximum(I2, I3))+.06*I1; crack = np.maximum.reduce([I3, .85*I2, .45*I15, .22*I1])
    if sd is not None:      # 片的边沿：釉崩掉一小圈，露出胎
        er = (.02+1.7*cr**3*ss(fbm3(P, 9., seed+33, 2), -.3, .7)); ed = ss(er-sd, -.05, .22); alb = mix(alb, CLAY*(.62+.55*cr)[:, None], .88*ed); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.62, .59, .55]], np.float32), np.exp(-np.maximum(sd, 0)/1.3)*.42); h = h-.30*ed; rough = rough+.25*ed*(1-rough)
    return alb, np.clip(rough, .3, 1), crack, h
def wrapped(P, I, E, cav, u, v, seed, base=.86):
    """缠壳：布带皱成的细棱。I 棱号（条*8+第几道），E 棱内位置，cav 沟里多深(0..1)。"""
    I = np.maximum(I, 0); K = I//8; h1 = lambda J, k: ((J*(.6180339+k*.137)+k*.31) % 1).astype(np.float32); r = lambda k: h1(I, k); q = lambda k: h1(K, k); fib = fbm((u*.16+I*3.1).astype(np.float32), (v*2.4+I*1.7).astype(np.float32), 1., seed, 3, .6)
    t = base*(.84+.18*q(0)+.12*r(0))*(1+.08*fib)*(1+.05*fbm3(P, 16., seed+3, 2)); alb = IVORY*t[:, None]*mix(np.array([[1., 1., 1.]], np.float32), np.array([[1.015, .99, .95]], np.float32), q(1)); d1, c1, e1 = cells3(P, 3.1, seed+1, warp=.3, wsize=2.4); I1 = ss(d1, .15, .03)*ss(e1, .30, .8)*(.3+.7*q(2))
    # 横着断开的茬：每条隔一段裂一道，从一边裂进去，不一定裂穿
    per = 8+10*q(4); g = u/per+7*q(3)+.10*fbm((E*.9).astype(np.float32), (I*3.3).astype(np.float32), .5, seed+8, 3); j = np.round(g); hh = (j*.7548776662+K*.5698402910+.1) % 1; f = lambda k: ((hh*k) % 1).astype(np.float32); w2 = .05+.22*f(53.3)**2; I2 = (ss(np.abs(g-j)*per, w2+.10, w2-.06)*(hh < .20)*(((I*.7071+j*.33) % 1) < .75)).astype(np.float32)
    ln = fbm((u*.11+I*5.3).astype(np.float32), (I*2.9).astype(np.float32), 1., seed+9, 2); fold = ss(np.abs(E)+.22*ln*(.4+r(5)), .62, 1.0)*(.34+.66*r(6)**1.2); dirt = np.clip(.16+.42*np.abs(E)**3+.35*ss(fbm3(P, 14., seed+5, 3), -.2, 1.)+.25*ss(P[:, 2], 90, 10), 0, .9); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.53, .495, .455]], np.float32), dirt)
    alb = mix(alb, alb*.45, .6*I1); alb = mix(alb, INK*1.8, .85*fold); alb = mix(alb, INK*1.6, .85*I2); gap = np.clip(cav, 0, 1); alb = mix(alb, INK*1.5, gap*.93); h = .05*fib-.05*I1-.22*I2-.12*fold; return alb, np.clip(.70+.15*gap+.1*dirt, 0, 1), np.maximum(gap*.8, .7*I2), h
def rock(P, k, seed, rim=True):
    """断口：炭灰的胎，一面一面的碎茬；k=0 靠外面的釉边，1 靠内侧。"""
    d, c, e = cells3(P, 3.1, seed+7, warp=.7, wsize=2.4); d0, c0, _ = cells3(P, 1.25, seed+8, warp=.3, wsize=1.5); g = .5+.5*fbm3(P, 7., seed+9, 3); alb = ROCK*(.45+1.0*c+.45*c0+.35*g)[:, None]; crumb = ss(c0, .90, .97)*ss(c, .45, .8); alb = mix(alb, CLAY*.40, .55*crumb); alb = alb*(1-.55*ss(d, .30, .05))[:, None]; h = .55*(c-.5)+.22*(c0-.5)-.30*ss(d, .35, .05)
    if k is not None: gl = ss(k, .11+.07*fbm3(P, 2.2, seed+10, 2), .05); alb = mix(alb, IVORY*.72, .9*gl); alb = mix(alb, CLAY*.55, .55*ss(k, .10, .16)*ss(k, .42, .16)*(.4+.6*c0))
    r1, r2, r3 = (c*7.7) % 1-.5, (c*13.1) % 1-.5, (c*29.3) % 1-.5; return alb, np.full(len(P), .88, np.float32), .5*ss(d, .30, .05), h, np.stack([r1, r2, r3], 1).astype(np.float32)
# ---------- 一张画布 ----------
def finish(A, m, h, tilt=None):
    """起伏 → 法线（世界方向）。"""
    ok = A['ok']; t = A['tpu']; H = np.zeros(ok.shape, np.float32); H[ok] = h
    if A['kind'] == 'out' and 'H' in A:
        P = A['P']+(A['H']+A['D']+H)[..., None]*A['N0']; du = np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 1, 0, ksize=3) for k in range(3)], -1); dv = np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 0, 1, ksize=3) for k in range(3)], -1); return unit(np.cross(dv, du)).astype(np.float32)
    if not ok.all(): _, (iy, ix) = ndi.distance_transform_edt(~ok, return_indices=True); H = H[iy, ix]
    gx, gy = cv2.Sobel(H, cv2.CV_32F, 1, 0, ksize=3)/8*t, cv2.Sobel(H, cv2.CV_32F, 0, 1, ksize=3)/8*t; P = A['P']; Tu = unit(np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 1, 0, ksize=3) for k in range(3)], -1)); Tv = unit(np.stack([cv2.Sobel(P[..., k], cv2.CV_32F, 0, 1, ksize=3) for k in range(3)], -1)); lim = lambda g: 1.6*np.tanh(g/1.6); N = A['N0']-lim(gx)[..., None]*Tu-lim(gy)[..., None]*Tv
    if tilt is not None: T = np.zeros_like(P); T[ok] = tilt; N = N+T
    return unit(N).astype(np.float32)
def fingers(P, J):
    """离哪根手指最近、沿手指走了多远（从指根算，手背是负的）。"""
    best = np.full(len(P), 1e9, np.float32); fi = np.zeros(len(P), np.int32); ln = np.zeros(len(P), np.float32)
    for k, j in enumerate(J):
        s0 = 0.
        for a, b in zip(j[:-1], j[1:]):
            L = np.linalg.norm(b-a); t = ((P-a)@(b-a)/L**2); tc = np.clip(t, 0, 1); d = np.linalg.norm(P-a-tc[:, None]*(b-a), axis=1); g = d < best; best = np.where(g, d, best); fi = np.where(g, k, fi); ln = np.where(g, s0+(t if s0 == 0 else np.maximum(t, 0))*L, ln); s0 += L
    return fi, ln
def shade(A, d, outer=None):
    """给一张画布上色。返回 底色、粗糙、裂纹、法线。"""
    name, group = d['name'], d['group']; seed = sum(map(ord, name)) % 900+3; ok = A['ok']; P = (A['P']+(A['H'][..., None]*A['N0'] if 'H' in A else 0))[ok].astype(np.float32); N = A['N0'][ok]; sd = None if A['sd'] is None else A['sd'][ok]; kd = d['kind']; sub = d.get('sub', ''); tilt = None
    if A['kind'] == 'rim':
        yy = np.repeat(np.arange(ok.shape[0])[:, None], ok.shape[1], 1)[ok]; k = np.clip((yy-3)/(ok.shape[0]-7), 0, 1).astype(np.float32) if kd != 'solid' else None; alb, rg, ck, h, tl = rock(P, k, seed); tilt = tl*.75
    elif A['kind'] == 'in':
        alb, rg, ck, h = ceramic(P, N, None, name, group, seed+50, dict(img=False, dens=.0, dirt=1.25)); g = .5+.5*fbm3(P, 13., seed+60, 3); lum = alb.mean(1, keepdims=True); alb = (alb*.45+lum*np.array([1.01, 1., .985], np.float32)*.55)*(.44+.14*g)[:, None]; h = h+.22*fbm3(P, 14., seed+61, 2)
        if outer is not None:      # 外面裂穿的地方里头也有缝
            c = cv2.resize(outer, (ok.shape[1], ok.shape[0]), interpolation=cv2.INTER_AREA)[ok].astype(np.float32); alb = mix(alb, INK, .85*ss(c, .35, .8)); ck = np.maximum(.3*ck, c*.8); h = h-.3*c
        if sd is not None: alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.45, .43, .41]], np.float32), np.exp(-np.maximum(sd, 0)/2.2))
        if '兜帽' in name and '后垂' not in name: deep = ss(sd, 1.5, 11.); alb = alb*(1-.93*deep)[:, None]
        if name in ('面罩', '围领') or kd == 'wrap' or kd == 'solid': alb = alb*.55
        rg = np.clip(rg+.2, 0, 1)
    elif kd == 'wrap':
        T = d_tags(A); H = A['H']+A['D']; top = cv2.GaussianBlur(ndi.maximum_filter(H, size=int(2.6*A['tpu'])), (0, 0), .9*A['tpu']); cav = ss((top-H)[ok], .45, 1.25); yy, xx = np.nonzero(ok); alb, rg, ck, h = wrapped(P, T['strand'][ok], T['spos'][ok], cav, xx/A['tpu'], yy/A['tpu'], seed, .80 if name != '颈缠带' else .52)
        if sd is not None: e = np.exp(-np.maximum(sd, 0)/.7); alb = mix(alb, CLAY*.5, .7*e)
    elif sub == 'body': g = 1+.25*fbm3(P, 30., seed, 3); alb = np.array([.0062, .0062, .0070], np.float32)*g[:, None]; rg = np.full(len(P), .82, np.float32); ck = np.zeros(len(P), np.float32); h = .10*fbm3(P, 12., seed+1, 3)
    elif sub == 'cloth':
        a = np.arctan2(N[:, 0], -N[:, 1]); wv = np.sin((P[:, 2]*1.0+a*18.)*5.4)*np.sin((P[:, 2]*1.0-a*18.)*5.4); g = 1+.13*fbm3(P, 26., seed, 3)+.10*fbm3(P, 1.6, seed+1, 2)+.08*wv; alb = np.array([.0275, .0285, .0315], np.float32)*g[:, None]; cu = folds(P, d['dense']); fo = creases(P, N); g_ = .7+.3*fbm3(P, 4., seed+2, 3); alb = alb*(1+.55*np.clip(cu, 0, 1)*g_-.40*np.clip(-cu, 0, 1))[:, None]*(1+.55*np.clip(fo, 0, 1.2)*g_-.5*np.clip(-fo*2, 0, 1))[:, None]; dust = ss(P[:, 2], 250, 185)*(.5+.5*fbm3(P, 30., seed+3, 2)); alb = mix(alb, np.array([.085, .082, .077], np.float32), np.clip(.14*dust, 0, 1)); rg = np.clip(.86+.05*g*0, 0, 1)*np.ones(len(P), np.float32); ck = np.zeros(len(P), np.float32); h = .035*wv+.05*fbm3(P, 4., seed+4, 3)+.75*fo
    elif sub == 'sole':
        ly = fbm3(P*np.array([.12, .12, 1.], np.float32), 1.4, seed+1, 3, .6); alb, rg, ck, h = ceramic(P, N, None, name, group, seed, dict(img=False, dens=.8, big=.7, dirt=2.2)); alb = alb*(.50+.10*ly)[:, None]*np.array([1., .965, .915], np.float32); h = h+.14*ly; cc, cr, _ = cells3(P, 3.2, seed+3, warp=.8, wsize=2.4); q = ss(cr, .80, .92)*ss(np.abs(N[:, 2]), .75, .4); alb = mix(alb, ROCK*1.6, .75*q); h = h-.3*q; rg = np.clip(rg+.12, 0, 1)
    else:
        opt = dict(dens=1.); 
        if kd == 'solid': opt = dict(dens=.62, big=.55, dirt=1.2)
        if sub == 'boot': opt = dict(dens=.75, big=.7, dirt=1.7)
        if '披风' in name: opt = dict(dens=.42, dirt=.9)
        if name == '兜帽后垂': opt = dict(dens=.55)
        band = (d.get('fn') or {}).get('band'); J = (d.get('fn') or {}).get('joints')
        if band is not None:
            from blob import foot_local
            f, w, z = foot_local(P.astype(float), d['right']); U, W = 26*np.arctan2(w, z-8), np.degrees(np.arctan2(f-8, 85-z)); X, Y = (U-band['u0'])*band['tpu']-.5, (W-band['v0'])*band['tpu']-.5; H = band['H'].astype(np.float32); top = cv2.GaussianBlur(ndi.maximum_filter(H, size=15), (0, 0), 5.); cav = ss(raster.sample(top-H, X, Y), .45, 1.25); xi, yi = np.clip(np.round(X).astype(int), 0, H.shape[1]-1), np.clip(np.round(Y).astype(int), 0, H.shape[0]-1); alb, rg, ck, h = wrapped(P, band['I'][yi, xi].astype(np.int32), band['E'][yi, xi].astype(np.float32), cav, U.astype(np.float32), W.astype(np.float32), seed, .78); h = h+raster.sample(H-band['lo'].astype(np.float32), X, Y)*.9
        else:
            alb, rg, ck, h = ceramic(P, N, sd, name, group, seed, opt)
            if J is not None:      # 手指上一圈圈的缠痕，指根一道断纹
                fi, ln = fingers(P, J); ln = ln+.55*fbm3(P, 5., seed+70, 2); on = ss(ln, 2.2, 3.4)*(fi < 4)+ss(ln, 12.5, 14.)*(fi == 4); per = 3.5; q = (ln/per+fi*.37) % 1; g = np.minimum(q, 1-q)*per; r = ((np.floor(ln/per+fi*.37)*.618+fi*.31) % 1).astype(np.float32); b = ss(g, .17+.22*r, .04)*on; alb = mix(alb, INK*2.2, b*(.45+.5*r)); alb = alb*(1-.13*on*r)[:, None]; h = h-.24*b+.20*on*np.sqrt(np.clip(q*(1-q)*4, 0, 1)); kn = ss(np.abs(ln+.6+1.1*fbm3(P, 2.6, seed+71, 2)), .55, .15)*(fi < 4)*ss((N*unit(np.array([[1. if not d['right'] else -1., 0, 0]]))).sum(1), .15, .45); alb = mix(alb, INK, .92*kn); h = h-.45*kn; ck = np.maximum(ck, np.maximum(.6*b, kn))
    hole = stitch_holes(A, name)
    if hole is not None and A['kind'] == 'out': o = hole[ok]; alb = mix(alb, INK*.6, o); h = h-.5*o; ck = np.maximum(ck, .5*o)
    Nn = finish(A, None, h.astype(np.float32), tilt); fill = lambda X, f=0.: (lambda I: (I.__setitem__(ok, X), I)[1])(np.full((*ok.shape, *X.shape[1:]), f, np.float32)); return fill(np.clip(alb, 0, 1).astype(np.float32)), fill(rg.astype(np.float32), 1.), fill(np.clip(ck, 0, 1).astype(np.float32)), Nn
def creases(P, N): import solid; return solid.creases(P.astype(np.float64), N).astype(np.float32)
def folds(P, dense, r=1.6):
    """布褶：鼓起来的棱是正的，陷进去的沟是负的。"""
    from scipy.spatial import cKDTree
    V, N = dense; T = cKDTree(V); d, i = T.query(V, k=24); c = -((V[i]-V[:, None])*N[:, None]).sum(-1).mean(1)/np.maximum((d**2).mean(1), 1e-6); c = c-np.median(c); c = c[T.query(V, k=10)[1]].mean(1); c = c/np.percentile(np.abs(c), 88); d, i = T.query(P, k=4); w = 1/(d+.1); return np.tanh((c[i]*w).sum(1)/w.sum(1)).astype(np.float32)
def d_tags(A): return A['tags']
_holes = None
def stitch_holes(A, name):
    """针眼：每根线扎进壳里的地方一个小黑洞，周围裂一点。"""
    global _holes
    fn = scene.CACHE+'holes.pkl'
    if _holes is None: _holes = pickle.load(open(fn, 'rb')) if os.path.exists(fn) else {}
    Q = _holes.get(name)
    if Q is None or not len(Q): return None
    from scipy.spatial import cKDTree
    P = A['P']+(A['H'][..., None]*A['N0'] if 'H' in A else 0); ok = A['ok']; O = np.zeros(ok.shape, np.float32); iy, ix = np.nonzero(ok); d, i = cKDTree(P[ok]).query(Q); r = int(1.3*A['tpu'])
    for dd, k in zip(d, i):
        if dd > 2.5: continue
        y, x = iy[k], ix[k]; s = (slice(max(y-r, 0), y+r+1), slice(max(x-r, 0), x+r+1)); e = np.linalg.norm(P[s]-P[y, x], axis=-1); O[s] = np.maximum(O[s], ss(e, .78, .42))
    return O
def srgb8(x): x = np.clip(x, 0, 1); return (np.where(x <= .0031308, x*12.92, 1.055*np.maximum(x, 1e-6)**(1/2.4)-.055)*255+.5).astype(np.uint8)
def make(n):
    t = time.time(); d = scene.load(n); pl = patch_planes(d) if d['kind'] != 'solid' else solid_planes(d); out = []; ck0 = None
    for A, m in pl:
        alb, rg, ck, N = shade(A, d, ck0 if A['kind'] == 'in' and d['kind'] != 'solid' else None)
        if A['kind'] == 'out': ck0 = ck
        out.append(dict(kind=A['kind'], tpu=A['tpu'], alb=srgb8(alb), rough=(np.clip(rg, 0, 1)*255).astype(np.uint8), crack=(ck*255).astype(np.uint8), N=(N*127).round().astype(np.int8), ok=A['ok'], P=A['P'].astype(np.float16) if A['kind'] == 'rim' else None, mesh=m))
    pickle.dump(dict(name=n, group=d['group'], kind=d['kind'], sub=d.get('sub', ''), planes=out), open(TEX+n+'.pkl', 'wb'), 4); print(n, ' '.join(f"{o['kind']}{o['ok'].shape[1]}x{o['ok'].shape[0]}" for o in out), f'{time.time()-t:.1f}s', flush=True)
def safe(n):
    try: make(n)
    except Exception: import traceback; print('!!', n, traceback.format_exc()[-900:], flush=True)
if __name__ == '__main__':
    a = sys.argv[1:] or scene.names()
    if len(a) == 1: safe(a[0])
    else:
        scene.depth(); scene.crackfield()
        from multiprocessing import Pool
        sz = lambda n: -os.path.getsize(scene.OUT+n+'.pkl')
        with Pool(4) as P: P.map(safe, sorted(a, key=sz), chunksize=1)
