"""看成品：读烘好的贴图，按切线空间的法线图打光。静止的、摆了架子的都能看（传新的点和每个点的旋转）。"""
import pickle, numpy as np, cv2
from sdfkit import *
from bake import W, tangents_of
class Look:
    def __init__(s, who, size=None):
        s.who = who; P = pickle.load(open(W+who+'_成.pkl', 'rb')); s.P = P; V, F, N, U, I, o = [], [], [], [], [], 0
        for i, p in enumerate(P): V.append(p['V']); F.append(p['F']+o); N.append(p['N']); U.append(p['UV']); I.append(np.full(len(p['F']), i)); o += len(p['V'])
        s.V, s.F, s.N, s.U, s.I = np.vstack(V), np.vstack(F).astype(np.int32), np.vstack(N), np.vstack(U), np.concatenate(I); s.T = tangents_of(s.V, s.F, s.U, s.N); s.names = [p['name'] for p in P]; rd = lambda n: cv2.cvtColor(cv2.imread(W+f'{who}_{n}.jpg'), cv2.COLOR_BGR2RGB)
        s.tex = {k: rd(n) for k, n in (('c', '底色'), ('n', '法线'), ('o', '遮挡粗糙金属'))}
        if size: s.tex = {k: cv2.resize(t, (min(size, t.shape[1]),)*2, interpolation=cv2.INTER_AREA) for k, t in s.tex.items()}
        s.tex['c'] = (np.linspace(0, 1, 256)**2.2).astype(np.float32)[s.tex['c']]      # 先转成线性再滤
        s.mip = {k: [t] for k, t in s.tex.items()}
        for k, m in s.mip.items():
            while m[-1].shape[0] > 256: m.append(cv2.resize(m[-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    def sample(s, k, uv, dens):
        """按屏幕上一个像素盖住多少贴图选清晰度。"""
        m = s.mip[k]; i = int(np.clip(round(np.log2(max(dens, 1.))), 0, len(m)-1)); t = m[i]; h = t.shape[0]; n = len(uv); w = 16384; r = (n+w-1)//w; x = np.zeros(r*w, np.float32); y = x.copy(); x[:n] = uv[:, 0]*h-.5; y[:n] = (1-uv[:, 1])*h-.5; o = cv2.remap(t, x.reshape(r, w), y.reshape(r, w), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:n].astype(np.float32); return o if k == 'c' else o/255.
def light(c, M, ro, me, a, R, sh=1., key=(-.45, -.75, .6), exp=1.12):
    vd = R[2]; g = lambda v: (lambda v: R[0]*v[0]+R[2]*v[1]+R[1]*v[2])(unit(np.array(v, float))); kd, k2 = g(key), g((.8, -.35, .25)); up = M[:, 2]*.5+.5; d = np.clip(M@kd, 0, 1)*sh; d2 = np.clip(M@k2, 0, 1); lum = .78*d*(.3+.7*a)+.20*d2*a+(.20+.34*up)*a; hv = unit(kd-vd); pw = np.clip(2/np.maximum(ro, .05)**4, 4, 400); sp = np.clip(M@hv, 0, 1)**pw*(.018+.13*(1-ro)**1.5)*np.sqrt(pw)/3*(.3+.7*a)*sh; fr = np.clip(1+(M@vd), 0, 1)**4*(.03+.10*(1-ro))*a; r = M@vd; rf = vd-2*r[:, None]*M; env = (.25+.75*np.clip(rf[:, 2]*.5+.5, 0, 1)**1.5)+1.6*np.clip(rf@kd, 0, 1)**10; return np.clip((c*(1-me[:, None])*lum[:, None]*exp+(sp+fr)[:, None])+c*(me*env*a)[:, None]*1.25, 0, 1)
def draw(items, yaw=0, pitch=0, W_=640, H=960, cx=0, cz=460, scale=1., ss=2, bg=(203, 201, 199), hide=(), shadow=True, floor=None):
    """items: [(Look, V, N, T, 遮挡再乘多少)]，V 用模型坐标。floor：地面高度，画一片接影子的地。"""
    Vs, Fs, Ns, Ts, Us, Ws, o = [], [], [], [], [], [], 0
    for k, (L, V, N, T, *_) in enumerate(items):
        F = L.F; m = np.isin(np.array(L.names)[L.I], hide) if len(hide) else np.zeros(len(F), bool); Vs.append(V); Fs.append(F[~m]+o); Ns.append(N); Ts.append(T); Us.append(L.U); Ws.append(np.full((~m).sum(), k)); o += len(V)
    V, F, N, T, U, K = np.vstack(Vs).astype(np.float32), np.vstack(Fs), np.vstack(Ns), np.vstack(Ts), np.vstack(Us), np.concatenate(Ws); Q = np.c_[F, F[:, 2]].astype(np.int32); s = Shot(V, Q, yaw=yaw, pitch=pitch, W=W_, H=H, cx=cx, cz=cz, scale=scale, ss=ss); n = unit(s.attr(N)); t = s.attr(T[:, :3]); t = unit(t-(t*n).sum(1, keepdims=True)*n); sg = np.sign(s.attr(T[:, 3])); b = np.cross(n, t)*sg[:, None]; uv = s.attr(U); own = K[s.T[s.hit]//2]; P = s.attr(V).astype(np.float32); col = np.zeros((len(uv), 3), np.float32)
    sh = np.ones(len(uv)); kv = unit(np.array([-.45, -.75, .6])); kd = s.R[0]*kv[0]+s.R[2]*kv[1]+s.R[1]*kv[2]
    if shadow: rg = np.random.default_rng(1); D = unit(kd+rg.normal(size=(14, 3))*.07).astype(np.float32); sh = soft_shadow(V, Q, P+n.astype(np.float32)*.6, D, 1400, 4., 1.2)
    for k, (L, *_) in enumerate(items):
        j = np.flatnonzero(own == k)
        if not len(j): continue
        a = np.linalg.norm(np.cross(L.V[L.F[:, 1]]-L.V[L.F[:, 0]], L.V[L.F[:, 2]]-L.V[L.F[:, 0]]), axis=1).sum(); q = L.U[L.F]; au = np.abs((q[:, 1, 0]-q[:, 0, 0])*(q[:, 2, 1]-q[:, 0, 1])-(q[:, 1, 1]-q[:, 0, 1])*(q[:, 2, 0]-q[:, 0, 0])).sum(); d = np.sqrt(au/a)*L.tex['c'].shape[0]/(scale*ss); dn = lambda x: d*L.tex[x].shape[0]/L.tex['c'].shape[0]; c = L.sample('c', uv[j], d); m = L.sample('n', uv[j], dn('n'))*2-1; o_ = L.sample('o', uv[j], dn('o')); M = unit(t[j]*m[:, :1]+b[j]*m[:, 1:2]+n[j]*m[:, 2:]); col[j] = light(c, M, o_[:, 1], o_[:, 2], o_[:, 0], s.R, sh[j])
    im = s.image(255*col**(1/2.2), bg=bg)
    return im
