"""十四件没头的裙子：人台是雕的，布是一片片裁好、收在腰上、自己垂下来的。
脖子断口做成烧剩的蜡烛头，吊着它的线就是灯芯。越往后的越小、越素：是她小时候的。
局部坐标：米，脖子断口在原点，脸朝 -Y。用法：dress.py [A B C ...]（不给名字就全做，四个一起跑）"""
import os, sys, time, math, subprocess, numpy as np
from scipy.spatial import cKDTree
import kit as k, sdfkit as sk
from kit import M, A, ss, noise1, rng, unit, curve, tube, lathe, sweep, circle, rect
# ---------- 人台 ----------
GROWN = A((0, .6, .6, 1.0), (-.6, 5.0, 5.2, 1.0), (-2.2, 5.9, 6.1, 1.0), (-7, 5.6, 5.9, 1.2), (-12, 6.8, 6.6, 1.6), (-16, 12.2, 7.4, 1.8), (-20, 18.4, 8.6, 1.6), (-26, 19.8, 10.2, .9), (-33, 19.0, 11.4, .2), (-41, 18.0, 11.6, 0), (-50, 15.6, 10.6, .1), (-60, 13.1, 9.5, .4), (-68, 12.5, 9.3, .6), (-76, 15.4, 11.4, .8), (-86, 19.8, 14.0, 1.0), (-97, 21.6, 15.2, 1.0), (-106, 19.5, 14.0, 1.0), (-112, 13.0, 9.5, 1.0), (-115, 2.0, 2.0, 1.0))
CHILD = A((0, .6, .6, 1.0), (-.6, 5.6, 5.6, 1.0), (-2.2, 6.6, 6.6, 1.0), (-7, 6.4, 6.6, 1.1), (-12, 7.6, 7.2, 1.3), (-16, 12.0, 8.4, 1.4), (-20, 17.0, 9.6, 1.2), (-26, 18.4, 11.0, .6), (-33, 17.8, 11.8, .1), (-41, 17.0, 12.0, -.3), (-50, 16.2, 12.2, -.7), (-60, 15.6, 12.4, -.8), (-68, 15.4, 12.2, -.6), (-76, 16.4, 12.8, .0), (-86, 18.2, 13.8, .6), (-97, 18.8, 14.0, 1.0), (-106, 17.0, 12.6, 1.0), (-112, 11.0, 8.5, 1.0), (-115, 2.0, 2.0, 1.0))
def torso(age=1.0):
    """人台的隐式体（厘米）。age 0 小孩，1 大人。"""
    F = sk.Field(); K = CHILD + (GROWN - CHILD) * age; z = np.unique(np.r_[np.linspace(-115, 0, 70), -.6, -2.2]); B = k.lerpk(z, [(r[0], tuple(r[1:])) for r in K]); F.chain(np.c_[0 * z, B[:, 2], z], B[:, 0], B[:, 1], side=(1, 0, 0), k=1)
    sx = 18.4 * age + 16.6 * (1 - age)
    for s in (-1, 1):
        F.ellipsoid((s * (sx - 1.0), 1.4, -25.4), (4.5, 6.4, 6.9), side=(1, 0, 0), k=5.5)
        if age > .45: q = (age - .45) / .55; F.ellipsoid((s * 8.3, -7.4 - 1.6 * q, -36.5), (7.4, 5.4 * q + 1.5, 7.6), side=(1, 0, 0), k=4.2); F.ellipsoid((s * 8.6, -9.2 - 1.5 * q, -39.2), (5.4, 3.6 * q + 1.0, 4.6), side=(1, 0, 0), k=3.0)
        F.ellipsoid((s * 8.5, 9.0, -30), (6.0, 2.6, 8.5), side=(1, 0, 0), k=4)                                      # 肩胛
        if age > .45: F.ellipsoid((s * 9.0, 9.5, -97), (8.5, 7.0, 9.5), side=(1, 0, 0), k=5)
    F.chain(A((0, 14.8, -22), (0, 13.9, -34), (0, 12.2, -50), (0, 11.4, -64)), A(.9, 1.1, 1.2, .9), A(1.0, 1.4, 1.6, 1.0), side=(1, 0, 0), k=3.0, sub=True); return F
def front(F, xz, off=0.0, back=False):
    """正面（或背面）看过去的一条线，贴到人台表面上。"""
    xz = np.asarray(xz, float); s = 1 if back else -1; P = np.c_[xz[:, 0], np.full(len(xz), 60.0 * s), xz[:, 1]]; t = F.trace(P, (0, -s, 0)); return P + np.c_[0 * t, -s * (t - off), 0 * t]
def hole(F, s, age):
    """袖笼：中心、朝外的方向、两根轴（厘米）。"""
    n = unit(A(s * 1.0, -.04, -.10)); e1 = unit(np.cross(n, [0, 0, 1])) * s; e2 = np.cross(n, e1) * -1; e2 = e2 * np.sign(e2[2]); c = A(s * 14, 1.2, -26.4); a = np.arange(24) * 2 * np.pi / 24; rx, rz = 5.6, 7.6
    P = c + e1 * (rx * np.cos(a))[:, None] + e2 * (rz * np.sin(a))[:, None]; t = F.trace(P + n * 60, -n); d = np.where(t < 80, 60 - t, 0); return c + n * (np.percentile(d, 70) + .5), n, e1, e2, rx, rz
def wrist(F, s, age): c, n, *_ = hole(F, s, age); d1 = unit(n * .16 + [0, -.05, -1]); d2 = unit(n * -.02 + [0, -.16, -1]); return (c + n * 2.2 + d1 * 31 + d2 * 27) / 100      # 木手腕在哪（米）
def rigid(age, arms=(), glove=None, h=1.1, collar=False, neck='v', seed=0, seams=True, belt=None, straps=()):
    """人台、缝线、袖笼、木胳膊、脖子上的蜡。返回 {材质: M}（米）。"""
    F = torso(age); g = rng(seed); P = {n: M() for n in ('人台', '滚边', '暗处', '蜡', '木', '黑布', '芯', '白布', '灰布')}; V, Q = F.mesh(h=h); P['人台'].add(V / 100, Q); cm = lambda m: M().put(m, lambda V: np.asarray(V) / 100)
    if seams:
        L = [(A((0, -31.5 if neck == 'v' else -23.6 if neck == 'round' else -13), (0, -46), (0, -68.5)), 0, .27)]; bx = 8.6 if age > .45 else 7.2
        for s in (-1, 1): L += [(A((s * 11.5, -17), (s * 10.6, -27), (s * bx, -38), (s * 7.6, -50), (s * 5.6, -68.5)), 0, .27), (A((s * 13, -18.5), (s * 10.5, -32), (s * 7.4, -50), (s * 5.0, -68.5)), 1, .27)]
        L += [(A((0, -11.5), (0, -40), (0, -68.5)), 1, .27)]
        if neck == 'v': L += [(A((-9.4, -14.8), (-7.0, -21), (-3.2, -27.5), (0, -31.5), (3.2, -27.5), (7.0, -21), (9.4, -14.8)), 0, .48)]
        elif neck == 'round': L += [(A((-9.8, -15.2), (-7.6, -19.6), (-4.0, -22.6), (0, -23.6), (4.0, -22.6), (7.6, -19.6), (9.8, -15.2)), 0, .48)]
        for xz, b, r in L: C = front(F, curve(xz, 30), .06, b); P['滚边'].put(cm(tube(C, r * (1 if h < 1.5 else 1.5), 6, up=(1, .2, .1))))
    if belt: a = np.arange(13)[:-1] * 2 * np.pi / 12; P[belt].put(sash(F, np.c_[13 * np.cos(a), 10 * np.sin(a), -69.6 + .8 * np.sin(a + 1)], 6.2, 4, .8, 3.0, 84, 17, closed=True))
    for pts, w, mat in straps: P[mat].put(sash(F, pts, w if np.isscalar(w) else np.interp(np.linspace(0, 1, 70), np.linspace(0, 1, len(w)), w), 4, .85, .5, 70, 17))
    if collar: a = np.arange(28) * 2 * np.pi / 28; [P['人台' if z < -1 else '滚边'].put(cm(tube(np.c_[r * np.cos(a), 1.1 + r * 1.03 * np.sin(a), 0 * a + z], q, 8, closed=True))) for z, r, q in ((-10.5, 7.2, .7), (-8.6, 6.75, .7), (-6.8, 6.55, .65), (-5.0, 6.55, .6), (-3.4, 6.6, .75))]
    for s in (-1, 1):
        c, n, e1, e2, rx, rz = hole(F, s, age); a = np.arange(28) * 2 * np.pi / 28; E = lambda q, d: c + n * d + e1 * (rx * q * np.cos(a))[:, None] + e2 * (rz * q * np.sin(a))[:, None]
        P['滚边'].put(cm(tube(E(1.0, .0), .62, 8, up=n, closed=True))); W = np.vstack([E(1.02, -.2), E(1.0, -4.5)]); i = np.arange(28); j = (i + 1) % 28; P['人台'].put(cm(M().add(W, np.stack([i, j, j + 28, i + 28], 1)))); P['暗处'].put(cm(M().add(np.vstack([E(.97, -.5), c - n * .5]), np.stack([i, j, 0 * i + 28], 1))))
        if s in arms:                                                                                                  # 细木胳膊：球、杆、球、杆
            p0 = c + n * 2.2; d1 = unit(n * .16 + [0, -.05, -1]); p1 = p0 + d1 * 31; d2 = unit(n * -.02 + [0, -.16, -1]); p2 = p1 + d2 * 27
            for p, r in ((p0, 3.5), (p1, 1.9), (p2, 1.35)): P['木'].put(cm(M().put(lathe([(r * math.cos(t), r * math.sin(t)) for t in np.linspace(-1.5, 1.5, 9)], 14), k.move(p))))
            for u, v, r0, r1 in ((p0, p1, 1.35, 1.0), (p1, p2, 1.05, .75)): q = np.linspace(0, 1, 7); P['木'].put(cm(tube(u + (v - u) * q[:, None], (r0 + (r1 - r0) * q) * (1 + .22 * np.sin(q * np.pi)), 10)))
            P['木'].put(cm(tube([p2, p2 + d2 * 5.0], [.6, .35], 8)))
    if glove is not None:                                                                                              # 袖口里垂着一只黑手套
        s, wr = glove; f = sk.Field(); p = A(*wr) * 100; f.chain(p + A((0, 0, 7), (0, 0, 0), (.3 * s, -.6, -5), (.4 * s, -1.0, -9.5)), A(2.3, 2.5, 3.2, 3.5), A(1.9, 1.8, 1.7, 1.5), side=(0, 1, 0), k=.8)
        for j, (y, L) in enumerate(((-2.5, 8.6), (-.8, 9.8), (.9, 9.4), (2.4, 7.6))): f.chain(p + curve(A((.4 * s, y - 1.0, -9), (.7 * s, y * 1.1 - 1.4, -9 - L * .5), (.1 * s, y * 1.05 - 1.2, -9 - L)), 8), np.linspace(.95, .55, 8), k=.7)
        f.chain(p + curve(A((.3 * s, -2.8, -4), (.5 * s, -4.9, -7.5), (.2 * s, -5.4, -11.5)), 8), np.linspace(1.1, .62, 8), k=.8); V, Q = f.mesh(h=.5); P['黑布'].add(V / 100, Q)
    # 脖子断口：烧剩的蜡烛头。一圈高低不平的蜡沿，中间凹下去，立着一截黑芯；蜡顺着脖子和肩淌下来
    a = np.linspace(0, 2 * np.pi, 41); lip = -.55 + .75 * noise1(a * 1.3, seed) * np.sin(a / 2) ** .5; Rn = 5.35 + .35 * noise1(a * 2.1, seed + 4) * np.sin(a / 2) ** .5; ring = np.c_[Rn * np.cos(a), .9 + Rn * 1.03 * np.sin(a), lip]
    ch = [(ring, .82 + .22 * noise1(a * 2.2, seed + 2) * np.sin(a / 2), None, None), (A((0, .9, -9.5), (0, .9, -6), (0, .9, -3.0), (0, .9, -1.9), (0, .9, -1.7)), A(6.1, 5.95, 5.7, 4.6, 1.2), A(6.3, 6.15, 5.9, 4.8, 1.2), A(1, 0, 0)), (A((.1, .9, -1.7), (.25, .85, -1.0), (.35, .8, .3)), A(1.5, .85, .5), None, None)]
    for i in range(9):
        t = 2 * math.pi * (i + g.uniform(-.3, .3)) / 9; L = g.uniform(4, 9) if i % 2 else g.uniform(11, 25); u = np.linspace(0, 1, 15); r = 6.6 + 9 * ss(.40, 1, u * L / 24); C = F.stick(np.c_[r * np.cos(t + .15 * noise1(u * 2, i)), .9 + r * np.sin(t + .15 * noise1(u * 2, i)), -.8 - L * u], .30); w = g.uniform(.55, .95); R = w * (1 - .55 * ss(0, .8, u)); R[-2:] = w * .62; ch.append((C, R, None, None))
    f = sk.Field()
    for C, r, r2, sd in ch: f.chain(C, r, r2, side=sd, k=1.1)
    V, Q = f.mesh(h=.5 if h < 1.5 else .9); P['蜡'].add(V / 100, Q); C = curve(A((.35, .8, -.6), (.5, .7, 2), (.75, .5, 5.5), (.1, .9, 14), (0, 1, 30)), 18); P['芯'].put(cm(tube(C, np.r_[.62, .66, .60, np.full(15, .40)], 7)))
    return P, F
def flares(z): return np.clip((np.asarray(z) - .21) / .72, 0, 1) ** 1.15 + .10 * np.clip(np.asarray(z) - .93, 0, 1)
def sdf_grid(F, h=.018, flare=.14, zend=-2.0):
    """布碰的身子：人台，胯以下再加一只看不见的裙撑，胯到膝撑开，再往下直落。"""
    F = F.copy(); z = np.linspace(-90, zend * 100, 18); u = flares(-z / 100 - .69); F.chain(np.c_[0 * z, 0 * z + .6, z], 19.5 + 100 * flare * u, 14.2 + 100 * flare * .85 * u, side=(1, 0, 0), k=3)
    lo, hi = A(-.23 - flare * 1.12 - .10, -.17 - flare * 1.12 - .10, zend - .08), A(.23 + flare * 1.12 + .10, .17 + flare * 1.12 + .12, .06); n = np.ceil((hi - lo) / h).astype(int) + 1; G = [lo[a] + np.arange(n[a]) * h for a in range(3)]; P = np.stack(np.meshgrid(*G, indexing='ij'), -1); D = F.eval(P.reshape(-1, 3) * 100, 40).reshape(n) / 100; return np.transpose(D, (2, 1, 0)).copy(), lo, h
def sash(F, pts, w, folds=3, amp=1.0, off=.5, n=44, m=15, back=None, closed=False):
    """贴着身子的一条褶带。pts: 厘米，大概的走向，会自己吸到表面。"""
    C = curve(pts, n, closed=closed); C = F.stick(C, off); T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0) if closed else np.gradient(C, axis=0)); N = F.grad(C); S = np.cross(N, T); w = np.broadcast_to(w, (n,)); s = np.linspace(-1, 1, m); G = np.zeros((n, m, 3)); t = np.linspace(0, 1, n)
    for j, q in enumerate(s): P = F.stick(C + S * (q * w / 2)[:, None], off); Nn = F.grad(P); wob = .5 * noise1(t * 3.2 + (0 if not closed else 0), int(j / m * folds)); G[:, j] = P + Nn * ((amp * abs(math.sin((q + 1) / 2 * math.pi * folds)) ** .7 * (1 + .3 * wob * (0 if closed else 1))) * np.ones(n) - (.45 if abs(q) > .99 else 0))[:, None]
    if closed: G = np.concatenate([G, G[:1]])
    return M().put(k.grid(G), lambda V: np.asarray(V) / 100)
# ---------- 布 ----------
rp = lambda th, a, b, z: np.stack([a * np.sin(th), .006 - b * np.cos(th), z + 0 * th], -1)
def keyed(ks): x, y = np.array(ks, float).T; return lambda q: np.interp(q, x, y)
class Dress:
    def __init__(s, age, seed, h=.022, flare=.14):
        s.flare = flare; s.ties = []; s.lid = None; s.c = k.Cloth(); s.mat = []; s.pos = []; s.seed = seed; s.h = h; s.w = 1.0 + .16 * (1 - age); s.hp = 1 - .10 * (1 - age); s.F = torso(age); s.age = age
    def _in(s, UV, T, X, mat, bend, dens, shape=False): o = s.c.add(UV, T, X, bend=bend, dens=dens, shape=shape); s.mat.append(mat); s.pos.append(X); return o
    def body(s, z, off=0.0):
        """腰以下 z 那么深的地方，裙子撑出来的椭圆两根半轴。off：外面几层离身子多远，腰上收得贴身，往下才撑开。"""
        e = ss(0, .27, z); w = 1 if s.age > .9 else s.w ** .5; o = off * (.22 + .78 * ss(0, .20, z)); return (.132 + (.236 * s.hp - .132) * e) * w + .02 * np.clip(z - .2, 0, 1.4) + s.flare * flares(z) + o, (.100 + (.178 * s.hp - .100) * e) * w + .02 * np.clip(z - .2, 0, 1.4) + s.flare * .85 * flares(z) + o
    def skirt(s, th0, th1, L, mat='白布', full=(2.7, 1.95), folds=None, off=0.0, z0=-.69, notch=5, rag=.035, bend=3.0, dens=.22, seed=0, hold=()):
        """从腰上挂下来的一片。th：绕腰的角度，0 是正前。L：[(位置 0..1, 长度)]，尖角就是长短不齐的下摆。full：布比那一圈身子宽几倍（腰上、下摆），褶就是这么来的；
        外头还压着一层的地方，褶只做到塞得下那么深。notch：撕开几道口子。hold：[(下摆哪一处 0..1, 往外斜多少度, 朝哪个方向)]，用线牵住。"""
        th0, th1 = math.radians(th0), math.radians(th1); w = abs(th1 - th0); h = s.h; g = s.seed * 31 + seed; R = rng(g); Lq = keyed(L); folds = folds or max(3, round(math.degrees(w) / 11.5)); lid = min([o for o in (.034, s.lid) if o and o > off + .012], default=None)
        def fit(v):
            a, b = s.body(v, off); arc = w * np.sqrt((a * a + b * b) / 2); lam = arc / folds; r = full[0] + (full[1] - full[0]) * ss(.05, .75, v)
            if lid: room = np.maximum(s.body(v, lid)[0] - a - .004, .002); fitr = np.minimum(r, np.sqrt(1 + (3.7 * room / 2 / lam) ** 2)); r = fitr + (r - fitr) * ss(.26, .85, v)
            return a, b, arc * r, lam * np.sqrt(np.maximum(r * r - 1, 0)) / 3.7
        ref = max(l for _, l in L); bot = float(fit(np.array([ref]))[2][0]); top = float(fit(np.zeros(1))[2][0]); x = np.linspace(0, 1, max(12, int(bot / (h * .6))))
        hem = -Lq(x) + rag * noise1(x * bot * 4, g) + rag * .7 * noise1(x * bot * 13, g + 1) + rag * .45 * noise1(x * bot * 34, g + 3)
        for _ in range(notch): c, wd, dp = R.uniform(.03, .97), R.uniform(.02, .05) / bot * 1.6, R.uniform(.08, .34); hem += dp * np.clip(1 - np.abs(x - c) / wd, 0, 1) ** .7
        side = lambda e: np.c_[e * fit(np.linspace(0, -hem[0 if e < 0 else -1], 40)[1:-1])[2], -np.linspace(0, -hem[0 if e < 0 else -1], 40)[1:-1]]
        O = np.vstack([np.c_[(x - .5) * fit(-hem)[2], hem], side(.5)[::-1], [[top / 2, 0], [-top / 2, 0]], side(-.5)]); UV, T = k.cut(O, (), h, .55); v = -UV[:, 1]; a, b, W, amp = fit(v); q = np.clip(UV[:, 0] / W + .5, 0, 1); th = th0 + (th1 - th0) * q
        d = np.minimum(amp, .085) * (1 + np.sin(2 * np.pi * folds * q + 1.6 * noise1(q * folds * .6, g + 2) + .9 * noise1(v * 1.3 + q * 4, g + 4) * ss(.1, .8, v))) + .002
        X = rp(th, a + d, b + d, z0 - v * .985); i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); top_i = np.flatnonzero(v < h * .3); s.c.pin(i0 + top_i, X[top_i]); j = top_i[cKDTree(q[top_i, None]).query(q[:, None])[1]]; i = np.flatnonzero(v > h); s.c.tether(i0 + i, i0 + j[i], np.maximum(np.linalg.norm(UV[i] - UV[j[i]], axis=1), v[i]) * 1.02)
        for qh, tilt, az in hold:                                                                                      # 线把下摆这一点拉直：从腰到这一点绷成一条直线
            t, z = math.radians(tilt), math.radians(az); a0, b0 = s.body(0, off); l = Lq(qh); tgt = rp(np.array(th0 + (th1 - th0) * qh), a0, b0, z0) + l * .985 * A(math.sin(t) * math.sin(z), -math.sin(t) * math.cos(z), -math.cos(t)); c = np.flatnonzero((np.abs(q - qh) < .022) & (v > Lq(q) - .10))
            c = c if len(c) else np.array([np.argmin(np.abs(q - qh) * 3 + np.abs(v - l))]); s.c.pin(i0 + c, X[c], X[c] - X[c].mean(0) + tgt, 0, 40); s.ties.append(tuple(tgt))
        return s
    def swag(s, th0, th1, drop, mat='白布', folds=6, gather=.05, off=.055, flap=((0, .10), (.5, .22), (1, .10)), skew=0.0, lift=(0, 0), z0=-.68, relief=.030, sharp=1.55, bend=.02, dens=.28, seed=0):
        """胯上一兜：褶线从两边胯上收拢，中间一道道坠下去。褶是摆好钉住的，只有最底下那片布边自己垂。skew：最低点往哪边偏；lift：两头各抬高多少；sharp：小就尖得像 V，大就圆；flap：最底下一道褶以外还垂下多长。"""
        t0, t1 = math.radians(th0), math.radians(th1); g = s.seed * 37 + seed; h = s.h * .68; nq = max(36, int(abs(t1 - t0) * .29 / h)); nf = max(40, folds * 13); Fl = keyed(flap); nl = max(6, int(max(b for _, b in flap) / h)); q = np.linspace(-1, 1, nq); u = (q + 1) / 2; aq = np.abs(q); hemn = 1 + .20 * noise1(u * 9, g) + .16 * noise1(u * 23, g + 1) + .10 * noise1(u * 47, g + 3); rows = []
        for v in np.r_[np.linspace(0, 1, nf), 1 + np.linspace(0, 1, nl + 1)[1:]]:
            vc = min(v, 1); fv = max(v - 1, 0); bow = np.clip(1 - np.abs(q + skew * (1 - q ** 2)) ** sharp, 0, 1); z = -(lift[0] * (1 - u) + lift[1] * u) * ss(0, .22, vc) + gather * vc * aq ** 2 + drop * vc ** 1.12 * (bow + .05 * noise1(u * 3 + vc * 4, g + 8) * (1 - aq)) + fv * Fl(u) * hemn
            ph = folds * vc + .55 * noise1(u * 2.2 + vc * 1.7, g + 2) * (1 - aq); jf = np.floor(ph); fr = ph - jf; crest = np.where(fr < .70, np.sin(np.pi * .5 * np.clip(fr / .70, 0, 1)) ** .85, np.cos(np.pi * .5 * np.clip((fr - .70) / .30, 0, 1)) ** .9)
            size = np.clip(.95 + .55 * noise1(jf * 1.7 + 5, g + 4) + .55 * noise1(u * 2.1 + jf * 3.7, g + 6), .25, 1.7); ph2 = 2.6 * folds * vc + 1.1 * noise1(u * 3.1 + vc * 2.3, g + 9); fine = .16 * np.abs(np.sin(np.pi * ph2)) ** .7 * (1 - aq ** 2)
            rr = relief * (size * crest + fine) * (1 - .74 * aq ** 2.5) * (.45 + .65 * vc) * max(0, 1 - 4 * fv)
            a, b = s.body(np.clip(z, 0, None), off + .010 * vc); e = .008 - .75 * off * ss(.70, 1, aq) * ss(0, .1, z); rows.append(rp(t0 + (t1 - t0) * u, a + rr + e, b + rr + e, z0 - z))
        G = np.array(rows); nr = len(G); w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(G[:, nq // 2], axis=0), axis=1))]; UV = np.stack(np.broadcast_arrays(u[None] * abs(t1 - t0) * .24, -w[:, None] * .9), -1).reshape(-1, 2); i = (np.arange(nr - 1)[:, None] * nq + np.arange(nq - 1)).ravel(); f = (np.add.outer(np.arange(nr - 1), np.arange(nq - 1)).ravel() % 2).astype(bool); Q = np.stack([i, i + 1, i + nq + 1, i + nq], 1)
        T = np.vstack([Q[f][:, [0, 1, 2]], Q[f][:, [0, 2, 3]], Q[~f][:, [0, 1, 3]], Q[~f][:, [1, 2, 3]]]); X = G.reshape(-1, 3); i0 = s.c.n; s._in(UV, T[:, ::-1], X, mat, bend, dens, True); p = np.flatnonzero(np.arange(len(X)) // nq < nf); s.c.pin(i0 + p, X[p]); return s
    def strip(s, th, L, w=.07, mat='白布', off=-.012, z0=-1.20, bend=1.0, dens=.22, seed=0, taper=.55, wild=1.0):
        """一根撕下来的布条：宽窄不匀，边上起毛，梢头裂开。从裙子里头膝上那么高的地方垂出来，L 从腰上量起。"""
        L -= -.70 - z0; g = s.seed * 41 + seed; h = s.h * .8; n = max(10, int(L / .035)); t = np.linspace(0, 1, n); base = w / 2 * (1 - taper * t); e0, e1 = (base * (1 + .55 * noise1(t * L * 5, g + a) + .30 * noise1(t * L * 17, g + a + 1)) for a in (0, 5)); tail = np.clip((1 - t) / .10, .18, 1) ** .6; O = np.vstack([np.c_[-np.maximum(e0, .006) * tail, -L * t], np.c_[np.maximum(e1, .006) * tail, -L * t * (1 - .035 * (t > .97))][::-1]]); UV, T = k.cut(O, (), h, .7); v = -UV[:, 1]; a0 = math.radians(th); a, b = s.body(v - .69 - z0, off)
        X = rp(a0 + UV[:, 0] / a, a + .01, b + .01, z0 - v * .985); X[:, 0] += .03 * wild * noise1(v * 2.2, g); X[:, 1] += .03 * wild * noise1(v * 2.2, g + 1); i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); tp = np.flatnonzero(v < h * .6); s.c.pin(i0 + tp, X[tp]); i = np.flatnonzero(v > h); s.c.tether(i0 + i, i0 + np.full(len(i), tp[0]), v[i] * 1.02 + .02); return s
    def sleeve(s, sd, L, w0=.44, w1=.36, mat='白布', cuff=None, seed=0, bend=.3, dens=.25, rag=.02, out=.22, full=1.0):
        """袖子：缝成筒，上口缝在袖笼上，空着垂下来。cuff=(离上口多远, 收到多粗, 起帧, 止帧)。"""
        c, n, e1, e2, rx, rz = hole(s.F, sd, s.age); c = c / 100; rx, rz = rx / 100 * 1.02, rz / 100 * 1.02; h = s.h * .85; g = s.seed * 43 + seed; x = np.linspace(-.5, .5, 24); O = np.vstack([np.c_[x * w1, -L + rag * noise1(x * 11, g) + rag * .6 * noise1(x * 29, g)], [[w0 / 2, 0], [-w0 / 2, 0]]]); UV, T = k.cut(O, (), h); v = -UV[:, 1]; wv = w0 + (w1 - w0) * v / L; q = UV[:, 0] / wv; f = 2 * np.pi * q
        e = ss(0, .10, v)[:, None]; d = unit(n * out + A(0, -.03, -1)); nh = unit(n * [1, 1, 0]); R = wv / (2 * np.pi) * .97; r1 = rx + (R - rx) * e[:, 0]; r2 = rz + (R - rz) * e[:, 0]; E2 = e2 * (1 - e) - nh * e; X = c + n * .006 + e1 * (r1 * np.cos(f))[:, None] + E2 * (r2 * np.sin(f))[:, None] + d * v[:, None] + nh * (.035 * ss(0, .12, v))[:, None]
        if full > 1: X += (e1 * np.cos(f)[:, None] + E2 * np.sin(f)[:, None]) * (.008 * np.sin(f * 9) * (1 - e[:, 0]))[:, None]
        i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); tp = np.flatnonzero(v < h * .3); s.c.pin(i0 + tp, X[tp]); a = np.flatnonzero(q < -.5 + h * .3 / w0); b = np.flatnonzero(q > .5 - h * .3 / w0); s.c.sew(i0 + a, i0 + b[cKDTree(v[b, None]).query(v[a, None])[1]]); s.c.sew(i0 + b, i0 + a[cKDTree(v[a, None]).query(v[b, None])[1]])
        if cuff: dv, r, t0, t1 = cuff; ix = np.flatnonzero(np.abs(v - dv) < h * .7); p = c + d * dv * .93 + nh * .03; s.c.ring(i0 + ix, X[ix].mean(0), p, w0 / 5, r, t0, t1)
        return s
    def run(s, frames=70, wind=(0, 0, 0), gust=0, **kw):
        """松手让它垂下来。返回 [(点, 三角, 材质, 每点离腰多远)]。"""
        X = s.c.run(frames=frames, sub=14, thick=s.h * .55, self_every=3, damp=1.5, wind=wind, gust=gust, sdf=sdf_grid(s.F, flare=s.flare), col=.012, col_mu=.35, **kw); return [(x, t - x0, m) for x, t, m, x0 in zip(X, s.c.T, s.mat, np.r_[0, np.cumsum([len(u) for u in s.c.UV])[:-1]].astype(int))]
def fray(R, seed=0, n=40, r=.0022, lo=.05, hi=.42):
    """撕口上挂着的线头：从布片下边的边缘点往下垂几根。"""
    g = rng(seed); out = {}
    for x, T, mat in R:
        E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, c = np.unique(E, axis=0, return_counts=True); b = np.unique(u[c == 1]); b = b[x[b, 2] < x[:, 2].max() - .35]
        if not len(b): continue
        for i in g.choice(b, min(len(b), max(2, int(n * len(x) / sum(len(q[0]) for q in R)))), False):
            L = lo + (hi - lo) * g.random() ** 2.2; t = np.linspace(0, 1, 12); sw = .14 * L; P = x[i] + np.c_[sw * noise1(t * 1.4, int(i)) * t, sw * noise1(t * 1.4, int(i) + 5) * t, -L * t]; out.setdefault(mat, M()).put(tube(P, r * (1 - .5 * t), 4), c=.9)
    return out
# ---------- 每一件 ----------
def dress_C(d):
    """正面那件：胸口 V 字线，两条细木胳膊，胯上一兜白褶，底下两层撕过的长裙从中间分开。"""
    d.lid = .055; d.skirt(100, 260, [(0, 1.45), (.2, 1.9), (.42, 1.55), (.6, 2.0), (.8, 1.6), (1, 1.4)], seed=1); d.skirt(-132, -6, [(0, 1.45), (.26, 1.95), (.5, 1.45), (.78, 2.15), (1, 1.3)], seed=2); d.skirt(8, 132, [(0, 1.25), (.24, 2.05), (.5, 1.5), (.72, 1.95), (1, 1.45)], seed=3)
    d.skirt(-168, -34, [(0, .95), (.3, 1.30), (.62, .95), (1, .5)], off=.035, seed=4); d.skirt(36, 168, [(0, .5), (.36, 1.0), (.7, 1.36), (1, .95)], off=.035, seed=5); d.swag(-104, 98, .56, folds=7, seed=6, skew=.10, flap=((0, .10), (.3, .26), (.5, .12), (.75, .20), (1, .08)))
    for i, (th, L, w) in enumerate(((-38, 2.6, .10), (4, 3.2, .17), (46, 2.9, .07), (120, 2.4, .06), (-110, 2.5, .05))): d.strip(th, L, w, seed=20 + i)
def dress_A(d):
    """离得最近那件：灰的尖角胯兜，外头罩一大片黑裙，下摆两角被线往左牵着，里面是三层撕过的白裙。"""
    d.lid = .055; d.skirt(95, 262, [(0, 1.6), (.2, 2.1), (.45, 1.6), (.7, 2.2), (1, 1.6)], seed=1); d.skirt(-140, -3, [(0, 1.7), (.25, 2.2), (.5, 1.7), (.74, 2.45), (1, 1.5)], seed=2); d.skirt(5, 140, [(0, 1.5), (.25, 2.15), (.5, 1.6), (.75, 2.0), (1, 1.6)], seed=3)
    d.skirt(-75, 75, [(0, 1.2), (.2, 1.62), (.42, 1.15), (.62, 1.72), (.84, 1.2), (1, 1.4)], off=.03, seed=4); d.skirt(-190, -50, [(0, 1.9), (.12, 2.05), (.30, 1.75), (.44, 1.66), (.60, 2.15), (.74, 2.38), (.88, 2.05), (1, 1.6)], mat='黑布', off=.034, full=(1.9, 2.7), seed=5, hold=((.10, 17, -150), (.44, 35, -127), (.60, 27, -121), (.76, 17, -112)))
    d.swag(-104, 98, .66, mat='灰布', folds=7, sharp=1.18, seed=6, skew=-.06, flap=((0, .06), (.35, .16), (.5, .34), (.65, .14), (1, .06))); d.sleeve(-1, .25, .52, .47, seed=7, out=.42, rag=.035); d.sleeve(1, .20, .50, .46, seed=8, out=.40, rag=.04)
    for i, (th, L, w) in enumerate(((-40, 2.9, .13), (2, 3.3, .17), (38, 2.8, .06), (75, 3.0, .07), (150, 2.6, .06))): d.strip(th, L, w, seed=20 + i)
def dress_B(d):
    """背对着的那件：背露着，一条斜肩带，灰胯兜从左上甩到右下，左边一片黑裙。"""
    d.lid = .055; d.skirt(-78, 82, [(0, 1.5), (.3, 1.9), (.6, 1.5), (1, 1.7)], seed=1); d.skirt(98, 205, [(0, 1.5), (.35, 2.1), (.6, 1.6), (.85, 2.2), (1, 1.6)], seed=2); d.skirt(200, 290, [(0, 1.7), (.4, 2.0), (.7, 1.6), (1, 1.8)], seed=3)
    d.skirt(62, 158, [(0, 1.35), (.4, 1.85), (.7, 1.5), (1, 1.75)], mat='黑布', off=.03, seed=4); d.skirt(165, 296, [(0, 1.0), (.25, 1.62), (.5, 1.2), (.78, 1.66), (1, .9)], off=.035, seed=5)
    d.swag(82, 282, .60, mat='灰布', folds=7, sharp=1.35, seed=6, skew=.30, lift=(.05, -.04), flap=((0, .22), (.3, .16), (.6, .26), (1, .10)))
    for i, (th, L, w) in enumerate(((165, 2.9, .13), (195, 3.2, .12), (240, 2.7, .06), (120, 2.6, .05))): d.strip(th, L, w, seed=20 + i)
def dress_D(d):
    """斜背着的那件：立领，一只扯烂的短袖，白胯兜，后头拖一片灰裙。"""
    d.lid = .055; d.skirt(38, 150, [(0, 1.5), (.3, 2.0), (.55, 1.6), (.8, 2.2), (1, 1.6)], seed=1); d.skirt(145, 262, [(0, 1.6), (.35, 2.25), (.65, 1.7), (1, 2.0)], seed=2); d.skirt(-100, 42, [(0, 1.5), (.4, 1.9), (.7, 1.5), (1, 1.7)], seed=3)
    d.skirt(52, 128, [(0, .9), (.35, 1.45), (.65, 1.05), (1, 1.5)], off=.032, seed=4); d.skirt(132, 236, [(0, 1.5), (.3, 1.95), (.6, 1.6), (1, 1.2)], mat='灰布', off=.035, seed=5)
    d.swag(22, 205, .46, folds=6, sharp=1.45, seed=6, skew=-.22, lift=(-.02, .05), flap=((0, .10), (.3, .24), (.6, .12), (1, .16))); d.sleeve(1, .30, .50, .44, seed=7, out=.34, rag=.06)
    for i, (th, L, w) in enumerate(((95, 2.6, .10), (120, 2.9, .10), (165, 3.3, .16), (60, 2.4, .05))): d.strip(th, L, w, seed=20 + i)
def dress_E(d):
    """最左边那件：立领、一只长袖，袖口垂着黑手套；灰围裙系在左胯，腰上打了结。"""
    d.lid = .06; d.skirt(-152, -14, [(0, 1.6), (.28, 2.05), (.52, 1.6), (.78, 2.3), (1, 1.6)], seed=1); d.skirt(-10, 135, [(0, 1.5), (.25, 2.2), (.5, 1.65), (.75, 2.0), (1, 1.5)], seed=2); d.skirt(110, 230, [(0, 1.6), (.5, 2.0), (1, 1.6)], seed=3)
    d.skirt(-6, 112, [(0, .75), (.3, 1.42), (.55, 1.05), (.8, 1.5), (1, 1.0)], off=.032, seed=4); d.swag(-196, -22, .62, mat='灰布', folds=6, sharp=1.25, seed=5, skew=.06, off=.06, lift=(.03, -.01), flap=((0, .12), (.35, .34), (.52, .46), (.75, .22), (1, .05)))
    d.sleeve(-1, .98, .48, .46, seed=7, out=.16, cuff=(.80, .046, 5, 40), full=1.1, rag=.03, bend=.05)
    for i, (th, L, w, m) in enumerate(((-60, 2.9, .12, '白布'), (-20, 3.2, .16, '白布'), (25, 2.8, .06, '白布'), (-26, .80, .075, '灰布'), (-19, 1.05, .06, '灰布'), (-12, .62, .05, '灰布'))): d.strip(th, L, w, mat=m, seed=20 + i, **({} if m == '白布' else dict(off=.10, z0=-.70)))
def zig(g, n, lo, hi): q = np.linspace(0, 1, n); return [(float(np.clip(a + (g.uniform(-.05, .05) if 0 < a < 1 else 0), 0, 1)), float((hi if i % 2 else lo) * g.uniform(.90, 1.10))) for i, a in enumerate(q)]
def plain(d, L=1.7, swag=None, tier=.7, strips=3, side=None, long=1.5):
    """后排的：前后两三片裙，外头半截短的；swag 给一兜垂褶，side 给一片别的颜色。越小的越素。"""
    g = rng(d.seed * 7 + 1); f0 = d.th0; d.lid = .055 if swag else None; d.skirt(f0 + 95, f0 + 265, zig(g, 5, L * .85, L * 1.05), seed=1); d.skirt(f0 - 125, f0 - 3, zig(g, 5, L * .78, L * 1.12), seed=2); d.skirt(f0 + 3, f0 + 125, zig(g, 5, L * .78, L * 1.12), seed=3)
    if tier: d.skirt(f0 - 140, f0 - 22, zig(g, 5, L * tier * .72, L * tier), off=.032, seed=4); d.skirt(f0 + 22, f0 + 140, zig(g, 5, L * tier * .72, L * tier), off=.032, seed=5)
    if side: d.skirt(f0 + side[0], f0 + side[1], zig(g, 4, L * .7, L * .95), mat=side[2], off=.045, seed=9)
    if swag: d.swag(f0 - 95, f0 + 95, swag[0], mat=swag[1], folds=swag[2], sharp=swag[3], seed=6, skew=g.uniform(-.15, .15), flap=((0, .06), (.4, .16), (.6, .20), (1, .06)))
    for i in range(strips): d.strip(f0 + g.uniform(-70, 70), L * g.uniform(1.15, long + .1 * i), g.uniform(.05, .09), seed=20 + i)
STRAP = [(np.array(((5, -13, -40), (-5, -14.5, -33), (-11.5, -11, -23), (-14.2, -2, -16.6), (-13.2, 7, -19), (-12.5, 11.5, -30), (-12.5, 10.5, -44), (-11, 8.5, -57), (-8.5, 8.8, -68)), float), np.array((7, 9, 9.5, 8, 9.5, 12.5, 13, 11, 9.0)), '灰布')]
F1 = [(np.array(((-14.5, 6, -17), (-14, 0, -15), (-12, -8, -20), (-5, -13, -33), (3, -12, -46), (10, -7, -60), (12.5, 0, -67)), float), 5.0, '白布')]
# 每件：多大年纪、种子、怎么裁、人台上带什么。朝向在 standins.DRESS 里，后排的裙片按朝着镜头那面摆
SPEC = dict(
    A=dict(age=1.0, seed=11, cut=dress_A, run=dict(frames=85), rigid=dict(arms=(1,), neck='v', belt='灰布')), B=dict(age=1.0, seed=12, cut=dress_B, rigid=dict(arms=(-1,), neck=None, belt='灰布', straps=STRAP)), C=dict(age=1.0, seed=3, cut=dress_C, rigid=dict(arms=(-1, 1), neck='v', belt='白布')),
    D=dict(age=1.0, seed=14, cut=dress_D, rigid=dict(arms=(), neck=None, collar=True, belt='白布')), E=dict(age=1.0, seed=15, cut=dress_E, run=dict(frames=90), rigid=dict(arms=(), neck=None, collar=True, belt='灰布', glove=(-1, (-.300, -.030, -1.235)))),
    F=dict(age=1.0, seed=16, h=.028, th0=-10, cut=lambda d: plain(d, 1.6, (.46, '白布', 5, 1.3), .72, 3, (-120, -50, '灰布')), rigid=dict(arms=(1,), neck=None, belt='白布', straps=F1)), G=dict(age=1.0, seed=17, h=.028, th0=10, cut=lambda d: plain(d, 1.7, (.40, '白布', 5, 1.15), .75, 3), rigid=dict(arms=(), neck='v', belt='灰布')),
    H=dict(age=.85, seed=18, h=.028, th0=-5, cut=lambda d: plain(d, 1.55, None, .74, 3), rigid=dict(arms=(-1, 1), neck='v', belt='白布')), I=dict(age=.75, seed=19, h=.028, th0=8, cut=lambda d: plain(d, 1.45, None, .70, 2), rigid=dict(arms=(-1,), neck='round', belt='白布')),
    J=dict(age=1.0, seed=20, h=.028, th0=20, cut=lambda d: plain(d, 1.75, (.42, '灰布', 5, 1.4), .7, 3), rigid=dict(arms=(1,), neck='v', belt='灰布')), K=dict(age=1.0, seed=21, h=.028, th0=-20, cut=lambda d: plain(d, 1.7, None, .72, 3, (-10, 95, '灰布')), rigid=dict(arms=(-1, 1), neck='round', belt='灰布')),
    L=dict(age=.6, seed=22, h=.028, th0=-25, cut=lambda d: plain(d, 1.35, None, .66, 2), rigid=dict(arms=(), neck='round', belt='白布')), M=dict(age=.25, seed=23, h=.028, th0=10, cut=lambda d: plain(d, 1.15, None, 0, 1, long=1.3), rigid=dict(arms=(), neck='round', belt='白布')), N=dict(age=.0, seed=24, h=.028, th0=30, cut=lambda d: plain(d, 1.05, None, 0, 1, long=1.3), rigid=dict(arms=(-1,), neck='round', belt='白布')))
def make(name, h=None, hr=1.1):
    """做一件，存 npz：布一片片、硬的部分按材质。"""
    S = SPEC[name]; t = time.time(); d = Dress(S['age'], S['seed'], h or S.get('h', .022)); d.th0 = S.get('th0', 0); hr = hr if d.h < .025 else 1.5; S['cut'](d); R = d.run(**S.get('run', {})); P, _ = rigid(S['age'], seed=S['seed'], h=hr, **S['rigid']); out = {}
    for m, q in fray(R, S['seed']).items(): P[m].put(q)
    for i, (x, T, m) in enumerate(R): out[f'布_{i:02d}_{m}_V'], out[f'布_{i:02d}_{m}_T'] = x.astype(np.float32), T.astype(np.int32)
    for m, q in P.items():
        if q.V: V, Q, T, K = q.arrays(); out[f'硬_{m}_V'], out[f'硬_{m}_Q'], out[f'硬_{m}_T'], out[f'硬_{m}_K'] = V.astype(np.float32), Q.astype(np.int32), T.astype(np.int32), K.astype(np.float32)
    out['线头'] = np.array([wrist(d.F, s, S['age']) for s in S['rigid'].get('arms', ())], float).reshape(-1, 3); out['牵线'] = np.array(d.ties, float).reshape(-1, 3); np.savez_compressed(f'{k.WORK}/dress_{name}.npz', **out); print(name, sum(len(x) for x, _, _ in R), '点布', sum(q.n for q in P.values()), '点硬件', round(time.time() - t, 1), 's', flush=True)
def dirt(x, T, seed=0):
    """布的深浅：越往下摆越旧，撕口边上最脏，褶沟里压一点暗。"""
    z = x[:, 2]; u = ss(-.9, -2.6, z) if z.min() < -.9 else 0 * z; n = noise1(x[:, 0] * 9 + z * 3, seed) * .5 + noise1(z * 7 + x[:, 1] * 5, seed + 3) * .5; E = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); uq, c = np.unique(E, axis=0, return_counts=True); b = np.unique(uq[c == 1]); dist = cKDTree(x[b]).query(x)[0] if len(b) else 0 * z + 1
    return np.clip(1 - .30 * u - .10 * n * (.4 + u) - .22 * np.exp(-dist / .03) * (.3 + u), .35, 1.1)
def load(name, xf=None):
    """{材质: M}，布和硬件都按材质并在一起。"""
    z = np.load(f'{k.WORK}/dress_{name}.npz'); P = {}
    for n in z.files:
        if n.endswith('_V') and n[0] == '布': _, i, m, _ = n.split('_'); x, T = z[n].astype(float), z[n[:-1] + 'T']; P.setdefault('布_' + m, M()).add(x, T, dirt(x, T, int(i)))
        elif n.endswith('_V'): m = n.split('_')[1]; q = M(); q.V = [z[n].astype(float)]; q.n = len(q.V[0]); q.C = [z[n[:-1] + 'K'].astype(float)]; q.Q = [z[n[:-1] + 'Q']] if len(z[n[:-1] + 'Q']) else []; q.T = [z[n[:-1] + 'T']] if len(z[n[:-1] + 'T']) else []; P['硬_' + m] = q
    return P if xf is None else {n: M().put(m, xf) for n, m in P.items()}
if __name__ == '__main__':
    N = sys.argv[1:] or list(SPEC)
    if len(N) == 1: make(N[0])
    else:
        env = {**os.environ, 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1'}; run = []
        for n in N:
            while sum(p.poll() is None for p in run) >= 4: time.sleep(.3)
            run.append(subprocess.Popen([sys.executable, __file__, n], env=env))
        [p.wait() for p in run]
