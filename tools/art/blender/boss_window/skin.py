"""展开：每个部件切成一块块贴图片，密度按看得见的程度分，全部排进一张 4096（玻璃另一张 2048）。
  python skin.py      结果在 WK/tex/skin.pkl"""
import sys, os, pickle, time, numpy as np
import parts
from kit import *
from parts import WK
from scipy import ndimage as ndi
from raster import uv as ruv
import numba as nb
S, PAD = 4096, 3; OUT = f'{WK}/tex/skin.pkl'
# 每单位长度给多少贴图，1 是甲片正面
DENS = {'披风': .62, '胯布': .72, '褶布': .80, '前襟': 1.0, '头巾': .80, '黑衬': .40, '里头': .40, '鞋底': .35, '手掌': .5, '盾框': .70, '花窗格': .70, '窗芯': .70, '盾背': .50, '花心': .85, '骑枪': 1.0, '背甲': .85, '头盔': 1.1, '胸甲': 1.1, '胸花': 1.3}
SIDE = {0: 1., 1: .5, 2: .7, 3: 1.}
CL = ('披风', '胯布', '前襟', '头巾'); SAME = ('盾框', '花窗格', '窗芯', '花心', '胸花', '护手刺叶')      # 后面这些里头长得一样的小件共用一块贴图
def dens(n): return DENS.get(n, DENS.get(n.split('_')[0], 1.))
def comps(F, n):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([F[:, [0, 1]], F[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e), np.int8), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]
def weld_ids(V): return np.unique(np.round(V, 4), axis=0, return_inverse=True)[1].ravel()
def flat_cloth(V, F, u):
    """布片：里外两面各自按布自己的横竖摊平，宽度按实际收放。"""
    q = u.copy(); w = u[:, 0].max(); v = u[:, 1]; b = np.clip((v/max(v.max(), 1)*24).astype(int), 0, 24); a = V[F]; du = u[F]; e1, e2 = a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]; d1, d2 = du[:, 1]-du[:, 0], du[:, 2]-du[:, 0]; D = d1[:, 0]*d2[:, 1]-d1[:, 1]*d2[:, 0]; ok = np.abs(D) > 1e-3; D = np.where(ok, D, 1)[:, None]; L = np.linalg.norm((e1*d2[:, 1:]-e2*d1[:, 1:])/D, axis=1); Lv = np.linalg.norm((e2*d1[:, :1]-e1*d2[:, :1])/D, axis=1); fb = b[F].mean(1).round().astype(int); s = np.array([np.median(L[k]) if (k := ok & (np.abs(fb-i) <= 1)).any() else np.nan for i in range(25)]); g = np.flatnonzero(~np.isnan(s)); s = ndi.gaussian_filter1d(np.interp(np.arange(25), g, s[g]), 1.5, mode='nearest'); q[:, 0] = (u[:, 0]-w/2)*np.interp(v/max(v.max(), 1)*24, np.arange(25), s); q[:, 1] = v*np.median(Lv[ok]); return q
def boxcut(V, F):
    """荆棘块：按朝前、朝后、朝侧面分组，各自平着投。返回 [(哪些面, 平面坐标)]。"""
    w = weld_ids(V); fw = w[F]; a = V[F]; n = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); ar = np.linalg.norm(n, axis=1); n = n/np.maximum(ar, 1e-9)[:, None]; sc = np.stack([-n[:, 1], n[:, 1], .42*n[:, 0], -.42*n[:, 0], .42*n[:, 2], -.42*n[:, 2]], 1); lb = sc.argmax(1); e = np.sort(np.vstack([fw[:, [0, 1]], fw[:, [1, 2]], fw[:, [2, 0]]]), 1); key = e[:, 0]*(w.max()+1)+e[:, 1]; o = np.argsort(key, kind='stable'); k = key[o]; same = np.flatnonzero(k[1:] == k[:-1]); f = np.tile(np.arange(len(F)), 3)[o]; A = np.r_[f[same], f[same+1]]; B = np.r_[f[same+1], f[same]]; L = np.r_[(q := np.linalg.norm(V[F].reshape(-1, 3)[np.r_[np.arange(len(F))*3, np.arange(len(F))*3+1, np.arange(len(F))*3+2]]-V[F].reshape(-1, 3)[np.r_[np.arange(len(F))*3+1, np.arange(len(F))*3+2, np.arange(len(F))*3]], axis=1)[o])[same], q[same]]
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    def cc(): m = lb[A] == lb[B]; return connected_components(coo_matrix((np.ones(m.sum(), np.int8), (A[m], B[m])), shape=(len(F), len(F))), directed=False)[1]
    for it in range(10):      # 零碎的小块并进挨得最多的邻居
        c = cc(); ca = np.bincount(c, ar/2); sm_ = ca < (6, 12, 20, 30, 40, 40, 40, 40, 40, 40)[it]*(1 if it < 9 else 1.)
        if not sm_.any(): continue
        H = np.zeros((len(ca), 6)); d = c[A] != c[B]; np.add.at(H, (c[A][d], lb[B][d]), L[d]); H[np.arange(len(ca)), np.array([lb[np.argmax(c == i)] for i in range(len(ca))])] = -1; H[:, 2:] *= .5; t = H.argmax(1); m = sm_[c] & (H.max(1)[c] > 0); lb = np.where(m, t[c], lb)
    c = cc(); out = []; ax = ((0, 2, 1), (0, 2, 1), (1, 2, 0), (1, 2, 0), (0, 1, 2), (0, 1, 2))
    for i in np.unique(c): f = np.flatnonzero(c == i); x, y, z = ax[lb[f[0]]]; sg = (-1, 1, 1, -1, 1, -1)[lb[f[0]]]; f = f[np.argsort(a[f].mean(1)[:, z]*sg)]; out.append((f, np.stack([V[:, x], -V[:, y]], 1)))      # 外面的后画
    return out
def job(a):
    n, m, mt = a; import xatlas
    V, N, F, u, e = normals(m); side = m.side; C = []; base = n.split('_')[0]; xf = []
    def put(vi, f, q, sd): C.append(dict(name=n, mat=mt, side=sd, V=V[vi], N=N[vi], src=np.asarray(q, float), F=f, uv=u[vi], e=e[vi], dens=dens(n)*SIDE[sd], x=[]))
    def corners(k, FF, q): C[k]['x'].append((V[FF].reshape(-1, 3), N[FF].reshape(-1, 3), np.asarray(q, float).reshape(-1, 2)))
    def cutf(FF, sd):
        """一组面切块。返回每个面角落在哪块、哪个平面位置（给长得一样的小件用）。"""
        fc = np.zeros(len(FF), int); fq = np.zeros((len(FF), 3, 2))
        if sd == 3:
            for f, q in boxcut(V, FF): i, r = np.unique(FF[f], return_inverse=True); put(i, r.reshape(-1, 3), q[i], 3); fc[f] = len(C)-1; fq[f] = q[FF[f]]
            return fc, fq
        i, r = np.unique(FF, return_inverse=True); r = r.reshape(-1, 3); _, w0, w = np.unique(np.round(V[i], 4), axis=0, return_index=True, return_inverse=True); w = w.ravel(); fw = w[r]; gd = np.flatnonzero((fw[:, 0] != fw[:, 1]) & (fw[:, 1] != fw[:, 2]) & (fw[:, 0] != fw[:, 2])); r, fw = r[gd], fw[gd]      # 先按位置并点再切块，硬边不当成缝
        co = xatlas.ChartOptions(); co.max_iterations = 3; co.normal_deviation_weight = 1.2; co.roundness_weight = .01; co.straightness_weight = 3.; co.normal_seam_weight = 0.; co.texture_seam_weight = 0.; co.max_cost = 5.; po = xatlas.PackOptions(); po.padding = 1; po.texels_per_unit = 1.; po.create_image = False
        at = xatlas.Atlas(); at.add_mesh(V[i][w0].astype(np.float32), fw.astype(np.uint32)); at.generate(co, po); vm, f2, uvs = at[0]; uvs = (uvs*[at.width, at.height]).astype(float); f2 = f2.reshape(-1, 3).astype(np.int64); assert len(f2) == len(r) and (vm[f2] == fw).all(), n; lb = comps(f2, len(vm)); fl = lb[f2[:, 0]]
        for c in np.unique(fl): g = np.flatnonzero(fl == c); key = f2[g]*len(i)+r[g]; k, rr = np.unique(key, return_inverse=True); put(i[k % len(i)], rr.reshape(-1, 3), uvs[k//len(i)], sd); fc[gd[g]] = len(C)-1; fq[gd[g]] = uvs[f2[g]]
        return fc, fq
    for sd in (0, 3, 1):
        fi = np.flatnonzero(side == sd)
        if not len(fi): continue
        f = F[fi]
        if base in CL and sd < 2: i, r = np.unique(f, return_inverse=True); r = r.reshape(-1, 3); q = flat_cloth(V[i], r, u[i]); put(i, r, q if sd == 0 else q*[-1, 1], sd); continue
        if base not in SAME: cutf(f, sd); continue
        w = weld_ids(V); lb = comps(w[f], w.max()+1)[w[f[:, 0]]]; P = V[f]; ar = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1); el = np.linalg.norm(P-np.roll(P, -1, 1), axis=2); T = []; fresh = []
        for c in np.unique(lb):
            g = np.flatnonzero(lb == c); s = ar[g]/ar[g].sum(); t = next((t for t in T if len(t[0]) == len(g) and np.abs(t[1]-s).max() < 2e-3*s.max()+1e-5 and abs(ar[t[0]].sum()/ar[g].sum()-1) < .2), None)
            if t is None: fc, fq = cutf(f[g], sd); T.append((g, s, fc, fq))
            else:
                g0, _, fc, fq = t; rev = np.abs(el[g]-el[g0]).sum() > np.abs(el[g][:, [1, 0, 2]]-el[g0]).sum(); fq = fq[:, ::-1] if rev else fq
                for k in np.unique(fc): z = fc == k; corners(k, f[g[z]], fq[z])
    # 片边：不单占贴图，借外面那块靠边的一条
    fi = np.flatnonzero(side == 2)
    if len(fi):
        from scipy.spatial import cKDTree
        fr = [k for k, c in enumerate(C) if c['side'] == 0]; pos = {}; inw = {}
        for k in fr:
            c = C[k]; q, f = c['src'], c['F']; d = np.zeros_like(q); cen = q[f].mean(1); [np.add.at(d, f[:, i], cen-q[f[:, i]]) for i in range(3)]; inw[k] = unit(d); [pos.setdefault(tuple(p), {}).setdefault(k, i) for i, p in enumerate(np.round(c['V'], 3))]
        K = list(pos); tr = cKDTree(np.array(K)); f = F[fi]; ed = np.array([tuple(p) in pos for p in np.round(V, 3)]); own = np.unique(np.round(V[f][ed[f]], 3), axis=0); own = own if len(own) else np.array(K); t2 = cKDTree(own); dd, pr = t2.query(V)
        B = {}
        for t in f:
            pp = [tuple(own[pr[v]]) for v in t]; ch = [pos.get(p, {}) for p in pp]; cand = set(ch[0]) & set(ch[1]) & set(ch[2]); k = min(cand) if cand else max(fr, key=lambda k: sum(k in h for h in ch)); q = []
            for v, p, h in zip(t, pp, ch):
                i = h.get(k); i = int(np.abs(C[k]['V']-np.array(p)).sum(1).argmin()) if i is None else i; q.append(C[k]['src'][i]+inw[k][i]*min(dd[v], 3.))
            b = B.setdefault(k, ([], [])); b[0].append(t); b[1].append(q)
        for k, (t, q) in B.items(): corners(k, np.array(t), np.array(q))
    return C
def shatter(c):
    """又细又弯的块（圈、长弧）外框里全是空的，拦腰切成几截再排。"""
    out = []; st = [np.arange(len(c['F']))]; q = c['src']; F = c['F']; a = q[F]; ar = np.abs((a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 2, 0]-a[:, 0, 0])*(a[:, 1, 1]-a[:, 0, 1]))/2; cen = a.mean(1)
    if c['x'] or c['name'].split('_')[0] in CL: return [c]
    while st:
        f = st.pop(); p = q[np.unique(F[f])]; w, h = np.ptp(p, axis=0)
        if len(f) < 8 or w*h < 900 or min(w, h) < 14 or ar[f].sum() > .34*w*h: out.append(f); continue
        k = 0 if w > h else 1; cut = cen[f][:, k] < (p[:, k].min()+p[:, k].max())/2
        if cut.all() or not cut.any(): out.append(f); continue
        for g in (f[cut], f[~cut]):
            i, r = np.unique(F[g], return_inverse=True); lb = comps(r.reshape(-1, 3), len(i))[r.reshape(-1, 3)[:, 0]]; st += [g[lb == v] for v in np.unique(lb)]
    if len(out) == 1: return [c]
    R = []
    for f in out: i, r = np.unique(F[f], return_inverse=True); R.append({**c, 'V': c['V'][i], 'N': c['N'][i], 'src': q[i], 'uv': c['uv'][i], 'e': c['e'][i], 'F': r.reshape(-1, 3), 'x': []})
    return R
def fix(c):
    """朝向统一成不镜像的，再转到最省地方的角度。"""
    q = c['src']; a = q[c['F']]; ar = ((a[:, 1, 0]-a[:, 0, 0])*(a[:, 2, 1]-a[:, 0, 1])-(a[:, 2, 0]-a[:, 0, 0])*(a[:, 1, 1]-a[:, 0, 1])).sum(); fl = np.array([1, -1.]) if ar > 0 else np.ones(2); q = q*fl; best = None; hull = q      # 贴图 y 向下，从外面看逆时针的面在图上是负面积
    from scipy.spatial import ConvexHull
    try: hull = q[ConvexHull(q).vertices]
    except Exception: pass
    d = np.roll(hull, -1, 0)-hull
    for t in np.unique(np.round(np.arctan2(d[:, 1], d[:, 0]) % (np.pi/2), 3)):
        R = np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]); w, h = np.ptp(hull@R.T, axis=0)
        if best is None or w*h < best[0]: best = (w*h, R if h >= w else np.array([[0, -1], [1, 0]])@R)
    c['src'] = q@best[1].T; c['x'] = [(v, nn, (z*fl)@best[1].T) for v, nn, z in c['x']]; c['o'] = c['src'].min(0); return c
@nb.njit(cache=True, parallel=True)
def _find(occ, cy, cx, h, w, y00):
    H, W = occ.shape; n = len(cy); B = 24
    for y0 in range(y00, H-h+1, B):
        best = np.full(B, -1)
        for k in nb.prange(B):
            y = y0+k
            if y > H-h: continue
            for x in range(W-w+1):
                ok = True
                for c in range(n):
                    if occ[y+cy[c], x+cx[c]]: ok = False; break
                if ok: best[k] = x; break
        for k in range(B):
            if best[k] >= 0: return y0+k, best[k]
    return -1, -1
def pack(C, W, H, scale, g=4, pad=3):
    """按形状一块块往空处塞，小块会钻进大块的豁口里。放不下返回 None。"""
    occ = np.zeros((H//g, W//g), np.uint8); P = []; r = np.random.default_rng(0)
    for c in C:
        u = (c['src']-c['o'])*c['dens']*scale; w, h = np.ceil((u.max(0)+2*pad)/g).astype(int)+1; m = ruv((u+pad)*2/g-.5, c['F'], np.zeros((len(u), 1), np.float32), h*2, w*2, .4)[1] >= 0; m = ndi.binary_dilation(m, np.ones((3, 3)), iterations=max(1, int(round(pad*2/g*.5)))); m = m[:h*2, :w*2].reshape(h, 2, w, 2).any((1, 3)); P.append((u, m))
    out = [None]*len(C); hint = {}
    for i in sorted(range(len(C)), key=lambda i: (-max(P[i][1].shape), -P[i][1].sum())):
        u, m = P[i]; best = None
        for f in (0, 1):
            q = m[::-1, ::-1] if f else m; y, x = np.nonzero(q); o = r.permutation(len(y)); a = _find(occ, y[o], x[o], *q.shape, 0)
            if a[0] >= 0 and (best is None or a[0]+q.shape[0] < best[0]): best = (a[0]+q.shape[0], f, a, q)
        if best is None: return None
        _, f, (y, x), q = best; occ[y:y+q.shape[0], x:x+q.shape[1]] |= q; size = np.array(m.shape[::-1])*g; z = u+pad; out[i] = (bool(f), size, np.array([x, y])*g, (size-z if f else z)+np.array([x, y])*g)
    return out
def fit(C, W, H, lo=1.8, hi=3.2, it=5, pad=3):
    best = None
    for _ in range(it):
        s = (lo+hi)/2; t = time.time(); o = pack(C, W, H, s, pad=pad); print(f'  试 {s:.2f}', '放得下' if o else '放不下', f'{time.time()-t:.1f}s', flush=True)
        if o: lo, best = s, o
        else: hi = s
    return lo, best
def where(c, sc, P, q):
    """块里的平面坐标 → 整张图上的像素。"""
    f, size, at, _ = P; z = (q-c['o'])*c['dens']*sc+PAD; return (size-z if f else z)+at
if __name__ == '__main__':
    from multiprocessing import Pool
    from collections import Counter
    t = time.time(); M = parts.get(); J = [(n, m, mt) for n, (m, mt) in M.items() if mt != 'glass']; J.sort(key=lambda j: -len(j[1].F))
    with Pool(4) as P: R = P.map(job, J, chunksize=1); C = P.map(fix, [c for r in P.map(shatter, [c for r in R for c in r], chunksize=16) for c in r], chunksize=16)
    nf = sum(len(c['F'])+sum(len(x[0])//3 for x in c['x']) for c in C); print(len(J), '件', len(C), '块', nf, '面，原来', sum(len(j[1].F) for j in J), f'{time.time()-t:.0f}s', flush=True); k = Counter(c['name'].split('_')[0] for c in C); print(k.most_common(8))
    A = lambda q: np.abs((q[:, 1, 0]-q[:, 0, 0])*(q[:, 2, 1]-q[:, 0, 1])-(q[:, 2, 0]-q[:, 0, 0])*(q[:, 1, 1]-q[:, 0, 1])).sum()/2; g = Counter()
    for c in C: g[c['name'].split('_')[0]] += A(c['src'][c['F']])*c['dens']**2
    print({a: int(b) for a, b in g.most_common(14)}, int(sum(g.values()))); sc, P = fit(C, S, S)
    for c, p in zip(C, P): c['at'] = p[-1]; c['xat'] = [where(c, sc, p, x[2]) for x in c['x']]
    print(f'每单位 {sc:.2f} 像素  占满 {sum(A(c["at"][c["F"]]) for c in C)/S/S:.0%}  {time.time()-t:.0f}s'); pickle.dump(dict(C=C, scale=sc), open(OUT, 'wb'), 4)
