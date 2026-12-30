"""粗模的衣服：从真人身子的体素里长出来。松的衣服照“从肩胛、胸口直着落下去”算，再用布的算法落一落。"""
import paths, numpy as np
import hk, mh
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from pm import clip
import scipy.sparse as sp
I = hk.I; J = lambda n: hk.REST[0][I[n]]; sm = lambda t: (lambda a: a*a*(3-2*a))(np.clip(t, 0, 1))
h = .006; LO = np.array([-.27, -.36, -.012]); DIM = np.array([100, 121, 305]); AX = [LO[k]+h*np.arange(DIM[k]) for k in range(3)]
GX, GY, GZ = np.meshgrid(*AX, indexing='ij', sparse=True)
def nrm(V, Q):
    a, b, c, d = [V[Q[:, k]] for k in range(4)]; f = np.cross(c-a, d-b); f = np.where((Q[:, 2] == Q[:, 3])[:, None], np.cross(b-a, c-a), f); n = np.zeros_like(V)
    for k in range(4): np.add.at(n, Q[:, k], f)
    return n/(np.linalg.norm(n, axis=1, keepdims=True)+1e-12)
class Body:
    def __init__(s, V, w, Q=None):
        s.V, s.w, s.Q = V, w, mh.BODY if Q is None else Q; g = lambda *n: s.w[:, [I[a] for a in n]].sum(1); s.arm = {q: g('uarm'+q, 'farm'+q, 'hand'+q) for q in ('_L', '_R')}; s.leg = {q: g('thigh'+q, 'shin'+q, 'foot'+q, 'toe'+q) for q in ('_L', '_R')}
        t = np.linspace(.125, .875, 4); u, v = np.meshgrid(t, t); u, v = u.ravel(), v.ravel(); B = np.stack([(1-u)*(1-v), u*(1-v), u*v, (1-u)*v], 1); q = s.Q; P = np.einsum('kc,ncd->nkd', B, V[q]).reshape(-1, 3); N0 = nrm(V, q); N = np.einsum('kc,ncd->nkd', B, N0[q]).reshape(-1, 3); fw = np.einsum('kc,nc->nk', B, np.where(s.arm['_L'][q] > .5, 1, 0)+np.where(s.arm['_R'][q] > .5, 2, 0)+np.where((s.leg['_L'][q] > .5) | (s.leg['_R'][q] > .5), 4, 0)+0.)
        lab = np.repeat(np.select([s.arm['_L'][q].mean(1) > .5, s.arm['_R'][q].mean(1) > .5, (s.leg['_L']+s.leg['_R'])[q].mean(1) > .5, s.w[:, I['head']][q].mean(1) > .5], [1, 2, 3, 4], 0), 16); G = np.stack(np.broadcast_arrays(GX, GY, GZ), -1).reshape(-1, 3); d, j = cKDTree(P).query(G, k=1, distance_upper_bound=.07, workers=-1); ok = j < len(P); D = np.full(len(G), .07); L = np.full(len(G), -1, np.int8); jj = j[ok]; sg = np.sign(((G[ok]-P[jj])*N[jj]).sum(1)); D[ok] = d[ok]*np.where(sg == 0, 1, sg); L[ok] = lab[jj]
        s.D = D.reshape(DIM); s.L = L.reshape(DIM); ins = ndi.binary_fill_holes(s.D < 0); s.D = np.where(ins & (s.D > 0), -s.D, s.D); s.ins = ins
    def part(s, *k): return s.ins & np.isin(s.L, k)
def sd(m, blur=1.2):
    """体素块 → 带正负的距离（米）"""
    d = ndi.distance_transform_edt(~m)-ndi.distance_transform_edt(m); return ndi.gaussian_filter((d-np.sign(d)*.5)*h, blur)
def smin(a, b, k): t = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-t)+a*t-k*t*(1-t)
def nets(F, step=1.5):
    """距离场 → 匀称的四边面（一格一个点）。step：一格是几个体素"""
    n = ((np.array(F.shape)-1)/step).astype(int); ax = [np.arange(k+1)*step for k in n]; g = np.meshgrid(*ax, indexing='ij'); f = ndi.map_coordinates(F, g, order=1, mode='nearest') if step != 1 else F; s = f < 0; cs = [f[i:f.shape[0]-1+i, j:f.shape[1]-1+j, k:f.shape[2]-1+k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]; ss = np.stack([c < 0 for c in cs]); mix = ss.any(0) & ~ss.all(0); idx = np.full(mix.shape, -1); idx[mix] = np.arange(mix.sum()); c = np.argwhere(mix); C8 = np.stack([q[mix] for q in cs], 1); co = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)], float); S = np.zeros((len(c), 3)); m = np.zeros(len(c))
    for a in range(8):
        for b in range(a+1, 8):
            if np.abs(co[a]-co[b]).sum() != 1: continue
            x = (C8[:, a] < 0) != (C8[:, b] < 0); t = C8[:, a]/(C8[:, a]-C8[:, b]+1e-20); S += np.where(x[:, None], co[a]+(co[b]-co[a])*t[:, None], 0); m += x
    P = (c+S/m[:, None])*step*h+LO; Qs = []
    for a in range(3):
        u, v = (a+1) % 3, (a+2) % 3; s0 = np.take(s, range(s.shape[a]-1), a); s1 = np.take(s, range(1, s.shape[a]), a); e = np.argwhere(s0 != s1); e = e[(e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < mix.shape[u]) & (e[:, v] < mix.shape[v])]; du, dv = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[v]; q = np.stack([idx[tuple((e-x).T)] for x in (du*0, du, du+dv, dv)], 1); fl = s0[tuple(e.T)]; q = np.where(fl[:, None], q, q[:, ::-1]); Qs.append(q[(q >= 0).all(1)])
    return P, np.vstack(Qs)
def adj(n, Q):
    E = np.vstack([Q[:, [k, (k+1) % 4]] for k in range(4)]); E = E[E[:, 0] != E[:, 1]]; E = np.unique(np.sort(E, 1), axis=0); A = sp.coo_matrix((np.ones(2*len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (n, n)).tocsr(); return sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(), 1))@A
def relax(P, Q, F=None, it=6, off=0.):
    """点沿着面匀开，再贴回距离场"""
    A = adj(len(P), Q)
    for _ in range(it):
        N = nrm(P, Q); d = A@P-P; P = P+.6*(d-(d*N).sum(1, keepdims=True)*N*.7)
        if F is not None: P = P-N*(ndi.map_coordinates(F, ((P-LO)/h).T, order=1)-off)[:, None]*.8
    return P
def weights(P, B, Q=None, only=None, it=6, k=8):
    V, w = B.V, B.w
    if only is not None: V, w = V[only], w[only]
    d, j = cKDTree(V).query(P, k=k); a = 1/(d+.004)**2; a /= a.sum(1, keepdims=True); W = np.einsum('nk,nkb->nb', a, w[j])
    if Q is not None and it: A = adj(len(P), Q); 
    for _ in range(it if Q is not None else 0): W = .5*W+.5*(A@W)
    i = np.argsort(-W, 1)[:, :4]; v = np.take_along_axis(W, i, 1); return i, v/v.sum(1, keepdims=True)
def along(P, a, b): d = b-a; return (P-a)@d/(d@d)
def armt(P, s): a, b, c = J('uarm'+s), J('farm'+s), J('hand'+s); u, v = along(P, a, b), along(P, b, c); return np.where((u < 1) & (v < .02), u, 1+np.maximum(v, 0))
def shell(V, Q, t=.003):
    """给布一点厚度，边缝起来"""
    N = nrm(V, Q); n = len(V); E = {}
    for q in Q.tolist():
        q = q[:3] if q[2] == q[3] else q
        for i in range(len(q)): E[(q[i], q[(i+1) % len(q)])] = 1
    R = [[v, u, u+n, v+n] for (u, v) in E if (v, u) not in E]; Qi = np.where((Q[:, 2] == Q[:, 3])[:, None], Q[:, [0, 2, 1, 1]], Q[:, ::-1])+n; return np.vstack([V+N*t/2, V-N*t/2]), np.vstack([Q, Qi, np.array(R, int).reshape(-1, 4)])
