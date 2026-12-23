"""骨架：关节定在哪、每个点跟着哪几根骨头走。
  python skel.py      结果存 pack/绑骨.npz
存的坐标换成动作引擎（../anim/body3.py）那套：x 朝前，y 朝他左手，z 朝上，单位米。骨头名字也照它的，另加手指、脚尖、护肩、肘甲、线环、长衣和披风的布点。
静止姿势和三视图差一处：两条腿绕自己拧正了，脚尖笔直朝前（引擎里脚的朝向按这个算）。"""
import os
os.environ.setdefault('NUMBA_NUM_THREADS', '4')
import numpy as np, pickle, sys, time
from scipy.spatial import cKDTree
import form, blob, scene
from shell import unit
from atlas import PK
M = 1.9/721
P3 = lambda X, Y, y: np.array([X, Y, 738.-y], float)
def b3(P): P = np.asarray(P, float); return np.stack([-P[..., 1], P[..., 0], P[..., 2]], -1)*M      # 模型 → 引擎
def ss(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
FING = ('idx', 'mid', 'rng', 'pky'); SIDES = 'RL'
YAW = np.degrees(np.arctan2(26.5, 104.))          # 脚尖原来往外撇多少度
GRIP = (.020, .080)                               # 握的地方离手腕：往掌心、往指尖（米）。引擎里 PALM 要改成后面这个数
JOINT = dict(hips=(1, -4, 304), spine=(1, -2, 264), chest=(1, 2, 216), neck=(1, 5, 128), head=(1, -1, 95), top=(1, -8, 16), sh_R=(-13, 3, 142), sh_L=(15, 3, 142), ua_R=(-73, 15, 152), ua_L=(74, 15, 152), fa_R=(-109.5, 14.5, 256), fa_L=(118.5, 14.5, 259), th_R=(-27, -7, 311), th_L=(29, -7, 311), sn_R=(-49, -20.5, 497), sn_L=(52, -20.5, 497), ft_R=(-74.5, 8, 694), ft_L=(75.5, 8, 694), ring=(0, 128, 169))
def finger_joints():
    """两只手每根手指四个点（掌指关节、两个指节、指尖），拇指也是四个点。模型坐标。"""
    J = {}
    for s, n in (('R', '右手套壳'), ('L', '左手套壳')): J[s] = [np.asarray(j, float) for j in scene.load(n)['fn']['joints']]
    return J
def hand_axes(J, right):
    """手的坐标：y 从手腕指向四个指根中间，z 朝拇指那边（握刀时刀的方向），x = y×z（手背那边，右手）。"""
    K = np.mean([j[0] for j in J[:4]], 0); w = P3(-144.8 if right else 151.3, -9.8, 345.5); y = unit(K-w); z = J[0][0]-J[3][0]; z = unit(z-y*(z@y)); return w, np.stack([np.cross(y, z), y, z], 1), K
def straight():
    """拧正两条腿：绕着髋关节的竖轴转。返回 {R/L: (轴心 X, Y, 3x3)}。"""
    o = {}
    for s, e in (('R', 1), ('L', -1)): a = np.radians(YAW*e); c, n = np.cos(a), np.sin(a); o[s] = (np.array([*JOINT['th_'+s][:2], 0.]), np.array([[c, -n, 0], [n, c, 0], [0, 0, 1.]]))
    return o
def skeleton():
    """[(名字, 爹, 头, 尾, 3x3 静止朝向：y 顺着骨头)]，引擎坐标。"""
    j = {k: b3(P3(*v)) for k, v in JOINT.items()}; Q = {s: (b3(c), b3(R@np.eye(3))) for s, (c, R) in straight().items()}; S = straight(); B = []
    for s in SIDES:
        c, R = S[s]
        for k in ('th_', 'sn_', 'ft_'): j[k+s] = b3(R@(P3(*JOINT[k+s])-c)+c)
    X, Y, Z = np.eye(3)
    def fr(a, side): y = unit(a); z = unit(np.cross(side, y)) if abs(side@y) < .95 else X; x = np.cross(y, z); return np.stack([x, y, z], 1)
    def add(n, p, h, t, R=None, side=Y): h, t = np.asarray(h, float), np.asarray(t, float); B.append((n, p, h, t, fr(t-h, side) if R is None else R))
    add('root', None, [0, 0, 0], [0, 0, .2], np.stack([X, Z, -Y], 1)); add('hips', 'root', j['hips'], j['spine']); add('spine', 'hips', j['spine'], j['chest']); add('chest', 'spine', j['chest'], j['neck']); add('neck', 'chest', j['neck'], j['head']); add('head', 'neck', j['head'], j['top'])
    J = finger_joints(); G = {}
    for s in SIDES:
        w, H, K = hand_axes(J[s], s == 'R'); H = b3(H.T).T/M; H = np.stack([np.cross(H[:, 1], H[:, 2]), H[:, 1], H[:, 2]], 1); e = -1 if s == 'R' else 1; g = grip_point(J[s], s); wr = g-H@np.array([e*GRIP[0], GRIP[1], 0.]); G[s] = g
        add('shoulder_'+s, 'chest', j['sh_'+s], j['ua_'+s], side=X); add('uarm_'+s, 'shoulder_'+s, j['ua_'+s], j['fa_'+s]); add('farm_'+s, 'uarm_'+s, j['fa_'+s], wr); add('hand_'+s, 'farm_'+s, wr, wr+H[:, 1]*.085, H)
        for q, nm in zip(J[s], (*FING, 'thb')):
            q = b3(q)
            for k in range(3):
                y = unit(q[k+1]-q[k]); z = H[:, 2] if nm != 'thb' else np.cross(H[:, 0]*-e, y); z = unit(z-y*(z@y)); add(f'{nm}{k+1}_{s}', f'{nm}{k}_{s}' if k else 'hand_'+s, q[k], q[k+1], np.stack([np.cross(y, z), y, z], 1))
    for s in SIDES:
        a = j['ft_'+s]; add('thigh_'+s, 'hips', j['th_'+s], j['sn_'+s]); add('shin_'+s, 'thigh_'+s, j['sn_'+s], a); tip = np.array([a[0]+.195, a[1], .02]); add('foot_'+s, 'shin_'+s, a, tip); add('toe_'+s, 'foot_'+s, [a[0]+.122, a[1], .030], [a[0]+.195, a[1], .022])
    add('sword', 'hand_R', G['R'], G['R']-Z*.94, np.stack([X, -Z, Y], 1))
    for s in SIDES: add('utw_'+s, 'shoulder_'+s, j['ua_'+s], j['fa_'+s]); add('umid_'+s, 'shoulder_'+s, j['ua_'+s], j['fa_'+s]); add('ftw0_'+s, 'uarm_'+s, j['fa_'+s], G[s]); add('ftw1_'+s, 'farm_'+s, j['fa_'+s], G[s])      # 分摊拧劲：上臂根不拧、肘下不拧、腕上全拧
    for s in SIDES: add('paul_'+s, 'chest', j['ua_'+s], j['ua_'+s]+(j['fa_'+s]-j['ua_'+s])*.5); add('elbow_'+s, 'uarm_'+s, j['fa_'+s], j['fa_'+s]+unit(j['fa_'+s]-j['ua_'+s])*.1)
    add('ring', 'chest', j['ring'], j['ring']+X*.2, np.stack([Y, X, -Z], 1)); return B, G
def grip_point(J, s):
    """握着的柄从手心哪儿过（引擎坐标）：指根往指尖一点点、往掌心半根柄加半根手指。"""
    w, H, K = hand_axes(J, s == 'R'); e = -1 if s == 'R' else 1; k = np.mean([(j[0]-w)@H for j in J[:4]], 0); return b3(w+H@np.array([e*(e*k[0]+11.4), k[1]-1.2, k[2]]))
# ---------- 布点 ----------
COAT_Y = np.array([312, 366, 430, 502, 578, 654, 726.]); CAPE_Y = np.array([196, 252, 318, 392, 474, 560, 648, 728.])      # 第一排钉在腰上 / 背上，下面几排才会飘
COAT_S = np.r_[np.array([.012, .075, .15, .235, .325, .415, .494]), 1-np.array([.494, .415, .325, .235, .15, .075, .012])]      # 前面正中、背后正中都是开衩，两边各七列
CAPE_U = np.r_[-np.array([1., .72, .40, .06]), np.array([.06, .40, .72, 1.])]
def coat_nodes(): return form.coat(COAT_S[None], COAT_Y[:, None], 1.)
def cape_x(X, y): p = form.unsweep(np.stack([X, X*0, 738-y], -1).astype(float)); X, K = p[..., 0], form.key(form.CAPE, 738-p[..., 2]); return np.where(X < 0, -X/K[..., 1], X/K[..., 0])      # -1 右边沿，1 左边沿
def cape_nodes():
    out = np.zeros((len(CAPE_Y), len(CAPE_U), 3))
    for left, cs in ((False, range(4)), (True, range(4, 8))):
        G = form.cape(left, 40, 4.); y = 738-G[:, 0, 2]
        for i, v in enumerate(CAPE_Y):
            r = np.stack([[np.interp(v, y, G[:, k, c]) for k in range(40)] for c in range(2)], 1); u = cape_x(r[:, 0], np.full(40, v)); o = np.argsort(u)
            for c in cs: out[i, c] = [np.interp(CAPE_U[c], u[o], r[o, 0]), np.interp(CAPE_U[c], u[o], r[o, 1]), 738-v]
    return out
def grid_weights(a, b, A, Bc):
    """(a, b) 落在格子哪四个点之间：返回 (n,4) 点号和权。"""
    i = np.clip(np.searchsorted(A, a, side='right')-1, 0, len(A)-2); f = np.clip((a-A[i])/(A[i+1]-A[i]), 0, 1); j = np.clip(np.searchsorted(Bc, b, side='right')-1, 0, len(Bc)-2); g = np.clip((b-Bc[j])/(Bc[j+1]-Bc[j]), 0, 1); n = len(Bc); return np.stack([i*n+j, i*n+j+1, (i+1)*n+j, (i+1)*n+j+1], -1), np.stack([(1-f)*(1-g), (1-f)*g, f*(1-g), f*g], -1)
def coat_s(P):
    """每个点在长衣一圈上的位置 s（0 正前、.25 他的左侧）。"""
    y = np.clip(738-P[:, 2], 100, 725); s = np.linspace(0, 1, 721)[:-1]; o = np.empty(len(P)); r = np.round(y).astype(int)
    for k in np.unique(r): m = np.nonzero(r == k)[0]; C = form.coat(s, float(k), 1.)[:, :2]; o[m] = s[cKDTree(C).query(P[m, :2])[1]]
    return o
# ---------- 权重 ----------
def torso(P):
    """躯干按高低分给胸、腰、胯，靠近胳膊根的分一点给锁骨。壳和底下的身子用同一套数，才不会互相戳。返回 {骨头: 权}。"""
    y = 738-P[:, 2]; c = 1-ss(y, 192, 244); h = ss(y, 244, 296); sp = np.clip(1-c-h, 0, 1); out = dict(hips=h, spine=sp)
    for s, e in (('R', -1), ('L', 1)): k = .42*ss(P[:, 0]*e, 30, 68)*(1-ss(y, 158, 206))*(ss(y, 106, 126)*.6+.4); out['shoulder_'+s] = c*k; c = c-c*k
    out['chest'] = c; return out
def headish(P):
    """兜帽、后垂上沿：越往上越跟着头，下沿跟着胸口。前面挨着面罩的地方跟头走得低一些。"""
    y = 738-P[:, 2]-13*ss(-P[:, 1], 14, 36); h = 1-ss(y, 80, 112); c = ss(y, 90, 122); n = np.clip(1-h-c, 0, 1); return h, n, 1-h-n
def foot_field(P, s):
    """脚：离脚尖多远决定脚尖那节，离地多高决定脚踝。P 是还没拧正的模型坐标。"""
    f, _, z = blob.foot_local(P, s == 'R'); t = (1-ss(f, 22, 40))*(1-ss(z, 30, 44)); k = ss(z+.10*(f-74), 32, 60); return t*(1-k), (1-t)*(1-k), k
def hand_field(P, J, s):
    """手套和里头的手：手掌、每节手指。返回 (n, 1+15)：0 是手掌，后面一根手指三节。"""
    w, H, K = hand_axes(J, s == 'R'); n = len(P); out = np.zeros((n, 16), np.float32); D = np.empty((n, 5)); L = np.empty((n, 5)); rad = (4.8, 5., 4.7, 4.1, 6.2)
    for i, q in enumerate(J):
        best = np.full(n, 1e9); at = np.zeros(n); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        for k in range(3):
            a, d = q[k], q[k+1]-q[k]; t = (P-a)@d/(d@d); t = np.clip(t, 0 if k else -.6, 1 if k < 2 else 3); r = np.linalg.norm(P-a-t[:, None]*d, axis=1); m = r < best; best[m] = r[m]; at[m] = l[k]+t[m]*(l[k+1]-l[k])
        D[:, i] = best/rad[i]; L[:, i] = at
    m4 = np.exp(-(D[:, :4]-D[:, :4].min(1, keepdims=True))/.16); m4 /= m4.sum(1, keepdims=True); th = ss(D[:, :4].min(1)-D[:, 4], -.12, .55)*ss(L[:, 4], 3., 11.)
    for i in range(5):
        q = J[i]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; g = m4[:, i]*(1-th) if i < 4 else th; a = L[:, i]; r = rad[i]*.85; b0 = ss(a, -1.2-r*.4, 2.2) if i < 4 else 1.; b1, b2 = ss(a, l[1]-r*.7, l[1]+r*.7), ss(a, l[2]-r*.7, l[2]+r*.7); out[:, 1+3*i] += g*b0*(1-b1); out[:, 2+3*i] += g*b0*b1*(1-b2); out[:, 3+3*i] += g*b0*b1*b2; out[:, 0] += g*(1-b0)
    return out
def heat(V, F, bones, names):
    """Blender 的“热量”自动权重（只给壳底下那具完整的身子用）。V 引擎坐标。"""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; me = bpy.data.meshes.new('b'); me.from_pydata(V.tolist(), [], F.tolist()); ob = bpy.data.objects.new('b', me); sc.collection.objects.link(ob); ar = bpy.data.armatures.new('a'); ao = bpy.data.objects.new('a', ar); sc.collection.objects.link(ao); bpy.context.view_layer.objects.active = ao; bpy.ops.object.mode_set(mode='EDIT')
    for n, p, h, t, R in bones:
        if n in names: e = ar.edit_bones.new(n); e.head, e.tail = h, t
    bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); ao.select_set(True); bpy.context.view_layer.objects.active = ao; bpy.ops.object.parent_set(type='ARMATURE_AUTO'); gn = {g.index: g.name for g in ob.vertex_groups}; w = np.zeros((len(V), len(names)), np.float32); ix = {n: k for k, n in enumerate(names)}
    for v in me.vertices:
        for g in v.groups: w[v.index, ix[gn[g.group]]] = g.weight
    return w
def smooth_w(w, V, F, it, lam=.5):
    """权重在网格上抹匀（按位置并点，缝两边一样）。"""
    from scipy.sparse import coo_matrix
    _, i = np.unique(np.round(V, 3), axis=0, return_inverse=True); i = i.ravel(); n = i.max()+1; e = np.unique(np.sort(i[np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])], 1), axis=0); e = e[e[:, 0] != e[:, 1]]; A = coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr(); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); use = np.nonzero(w.any(0))[0]; c = np.bincount(i, minlength=n); q = np.stack([np.bincount(i, w[:, k], n)/c for k in use], 1)
    for _ in range(it): q = q*(1-lam)+(A@q)/d[:, None]*lam
    o = np.zeros_like(w); o[:, use] = q[i]; return o
def along(P, bones, a, b):
    """顺着一根骨头走到几成（0 头，1 尾）。P 引擎坐标。"""
    p, q = (next(x[2] for x in bones if x[0] == n) for n in (a, b)); d = q-p; return (P-p)@d/(d@d)
def untwist(w, ix, P, bones):
    """拧劲摊开：胳膊拧的时候，肩头、肘下那一截不跟着拧，手腕那一截全拧，中间各一半，袖子才不会拧成麻花。"""
    for s in SIDES:
        t, u = along(P, bones, 'uarm_'+s, 'farm_'+s), along(P, bones, 'farm_'+s, 'hand_'+s); a, b = w[:, ix['uarm_'+s]].copy(), w[:, ix['farm_'+s]].copy(); k, l = 1-ss(t, .05, .48), ss(t, .52, .95); k0, k1 = 1-ss(u, 0, .48), ss(u, .52, 1.); w[:, ix['uarm_'+s]] = a*l; w[:, ix['utw_'+s]] += a*k; w[:, ix['umid_'+s]] += a*(1-k-l); w[:, ix['farm_'+s]] = b*(1-k0-k1); w[:, ix['ftw0_'+s]] += b*k0; w[:, ix['ftw1_'+s]] += b*k1
def build():
    t0 = time.time(); z = np.load(PK+'整身.npz'); V, F, pc = z['V'].astype(float), z['F'], z['piece']; bones, G = skeleton(); J = finger_joints(); body = [b[0] for b in bones]; coat = [f'coat{r}_{c}' for r in range(1, len(COAT_Y)) for c in range(len(COAT_S))]; cape = [f'cape{r}_{c}' for r in range(1, len(CAPE_Y)) for c in range(len(CAPE_U))]; names = body+coat+cape; ix = {n: k for k, n in enumerate(names)}; ps = list(dict.fromkeys(pc)); ip = {n: k for k, n in enumerate(ps)}; own = np.full(len(V), -1); own[F.ravel()] = np.repeat([ip[p] for p in pc], 3); at = lambda *n: np.nonzero(np.isin(own, [ip[k] for k in n if k in ip]))[0]; w = np.zeros((len(V), len(names)), np.float32); done = np.zeros(len(V), bool)
    # 1. 底下那具身子：Blender 自动权重，躯干、手、脚换成按位置算的那几套
    m = at('黑影身子'); B, inv = np.unique(np.round(V[m], 4), axis=0, return_inverse=True); r = np.full(len(V), -1); r[m] = inv.ravel(); fb = r[F[pc == '黑影身子']]; fb = fb[(fb[:, 0] != fb[:, 1]) & (fb[:, 1] != fb[:, 2]) & (fb[:, 0] != fb[:, 2])]; hb = [n for n in body if n.split('_')[0] in ('hips', 'spine', 'chest', 'neck', 'head', 'shoulder', 'uarm', 'farm', 'hand', 'thigh', 'shin', 'foot')]; hw = heat(b3(B), fb, [(n, p, bent(h, n), bent(t, n), R) for n, p, h, t, R in bones], hb); print(f'  自动权重 {time.time()-t0:.0f}s，没分到的点 {(hw.sum(1) < .01).sum()}')
    hw /= np.maximum(hw.sum(1, keepdims=True), 1e-6); h = lambda n: hw[:, hb.index(n)]; bw = np.zeros((len(B), len(names)), np.float32); T = torso(B); mid = h('hips')+h('spine')+h('chest')+h('shoulder_R')+h('shoulder_L')
    for n in hb:
        if n not in T and n.split('_')[0] not in ('foot', 'hand', 'shin', 'farm'): bw[:, ix[n]] = h(n)
    for n, v in T.items(): bw[:, ix[n]] += mid*v
    for s in SIDES:
        e = -1 if s == 'R' else 1; fa = h('farm_'+s)+h('hand_'+s); k = fa*ss(wrist_t(B, bones, s), -.022, .020)*(B[:, 0]*e > 100); bw[:, ix['farm_'+s]] = fa-k; put_hand(bw, ix, s, hand_field(B, J[s], s), k); lg = h('foot_'+s)+h('shin_'+s); t, f, _ = foot_field(B, s); low = 1-ss(B[:, 2], 50, 74); bw[:, ix['shin_'+s]] = lg*(1-(f+t)*low); bw[:, ix['foot_'+s]] = lg*f*low; bw[:, ix['toe_'+s]] = lg*t*low
    bw /= np.maximum(bw.sum(1, keepdims=True), 1e-6); w[m] = bw[inv.ravel()]; done[m] = True; a = B[fb]; ar = np.linalg.norm(np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]), axis=1); rng = np.random.default_rng(1); k = rng.choice(len(fb), 260000, p=ar/ar.sum()); q = rng.dirichlet([1, 1, 1], len(k)); SP = (a[k]*q[..., None]).sum(1); SW = (bw[fb[k]]*q[..., None]).sum(1); dom = np.array(names)[SW.argmax(1)]
    def near(P, ok, k=24):
        """照抄身子上最近那块皮的权重；ok：只许从这些骨头管的皮上抄。"""
        s = np.isin(dom, ok); d, i = cKDTree(SP[s]).query(P, k=k, workers=4); g = 1/(d+.6)**2; r = (SW[s][i]*g[..., None]).sum(1); r[:, ~np.isin(names, ok)] = 0; return r/np.maximum(r.sum(1, keepdims=True), 1e-6)
    def mix(P, d):
        o = np.zeros((len(P), len(names)), np.float32)
        for n, v in d.items(): o[:, ix[n]] += v
        return o
    def give(ns, f, it=0):
        for n in ns:
            i = at(n)
            if not len(i): continue
            w[i] = f(V[i]) if callable(f) else mix(V[i], {f: 1.}); done[i] = True
            if it: r = np.full(len(V), -1); r[i] = np.arange(len(i)); w[i] = smooth_w(w[i], V[i], r[F[pc == n]], it)
    # 2. 头颈
    def hood(P): h, n, c = headish(P); o = mix(P, {k: v*c for k, v in torso(P).items()}); o[:, ix['head']] += h; o[:, ix['neck']] += n; return o
    give(('兜帽右', '兜帽左', '兜帽后垂'), hood); give(('面罩',), 'head'); give(('颈缠带',), lambda P: near(P, ['head', 'neck', 'chest']), 12); give(('围领', '斜襟', '右胸甲', '左胸甲', '背甲右', '背甲左'), lambda P: mix(P, torso(P)))
    # 3. 长衣和披风：腰线（背线）以上跟身子，往下跟布点。左右两半各用各的布点，开衩才分得开
    def cloth(P, y0, grid, b0, top, n):
        """grid(P, y) 给出格子的点号和权；第一排就是 top 那根骨头。"""
        y = 738-P[:, 2]; o = mix(P, torso(P)); m = y > y0; o[m] = 0; i, g = grid(P[m], y[m]); q = np.nonzero(m)[0]
        for k in range(4): np.add.at(o, (q, np.where(i[:, k] < n, ix[top], b0+i[:, k]-n)), g[:, k].astype(np.float32))
        return o
    def half(vals, left_first, left):
        """只用左半边或右半边那几列。"""
        k = len(vals)//2; return (0, vals[:k]) if left_first == left else (k, vals[k:])
    def coat_w(left):
        def f(P):
            def grid(P, y):
                c, S = half(COAT_S, True, left); s = coat_s(P); s = np.where(left & (s > .75), s-1, np.where((not left) & (s < .25), s+1, s)); i, g = grid_weights(y, s, COAT_Y, S); n = len(S); return i//n*len(COAT_S)+i % n+c, g
            return cloth(P, COAT_Y[0], grid, ix[coat[0]], 'hips', len(COAT_S))
        return f
    def cape_w(left):
        def f(P):
            def grid(P, y): c, S = half(CAPE_U, False, left); i, g = grid_weights(y, cape_x(P[:, 0], np.clip(y, 118, 736)), CAPE_Y, S); n = len(S); return i//n*len(CAPE_U)+i % n+c, g
            return cloth(P, CAPE_Y[0], grid, ix[cape[0]], 'chest', len(CAPE_U))
        return f
    for zh, l in (('右', False), ('左', True)): give([zh+'前摆', zh+'侧摆', '后摆'+zh, zh+'内襟', zh+'腰甲'], coat_w(l)); give(['披风'+zh], cape_w(l))
    give(('腹甲',), lambda P: np.where((P[:, 0] > 0)[:, None], coat_w(True)(P), coat_w(False)(P)))
    # 4. 胳膊、腿脚
    for s, zh in (('R', '右'), ('L', '左')):
        e = -1 if s == 'R' else 1
        def shoulder(P): k = ss(P[:, 0]*e, 50, 86); o = mix(P, {n: v*(1-k) for n, v in torso(P).items()}); o[:, ix['paul_'+s]] += k; return o
        def glove(P): k = ss(wrist_t(P, bones, s), -.022, .020); o = mix(P, {'farm_'+s: 1-k}); put_hand(o, ix, s, hand_field(P, J[s], s), k); return o
        def boot(P): t, f, k = foot_field(P, s); return mix(P, {'toe_'+s: t, 'foot_'+s: f, 'shin_'+s: k})
        def calf(P): o = near(P, ['thigh_'+s, 'shin_'+s]); t, f, _ = foot_field(P, s); c = (f+t)*(1-ss(P[:, 2], 50, 74)); o *= (1-c)[:, None]; o[:, ix['foot_'+s]] += c; return o
        give([zh+'上臂缠壳', zh+'前臂缠壳', zh+'肘缠壳', zh+'臂内火', zh+'肘内火'], lambda P: near(P, ['uarm_'+s, 'farm_'+s]), 10); give([zh+'护肩', zh+'护肩前', zh+'护肩后'], shoulder); give([zh+'护肩下片'], lambda P: mix(P, {'paul_'+s: .5, 'utw_'+s: .5})); give([zh+'手套壳'], glove); give([zh+'靴头壳', zh+'脚背缠壳', zh+'靴跟壳', zh+'靴底'], boot); give([zh+'小腿缠壳'], calf, 10)
    def pants(P): r, l = (near(P, ['hips', 'thigh_'+s, 'shin_'+s], 40) for s in SIDES); k = ss(P[:, 0], -7, 9)[:, None]; return r*(1-k)+l*k
    give(('战裤',), pants, 25); i = np.nonzero(done)[0]; q = w[i]; untwist(q, ix, b3(V[i]), bones); w[i] = q
    i = at('右肘缠壳')
    if len(at('右肘内火')): k = .6*ss(V[i][:, 2], 474, 500); w[i] = mix(V[i], {'farm_R': 1-k, 'elbow_R': k})      # 烧着的那套，右肘是长在前臂口上的三片尖壳：根跟前臂，尖跟着弯一半
    for s, zh in (('R', '右'), ('L', '左')): give([zh+'上臂甲', zh+'上臂叠片'], 'umid_'+s); give([zh+'肘甲'], 'elbow_'+s); give([zh+'前臂甲上片', zh+'前臂甲下片'], 'farm_'+s)
    # 5. 跨着两片的缝线：抄它缝着的那几块壳
    SEW = {'兜帽前缝': ('兜帽右', '兜帽左'), '后缝_兜帽': ('兜帽右', '兜帽左'), '帽檐缝_右': ('兜帽右', '面罩'), '帽檐缝_左': ('兜帽左', '面罩'), '右侧缝': ('右前摆', '右侧摆', '后摆右'), '左侧缝': ('左前摆', '左侧摆', '后摆左'), '右肋缝': ('右胸甲', '右腰甲', '腹甲'), '左肋缝': ('左胸甲', '左腰甲', '腹甲'), '左腰缝': ('左腰甲', '左前摆', '左侧摆'), '左护肩缝': ('左护肩前', '左护肩后'), '后缝_披风': ('披风左', '披风右')}; far = 0.
    for n in ps:
        if not n.startswith('缝线_'): continue
        i, k = at(n), at(*SEW[n[3:]]); d, q = cKDTree(V[k]).query(V[i], k=3); g = 1/(d+.2)**2; w[i] = (w[k][q]*g[..., None]).sum(1)/g.sum(1)[:, None]; done[i] = True; far = max(far, d[:, 0].max())
    print('  缝线离它缝的壳最远 %.1f，没分到骨头的件：%s' % (far, sorted({ps[k] for k in own[~done]}) or '无'))
    # 6. 每个点最多四根骨头；两条腿拧正
    o = np.argsort(-w, 1)[:, :4]; g = np.take_along_axis(w, o, 1); lost = 1-g.sum(1)/w.sum(1); g = g/g.sum(1, keepdims=True); print('  只留四根丢掉的权重：最多 %.3f（%s），平均 %.4f' % (lost.max(), ps[own[lost.argmax()]], lost.mean())); V2 = V.copy(); N2 = z['N'].astype(float).copy()
    for s, (c, R) in straight().items(): k = w[:, [ix[n+s] for n in ('thigh_', 'shin_', 'foot_', 'toe_')]].sum(1)/w.sum(1); V2 += ((V-c)@R.T+c-V)*k[:, None]; N2 += (z['N']@R.T-z['N'])*k[:, None]
    CN, PN = b3(coat_nodes()), b3(cape_nodes()); nb = len(body); par = [body.index(p) if p else -1 for _, p, *_ in bones]+[ix['hips']]*len(coat)+[ix['chest']]*len(cape); rest = np.tile(np.eye(4), (len(names), 1, 1)); ln = np.full(len(names), .08)
    for q, (n, p, h_, t, R) in enumerate(bones): rest[q, :3, :3], rest[q, :3, 3], ln[q] = R, h_, np.linalg.norm(t-h_)
    rest[nb:, :3, 3] = np.concatenate([CN[1:].reshape(-1, 3), PN[1:].reshape(-1, 3)]); rest[nb:, :3, :3] = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T; sw, rg = np.load(PK+'剑.npz'), np.load(PK+'线环.npz'); s0, r0 = rest[ix['sword'], :3, 3], rest[ix['ring'], :3, 3]
    np.savez_compressed(PK+'绑骨.npz', names=np.array(names), par=np.array(par), rest=rest, length=ln, V=b3(V2).astype(np.float32), N=unit(b3(N2)/M).astype(np.float32), T=F.astype(np.int32), UV=z['UV'], piece=pc, wi=o.astype(np.int16), ww=g.astype(np.float32), SV=(sw['V']*M+s0).astype(np.float32), SN=sw['N'].astype(np.float32), ST=sw['F'], SUV=sw['UV'], RV=(b3(rg['V'])+r0).astype(np.float32), RN=(b3(rg['N'])/M).astype(np.float32), RT=rg['F'], RUV=rg['UV'], blade=np.array([.118, .939]), coat=CN, cape=PN); print(f'绑骨：{len(names)} 根骨头，{len(V)} 个点，{time.time()-t0:.0f}s')
def bent(p, n):
    """自动权重是拿没拧正的腿算的：腿上的骨头也摆回没拧正的样子。"""
    if n.split('_')[0] not in ('thigh', 'shin', 'foot', 'toe'): return p
    c, R = straight()[n[-1]]; q = np.array([p[1], -p[0], p[2]])/M; return b3(R.T@(q-c)+c)
def wrist_t(P, bones, s):
    """顺着小臂方向，过了手腕多远（米）。"""
    h = next(b for b in bones if b[0] == 'hand_'+s); a = unit(h[4][:, 1]*.6+unit(h[2]-next(b for b in bones if b[0] == 'farm_'+s)[2])*.4); return (b3(P)-h[2])@a
def put_hand(o, ix, s, HF, k):
    o[:, ix['hand_'+s]] += HF[:, 0]*k
    for i, nm in enumerate((*FING, 'thb')):
        for q in range(3): o[:, ix[f'{nm}{q+1}_{s}']] += HF[:, 1+3*i+q]*k
if __name__ == '__main__': build()
