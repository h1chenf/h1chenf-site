"""黑衣面具男：头（光头、耳朵、五官）、半张面具、手套、裤子、靴子用隐式体雕；外套、袖子、领子、翻领、长摆直接按面数搭。
数都是在三视图上打格子量的。做他左半边（X 为正），另一边镜像；半张面具只有左边有。"""
import numpy as np
from scipy import ndimage as ndi
from sdfkit import *
from pm import *
from refs import VIEW
K = VIEW['m']; FX, BX, SX, GZ = K['FX'], K['BX'], K['SX'], K['GZ']
fz = lambda y: GZ-np.asarray(y, float)
def mirror(P): P = np.array(P, float); P[..., 0] *= -1; return P
def loft(f, rows, k=0, e=2.0, step=2.2, sm=4.0, s=1, **kw):
    """rows: (行, 中心X, 半宽, 前Y, 后Y)"""
    R = np.array(rows, float); C = curve(np.c_[R[:, 1], (R[:, 3]+R[:, 4])/2, fz(R[:, 0]), R[:, 2], (R[:, 4]-R[:, 3])/2], step=step)
    if sm: C = ndi.gaussian_filter1d(C, sm/step, axis=0, mode='nearest')
    P = C[:, :3].copy(); P[:, 0] *= s; return f.chain(P, C[:, 3], C[:, 4], side=(1, 0, 0), k=k, e=e, vert=True, **kw)
q3 = lambda P: np.array([(x, y, fz(p)) for x, y, p in P], float)
# ---------------------------------------------------------------- 头
SKULL = [(96.5, 31.1, -36.6, 41), (106, 31.2, -37.4, 41), (114, 30.0, -37.6, 39), (122, 28.0, -37.6, 35), (130, 25.2, -37.4, 28), (137, 21.8, -37.0, 17), (143, 18.0, -36.2, 7), (147, 14.9, -35.6, -1), (150, 12, -34.9, -6.5), (152.5, 9.2, -33.7, -11), (154.6, 6.2, -31.9, -15.5), (156.2, 3.2, -29.6, -19.5), (157, .5, -26.5, -23.5)]      # 行, 半宽, 前 Y, 后 Y；这以上是半个椭球
def skull():
    """头壳：一整条竖着的放样，顶上收成椭球，下巴收圆。"""
    from scipy.interpolate import PchipInterpolator
    t = np.radians(np.linspace(88.6, 3, 44)); c = np.cos(t); R = np.array(SKULL); r = np.arange(97, 157.01, .75); B = PchipInterpolator(R[:, 0], R[:, 1:])(r); B[:-8] = ndi.gaussian_filter1d(B, 3, axis=0, mode='nearest')[:-8]
    return np.vstack([np.c_[96.5-30.5*np.sin(t), 31.1*c, 2.2-38.8*c, 2.2+38.8*c], np.c_[r, B]])
NOSE = np.array([(92, 0, 3.4), (99, .5, 3.1), (105, 1.9, 2.9), (111, 4.2, 3.1), (117, 7.0, 3.8), (121.5, 9.2, 4.7), (124.6, 10.4, 5.4), (126.4, 9.7, 5.6), (128, 5.6, 5.5), (129.8, 1.7, 5.2), (132.5, 0, 5.0)])      # 行, 鼻梁高, 鼻子宽
EYE = (16.8, 105.4, -.20)      # 眼睛：X, 行, 外眼角往上挑多少
def eye_uv(X, r): d = np.abs(X)-EYE[0]; v = r-EYE[1]; c = np.cos(EYE[2]); q = np.sin(EYE[2]); return d*c+v*q, v*c-d*q
def face(X, r):
    """脸上的起伏（往前多少）。是面具那种平顺的脸：额头到鼻尖一条直线，眼窝浅，嘴很轻。"""
    from scipy.interpolate import PchipInterpolator as Pc
    g = lambda q, w: np.exp(-(q/w)**2); h = Pc(NOSE[:, 0], NOSE[:, 1], extrapolate=False)(r); w = np.interp(r, NOSE[:, 0], NOSE[:, 2]); o = np.nan_to_num(h)*np.exp(-.5*np.abs(X/w)**1.8); u, v = eye_uv(X, r)
    o += -2.7*np.exp(-((u/9.4)**2+(v/5.0)**2)**1.25)+1.0*g(u, 10)*g(v+7.4, 2.8)+.8*g(np.abs(X)-21, 7)*g(r-117, 6)+1.3*np.exp(-((u/7.6)**2+(v/3.4)**2)**2)-.8*g(v-1.2-.02*u*u, .7)*np.exp(-(u/7)**6)
    return o+1.4*g(X, 6)*g(r-134.4, 1.7)-1.0*g(X, 7)*g(r-136.9, .9)+1.2*g(X, 5)*g(r-139.4, 1.8)+1.0*g(X, 7)*g(r-150, 4)
def head():
    f = Field(); R = skull(); f.chain(np.c_[R[:, 0]*0, (R[:, 2]+R[:, 3])/2, fz(R[:, 0])], R[:, 1], (R[:, 3]-R[:, 2])/2, side=(1, 0, 0), e=2.08, vert=True, tag='skull')
    loft(f, [(122, 0, 20.5, -6, 32), (135, 0, 21.5, -8, 31), (150, 0, 22.5, -11, 31), (170, 0, 25, -13, 36), (196, 0, 27, -14, 40)], k=5, tag='neck')
    for s in (1, -1):
        m = (lambda P: np.array(P, float)) if s > 0 else mirror
        E_ = curve(m(q3([(29.6, 2.6, 122), (30.6, 4.2, 117.5), (31.8, 6.4, 111), (33.2, 8.2, 105), (33.6, 9.0, 101)])), step=.8); u = np.linspace(0, 1, len(E_)); W_ = lerpk(u, [(0, 1.6), (.18, 3.6), (.45, 5.6), (.75, 6.4), (.92, 4.6), (1, 1.6)]); f.chain(E_, W_, lerpk(u, [(0, 1.4), (.5, 1.9), (1, 1.2)]), side=(-.35*s, 1, 0), k=2.2, tag='ear')      # 耳朵：上宽下窄的一片，上头往外张
        L_ = E_+np.stack([np.full(len(E_), 1.5*s), W_*.86, np.zeros(len(E_))], 1); f.chain(L_, 1.15, k=.9, tag='helix'); c = m(q3([(34.6, 5.4, 110)]))[0]; f.ellipsoid(c, (2.0, 3.2, 6.6), axis=(0, .28, 1), side=(1, 0, 0), k=1.3, sub=True, tag='concha')
    return f
def featured(V, Q):
    """脸上的起伏推到网格上，只推朝前的那一片。"""
    N = normals(V, Q); r = GZ-V[:, 2]; w = np.clip((-N[:, 1]-.05)/.45, 0, 1); w = w*w*(3-2*w)*(V[:, 1] < -8); V = V.copy(); V[:, 1] -= face(V[:, 0], r)*w; t = r < 74; V[t, 2] = np.minimum(V[t, 2], fz(96.5)+30.5*np.sqrt(np.clip(1-(V[t, 0]/31.1)**2-((V[t, 1]-2.2)/38.8)**2, 0, 1))); return V
MASK_Y = [(62, -12), (70, -15), (80, -14), (95, -13), (110, -13.4), (125, -14.6), (135, -16), (143, -17.6), (150, -19.5), (156, -22)]      # 面具在侧面收到哪儿 (行, Y)
def mask_cut(V, Q):
    """小于 0 的是面具盖住的那半张脸：左半边，后沿到鬓角，下沿兜住下颌；眼睛那里是个洞。"""
    r = GZ-V[:, 2]; N = normals(smooth(V, Q, 6, .5), Q); u, v = eye_uv(V[:, 0], r); eye = (1-(u/7.4)**2-np.abs(v/np.where(v < 0, 2.7, 3.1))**1.7)*2.6; k = np.maximum(V[:, 1]-np.interp(r, *np.array(MASK_Y).T), np.where(r > 135, (-N[:, 2]-.62)*9, -9)); k = smooth(np.repeat(k[:, None], 3, 1), Q, 14, .5)[:, 0]; return np.maximum(np.maximum(.5-V[:, 0], k), eye)
def sutures(V, Q, Vh, Qh):
    """把半张面具缝在脸上的线脚：沿着面具的边一针一针跨过去。V、Q: 面具那块皮；Vh、Qh: 整个头。返回 点、面。"""
    from scipy.spatial import cKDTree
    tr = cKDTree(Vh); Nh = normals(smooth(Vh, Qh, 4, .5), Qh); T = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); T = T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]; e = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); k = {(int(a), int(b)) for a, b in e}; nx = {a: b for a, b in k if (b, a) not in k}; loops = []
    while nx:
        a = next(iter(nx)); L = [a]
        while L[-1] in nx: b = nx.pop(L[-1]); L.append(b)
        loops.append(np.array(L))
    L = max(loops, key=len); P = V[L]; N = normals(V, Q)[L]; P = np.stack([ndi.gaussian_filter1d(P[:, c], 3, mode='wrap') for c in range(3)], 1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; rg = np.random.default_rng(5); out, q = [], 0.
    while q < s[-1]-2:
        p = np.array([np.interp(q, s, P[:, c]) for c in range(3)]); i = min(int(np.searchsorted(s, q)), len(P)-2); n = unit(N[i]); t = unit(P[min(i+3, len(P)-1)]-P[max(i-3, 0)]); o = np.cross(t, n); inside = V[(np.linalg.norm(V-p, axis=1) < 6)].mean(0)-p; o = -o if o@inside > 0 else o; mid = abs(p[0]) < 3; out.append((p, unit(n), unit(o+t*rg.normal(0, .16)), mid)); q += (3.9 if mid else 4.3)*rg.uniform(.85, 1.15)
    Vs, Qs, m = [], [], 0
    for p, n, o, mid in out:
        a, b = (1.5, 1.7) if mid else (2.6, 4.6); u = np.linspace(-a, b, 5); c = p+u[:, None]*o; h = np.array([.05, .5, .62, .4, .0]); j = tr.query(c)[1]; g = unit(Nh[j]); d = ((c-Vh[j])*g).sum(1); base = np.where(u < .3, 1.9, .35); c = c-g*(d-base-h)[:, None]; r = np.array([.42, .66, .72, .66, .42])*(.9 if mid else 1.12); T_ = tangents(c); B1 = unit(np.cross(T_, g)); B2 = np.cross(B1, T_); th = np.arange(5)*2*np.pi/5
        W = c[:, None]+r[:, None, None]*(np.cos(th)[None, :, None]*B1[:, None]+np.sin(th)[None, :, None]*B2[:, None]); W = W.reshape(-1, 3); q_ = quads(5, 5, True); cc = np.repeat((c[:-1]+c[1:])/2, 5, 0); Vs.append(W); Qs.append(face_out(W, q_, cc)+m); m += len(W)
    return np.vstack(Vs), np.vstack(Qs)
# ---------------------------------------------------------------- 手套
FJ = dict(idx=([(233, 12, 424), (254, -1, 446), (258, -6, 467), (247.5, -8, 482), (234, -9, 492)], [5.4, 5.0, 4.4, 3.9]),
          mid=([(233, 18, 424), (256, 10, 448.5), (259.5, 6.5, 471), (252.5, 3.5, 487.5), (242.5, 1, 499)], [5.4, 5.2, 4.6, 4.0]),
          rng=([(232, 25, 424), (255, 22, 448.5), (258, 19.5, 470), (249.5, 16, 484.5), (237.5, 13, 494)], [5.2, 4.9, 4.4, 3.8]),
          pky=([(231, 31, 424), (251.5, 33, 445), (253.5, 32, 462.5), (245, 30.5, 473.5), (233.5, 29, 480.5)], [4.8, 4.4, 3.8, 3.3]),
          thb=([(225, 4, 420), (221, -8, 434), (220.6, -14, 449.5), (222.4, -18.5, 464.5)], [6.6, 5.6, 4.7]))
def J3(n): return q3(FJ[n][0])
PALM = [(222, 27, 398, 13.5, 11), (227, 26, 410, 13.8, 10.6), (234, 22, 422, 15.5, 9.4), (243, 18.5, 433, 18.4, 8.0), (250.5, 16.5, 442, 20, 7.0), (254, 16, 447.5, 19, 6.0)]      # X, Y, 行, 宽的一半, 厚的一半
def glove():
    f = Field(); a, b = J3('idx')[1], J3('pky')[1]; w = J3('mid'); DN = unit(w[1]-w[0]); AC = unit(a-b); AC = unit(AC-(AC@DN)*DN); C = curve(np.array([(x, y, fz(p), r, t) for x, y, p, r, t in PALM], float), step=1.2); f.chain(C[:, :3], C[:, 3], C[:, 4], side=AC, k=3., e=2.2, tag='palm'); f.ellipsoid(q3([(226, 3, 429)])[0], (7.4, 8.4, 16), axis=unit(np.array([-.25, -.6, -1.])), k=4.5, tag='thenar')
    for n, (_, r) in FJ.items():
        J = J3(n); r = np.array(r); s = arclen(J); C = curve(J, step=.8); d = np.linalg.norm(C[:, None]-J[None], axis=2); i = [int(np.argmin(d[:, j])) for j in range(len(J))]; t = np.interp(np.arange(len(C)), i, s); w_ = np.interp(t, s[:-1], r); k = np.zeros(len(C))
        for j in range(1, len(J)-1): k += np.exp(-((t-s[j])/(r[j]*.9))**2)
        w_ = w_*(.90+.13*np.minimum(k, 1)); q = np.clip((t-s[-2])/(s[-1]-s[-2]), 0, 1); w_ = np.where(t > s[-2], r[-1]*(1-q**3.2)**.6*(1-.12*q)+.5*q, w_); f.chain(C, w_, w_*.94, side=AC, k=2.0 if n != 'thb' else 3.0, tag='finger')
    return f
# ---------------------------------------------------------------- 裤子（连胯）
PELVIS = [(352, 0, 56, -48, 40), (375, 0, 58, -49, 44), (400, 0, 60, -50, 48), (425, 0, 62, -50, 52), (445, 0, 60, -47, 51), (458, 0, 50, -40, 45), (468, 0, 32, -27, 33), (475, 0, 15, -13, 20), (479, 0, 4, -4, 8)]
LEG = [(425, 30, 16, -34, 36), (440, 34, 29, -45, 46), (458, 37, 35, -47.6, 49), (475, 40.4, 36.6, -48, 47), (488, 43.8, 35.4, -48, 45), (502, 48, 33.4, -47.6, 43.2), (525, 53.5, 31.6, -46, 40.5), (550, 59, 30.4, -43.6, 38), (575, 63.5, 29.4, -40.6, 35.4), (600, 66.8, 28.4, -37.6, 33.2), (625, 69.4, 27.8, -34, 31.4), (650, 71.4, 27.4, -30.6, 30), (675, 73.4, 27.2, -26.6, 29.2), (700, 75, 26, -23, 30), (725, 76.4, 24, -19, 33), (750, 77.4, 21.8, -16, 34.6), (775, 78.4, 19, -14, 34.4), (800, 79.0, 17.4, -13, 33.4), (820, 80.2, 17.4, -12, 33.8), (832, 81.0, 18.4, -12.8, 35.4), (841, 81.8, 18.8, -13, 36), (847, 82.2, 16.4, -10, 33.4), (852, 82.4, 11, -4, 27), (858, 82.6, 6, 2, 20)]
def pants():
    f = Field(); loft(f, PELVIS, e=2.2, tag='pelvis')
    for s in (1, -1):
        m = (lambda P: np.array(P, float)) if s > 0 else mirror; loft(f, LEG, k=7, e=2.1, s=s, tag='leg'); f.ellipsoid(m([32, 26, fz(430)]), (32, 30, 36), axis=m([.05, .1, 1]), k=16, tag='glute')
        # 膝盖前后、小腿、靴筒口上堆着的褶
        for r, dy, an, a in ((646, -30, .5, 1.5), (662, -26, -.45, 1.7), (680, -23, .4, 1.4), (786, -13, .3, 1.7), (803, -12.6, -.35, 2.0), (819, -12, .3, 2.1), (834, -12.8, -.2, 1.8)):
            cx = np.interp(r, [w[0] for w in LEG], [w[1] for w in LEG]); hw = np.interp(r, [w[0] for w in LEG], [w[2] for w in LEG]); yb = np.interp(r, [w[0] for w in LEG], [w[4] for w in LEG]); t = np.linspace(-2.2, 2.2, 40); cy = (dy+yb)/2; ry = (yb-dy)/2; P = np.stack([cx+(hw-.8)*np.sin(t), cy-(ry-.8)*np.cos(t), fz(r)+an*14*np.sin(t*.9)], 1); f.chain(m(P), np.interp(np.abs(t), [0, 1.4, 2.2], [a, a*.8, .4]), k=8 if r < 700 else 5, tag='wrinkle')
    return f
# ---------------------------------------------------------------- 靴子
TH = np.radians(22.); HEEL = np.array([78.4, 24.]); DF = np.array([np.sin(TH), -np.cos(TH)]); SD = np.array([np.cos(TH), np.sin(TH), 0.])
def bp(s, r, o=0.): xy = HEEL+DF*s+SD[:2]*o; return np.array([xy[0], xy[1], fz(r)])
def boot():
    f = Field(); R = [(848, 13.0, 16.8, 23.4), (856, 13.0, 17.2, 24.4), (866, 13.2, 17.2, 25.4), (876, 14.4, 17.4, 27.0), (886, 16.6, 17.8, 29.8), (897, 19.4, 18, 32.8), (906, 21.4, 17.6, 34), (913, 22, 16, 33)]      # 靴筒：(行, 中心 s, 半宽, 前后半长)
    C = curve(np.array([(*bp(s, r), w, d) for r, s, w, d in R]), step=1.6); f.chain(C[:, :3], C[:, 3], C[:, 4], side=SD, k=0, e=2.1, vert=False, tag='shaft')
    P = [(18, 902, 18.0, 21), (34, 910, 17.8, 23.4), (50, 919.6, 18.2, 21), (66, 927.6, 18.8, 16.8), (82, 933.4, 17.2, 12.2), (97, 938, 13.4, 8.4), (111, 941.5, 8.2, 5.8), (122, 943.6, 3.4, 3.4)]      # 脚：(s, 行, 半宽, 半高)
    C = curve(np.array([(*bp(s, r), w, h) for s, r, w, h in P]), step=1.6); f.chain(C[:, :3], C[:, 3], C[:, 4], side=SD, k=6, e=2.2, tag='foot')
    C = curve(np.array([(*bp(s, r), w, h) for s, r, w, h in [(56, 944.2, 8, 2.4), (62, 944.4, 16.4, 2.4), (68, 944.4, 19.4, 2.4), (76, 944.4, 19.6, 2.4), (94, 944.4, 15.8, 2.4), (111, 944.4, 9.6, 2.4), (124, 944.4, 3.8, 2.2)]]), step=1.6); f.chain(C[:, :3], C[:, 3], C[:, 4], side=SD, k=1.0, e=3.0, tag='welt')      # 沿条
    C = curve(np.array([(*bp(2.6, 898), 14.8, 15.4), (*bp(2.0, 908), 12.8, 13.4), (*bp(1.2, 920), 10.6, 11.2), (*bp(.8, 934), 9.4, 9.8), (*bp(.8, 950), 9.4, 9.6)]), step=1.6); f.chain(C[:, :3], C[:, 3], C[:, 4], side=SD, k=2.2, e=4.5, tag='heel')
    for r, a in ((856, 1.5), (866, 1.4), (889, 1.3)):
        t = np.linspace(-2.6, 2.6, 44); w = np.interp(r, [x[0] for x in R], [x[2] for x in R]); d = np.interp(r, [x[0] for x in R], [x[3] for x in R]); P = np.stack([bp(13.4+(d-.6)*np.cos(u), r+3.2*np.sin(u*1.3+r), (w-.6)*np.sin(u)) for u in t]); f.chain(P, np.interp(np.abs(t), [0, 1.8, 2.6], [a, a*.8, .4]), k=3.5, tag='wrinkle')
    C, S = strap(); f.chain(C, 3.0, 1.15, side=(0, 0, 1), k=.5, e=3., tag='strap'); f.chain(S, 1.05, k=.3, tag='buckle'); return f
def strap():
    """踝上绕一道窄皮带，后跟偏外侧一只小方扣。返回两条中心线。"""
    t = np.linspace(0, 2*np.pi, 60); C = np.stack([bp(14.4+27.4*np.cos(u), 876+2.2*np.cos(u), 17.8*np.sin(u)) for u in t]); u = np.pi-.42; c = bp(14.4+28.6*np.cos(u), 876+2.2*np.cos(u), 19.0*np.sin(u)); g = unit(np.array([bp(14.4+28.6*np.cos(u+.05), 876, 19.0*np.sin(u+.05))-bp(14.4+28.6*np.cos(u-.05), 876, 19.0*np.sin(u-.05))])[0]); z = np.array([0, 0, 1.]); S = c+np.array([(-3.6, -4.4), (3.6, -4.4), (3.6, 4.4), (-3.6, 4.4), (-3.6, -4.4)])@np.stack([g, z]); return C, np.vstack([S[i]+(S[i+1]-S[i])*k for i in range(4) for k in (0, .25, .5, .75)]+[S[:1]])
def bootflat(V):
    V = np.array(V, float); s = (V[:, :2]-HEEL)@DF; lo = np.where(s < 15, .4, np.where(s > 42, 1.2, -50)); V[:, 2] = np.maximum(V[:, 2], lo); return V
