"""下摆、前襟、头发：一格一格的布，按重力、惯性、空气推着走，被腿、身子和地面挡住（每 tick 细分 8 小步）。

simulate() 是算布的那一步；Cloth 把布点接到骨架上：吃一帧全身姿势，算出布骨头的位置和朝向。
"""

import numpy as np, numba as nb


@nb.njit(cache=True, fastmath=True)
def simulate(
    p, q, w, tgt0, tgt1, stf, e, el, ew, caps0, caps1, capm, fric, nsub, dt, g, drag, wind, iters, floor, lat, lv0, lv1
):
    """p 现在位置, q 上一小步位置, w 逆质量, tgt 目标形状（跟着胯走的静止位置）, stf 往目标形状回多少, e 边, el 长, ew 硬度, wind 每个点另外受的风（加速度）, lat 往两边最多偏多少（0 不管）, lv 胯的左右方向"""
    n = p.shape[0]
    for s in range(nsub):
        u = (s + 1) / nsub
        lv = lv0 * (1 - u) + lv1 * u
        for i in range(n):
            t0 = tgt0[i] * (1 - u) + tgt1[i] * u
            if w[i] == 0.0:
                q[i] = p[i]
                p[i] = t0
                continue
            v = p[i] - q[i]
            sp = np.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) / dt
            k = max(0.0, 1.0 - drag * dt * (1.0 + 0.35 * sp))
            q[i] = p[i]
            p[i] = p[i] + v * k
            p[i, 2] -= g * dt * dt
            p[i] += wind[i] * dt * dt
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
                if lat[i] > 0:  # 前襟窄，不许甩到腿外侧去
                    dv = p[i] - (tgt0[i] * (1 - u) + tgt1[i] * u)
                    sl = dv[0] * lv[0] + dv[1] * lv[1] + dv[2] * lv[2]
                    if sl > lat[i]:
                        p[i] -= lv * (sl - lat[i])
                    elif sl < -lat[i]:
                        p[i] -= lv * (sl + lat[i])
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


class Cloth:
    SKULL = np.array([[0.010, 0, 0.100], [0.030, 0, 0.150]])      # 脑袋那颗球，从头这根骨头量起

    def __init__(self, rig, silk=0.0):
        """silk：0 = 挺括的料子，老往原来的形状弹；1 = 丝绸，下半截随它去，人一走就往后飘，停下来还要再荡一会儿。"""
        self.r = rig
        H = rig.H
        i = rig.i
        self.g = {k: rig.grid[k] for k in ("skL", "skR", "tg", "hr")}
        ids = np.concatenate([g.ravel() for g in self.g.values()])
        self.ids = ids
        self.n = len(ids)
        loc = {b: k for k, b in enumerate(ids)}
        self.loc = {k: np.vectorize(loc.get)(g) for k, g in self.g.items()}
        self.rest = H[ids].copy()
        self.par = np.array([i["hips"]] * self.n)
        hr = self.loc["hr"].ravel()
        self.par[hr] = i["head"]
        self.w = np.ones(self.n)
        self.stf = np.zeros(self.n)
        self.floor = np.full(self.n, 0.02)
        self.lat = np.zeros(self.n)
        E = []
        K = []

        def add(a, b, k):
            E.append((a, b))
            K.append(k)

        for k in ("skL", "skR"):
            g = self.loc[k]
            a, b = g.shape
            self.w[g[0]] = 0
            for j in range(a):
                self.stf[g[j]] = [1, 0.10, 0.035, 0.014, 0.006, 0.003, 0.002, 0.0015][j]
                self.w[g[j]] = 0 if j == 0 else 1.0
                for q in range(b):
                    if j + 1 < a:
                        add(g[j, q], g[j + 1, q], 1.0)
                    if j + 2 < a:
                        add(g[j, q], g[j + 2, q], 0.10)
                    if q + 1 < b:
                        add(g[j, q], g[j, q + 1], 0.75 if j < 5 else 0.30)
                    if q + 2 < b:
                        add(g[j, q], g[j, q + 2], 0.10)
                    if q + 1 < b and j + 1 < a:
                        add(g[j, q], g[j + 1, q + 1], 0.25)
                        add(g[j, q + 1], g[j + 1, q], 0.25)
        for j in range(3):
            add(self.loc["skL"][j, 4], self.loc["skR"][j, 4], 0.6)
        g = self.loc["tg"][:, 0]
        for j in range(len(g)):
            self.stf[g[j]] = [1, 0.05, 0.02, 0.01, 0.006][j]
            self.w[g[j]] = 0 if j == 0 else 1
            self.lat[g[j]] = [0, 0.03, 0.06, 0.10, 0.14][j]
            if j + 1 < len(g):
                add(g[j], g[j + 1], 1.0)
            if j + 2 < len(g):
                add(g[j], g[j + 2], 0.15)
        g = self.loc["hr"]
        a, b = g.shape
        for j in range(a):
            self.stf[g[j]] = [1, 0.16, 0.045, 0.018, 0.009, 0.006][j]
            self.w[g[j]] = 0 if j == 0 else 1
            for q in range(b):
                if j + 1 < a:
                    add(g[j, q], g[j + 1, q], 1.0)
                if j + 2 < a:
                    add(g[j, q], g[j + 2, q], 0.12)
                if q + 1 < b:
                    add(g[j, q], g[j, q + 1], 0.35)
                if q + 1 < b and j + 1 < a:
                    add(g[j, q], g[j + 1, q + 1], 0.10)
                    add(g[j, q + 1], g[j + 1, q], 0.10)
        self.e = np.array(E)
        self.el = np.linalg.norm(self.rest[self.e[:, 0]] - self.rest[self.e[:, 1]], axis=1)
        self.ew = np.array(K, float)
        # 挡布的胶囊：骨头 a 头 → 骨头 b 头，两头粗细
        C = [
            ("thigh_L", "shin_L", 0.128, 0.088, "S"),
            ("shin_L", "foot_L", 0.090, 0.070, "S"),
            ("foot_L", "toe_L", 0.070, 0.050, "S"),
            ("thigh_R", "shin_R", 0.128, 0.088, "S"),
            ("shin_R", "foot_R", 0.090, 0.070, "S"),
            ("foot_R", "toe_R", 0.070, 0.050, "S"),
            ("hips", "spine", 0.150, 0.125, "S"),
            ("spine", "chest", 0.115, 0.125, "H"),
            ("chest", "neck", 0.130, 0.085, "H"),
            ("uarm_L", "farm_L", 0.075, 0.055, "H"),
            ("uarm_R", "farm_R", 0.075, 0.055, "H"),
            ("shoulder_L", "uarm_L", 0.09, 0.09, "H"),
            ("shoulder_R", "uarm_R", 0.09, 0.09, "H"),
            ("hips", "spine", 0.17, 0.13, "H"),
        ]
        self.C = C
        self.capm = np.zeros((self.n, len(C)), bool)
        hrset = np.zeros(self.n, bool)
        hrset[hr] = True
        for c, (a_, b_, _, _, k) in enumerate(C):
            self.capm[:, c] = hrset if k == "H" else ~hrset
        self.capm = np.column_stack([self.capm, hrset])      # 最后一个是脑袋：低头时头发翻过来，要搭在头上，别穿进去
        for k, sd in (("skL", "R"), ("skR", "L")):  # 这半边裙子的外侧两列不去碰另一条腿（免得卡在两腿中间）
            g = self.loc[k][:, :2].ravel()
            for c, (a_, *_) in enumerate(C):
                if a_[-2:] == "_" + sd and a_[0] in "tsf":
                    self.capm[g, c] = False
        self.sail = np.zeros((self.n, 1))
        self.wave = np.zeros((self.n, 1))  # 浪走到哪一排、哪一列
        if silk:
            for k, a_ in (("skL", 9.0), ("skR", 9.0), ("tg", 5.0), ("hr", 6.0)):
                g = self.loc[k]
                for j in range(len(g)):
                    self.sail[g[j]] = a_ * silk * (j / (len(g) - 1)) ** 1.5
                    self.wave[g[j], 0] = 0.75 * j + 0.55 * np.arange(len(g[j])) + (1.9 if k == "skR" else 0.0)
                    if j > 1 and k != "tg":
                        self.stf[g[j]] *= 0.12 ** (silk * min(1.0, (j - 1) / 3))
        self.reset()

    def reset(self):
        self.p = None
        self.v = np.zeros(3)      # 胯走多快（米每秒，揉过的）
        self.k, self.w0 = 0, 0.0  # w0 = 转多快（弧度每秒，揉过的）

    def tgt(self, h, R):
        return h[self.par] + np.einsum("nij,nj->ni", R[self.par], self.rest - self.r.H[self.par])

    def caps(self, h, R):
        i = self.r.i
        k = i["head"]
        skull = [*(h[k] + R[k] @ self.SKULL[0]), *(h[k] + R[k] @ self.SKULL[1]), 0.158, 0.158]
        return np.array([[*h[i[a]], *h[i[b]], ra, rb] for a, b, ra, rb, _ in self.C] + [skull])

    def fall(self, R):
        """头发往原来的形状回多少。形状是站直时垂着的样子：头正着才照它来，头一低就松开，让它自己往下掉，不然会跟着头翻过去、朝天立着。"""
        k = np.clip((R[self.r.i["head"]][2, 2] - 0.35) / 0.5, 0, 1)
        s = self.stf.copy()
        s[self.loc["hr"][1:]] *= k * k * (3 - 2 * k)
        return s

    def step(self, h, R, nsub=8, iters=6, g=9.8, drag=1.1, dt=1 / 60, wind=None):
        t = self.tgt(h, R)
        c = self.caps(h, R)
        lv = R[self.r.i["hips"]] @ np.array([0, 1.0, 0])
        if self.p is None:
            self.p = t.copy()
            self.q = t.copy()
            self.t0 = t
            self.h0, self.y0 = h[0].copy(), R[self.r.i["hips"]][:, 0].copy()
            self.c0 = c
            self.lv0 = lv
        stf = self.fall(R) / (nsub / 4)
        if wind is None and self.sail.any():
            self.v += ((h[0] - self.h0) / dt - self.v) * 0.25
            wind = -self.sail * self.v
            self.k += 1      # 风里还要一浪一浪地抖，不然匀着滑的时候像冻住了
            a = 0.105 * self.k * 2 * np.pi * np.array([0.52, 0.81]) - self.wave * [1.0, 1.7]
            y = R[self.r.i["hips"]][:, 0]      # 转得越快，裙摆张得越开，像一朵花
            w = (y[0] * self.y0[1] - y[1] * self.y0[0]) / dt
            self.w0 += (w - self.w0) * 0.3
            out = (self.p - h[0]) * [1, 1, 0]
            wind += out * (self.sail / 9.0) * min(3.0 * self.w0**2, 40.0)
            wind += np.linalg.norm(self.v) * self.sail * (np.sin(a[:, :1]) * [0.0, 0.42, 0.0] + np.sin(a[:, 1:]) * [0.0, 0.10, 0.30])
        self.p, self.q = simulate(
            self.p,
            self.q,
            self.w,
            self.t0,
            t,
            stf,
            self.e,
            self.el,
            self.ew,
            self.c0,
            c,
            self.capm,
            0.25,
            nsub,
            dt / nsub,
            g,
            drag,
            np.zeros((self.n, 3)) if wind is None else wind,
            iters,
            self.floor,
            self.lat,
            self.lv0,
            lv,
        )
        self.t0, self.c0, self.lv0, self.h0, self.y0 = t, c, lv, h[0].copy(), R[self.r.i["hips"]][:, 0].copy()
        self.write(h, R)

    def write(self, h, R):
        """布点位置 → 布骨头的头和朝向（往下的方向 + 往旁边的方向）"""
        h[self.ids] = self.p
        for k, g in self.loc.items():
            Pn = self.p[g]
            Pr = self.rest[g]
            a, b = g.shape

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
                dn = dn / np.linalg.norm(dn, axis=-1, keepdims=True)
                ac = ac - dn * (ac * dn).sum(-1, keepdims=True)
                ac = ac / np.maximum(np.linalg.norm(ac, axis=-1, keepdims=True), 1e-9)
                return np.stack([dn, ac, np.cross(dn, ac)], -1)

            B1 = fr(Pn, R[self.r.i["hips"]] @ np.array([0, 1.0, 0]))
            B0 = fr(Pr, np.array([0, 1.0, 0]))
            Q = B1 @ np.swapaxes(B0, -1, -2)
            Q[0] = R[self.par[g[0, 0]]]
            R[self.ids[g]] = Q
