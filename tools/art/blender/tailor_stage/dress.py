"""十四件没头的裙子：人台是雕的，布是一片片裁好、收在腰上、自己垂下来的。
脖子断口做成烧剩的蜡烛头，吊着它的线就是灯芯。越往后的越小、越素：是她小时候的。
局部坐标：米，脖子断口在原点，脸朝 -Y。用法：dress.py [A B C ...]（不给名字就全做，四个一起跑）"""
import sys, time, math, subprocess, numpy as np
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
        F.ellipsoid((s * sx, 1.4, -23.6), (4.6, 6.6, 7.2), side=(1, 0, 0), k=4.5)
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
def rigid(age, arms=(), glove=None, h=1.1, collar=False, neck='v', seed=0, seams=True):
    """人台、缝线、袖笼、木胳膊、脖子上的蜡。返回 {材质: M}（米）。"""
    F = torso(age); g = rng(seed); P = dict(人台=M(), 滚边=M(), 暗处=M(), 蜡=M(), 木=M(), 黑布=M(), 芯=M()); V, Q = F.mesh(h=h); P['人台'].add(V / 100, Q); cm = lambda m: M().put(m, lambda V: np.asarray(V) / 100)
    if seams:
        L = [(A((0, -13), (0, -40), (0, -68.5)), 0, .34)]; bx = 8.6 if age > .45 else 7.2
        for s in (-1, 1): L += [(A((s * 11.5, -17), (s * 10.6, -27), (s * bx, -38), (s * 7.6, -50), (s * 5.6, -68.5)), 0, .34), (A((s * 13, -18.5), (s * 10.5, -32), (s * 7.4, -50), (s * 5.0, -68.5)), 1, .34)]
        L += [(A((0, -11.5), (0, -40), (0, -68.5)), 1, .34)]
        if neck == 'v': L += [(A((-9.4, -14.8), (-7.0, -21), (-3.2, -27.5), (0, -31.5), (3.2, -27.5), (7.0, -21), (9.4, -14.8)), 0, .62)]
        elif neck == 'round': L += [(A((-9.8, -15.2), (-7.6, -19.6), (-4.0, -22.6), (0, -23.6), (4.0, -22.6), (7.6, -19.6), (9.8, -15.2)), 0, .62)]
        for xz, b, r in L: C = front(F, curve(xz, 30), .06, b); P['滚边'].put(cm(tube(C, r * (1 if h < 1.5 else 1.5), 6, up=(1, .2, .1))))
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
    # 脖子断口：一摊蜡，顺着脖子和肩淌几道；中间一截黑芯
    ch = [(A((0, 1, -1.0), (0, 1, .2), (.4, .8, 1.1)), A(5.8, 5.4, 3.0), A(6.0, 5.6, 3.0), A(1, 0, 0))]; a = np.linspace(0, 2 * np.pi, 25); ch.append((np.c_[5.7 * np.cos(a), 1 + 5.9 * np.sin(a), -.9 + .5 * noise1(a * 1.7, seed)], .95 + .3 * noise1(a * 2.2, seed + 2), None, None))
    for i in range(7):
        t = 2 * math.pi * (i + g.uniform(-.3, .3)) / 7; L = g.uniform(3, 9) if i % 2 else g.uniform(9, 24); u = np.linspace(0, 1, 13); r = 6.4 + 9 * ss(.45, 1, u * L / 24); C = F.stick(np.c_[r * np.cos(t + .15 * noise1(u * 2, i)), 1 + r * np.sin(t + .15 * noise1(u * 2, i)), -.8 - L * u], .25); w = g.uniform(.75, 1.25); R = w * (1 - .5 * ss(0, .8, u)); R[-2:] = w * .72; ch.append((C, R, None, None))
    f = sk.Field()
    for C, r, r2, sd in ch: f.chain(C, r, r2, side=sd, k=1.2)
    V, Q = f.mesh(h=.62 if h < 1.5 else 1.0); P['蜡'].add(V / 100, Q); C = curve(A((.4, .8, .5), (.7, .5, 5), (.1, .9, 14), (0, 1, 30)), 16); P['芯'].put(cm(tube(C, np.r_[.75, .7, np.full(14, .42)], 6)))
    return P, F
def sdf_grid(F, h=.016):
    lo, hi = A(-.34, -.30, -1.24), A(.34, .32, .06); n = np.ceil((hi - lo) / h).astype(int) + 1; G = [lo[a] + np.arange(n[a]) * h for a in range(3)]; P = np.stack(np.meshgrid(*G, indexing='ij'), -1); D = F.eval(P.reshape(-1, 3) * 100, 40).reshape(n) / 100; return np.transpose(D, (2, 1, 0)).copy(), lo, h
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
    def __init__(s, age, seed, h=.035): s.c = k.Cloth(); s.mat = []; s.pos = []; s.seed = seed; s.h = h; s.w = 1.0 + .16 * (1 - age); s.hp = 1 - .10 * (1 - age); s.F = torso(age); s.age = age
    def _in(s, UV, T, X, mat, bend, dens): o = s.c.add(UV, T, X, bend=bend, dens=dens); s.mat.append(mat); s.pos.append(X); return o
    def skirt(s, th0, th1, L, mat='白布', full=1.9, flare=1.25, folds=9, off=0.0, z0=-.69, rag=(.05, .02), bend=1.2e-4, dens=.25, seed=0):
        """从腰上挂下来的一片。th：绕腰的角度，0 是正前。L：[(位置 0..1, 长度)]，尖角就是长短不齐的下摆。"""
        th0, th1 = math.radians(th0), math.radians(th1); h = s.h; g = s.seed * 31 + seed; Lq = keyed(L); aw, bw = (.132 * s.w + off, .100 * s.w + off); arc = abs(th1 - th0) * math.sqrt((aw * aw + bw * bw) / 2); top = arc * full; ref = max(l for _, l in L); bot = top * flare; x = np.linspace(0, 1, max(12, int(bot / (h * .7))))
        hem = -Lq(x) + rag[0] * noise1(x * bot * 5, g) + rag[1] * noise1(x * bot * 17, g + 1); lim = lambda v: top + (bot - top) * np.clip(v / ref, 0, 1); O = np.vstack([np.c_[(x - .5) * lim(-hem), hem], [[top / 2, 0], [-top / 2, 0]]]); UV, T = k.cut(O, (), h); v = -UV[:, 1]; q = np.clip(UV[:, 0] / lim(v) + .5, 0, 1); th = th0 + (th1 - th0) * q
        e = ss(0, .27, v); a = aw + (.236 * s.hp + off - aw) * e + .02 * v; b = bw + (.178 * s.hp + off - bw) * e + .02 * v; ar = np.abs(th1 - th0) * np.sqrt((a * a + b * b) / 2); r = lim(v) / ar; amp = np.minimum(ar / folds * np.sqrt(np.maximum(r * r - 1, 0)) / 3.7, .09); ph = 2 * np.pi * folds * q + 1.1 * noise1(q * folds * .7, g + 2); d = amp * (1 + np.sin(ph)) + .010
        X = rp(th, a + d, b + d, z0 - v * .985); i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); top_i = np.flatnonzero(v < h * .3); s.c.pin(i0 + top_i, X[top_i]); j = top_i[cKDTree(UV[top_i, :1]).query(UV[:, :1])[1]]; i = np.flatnonzero(v > h); s.c.tether(i0 + i, i0 + j[i], np.linalg.norm(UV[i] - UV[j[i]], axis=1) * 1.01); return s
    def swag(s, th0, th1, drop, mat='白布', H=None, extra=.34, off=.03, z0=-.69, folds=5, point=0.0, bend=1e-4, dens=.28, seed=0, hang=.10):
        """胯上一兜：两头在胯侧捏成一把，中间坠成一道道弯褶。point：中间往下多出的尖角。"""
        th0, th1 = math.radians(th0), math.radians(th1); h = s.h; g = s.seed * 37 + seed; H = drop * 1.9 if H is None else H; aw, bw = .140 * s.w + off, .108 * s.w + off; arc = abs(th1 - th0) * math.sqrt((aw * aw + bw * bw) / 2); Wt = arc * 1.05; Wb = Wt + extra; t = np.linspace(0, 1, 60)
        O = np.vstack([np.c_[(t - .5) * Wb, -H - point * (1 - np.abs(2 * t - 1)) ** 1.2 - .025 * noise1(t * 9, g) - .015 * noise1(t * 27, g + 1)], [[Wt / 2, 0], [-Wt / 2, 0]]]); UV, T = k.cut(O, (), h); v = np.clip(-UV[:, 1] / H, 0, 1.6); w = Wt / 2 + (Wb - Wt) / 2 * v; q = np.clip(UV[:, 0] / w, -1, 1); th = (th0 + th1) / 2 + (th1 - th0) / 2 * q; bow = 1 - q ** 2
        e = np.clip(v * 1.1, 0, 1); a = aw + (.245 - .132) * e * .9 + .06 * v * bow; b = bw + (.185 - .100) * e * .9 + .09 * v * bow; X = rp(th, a, b, z0 - v * drop * .30 - v * drop * .75 * bow); X += unit(X * [1, 1, 0]) * (.012 * np.sin(v * np.pi * folds * 1.6))[:, None]; i0 = s.c.n; s._in(UV, T, X, mat, bend, dens)
        ed = np.flatnonzero((np.abs(q) > 1 - h * .8 / w) & (v <= 1.02)); s1 = np.sign(q[ed]); te = np.where(s1 < 0, th0, th1); zz = v[ed]; tg = rp(te, aw + .018 + .5 * hang * zz + .016 * np.sin(zz * np.pi * folds), bw + .014 + .5 * hang * zz + .016 * np.sin(zz * np.pi * folds), z0 - hang * zz); s.c.pin(i0 + ed, X[ed], tg, 0, 26); tp = np.flatnonzero((v < h * .3 / H) & (np.abs(q) < 1 - h * .8 / w)); s.c.pin(i0 + tp, X[tp]); return s
    def strip(s, th, L, w=.07, mat='白布', off=.03, z0=-.70, bend=1e-4, dens=.25, seed=0, taper=.4):
        """一根撕下来的布条。"""
        g = s.seed * 41 + seed; h = s.h * .8; t = np.linspace(0, 1, max(8, int(L / .06))); wd = w / 2 * (1 - taper * t) * (1 + .35 * noise1(t * L * 6, g)); O = np.vstack([np.c_[-wd, -L * t], np.c_[wd, -L * t + .06 * (t > .98)][::-1]]); UV, T = k.cut(O, (), h, 0); v = -UV[:, 1]; a0 = math.radians(th); e = ss(0, .27, v); a = .132 * s.w + off + (.236 - .132) * e; b = .100 * s.w + off + (.178 - .100) * e; X = rp(a0 + UV[:, 0] / a, a + .01, b + .01, z0 - v * .985); X[:, 0] += .015 * noise1(v * 3, g); X[:, 1] += .015 * noise1(v * 3, g + 1)
        i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); tp = np.flatnonzero(v < h * .6); s.c.pin(i0 + tp, X[tp]); i = np.flatnonzero(v > h); s.c.tether(i0 + i, i0 + np.full(len(i), tp[0]), v[i] * 1.02 + .02); return s
    def sleeve(s, sd, L, w0=.44, w1=.36, mat='白布', cuff=None, seed=0, bend=1.6e-4, dens=.25, rag=.02, out=.22, full=1.0):
        """袖子：缝成筒，上口缝在袖笼上，空着垂下来。cuff=(离上口多远, 收到多粗, 起帧, 止帧)。"""
        c, n, e1, e2, rx, rz = hole(s.F, sd, s.age); c = c / 100; rx, rz = rx / 100 * 1.02, rz / 100 * 1.02; h = s.h * .85; g = s.seed * 43 + seed; x = np.linspace(-.5, .5, 24); O = np.vstack([np.c_[x * w1, -L + rag * noise1(x * 11, g) + rag * .6 * noise1(x * 29, g)], [[w0 / 2, 0], [-w0 / 2, 0]]]); UV, T = k.cut(O, (), h); v = -UV[:, 1]; wv = w0 + (w1 - w0) * v / L; q = UV[:, 0] / wv; f = 2 * np.pi * q
        e = ss(0, .10, v)[:, None]; d = unit(n * out + A(0, -.03, -1)); nh = unit(n * [1, 1, 0]); R = wv / (2 * np.pi) * .97; r1 = rx + (R - rx) * e[:, 0]; r2 = rz + (R - rz) * e[:, 0]; E2 = e2 * (1 - e) - nh * e; X = c + n * .006 + e1 * (r1 * np.cos(f))[:, None] + E2 * (r2 * np.sin(f))[:, None] + d * v[:, None] + nh * (.035 * ss(0, .12, v))[:, None]
        if full > 1: X += (e1 * np.cos(f)[:, None] + E2 * np.sin(f)[:, None]) * (.008 * np.sin(f * 9) * (1 - e[:, 0]))[:, None]
        i0 = s.c.n; s._in(UV, T, X, mat, bend, dens); tp = np.flatnonzero(v < h * .3); s.c.pin(i0 + tp, X[tp]); a = np.flatnonzero(q < -.5 + h * .3 / w0); b = np.flatnonzero(q > .5 - h * .3 / w0); s.c.sew(i0 + a, i0 + b[cKDTree(v[b, None]).query(v[a, None])[1]]); s.c.sew(i0 + b, i0 + a[cKDTree(v[a, None]).query(v[b, None])[1]])
        if cuff: dv, r, t0, t1 = cuff; ix = np.flatnonzero(np.abs(v - dv) < h * .7); p = c + d * dv * .93 + nh * .03; s.c.ring(i0 + ix, X[ix].mean(0), p, w0 / 5, r, t0, t1)
        return s
    def run(s, frames=110, wind=(0, 0, 0), gust=0, **kw):
        X = s.c.run(frames=frames, sub=14, thick=s.h * .72, self_every=3, damp=1.5, wind=wind, gust=gust, sdf=sdf_grid(s.F), col=.012, col_mu=.35, **kw); return [(x, t - x0, m) for x, t, m, x0 in zip(X, s.c.T, s.mat, np.r_[0, np.cumsum([len(u) for u in s.c.UV])[:-1]].astype(int))]
