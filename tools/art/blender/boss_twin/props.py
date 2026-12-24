"""针剑和蜡线的成品：减面、展 UV、烘两套贴图。props.py [贴图边长]   约 20 秒。
剑两个人同一个模型、同一套 UV，换贴图就换人：他的暗银，她的瓷白。存成 pack/剑_成.pkl、剑_黑_*.jpg、剑_白_*.jpg，蜡线存成 pack/线_成.pkl。
剑的坐标：单位米，剑尖朝 -Z，原点在握把当中（手心的位置），刃口在 ±X，厚在 Y。"""
import sys, time, pickle, numpy as np
from sdfkit import *
from pm import *
import sword as S
from low import collapse, tri, tnormals
from bake import W, unwrap, tangents_of, raster_uv, dense, fill, save
GRIP = 150.      # 握把当中在图上哪一行
def strips(V, nv, nu):
    """剑身每条棱面各要各的点，棱才是利的。"""
    P = V.reshape(nv, nu, 3); Vs, Fs, Ns, o = [], [], [], 0
    for j in range(nu):
        A = np.stack([P[:, j], P[:, (j+1) % nu]], 1).reshape(-1, 3); q = quads(nv, 2, False); f = face_out(A, q, np.repeat(np.c_[np.zeros((nv-1, 2)), (P[:-1, 0, 2]+P[1:, 0, 2])/2], 1, 0)); Vs.append(A); Fs.append(tri(f)+o); Ns.append(normals(A, f)); o += len(A)
    return np.vstack(Vs), np.vstack(Fs), np.vstack(Ns)
def main(size=2048):
    t0 = time.time(); V, Q = S.blade(); v, f, n = strips(V, len(S.BL), 12); Vh, Qh = S.hilt().mesh(.7); Vh = smooth(Vh, Qh, 1, .5); hv, hf = collapse(Vh, tri(Qh), 3600)
    L = [dict(name='剑身', kind='blade', grp='剑', mir=None, V=v.astype(np.float32), F=f, N=n.astype(np.float32), ins=None, own=None, src=None), dict(name='剑柄', kind='hilt', grp='剑', mir=None, V=hv, F=hf, N=tnormals(hv, hf), ins=None, own=None, src=(Vh.astype(np.float32), normals(Vh, Qh).astype(np.float32), None))]
    P = unwrap(L, size); o = np.cumsum([0]+[len(p['V']) for p in P]); V = np.vstack([p['V'] for p in P]); F = np.vstack([p['F']+k for p, k in zip(P, o)]); N = np.vstack([p['N'] for p in P]); uv = np.vstack([p['UV'] for p in P]); I = np.concatenate([np.full(len(p['F']), i) for i, p in enumerate(P)]); T = tangents_of(V, F, uv, N); s = raster_uv(uv, F, size); pid = I[s.T[s.hit]//2]; ix, b = s.i, s.b.astype(np.float32); at = lambda A: (A[ix]*b[..., None]).sum(1); q = at(V).astype(np.float32); nl = unit(at(N)).astype(np.float32); tl = at(T); m = nl.copy(); j = pid == 1; q[j], m[j] = dense(P[1]['src'], q[j], m[j])
    a = ao(np.vstack([V, q+nl*.3]).astype(np.float32), np.c_[F, F[:, 2]].astype(np.int32), np.vstack([N, nl]).astype(np.float32), 64, 1100)[len(V):]; t = unit(tl[:, :3]-(tl[:, :3]*nl).sum(1, keepdims=True)*nl); bt = np.cross(nl, t)*np.sign(tl[:, 3:])
    for k, w in (('黑', False), ('白', True)): c, M, me, ro = S.shade(q, m, w); nt = unit(np.stack([(M*t).sum(1), (M*bt).sum(1), np.clip((M*nl).sum(1), .08, 1)], 1)); save(f'剑_{k}_底色', fill(c, s.hit, size, c.mean(0))); save(f'剑_{k}_法线', fill(nt*.5+.5, s.hit, size, (.5, .5, 1)), 95); save(f'剑_{k}_遮挡粗糙金属', fill(np.stack([.25+.75*a, ro, me], 1), s.hit, size, (1, .4, 0 if w else .85)), 92)
    X = (V-[0, 0, S.fz(GRIP)])*S.M; pickle.dump(dict(V=X.astype(np.float32), F=F.astype(np.int32), N=N.astype(np.float32), UV=uv, I=I), open(W+'剑_成.pkl', 'wb'))
    Vt, Qt, Tt = S.threads(); nb = 16; u = Tt*(nb-1); k = np.clip(u.astype(int), 0, nb-2); f_ = u-k; r = len(Vt)//5; ring = np.arange(len(Vt)) % 5; UV = np.stack([(np.arange(len(Vt))//(33*5)+(ring+.5)/5)/9, Tt], 1)      # 一米长，十六节骨头，挂哪儿都行
    pickle.dump(dict(V=(Vt*.001).astype(np.float32), F=tri(Qt), N=normals(Vt, Qt).astype(np.float32), UV=UV.astype(np.float32), wi=np.stack([k, k+1], 1).astype(np.int16), ww=np.stack([1-f_, f_], 1).astype(np.float32), nb=nb), open(W+'线_成.pkl', 'wb')); print('剑', len(F), '面，长', round(float(np.ptp(X[:, 2])), 3), '米；蜡线', len(tri(Qt)), '面', round(time.time()-t0, 1), '秒')
if __name__ == '__main__': main(*(int(a) for a in sys.argv[1:2]))
