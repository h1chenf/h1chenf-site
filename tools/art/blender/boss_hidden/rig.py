"""绑好骨架的隐藏 BOSS，接到动作引擎（../anim/body3.py）上：关节反解用它的，手指、脚尖、护肩、线环、长衣和披风是这里加的。
数据来自 skel.py 存的 pack/绑骨.npz。动作引擎不在旁边的话，用环境变量 TAPER_ANIM 指过去。
用法见 stage.py（编招的台子）和 bind.py（导出）。"""
import os
os.environ.setdefault('NUMBA_NUM_THREADS', '4')
import importlib.util, math, sys, numba as nb, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ANIM = os.environ.get('TAPER_ANIM', os.path.join(HERE, '..', 'anim')); DATA = os.environ.get('HB_RIG', os.path.join(os.environ.get('HB_PACK', '/home/user/work/hb/pack/'), '绑骨.npz'))
def engine():
    """body3 的一份私用拷贝：手离胸口多高、两只手隔多远、柄尾多长，都换成这个人的，不碰主角那份。"""
    if 'body3_hidden' in sys.modules: return sys.modules['body3_hidden']
    sp = importlib.util.spec_from_file_location('body3_hidden', os.path.join(ANIM, 'body3.py')); B = importlib.util.module_from_spec(sp); sys.modules['body3_hidden'] = B; sp.loader.exec_module(B)
    B.CHEST_REF = np.array([0., 0., 1.46]); B.GRIP_L = -.086; B.PALM = .080; B.RING = .166
    def foot_geom(r, sd): a = r.rh[r.i['foot_'+sd]]; o = np.array([a[0]+.122, a[1], 0.]); return dict(ank=a-o, toe=np.array([.014, 0, 0]), heel=np.array([-.205, 0, 0]))      # 踮脚时绕着脚掌转，脚尖那一节自己留在地上
    B.foot_geom = foot_geom; return B
B = engine(); X, Y, Z = np.eye(3); unit, rot, between, slerp = B.unit, B.rot, B.between, B.slerp_m; SIDES = 'RL'; FING = ('idx', 'mid', 'rng', 'pky', 'thb')
@nb.njit(cache=True, fastmath=True, parallel=True)
def lbs(P, N, wi, ww, H, h, R, S):
    """P 静止的点，wi/ww 每点四根骨头，H 静止时的骨头头，h/R 现在的头和转动，S 缩放。返回点和法线。"""
    o = np.empty_like(P); q = np.empty_like(P)
    for a in nb.prange(len(P)):
        x = y = z = u = v = w = 0.
        for k in range(4):
            c = ww[a, k]
            if c == 0: continue
            b = wi[a, k]; s = S[b]; dx, dy, dz = (P[a, 0]-H[b, 0])*s, (P[a, 1]-H[b, 1])*s, (P[a, 2]-H[b, 2])*s; M = R[b]; x += c*(h[b, 0]+M[0, 0]*dx+M[0, 1]*dy+M[0, 2]*dz); y += c*(h[b, 1]+M[1, 0]*dx+M[1, 1]*dy+M[1, 2]*dz); z += c*(h[b, 2]+M[2, 0]*dx+M[2, 1]*dy+M[2, 2]*dz); nx, ny, nz = N[a]; u += c*(M[0, 0]*nx+M[0, 1]*ny+M[0, 2]*nz); v += c*(M[1, 0]*nx+M[1, 1]*ny+M[1, 2]*nz); w += c*(M[2, 0]*nx+M[2, 1]*ny+M[2, 2]*nz)
        l = 1/(math.sqrt(u*u+v*v+w*w)+1e-12); o[a, 0], o[a, 1], o[a, 2] = x, y, z; q[a, 0], q[a, 1], q[a, 2] = u*l, v*l, w*l
    return o, q
@nb.njit(cache=True, fastmath=True, parallel=True)
def shove(V, ids, d0, use, h, R, L, prof, m0, m1):
    """布点之间那一段是平着连过去的，腿一弯会从中间顶穿：落进腿里的点沿半径推到腿外面。prof[腿段, 高, 角] 是这一段腿真实的粗细；推完还分得清里外（m0..m1 之间），衣服不会压成一层。
    d0 静止时离腿轴多远：本来就贴着的不推。"""
    ns, nt, na = prof.shape
    for a in nb.prange(len(ids)):
        i = ids[a]
        for _ in range(2):
            for s in range(ns):
                if not use[a, s]: continue
                x, y, z = V[i, 0]-h[s, 0], V[i, 1]-h[s, 1], V[i, 2]-h[s, 2]; M = R[s]; p, q, r = M[0, 0]*x+M[1, 0]*y+M[2, 0]*z, M[0, 1]*x+M[1, 1]*y+M[2, 1]*z, M[0, 2]*x+M[1, 2]*y+M[2, 2]*z; t = -r/L[s]
                if t < -.04 or t > 1.06: continue
                d = math.sqrt(p*p+q*q)+1e-9; u = min(max((t+.04)/1.10*(nt-1), 0.), nt-1.001); v = (math.atan2(q, p)/(2*math.pi) % 1.)*na; i0 = int(u); j0 = int(v) % na; j1 = (j0+1) % na; f, g = u-i0, v-int(v); w = (prof[s, i0, j0]*(1-g)+prof[s, i0, j1]*g)*(1-f)+(prof[s, i0+1, j0]*(1-g)+prof[s, i0+1, j1]*g)*f+m1; w = min(w, max(d0[a, s], .02)); e = min(t+.04, 1.06-t)/.08; w = w*min(1., .5+.5*e) if e < 1 else w
                if d < w: k = (w-(m1-m0)*(1-(d/w)**8))/d-1; p, q = p*k, q*k; V[i, 0] += M[0, 0]*p+M[0, 1]*q; V[i, 1] += M[1, 0]*p+M[1, 1]*q; V[i, 2] += M[2, 0]*p+M[2, 1]*q
class Rig(B.Rig3):
    """静止数据，接口照 body3.Rig3。V/T 是身上 62 件连在一起的网格，piece 记每个面属于哪一件。"""
    def __init__(s, path=None):
        d = np.load(path or DATA); s.names = [str(n) for n in d['names']]; s.i = {n: k for k, n in enumerate(s.names)}; s.par, s.rest, s.len = d['par'], d['rest'], d['length']; s.rh, s.rr = s.rest[:, :3, 3].copy(), s.rest[:, :3, :3].copy(); s.rt = s.rh+s.rr[:, :, 1]*s.len[:, None]; s.V, s.N, s.T, s.UV, s.wi, s.ww = (d[k] for k in ('V', 'N', 'T', 'UV', 'wi', 'ww')); s.SV, s.SN, s.ST, s.SUV, s.RV, s.RN, s.RT, s.RUV = (d[k] for k in ('SV', 'SN', 'ST', 'SUV', 'RV', 'RN', 'RT', 'RUV')); s.blade_from, s.blade_tip = map(float, d['blade']); s.coat, s.cape = d['coat'], d['cape']; pc = d['piece']; s.pieces = [str(n) for n in dict.fromkeys(pc)]; ip = {n: k for k, n in enumerate(s.pieces)}; s.I = np.array([ip[p] for p in pc]); s.SI, s.RI = np.full(len(s.ST), len(s.pieces)), np.full(len(s.RT), len(s.pieces)+1); s.own = np.zeros(len(s.V), int); s.own[s.T.ravel()] = np.repeat(s.I, 3); s.piece = ip; i = s.i; s.L = {}; s.frame0 = {}
        for sd in SIDES:
            for k, a, b in (('u', 'uarm_', 'farm_'), ('f', 'farm_', 'hand_'), ('t', 'thigh_', 'shin_'), ('s', 'shin_', 'foot_')): s.L[k+sd] = float(np.linalg.norm(s.rh[i[b+sd]]-s.rh[i[a+sd]]))
            for a, b, c in (('uarm_', 'farm_', 'hand_'), ('thigh_', 'shin_', 'foot_')): p, q, r = s.rh[i[a+sd]], s.rh[i[b+sd]], s.rh[i[c+sd]]; h = unit(np.cross(q-p, r-q)); s.frame0[a+sd] = s._basis(q-p, h); s.frame0[b+sd] = s._basis(r-q, h)
        s.s0 = s.rh[i['sword']]; s.sB0 = np.stack([-Z, -X, np.cross(-Z, -X)], 1); s.grid = {'coat': np.array([[i[f'coat{r}_{c}'] for c in range(s.coat.shape[1])] for r in range(1, len(s.coat))]), 'cape': np.array([[i[f'cape{r}_{c}'] for c in range(s.cape.shape[1])] for r in range(1, len(s.cape))])}; s.body = np.array([k for k, n in enumerate(s.names) if not n.startswith(('coat', 'cape'))]); s.fist = {sd: s._grip(sd) for sd in SIDES}; s._threads(); s._legs(); s._layers()
    # ---- 布上的线脚跟着它底下那块布走：布被推开多少，线就挪多少 ----
    def _threads(s):
        names = [k for p, k in s.piece.items() if any(q in p for q in ('摆', '内襟', '里衬', '披风', '侧缝'))]; w = np.unique(np.round(s.V*1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); T = w[s.T]; n = w.max()+1; c = connected_components(coo_matrix((np.ones(2*len(T)), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (n, n)), False)[1][w]; small = np.bincount(c)[c] < 100; on = np.isin(s.own, names); s.thr, cloth = np.nonzero(on & small)[0], np.nonzero(on & ~small)[0]; s.host = cloth[cKDTree(s.V[cloth]).query(s.V[s.thr], k=4, workers=4)[1]]
    # ---- 腿有多粗：长衣让着它 ----
    def _legs(s, nt=18, na=28):
        s.LEG = [('thigh_R', 'shin_R'), ('shin_R', 'foot_R'), ('thigh_L', 'shin_L'), ('shin_L', 'foot_L')]; inner = np.isin(s.own, [k for p, k in s.piece.items() if p in ('战裤', '黑影身子') or '小腿' in p or '脚背' in p]); s.prof = np.zeros((4, nt, na), np.float32); s.legR = []; s.legL = []; coat = [k for p, k in s.piece.items() if any(q in p for q in ('前摆', '侧摆', '后摆', '内襟', '里衬', '侧缝'))]; s.cv = np.setdiff1d(np.nonzero(np.isin(s.own, coat))[0], s.thr); d0 = np.full((len(s.cv), 4), 9.); use = np.ones((len(s.cv), 4), bool)
        for q, (a, b) in enumerate(s.LEG):
            A, d = s.rh[s.i[a]], s.rh[s.i[b]]-s.rh[s.i[a]]; L = np.linalg.norm(d); z = -d/L; x = unit(X-z*(X@z)); F = np.stack([x, np.cross(z, x), z], 1); s.legR.append(F); s.legL.append(L); m = inner & (np.where(np.isin(s.wi, [s.i[a], s.i[b], s.i[a.replace('thigh', 'shin')]]), s.ww, 0).sum(1) > .5); P = (s.V[m]-A)@F; t = (-P[:, 2]/L+.04)/1.10*(nt-1); f = np.arctan2(P[:, 1], P[:, 0])/(2*np.pi) % 1*na; r = np.hypot(P[:, 0], P[:, 1]); k = (t > -.5) & (t < nt-.5); g = np.zeros((nt, na)); np.maximum.at(g, (np.clip(np.round(t[k]).astype(int), 0, nt-1), np.round(f[k]).astype(int) % na), r[k]); s.prof[q] = np.maximum.reduce([g, np.roll(g, 1, 1)*.985, np.roll(g, -1, 1)*.985, np.vstack([g[:1], g[:-1]])*.985, np.vstack([g[1:], g[-1:]])*.985]); P = (s.V[s.cv]-A)@F; t = -P[:, 2]/L; k = (t > -.04) & (t < 1.06); d0[k, q] = np.hypot(P[k, 0], P[k, 1]); y = s.V[s.cv, 1]; fr = np.abs(np.arctan2(s.V[s.cv, 0], np.abs(y))) < .75; use[:, q] = ~(fr & ((y > 0) == (a[-1] == 'R')))
        s.d0, s.use, s.legR, s.legL = d0.astype(np.float32), use, np.array(s.legR), np.array(s.legL)
    # ---- 一层压一层：裤子、绑腿在最里，里衬、中襟、长衣、披风依次往外。里面顶出来的地方，外面那层沿里层的法线让开 ----
    def _layers(s):
        at = lambda *q: np.nonzero(np.isin(s.own, [k for p, k in s.piece.items() if any(p.startswith(x) or p[1:] == x for x in q)]) & ~np.isin(np.arange(len(s.V)), s.thr))[0]; leg = at('战裤', '小腿缠壳', '脚背缠壳', '靴头壳', '靴跟壳', '靴底'); coat = at('前摆', '侧摆', '后摆'); s.cloth = np.concatenate([coat, at('内襟', '里衬', '披风')]); s.lay = []
        for outer, inner, m in ((at('里衬'), leg, .004), (at('内襟'), leg, .009), (coat, leg, .015), (at('披风'), np.concatenate([coat, at('背甲')]), .006)):      # 腿和披风会从长衣底下、外面滑过去：每一格重新找离得最近的
            d, j = cKDTree(s.V[inner]).query(s.V[outer], workers=4); n = s.N[inner[j]]; h = ((s.V[outer]-s.V[inner[j]])*n).sum(1); s.lay.append((outer, inner, None, np.minimum(h, m+.006*((s.N[outer]*n).sum(1) > 0)).astype(np.float32)))
        for outer, inner, m in ((at('内襟'), at('里衬'), .004), (coat, at('内襟'), .004)):      # 长衣自己这几层跟着同一片布点走，几乎不错位：谁压着谁一开始就配好对，褶子里不会认错邻居
            d, j = cKDTree(s.V[inner]).query(s.V[outer], k=8, distance_upper_bound=.06, workers=4); ok = np.isfinite(d); i = inner[np.where(ok, j, 0)]; dot = (s.N[i]*s.N[outer][:, None]).sum(-1); ok &= np.abs(dot) > .6; f = ok.any(1); q = ok[f].argmax(1); i, o = i[f][np.arange(f.sum()), q], outer[f]; h = ((s.V[o]-s.V[i])*s.N[i]).sum(1); s.lay.append((o, None, i, np.minimum(h, m+.006*(dot[f][np.arange(f.sum()), q] > 0)).astype(np.float32)))
        s.lay.insert(3, s.lay.pop()); s.lay.insert(3, s.lay.pop())      # 披风最后
        c = np.array([k for p, k in s.piece.items() if p != '黑影身子' and not p.startswith('缝线')]); b = s.own == s.piece['黑影身子']; q = np.nonzero(np.isin(s.own, c))[0]; d, j = cKDTree(s.V[q]).query(s.V[b], k=6, distance_upper_bound=.05, workers=4); ok = np.isfinite(d); j = np.where(ok, j, 0); o = ok & ((s.N[q[j]]*s.N[b][:, None]).sum(-1) > .3) & (((s.V[q[j]]-s.V[b][:, None])*s.N[b][:, None]).sum(-1) > -.003); f = o.any(1); s.under = np.nonzero(b)[0][f]; s.by = s.own[q[j[f, o[f].argmax(1)]]]; a = np.nonzero(b)[0]; t = cKDTree(s.V[a]); d, k = t.query(s.V[q], workers=4); s.cover = q[(d < .05) & ((s.N[q]*s.N[a[k]]).sum(1) > .3)]      # 身子上被壳盖着的点；盖着它的壳朝外的那一面
    def tuck(s, V, N, off=()):
        """壳底下的黑影身子缩在壳里面，不从膝弯、手心、脚踝顶出来。飞走的壳底下不缩。"""
        off = [s.piece[n] for n in off]; u = s.under[~np.isin(s.by, off)]; c = s.cover[~np.isin(s.own[s.cover], off)]; d, j = cKDTree(V[c]).query(V[u], distance_upper_bound=.04, workers=4); k = np.nonzero(np.isfinite(d))[0]; i = c[j[k]]; h = ((V[u[k]]-V[i])*N[i]).sum(1)+.007; f = h > 0; V[u[k[f]]] -= N[i[f]]*h[f, None]
    def ground(s, V):
        """拖在地上的布不扎进地里：离地一厘米多就开始压扁，层和层的上下次序不变。"""
        c = s.cloth; z = V[c, 2]; f = z < .013; V[c[f], 2] = .0012+.0118*np.exp((z[f]-.013)/.0118)
    def settle(s, V, N):
        for outer, inner, pair, m in s.lay:
            if pair is None: d, j = cKDTree(V[inner]).query(V[outer], distance_upper_bound=.055, workers=4); k = np.nonzero(np.isfinite(d))[0]; o, i, m = outer[k], inner[j[k]], m[k]
            else: o, i = outer, pair
            n = N[i]; g = m-((V[o]-V[i])*n).sum(1); f = (g > 0) & (g < .05); V[o[f]] += n[f]*g[f, None]
    # ---- 握拳：每节手指贴着剑柄绕过去，拇指从另一边绕 ----
    def _grip(s, sd, rg=.0150):
        e = -1. if sd == 'R' else 1.; k = s.i['hand_'+sd]; H, w = s.rr[k], s.rh[k]; C = np.array([e*.020, B.PALM]); out = {}
        for nm in FING:
            P = [(s.rh[s.i[f'{nm}{j}_{sd}']]-w)@H for j in (1, 2, 3)]; tip = (s.rt[s.i[f'{nm}3_{sd}']]-w)@H; P.append(tip); th = nm == 'thb'; R = rg+(.0135 if th else .0118); q = P[0].copy(); acc = np.eye(3); rel = []; turn = -e if th else e
            for j in range(3):
                d0 = P[j+1]-P[j]; L = np.linalg.norm(d0); dz = float(np.clip((.050-q[2])*.75, -.55*L, .55*L)) if th else d0[2]; v = C-q[:2]; D = np.linalg.norm(v); a = math.asin(min(1, R/D)) if D > R else math.pi/2+min(.35, (R-D)/R); c, n = math.cos(a), math.sin(a)*turn; v = v/D; v = np.array([c*v[0]-n*v[1], n*v[0]+c*v[1]]); d = np.array([*(v*math.sqrt(max(L*L-dz*dz, 1e-9))), dz]); f = acc@d0; r = between(f, d); ang = math.degrees(math.acos(np.clip((np.trace(r)-1)/2, -1, 1))); lim = (75, 60, 70)[j] if th else (92, 105, 78)[j]
                if ang > lim: r = slerp(np.eye(3), r, lim/ang); d = r@f
                rel.append(acc.T@r@acc); acc = r@acc; q = q+d
            out[nm] = rel
        return out
    def fingers(s, h, R, sd, f):
        """f：0 自然张开，1 握紧。"""
        k = s.i['hand_'+sd]; H = s.rr[k]
        for nm in FING:
            a = np.eye(3)
            for j in range(3): q = s.i[f'{nm}{j+1}_{sd}']; p = s.par[q]; a = a@slerp(np.eye(3), s.fist[sd][nm][j], float(np.clip(f, 0, 1.05))); h[q] = h[p]+R[p]@(s.rh[q]-s.rh[p]); R[q] = R[k]@H@a@H.T
    def scales(s, st): S = np.ones(len(s.names)); S[s.i['ring']] = st.get('ring_s', 1.); return S
    def skin(s, st, fist=None, normals=False):
        """身子和剑的顶点（世界坐标）。st['off'] = {件名: (3x3, 平移, 绕哪一点) 或 None}：这一件离开身子飞出去，None 是不见了。"""
        V, N = lbs(s.V, s.N, s.wi, s.ww, s.rh.astype(np.float32), st['head'].astype(np.float32), st['Rw'].astype(np.float32), s.scales(st).astype(np.float32))
        at = V[s.host].copy(); k = [s.i[a] for a, _ in s.LEG]; shove(V, s.cv, s.d0, s.use, st['head'][k].astype(np.float32), (st['Rw'][k]@s.legR).astype(np.float32), s.legL.astype(np.float32), s.prof, .004, .019); s.settle(V, N); s.ground(V); V[s.thr] += (V[s.host]-at).mean(1); s.tuck(V, N, st.get('off') or ())
        for n, o in (st.get('off') or {}).items():
            m = s.own == s.piece[n]
            if o is None: V[m] = [0, 0, -50]; continue
            A, t, c = o; V[m] = (V[m]-c)@np.asarray(A).T+c+t; N[m] = N[m]@np.asarray(A).T
        S = st['sword_R']; v = st['sword_o']+(s.SV-s.s0)@S.T; return (V, v, N, s.SN@S.T) if normals else (V, v)
    def ring(s, st, normals=False): k = s.i['ring']; A = st['Rw'][k]; v = st['head'][k]+(s.RV-s.rh[k])@A.T*st.get('ring_s', 1.); return (v, s.RN@A.T) if normals else v
    def centers(s, st):
        """每一件现在的中心（让壳飞出去、飞回来时当转轴用）。"""
        V = s.skin(st)[0]; n = np.bincount(s.own, minlength=len(s.pieces)); return {p: np.array([np.bincount(s.own, V[:, a], len(s.pieces))[k]/n[k] for a in range(3)]) for p, k in s.piece.items()}
class Body(B.Body):
    """在 body3 的反解后面接着算：手指、脚尖、护肩、肘、拧劲分摊、线环；布点先跟着身子走（Drape 再让它飘）。"""
    RING = dict(back=.40, up=.05, face=55., tilt=6., spin=-9.)      # 线环：在胸后多远、比胸口的环心高多少、朝镜头转多少度（游戏里从侧面看他，环正对前方就只剩一条线）、往后仰多少度、每秒自转几度
    ELBOW = 46.                                                   # 手垂着时，肘比主角的引擎多往后转多少度（抬起来就不加了）
    def _arm(s, c, sd, base, Rc, Gs, d, w):
        if c.get('pole_'+sd) is None:                             # 引擎先空跑一遍定肘的方向，再揉平；只在头一遍里加
            v = Rc.T@(Gs-base); k = B.smooth((-v[2]/max(np.linalg.norm(v), 1e-6)-.60)/.32); c = {**c, 'elb_'+sd: c.get('elb_'+sd, 0.)+s.ELBOW*k}
        return super()._arm(c, sd, base, Rc, Gs, d, w)
    def solve(s, c):
        st = super().solve(c); r = s.r; i = r.i; h, R = st['head'], st['Rw']; f = c.get('fist', (1., 1.)); st['c'] = c
        def child(q, A=None): p = r.par[q]; h[q] = h[p]+R[p]@(r.rh[q]-r.rh[p]); R[q] = R[p] if A is None else A
        for sd, g, w in (('R', f[0], c.get('rw', 1.)), ('L', f[1], c.get('lw', 1.))):
            w = float(np.clip(w, 0, 1)); r.fingers(h, R, sd, g*(w+(1-w)*c.get('curl_'+sd, .30))); u, a = i['uarm_'+sd], i['farm_'+sd]; cl = i['shoulder_'+sd]; d0 = r.rh[a]-r.rh[u]; sw = between(R[cl]@d0, R[u]@d0)@R[cl]; child(i['utw_'+sd], sw); child(i['umid_'+sd], slerp(sw, R[u], .5)); child(i['paul_'+sd], slerp(R[cl], sw, .5)); child(i['elbow_'+sd], slerp(R[u], R[a], .5)); d1 = r.rh[i['hand_'+sd]]-r.rh[a]; A = between(R[u]@d1, R[a]@d1)@R[u]; child(i['ftw0_'+sd], A); H = R[i['hand_'+sd]]; child(i['ftw1_'+sd], between(H@d1, R[a]@d1)@H); k, t = i['foot_'+sd], i['toe_'+sd]; child(t); L = R[k]@X; q = h[t][2]-.030+L[2]*.075
            if q < 0 and h[t][2] < .16: up = max(math.asin(np.clip(-L[2], -1, 1))-math.asin(np.clip(max(h[t][2]-.030, 0)/.075, 0, 1)), 0); R[t] = rot(R[k]@Y, -min(math.degrees(up), 62))@R[k]
        k = i['ring']; ch = i['chest']; o = c.get('ring')
        if o is None: G = s.RING; fw = R[ch]@X; m = math.degrees(math.atan2(fw[1], fw[0])); o = h[ch]+R[ch]@(r.rh[k]-r.rh[ch]+X*(-G['back']-(r.rh[k]-r.rh[ch])[0])+Z*G['up']), B.rz(-G['face'])@B.ry(-G['tilt'])@rot(X, G['spin']*c.get('clock', 0.)/60), 1.; o[0][2] = max(o[0][2], .80)      # 人趴得再低，环也不扎进地里
        h[k], R[k], st['ring_s'] = np.asarray(o[0], float), np.asarray(o[1], float), float(o[2]); q = np.concatenate([r.grid['coat'].ravel(), r.grid['cape'].ravel()]); p = r.par[q]; h[q] = h[p]+np.einsum('nij,nj->ni', R[p], r.rh[q]-r.rh[p]); R[q] = R[p]; return st
@nb.njit(cache=True, fastmath=True)
def simulate(p, q, w, t0, t1, stf, e, el, ew, c0, c1, cr, o0, o1, rate, nsub, dt, g, drag, wind, iters, floor, back, bn, gap):
    """一格一格的布往前推一 tick。p/q 现在和上一小步的位置，w 0 = 钉住，t0→t1 跟着身子走的原形，stf 往原形回多少，e/el/ew 边、原长、硬度，c0→c1 胶囊两头，cr[点, 胶囊, 2] 两头各离多远算碰到（负数不管），o0→o1 这个点该在腿的哪一边，rate[点] 每回最多往那边挪多少（0 = 不认边，哪边近往哪边推），
    back 披风的点号，bn (行, 列) 长衣布点号：披风不许钻进长衣里，gap 离它至少多远。"""
    n = len(p); nr, nc = bn.shape; P = np.empty((nr, nc, 3)); M = np.empty((nr, nc, 3))
    for s in range(nsub):
        u = (s+1)/nsub
        for i in range(n):
            t = t0[i]*(1-u)+t1[i]*u
            if w[i] == 0: q[i] = p[i]; p[i] = t; continue
            v = p[i]-q[i]; sp = math.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])/dt; k = max(0., 1-drag*dt*(1+.35*sp)); q[i] = p[i]; p[i] = p[i]+v*k+wind[i]*dt*dt; p[i, 2] -= g*dt*dt; p[i] += (t-p[i])*stf[i]
        for it in range(iters):
            for c in range(len(e)):
                a, b = e[c]; ws = w[a]+w[b]
                if ws == 0: continue
                d = p[b]-p[a]; L = math.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; k = ew[c]*(.6 if L < el[c] else 1.); m = d*((L-el[c])/L*k/ws); p[a] += m*w[a]; p[b] -= m*w[b]
            for i in range(n):
                if w[i] == 0: continue
                for c in range(len(c0)):
                    if cr[i, c, 0] < 0: continue
                    A = c0[c, :3]*(1-u)+c1[c, :3]*u; b = c0[c, 3:]*(1-u)+c1[c, 3:]*u-A; d = p[i]-A; t = (d[0]*b[0]+d[1]*b[1]+d[2]*b[2])/(b[0]*b[0]+b[1]*b[1]+b[2]*b[2]+1e-9); t = min(1., max(0., t)); d = d-b*t; D = math.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2])+1e-9; r = cr[i, c, 0]*(1-t)+cr[i, c, 1]*t; o = o0[i]*(1-u)+o1[i]*u; 
                    if rate[i] > 0 and c < 6:
                        bb = b[0]*b[0]+b[1]*b[1]+b[2]*b[2]+1e-9; o = o-b*((o[0]*b[0]+o[1]*b[1]+o[2]*b[2])/bb); l = math.sqrt(o[0]*o[0]+o[1]*o[1]+o[2]*o[2])
                        if l > .35:
                            o = o/l; al = d[0]*o[0]+d[1]*o[1]+d[2]*o[2]; pp = D*D-al*al
                            if pp < r*r:
                                need = math.sqrt(r*r-max(pp, 0.))
                                if al < need: p[i] += o*min(need-al, rate[i]); q[i] += (p[i]-q[i])*.12
                            continue
                    if D < r: x = d*(r/D-1); p[i] += x; q[i] += (p[i]-q[i])*.12
                if p[i, 2] < floor[i]: p[i, 2] = floor[i]; q[i, 0] += (p[i, 0]-q[i, 0])*.3; q[i, 1] += (p[i, 1]-q[i, 1])*.3
            for a in range(nr):
                for b in range(nc): P[a, b] = p[bn[a, b]]
            for a in range(nr):
                for b in range(nc):
                    f = P[min(a+1, nr-1), b]-P[max(a-1, 0), b]; h = P[a, min(b+1, nc-1)]-P[a, max(b-1, 0)]; m0, m1, m2 = f[1]*h[2]-f[2]*h[1], f[2]*h[0]-f[0]*h[2], f[0]*h[1]-f[1]*h[0]; l = 1/(math.sqrt(m0*m0+m1*m1+m2*m2)+1e-9); M[a, b, 0], M[a, b, 1], M[a, b, 2] = m0*l, m1*l, m2*l
            for z in range(len(back)):
                i = back[z]
                if w[i] == 0: continue
                bd = 1e9; ba = bb = 0
                for a in range(nr):
                    for b in range(nc):
                        d = p[i]-P[a, b]; D = d[0]*d[0]+d[1]*d[1]+d[2]*d[2]
                        if D < bd: bd = D; ba, bb = a, b
                if bd > .0625: continue
                d = p[i]-P[ba, bb]; m = M[ba, bb]; h = d[0]*m[0]+d[1]*m[1]+d[2]*m[2]
                if h < gap[z] and h > -.16: p[i] += m*(gap[z]-h); q[i] += (p[i]-q[i])*.2
    return p, q
class Drape:
    """长衣（前后开衩，左右两半）和披风（中间开衩）。接口照 body3.Skirt：step(上一 tick, 这一 tick) 把布点的位置和朝向写进骨架。
    料子按“缝起来的壳”调：比布挺，甩得起来，停下来晃一两下就收住。"""
    STIFF = dict(coat=(1, .11, .050, .026, .016, .011, .008), cape=(1, .10, .036, .017, .010, .007, .005, .004))
    def __init__(s, rig, *a, **k):
        r = s.r = rig; i = r.i; C, P = r.coat, r.cape; s.nc, s.np = C.shape[:2], P.shape[:2]; s.rest = np.concatenate([C.reshape(-1, 3), P.reshape(-1, 3)]); n0 = len(C)*C.shape[1]; s.g = {'coat': np.arange(n0).reshape(s.nc), 'cape': np.arange(len(P)*P.shape[1]).reshape(s.np)+n0}; s.par = np.r_[np.full(n0, i['hips']), np.full(len(s.rest)-n0, i['chest'])]; s.w = np.ones(len(s.rest)); s.stf = np.zeros(len(s.rest)); E, K = [], []
        def add(a, b, k): E.append((a, b)); K.append(k)
        for nm in ('coat', 'cape'):
            g = s.g[nm]; s.w[g[0]] = 0; m = g.shape[1]//2
            for q, v in enumerate(s.STIFF[nm]): s.stf[g[q]] = v
            for h in (g[:, :m], g[:, m:]):
                a, b = h.shape
                for q in range(a):
                    for c in range(b):
                        if q+1 < a: add(h[q, c], h[q+1, c], 1.)
                        if q+2 < a: add(h[q, c], h[q+2, c], .30)
                        if c+1 < b: add(h[q, c], h[q, c+1], .85)
                        if c+2 < b: add(h[q, c], h[q, c+2], .28)
                        if q+1 < a and c+1 < b: add(h[q, c], h[q+1, c+1], .35); add(h[q, c+1], h[q+1, c], .35)
            for q in range(1, 3 if nm == 'coat' else 4):      # 开衩顶上还连着
                add(g[q, m-1], g[q, m], .8)
                if nm == 'coat': add(g[q, 0], g[q, -1], .8)
        s.e = np.array(E); s.ew = np.array(K, float); s.el = np.linalg.norm(s.rest[s.e[:, 0]]-s.rest[s.e[:, 1]], axis=1); s.CAP = [('thigh_L', 'shin_L', .118, .082), ('shin_L', 'foot_L', .084, .064), ('foot_L', 'toe_L', .070, .055), ('thigh_R', 'shin_R', .118, .082), ('shin_R', 'foot_R', .084, .064), ('foot_R', 'toe_R', .070, .055), ('hips', 'chest', .150, .150), ('uarm_L', 'farm_L', .070, .062), ('farm_L', 'hand_L', .062, .050), ('uarm_R', 'farm_R', .070, .062), ('farm_R', 'hand_R', .062, .050)]; c = s._caps(r.rh); s.cr = np.full((len(s.rest), len(c), 2), -1.); side = np.zeros(len(s.rest)); g = s.g['coat']; side[g[:, 2:5]], side[g[:, 9:12]] = 1, -1
        for q, (a, b, ra, rb) in enumerate(s.CAP):
            leg = a[0] in 'tsf' and not a.startswith('farm'); arm = 'arm' in a; ok = np.zeros(len(s.rest), bool); ok[s.g['cape']] = arm or a == 'hips'; ok[s.g['coat']] = leg; ok &= ~((side > 0) & leg & (a[-1] == 'R')) & ~((side < 0) & leg & (a[-1] == 'L')); A, d = c[q, :3], c[q, 3:]-c[q, :3]; t = np.clip((s.rest-A)@d/(d@d), 0, 1); D = np.linalg.norm(s.rest-A-t[:, None]*d, axis=1); k = np.minimum(1, (D-.004)/(ra*(1-t)+rb*t)); s.cr[ok, q] = np.array([ra, rb])*np.clip(k[ok], .3, 1)[:, None]
        s.floor = np.full(len(s.rest), .018); m = s.nc[1]//2; s.bn = s.g['coat'][:, m-4:m+4]; s.back = s.g['cape'][1:].ravel(); s.gap = np.full(len(s.back), .02); s.gap = s._gap(); s.p = s.rp = None; s.wind = np.zeros((len(s.rest), 3)); s.out = np.zeros((len(s.rest), 3)); g = s.g['coat']; m = np.cross(np.gradient(s.rest[g], axis=0), np.gradient(s.rest[g], axis=1)); m[..., 2] = 0; m /= np.linalg.norm(m, axis=-1, keepdims=True); s.out[g] = m; s.side = np.zeros(len(s.rest), int); s.side[g[:, :3]], s.side[g[:, 11:]], s.side[g[:, 3:11]] = 1, 2, 3
    def _caps(s, h): i = s.r.i; return np.array([[*h[i[a]], *h[i[b]]] for a, b, *_ in s.CAP])
    def _gap(s):
        P = s.rest[s.bn]; f, h = np.gradient(P, axis=0), np.gradient(P, axis=1); m = np.cross(f, h); m /= np.linalg.norm(m, axis=-1, keepdims=True); o = []
        for i in s.back: d = s.rest[i]-P; k = np.unravel_index((d*d).sum(-1).argmin(), P.shape[:2]); o.append(min(float(d[k]@m[k]), .035))
        return np.array(o)
    def tgt(s, st): h, R = st['head'], st['Rw']; return h[s.par]+np.einsum('nij,nj->ni', R[s.par], s.rest-s.r.rh[s.par])
    def step(s, st0, st1, nsub=8, iters=6, g=9.8, drag=1.0):
        t, c, o = s.tgt(st1), s._caps(st1['head']), s.out@st1['Rw'][s.r.i['hips']].T
        if s.p is None: s.p, s.q, s.t0, s.c0, s.o0 = t.copy(), t.copy(), t, c, o
        H = st1['Rw'][s.r.i['hips']]; f = [math.degrees(math.atan2(v@H[:, 0], -v@H[:, 2])) for v in (c[0, 3:]-c[0, :3], c[3, 3:]-c[3, :3])]; rate = np.array([0, *(.009*(1-B.smooth((a-4)/16)) for a in f), 9.])[s.side]      # 前襟：腿往前抬时从衩里伸出来，腿往后撤时前襟留在腿前面
        s.p, s.q = simulate(s.p, s.q, s.w, s.t0, t, s.stf/(nsub/4), s.e, s.el, s.ew, s.c0, c, s.cr, s.o0, o, rate, nsub, B.TICK/nsub, g, drag, s.wind, iters, s.floor, s.back, s.bn, s.gap); s.t0, s.c0, s.o0 = t, c, o; s.write(st1); k = s.r.i['ring']
        if st1['c'].get('ring') is None: s.rp = st1['head'][k].copy() if s.rp is None else s.rp+(st1['head'][k]-s.rp)*.24; st1['head'][k] = s.rp      # 没人管它时，环慢半拍跟着人
        else: s.rp = st1['head'][k].copy()
    def write(s, st):
        h, R = st['head'], st['Rw']
        for nm in ('coat', 'cape'):
            g, b = s.g[nm], s.r.grid[nm]; m = g.shape[1]//2; h[b] = s.p[g[1:]]
            for c in (slice(0, m), slice(m, None)): R[b[:, c]] = (frames(s.p[g[:, c]])@np.swapaxes(frames(s.rest[g[:, c]]), -1, -2))[1:]
def frames(P):
    """布点的朝向：往下、往旁边、朝外。"""
    f, h = np.gradient(P, axis=0), np.gradient(P, axis=1); f = f/np.linalg.norm(f, axis=-1, keepdims=True); h = h-f*(h*f).sum(-1, keepdims=True); h = h/np.maximum(np.linalg.norm(h, axis=-1, keepdims=True), 1e-9); return np.stack([f, h, np.cross(f, h)], -1)
B.Skirt = Drape
