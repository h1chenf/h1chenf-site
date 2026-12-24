"""上色：每块壳摊平的画布上，一层层画裂纹、细纹、崩口、污渍、缠带、断口；同时算出法线、粗糙和裂纹遮罩。
  python paint.py [名字…]      结果存到 tex/<名字>.pkl，给 atlas.py 拼贴图用"""
import os, sys
if __name__ == '__main__' and len(sys.argv) != 2: os.environ['NUMBA_NUM_THREADS'] = '1'
import numpy as np, cv2, time, pickle
from scipy import ndimage as ndi
import raster, noise, ref, scene, stitch, wraps, burn
from noise import cells3, fbm3, fbm
from shell import unit
import form
from form import unsweep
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
    A = dict(kind='out', tpu=t, P=P0, N0=N0, H=H, D=d['D'][c], sd=sd[c], ok=sd[c] > -1.6, tags=tags, org=o0, **({k: d[k][c].astype(np.float32) for k in ('Q0', 'M0')} if 'Q0' in d else {})); out.append((A, sub(0, t, o0)))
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
CLOTH = {'围领': .40, '兜帽后垂': .42, '斜襟': .72}      # 垂着的布褶：图上那些黑多半是褶子的影，不是裂纹，取浅一点（披风上半截也是）
def imgcracks(P, N, name, group, seed, old=None):
    """看得见的那几面，把图上的裂纹、崩口搬过来。old：放长过的片在三视图上原来的位置和朝向。返回 裂纹强度、到裂边距离、强弱、覆盖率。"""
    Z, names = scene.depth(); C = scene.crackfield(); n = len(P); I = np.zeros(n, np.float32); D = np.full(n, 60., np.float32); S = np.zeros(n, np.float32); cov = np.zeros(n, np.float32); jx, jy = (.12*fbm3(P, 1.3, seed+k, 2, .6)+.24*fbm3(P, 7., seed+k+2, 2, .5) for k in (11, 12))
    views = ['front', 'side', 'back']+(['right'] if ('臂' not in group or '手' in name) else [])
    if group.endswith('臂') and '右' in group: views = [v for v in views if v != 'side']
    if name == '面罩': views = ['front']
    thin = CLOTH.get(name, 1.); dim = 1.
    if '披风' in name: thin = .35+.65*ss(P[:, 2], 410, 290)
    if '披风' in name or name in CLOTH: dim = .45+.55*thin
    G = []; best = np.zeros(n, np.float32); wob = .07*fbm3(P, 13., 5, 2); P0, N0 = old if old else (unsweep(P).astype(np.float32) if '披风' in name else P, N)      # 披风、长衣下摆比三视图上放宽放长了，找图上的裂纹要用原来的位置
    for v in views:
        src = 'side' if v == 'right' else v; x0, y0, x1, y1 = scene.BOX[v]; x, y, dp = ref.project(P0, v); f = N0@ref.viewdir(v).astype(np.float32)
        if v == 'front' and name.endswith('内襟'): f = np.where(scene.in_open(x, y), 0, f)      # 图上这儿是腿，不是衣服
        if f.max() <= .30: continue
        z = Z[v][0]; rad = 13 if v in ('side', 'right') else 5; zmin = cv2.erode(np.where(np.isfinite(z), z, 1e4).astype(np.float32), np.ones((rad, rad), np.uint8)); zz = raster.sample(zmin, (x-x0)*scene.K-.5, (y-y0)*scene.K-.5); slope = np.sqrt(np.clip(1/np.maximum(f, .25)**2-1, 0, 9)); vis = ss(f, .30, .52)*ss(zz-dp, -(1.6+slope*rad/scene.K*.75)-1.2, -(1.6+slope*rad/scene.K*.75))
        if vis.max() <= 0: continue
        e = (f+(wob if v in ('front', 'back') else -wob))*vis; best = np.maximum(best, e); G.append((src, x0, y0, x, y, vis, e))
    for src, x0, y0, x, y, vis, e in G:      # 每一处只用看得最正的那张图，免得两张图的裂纹叠在一起
        a = vis*ss(e-best, -.12, -.01)
        if a.max() <= 0: continue
        d, w, k, r, lit = C[src]; q = scene.SF; X, Y = (x+jx-x0+.5)*q-.5, (y+jy-y0+.5)*q-.5; s = raster.sample(np.stack([d, w, k, r, lit], -1), X, Y); a = a*s[:, 4]; g3 = s[:, 3]; w0 = s[:, 1]*thin; br = fbm3(P, 2.6, seed+17, 3); st = ss(w0, .12, .75); wd = np.clip(1.40*w0/(1+.52*w0)+.12*g3+.04, .15, 1.7)*(1+.45*br)+.25*g3*np.clip(br-.10, 0, 1)**1.5; c = ss(s[:, 0], wd/2+.09, wd/2-.09)*np.clip(.66+w0*2.8, 0, 1)*dim; g = c*a > I; I = np.where(g, c*a, I); dd = np.maximum(s[:, 0]-wd/2, 0); g = (dd < D) & (a > .3); D = np.where(g, dd, D); S = np.where(g, np.maximum(st, g3)*a, S); cov = np.maximum(cov, a)
    return I, D, S, cov
def grooves(Q, ok, P, seed):
    """长衣褶子的沟底：弯折最多的地方裂得最狠，灰也都落在里头。Q 画布上每一点在三视图上的位置。返回 裂纹强度、到裂边距离、沟多深（0 到 1）。"""
    h, w = ok.shape; s, y, _ = form.locate(form.coat, Q[::4, ::4].astype(float)); s = s-np.round(s-np.median(s)); s, y = (cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)[ok] for a in (s, y)); C = np.interp(y, [320, 490, 640, 726], [430, 640, 800, 1080]); n = len(P); I, D, deep = np.zeros(n, np.float32), np.full(n, 60., np.float32), np.zeros(n, np.float32); bend = 1.5*fbm3(P, 17., seed+120, 2)+.5*fbm3(P, 3.6, seed+121, 3); br = fbm3(P, 9., seed+122, 3)
    for k, (a, y0, d, wd) in enumerate(form.FOLD):
        q = ((s-a-.006*np.sin(y*.017+40*a)+.5) % 1.-.5)*C; g = d*ss(y, y0+20, y0+190); deep = np.maximum(deep, g*np.exp(-(q/(.75*wd))**2)); f = np.nonzero((np.abs(q) < 16) & (g > .25))[0]
        if d < .65 or not len(f): continue
        on = ss(fbm3(np.stack([np.full(len(f), k*50., np.float32), P[f, 2], P[f, 2]*0], 1), 34., seed+123, 2), -.55, .05)*ss(g[f], .25, .6); ww = (.25+1.25*g[f])*(1+.55*br[f])*on; dist = np.abs(q[f]+bend[f]); I[f] = np.maximum(I[f], ss(dist, ww/2+.09, ww/2-.09)*(ww > .12)); D[f] = np.minimum(D[f], np.where(on > .3, np.maximum(dist-ww/2, 0), 60.))
    return I, D, np.clip(deep, 0, 1)
# ---------- 料子 ----------
def ceramic(P, N, sd, name, group, seed, opt):
    """素白瓷：返回 底色、粗糙、裂纹遮罩、起伏（单位）。"""
    n = len(P); I3, D3, S3, cov = imgcracks(P, N, name, group, seed, opt.get('old')) if opt.get('img', True) else (np.zeros(n, np.float32), np.full(n, 60., np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)); ds = opt.get('dens', 1.); Ig, Dg, deep = opt.get('groove', (0., 60., None))
    if deep is not None: S3 = np.where(Dg < D3, np.maximum(S3, .8), S3).astype(np.float32); D3 = np.minimum(D3, Dg); I3 = np.maximum(I3, .97*Ig)
    P2 = P+.19*np.stack([fbm3(P, 1.7, seed+60+k, 2, .5) for k in range(3)], 1); d2, c2, e2 = cells3(P2, 17.*opt.get('big', 1.), seed, warp=2.6, wsize=11.); amt = ds*mix(np.full(n, .74, np.float32), np.full(n, .07, np.float32), cov); r2 = (e2*7.31) % 1; k2 = ss(e2, amt+.02, amt-.02); w2 = (.08+opt.get('wide', 0.)+.42*r2**3)*(1+.7*fbm3(P, 4., seed+21, 3)); I2 = ss(d2, w2/2+.10, w2/2-.10)*k2*(.45+.55*r2)*(.55+.45*ss(fbm3(P, 8., seed+35, 2), -.8, .3)); near2 = np.exp(-d2/1.7)*k2
    d1, c1, e1 = cells3(P, 3.7, seed+1, warp=.42, wsize=2.8); ar = ss(fbm3(P, 34., seed+22, 3), -.75, .55); I1 = ss(d1, .20, .04)*(.16+.84*ss(e1, .20, .80))*(.40+.60*ar); d15, _, e15 = cells3(P2, 8.2, seed+2, warp=1.0, wsize=6.); k15 = ss(e15, .62, .58)*(.40+.60*ar); I15 = ss(d15, .17, .04)*k15*(.35+.65*((e15*5.7) % 1))
    cc, cr, _ = cells3(P, 2.3, seed+3, warp=.5, wsize=2.); chip = ss(.95*cr**2.5*ss(S3, .45, .95)*ss(fbm3(P, 5., seed+36, 2), -.35, .5)*ss(cov, .5, .95)-D3, 0, .16)
    tone = 1+.030*fbm3(P, 46., seed+23, 3)+.022*fbm3(P, 10., seed+24, 3)+.045*(c2-.5)+.050*(c1-.5); wm = .5+.5*fbm3(P, 60., seed+25, 2); alb = IVORY*tone[:, None]*mix(np.array([.992, 1., 1.010], np.float32)[None], np.array([1.006, 1., .986], np.float32)[None], np.clip(wm, 0, 1))
    z = P[:, 2]; dirt = .13*ss(.5+.5*fbm3(P, 24., seed+26, 4, .6), .52, 1.05)+.36*np.exp(-D3/1.9)*S3*ss(fbm3(P, 5., seed+34, 3), -.9, .5)+.16*near2+.24*ss(z, 80, 4)*ss(fbm3(P, 15., seed+27, 3), -.6, .9)+.07*ss(fbm3(P, 3.2, seed+28, 3), .1, .9); dirt = np.clip(dirt*opt.get('dirt', 1.), 0, .8); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.50, .46, .41]], np.float32), dirt)
    alb = alb*(1-.46*ss(S3, .02, .55)*np.exp(-(D3/.55)**1.3)*(.75+.5*cr))[:, None]; h = .11*fbm3(P, 9., seed+30, 3)+.030*fbm3(P, 2.4, seed+31, 3)+.05*(c2-.5)*k2+.010*(c1-.5)
    alb = mix(alb, alb*np.array([.40, .36, .315], np.float32), .80*opt.get('fine', 1.)*I1); alb = mix(alb, np.array([.095, .083, .071], np.float32), .80*I15); alb = mix(alb, alb*np.array([.42, .375, .33], np.float32)*(.65+.75*c1)[:, None], .9*chip); alb = mix(alb, np.array([.040, .034, .030], np.float32), .94*I2); alb = mix(alb, mix(np.array([[.075, .058, .045]], np.float32), INK[None], ss(S3, .25, .7)), np.clip(I3*1.05, 0, 1)); h = h-.012*I1-.030*I15-.11*chip-.15*I2-.24*I3
    for v, q in (scene.CHIP if opt.get('img', True) else ()):
        x, y, _ = ref.project(P, v); w = np.nonzero((np.abs(x-np.mean([a for a, _ in q])) < 12) & (np.abs(y-np.mean([b for _, b in q])) < 12) & (N@ref.viewdir(v) > .5))[0]
        if not len(w): continue
        x, y = x[w]+.35*fbm3(P[w], 2.2, seed+80, 3), y[w]+.35*fbm3(P[w], 2.2, seed+81, 3); D, _, _ = noise.lines([(np.array(q+q[:1], float), .001)], (240, 240), 10., (np.mean([a for a, _ in q])-12, np.mean([b for _, b in q])-12), 9.); O = [np.mean([a for a, _ in q])-12, np.mean([b for _, b in q])-12]; dd = np.abs(raster.sample(D, (x-O[0])*10-.5, (y-O[1])*10-.5)); from shell import inpoly; e = np.where(inpoly(x[None], y[None], np.array(q, float))[0], dd, -dd); g = ss(e, -.12, .16); alb[w] = mix(alb[w], lin(137, 128, 120)*(.55+.80*cr[w]*(.6+.8*np.clip(.5+fbm3(P[w], 1.6, seed+82, 2), 0, 1)))[:, None]*mix(np.full(len(w), .25, np.float32), np.ones(len(w), np.float32), ss(e, .1, 1.1))[:, None], g); h[w] -= .55*g
    if deep is not None: k = deep*(.40+.12*fbm3(P, 14., seed+37, 3)); alb = alb*(1-k)[:, None]*mix(np.ones((1, 3), np.float32), np.array([[.97, .93, .88]], np.float32), deep)      # 沟里积灰
    rough = .56+.05*fbm3(P, 12., seed+32, 2)+.22*dirt+.28*np.maximum(chip, np.maximum(I2, I3))+.06*I1; crack = np.maximum.reduce([I3, .85*I2, .45*I15, .22*I1])
    if sd is not None:      # 片的边沿：釉崩掉一小圈，露出胎
        er = (.02+1.7*cr**3*ss(fbm3(P, 9., seed+33, 2), -.3, .7)); ed = ss(er-sd, -.05, .22); alb = mix(alb, CLAY*(.62+.55*cr)[:, None], .88*ed); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.62, .59, .55]], np.float32), np.exp(-np.maximum(sd, 0)/1.3)*.42); h = h-.30*ed; rough = rough+.25*ed*(1-rough)
    return alb, np.clip(rough, .3, 1), crack, h
def seams(I): return ndi.maximum_filter(I, 5) != ndi.minimum_filter(I, 5)      # 两条布带交界的地方
def wrapped(P, I, E, G, c1, c2, u, v, seed, base=.88, edge=None, deep=1.):
    """缠壳：一条条鼓起来的窄布带。I 第几条，E 条内位置（上沿 -1 下沿 1），G 皱沟，c1 压缝，c2 大的凹坑。"""
    c1, c2 = np.clip(c1*deep, 0, 1), np.clip(c2*deep, 0, 1); I = np.maximum(I, 0); q = lambda k: ((I*(.6180339+k*.137)+k*.31) % 1).astype(np.float32); f = lambda a: a.astype(np.float32); fib = fbm(f(u*.18+I*3.1), f(v*2.6+I*1.7), 1., seed, 3, .6)
    t = base*(.76+.32*q(0))*(1+.11*fib)*(1+.06*fbm3(P, 16., seed+3, 2)); alb = IVORY*t[:, None]*mix(np.array([[1., 1., 1.]], np.float32), np.array([[1.015, .985, .94]], np.float32), q(1)); d1, _, e1 = cells3(P, 3.1, seed+1, warp=.3, wsize=2.4); I1 = ss(d1, .15, .03)*ss(e1, .35, .8)*q(2)
    # 横着断开的茬：隔一段裂一道，从一边裂进去，不一定裂穿
    per = 9+11*q(4); g = u/per+7*q(3)+.10*fbm(f(E*.9), f(I*3.3), .5, seed+8, 3); j = np.round(g); hh = (j*.7548776662+I*.5698402910+.1) % 1; w2 = .05+.22*f((hh*53.3) % 1)**2; I2 = f(ss(np.abs(g-j)*per, w2+.10, w2-.06)*(hh < .16)*(((I*.7071+j*.33) % 1) < .75))*(1. if edge is None else ~edge)
    low = np.clip((E+.15)/1.15, 0, 1); alb = alb*((1-.30*low**1.5)*(1-.45*np.abs(E)**6)*(1-.40*c2))[:, None]; dirt = np.clip(.05+.26*c2+.35*ss(fbm3(P, 14., seed+5, 3), -.1, 1.)+.22*ss(P[:, 2], 90, 10), 0, .9); alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.58, .54, .495]], np.float32), dirt)
    alb = mix(alb, alb*.45, .6*I1); alb = mix(alb, INK*1.7, .90*G); alb = mix(alb, INK*1.6, .85*I2); alb = mix(alb, INK*1.5, .95*ss(c1, .02, .80)); h = .05*fib-.05*I1-.22*I2; return alb, np.clip(.70+.15*c1+.1*dirt, 0, 1), np.maximum.reduce([c1*.8, .5*G, .7*I2]), h
SOFT = {'兜帽左': .52, '兜帽右': .52, '围领': .52, '斜襟': .42, '兜帽后垂': .42, '面罩': .35, '披风左': .55, '披风右': .55, **{k: .34 for k in ('右前摆', '左前摆', '右内襟', '左内襟', '右里衬', '左里衬', '左侧摆', '右侧摆', '后摆左', '后摆右', '右胸甲', '左胸甲')}, **{k: .30 for k in ('右护肩', '右护肩下片', '左护肩前', '左护肩后', '左肘甲', '左前臂甲上片', '左前臂甲下片', '左上臂甲', '左上臂叠片')}}      # 断边靠外面那一截还带着釉，是白的；占多宽
def rock(P, k, seed, rim=True):
    """断口：炭灰的胎，一面一面的碎茬；k=0 靠外面的釉边，1 靠内侧。"""
    d, c, e = cells3(P, 3.1, seed+7, warp=.7, wsize=2.4); d0, c0, _ = cells3(P, 1.25, seed+8, warp=.3, wsize=1.5); g = .5+.5*fbm3(P, 7., seed+9, 3); alb = ROCK*(.45+1.0*c+.45*c0+.35*g)[:, None]; crumb = ss(c0, .90, .97)*ss(c, .45, .8); alb = mix(alb, CLAY*.26, .40*crumb); alb = alb*(1-.55*ss(d, .30, .05))[:, None]; h = .55*(c-.5)+.22*(c0-.5)-.30*ss(d, .35, .05)
    if k is not None: lo = .05 if rim is True else rim-.10; gl = ss(k, np.maximum((.11 if rim is True else rim)+.07*fbm3(P, 2.2, seed+10, 2), lo+.02), lo); alb = mix(alb, IVORY*.72, .9*gl); alb = mix(alb, CLAY*.55, .55*ss(k, .10, .16)*ss(k, .42, .16)*(.4+.6*c0))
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
    """给一张画布上色。返回 底色、粗糙、裂纹、法线、自己发多亮（只有烧着的那几块有）。"""
    name, group = d['name'], d['group']; seed = sum(map(ord, name)) % 900+3; ok = A['ok']; P = (A['P']+(A['H'][..., None]*A['N0'] if 'H' in A else 0))[ok].astype(np.float32); N = A['N0'][ok]; sd = None if A['sd'] is None else A['sd'][ok]; kd = d['kind']; sub = d.get('sub', ''); tilt = None
    if A['kind'] == 'rim':
        yy = np.repeat(np.arange(ok.shape[0])[:, None], ok.shape[1], 1)[ok]; k = np.clip((yy-3)/(ok.shape[0]-7), 0, 1).astype(np.float32) if kd != 'solid' else None; alb, rg, ck, h, tl = rock(P, k, seed, SOFT.get(name, True)); tilt = tl*.75
    elif A['kind'] == 'in':
        coat = group in ('长衣', '领披'); alb, rg, ck, h = ceramic(P*np.array([1., 1., .42 if coat else 1.], np.float32), N, None, name, group, seed+50, dict(img=False, dens=.95 if coat else .3, big=.95 if coat else 1.25, dirt=.9, wide=.26 if coat else 0.)); g = .5+.5*fbm3(P, 13., seed+60, 3); lum = alb.mean(1, keepdims=True); alb = (alb*.45+lum*np.array([1.02, 1., .965], np.float32)*.55)*(.60+.10*g)[:, None]; h = h+.22*fbm3(P, 14., seed+61, 2)
        if outer is not None:      # 外面裂穿的地方里头也有缝
            c = cv2.resize(outer, (ok.shape[1], ok.shape[0]), interpolation=cv2.INTER_AREA)[ok].astype(np.float32); alb = mix(alb, INK, .85*ss(c, .16, .55)); ck = np.maximum(.3*ck, c*.8); h = h-.3*c
        if sd is not None: alb = alb*mix(np.ones((1, 3), np.float32), np.array([[.45, .43, .41]], np.float32), np.exp(-np.maximum(sd, 0)/2.2))
        if '兜帽' in name and '后垂' not in name: deep = ss(sd, 1.5, 11.); alb = alb*(1-.93*deep)[:, None]
        if name in ('面罩', '围领') or kd == 'wrap' or kd == 'solid': alb = alb*.55
        rg = np.clip(rg+.2, 0, 1)
    elif kd == 'wrap':
        T = d_tags(A); c1, c2 = wraps.hollow(A['H']+A['D'], A['tpu'], .85); yy, xx = np.nonzero(ok); alb, rg, ck, h = wrapped(P, T['strand'][ok], T['spos'][ok], T['sgro'][ok], c1[ok], c2[ok], xx/A['tpu'], yy/A['tpu'], seed, 1.0 if name != '颈缠带' else .60, seams(T['strand'])[ok], 1. if name != '颈缠带' else 1.9)
        if sd is not None: e = np.exp(-np.maximum(sd, 0)/.7); alb = mix(alb, CLAY*.5, .7*e)
    elif sub == 'body': g = 1+.25*fbm3(P, 30., seed, 3); alb = np.array([.0062, .0062, .0070], np.float32)*g[:, None]; rg = np.full(len(P), .82, np.float32); ck = np.zeros(len(P), np.float32); h = .10*fbm3(P, 12., seed+1, 3)
    elif sub == 'cloth':
        a = np.arctan2(N[:, 0], -N[:, 1]); wv = np.sin((P[:, 2]*1.0+a*18.)*5.4)*np.sin((P[:, 2]*1.0-a*18.)*5.4); cu = folds(P, d['dense']); fo = creases(P, N); cf = ss(P[:, 2], 262, 200); g = 1+.10*fbm3(P, 26., seed, 3)+.06*fbm3(P, 1.6, seed+1, 2)+.05*wv
        q = P+np.stack([1.6*fbm3(P, 9., seed+k, 3) for k in (5, 6, 7)], 1); L_ = np.sign(P[:, 0]+.5); sk = lambda t: np.stack([q[:, 0], q[:, 1], q[:, 2]+L_*q[:, 0]*t], 1).astype(np.float32); rd = lambda X, s_, k, az: 1-np.abs(np.clip(fbm3(X*np.array([1, 1, az], np.float32), s_, seed+k, 2, .45)*1.25, -1, 1))      # 细皱：噪声过零的地方折成一道尖棱
        c1, c2 = rd(sk(.55), 13., 20, 2.0), rd(sk(-.35), 6.5, 21, 1.8); cr = (.60*c1**3+.40*c2**3)*mix(np.full(len(P), .75, np.float32), np.ones(len(P), np.float32), cf); alb = np.array([.0205, .0210, .0228], np.float32)*g[:, None]*(1+.30*np.clip(cu, 0, 1)-.30*np.clip(-cu, 0, 1))[:, None]*(1+.75*np.clip(fo, 0, 1.2)-.55*np.clip(-fo*2, 0, 1))[:, None]*(.72+1.15*cr**1.5)[:, None]
        dust = ss(P[:, 2], 235, 185)*(.5+.5*fbm3(P, 30., seed+3, 2)); alb = mix(alb, np.array([.070, .067, .063], np.float32), np.clip(.12*dust, 0, 1)); rg = np.clip(.74-.16*cr+.05*g*0, .4, 1).astype(np.float32); ck = np.zeros(len(P), np.float32); h = .025*wv+.75*fo+.95*cr
    elif sub == 'sole':      # 靴底也是瓷的，磨花了：满是小坑和细裂，挨着鞋帮一圈黑
        import blob; alb, rg, ck, h = ceramic(P, N, None, name, group, seed, dict(img=False, dens=1., big=.42, dirt=1.8)); d1, c1, e1 = cells3(P*np.array([1., 1., 1.4], np.float32), 2.7, seed+1, warp=.6, wsize=2.2); pit = ss(c1, .60, .85)*ss(d1, .05, .55); net = ss(d1, .16, .03)*(.35+.65*ss(e1, .2, .7)); f = blob.foot_local(P.astype(float), d['right'])[0]; lip = ss(P[:, 2]-blob.sole_top(f), -1.5, -.4)*ss(np.abs(N[:, 2]), .8, .4)
        mt = .5+.5*fbm3(P, 5., seed+4, 3); gr = .5+.5*fbm3(P, 1.5, seed+5, 3); alb = alb*np.array([.90, .885, .86], np.float32)*(.62+.40*mt+.24*gr)[:, None]; alb = mix(alb, alb*.26, .90*pit); alb = mix(alb, INK*2., .80*net); alb = mix(alb, INK*1.6, .85*lip); h = h-.20*pit-.10*net; rg = np.clip(rg+.12, 0, 1); ck = np.maximum(.5*ck, .3*net)
    elif kd == 'shard': import shard; alb, rg, ck, h = shard.face(A, d)
    else:
        opt = dict(dens=1.); 
        if kd == 'solid': opt = dict(dens=.62, big=.55, dirt=1.2)
        if sub == 'boot': opt = dict(dens=.85, big=.75, dirt=1.9, wide=.10)
        if '披风' in name: opt = dict(dens=.42, dirt=.9, fine=.62)
        if name == '兜帽后垂': opt = dict(dens=.55)
        if name.endswith('里衬'): opt = dict(img=False, dens=1.05, dirt=1.7, wide=.14)
        if name.endswith('内襟'): opt = dict(dens=1., wide=.20*ss(P[:, 2], 310, 190))      # 下半截图上没有裂纹可抄，自己裂得明显一点
        if 'Q0' in A: opt['old'] = ((A['Q0']+A['H'][..., None]*A['M0'])[ok].astype(np.float32), A['M0'][ok])
        if 'Q0' in A and '披风' not in name: opt['groove'] = grooves(A['Q0'], ok, P, seed)
        band = (d.get('fn') or {}).get('band'); J = (d.get('fn') or {}).get('joints')
        if band is not None:
            from blob import foot_local
            f, w, z = foot_local(P.astype(float), d['right']); U, W = 26*np.arctan2(w, z-8), np.degrees(np.arctan2(f-8, 85-z)); X, Y = (U-band['u0'])*band['tpu']-.5, (W-band['v0'])*band['tpu']-.5; H = band['H'].astype(np.float32); c1, c2 = (raster.sample(c, X, Y) for c in wraps.hollow(H, band['tpu'], 1.15)); xi, yi = np.clip(np.round(X).astype(int), 0, H.shape[1]-1), np.clip(np.round(Y).astype(int), 0, H.shape[0]-1); alb, rg, ck, h = wrapped(P, band['I'][yi, xi].astype(np.int32), band['E'][yi, xi].astype(np.float32), raster.sample(band['G'].astype(np.float32), X, Y), c1, c2, U.astype(np.float32), W.astype(np.float32), seed, 1.0, seams(band['I'])[yi, xi]); h = h+raster.sample(H-band['lo'].astype(np.float32), X, Y)*.9
        else:
            alb, rg, ck, h = ceramic(P*np.array([1., 1., .5], np.float32) if name.endswith('里衬') else P, N, sd, name, group, seed, opt)
            if sub == 'boot':      # 鞋帮挨着底的一圈磕出来的小豁口，缝里一道黑
                import blob
                f = blob.foot_local(P.astype(float), d['right'])[0]; up = P[:, 2]-blob.sole_top(f).astype(np.float32); dn, _, en = cells3(P*np.array([1., 1., .10], np.float32), 7., seed+95, warp=.6, wsize=3.); wn, tall = .08+.80*en**1.6, .4+5.2*((en*7.7) % 1)**1.3; wn = wn*np.clip(1.15-.75*np.maximum(up, 0)/tall, .2, 1.2); nk = ss(dn, wn+.16, wn-.12)*ss(up, tall, tall*.72); ln = ss(up, -.25+.40*fbm3(P, 3., seed+97, 3), -.75); alb = alb*(1-.34*np.exp(-np.maximum(up, 0)/2.6))[:, None]; k = np.maximum(.95*nk, .93*ln); alb = mix(alb, INK*1.5, k); h = h-.30*nk; ck = np.maximum(ck, .6*nk)
            if name.endswith('里衬'): z = P[:, 2]; k = (.40+.16*ss(z, 60, 260)+.10*fbm3(P*np.array([1, 1, .5], np.float32), 22., seed+90, 3)).clip(0, .75); alb = alb*(1-k)[:, None]*np.array([1.01, 1., .975], np.float32)      # 压在两层底下，常年照不着，灰一截
            if name in ('后摆左', '后摆右'):      # 披风开衩底下这一条，烟灰都从衩里钻进来：上头黑，往下淡
                z = P[:, 2]; hw = np.interp(z, [40, 60, 200, 300, 340, 380], [24, 21, 16, 10, 8, 3]); nz = fbm3(P*np.array([1, 1, .45], np.float32), 16., seed+90, 3); q = ss(np.abs(P[:, 0]-.3)-hw+4.*nz, 13., -1.)*ss(z, 58, 150)*(.80+.17*ss(z, 150, 330)+.10*nz); q = np.clip(q, 0, .97); alb = alb*(1-q)[:, None]; rg = np.clip(rg+.2*q, 0, 1)
            if J is not None:      # 手指上一圈圈的缠痕，指根一道断纹
                fi, ln = fingers(P, J); ln = ln+.55*fbm3(P, 5., seed+70, 2); on = ss(ln, 2.2, 3.4)*(fi < 4)+ss(ln, 12.5, 14.)*(fi == 4); per = 3.5; q = (ln/per+fi*.37) % 1; g = np.minimum(q, 1-q)*per; r = ((np.floor(ln/per+fi*.37)*.618+fi*.31) % 1).astype(np.float32); b = ss(g, .17+.22*r, .04)*on; alb = mix(alb, INK*2.2, b*(.45+.5*r)); alb = alb*(1-.13*on*r)[:, None]; h = h-.24*b+.20*on*np.sqrt(np.clip(q*(1-q)*4, 0, 1)); kn = ss(np.abs(ln+.6+1.1*fbm3(P, 2.6, seed+71, 2)), .55, .15)*(fi < 4)*ss((N*unit(np.array([[1. if not d['right'] else -1., 0, 0]]))).sum(1), .15, .45); alb = mix(alb, INK, .92*kn); h = h-.45*kn; ck = np.maximum(ck, np.maximum(.6*b, kn))
    hole = stitch_holes(A, name)
    if hole is not None and A['kind'] == 'out': o = hole[ok]; alb = mix(alb, INK*.6, o); h = h-.5*o; ck = np.maximum(ck, .5*o)
    em = np.zeros(len(P), np.float32)
    if sub == 'core': alb, rg, ck, h, em = burn.core_shade(name, P)
    elif burn.ON and name in burn.PAINT: alb, rg, h, em = burn.shade(name, A['kind'], P, N, sd, alb, rg, ck, h)
    Nn = finish(A, None, h.astype(np.float32), tilt); fill = lambda X, f=0.: (lambda I: (I.__setitem__(ok, X), I)[1])(np.full((*ok.shape, *X.shape[1:]), f, np.float32)); return fill(np.clip(alb, 0, 1).astype(np.float32)), fill(rg.astype(np.float32), 1.), fill(np.clip(ck, 0, 1).astype(np.float32)), Nn, fill(em.astype(np.float32))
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
        alb, rg, ck, N, em = shade(A, d, ck0 if A['kind'] == 'in' and d['kind'] != 'solid' else None)
        if A['kind'] == 'out': ck0 = ck
        out.append(dict(kind=A['kind'], tpu=A['tpu'], alb=srgb8(alb), rough=(np.clip(rg, 0, 1)*255).astype(np.uint8), crack=(ck*255).astype(np.uint8), glow=(em*255+.5).astype(np.uint8), N=(N*127).round().astype(np.int8), ok=A['ok'], P=A['P'].astype(np.float16) if A['kind'] == 'rim' else None, mesh=m))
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
