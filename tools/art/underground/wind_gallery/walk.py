"""人走的地方：石台、台阶、栏杆、两段楼梯、小露台、窄桥、吊在半空的断环台，还有托着它们的撑架和墩子。"""
import math, numpy as np
import plan as p, kit as k, lace
from kit import M, ss, unit, fbm
from sdfkit import curve
A = p.A; TAU = 2 * math.pi


def flat(P, z, up=True, holes=(), area=None): V, T = k.tri2d(P, holes, area); a, b, c = (V[T[:, i]] for i in range(3)); s = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]; T = np.where(((s < 0) == up)[:, None], T[:, ::-1], T); return M().add(np.c_[V, np.full(len(V), z)], T)          # 平的一片
def ledge(P, prof, close=False):
    """沿一条边 P (x, y) 走一圈线脚 prof [(往右多少, 高)...]，折角斜接。"""
    P = np.asarray(P, float); d = np.diff(np.vstack([P, P[:1]]) if close else P, axis=0); d = unit(d); d1 = np.roll(d, 1, 0) if close else np.vstack([d[:1], d]); d2 = d if close else np.vstack([d, d[-1:]]); n1, n2 = np.c_[d1[:, 1], -d1[:, 0]], np.c_[d2[:, 1], -d2[:, 0]]; b = unit(n1 + n2); b = b / np.maximum((b * n1).sum(1), .5)[:, None]; X = np.stack([np.c_[P + b * o, np.full(len(P), z)] for o, z in prof], 1); X = np.concatenate([X, X[:1]]) if close else X; return k.grid(X)
def inset(P, d): t = unit(np.gradient(P, axis=0)); return P + np.c_[-t[:, 1], t[:, 0]] * d          # 整条边往左（墙那边）退 d


# ---------- 石台 ----------
FAR = np.array([(-3.4, 30.6), (-3.1, 33.0), (-2.2, 36.2)])
def floor():
    """石台的地面，切成一米来宽的格子。"""
    E = p.RAIL[np.linspace(0, len(p.RAIL) - 1, 34).astype(int)] + [.26, 0]; W = p.EDGE; return flat(np.vstack([E, FAR, W[::-1] - np.c_[np.full(len(W), .9), np.zeros(len(W))]]), 0, area=1.2)
def rim():
    """石台临空的沿：一道道线脚，底下往里收成一只倒扣的灯罩。"""
    E = np.vstack([p.RAIL[np.linspace(0, len(p.RAIL) - 1, 34).astype(int)] + [.26, 0], FAR]); g = M(); g.put(ledge(E, [(-.02, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.20, -1.05), (-.95, -1.15), (-1.35, -4.0), (-2.2, -10.0), (-3.4, -17)])); q = np.linspace(7.0, p.NR - 1, 40); g.put(ledge(p.foot(q) + p.out(q) * (3.5 - .9 * ss(10.5, 13, q))[:, None], [(-3.0, 1.45), (-2.9, 0), (0, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.25, -1.10), (-1.0, -2.0), (-1.9, -3.8), (-2.6, -7.0), (-3.0, -12), (-3.2, -20)])); return g          # 石台走完以后，墙脚还有一道窄沿接着往前
def steps():
    """左边的台阶：沿口探出来一点，磨圆了。"""
    E = p.resample(p.EDGE, .8); s = M()
    for j in range(p.STEP_N): P = inset(E, j * p.STEP_D); z0, z1 = j * p.STEP_H, (j + 1) * p.STEP_H; s.put(ledge(P, [(-p.STEP_D - .05 if j < p.STEP_N - 1 else -7.5, z1), (-.02, z1), (.03, z1 - .008), (.055, z1 - .03), (.055, z1 - .075), (.03, z1 - .10), (0, z1 - .115), (0, z0 - .01)]))
    return s
