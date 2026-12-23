"""镂空的格栅和栏杆：在一张曲面上画线，再沿着线扫出石条。
灯罩、小露台底下的撑架、圆台底下那一圈，用的都是这一套：Skin 给出曲面，strand 是面上的一条线，格子的开口一律是烛焰的样子（下头圆、上头收成长尖）。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, sweep, tube, lathe, circle
from forms import Part, resample
UP = A(0, 0, 1)
HEX = np.array([(0, 1.30), (-.74, .86), (-1.02, .02), (-.70, -.85), (.70, -.85), (1.02, .02), (.74, .86)])[::-1]        # 石条的截面：朝外起一道圆脊，亮面和暗面分得开
DIA = np.array([(0, 1.35), (-1, -.55), (1, -.55)])[::-1]                                              # 远处、细处用的：三条棱


class Skin:
    """一张曲面：fn(a, b, o) → 点，a 沿着面横走，b 往上（世界高度），o 往外多少米。"""
    def __init__(s, fn, da=.01, db=.05): s.fn, s.da, s.db = fn, da, db
    def __call__(s, a, b, o=0.0): return s.fn(a, b, o)
    def normal(s, a, b): return unit(np.cross(s.fn(a + s.da, b, 0) - s.fn(a - s.da, b, 0), s.fn(a, b + s.db, 0) - s.fn(a, b - s.db, 0)))


SHADE = Skin(lambda s_, z, o: p.wall(s_, z, o), .02, .05)


def ease(t, q=1.0): t = np.clip(t, 0, 1) ** q; return t * t * (3 - 2 * t)
def lead(a, b, n=9, q=1.0):
    """从 a 到 b 的一条线，两头都竖着走，中间横过去。q 小于 1：一出门就往外鼓，再慢慢收成长尖。a、b：(横向位置, 高)。"""
    t = np.linspace(0, 1, n); return np.c_[a[0] + (b[0] - a[0]) * ease(t, q), a[1] + (b[1] - a[1]) * t]


class Net:
    """攒一张面上的线。"""
    def __init__(s, skin, unit_=1.0): s.skin, s.m, s.u = skin, M(), unit_
    def strand(s, L, r, r1=None, o=0.0, sec=None, closed=False, caps=False, c_=1.0):
        """L：[(横向位置, 高)...]；r 起头多粗（半宽，米），r1 梢头多粗；o 往外多少。"""
        L = np.asarray(L, float); P = s.skin(L[:, 0], L[:, 1], o); N = s.skin.normal(L[:, 0], L[:, 1]); t = np.linspace(0, 1, len(L)); R = r + ((r if r1 is None else r1) - r) * t; sec = (HEX if r > .055 else DIA) if sec is None else sec
        s.m.put(sweep(P, sec, up=N, scale=np.c_[R, R], closed=closed, caps=caps), None, c_); return s
    def ring(s, a, b, w, h, r, o=0.0, n=9): t = np.arange(n) * 2 * math.pi / n; return s.strand(np.c_[a + w / 2 * np.cos(t), b + h / 2 * np.sin(t)], r, None, o, closed=True)
    def flame(s, a, b, w, h, r, o=0.0, n=6): return s.strand(k.flame(w, h, n, (a, b)), r, None, o, closed=True)


def foam(skin, W, f, z0, z1, cw, ch, r, o, g, jit=.15, sub=2, up=1.0, ridge=1.1, deep=1.7, warp=.30, holes=None, wrap=False):
    """一整片镂空：一格挨一格，每个洞下头圆、上头尖，像一片烛焰。石条当中起一道棱，洞壁往里收。
    f：横着从哪到哪（面自己的坐标），W：横坐标 1 等于几米；wrap：横着绕一圈接上；cw、ch：一格多宽多高（米）；r：石条半宽；up 大于 1：越往上格子越矮。holes：给了就把洞的轮廓也记进去。"""
    J = {}; x0, x1 = f[0] * W, f[1] * W; nx = max(2, round((x1 - x0) / cw)); cw = (x1 - x0) / nx; m = max(2, round((z1 - z0) / (.75 * ch))); row = (z1 - z0) / m; s0 = g.uniform(0, 50); T = M(); lift = lambda y: z0 + (z1 - z0) * (1 - (1 - np.clip((y - z0) / (z1 - z0), 0, 1)) ** up) if up != 1 else y
    n_ = lambda a, b: math.sin(a * .9 + 1.7 * math.sin(b * .53 + s0) + s0) * math.cos(b * .61 + 1.3 * math.sin(a * .47 + s0 * 2))
    def node(a, q):                                                                                     # 格子的角：左右两格、上下两排共用
        if wrap and not 0 <= a < 2 * nx: return node(a % (2 * nx), q) + [(a // (2 * nx)) * (x1 - x0), 0]
        if (a, q) not in J: x, y = x0 + a * cw / 2, z0 + q * row / 3; J[a, q] = (x + cw * (jit * g.normal() + warp * n_(x, y)), float(lift(y + row * (jit * .8 * g.normal() + warp * .7 * n_(y + 9, x)))) if z0 < y < z1 else y)
        return np.array(J[a, q])
    def edge(p_, q_):                                                                                   # 一条边切几段，当中鼓一点
        key = (p_, q_) if p_ < q_ else (q_, p_); k0 = tuple((a % (2 * nx) if wrap else a, q) for a, q in key)
        if k0 not in J: J[k0] = .10 * g.normal()
        A_, B = node(*key[0]), node(*key[1]); d = B - A_; e = np.array([-d[1], d[0]]) * J[k0]; t = np.arange(sub + 1)[:, None] / sub; X = A_ + d * t + e * (4 * t * (1 - t)); return (X if key[0] == p_ else X[::-1])[:-1]
    for j in range(m + 1):
        for i in range(nx + (j % 2 == 0 and not wrap)):
            a = 2 * i + (j % 2); K = [(a, 3 * j - 2), (a + 1, 3 * j - 1), (a + 1, 3 * j + 1), (a, 3 * j + 2), (a - 1, 3 * j + 1), (a - 1, 3 * j - 1)]; B = np.vstack([edge(K[q], K[(q + 1) % 6]) for q in range(6)])
            if B[:, 1].max() < z0 + .05 or B[:, 1].min() > z1 - .05: continue
            c_ = B.mean(0); S = B.copy()
            for q in range(2): S = .27 * np.roll(S, 1, 0) + .46 * S + .27 * np.roll(S, -1, 0)
            S[3 * sub] = .55 * S[3 * sub] + .45 * B[3 * sub]; v = c_ - S; l = np.linalg.norm(v, axis=1, keepdims=True); H = S + v / l * np.minimum(r * g.uniform(.9, 1.2), l * .62); n = len(B); clip = lambda X: np.c_[X[:, 0] / W, np.clip(X[:, 1], z0, z1)]; B, H = clip(B), clip(H); i_ = np.arange(n); j_ = (i_ + 1) % n; V = np.vstack([skin(B[:, 0], B[:, 1], o + r * ridge), skin(H[:, 0], H[:, 1], o), skin(H[:, 0], H[:, 1], o - r * deep)])
            T.add(V, np.vstack([np.stack([i_, j_, j_ + n, i_ + n], 1), np.stack([i_ + n, j_ + n, j_ + 2 * n, i_ + 2 * n], 1)]))
            if holes is not None: holes.append(H)
    return T


def scales(N, z0, z1, n, lam, r, o, g, f=(0, 1), jit=.02, q=.72, seg=8, motif=0.0, small=.5, taper=.8, skip=0.0):
    """一片往上叠的烛焰：一朵的尖插在上头两朵当中。n：横着几朵；lam：叠一层升多高；motif：几成的焰里再套一朵小的。返回每朵 (中心, 底, 宽, 高)。"""
    m = max(1, round((z1 - z0) / lam)); lam = (z1 - z0) / m; w = (f[1] - f[0]) / n; J = {}; cells = []
    def node(j, i): return J.setdefault((j, i), (f[0] + w * (i + .5 * (j % 2)) + (0 if (j % 2 == 0 and i in (0, n)) else w * jit * g.normal()), z0 + lam * (j + (0 if j in (0, m) else .5 * jit * g.normal()))))
    for j in range(m):
        for i in range(n + (j % 2 == 0)):
            a = node(j, i); T = [(j + 1, i - 1), (j + 1, i)] if j % 2 == 0 else [(j + 1, i), (j + 1, i + 1)]
            for jj, ii in T:
                if ii < 0 or ii > n - (jj % 2) or (skip and g.random() < skip): continue
                N.strand(lead(a, node(jj, ii), seg, q), r, r * taper, o)
            if j + 2 <= m and not (j % 2 == 0 and i in (0, n)): b = node(j + 2, i); cells.append((a[0], a[1], w, b[1] - a[1]))
    for a, b, w_, h in cells:
        if g.random() > motif: continue
        t = g.integers(0, 4); s = r * small
        if t == 0: N.flame(a, b + h * .16, w_ * .50, h * .56, s, o - .03, 6)
        elif t == 1: N.ring(a, b + h * .40, w_ * .44, w_ * .44 * N.u, s, o - .03); N.flame(a, b + h * .56, w_ * .22, h * .22, s * .9, o - .03, 5)
        elif t == 2: N.ring(a, b + h * .32, w_ * .30, w_ * .30 * N.u, s, o - .03, 8); N.ring(a, b + h * .52, w_ * .34, w_ * .34 * N.u, s, o - .03, 8)
        else: N.strand(np.c_[np.full(4, a), np.linspace(b, b + h * .42, 4)], s, s, o - .03); [N.strand(lead((a, b + h * .42), (a + e * w_ * .30, b + h * .66), 5), s, s * .8, o - .03) for e in (-1, 1)]
    return cells


# ---------- 沿着一条路弯过去 ----------
class Way:
    """一条路：点 (x, y, z)。along 把“直着做好的东西”弯到路上：u 沿路走了多远，v 往右多少，z 比路面高多少；level=True 就不跟着路的高低走。"""
    def __init__(s, P, n=200):
        C = k.curve(np.asarray(P, float), n); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, :2], axis=0), axis=1))]; s.q, s.C, s.L = q, C, q[-1]; T = unit(np.gradient(C[:, :2], q, axis=0)); s.N = np.c_[T[:, 1], -T[:, 0]]; s.T = T
    def at(s, u, v=0.0, z=0.0, level=False):
        u = np.asarray(u, float); f = lambda A_: np.stack([np.interp(u, s.q, A_[:, i]) for i in range(A_.shape[1])], -1); C, N, T = f(s.C), f(s.N), f(s.T); e = np.where(u < 0, u, np.where(u > s.L, u - s.L, 0)); P = C.copy(); P[..., :2] += N * np.asarray(v, float)[..., None] + T * e[..., None]; P[..., 2] = (0 if level else P[..., 2]) + z; return P
    def along(s, level=False): return lambda V: s.at(V[:, 0], V[:, 1], V[:, 2], level)
    def put(s, g, m, level=False, c_=1.0):
        """弯过去摆进 g。不能用 kit 的 xf（它拿单位方块判正反）。"""
        V, Q, T, K = m.arrays(); V = s.at(V[:, 0], V[:, 1], V[:, 2], level); o = M(); o.V = [V]; o.C = [K * c_]; o.n = len(V); o.Q = [Q[:, ::-1]] if len(Q) else []; o.T = [T[:, ::-1]] if len(T) else []; g.put(o); return g


def bar(u0, u1, v0, v1, z0, z1, b=.02, step=.8):
    """一根横杠，沿 u 分成几段，好弯过去。"""
    n = max(2, int((u1 - u0) / step) + 1); s = k.rect(v1 - v0, z1 - z0, b, 1) + [(v0 + v1) / 2, (z0 + z1) / 2]; return c.shell(np.stack([np.c_[np.full(len(s), u), s[:, 0], s[:, 1]] for u in np.linspace(u0, u1, n)]))


def fence(L, h=1.08, post=2.3, step=.56, fine=1, u0=0.0, ends=(True, True), at=None):
    """一段直的栏杆，走到哪弯到哪：底下一道石槛，上头一道扶手，当中一格一朵镂空的烛焰，隔几格一根方柱，柱头一朵收紧的焰。fine：2 近处，1 平常，0 远处。"""
    g = M(); n6, nf = ((4, 5), (5, 7), (6, 11))[fine]; g.put(bar(u0, u0 + L, -.13, .13, 0, .13, .03)); g.put(bar(u0, u0 + L, -.17, .17, h - .13, h, .045)); fine and g.put(bar(u0, u0 + L, -.09, .09, h - .20, h - .13, .02))
    P = np.asarray(at, float) if at is not None else u0 + np.linspace(0, L, max(1, round(L / post)) + 1); P0 = P if at is None else np.unique(np.r_[u0, P, u0 + L])
    for a, b in zip(P0[:-1], P0[1:]):
        a, b = a + .16, b - .16; n = max(1, round((b - a) / step)); e = (b - a) / n
        if b - a < .15: continue
        for i in range(n):
            u = a + e * (i + .5); H = h - .33
            g.put(k.rim(k.resample(k.flame(e * .94, H * 1.0, nf, (u, .13)), .05 if fine == 2 else .11), .032, 0, n6 - 1))
            if fine: g.put(k.rim(k.resample(k.flame(e * .46, H * .50, max(4, nf - 3), (u, .13 + H * .10)), .06 if fine == 2 else .12), .018, 0, 4))
            if i: g.put(tube([(a + e * i, 0, .1), (a + e * i, 0, h - .16)], .034, n6 - 1, up=(1, 0, 0), caps=False))
    for i, u in enumerate(P):
        if (i == 0 and not ends[0]) or (i == len(P) - 1 and not ends[1]): continue
        g.put(newel(h, fine), k.move((u, 0, 0)))
    return g


def newel(h=1.08, fine=1, s=1.0):
    """栏杆的方柱：座、身、一叠压顶，上头一只浅盘托着一朵收紧的焰。"""
    w = .15 * s; sec = lambda e: k.rect(2 * (w + e), 2 * (w + e), .03, 1); R = [(.05, -.03), (.05, .16), (0, .21), (0, h - .08), (.03, h - .05), (.03, h + .01), (.075, h + .04), (.075, h + .085), (.02, h + .125), (-.05, h + .145)]
    g = c.shell(np.stack([np.c_[sec(e), np.full(len(sec(e)), z)] for e, z in R])); H = h + .135; q = [(.05, H), (.085, H + .02), (.095, H + .05), (.045, H + .07), (.070, H + .09), (.050, H + .14), (.018, H + .20), (.003, H + .27)]; g.put(lathe([(a * s, b) for a, b in q], (4, 6, 8)[fine], math.pi / 4 if fine == 0 else 0)); return g


def steps(w, n, riser, tread, nose=.035):
    """n 级台阶，直的：u 往前，z 往上，第一级的底在 0。w：左右多宽（可以是 u 走了几成的函数）。"""
    g = M()
    for i in range(n): a = w(i / max(1, n - 1)) if callable(w) else w; g.put(bar(i * tread - nose, (i + 1) * tread + .02, -a / 2, a / 2, i * riser + riser - .07, (i + 1) * riser, .015, 9)); g.put(k.box((i * tread, -a / 2 + .03, max(0, i * riser - .10)), ((i + 1) * tread, a / 2 - .03, (i + 1) * riser - .07)))
    return g
