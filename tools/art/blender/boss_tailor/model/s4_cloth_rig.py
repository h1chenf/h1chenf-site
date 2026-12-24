"""第 4 步：补上被布挡住、模型里没有的那几块身子；给下摆、前襟、头发布点并绑上去；出最终的 tailor_rig.npz。"""

import numpy as np
from scipy.spatial import cKDTree
from scipy import sparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

d = np.load(DATA / "stage1.npz")
P, F, L, W, H, TT = [d[k] for k in ("P", "F", "L", "W", "H", "TT")]
bn = [str(n) for n in d["bn"]]
par = list(d["par"])
bi = {n: k for k, n in enumerate(bn)}
w0 = np.load(DATA / "weld.npz")
C = w0["C"]
raw = np.load(DATA / "raw.npz")


def sm(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


N = len(P)
# ------------------------------------------------ 切开头发和背、裙和腿粘在一起的面
grp = np.select([np.isin(L, ["skirt_L", "skirt_R"]), L == "hair", L == "tongue"], [1, 2, 3], 0)
g = grp[F]
g0 = g.min(1)
g1 = g.max(1)
isleg = (L == "leg")[F].any(1)
istor = np.isin(L, ["torso", "arm_L", "arm_R"])[F].any(1)
cut = (
    ((g1 == 1) & (g0 == 0) & isleg)
    | ((g0 == 0) & (g1 == 2) & istor)
    | ((g1 == 3) & isleg)
    | ((g == 1).any(1) & (g == 2).any(1))
    | (((L == "skirt_L")[F].any(1)) & ((L == "skirt_R")[F].any(1)) & (P[F][:, :, 2].mean(1) < 1.56))
)
cut |= np.isin(L, ["arm_L", "arm_R"])[F].any(1) & (g1 > 0)
print("faces cut", cut.sum())
keepF = ~cut
# ------------------------------------------------ 大腿外侧补一层
newP = []
newF = []
newW = []
newUVsrc = []


def knnw(Q, sel, k=8, p=2.0):
    t = cKDTree(P[sel])
    dd, ii = t.query(Q, k=k)
    w = 1 / np.maximum(dd, 1e-4) ** p
    w /= w.sum(1, keepdims=True)
    return np.einsum("ij,ijk->ik", w, W[sel][ii])


def addgrid(Q, wr, src, close):
    a, b = Q.shape[:2]
    base = N + sum(len(q) for q in newP)
    idx = np.arange(a * b).reshape(a, b) + base
    f = []
    for i in range(a - 1):
        for j in range(b if close else b - 1):
            q = (j + 1) % b
            f += [(idx[i, j], idx[i, q], idx[i + 1, q]), (idx[i, j], idx[i + 1, q], idx[i + 1, j])]
    newP.append(Q.reshape(-1, 3))
    newF.append(np.array(f))
    newW.append(wr)
    newUVsrc.append(np.full(a * b, src))


for s, sg in (("L", 1.0), ("R", -1.0)):
    sel = (L == "leg") & (P[:, 1] * sg > -0.01)
    hp, kn = H[bi["thigh_" + s]], H[bi["shin_" + s]]
    zs = np.arange(1.06, 1.665, 0.03)
    ph = np.radians(np.arange(0, 360, 12.0))
    R = np.full((len(zs), len(ph)), np.nan)
    cs = []
    for a, z in enumerate(zs):
        t = (hp[2] - z) / (hp[2] - kn[2])
        c = hp + (kn - hp) * t
        c[1] = np.interp(z, [1.06, 1.5, 1.66], [c[1], sg * 0.118, sg * 0.115]) if z > 1.06 else c[1]
        cs.append(c)
        q = P[sel & (np.abs(P[:, 2] - z) < 0.022)] - c
        an = np.arctan2(q[:, 1] * sg, q[:, 0])
        r = np.hypot(q[:, 0], q[:, 1])
        for b, p in enumerate(ph):
            m = np.abs((an - p + np.pi) % (2 * np.pi) - np.pi) < np.radians(9)
            if m.sum() > 0:
                R[a, b] = np.median(r[m])
    r0 = np.nanmean(R[:3], 0)
    for a in range(len(zs)):
        ok = np.isfinite(R[a])
        ra = np.nanmedian(R[a][ok] / r0[ok]) if ok.any() else 1
        ra = np.clip(ra, 0.95, 1.25)
        R[a] = np.where(ok, np.minimum(R[a], r0 * ra * 1.18), r0 * ra)
    for _ in range(3):
        R = (np.roll(R, 1, 1) + R * 2 + np.roll(R, -1, 1)) / 4
        R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    cs = np.array(cs)
    Q = np.stack(
        [
            cs[:, None, 0] + (R * 0.985 - 0.004) * np.cos(ph),
            cs[:, None, 1] + sg * (R * 0.985 - 0.004) * np.sin(ph),
            np.repeat(zs[:, None], len(ph), 1),
        ],
        2,
    )
    Q[:, :, 1] = np.where(Q[:, :, 1] * sg < 0.004, sg * 0.004, Q[:, :, 1])
    cand = np.where(sel & (np.abs(P[:, 2] - 1.1) < 0.03) & (C.mean(1) < 0.35))[0]
    addgrid(Q, knnw(Q.reshape(-1, 3), sel & (P[:, 2] < 1.68)), cand[0], True)
# ------------------------------------------------ 后背上半截（头发底下）补一层
tr = L == "torso"
n = np.zeros((N, 3))
fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
for k in range(3):
    np.add.at(n, F[:, k], fn)
n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
sel = tr & (np.abs(P[:, 1]) < 0.20) & (P[:, 2] > 1.80) & (P[:, 2] < 2.0) & (C[:, 2] - C[:, 0] > 0.02) & (P[:, 0] < 0.14)
yy, zz = np.meshgrid(np.linspace(-1, 1, 15), np.linspace(1.94, 2.235, 14))
yy = yy * np.interp(zz, [1.94, 2.10, 2.17, 2.235], [0.13, 0.13, 0.10, 0.05])
xx = (
    np.interp(zz, [1.86, 1.92, 1.98, 2.04, 2.10, 2.16, 2.22], [0.122, 0.111, 0.077, 0.050, 0.041, 0.040, 0.057])
    + np.abs(yy) ** 2 * 0.6
    + 0.008
).ravel()
Q = np.stack([xx.reshape(yy.shape), yy, zz], 2)
print("back patch x", xx.min(), xx.max())
cand = np.where(sel & (np.abs(P[:, 2] - 1.93) < 0.03))[0]
addgrid(Q, knnw(Q.reshape(-1, 3), tr & (P[:, 0] < 0.13)), cand[len(cand) // 2], False)
# ------------------------------------------------ 布点
node = []
nname = []
Zs = np.array([1.64, 1.46, 1.26, 1.06, 0.84, 0.62, 0.40, 0.14])
U = np.array([0, 0.25, 0.5, 0.75, 1.0])
zt = np.array([0.06, 0.16, 0.26, 0.36, 0.46, 0.56, 0.66, 0.76, 0.86, 0.96, 1.06, 1.16, 1.26, 1.36, 1.46, 1.56, 1.66])
pf = np.array([115, 115, 113, 110, 108, 106, 101, 95, 88, 81, 72, 62, 51, 38, 30, 25, 20.0])
pb = np.array([167, 167, 167, 167.5, 168, 169, 169, 170, 173.5, 174.5, 176.5, 180, 180, 180, 180, 180, 180.0])
X0 = 0.10
binds = {}


def smooth1(a, it=1):
    for _ in range(it):
        a = np.concatenate([a[:1], (a[:-2] + 2 * a[1:-1] + a[2:]) / 4, a[-1:]])
    return a


skN = {}
for s, sg in (("L", 1.0), ("R", -1.0)):
    m = np.isin(L, ["skirt_L", "skirt_R"]) & (L == "skirt_" + s)
    p = P[m] * [1, sg, 1]
    ph = np.degrees(np.arctan2(p[:, 1], p[:, 0] - X0))
    r = np.hypot(p[:, 1], p[:, 0] - X0)
    uu = (ph - np.interp(p[:, 2], zt, pf)) / (np.interp(p[:, 2], zt, pb) - np.interp(p[:, 2], zt, pf))
    R = np.full((8, 5), np.nan)
    for j, z in enumerate(Zs):
        for i, u in enumerate(U):
            q = (np.abs(p[:, 2] - z) < 0.06) & (np.abs(uu - u) < (0.14 if 0 < i < 4 else 0.12))
            if q.sum() >= 3:
                R[j, i] = np.median(r[q])
    for i in range(5):
        ok = np.isfinite(R[:, i])
        R[:, i] = np.interp(-Zs, -Zs[ok], R[ok, i])
        last = np.where(ok)[0].max()
        for j in range(last + 1, 8):
            R[j, i] = R[j - 1, i] + (R[last, i] - R[last - 1, i]) * 0.7
    A = np.radians(np.interp(Zs, zt, pf)[:, None] + (np.interp(Zs, zt, pb) - np.interp(Zs, zt, pf))[:, None] * U)
    G = np.stack([X0 + R * np.cos(A), sg * R * np.sin(A), np.repeat(Zs[:, None], 5, 1)], 2)
    skN[s] = G
    # 顶点绑到格子上
    um = np.clip(uu, 0, 1) * 4
    i0 = np.minimum(um.astype(int), 3)
    fu = um - i0
    zz = np.clip(p[:, 2], Zs[-1], Zs[0])
    j0 = np.clip(np.searchsorted(-Zs, -zz, side="right") - 1, 0, 6)
    fz = (Zs[j0] - zz) / (Zs[j0] - Zs[j0 + 1])
    binds["sk" + s] = (
        np.where(m)[0],
        [
            (j0, i0, (1 - fz) * (1 - fu)),
            (j0, i0 + 1, (1 - fz) * fu),
            (j0 + 1, i0, fz * (1 - fu)),
            (j0 + 1, i0 + 1, fz * fu),
        ],
    )
# 前襟
zg = np.array([1.64, 1.48, 1.30, 1.12, 0.96])
m = L == "tongue"
p = P[m]
G = np.array(
    [[np.median(p[np.abs(p[:, 2] - z) < 0.05, 0]) if (np.abs(p[:, 2] - z) < 0.05).any() else 0.275, 0, z] for z in zg]
)
TG = G
zz = np.clip(p[:, 2], zg[-1], zg[0])
j0 = np.clip(np.searchsorted(-zg, -zz, side="right") - 1, 0, 3)
fz = (zg[j0] - zz) / (zg[j0] - zg[j0 + 1])
binds["tg"] = (np.where(m)[0], [(j0, 0 * j0, 1 - fz), (j0 + 1, 0 * j0, fz)])
# 头发
zh = np.array([2.30, 2.17, 2.04, 1.91, 1.78, 1.64])
yh = np.array([-0.17, -0.085, 0, 0.085, 0.17])
m = L == "hair"
p = P[m]
HG = np.zeros((6, 5, 3))
for j, z in enumerate(zh):
    for i, yv in enumerate(yh):
        yv2 = yv * np.interp(z, [1.64, 1.76, 1.9], [0.62, 0.8, 1.0])
        q = (np.abs(p[:, 2] - z) < 0.07) & (np.abs(p[:, 1] - yv2) < 0.05)
        HG[j, i] = [np.median(p[q, 0]) if q.sum() > 2 else np.nan, yv2, z]
for j in range(6):
    ok = np.isfinite(HG[j, :, 0])
    HG[j, :, 0] = np.interp(yh, yh[ok], HG[j, ok, 0])
HG[0, :, 0] = np.minimum(HG[0, :, 0], 0.06)
zz = np.clip(p[:, 2], zh[-1], zh[0])
j0 = np.clip(np.searchsorted(-zh, -zz, side="right") - 1, 0, 4)
fz = (zh[j0] - zz) / (zh[j0] - zh[j0 + 1])
sc = np.interp(p[:, 2], [1.64, 1.76, 1.9], [0.62, 0.8, 1.0])
um = np.clip((p[:, 1] / sc - yh[0]) / (yh[-1] - yh[0]), 0, 1) * 4
i0 = np.minimum(um.astype(int), 3)
fu = um - i0
binds["hr"] = (
    np.where(m)[0],
    [
        (j0, i0, (1 - fz) * (1 - fu)),
        (j0, i0 + 1, (1 - fz) * fu),
        (j0 + 1, i0, fz * (1 - fu)),
        (j0 + 1, i0 + 1, fz * fu),
    ],
)
print("hair x", HG[:, :, 0].round(3).tolist())
# ------------------------------------------------ 把布点变成骨头接在后面
allG = {"skL": skN["L"], "skR": skN["R"], "tg": TG[:, None, :], "hr": HG}
parent = {"skL": "hips", "skR": "hips", "tg": "hips", "hr": "head"}
Hn = [h for h in H]
Tn = [t for t in TT]
gid = {}
for k, G in allG.items():
    a, b = G.shape[:2]
    ids = np.zeros((a, b), int)
    for j in range(a):
        for i in range(b):
            ids[j, i] = len(bn)
            bn.append(f"{k}_{j}_{i}")
            par.append(bi[parent[k]] if j == 0 else ids[j - 1, i])
            Hn.append(G[j, i])
            Tn.append(G[min(j + 1, a - 1), i] if j < a - 1 else G[j, i] + (G[j, i] - G[j - 1, i]) * 0.5)
    gid[k] = ids
nb = len(bn)
W2 = np.zeros((N, nb))
W2[:, : W.shape[1]] = W
for k, (vi, parts) in binds.items():
    W2[vi] = 0
    for j, i, w in parts:
        np.add.at(W2, (vi, gid[k][j, i]), w)
# 布的最上沿和腰身接着的地方：交给胯和腰，别裂开；头发根交给头
for k, top, bot in (("skL", 1.66, 1.58), ("skR", 1.66, 1.58), ("tg", 1.64, 1.58)):
    vi = binds[k][0]
    t = sm((P[vi, 2] - bot) / (top - bot))[:, None]
    W2[vi] *= 1 - t
    W2[vi, bi["hips"]] += t[:, 0]
vi = binds["hr"][0]
t = sm((P[vi, 2] - 2.20) / 0.10)[:, None]
W2[vi] *= 1 - t
W2[vi, bi["head"]] += t[:, 0]
# 揉一揉布上的权重（同一块里）
f = F[keepF]
e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
e = np.concatenate([e, e[:, ::-1]])
M = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(N, N)).tocsr()
M.data[:] = 1
M = sparse.diags(1 / np.maximum(np.asarray(M.sum(1)).ravel(), 1)) @ M
cl = np.isin(L, ["skirt_L", "skirt_R", "tongue", "hair"])
near = cl | ((L == "torso") & (P[:, 2] < 1.75))
for _ in range(6):
    w2 = M @ W2
    W2[cl] = W2[cl] * 0.4 + w2[cl] * 0.6
    s = W2.sum(1, keepdims=True)
    W2 /= np.maximum(s, 1e-9)
# ------------------------------------------------ 合并
P2 = np.concatenate([P] + newP)
W2 = np.concatenate([W2] + [np.pad(w, ((0, 0), (0, nb - w.shape[1]))) for w in newW])
F2 = np.concatenate([F[keepF]] + newF)
L2 = np.concatenate([L] + [np.full(len(q), "under") for q in newP])
FC = np.concatenate([w0["FC"][keepF]] + [np.repeat(C[u[:1]], len(f), 0) for u, f in zip(newUVsrc, newF)])
# 每个面三个角的贴图坐标
UV = raw["UV"]
fuv = UV[keepF]
src = []
assert (w0["inv"][raw["T"]] == F).all()
for u, f in zip(newUVsrc, newF):
    a, b = np.argwhere(F == u[0])[0]
    src.append(np.tile(UV[a, b], (len(f), 3, 1)))
fuv = np.concatenate([fuv] + src)
# 只留四根最重的骨头
o = np.argsort(-W2, 1)[:, :4]
w4 = np.take_along_axis(W2, o, 1)
print("dropped weight max", (1 - w4.sum(1)).max(), "verts>10%", ((1 - w4.sum(1)) > 0.1).sum())
w4 /= w4.sum(1, keepdims=True)
np.savez(
    DATA / "tailor_rig.npz",
    P=P2,
    F=F2,
    L=L2,
    FC=FC,
    FUV=fuv.astype(np.float32),
    wi=o.astype(np.int16),
    ww=w4.astype(np.float32),
    H=np.array(Hn),
    TT=np.array(Tn),
    bn=np.array(bn),
    par=np.array(par),
    hfL=d["hfL"],
    hfR=d["hfR"],
    **{"grid_" + k: v for k, v in gid.items()},
)
print("bones", nb, "verts", len(P2), "faces", len(F2))
