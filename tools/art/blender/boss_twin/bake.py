"""展 UV、烘贴图。bake.py w|m [边长]   先有 build.py 存下来的细模和轻模。
每个贴图像素找到它在细模上的位置，问一遍 shade()：底色、法线、粗糙、黑裂口（男：缝线）；遮挡另算，摆和拖尾挡不挡腿只算一小半，免得走起来腿上还留着死影子。
左右成对的共用一块贴图，布的里子占的地方小。"""
import sys, time, os, pickle, numpy as np, cv2
from sdfkit import *
from low import to_mesh
from refs import W as HOME
W = HOME+'pack/'; os.makedirs(W, exist_ok=True)
SCALE = dict(head=1.25, mask=1.35, hand=1.25, hair=.8, curl=1.35, tog=1.3, flap=.9, core=.55, shard=.9)      # 哪些件的贴图给密一点
def pieces(p):
    """一件拆成 [(哪些面, 缩放, 是不是里子)]：布的外面、里子、边分开展。"""
    k = SCALE.get(p['kind'], 1.); F = p['F']; ins = p['ins']
    if ins is None: return [(np.arange(len(F)), k, 0.)]
    s = ins[F].sum(1); return [(np.flatnonzero(m), k*q, l) for m, q, l in ((s == 0, 1., 0.), ((s > 0) & (s < 3), .7, 0.), (s == 3, .42, 1.)) if m.any()]
def unwrap(L, size):
    """返回每件的新网格：V、N、F、UV、lin、at（新点是原来哪个点）。"""
    import xatlas
    at = xatlas.Atlas(); job = []
    for i, p in enumerate(L):
        if p['mir']: continue
        for f, k, l in pieces(p): u, r = np.unique(p['F'][f], return_inverse=True); at.add_mesh((p['V'][u]*k).astype(np.float32), r.reshape(-1, 3).astype(np.uint32), p['N'][u].astype(np.float32)); job.append((i, u, l))
    co = xatlas.ChartOptions(); co.max_iterations = 2; co.max_cost = 3.; co.normal_deviation_weight = 1.2; po = xatlas.PackOptions(); po.resolution = size; po.padding = 9; po.bilinear = True; po.create_image = False; at.generate(co, po); print('块', at.chart_count, '利用率', round(float(np.max(at.utilization)), 3), at.width, at.height)
    new = {}
    for j, (i, u, l) in enumerate(job): vm, f, uv = at[j]; new.setdefault(i, []).append((u[vm], f.astype(np.int32), uv, l))
    out = []; idx = {p['name']: i for i, p in enumerate(L)}
    for i, p in enumerate(L):
        a = []; F = []; U = []; ln = []; o = 0
        for v, f, uv, l in new[idx[p['mir']] if p['mir'] else i]: a.append(v); F.append((f[:, [0, 2, 1]] if p['mir'] else f)+o); U.append(uv); ln.append(np.full(len(v), l, np.float32)); o += len(v)
        a = np.concatenate(a); out.append(dict(name=p['name'], kind=p['kind'], grp=p['grp'], mir=p['mir'], V=p['V'][a], N=p['N'][a], F=np.vstack(F), UV=np.vstack(U).astype(np.float32), lin=np.concatenate(ln), at=a, src=p['src'], own=p['own'][a] if p.get('own') is not None else None))
    return out
def tangents_of(V, F, uv, N):
    """让 Blender 算切线（和 glTF、Godot 用的是一套），返回 (x,y,z,正负)。"""
    import bpy
    me = to_mesh(V, F, 't'); u = me.uv_layers.new(name='UV'); u.data.foreach_set('uv', uv[F.ravel()].astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N.astype(np.float32)); me.calc_tangents(uvmap='UV'); t = np.empty(len(F)*9, np.float32); b = np.empty(len(F)*3, np.float32); me.loops.foreach_get('tangent', t); me.loops.foreach_get('bitangent_sign', b); t = t.reshape(-1, 3); k = F.ravel(); T = np.stack([np.bincount(k, t[:, c], len(V)) for c in range(3)]+[np.where(np.bincount(k, b, len(V)) >= 0, 1., -1.)], 1); T[:, :3] = unit(T[:, :3]+1e-9); bpy.data.meshes.remove(me); return T.astype(np.float32)
def cat(P):
    V, F, N, U, I, o = [], [], [], [], [], 0
    for i, p in enumerate(P): V.append(p['V']); F.append(p['F']+o); N.append(p['N']); U.append(p['UV']); I.append(np.full(len(p['F']), i)); o += len(p['V'])
    return np.vstack(V), np.vstack(F), np.vstack(N), np.vstack(U), np.concatenate(I)
def raster_uv(uv, F, size): return Shot(np.stack([uv[:, 0]*size, 0*uv[:, 0], uv[:, 1]*size], 1), np.c_[F, F[:, 2]].astype(np.int32), W=size, H=size, cx=size/2, cz=size/2, scale=1., ss=1)
def dense(src, P, N):
    """贴图像素 → 细模上的位置和法线。"""
    from scipy.spatial import cKDTree
    D, M, _ = src; d, i = cKDTree(D).query(P, k=5, workers=2); ag = np.einsum('ijk,ik->ij', M[i], N); w = np.exp(-(d/(d[:, :1]+.35))**2)*np.clip(ag-.1, 0, 1)+1e-8/(1+d); w = (w/w.sum(1, keepdims=True)).astype(np.float32); return np.einsum('ij,ijk->ik', w, D[i]), unit(np.einsum('ij,ijk->ik', w, M[i]))
def fill(X, hit, size, bg, pad=14):
    from scipy import ndimage as ndi
    im = np.empty((size, size)+X.shape[1:], np.float32); im[:] = np.asarray(bg, np.float32); im[hit] = X; d, ix = ndi.distance_transform_edt(~hit, return_indices=True); m = (d > 0) & (d < pad); im[m] = im[ix[0][m], ix[1][m]]; return im
def save(name, im, q=93):
    from PIL import Image
    Image.fromarray((np.clip(im, 0, 1)*255+.5).astype(np.uint8)).save(W+name+('.png' if q is None else '.jpg'), **({} if q is None else dict(quality=q, subsampling=0)))
CLOTHS = ('skirt', 'tail', 'flap', 'horn')
def main(who, size=4096):
    t0 = time.time(); say = lambda *a: print(who, round(time.time()-t0, 1), *a, flush=True); parts = pickle.load(open(W+who+'_细.pkl', 'rb')); L = pickle.load(open(W+who+'_轻.pkl', 'rb'))
    if who == 'w': import white as c
    else: import black as c
    P = unwrap(L, size); say('展开'); pt = c.painter(parts); say('照图'); U = [p for p in P if not p['mir']]; V, F, N, uv, I = cat(U); T = tangents_of(V, F, uv, N); s = raster_uv(uv, F, size); pid = I[s.T[s.hit]//2]; n = len(pid); say('像素', n); lin = np.concatenate([p['lin'] for p in U]); C = np.zeros((n, 3), np.float32); M = np.zeros((n, 3), np.float32); K = np.zeros(n, np.float32); R = np.zeros(n, np.float32); nl = np.zeros((n, 3), np.float32); tl = np.zeros((n, 4), np.float32)
    for i, p in enumerate(U):
        J = np.flatnonzero(pid == i)
        for j in np.array_split(J, max(1, len(J)//700000)):
            ix, b = s.i[j], s.b[j].astype(np.float32); at = lambda A: (A[ix]*(b[..., None] if A.ndim > 1 else b)).sum(1); q = at(V).astype(np.float32); m = unit(at(N)).astype(np.float32); nl[j] = m; tl[j] = at(T); l = at(lin)
            if p['src'] is not None: q, m = dense(p['src'], q, m)
            C[j], M[j], K[j], R[j] = c.shade(q, m, p['kind'], pt, **({'lin': (l > .5).astype(np.float32)} if p['kind'] in ('skirt', 'tail', 'lapel', 'collar', 'flap', 'mask') else {}))
    say('上色'); t = unit(tl[:, :3]-(tl[:, :3]*nl).sum(1, keepdims=True)*nl); bt = np.cross(nl, t)*np.sign(tl[:, 3:]); nt = unit(np.stack([(M*t).sum(1), (M*bt).sum(1), np.clip((M*nl).sum(1), .08, 1)], 1)); hit = s.hit
    save(f'{who}_底色', fill(C, hit, size, C.mean(0))); save(f'{who}_法线', fill(nt*.5+.5, hit, size, (.5, .5, 1)), 95); say('存底色法线')
    h = size//2; s2 = raster_uv(uv, F, h); p2 = I[s2.T[s2.hit]//2]; Q2 = s2.attr(V).astype(np.float32); n2 = unit(s2.attr(N)).astype(np.float32); aV, aF, aN, _, aI = cat(P); cl = np.array([p['kind'] in CLOTHS for p in P])[aI]; X = np.vstack([aV, Q2+n2*.25]).astype(np.float32); Y = np.vstack([aN, n2]).astype(np.float32); f4 = lambda f: np.c_[f, f[:, 2]].astype(np.int32); A1 = ao(X, f4(aF), Y, 72, 1300)[len(aV):]; A0 = ao(X, f4(aF[~cl]), Y, 72, 1300)[len(aV):]; own = np.array([p['kind'] in CLOTHS for p in U])[p2]; A = .25+.75*np.where(own, A1, A0*.72+A1*.28); say('遮挡', A.min(), A.mean())
    a = fill(A[:, None], s2.hit, h, 1.)[..., 0]; a = cv2.GaussianBlur(a, (0, 0), 1.1); l2 = s2.attr(lin[:, None].astype(np.float32))[:, 0] > .5
    if l2.any():      # 里子展开以后块又小又碎，在贴图上糊会把隔壁块的明暗串过来，改成在空间里找近处的点来匀
        from scipy.spatial import cKDTree
        j = np.flatnonzero(l2); d, i = cKDTree(Q2[j]).query(Q2[j], k=36, workers=3); w = np.exp(-(d/3.)**2)*(np.einsum('ijk,ik->ij', n2[j][i], n2[j]) > .3)+1e-9; A[j] = (w*A[j][i]).sum(1)/w.sum(1); a = np.where(fill(l2[:, None].astype(np.float32), s2.hit, h, 0.)[..., 0] > .5, fill(A[:, None], s2.hit, h, 1.)[..., 0], a)
    r = cv2.resize(fill(R[:, None], hit, size, .5)[..., 0], (h, h), interpolation=cv2.INTER_AREA); save(f'{who}_遮挡粗糙金属', np.stack([a, r, np.zeros_like(a)], -1), 92); k = cv2.resize(fill(K[:, None], hit, size, 0.)[..., 0], (h, h), interpolation=cv2.INTER_AREA); save(f'{who}_{"裂口" if who == "w" else "缝线"}遮罩', k, None); pickle.dump([{k_: v for k_, v in p.items() if k_ != 'src'} for p in P], open(W+who+'_成.pkl', 'wb')); say('好了', sum(len(p['F']) for p in P), '面')
if __name__ == '__main__': main(sys.argv[1], *(int(a) for a in sys.argv[2:3]))
