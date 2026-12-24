"""第 3 步：给裁缝搭骨架、分权重。输入 weld.npz、label.npy；输出 stage1.npz。

坐标：x 朝前，y 朝左，z 朝上，单位米（她穿着高跟 2.62 米高）。骨头的朝向一律用“相对静止姿势转了多少”来记，
所以静止时每根骨头的旋转就是单位阵，只需要存头的位置。"""

import numpy as np
from scipy import sparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paths import DATA

d = np.load(DATA / "weld.npz")
P = d["P"].astype(float).copy()
F = d["F"]
L = np.load(DATA / "label.npy").astype("U8")
N = len(P)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def sm(u):
    u = np.clip(u, 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------ 骨架
B = []  # 名字, 父, 头, 尾


def bone(n, p, h, t):
    B.append((n, p, np.array(h, float), np.array(t, float)))


bone("root", "", (0.17, 0, 0), (0.17, 0, 0.3))
bone("hips", "root", (0.170, 0, 1.62), (0.195, 0, 1.74))
bone("spine", "hips", (0.195, 0, 1.74), (0.190, 0, 1.92))
bone("chest", "spine", (0.190, 0, 1.92), (0.125, 0, 2.17))
bone("neck", "chest", (0.125, 0, 2.17), (0.150, 0, 2.33))
bone("head", "neck", (0.150, 0, 2.33), (0.170, 0, 2.62))
HF = {}  # 手的坐标系
FING = {
    "idx": [(0.000, 0.118, 0.043), (0.001, 0.175, 0.047), (0.008, 0.218, 0.050), (0.012, 0.264, 0.050)],
    "mid": [(-0.002, 0.122, 0.015), (0.000, 0.180, 0.0145), (0.008, 0.222, 0.0145), (0.014, 0.269, 0.012)],
    "rng": [(0.000, 0.120, -0.010), (0.000, 0.178, -0.011), (0.010, 0.220, -0.0095), (0.015, 0.269, -0.008)],
    "pky": [(0.010, 0.112, -0.034), (0.014, 0.158, -0.041), (0.022, 0.194, -0.048), (0.029, 0.228, -0.054)],
    "thb": [(0.024, 0.030, 0.034), (0.036, 0.068, 0.056), (0.050, 0.103, 0.075), (0.063, 0.129, 0.100)],
}
for s, sg in (("L", 1.0), ("R", -1.0)):
    m = lambda v: (v[0], v[1] * sg, v[2])
    bone("shoulder_" + s, "chest", m((0.130, 0.045, 2.105)), m((0.100, 0.188, 2.110)))
    bone("uarm_" + s, "shoulder_" + s, m((0.100, 0.188, 2.110)), m((0.050, 0.357, 1.845)))
    bone("farm_" + s, "uarm_" + s, m((0.050, 0.357, 1.845)), m((0.078, 0.592, 1.585)))
    bone("hand_" + s, "farm_" + s, m((0.078, 0.592, 1.585)), m((0.072, 0.765, 1.375)))
    bone("thigh_" + s, "hips", m((0.170, 0.112, 1.590)), m((0.190, 0.140, 0.970)))
    bone("shin_" + s, "thigh_" + s, m((0.190, 0.140, 0.970)), m((0.125, 0.206, 0.260)))
    bone("foot_" + s, "shin_" + s, m((0.125, 0.206, 0.260)), m((0.220, 0.222, 0.030)))
    bone("toe_" + s, "foot_" + s, m((0.220, 0.222, 0.030)), m((0.330, 0.235, 0.015)))
    wr = np.array(m((0.078, 0.592, 1.585)))
    tip = np.array(m((0.072, 0.765, 1.375)))
    Y = unit(tip - wr)
    Z = np.array([1.0, 0, 0])
    Z = unit(Z - Y * (Z @ Y))
    X = np.cross(Y, Z)
    HF[s] = (wr, np.stack([X, Y, Z], 1))
    for f, q in FING.items():
        pts = [wr + HF[s][1] @ (np.array(a) * np.array([sg, 1, 1])) for a in q]
        for k in range(3):
            bone(f"{f}{k+1}_{s}", "hand_" + s if k == 0 else f"{f}{k}_{s}", pts[k], pts[k + 1])
bn = [b[0] for b in B]
bi = {n: k for k, n in enumerate(bn)}
H = np.array([b[2] for b in B])
TT = np.array([b[3] for b in B])
# ------------------------------------------------------------ 去掉两只手上多出来的那根“第六指”（从无名指背上岔出来的一小截）
for s, sg in (("L", 1.0), ("R", -1.0)):
    wr, A = HF[s]
    Q = (P - wr) @ A
    Q[:, 0] *= sg
    m = (
        (L == "arm_" + s)
        & (Q[:, 1] > 0.186)
        & (Q[:, 1] < 0.245)
        & (Q[:, 0] < np.interp(Q[:, 1], [0.186, 0.200, 0.212, 0.245], [-0.0135, -0.0105, -0.006, -0.004]))
        & (np.abs(Q[:, 2] + 0.017) < 0.016)
    )
    print("extra finger", s, m.sum())
    Q[m, 0] = np.interp(Q[m, 1], [0.186, 0.245], [-0.010, -0.004]) * 0.4
    Q[m, 1] = 0.19 + (Q[m, 1] - 0.186) * 0.15
    Q[m, 2] = -0.011 + (Q[m, 2] + 0.018) * 0.3
    Q[:, 0] *= sg
    P[m] = (Q[m]) @ A.T + wr
# ------------------------------------------------------------ 权重
nb = len(B)
W = np.zeros((N, nb))


def chain(p, pts, width):
    """一串关节 pts[0..n]，中间关节处按角平分面过渡；返回每段的权重 (N, n)"""
    pts = [np.asarray(q, float) for q in pts]
    n = len(pts) - 1
    t = np.ones((len(p), n + 1))
    t[:, n] = 0
    for k in range(1, n):
        nn = unit(unit(pts[k] - pts[k - 1]) + unit(pts[k + 1] - pts[k]))
        t[:, k] = sm(((p - pts[k]) @ nn + width[k - 1]) / (2 * width[k - 1]))
    out = np.zeros((len(p), n))
    acc = np.ones(len(p))
    for k in range(n):
        out[:, k] = acc * (1 - t[:, k + 1] if k < n - 1 else 1)
        acc = acc * t[:, k + 1]
    return out


x, y, z = P.T
isL = lambda n: (L == n)
torso = isL("torso") | isL("head")
# 身子中轴
ax = [H[bi["root"]] + [0, 0, 1.0], H[bi["spine"]], H[bi["chest"]], H[bi["neck"]], H[bi["head"]], [0.17, 0, 2.62]]
ax = [np.array([0.17, 0, 1.40])] + [np.array(a) for a in ax[1:]]
wT = chain(P, ax, [0.075, 0.085, 0.045, 0.035])  # hips spine chest neck head
idx = [bi[n] for n in ("hips", "spine", "chest", "neck", "head")]
W[torso] = 0
for k, b in enumerate(idx):
    W[torso, b] = wT[torso, k]
hd = isL("head") & (z > 2.33)
W[hd] = 0
W[hd, bi["head"]] = 1
# 手臂和肩
for s, sg in (("L", 1.0), ("R", -1.0)):
    S = H[bi["uarm_" + s]]
    E = H[bi["farm_" + s]]
    Wr = H[bi["hand_" + s]]
    Tip = TT[bi["hand_" + s]]
    arm = isL("arm_" + s)
    wa = chain(P, [S - (E - S) * 0.5, E, Wr, Tip], [0.050, 0.028])
    dirn = unit(0.45 * unit(E - S) + 0.55 * np.array([0, sg, 0]))
    dd = (P - S) @ dirn
    t = sm((dd + 0.055) / 0.115)
    side = y * sg > 0.06
    low = sm((z - 1.93) / 0.13)
    ta = np.where(arm, np.maximum(t, sm((dd + 0.075) / 0.10)), t * low) * side
    tors = torso & (ta > 0) & (z > 1.90)
    ts = (1 - ta) * sm((y * sg - 0.045) / 0.11) * sm((z - 1.96) / 0.12) * sm((2.30 - z) / 0.08) * 0.75
    for sel, isarm in ((tors, False), (arm, True)):
        base = W[sel].copy() if not isarm else np.zeros((sel.sum(), nb))
        if isarm:
            base[:, bi["chest"]] = 1
        w = base * (1 - ta[sel] - ts[sel])[:, None]
        w[:, bi["shoulder_" + s]] += ts[sel]
        for k, b in enumerate(("uarm_", "farm_", "hand_")):
            w[:, bi[b + s]] += ta[sel] * wa[sel, k]
        W[sel] = w
    # 手指
    wr, A = HF[s]
    Q = (P - wr) @ A
    Q[:, 0] *= sg
    hsel = arm & (Q[:, 1] > 0.015)
    Qi = Q[hsel]
    dist = []
    ws = []
    for f, q in FING.items():
        q = np.array(q)
        best = np.full(len(Qi), 9.0)
        for a, b in zip(q[:-1], q[1:]):
            ab = b - a
            u = np.clip((Qi - a) @ ab / (ab @ ab), 0, 1)
            best = np.minimum(best, np.linalg.norm(Qi - a - ab * u[:, None], axis=1))
        dist.append(best)
        root = q[0] - (q[1] - q[0]) * 1.0
        wd = [0.016, 0.010, 0.009] if f != "thb" else [0.020, 0.012, 0.010]
        ws.append(chain(Qi, [root, q[0], q[1], q[2], q[3]], wd))
    D = np.stack(dist, 1)
    thumbzone = (D[:, 4] < 0.030) & (Qi[:, 2] > 0.030) & (D[:, 4] < D[:, :4].min(1) + 0.004)
    who = np.where(thumbzone, 4, np.argmin(D[:, :4], 1))
    names = list(FING)
    hw = W[hsel][:, bi["hand_" + s]].copy()
    new = W[hsel].copy()
    new[:, bi["hand_" + s]] = 0
    for k, f in enumerate(names):
        mk = who == k
        if k == 4:
            palmfade = sm((0.034 - D[:, 4]) / 0.014)
        else:
            palmfade = np.ones(len(Qi))
        new[mk, bi["hand_" + s]] += hw[mk] * (1 - (1 - ws[k][mk, 0]) * palmfade[mk])
        for j in range(3):
            new[mk, bi[f"{f}{j+1}_{s}"]] += hw[mk] * ws[k][mk, j + 1] * palmfade[mk]
    W[hsel] = new
# 腿
leg = isL("leg")
wl = np.zeros((leg.sum(), nb))
pl = P[leg]
thA = sm((1.665 - pl[:, 2]) / 0.20)  # 胯到大腿
sideL = sm((pl[:, 1] + 0.030) / 0.060)
sideL = np.where(pl[:, 2] < 1.47, (pl[:, 1] > 0).astype(float), sideL)
wl[:, bi["hips"]] = 1 - thA
for s, sg, sw in (("L", 1.0, sideL), ("R", -1.0, 1 - sideL)):
    Hh, K, An, Ba, To = [H[bi[n + s]] for n in ("thigh_", "shin_", "foot_", "toe_")] + [TT[bi["toe_" + s]]]
    up = Hh + (Hh - K) * 0.5
    c = chain(pl, [up, K, An, Ba, To], [0.075, 0.045, 0.022])
    # 靴筒以下整块跟脚走，鞋跟不许跟着脚尖
    toe = sm((pl[:, 0] - (Ba[0] - 0.018)) / 0.045) * (pl[:, 2] < 0.14)
    ft = c[:, 2] + c[:, 3]
    for n, v in (("thigh_", c[:, 0]), ("shin_", c[:, 1]), ("foot_", ft * (1 - toe)), ("toe_", ft * toe)):
        wl[:, bi[n + s]] += thA * sw * v
W[leg] = wl


# ------------------------------------------------------------ 在同一块表面上把权重揉匀
def smooth(sel, it, lam=0.6):
    f = F[sel[F].all(1)]
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    M = sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(N, N)).tocsr()
    M.data[:] = 1
    dg = np.maximum(np.asarray(M.sum(1)).ravel(), 1)
    M = sparse.diags(1 / dg) @ M
    keep = np.asarray((M.sum(1) > 0)).ravel() & sel
    w = W.copy()
    for _ in range(it):
        w2 = M @ w
        w[keep] = w[keep] * (1 - lam) + w2[keep] * lam
    return w


body = torso | isL("arm_L") | isL("arm_R") | leg
hands = np.zeros(N, bool)
for s in "LR":
    wr, A = HF[s]
    hands |= isL("arm_" + s) & (((P - wr) @ A)[:, 1] > -0.01)
W = np.where((body & ~hands)[:, None], smooth(body, 14), W)
W = np.where(hands[:, None], smooth(isL("arm_L") | isL("arm_R"), 2), W)
np.savez(
    DATA / "stage1.npz",
    P=P,
    F=F,
    L=L,
    W=W,
    H=H,
    TT=TT,
    bn=np.array(bn),
    par=np.array([bi[b[1]] if b[1] else -1 for b in B]),
    hfL=HF["L"][1],
    hfR=HF["R"][1],
)
s = W[body].sum(1)
print("body verts", body.sum(), "sum range", s.min(), s.max(), "bones", nb)
