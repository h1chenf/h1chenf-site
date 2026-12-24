"""花格：像用线钩出来、浸过蜡冻硬的蕾丝。一格格都是尖朝上的烛焰，边上可以破，破口拖着几根断头。
先在一张平面上画骨线（u 横，z 竖），再沿骨线扫一道菱形的细条，最后用 kit.frame 摆到墙上、柱上、翼上。"""
import math

import numpy as np

import plan as p                                # noqa: F401  （先把别的目录加进来）
import kit as k
import forms as f
from kit import M, A, rng, ss, noise1


def wave(t, skew=.62):
    """骨线左右摆的样子，周期 1，-1 到 1。往上收得慢、往下张得快，格子才像火苗，不是菱形。"""
    t = np.asarray(t, float) % 1.0
    g = np.where(t < skew, t / skew * .5, .5 + (t - skew) / (1 - skew) * .5)
    w = np.cos(2 * np.pi * g)
    return np.sign(w) * np.abs(w) ** .80


def bones(u0, u1, z0, z1, a, b, seed=0, wob=.03, step=9):
    """骨线：一列列左右摆着往上走，隔壁两列一碰一离，中间就是一格格火苗。返回 [(n, 2)...]。"""
    n = max(1, int(round((u1 - u0) / a)))
    a = (u1 - u0) / n
    m = max(4, int((z1 - z0) / b * step))
    z = np.linspace(z0, z1, m + 1)
    out = []
    for j in range(n + 1):
        s = (-1) ** j * a * .5 * wave(z / b + .5)
        u = u0 + a * j + s
        u = u + a * wob * (noise1(z / b * 1.3, seed + j) + noise1(z / b * 3.1, seed + 50 + j)) * 2
        out.append(np.c_[np.clip(u, u0, u1), z])
    return out


def cells(u0, u1, z0, z1, a, b):
    """每格火苗的底在哪、多宽多高：[(u, z, 宽, 高)]。"""
    n = max(1, int(round((u1 - u0) / a)))
    a = (u1 - u0) / n
    out = []
    for j in range(n):
        for i in range(int(math.floor(z0 / b)) - 1, int(math.ceil(z1 / b)) + 1):
            zb = (i + (.5 if j % 2 == 0 else 0.0)) * b
            if zb >= z0 - .02 and zb + b <= z1 + .02:
                out.append((u0 + a * (j + .5), zb, 2 * a, b))
    return out


def pieces(L, inside):
    """骨线只留 inside(u, z) 里头的几段。"""
    out = []
    for P in L:
        m = inside(P[:, 0], P[:, 1])
        i = 0
        while i < len(P):
            if m[i]:
                j = i
                while j + 1 < len(P) and m[j + 1]:
                    j += 1
                if j - i >= 1:
                    out.append(P[i:j + 1])
                i = j + 1
            else:
                i += 1
    return out


def bar(P, w, t=None, taper=(1, 1)):
    """沿 (u, z) 的折线扫一道菱形细条，正面朝 -v，中间起脊。"""
    P = np.asarray(P, float)
    t = w * .8 if t is None else t
    s = np.linspace(0, 1, len(P))
    sc = np.interp(s, [0, .12, .88, 1], [taper[0], 1, 1, taper[1]])
    return k.sweep(np.c_[P[:, 0], 0 * P[:, 0], P[:, 1]], A([w / 2, 0], [0, t / 2], [-w / 2, 0], [0, -t / 2]), up=(0, -1, 0), scale=np.repeat(sc[:, None], 2, 1), caps=False)


def lace(u0, u1, z0, z1, a, b, w, inside=None, seed=0, fill=.6, star=.25, wob=.03, step=9):
    """一片花格。inside(u, z) 说哪里有；fill：几成格子里再套一朵小火苗；star：几成格子里挂一枚针芒。"""
    g, r = M(), rng(seed * 7 + 5)
    inside = inside or (lambda u, z: np.ones(np.shape(u), bool))
    for P in pieces(bones(u0, u1, z0, z1, a, b, seed, wob, step), inside):
        g.put(bar(P, w * r.uniform(.85, 1.2), taper=(.35, .35)))
    S = f.star(1, 1, .30, 3)
    for u, z, cw, ch in cells(u0, u1, z0, z1, a, b):
        c = np.array([[u, z + ch * .12], [u, z + ch * .5], [u, z + ch * .88], [u - cw * .3, z + ch * .4], [u + cw * .3, z + ch * .4]])
        if not inside(c[:, 0], c[:, 1]).all():
            continue
        q = r.random()
        if q < fill:
            F = k.flame(cw * .46, ch * .60, 7, (u, z + ch * .17))
            g.put(k.rim(F, 1, sec=A([w * .30, 0], [0, w * .26], [-w * .30, 0], [0, -w * .26])))
            for z_a, z_b in ((z + .01, z + ch * .19), (z + ch * .75, z + ch * .99)):
                g.put(bar([(u, z_a), (u, z_b)], w * .5))
        elif q < fill + star:
            g.put(S, lambda V, u=u, z=z: V * [cw * .34, cw * .30, ch * .40] + [u, 0, z + ch * .24])
            g.put(bar([(u, z + ch * .60), (u, z + ch * .99)], w * .34))
    return g


def strands(edge, n, L, w, seed, wind=.35):
    """破边上拖下来的断头：edge (m, 2) 是破边的折线。往一边飘一点，梢头细。"""
    g, r = M(), rng(seed + 900)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]
    for i in range(n):
        q = r.uniform(0, s[-1])
        o = A(np.interp(q, s, edge[:, 0]), np.interp(q, s, edge[:, 1]))
        l = L * r.uniform(.3, 1.0)
        t = np.linspace(0, 1, 6)
        P = np.c_[o[0] + wind * l * t ** 1.6 * r.uniform(-.4, 1.0) + .05 * noise1(t * 3 + i, seed), o[1] - l * t]
        g.put(bar(P, w * r.uniform(.5, .9), taper=(1, .2)))
    return g


def torn(u0, u1, z, seed, amp=.6, slope=0.0):
    """一条破边的高低：u → z。"""
    return lambda u: z + slope * (np.asarray(u) - u0) + amp * (.62 * noise1(np.asarray(u) * 1.7 + 3, seed) + .38 * noise1(np.asarray(u) * 4.9, seed + 1))


def _clip(P, n, d):
    """凸多边形 P 只留 n·x ≥ d 的一半。"""
    s = P @ n - d
    out = []
    for i in range(len(P)):
        j = (i + 1) % len(P)
        if s[i] >= 0:
            out.append(P[i])
        if (s[i] >= 0) != (s[j] >= 0):
            out.append(P[i] + (P[j] - P[i]) * s[i] / (s[i] - s[j]))
    return np.array(out)


def _reach(P, c, D):
    """从 c 往 D 这些方向走多远碰到凸多边形 P 的边（P 逆时针）。"""
    e = np.roll(P, -1, 0) - P
    n = np.c_[e[:, 1], -e[:, 0]]
    q = D @ n.T
    with np.errstate(divide='ignore', invalid='ignore'):
        t = np.where(q > 1e-9, ((P - c) * n).sum(1) / q, np.inf)
    return t.min(1), t.argmin(1)


def _swirl(U, Z, a, b, seed):
    """把一片平的格子揉歪：枝就弯了。"""
    u, z = U / a, Z / b
    f = lambda i, s: np.sin(s * (u * 1.31 + z * .57) + i) * .5 + np.sin(s * (-u * .63 + z * 1.17) + 2.1 * i + 1) * .5 + .5 * np.sin(s * 1.9 * (u * .4 - z * .9) + 3.7 * i)
    return U + .34 * a * f(seed % 97, 1.25), Z + .20 * b * f(seed % 89 + 11, 1.1)


def web(u0, u1, z0, z1, a, b, w, inside=None, seed=0, big=2.2, thick=2.1, star=.10, jit=.34, n=10, back=True, deep=.62, fat=False):
    """一片长出来的花格：孔是一朵朵歪歪扭扭的火苗，孔和孔之间剩下的自己连成枝杈，像化过一回又冻硬的蕾丝。
    a, b：一个孔大约多宽、多高；w：细枝多粗；差不多每 big 格圈成一道竖长的大格，大格之间的枝粗 thick 倍；star：几成孔里挂一枚针芒。
    做法：错开着撒一片点，每点分到一格，格子往里缩一圈就是孔。inside(u, z)：哪里有。back=False：贴在墙上的，不做背面；fat：离镜头近的，枝的截面多一道，才是圆的。"""
    from scipy.spatial import Voronoi
    r = rng(seed * 13 + 3)
    inside = inside or (lambda u, z: (u > u0) & (u < u1) & (z > z0) & (z < z1))
    sq = .87 * a / b                                                                             # 压扁了分格，拉回来孔的上下才是尖的
    i, j = np.meshgrid(np.arange(math.floor((z0 - 3 * b) / b), math.ceil((z1 + 3 * b) / b) + 1), np.arange(-3, math.ceil((u1 - u0) / a) + 4), indexing='ij')
    X = np.stack([u0 + a * (j + .5 * (i % 2)), b * sq * i], -1).reshape(-1, 2)
    X = (X + r.uniform(-jit, jit, X.shape) * a)[r.random(len(X)) > .16]                          # 抽掉几个点，孔就有大有小
    C = np.c_[r.uniform(u0 - a, u1 + a, 4000), r.uniform((z0 - b) * sq, (z1 + b) * sq, 4000)]        # 大格的中心：彼此隔开 big 格
    keep = []
    for c in C:
        if all((c[0] - q[0]) ** 2 + (.32 * (c[1] - q[1])) ** 2 > (big * a) ** 2 for q in keep):
            keep.append(c)
        if len(keep) > 400:
            break
    keep = np.array(keep)
    lab = (((X[:, None] - keep[None]) * [1, .32]) ** 2).sum(-1).argmin(1)
    vo = Voronoi(X)
    P = vo.vertices / [1, sq]
    on = np.zeros(len(X), bool)
    Z = X[:, 1] / sq
    m = (X[:, 0] > u0 - a) & (X[:, 0] < u1 + a) & (Z > z0 - b) & (Z < z1 + b)
    on[m] = inside(X[m, 0], Z[m])
    W, hv, side = {}, np.zeros(len(P)), {}
    for (x, y), (s, e) in zip(vo.ridge_points, vo.ridge_vertices):
        if s < 0:
            continue
        q = w * (.75 if on[x] != on[y] else thick if lab[x] != lab[y] else 1.0) * r.uniform(.80, 1.25)          # 边上的枝要细，粗的断在那儿像锯断的管子
        W[(s, e)] = W[(e, s)] = q
        if on[x] or on[y]:
            hv[s], hv[e] = max(hv[s], q), max(hv[e], q)
        side[(s, e)] = side[(e, s)] = (x, y)
    g, S = M(), f.star(1, 1, .30, 3)
    for c in np.flatnonzero(on):
        R = vo.regions[vo.point_region[c]]
        if -1 in R or len(R) < 3:
            continue
        Q = P[R]
        if (Q[1, 0] - Q[0, 0]) * (Q[2, 1] - Q[1, 1]) < (Q[1, 1] - Q[0, 1]) * (Q[2, 0] - Q[1, 0]):
            R, Q = R[::-1], Q[::-1]
        m = len(R)
        wd = np.array([W.get((R[i], R[(i + 1) % m]), w) for i in range(m)])
        e = np.roll(Q, -1, 0) - Q
        nn = k.unit(np.c_[-e[:, 1], e[:, 0]])
        H = Q
        for i in range(m):
            H = _clip(H, nn[i], Q[i] @ nn[i] + wd[i] / 2)
            if len(H) < 3:
                break
        if len(H) < 3 or abs(np.sum(H[:, 0] * np.roll(H[:, 1], -1) - H[:, 1] * np.roll(H[:, 0], -1))) < .06 * a * b:
            o = Q.mean(0)
            for y in (-1, 1) if back else (-1,):                                                 # 太小的孔堵死
                t = [(i, (i + 1) % m, m) for i in range(m)]
                g.add(np.vstack([np.c_[Q[:, 0], y * hv[R] * deep, Q[:, 1]], [[o[0], y * .25 * w, o[1]]]]), t if y < 0 else [q[::-1] for q in t])
            continue
        top = H[:, 1].argmax()
        for it in range(3):                                                                      # 角磨圆，最上头那个角留尖一点
            L = np.roll(H, -1, 0)
            s = np.full(len(H), .29)
            if it == 0:
                s[top] = .10
            t = np.roll(s, -1)
            H = np.stack([H + (L - H) * s[:, None], L + (H - L) * t[:, None]], 1).reshape(-1, 2)
        o = H.mean(0)
        d = Q - o
        an = np.arctan2(d[:, 1], d[:, 0])
        u = np.arange(n) * 2 * math.pi / n - math.pi + .01
        near = np.abs((u[:, None] - an[None] + math.pi) % (2 * math.pi) - math.pi).min(1) > .9 / n
        t = np.r_[an, u[near]]
        vid = np.r_[np.array(R), np.full(near.sum(), -1)]
        i = np.argsort(t)
        t, vid = t[i], vid[i]
        D = np.c_[np.cos(t), np.sin(t)]
        ro, eo = _reach(Q, o, D)
        ri, _ = _reach(H, o, D)
        h = np.where(vid >= 0, hv[np.maximum(vid, 0)], wd[eo]) * deep
        O, I = o + D * ro[:, None], o + D * np.minimum(ri, ro * .97)[:, None]
        N = len(t)
        q = [(0, -1.0), (.50, -.86), (.86, -.50), (1, 0)] if fat else [(0, -1.0), (1, 0)]
        q += [(x, -y) for x, y in q[:-1][::-1]] if back else []
        V = [np.c_[O[:, 0] + (I[:, 0] - O[:, 0]) * x, h * y, O[:, 1] + (I[:, 1] - O[:, 1]) * x] for x, y in q]
        i = np.arange(N)
        j = (i + 1) % N
        F = [np.c_[e * N + i, e * N + j, (e + 1) * N + j, (e + 1) * N + i] for e in range(len(q) - 1)]
        g.add(np.vstack(V), np.vstack(F))
        for i in range(m):                                                                       # 边上的格子，外头那半根补上
            q = side.get((R[i], R[(i + 1) % m]))
            if q and not (on[q[0]] and on[q[1]]):
                A0, B0, z = Q[i], Q[(i + 1) % m], -nn[i] * wd[i] / 2
                y0, y1 = hv[R[i]] * deep, hv[R[(i + 1) % m]] * deep
                e = [(0, -1.0), (.50, -.86), (.86, -.50), (1, 0)] if fat else [(0, -1.0), (1, 0)]
                e += [(x, -y) for x, y in e[:-1][::-1]] if back else []
                g.add(np.array([[*(c0 + z * x)[:1], h_ * y, *(c0 + z * x)[1:]] for x, y in e for c0, h_ in ((B0, y1), (A0, y0))]), [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(len(e) - 1)])
                for c0, h_, w_ in ((A0, y0, 0), (B0, y1, 1)):                                      # 两头封口
                    E = np.array([[*(c0 + z * x)[:1], h_ * y, *(c0 + z * x)[1:]] for x, y in e] + [[c0[0], 0, c0[1]]])
                    t = [(j, j + 1, len(e)) for j in range(len(e) - 1)]
                    g.add(E, t if w_ else [q[::-1] for q in t])
        if r.random() < star:
            wx, wz = np.ptp(H[:, 0]), np.ptp(H[:, 1])
            g.put(S, lambda V: V * [wx * .72, wx * .6, wz * .66] + [o[0], 0, o[1]])
            g.put(bar([(o[0], o[1] + wz * .28), (o[0] + .1 * wx, H[:, 1].max() + w * .3)], w * .45))
            g.put(bar([(o[0], o[1] - wz * .30), (o[0] - .1 * wx, H[:, 1].min() - w * .3)], w * .45))
    for V in g.V:
        V[:, 0], V[:, 2] = _swirl(V[:, 0], V[:, 2], a, b, seed)
    return g


def bloom(R, petals=5):
    """一朵小花：几片起脊的瓣，中间一颗蕊。朝 -v 开，中心在原点。"""
    g = M()
    for a in np.arange(petals) * 2 * math.pi / petals:
        c, s = math.cos(a), math.sin(a)
        P = A([0, 0, 0], [-.27, -.16, .56], [0, -.34, .58], [.27, -.16, .56], [0, -.12, 1]) * R
        g.add(np.c_[P[:, 0] * c + P[:, 2] * s, P[:, 1], P[:, 2] * c - P[:, 0] * s], [(0, 3, 2), (3, 4, 2), (4, 1, 2), (1, 0, 2)])
    return g.put(k.lathe([(.001, -.30), (.13, -.24), (.17, -.12), (.10, 0)], 6, close=True), lambda V: np.c_[V[:, 0], V[:, 2], -V[:, 1]] * R)


def vine(u0, u1, z0, z1, a, b, r, seed=0):
    """离镜头最近的那片用：一根根圆的银枝。主茎往上扭，隔一段岔出一根，弯上去并进隔壁那根，围出一格格火苗；格里再探出细枝，梢头开一朵小花。
    局部同 web()。a, b：一格大约多宽、多高；r：主茎多粗。"""
    g, q = M(), rng(seed * 11 + 7)
    n = max(1, round((u1 - u0) / a))
    a = (u1 - u0) / n
    z = np.arange(z0, z1 + .01, .09)
    S = [np.c_[u0 + a * j + a * (.17 * noise1(z * 1.1 / b, seed + j) + .08 * noise1(z * 2.9 / b, seed + 30 + j)), -.030 - .024 * noise1(z * 1.3, seed + 60 + j), z] for j in range(n + 1)]
    for j, C in enumerate(S):
        g.put(k.tube(C, r * (1 + .17 * noise1(z * 2.1, seed + 90 + j)), 9, up=(0, -1, 0)))
    at = lambda j, h: A(np.interp(h, z, S[j][:, 0]), np.interp(h, z, S[j][:, 1]), h)
    bend = lambda P, m: ((1 - np.linspace(0, 1, m)[:, None]) ** np.arange(3, -1, -1) * np.linspace(0, 1, m)[:, None] ** np.arange(4) * [1, 3, 3, 1]) @ A(*P)
    for j in range(n):
        h, way = z0 + b * q.uniform(0, .5), j % 2
        while h < z1 - .35 * b:
            l_ = b * q.uniform(.80, 1.20)
            s, e = (j, j + 1) if way else (j + 1, j)
            o, d = at(s, h), at(e, min(h + l_, z1))
            C = bend((o, o + A(0, -.03, q.uniform(.35, .55) * l_), d - A(0, .02, q.uniform(.40, .62) * l_), d), 12)                     # 顺着茎岔出去，顺着茎并进来
            g.put(k.tube(C, r * np.interp(np.linspace(0, 1, 12), [0, .2, .8, 1], [.92, .70, .62, .80]), 8, up=(0, -1, 0)))
            to = np.sign(d[0] - o[0])
            for i, side, L in ((int(q.integers(3, 5)), to, .46), (int(q.integers(6, 8)), -to, .40)):                                 # 上下两格里各探进去一根
                L = L * a * q.uniform(.85, 1.25)
                o2 = C[i]
                T = bend((o2, o2 + A(side * .15 * L, -.02, .55 * L), o2 + A(side * .85 * L, -.03, .55 * L), o2 + A(side * L, -.02, -.10 * L if side == to else .95 * L)), 9)
                g.put(k.tube(T, r * np.linspace(.34, .20, 9), 6, up=(0, -1, 0)))
                g.put(bloom(min(.30 * a, .085) * q.uniform(.8, 1.15), int(q.integers(5, 7))), k.move(T[-1] + A(0, -.012, 0), ry=q.uniform(0, 6)))
                for c in (3, 5):                                                                 # 细枝上再冒两个芽
                    w = L * q.uniform(.22, .38)
                    e2 = 1 if c == 3 else -1
                    B = bend((T[c], T[c] + A(0, -.01, .4 * w), T[c] + A(e2 * .6 * w, -.015, .5 * w), T[c] + A(e2 * w, -.02, .7 * w)), 5)
                    g.put(k.tube(B, r * np.linspace(.22, .10, 5), 5, up=(0, -1, 0)))
                    g.put(k.lathe([(.001, -.5), (.32, -.2), (.36, .1), (.001, .8)], 5), lambda V, B=B: V * r * .75 + B[-1])
            h += l_ * q.uniform(.50, .85)
            way = way if q.random() < .25 else 1 - way
    return g


def crumbs(m, count=40, size=.05):
    """挨不着别处的小碎渣去掉：点数不到 count、又没落在地上的，或者整块还没 size 大的。"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    V, Q, T, K = m.arrays()
    E = np.vstack([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], T[:, [0, 1]], T[:, [1, 2]]])
    n, l = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(len(V),) * 2), directed=False)
    lo, hi = np.full((n, 3), 1e9), np.full((n, 3), -1e9)
    np.minimum.at(lo, l, V)
    np.maximum.at(hi, l, V)
    ok = (np.bincount(l, minlength=n) >= count) | (lo[:, 2] < .05)                                   # 落在地上的留着
    ok &= np.linalg.norm(hi - lo, axis=1) > size
    keep = ok[l]
    i = np.cumsum(keep) - 1
    g = M()
    g.V, g.C, g.n = [V[keep]], [K[keep]], int(keep.sum())
    g.Q, g.T = [i[Q[keep[Q[:, 0]]]]] if len(Q) else [], [i[T[keep[T[:, 0]]]]] if len(T) else []
    return g


if __name__ == '__main__':
    import time
    t = time.time()
    g = web(0, 2, 0, 10, .25, .46, .045, seed=1)
    print(round(time.time() - t, 2), 's')
    V, Q, T, _ = g.arrays()
    print(len(V), len(Q) * 2 + len(T), '面', V.min(0).round(2), V.max(0).round(2))
