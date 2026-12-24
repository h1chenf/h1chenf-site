"""面纱、披风、腿间布尾：一格一格的布点，按重力、惯性、空气推着走，被身子、腿、手臂和地面挡住（每 tick 细分 8 小步）。

simulate() 从裁缝那套 cloth.py（分支 claude/project-thread-mm1if1）搬来，只删了她的前襟专用的限位；
Cloth 把布点接到这具骨架上：吃一帧全身姿势，算出布骨头的位置和朝向。面纱是蜡做的，比布硬、比布沉；披风硬挺，下摆拖地。
"""
import numpy as np, numba as nb


@nb.njit(cache=True, fastmath=True)
def simulate(p, q, w, tgt0, tgt1, stf, e, el, ew, caps0, caps1, capm, fric, nsub, dt, g, drag, wind, iters, floor):
    """p 现在位置, q 上一小步位置, w 逆质量, tgt 目标形状（跟着头、胸、胯走的静止位置）, stf 往目标形状回多少, e 边, el 长, ew 硬度"""
    n = p.shape[0]
    for s in range(nsub):
        u = (s + 1) / nsub
        for i in range(n):
            t0 = tgt0[i] * (1 - u) + tgt1[i] * u
            if w[i] == 0.0:
                q[i] = p[i]
                p[i] = t0
                continue
            v = p[i] - q[i] - wind * dt
            sp = np.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) / dt
            k = max(0.0, 1.0 - drag[i] * dt * (1.0 + 0.35 * sp))
            q[i] = p[i]
            p[i] = p[i] + v * k + wind * dt
            p[i, 2] -= g * dt * dt
            p[i] += (t0 - p[i]) * stf[i]
        for it in range(iters):
            for c in range(e.shape[0]):
                a, b = e[c, 0], e[c, 1]
                d = p[b] - p[a]
                L = np.sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]) + 1e-9
                ws = w[a] + w[b]
                if ws == 0:
                    continue
                k = ew[c]
                if L < el[c]:
                    k = k * 0.35  # 布可以打皱，不可以拉长
                m = d * ((L - el[c]) / L * k / ws)
                p[a] += m * w[a]
                p[b] -= m * w[b]
            for i in range(n):
                if w[i] == 0:
                    continue
                for c in range(caps0.shape[0]):
                    if not capm[i, c]:
                        continue
                    A = caps0[c, :3] * (1 - u) + caps1[c, :3] * u
                    B = caps0[c, 3:6] * (1 - u) + caps1[c, 3:6] * u
                    r0 = caps1[c, 6]
                    r1 = caps1[c, 7]
                    ab = B - A
                    L2 = ab[0] * ab[0] + ab[1] * ab[1] + ab[2] * ab[2] + 1e-9
                    t = ((p[i, 0] - A[0]) * ab[0] + (p[i, 1] - A[1]) * ab[1] + (p[i, 2] - A[2]) * ab[2]) / L2
                    t = min(1.0, max(0.0, t))
                    cc = A + ab * t
                    dd = p[i] - cc
                    D = np.sqrt(dd[0] * dd[0] + dd[1] * dd[1] + dd[2] * dd[2]) + 1e-9
                    r = r0 + (r1 - r0) * t
                    if D < r:
                        p[i] = cc + dd * (r / D)
                        q[i] += (p[i] - q[i]) * fric
                if p[i, 2] < floor[i]:
                    p[i, 2] = floor[i]
                    q[i, 0] += (p[i, 0] - q[i, 0]) * 0.25
                    q[i, 1] += (p[i, 1] - q[i, 1]) * 0.25
    return p, q


# 每块布：从上往下每一行往静止形状回多少（第一行 1 = 钉住），横向拉得多紧，空气阻力
SPEC = {
    "veil": (
        [1, 1, 0.30, 0.060, 0.024, 0.012, 0.007, 0.004, 0.003],
        [0.9, 0.9, 0.8, 0.7, 0.55, 0.4, 0.25, 0.12, 0.05],
        0.8,
    ),
    "cape_L": (
        [1, 0.40, 0.080, 0.030, 0.014, 0.008, 0.005, 0.003, 0.002],
        [0.8, 0.8, 0.75, 0.7, 0.65, 0.6, 0.5, 0.4, 0.3],
        1.6,
    ),
    "tail_a": ([1, 0.10, 0.04, 0.02, 0.012, 0.008], None, 1.2),
}
SPEC["cape_R"], SPEC["tail_b"] = SPEC["cape_L"], SPEC["tail_a"]


class Cloth:
    def __init__(self, rig):
        self.r = rig
        self.g = {k: rig.grid[k] for k in SPEC}
        self.ids = np.concatenate([g.ravel() for g in self.g.values()])
        self.n = len(self.ids)
        loc = {b: k for k, b in enumerate(self.ids)}
        self.loc = {k: np.vectorize(loc.get)(g) for k, g in self.g.items()}
        self.rest = rig.H[self.ids].copy()
        self.par = rig.par[self.ids].copy()
        self.w = np.ones(self.n)
        self.stf = np.zeros(self.n)
        self.drag = np.ones(self.n)
        self.floor = np.full(self.n, 0.015)
        e, ew, bend = [], [], []

        def add(a, b, k, far=False):
            e.append((a, b))
            ew.append(k)
            bend.append(far)

        for k, (stf, side, drag) in SPEC.items():
            g = self.loc[k]
            a, b = g.shape
            self.drag[g] = drag
            for j in range(a):
                self.stf[g[j]] = stf[j]
                self.w[g[j]] = 0.0 if stf[j] == 1 else 1.0
                for q in range(b):
                    if j + 1 < a:
                        add(g[j, q], g[j + 1, q], 1.0)
                    if j + 2 < a:
                        add(g[j, q], g[j + 2, q], 0.35 if k != "tail_a" else 0.2, True)  # 隔一格也拉着：蜡条和硬披风不爱折
                    if side and q + 1 < b:
                        add(g[j, q], g[j, q + 1], side[j])
                        if j + 1 < a:
                            add(g[j, q], g[j + 1, q + 1], side[j] * 0.35)
                            add(g[j, q + 1], g[j + 1, q], side[j] * 0.35)
        self.e = np.array(e)
        self.el = np.linalg.norm(self.rest[self.e[:, 0]] - self.rest[self.e[:, 1]], axis=1)
        self.ew, self.bend = np.array(ew, float), np.array(bend)
        # 挡布的胶囊：骨头 a 头 → 骨头 b 头，两头粗细，挡哪些布（v 面纱 c 披风 t 布尾）
        C = []
        for s in "LR":
            C += [
                (f"thigh_{s}", f"shin_{s}", 0.140, 0.095, "vct"),
                (f"shin_{s}", f"foot_{s}", 0.100, 0.070, "vct"),
                (f"foot_{s}", f"toe_{s}", 0.070, 0.050, "c"),
                (f"uarm_{s}", f"farm_{s}", 0.085, 0.080, "vc"),
                (f"farm_{s}", f"hand_{s}", 0.075, 0.050, "v"),
            ]
        C += [("hips", "spine", 0.175, 0.150, "vct"), ("spine", "chest", 0.150, 0.180, "vc"), ("chest", "neck", 0.185, 0.110, "vc")]
        self.C = C
        self.capm = np.zeros((self.n, len(C)), bool)
        for k, g in self.loc.items():
            for c, (a_, *_, who) in enumerate(C):
                if k[0] in who:
                    self.capm[g, c] = True
                if k[:4] == "cape" and a_[-2:] == ("_R" if k[-1] == "L" else "_L"):
                    self.capm[g, c] = False  # 左边那片不去碰右腿，免得卡在两腿中间
        # 静止形状里本来就贴在胶囊里的点，胶囊让一点，不然一开始就被顶飞
        self.reset()

    def reset(self):
        self.p = None

    def tgt(self, h, R):
        return h[self.par] + np.einsum("nij,nj->ni", R[self.par], self.rest - self.r.H[self.par])

    def caps(self, h):
        i = self.r.i
        return np.array([[*h[i[a]], *h[i[b]], ra, rb] for a, b, ra, rb, _ in self.C])

    def step(self, h, R, nsub=8, iters=6, g=9.8, drag=1.0, wind=(0.0, 0.0, 0.0), stiff=1.0, dt=1 / 60):
        """stiff 是布有多硬挺：1 = 平常，越小越塌（落败时整片披风垂下来）。"""
        t, c = self.tgt(h, R), self.caps(h)
        if self.p is None:
            self.p, self.q, self.t0, self.c0 = t.copy(), t.copy(), t, c
        self.p, self.q = simulate(
            self.p, self.q, self.w, self.t0, t, self.stf * stiff / (nsub / 4), self.e, self.el, np.where(self.bend, self.ew * stiff * stiff, self.ew),
            self.c0, c, self.capm, 0.25, nsub, dt / nsub, g, self.drag * drag, np.array(wind, float), iters, self.floor,
        )
        self.t0, self.c0 = t, c
        self.write(h, R)

    def write(self, h, R):
        """布点位置 → 布骨头的头和朝向（往下的方向 + 往旁边的方向）"""
        h[self.ids] = self.p
        for k, g in self.loc.items():
            Pn, Pr = self.p[g], self.rest[g]
            a, b = g.shape
            P0 = R[self.par[g[0, 0]]]

            def fr(Q, sidev):
                dn = np.empty_like(Q)
                dn[:-1] = Q[1:] - Q[:-1]
                dn[-1] = dn[-2]
                dn[1:-1] = Q[2:] - Q[:-2]
                if b > 1:
                    ac = np.empty_like(Q)
                    ac[:, 1:-1] = Q[:, 2:] - Q[:, :-2]
                    ac[:, 0] = Q[:, 1] - Q[:, 0]
                    ac[:, -1] = Q[:, -1] - Q[:, -2]
                else:
                    ac = np.repeat(sidev[None, None], a, 0)
                dn = dn / np.maximum(np.linalg.norm(dn, axis=-1, keepdims=True), 1e-9)
                ac = ac - dn * (ac * dn).sum(-1, keepdims=True)
                ac = ac / np.maximum(np.linalg.norm(ac, axis=-1, keepdims=True), 1e-9)
                return np.stack([dn, ac, np.cross(dn, ac)], -1)

            Q = fr(Pn, P0 @ np.array([0, 1.0, 0])) @ np.swapaxes(fr(Pr, np.array([0, 1.0, 0])), -1, -2)
            Q[0] = P0
            R[self.ids[g]] = Q
