"""布：头盔后面垂的头巾、两肩收进胸花的褶子布、披风、前襟、胯甲底下的长布片；还有两朵胸花。
布是一张弯面（几条控制线放样）+ 褶子（沿法线推出去）+ 照图描的破边切出来。两面各一层，中间差一点厚度。"""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from kit import *
from torso import uvat, sym
M0 = 407.
def fold(x, sharp=1.6): f = np.abs((x % 1)*2-1); return 1-2*f**(1/sharp)      # -1 沟 … 1 棱，棱尖沟宽
def rag(P, amp=3., step=9., seed=0, close=False):
    """边上撕出来的毛口：小碎尖，尖往外。"""
    r = rng(seed); P = np.asarray(P, float); out = []
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b-a); n = max(1, int(L/step)); t = np.sort(np.r_[0, (np.arange(1, n)+r.uniform(-.3, .3, max(n-1, 0)))/n]); nm = np.array([-(b-a)[1], (b-a)[0]])/max(L, 1e-9); o = np.where(np.arange(n) % 2 == 1, 1., -.35)*r.uniform(.3, 1, n)*amp; o[0] = 0; out.append(a+(b-a)*t[:, None]+nm*o[:, None])
    return np.vstack(out+[P[-1:]])
def sheet(G, O, dim, step, scale, t=1.5, lines=(), ang=60., keep=.5, holes=()):
    """G 已经压好褶子的密网格，O 轮廓 (u,v)，dim (宽,高) 大约多少像素。"""
    dim = np.asarray(dim, float); S = surf(G); N = gridn(G); Sn = surf(N); q, F, r = cutmesh(np.asarray(O)*dim, holes=[np.asarray(h)*dim for h in holes], lines=[np.asarray(l)*dim for l in lines], step=step, scale=scale, keep=keep); q = q/dim; m = slab(q, F, r, S, t, lambda q: unit(Sn(q)), ang=ang, uv=q*dim, taper=4.); return m
def dense(C, nu, nv, k=.75, cu=(), cv=()): return loft(p3(np.asarray(C, float)), nu, nv, cu, cv, k=k)
def disp(G, h): return G+gridn(G)*h[..., None]
def uvgrid(G): return np.meshgrid(np.linspace(0, 1, G.shape[1]), np.linspace(0, 1, G.shape[0]))
# ---------------------------------------------------------------- 头巾
def cowl():
    H = [[(407, 196, -45), (386, 197, -42), (369, 200, -27), (365, 203, -10), (370, 206, 1)], [(407, 226, -60), (380, 227, -55), (357, 229, -34), (350.5, 231, -10), (369, 235, 8)], [(407, 260, -76), (373, 261, -70), (343, 262, -44), (333, 263, -8), (364, 265, 17)], [(407, 296, -92), (366, 296, -84), (329, 292, -54), (317, 288, -6), (351, 292, 27)]]
    C = np.asarray(H, float); R = C[:, :-1].copy(); R[..., 0] = 2*M0-R[..., 0]; C = np.concatenate([C[:, ::-1], R[:, ::-1][:, 1:] if False else np.stack([np.array([2*M0-c[0], c[1], c[2]]) for c in C[:, 1:].reshape(-1, 3)]).reshape(4, 4, 3)], 1)
    G = dense(C[:, ::-1], 10, 16); u, v = uvgrid(G); w = u+.012*np.sin(9*v+3); h = (2.2+4.2*v)*fold(w*11+.35*np.sin(u*17), 1.5)+1.2*v*np.sin(u*61+v*5); edge = sm(np.minimum(u, 1-u), 0, .03); G = disp(G, h*(.35+.65*edge)); O = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float); O = densify(O, .03)
    return {'头巾': (sheet(G, O, (330, 105), (5.2, 17), (1, .3), 1.6), 'cloth')}
def densify(P, step):
    P = np.asarray(P, float); Q = np.vstack([P, P[:1]]); out = []
    for a, b in zip(Q[:-1], Q[1:]): n = max(1, int(np.ceil(np.linalg.norm(b-a)/step))); out.append(a+(b-a)*np.linspace(0, 1, n, endpoint=False)[:, None])
    return np.vstack(out)
# ---------------------------------------------------------------- 肩上的褶子布
def mantle():
    """一条条褶子都从胸花放射出去，翻过肩头，到背后收在一起。行：贴脖子那条 → 下摆；列：胸花 → 肩外侧 → 背后。"""
    T = [[(350, 294, 45), (350, 277, 35), (347, 261, 10), (352, 265, -44), (372, 278, -80)],
         [(347, 296, 48), (333, 272, 36), (318, 252, 4), (326, 263, -50), (356, 290, -92)],
         [(344, 299, 50), (319, 276, 42), (299, 256, 4), (302, 272, -56), (344, 304, -98)],
         [(342, 303, 51.5), (306, 282, 46), (267, 268, 4), (278, 292, -62), (336, 320, -102)],
         [(341, 308, 52.5), (300, 300, 52), (247, 298, 4), (262, 320, -66), (330, 338, -106)],
         [(343, 314, 53), (312, 322, 57), (231, 338, 6), (249, 352, -70), (326, 358, -109)],
         [(352, 319, 52.5), (346.5, 350, 58), (227, 377, 8), (243, 387, -72), (324, 384, -112)]]
    C = np.array(T, float); extra = np.array([(345, 279, 36)]*0); G = dense(C[:, ::1], [7, 7, 7, 8, 8, 9], [14, 20, 18, 14], k=.6, cv=(1,))      # 从外面看：列往右应当是…下面统一翻
    # 下摆前半段是直的一道边，不让样条鼓出去
    v, t = np.meshgrid(np.linspace(0, 1, G.shape[0]), np.linspace(0, 1, G.shape[1]), indexing='ij'); A = np.sin(np.pi*np.clip(t*1.02, 0, 1))**.55; w = v*7.2+.22*np.sin(v*11+t*2)+.06*np.sin(t*9); h = A*(3.0+5.2*sm(1-v, .15, .8))*fold(w, 1.45)*sm(v, 0, .05)*(1-.72*sm(v, .80, .97))+A*1.0*np.sin(v*43+t*7)*(1-sm(v, .7, .9))
    N = gridn(G); out = G-np.array([322-CX, 0, GY-320.]); sg = np.sign((N*out).sum(-1).mean()); G = G+sg*N*h[..., None]; G = G if sg < 0 else G; G = G[:, ::-1] if sg < 0 else G
    dim = np.array([310., 175.]); O = densify([(0, 0), (1, 0), (1, 1), (0, 1)], .035); vv = np.concatenate([np.linspace(.03, .97, 30)]); tt = np.linspace(.04, .96, 17); X, Y = np.meshgrid(tt, vv); 
    m = sheet2(G, 34, 20, 1.7)
    # 下摆压边：细细一道，带里侧一道线
    hem = G[-1]; P = resample(hem, 26); up = unit(P-np.array([322-CX, 0, GY-330.])); up[:, 2] *= .3; e = sweep(P, [(-2.1, -1.6), (-1.5, 1.2), (1.5, 1.2), (2.1, -1.6)], up=unit(up), ang=50); hem2 = G[int(len(G)*.885)]; P = resample(hem2, 24, np.linspace(.0, 1., 24)); up = unit(P-np.array([322-CX, 0, GY-330.])); e2 = sweep(P, [(-1.1, -.8), (0, 1.1), (1.1, -.8)], up=unit(up), ang=60)
    R = {'褶布_R': (join(m, e, e2), 'cloth')}; R['褶布_R'][0].ang = 55; L = R['褶布_R'][0].mirror(M0-CX); q = px(L.V); L.V[:, 0] -= 5.5*np.exp(-((q[:, 0]-459)/16)**2-((q[:, 1]-278)/16)**2-((q[:, 2]-38)/22)**2); R['褶布_L'] = (L, 'cloth'); return R      # 图上他左边那片贴着护颈，往里靠一点
def sheet2(G, ni, nj, t):
    """整片不破的布：按弧长均匀取 ni×nj，直接出两面。"""
    I = np.linspace(0, G.shape[0]-1, ni).round().astype(int); J = np.linspace(0, G.shape[1]-1, nj).round().astype(int); return panel(G[np.ix_(I, J)], t, None, inner=True, ang=55)
def rose(c, n, r=15., flip=1):
    """胸花：底下一块带尖角的托片，上面三层带刺的花瓣。c 中心（图坐标），n 朝向。"""
    f = unit(np.asarray(n, float)); x = unit(np.cross([0, 0, 1.], f)); x = x if x[0] > 0 else -x; y = np.cross(f, x); y = y if y[2] > 0 else -y; o = p3(np.asarray(c, float)); L = lambda a, b, h: o+x*a*flip+y*b+f*h; ms = []
    P = np.array([(-17, 1), (-9, 10), (4, 16), (18, 2), (17, -9), (7, -15.5), (-9, -12.5)], float)*r/16.; q, F, ri = cutmesh(P if flip > 0 else P[::-1]*[1, 1], step=(9, 9), keep=.5); S = lambda q: np.array([L(a, b, 3.2-.012*(a*a+b*b)) for a, b in q]); m = slab(q, F, ri, S, 5., lambda q: np.tile(f, (len(q), 1)), ang=30, inner=False); a = m.V[m.F[m.side == 0]]; nn = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); m = m if (nn@f).sum() > 0 else m.flip(); ms.append(m); E_ = np.array([L(a, b, 3.4-.012*(a*a+b*b)) for a, b in P]); ms.append(sweep(E_, [(-1.3, -.8), (-.6, 1.3), (.6, 1.3), (1.3, -.8)], up=f, closed=True, ang=40))
    for k, (R, w, h, tilt, n_) in enumerate(((12.6, 8.2, 3.6, .42, 5), (9.0, 6.4, 6.4, .8, 5), (5.4, 4.4, 9.4, 1.3, 4))):
        R, w, h = R*r/16, w*r/16, h*r/16
        for i in range(n_):
            a = 2*np.pi*(i+.5*k+.13*k)/n_+.3; ca, sa = np.cos(a), np.sin(a); pt = lambda u, v, z: L(ca*u-sa*v, sa*u+ca*v, z); lo = h-2.6; B = [pt(R*.30, -w*.55, lo), pt(R*.30, w*.55, lo), pt(R*.78, w*.98, h-.4+tilt), pt(R*1.12, 0, h+1.7*tilt+.5), pt(R*.78, -w*.98, h-.4+tilt), pt(R*.62, 0, h-1.4)]; V = np.array(B+[b-f*2.4 for b in B[2:5]]); F = [[0, 5, 1], [1, 5, 2], [2, 5, 3], [3, 5, 4], [4, 5, 0], [2, 3, 7], [2, 7, 6], [3, 4, 8], [3, 8, 7]]; m = Mesh(V, F, ang=20); a_ = m.V[m.F[:5]]; nn = np.cross(a_[:, 1]-a_[:, 0], a_[:, 2]-a_[:, 0])@f; ms.append(m if nn.sum() > 0 else m.flip())
    ms.append(spike(L(0, 0, 7.5*r/16), L(0, 0, 13.*r/16), 3.4*r/16, 3.4*r/16, n=2, up=x)); m = join(ms); m.ang = 24; return m
def brooches(): m = rose((353, 305, 54), (-.10, -1, .12), 15.5, 1); return {'胸花_R': (m, 'silver'), '胸花_L': (rose((2*M0-353, 305, 54), (.10, -1, .12), 15.5, -1), 'silver')}
# ---------------------------------------------------------------- 前襟
def tabard():
    ys = [520, 575, 640, 720, 800, 880, 965]; C = []      # 头一行塞在腰牌后面
    for y, xl, xr, dc, de in zip(ys, (360.5, 361.5, 361, 359, 358, 357.5, 358), (450, 448, 447.5, 448.5, 450, 450.5, 450), (49, 63, 66, 68, 69, 69, 68), (39, 51, 56, 59, 60, 60, 60)): c = np.interp(y, [520, 965], [406, 405]); C.append([(xl, y, de), (lerp(xl, c, .33), y, lerp(de, dc, .30)+1), (lerp(xl, c, .68), y, lerp(de, dc, .55)), (c, y, dc+3.5), (lerp(xr, c, .68), y, lerp(de, dc, .55)), (lerp(xr, c, .33), y, lerp(de, dc, .30)+1), (xr, y, de)])
    G = dense(C, 14, 12, cv=(3,)); u, v = uvgrid(G); s = np.abs(u-.5)*2; w = s**1.1*(2.5-.5*v)-.16*v+.10*np.sin(v*5+u*3); h = (.35+3.9*sm(v, .10, .95))*fold(w+.22, 1.45)*sm(s, .08, .30)*(1-.45*sm(s, .9, 1))+.9*sm(v, .25, .8)*np.sin(u*43+v*4)*sm(s, .05, .2); G = disp(G, h)
    hem = [(449.6, 836), (447, 853), (441, 839), (437, 861), (434.5, 876), (431, 893), (427.5, 884), (423, 900), (420, 914.5), (416.5, 904), (411, 930), (405, 949), (398, 925), (392, 907), (386, 916.5), (383, 899), (376, 879), (371, 886), (367.5, 861), (362, 847), (357, 862.5), (357.8, 842)]; H = uvat(G, hem); H[0, 0], H[-1, 0] = 1, 0; dim = np.array([92., 435.]); H = rag(H*dim, 1.7, 7., 3)/dim; tp = np.array([(0, .042), (.05, .024), (.11, .009), (.17, 0)]); O = np.vstack([tp, np.stack([np.linspace(.24, .76, 9), np.zeros(9)], 1), (tp*[-1, 1]+[1, 0])[::-1], np.stack([np.ones(9), np.linspace(.08, H[0, 1]-.03, 9)], 1), H, np.stack([np.zeros(9), np.linspace(H[-1, 1]-.03, .08, 9)], 1)]); O = O[np.r_[True, np.linalg.norm(np.diff(O, axis=0), axis=1) > 1e-4]]; rg = np.stack([np.full(16, .5), np.linspace(.012, .955, 16)], 1)
    return {'前襟': (sheet(G, O, dim, (5.4, 24), (1, .24), 1.6, lines=[rg]), 'cloth')}
# ---------------------------------------------------------------- 胯甲底下的长布
def skirt():
    R = [(528, (344, 33), (327, 35), (310, 34), (300, 11), (304, -18), (322, -40)), (566, (349, 38), (328, 42), (307, 41), (291.5, 14), (296, -24), (318, -50)), (640, (345, 40), (320, 50), (294, 49), (273, 16), (277, -28), (302, -56)), (720, (340, 38), (312, 53), (281, 51), (258, 15), (263, -34), (290, -64)), (800, (337, 35), (304, 52), (268, 50), (245, 12), (250, -40), (280, -72)), (900, (333, 30), (296, 49), (256, 47), (231, 8), (238, -46), (272, -80))]
    C = np.array([[(x, y, d) for x, d in r] for y, *r in R], float); G = dense(C[:, ::-1], [6, 14, 16, 16, 16], 16); u, v = uvgrid(G); h = (.2+7.6*sm(v, .10, .75))*fold(u*6.3+.25*np.sin(v*4+u*6), 1.5)*sm(np.minimum(u, 1-u), 0, .05)+1.2*np.sin(u*53+v*6)*sm(v, .12, .4); G = disp(G, h)
    hem = [(340, 700), (333.5, 726), (328.5, 707), (322, 690), (315, 708), (309, 731), (302, 745), (299, 772), (292, 756), (288, 782), (281, 800), (275, 792), (268, 836), (262, 816), (254, 850), (246, 862), (243, 889)]; H = uvat(G, hem); dim = np.array([215., 372.]); back = np.array([(.50, .93), (.46, .80), (.41, .97), (.36, .84), (.30, .90), (.26, .74), (.20, .95), (.15, .80), (.10, .86), (.05, .70), (0, .78)]); H = np.vstack([H, back[back[:, 0] < H[-1, 0]-.02]]); H[0, 0] = 1; H = rag(H*dim, 2.4, 10, 5)/dim; H[:, 0] = np.clip(H[:, 0], 0, 1); O = np.vstack([np.stack([np.linspace(0, 1, 18), np.zeros(18)], 1), np.stack([np.ones(5), np.linspace(.08, H[0, 1]-.05, 5)], 1), H, np.stack([np.zeros(7), np.linspace(H[-1, 1]-.07, .1, 7)], 1)])
    m = sheet(G, O, dim, (6.4, 26), (1, .25), 1.6); return {'胯布_R': (m, 'cloth'), '胯布_L': (m.mirror(404.5-CX), 'cloth')}
# ---------------------------------------------------------------- 披风
CAPE_U = [0, .055, .11, .17, .25, .33, .415, .5]
CAPE = [[(316, 345, 10), (262, 408, -26), (165, 452, -44), (146, 560, -52), (112, 680, -58), (40, 812, -64), (-30, 880, -66), (-90, 930, -66)],
        [(304, 334, -8), (252, 400, -44), (180, 470, -62), (158, 580, -70), (128, 700, -76), (70, 832, -82), (4, 920, -84), (-50, 985, -84)],
        [(296, 324, -30), (250, 396, -60), (196, 490, -78), (175, 610, -88), (148, 740, -94), (96, 872, -98), (32, 962, -98), (-22, 1032, -96)],
        [(300, 317, -52), (258, 396, -72), (214, 505, -90), (193, 640, -100), (166, 790, -108), (122, 935, -112), (64, 1052, -108), (-12, 1129, -92)],
        [(322, 312, -66), (288, 400, -84), (252, 520, -100), (229, 665, -112), (203, 825, -122), (170, 975, -130), (128, 1084, -132), (78, 1131, -114)],
        [(350, 299, -71), (327, 405, -91), (302, 535, -108), (283, 690, -120), (263, 855, -134), (238, 1000, -147), (210, 1094, -154), (176, 1131, -150)],
        [(380, 285, -73), (368, 410, -95), (357, 545, -113), (347, 705, -127), (335, 870, -142), (320, 1010, -157), (305, 1098, -170), (290, 1131, -176)],
        [(407, 281, -73), (407, 412, -96), (407, 550, -115), (407, 712, -130), (407, 875, -146), (407, 1012, -162), (407, 1098, -177), (407, 1131, -186)]]
def cape_grid():
    L = np.array(CAPE, float); R = L[:-1][::-1].copy(); v = np.linspace(0, 1, 8); R[..., 0] = 2*M0-R[..., 0]+50*sm(v, .1, .45)[None]; U = np.r_[CAPE_U, 1-np.array(CAPE_U[:-1])[::-1]]; C = np.concatenate([L, R], 0); G = p3(C)
    A = CubicSpline(np.linspace(0, 1, 8), G, axis=1, bc_type='natural')(np.linspace(0, 1, 150)); return CubicSpline(U, A, axis=0, bc_type='natural')(np.linspace(0, 1, 420)).swapaxes(0, 1)
def cape(raw=False):
    G0 = cape_grid(); u, v = uvgrid(G0); c = np.abs(u-.5)*2; w = u*19+.55*np.sin(u*23+1)+.10*np.sin(v*7+u*31)*v; amp = (1.6+15*sm(v, .02, .95))*(.62+.38*np.sin(u*37+.6)**2); h = amp*fold(w, 1.55)+(.6+3.6*v)*fold(w*2.7+.3*np.sin(u*50), 1.3)*.8; edge = sm(np.minimum(u, 1-u), 0, .012); G = disp(G0, h*(.25+.75*edge)*(1-.55*sm(v, .93, 1.))); z = G[..., 2]; G[..., 2] = np.where(z < 14, 14*np.exp((np.minimum(z, 14)-14)/14.), z);      # 拖到地上的那截压扁贴地，不能硬截断，截断会翻面
    dim = np.array([900., 900.])
    if raw: return G0, G
    q = lambda P: uvat(G0, P); F_ = [(-8, 866), (18, 846), (42, 832), (66, 806), (61, 838), (52, 868), (22, 902), (-6, 926), (30, 905), (57, 872), (74, 848), (62, 882), (46, 915), (25, 966), (46, 946), (62, 930), (69, 946), (78, 916), (92, 884), (106, 852), (102, 892), (94, 940), (79, 1003), (61, 1060), (86, 1034), (103, 1012), (117, 984), (110, 1024), (84, 1056), (40, 1077), (-2, 1098)]
    L = q(F_); L[0, 0] = 0; fl = np.array([(.176, 1.), (.215, .985), (.25, 1), (.285, .972), (.31, 1), (.335, .955)]); mid = q([(300, 1106), (318, 1062), (330, 1088), (347, 1086), (356, 1040), (368, 1012), (379, 1010), (386, 1041), (397, 1083), (404, 1046), (414, 1056), (418, 988), (427, 963), (433, 988), (437, 1012), (441, 1036), (449, 1020), (461, 1076), (470, 1052), (486, 1100), (500, 1078)]); fr_ = np.stack([1-fl[:, 0], fl[:, 1]], 1)
    Rr = q([(840, 1100), (788, 1078), (752, 1050), (735, 1012), (752, 1030), (790, 1050), (826, 1003), (790, 1000), (768, 962), (752, 915), (778, 940), (817, 978), (806, 934), (782, 905), (766, 868), (752, 838), (782, 868), (818, 932), (850, 886), (812, 846), (786, 812), (768, 778), (756, 742), (774, 748), (797, 754)]); 
    top = np.stack([np.linspace(0, 1, 60), np.zeros(60)], 1); right = np.stack([np.ones(12), np.linspace(.05, .50, 12)], 1); left = np.stack([np.zeros(14), np.linspace(L[0, 1]-.04, .05, 14)], 1); H = np.vstack([Rr[::-1], fr_, mid[::-1], fl[::-1], L[::-1]]); H = rag(H*dim, 2.6, 13, 11)/dim; H[:, 0] = np.clip(H[:, 0], 0, 1); H[:, 1] = np.clip(H[:, 1], 0, 1); uu = np.linspace(0, 1, G0.shape[1]); vv = np.linspace(0, 1, G0.shape[0]); zz = gaussian_filter1d(disp(G0, h*(.25+.75*edge)*(1-.55*sm(v, .93, 1.)))[..., 2], 3, axis=1); lim = np.array([np.interp(-3., -zz[60:, j], vv[60:]) if zz[-1, j] < 3 else 1. for j in range(len(uu))]); H[:, 1] = np.minimum(H[:, 1], np.interp(H[:, 0], uu, gaussian_filter1d(lim, 2.)));      # 拖到地上的剪齐，只让边碰着地
    O = np.vstack([top, right, H, left]); O = O[np.r_[True, np.linalg.norm(np.diff(O, axis=0), axis=1) > 2e-4]]
    return {'披风': (sheet(G, O, dim, (7.6, 34), (1, .22), 1.8), 'cloth')}
