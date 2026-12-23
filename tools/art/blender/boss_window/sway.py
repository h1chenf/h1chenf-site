"""布：披风、前襟、胯布、褶布、头巾的布点，按重力、惯性、空气推着走，被身子、胳膊、腿、地面挡住（一格动作细分 8 小步）。
simulate() 从垂蜡檐羽那套 boss2/anim/cloth.py（分支 claude/project-thread-r4xnr7）搬来；Cloth 接到这具骨架上：吃一帧全身姿势，算出布骨的位置和朝向。"""
import numpy as np, numba as nb
@nb.njit(cache=True, fastmath=True)
def simulate(p, q, w, tgt0, tgt1, stf, e, el, ew, si, sw, pad, caps0, caps1, capm, out, lat, legs, sh0, sh1, slab, side, fric, nsub, dt, g, drag, wind, iters, floor):
    """p 现在位置, q 上一小步位置, w 逆质量, tgt 目标形状（跟着头胸胯走的静止位置）, stf 往目标形状回多少, e 边, el 长, ew 硬度, si sw 挡不挡得住就看这些点（每个点是四个布点按比例合的，见 net）, pad 这个点附近的褶子往里凹多深（要多让开这么多）, out 这块布该待在身子哪一边（陷得深了才偏着往那边推，免得从腿中间漏过去；刚碰着的只往外顶，不然会一下一下把布搓上去）, lat legs 前襟碰着左腿往右让、碰着右腿往左让, sh0 sh1 大盾的握把和三个方向, slab 盾板的厚薄大小, side 每个点现在在盾的哪一面（从盾边上绕过来时定，绕出去才能换；布不许从盾里钻过去）"""
    nc = caps0.shape[0]; A = np.empty((nc, 3)); V = np.empty((nc, 3)); L2 = np.empty(nc); S = np.empty((4, 3)); x = np.empty(3); m = np.empty(3); v = np.empty(3)
    def push(i, den):      # 把第 i 个挡的点挪 m：分给它那四个布点，再蹭掉一点速度
        for k in range(4):
            a = si[i, k]; f = sw[i, k]*w[a]/den
            if f > 0:
                for d in range(3): p[a, d] += m[d]*f; q[a, d] += (p[a, d]-q[a, d])*fric*sw[i, k]
    for s in range(nsub):
        u = (s+1)/nsub; S[:] = sh0*(1-u)+sh1*u
        for c in range(nc):
            for d in range(3): A[c, d] = caps0[c, d]*(1-u)+caps1[c, d]*u; V[c, d] = caps0[c, 3+d]*(1-u)+caps1[c, 3+d]*u-A[c, d]
            L2[c] = V[c, 0]**2+V[c, 1]**2+V[c, 2]**2+1e-9
        for i in range(p.shape[0]):
            if w[i] == 0.0:
                for d in range(3): q[i, d] = p[i, d]; p[i, d] = tgt0[i, d]*(1-u)+tgt1[i, d]*u
                continue
            for d in range(3): v[d] = p[i, d]-q[i, d]-wind[d]*dt
            k = max(0.0, 1.0-drag[i]*dt*(1.0+0.35*np.sqrt(v[0]**2+v[1]**2+v[2]**2)/dt))
            for d in range(3): q[i, d] = p[i, d]; z = p[i, d]+v[d]*k+wind[d]*dt-(g*dt*dt if d == 2 else 0.0); p[i, d] = z+(tgt0[i, d]*(1-u)+tgt1[i, d]*u-z)*stf[i]
        for it in range(iters):
            for c in range(e.shape[0]):
                a, b = e[c, 0], e[c, 1]; ws = w[a]+w[b]
                if ws == 0: continue
                for d in range(3): v[d] = p[b, d]-p[a, d]
                L = np.sqrt(v[0]**2+v[1]**2+v[2]**2)+1e-9; k = ew[c]*(0.35 if L < el[c] else 1.0)*(L-el[c])/L/ws      # 布可以打皱，不可以拉长
                for d in range(3): p[a, d] += v[d]*k*w[a]; p[b, d] -= v[d]*k*w[b]
            for i in range(si.shape[0]):
                den = 0.0
                for k in range(4): den += sw[i, k]*sw[i, k]*w[si[i, k]]
                if den < 1e-9: continue
                for d in range(3): x[d] = p[si[i, 0], d]*sw[i, 0]+p[si[i, 1], d]*sw[i, 1]+p[si[i, 2], d]*sw[i, 2]+p[si[i, 3], d]*sw[i, 3]
                for c in range(nc):
                    if not capm[i, c] > 0: continue
                    t = min(1.0, max(0.0, ((x[0]-A[c, 0])*V[c, 0]+(x[1]-A[c, 1])*V[c, 1]+(x[2]-A[c, 2])*V[c, 2])/L2[c])); r = (caps1[c, 6]+(caps1[c, 7]-caps1[c, 6])*t+pad[i])*capm[i, c]
                    for d in range(3): v[d] = x[d]-A[c, d]-V[c, d]*t
                    D = np.sqrt(v[0]**2+v[1]**2+v[2]**2)+1e-9
                    if D >= r: continue
                    o = si[i, 0]; k = 0.0; f = max(0.0, 1.0-1.6*D/r); z = max(f, 0.3)*legs[c]; l = 1e-18
                    for d in range(3): m[d] = out[o, d]*f+lat[o, d]*z; k += m[d]*V[c, d]/L2[c]
                    for d in range(3): m[d] += v[d]/D-V[c, d]*k; l += m[d]**2
                    for d in range(3): m[d] = m[d]*r/np.sqrt(l)-v[d]
                    push(i, den)
                    for d in range(3): x[d] += m[d]
                lx = ly = lz = 0.0
                for d in range(3): z = x[d]-S[0, d]; lx += z*S[1, d]; ly += z*S[2, d]; lz += z*S[3, d]
                if ly < slab[2] or ly > slab[3] or lz < slab[4] or lz > slab[5]: side[i] = 0; continue
                if side[i] == 0: side[i] = 1 if lx > slab[1]+0.06 else -1
                z = min(0.0, slab[0]-lx) if side[i] < 0 else max(0.0, slab[1]-lx)
                if z == 0.0: continue
                for d in range(3): m[d] = S[1, d]*z
                push(i, den)
            for i in range(p.shape[0]):
                if w[i] > 0 and p[i, 2] < floor[i]: p[i, 2] = floor[i]; q[i, 0] += (p[i, 0]-q[i, 0])*0.25; q[i, 1] += (p[i, 1]-q[i, 1])*0.25
    return p, q
# 每块布：从上往下每一行往静止形状回多少（1 = 钉住），横向拉得多紧，空气阻力，被谁挡（t 大腿 s 小腿 n 膝盖 p 胯 u 大臂 e 胳膊肘 f 小臂 b 躯干 k 脚 l 枪杆）
SPEC = {'cape': ([1, 1, .10, .02, .007, .003, .0016, .0011, .0009], [.9, .9, .85, .8, .7, .6, .5, .4, .3], 1.4, 'tsnuefbkl'), 'tabard': ([1, 1, .12, .05, .022, .011, .007, .005, .0035], [.9, .9, .85, .8, .8, .75, .7, .65, .6], 1.1, 'tsnkp'), 'cowl': ([1, .5, .22], [.9, .8, .6], 1.2, 'b'),
        'skirt_R': ([1, .5, .08, .03, .016, .010, .006], [.9, .8, .8, .7, .65, .6, .5], 1.1, 'tsnk'), 'skirt_L': ([1, .5, .08, .03, .016, .010, .006], [.9, .8, .8, .7, .65, .6, .5], 1.1, 'tsnk'), 'mantle_R': ([1, 1, .10, .04, .02, .012], [.9, .9, .85, .85, .8, .8], 1.3, 'ub'), 'mantle_L': ([1, 1, .10, .04, .02, .012], [.9, .9, .85, .85, .8, .8], 1.3, 'ub')}
FOLD = dict(cape=.12, taba=.012, skir=.02, mant=.05, cowl=.05)      # 竖着弯折有多硬：前襟和胯布要能搭在膝盖上往下折，别像块板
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
OUT = dict(cape=(-1.5, 0, 0), tabard=(1.5, 0, 0), skirt_R=(0, -1.2, 0), skirt_L=(0, 1.2, 0))      # 这块布该待在身子哪一边
LAT = (0, -1.5, 0)      # 前襟碰着抬起来的左大腿往右让，右大腿反过来
SLAB = np.array([.055, .245, -.37, .37, -2.15, 1.55])      # 盾板离握把：背面、正面（往前为正）、左右、上下
def net(g, X):
    """一块布上拿来挡的点：布点自己，再加每一格里头隔十几厘米一个。只查布点不够，披风下摆两个布点隔六十厘米，一条腿能从当中漏过去。返回 (哪四个布点, 各占多少, 第几行第几列)。"""
    a, b = g.shape; n = lambda u, v: np.linalg.norm(X[u]-X[v]); o = [((g[j, q],)*4, (1., 0, 0, 0), (j, q)) for j in range(a) for q in range(b)]
    for j in range(a-1):
        for q in range(b-1):
            A, B, C, D = g[j, q], g[j, q+1], g[j+1, q], g[j+1, q+1]; nu, nv = int(np.ceil(max(n(A, B), n(C, D))/.13)), int(np.ceil(max(n(A, C), n(B, D))/.15))
            o += [((A, B, C, D), ((1-u)*(1-v), u*(1-v), (1-u)*v, u*v), (j+v, q+u)) for v in (np.arange(nv)+.5)/nv for u in (np.arange(nu)+.5)/nu]
    return [np.array(x) for x in zip(*o)]
def deep(r, g, at, way):
    """褶子从布骨那张光面往 way 那边凹多深：每个挡的点取它跟前一圈里最深的。"""
    a, b = g.shape; n = g[0, 0]; m = np.isin(r.wi[:, 0], g) & np.isin(r.wi[:, 3], g); wi, ww = r.wi[m]-n, r.ww[m]; u = np.stack([wi[:, 0]//b+ww[:, 2]+ww[:, 3], wi[:, 0] % b+ww[:, 1]+ww[:, 3]], 1); d = (r.P[m]-(r.H[r.wi[m]]*ww[..., None]).sum(1))@way
    from scipy.spatial import cKDTree
    k = cKDTree(u).query_ball_point(at, .5); return np.array([max(0., d[i].max()) if len(i) else 0. for i in k])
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
                    if j+2 < a: add(g[j, q], g[j+2, q], FOLD[k[:4]], True)
                    if q+1 < b:
                        add(g[j, q], g[j, q+1], side[j])
                        if j+1 < a: add(g[j, q], g[j+1, q+1], side[j]*.35); add(g[j, q+1], g[j+1, q], side[j]*.35)
        self.e = np.array(e); self.el = np.linalg.norm(self.rest[self.e[:, 0]]-self.rest[self.e[:, 1]], axis=1); self.ew, self.bend = np.array(ew, float), np.array(bend); C = []
        for s in 'LR': he = (rig.foot[s]['heel']-rig.at('foot_'+s))*.62; th = (rig.at('shin_'+s)-rig.at('thigh_'+s))*.14; C += [(f'shin_{s}', f'thigh_{s}', .172, .172, 't', th), (f'shin_{s}', f'foot_{s}', .205, .110, 's', 0), (f'shin_{s}', f'shin_{s}', .225, .225, 'n', 0), (f'foot_{s}', f'toe_{s}', .11, .08, 'k', 0), (f'foot_{s}', f'foot_{s}', .105, .10, 'k', he), (f'toe_{s}', f'toe_{s}', .085, .045, 'k', (rig.foot[s]['tip']-rig.foot[s]['ball'])*.85), (f'uarm_{s}', f'farm_{s}', .165, .165, 'u', 0), (f'farm_{s}', f'farm_{s}', .22, .22, 'e', 0), (f'farm_{s}', f'hand_{s}', .170, .235, 'f', 0)]      # 从哪根骨头到哪根骨头（最后一个是另一头再偏多少：脚后跟），两头多粗
        C += [('lance', 'lance', .045, .045, 'l', np.array([0, 0, -2.4])), ('thigh_R', 'thigh_L', .165, .165, 'p', 0), ('hips', 'spine', .30, .30, 'b', 0), ('spine', 'chest', .29, .30, 'b', 0), ('chest', 'neck', .30, .24, 'b', 0)]; self.C = C; h = rig.H; self.si, self.sw, self.pad, self.capm = [], [], [], []
        for k, g in self.loc.items():
            I, W, at = net(g, self.rest); way = OUT.get(k); pad = deep(rig, rig.grid[k], at, -np.array(way)/np.linalg.norm(way)) if way else np.zeros(len(I)); P = np.einsum('nk,nkj->nj', W, self.rest[I]); m = np.zeros((len(I), len(C)))
            for c, (a_, b_, ra, rb, w_, of) in enumerate(C):
                if w_ not in SPEC[k][3] or k[-2:] in ('_L', '_R') and a_[-2:] in ('_L', '_R') and k[-1] != a_[-1]: continue
                A, B_ = h[rig.i[a_]], h[rig.i[b_]]+of; ab = B_-A; t = np.clip((P-A)@ab/max(ab@ab, 1e-9), 0, 1); z = np.linalg.norm(P-A-ab*t[:, None], axis=1)/(ra+(rb-ra)*t+pad); m[:, c] = np.where(z > .8, 1., np.maximum(z, .35))      # 静止时本来就贴在里头的点，挡的时候让到那么近就行，不然一开始就被顶飞；差得不多的照样顶出来
            self.si.append(I); self.sw.append(W); self.pad.append(pad); self.capm.append(m)
        self.si, self.sw, self.pad, self.capm = (np.concatenate(x) for x in (self.si, self.sw, self.pad, self.capm))
        self.out = np.zeros((self.n, 3))
        for k, v in OUT.items(): self.out[self.loc[k]] = v
        self.lat = np.zeros((self.n, 3)); self.lat[self.loc['tabard']] = LAT; self.up = [(k, rig.i[b], rig.i[a], 1. if a[-1] == 'L' else -1.) for k, (a, b, _, _, w, _) in enumerate(C) if w == 't']
        self.p = None; self.side = np.zeros(len(self.si), np.int64)
    def tgt(self, h, R): return ride(self.r, h, R)[0][self.ids-self.r.nb]
    def shield(self, h, R): k = self.r.i['shield']; return np.vstack([h[k], R[k].T])
    def caps(self, h, R): i = self.r.i; return np.array([[*h[i[a]], *(h[i[b]]+R[i[b]]@(of*np.ones(3))), ra, rb] for a, b, ra, rb, _, of in self.C])
    def lift(self, h):
        """大腿抬过三十度才让前襟往两腿当中让，抬得越平让得越多；站着的时候不让，不然夹在胯和大腿当中会一直抖。"""
        o = np.zeros(len(self.C))
        for k, a, b, s in self.up: v = h[b]-h[a]; o[k] = s*np.clip((np.hypot(v[0], v[1])/np.linalg.norm(v)-.5)/.3, 0, 1)
        return o
    def step(self, h, R, nsub=10, iters=8, g=9.8, drag=1., wind=(0., 0., 0.), stiff=1., dt=1/60):
        t, c, sh = self.tgt(h, R), self.caps(h, R), self.shield(h, R)
        if self.p is None: self.p, self.q, self.t0, self.c0, self.sh0 = t.copy(), t.copy(), t, c, sh
        self.p, self.q = simulate(self.p, self.q, self.w, self.t0, t, self.stf*stiff/(nsub/4), self.e, self.el, np.where(self.bend, self.ew*stiff*stiff, self.ew), self.si, self.sw, self.pad, self.c0, c, self.capm, np.einsum('nij,nj->ni', R[self.par], self.out), np.einsum('nij,nj->ni', R[self.par], self.lat), self.lift(h), self.sh0, sh, SLAB, self.side, .10, nsub, dt/nsub, g, self.drag*drag, np.array(wind, float), iters, self.floor); self.t0, self.c0, self.sh0 = t, c, sh; self.write(h, R)
    def write(self, h, R):
        """布点位置 → 布骨头的头和朝向（往下的方向 + 往旁边的方向）。"""
        h[self.ids] = self.p
        for k, g in self.loc.items():
            Pn, Pr = self.p[g], self.rest[g]; P0 = R[self.par[g[0, 0]]]
            def fr(Q):
                dn = np.empty_like(Q); dn[:-1] = Q[1:]-Q[:-1]; dn[-1] = dn[-2]; dn[1:-1] = Q[2:]-Q[:-2]; ac = np.empty_like(Q); ac[:, 1:-1] = Q[:, 2:]-Q[:, :-2]; ac[:, 0] = Q[:, 1]-Q[:, 0]; ac[:, -1] = Q[:, -1]-Q[:, -2]; dn = dn/np.maximum(np.linalg.norm(dn, axis=-1, keepdims=True), 1e-9); ac = ac-dn*(ac*dn).sum(-1, keepdims=True); ac = ac/np.maximum(np.linalg.norm(ac, axis=-1, keepdims=True), 1e-9); return np.stack([dn, ac, np.cross(dn, ac)], -1)
            Q = fr(Pn)@np.swapaxes(fr(Pr), -1, -2); Q[0] = P0; R[self.ids[g]] = Q
