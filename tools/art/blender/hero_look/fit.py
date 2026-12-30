"""把真人的身子套到主角 31 根骨头的静止姿势上：先照真人的关节放下胳膊（不抬肩），再整形，最后才挪到我们的骨头上。"""
import json, paths, numpy as np, scipy.sparse as sp
import hk, mh
S = mh.D+'rigs/standard/'
RIG = json.load(open(S+'rig.game_engine.json')); WJ = json.load(open(S+'weights.game_engine.json')); LIC = {k: WJ[k] for k in ('copyright', 'license')}
def pos(V, d):
    if d['strategy'] == 'CUBE': return V[np.unique(mh.GROUPS[d['cube_name']])].mean(0)
    if d['strategy'] == 'MEAN': return V[d['vertex_indices']].mean(0)
    return V[d['vertex_index']]
MAP = dict(pelvis='hips', spine_01='spine', spine_02='chest', spine_03='chest', neck_01='neck', head='head', clavicle_l='shoulder_L', clavicle_r='shoulder_R', upperarm_l='uarm_L', upperarm_r='uarm_R', lowerarm_l='farm_L', lowerarm_r='farm_R', hand_l='hand_L', hand_r='hand_R', thigh_l='thigh_L', thigh_r='thigh_R', calf_l='shin_L', calf_r='shin_R', foot_l='foot_L', foot_r='foot_R', ball_l='toe_L', ball_r='toe_R')
def rot(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); v = np.cross(a, b); c = a@b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
def axr(ax, t):
    ax = np.asarray(ax, float); ax = ax/np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
H0 = hk.REST[0]; I = hk.I; J = lambda n: H0[I[n]]
def weights(n=19158):
    W = {}
    for b, l in WJ['weights'].items():
        w = np.zeros(n); a = np.array(l, float).reshape(-1, 2); w[a[:, 0].astype(int)] = a[:, 1]; W[b] = w
    return W
WG = weights()
N = 13380; Q = mh.BODY
sm = lambda t: (lambda a: a*a*(3-2*a))(np.clip(t, 0, 1))
def lap():
    E = np.unique(np.sort(np.vstack([Q[:, [k, (k+1) % 4]] for k in range(4)]), 1), axis=0); A = sp.coo_matrix((np.ones(2*len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (N, N)).tocsr(); d = np.asarray(A.sum(1)).ravel(); return sp.diags(1/np.maximum(d, 1))@A
AD = lap()
def smo(X, k, a=.5):
    for _ in range(k): X = X+a*(AD@X-X)
    return X
def frames(S):
    """平滑过的面上每一点的小坐标系"""
    nn = np.zeros((N, 3)); a, b, c, d = [S[Q[:, k]] for k in range(4)]; f = np.cross(c-a, d-b)
    for k in range(4): np.add.at(nn, Q[:, k], f)
    n = nn/(np.linalg.norm(nn, axis=1, keepdims=True)+1e-12); nb = NB; t = S[nb]-S; t = t-(t*n).sum(1, keepdims=True)*n; t /= np.linalg.norm(t, axis=1, keepdims=True)+1e-12; return np.stack([t, np.cross(n, t), n], 2)
NB = np.zeros(N, int)
for k in range(4): NB[Q[:, k]] = Q[:, (k+1) % 4]
def mush(R, P, k=24):
    """R 原样，P 按骨头摆完的样子：抹平以后再把原来的起伏加回去"""
    S0, S1 = smo(R, k), smo(P, k); F0, F1 = frames(S0), frames(S1); d = np.einsum('nji,nj->ni', F0, R-S0); return S1+np.einsum('nij,nj->ni', F1, d)
def wmat():
    W = {b: w[:N] for b, w in WG.items()}; return W
def fit(V, H=1.728, curl=((.42, .55, .35), (.42, .55, .35)), thumb=.25, hand=1.0, head=None, trunk=None, arm_fwd=0.):
    B = V[np.unique(Q)]; z0 = B[:, 2].min(); s = H/np.ptp(B[:, 2]); X = (V-[0, 0, z0])*s; P = {b: (pos(V, d['head'])-[0, 0, z0])*s for b, d in RIG.items()}; ox = (J('thigh_L')[0]+J('thigh_R')[0])/2-(P['thigh_l'][0]+P['thigh_r'][0])/2; X = X+[ox, 0, 0]; P = {k: v+[ox, 0, 0] for k, v in P.items()}; R0 = X[:N].copy(); W = wmat()
    # 1 照真人自己的关节转：胳膊放到我们的方向，腿并直
    T = {b: (np.eye(3), np.zeros(3)) for b in RIG}; par = {b: d['parent'] for b, d in RIG.items()} if 'parent' in RIG['pelvis'] else None
    def about(A, p): return A, p-A@p
    comp = lambda a, b: (a[0]@b[0], a[0]@b[1]+a[1])
    tw = {}; thc = None
    for q, S_ in (('l', '_L'), ('r', '_R')):
        sg = 1 if q == 'l' else -1; ua, el, wr = P['upperarm_'+q], P['lowerarm_'+q], P['hand_'+q]; d0 = J('farm'+S_)-J('uarm'+S_); e0 = J('hand'+S_)-J('farm'+S_)
        clav = about(axr((1, 0, 0), sg*-.07), P['clavicle_'+q]); T['clavicle_'+q] = clav; ua1 = clav[0]@ua+clav[1]; A1 = rot(el-ua, d0); T['upperarm_'+q] = (A1, ua1-A1@ua); el1 = A1@el+T['upperarm_'+q][1]
        A2 = rot(A1@(wr-el), e0)@A1; T['lowerarm_'+q] = (A2, el1-A2@el); wr1 = A2@wr+T['lowerarm_'+q][1]; e = e0/np.linalg.norm(e0)
        kn = A2@(P['index_01_'+q]-P['pinky_01_'+q]); kn = kn-(kn@e)*e; f = np.array([1., -.25*sg, 0]); f = f-(f@e)*e; ang = np.arctan2(np.cross(kn, f)@e, kn@f); tw[q] = (el1, wr1, e, ang); Rh = axr(e, ang)@A2; T['hand_'+q] = (Rh*hand, wr1-Rh@wr*hand)
        fd = Rh@(P['middle_01_'+q]-wr); fd /= np.linalg.norm(fd); ax = Rh@(P['index_01_'+q]-P['pinky_01_'+q]); ax = ax-(ax@fd)*fd; ax /= np.linalg.norm(ax); inn = np.cross(ax, fd); thc = thc or (-1. if inn[1]*sg < 0 else 1.); ax = ax if inn[1]*sg < 0 else -ax      # 绕指根那排转，往掌心（朝大腿）弯
        nn = np.cross(ax, fd); ang_ = lambda v: np.arctan2((v@np.cross(nn, fd)), v@fd)      # 张开的手指往中指收拢
        for k, fn in enumerate(('index', 'middle', 'ring', 'pinky', 'thumb')):
            pr = 'hand_'+q; c = curl[0 if q == 'l' else 1]; v_ = Rh@(P[f'{fn}_02_{q}']-P[f'{fn}_01_{q}']); cl = axr(nn, -(.80 if fn != 'thumb' else .42)*ang_(v_))
            for i in (1, 2, 3):
                b = f'{fn}_0{i}_{q}'; A, o = T[pr]; h_ = A@P[b]+o; a = c[i-1]*(1+.10*k) if fn != 'thumb' else thumb*(1, .8, .8)[i-1]; axx = ax if fn != 'thumb' else (ax*.35+fd*.94*thc*sg); A = axr(axx, a)@(cl if i == 1 else np.eye(3))@A; T[b] = (A, h_-A@P[b]); pr = b
        th, kn_, an = P['thigh_'+q], P['calf_'+q], P['foot_'+q]; t0 = J('shin'+S_)-J('thigh'+S_); A1 = rot(kn_-th, t0); T['thigh_'+q] = (A1, th-A1@th); k1 = A1@kn_+T['thigh_'+q][1]; low = J('foot'+S_)-J('shin'+S_); A2 = rot(A1@(an-kn_), low)@A1; T['calf_'+q] = (A2, k1-A2@kn_); a1 = A2@an+T['calf_'+q][1]; yaw = np.arctan2((P['ball_'+q]-an)[1], (P['ball_'+q]-an)[0]); Af = axr((0, 0, 1), sg*.10-yaw); T['foot_'+q] = (Af, a1-Af@an); T['ball_'+q] = T['foot_'+q]; P['_kn'+q], P['_an'+q] = k1, a1; P['_ua'+q], P['_el'+q], P['_wr'+q] = ua1, el1, wr1
    O = np.zeros((N, 3)); tot = np.zeros(N); w31 = np.zeros((N, 31))
    for b, (A, t) in T.items():
        w = W.get(b)
        if w is None: continue
        O += w[:, None]*(R0@A.T+t); tot += w; w31[:, I[MAP.get(b) or 'hand'+('_L' if b.endswith('_l') else '_R')]] += w
    O /= np.maximum(tot, 1e-9)[:, None]; w31 /= np.maximum(w31.sum(1), 1e-9)[:, None]
    for q in 'lr':
        a, b, e, ang = tw[q]; t = np.clip(((O-a)@e)/np.linalg.norm(b-a), 0, 1); th = ang*sm(t)*W['lowerarm_'+q][:N]
        for j in np.where(np.abs(th) > 1e-4)[0]: O[j] = a+axr(e, th[j])@(O[j]-a)
    hands = sum(W[b] for b in W if any(b.startswith(f) for f in ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))); hd = W['head']; keep = np.clip(hands+hd, 0, 1)[:, None]; M_ = mush(R0, O, 26); O = O*keep+M_*(1-keep)
    # 2 躯干往后收：肩、头对到我们的骨头上
    zs = trunk or [(.0, 0), (.80, -.004), (.95, -.012), (1.05, -.020), (1.20, -.032), (1.36, -.043), (1.46, -.050), (1.54, -.061), (1.62, -.068), (2., -.068)]; tz = np.array(zs); armw = sum(w31[:, I[n+s]] for n in ('uarm', 'farm', 'hand') for s in ('_L', '_R')); body = 1-armw; dx = np.interp(O[:, 2], tz[:, 0], tz[:, 1]); legw = sum(w31[:, I[n+s]] for n in ('thigh', 'shin', 'foot', 'toe') for s in ('_L', '_R')); O[:, 0] += dx*body*(1-legw*0)
    # 3 胳膊、腿：关节挪到我们的骨头上（顺着骨头伸缩）
    D = np.zeros((N, 3)); shift = lambda z: np.interp(z, tz[:, 0], tz[:, 1])
    for q, S_ in (('l', '_L'), ('r', '_R')):
        ua, el, wr = P['_ua'+q], P['_el'+q], P['_wr'+q]; j0, j1, j2 = J('uarm'+S_), J('farm'+S_), J('hand'+S_); sg = 1 if q == 'l' else -1; j0 = j0+[0, -.004*sg, -.012]
        t1 = np.clip(((O-ua)@(el-ua))/((el-ua)@(el-ua)), 0, 1)[:, None]; t2 = np.clip(((O-el)@(wr-el))/((wr-el)@(wr-el)), 0, 1)[:, None]; d = np.where(t2 > 0, (j1-el)*(1-t2)+(j2-wr)*t2, (j0-ua)*(1-t1)+(j1-el)*t1); aw = (w31[:, I['uarm'+S_]]+w31[:, I['farm'+S_]]+w31[:, I['hand'+S_]])[:, None]; D += d*aw
        th, kn, an = P['thigh_'+q], P['_kn'+q], P['_an'+q]; k0, k1 = J('shin'+S_), J('shin'+S_)+(J('foot'+S_)-J('shin'+S_))*(J('shin'+S_)[2]-an[2])/(J('shin'+S_)[2]-J('foot'+S_)[2]); t1 = np.clip(((O-th)@(kn-th))/((kn-th)@(kn-th)), 0, 1)[:, None]; t2 = np.clip(((O-kn)@(an-kn))/((an-kn)@(an-kn)), 0, 1)[:, None]; tj = J('thigh'+S_)*[1, 1, 0]+[0, 0, th[2]]; d = np.where(t2 > 0, (k0-kn)*(1-t2)+(k1-an)*t2, (tj-th)*(1-t1)+(k0-kn)*t1); lw = (w31[:, I['thigh'+S_]]+w31[:, I['shin'+S_]]+w31[:, I['foot'+S_]]+w31[:, I['toe'+S_]])[:, None]; D += d*lw
    D = smo(D, 10); O = O+D
    O = blank(O, w31)
    O[:, 2] -= O[np.unique(Q), 2].min(); return O, w31
def blank(O, w):
    """影子的脸：额头、鼻子、嘴唇、下巴的侧影留着，眼睛、嘴缝、耳朵眼抹平"""
    hd = w[:, I['head']] > .5; h0 = O[hd]; zt = h0[:, 2].max(); y = np.abs(O[:, 1]); fr = O[:, 0] > h0[:, 0].mean()+.02; ey = np.exp(-((O[:, 2]-(zt-.105))/.020)**2)*sm((y-.008)/.010)*sm((.060-y)/.015)*fr; mo = np.exp(-((O[:, 2]-(zt-.172))/.016)**2)*sm((y-.006)/.012)*sm((.045-y)/.015)*fr; m = np.clip(ey+.7*mo, 0, 1)*hd; X = O.copy()
    for _ in range(60): X = X+(m*.6)[:, None]*(AD@X-X)
    return X
def sect(O, w, z, h=.012):
    tr = w[:, [I[n] for n in ('hips', 'spine', 'chest', 'neck', 'head', 'shoulder_L', 'shoulder_R')]].sum(1) > .6; m = (np.abs(O[:, 2]-z) < h) & tr; return O[m, 0].min()*100, O[m, 0].max()*100, np.abs(O[m, 1]).max()*100
if __name__ == '__main__':
    import shape
    from look import *
    V = shape.person(); O, w = fit(V); print('高', O[np.unique(Q), 2].max())
    for z in (1.6, 1.45, 1.40, 1.35, 1.30, 1.25, 1.2, 1.1, 1.0, .92): a, b, c = sect(O, w, z); print(z, '前后 %.1f (%.1f..%.1f) 半宽 %.1f' % (b-a, a, b, c))
    np.savez(paths.WORK/'body.npz', V=O, Q=Q, w=w); Of, wf = fit(V, curl=((1.10, 1.45, .95), (1.10, 1.45, .95)), thumb=.55); np.savez(paths.WORK/'body_fist.npz', V=Of, Q=Q, w=wf)
    ims = [clayview(O, Q, y, 0, 420, 700, cz=.88, scale=.72) for y in (0, 90, 45, 180)]+[clayview(Of, Q, a, 0, 420, 700, cz=.84, cx=.06, scale=2.6) for a in (0, 60)]; Image.fromarray(np.asarray(strip(ims))).save(paths.WORK/'body.png')
