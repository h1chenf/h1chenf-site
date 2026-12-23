"""拼贴图：把每片画布上的块排进一张图，重新取样，世界方向的法线换成切线方向的。
  python atlas.py 整身 [边长]      整个人共用一套贴图（遮挡按拼在一起时算）
  python atlas.py 单片 [名字…]     每块壳各一套（遮挡只算自己），最大 2048
结果在 pack/ 下：<名>.npz 是网格，<名>_底色.jpg 等是贴图。"""
import os, sys
if __name__ == '__main__' and sys.argv[1:2] == ['单片']: os.environ['NUMBA_NUM_THREADS'] = '1'
import numpy as np, pickle, cv2, time, numba as nb
from scipy import ndimage as ndi
import raster, scene, noise
from shell import unit
from paint import loops, srgb8, ss, TEX
from ao import OUT as AO
PK = os.environ.get('HB_PACK', '/home/user/work/hb/pack/'); os.makedirs(PK+'单片', exist_ok=True)
DENS = {'out': 1., 'in': .5, 'rim': .83}; PART = {'黑影身子': .30, '战裤': .70, '右靴底': .6, '左靴底': .6, '颈缠带': .8, '右手套壳': 1.15, '左手套壳': 1.15, '面罩': 1.25}
def cut(m, k):
    """按面的分组拆开，每组自己一份顶点。"""
    F = m['F']; key = F.astype(np.int64)+k[:, None].astype(np.int64)*len(m['V']); u, i = np.unique(key, return_inverse=True); v = u % len(m['V']); return dict(V=m['V'][v], N=m['N'][v], uv=m['uv'][v], F=i.reshape(-1, 3))
def charts(names):
    """每张画布的网格拆成一块块。uv 仍是画布像素。"""
    C = []; PL = []
    for n in names:
        d = pickle.load(open(TEX+n+'.pkl', 'rb')); A = pickle.load(open(AO+n+'.pkl', 'rb'))
        for p, a in zip(d['planes'], A):
            m = p['mesh']
            if p['kind'] == 'rim' and d['kind'] != 'solid': m = cut(m, np.floor(m['uv'][m['F']][..., 0].min(1)/(110*p['tpu'])).astype(int))      # 断口的长带切成一截截
            lb = loops(m['F'], len(m['V'])); lf = lb[m['F'][:, 0]]; PL.append((p, a)); s = DENS[p['kind']]*PART.get(n, 1.)
            for c in np.unique(lf): f = m['F'][lf == c]; i, r = np.unique(f, return_inverse=True); C.append(dict(name=n, kind=p['kind'], plane=len(PL)-1, V=m['V'][i], N=m['N'][i], src=m['uv'][i].astype(np.float64), F=r.reshape(-1, 3), tpu=p['tpu'], dens=s))
    return C, PL
@nb.njit(cache=True, fastmath=True)
def _drop(sky, bot, top, H):
    """俄罗斯方块：找一个横向位置，落下去顶最低、底下空得最少。"""
    W = len(sky); w = len(bot); best = 1e18; bx = -1; by = 0
    for x in range(W-w+1):
        y = 0
        for c in range(w):
            if top[c] > 0 and sky[x+c]-bot[c] > y: y = sky[x+c]-bot[c]
        if y+H > best: continue
        waste = 0; t = 0
        for c in range(w):
            if top[c] > 0: waste += y+bot[c]-sky[x+c]; t = max(t, y+top[c])
        s = t+.9*waste/w
        if s < best: best = s; bx = x; by = y
    return best, bx, by
def pack(C, W, H, scale, g=4, pad=5):
    """按 scale（每单位多少像素）排进宽 W 的图。返回 (用掉的高, 每块的 x, y, 是否倒过来)。"""
    sky = np.zeros(W//g, np.int64); P = []
    for c in C:
        u = (c['src']-c['src'].min(0))/c['tpu']*c['dens']*scale; w, h = np.ceil((u.max(0)+2*pad)/g).astype(int)+1; m = raster.uv((u+pad)/g-.5, c['F'], np.zeros((len(u), 1), np.float32), h, w, .6)[1] >= 0; m = ndi.binary_dilation(m, np.ones((3, 3)), iterations=int(np.ceil(pad/g*.6))); any_ = m.any(0); b = np.where(any_, m.argmax(0), 0); t = np.where(any_, h-m[::-1].argmax(0), 0); P.append((u, w, h, b, t))
    out = [None]*len(C); order = sorted(range(len(C)), key=lambda i: (-P[i][2], -P[i][1])); used = 0
    for i in order:
        u, w, h, b, t = P[i]
        if w > len(sky): return 10**9, None
        r = _drop(sky, b.astype(np.int64), t.astype(np.int64), h); b2 = np.where(t > 0, h-t, 0)[::-1]; t2 = np.where(t > 0, h-b, 0)[::-1]; r2 = _drop(sky, b2.astype(np.int64), t2.astype(np.int64), h) if C[i]['kind'] != 'thread' else (1e18, 0, 0); f = r2[0] < r[0]-1e-9; _, x, y = r2 if f else r; tt = t2 if f else t
        for k in range(w):
            if tt[k] > 0: sky[x+k] = y+tt[k]
        used = max(used, int(sky.max())); size = np.array([w, h])*g; q = u+pad; q = size-q if f else q; out[i] = q+np.array([x, y])*g
    return used*g, out
def fit(C, W, H, top=6., it=9, **k):
    """最密能排到多少。"""
    lo, hi = .3, top; h, o = pack(C, W, H, hi, **k)
    if h <= H: return hi, o
    best = None
    for _ in range(it):
        s = (lo+hi)/2; h, o = pack(C, W, H, s, **k)
        if h <= H: lo, best = s, o
        else: hi = s
    return lo, best
def thread_chart():
    """一小块线的贴图：两股拧着的黑线。所有针脚共用。"""
    w, h = 96, 24; return dict(name='线', kind='thread', plane=-1, V=np.zeros((4, 3)), N=np.zeros((4, 3))+[0, 0, 1.], src=np.array([[0, 0], [w, 0], [w, h], [0, h]], float), F=np.array([[0, 1, 2], [0, 2, 3]]), tpu=6., dens=1.4)
def thread_tex(h, w):
    y, x = np.mgrid[0:h, 0:w]; u, v = (x+.5)/w, (y+.5)/h; ph = (u*9+v*2) % 1; a = np.minimum(ph, 1-ph)*2; H = np.sqrt(np.clip(a, 0, 1)); n = noise.fbm(x.astype(np.float32), y.astype(np.float32)*3, 9., 5, 3); alb = np.array([.020, .0195, .020])*(.55+.75*H+.25*n)[..., None]; k = .9; hh = H*k; gx, gy = np.gradient(hh, axis=1), np.gradient(hh, axis=0); N = unit(np.stack([-gx, gy, np.ones_like(gx)], -1)); return np.clip(alb, .003, 1), N, np.full((h, w), .78)
def tangents(V, F, uv, N):
    """每个点的切线，和 Blender/glTF 用的 MikkTSpace 一致：直接让 Blender 算。"""
    import bpy
    me = bpy.data.meshes.new('t'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(len(F)*3); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, len(F)*3, 3, dtype=np.int32)); me.update(calc_edges=True)
    u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', uv[F.ravel()].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); me.calc_tangents(uvmap='UV'); t = np.empty(len(F)*9, np.float32); b = np.empty(len(F)*3, np.float32); me.loops.foreach_get('tangent', t); me.loops.foreach_get('bitangent_sign', b); t = t.reshape(-1, 3); k = F.ravel(); T = np.stack([np.bincount(k, t[:, c], len(V)) for c in range(3)], 1); S = np.bincount(k, b, len(V)); bpy.data.meshes.remove(me); return unit(T+1e-9), np.where(S >= 0, 1., -1.)
def build(names, size, fn, ver, top=6., g=4, pad=5, threads=(), q=95):
    """names 的所有块排进 size=(W,H)，出网格和贴图。ver：1 拼在一起的遮挡，2 只算自己的。"""
    t0 = time.time(); W, H = size; C, PL = charts(names); TH = pickle.load(open(scene.CACHE+'threads.pkl', 'rb')); th = [k for k in TH if k in threads or k in names]
    if th: C.append(thread_chart())
    sc, P = fit(C, W, H, top, g=g, pad=pad); V, N, F, UV, pc, kd = [], [], [], [], [], []; o = 0
    for i, c in enumerate(C):
        c['uv'] = P[i]
        if c['kind'] == 'thread': continue
        V.append(c['V']); N.append(c['N']); F.append(c['F']+o); UV.append(P[i]); o += len(c['V']); pc += [c['name']]*len(c['F']); kd += [c['kind']]*len(c['F'])
    if th:
        a = P[-1]; org, eu, ev = a[0], a[1]-a[0], a[3]-a[0]
        for k in th: m = TH[k]; z = m['uv']*[.94, .90]+[.03, .05]; V.append(m['V']); N.append(m['N']); F.append(m['F']+o); UV.append(org+z[:, :1]*eu+z[:, 1:]*ev); o += len(m['V']); pc += [k]*len(m['F']); kd += ['thread']*len(m['F'])
    V, N, F, UV = np.vstack(V).astype(np.float64), unit(np.vstack(N).astype(np.float64)), np.vstack(F), np.vstack(UV); uv = np.stack([UV[:, 0]/W, 1-UV[:, 1]/H], 1); T, S = tangents(V, F, uv, N)
    alb = np.zeros((H, W, 3), np.float32); nor = np.zeros((H, W, 3), np.float32); orm = np.zeros((H, W, 3), np.float32); ck = np.zeros((H, W), np.float32); hit = np.zeros((H, W), bool); cache = {}; o = 0
    for i, c in enumerate(C):
        u = c['uv']; x0, y0 = np.floor(u.min(0)).astype(int)-1; x1, y1 = np.ceil(u.max(0)).astype(int)+2; w, h = x1-x0, y1-y0; R = (slice(max(y0, 0), min(y1, H)), slice(max(x0, 0), min(x1, W))); r_ = (slice(R[0].start-y0, R[0].stop-y0), slice(R[1].start-x0, R[1].stop-x0))
        if c['kind'] == 'thread': a, n, rg = thread_tex(h, w); alb[R], nor[R] = a[r_], n[r_]; orm[R] = np.stack([np.ones_like(rg), rg, 0*rg], -1)[r_]; hit[R] = True; continue
        n_ = len(c['V']); at = np.hstack([c['src'], N[o:o+n_], T[o:o+n_], S[o:o+n_, None]]); o += n_; I, t = raster.uv(u-[x0, y0]-.5, c['F'], at, h, w, .02); m = np.zeros_like(t, bool); m[r_] = t[r_] >= 0; m &= t >= 0; I = I[m]; p, A = PL[c['plane']]; f = max(1, int(round(c['tpu']/(c['dens']*sc)))); ky = c['plane']
        if ky not in cache:      # 先缩到差不多大再取，免得漏掉细裂纹
            ok = p['ok']; hh, ww = (ok.shape[0]+f-1)//f*f, (ok.shape[1]+f-1)//f*f; pd = lambda X: np.pad(X, ((0, hh-ok.shape[0]), (0, ww-ok.shape[1]))+((0, 0),)*(X.ndim-2), mode='edge'); rs = lambda X: cv2.resize(X, (ww//f, hh//f), interpolation=cv2.INTER_AREA) if f > 1 else X; cache.clear(); cache[ky] = (rs((pd(p['alb']).astype(np.float32)/255.)**2.2), rs(pd(p['N']).astype(np.float32)/127.), rs(np.stack([pd(p['rough']), pd(p['crack'])], -1).astype(np.float32)/255.))
        a, nn, rc = cache[ky]; X, Y = (I[:, 0]+.5)/f-.5, (I[:, 1]+.5)/f-.5; sa, sn, sr = raster.sample(a, X, Y), raster.sample(nn, X, Y), raster.sample(rc, X, Y); fa = A[0]; ao_ = raster.sample(A[ver].astype(np.float32)/255., (I[:, 0]+.5)/fa-.5, (I[:, 1]+.5)/fa-.5)
        Nn, Tt, sg = I[:, 2:5], I[:, 5:8], np.sign(I[:, 8:9]); Nn = unit(Nn); Tt = unit(Tt-(Tt*Nn).sum(1, keepdims=True)*Nn); Bb = np.cross(Nn, Tt)*sg; sn = unit(sn); z = (sn*Nn).sum(1); nt = np.stack([(sn*Tt).sum(1), (sn*Bb).sum(1), np.maximum(z, .08)], 1); yy, xx = np.nonzero(m); yy, xx = yy+y0, xx+x0; alb[yy, xx] = sa; nor[yy, xx] = unit(nt); orm[yy, xx] = np.stack([ao_, sr[:, 0], 0*ao_], 1); ck[yy, xx] = sr[:, 1]; hit[yy, xx] = True
    d, (iy, ix) = ndi.distance_transform_edt(~hit, return_indices=True); far = d > 24; wr = lambda k, X, fill, **kw: (X.__setitem__(far, fill), cv2.imwrite(f'{fn}_{k}', X[..., ::-1] if X.ndim == 3 else X, [cv2.IMWRITE_JPEG_QUALITY, q, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if k.endswith('jpg') else [cv2.IMWRITE_PNG_COMPRESSION, 6]))
    wr('底色.jpg', srgb8(alb)[iy, ix], (110, 108, 105)); wr('法线.jpg', ((nor*.5+.5)*255+.5).astype(np.uint8)[iy, ix], (128, 128, 255)); wr('遮挡粗糙金属.jpg', (np.clip(orm, 0, 1)*255+.5).astype(np.uint8)[iy, ix], (255, 180, 0)); wr('裂纹遮罩.png', (np.clip(ck, 0, 1)*255+.5).astype(np.uint8)[iy, ix], 0)
    np.savez_compressed(fn+'.npz', V=V.astype(np.float32), N=N.astype(np.float32), F=F.astype(np.int32), UV=uv.astype(np.float32), piece=np.array(pc), kind=np.array(kd), size=np.array(size), tpu=sc); print(f'{os.path.basename(fn)}  {W}x{H}  每单位 {sc:.2f} 像素  占满 {hit.mean():.0%}  {len(C)} 块  {len(F)} 面  {time.time()-t0:.0f}s', flush=True)
def single(n):
    C, _ = charts([n]); TH = pickle.load(open(scene.CACHE+'threads.pkl', 'rb')); C = C+([thread_chart()] if n in TH else []); best = None
    for sz in ((512, 512), (1024, 512), (512, 1024), (1024, 1024), (2048, 1024), (1024, 2048), (2048, 2048)):
        s, o = fit(C, *sz, it=6, g=2 if max(sz) <= 1024 else 4, pad=4)
        if o is not None and s >= 4.6: best = sz; break
    build([n], best or (2048, 2048), PK+'单片/'+n, 2, g=2 if best and max(best) <= 1024 else 4, pad=4)
def safe(n):
    try: single(n)
    except Exception: import traceback; print('!!', n, traceback.format_exc()[-900:], flush=True)
if __name__ == '__main__':
    if sys.argv[1] == '整身': S = int((sys.argv[2:] or [4096])[0]); build(scene.names(), (S, S), PK+'整身', 1, threads=[k for k in pickle.load(open(scene.CACHE+'threads.pkl', 'rb'))])
    else:
        a = sys.argv[2:] or scene.names()
        if len(a) == 1: safe(a[0])
        else:
            from multiprocessing import get_context
            with get_context('spawn').Pool(4) as P: P.map(safe, sorted(a, key=lambda n: -os.path.getsize(TEX+n+'.pkl')), chunksize=1)
