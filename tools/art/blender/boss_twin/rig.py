"""上骨架。rig.py w|m   约 10 秒，先跑过 build.py、bake.py。存成 pack/w_骨.npz、m_骨.npz。

坐标换成动作用的：x 朝前、y 朝左、z 朝上，单位米，脚踩 z=0。骨头朝向一律记“相对静止姿势转了多少”，静止时都是单位阵，只存头和尾。
骨头的名字、次序、布点的排法和裁缝那只的 tailor_rig.npz 一样，她的动作引擎（boss_tailor/engine.py）换个文件就能用：
  身子和手指 52 根；裙摆 skL、skR 各 8 行 5 列（列 0 = 前沿，4 = 后衩）；前襟 tg 5×1（这两个人都没有，占位，不带任何点）；头发 hr 6×5（她是五缕垂丝，他没有）。
另外多存了一些每个人不一样的尺寸：身高、脚的几个点、拳心、胸口、挡布的胶囊粗细，见最后的 np.savez。"""
import sys, time, pickle, numpy as np
from scipy import sparse
from scipy.spatial import cKDTree
from sdfkit import curve, unit
from bake import W as PK
from refs import VIEW
def sm(u): u = np.clip(u, 0, 1); return u*u*(3-2*u)
SPEC = dict(
 w=dict(K=2.50/888., GZ=950, hip=(0, 6, 424), spine=(0, 3, 366), chest=(0, 4, 300), neck=(0, 9, 186), head=(0, 4, 160), top=(0, 6, 58),
        clav=(13, 12, 200), sho=(60, 28, 216), elb=(107, 30, 320), wri=(177, 27, 446), thi=(37, 5, 432), kne=(32, -11, 640), ank=(21.5, -3, 846), ball=(18.6, -24, 940), tip=(17.5, -57, 948), heel=(21, 22, 950), w_t=[34, 40, 16, 14], w_a=[15, 9], w_l=[24, 15, 9], cross=(470, 414)),
 m=dict(K=2.60/883., GZ=947, hip=(0, 6, 432), spine=(0, 6, 368), chest=(0, 8, 296), neck=(0, 13, 182), head=(0, 8, 152), top=(0, 8, 60),
        clav=(16, 14, 192), sho=(98, 27, 205), elb=(139, 53, 306), wri=(229, 26, 408), thi=(38, 5, 442), kne=(72, 1, 665), ank=(83, 10, 868), ball=None, tip=None, heel=None, w_t=[34, 38, 15, 13], w_a=[17, 9], w_l=[28, 17, 9], cross=(486, 424)))
def chain(p, pts, width, shift=None):
    """一串关节，中间每个关节按角平分面过渡，返回每一段的权重。"""
    pts = [np.asarray(q, float) for q in pts]; n = len(pts)-1; t = np.ones((len(p), n+1)); t[:, n] = 0
    for k in range(1, n): nn = unit(unit(pts[k]-pts[k-1])+unit(pts[k+1]-pts[k])); t[:, k] = sm(((p-pts[k])@nn-(shift[k-1] if shift else 0)+width[k-1])/(2*width[k-1]))
    out = np.zeros((len(p), n)); acc = np.ones(len(p))
    for k in range(n): out[:, k] = acc*(1-t[:, k+1] if k < n-1 else 1); acc = acc*t[:, k+1]
    return out
def soften(W, F, sel, it, lam=.6):
    """在同一块表面上把权重揉匀。"""
    n = len(W); f = F[sel[F].all(1)]; e = np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.vstack([e, e[:, ::-1]]); M = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); M.data[:] = 1; d = np.maximum(np.asarray(M.sum(1)).ravel(), 1); M = sparse.diags(1/d)@M; keep = (np.asarray(M.sum(1)).ravel() > 0) & sel
    for _ in range(it): w2 = M@W; W[keep] = W[keep]*(1-lam)+w2[keep]*lam
    return W
def cloth_nodes(sheet, rows, cols):
    """布面 (行, 列, 3) 上按弧长取 8×5 个布点，返回 点、每行在哪（0..1）。"""
    nv, nu = sheet.shape[:2]; i = np.array(rows)*(nv-1); j = np.array(cols)*(nu-1); a = np.floor(i).astype(int).clip(0, nv-2); b = np.floor(j).astype(int).clip(0, nu-2); u, v = (i-a)[:, None, None], (j-b)[None, :, None]; S = lambda x, y: sheet[np.ix_(x, y)]; return S(a, b)*(1-u)*(1-v)+S(a+1, b)*u*(1-v)+S(a, b+1)*(1-u)*v+S(a+1, b+1)*u*v
def lin(v, k): k = np.asarray(k, float); i = np.clip(np.searchsorted(k, v, side='right')-1, 0, len(k)-2); return i, np.clip((v-k[i])/(k[i+1]-k[i]), 0, 1)
def main(who):
    t0 = time.time(); S = SPEC[who]; K, GZ = S['K'], S['GZ']; P_ = pickle.load(open(PK+who+'_成.pkl', 'rb')); low = {p['name']: p for p in pickle.load(open(PK+who+'_轻.pkl', 'rb'))}; det = {p['name']: p for p in pickle.load(open(PK+who+'_细.pkl', 'rb'))}
    E = lambda p: (lambda p: np.stack([-p[..., 1], p[..., 0], GZ-p[..., 2]], -1)*K)(np.asarray(p, float)); M2E = lambda V: (lambda V: np.stack([-V[..., 1], V[..., 0], V[..., 2]], -1)*K)(np.asarray(V, float)); flip = lambda p, s: np.asarray(p, float)*[1, s, 1]
    B = []; bone = lambda n, p, h, t: B.append((n, p, np.array(h, float), np.array(t, float))); hip, spi, che, nec, hea, top = [E(S[k]) for k in ('hip', 'spine', 'chest', 'neck', 'head', 'top')]
    if who == 'w':
        import white_arm as A; ball, tip, heel = (E(S[k]) for k in ('ball', 'tip', 'heel'))
    else: import black_body as A; ball, tip, heel = (M2E(np.asarray(A.bp(s, r, 0.))) for s, r in ((70, 938), (121, 946), (-1, 947)))
    F_ = fingers(A, M2E)
    bone('root', '', (hip[0], 0, 0), (hip[0], 0, .3)); bone('hips', 'root', hip, spi); bone('spine', 'hips', spi, che); bone('chest', 'spine', che, nec); bone('neck', 'chest', nec, hea); bone('head', 'neck', hea, top); HF = {}; cla, sho, elb, wri, thi, kne, ank = (E(S[k]) for k in ('clav', 'sho', 'elb', 'wri', 'thi', 'kne', 'ank'))
    for s, g in (('L', 1.), ('R', -1.)):
        f = lambda p: flip(p, g); bone('shoulder_'+s, 'chest', f(cla), f(sho)); bone('uarm_'+s, 'shoulder_'+s, f(sho), f(elb)); bone('farm_'+s, 'uarm_'+s, f(elb), f(wri)); bone('hand_'+s, 'farm_'+s, f(wri), f(F_['mid'][3])); bone('thigh_'+s, 'hips', f(thi), f(kne)); bone('shin_'+s, 'thigh_'+s, f(kne), f(ank)); bone('foot_'+s, 'shin_'+s, f(ank), f(ball)); bone('toe_'+s, 'foot_'+s, f(ball), f(tip))
        Y = unit(f(F_['mid'][0])-f(wri)); Z = unit(f(F_['idx'][0])-f(F_['pky'][0])); Z = unit(Z-Y*(Z@Y)); HF[s] = np.stack([np.cross(Y, Z), Y, Z], 1)
        for n in ('idx', 'mid', 'rng', 'pky', 'thb'):
            q = [f(p) for p in F_[n]]
            for k in range(3): bone(f'{n}{k+1}_{s}', ('hand_'+s) if k == 0 else f'{n}{k}_{s}', q[k], q[k+1])
    nb0 = len(B); C5 = [0, .25, .5, .75, 1.]; R8 = [0, .15, .30, .45, .60, .74, .87, 1.]; cl = '裙右' if who == 'w' else '摆右'; d = det[cl]; nv, nu = d['nv'], d['nu']; G = {}
    out_sheet = M2E(d['V'][:nv*nu].reshape(nv, nu, 3)); L8 = cloth_nodes(out_sheet, R8, C5)      # 先是她右边（y<0）
    G['skL'], G['skR'] = L8*[1, -1, 1], L8; z = np.linspace(hip[2], hip[2]*.6, 5); G['tg'] = np.stack([np.full(5, hip[0]+.12), np.zeros(5), z], 1)[:, None]; G['hr'] = hair_nodes(who, E, hea, top)
    PAR = dict(skL='hips', skR='hips', tg='hips', hr='head'); GI = {}
    for k in ('skL', 'skR', 'tg', 'hr'):
        a, b = G[k].shape[:2]; GI[k] = np.arange(a*b).reshape(a, b)+len(B)
        for j in range(a):
            for i in range(b): bone(f'{k}_{j}_{i}', PAR[k] if j == 0 else f'{k}_{j-1}_{i}', G[k][j, i], G[k][j+1, i] if j < a-1 else G[k][j, i]+(G[k][j, i]-G[k][j-1, i])*.5)
    bn = [b[0] for b in B]; bi = {n: k for k, n in enumerate(bn)}; H = np.array([b[2] for b in B]); TT = np.array([b[3] for b in B]); par = np.array([bi[b[1]] if b[1] else -1 for b in B]); assert (par[1:] < np.arange(1, len(B))).all()
    # ------------------------------------------------ 权重：贴图接缝两边的点合起来算
    Vs, Fs, Ns, Us, pn, ats, o = [], [], [], [], [], [], 0
    for i, p in enumerate(P_): Vs.append(p['V']); Fs.append(p['F']+o); Ns.append(p['N']); Us.append(p['UV']); pn.append(np.full(len(p['V']), i)); ats.append(p['at']); o += len(p['V'])
    V, F, N, UV, pid, at = np.vstack(Vs), np.vstack(Fs), np.vstack(Ns), np.vstack(Us), np.concatenate(pn), np.concatenate(ats); P = M2E(V); n = len(P); W = np.zeros((n, len(B)), np.float32); I = lambda *k: [bi[q] for q in k]; mm = K*1.; key = np.c_[pid, np.round(V*200).astype(np.int64)]; _, rep, wid = np.unique(key, axis=0, return_index=True, return_inverse=True); wid = wid.ravel(); fw = wid[F]
    X, Y_, row = V[:, 0], V[:, 1], GZ-V[:, 2]
    def torso(m):      # 腰、胸、脖子、头
        c = chain(P[m], [hip-[0, 0, .2], spi, che, nec, hea, top], [w*mm for w in S['w_t']]); w = np.zeros((m.sum(), len(B)), np.float32); w[:, I('hips', 'spine', 'chest', 'neck', 'head')] = c; return w
    def shoulders(m, w):      # 肩头：跟一点锁骨，再往外跟上臂
        for s, g in (('L', 1.), ('R', -1.)): q = flip(P[m], g); u = sm((q[:, 1]-cla[1]*1.5)/(sho[1]-cla[1]*1.5))*sm((q[:, 2]-(sho[2]-.24))/.16)*sm((nec[2]+.06-q[:, 2])/.07); w *= (1-u*.85)[:, None]; w[:, bi['shoulder_'+s]] += u*.85
        return w
    def legs(m, w=None, low_only=False):
        a, b = S['cross']; th = sm((row[m]-b)/(a-b)) if not low_only else np.ones(m.sum()); sl = np.where(row[m] > a+6, (X[m] > 0)*1., sm((X[m]+7)/14.)); w = (w if w is not None else np.zeros((m.sum(), len(B)), np.float32)); w *= (1-th)[:, None]
        for s, g, k in (('L', 1., sl), ('R', -1., 1-sl)):
            fl = lambda p: flip(p, g); J = [fl(q) for q in (thi+(thi-kne)*.5, kne, ank, ball, tip)]; c = chain(P[m], J, [q*mm for q in S['w_l']]); fw_ = unit((fl(tip)-fl(heel))*[1, 1, 0]); toe = sm(((P[m]-fl(ball))@fw_+7*mm)/(14*mm))*(row[m] > row_ank+20); ft = c[:, 2]+c[:, 3]
            for nm, v in (('thigh_', c[:, 0]), ('shin_', c[:, 1]), ('foot_', ft*(1-toe)), ('toe_', ft*toe)): w[:, bi[nm+s]] += th*k*v
        return w
    row_ank = S['ank'][2]
    def arm(m, s, rigid=None, top=None):      # 上臂、小臂、手
        g = 1. if s == 'L' else -1.; q = flip(P[m], g); c = chain(q, [sho-(elb-sho)*.5, elb, wri, F_['mid'][0]], [k*mm for k in S['w_a']]); w = np.zeros((m.sum(), len(B)), np.float32); w[:, I('uarm_'+s, 'farm_'+s, 'hand_'+s)] = c
        if top is not None: u = 1-sm(((q-sho)@unit(elb-sho)+top[0]*mm)/((top[0]+top[1])*mm)); w *= (1-u)[:, None]; w[:, bi['shoulder_'+s]] += u
        return w
    def hand(m, s):
        g = 1. if s == 'L' else -1.; q = flip(P[m], g); w = arm(m, s); D, C = [], []
        for k, j in F_.items():
            j = np.array(j); best = np.full(len(q), 9.)
            for u, v in zip(j[:-1], j[1:]): e = v-u; t = np.clip((q-u)@e/(e@e), 0, 1); best = np.minimum(best, np.linalg.norm(q-u-e*t[:, None], axis=1))
            ln = np.linalg.norm(j[1]-j[0]); D.append(best); C.append(chain(q, [j[0]-(j[1]-j[0])*1.2, *j], [ln*.24, ln*.18, ln*.15]))
        D = np.stack(D, 1); a4 = D[:, :4].argmin(1); wr = wri; hl = np.linalg.norm(F_['mid'][0]-wr); th = (D[:, 4] < D[:, :4].min(1)*.92) & (D[:, 4] < hl*.42); who_ = np.where(th, 4, a4); hw = w[:, bi['hand_'+s]].copy(); w[:, bi['hand_'+s]] = 0
        for k, nm in enumerate(F_):
            z = who_ == k; fade = sm((hl*.40-D[:, 4])/(hl*.18)) if nm == 'thb' else np.ones(len(q)); w[z, bi['hand_'+s]] += hw[z]*(1-(1-C[k][z, 0])*fade[z])
            for j in range(3): w[z, bi[f'{nm}{j+1}_{s}']] += hw[z]*C[k][z, j+1]*fade[z]
        return w
    def grid(m, k, r, c):      # 布：双线性
        w = np.zeros((m.sum(), len(B)), np.float32); a, u = lin(r, R8); b, v = lin(c, C5); G_ = GI[k]; z = np.arange(m.sum())
        for i, j, q in ((a, b, (1-u)*(1-v)), (a+1, b, u*(1-v)), (a, b+1, (1-u)*v), (a+1, b+1, u*v)): np.add.at(w, (z, G_[i, j]), q)
        return w
    smooth_, hands_ = np.zeros(n, bool), np.zeros(n, bool)
    for i, p in enumerate(P_):
        m = pid == i; nm = p['name']; k = p['kind']; s = 'R' if '右' in nm else 'L'
        if k in ('body', 'pants'): w = torso(m); w = shoulders(m, w) if k == 'body' else w; W[m] = legs(m, w); smooth_ |= m
        elif k in ('coat', 'shirt'): W[m] = shoulders(m, torso(m)); smooth_ |= m
        elif k in ('lapel', 'collar', 'tog'): W[m] = copy_from(P, W, pid, P_, m, '外套')
        elif k in ('head', 'mask', 'hair', 'thread'): W[m] = torso(m) if k == 'head' else head_only(m, W, bi); smooth_ |= m if k == 'head' else False
        elif k == 'curl': W[m] = curl_weights(P[m], row[m], G['hr'], GI['hr'], bi, len(B))
        elif k == 'shard': W[m, bi['hips']] = 1
        elif k == 'sleeve': W[m] = arm(m, s, top=(14, 16) if who == 'w' else (10, 34)); smooth_ |= m
        elif k == 'core' and nm[0] == '肘': W[m, bi['uarm_'+s]] = W[m, bi['farm_'+s]] = .5
        elif k == 'core': W[m] = arm(m, s)
        elif k == 'arm': own = p['own'] if p['own'] is not None else np.full(m.sum(), int(nm[1])-1); w = np.zeros((m.sum(), len(B)), np.float32); w[own == 0, bi['uarm_'+s]] = 1; w[own > 0, bi['farm_'+s]] = 1; W[m] = w      # 碎瓷臂甲一节一节是硬的：第一节跟上臂，其余跟小臂
        elif k == 'cuff': W[m, bi['farm_'+s]] = 1
        elif k == 'hand': W[m] = hand(m, s); hands_ |= m
        elif k in ('shoe', 'boot'): W[m] = legs(m, low_only=True); smooth_ |= m if k == 'boot' else False
        elif k in ('skirt', 'tail'):
            a, b = np.divmod(at[m] % (nv*nu), nu); w = grid(m, 'sk'+s, a/(nv-1.), b/(nu-1.)); z = row[m]
            if k == 'tail': f = sm((bc_seam()-z)/40.)*sm((b/(nu-1.)-.80)/.15); w *= (1-f)[:, None]; w[:, bi['hips']] += f      # 他的后摆在腰下一截是缝死的
            W[m] = w
        elif k in ('flap', 'horn'): W[m] = -1
        else: raise ValueError(k)
    for i, p in enumerate(P_):      # 垂着的小布条：上头在哪，整条就跟那一处的摆
        if p['kind'] in ('flap', 'horn'): m = pid == i; j = next(q for q, r in enumerate(P_) if r['name'] == '摆'+p['name'][2]); tj = pid == j; t = cKDTree(P[tj]); top_ = P[m][np.argsort(-P[m][:, 2])[:4]].mean(0); W[m] = W[tj][t.query(top_)[1]]
    w = W[rep]; w = soften(w, fw, smooth_[rep], 10); w = soften(w, fw, hands_[rep], 2); W = w[wid]; tot = W.sum(1); assert (tot > .97).all(), {P_[i]['name']: float(tot[pid == i].min()) for i in np.unique(pid[tot <= .97])}
    ix = np.argsort(-W, axis=1)[:, :4].astype(np.int16); ww = np.take_along_axis(W, ix.astype(int), 1); print('四根以外丢掉的', round(float((1-ww.sum(1)/tot).max()), 3)); ww /= ww.sum(1, keepdims=True)
    hr = np.linalg.norm; thr = lambda a, k: float(k*mm); caps = dict(w=[27, 19, 18, 13, 11, 8, 40, 32, 34, 20], m=[32, 24, 24, 19, 17, 12, 46, 40, 46, 24])[who]; f3 = lambda p: np.array(p, float)
    # 拳心：握着东西时那根柄从哪过（手的坐标系里），鞋底轮廓：相对前脚掌
    R = HF['L']; pc = (F_['idx'][0]+F_['rng'][0])/2; palm = np.array([.031 if who == 'w' else .037, (R.T@(pc-wri))[1]*.88, 0.]); sd = [p for p in P_ if p['kind'] in ('shoe', 'boot') and '左' in p['name']][0]; Q = M2E(sd['V']); so = Q[Q[:, 2] < 4.5*mm]-ball*[1, 1, 0]
    np.savez(PK+who+'_骨.npz', P=P.astype(np.float32), F=F.astype(np.int32), N=np.stack([-N[:, 1], N[:, 0], N[:, 2]], 1).astype(np.float32), L=np.array([p['name'] for p in P_])[pid], UV=UV.astype(np.float32), FUV=UV[F].astype(np.float32), FC=np.full((len(F), 3), .7, np.float32), wi=ix, ww=ww.astype(np.float32), H=H, TT=TT, bn=np.array(bn), par=par, hfL=HF['L'], hfR=HF['R'], nbody=nb0, scale=K, height=top[2], **{'grid_'+k: v for k, v in GI.items()},
             ball=ball, tip=tip, heel=heel, palm=palm, chest_ref=np.array([sho[0], 0, sho[2]-.02]), brow=E((0, -30 if who == 'w' else -34, 108)), caps=np.array(caps)*mm, sole=so.astype(np.float32), joint_note=np.array(['ball、tip、heel 是左脚的，右脚把 y 取负；palm 在手的坐标系里；caps 依次是 大腿上、大腿下、小腿上、小腿下、脚跟、脚尖、胯、腰、胸、脖子 的半径（米）；sole 是鞋底的点，相对左脚前脚掌中心']))
    print(who, '骨头', len(B), '（身子和手指', nb0, '） 点', n, '面', len(F), round(time.time()-t0, 1), '秒')
def bc_seam(): return 566.
def head_only(m, W, bi): w = np.zeros((m.sum(), W.shape[1]), np.float32); w[:, bi['head']] = 1; return w
def copy_from(P, W, pid, P_, m, name):
    j = next(q for q, r in enumerate(P_) if r['name'] == name); t = pid == j; d, i = cKDTree(P[t]).query(P[m], k=4); w = 1/(d+1e-4)**2; w /= w.sum(1, keepdims=True); return np.einsum('ij,ijk->ik', w, W[t][i])
def fingers(A, M2E):
    """手指关节（左手，米）：每根四个点，指根 → 指尖；拇指从掌根算起。"""
    return {k: M2E(A.J3(k)[-4:]) for k in ('idx', 'mid', 'rng', 'pky', 'thb')}
def hair_nodes(who, E, hea, top):
    """她：五缕垂丝，从左到右五列，每列六个点。他：占位。"""
    if who == 'm': y = np.linspace(-.1, .1, 5); return np.array([[(hea[0]-.12, v, hea[2]+.1-.05*j) for v in y] for j in range(6)])
    import white_head as wh; Q = []
    for k in (0, 4, 6, 5, 1): X = curve(E(np.array(wh.WISP[k][0], float)), n=200); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; u = np.linspace(0, s[-1], 6); Q.append(np.stack([np.interp(u, s, X[:, c]) for c in range(3)], 1))
    return np.stack(Q, 1)
def curl_weights(P, row, G, GI, bi, nb):
    """发缕：绝大部分跟头走；垂下来的几丝跟自己那一列布点，越往下越活。"""
    w = np.zeros((len(P), nb), np.float32); best = np.full(len(P), 9.); col = np.zeros(len(P), int); par = np.zeros(len(P))
    for i in range(G.shape[1]):
        for j in range(G.shape[0]-1): a, b = G[j, i], G[j+1, i]; e = b-a; t = np.clip((P-a)@e/(e@e), 0, 1); d = np.linalg.norm(P-a-e*t[:, None], axis=1); z = d < best; best[z] = d[z]; col[z] = i; par[z] = j+t[z]
    free = (best < .022) & (row > 112); w[:, bi['head']] = 1; a = np.minimum(par.astype(int), G.shape[0]-2); u = par-a; k = np.flatnonzero(free); w[k] = 0; np.add.at(w, (k, GI[a[k], col[k]]), 1-u[k]); np.add.at(w, (k, GI[a[k]+1, col[k]]), u[k]); return w
if __name__ == '__main__': main(sys.argv[1])
