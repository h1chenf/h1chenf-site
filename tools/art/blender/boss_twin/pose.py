"""摆架子检查：骨头转到位、手脚用两节骨头解出来、布照裁缝那只的布料引擎飘一会儿，再打光画出来看有没有穿帮。
摆哪些架子见 poses.py。布料引擎不在这个目录里：环境变量 TAILOR 指到 boss_tailor 那个目录就带布，不指就只有身子。"""
import sys, os, pickle, numpy as np
from sdfkit import *
from bake import W as PK, tangents_of
from view import Look, draw
from preview import strip
K0 = 2.50/888      # 画的时候一格多少米，两个人统一
def rot(ax, deg): a = np.radians(deg); k = np.eye(3)['xyz'.index(ax)]; c, s = np.cos(a), np.sin(a); X = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3)+s*X+(1-c)*X@X
def eul(v): return rot('z', v[2])@rot('y', v[1])@rot('x', v[0])      # v = 往右侧倒、往前俯、往左转
def frame(x, h): x = unit(np.asarray(x, float)); h = unit(h-(h@x)*x); return np.stack([x, h, np.cross(x, h)], 1)
def toM(V): return np.stack([V[..., 1], -V[..., 0], V[..., 2]], -1)
class Body:
    def __init__(s, who, size=2048):
        z = np.load(PK+who+'_骨.npz', allow_pickle=True); s.who = who; s.z = z; s.H = z['H'].astype(float); s.TT = z['TT'].astype(float); s.names = [str(n) for n in z['bn']]; s.i = {n: k for k, n in enumerate(s.names)}; s.par = z['par']; s.P = z['P'].astype(float); s.N = z['N'].astype(float); s.wi = z['wi'].astype(int); s.ww = z['ww'].astype(float); s.grid = {k[5:]: z[k] for k in z.files if k.startswith('grid_')}; s.nbody = int(z['nbody']); s.hf = dict(L=z['hfL'], R=z['hfR'])
        s.look = Look(who, size); T = s.look.T; s.T = np.c_[-T[:, 1], T[:, 0], T[:, 2]].astype(float); s.sg = T[:, 3]; s.L = z['L']
    def fk(s, loc, root): 
        n = len(s.names); R = np.zeros((n, 3, 3)); h = np.zeros((n, 3))
        for k, nm in enumerate(s.names):
            q = s.par[k]; r = loc.get(nm)
            if q < 0: R[k] = np.eye(3) if r is None else r; h[k] = s.H[k]+root
            else: R[k] = R[q] if r is None else R[q]@r; h[k] = h[q]+R[q]@(s.H[k]-s.H[q])
        return h, R
    def limb(s, loc, root, a, b, c, tgt, pole):
        """两节骨头够到 tgt；pole：肘（膝）朝哪边拐。"""
        h, R = s.fk(loc, root); ia, ib, ic = s.i[a], s.i[b], s.i[c]; va, vb = s.H[ib]-s.H[ia], s.H[ic]-s.H[ib]; la, lb = np.linalg.norm(va), np.linalg.norm(vb); S = h[ia]; d = np.asarray(tgt, float)-S; D = np.clip(np.linalg.norm(d), abs(la-lb)+.02, (la+lb)*.998); u = unit(d); x = (la*la-lb*lb+D*D)/(2*D); y = np.sqrt(max(la*la-x*x, 0)); p = np.asarray(pole, float); p = unit(p-(p@u)*u); E = S+u*x+p*y; W = S+u*D; h0 = np.cross(va, vb); h1 = np.cross(E-S, W-E)
        Ra = frame(E-S, h1)@frame(va, h0).T; Rb = frame(W-E, h1)@frame(vb, h0).T; Rp = R[s.par[ia]]; loc[a] = Rp.T@Ra; loc[b] = Ra.T@Rb; return Rb
    def turn(s, loc, root, n, Rw): h, R = s.fk(loc, root); loc[n] = R[s.par[s.i[n]]].T@Rw
    def fist(s, loc, sd, k=1.):
        """握拳：每节手指往掌心弯。"""
        F = s.hf[sd]; pn = F[:, 0]*(1 if sd == 'L' else -1)
        for f, a in (('idx', (62, 78, 40)), ('mid', (66, 80, 42)), ('rng', (70, 82, 42)), ('pky', (74, 82, 42)), ('thb', (30, 36, 34))):
            for j in range(3): n = f'{f}{j+1}_{sd}'; i = s.i[n]; d = unit(s.TT[i]-s.H[i]); ax = unit(np.cross(d, pn if f != 'thb' else -F[:, 2])); g = np.radians(a[j]*k); X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); loc[n] = np.eye(3)+np.sin(g)*X+(1-np.cos(g))*X@X
    def solve(s, S):
        """S: root=(前, 左, 高) 胯在哪、yaw、hips/spine/chest/neck/head=(侧, 俯, 转)、手 LH/RH=(手腕去哪) 或 None、肘 LE/RE、手朝向 LHF/RHF=(手指朝哪, 虎口朝哪)、脚 LF/RF=(前, 左, 高, 转多少, 脚跟抬多少)、膝 LK/RK、fist='LR'。"""
        loc = {}; hip = s.H[s.i['hips']]; loc['root'] = rot('z', S.get('yaw', 0)); Rr = loc['root']; r0 = s.H[0]; root = np.array(S['root'], float)-(r0+Rr@(hip-r0))
        for n in ('hips', 'spine', 'chest', 'neck', 'head'): loc[n] = eul(S.get(n, (0, 0, 0)))
        for sd in 'LR':
            m = 1 if sd == 'L' else -1; F = S.get(sd+'F')
            if F is not None:
                x, y, zz, yw, lift = F; Rf = Rr@rot('z', yw)@rot('y', lift); ball = s.z['ball']*[1, m, 1]; ank = s.H[s.i['foot_'+sd]]; tgt = Rr@np.array([x, y, 0])+[root[0]*0, 0, 0]+np.array([0, 0, zz+ball[2]])+Rf@(ank-ball); s.limb(loc, root, 'thigh_'+sd, 'shin_'+sd, 'foot_'+sd, tgt, Rr@np.array(S.get(sd+'K', (1, .15*m, 0)), float)); s.turn(loc, root, 'foot_'+sd, Rf); loc['toe_'+sd] = rot('y', -lift)
            T = S.get(sd+'H')
            if T is not None:
                Rb = s.limb(loc, root, 'uarm_'+sd, 'farm_'+sd, 'hand_'+sd, Rr@np.array(T, float), Rr@np.array(S.get(sd+'E', (-.5, .6*m, -.6)), float)); Q = S.get(sd+'HF')
                if Q is not None: Y = unit(Rr@np.array(Q[0], float)); Z = Rr@np.array(Q[1], float); Z = unit(Z-(Z@Y)*Y); s.turn(loc, root, 'hand_'+sd, np.stack([np.cross(Y, Z), Y, Z], 1)@s.hf[sd].T)
            if sd in S.get('fist', ''): s.fist(loc, sd)
        return loc, root
    def skin(s, h, R):
        V = np.zeros_like(s.P); B = np.zeros((len(s.P), 3, 3))
        for c in range(4): k = s.wi[:, c]; w = s.ww[:, c]; V += w[:, None]*(h[k]+np.einsum('nij,nj->ni', R[k], s.P-s.H[k])); B += w[:, None, None]*R[k]
        N = unit(np.einsum('nij,nj->ni', B, s.N)); T = np.einsum('nij,nj->ni', B, s.T); T = unit(T-(T*N).sum(1, keepdims=True)*N); return V, N, T
    def item(s, h, R): V, N, T = s.skin(h, R); return (s.look, (toM(V)/K0).astype(np.float32), toM(N).astype(np.float32), np.c_[toM(T), s.sg].astype(np.float32))
    def cloth(s):
        """接上裁缝那只的布料引擎；挡布的粗细换成这个人的。"""
        d = os.environ.get('TAILOR')
        if not d: return None
        sys.path.insert(0, d); from cloth import Cloth
        c = Cloth(s, .6); a = s.z['caps']; q = [(a[0], a[1]), (a[2], a[3]), (a[4], a[5])]*2+[(a[6], a[7]), (a[7], a[8]), (a[8], a[9]), (.06, .045), (.06, .045), (.07, .07), (.07, .07), (a[6], a[7])]; c.C = [(x[0], x[1], r0, r1, x[4]) for x, (r0, r1) in zip(c.C, q)]; return c
class Sword(Look):
    def __init__(s, k, size=1024):
        import cv2
        d = pickle.load(open(PK+'剑_成.pkl', 'rb')); s.who = '剑'; s.V0 = d['V']; s.F = d['F']; s.N0 = d['N']; s.U = d['UV']; s.I = np.zeros(len(s.F), int); s.names = ['剑']; T = tangents_of(s.V0, s.F, s.U, s.N0); s.T0 = T[:, :3]; s.sg = T[:, 3]; rd = lambda n: cv2.resize(cv2.cvtColor(cv2.imread(PK+f'剑_{k}_{n}.jpg'), cv2.COLOR_BGR2RGB), (size, size), interpolation=cv2.INTER_AREA); s.tex = dict(c=(np.linspace(0, 1, 256)**2.2).astype(np.float32)[rd('底色')], n=rd('法线'), o=rd('遮挡粗糙金属')); s.mip = {}
        for q, t in s.tex.items():
            s.mip[q] = [t]
            while s.mip[q][-1].shape[0] > 128: s.mip[q].append(cv2.resize(s.mip[q][-1], None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA))
    def item(s, B, h, R, sd, flip=False):
        """握在手里：柄从小指穿到虎口，剑尖从虎口那头出去；flip 反手。"""
        i = B.i['hand_'+sd]; F = R[i]@B.hf[sd]; pm = B.z['palm']*[1 if sd == 'L' else -1, 1, 1]; O = h[i]+F@pm; Z = -F[:, 2]*(-1 if flip else 1); X = F[:, 1]; M = np.stack([X, np.cross(Z, X), Z], 1); s.V = ((toM(O+s.V0@M.T))/K0).astype(np.float32); return (s, s.V, toM(s.N0@M.T).astype(np.float32), np.c_[toM(s.T0@M.T), s.sg].astype(np.float32))
def rest(B, S):
    """从站着起头：手脚都在原位的那一套数，键和 S 一样，好一点点挪过去。"""
    w = lambda n: B.H[B.i[n]]; o = dict(root=w('hips')); f = lambda sd, k: dict(H=w('hand_'+sd), F=np.array([*(B.z['ball']*[1, 1 if sd == 'L' else -1, 0])[:2], 0, 0, 0]))[k]
    for k in S: o[k] = o.get(k, f(k[0], k[1]) if k in ('LH', 'RH', 'LF', 'RF') and S[k] is not None else S[k] if k in ('LE', 'RE', 'LK', 'RK', 'LHF', 'RHF', 'fist') or S[k] is None else np.asarray(S[k])*0.)
    return o
def mix(A, S, u): return {k: S[k] if isinstance(S[k], str) or S[k] is None or k in ('LHF', 'RHF', 'LE', 'RE', 'LK', 'RK') else np.asarray(A[k], float)*(1-u)+np.asarray(S[k], float)*u for k in S}
def run(B, S, n=80, hold=40, start=None):
    """从站姿（或 start）走到位再停一会儿，布一路跟着算。"""
    A = start or rest(B, S); C = B.cloth()
    for k in range(n) if C else (n-1,): u = min(1., (k+1)/(n-hold)); loc, root = B.solve(mix(A, S, u*u*(3-2*u))); h, R = B.fk(loc, root); C and C.step(h, R)
    return h, R
def at(p, yaw, pitch=0):
    """三维里的一点（米）落在画面坐标哪儿，近看时拿来当 cx、cz。"""
    q = toM(np.asarray(p, float))/K0; s = Shot(np.zeros((3, 3), np.float32), np.array([[0, 1, 2, 2]], np.int32), yaw=yaw, pitch=pitch, W=8, H=8); return float(q@s.R[0]), float(q@s.R[1])
def ground(B, h, R): V = B.skin(h, R)[0]; k = np.isin(B.L, ('鞋左', '鞋右', '靴左', '靴右')); return float(V[k, 2].min())
