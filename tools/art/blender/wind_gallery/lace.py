"""镂空的格栅和栏杆：在一张曲面上画线，再沿着线扫出石条。
灯罩、小露台底下的撑架、圆台底下那一圈，用的都是这一套：Skin 给出曲面，strand 是面上的一条线，格子的开口一律是烛焰的样子（下头圆、上头收成长尖）。"""
import math, numpy as np
import plan as p, kit as k, carve as c
from kit import M, A, unit, rng, ss, sweep, tube, lathe, circle
from forms import Part, resample
UP = A(0, 0, 1)
HEX = np.array([(0, 1.30), (-.74, .86), (-1.02, .02), (-.70, -.85), (.70, -.85), (1.02, .02), (.74, .86)])              # 石条的截面：朝外起一道圆脊，亮面和暗面分得开
DIA = np.array([(0, 1.35), (-1, -.55), (1, -.55)])                                                    # 远处、细处用的：三条棱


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


PEN = np.array([(0, 1.30), (-.96, .22), (-.62, -.90), (.62, -.90), (.96, .22)])                                # 窗花格的石条：五条棱
def tracery(N, f, z0, z1, n, lam, r, o, g, seg=6, sec=PEN, motif=.85, small=.60, warp=.16, jit=.05, up=1.15, q=.80, low=5):
    """一整扇窗花格：细石条从底下往上走，左右分开再合拢，围成一朵朵烛焰，上一排的尖插在下一排两朵当中；焰里再嵌圈、嵌小焰。
    f：横着从哪到哪；n：横着几朵；lam：叠一层升多高（一朵高两层）；up 大于 1：越往上越密；motif：几成的焰里有花；low：花的圈分几段。"""
    w = (f[1] - f[0]) / n; m = max(2, round((z1 - z0) / lam)); lam = (z1 - z0) / m; J = {}; s0 = g.uniform(0, 50); D = w * N.u; lift = lambda y: float(z0 + (z1 - z0) * (1 - (1 - np.clip((y - z0) / (z1 - z0), 0, 1)) ** up)); thick = lambda j: r * (1.08 - .42 * j / m)
    def node(j, i):
        if (j, i) not in J:
            x, y = f[0] + w * (i + .5 * (j % 2)), z0 + lam * j; e = j % 2 == 0 and i in (0, n); a = math.sin(y * .55 + i * 1.5 + s0) * math.cos(x * N.u * .5 + 2 * s0); b = math.sin(x * N.u * .8 + y * .3 + s0); J[j, i] = (x + (0 if e else w * (jit * g.normal() + warp * a)), lift(y + (0 if j in (0, m) else lam * (jit * g.normal() + warp * b))))
        return J[j, i]
    for j in range(m):
        for i in range(n + (j % 2 == 0)):
            a = node(j, i); R = thick(j)
            for ii in ((i - 1, i) if j % 2 == 0 else (i, i + 1)):
                if 0 <= ii <= n - ((j + 1) % 2): N.strand(lead(a, node(j + 1, ii), seg, q), R, R * .92, o, sec)
            if j + 2 > m or (j % 2 == 0 and i in (0, n)) or g.random() > motif: continue
            x, b, h = a[0], a[1], node(j + 2, i)[1] - a[1]; t = R * small; O = o - .03; ring = lambda x_, y, d, k_=t: N.ring(x_, y, d / N.u, d, k_, O, low + 3 if d > .5 * D else low + 1); kind = g.integers(0, 5); mull = lambda y0, y1: N.strand(np.c_[np.full(2, x), (y0, y1)], t, t, O, sec)
            if kind == 0: mull(b, b + h * .17); N.flame(x, b + h * .15, w * .52, h * .56, t, O, low)                                               # 焰里套一朵小焰
            elif kind == 1: d = min(.56 * D, .34 * h); ring(x, b + h * .42, d); mull(b, b + h * .42 - d / 2); ring(x, b + h * .42 + d / 2 + .13 * D, .26 * D, t * .8)      # 一只大圈，头上顶一只小的
            elif kind == 2: d = min(.42 * D, .25 * h); y = b + h * .36; mull(b, y); [ring(x + e * d / 2 / N.u, y, d) for e in (-1, 1)]; ring(x, y + d * .87, d)            # 三只圈挨着
            elif kind == 3: mull(b, b + h * .34); [N.strand(lead((x, b + h * .34), (x + e * w * .34, b + h * .62), 4), t, t * .8, O, sec) for e in (-1, 1)]; N.flame(x, b + h * .34, w * .26, h * .34, t * .8, O, low)      # 一根直棂分成两叉，叉里一朵
            else: [N.flame(x + e * w * .20, b + h * .20, w * .33, h * .34, t * .9, O, low) for e in (-1, 1)]; ring(x, b + h * .54 + .10 * D, .46 * D, t * .9)             # 两朵小焰并排，尖上托着一只圈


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


RAILS = np.array([(-.150, -.130), (.150, -.130), (.172, -.108), (.172, -.088), (.140, -.070), (.140, -.052), (.166, -.040), (.166, -.014), (.120, .000), (.084, -.010), (.056, .014), (.022, .030), (-.022, .030), (-.056, .014), (-.084, -.010), (-.120, .000), (-.166, -.014), (-.166, -.040), (-.140, -.052), (-.140, -.070), (-.172, -.088), (-.172, -.108)])      # 近处扶手的断面：当中一道圆脊，两边各一道凹槽
def run(sec, u0, u1, z, step=.8):
    """一根有线脚的长杠，断面 sec (左右, 高)，沿 u 分成几段。"""
    n = max(2, int((u1 - u0) / step) + 1); return c.shell(np.stack([np.c_[np.full(len(sec), u), sec[:, 0], sec[:, 1] + z] for u in np.linspace(u0, u1, n)]))


def bud(h, r, n=20, twist=.55, lobes=5):
    """柱头上那朵收紧的焰：几瓣拧着往上收，像刚灭的灯芯。"""
    t = np.array([0, .06, .14, .24, .36, .50, .64, .78, .90, 1.0]); R = r * np.array([.62, .92, 1.0, .97, .84, .64, .43, .24, .10, .012]); a = np.arange(n) * 2 * math.pi / n; V = np.stack([np.stack([R[i] * (1 + .21 * np.cos(lobes * (a + twist * t[i] * 2.2)) * min(1, 6 * t[i])) * np.cos(a), R[i] * (1 + .21 * np.cos(lobes * (a + twist * t[i] * 2.2)) * min(1, 6 * t[i])) * np.sin(a), np.full(n, t[i] * h)], -1) for i in range(len(t))]); return c.shell(V)


def fence(L, h=1.08, post=2.3, step=.56, fine=1, u0=0.0, ends=(True, True), at=None):
    """一段直的栏杆，走到哪弯到哪：底下一道石槛，上头一道扶手，当中一格一朵镂空的烛焰，隔几格一根方柱，柱头一朵收紧的焰。fine：2 近处，1 平常，0 远处。"""
    g = M(); n6, nf = ((4, 5), (5, 7), (6, 11))[fine]; g.put(bar(u0, u0 + L, -.13, .13, 0, .13, .03)); g.put(run(RAILS, u0, u0 + L, h) if fine == 2 else bar(u0, u0 + L, -.17, .17, h - .13, h, .045)); fine and g.put(bar(u0, u0 + L, -.09, .09, h - .20, h - .13, .02))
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
    """栏杆的方柱：座、身、一叠压顶，上头一只浅盘托着一朵收紧的焰。近处的四面各嵌一扇小焰窗，压顶多几层。"""
    w = .15 * s; sec = lambda e, b=.03: k.rect(2 * (w + e), 2 * (w + e), b, 1)
    if fine < 2: R = [(.05, -.03), (.05, .16), (0, .21), (0, h - .08), (.03, h - .05), (.03, h + .01), (.075, h + .04), (.075, h + .085), (.02, h + .125), (-.05, h + .145)]
    else: R = [(.055, -.03), (.055, .10), (.035, .125), (.045, .15), (.045, .175), (.0, .215), (0, h - .19), (.022, h - .165), (.022, h - .135), (.004, h - .115), (.004, h - .07), (.050, h - .03), (.050, h + .005), (.030, h + .02), (.078, h + .06), (.090, h + .075), (.090, h + .110), (.062, h + .125), (.030, h + .150), (.022, h + .170), (-.045, h + .190), (-.065, h + .195)]
    g = c.shell(np.stack([np.c_[sec(e, .03 if fine < 2 else .034), np.full(len(sec(e)), z)] for e, z in R])); H = h + (.135 if fine < 2 else .185)
    if fine < 2: q = [(.05, H), (.085, H + .02), (.095, H + .05), (.045, H + .07), (.070, H + .09), (.050, H + .14), (.018, H + .20), (.003, H + .27)]; return g.put(lathe([(a * s, b) for a, b in q], (4, 6, 8)[fine], math.pi / 4 if fine == 0 else 0))
    g.put(lathe([(.050, H), (.078, H + .012), (.092, H + .030), (.088, H + .048), (.052, H + .062), (.036, H + .072), (.036, H + .085)], 14)); g.put(bud(.27, .074), k.move((0, 0, H + .080)))
    for a in range(4): f = k.rim(k.resample(k.flame(.17, .52, 9, (0, .27)), .035), .017, -w - .002, 5).put(k.rim(k.resample(k.flame(.075, .26, 6, (0, .35)), .035), .011, -w - .002, 4)); t = a * math.pi / 2; g.put(f, k.frame((0, 0, 0), (math.cos(t), math.sin(t), 0), (-math.sin(t), math.cos(t), 0), UP))
    return g


def steps(w, n, riser, tread, nose=.035):
    """n 级台阶，直的：u 往前，z 往上，第一级的底在 0。w：左右多宽（可以是 u 走了几成的函数）。"""
    g = M()
    for i in range(n): a = w(i / max(1, n - 1)) if callable(w) else w; g.put(bar(i * tread - nose, (i + 1) * tread + .02, -a / 2, a / 2, i * riser + riser - .07, (i + 1) * riser, .015, 9)); g.put(k.box((i * tread, -a / 2 + .03, max(0, i * riser - .10)), ((i + 1) * tread, a / 2 - .03, (i + 1) * riser - .07)))
    return g
