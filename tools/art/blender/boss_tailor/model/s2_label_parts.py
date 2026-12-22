"""第 2 步：给每个顶点分部位：leg_R/L 骨盆, skirt_R/L, tongue 前面尖布片, arm_R/L, hair 垂发, head, torso。"""

import numpy as np
import numba as nb
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

d = np.load(DATA / "weld.npz")
P, F, C, FC = d["P"], d["F"], d["C"], d["FC"]
N = len(P)
E = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], axis=1), axis=0)


def comps(mask):
    e = E[mask[E].all(1)]
    A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(N, N))
    n, l = connected_components(A, directed=False)
    return np.where(mask, l, -1)


def big(l, m0=30):
    u, c = np.unique(l[l >= 0], return_counts=True)
    return [(int(a), int(b)) for a, b in zip(u, c) if b >= m0]


L = np.full(N, "torso", dtype=object)
x, y, z = P.T
# ---- 手臂：z<1.62 单独成块的 + 往上沿手臂轴
SH = np.array([0.10, 0.188, 2.11])
EL = np.array([0.050, 0.357, 1.845])
WR = np.array([0.078, 0.592, 1.585])
TIP = np.array([0.07, 0.765, 1.375])


def seg(Q, a, b):
    ab = b - a
    t = np.clip((Q - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(Q - a - t[:, None] * ab, axis=1), t


Pm = P * [1, 1, 1]
Pm = np.c_[x, np.abs(y), z]
light = C.min(1) > 0.55
sat = (C.max(1) - C.min(1)) / np.maximum(C.max(1), 1e-3)
warm = C[:, 0] - C[:, 2]
# ---- 垂发：浅色、在背后
lum = C.mean(1)
blue = C[:, 2] - C[:, 0]
xb = np.interp(
    z,
    [1.60, 1.66, 1.70, 1.76, 1.82, 1.90, 2.00, 2.08, 2.15, 2.22, 2.31],
    [-0.060, -0.045, -0.012, 0.045, 0.075, 0.085, 0.055, 0.045, 0.035, 0.050, 0.075],
)
hair = (z > 1.60) & (z < 2.31) & (np.abs(y) < 0.27) & (x < xb) & (lum > 0.20) & (blue < 0.10)
hair |= (z > 1.66) & (z < 2.02) & (np.abs(y) < 0.20) & (x < xb - 0.03) & (blue < 0.12) & (z > 1.70)
l = comps(hair)
bh = sorted(big(l, 12), key=lambda q: -q[1])
print("hair comps", bh[:12])
hair &= np.isin(l, [k for k, _ in bh])
# 垂在两侧、肩前的碎发也算头发（z 2.05–2.31，离脖子远）
side = (
    (z > 2.05)
    & (z < 2.31)
    & (np.abs(y) > 0.085)
    & (lum > 0.42)
    & (blue < 0.09)
    & (x < 0.16)
    & (np.hypot(x - 0.13, y) > 0.095)
)
hair |= side
for tag, s in (("R", -1), ("L", 1)):
    da, _ = seg(Pm, SH, EL)
    db, tb = seg(Pm, EL, WR)
    dc, _ = seg(Pm, WR, TIP)
    on = y * s > 0
    m = (
        on
        & ~hair
        & (
            ((db < 0.125) & (z > 1.56) & (np.abs(y) > 0.30 + 0.0))
            | ((dc < 0.10) & (z < 1.64) & (np.abs(y) > 0.52))
            | ((da < 0.085) & (np.abs(y) > 0.215) & (z < 2.09))
        )
    )
    l = comps(m)
    b = big(l, 20)
    k = max(b, key=lambda q: q[1])[0]
    print("arm", tag, b[:6])
    L[l == k] = "arm_" + tag
L[hair] = "hair"
# ---- 腿 / 骨盆：从腿轴往外打，第一层是腿
ax_z = np.array([0.0, 0.26, 0.5, 0.7, 0.9, 1.0, 1.1, 1.2, 1.35, 1.5, 1.66])
ax_x = np.array([0.13, 0.125, 0.124, 0.117, 0.164, 0.197, 0.197, 0.193, 0.185, 0.17, 0.165])
ax_y = np.array([0.21, 0.206, 0.196, 0.182, 0.156, 0.136, 0.134, 0.134, 0.128, 0.105, 0.07])
Z = z[F]
zmin = Z.min(1)
zmax = Z.max(1)
BZ = np.arange(-0.005, 1.70, 0.01)
bins = [np.where((zmin < b1) & (zmax >= b0))[0] for b0, b1 in zip(BZ[:-1], BZ[1:])]
off = np.r_[0, np.cumsum([len(b) for b in bins])]
flat = np.concatenate(bins).astype(np.int64)


@nb.njit(cache=True, parallel=True)
def _hit(P, F, idx, O, off, flat, z0, dz):
    out = np.zeros(len(idx), np.int64)
    for q in nb.prange(len(idx)):
        i = idx[q]
        zz = P[i, 2]
        b = int((zz - z0) / dz)
        ox, oy = O[q, 0], O[q, 1]
        rx, ry = P[i, 0] - ox, P[i, 1] - oy
        n = 0
        for k in range(off[b], off[b + 1]):
            t = F[flat[k]]
            if t[0] == i or t[1] == i or t[2] == i:
                continue
            c = 0
            ax = ay = bx = by = 0.0
            for e in range(3):
                u = t[e]
                v = t[(e + 1) % 3]
                zu = P[u, 2] - zz
                zv = P[v, 2] - zz
                if (zu < 0) != (zv < 0):
                    s = zu / (zu - zv)
                    X = P[u, 0] + (P[v, 0] - P[u, 0]) * s
                    Y = P[u, 1] + (P[v, 1] - P[u, 1]) * s
                    if c == 0:
                        ax, ay = X, Y
                    else:
                        bx, by = X, Y
                    c += 1
            if c != 2:
                continue
            ex, ey = bx - ax, by - ay
            den = rx * ey - ry * ex
            if abs(den) < 1e-14:
                continue
            wx, wy = ax - ox, ay - oy
            tt = (wx * ey - wy * ex) / den
            uu = (wx * ry - wy * rx) / den
            if tt > 1e-3 and tt < 0.985 and uu >= 0 and uu <= 1:
                n += 1
        out[q] = n
    return out


def first_hit(idx):
    s = np.where(y[idx] >= 0, 1.0, -1.0)
    O = np.c_[np.interp(z[idx], ax_z, ax_x), s * np.interp(z[idx], ax_z, ax_y)]
    return _hit(P, F.astype(np.int64), idx.astype(np.int64), O, off.astype(np.int64), flat, BZ[0], 0.01)


low = np.where((z < 1.66) & (L == "torso"))[0]
h = first_hit(low)
inner = np.zeros(N, bool)
inner[low[h == 0]] = True
cL = comps(z < 1.195)
legc = [k for k, n in big(cL, 1500) if x[cL == k].min() > -0.02]
print("leg pieces below", legc)
lowleg = np.isin(cL, legc)
tl = (cL >= 0) & ~lowleg & (x > 0.255)
hitn = np.full(N, 9)
hitn[low] = h
cand = (z >= 1.19) & (z < 1.64) & (x > 0.255) & (np.abs(y) < 0.02 + 0.26 * np.clip(z - 1.08, 0, 1))
tongue = tl | (cand & ((hitn >= 1) | (np.abs(y) < 0.035)))
leg = lowleg | (
    inner & ~tongue & (z >= 1.195) & (np.abs(y) < np.interp(z, [1.2, 1.45, 1.66], [0.26, 0.235, 0.225])) & (x > -0.03)
)
lin = leg & (lum > 0.42) & (z > 1.15) & (z < 1.66)
print("lining on thigh", lin.sum())
leg &= ~lin
l = comps(leg)
bg = big(l, 120)
print("leg comps", bg)
leg &= np.isin(l, [k for k, _ in bg])
sk = np.zeros(N, bool)
sk[low] = True
sk &= ~leg & ~tongue
L[sk] = np.where(y[sk] >= 0, "skirt_L", "skirt_R")
L[leg] = "leg"
L[tongue & (L == "torso")] = "tongue"
L[(z > 2.30) & (L == "torso")] = "head"
for tag, s_ in (("R", -1), ("L", 1)):
    near = (
        (np.abs(y) > 0.50)
        & (y * s_ > 0)
        & (z > 1.33)
        & (z < 1.60)
        & (x > -0.02)
        & (x < 0.20)
        & (seg(Pm, WR, TIP)[0] < 0.125)
    )
    L[near & (np.char.startswith(L.astype(str), "skirt")) & (light | (lum > 0.4))] = "arm_" + tag
u, c = np.unique(L.astype(str), return_counts=True)
print(dict(zip(u, c)))
np.save(DATA / "label.npy", L.astype("U8"))
