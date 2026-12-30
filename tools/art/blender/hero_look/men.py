"""三个方向的纯黑粗模：甲 一件松的短外衣；乙 利落的短上衣；丙 什么也不穿的影子。身子、头、刀、右小臂的线都一样。"""
import sys, os, pickle, time
from cloth import *
import motion as M, xpbd, hairs, xp2
from paths import WORK, WALK, RUN, STAND
def body(fist=False): z = np.load(WORK/('body_fist.npz' if fist else 'body.npz')); return Body(z['V'], z['w'])
HS, HC = .94, np.array([.012, 0, 1.505])
def hsc(P, w=1.): P = np.asarray(P, float); w = np.broadcast_to(np.asarray(w, float), P.shape[:-1])[..., None]; return P+(HC-P)*(1-HS)*w+np.array([0, 0, .008])*w
def tag4(P, Q, i, w, mat, **k): return dict(V=P, F=Q, i=i, w=w, mat=mat, **k)
def rig(P, *bw): i = np.zeros((len(P), 4), int); w = np.zeros((len(P), 4)); [(i.__setitem__((slice(None), k), I[b]), w.__setitem__((slice(None), k), v)) for k, (b, v) in enumerate(bw)]; return i, w
NT = lambda x: np.interp(x, [-.075, .0, .05, .085], [1.524, 1.512, 1.490, 1.478])      # 软立领的上沿：后头高前头低
def coat(B, kind):
    r_ = np.hypot(GX-.014, GY); neck = B.part(0, 4) & (r_ < .080) & (GX < .090) & (GZ < 1.572); tr = B.part(0) | neck
    if kind == '甲':
        hang = tr & (GZ < 1.572); low = hang | (B.part(3) & (GZ > .84)); side = np.abs(GY) < np.interp(GZ, [.6, .80, .92, 1.15, 1.24, 1.32], [.172, .168, .150, .150, .172, .30]); H = np.logical_or.accumulate((low & side)[:, :, ::-1], axis=2)[:, :, ::-1] & (GZ > .53); H |= hang; F = sd(H, 2.6)-np.interp(GZ, [.54, .68, .85, 1.1, 1.3, 1.42, 1.455, 1.48, 1.53], [.036, .032, .027, .021, .017, .013, .010, .0095, .0125]); es = lambda t: np.interp(t, [0, .3, .8, 1.0, 1.2, 1.3, 2.0], [.012, .015, .019, .020, .015, .013, .013]); cut = (1.30, 1.93); hem = .625; k = .035
    else:
        hang = tr & (GZ < 1.572); nk = np.logical_or.accumulate(neck[:, :, ::-1], axis=2)[:, :, ::-1] & (GZ > 1.43); H = hang | nk | (B.part(3) & (GZ > .50)); F = sd(H, 2.4)-np.interp(GZ, [.56, .66, .74, .80, .86, .92, .98, 1.05, 1.12, 1.2, 1.35, 1.42, 1.455, 1.48, 1.51, 1.54], [.070, .062, .052, .044, .034, .024, .014, .008, .009, .014, .020, .020, .013, .014, .017, .021]); es = lambda t: np.interp(t, [0, .3, .8, 1.0, 1.3, 2.0], [.010, .010, .011, .012, .011, .010]); cut = (1.28, 1.95); hem = lambda P: np.interp(P[:, 0], [-.14, -.06, -.01, .05, .12], [.600, .640, .740, .855, .885]); k = .022
    G = np.stack(np.broadcast_arrays(GX, GY, GZ), -1).reshape(-1, 3)
    FH = F.copy(); FA = np.full(DIM, .05)
    for s, lab, c in (('_L', 1, cut[1]), ('_R', 2, cut[0])): t = armt(G, s).reshape(DIM); A = sd(B.part(lab), 1.6)-es(t); A = np.maximum(A, (t-(c+.06))*.26); F = smin(F, A, np.interp(GZ, [1.14, 1.27], [.003, k])); FA = np.minimum(FA, A)
    at = lambda f, X: ndi.map_coordinates(f, ((X-LO)/h).T, order=1)
    P, Q = nets(F, 1.5); P = relax(P, Q, F, 8); tR, tL = armt(P, '_R'), armt(P, '_L')
    isarm = (at(FH, P) > .006) & (np.abs(P[:, 1]) > .13) & (P[:, 2] > .80); kk = (hem(P) if callable(hem) else hem-.018*np.clip(-P[:, 0]/.1, -1, 1))-P[:, 2]
    kk = np.where(isarm, -1, kk); kk = np.maximum(kk, np.where(isarm & (P[:, 1] < 0), (tR-cut[0])*.26, -1)); kk = np.maximum(kk, np.where(isarm & (P[:, 1] > 0), (tL-cut[1])*.26, -1)); kk = np.maximum(kk, np.where((np.hypot(P[:, 0]-.012, P[:, 1]) < .10) & (P[:, 2] > 1.44), P[:, 2]-NT(P[:, 0])-(.004 if kind == '甲' else .013), -1))
    if kind == '乙': kk = np.maximum(kk, np.where((P[:, 0] > .02) & (P[:, 2] > 1.440), .009+.26*(P[:, 2]-1.440)-np.abs(P[:, 1]), -1))      # 领口敞一点
    if kind == '甲': z1 = .925; xs = .022; g = np.where((np.abs(P[:, 1]) > .11) & (P[:, 2] < z1) & ~isarm, .0022+.004*np.clip((z1-P[:, 2])/.2, 0, 1)-np.abs(P[:, 0]-xs), -1); kk = np.maximum(kk, g)
    P, Q = clip(P, Q, np.where(np.abs(kk) < 1e-9, 1e-9, kk)); P, Q = biggest(np.asarray(P, float), Q); arm = (at(FH, P) > .006) & (np.abs(P[:, 1]) > .13) & (P[:, 2] > .80); av = (B.arm['_L']+B.arm['_R']) > .5; W = np.zeros((len(P), 31)); i, w = weights(P, B, k=8); j, v = weights(P, B, only=~av, k=8); full = lambda i, w: (lambda Z: (np.add.at(Z, (np.repeat(np.arange(len(P)), 4), i.ravel()), w.ravel()), Z)[1])(np.zeros((len(P), 31))); W = np.where(arm[:, None], full(i, w), full(j, v)); A_ = adj(len(P), Q)
    for _ in range(12): W = .5*W+.5*(A_@W)
    for a, b in (('thigh_L', 'hips'), ('thigh_R', 'hips'), ('head', 'neck')): W[:, I[b]] += W[:, I[a]]; W[:, I[a]] = 0
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w /= w.sum(1, keepdims=True); z = P[:, 2]; tR, tL = armt(P, '_R'), armt(P, '_L'); aw = W[:, [I[n+s] for n in ('uarm', 'farm', 'hand') for s in ('_L', '_R')]].sum(1); top = sm((z-1.36)/.06)
    if kind == '甲': pin = .010+.40*top; pin = np.where(z > 1.445, 1., pin); pin = np.where(arm, np.maximum(pin, .05), pin); pin = np.where(z < 1.2, np.where(arm, pin, .004), pin); px = dict(mass=.45, bend=.30, gap=.007, comp=.9, drag=.45, slack=.018*(1-top))
    else: pin = .10+.45*top; pin = np.where(z > 1.445, 1., pin); pin = np.where(arm, np.maximum(pin, .12), pin); pin = np.where((z < 1.0) & ~arm, .16, pin); px = dict(mass=.40, bend=.45, gap=.009, comp=.95, drag=.4, slack=.010*(1-top)*sm((z-.9)/.1))
    pin = np.where(arm & (P[:, 1] < 0) & (tR > cut[0]-.10), .5, pin); pin = np.where(arm & (P[:, 1] > 0) & (tL > cut[1]-.08), .6, pin); return tag4(P, Q, i, w, '袍', pin=pin, px=px, sleeve=arm)
def biggest(P, Q):
    """只留最大的那一块，零碎不要"""
    from scipy.sparse.csgraph import connected_components as cc
    A = adj(len(P), Q); n, l = cc(A, directed=False); b = np.argmax(np.bincount(l)); q = Q[(l[Q] == b).all(1)]; u, inv = np.unique(q, return_inverse=True); return P[u], inv.reshape(-1, 4)
def trousers(B, ease=.011):
    H = (B.part(3) | (B.part(0) & (GZ < 1.02))) & (GZ < 1.02); F = sd(H, 1.6)-np.interp(GZ, [.25, .325, .345, .39, .48, .60, .75, .9, 1.0], [.003, .004, .012, .020, .023, .022, .018, .010, .006]); P, Q = nets(F, 1.5); P = relax(P, Q, F, 8); kk = np.maximum(P[:, 2]-.985, .30-P[:, 2]); P, Q = clip(P, Q, np.where(np.abs(kk) < 1e-9, 1e-9, kk)); P = np.asarray(P, float); i, w = weights(P, B, Q, it=8); z = P[:, 2]; return tag4(P, Q, i, w, '裤', pin=np.where((z > .94) | (z < .335), 1., np.where(z > .80, .10, .03)), px=dict(mass=.45, bend=.55, gap=.006, comp=.95, drag=.3, slack=.012))
def boots(B, low=False):
    out = []
    for s in ('_L', '_R'):
        sg = 1 if s == '_L' else -1; m = B.part(3) & (GZ < .40) & (GY*sg > .0); ft = ndi.binary_closing(np.pad(m & (GZ < .12), 8), ndi.generate_binary_structure(3, 1), iterations=7)[8:-8, 8:-8, 8:-8]; c_ = B.V[(B.leg[s] > .5) & (B.V[:, 2] < .07)]; tx = c_[:, 0].max(); ty = np.median(c_[c_[:, 0] > tx-.07, 1]); hx = c_[:, 0].min(); toe = ((GX-(tx-.055))/.056)**2+((GY-ty)/.040)**2+((GZ-.008)/.026)**2 < 1; heel = ((GX-(hx+.036))/.040)**2+((GY-np.median(c_[c_[:, 0] < hx+.05, 1]))/.034)**2+((GZ-.028)/.050)**2 < 1; m = m | (ft & (GZ < .11)) | toe | heel; F = sd(m, 2.4)-np.interp(GZ, [0, .015, .02, .06, .11, .16, .24, .31, .35], [.012, .012, .008, .010, .012, .011, .010, .010, .010]); a_, k_ = J('foot'+s), J('shin'+s); u_ = np.clip((GZ-a_[2])/(k_[2]-a_[2]), -.3, 1.); cx = a_[0]+(k_[0]-a_[0])*u_+np.interp(GZ, [.10, .20, .34], [-.002, -.010, -.014]); cy = a_[1]+(k_[1]-a_[1])*u_; rr = (.5 if not low else 0)*2*np.interp(GZ, [.09, .13, .22, .31, .345], [.050, .053, .059, .065, .068]); F = np.where(GZ > .085, smin(F, np.hypot(GX-cx, GY-cy)-rr, .012), F); P, Q = nets(F, 1.); P = relax(P, Q, F, 8); kk = P[:, 2]-(.11 if low else .345)-.012*np.clip(P[:, 0]/.05, -1, 1); P, Q = clip(P, Q, np.where(np.abs(kk) < 1e-9, 1e-9, kk)); P = np.asarray(P, float); P[:, 2] = np.where(P[:, 2] < .012, np.maximum(P[:, 2], 0)*.0+np.clip(P[:, 2], 0, .012), P[:, 2]); i, w = weights(P, B, Q, it=6); out.append((P, Q, i, w))
    n = len(out[0][0]); return tag4(np.vstack([o[0] for o in out]), np.vstack([out[0][1], out[1][1]+n]), np.vstack([o[2] for o in out]), np.vstack([o[3] for o in out]), '靴')
def shade(B):
    """丙：影子自己。身子和腿外头匀一层，肉上的起伏抹平，不像光着的人；胳膊、手照旧"""
    neck = B.part(0, 4) & (np.hypot(GX-.014, GY) < .075) & (GX < .085) & (GZ < 1.50); H = (B.part(0, 3) | neck) & (GZ < 1.49) & (GZ > .06); F = sd(H, 3.2)-np.interp(GZ, [.06, .12, .3, .5, .8, 1.0, 1.4, 1.5], [.004, .006, .008, .009, .009, .008, .006, .002]); P, Q = nets(F, 1.5); P = relax(P, Q, F, 8); nb = (B.arm['_L']+B.arm['_R']) < .5; i, w = weights(P, B, only=nb, k=8); W = np.zeros((len(P), 31)); np.add.at(W, (np.repeat(np.arange(len(P)), 4), i.ravel()), w.ravel()); A = adj(len(P), Q)
    for _ in range(6): W = .5*W+.5*(A@W)
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w /= w.sum(1, keepdims=True); return tag4(P, Q, i, w, '影')
def threads(B, t0=1.27, t1=1.97, turns=46, r=.0017, seed=2):
    """右小臂的黑线：一圈圈缠，外头斜着再压几道"""
    from bits import tube, cat
    rg = np.random.default_rng(seed); a, b = J('farm_R'), J('hand_R'); e = b-a; L = np.linalg.norm(e); e /= L; e1 = np.cross(e, [0, 1., 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e, e1); out = []
    def coil(ta, tb, n, off, ph, hand=1):
        m = int(abs(n)*24); u = np.linspace(0, 1, m); t = ta+(tb-ta)*u; C = a+e*((t-1)*L)[:, None]; th = ph+u*n*2*np.pi*hand; D = np.cos(th)[:, None]*e1+np.sin(th)[:, None]*e2; rr = np.linspace(.01, .075, 40); S = np.stack([ndi.map_coordinates(B.D, ((C+D*q-LO)/h).T, order=1) for q in rr], 1); k = np.argmax(S > 0, 1); R = rr[k]; R = ndi.gaussian_filter1d(R, 5, mode='nearest'); return C+D*(R+off)[:, None]
    out.append(tube(coil(t0, t1, turns, r*.6, 0.), r, 6))
    for k in range(7): x = rg.uniform(t0, t0+.35); out.append(tube(coil(x, min(x+rg.uniform(.35, .6), t1), rg.uniform(3, 7), r*2.1+.0004*k, rg.uniform(0, 6), -1 if k % 2 else 1), r*1.1, 6))
    V, Q = cat(out); i, w = weights(V, B, only=B.arm['_R'] > .5, it=0); return tag4(V, np.asarray(Q), i, w, '引线')
D_, E_ = np.array([-.168, .592, -.789]), np.array([-.894, .247, .375])      # 动捕师 12-30 的数：斜 12 度，刀面侧过来朝镜头，刃朝后
def blade():
    """环首刀，照现在那把：刃长 98 厘米。坐标（厚, 沿刀, 往刃）"""
    from bits import sword as S, tube, cat; P = S(L=.980, wid=.046, thick=.0095); BASE = .088; t = np.linspace(0, 2*np.pi, 60, endpoint=False); ring = tube(np.stack([t*0, -.155-.026+np.cos(t)*.0235, np.sin(t)*.0235], 1), .0048, 10, True); col = tube(np.stack([np.zeros(6), np.linspace(BASE-.010, BASE+.012, 6), np.zeros(6)], 1), [.0165, .0178, .0178, .0178, .0172, .015], 16); P['刀环'] = cat([ring, col]); return P, BASE
def sword(gap=.009, back=-.135):
    """背着的刀：护手底下那点离后背的衣服 gap 米。back：那个高度衣服后背在哪"""
    d = D_/np.linalg.norm(D_); e = E_-(E_@d)*d; e /= np.linalg.norm(e); n = np.cross(d, e); MO = np.array([back-gap-.42*.046, -.059, 1.357]); P, BASE = blade(); r = {}
    for k, (V, F) in P.items(): V = np.asarray(V); X = MO+(V[:, 1:2]-BASE)*d+V[:, 2:3]*e+V[:, :1]*n; r[k] = tag4(X, np.asarray(F), *rig(X, ('chest', 1.)), k)
    s = np.linspace(.030, .125, 8); w = np.array([.45, .85, 1, 1, 1, 1, .85, .45])      # 托刀的薄片：贴着后背，包住刀背
    V = np.concatenate([[MO+d*q+e*(-.019+.012)+n*.0085*k, MO+d*q+e*(-.019-.004)+n*.0085*k, MO+d*q+np.array([gap+.030*k_, 0, 0])+n*.019*k] for q, k_ in zip(s, w) for k in (1, -1)]); m_ = len(s); F = []
    for i in range(m_-1):
        a_, b_ = i*6, (i+1)*6; ring = [0, 1, 2, 5, 4, 3]; F += [(a_+ring[j], a_+ring[(j+1) % 6], b_+ring[(j+1) % 6], b_+ring[j]) for j in range(6)]
    F += [(0, 1, 4, 3), (1, 2, 5, 4), ((m_-1)*6+3, (m_-1)*6+4, (m_-1)*6+1, (m_-1)*6), ((m_-1)*6+4, (m_-1)*6+5, (m_-1)*6+2, (m_-1)*6+1)]; r['扣'] = tag4(V, np.array(F), *rig(V, ('chest', 1.)), '扣'); return r
def hsword():
    """拿在手里的刀"""
    from bits import sword as S; r = {}; k = I['sword']; H, G = hk.REST[0][k], hk.REST[1][k]; y = G[:, 1]/np.linalg.norm(G[:, 1]); e = np.array([1., 0, 0]); e = e-(e@y)*y; e /= np.linalg.norm(e); G = np.stack([np.cross(y, e), y, e], 1)
    P, BASE = blade()
    for m, (V, Q) in P.items(): V = H+V@G.T; r[m] = tag4(V, np.asarray(Q), *rig(V, ('sword', 1.)), m)
    return r
def pose(nm):
    """(一串姿势, 往前走多少)：从静止慢慢摆过去，停一会儿让布落好"""
    if nm.startswith(('walkr', 'runr')): a = np.fromfile(WALK if nm.startswith('walkr') else RUN, np.float32).reshape(-1, 219)[int(nm.split(':')[1])][:217].reshape(31, 7).astype(float); L = (a[:, :3].copy(), a[:, 3:].copy())
    elif nm == 'calm': a = np.fromfile(STAND, np.float32).reshape(-1, 219)[0][:217].reshape(31, 7).astype(float); L = (a[:, :3].copy(), a[:, 3:].copy())
    else: k, f = nm.split(':'); f = int(f); L = M.loco(k)[0][f] if k in ('run', 'walk', 'idle') else M.move(k, f, f+1)[0][0]
    return M.world(M.frames(L, [L]*int(os.environ.get('HOLD', 26)), 44))
def skinp(g, P): return hk.skin(g['V'], g['i'], g['w'], P)
def dress(kind, B=None):
    B = B or body(); o = {}
    if kind in '甲乙': o['衣'] = coat(B, kind); o['裤'] = trousers(B); o['靴'] = boots(B)
    else: o['影皮'] = shade(B); o['脚'] = {**boots(B, low=True), 'mat': '影'}
    o['线'] = threads(B); return B, o
def build(kind, nm='calm', hair=None, armed=False, wind=(-.6, .1, 0.), out=None, B=None):
    t = time.time(); B, g = dress(kind, B); Ps = pose(nm); i4 = np.argsort(-B.w, 1)[:, :4]; w4 = np.take_along_axis(B.w, i4, 1); w4 /= w4.sum(1, keepdims=True); BVr = hsc(B.V, B.w[:, I['head']]); BV = np.array([hk.skin(BVr, i4, w4, P) for P in Ps]); u = np.unique(B.Q); BV[:, np.setdiff1d(np.arange(BV.shape[1]), u)] = 9.; T = xpbd.tris(B.Q); o = {}; cl = [dict(name=k, fr=np.array([skinp(x, P) for P in Ps]), F=x['F'], pin=x['pin'], **x['px'], **({'sleeve': x['sleeve']} if 'sleeve' in x else {})) for k, x in g.items() if 'pin' in x]; armv = (B.arm['_L']+B.arm['_R']) > .45
    r = xp2.run(BV, T, cl, armv=armv, wind=lambda f: np.array(wind), keep={len(Ps)-1}, rad=.05) if cl else {}; E = Ps[-1]; res = {'身': dict(V=BV[-1], F=B.Q, mat='影')}
    for k, x in g.items(): V = r[k][0] if k in r else skinp(x, E); res[k] = dict(V=V, F=x['F'], mat=x['mat'], raw=x)
    st = hair or os.environ.get('HAIR', 'cut'); X = hsc(hairs.grow(B, style=st)); hb = np.tile([I['head'], 0, 0, 0], (X.shape[0]*X.shape[1], 1)); hw = np.tile([1., 0, 0, 0], (len(hb), 1)); X = hk.skin(X.reshape(-1, 3), hb, hw, E).reshape(X.shape); V, F = hairs.strips(X); res['发'] = dict(V=V, F=F, mat='发', X=X); V, F = hairs.cap(B); res['头皮'] = dict(V=hk.skin(hsc(V), np.tile([I['head'], 0, 0, 0], (len(V), 1)), np.tile([1., 0, 0, 0], (len(V), 1)), E), F=F, mat='发底')
    for k, x in (hsword() if armed else sword(back={'甲': -.137, '乙': -.137, '丙': -.120}[kind])).items(): res[k] = dict(V=skinp(x, E), F=x['F'], mat=x['mat'])
    print(kind, nm, '用时', round(time.time()-t, 1), {k: len(v['V']) for k, v in res.items() if k in ('衣', '裤', '靴')}); return res, E
def merged(res, skip=()):
    Vs, Fs, m = [], [], 0
    for k, x in res.items():
        if k in skip: continue
        F = np.asarray(x['F']); F = F if F.shape[1] == 4 else np.c_[F, F[:, 2]]; Vs.append(x['V']); Fs.append(F+m); m += len(x['V'])
    return np.vstack(Vs), np.vstack(Fs)
if __name__ == '__main__':
    kinds = sys.argv[1]; nms = (sys.argv[2] if len(sys.argv) > 2 else 'calm').split(',')
    for k, nm in [(a, b) for a in kinds for b in nms]:
        B = body(nm.split(':')[0] not in ('calm', 'walk'));  res, E = build(k, nm, armed=nm.split(':')[0] not in ('calm', 'walk', 'run', 'walkr', 'runr'), B=B, wind=(-3.0, .2, .1) if nm.startswith('run') else (-1.4, .1, 0) if nm.startswith('walk') else (-1.8, .1, .1) if nm != 'calm' else (-.6, .1, 0)); pickle.dump((res, E), open(WORK/f'm_{k}_{nm.replace(":", "_")}.pkl', 'wb'))
