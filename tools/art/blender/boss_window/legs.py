"""腿：大腿箍、腿甲、尖棱护膝、胫甲、三层脚背甲、鞋跟、脚踝的刺。先照正面摆一条腿，再各自往外转。"""
import numpy as np
from kit import *
YAW = dict(R=33., L=-17.); SX = dict(R=-1., L=1.); KX, AX_ = 81.5, 93.; HIP = (47., 566., 0.)
def shift(y): return np.interp(y, [520, 566, 700, 826, 1062, 1140], [44, 47, 64, KX, AX_, AX_+1])      # 腿的中线离身子中线多远
def dshift(y): return np.interp(y, [560, 826, 1062, 1140], [0, 7, -4, -4])
def place(m, s, yaw=1.):
    """局部（a 横、y 高、b 往前）→ 站好的位置。yaw 可以按高度变。"""
    m = m if s == 'R' else m.mirror(); y = GY-m.V[:, 2]; k = yaw(y) if callable(yaw) else np.full(len(y), yaw); a = np.radians(YAW[s])*k; x, d = m.V[:, 0], -m.V[:, 1]; m = m.copy(); m.V[:, 0] = x*np.cos(a)-d*np.sin(a)+SX[s]*shift(y)-.5; m.V[:, 1] = -(x*np.sin(a)+d*np.cos(a)+dshift(y)); return m
q3 = lambda P: p3(np.asarray(P, float)+np.array([CX, 0, 0]))
def ring_(y, w, f, b, n=1.): return [(0, y, f), (.42*w, y, f*.82), (.80*w, y, f*.46), (w, y, 0), (.88*w, y, -b*.55), (.48*w, y, -b*.92), (0, y, -b)]
def sym(H): H = np.asarray(H, float); R = H[:, 1:].copy(); R[..., 0] *= -1; return np.concatenate([H[:, ::-1], R], 1)
def closedring(rows, dy=None):
    """前后都有的一圈，从后中线绕一周。"""
    H = np.array(rows, float); H = H if dy is None else H+np.asarray(dy)[..., None]*np.array([0, 1, 0]); L = H.copy(); L[..., 0] *= -1; return np.concatenate([L[:, ::-1], H[:, 1:-1]], 1)      # 后中 → 图左侧 → 前中 → 图右侧
def base():
    o = {}
    # 里面的黑腿
    A = np.radians(np.arange(0, 360, 30)); C = []
    for y, w, f, b, a0 in ((548, 34, 33, 40, 4), (580, 36, 34, 40, 2), (640, 32.5, 31.5, 33, 0), (710, 31, 29.5, 31, 0), (780, 27, 21, 27, 0), (826, 25, 22, 25, 0), (870, 27, 20, 28, 0), (910, 30, 22, 31, 0), (980, 22, 18, 22, 0), (1040, 15, 13, 14, 0), (1080, 14, 16, 16, 0), (1100, 13, 18, 18, 0)): C.append(np.stack([a0*0+np.cos(A)*w, np.full(len(A), float(y)), np.where(np.sin(A) > 0, f, b)*np.sin(A)], 1))
    G = loft(q3(C)[:, ::-1], 2, 1, closed=True); o['黑衬_腿'] = (gmesh(G, True, 60), 'dark')
    # 大腿箍
    r = [ring_(634, 37.5, 38, 38), ring_(648, 38.5, 39, 39), ring_(662, 37.5, 38, 38)]; G = loft(q3(closedring(r)), 1, 2, closed=True); o['大腿箍'] = (panel(G, 4.5, 'tb', 3., 1.0, inner=False, closed=True, ang=40), 'plate')
    # 腿甲：前面和两侧，后面空着露黑衬
    H = [[(0, 703, 38), (15, 704, 35), (28, 706, 23), (35.5, 710, 3), (33, 714, -15)], [(0, 728, 39.5), (15.5, 728, 36), (29, 729, 23), (36, 731, 2), (33.5, 734, -17)], [(0, 760, 36), (15, 760, 32.5), (28.5, 760, 20), (35, 762, 0), (32, 764, -19)], [(0, 797, 24), (14, 797, 20.5), (26, 794, 10), (33.5, 787, -4), (31, 776, -20)]]
    G = loft(q3(sym(H)), [2, 2, 2], [2, 2, 2, 2, 2, 2, 2, 2], cv=(4,)); G = chamfer(G, cols=[8], w=1.2, k=.25); o['腿甲'] = (panel(G[:, ::-1], 4, 'tblr', 2.8, .9, inner=True, ang=36), 'plate')
    # 护膝：四面尖锥，四道棱收到膝盖正中
    c, pk = np.array([(0, 762, 36), (43, 826, 7), (0, 898, 38.5), (-43, 826, 7)], float), np.array([0, 819, 59.])
    def cone(c, pk, n=4, m=4, dent=2.2, lift=0.):
        """四个面各自稍稍往里凹；从一圈边线收到中间一个尖。"""
        E_ = []
        for i in range(4):
            a, b = c[i], c[(i+1) % 4]; t = np.linspace(0, 1, n, endpoint=False); bow = np.zeros((n, 3)); bow[:, 0] = np.sign(a[0]+b[0])*4*t*(1-t)*1.6; E_.append(a+(b-a)*t[:, None]+bow)
        E_ = np.vstack(E_); k = np.r_[0, .10, np.linspace(.36, 1, m-1)]; rows = []
        for u in k: q = E_+(pk-E_)*u; ph = np.tile(np.linspace(0, 1, n, endpoint=False), 4); q[:, 2] -= dent*4*ph*(1-ph)*np.sin(np.pi*min(u*1.1, 1)); rows.append(q)
        return np.array(rows)
    G = cone(c, pk); G = q3(G)[:, ::-1]; ms = [gmesh(G, True, 20)]; e = np.clip(np.linalg.norm(G-G[:1], axis=2), 0, 99); ms[0].e = np.concatenate([e, e[:, :1]], 1).ravel(); W = np.stack([G[0], G[0]+np.array([0, 6., 0]), (G[0]-q3([0, 822, 0]))*np.array([.8, 1, .8])+q3([0, 822, 0])+np.array([0, 7., 0])]); ms.append(gmesh(W[:, ::-1], True, 30)); o['护膝'] = (join(ms), 'plate'); o['护膝'][0].ang = 20
    L = np.vstack([c, c[:1]]); P = np.vstack([densify(L, 14)]); bow = q3(P); ms = []
    # 护膝边上的一道压边
    E1 = G[0][::-1]; P = np.vstack([E1, E1[:1]]); o['护膝边'] = (sweep(E1+np.array([0, -1.2, 0]), [(-1.7, -1.4), (-1.0, .9), (1.0, .9), (1.7, -1.4)], up=np.array([0, -1., 0]), closed=True, ang=40), 'plate')
    # 护膝底下再垫一层人字形的甲片
    P = np.array([(-45.5, 840, 3), (-36, 853, 15), (-24, 868, 26), (-11, 886, 34.5), (0, 903, 37.5), (11, 886, 34.5), (24, 868, 26), (36, 853, 15), (45.5, 840, 3)], float); k = np.array([.12, .8, 1, 1, .95, 1, 1, .8, .12]); o['护膝垫'] = (sweep(q3(P), [(-6.5, -2.2), (-6.5, .2), (0, 1.5), (4.2, 2.7), (6, 1.4), (6, -2.2)], up=np.array([0, -1., .12]), scale=np.stack([k, np.maximum(k, .5)], 1), ang=30), 'plate')
    # 膝下两翼：带缺口的尖片
    w = np.array([(14, 899), (17.5, 886), (12.5, 874), (24, 860), (36, 845), (46.5, 848), (52, 861), (45.5, 870), (45, 880), (34, 884), (24, 893)], float); rg = np.array([(14.5, 875), (26, 868.5), (38, 861.5), (49, 859)], float)
    for s in (-1, 1):
        q = w*[s, 1]; q = q if s > 0 else q[::-1]; S = lambda P: q3(np.stack([P[:, 0], P[:, 1], 36-.0118*(np.abs(P[:, 0])-4)**2-(P[:, 1]-870)*.05+3.6*np.clip(1-np.abs(P[:, 1]-np.interp(np.abs(P[:, 0]), rg[:, 0], rg[:, 1]))/15, 0, 1)], 1)); q, F, r = cutmesh(densify(q, 9), lines=[(rg*[s, 1])[1:-1]], step=(11, 12), keep=.5); m = slab(q, F, r, S, 3.4, lambda P: np.tile([0, -1., 0], (len(P), 1)), ang=30); L = spl(np.array([(15.5, 896.5), (24, 891), (34, 882.5), (44.5, 875.5), (51, 862), (46.5, 850)], float), 2)*[s, 1]; k = np.interp(np.arange(len(L)), [0, 2, 8, len(L)-1], [.3, 1, 1, .4]); o['膝翼'+'ab'[s > 0]] = (join(m, sweep(S(L)+np.array([0, -.4, 0]), [(-2., -1.4), (-1., 1.3), (1., 1.3), (2., -1.4)], up=np.array([0, -1., 0]), scale=np.stack([k, k], 1), ang=40)), 'plate'); o['膝翼'+'ab'[s > 0]][0].ang = 30
    # 胫甲
    ys = [866, 884, 906, 945, 1000, 1040, 1060]; w = [35.5, 38.5, 40, 34.5, 24.5, 19, 18.5]; f = [28, 31.5, 34, 31, 24, 18.5, 18]; b = [31, 35, 37, 32, 22, 17, 17]; dy = np.zeros((7, 7)); dy[0] = [27, 23, 12, -2, -4, 2, 4]; dy[1] = [18, 15, 8, 0, -2, 1, 2]; dy[-1] = [-26, -10, 6, 14, 12, 8, 8]
    G = loft(q3(closedring([ring_(*r) for r in zip(ys, w, f, b)], dy)), [2, 2, 2, 3, 2, 2], 2, closed=True, cv=(6,)) if False else None
    H = closedring([ring_(*r) for r in zip(ys, w, f, b)], dy); H = np.concatenate([H, H[:, :1]], 1); G = loft(q3(H), [2, 2, 2, 3, 2, 2], 2, cv=(6,)); G = chamfer(G, cols=[12], w=1.2, k=.25); o['胫甲'] = (panel(G, 3.6, 'tb', 3.6, 1.3, inner=False, ang=38, walls='tb'), 'plate')
    # 小腿后侧一整片包甲：前沿两道斜线，下角尖
    rows = []
    for y0, y1, y2, y3, y4, wd, ff, bb in ((864, 856, 855, 858, 862, 42.5, 32, 36), (884, 884, 884, 884, 884, 44.5, 35, 39.5), (914, 909, 907, 905, 904, 43, 35, 38.5), (950, 935, 926, 920, 917, 38, 32, 34)): H = [(0, y4, -bb*1.02), (.50*wd, y3, -bb*.94), (.88*wd, y2, -bb*.58), (wd, y1, -2), (.93*wd, y1+3, ff*.24), (.72*wd, y0, ff*.60)]; rows.append([(-a, y, b) for a, y, b in H[1:][::-1]]+H)
    G = loft(q3(np.array(rows, float)[:, ::-1]), 2, 2, cv=(5,)); o['小腿包甲'] = (panel(G, 3, 'tblr', 2.8, 1.0, inner=False, ang=38), 'plate')
    # 脚
    B = np.array([4, 14, 26, 40, 60, 84, 106, 124.]); Hh = np.array([122, 108, 89, 70.5, 50, 28, 12, 1.5]); Wd = np.array([20, 22.5, 25, 27.5, 29.5, 26, 15.5, .6]); Z0 = np.array([66, 52, 36, 20, 7, 2, 1, .8]); fz = lambda T, b: np.interp(b, B, T)
    def sec(b, k=0., lean=.0):
        h, w, z = fz(Hh, b)+k, fz(Wd, b)+k*.8, fz(Z0, b); pts = [(w*.98, z), (w, z+(h-z)*.26), (w*.80, z+(h-z)*.56), (w*.42, z+(h-z)*.83), (0, h)]; P = [(-a, GY-v, b-lean*(h-v)) for a, v in pts]+[(a, GY-v, b-lean*(h-v)) for a, v in pts[:-1][::-1]]; return P
    for i, (b0, b1, k0, k1, ln) in enumerate(((3, 28, 1.0, 4.4, .22), (24, 43, 0., 4.0, .16), (38, 64, -.4, 3.4, .08))):
        G = loft(q3([sec(v, k, l) for v, k, l in zip(np.linspace(b0, b1, 3), np.linspace(k0, k1, 3), np.linspace(ln*1.6, ln, 3))]), 2, [1, 2, 2, 2, 2, 2, 2, 1], cv=(4,)); G = chamfer(G, cols=[7], w=1.1, k=.25); o[f'脚背甲{i+1}'] = (panel(G, 3.2, 'b', 3.0, 1.1, inner=False, ang=36), 'plate')
    G = loft(q3([sec(v, k, l) for v, k, l in ((58, -.6, .05), (72, .6, .02), (90, .4, 0), (108, .2, 0), (124, 0, 0))]), [2, 2, 2, 2], [1, 2, 2, 2, 2, 2, 2, 1], cv=(4,)); G = chamfer(G, cols=[7], w=1.1, k=.25); tip = panel(G, 2.5, None, inner=False, ang=36, walls='tlr'); o['鞋头'] = (tip, 'plate')
    # 鞋底和鞋跟
    sole = np.array([(-13, -30), (13, -30), (16, -14), (16, 4), (24, 34), (26, 60), (21.5, 82), (11, 101), (0, 112), (-11, 101), (-21.5, 82), (-26, 60), (-24, 34), (-16, 4), (-16, -14)], float); P = [np.stack([sole[:, 0]*k, np.full(len(sole), GY-z), sole[:, 1]], 1) for z, k in ((9, .93), (3.5, 1.), (.3, .98))]; m = gmesh(q3(P)[:, ::-1], True, 30); c = Mesh(q3(P[-1]), [[0, i+1, i] for i in range(1, len(sole)-1)]); a = c.V[c.F]; nz = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0])[:, 2].mean(); o['鞋底'] = (join(m, c if nz < 0 else c.flip()), 'dark'); o['鞋底'][0].ang = 30
    H = [[(14.5, 1046, 7), (16, 1046, -3), (13, 1045, -13), (6.5, 1043, -18), (0, 1042, -19.5)], [(16, 1070, 9), (17, 1070, -5), (14, 1070, -17), (7, 1069, -23), (0, 1069, -25)], [(18, 1098, 10), (19, 1098, -8), (16, 1098, -22), (8.5, 1098, -30), (0, 1098, -32.5)], [(18.5, 1118, 9), (19.5, 1118, -9), (17, 1118, -24), (9.5, 1118, -33), (0, 1118, -36)], [(18, 1134.6, 6), (19, 1134.6, -10), (16.5, 1134.6, -24), (9, 1134.6, -32), (0, 1134.6, -34.5)]]
    H = np.array(H, float); L = H.copy()[:, ::-1]; R = H.copy()[:, 1:]*[-1, 1, 1] if False else H[:, :-1]*[-1, 1, 1]; C = np.concatenate([H, R[:, ::-1]], 1); G = loft(q3(C), [2, 2, 1, 1], [1, 2, 2, 2, 2, 2, 2, 1], cu=(3,), cv=(4,)); G = chamfer(G, cols=[7], w=1.1, k=.25); o['鞋跟'] = (panel(G, 3, 't', 2.8, 1., inner=False, ang=36, walls='tlr'), 'plate')
    # 脚踝两侧往上翘的刺和刺根的小片
    for s in (-1, 1):
        q = np.array([(17, 1096), (15.5, 1084), (20, 1073), (22.5, 1058), (25.5, 1046), (26.5, 1062), (26, 1077), (30.5, 1080), (27.5, 1087), (29.5, 1096), (25.5, 1103), (22, 1111), (18, 1105)], float)*[s, 1]; q = q if s > 0 else q[::-1]; S = lambda P: q3(np.stack([P[:, 0], P[:, 1], 5-.045*(np.abs(P[:, 0])-14)**2-(P[:, 1]-1080)*.12], 1)); q, F, r = cutmesh(q, step=(6, 9), keep=.4); m = slab(q, F, r, S, 3.2, lambda P: np.tile([0, -1., 0], (len(P), 1)), ang=26); at = lambda x, y, d: q3((s*x, y, d)); sp = [spike(at(21, 1090, 4), at(37, 1083, 1), 3.4, 2.6, n=3), spike(at(20, 1100, 3), at(33, 1108, -2), 3., 2.4, n=3), spike(at(19, 1080, 5), at(28, 1040, 0), 4.2, 3.4, bend=(s*1.2, 0, 0), n=4), spike(at(20, 1086, 2), at(27, 1064, -16), 3.4, 2.6, n=3)]; o['踝刺'+'ab'[s > 0]] = (join(m, *sp), 'plate')
    return o
def densify(P, step):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]); out = []
    for a, b in zip(Q[:-1], Q[1:]): n = max(1, int(np.ceil(np.linalg.norm(b-a)/step))); out.append(a+(b-a)*np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(out)
def yawat(y): return sm(y, 640, 800)      # 大腿根不转，到膝盖才转足
def build():
    B = base(); o = {}
    for s in 'RL':
        for n, (m, mt) in B.items(): r = place(m, s, yawat); r.ang = m.ang; o[f'{n}_{s}'] = (r, mt)
    return o
