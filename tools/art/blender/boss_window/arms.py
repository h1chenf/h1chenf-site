"""两条胳膊：黑衬、小臂护圈、肘后的尖翼、大圆护手、四指握拳。照关节位置搭，左右各给一套关节。"""
import numpy as np
from kit import *
UP, FO = 143., 169.
S_R, E_R, G_R = np.array([322., 297, 0]), np.array([288., 426, -52]), np.array([213.5, 500, 80])
def ik(S, G, hint, a=UP, b=FO):
    S, G, hint = (np.asarray(x, float) for x in (S, G, hint)); d = G-S; L = np.linalg.norm(d); u = d/L; x = (a*a-b*b+L*L)/(2*L); h = np.sqrt(max(a*a-x*x, 0)); v = hint-u*(hint@u); return S+u*x+unit(v)*h
S_L, G_L = np.array([488., 297, 0]), np.array([627.5, 500, 80]); E_L = ik(S_L, G_L, [.42, .62, -.75])
def fr(o, z, x):
    """局部坐标架：z 轴沿骨头，x 尽量朝给定方向。返回 原点(模型坐标), 3x3(列为轴)。"""
    z = unit(z); x = unit(x-z*(x@z)); return o, np.stack([x, np.cross(z, x), z], 1)
def to(P, f): o, R = f; return o+np.asarray(P, float)@R.T
def ringpts(r, n, sx=1., sy=1.): a = np.linspace(0, 2*np.pi, n, endpoint=False); return np.stack([np.cos(a)*r*sx, np.sin(a)*r*sy], 1)
def outward(m, c):
    a = m.V[m.F]; n = np.cross(a[:, 1]-a[:, 0], a[:, 2]-a[:, 0]); return m if (n*(a.mean(1)-c)).sum() > 0 else m.flip()
def lame(prof, f, n=28, t=3.2, rim='', w=3., h=1.1, inner=False, arc=None, irr=None, ang=34):
    """绕轴的一圈甲：prof [(半径, 轴向位置)…]。arc=(起,止) 度 → 只绕一段。"""
    prof = np.asarray(prof, float); a = np.linspace(0, 2*np.pi, n, endpoint=False) if arc is None else np.radians(np.linspace(*arc, n)); G = np.stack([np.cos(a)[None]*prof[:, None, 0], np.sin(a)[None]*prof[:, None, 0], np.broadcast_to(prof[:, None, 1], (len(prof), len(a)))], -1)
    if irr is not None: G = irr(G, a)
    G = to(G, f); c = G.reshape(-1, 3).mean(0); N = gridn(G, arc is None)
    if ((G-c)*N).sum() < 0: G = G[:, ::-1]
    return panel(G, t, rim, w, h, inner=inner, closed=arc is None, ang=ang)
def finger(K, ht, th, joints=(1, 2, 3)):
    """一根铁指：K 是中心线 (点)，每节是六棱的一块，关节处压一道箍。返回网格列表。"""
    ms = []
    for i in range(len(K)-1):
        a, b = K[i], K[i+1]; L = np.linalg.norm(b-a); u = (b-a)/L; q = [a+u*L*t for t in (-.10, .06, .5, .94, 1.06)]; s = np.array([.80, 1., 1.03, 1., .78]); ms.append((np.array(q), s))
    return ms
def hand(G, s, bar=8.6):
    """握着一根竖杆的拳头。G 竖杆中心；s=+1 右手（手背朝图左），-1 左手。返回 {名: (网格, 料)}，手指按节分开给绑骨用。"""
    o = {}; q = lambda x, y, d: p3(np.array([G[0]+s*x, G[1]+y, G[2]+d], float)); rows = [(-23.5, 15.4, 1.0), (-7.8, 16., 1.04), (7.9, 15.4, 1.0), (22.6, 13.6, .90)]
    path = np.array([(-25, -24), (-23.5, 4), (-9.5, 19.5), (11.5, 18), (19, 3), (14, -9)], float)
    for k, (y, ht, sc) in enumerate(rows):
        K = [q(x*(.96+.04*sc)-(1.5 if k == 3 else 0), y+(-2.5 if i == 0 else 0), d*sc) for i, (x, d) in enumerate(path)]; K = np.array(K); seg = [(0, 1), (1, 3), (3, 5)]
        for j, (a, b) in enumerate(seg):
            P = K[a:b+1]; P = np.vstack([P[0]+(P[0]-P[1])*.05, P[1:-1], P[-1]+(P[-1]-P[-2])*.05]); P = spl(P, 2, crease=range(1, len(P)-1)) if len(P) > 2 else spl(P, 3); n = len(P); t = np.linspace(0, 1, n); w = 1-.16*np.abs(2*t-1)**6; 
            if j == 2: w = w*np.interp(t, [0, .75, 1], [1, .92, .55])
            c = p3(np.array([G[0], 0, G[2]], float)); up = P-c; up[:, 2] = 0; H = ht*.5; T = 6.3*sc; prof = np.array([(-H*.98, -T*.75), (H*.98, -T*.75), (H*.98, T*.10), (H*.60, T*.80), (0, T*1.02), (-H*.60, T*.80), (-H*.98, T*.10)])
            m = sweep(P, prof, up=unit(up+1e-6), scale=np.stack([w, .9+.1*w], 1), ang=24); o[f'指{k+1}_{j+1}'] = (m, 'plate')
            if j < 2:      # 关节上的箍
                e, d = P[-1], unit(P[-1]-P[-2]); u_ = unit((e-c)*[1, 1, 0]); r = np.array([(H*1.06, T*.0), (H*.66, T*.96), (0, T*1.2), (-H*.66, T*.96), (-H*1.06, 0), (-H*.9, -T*.8), (H*.9, -T*.8)]); o[f'指{k+1}_{j+1}'] = (join(m, sweep(np.array([e-d*1.7, e+d*1.7]), r, up=np.array([u_, u_]), ang=24)), 'plate')
    # 拇指：从掌根绕到另一侧，贴着食指上面
    T_ = [q(*p) for p in ((1, 13, -22), (21, 6, -18), (28.5, -10, -5), (22.5, -25.5, 8))]
    for j in range(3): a, b = T_[j], T_[j+1]; P = np.array([a+(b-a)*t for t in (-.06, .5, 1.06)]); sc = (1.15, 1., .85)[j]; r = np.array([(7.2, -4.5), (7.2, 1.5), (3.6, 6), (-3.6, 6), (-7.2, 1.5), (-7.2, -4.5)])*sc; o[f'拇指_{j+1}'] = (sweep(P, r, up=unit(P-p3(np.array([G[0], G[1], G[2]], float))), scale=[1., 1.06, .74 if j == 2 else .96], ang=24), 'plate')
    # 手背和手掌
    B = np.array([[(-33, y, d) for y, d in ((-25, -52), (-14, -52), (0, -52), (14, -52), (24, -52))], [(-34, y, d) for y, d in ((-31, -38), (-16, -40), (0, -41), (16, -40), (28, -38))], [(-31, y, d) for y, d in ((-31, -25), (-16, -27), (0, -27.5), (16, -27), (29, -25))]], float); C = np.array([[q(*c) for c in r] for r in B]); H = loft(C.swapaxes(0, 1), [2, 2, 2, 2], [2, 2]); N = gridn(H); H = H if N.mean(0).mean(0)@(q(-50, 0, -30)-q(0, 0, -30)) > 0 else H[:, ::-1]; o['手背'] = (panel(H, 4.5, 'tblr', 2.6, .9, inner=False, ang=34), 'plate')
    P = np.array([q(-12, 2, -64), q(-14, 1, -44), q(-14, 0, -24), q(-13, 0, -10.5)]); o['手掌'] = (sweep(P, ring(10, 1.), up=np.array([0, 0, 1.]), scale=np.array([(15, 18), (17, 25), (17, 28), (12, 28)]), ang=50), 'dark'); return o
def arm(S, E, G, s, tag):
    """s=+1 右臂。"""
    o = {}; S3, E3, G3 = p3(S), p3(E), p3(G); u = unit(E3-S3); v = unit(G3-E3); fw = np.array([0, -1., 0])
    # 黑衬：肩头到肘再到护手里
    P = spl(np.array([S3-u*22+np.array([s*10., 0, 6]), S3, S3+u*45, S3+u*100, E3-u*16, E3+(v-u)*9, E3+v*24, E3+v*60, E3+v*96, E3+v*118]), 2); r = np.interp(np.linspace(0, 1, len(P)), [0, .11, .3, .5, .62, .72, .85, 1], [18, 29, 27.5, 24.5, 23.5, 22.5, 20, 17]); o['黑衬_臂'] = (sweep(P, ring(14, 1.), up=None, scale=np.stack([r, r], 1), ang=60), 'dark')
    # 肩头的甲：平时压在褶布底下，布掀起来看得见
    f = fr(S3, u, np.array([-s*1., 0, 0])); o['肩甲'] = (join(lame([(6, -33), (20, -29), (30, -17), (34, -2), (34, 14)], f, 20, 3, 'b', 3, 1.2), lame([(31, 8), (33, 22), (32.5, 36)], f, 20, 3, 'b', 3, 1.2)), 'plate')
    # 小臂护圈
    f = fr(E3, v, unit(u-v*(u@v))); n = 24; bump = lambda G, a: G+np.stack([np.cos(a), np.sin(a), np.zeros_like(a)], -1)[None]*(1.3*np.maximum(0, np.cos(3*a))**8)[None, :, None]
    o['小臂护圈'] = (lame([(26.6, 1), (28.4, 18), (29.4, 38), (30.2, 63)], f, n, 3.5, 'tb', 3.2, 1.4, irr=lambda G, a: bump(G, a)+np.array([0, 0, 1.])*(np.where(G[..., 2:] > 50, -6*np.cos(a-.4)[None, :, None], 0))), 'plate')
    c = p3(np.array([S[0]*0+E[0], E[1], E[2]])); o['小臂护圈2'] = (lame([(29.8, 20), (30.9, 25), (30.2, 30)], f, n, 1.5), 'plate')
    # 肘后尖翼：一片弯下去的刃，带一根往外的尖
    q = lambda x, y, d: p3(np.array([213.5+(x-213.5), y, d], float)); L = np.array([E3+R for R in (np.array([s*0., 0, 0]),)]); fe = fr(E3, unit(np.cross(u, v)), unit(u-v)); el = lambda a, r, z: to((np.cos(np.radians(a))*r, np.sin(np.radians(a))*r, z), fe)      # 肘的转轴做 z
    arc = np.linspace(-62, 62, 9); wd = np.interp(np.abs(arc), [0, 25, 62], [27, 23, 6]); G_ = np.array([[el(a, 31+(3 if k in (1, 2, 3) else 0)+(4.5 if k == 2 else 0), z*w) for k, z in enumerate((-1, -.55, 0, .55, 1))] for a, w in zip(arc, wd)]); N = gridn(G_); G_ = G_ if (N*(G_-E3)).sum() > 0 else G_[:, ::-1]; sp = spike(el(0, 32, 0), el(4, 60, 0), 8.5, 6.5, bend=el(4, 60, 0)*0, up=unit(np.cross(u, v)), n=4, p=1.5); o['肘尖'] = (join(panel(G_, 3.4, 'lr', 3.2, 1.2, inner=False, ang=34, walls='lr'), sp), 'plate')
    # 护圈下沿拖下来的一片刃，带一个朝外的尖
    w = np.array([(300, 434), (304, 441), (294.5, 446.5), (287, 457), (283, 469.5), (290.5, 477.5), (281.5, 488), (276.5, 500), (268, 504), (268, 492), (272, 479), (274, 465), (277.5, 451), (287, 438)], float); d_ = lambda P: -44+(P[:, 1]-436)*.62+.25*(P[:, 0]-285)
    q_, F_, r_ = cutmesh(w, step=(9, 10), keep=.45); m = slab(q_, F_, r_, lambda P: p3(np.stack([P[:, 0], P[:, 1], d_(P)+3.5*np.clip(1-np.abs(P[:, 0]-np.interp(P[:, 1], [436, 470, 500], [294, 278.5, 272]))/8, 0, 1)], 1)), 3., lambda P: np.tile([.25, -.95, 0], (len(P), 1)), ang=26)
    if s < 0:      # 左臂照样长在小臂上：先摆回右臂的小臂坐标，再镜过去
        a_, Ra = fr(p3(E_R), unit(p3(G_R)-p3(E_R)), np.array([0, 0, 1.])); b_, Rb = fr(E3, v, np.array([0, 0, 1.])); m.V = b_+((m.V-a_)@Ra*[1, -1, 1])@Rb.T; m = m.flip()
    o['小臂刃'] = (m, 'plate')
    # 圆护手：三层壳，口朝前
    C0 = p3(np.array([G[0]+s*5., G[1]-11, G[2]-68.])); ax = unit(p3(np.array([-s*.24, .22, .94]))-p3(np.zeros(3))); f = fr(C0, ax, np.array([0, 0, 1.])); egg = lambda G, a: G*np.array([1, 1, 1.])
    A = lame([(43, -34), (50.5, -20), (54, -4), (54.2, 8)], f, 32, 3.2, 'tb', 4.2, 1.3, inner=False); B = lame([(50.6, 2), (51, 16), (47.6, 29)], f, 32, 3., 'b', 2.8, 1.); K = lame([(46.6, 22), (43.6, 34), (39.2, 46), (38.2, 51)], f, 32, 3.4, 'b', 3.4, 1.5, inner=False); o['护手'] = (join(A, B, K), 'plate'); I = lame([(47, -33), (49.5, -10), (49, 6), (44.5, 24), (37, 44), (35.4, 50.4)], f, 24, 0, ang=60).flip(); o['黑衬_护手里'] = (I, 'dark')
    # 护手外侧的一片带刺的叶子
    side = np.array([-s, 0, 0.]); a0 = np.degrees(np.arctan2(side@f[1][:, 1], side@f[1][:, 0])); up_ = np.sign(np.array([0, 0, 1.])@(f[1]@np.array([np.cos(np.radians(a0+90)), np.sin(np.radians(a0+90)), 0]))); T = []; e = lambda da, r, z: to((np.cos(np.radians(a0+up_*da))*r, np.sin(np.radians(a0+up_*da))*r, z), f)      # da>0 往上
    for da, ln, z0, z1, w_ in ((40, 9, 2, 10, 5), (19, 12, 8, 2, 6), (-4, 15, 4, 12, 7), (-24, 11, 10, 2, 6), (-42, 14, 4, 10, 7), (-60, 9, 12, 20, 5)): T.append(spike(e(da, 50.5, z0), e(da-4, 55.5+ln, z1), w_, 4.4, bend=(e(da+9, 56, z0)-e(da, 56, z0))*.5, up=ax, n=3, p=1.2))
    leaf = [[e(da, r_*k, z+dz) for da, k, dz in ((62, .985, 12), (42, 1.015, 5), (20, 1.035, 1), (-4, 1.045, 0), (-28, 1.035, -1), (-50, 1.015, 2), (-70, .985, 10))] for z, r_ in ((-14, 53.8), (0, 56.2), (14, 55.), (29, 50.6), (44, 42.6))]
    G_ = loft(np.array(leaf), 1, 2); N = gridn(G_); G_ = G_ if (N*(G_-C0)).sum() > 0 else G_[:, ::-1]; o['护手刺叶'] = (join(panel(G_, 2.4, 'tblr', 2.6, 1., inner=False, ang=32), *T), 'plate')
    for n, v_ in hand(G, s).items(): o[n] = v_
    return {f'{n}_{tag}': v_ for n, v_ in o.items()}
def build(): return {**arm(S_R, E_R, G_R, 1, 'R'), **arm(S_L, E_L, G_L, -1, 'L')}
