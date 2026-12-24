"""直接按游戏里用的面数搭的参数面：一圈圈的筒子、两面都有厚度的布、小刺。一格就是一个四边形。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
def quads(nv, nu, closed):
    """(行, 列) 网格的四边形。closed：列方向首尾相接。"""
    i, j = np.mgrid[0:nv-1, 0:nu if closed else nu-1]; a = i*nu+j; b = i*nu+(j+1) % nu; return np.stack([a, b, b+nu, a+nu], -1).reshape(-1, 4).astype(np.int32)
def face_out(V, Q, C):
    """让法线朝离开 C（每个面一个里心，或整块一个）的方向。"""
    a, b, c, d = (V[Q[:, i]] for i in range(4)); n = np.cross(c-a, d-b); m = (a+b+c+d)/4; return Q if ((m-C)*n).sum(1).mean() > 0 else Q[:, ::-1]
def table(rows, r):
    """按行插值一张表；rows 第一列是行。单调三次，不过冲。"""
    from scipy.interpolate import PchipInterpolator
    R = np.array(sorted(rows), float); return PchipInterpolator(R[:, 0], R[:, 1:], axis=0, extrapolate=True)(np.clip(r, R[0, 0], R[-1, 0]))
def tube(rows, lev, nu, gz, e=2.2, edge=None, lip=(), a0=0., follow=False):
    """横着一圈圈的筒：rows=(行, x左, x右, y前, y后)，lev 是取哪些行；edge(角)=下沿各处多垂多少。lip=[(往里收几, 往上缩几)…] 是下口翻进去的里子。返回 (圈, 列, 3) 的点。"""
    a = a0+np.arange(nu)*2*np.pi/nu; lev = np.asarray(lev, float); L0, L1 = lev[0], lev[-1]; dz = np.zeros(nu) if edge is None else edge(a); out = []
    q = 2/e; cx, sx = np.sign(np.cos(a))*np.abs(np.cos(a))**q, np.sign(np.sin(a))*np.abs(np.sin(a))**q
    def ring(r, t, ins=0.):
        T = table(rows, r+dz*t).T if follow else table(rows, r); xc, yc = (T[0]+T[1])/2, (T[2]+T[3])/2; return np.stack([xc+(T[1]-T[0]-2*ins)/2*cx, yc+(T[3]-T[2]-2*ins)/2*sx, gz-(r+dz*t)], 1)
    for r in lev: t = np.clip((r-L0)/(L1-L0), 0, 1); out.append(ring(r, t**2))
    for i, u in lip: out.append(ring(L1-u, 1., i))      # 里子顺着筒子往回翻，不是直着往上，斜的筒子才不会戳出来
    return np.stack(out)
def wob(seed, amp, ks=(2, 3, 5, 8), cusp=0.):
    """一圈不规则的起伏；cusp 让往下的地方更尖。"""
    rg = np.random.default_rng(seed); ph = rg.uniform(0, 6.28, len(ks)); w = rg.uniform(.6, 1., len(ks))/np.arange(1, len(ks)+1)**.35
    def f(a): v = sum(wi*np.sin(k*a+p) for k, p, wi in zip(ks, ph, w))/w.sum()*1.5; return amp*(v+cusp*np.maximum(v, 0)**2)
    return f
def spike(R, d, T, L, w, n=4, seg=4, bend=.25, flat=.7):
    """一根小刺：从 R 沿 d 出去，往 T 那边弯；n 边、seg 节。返回 V, Q。"""
    d, T = unit(np.asarray(d, float)), unit(np.asarray(T, float)); u = np.linspace(0, 1, seg+1); X = R+d*(u*L)[:, None]+T*(bend*L*u**2)[:, None]; tn = tangents(X); A = unit(np.cross(tn, T)); B = np.cross(tn, A); a = np.arange(n)*2*np.pi/n+np.pi/4; r = w*(1-u)**.8+.06
    V = (X[:, None]+(A[:, None]*np.cos(a)[None, :, None]+B[:, None]*np.sin(a)[None, :, None]*flat)*r[:, None, None]).reshape(-1, 3); Q = quads(seg+1, n, True); return V, face_out(V, Q, np.repeat((X[:-1]+X[1:])/2, n, 0))
def sheet(P, th):
    """布：P (行, 列, 3) 是外面那层，里面那层往里 th，四边缝上。返回 V, Q, 每点在 (行,列) 的位置, 是不是里面。"""
    nv, nu = P.shape[:2]; Q = quads(nv, nu, False); V = P.reshape(-1, 3); N = normals(V, Q); n = nv*nu; tt = np.broadcast_to(np.asarray(th, float), (nv, nu)).reshape(-1, 1); V2 = np.vstack([V, V-N*tt]); b = np.r_[np.arange(nu), np.arange(1, nv)*nu+nu-1, (nv-1)*nu+np.arange(nu-2, -1, -1), np.arange(nv-2, 0, -1)*nu]; c = np.roll(b, -1); R = np.stack([b, b+n, c+n, c], 1); i, j = np.divmod(np.arange(n), nu)
    return V2, np.vstack([Q, Q[:, [0, 3, 2, 1]]+n, R]).astype(np.int32), np.tile(np.stack([i, j], 1), (2, 1)), np.repeat([0, 1], n)
def flip(V, Q): W = np.array(V, float); W[:, 0] *= -1; return W, Q[:, [0, 3, 2, 1]].copy()      # 对角线不换，两层布才不会互相戳
def fan(V, Q, ring, up=True):
    """把一圈边口封上（往中心收成一片）。ring 是这圈的点号，顺着走。"""
    c = len(V); V = np.vstack([V, V[ring].mean(0)]); n = len(ring); h = [[ring[i], ring[(i+1) % n], ring[(i+2) % n], c] for i in range(0, n, 2)]; h = np.array(h, np.int32); return V, np.vstack([Q, h if up else h[:, ::-1]]).astype(np.int32)
def roof(V, Q, n):
    """把第一圈（头 n 个点）封成顶，面朝上。"""
    m = len(Q); V, Q = fan(V, Q, np.arange(n)); a, b, c, d = (V[Q[m:, i]] for i in range(4)); up = np.cross(c-a, d-b)[:, 2].sum() > 0; Q[m:] = Q[m:] if up else Q[m:, ::-1].copy(); return V, Q
def clip(V, Q, k):
    """沿 k=0 把网格切开，留 k<=0 的那半；切口的点正落在线上。返回三角（用四点数组存，末两点相同）。"""
    T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); V = np.asarray(V, float); V, out, E = list(V), [], {}
    def cut(a, b):
        q = (min(a, b), max(a, b))
        if q not in E: t = k[a]/(k[a]-k[b]); E[q] = len(V); V.append(np.asarray(V[a])*(1-t)+np.asarray(V[b])*t)
        return E[q]
    s = k[T] <= 0; al = s.all(1); out = [T[al]]; ex = []
    for t, m in zip(T[~al & s.any(1)], s[~al & s.any(1)]):
        i = int(np.flatnonzero(m)[0]) if m.sum() == 1 else int(np.flatnonzero(~m)[0]); a, b, c = t[i], t[(i+1) % 3], t[(i+2) % 3]
        if m.sum() == 1: ex.append([a, cut(a, b), cut(a, c)])
        else: p, q = cut(a, b), cut(a, c); ex += [[p, b, c], [p, c, q]]
    T = np.vstack(out+([np.array(ex)] if ex else [])).astype(np.int32); V = np.array(V); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; u, inv = np.unique(T, return_inverse=True); T = inv.reshape(-1, 3).astype(np.int32); return V[u], np.c_[T, T[:, 2]]
def shell(V, Q, a, b):
    """有边的壳：外层沿法线抬 a、里层抬 b，开口的边缝起来。"""
    N = normals(V, Q); n = len(V); T = Q if (Q[:, 2] != Q[:, 3]).any() else Q; E = {}
    for q in T.tolist():
        q = q[:3] if q[2] == q[3] else q
        for i in range(len(q)): u, v = q[i], q[(i+1) % len(q)]; E[(u, v)] = E.get((u, v), 0)+1
    R = [[u, u+n, v+n, v] for (u, v) in E if (v, u) not in E]; return np.vstack([V+N*a, V+N*b]), np.vstack([T, T[:, [0, 3, 2, 1]]+n if not (T[:, 2] == T[:, 3]).any() else np.c_[T[:, 0], T[:, 2], T[:, 1], T[:, 1]]+n, np.array(R, np.int32)]).astype(np.int32), np.repeat([0, 1], n)
