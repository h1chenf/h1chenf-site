"""缝线：照三视图量的针脚位置。每条缝 = 哪张图、线的走向、每一针在哪、针脚半长。"""
import numpy as np
import lines_coat as LC, noise
from noise import resample
def A(*p): return np.array(p, float)
class Seam:
    def __init__(s, name, view, line, at=None, axis=1, half=4.5, step=None, jit=.8, sl=0., rad=.44, seed=0):
        """at：针脚所在的 y（axis=1）或 x（axis=0），或沿线的弧长（axis=2）；step：没有逐针量的就按间距铺。"""
        s.name, s.view, s.half, s.rad = name, view, half, rad; L = resample(np.asarray(line, float), .25); s.line = L; l = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; r = np.random.default_rng(seed+sum(map(ord, name)))
        if at is None: n = max(1, int(round(l[-1]/step))); t = (np.arange(n)+.5+r.uniform(-.22, .22, n))*l[-1]/n
        elif axis == 2: t = np.asarray(at, float)
        else: t = np.array([l[np.abs(L[:, axis]-a).argmin()] for a in at])
        s.t = np.sort(t); s.c = np.stack([np.interp(s.t, l, L[:, k]) for k in (0, 1)], 1); e = np.stack([np.interp(s.t+1.5, l, L[:, k])-np.interp(s.t-1.5, l, L[:, k]) for k in (0, 1)], 1); e /= np.maximum(np.hypot(*e.T), 1e-6)[:, None]; a = r.normal(sl, .13*jit, len(t)); q = np.stack([-e[:, 1], e[:, 0]], 1); s.d = np.stack([q[:, 0]*np.cos(a)-q[:, 1]*np.sin(a), q[:, 0]*np.sin(a)+q[:, 1]*np.cos(a)], 1); s.h = half*r.uniform(1-.2*jit, 1+.2*jit, len(t)); s.c = s.c+s.d*r.normal(0, .35*jit, len(t))[:, None]; s.r = rad*r.uniform(.88, 1.12, len(t))
cum = lambda *a: list(a)
def seams():
    S = []; add = lambda *a, **k: S.append(Seam(*a, **k)); fx = lambda y0, y1: A((322.6, y0), (323.2, (y0+y1)/2), (323.6, y1))
    add('兜帽前缝', 'front', fx(17, 45), [21, 25.5, 33, 39.5], half=3.6)
    add('腹缝', 'front', A((322.5,190),(323,230),(323.5,270),(324,299)), [204, 213.5, 222, 232, 239, 250, 262, 276, 295], half=4.6)
    add('面罩缝_右', 'front', A((322.8,60),(315,66),(305,72)), [3.3, 10., 15.2, 19.], axis=2, half=1.5, rad=.28)
    add('帽檐缝_左', 'front', LC.RIM_L[(LC.RIM_L[:, 1] < 62)], step=8.5, half=1.5, rad=.28); add('帽檐缝_右', 'front', LC.RIM_R[(LC.RIM_R[:, 1] < 70) & (LC.RIM_R[:, 0] < 320)], step=9.5, half=1.5, rad=.28)
    add('右胸缝', 'front', A((299,163),(287,172),(273,183),(267,191),(264,200)), [201, 192, 183.5, 174], half=3.4, jit=1.3); add('右肋缝', 'front', LC.CR1_R[(LC.CR1_R[:, 0] > 270) & (LC.CR1_R[:, 0] < 312)], step=10., half=2.5, rad=.38, jit=1.5)
    add('左胸缝', 'front', A((358,170),(366,178),(373,185),(380,193),(383,203)), [7.5, 15.5, 19.5, 25.5, 32., 38.], axis=2, half=3.1, rad=.42, jit=1.6); add('左肋缝', 'front', LC.CR1_L[(LC.CR1_L[:, 0] > 345) & (LC.CR1_L[:, 0] < 380)], step=11., half=2.3, rad=.38, jit=1.5); add('左腰缝', 'front', LC.CR2_L[(LC.CR2_L[:, 0] > 345) & (LC.CR2_L[:, 0] < 392)], step=12., half=2.3, rad=.38, jit=1.5)
    add('右护肩缝_前', 'front', A((210,132),(223,136),(231,141),(245,145),(256,147)), [212, 219.5, 231.5, 243], axis=0, half=3.1, rad=.40, jit=1.5); add('右护肩缝_后', 'back', A((1296,148),(1309,143),(1319,139),(1326,137),(1333,135),(1339,133)), [1299, 1307, 1315, 1323, 1331, 1337], axis=0, half=3.6, rad=.40, jit=1.3)
    add('左护肩缝', 'side', LC.CAP_M[(LC.CAP_M[:, 1] > 130) & (LC.CAP_M[:, 1] < 187)], [134.5, 143, 151, 159, 169, 179], half=4.6)
    add('右前摆缝', 'front', A((290,350),(287,370),(282,390),(277,412),(273,425),(270,445),(268,458)), [388, 397, 407, 420, 430, 447], half=3.8, rad=.45)
    add('右前摆侧缝', 'front', LC.FSEAM_R, [416, 427.5, 438, 450, 460.5, 472, 483, 494.5], half=3.9, rad=.45); add('左前摆缝', 'front', LC.FSEAM_L, [392, 403, 413.5, 425, 436, 447, 457], half=3.6, rad=.45)      # 这两道三视图上没有，成图上有
    sd = LC.SEAM[(LC.SEAM[:, 1] > 398) & (LC.SEAM[:, 1] < 648)]; ys = [404, 415, 427, 438, 449, 461, 472, 484, 499, 510, 524, 537, 550, 563, 575, 588, 601, 614, 627, 640]
    add('左侧缝', 'side', sd, ys, half=4.2); add('右侧缝', 'right', sd, ys, half=4.2, seed=3)
    add('后缝_兜帽', 'back', A((1221,17),(1221,97)), [20, 25, 32, 40, 51, 59, 66, 77, 86, 95], half=4.4); add('后缝_后垂', 'back', A((1221,100),(1221,205)), [110, 117, 124, 134, 140, 147, 152, 161, 167, 178, 190, 199], half=4.4); add('后缝_披风', 'back', LC.CAPE_M[(LC.CAPE_M[:, 1] > 210) & (LC.CAPE_M[:, 1] < 350)], [215, 226, 237, 248, 260, 271, 282, 294, 305, 316, 327, 337, 345], half=4.6)
    return S
_S = None
def all_():
    global _S
    if _S is None: _S = seams()
    return _S
def marks(view):
    """这张图上针脚占的点，抽裂纹时避开。"""
    P = [s.c[:, None]+s.d[:, None]*s.h[:, None, None]*np.linspace(-1.1, 1.1, 9)[None, :, None] for s in all_() if s.view == view]; return np.vstack([p.reshape(-1, 2) for p in P]) if P else np.zeros((0, 2))
