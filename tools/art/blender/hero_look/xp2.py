from xpbd import *
from xpbd import frame, vnormal, tris, edges
def run(body, bT, cl, armv=None, wind=None, nsub=10, iters=6, g=9.81, keep=None, floor=.006, knn=3, rad=.05, seed=0):
    """body (格,点,3)、bT 三角；cl: dict(name, fr 每格跟着骨头走的位置, F, pin, mass kg/m², stretch, comp, bend, gap, slack, drag, visc)。wind(f)→(3,) 米/秒"""
    out = {}; nf = len(body); bn = []
    for f in range(nf): N = np.zeros((len(body[f]), 3)); A = np.zeros(len(body[f])); vnormal(np.ascontiguousarray(body[f], np.float64), bT, N, A); bn.append(N)
    trees = [cKDTree(b) for b in body]; core = None if armv is None else np.flatnonzero(~armv); tcore = None if armv is None else [cKDTree(b[core]) for b in body]
    for c in cl:
        fr = np.asarray(c['fr'], np.float64); F = c['F']; T = tris(F); E, D, B = edges(F); R = np.asarray(c.get('rest', fr[0]), float); ln = lambda P: np.linalg.norm(R[P[:, 1]]-R[P[:, 0]], axis=1) if len(P) else np.zeros(0); sl = 1+np.asarray(c.get('slack', 0.), float); se = (lambda P: sl if sl.ndim == 0 else (sl[P[:, 0]]+sl[P[:, 1]])/2 if len(P) else np.zeros(0))
        C_ = np.vstack([E, D, B]).astype(np.int64); L = np.r_[ln(E)*se(E), ln(D)*se(D), ln(B)*se(B)]; k1, k2, k3 = c.get('stretch', .95), c.get('shear', .35), c.get('bend', .06); cp = c.get('comp', .6); K = np.vstack([np.tile([k1, k1*cp], (len(E), 1)), np.tile([k2, k2*cp], (len(D), 1)), np.tile([c.get('bmax', .3), k3], (len(B), 1))]); o = np.random.default_rng(1).permutation(len(C_)); C_, L, K = C_[o], L[o], K[o]
        pin = np.asarray(c['pin'], float); w = np.where(pin >= .999, 0., 1.); goal = np.where(pin >= .999, 1., pin*.25); n = len(pin); N = np.zeros((n, 3)); A = np.zeros(n); x = fr[0].copy(); v = np.zeros_like(x); vnormal(x, T, N, A); mass = A*c.get('mass', .3)+1e-6; gap = np.broadcast_to(np.asarray(c.get('gap', .006), float), (n,)).copy(); res = []
        for f in range(nf):
            a, b = max(f-1, 0), f; j = trees[b].query(x, k=knn)[1]
            if tcore is not None and 'sleeve' in c: q_ = ~c['sleeve']; j[q_] = core[tcore[b].query(x[q_], k=knn)[1]]
            W = np.zeros(3) if wind is None else np.asarray(wind(f), float)
            frame(x, v, w, fr[a], fr[b], goal, C_, L, K, T, body[a][j], body[b][j], bn[a][j], bn[b][j], gap, rad, nsub, iters, g, W, c.get('drag', 1.0), c.get('visc', .02), c.get('fric', .5), floor, N, A, mass)
            if f < c.get('calm', 0): v *= .04      # 头几格先把压进身子的布慢慢顶出来，别弹飞
            if keep is None or f in keep: res.append(x.copy())
        out[c['name']] = np.array(res)
    return out
