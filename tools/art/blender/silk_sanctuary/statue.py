"""雕像：身子借裁缝自己的模型（figure.py），长裙是真的布摆出来再当石头用，脚下两层碎布堆成的台。
尺寸先按真人做（米，朝镜头是 -y，胯在原点正上方），最后放大立到殿里。用法：statue.py 某.png   只看雕像的白模"""
import math, os, sys, numpy as np
import plan as p, kit as k, sdfkit as sk, figure, slope
from plan import A, Part
from kit import M, rng, ss, noise1, unit, tube, curve
SCALE = p.TALL / 2.62                          # 真人 → 雕像，放大多少倍
HIP = A(0, -.17, 0)                            # 模型里胯在哪，挪到原点
YAW = math.radians(2.0)
# 裙子贴着走的那条侧影：(半宽, 高)，从腰往下，拖到布台上
SIDE = A((.104, 1.80), (.104, 1.75), (.122, 1.68), (.140, 1.60), (.144, 1.48), (.135, 1.34), (.126, 1.19), (.125, 1.04), (.136, .89), (.160, .76), (.205, .63), (.27, .52), (.36, .435), (.46, .378), (.55, .335), (.622, .262), (.66, .222), (.74, .203), (.772, .135), (.81, .085), (1.0, .07), (1.4, .07))
MID = lambda z: -.046 * ss(1.35, 1.78, z)     # 身子的中线往前挺多少
def terrace(r):
    """脚下布台的面（真人尺寸）：离中轴 r 处多高。台子的样子在 slope.py，这里只跟着它走。"""
    return (p.STEP_H + np.interp(5.05 - np.asarray(r, float) * SCALE, *slope.DAIS.T)) / SCALE + .012


def side(n=240):
    C = k.curve(np.c_[SIDE, 0 * SIDE[:, 0]], n)[:, :2]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return s, C[:, 0], C[:, 1]
S_, R_, Z_ = side(); prof = lambda v: (np.interp(v, S_, R_), np.interp(v, S_, Z_)); flat = lambda z: .82 + .18 * ss(1.1, .45, z)      # 前后比左右薄，越往下越圆


class Gown:
    """一层层的裙片：每片按侧影展开成扇形，打好褶，从腰上挂下来。"""
    def __init__(s, h=.0145, seed=1): s.c = k.Cloth(); s.h = h; s.seed = seed; s.mat = []
    def panel(s, th0, th1, L, full=(2.0, 1.75, 1.95), folds=6, off=.0, rag=.03, notch=4, top=0.0, seed=0, bend=2.0, dens=.22, fine=0.0):
        """th：绕身子的角度，0 是正前；L：[(位置 0..1, 裁多长)]；full：布比身子那一圈宽几倍（腰、膝、下摆）；top：从腰往下多远开始挂。"""
        th0, th1 = math.radians(th0), math.radians(th1); w = th1 - th0; h = s.h; g = s.seed * 31 + seed; q_ = rng(g); x, y = np.array(L, float).T; Lq = lambda q: np.interp(q, x, y)
        def fit(v): r, z = prof(top + v); r = r + off * (.2 + .8 * ss(0, .17, v)); arc = w * r * np.sqrt((1 + flat(z) ** 2) / 2); f = np.interp(v, [0, .80, 1.65], full); return r, z, arc * f, arc / folds * np.sqrt(np.maximum(f * f - 1, 0)) / 3.7
        bot = float(fit(np.array([y.max()]))[2][0]); u = np.linspace(0, 1, max(14, int(bot / (h * .6)))); hem = Lq(u) + rag * noise1(u * bot * 4, g) + rag * .7 * noise1(u * bot * 13, g + 1) + rag * .5 * noise1(u * bot * 31, g + 3)
        for _ in range(notch): c, wd, dp = q_.uniform(.04, .96), q_.uniform(.02, .05) / bot * 1.8, q_.uniform(.08, .34); hem -= dp * np.clip(1 - np.abs(u - c) / wd, 0, 1) ** .7
        edge = lambda e: np.c_[e * fit(np.linspace(0, hem[0 if e < 0 else -1], 60)[1:-1])[2], -np.linspace(0, hem[0 if e < 0 else -1], 60)[1:-1]]; t0 = float(fit(np.zeros(1))[2][0])
        O = np.vstack([np.c_[(u - .5) * fit(hem)[2], -hem], edge(.5)[::-1], [[t0 / 2, 0], [-t0 / 2, 0]], edge(-.5)]); UV, T = k.cut(O, (), h, .6); v = -UV[:, 1]; r, z, W, amp = fit(v); q = np.clip(UV[:, 0] / W + .5, 0, 1); th = th0 + w * q
        fd = fine * np.minimum(amp, .07) * ss(.55, 1.05, v) * (1 + np.sin(2 * np.pi * folds * 2.37 * q + 2.2 * noise1(q * folds * .9, g + 7) + 1.1 * noise1(v * 2.2 + q * 5, g + 8))); d = fd + np.minimum(amp, .11) * (.35 + .65 * ss(0, .16, v)) * (1 + np.sin(2 * np.pi * folds * q + 1.5 * noise1(q * folds * .6, g + 2) + .8 * noise1(v * 1.1 + q * 4, g + 4) * ss(.1, .9, v))) + .003; dz = np.gradient(np.interp(np.arange(0, 3, .01), S_, Z_), .01); dr = np.gradient(np.interp(np.arange(0, 3, .01), S_, R_), .01); nr, nz = -np.interp(top + v, np.arange(0, 3, .01), dz), np.interp(top + v, np.arange(0, 3, .01), dr)
        rr = r + d * nr; X = np.stack([rr * np.sin(th), MID(z) - rr * flat(z) * np.cos(th), z + d * nz], 1); i0 = s.c.n; s.c.add(UV, T, X, bend=.06 if fine else bend, dens=dens, shape=True if fine else '褶'); s.mat.append(seed); tp = np.flatnonzero(v < h * .3); s.c.pin(i0 + tp, X[tp]); from_ = np.flatnonzero(v > h)
        from scipy.spatial import cKDTree
        j = tp[cKDTree(q[tp, None]).query(q[:, None])[1]]; s.c.tether(i0 + from_, i0 + j[from_], np.maximum(np.linalg.norm(UV[from_] - UV[j[from_]], axis=1), v[from_]) * 1.01); return s
    def run(s, frames=70):
        F = sk.Field(); z = np.linspace(.36, 1.80, 50)[::-1]; o = np.argsort(Z_); r = np.interp(z, Z_[o], R_[o]) - .006; F.chain(np.c_[0 * z, MID(z), z] * 100, r * 100, r * flat(z) * 100, side=(1, 0, 0), k=2); h = .018; lo, hi = A(-1.15, -1.15, 0), A(1.15, 1.15, 1.9); n = np.ceil((hi - lo) / h).astype(int) + 1; G = np.stack(np.meshgrid(*[lo[a] + np.arange(n[a]) * h for a in range(3)], indexing='ij'), -1); D = np.minimum(F.eval(G.reshape(-1, 3) * 100, 40).reshape(n) / 100, (G[..., 2] - terrace(np.hypot(G[..., 0], G[..., 1]))) * .62)
        X = s.c.run(frames=frames, sub=14, thick=s.h * .55, self_every=3, damp=1.6, floor=.062, floor_mu=.7, sdf=(np.transpose(D, (2, 1, 0)).copy(), lo, h), col=.010, col_mu=.45); return [(x, t - x0) for x, t, x0 in zip(X, s.c.T, np.r_[0, np.cumsum([len(u) for u in s.c.UV])[:-1]].astype(int))]


def gown():
    """长裙：腰下打着细褶垂下来，过膝才散开，拖到脚下两层布台上；胯上外头三层撕过的，长短不齐。"""
    d = Gown(); m = M(); f3 = (1.75, 1.6, 1.5); r, z = prof(np.linspace(0, 1.50, 70)); a = np.linspace(-math.pi, math.pi, 145); w = 1 + .055 * np.sin(31 * a + 1.5 * noise1(a * 5, 3)); q = (r + .012)[:, None] * w; q[:, -1] = q[:, 0]; m.put(k.grid(np.stack([q * np.sin(a), MID(z)[:, None] - q * flat(z)[:, None] * np.cos(a), np.repeat(z[:, None], len(a), 1)], -1), .74))      # 最里头一层衬裙：裙片错开的缝里露出来的是它
    d.panel(-94, 96, [(0, 1.42), (.2, 1.55), (.42, 1.46), (.68, 1.58), (1, 1.43)], folds=17, seed=1, fine=.55); d.panel(50, 198, [(0, 1.44), (.3, 1.57), (.6, 1.48), (1, 1.45)], folds=12, seed=2, fine=.55); d.panel(162, 312, [(0, 1.45), (.35, 1.53), (.65, 1.58), (1, 1.43)], folds=12, seed=3, fine=.55)
    d.panel(-120, 4, [(0, .72), (.2, 1.16), (.42, .84), (.64, 1.42), (.82, 1.00), (1, .62)], folds=9, off=.022, seed=4, full=f3, top=.03); d.panel(-2, 122, [(0, .54), (.22, .92), (.46, .66), (.72, 1.24), (1, .74)], folds=9, off=.024, seed=5, full=f3, top=.03)
    d.panel(-108, 30, [(0, .30), (.18, .56), (.36, .36), (.6, .70), (.8, .42), (1, .24)], folds=9, off=.044, seed=6, full=f3, top=.03, notch=6); d.panel(22, 118, [(0, .22), (.3, .52), (.6, .30), (.85, .46), (1, .28)], folds=7, off=.044, seed=7, full=f3, top=.03, notch=5)
    for i, (x, T) in enumerate(d.run()): m.add(sk.smooth(x, np.c_[T, T[:, 2]], 7 if i < 3 else 2, .45).astype(float), T)
    return m


def bodice(D):
    """上身：一圈圈斜着缠紧的布，从胸口一直缠到胯，盖住原来衣服的花边。把身子一层层切开，凹处绷平，再加上布边。"""
    import trimesh
    from scipy.spatial import ConvexHull
    v, f = D['torso']; t = trimesh.Trimesh(v - HIP, f, process=False); z = np.linspace(1.615, 2.150, 78); a = np.linspace(-math.pi, math.pi, 181); d = np.stack([np.sin(a), -np.cos(a), 0 * a], 1); R = np.zeros((len(z), len(a)))
    for i, h in enumerate(z):
        c = A(0, float(MID(h)) if h < 1.80 else -.046, h); q = min(h, 2.30); q = max(q, 1.80); r = np.full(len(a), .05); L, ix, _ = t.ray.intersects_location(np.tile(c * A(1, 1, 0) + A(0, 0, q), (len(a), 1)), d, multiple_hits=True); np.maximum.at(r, ix, np.hypot(*(L - c)[:, :2].T)); r = np.minimum(r, .235 if h > 2.03 else .20)
        if h < 1.80: e, _ = np.interp(h, Z_[::-1], R_[::-1]), 0; r = r * ss(1.70, 1.80, h) + (1 - ss(1.70, 1.80, h)) * (e + .030) / np.sqrt(np.sin(a) ** 2 + (np.cos(a) / flat(h)) ** 2)
        P = d[:, :2] * r[:, None]; H = P[ConvexHull(P).vertices]; E = np.roll(H, -1, 0) - H; n = np.stack([E[:, 1], -E[:, 0]], 1); k_ = (n * H).sum(1); g = d[:, :2] @ n.T; R[i] = np.where(g > 1e-9, k_[None] / np.maximum(g, 1e-9), 1e9).min(1)
    for _ in range(3): R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
    from scipy.ndimage import map_coordinates
    R[:, -1] = R[:, 0]; T, F = np.meshgrid(np.linspace(0, 1, 150), np.linspace(-math.pi, math.pi, 289), indexing='ij'); top = 2.100 + .020 * np.cos(2 * F + math.pi) * (np.abs(F) < 1.6) - .025 * np.exp(-(F / .25) ** 2) + .004 * noise1(np.cos(F) * 5 + np.sin(F) * 3, 66); low = 1.655 + .020 * np.sin(5 * F) + .018 * noise1(np.cos(F) * 4 + np.sin(F) * 5, 65); Z = low + (top - low) * T
    c = (Z - 1.6) / .060 + .95 * np.sin(F * .5 + .5) * np.cos(F * .5) * 1.6 + .34 * np.sin(F + 1.0) + .18 * noise1(F * 1.2 + Z * 9, 61); saw = c - np.floor(c); lay = .013 * ss(0, .16, saw) * (1 - .55 * saw) + .0045 * noise1(c * 5.2 + .4 * noise1(F * 3, 62), 63) + .003 * noise1(c * 11 + F, 64) + .012 * ss(1.76, 1.66, Z); lay[0] = -.05; lay[-1] = -.03; lay[:, -1] = lay[:, 0]
    y0 = np.where(Z < 1.80, MID(Z), -.046); q = map_coordinates(R, [(Z - z[0]) / (z[1] - z[0]), (F + math.pi) / (a[1] - a[0])], order=1, mode='nearest') + lay; return M().put(k.grid(np.stack([q * np.sin(F), y0 - q * np.cos(F), Z], -1)))


HOOKS = []                                      # 脸上的线从哪里往外扯：(真人尺寸的点, 往哪边)
FACE = os.environ.get('STATUE_FACE', '碎')      # 有：照图，闭着眼的脸；无：照提示词，磨平了的一张空脸；碎：脸裂成几片，被线从里头扯开，悬在前面
def face(D, B):
    """换脸。头的坐标：前 f、她的左 s、上 u，原点在脖子根。返回另外要加的 (网格, 材质)。"""
    if FACE == '有': return []
    o, R = B['head']; E = np.stack([A(R[1, i], -R[0, i], R[2, i]) for i in range(3)]); m = k.refine(M().add(*D['head']), .0045, lambda c: (np.hypot(((c - o) @ E.T)[..., 1] / .066, (((c - o) @ E.T)[..., 2] - .078) / .100) < 1.5) & (((c - o) @ E.T)[..., 0] > .03)); v, _, f, _ = m.arrays(); D['head'] = (v, f); q = (v - o) @ E.T; F, s_, u = q.T; back = lambda P: np.asarray(P) @ E + o - HIP; th = np.arctan2(u - .078, s_); rho = np.hypot(s_ / .066, (u - .078) / .100); egg = .052 + .094 * np.sqrt(np.clip(1 - (s_ / .098) ** 2 - ((u - .075) / .150) ** 2, 0, 1))
    if FACE == '无': m = ss(1.14, .80, rho) * (F > .02) * (F < egg + .030); q[:, 0] = F + (egg - F) * m; D['head'] = (q @ E + o, f); return []
    from trimesh.intersections import slice_faces_plane
    from scipy.spatial import ConvexHull
    g = rng(12); c = q[f].mean(1); skin = (rho[f].min(1) < 1.45) & (c[:, 0] > .070) & (c[:, 0] < .052 + .094 * np.sqrt(np.clip(1 - (c[:, 1] / .098) ** 2 - ((c[:, 2] - .075) / .150) ** 2, 0, 1)) + .026)
    wave = lambda P: np.stack([0 * P[:, 0], .0050 * noise1(P[:, 2] * 34, 21) + .0022 * noise1(P[:, 2] * 110, 22), .0050 * noise1(P[:, 1] * 34, 23) + .0022 * noise1(P[:, 1] * 110, 24)], 1)      # 裂口不是直线
    def bend(P): return P + wave(P)
    def unbend(P):
        X = P
        for _ in range(6): X = P - wave(X)
        return X
    def cutter(m, planes):
        """一刀刀切：planes 是 [(法向 (s, u), 过哪一点 (s, u))]，留法向那一边。"""
        for n, o_ in planes:
            if not len(m[1]): break
            m = slice_faces_plane(m[0], m[1], np.r_[0., n], np.r_[0., o_])[:2]
        return m
    t = np.linspace(0, math.tau, 12)[:-1] + g.uniform(-.16, .16, 11); r = g.uniform(.90, 1.16, 11); H = np.stack([.066 * r * np.cos(t), .078 + .100 * r * np.sin(t)], 1); H = H[ConvexHull(H).vertices]; E_ = np.roll(H, -1, 0) - H; inn = [(np.array([-e[1], e[0]]) / np.hypot(*e), h) for e, h in zip(E_, H)]; W = (bend(q), f[skin])
    rest = [cutter(W, [(-inn[i][0], inn[i][1])] + inn[:i]) for i in range(len(inn))]; V, F_, n_ = [q], [f[~skin]], len(q)
    for v_, f_ in rest:
        if len(f_): V.append(unbend(np.asarray(v_))); F_.append(np.asarray(f_) + n_); n_ += len(v_)
    D['head'] = (np.vstack(V) @ E + o, np.vstack(F_)); face_ = cutter(W, inn)
    T, A_ = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, math.tau, 49), indexing='ij'); R_in = 1.16 - .66 * T ** 1.4; cave = M().put(k.grid(np.stack([.112 - .150 * np.sin(T * math.pi / 2), R_in * .066 * np.cos(A_), .078 + R_in * .100 * np.sin(A_)], -1)[::-1], (.10 - .07 * T[::-1]).ravel()), back)      # 里头是空的，黑的
    # 六片：(中心 s, u)，往前、往她左边、往上挪多少，歪几度。左半边还留在脸上，右半边被扯开
    SHARD = (((-.046, .136), (.008, -.010, .010), 3), ((.022, .162), (.032, .018, .034), 10), ((-.032, .060), (.006, -.008, -.001), 3), ((.030, .098), (.052, .030, .012), 10), ((.056, .038), (.060, .054, -.012), 16), ((-.010, -.002), (.020, .002, -.020), 6)); P0 = A(*[z[0] for z in SHARD]); shard, thread = M(), M()
    for i, (_, mv, deg) in enumerate(SHARD):
        near = [(unit(P0[i] - P0[j]), (P0[i] + P0[j]) / 2 + unit(P0[i] - P0[j]) * .0016) for j in range(len(P0)) if j != i]; v_, f_ = cutter(face_, near)
        if len(f_) < 4: continue
        K_ = np.round(np.asarray(v_) / 2e-5).astype(np.int64); _, ix, inv = np.unique(K_, axis=0, return_index=True, return_inverse=True); P = unbend(np.asarray(v_)[ix]); T_ = inv.ravel()[np.asarray(f_)]; T_ = T_[(T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 2] != T_[:, 0])]; m = P.mean(0); ax = unit(np.cross(A(1, 0, 0), A(0, mv[1], mv[2])) + A(.3, 0, 0)); an = math.radians(deg); K = A((0, -ax[2], ax[1]), (ax[2], 0, -ax[0]), (-ax[1], ax[0], 0)); Rm = np.eye(3) + math.sin(an) * K + (1 - math.cos(an)) * K @ K; P = (P - m) @ Rm.T + m + A(*mv); n = len(P); Pb = P - A(.011, 0, 0) - (P - P.mean(0)) * A(0, .03, .03)
        e, cnt = np.unique(np.sort(np.vstack([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]), 1), axis=0, return_counts=True); one = {tuple(x) for x in e[cnt == 1]}; rim = A(*[(x, y) for t_ in T_ for x, y in ((t_[0], t_[1]), (t_[1], t_[2]), (t_[2], t_[0])) if (min(x, y), max(x, y)) in one]).astype(int); shard.add(back(P), T_); shard.add(back(Pb), T_[:, ::-1], .55); shard.add(back(np.vstack([P, Pb])), np.vstack([np.c_[rim[:, 1], rim[:, 0], rim[:, 0] + n], np.c_[rim[:, 1], rim[:, 0] + n, rim[:, 1] + n]]), .80)
        for j in g.choice(rim[:, 0], 4): w = P[j]; z = A(-.01, g.normal(0, .010), .08 + g.normal(0, .016)); thread.put(tube(back(np.stack([z, (z + w) / 2 + A(0, 0, .002), w])), .0010, 5))      # 从里头牵着每一片
        d = P[rim[:, 0]] @ A(0, mv[1], mv[2]); HOOKS.extend((back(w), 1 if mv[1] > 0 else -1) for w in P[rim[:, 0]][np.argsort(d)[[-1, -len(d) // 5, -len(d) // 3][:3 if mv[1] > .03 else 2]]])
    for _ in range(8): a = g.uniform(0, math.tau); z = A(-.02, g.normal(0, .02), .08 + g.normal(0, .03)); w = z + A(.13, .050 * math.cos(a), .070 * math.sin(a)); thread.put(tube(back(np.stack([z, w])), .0010, 5)); HOOKS.append((back(w), 1 if math.cos(a) > -.3 else -1))      # 从空壳里头直接拉出去的
    return [(cave, '像'), (shard, '像'), (thread, '银线')]


def sleeve(B, q, seed):
    """一条长袖：布一圈圈斜着缠在胳膊上，从肩头里头一直缠到手腕，袖口撕开。"""
    u_, f_, h_ = (B[n + '_' + q][0] for n in ('uarm', 'farm', 'hand')); neck = B['neck'][0]; P = k.curve(np.array([u_ + (neck - u_) * .42 + A(0, 0, .010), u_ + A(0, 0, .012), u_ * .5 + f_ * .5, f_, f_ * .5 + h_ * .5, h_ - A(0, 0, .015)]), 110); T = unit(np.gradient(P, axis=0)); s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s_[-1]; e1 = unit(np.cross(T, A(0, 1, 0))); e2 = np.cross(T, e1); a = np.linspace(-math.pi, math.pi, 73); d = np.cos(a)[None, :, None] * e1[:, None] + np.sin(a)[None, :, None] * e2[:, None]
    R = np.interp(s_, [0, L - .72, L - .63, L - .50, L - .34, L - .22, L], [.040, .056, .058, .049, .043, .044, .032])[:, None]; S, F = np.meshgrid(s_, a, indexing='ij'); c = S / .054 + .85 * np.sin(F + .6 + S * 6) + .75 * noise1(np.cos(F) * .8 + S * 11, seed) + F / math.tau; saw = c - np.floor(c); lay = .0046 * ss(0, .14, saw) * (1 - .8 * saw) * (.4 + 1.2 * np.clip(noise1(S * 8 + np.sin(F) * 1.3, seed + 3) + .4, 0, 1)) + .0024 * noise1(c * 2.3 + np.sin(F) * 1.7 + S * 13, seed + 1) + .0016 * noise1(np.cos(F) * 4 + S * 40, seed + 2); lay[:, -1] = lay[:, 0]; X = P[:, None] + d * (R + lay)[..., None]; m = M().put(k.grid(X)); m.put(k.grid(np.stack([X[-1], P[-1] + d[-1] * .024 - T[-1] * .02], 0))); g = rng(seed)
    for i in range(9):                                                                                                      # 袖口撕开的几缕
        u = int(g.integers(0, 72)); l = g.uniform(.03, .10); w = g.uniform(.008, .018); t = np.linspace(0, 1, 7); C = X[-2, u] + d[-1, u] * .003 + np.outer(t * l, unit(T[-1] + A(0, 0, -.6))) + np.outer(.010 * t ** 2, d[-1, u]) + np.outer(.006 * noise1(t * 3, seed + i), e1[-1]); across = np.cross(T[-1], d[-1, u]); wd = w * (1 - t ** 1.6) + .0008; G = np.stack([C - np.outer(wd, across), C + d[-1, u] * .003, C + np.outer(wd, across)], 1); m.put(k.grid(G)); m.put(k.grid(G[:, ::-1] - d[-1, u] * .002))
    return m


def slim(V):
    """肩膀和胳膊往里收，照图；头不动。"""
    V = np.array(V, float); z = V[:, 2]; V[:, 0] *= 1 - .115 * ss(1.55, 1.95, z) * ss(2.24, 2.13, z) - .055 * ss(1.55, 1.35, z); return V


def shape():
    """整尊像，真人尺寸：{材质: 网格}。"""
    global EXTRA; HOOKS.clear(); D, B = figure.body(); EXTRA = face(D, B); body = M(); arms = [sleeve(B, q, i) for q, i in (('L', 71), ('R', 81))]
    for q in 'LR': v, f = D['arm_' + q]; D['arm_' + q] = (v, f[v[f][:, :, 2].min(1) < B['hand_' + q][0][2] + .03])                       # 胳膊藏在袖子里，只留手
    v, f = D['torso']; c = v[f].mean(1); off = np.min([np.linalg.norm(c - (B['uarm_' + q][0] * (1 - t) + B['farm_' + q][0] * t), axis=1) for q in 'LR' for t in np.linspace(-.05, 1.25, 28)], 0); D['torso'] = (v, f[~((off < .17) & (np.abs(c[:, 0] + .01) > np.where(c[:, 2] > 2.08, .185, .155)))])      # 原来那件的短袖和荷叶边不要
    [body.add(v - HIP, f if n not in ('torso', 'under') else f[v[f][:, :, 2].max(1) > 1.86]) for n, (v, f) in D.items()]; [body.put(m, lambda V: V - HIP) for m in arms]; g = gown(); g.put(bodice(D)); body = M().put(body, slim); g = M().put(g, slim); EXTRA = [(M().put(m, slim), x) for m, x in EXTRA]; HOOKS[:] = [(slim(np.asarray(o)[None])[0], q) for o, q in HOOKS]; return body, g, {n: (o - HIP, R) for n, (o, R) in B.items()}


def place(V): c, s_ = math.cos(YAW), math.sin(YAW); V = np.asarray(V, float) * SCALE; return np.stack([c * V[:, 0] - s_ * V[:, 1] + p.S[0], s_ * V[:, 0] + c * V[:, 1] + p.S[1], V[:, 2]], 1)


def parts():
    b, g, B = shape(); return {'雕像_身子': Part('雕像', [(M().put(b, place), '像')] + [(M().put(m, place), x) for m, x in EXTRA]), '雕像_裙': Part('雕像', [(M().put(g, place), '像裙')])}


if __name__ == '__main__':
    from PIL import Image
    import time; t = time.time(); b, g, B = shape(); print(round(time.time() - t, 1), 's', b.n, g.n); m = M().put(b).put(g); V, Q = m.quads(); V = V * 100; N = sk.normals(V, Q); a = sk.ao(V, Q, N); ims = []
    for yaw, W, cx, cz, sc in ((0, 620, 0, 135, 3.5), (-35, 620, 0, 135, 3.5), (0, 760, 0, 205, 9.5)): S = sk.Shot(V, Q, yaw, 4, W, 1000, cx, cz, sc); ims.append(S.image(sk.clay(S, N, a, key=(.6, -.55, .6)), (40, 42, 48)))
    Image.fromarray(sk.strip(ims)).save(sys.argv[1])
