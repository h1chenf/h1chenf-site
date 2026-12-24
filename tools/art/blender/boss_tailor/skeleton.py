"""骨架和蒙皮：读 tailor_rig.npz，给定每根骨头的位置和朝向算出网格。"""

import numpy as np, numba as nb
from paths import DATA


@nb.njit(cache=True, fastmath=True)
def lbs(P, wi, ww, H, h, R):
    n = P.shape[0]
    out = np.zeros((n, 3))
    for v in range(n):
        for c in range(4):
            w = ww[v, c]
            if w <= 0:
                continue
            k = wi[v, c]
            d0 = P[v, 0] - H[k, 0]
            d1 = P[v, 1] - H[k, 1]
            d2 = P[v, 2] - H[k, 2]
            for a in range(3):
                out[v, a] += w * (h[k, a] + R[k, a, 0] * d0 + R[k, a, 1] * d1 + R[k, a, 2] * d2)
    return out


class Skel:
    def __init__(self, path=DATA / "tailor_rig.npz"):
        d = np.load(path)
        self.P, self.F, self.L, self.H, self.TT, self.FC, self.FUV = [
            d[k] for k in ("P", "F", "L", "H", "TT", "FC", "FUV")
        ]
        self.wi = d["wi"].astype(np.int64)
        self.ww = d["ww"].astype(float)
        self.names = [str(n) for n in d["bn"]]
        self.par = d["par"]
        self.i = {n: k for k, n in enumerate(self.names)}
        self.hf = {"L": d["hfL"], "R": d["hfR"]}
        self.grid = {k[5:]: d[k] for k in d.files if k.startswith("grid_")}
        self.nbody = self.grid["skL"][0, 0]

    def fk(self, local, root=np.zeros(3)):
        n = len(self.names)
        R = np.zeros((n, 3, 3))
        h = np.zeros((n, 3))
        for k, nm in enumerate(self.names):
            q = self.par[k]
            r = local.get(nm, np.eye(3))
            if q < 0:
                R[k] = r
                h[k] = self.H[k] + root
            else:
                R[k] = R[q] @ r
                h[k] = h[q] + R[q] @ (self.H[k] - self.H[q])
        return h, R

    def skin(self, h, R):
        return lbs(self.P, self.wi, self.ww, self.H, h, R)
