"""布：披风、前襟、胯布、褶布、头巾的布点，按重力、惯性、空气推着走，被身子、胳膊、腿、地面挡住（一格动作细分 8 小步）。
simulate() 从垂蜡檐羽那套 boss2/anim/cloth.py（分支 claude/project-thread-r4xnr7）搬来；Cloth 接到这具骨架上：吃一帧全身姿势，算出布骨的位置和朝向。"""
import numpy as np, numba as nb
@nb.njit(cache=True, fastmath=True)
def simulate(p, q, w, tgt0, tgt1, stf, e, el, ew, si, sw, caps0, caps1, capm, out, fric, nsub, dt, g, drag, wind, iters, floor):
    """p 现在位置, q 上一小步位置, w 逆质量, tgt 目标形状（跟着头胸胯走的静止位置）, stf 往目标形状回多少, e 边, el 长, ew 硬度, si sw 挡不挡得住就看这些点（每个点是四个布点按比例合的：布点自己、边的中间、格子中心）, out 这块布该待在身子哪一边（撞上了偏着往那边推，免得从腿中间漏过去）"""
    n = p.shape[0]
    for s in range(nsub):
        u = (s+1)/nsub
        for i in range(n):
            t0 = tgt0[i]*(1-u)+tgt1[i]*u
            if w[i] == 0.0: q[i] = p[i]; p[i] = t0; continue
            v = p[i]-q[i]-wind*dt; sp = np.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])/dt; k = max(0.0, 1.0-drag[i]*dt*(1.0+0.35*sp)); q[i] = p[i]; p[i] = p[i]+v*k+wind*dt; p[i, 2] -= g*dt*dt; p[i] += (t0-p[i])*stf[i]
        for it in range(iters):
            for c in range(e.shape[0]):
                a, b = e[c, 0], e[c, 1]; d = p[b]-p[a]; L = np.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; ws = w[a]+w[b]
                if ws == 0: continue
                k = ew[c]
                if L < el[c]: k = k*0.35      # 布可以打皱，不可以拉长
                m = d*((L-el[c])/L*k/ws); p[a] += m*w[a]; p[b] -= m*w[b]
            for i in range(si.shape[0]):
                den = 0.0
                for k in range(4): den += sw[i, k]*sw[i, k]*w[si[i, k]]
                if den < 1e-9: continue
                for c in range(caps0.shape[0]):
                    if not capm[i, c] > 0: continue
                    x = p[si[i, 0]]*sw[i, 0]+p[si[i, 1]]*sw[i, 1]+p[si[i, 2]]*sw[i, 2]+p[si[i, 3]]*sw[i, 3]
                    A = caps0[c, :3]*(1-u)+caps1[c, :3]*u; B = caps0[c, 3:6]*(1-u)+caps1[c, 3:6]*u; ab = B-A; L2 = ab[0]*ab[0]+ab[1]*ab[1]+ab[2]*ab[2]+1e-9; t = ((x[0]-A[0])*ab[0]+(x[1]-A[1])*ab[1]+(x[2]-A[2])*ab[2])/L2; t = min(1.0, max(0.0, t)); cc = A+ab*t; dd = x-cc; D = np.sqrt(dd[0]*dd[0]+dd[1]*dd[1]+dd[2]*dd[2])+1e-9; r = (caps1[c, 6]+(caps1[c, 7]-caps1[c, 6])*t)*capm[i, c]
                    if D < r:
                        dd = dd/D+out[si[i, 0]]; dd = dd/(np.sqrt(dd[0]*dd[0]+dd[1]*dd[1]+dd[2]*dd[2])+1e-9); m = cc+dd*r-x
                        for k in range(4):
                            a = si[i, k]; f = sw[i, k]*w[a]/den
                            if f > 0: p[a] += m*f; q[a] += (p[a]-q[a])*fric*sw[i, k]
            for i in range(n):
                if w[i] > 0 and p[i, 2] < floor[i]: p[i, 2] = floor[i]; q[i, 0] += (p[i, 0]-q[i, 0])*0.25; q[i, 1] += (p[i, 1]-q[i, 1])*0.25
    return p, q
# 每块布：从上往下每一行往静止形状回多少（1 = 钉住），横向拉得多紧，空气阻力，被谁挡（t 大腿 s 小腿 n 膝盖 u 大臂 e 胳膊肘 f 小臂 b 躯干 k 脚）
SPEC = {'cape': ([1, 1, .10, .02, .007, .003, .0016, .0011, .0009], [.9, .9, .85, .8, .7, .6, .5, .4, .3], 1.4, 'tsnuefbk'), 'tabard': ([1, 1, .12, .05, .025, .014, .009, .006, .004], [.9, .9, .85, .8, .8, .75, .7, .65, .6], 1.1, 'ts'), 'cowl': ([1, .5, .22], [.9, .8, .6], 1.2, 'b'),
        'skirt_R': ([1, .5, .08, .03, .016, .010, .006], [.9, .8, .8, .7, .65, .6, .5], 1.1, 'ts'), 'skirt_L': ([1, .5, .08, .03, .016, .010, .006], [.9, .8, .8, .7, .65, .6, .5], 1.1, 'ts'), 'mantle_R': ([1, 1, .10, .04, .02, .012], [.9, .9, .85, .85, .8, .8], 1.3, 'ub'), 'mantle_L': ([1, 1, .10, .04, .02, .012], [.9, .9, .85, .85, .8, .8], 1.3, 'ub')}
RIDE = np.array([0, .35, .55, .75, .85, .92])[:, None]*np.array([.1, .6, 1., .75, .3])      # 肩上的褶布：每一行、每一列（胸花 → 肩外侧 → 背后）跟大臂走几成，剩下的跟胸口
def ride(r, h, R):
    """布不自己动的时候该在哪：跟着挂它的那块甲走；肩上的褶布搭在胳膊上，胳膊抬它也抬。"""
    from pose import part
    n0 = r.nb; I = np.arange(n0, len(r.names)); a = I.copy()
    while (a >= n0).any(): a = np.where(a >= n0, r.par[a], a)
    h_ = h[a]+np.einsum('nij,nj->ni', R[a], r.H[I]-r.H[a]); R_ = R[a].copy()
    for s in 'RL':
        u, c = r.i['uarm_'+s], r.i['chest']; g = r.grid['mantle_'+s]
        for j in range(1, g.shape[0]):
            for q in range(g.shape[1]): k = g[j, q]; W = part(R[c], R[u], RIDE[j, q]); h_[k-n0] = h[u]+W@(r.H[k]-r.H[u]); R_[k-n0] = W
    return h_, R_
class Cloth:
    def __init__(self, rig):
        self.r = rig; self.g = {k: rig.grid[k] for k in SPEC}; self.ids = np.concatenate([g.ravel() for g in self.g.values()]); self.n = len(self.ids); loc = {b: k for k, b in enumerate(self.ids)}; self.loc = {k: np.vectorize(loc.get)(g) for k, g in self.g.items()}; self.rest = rig.H[self.ids].copy(); self.par = np.concatenate([np.full(g.size, rig.par[g[0, 0]]) for g in self.g.values()]); self.w = np.ones(self.n); self.stf = np.zeros(self.n); self.drag = np.ones(self.n); self.floor = np.full(self.n, .012); e, ew, bend = [], [], []
        def add(a, b, k, far=False): e.append((a, b)); ew.append(k); bend.append(far)
        for k, (stf, side, drag, _) in SPEC.items():
            g = self.loc[k]; a, b = g.shape; self.drag[g] = drag
            for j in range(a):
                self.stf[g[j]] = stf[j]; self.w[g[j]] = 0. if stf[j] == 1 else 1.
                for q in range(b):
                    if j+1 < a: add(g[j, q], g[j+1, q], 1.)
                    if j+2 < a: add(g[j, q], g[j+2, q], .25 if k == 'cape' else .05, True)
                    if q+1 < b:
                        add(g[j, q], g[j, q+1], side[j])
                        if j+1 < a: add(g[j, q], g[j+1, q+1], side[j]*.35); add(g[j, q+1], g[j+1, q], side[j]*.35)
        self.e = np.array(e); self.el = np.linalg.norm(self.rest[self.e[:, 0]]-self.rest[self.e[:, 1]], axis=1); self.ew, self.bend = np.array(ew, float), np.array(bend); C = []
        for s in 'LR': C += [(f'thigh_{s}', f'shin_{s}', .195, .190, 't'), (f'shin_{s}', f'foot_{s}', .190, .130, 's'), (f'shin_{s}', f'shin_{s}', .30, .30, 'n'), (f'foot_{s}', f'toe_{s}', .11, .08, 'k'), (f'uarm_{s}', f'farm_{s}', .165, .165, 'u'), (f'farm_{s}', f'farm_{s}', .22, .22, 'e'), (f'farm_{s}', f'hand_{s}', .170, .235, 'f')]
        C += [('hips', 'spine', .30, .30, 'b'), ('spine', 'chest', .29, .30, 'b'), ('chest', 'neck', .30, .24, 'b')]; self.C = C; h = rig.H; self.si, self.sw, self.capm = [], [], []
        for k, g in self.loc.items():
            a, b = g.shape; X = [((j, q),)*4 for j in range(a) for q in range(b)]+[((j, q), (j+1, q))*2 for j in range(a-1) for q in range(b)]+[((j, q), (j, q+1))*2 for j in range(a) for q in range(b-1)]+[((j, q), (j+1, q), (j, q+1), (j+1, q+1)) for j in range(a-1) for q in range(b-1)]
            for x in X:
                I = np.array([g[y] for y in x]); u = len(set(x)); I, W = (I, np.full(4, .25)) if u == 4 else (I, np.r_[.5, .5, 0, 0]) if u == 2 else (I, np.r_[1., 0, 0, 0]); P = W@self.rest[I]; m = np.zeros(len(C)); self.si.append(I); self.sw.append(W); self.capm.append(m)
                for c, (a_, b_, ra, rb, w_) in enumerate(C):
                    if w_ not in SPEC[k][3] or k[-2:] in ('_L', '_R') and a_[-2:] in ('_L', '_R') and k[-1] != a_[-1]: continue
                    A, B_ = h[rig.i[a_]], h[rig.i[b_]]; ab = B_-A; t = np.clip((P-A)@ab/max(ab@ab, 1e-9), 0, 1); m[c] = min(1., max(np.linalg.norm(P-A-ab*t)/(ra+(rb-ra)*t), .35))      # 静止时本来就贴在里面的点，挡的时候让到刚好贴着，不然一开始就被顶飞
        self.si, self.sw, self.capm = np.array(self.si), np.array(self.sw), np.array(self.capm)
        self.out = np.zeros((self.n, 3))
        for k, v in (('cape', (-1.5, 0, 0)), ('tabard', (1.5, 0, 0)), ('skirt_R', (0, -1.2, 0)), ('skirt_L', (0, 1.2, 0))): self.out[self.loc[k]] = v
        self.p = None
    def tgt(self, h, R): return ride(self.r, h, R)[0][self.ids-self.r.nb]
    def caps(self, h): i = self.r.i; return np.array([[*h[i[a]], *h[i[b]], ra, rb] for a, b, ra, rb, _ in self.C])
    def step(self, h, R, nsub=8, iters=6, g=9.8, drag=1., wind=(0., 0., 0.), stiff=1., dt=1/60):
        t, c = self.tgt(h, R), self.caps(h)
        if self.p is None: self.p, self.q, self.t0, self.c0 = t.copy(), t.copy(), t, c
        self.p, self.q = simulate(self.p, self.q, self.w, self.t0, t, self.stf*stiff/(nsub/4), self.e, self.el, np.where(self.bend, self.ew*stiff*stiff, self.ew), self.si, self.sw, self.c0, c, self.capm, np.einsum('nij,nj->ni', R[self.par], self.out), .25, nsub, dt/nsub, g, self.drag*drag, np.array(wind, float), iters, self.floor); self.t0, self.c0 = t, c; self.write(h, R)
    def write(self, h, R):
        """布点位置 → 布骨头的头和朝向（往下的方向 + 往旁边的方向）。"""
        h[self.ids] = self.p
        for k, g in self.loc.items():
            Pn, Pr = self.p[g], self.rest[g]; P0 = R[self.par[g[0, 0]]]
            def fr(Q):
                dn = np.empty_like(Q); dn[:-1] = Q[1:]-Q[:-1]; dn[-1] = dn[-2]; dn[1:-1] = Q[2:]-Q[:-2]; ac = np.empty_like(Q); ac[:, 1:-1] = Q[:, 2:]-Q[:, :-2]; ac[:, 0] = Q[:, 1]-Q[:, 0]; ac[:, -1] = Q[:, -1]-Q[:, -2]; dn = dn/np.maximum(np.linalg.norm(dn, axis=-1, keepdims=True), 1e-9); ac = ac-dn*(ac*dn).sum(-1, keepdims=True); ac = ac/np.maximum(np.linalg.norm(ac, axis=-1, keepdims=True), 1e-9); return np.stack([dn, ac, np.cross(dn, ac)], -1)
            Q = fr(Pn)@np.swapaxes(fr(Pr), -1, -2); Q[0] = P0; R[self.ids[g]] = Q
