"""摆姿势：给胯、上身、头、两脚、枪、盾，解出全身每根骨头，布跟着真算；再蒙皮出图，看甲片会不会互相穿。
  python pose.py 骨架.npz 输出.png 姿势名[,姿势名…] [yaw=0,60] [k=.6] [box=…]        快看（几秒一张）
坐标：x 朝前、y 朝他左手、z 朝上，米。镜头在 -y 那一侧。所有角度都是度。
控制量（没写的照静止站姿）：
  pel 胯比静止时挪多少；hip (转, 前倾, 侧倒)；spine (前弯, 侧弯, 拧)；head (左右, 低头)
  foot_R foot_L  (x, y, 朝向, 踮脚[, 离地])      脚踝在地上的位置、脚尖朝哪、脚跟抬多少度、整只脚抬多高（米，可以不写）
  lance  dict(at=握把在哪, d=枪尖朝哪, slide=手往枪尾滑多少, roll=None 自动)      shield dict(at=握把在哪, rot=(转, 前倾, 侧倒), roll=None, tilt=None)
  el_R el_L  胳膊肘往哪边顶（方向）；sh_R sh_L 肩头 (抬, 往前)；free 里写 'lance' 'shield' 就是脱手，at/d/rot 直接说它在哪"""
import sys, os, time, numpy as np, numba as nb
from sway import Cloth, ride
rad = np.radians
def rx(a): c, s = np.cos(rad(a)), np.sin(rad(a)); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(rad(a)), np.sin(rad(a)); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(rad(a)), np.sin(rad(a)); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def unit(v): v = np.asarray(v, float); return v/max(np.linalg.norm(v), 1e-12)
def axis(u, a): u = unit(u); K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); return np.eye(3)+np.sin(rad(a))*K+(1-np.cos(rad(a)))*K@K
def align(a, b):
    """把方向 a 转到 b 的最短的转法。"""
    a, b = unit(a), unit(b); c = a@b
    if c < -.9999: return axis(np.cross(a, [1, 0, 0]) if abs(a[0]) < .9 else np.cross(a, [0, 1, 0]), 180)
    v = np.cross(a, b); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3)+K+K@K/(1+c)
def part(A, B, t):
    """从朝向 A 转到 B，走 t 成。"""
    D = A.T@B; c = np.clip((np.trace(D)-1)/2, -1, 1); a = np.arccos(c)
    if a < 1e-6: return A.copy()
    u = np.array([D[2, 1]-D[1, 2], D[0, 2]-D[2, 0], D[1, 0]-D[0, 1]]); u = u/max(np.linalg.norm(u), 1e-9); return A@axis(u, np.degrees(a)*t)
def frame(a, h): a = unit(a); h = np.asarray(h, float); h = unit(h-a*(h@a)); return np.stack([a, h, np.cross(a, h)], 1)
@nb.njit(cache=True, fastmath=True, parallel=True)
def lbs(P, wi, ww, H, h, R, rot):
    n = P.shape[0]; out = np.zeros((n, 3))
    for v in nb.prange(n):
        for c in range(4):
            w = ww[v, c]
            if w <= 0: continue
            k = wi[v, c]; d0, d1, d2 = P[v, 0]-(0. if rot else H[k, 0]), P[v, 1]-(0. if rot else H[k, 1]), P[v, 2]-(0. if rot else H[k, 2])
            for a in range(3): out[v, a] += w*((0. if rot else h[k, a])+R[k, a, 0]*d0+R[k, a, 1]*d1+R[k, a, 2]*d2)
    return out
class Rig:
    def __init__(self, fn):
        d = np.load(fn); self.d = d; self.P, self.N, self.UV, self.F = d['P'].astype(float), d['N'].astype(float), d['UV'], d['F']; self.wi, self.ww = d['wi'].astype(np.int64), d['ww'].astype(float); self.H, self.names, self.par, self.nb = d['H'], [str(n) for n in d['bn']], d['par'], int(d['nbody']); self.i = {n: k for k, n in enumerate(self.names)}; self.parts, self.off, self.mat = [str(n) for n in d['names']], d['off'], [str(m) for m in d['mat']]; self.grid = {k[5:]: d[k] for k in d.files if k[:5] == 'grid_'}; self.gr = {'R': d['grip_R'].astype(float), 'L': d['grip_L'].astype(float)}; self.hf = {'R': np.ascontiguousarray(d['hfR'].astype(float)), 'L': np.ascontiguousarray(d['hfL'].astype(float))}      # 手的三个方向：横着穿过手掌、手背往指根、小指往食指
        self.foot = {s: {k: d[f'{k}_{s}'] for k in ('ball', 'tip', 'heel')} for s in 'LR'}; self.yaw = {s: np.degrees(np.arctan2(*(f['tip']-f['heel'])[[1, 0]])) for s, f in self.foot.items()}
    def at(self, n): return self.H[self.i[n]]
    def skin(self, h, R): return lbs(self.P, self.wi, self.ww, self.H, h, R, False)
    def turn(self, V, R): return lbs(V, self.wi, self.ww, self.H, self.H, R, True)
def rest(r): return dict(pel=np.zeros(3), hip=np.zeros(3), spine=np.zeros(3), head=np.zeros(2), foot_R=np.r_[r.at('foot_R')[:2], r.yaw['R'], 0], foot_L=np.r_[r.at('foot_L')[:2], r.yaw['L'], 0], lance=dict(at=r.gr['R'].copy(), d=np.array([0, 0, 1.]), slide=0., roll=0., tilt=0.), shield=dict(at=r.gr['L'].copy(), rot=np.zeros(3), roll=0., tilt=0.), el_R=r.at('farm_R')-(r.at('uarm_R')+r.at('hand_R'))/2, el_L=r.at('farm_L')-(r.at('uarm_L')+r.at('hand_L'))/2, sh_R=np.zeros(2), sh_L=np.zeros(2), free=())
def mix(a, b, t):
    """两套控制量之间走 t 成（枪的方向走弧线）。"""
    o = {}
    for k in a:
        x, y = a[k], b.get(k, a[k])
        if isinstance(x, dict): y = {**x, **y}; o[k] = {q: (unit(x[q]*(1-t)+np.asarray(y[q], float)*t+1e-6) if q == 'd' else (y[q] if x[q] is None or y[q] is None else np.asarray(x[q], float)*(1-t)+np.asarray(y[q], float)*t)) for q in x}
        elif x is None or y is None or k == 'free': o[k] = y
        else: x, y = np.asarray(x, float), np.asarray(y, float); o[k] = (np.r_[x, 0.] if x.ndim and len(x) < len(y) else x)*(1-t)+(np.r_[y, 0.] if y.ndim and len(y) < len(x) else y)*t
    return o
def bend2(S, T, L1, L2, pole):
    """两节骨头：根 S 够到 T，中间那个关节往 pole 那边顶。够不着就伸直，返回 (关节, 实际够到哪)。"""
    v = T-S; D = np.linalg.norm(v); u = v/max(D, 1e-9); D2 = min(max(D, abs(L1-L2)+.02), (L1+L2)*.999); a = (D2*D2+L1*L1-L2*L2)/(2*D2); q = np.asarray(pole, float); q = unit(q-u*(q@u)); return S+u*a+q*np.sqrt(max(L1*L1-a*a, 0)), S+u*D2
@nb.njit(cache=True)
def grab(S, G, base, ax, gw, ew, HF, L1, L2, pole, sws, ros, tis, tail, tip):
    """胳膊够到握把，手在杆上怎么转（ro）、杆在拳头里斜多少（ti）、胳膊肘往哪边摆（sw），挑一个最顺的。
    手腕：伸直最好，往手心手背弯 50 度、往两侧偏 28 度以内都自然；小臂拧 80 度以内自然。杆别从小臂和大臂里穿过去。返回 (分, ro, ti, sw, 弯, 偏, 拧, 差多远, 离杆)"""
    def rot(u, a):
        c, s = np.cos(np.radians(a)), np.sin(np.radians(a)); x, y, z = u; return np.array([[c+x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s], [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s], [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])
    ln = lambda v: np.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])+1e-12
    best = np.full(9, 1e9); gu = gw/ln(gw)
    for ro in ros:
        R1 = rot(ax, ro)@base; nx = np.cross(ax, R1@gu); nx = nx/ln(nx)
        for ti in tis:
            Rg = rot(nx, ti)@R1; W = G-Rg@gw; v = W-S; D = ln(v); u = v/D; D2 = min(max(D, abs(L1-L2)+.02), (L1+L2)*.999); a = (D2*D2+L1*L1-L2*L2)/(2*D2); T = S+u*D2; miss = abs(D-D2); HR = (Rg@HF).T.copy()
            for sw in sws:
                q = rot(u, sw)@pole; q = q-u*(q@u); q = q/ln(q); E = S+u*a+q*np.sqrt(max(L1*L1-a*a, 0.)); f = (T-E)/ln(T-E); hi = np.cross(E-S, T-E); hi = hi/ln(hi); vx, vy, vz = HR[0]@f, HR[1]@f, HR[2]@f
                be = np.degrees(np.arctan2(vx, vy)); de = np.degrees(np.arcsin(min(1., max(-1., vz)))); X = HR[0]-f*(HR[0]@f); X = X/ln(X); tw = np.degrees(np.arctan2(np.cross(hi, X)@f, hi@X)); near = 1.
                if tail > 0:      # 杆离小臂、大臂的轴多远
                    for k in range(9):
                        Q, r = (E+(T-E)*(k*.2), .17+.02*k) if k < 5 else (S+(E-S)*((k-5)*.3), .16); w = Q-G; t = min(tip, max(-tail, w@ax)); near = min(near, ln(w-ax*t)-r)
                c = (be/50)**2*6+(de/28)**2*6+(tw/80)**2*5+max(0., abs(be)-62)*.8+max(0., abs(de)-36)*1.2+max(0., abs(tw)-105)*.5+600*miss+abs(ti)*.07+(sw/70)**2*5+max(0., .02-near)*60
                if c < best[0]: best[:] = np.array([c, ro, ti, sw, be, de, tw, miss, near])
    return best
def solve(r, c):
    n, i, H = len(r.names), r.i, r.H; h, R = np.zeros((n, 3)), np.tile(np.eye(3), (n, 1, 1)); h[i['root']] = [*(H[i['hips']]+c['pel'])[:2], 0]; h[i['hips']] = H[i['hips']]+c['pel']; a = c['hip']; R[i['hips']] = rz(a[0])@ry(a[1])@rx(a[2])
    def put(nm, Rw=None): q = i[nm]; p = r.par[q]; h[q] = h[p]+R[p]@(H[q]-H[p]); R[q] = R[p] if Rw is None else Rw; return h[q]
    b, s_, t = c['spine']; Rh = R[i['hips']]; put('spine', Rh@rz(t*.4)@ry(b*.45)@rx(s_*.45)); Rc = R[i['spine']]@rz(t*.6)@ry(b*.55)@rx(s_*.55); put('chest', Rc); y, p = c['head']; put('neck', Rc@rz(y*.4)@ry(p*.4)); put('head', Rc@rz(y)@ry(p)); info = {}
    for s, k in (('R', -1), ('L', 1)):
        g, w0, gun = r.gr[s], r.at('hand_'+s), 'lance' if s == 'R' else 'shield'; it = c[gun]; up, fw = c['sh_'+s]; put('shoulder_'+s, Rc@rz(-k*fw)@rx(k*up)); put('uarm_'+s); S = h[i['uarm_'+s]]; e0, s0 = r.at('farm_'+s), r.at('uarm_'+s); L1, L2 = np.linalg.norm(e0-s0), np.linalg.norm(w0-e0); base = align([0, 0, 1], it['d']) if s == 'R' else rz(it['rot'][0])@ry(it['rot'][1])@rx(it['rot'][2]); ax = base[:, 2]; G = np.asarray(it['at'], float); pole = Rc@(e0-(s0+w0)/2) if c['el_'+s] is None else np.asarray(c['el_'+s], float); lead = np.zeros(3)
        if gun in c['free']:      # 脱手：东西自己待着，手先跟着胸口
            R[i[gun]] = base; h[i[gun]] = G; gun = None; G = S+Rc@(g-s0); base = Rc; ax = base[:, 2]; ro, ti = 0., 0.
        else: ro, ti = it['roll'], it['tilt']
        if ro is None:
            lim = 45 if s == 'R' else 24; o = grab(S, G, base, ax.copy(), g-w0, w0-e0, r.hf[s], L1, L2, pole, np.arange(-60., 61, 20) if c['el_'+s] is None else np.arange(-30., 31, 15), np.arange(-180., 180, 10), np.linspace(-lim, lim, 7), 2.5-it.get('slide', 0) if s == 'R' else 0., 1.9+it.get('slide', 0)); ro, ti = o[1], o[2]; info[s] = dict(弯=round(o[4]), 偏=round(o[5]), 拧=round(o[6]), 差=round(o[7], 3), 离杆=round(o[8], 2)); Wt = G-axis(np.cross(ax, axis(ax, ro)@base@unit(g-w0)), ti)@axis(ax, ro)@base@(g-w0); pole = axis(Wt-S, o[3])@pole
        info['握'+s] = dict(roll=float(ro), tilt=float(ti), el=pole); R1 = axis(ax, ro)@base; Rg = axis(np.cross(ax, R1@unit(g-w0)), ti)@R1; E, T = bend2(S, G+Rg@(w0-g), L1, L2, pole); hi = np.cross(E-S, T-E); o0 = np.cross(e0-s0, w0-e0); R[i['uarm_'+s]] = frame(E-S, hi)@frame(e0-s0, o0).T; h[i['farm_'+s]] = E; R[i['farm_'+s]] = frame(T-E, hi)@frame(w0-e0, o0).T; h[i['hand_'+s]] = T; R[i['hand_'+s]] = Rg
        for q, nm in enumerate(r.names[:r.nb]):
            if nm[-2:] == '_'+s and nm[:3] in ('idx', 'mid', 'rng', 'pky', 'thb'): put(nm)
        if gun: h[i[gun]] = T+Rg@(g-w0)+(unit(it['d'])*it['slide'] if s == 'R' else 0); R[i[gun]] = R1 if s == 'R' else base
        # 腿
        put('thigh_'+s); Hp = h[i['thigh_'+s]]; x, y_, yw, hl, up = (*c['foot_'+s], 0.)[:5]; f = r.foot[s]; A0 = r.at('foot_'+s); Rf = rz(yw-r.yaw[s])@axis(rz(r.yaw[s])@[0, 1., 0], hl); A = np.array([x, y_, A0[2]+up]); ball = A+rz(yw-r.yaw[s])@(f['ball']-A0); A = ball+Rf@(A0-f['ball']); k0, a0 = r.at('shin_'+s), A0; h0 = r.at('thigh_'+s); L1, L2 = np.linalg.norm(k0-h0), np.linalg.norm(a0-k0); fd = rz(yw)@[1., 0, 0]; K, T = bend2(Hp, A, L1, L2, fd+[0, 0, .15]); info['腿'+s] = round(float(np.linalg.norm(T-A)), 3); f0 = rz(r.yaw[s])@[1., 0, 0]; o0 = np.cross(f0, [0, 0, 1.]); o1 = np.cross(K-Hp, T-K); o1 = o1 if np.linalg.norm(o1) > 1e-5 else np.cross(T-Hp, -fd); o1 = o1*np.sign(o1@np.cross(fd, [0, 0, 1.])+1e-9)
        R[i['thigh_'+s]] = frame(K-Hp, o1)@frame(k0-h0, o0).T; h[i['shin_'+s]] = K; R[i['shin_'+s]] = frame(T-K, o1)@frame(a0-k0, o0).T; h[i['foot_'+s]] = T; R[i['foot_'+s]] = Rf; put('toe_'+s, rz(yw-r.yaw[s]) if hl > 0 else None)
        follow(r, h, R, s)
    h[r.nb:], R[r.nb:] = ride(r, h, R)      # 布先跟着挂它的甲走，要它自己垂就再跑 drape
    return h, R, info
def follow(r, h, R, s):
    """跟着走的几块甲：护手圈、肘甲、护膝、肩甲、胯甲。"""
    i, H = r.i, r.H
    for nm, a, b, t in (('cuff_', 'farm_', 'hand_', .5), ('elbow_', 'uarm_', 'farm_', .5), ('pauld_', 'shoulder_', 'uarm_', .45), ('knee_', 'thigh_', 'shin_', .5)): q, u, v = i[nm+s], i[a+s], i[b+s]; p = r.par[q]; h[q] = h[p]+R[p]@(H[q]-H[p]); R[q] = part(R[u], R[v], t)
    q, u, v = i['tasset_'+s], i['hips'], i['thigh_'+s]; h[q] = h[u]+R[u]@(H[q]-H[u]); D = R[u].T@R[v]; a, b = r.at('thigh_'+s), r.at('shin_'+s); z = D@unit(b-a); w = np.clip(z[0]*2.2+abs(z[1])*.4, 0, 1); R[q] = part(R[u], R[v], .62*w)      # 大腿往前抬、往外开才顶起胯甲；往后伸不带
def drape(r, c, lead=36, hold=54, wind=(0, 0, 0), c0=None, stiff=1.):
    """从静止站姿走到这个姿势再停一会儿，布真算出来落好。"""
    cl = Cloth(r); a = c0 or rest(r); q = solve(r, c)[2]; c = {**c, **{k: {**c[k], 'roll': q['握'+s]['roll'], 'tilt': q['握'+s]['tilt']} for k, s in (('lance', 'R'), ('shield', 'L'))}, 'el_R': q['握R']['el'], 'el_L': q['握L']['el']}      # 手怎么握、胳膊肘往哪摆，只在最后那张上挑一次，路上跟着过渡
    for t in range(lead+hold): u = min(1, (t+1)/lead); u = u*u*(3-2*u); h, R, info = solve(r, mix(a, c, u)); cl.step(h, R, wind=wind, stiff=stiff)
    return h, R, q
def poses(r):
    """几个试摆的姿势，查穿帮用，也当站架的提议；真正的招在另一条串里编。"""
    o = {'静止': {}}
    def arm(c, R_=None, L_=None):
        """枪、盾的握把写成离肩头多远，好对着胳膊摆。"""
        h = solve(r, {**rest(r), **c, 'free': ('lance', 'shield')})[0]
        for k, s, v in (('lance', 'R', R_), ('shield', 'L', L_)): c[k] = {**dict(roll=None, tilt=None), **c[k], **({'at': h[r.i['uarm_'+s]]+v} if v is not None else {})}
        return c
    fly = dict(at=np.zeros(3), d=np.array([0, 0, 1.]), rot=np.zeros(3))
    o['站架'] = dict(pel=[.02, 0, -.10], hip=[-34, 3, 0], spine=[5, 0, -4], head=[30, 4], foot_L=[.50, .30, 2, 0], foot_R=[-.52, -.32, -52, 0], shield=dict(at=[1.02, .30, 2.50], rot=[-46, 0, 0], roll=None, tilt=None), lance=dict(at=[-.12, -.98, 2.06], d=[.93, .02, .30], slide=.55, roll=None, tilt=None), el_R=[-.7, -.6, .1], el_L=[-.2, .9, -.3])
    o['架盾'] = arm(dict(pel=[-.16, 0, -.62], hip=[-24, 10, 0], spine=[12, 0, -4], head=[18, -2], foot_L=[.62, .26, 4, 0], foot_R=[-.92, -.26, -46, 34], shield=dict(fly, at=[1.00, .34, 2.52], rot=[-30, -4, 0]), lance=dict(fly, d=[.985, .10, .02], slide=1.1), el_R=[-.5, -.7, -.5], el_L=[-.2, .9, -.4]), R_=[.46, -.14, -.24])
    o['突刺'] = arm(dict(pel=[.42, 0, -.50], hip=[26, 9, 0], spine=[7, 0, 16], head=[-34, -4], foot_L=[1.12, .34, 2, 0], foot_R=[-.98, -.24, -44, 26], lance=dict(fly, d=[.995, .02, -.03], slide=1.6), shield=dict(fly, at=[.10, 1.26, 2.52], rot=[62, 0, 0]), el_R=[-.2, -.9, -.4], el_L=[-.8, .3, -.3], sh_R=[2, 14]), R_=[.92, -.18, -.44])
    o['举盾'] = arm(dict(pel=[-.05, 0, -.14], hip=[-18, -6, 0], spine=[-9, 0, -6], head=[14, -12], foot_L=[.44, .34, 6, 0], foot_R=[-.56, -.34, -50, 0], shield=dict(fly, rot=[-34, -26, 0]), lance=dict(fly, at=[-.30, -1.02, 2.15], d=[.55, -.25, .80], slide=.1), el_R=[-.6, -.7, 0], el_L=[.1, 1., -.6], sh_L=[14, 6]), L_=[.55, .12, .78])
    return o
def view(r, h, R, fn, yaw=(0,), k=.6, box=(-140, -60, 960, 1190), T_=None, **kw):
    import look
    from PIL import Image
    V, N, T = r.skin(h, R), r.turn(r.N, R), r.turn(T_[0], R); m = lambda a: np.stack([a[:, 1], -a[:, 0], a[:, 2]], 1); V, N, T = m(V)/(4.4/1127), m(N), m(T); P = {}
    for j, n in enumerate(r.parts): a, b = r.off[j], r.off[j+1]; f = r.F[(r.F[:, 0] >= a) & (r.F[:, 0] < b)]-a; P[n] = dict(V=V[a:b], N=N[a:b], F=f, U=r.UV[a:b], T=T[a:b], sg=T_[1][a:b], mat=r.mat[j])
    TX = look.tex(); return np.hstack([look.render(P, TX, yaw=y, box=box, k=k, **kw) for y in yaw])
def tang(r):
    from paint import tangents
    T, S = np.zeros_like(r.P), np.ones(len(r.P))
    for j, n in enumerate(r.parts): a, b = r.off[j], r.off[j+1]; f = r.F[(r.F[:, 0] >= a) & (r.F[:, 0] < b)]-a; V = r.P[a:b]; N = r.N[a:b]; m = lambda q: np.stack([q[:, 1], -q[:, 0], q[:, 2]], 1); t, s = tangents(dict(V=m(V)/(4.4/1127), N=m(N), U=r.UV[a:b], F=f)); T[a:b] = np.stack([-t[:, 1], t[:, 0], t[:, 2]], 1); S[a:b] = s
    return T, S
if __name__ == '__main__':
    from PIL import Image
    t = time.time(); r = Rig(sys.argv[1]); nm = sys.argv[3].split(','); o = dict(x.split('=', 1) for x in sys.argv[4:] if '=' in x); A = poses(r); T_ = tang(r); ims = []; f = lambda k, d: tuple(float(v) for v in o.get(k, d).split(','))
    for n in nm: h, R, info = drape(r, {**rest(r), **A[n]}) if n != '静止' else solve(r, rest(r)); print(n, {k: v for k, v in info.items() if k[0] != '握'}, {k: (v['roll'], round(v['tilt'])) for k, v in info.items() if k[0] == '握'}, f'{time.time()-t:.1f}s', flush=True); ims.append(view(r, h, R, None, yaw=f('yaw', '0,60'), k=float(o.get('k', .6)), box=f('box', '-140,-60,960,1190'), T_=T_))
    Image.fromarray(np.vstack(ims) if o.get('竖') else np.hstack(ims)).save(sys.argv[2]); print(f'{time.time()-t:.1f}s')
