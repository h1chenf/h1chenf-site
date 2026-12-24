"""盖在东西上的布：布山、雕像脚下的布堆、柱脚都用它。按布垂在坡上的样子直接捏，不模拟：模拟出来的布躺在坡上会塌成一张皱纸。
一层一层来：先摆最底下的，摆完把布的高低补进地形里，下一层就落在它上头，所以不会穿、也不会漏底。
  扇 fan：从一个揪起来的点往下淌，褶子越往下越宽，淌到地上就摊开      兜 swag：两头挂住，当中坠成一兜一兜的弯      团 lump：随手扔的一小团"""
import math, numpy as np
import kit as k
from kit import M, rng, ss, noise1, unit
from cloths import ragged
from scipy.ndimage import gaussian_filter, maximum_filter, map_coordinates
A = lambda *a: np.array(a, float)


class Ground:
    """布落上去的面：一张高低图 Z；S 是把小坑抹平的那张，布绷在坑上头，不钻进去。"""
    def __init__(s, lo, hi, f, step=.05): s.lo, s.step = A(*lo), step; n = np.ceil((A(*hi) - s.lo) / step).astype(int) + 1; X, Y = np.meshgrid(s.lo[0] + np.arange(n[0]) * step, s.lo[1] + np.arange(n[1]) * step, indexing='ij'); s.Z = gaussian_filter(f(X, Y), 1); s.soft()
    def soft(s): s.S = np.maximum(gaussian_filter(s.Z, .16 / s.step), gaussian_filter(np.maximum(s.Z, gaussian_filter(s.Z, .30 / s.step)), 1.2))
    def at(s, x, y, soft=True): x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float)); return map_coordinates(s.S if soft else s.Z, [(x.ravel() - s.lo[0]) / s.step, (y.ravel() - s.lo[1]) / s.step], order=1, mode='nearest').reshape(x.shape)
    def down(s, x, y, r=.30): return A(s.at(x - r, y) - s.at(x + r, y), s.at(x, y - r) - s.at(x, y + r)) / (2 * r)      # 往下坡的方向，长短是坡度
    def lay(s, Xs):
        """把盖好的布补进地形。"""
        H = np.full(s.Z.shape, -1e3)
        for X in Xs: i, j = (np.round((X[:, a] - s.lo[a]) / s.step).astype(int) for a in (0, 1)); ok = (i >= 0) & (j >= 0) & (i < H.shape[0]) & (j < H.shape[1]); np.maximum.at(H, (i[ok], j[ok]), X[ok, 2])
        s.Z = np.maximum(s.Z, gaussian_filter(np.maximum(maximum_filter(H, 3), s.Z), .8)); s.soft()
    def one(s, x, y):
        """只问一点，走路的时候用，快。"""
        x, y = (x - s.lo[0]) / s.step, (y - s.lo[1]) / s.step; n, m = s.S.shape; x, y = min(max(x, 0), n - 1.001), min(max(y, 0), m - 1.001); i, j = int(x), int(y); u, v = x - i, y - j; S = s.S; return float((S[i, j] * (1 - u) + S[i + 1, j] * u) * (1 - v) + (S[i, j + 1] * (1 - u) + S[i + 1, j + 1] * u) * v)
    def way(s, x, y, L, head=None, turn=2.2, sway=0.0, seed=0, step=.05, r=.30, climb=9.):
        """从 (x, y) 往下坡走 L 米的路，左右带一点晃。head：一开始朝哪（0 是朝镜头，正的往右）；没有就顺着坡。climb：比走过的最低处高出这么多就停，布不会爬到别的尖上去。"""
        x, y = float(x), float(y); P = [(x, y)]; l = 0.; d = None if head is None else (math.sin(head), -math.cos(head)); z = low = s.one(x, y); bend = sway * noise1(np.arange(400) * step * .9 + seed * 3.7, 5)
        while l < L and len(P) < 400:
            gx, gy = (s.one(x - r, y) - s.one(x + r, y)) / (2 * r), (s.one(x, y - r) - s.one(x, y + r)) / (2 * r); m = math.hypot(gx, gy)
            if d is None: d = (gx / m, gy / m) if m > .02 else (0., -1.)
            elif m > 1e-6: q = min(1, turn * step * min(m, 1.2)); ex, ey = d[0] + (gx / m - d[0]) * q, d[1] + (gy / m - d[1]) * q; w = math.hypot(ex, ey) or 1.; d = (ex / w, ey / w)
            a = float(bend[len(P) - 1]); c, w = math.cos(a), math.sin(a); x, y = x + (d[0] * c - d[1] * w) * step, y + (d[0] * w + d[1] * c) * step; z1 = s.one(x, y); low = min(low, z1)
            if z1 > low + climb and len(P) > 3: break
            l += math.hypot(step, z1 - z); z = z1; P.append((x, y))
        P = np.array(P); return np.c_[P, s.at(P[:, 0], P[:, 1])]


def ridge(a, p=1.5): """一道褶：峰窄谷宽，0..1。薄绸子搭着就是这样，峰谷一样圆会像一把面条。"""; return (.5 + .5 * np.cos(math.tau * a)) ** p


def pleats(Q, V, n, seed, f, k2=2.2, loose=0.0):
    """两级褶子：几道粗的定大势，里头再分细的。褶子有的挤在一处、有的摊得很开，走着走着并掉一道、又冒出一道；间距一匀就成了贝壳和梳子。返回 (高低 0..1, 粗褶的峰)。"""
    u = np.linspace(0, 1, 97); den = np.exp((.95 + .55 * loose) * noise1(u * n * .42 + 3, seed + 20) + (.45 + .35 * loose) * noise1(u * n * 1.1, seed + 21)); c = np.r_[0, np.cumsum((den[1:] + den[:-1]) / 2)]; den = den / (c[-1] / 96); lay = np.interp(Q, u, den); wide = np.clip(lay ** -.85, .45, 1.7); go = max(1., n / 5)
    a = n * np.interp(Q, u, c / c[-1]) + go * (.60 * noise1(V * .75 + Q * 1.9, seed + 3) * ss(.05, .5, f) + .30 * noise1(V * 1.9 - Q * 4.1, seed + 4) * ss(.1, .6, f)); i = np.floor(a + .5); hi = np.clip(.80 + .85 * noise1(i * 1.7 + V * .85, seed + 7), .10, 1.35); big = ridge(a, 1.35 + .5 * noise1(i * 2.3, seed + 10)) * hi; b = k2 * a + .8 * noise1(V * 1.1 + Q * 6, seed + 6) + .4 * noise1(V * 2.9 - Q * 9, seed + 8); fine = ridge(b, 1.6) * np.clip(.45 + .75 * noise1(b * .37 + V * .8, seed + 9), 0, 1.2)
    x = 1.1 * a + V * (2.6 + 1.2 * noise1(Q * 2, seed + 12)) + .8 * noise1(V * 1.3 + Q * 2.2, seed + 13); kink = ridge(x, 2.2) * ss(.05, .55, noise1(V * 1.05 + Q * 3.1, seed + 14)) * ss(.1, .3, f)                      # 斜着的短褶：布拐弯、被压住的地方才有
    return (.72 * big + .30 * fine + .30 * kink * (1 - .5 * big)) * wide + .16 * noise1(V * 1.3 + Q * 2.4, seed + 11), ridge(a, 1.0)


s_at = lambda G, x, y: float(G.one(x, y))
def fan(G, x, y, L, seed, W=(.35, 1.7), **kw):
    """从一点揪起来往下淌的一块布，参数看 _fan。底下要是个尖、或者一道窄脊，布的两边够不着坡，会撑成一口光溜溜的钟：那就改窄，还不行就不要这块。"""
    for q in (1, .5, .25):
        m, bad = _fan(G, x, y, L, seed, (W[0] * q, W[1] * q), **kw)
        if bad < .06: return m
    return M()


def _fan(G, x, y, L, seed, W=(.35, 1.7), n=6, head=None, turn=2.2, amp=.72, sway=.35, zig=.26, up=.02, lean=.34, res=11, step=.07, tips=(2, 5), cap=.12, hem=0.0, drop=None, fine=1.0, loose=0.0, top=None, tip=0.0):
    """从 (x, y) 揪起来的一点往下淌 L 米。W：上头、下头多宽；n：几道粗褶；amp：褶子多深（占一道褶宽的几成）；res：一道粗褶分几格；hem：下摆掖进去几成（1 是全掖进别的布里，看不到边）；
    fine：布料的细节缩到几分之几（小块的布，掖进去的边、晃动都要跟着小）；loose：褶子多不匀，1 是有的挤成一束、有的摊平；drop：(H, r0, r1) 先从离地 H 米高的地方挂下来，离 (x, y) 从 r0 到 r1 米远，落地以后再顺着坡淌；top：尖顶在多高（给了就不管 H）；tip：尖上再伸出一根多长的细梢。返回 (网格, 有几成的点够不着坡)。"""
    g = rng(seed); head = head if head is not None or not drop else 0.; drop = (max(top - s_at(G, x, y), .22), *drop[1:]) if drop and top is not None else drop; o_ = A(x, y); H, r0, r1 = drop or (0, 0, 0); e = A(math.sin(head), -math.cos(head)) if drop else A(0, 0); P = G.way(*(o_ + e * r1), L, head, turn=turn, sway=sway, seed=seed % 997, step=.05 * max(fine, .5), r=.30 * max(fine, .4), climb=max(.24 * fine, .05)); hz = np.zeros(len(P))
    if drop: u = np.linspace(0, 1, int(H / .05) + 2)[:-1]; c = o_ + e * (r0 + (r1 - r0) * u ** 1.5)[:, None]; zc = G.at(c[:, 0], c[:, 1]); hz = np.r_[H * (1 - u) + (P[0, 2] - zc) * u ** 3, hz]; P = np.r_[np.c_[c, zc], P]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P + np.c_[0 * hz, 0 * hz, hz], axis=0), axis=1))]; L = min(L + H, s[-1]); nq, nv = n * res + 1, max(10, int(L / step)); u, l = ragged(1.0, g, zig, tips=tips); q = np.linspace(0, 1, nq); Q, V = np.meshgrid(q, np.linspace(0, 1, nv)); V = V * np.interp(q, u, l)[None] * L
    at = lambda v: np.stack([np.interp(v, s, P[:, a]) for a in range(2)], -1); D = unit(at(V + .15 * fine) - at(np.maximum(V - .15 * fine, 0)) + 1e-9); side = np.stack([-D[..., 1], D[..., 0]], -1); f = V / L; f1 = np.clip((V - H) / max(L - H, .1), 0, 1); w0 = W[0] if not drop else np.minimum(W[0] + 2.1 * (r0 + (r1 - r0) * np.clip(V / max(H, .1), 0, 1) ** 1.5), W[1]); wide = w0 + (W[1] - w0) * f1 ** .72 * (1 + .10 * noise1(f * 3, seed + 1)); c = Q - .5; bow = c * (1 + .16 * noise1(V * 1.1 / fine + 3 * np.sign(c), seed + 2))
    w, big = pleats(Q, V / fine, n, seed, f, loose=loose); pit = wide / n; h = np.minimum(pit * amp, cap) * (.55 + .45 * ss(.0, .18, f)); tuck = ss(0, .07, Q) * ss(1, .93, Q); fall = np.interp(V, s, hz); up_ = ss(0, .35, fall)                      # 还挂着的那一截：往外鼓，不往上
    xy = at(V) + side * (bow * wide + g.choice([-1, 1]) * lean * pit * (big - .5) * ss(.05, .3, f))[..., None] - D * (up_ * (bow * wide) ** 2 / np.maximum(wide, .2) * 1.1)[..., None]; zc = np.interp(V, s, P[:, 2]); far = np.abs(bow * wide); z0 = G.at(xy[..., 0], xy[..., 1]); z = np.clip(z0, zc - .25 * fine - 2.0 * far, zc + .12 * fine + .9 * far); on = up_ < .5; bad = float((np.abs(z - z0)[on] > .03 * fine).mean()) if on.any() else 0.                      # 旁边要是立着一个尖、或者断下去一道崖，不跟着爬上去、也不垂直拉下去
    z = z + (zc - z) * up_ + fall; d = max(.16 * fine, .07); gx, gy = (G.at(xy[..., 0] + d, xy[..., 1]) - G.at(xy[..., 0] - d, xy[..., 1])) / (2 * d), (G.at(xy[..., 0], xy[..., 1] + d) - G.at(xy[..., 0], xy[..., 1] - d)) / (2 * d); N = unit(np.stack([-gx, -gy, 1 + 0 * gx], -1)); N = unit(N * (1 - up_[..., None]) + np.concatenate([D, .15 + 0 * D[..., :1]], -1) * up_[..., None])
    o = (up * fine + h * w) * tuck - .05 * fine * (1 - tuck) - .10 * fine * ss(.10 * fine, 0, V) - (h * w * .55 * (1 - hem) + (h * w + .07 * fine) * hem) * ss(.72, 1, f); X = np.concatenate([xy, z[..., None]], -1) + N * o[..., None]; m = M().put(k.grid(X[:, ::-1], (.54 + .50 * np.clip(w, 0, 1))[:, ::-1].ravel()))
    if tip: t = np.linspace(0, 1, 7); a = np.linspace(0, math.tau, 7); b = g.normal(0, .16, 2) * tip; c = X[0].mean(0) - A(0, 0, .30 * tip); r = (.030 * fine / .42 * (1 - t) ** .8 + .003)[:, None]; m.put(k.grid(np.stack([c[0] + (b[0] * t ** 1.6)[:, None] + r * np.cos(a), c[1] + (b[1] * t ** 1.6)[:, None] + r * np.sin(a), np.repeat((c[2] + 1.3 * tip * t)[:, None], 7, 1)], -1)[::-1], .9))
    return m, bad


def hang(P, across, W, seed, n=5, amp=.54, zig=.14, lean=.30, res=16, step=.07, cap=.15, tips=(3, 6), up=.015, tuck=.05, hem=0.0):
    """沿着一条三维的路铺布：挂在墙上、从台沿翻下来的都用它。P：路上的点，从上到下；across：布的横向，从正面看朝右；W：[(走到几成, 多宽), ...]。"""
    g = rng(seed); P = k.curve(np.asarray(P, float), 120) if len(P) < 50 else np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = s[-1]; E = unit(np.broadcast_to(np.asarray(across, float), P.shape)); nq, nv = n * res + 1, max(10, int(L / step)); u, l = ragged(1.0, g, zig, tips=tips); Q, V = np.meshgrid(np.linspace(0, 1, nq), np.linspace(0, 1, nv)); V = V * np.interp(Q, u, l) * L; f = V / L
    pick = lambda B, v: np.stack([np.interp(v, s, B[:, a]) for a in range(3)], -1); D = unit(pick(P, V + .06) - pick(P, np.maximum(V - .06, 0))); side = unit(pick(E, V)); N = unit(np.cross(D, side)); wide = np.interp(f, *np.array(W, float).T) * (1 + .10 * noise1(f * 4, seed + 1)); w, big = pleats(Q, V, n, seed, .1 + f); pit = wide / n; h = np.minimum(pit * amp, cap); t = ss(0, .06, Q) * ss(1, .94, Q)
    X = pick(P, V) + side * ((Q - .5) * wide + g.choice([-1, 1]) * lean * pit * (big - .5) * ss(.03, .2, f))[..., None] + N * ((up + h * w) * t - tuck * (1 - t) - (h * w + tuck) * hem * ss(.75, 1, f))[..., None]; return M().put(k.grid(X[:, ::-1], (.54 + .50 * np.clip(w, 0, 1))[:, ::-1].ravel()))


def swag(G, a, b, D, seed, m=4, amp=.34, lean=.35, top=.12, res=15, nu=44, cap=.13):
    """两头挂在坡上 a、b 两点，当中坠下去 D 米（顺着坡量），折成 m 道弯。"""
    g = rng(seed); a, b = A(*a), A(*b); mid = (a + b) / 2; d = G.down(*mid, r=.45); sl = float(np.hypot(*d)); d = unit(d) if sl > .02 else A(0, -1); L = np.hypot(*(b - a)); u = np.linspace(0, 1, nu); nw = m * res + 1; w = np.linspace(0, 1, nw); W, U = np.meshgrid(w, u, indexing='ij'); hang = (4 * U * (1 - U)) ** .80; skew = .5 + g.uniform(-.14, .14); hang = np.interp(U.ravel(), [0, skew, 1], [0, .5, 1]).reshape(U.shape); hang = (4 * hang * (1 - hang)) ** .8
    f, _ = pleats(W, U * L, m, seed, .5 + 0 * W); depth = (top + (D - top) * W * (1 + .16 * noise1(U * 4, seed + 2) * W)) * hang + .10 * W * (1 - hang); plan = depth / math.sqrt(1 + sl * sl); pit = D / m * (.25 + .75 * hang); xy = a + (b - a) * U[..., None] + d * (plan + lean * pit * (f - .5) * .6)[..., None]; end = ss(0, .05, U) * ss(1, .95, U)
    z = G.at(xy[..., 0], xy[..., 1]); e = .16; gx, gy = (G.at(xy[..., 0] + e, xy[..., 1]) - G.at(xy[..., 0] - e, xy[..., 1])) / (2 * e), (G.at(xy[..., 0], xy[..., 1] + e) - G.at(xy[..., 0], xy[..., 1] - e)) / (2 * e); N = unit(np.stack([-gx, -gy, 1 + 0 * gx], -1)); o = .02 + np.minimum(pit * amp, cap) * f * (.35 + .65 * end) - .09 * ss(.08, 0, W)
    X = np.concatenate([xy, z[..., None]], -1) + N * o[..., None]; m_ = k.grid(X, (.54 + .50 * np.clip(f, 0, 1)).ravel()); V, F, _, _ = m_.arrays(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).sum(0); return M().put(m_ if n[2] > 0 else k.grid(X[:, ::-1], (.54 + .50 * np.clip(f, 0, 1))[:, ::-1].ravel()))


def lump(G, x, y, r, seed, h=.5, n=7):
    """随手扔下的一小团：褶子从当中拧着往外散，边上贴地。"""
    g = rng(seed); t = np.linspace(0, 1, 14); th = np.linspace(0, math.tau, n * 8 + 1); T, F = np.meshgrid(t, th, indexing='ij'); R = r * T * (1 + .22 * noise1(np.cos(F) * 1.4 + 2, seed) + .16 * noise1(np.sin(F) * 1.9 + 5, seed + 1)); sq = g.uniform(.6, .95); a = g.uniform(0, 3); c, s = math.cos(a), math.sin(a); X, Y = R * np.cos(F), R * np.sin(F) * sq; ph = n * F / math.tau + g.uniform(-1.3, 1.3) * T + .5 * noise1(np.cos(F) * 2 + T * 2, seed + 2); f = ridge(ph); bump = h * r * (1 - T ** 2) ** .8 * (.75 + .35 * noise1(X / r * 1.6 + 1, seed + 3)); xy = np.stack([x + c * X - s * Y, y + s * X + c * Y], -1); z = G.at(xy[..., 0], xy[..., 1]) + bump + .20 * r * T * (1 - T * .55) * f - .03 * T
    X = np.concatenate([xy, z[..., None]], -1); X[:, -1] = X[:, 0]; return M().put(k.grid(X[::-1], (.54 + .50 * np.clip(f, 0, 1))[::-1].ravel()))


def whole(Q, n, least=40):
    """删掉埋着的面以后，零零碎碎剩下的小渣不要。"""
    if not len(Q): return Q
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    c, l = connected_components(coo_matrix((np.ones(3 * len(Q)), (np.r_[Q[:, 0], Q[:, 1], Q[:, 2]], np.r_[Q[:, 1], Q[:, 2], Q[:, 3]])), shape=(n, n)), directed=False); return Q[np.bincount(l[Q[:, 0]], minlength=c)[l[Q[:, 0]]] >= least]


def seen(Vs, eyes, tol=.24, deep=60):
    """站到每个镜头里看一眼，露在外头的点才留。eyes：[(镜头 x, y, z, 一个像素多宽（弧度）, 画面半宽, 半高（正切）)]。每个镜头一张粗的深浅图，比这一格最前头那层深不到 tol 米的都算看得见；边上的格子放宽，宁可多留。"""
    n = np.r_[0, np.cumsum([len(v) for v in Vs])]; V = np.concatenate(Vs).astype(np.float32); ok = np.zeros(len(V), bool)
    for x, y, z, e, U, W in eyes:
        d = V[:, 1] - y; i = np.flatnonzero((d > .3) & (d < deep)); u, v = (V[i, 0] - x) / d[i], (V[i, 2] - z) / d[i]; q = (np.abs(u) < U) & (np.abs(v) < W); i, u, v = i[q], u[q], v[q]
        if not len(i): continue
        a, b = ((u + U) / e).astype(np.int64), ((v + W) / e).astype(np.int64); m = int(2 * W / e) + 2; c = a * m + b; B = np.full((int(2 * U / e) + 2, m), np.inf, np.float32); np.minimum.at(B.reshape(-1), c, d[i]); ok[i] |= d[i] < maximum_filter(B, 3).reshape(-1)[c] + tol
    return [ok[p:q] for p, q in zip(n[:-1], n[1:])]


def build(G, L, eyes, least=40):
    """L：[[(做法, 参数), ...], ...]，从最底下一层到最上头一层。返回 [网格]，和 L 里的顺序一样。eyes 里哪个镜头都看不见的面删掉。"""
    out = []
    for S in L: R = [f(**a) if f is hang else f(G, **a) for f, a in S]; G.lay([m.arrays()[0] for m in R]); out += R
    A_ = [m.arrays() for m in out]; see = seen([a[0] for a in A_], eyes)
    for i, ((V, Q, _, C), s) in enumerate(zip(A_, see)): Q = whole(Q[s[Q].any(1)], len(V), least); u, inv = np.unique(Q, return_inverse=True); out[i] = M().add(V[u], inv.reshape(-1, 4), C[u]) if len(Q) else None
    return out
