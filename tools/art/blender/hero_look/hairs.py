"""短头发：厚一点，有点乱，一绺一绺的，后颈留一点。照真人头皮长出来。"""
from cloth import *
def hl(x):
    """发际线多高：额头、鬓角、耳朵上头、耳后到后颈（x 是头转正时的前后）"""
    e = .015; return np.interp(x-e, [-.10, -.075, -.050, -.030, -.016, -.004, .010, .022, .034, .050, .075, .095, .11], [1.522, 1.524, 1.534, 1.560, 1.612, 1.636, 1.636, 1.610, 1.612, 1.655, 1.676, 1.684, 1.690])
def grow(B, n=9000, clumps=170, seed=4, style='short', m=12):
    rg = np.random.default_rng(seed); V, w, Q = B.V, B.w, B.Q; hd = w[:, I['head']] > .3; q = Q[hd[Q].all(1)]; C = V[q].mean(1); ear = (np.abs(C[:, 1]) > .072) & (np.abs(C[:, 0]-.015) < .026) & (C[:, 2] < 1.632); ok = (C[:, 2] > hl(C[:, 0])) & ~ear; q = q[ok]; a = np.linalg.norm(np.cross(V[q[:, 2]]-V[q[:, 0]], V[q[:, 3]]-V[q[:, 1]]), axis=1); f = rg.choice(len(q), n, p=a/a.sum()); u, v = rg.random((2, n)); b = np.stack([(1-u)*(1-v), u*(1-v), u*v, (1-u)*v], 1); P = np.einsum('nc,ncd->nd', b, V[q[f]]); N0 = nrm(V, Q); N = np.einsum('nc,ncd->nd', b, N0[q[f]]); N /= np.linalg.norm(N, axis=1, keepdims=True)
    e = .015; hdV, hdN = V[hd], N0[hd]; tree = cKDTree(hdV); c = rg.choice(n, clumps, replace=False); cj = cKDTree(P[c]).query(P)[1]
    def near(y): r, j = tree.query(y, k=4); wt = 1/(r+.003)**2; wt /= wt.sum(1, keepdims=True); p = (hdV[j]*wt[..., None]).sum(1); nn = (hdN[j]*wt[..., None]).sum(1); return p, nn/np.linalg.norm(nn, axis=1, keepdims=True)
    def flow(y):
        top = sm((y[:, 2]-1.650)/.05); fr = sm((y[:, 0]-e-.035)/.045); bk = sm((e-.020-y[:, 0])/.045); sg = np.tanh(y[:, 1]/.02); o = np.ones(len(y))
        if style == 'short': return np.stack([-1.0*(1-fr)+.30*fr, (.45*sg)*(1-fr)+(-.75+.25*sg)*fr, -.15-1.0*(1-top)-.55*fr], 1), top, fr, bk      # 顶上往后拢，额前往近处一边斜着落
        if style == 'swept': return np.stack([-1.0*o, .16*sg+.05*fr, .10*fr*top-.30-.75*(1-top)], 1), top, fr, bk      # 从额头往后掠
        if style == 'cut': return np.stack([-1.0*(1-fr)+.55*fr, (.30*sg)*(1-fr)+(-.55+.15*sg)*fr, -.12-1.1*(1-top)-.75*fr], 1), top, fr, bk      # 顶上顺着往后，额前几绺往前落
        return np.stack([-.75+.5*fr, .15*sg, -.35-.8*(1-top)], 1), top, fr, bk
    _, top, fr, bk = flow(P); low = sm((1.59-P[:, 2])/.05)
    if style == 'short': L = .046+.026*top+.012*bk+.006*fr-.014*low; rise = .010+.014*top+.005*bk-.002*fr; tk, jl = .85, (.70, 1.30)
    elif style == 'swept': L = .060+.050*top+.036*bk+.010*fr-.016*low; rise = .009+.013*top+.004*bk+.004*fr; tk, jl = .95, (.80, 1.22)
    elif style == 'cut': L = .044+.020*top+.014*bk+.010*fr-.012*low; rise = .0055+.0085*top+.0025*bk+.001*fr; tk, jl = .9, (.75, 1.25)
    else: L = .015+.008*top; rise = .006+.004*top; tk, jl = .5, (.85, 1.1)
    amp = {'short': 1., 'swept': .7, 'crop': .35, 'cut': .55}[style]; clumps = 95 if style == 'cut' else clumps; c = c[:clumps]; cj = cKDTree(P[c]).query(P)[1]; jt = rg.normal(size=(clumps, 3))*.26*amp; lj = rg.uniform(*jl, clumps)[cj]; rj = np.clip(rg.normal(1., .30*amp, clumps), .45, 1.75)[cj]; L = L*lj*rg.uniform(.88, 1.0, n); rise = rise*rj; F0 = flow(P)[0]; d = F0-(F0*N).sum(1, keepdims=True)*N; d /= np.linalg.norm(d, axis=1, keepdims=True)+1e-9; d = d+N*(1.1*rj)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); X = np.empty((n, m, 3)); X[:, 0] = P-N*.002; st = (L/(m-1))[:, None]
    for k in range(1, m):
        t = k/(m-1); y = X[:, k-1]+d*st; p, nn = near(y); f_ = flow(y)[0]+jt[cj]; f_ = f_-(f_*nn).sum(1, keepdims=True)*nn; f_ /= np.linalg.norm(f_, axis=1, keepdims=True)+1e-9; h_ = ((y-p)*nn).sum(1); want = .003+rise*np.sin(np.minimum(t*1.35, 1)*np.pi/2); y = y+nn*((want-h_)*np.where(h_ < want, .9, .45*tk))[:, None]; d1 = y-X[:, k-1]; d1 /= np.linalg.norm(d1, axis=1, keepdims=True); y = X[:, k-1]+d1*st; X[:, k] = y; d = .45*d1+.55*f_+np.array([0, 0, -.10]); d /= np.linalg.norm(d, axis=1, keepdims=True)
    s = np.linspace(0, 1, m); tg = {'short': .86, 'swept': .82, 'crop': .3, 'cut': .90}[style]; ct = (np.clip((s-.1)/.75, 0, 1)*tg)[None, :, None]; ctr = X[c]; off = rg.normal(size=(n, 1, 3))*.0020; G = ctr[cj]+off; X = X*(1-ct)+G*ct; X[:, 0] = P-N*.002
    ph = rg.uniform(0, 6.28, (n, 3)); X += np.stack([np.sin(5*s[None]+ph[:, a:a+1]) for a in range(3)], -1)*.0008*s[None, :, None]; return X
def cap(B, off=.006):
    """头皮垫一层，头发缝里不透光"""
    V, w, Q = B.V, B.w, B.Q; hd = w[:, I['head']] > .3; q = Q[hd[Q].all(1)]; C = V[q].mean(1); ear = (np.abs(C[:, 1]) > .074) & (np.abs(C[:, 0]-.015) < .026) & (C[:, 2] < 1.632); q = q[(C[:, 2] > hl(C[:, 0])+.006) & ~ear]; u, inv = np.unique(q, return_inverse=True); N = nrm(V, Q); P = V[u]; e = np.clip((P[:, 2]-hl(P[:, 0]))/.03, 0, 1); return P+N[u]*(off*e)[:, None], inv.reshape(-1, 4)
def strips(X, r0=.0007):
    """一根头发三条棱的细管，梢上收尖"""
    n, m = X.shape[:2]; T = np.gradient(X, axis=1); T /= np.linalg.norm(T, axis=2, keepdims=True)+1e-12; a = np.cross(T, np.array([.2, 1., .1])); a /= np.linalg.norm(a, axis=2, keepdims=True)+1e-12; b = np.cross(T, a); s = np.linspace(0, 1, m); r = r0*np.clip((1-s)/.5, .15, 1)[None, :, None]; V = np.stack([X+(a*np.cos(t)+b*np.sin(t))*r for t in np.arange(3)*2*np.pi/3], 2).reshape(-1, 3); i = np.arange(n)[:, None, None]*m*3; j = np.arange(m-1)[None, :, None]*3; k = np.arange(3)[None, None]; k2 = (k+1) % 3; return V, np.stack([i+j+k, i+j+k2, i+j+3+k2, i+j+3+k], -1).reshape(-1, 4)
