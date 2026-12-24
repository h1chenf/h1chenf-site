"""云顶。一只倒扣的大碗：碗壁从尽头墙头上长出来，往上收，正中留一个透亮的天窗；两座门背后各还有一堵沉着的云。
云是一团团滚出来的：大球上长小球，小球上再长更小的（三层），化到一起出面。云边往下坠的地方凝成一排排蜡的冰棱。
碗在两座门头上抬高让开，蜡柱丛从那儿往上长进云里。"""
import math, sys, numpy as np
import plan as p, kit as k
from flow import Vat
from forms import Part, tube
from kit import M, A, rng, ss, noise1, unit
from plan import YD, RIMZ, EYE


def low(a):
    """碗沿挂到多低：a 是绕轴的角度，0 朝尽头，越往两边、越往镜头这头越高。"""
    b = np.abs(np.degrees(np.arctan2(np.sin(a), np.cos(a)))); return RIMZ - .6 + 5.2 * ss(40, 66, b) + 24 * ss(66, 100, b) + 8 * ss(100, 150, b)


KNOT = (0, .30, .55, .78, 1.0)
def bowl(a, s):
    """碗壁上的一点：a 绕轴的角度，s 从沿（0）到天窗口（1）。碗沿贴着尽头墙，越往上越往前收，天窗开在矮台正上方。返回 (点, 朝碗里的方向)。"""
    z0 = low(a)
    def f(s): r = np.interp(s, KNOT, [24.2, 23.6, 22.0, 18.6, EYE + 5.5]); z = z0 + (53 - z0) * np.interp(s, KNOT, [0, .36, .66, .88, 1.0]); y = np.interp(s, KNOT, [p.YC + .6, p.YC + .8, p.YC + 2.5, p.YC + 6, YD]); return np.stack([r * np.sin(a), y + r * np.cos(a), z], -1)
    P, da, ds = f(s), None, None; s1, s0 = np.minimum(s + .02, 1), np.maximum(s - .02, 0); ds = f(s1) - f(s0); da = np.stack([np.cos(a), -np.sin(a), 0 * np.asarray(a, float)], -1); n = unit(np.cross(da, ds)); mid = np.stack([0 * P[..., 0], 0 * P[..., 1] + YD, 0 * P[..., 2] + 34], -1); return P, n * np.where(((mid - P) * n).sum(-1, keepdims=True) > 0, 1, -1)


def puffs(P, N, R, seed, kids=(15, 9), size=((.36, .56), (.34, .52))):
    """一层球 (点, 朝外的方向, 半径) → 连它身上长的两层小球。小球只长在朝外、朝下的那面。返回 [(x, y, z, 半径)...]。"""
    r = rng(seed); out = [np.c_[P, R * .97]]; cur, cn = np.c_[P, R], N
    for n, (lo, hi) in zip(kids, size):
        m = len(cur); d = unit(r.normal(0, 1, (m * n * 2, 3))); o = np.repeat(np.arange(m), n * 2); ok = (d * cn[o]).sum(1) > r.uniform(-.25, .55, len(o)); d, o = d[ok], o[ok]; q = cur[o, 3] * r.uniform(lo, hi, len(o)); X = cur[o, :3] + d * (cur[o, 3] * r.uniform(.82, 1.0, len(o)))[:, None]; cur, cn = np.c_[X, q], unit(d * .7 + cn[o] * .5); out.append(cur)
    return np.vstack(out)


def body(B, h, lo, hi, keep, melt=.10, blur=1):
    """一堆球 → 云的面。"""
    V = Vat(lo, hi, h); B = np.c_[B[:, :3], B[:, 3], B[:, 3] * .94, np.maximum(melt * B[:, 3], h * .5)]; V.blobs(B); V.R[:] = 9; return V.mesh(keep, blur=blur, hide=False, loose=2.5)


def near(V, X, r):
    """X 在方圆 r 米里平均一下。先并成小格子再找邻居，点再密也快。"""
    from scipy.spatial import cKDTree
    c = np.unique(np.floor(V / (r * .45)).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); n = np.bincount(c); g = lambda Y: np.stack([np.bincount(c, Y[:, k]) for k in range(Y.shape[1])], 1) / n[:, None]; P, Y = g(V), g(X); d, i = cKDTree(P).query(V, 40, distance_upper_bound=2 * r); ok = np.isfinite(d); w = np.where(ok, np.exp(-(np.where(ok, d, 0) / r) ** 2 * 1.5), 0) * n[np.where(ok, i, 0)] + 1e-12
    return (Y[np.where(ok, i, 0)] * w[..., None]).sum(1) / w.sum(1)[:, None]


def light(m, base, turn, aim=None, ramp=(-.85, .70, .55), side=.27, puff=.13):
    """云有多亮（明度）直接写在点上。光从殿心那一柱白里横着漫出来、略偏上：一团云朝着殿心的那面亮，背过去的、垫在底下的灰。
    照着面的朝向直接算，全是硬褶子，像揉皱的石膏。所以朝向先抹平（side 管这份明暗多重），再加一份鼓出来的亮、凹进去的灰（puff），轮廓边上再化开一点，才像雾。
    两份都别再加重：一团团的反差比概念图大了四成的时候，看着像肥皂泡、像爆米花。细的那一缕缕在游戏的着色器里加（twin_bars.gdshader）。
    base(V) 每处本来多亮，turn(V) 一团云的明暗两面差多少。aim：光从哪边来，不写就是从殿心来。"""
    from shade import normals
    V, Q, T, _ = m.arrays(); N = normals(V, Q, T); d = unit(np.c_[-V[:, 0] * .9, YD - 2 - V[:, 1], np.full(len(V), 26.0)]) if aim is None else unit(aim)[None]; N1, N2 = unit(near(V, N, .35)), unit(near(V, N, .9)); f = .7 * (N1 * d).sum(1) + .3 * (N2 * d).sum(1); up = 0
    for r in (.8, 1.9): h = ((V - near(V, V, r)) * N1).sum(1); up = up + .5 * np.tanh((h - np.median(h)) / (h.std() * 1.2))
    edge = .45 + .55 * ss(0, .45, np.abs((N1 * unit(p.CAM - V)).sum(1))); m.C = [value(base(V) + turn(V) * (side * (ss(ramp[0], ramp[1], f) - ramp[2]) + puff * up) * edge)]; return m
def value(L): s = np.clip(L, .5, 10.6) / 10; return np.where(s > .04045, ((s + .055) / 1.055) ** 2.4, s / 12.92).astype(np.float32)      # 明度 0–10 → 亮度，比白再亮一点点也留着


def _around(V): return np.abs(np.degrees(np.arctan2(V[:, 0], V[:, 1] - p.YC + 4)))
def _bright(V):
    """碗里各处：天窗口上发白，往下、往两边沉。"""
    a, z = _around(V), V[:, 2]; return 10.4 - 1.0 * ss(46, 27, z) - 1.35 * ss(26, 74, a) * ss(50, 34, z) - 1.9 * ss(33, 24, z) - 2.3 * ss(60, 80, a) * ss(28, 36, z) - .7 * ss(34, 66, a) * ss(34, 46, z)


def lump(P, s=.11, seed=3):
    """大块的起伏：-1..1，十来米一团。"""
    P = np.atleast_2d(P) * s; return (np.sin(P[:, 0] * 6.0 + 1.7 * np.sin(P[:, 2] * 4.1 + seed)) + np.sin(P[:, 1] * 5.2 + P[:, 2] * 3.3 + 2.1 * np.sin(P[:, 0] * 3.7 + 2 * seed)) + np.sin(P[:, 2] * 6.4 + 1.3 * np.sin(P[:, 1] * 4.4 + 3 * seed))) / 2.2


def scatter(r, C, R, N, n, gap):
    """从候选的球 (点, 半径, 朝外) 里依次挑，离已经挑中的太近就不要，挑够 n 个。"""
    L = np.zeros((n, 7)); m = 0
    for c, q, v in zip(C, R, N):
        if m and (((L[:m, :3] - c) ** 2).sum(1) < ((q + L[:m, 3]) * gap) ** 2).any(): continue
        L[m] = *c, q, *v; m += 1
        if m == n: break
    return L[:m]


def dome():
    """碗：沿碗壁先撒大球，再一层层长小的。碗壁自己也一大团一大团地鼓。"""
    r = rng(17); n = 30000; a, s = r.uniform(-2.2, 2.2, n), r.uniform(-.03, 1.0, n); s = np.maximum(s, 0); R = np.where(r.random(n) < .25, r.uniform(2.4, 3.6, n), r.uniform(1.1, 2.2, n)); q, v = bowl(a, s); L = scatter(r, q - v * (R * .5 + .6 - 1.8 * lump(q))[:, None], R, v, 1000, .66)
    B = puffs(L[:, :3], unit(L[:, 4:] + [0, 0, -.1]), L[:, 3], 18, (12, 5), ((.36, .62), (.36, .56))); m = body(B, .24, (-32, 4, 20), (32, 50, 58), .26, .035, 1); a, s = np.meshgrid(np.linspace(-2.3, 2.3, 60), np.linspace(.10, 1.0, 16)); X, v = bowl(a, s); m.put(k.grid(X - v * 2.6)); return light(m, _bright, lambda V: 1.3 + 1.5 * ss(48, 30, V[:, 2]) + .8 * ss(30, 70, _around(V)))


def bank():
    """门背后那堵云：暗的，往上卷；门外侧高处再翻出来一道，压在蜡帘上头。右边做一份。"""
    r = rng(23); n = 24000; t, z = r.uniform(0, 1, n), r.uniform(9, 68, n); R = r.uniform(1.3, 2.9, n); N = np.repeat(unit(A(-1, -.45, -.25))[None], n, 0); C = np.stack([44 + 7 * np.sin(t * 2.6) - 7.5 * ss(38, 66, z), 2 + 44 * t, z], -1) - N * R[:, None] * .4; L = scatter(r, C, R, N, 420, .62)
    u, z = r.uniform(8.5, 27, n), r.uniform(0, 1, n); R = r.uniform(1.0, 2.3, n); z = 32.5 + 34 * z + 1.6 * np.sin(u * 1.1); q = p.world(np.stack([u, .3 - 1.4 * ss(33, 46, z) - .10 * (u - 9) + .55 * R - 1.3 * lump(np.stack([u, 0 * u, z], -1), .13, 7), z], -1)); N = np.repeat(unit(A(-.70, -.62, -.35))[None], n, 0); L = np.vstack([L, scatter(r, q, R, N, 420, .54)])
    m = body(puffs(L[:, :3], unit(L[:, 4:] + [0, 0, -.35]), L[:, 3], 24, (12, 4), ((.38, .60), (.36, .56))), .28, (26, -8, 8), (60, 54, 72), .20, .02, 1); return light(m, lambda V: 3.7 + 1.9 * ss(44, 34, V[:, 0]) * ss(24, 52, V[:, 2]) - .7 * ss(12, -6, V[:, 1]), lambda V: 2.7, A(-.85, 0, 0) + p.UP3 * .75 - p.FWD * .10, (-.75, .85, .45))


# ---------- 云边坠下来的冰棱 ----------
def icicle(o, L, r, seed, n=5):
    """一根：上头粗、长在云里，往下抽长，两三道棱。"""
    g = rng(seed); s = np.array([0, .10, .34, .58, .80, 1.0]); a = np.arange(n) * 2 * math.pi / n; P = np.asarray(o, float) + np.c_[.05 * L * noise1(s * 2, seed), .05 * L * noise1(s * 2, seed + 3), -L * s + .10 * L]; R = r * np.array([.16, 1.0, .72, .48, .27, .02]) * (1 + .16 * noise1(s * 7, seed + 5)); fl = 1 - .22 * np.abs(np.sin(a * 1.5 + g.uniform(0, 6))); X = P[:, None] + np.stack([np.cos(a) * fl * R[:, None], np.sin(a) * fl * R[:, None], 0 * a + 0 * R[:, None]], -1)
    import carve as c
    return c.shell(X[::-1])


def under(cloud, P, down=9.0):
    """从每个点 P 底下往上找云的底面：返回底面多高（找不着是 nan）和那儿的云有多厚。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    V, Q, T, _ = cloud.arrays(); F = np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int32); S = rs.EmbreeScene(); TriangleMesh(S, V.astype(np.float32), F); O = (P - [0, 0, down]).astype(np.float32); D = np.tile(np.float32([0, 0, 1]), (len(P), 1)); t = S.run(O, D.copy(), query='DISTANCE'); hit = t < down * 2; O2 = O.copy(); O2[:, 2] += np.where(hit, t, 0) + .02; t2 = S.run(O2, D.copy(), query='DISTANCE'); return np.where(hit, O[:, 2] + t, np.nan), np.where(hit, np.minimum(t2, 9), 0)


def bare(cloud, P):
    """从镜头看过去，P 背后不是云的：正中、滑到两头三个位置里至少两个都是。"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    V, Q, T, _ = cloud.arrays(); S = rs.EmbreeScene(); TriangleMesh(S, V.astype(np.float32), np.vstack([T, Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]).astype(np.int32)); n = 0
    for dx in (-p.PAN, 0, p.PAN): d = P - p.CAM - [dx, 0, 0]; d /= np.linalg.norm(d, axis=1)[:, None]; n = n + (S.run((P + d * .3).astype(np.float32), d.astype(np.float32), query='DISTANCE') > 80)
    return n >= 2


def grow(cloud, L, seed, clear=False):
    """在云的底面上长冰棱。L：[(x, y, 大概多高, 多长, 多粗)...]。云太薄、找不着云的不长。clear：背后还是云的也不长，白冰棱衬着灰云，像几根爪子悬在半空。"""
    L = np.array(L, float); z, thick = under(cloud, L[:, :3]); g = M(); ok = np.isfinite(z) & (thick > .50)
    if clear: i = np.flatnonzero(ok); ok[i] = bare(cloud, np.c_[L[i, :2], z[i] - L[i, 3] * .75])
    for i in np.flatnonzero(ok): x, y, _, l, r = L[i]; g.put(icicle((x, y, z[i] + min(r * 1.5 + .25, thick[i] * .8)), l, r, seed + i))
    return g


def fringe(cloud):
    """碗沿上一排排往下坠的：当中短、碎，两边长；三五根一簇。"""
    r = rng(41); L = []
    for i in range(330):
        a = r.uniform(-1.36, 1.36); w = abs(a); long = .30 + .70 * ss(.40, .95, w)
        if r.random() > .35 + .65 * ss(.30, .7, w): continue
        b = 24.2 + r.normal(0, .6); l = r.uniform(2.0, 5.6) * long * (1 + .8 * (r.random() < .12)); R = .050 * l ** .75 + .04; z = float(low(np.array(a)))
        for j in range(int(r.integers(2, 6))): e = r.normal(0, .42 + .22 * R, 2); m = r.uniform(.35, 1.0); L.append((b * math.sin(a) + e[0], p.YC + .6 + b * math.cos(a) + e[1], z, l * m, R * (.55 + .45 * m)))
    return grow(cloud, L, 1000, True)


def hangers(cloud):
    """门外侧高处那道暗云的下沿上垂着的大冰棱，一簇一簇。右边一份。"""
    r = rng(47); L = []
    for u, z, n, l, w in ((9.6, 35.5, 14, 5.0, 1.0), (12.2, 34.5, 22, 6.5, 1.5), (14.6, 36.0, 26, 7.5, 1.5), (17.5, 34.5, 20, 6.0, 1.6), (21.0, 35.5, 18, 6.5, 1.8)):
        for i in range(n): m = r.uniform(.3, 1.0); q = p.world(A(u + r.normal(0, w), .3 + r.normal(0, .45) - .10 * (u - 9), z)); L.append((*q, l * m, .14 + .30 * m * r.random()))
    return grow(cloud, L, 5000)


def _bell(r, z): a = np.linspace(0, 2 * math.pi, 49); return k.grid(np.stack([np.stack([q * np.cos(a), YD + q * np.sin(a), 0 * a + h], -1) for q, h in zip(r, z)], 0))
def above(): return _bell((.5, 22, 46), (84, 82, 74))                     # 天窗外头：一片透亮的白
def beyond(): return _bell((46, 60, 74, 80), (74, 64, 40, -1))           # 再往外是暗的，云缝里不漏光


def parts():
    import multiprocessing as mp
    with mp.get_context('fork').Pool(2) as pool: a, b = pool.map(_run, ('dome', 'bank'))
    return {'天': Part('云', [(above(), '天')]), '天外': Part('云', [(beyond(), '墙暗')]), '云碗': Part('云', [(a, '云')]), '门后的云': Part('云', [(b, '暗云')], [np.eye(4), np.diag([-1., 1, 1, 1])]), '云边冰棱': Part('云', [(fringe(a), '冰棱')]), '高处冰棱': Part('云', [(hangers(b), '暗棱')], [np.eye(4), np.diag([-1., 1, 1, 1])])}
def _run(n): return globals()[n]()


if __name__ == '__main__':
    import time
    t = time.time()
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]), round(time.time() - t, 1), 's')
