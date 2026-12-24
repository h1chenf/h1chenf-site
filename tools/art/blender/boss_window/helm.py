"""头盔（尖顶、九道竖缝、两侧大刺）、里面的黑头、护颈圈。"""
import numpy as np
from kit import *
X0 = 407.
Y_ = [8, 22, 40, 60, 80, 100, 120, 140, 160, 181, 205, 230, 252]
HW = [0, 2.3, 5.6, 9.8, 14.4, 19.2, 25., 30.4, 33.6, 35.4, 35.2, 34., 33.]
DR = [-7, -2.5, 3, 9, 15, 21, 27, 32.5, 37, 40, 41.5, 41, 39]         # 正面中棱往前凸多少
DS = [-7, -6, -5, -3.6, -2.4, -1.2, 0, 1.4, 2.8, 4, 5, 5.8, 6]        # 两侧棱
DB = [-7, -10, -14, -19, -24, -28.5, -32.5, -36, -38.5, -40, -40, -38, -36]
f_ = lambda T: (lambda y: np.interp(y, Y_, T)); hw, dr, ds, db = f_(HW), f_(DR), f_(DS), f_(DB)
SLIT = [(384., 163, 224, 3.2), (388.6, 142, 243, 3.7), (394.2, 127, 251, 4.2), (400., 114, 259, 3.6), (X0, 79, 275, 5.6), (415.8, 115, 261, 4.8), (422.2, 131, 251, 4.3), (428.6, 156, 239, 3.8)]
def face(q):
    x, y = q[:, 0], q[:, 1]; w = np.maximum(hw(y), .4); t = np.clip(np.abs(x-X0)/w, 0, 1.02); ridge = np.where(y > 281-1e-6, 0, 0); c = dr(y)-np.clip(y-252, 0, 40)*.10; return p3(np.stack([x, y, ds(y)+(c-ds(y))*(1-t**1.22)+ridge], 1))
def slit(x, a, b, w):
    n = 7 if b-a > 90 else 6; t = np.linspace(0, 1, n); y = a+(b-a)*np.r_[0, .055, .16, *np.linspace(.33, .84, n-5), .945, 1.] if n > 5 else a+(b-a)*t; h = w/2*np.r_[0, .62, .95, *[1.]*(n-5), .72, 0]; return np.vstack([np.stack([x-h, y], 1), np.stack([x+h, y], 1)[1:-1][::-1]])
def outline():
    y = np.array([22, 40, 60, 80, 100, 120, 140, 160, 181, 205, 230, 249.]); L = np.stack([X0-hw(y), y], 1); jaw = np.array([(377.5, 251.5), (386, 257), (394, 264.5), (401.5, 273.5)]); L = np.vstack([L, jaw]); R = L.copy(); R[:, 0] = 2*X0-R[:, 0]; return np.vstack([[(X0-.3, 7.6)], L, [(X0+.2, 281.5)], R[::-1]])
def build():
    out = {}; H = [slit(*s) for s in SLIT]; O = outline(); y = np.array([90, 128, 146, 166, 186, 206, 226, 243]); ex = np.array([(X0+s*hw(v)*k, v) for v in (100, 120) for s in (-1, 1) for k in (.45, .75)]+[(X0+s*hw(v)*.86, v) for v in (140, 160, 181, 205, 230) for s in (-1, 1)]+[(X0+s*v[0], v[1]) for v in ((26, 251), (17, 259), (30, 240), (9, 268)) for s in (-1, 1)]+[(X0+s*hw(v)*.5, v) for v in (40, 60, 80) for s in (-1, 1)])
    ln = [np.array([(X0, 9.5), (X0, 22), (X0, 40), (X0, 60), (X0, 78.4)])]; q, F, r = cutmesh(O, H, ln, pts=ex, keep=0); m = slab(q, F, r, face, 5.5, lambda q: np.tile([0, -1., 0], (len(q), 1)), inner=False, ang=24); out['头盔_面甲'] = (m, 'plate')
    # 后半个壳：从侧棱绕到后脊
    ys = np.array([7.8, 40, 80, 120, 160, 200, 246.]); C = []
    for v in ys:
        w, a, b = max(hw(v), .02), ds(v)-(1.5 if v > 8 else 0), db(v)-(.02 if v < 8 else 0); C.append([(X0+w, v, a), (X0+w*1.03, v, a-(a-b)*.32), (X0+w*.74, v, a-(a-b)*.80), (X0, v, b), (X0-w*.74, v, a-(a-b)*.80), (X0-w*1.03, v, a-(a-b)*.32), (X0-w, v, a)])
    G = loft(p3(C), 1, [3, 3, 3, 3, 3, 3], cu=(), cv=(3,)); G = chamfer(G, cols=[9], w=1.2); out['头盔_后壳'] = (panel(G, 3.5, 'b', 4, 1.4, inner=False, ang=34, walls='b'), 'plate')
    # 两侧的大刺：横着一道棱，上下往里凹
    for s in (-1, 1):
        t = np.linspace(0, 1, 9); base = 31.; tip = 67.8; x = base+(tip-base)*t; up = 28*(1-t)**2.05+.0; dn = 33*(1-t)**1.95; fr = 15*(1-t)**1.25; bk = 17*(1-t)**1.3; d0 = 3.-3*t; y0 = 181.; G = np.stack([np.stack([X0+s*x, y0-up, d0-1], 1), np.stack([X0+s*(x-.4), y0-up*.42, d0+fr*.52], 1), np.stack([X0+s*x, np.full(9, y0), d0+fr], 1), np.stack([X0+s*(x-.4), y0+dn*.42, d0+fr*.52], 1), np.stack([X0+s*x, y0+dn, d0-1], 1), np.stack([X0+s*x, y0+dn*.4, d0-bk*.7], 1), np.stack([X0+s*x, np.full(9, y0), d0-bk], 1), np.stack([X0+s*x, y0-up*.4, d0-bk*.7], 1)], 1); m = gmesh(p3(G) if s > 0 else p3(G)[:, ::-1], True, 30); a = m.V[m.F]; vol = np.einsum('ij,ij->i', a[:, 0]-m.V.mean(0), np.cross(a[:, 1]-m.V.mean(0), a[:, 2]-m.V.mean(0))).sum(); out['头盔_侧刺'+'LR'[s < 0]] = ((m if vol > 0 else m.flip()).clean(), 'plate')
        # 刺根往脸上走的几道筋和往上翘的小刺
        q = lambda x, y, d: p3((X0+s*x, y, d)); sm_ = [spike(q(30.5, 170, 9), q(33.6, 137.5, 4), 3.6, 3., bend=p3((X0+s*2., 0, 1.))-p3((X0, 0, 0)), n=4), spike(q(36, 166, 6), q(39.4, 152.5, 3), 3.4, 2.6, n=3), spike(q(15.2, 108, 7), q(18.6, 93, 5), 2.2, 2.2, n=2), spike(q(31.6, 205, 9), q(35.6, 226, 5), 3., 2.6, n=3)]
        out['头盔_小刺'+'LR'[s < 0]] = (join(sm_), 'plate')
    # 面甲外框的一圈凸边
    for s in (-1, 1):
        y = np.array([60, 80, 100, 120, 140, 160, 181, 205, 230, 249, 254.5, 261, 269.5, 279]); xw = np.r_[hw(y[:10])*.965, 28.6, 20.4, 12.4, 2.4]; q = np.stack([X0+s*xw, y], 1); P = face(q)+np.array([0, -.6, 0]); P = P if s < 0 else P; w = np.interp(np.arange(len(P)), [0, 2, 10, 13], [.3, 1.5, 1.7, .5]); out['头盔_框边'+'LR'[s < 0]] = (sweep(P, [(-1.2, -.6), (0, .9), (1.2, -.6)][::1], up=unit(np.stack([np.full(len(P), s*.75), np.full(len(P), -1.), np.zeros(len(P))], 1)), scale=w, ang=50), 'plate')
    # 缝里头：全黑
    ys = np.array([60, 100, 140, 180, 220, 262, 292]); C = [[(X0+hw(min(v, 250))*k*np.cos(a), v, (ds(min(v, 250))+3)*.0+(dr(min(v, 250))*.62*k if np.sin(a) > 0 else -db(min(v, 250))*.8*k)*np.sin(a)) for a in np.radians(np.arange(0, 360, 36))] for v, k in zip(ys, (.5, .72, .8, .82, .8, .72, .8))]; m = gmesh(p3(C)[:, ::-1], True, 60); out['里头_脖子和头'] = (m, 'dark')
    return out
def gorget():
    """护颈圈：前面 V 形压到胸甲中棱上。"""
    T = [(X0, 284, 47), (393, 277.8, 42.5), (378.5, 269.5, 30), (367, 263.4, 10), (366, 260, -12), (380, 256.5, -33), (X0, 255, -41)]; M = [(X0, 293, 51), (392, 291.5, 46), (375, 288, 33), (363.5, 283, 10), (362.5, 279, -14), (377, 275, -38), (X0, 273, -47)]; B = [(X0, 304, 55.5), (390, 309, 52), (371, 317, 43), (352, 309, 16), (351, 300, -18), (370, 294, -46), (X0, 291, -56)]
    C = np.array([T, M, B], float); L = C[:, ::-1]; R = C.copy()[:, 1:]; R[..., 0] = 2*X0-R[..., 0]; C = np.concatenate([L, R], 1); G = loft(p3(C), [2, 3], [2, 2, 2, 3, 3, 3, 3, 3, 3, 2, 2, 2], cv=(6,)); G = chamfer(G, cols=[15], w=1.); return {'护颈圈': (panel(G, 4, 't', 4.4, 1.5, inner=True, ang=36), 'plate')}
