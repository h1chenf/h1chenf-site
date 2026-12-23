"""石作的零件：拱的线脚、束柱、柱头柱脚、高窗、栏杆、针芒。都不用三角剖分库，攒网格和出图可以放在一个进程里。
墙面上的东西先在墙自己的坐标里做：u 沿着墙，v 往墙里（正面朝 -v），z 往上；再用 wall() 摆到世界里。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, sweep, tube, lathe, circle, rim, resample
UP = A(0, 0, 1)
I4 = np.eye(4)
MX = np.diag([-1., 1, 1, 1])                               # 左右对称：右边做好，左边镜像


class Part:
    """一件东西。meshes：[(网格, 材质)]；at：摆在哪几处（4×4），空着就是一处。另外可以挂 fires（火苗在哪）、dim（整件压暗到几成）。"""
    def __init__(s, group, meshes, at=None): s.group, s.meshes, s.at = group, meshes, at
def both(group, *meshes): return Part(group, list(meshes), [I4, MX])


def wall(x, y=0.0, z=0.0):
    """殿右边的一面墙：(u, v, z) → 世界。正面朝殿心。"""
    return k.frame((x, y, z), (0, 1, 0), (1, 0, 0), (0, 0, 1))
def back(x=0.0, y=0.0, z=0.0): return k.move((x, y, z))     # 正对镜头的墙：u 就是 X，v 就是 Y


# ---------- 拱 ----------
def bend(w, z0, zs, zt, n=26, c=0.0):
    """拱的闭合轮廓，逆时针，从左下角起：直边到 zs，鼓着收上去，到尖上轻轻往里一捏，像一朵烛焰。"""
    h = zt - zs; t = np.linspace(0, 1, n)[:, None]; P = [A(w / 2, zs), A(w / 2, zs + .50 * h), A(w * .175, zs + .74 * h), A(0, zt)]; R = (1 - t) ** 3 * P[0] + 3 * (1 - t) ** 2 * t * P[1] + 3 * (1 - t) * t * t * P[2] + t ** 3 * P[3]; return np.vstack([[[-w / 2, z0], [w / 2, z0]], R, R[:-1][::-1] * [-1, 1]]) + [c, 0]


def arch(w, zs, zt, c=0.0, n=26, z0=None):
    """拱的线，从右脚过拱尖到左脚，(u, z)。烛焰形。z0：脚从多低起。"""
    O = bend(w, zs if z0 is None else z0, zs, zt, n, c); return np.vstack([O[1:], O[:1]]) if z0 is not None else O[2:]


def shift(P, d, lim=.68):
    """开口的线往外偏 d（右脚起、逆时针走，外就是右手边）。"""
    P = np.asarray(P, float); T = unit(np.diff(P, axis=0)); t1, t2 = np.vstack([T[:1], T]), np.vstack([T, T[-1:]]); n1, n2 = np.c_[t1[:, 1], -t1[:, 0]], np.c_[t2[:, 1], -t2[:, 0]]; b = unit(n1 + n2); return P + b * (np.asarray(d) / np.maximum((b * n1).sum(1), lim))[..., None]


def roll(d, v, r, a0=-200, a1=20, n=7):
    """线脚里的一道圆棱：圆心在 (d, v)，角度从 a0 到 a1（-90 朝正面）。"""
    a = np.radians(np.linspace(a0, a1, n)); return np.c_[d + r * np.cos(a), v + r * np.sin(a)]


def mould(P, prof, close=False):
    """沿线 P (u, z) 扫一条线脚 prof [(往外多少, 往里多深)...]。"""
    X = np.stack([np.c_[Q[:, 0], np.full(len(P), v), Q[:, 1]] for d, v in prof for Q in (shift(P, d),)], 1); return k.grid(X[:, ::-1])


def orders(n, dd, dv, r, face=.18):
    """往里一层层收的拱：最外一层贴着墙面，每层进 dv、收 dd，棱上一道圆。从外到里；最里面那圈 d=0。"""
    L = [(n * dd + face, 0)]
    for i in range(n): d, v = (n - i) * dd, i * dv; L += [(d + r * 1.5, v)] + [tuple(q) for q in roll(d, v + r * .2, r, 0, -180, 7)] + [(d - r * 1.3, v + r * .4), (d - r * 1.4, v + dv * .55)]
    return L + [(0.0, n * dv - dv * .3), (0.0, n * dv)]


def halfw(w, zs, zt, c=0.0, n=40):
    """拱在各个高度的半宽：返回 (高, 半宽)，单调。"""
    R = bend(w, zs, zs, zt, n)[2:2 + n]; o = np.argsort(R[:, 1]); return R[o, 1], R[o, 0]


def pierced(u0, u1, z0, z1, open_, v=0.0, nu=5, nz=14):
    """一面墙，中间开一个左右对称的口。open_(z) → (口的左边, 右边)，没有口就返回两个相同的数。"""
    zz = np.unique(np.r_[np.linspace(z0, z1, nz), open_.z[(open_.z > z0) & (open_.z < z1)]]); a, b = open_(zz); s = np.linspace(0, 1, nu); g = M()
    for L, R in ((np.full(len(zz), u0), a), (b, np.full(len(zz), u1))): U = L[:, None] + (R - L)[:, None] * s; g.put(k.grid(np.stack([U, np.full_like(U, v), np.repeat(zz[:, None], nu, 1)], -1)[:, ::-1]))
    return g


class Hole:
    """pierced 用的口：一个拱，往外放 grow。"""
    def __init__(s, w, zs, zt, c=0.0, grow=0.0, n=40):
        P = shift(arch(w, zs, zt, 0, n, zs - 1), grow)[:n + 1]; o = np.argsort(P[:, 1], kind='stable'); s.z, s.w, s.c = P[o, 1], np.maximum(P[o, 0], 0), c; s.z = s.z + np.arange(len(s.z)) * 1e-6
    def __call__(s, z): h = np.where(z > s.z[-1], 0, np.interp(z, s.z, s.w)); return s.c - h, s.c + h


def pane(w, z0, zs, zt, c=0.0, v=0.0, nu=5, nz=16):
    """拱形的一块平板（窗上的光）。"""
    z, h = halfw(w, zs, zt); zz = np.unique(np.r_[np.linspace(z0, zs, nz), z[::3], zt]); hw = np.where(zz < zs, w / 2, np.interp(zz, z, h)); U = c + hw[:, None] * np.linspace(-1, 1, nu); return k.grid(np.stack([U, np.full_like(U, v), np.repeat(zz[:, None], nu, 1)], -1)[:, ::-1])


# ---------- 柱 ----------
def shaft(z0, z1, r, n=12, rings=(), foot=True, cap=True):
    """一根小柱，立在原点：座、身、几道腰箍、一圈环形的头。"""
    q = [(r * 1.55, z0), (r * 1.55, z0 + r * .5), (r * 1.22, z0 + r * .8), (r * 1.40, z0 + r * 1.2), (r * 1.20, z0 + r * 1.6), (r, z0 + r * 2.0)] if foot else [(r, z0)]
    for z in sorted(rings): q += [(r, z - r * .9), (r * 1.22, z - r * .7), (r * 1.22, z - r * .35), (r * 1.42, z), (r * 1.22, z + r * .35), (r * 1.22, z + r * .7), (r, z + r * .9)]
    q += [(r, z1 - r * 1.0), (r * 1.28, z1 - r * .8), (r * 1.28, z1 - r * .3), (r * 1.05, z1)] if cap else [(r, z1)]; return lathe(q, n, close=True)


def bundle(rods, z0, z1, core=None, melt=.05, step=.040, taper=0.0):
    """一整束小柱：各根的圆截面在平面里化到一起，柱和柱之间是圆凹槽，不是一根根竹竿并排。rods：[(u, v, 粗)]；core：当中的方芯 (宽, 深, 圆角, 中心 v)。"""
    from skimage.measure import find_contours
    R = np.array(rods, float); lo, hi = (R[:, :2] - R[:, 2:]).min(0) - .1, (R[:, :2] + R[:, 2:]).max(0) + .1; d = min(.02, R[:, 2].min() / 4); X, Y = np.meshgrid(np.arange(lo[0], hi[0], d), np.arange(lo[1], hi[1], d)); D = np.full(X.shape, 9.)
    if core: w, h, b, c0 = core; q = np.abs(X) - w / 2 + b, np.abs(Y - c0) - h / 2 + b; D = np.hypot(np.maximum(q[0], 0), np.maximum(q[1], 0)) + np.minimum(np.maximum(*q), 0) - b
    for u, v, r in R: e = np.hypot(X - u, Y - v) - r; t = np.maximum(melt - np.abs(D - e), 0); D = np.minimum(D, e) - t * t / (4 * melt)
    C = max(find_contours(D, 0), key=len)[:-1, ::-1] * d + lo; a = np.sum(C[:, 0] * np.roll(C[:, 1], -1) - C[:, 1] * np.roll(C[:, 0], -1)); C = C if a > 0 else C[::-1]; q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([C, C[:1]]), axis=0), axis=1))]; m = int(q[-1] / step); t = np.linspace(0, q[-1], m + 1)[:-1]; C = np.vstack([C, C[:1]]); C = np.c_[np.interp(t, q, C[:, 0]), np.interp(t, q, C[:, 1])]; o = A(0, core[3] if core else R[:, 1].mean()); zz = np.linspace(z0, z1, max(2, int((z1 - z0) / 1.1) + 1)); return c.shell(np.stack([np.c_[o + (C - o) * (1 - taper * (z - z0) / (z1 - z0)), np.full(m, z)] for z in zz]))


def nest(inside, x0, x1, z0, z1, most=9, least=.15, gap=.05, big=9.0, d=.025):
    """在一块不规则的地方里塞圆：先塞最大的，再往剩下的角里塞小的。inside(X, Z)。返回 ([(x, z, 半径)...], 这块地方的边)。"""
    from scipy.ndimage import distance_transform_edt as edt
    from skimage.measure import find_contours
    X, Z = np.meshgrid(np.arange(x0, x1, d), np.arange(z0, z1, d)); m = inside(X, Z); D = edt(m) * d; E = max(find_contours(np.pad(D, 1), .045), key=len) - 1; o = []
    for _ in range(most):
        i = np.unravel_index(np.argmax(D), D.shape); r = min(D[i] - gap, big)
        if r < least: break
        o.append((X[i], Z[i], r)); D = np.minimum(D, np.hypot(X - X[i], Z - Z[i]) - r)
    return o, np.c_[E[:, 1] * d + x0, E[:, 0] * d + z0]


def rose(r, seed=0):
    """圆窗格：一圈圆棱，里头三朵或四朵朝心的烛焰，当中一枚针芒。做在原点，正面朝 -v。"""
    g = M(); t = .030 + .050 * r; a = np.linspace(0, 2 * math.pi, max(18, int(r * 44)), endpoint=False); g.put(rim(np.c_[np.cos(a), np.sin(a)] * (r - t * .4), t, 0, 8))
    if r < .22: return g.put(star(r * 1.25, r * 1.5, .22, 5), lambda V: V + [0, .02, 0])
    n = 3 if r < .55 else 4 if r < .95 else 5
    for i in range(n):
        b = math.pi / 2 + 2 * math.pi * (i + seed * .5) / n; F = resample(k.flame(r * (1.02 if n == 3 else .84 if n == 4 else .70), r * .80, 11), max(.05, r * .10)); d = A(math.cos(b), math.sin(b)); e = A(-d[1], d[0]); Q = d * (r - t) - d * F[:, 1:] + e * F[:, :1]; g.put(rim(Q[::-1], t * .62, .012, 6))
    return g.put(star(r * .50, r * .66, .24, 5), lambda V: V + [0, -.02, 0])


def rrect(w, h, b, k_=3): return k.rect(w, h, b, k_)


def stackup(rows, sec):
    """方的座子和柱头：rows [(往外放多少, z)...]，sec(放多少) 给出那一圈的轮廓 (u, v)。"""
    X = np.stack([np.c_[sec(e), np.full(len(sec(e)), z)] for e, z in rows]); g = c.shell(X); return g


def around(P, step):
    """沿一圈轮廓均匀取点，连朝外的方向。"""
    Q = resample(P, step); T = unit(np.roll(Q, -1, 0) - np.roll(Q, 1, 0)); return Q, np.c_[T[:, 1], -T[:, 0]]


def capital(sec, z, h=1.2, leafw=.34, rows=2):
    """柱头：一道细箍，往上慢慢撑开，两层贴着的小焰叶，梢头刚刚翻出来，上头压一叠薄板。z 是顶面。"""
    g = stackup([(-.02, z - h - .14), (.05, z - h - .12), (.075, z - h - .07), (.05, z - h - .02), (-.02, z - h), (-.01, z - h * .55), (.05, z - h * .28), (.14, z - .27), (.15, z - .22), (.20, z - .20), (.215, z - .16), (.20, z - .12), (.17, z - .11), (.24, z - .07), (.255, z - .035), (.24, z)], sec); leafw *= .72
    for i in range(rows):
        Q, N = around(sec(-.01), leafw * .98); hh = h * (.50 if i == 0 else .84); L = c.leaf(leafw * (1.02 if i == 0 else 1.10), hh, .34 if i == 0 else .50, 8); s = .5 * i
        for q, n in zip(Q + np.c_[-N[:, 1], N[:, 0]] * leafw * .98 * s, N): g.put(L, k.frame((*q, z - h + .02), (-n[1], n[0], 0), (-n[0], -n[1], 0), unit(A(n[0] * (.05 + .10 * i), n[1] * (.05 + .10 * i), 1))))
    return g


def base(sec, z, h=1.25):
    """柱脚：三层台子，中间一段刻一圈小焰。"""
    g = stackup([(.34, z - .05), (.34, z + h * .22), (.28, z + h * .27), (.28, z + h * .32), (.17, z + h * .38), (.17, z + h * .74), (.25, z + h * .79), (.25, z + h * .86), (.08, z + h * .95), (.10, z + h)], sec); Q, N = around(sec(.17), .42)
    for q, n in zip(Q, N): F = k.frame((*q, z + h * .41), (-n[1], n[0], 0), (-n[0], -n[1], 0), UP); g.put(rim(resample(k.flame(.30, h * .30, 9), .06), .018, 0, 5), F)
    return g


def star(w, h, th=.22, n=7, up=.5):
    """一枚针芒：四个尖，四边往里凹，当中起脊。上下长、左右短。中心在 (0, up*h)。"""
    a, b, d = w / 2, h * up, h * (1 - up); q = np.linspace(0, 1, n); f = lambda x0, y0, x1, y1: np.c_[x0 * (1 - q) ** 2.1 + x1 * q ** 2.1, y0 * (1 - q) ** 2.1 + y1 * q ** 2.1]; P = np.vstack([f(0, -b, a, 0)[:-1], f(a, 0, 0, d)[:-1], f(0, d, -a, 0)[:-1], f(-a, 0, 0, -b)[:-1]]); m = len(P); t = th * w; r = np.linalg.norm(P / [a, h / 2], axis=1)
    V = np.vstack([np.c_[P[:, 0], np.zeros(m), P[:, 1]], np.c_[P[:, 0] * .45, -t * (1 - .55 * r), P[:, 1] * .45], [[0, -t * 1.05, 0]], np.c_[P[:, 0], np.full(m, t * .25), P[:, 1]], [[0, t * .25, 0]]]); i = np.arange(m); j = (i + 1) % m; g = M().add(V, np.vstack([np.c_[i, j, m + j, m + i], np.c_[j, i, 2 * m + 1 + i, 2 * m + 1 + j]])); o = M().add(V, np.vstack([np.c_[m + i, m + j, np.full(m, 2 * m)], np.c_[2 * m + 1 + j, 2 * m + 1 + i, np.full(m, 3 * m + 1)]])); return M().put(g).put(o)


def chain(z0, z1, w=.5, h=1.5, seed=0):
    """一串挂着的针芒：大小相间，中间用小环连着。正面朝 -v。"""
    g, z, i = M(), z1, 0; r = rng(seed)
    while z > z0:
        e = (1.0, .62)[i % 2] * r.uniform(.94, 1.06); g.put(star(w * e, h * e), k.move((0, 0, z - h * e / 2))); z -= h * e; g.put(lathe([(.055, -.02), (.085, 0), (.055, .02)], 10, close=True), k.move((0, -.04, z - .02), 1, 0, math.pi / 2)); z -= .10; i += 1
    return g


# ---------- 窗 ----------
def lancet(w, z0, zs, zt, n=2, deep=.55, bar=.07):
    """一扇细长的高窗。返回 (石框, 窗棂, 窗光)。局部坐标，墙面在 v=0。"""
    st, br, gl = M(), M(), M(); P = arch(w, zs, zt, 0, 24, z0); st.put(mould(P, orders(2, .20, deep * .4, .085, .12))); y = deep * .8; gl.put(pane(w + .9, z0 - .3, zs, zt + .6, 0, y + .16)); top = zt - (zt - zs) * .30
    for i in range(1, n): u = -w / 2 + w * i / n; br.put(tube([(u, y, z0), (u, y, zs + (zt - zs) * .18)], bar, 6, up=(1, 0, 0)))
    lw = w / n
    for i in range(n):                                                                                  # 每一格里一串往上叠的烛焰
        u = -w / 2 + lw * (i + .5); m = max(1, round((zs - z0) / (lw * 5.0))); e = (zs - z0) / m
        for j in range(m):
            b = z0 + e * j; br.put(rim(resample(k.flame(lw * .84, e * 1.0, 13, (u, b)), max(.08, e / 16)), bar * .55, y, 5)); br.put(rim(resample(k.flame(lw * .36, e * .52, 9, (u, b + e * .14)), max(.06, e / 18)), bar * .34, y, 5))
            for a, c_ in ((b, b + e * .15), (b + e * .65, b + e * 1.01)): br.put(tube([(u, y, a), (u, y, c_)], bar * .34, 5, up=(1, 0, 0)))                                     # 里头那朵上下各一根细杆，接在外头那朵上
        br.put(rim(resample(k.flame(lw * .80, (zt - zs) * .62, 13, (u * .94, zs)), .12), bar * .55, y, 5))
    br.put(rim(resample(k.flame(w * .34, (zt - zs) * .52, 13, (0, zs + (zt - zs) * .34)), .10), bar * .6, y, 5)); br.put(rim(resample(bend(w, z0, zs, zt, 20), .25), bar, y - .02, 6)); st.put(k.box((-w / 2 - .45, -.18, z0 - .34), (w / 2 + .45, deep, z0 - .02), .05)); return st, br, gl


def railing(u0, u1, z, h=1.1, step=.62, post=2.2):
    """栏杆：一格一朵镂空的烛焰，隔几格一根方柱，柱头一朵实心小焰。"""
    g = M(); g.put(k.box((u0, -.16, z), (u1, .16, z + .13), .03)); g.put(k.box((u0, -.18, z + h - .14), (u1, .18, z + h), .04)); n = max(1, round((u1 - u0) / step)); e = (u1 - u0) / n
    for i in range(n): u = u0 + e * (i + .5); g.put(rim(resample(k.flame(e * .86, h - .30, 11, (u, z + .14)), .09), .036, 0, 6)); g.put(tube([(u0 + e * i, 0, z + .1), (u0 + e * i, 0, z + h - .1)], .042, 6, up=(1, 0, 0)))
    m = max(1, round((u1 - u0) / post))
    for i in range(m + 1): u = u0 + (u1 - u0) * i / m; g.put(k.box((u - .14, -.20, z - .02), (u + .14, .20, z + h + .10), .03)); g.put(c.spike(.26, .62, .42), k.move((u, 0, z + h + .08)))
    return g
