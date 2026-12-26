"""蜡皮：一团化了又冻住的蜡。往一块格子里一样样并：平顶的座、从沿上挂下来的一根根、堆在脚下的疙瘩、顺着柱淌的几道。挨着的地方化在一起，最后蒙一层皮、减面。
格子多细按镜头最近能有多近定（一格四五个像素），埋在石头里的那半边不要。"""
import math, numpy as np
import kit as k
from kit import ss, unit, fbm
A = lambda *a: np.array(a, float)


def side(P, X, Y):
    """平面上的点到轮廓 P（不用首尾重复）有多远，里头是负的。"""
    X, Y = np.broadcast_arrays(X, Y); P = np.asarray(P, float); Q = np.roll(P, -1, 0); d = np.full(X.shape, 1e9); c = np.zeros(X.shape, bool)
    for a, b in zip(P, Q):
        e = b - a; t = np.clip(((X - a[0]) * e[0] + (Y - a[1]) * e[1]) / max(e @ e, 1e-12), 0, 1); d = np.minimum(d, np.hypot(X - a[0] - t * e[0], Y - a[1] - t * e[1]))
        c ^= ((a[1] > Y) != (b[1] > Y)) & (X < (b[0] - a[0]) * (Y - a[1]) / (b[1] - a[1] if b[1] != a[1] else 1e-12) + a[0])
    return np.where(c, -d, d)


class Melt:
    def __init__(s, lo, hi, h, seed=0): s.lo, s.h, s.g, s.seed = A(*lo), h, k.rng(seed), seed; s.D = np.full(np.ceil((A(*hi) - s.lo) / h).astype(int) + 1, 9.0, np.float32)
    def box(s, lo, hi):
        """这一块里的格子：(切片, 横, 深, 高)。"""
        a = np.maximum(np.floor((np.asarray(lo) - s.lo) / s.h).astype(int), 0); b = np.minimum(np.ceil((np.asarray(hi) - s.lo) / s.h).astype(int) + 1, s.D.shape); b = np.maximum(b, a); x, y, z = (s.lo[i] + s.h * np.arange(a[i], b[i]) for i in range(3)); return tuple(slice(*q) for q in zip(a, b)), x[:, None, None], y[None, :, None], z[None, None]
    def put(s, at, d, k_): s.D[at].size and k.melt(s.D, at, np.asarray(d, np.float32), k_); return s
    def run(s, C, R, melt=.05):
        """一道：顺着 C 这些点，粗 R。细得一格都占不满的地方撑到占得满，不然会断成一截截。"""
        C = np.asarray(C, float); R = np.maximum(np.broadcast_to(np.asarray(R, float), (len(C),)), .66 * s.h); m = R.max() + melt + s.h; at, X, Y, Z = s.box(C.min(0) - m, C.max(0) + m); d = np.full(s.D[at].shape, 9.0, np.float32)
        if not d.size: return s
        for a, b, p, q in zip(C[:-1], C[1:], R[:-1], R[1:]):
            m = max(p, q) + melt + s.h; (i, j, l), x, y, z = s.box(np.minimum(a, b) - m, np.maximum(a, b) + m); e = b - a; t = np.clip(((x - a[0]) * e[0] + (y - a[1]) * e[1] + (z - a[2]) * e[2]) / max(e @ e, 1e-12), 0, 1); w = np.sqrt((x - a[0] - t * e[0]) ** 2 + (y - a[1] - t * e[1]) ** 2 + (z - a[2] - t * e[2]) ** 2) - (p + (q - p) * t); o = tuple(slice(u.start - v.start, u.stop - v.start) for u, v in zip((i, j, l), at)); d[o] = np.minimum(d[o], w)
        return s.put(at, d, melt)
    def blob(s, c, r, melt=.06): c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), (3,)); m = r + melt + s.h; at, X, Y, Z = s.box(c - m, c + m); q = np.sqrt(((X - c[0]) / r[0]) ** 2 + ((Y - c[1]) / r[1]) ** 2 + ((Z - c[2]) / r[2]) ** 2); return s.put(at, (q - 1) * r.min() * (.5 + .5 * np.minimum(q, 1)), melt)
    def slab(s, P, z0, z1, inset=0.0, ro=.06, melt=.05):
        """平顶的一层：轮廓 P 往里收 inset 米，从 z0 到 z1，棱倒圆 ro。"""
        P = np.asarray(P, float); m = melt + s.h; at, X, Y, Z = s.box((*(P.min(0) - m), z0 - m), (*(P.max(0) + m), z1 + m)); a = side(P, X[..., 0], Y[..., 0])[..., None] + inset + ro; b = np.abs(Z - (z0 + z1) / 2) - (z1 - z0) / 2 + ro; return s.put(at, np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - ro, melt)

    # ---------- 拼起来的 ----------
    def drip(s, c, n, z, l, r, melt=.045):
        """一根：从沿上的 c 翻出来，往下挂 l 米。n：朝外。上头粗，中段细，梢头鼓一颗。"""
        g = s.g; m = max(3, int(l / .16)); v = np.linspace(0, 1, m); ph = g.uniform(0, 9); t = A(-n[1], n[0]); w = .35 * r * np.sin(v * l * 3.1 + ph) * v; Q = np.c_[c + n * (.02 + .3 * r) + t * w[:, None], z - .07 - (l - .07) * v]; R = r * (1 - .56 * ss(.05, .75, v) + .10 * np.sin(v * l * 7 + ph) * v); R[-1] = r * g.uniform(.52, .74); return s.run(np.vstack([[*(c - n * .10), z - .04 - .3 * r], [*(c - n * .01), z - .03 - .2 * r], Q]), np.r_[r * .7, r * .95, R], melt)
    def fringe(s, E, z, foot, long=(.25, 1.1), wide=(.045, .095), step=.12, much=.85, melt=.045, wavy=None, air=False, reach=0.0):
        """沿着 E 挂一排：有长有短，长的几根挤在一处，短的当中露着后头的黑。foot：底下那层多高（数，或 (x, y) → 高）；air：底下是空的，不积一滩；reach：几成一直淌到底，脚下粗一圈。"""
        E, u = k.even(np.asarray(E, float), .05); t = unit(np.gradient(E, axis=0)); n = np.c_[t[:, 1], -t[:, 0]]; g = s.g; c = g.uniform(0, step); ph = g.uniform(0, 9)
        while c < u[-1]:
            i = min(np.searchsorted(u, c), len(u) - 1); q = .5 + .5 * math.sin(c * 2.3 + ph + 1.4 * math.sin(c * .9 + ph)); r = wide[0] + (wide[1] - wide[0]) * g.random() ** 1.5 * (.6 + .6 * q); l = long[0] + (long[1] - long[0]) * g.random() ** 1.25 * (.40 + .85 * q); low = foot(*(E[i] + n[i] * .1)) if callable(foot) else foot; y = z + (wavy(c) if wavy else 0); deep = y - low
            if g.random() < much: l = deep if g.random() < reach * (.45 + 1.1 * q) else l; l_ = min(l, deep - .02); s.drip(E[i], n[i], y, l_, r, melt); l_ < l and not air and s.blob((*(E[i] + n[i] * (.06 + r)), low + .02), (r * 2.2, r * 2.2, r * 1.1))
            c += r * 2 * g.uniform(.70, 1.5) * step / .12
        return s
    def tier(s, E, P, z, foot, long=(.25, 1.1), wide=(.045, .095), recess=.15, body=True, much=.96, step=.10, wavy=None, reach=.62):
        """一层座：平顶、鼓鼓囊囊的沿、挂下来的一排、里头收进去的身子。wavy：沿走到第几米 → 高低差多少。E：看得见的那段沿（朝外在右手边），P：整圈轮廓。"""
        g = s.g; E = np.asarray(E, float); low = min(foot(*q) for q in E) if callable(foot) else foot; s.slab(P, z - .15, z, .01, .06); body and s.slab(P, low - .10, z - .08, recess, .10, .08); e, u = k.even(E, .13)
        for q, c in zip(e, u): r = g.uniform(.06, .135); s.blob((*(q + g.normal(0, .035, 2)), z - .06 + g.uniform(-.04, .05) + (wavy(c) if wavy else 0)), (r * 1.2, r * 1.2, r), .07)
        if body: t = unit(np.gradient(e, axis=0)); H = z - low; s.fringe(e - np.c_[t[:, 1], -t[:, 0]] * (recess - .045), z - .05, foot, (.45 * H, 1.15 * H), (wide[0] * 1.2, wide[1] * 1.35), step * 1.25, 1.0, .09)          # 里头那层身子也是淌下来的，一道挨一道
        return s.fringe(E, z, foot, long, wide, step, much, wavy=wavy, reach=reach)
    def lumps(s, E, foot, r=(.07, .19), step=.17, off=(.0, .30)):
        """脚下堆着的疙瘩：从上头掉下来的，一颗压着一颗，摊开一点。"""
        e, _ = k.even(np.asarray(E, float), step); t = unit(np.gradient(e, axis=0)); n = np.c_[t[:, 1], -t[:, 0]]; g = s.g
        for q, m in zip(e, n):
            for j in range(2):
                if g.random() < .8 - .3 * j: a = q + m * g.uniform(*off) + g.normal(0, .03, 2); w = g.uniform(*r) * (1 - .3 * j); s.blob((*a, (foot(*a) if callable(foot) else foot) + .15 * w), (w * g.uniform(.9, 1.4), w * g.uniform(.9, 1.4), w * g.uniform(.45, .8)), .08)
        return s
    def mesh(s, tris, rough=.020, cut=None):
        """蒙皮、磨毛、减面。cut：(点) → 哪些埋在石头里不要。"""
        V, F = k.nets(s.D); V = s.lo + V * s.h; V = V + k.normals(V, F) * (rough * fbm(V * A(3.4, 3.4, 1.9), s.seed + 7, 3) + .4 * rough * fbm(V * 9, s.seed + 9, 2))[:, None]
        if cut is not None: b = cut(V); F = F[~b[F].all(1)]
        V, F, _ = k.slim(V, F, min(tris, len(F)), agg=4); return V, F
