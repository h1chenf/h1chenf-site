"""蜡：等在门前的人点的大蜡烛，烧化了把门和台阶一起封住。
门两边是两堆一人多粗的蜡烛塔，一支压着一支往前矮下来；台阶两旁是一片高矮错落的烛；门拱和柱头上挂着蜡坠；
两股蜡从门脚淌下台阶，和地上那滩连成一片。人走的那条线上不放蜡。
做法：不用体素。先有一个面（烛身、墙、台阶），再算每一点上压着多厚的蜡（runs），往外推出去：淌痕的边是清楚的，不会糊成面条。
单位米。右边做一份，左边镜像；小蜡烛左右各做各的。"""
import math, numpy as np
import plan as p, kit as k, court
from forms import Part, both, UP, arch, shift, resample
from kit import M, A, unit, rng, ss, curve, noise1, tube, lathe
from plan import W, ZL, ZP, YW, YD, DW, DZS, DZT, on
TAU = 2 * math.pi


class Tub:
    """一堆网格，连同每个点有多暖（挨着火苗的地方）。"""
    def __init__(s): s.m, s.w = M(), []
    def put(s, m, xf=None, warm=0.0): s.w.append(np.broadcast_to(np.asarray(warm, np.float32), (m.n,)).copy()); s.m.put(m, xf); return s
    def done(s): s.m.warm = np.concatenate(s.w) if s.w else np.zeros(0, np.float32); return s.m


def noise2(x, y, seed=0):
    """二维平滑噪声，-1..1。"""
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x), np.floor(y); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0] * 2 - 1
    return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g


# ---------- 淌下来的蜡有多厚 ----------
def runs(a, s, R, wrap=None, p_=5.0, sheet=None):
    """面上每一点压着多厚的蜡。a：横着量的位置，s：顺着往下量的长度。R：[(横向位置, 起点, 长, 半宽, 厚, 种子)...]：
    中段收细，梢头鼓成圆头。wrap(a, a0)：绕一圈的面上怎么量横向距离。sheet：(往下盖到哪, 厚)，起头连成一片的那层。"""
    h = np.zeros(np.broadcast(a, s).shape)
    if sheet is not None: d = np.clip((sheet[0] - s) / max(sheet[1] * 1.6, 1e-3), 0, 1); h += (sheet[1] * np.sqrt(1 - (1 - d) ** 2)) ** p_
    for a0, s0, L, w, T, q in R:
        u = np.clip((s - s0) / L, 0, 1); w1 = w * (1 - .36 * ss(.10, .72, u) + .17 * np.exp(-((u - .95) / .07) ** 2)); e = w * .80; dx = (a - a0 if wrap is None else wrap(a, a0)) - .30 * w * noise1(s / (3.2 * w) + q * 7.7, int(q)) * ss(0, .3, u); ds = np.maximum(s - (s0 + L - e), 0) * w / e; up = np.maximum(s0 + w * 1.2 - s, 0) * .8; x = np.sqrt(dx * dx + ds * ds + up * up) / w1
        h += (T * (1 - .22 * ss(.1, .7, u) + .30 * np.exp(-((u - .96) / .08) ** 2)) * np.sqrt(np.clip(1 - x * x, 0, 1))) ** p_
    return h ** (1 / p_)


def tallow(r, h, seed=0, dome=.35, m=3.2, new=(7, .18, .45, .34, .13), old=(6, .55, 1.05, .20, .06), sheet=.10, gap=None, taper=.10, foot=.30, sq=1.0, na=None, ds=None, lean=(0, 0), rough=.025, prof=None, by=None, bare=False, skip=0.0):
    """一支烧化的蜡烛，立在原点，顶朝上。r、h 粗和高；dome 顶上圆多高（按粗的倍数），m 越大顶越平。
    new：新淌下来的一层（几道, 最短, 最长, 半宽, 厚）；old：早先淌到脚下的细道子。长短按高的倍数，by 给了就按它的倍数；宽和厚按粗的倍数。
    gap：正面（朝镜头）空出多宽的角，露出里头的烛身。sq：前后压扁多少。prof：不是烛身，是别的车出来的东西（柱头）[(半径, 高)...]，从顶到底。
    bare：只留压着蜡的地方，底下那件东西自己露出来。skip：从顶心往外多远才算口沿（柱头的帽子宽）。"""
    g = rng(seed * 101 + 7); by = by or h; na = na or int(np.clip(TAU * r / .045, 22, 132)); H = r * dome; ds = ds or float(np.clip(r * .055, .022, .060))
    if prof is None: f = np.linspace(0, math.pi / 2, max(6, int((r + H) / ds * .8))); R0, Z0 = r * np.sin(f) ** (2 / m), h - H + H * np.cos(f) ** (2 / m); q = np.linspace(0, 1, max(8, int((h - H) / ds)))[1:]; R0, Z0 = np.r_[R0, r * (1 + taper * q)], np.r_[Z0, (h - H) * (1 - q)]
    else: R0, Z0 = np.array(prof, float).T
    S = np.r_[0, np.cumsum(np.hypot(np.diff(R0), np.diff(Z0)))]; u = np.linspace(0, S[-1], max(len(S), int(S[-1] / ds))); R0, Z0 = np.interp(u, S, R0), np.interp(u, S, Z0); S = u; Tn = np.gradient(np.c_[R0, Z0], axis=0); Tn /= np.linalg.norm(Tn, axis=1, keepdims=True) + 1e-9; Nr, Nz = -Tn[:, 1], Tn[:, 0]
    if prof is not None: Nr, Nz = (np.convolve(np.pad(x, 6, 'edge'), np.ones(13) / 13, 'valid') for x in (Nr, Nz))
    t = np.arange(na) * TAU / na - math.pi / 2; TT, SS = np.meshgrid(t, S); RR = R0[:, None]; wrap = lambda a, a0: ((a - a0 + math.pi) % TAU - math.pi) * np.maximum(RR, r * .30); s1 = r * .55 + skip
    def lot(n, lo, hi, w, th, jit=.32):
        L = []
        for i in range(n):
            a = (TAU * (i + g.uniform(-jit, jit)) / n) if gap is None else gap / 2 + (TAU - gap) * (i + .5 + g.uniform(-.2, .2)) / n; b = abs((a + math.pi) % TAU - math.pi); l = by * (g.uniform(lo, hi) if gap is None else (lo + (hi - lo) * ss(gap / 2 * .9, gap / 2 + 1.3, b)) * g.uniform(.72, 1.15)); wi = r * w * g.uniform(.72, 1.30); L.append((a - math.pi / 2, skip + r * .55 * g.uniform(.5, 1.0), max(l + r * .6, wi * 2.2), wi, r * th * g.uniform(.75, 1.25), g.integers(1, 900)))
        return L
    A_, B_ = lot(*old), lot(*new); lo = r * .5 + H * .6 + skip; D = runs(TT, SS, A_, wrap) + runs(TT, SS, B_, wrap, 5.0, (lo + by * sheet * (1 + .35 * noise1(TT * 1.6 + 9, seed)), r * new[4] * .85) if sheet else None); wet = D > .012; D = D + r * rough * noise2(TT * 2.0 + 20, SS / r * .9, seed) * ss(0, r * .4, SS)
    if foot: w_ = 1 + .55 * runs(TT, 0 * SS, [(a, -1, 1.4, max(.5, 1.6 * w / r) * .5, 1, 1) for a, _, L, w, _, _ in A_ + B_ if L > h * .7], lambda a, a0: (a - a0 + math.pi) % TAU - math.pi) + .18 * noise1(TT * 2.3, seed + 4); D = D + r * foot * w_ * np.exp(-Z0[:, None] / (r * .30))
    x = (R0[:, None] + D * Nr[:, None]) * np.cos(TT); y = (R0[:, None] + D * Nr[:, None]) * np.sin(TT) * sq; z = Z0[:, None] + D * Nz[:, None]
    if prof is None: z[-1] = -.05
    c = np.stack([noise1(z[:, :1] * .35 / max(r, .2), seed + 1), noise1(z[:, :1] * .35 / max(r, .2), seed + 2)], -1) * r * .05 * (prof is None); X = np.stack([x + c[..., 0] + lean[0] * z / h, y + c[..., 1] + lean[1] * z / h, z], -1); X[0] = X[0].mean(0)
    n = len(S); i, j = np.arange(n - 1)[:, None], np.arange(na)[None]; j2 = (j + 1) % na; F = np.stack([i * na + j, (i + 1) * na + j, (i + 1) * na + j2, i * na + j2], -1); F = F.reshape(-1, 4); o = M().add(X.reshape(-1, 3), F)
    if bare: o.Q = [F[wet.reshape(-1)[F].any(1)]]; o = drop(o)
    return o


# ---------- 火苗 ----------
def fire(h, lean=0.0, n=9):
    """一朵火：下头圆、上头尖。连着一小截芯。"""
    t = np.linspace(0, 1, 11); R = h * .17 * np.sqrt(np.clip(t, 0, 1)) * (1 - t) ** .85 * 1.95; g = lathe(np.c_[np.maximum(R, 1e-4), t * h + h * .10], n, close=True); wick = tube([(0, 0, -h * .25), (.0, 0, h * .06), (h * .02, 0, h * .24)], [h * .035, h * .03, h * .022], 5); xf = lambda V: V + np.c_[lean * V[:, 2] ** 2 / max(h, 1e-3), 0 * V[:, 2], 0 * V[:, 2]]; return M().put(g, xf), wick


class Lot:
    """攒一片蜡烛：烛身、芯、火，还有每朵火在哪。"""
    def __init__(s): s.wax, s.body, s.fire, s.wick, s.at = Tub(), Tub(), M(), M(), []
    def light(s, o, h, big=1.0): f, w = fire(h); s.fire.put(f, k.move(o)); s.wick.put(w, k.move(o)); s.at.append((*o, h * big))
    def small(s, x, y, z, r, h, seed, lit=True, melt=1.0):
        """一支小的：身子干净，顶上一圈往下淌几道。"""
        g = rng(seed * 17 + 3); m = tallow(r, h, seed, .22, 5.0, (int(g.integers(3, 6)), .06, .16 + .34 * melt * g.random(), .26, .12), (int(g.integers(1, 4)), .3, .95, .17, .07), .02 + .03 * melt, taper=.03, foot=.16 * melt, na=int(np.clip(TAU * r / .032, 14, 40)), ds=float(np.clip(r * .16, .022, .05)), rough=.02, lean=g.normal(0, .02, 2) * h); V = m.arrays()[0]; s.body.put(m, k.move((x, y, z)), (.85 if lit else .10) * np.exp(-np.maximum(h - V[:, 2], 0) / (r * 1.6 + .22)))
        if lit: s.light((x, y, z + h), .17 * (r / .14) ** .35)
    def big(s, x, y, z, r, h, seed, lit=False, rz=0.0, **kw):
        m = tallow(r, h, seed, **kw); V = m.arrays()[0]; s.wax.put(m, k.move((x, y, z), 1, rz), (.55 if lit else 0) * np.exp(-np.maximum(h - V[:, 2], 0) / (r * .9)))
        if lit: s.light((x, y, z + h), .26, 1.5)
    def parts(s, name, sym=True):
        q = [(s.wax.done(), '蜡'), (s.body.done(), '烛'), (s.wick, '芯'), (s.fire, '火')]; q = [(m, x) for m, x in q if m.n]; o = both('蜡', *q) if sym else Part('蜡', q); o.fires = np.array(s.at + ([(-x, *b) for x, *b in s.at] if sym else [])); return o


# ---------- 蜡铺在地上、台座上 ----------
class Drift:
    """台阶两旁那片台座上盖着的蜡：照着石头的高低垫平、抹圆，顺着坡往下淌出一道道。z(x, y)：蜡面有多高，蜡烛照这个落脚。"""
    X0, X1, Y0, Y1, D = 8.2, 16.6, 5.4, 15.6, .055
    def __init__(s, seed=0):
        from scipy.ndimage import gaussian_filter, maximum_filter
        x, y = np.arange(s.X0, s.X1, s.D), np.arange(s.Y0, s.Y1, s.D); X, Y = np.meshgrid(x, y); raw = np.array([[court.height(a, b) for a in x] for b in y]); s.x, s.y, s.raw = x, y, raw; g = lambda a, w: gaussian_filter(a, w / s.D, mode='nearest')
        top = g(maximum_filter(raw, int(.20 / s.D)), .09); wide = g(raw, .30); Z = np.maximum(top, wide * .97) + .045; q = ss(p.W1 - .02, p.W1 + .06, X) * ss(5.9, 7.2, Y + .5 * noise1(X * .7, 3))
        slope = np.clip(np.hypot(*np.gradient(g(raw, .35), s.D)), 0, 3); a = X * .92 - Y * .30                                                                                               # 顺坡的淌痕：坡越陡越明显
        st = np.abs(noise1(a * 3.1 + .5 * noise2(X * .5, Y * .5, 5), 11)) ** .7 * .6 + np.abs(noise1(a * 7.3 + .4 * noise2(X, Y * .6, 6), 12)) ** .7 * .4; Z = Z + .13 * ss(.2, 1.4, slope) * (st - .5) + .05 * noise2(X * 1.3, Y * 1.3, 7); s.X, s.Y = X, Y; s.Z = np.where(q > .02, Z * q + (raw - .25) * (1 - q), raw - .3); s.on = s.Z > raw - .22
    def z(s, x, y): i = np.clip((np.abs(x) - s.X0) / s.D, 0, len(s.x) - 1).astype(int); j = np.clip((y - s.Y0) / s.D, 0, len(s.y) - 1).astype(int); return float(np.maximum(s.Z[j, i], s.raw[j, i]))
    def mesh(s): b = len(s.x); m = k.grid(np.stack([s.X, s.Y, s.Z], -1)); F = m.Q[0]; ok = s.on.reshape(-1); m.Q = [F[ok[F].any(1)]]; return drop(m)


def drop(m):
    """没有面用到的点去掉。"""
    V, Q, T, C = m.arrays(); u = np.zeros(len(V), bool); u[Q.reshape(-1)] = True; u[T.reshape(-1)] = True; n = np.cumsum(u) - 1; g = M().add(V[u], n[Q], C[u]); return g if not len(T) else g.add(np.zeros((0, 3)), n[T])


def puddle(blobs, x0, x1, y0, y1, d=.05, th=.10, seed=0):
    """地上一滩：圆头的舌头一条压一条往外淌，边是鼓的，不是一张纸。blobs：[(x, y, 朝哪, 长, 半宽, 厚的倍数)...]"""
    x, y = np.arange(x0, x1, d), np.arange(y0, y1, d); X, Y = np.meshgrid(x, y); Z = np.zeros(X.shape); wx, wy = X + .16 * noise2(X * 1.1, Y * 1.1, seed + 1), Y + .16 * noise2(X * 1.1, Y * 1.1, seed + 2)
    for bx, by, a, L, w, e in blobs:
        c, s_ = math.cos(a), math.sin(a); u = np.clip((wx - bx) * c + (wy - by) * s_, 0, L); q = 1 - np.hypot(wx - bx - u * c, wy - by - u * s_) / (w * (1 - .25 * u / L)); t = th * e * np.sqrt(np.clip(1 - (1 - np.clip(q * 2.4, 0, 1)) ** 2, 0, 1)); Z = np.where(t > 0, np.maximum(Z, t) + .45 * np.minimum(Z, t), Z)
    m = k.grid(np.stack([X, Y, np.where(Z > 0, Z, -.04)], -1)); F = m.Q[0]; ok = (Z > 0).reshape(-1); m.Q = [F[ok[F].any(1)]]; return drop(m)


def floor_wax():
    """两边墙脚的一滩，前沿在人身后五米。"""
    g = rng(31); B = []
    for i in range(30): x = 8.7 + 8.8 * (i + g.random()) / 30; y = 7.5 - 1.1 * ss(9.5, 13, x) + g.uniform(-.2, .6); B.append((x, y, -math.pi / 2 + g.normal(0, .50) - .35 * (x < 10), g.uniform(.5, 1.6), g.uniform(.34, .72), g.uniform(.7, 1.3)))
    for i in range(14): B.append((8.9 + g.uniform(-.4, .9), 7.7 + 2.4 * g.random(), math.pi + g.normal(.3, .5), g.uniform(.4, 1.4), g.uniform(.28, .5), g.uniform(.6, 1.1)))
    for i in range(26): B.append((9.0 + 8.2 * g.random(), 8.2 + 1.5 * g.random(), g.uniform(0, TAU), .5, g.uniform(.6, 1.0), 1.2))
    for i in range(14): B.append((8.0 + 8.4 * g.random(), 5.1 + .8 * g.random(), g.uniform(0, TAU), .03, g.uniform(.05, .13), g.uniform(.25, .5)))                                    # 溅开的蜡点
    return puddle(B, 6.2, 17.6, 3.4, 10.4, .05, .12, 5)


def sides():
    """台座朝着台阶的那一面：每一层的沿上积一道，再一条条往下挂。"""
    t = M(); g = rng(63); T = [(9.4 + .82 * i, 9.4 + .82 * (i + 1), 2 * p.STEP * (i + 1)) for i in range(5)] + [(13.5, 14.94, 12 * p.STEP), (14.94, 17.2, ZL)]
    for i, (y0, y1, zt) in enumerate(T):
        y = np.linspace(y0 - .06, y1 + .10, max(20, int((y1 - y0) / .035))); s = np.linspace(-.26, 1.5, 60); Y, SS_ = np.meshgrid(y, s); R = [(g.uniform(y0, y1), -.12, g.uniform(.25, 1.25), g.uniform(.06, .15), g.uniform(.07, .13), g.integers(1, 900)) for _ in range(int(3 + 7 * (y1 - y0)))]; e = ss(0, .10, np.minimum(Y - y0 + .06, y1 + .10 - Y)); h = runs(Y, SS_, R, None, 4.0, (.16 + .10 * noise1(Y * 4, i), .10)) * e
        x = np.where(SS_ < 0, p.W1 + .02 - SS_ * 1.0 - .02, p.W1 - .02 - h); z = np.where(SS_ < 0, zt + h * .8 + .01, zt - SS_ + h * .4 * np.exp(-SS_ / .1)); m = k.grid(np.stack([x, Y, z], -1)); F = m.Q[0]; m.Q = [F[(h > .008).reshape(-1)[F].any(1)]]; t.put(drop(m))
    return t


def ramp(d=.035, soft=.045, lip=.05):
    """台阶的侧影，从门前台子一路到地上，沿和里角只抹圆一点点；沿往外挑出 lip，蜡从那里垂直挂下来。返回 (每点的 y z, 朝外的方向, 往下走的长度, 每一级的沿在多长处)。"""
    from scipy.ndimage import gaussian_filter1d
    P, E = [(p.YP + 2.6, ZP)], []
    for y0, n, t, z0 in ((p.Y2, p.N2, p.T2, ZL), (p.Y1, p.N1, p.T1, 0.0)):
        for i in range(n)[::-1]: P += [(y0 + i * t - lip, z0 + (i + 1) * p.STEP), (y0 + i * t - lip, z0 + i * p.STEP)]; E.append(P[-2])
    P = resample(np.array(P + [(p.Y1 - 3.0, 0)]), d, False); P = gaussian_filter1d(P, soft / d, axis=0, mode='nearest'); P = resample(P, d, False); T = unit(np.gradient(P, axis=0)); S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return P, np.c_[T[:, 1], -T[:, 0]], S, [S[np.argmin(np.hypot(P[:, 0] - y, P[:, 1] - z))] for y, z in E]


CREST = [(4.2, 22.6), (4.4, 20.9), (4.9, 19.2), (5.5, 17.6), (6.0, 16.2), (6.6, 14.8), (7.3, 13.4), (8.0, 12.0), (8.7, 10.6), (9.4, 8.8)]          # 蜡斜着淌下台阶走的路 (x, y)


STRANDS = [(0, 0, .2, 19.6, .36, .22), (-.32, -.62, .4, 8.4, .27, .18), (.42, .78, 3.6, 16.2, .38, .20), (.95, 1.45, 8.6, 11.0, .32, .18), (-.28, -.82, 9.2, 6.6, .25, .17), (-.10, -.42, 12.6, 6.6, .30, .18), (-.70, -1.15, 6.4, 3.9, .15, .145), (1.25, 2.0, 12.4, 7.0, .27, .17), (.62, .40, 1.0, 6.2, .22, .17), (-.55, -1.40, 10.4, 3.7, .17, .145), (-.60, -1.45, 14.6, 3.4, .16, .14)]        # 淌下台阶的几股：离那条斜路多远（起头、收尾）、从哪里起、多长、半宽、厚


def stairs():
    """两股从门脚淌下来的蜡：几道粗的像树根一样并着、绞着往下爬，台阶的棱在蜡底下微微拱起来，两边薄的地方石头的沿露在外头，零零落落挂几道细的。"""
    P, N, S, E = ramp(.035, .19); g = rng(77); x = np.arange(1.7, 10.9, .035); X, Q = np.meshgrid(x, S); C = curve(np.array(CREST), 80); cx = lambda y: np.interp(y, C[::-1, 1], C[::-1, 0]); mid = cx(P[:, 0]); pw = 4.0; H = np.zeros(X.shape); wob = X - mid[:, None] + .07 * noise2(X * .8, Q * .7, 11)
    for j, (u0, u1, s0, L, w, th) in enumerate(STRANDS): v = np.clip((S - s0) / L, 0, 1); H += runs(wob - (u0 + (u1 - u0) * v + .17 * noise1(S * .42 + 3 * j, 40 + j))[:, None], Q, [(0, s0, L, w * 1.25, th, 50 + j)], None, pw) ** pw
    def pool(x0, s0, w, l, th, seed):
        nonlocal H
        i0, i1 = np.searchsorted(S, (s0 - l * 1.3, s0 + l * 1.3)); a, b = X[i0:i1], Q[i0:i1]; q = np.hypot((a - x0) / w, (b - s0) / l) * (1 + .16 * noise2(a * 2.2, b * 2.2, seed) + .07 * noise2(a * 5, b * 5, seed + 1)); H[i0:i1] += (th * np.sqrt(np.clip(1 - np.clip(q, 0, 1) ** 4, 0, 1))) ** pw
    for i in range(9): pool(4.5 + g.uniform(-.7, .9), g.uniform(.3, 2.2), g.uniform(.5, .9), g.uniform(.4, .8), g.uniform(.10, .15), 400 + i)                                    # 门前台子上
    yl = np.interp(np.linspace(p.Y2 - .1, p.YL + .1, 7), P[::-1, 0], S[::-1])
    for i, s0 in enumerate(yl): pool(5.7 + g.uniform(-.8, .8), s0, g.uniform(.5, .95), g.uniform(.35, .7), g.uniform(.09, .13), 420 + i)                                         # 两段之间的平台上
    for i in range(12): pool(8.9 + g.uniform(-1.1, 1.3), E[-1] + .30 + g.uniform(0, 1.5), g.uniform(.35, .85), g.uniform(.3, .6), g.uniform(.08, .13), 440 + i)                      # 台阶脚下
    H = H ** (1 / pw) * np.sqrt(ss(S[-1] - .05, S[-1] - .60, Q) * ss(0, .4, Q) * ss(x[-1], x[-1] - .3, X)); T = H - .03 + ss(.04, .12, H) * (.014 * noise2(X * 1.9, Q * 1.2, 24) + .005 * noise2(X * 6, Q * 4, 25))
    m = k.grid(np.stack([X, P[:, 0][:, None] + N[:, 0][:, None] * T, P[:, 1][:, None] + N[:, 1][:, None] * T], -1)); F = m.Q[0][:, ::-1]; m.Q = [F[(H > .012).reshape(-1)[F].any(1)]]; return drop(m)


# ---------- 门两边的蜡烛塔 ----------
def towers(L):
    """两堆：靠外一堆最高，靠门一堆贴着大柱，都是一支压着一支往前矮下来。照概念图量的像素换到世界里。
    每支都是平顶、口沿烧塌了的大蜡烛，蜡从口沿一道道挂下来；隔几支顶上还点着一小支。"""
    g = rng(909)
    def put(u, v, w, y, z0, seed, **kw):
        q = on(u, v, y=y); r = w / 2 * p.depth(q) / p.F; kw = {**dict(dome=.34, m=3.4, new=(10, .5, 3.4, .23, .17), old=(12, 2, 9, .13, .06), sheet=.28, taper=.16, foot=.20, by=r), **kw}; L.big(-q[0], y, z0, r, q[2] - z0, seed, rz=g.uniform(-.6, .6), **kw); return -q[0], y, q[2], r
    top = lambda o, i, h, dx=0.0, r=.17, lit=True: L.small(o[0] + dx * o[3], o[1] - .25 * o[3], o[2] - .10, r, h, 800 + i, lit, 1.2)
    put(437, 234, 25, 21.0, 14.0, 1, lit=True, foot=.10); o = put(431, 270, 38, 20.9, ZP, 2); top(o, 1, .8, .62, .15); o = put(402, 296, 21, 20.6, ZL, 3); top(o, 2, .7, .1, .16)
    for i, (u, v, w, y, h, dx) in enumerate(((425, 343, 24, 20.0, .8, .2), (405, 370, 30, 19.5, 0, 0), (381, 382, 20, 19.9, .6, -.1), (390, 399, 27, 18.9, .9, -.2), (437, 430, 34, 18.3, .8, .35), (400, 445, 31, 18.1, 0, 0), (372, 338, 15, 20.9, 0, 0), (417, 400, 21, 19.2, .55, 0), (447, 385, 18, 19.0, 0, 0))):
        o = put(u, v, w, y, ZL, 4 + i)
        if h: top(o, 3 + i, h, dx, .13 + .10 * o[3])
    for i, (u, v, w, y, z0, h, dx) in enumerate(((490, 262, 13, 20.15, 11, .6, 0), (482, 290, 20, 19.95, 9, 0, 0), (479, 316, 33, 19.45, ZL, .7, -.3), (471, 348, 40, 18.75, ZL, .9, .3), (468, 398, 42, 18.0, ZL, 0, 0), (460, 462, 36, 17.15, ZL - .3, .8, -.25), (488, 420, 22, 18.5, ZL, .6, .1), (440, 480, 24, 16.9, ZL, .7, 0))):
        o = put(u, v, w, y, z0, 20 + i)
        if h: top(o, 14 + i, h, dx, .13 + .08 * o[3])
    for i, (x, y, r, h) in enumerate(((9.9, 17.5, .46, 2.3), (10.6, 16.7, .40, 1.5), (9.0, 16.5, .36, 1.2), (11.2, 18.1, .42, 2.6), (8.2, 16.7, .30, .8), (10.0, 16.2, .28, .75))): L.big(x, y, ZL, r, h, 40 + i, by=r, dome=.32, m=3.2, new=(8, .4, 2.6, .27, .17), old=(9, 1.5, 5, .16, .06), sheet=.25, taper=.14)


# ---------- 台阶两旁的烛阵 ----------
BLOCKS = [(14.75, 6.35, 1.02, 2.80, 0), (13.15, 6.15, .92, 2.72, 0), (16.6, 6.6, .95, 2.35, 0), (13.80, 7.15, .74, 5.75, 1), (14.75, 7.35, .62, 5.05, 0), (12.75, 7.25, .56, 4.95, 0), (15.75, 7.2, .60, 4.1, 0), (12.35, 8.35, .60, 6.15, 0), (11.85, 7.25, .58, 3.35, 0), (11.25, 7.9, .50, 2.45, 0), (10.55, 8.5, .46, 1.75, 0), (9.95, 9.25, .42, 1.95, 0), (13.3, 9.0, .75, 4.95, 0)]
HAND = [(22, 440, 22), (10, 497, 30), (35, 505, 18), (53, 525, 17), (163, 400, 12), (165, 457, 11), (130, 523, 17), (133, 570, 16), (178, 478, 14), (205, 485, 8), (228, 525, 10), (260, 512, 12), (210, 563, 16), (218, 590, 10), (243, 578, 30), (272, 572, 24), (305, 558, 28), (338, 556, 22), (340, 537, 14), (382, 527, 18), (376, 549, 10), (424, 513, 10), (439, 505, 9), (446, 518, 8), (368, 580, 8), (328, 602, 8), (295, 622, 22), (356, 566, 12), (398, 541, 13), (410, 527, 11), (320, 585, 14), (288, 545, 13), (250, 543, 14), (362, 540, 12), (318, 540, 10)]


FLOOR = [(13.05, 4.72, .19, .95), (12.70, 4.52, .17, .30), (11.45, 5.30, .17, .82), (11.12, 5.52, .12, .40), (9.05, 6.25, .20, .38), (8.35, 5.95, .13, .22), (14.15, 4.85, .15, .58), (15.45, 5.0, .20, .85), (10.35, 6.55, .15, .78), (9.72, 6.95, .19, .52), (12.15, 4.95, .10, .24), (10.0, 6.05, .11, .30), (16.4, 5.1, .16, .5)]          # 立在地上的几支：x、y、粗、高


def bank(D, side, seed):
    """一边的小蜡烛：先照图摆那几十支，再往空处补。返回 Lot（世界坐标，side 已经带进去）。"""
    L = Lot(); g = rng(seed); used = [(x, y, r * 1.02) for x, y, r, *_ in BLOCKS]; free = lambda x, y, r, e=.05: all(math.hypot(x - a, y - b) > r + c + e for a, b, c in used)
    for i, (u, v, w) in enumerate(HAND):
        best = None
        for y in np.arange(5.6, 16.6, .1):
            q = on(u, v, y=y); x, r = -q[0], w / 2 * p.depth(q) / p.F
            if x < p.W1 + r * .9 or x > 17.2 or not free(x, y, r, .0): continue
            z = D.z(x, y); h = q[2] - z; c = abs(math.log(max(h, .05) / (.85 + r * 2.2)))
            if h > .25 and (best is None or c < best[0]): best = (c, x, y, z, r, h)
        if best is None or best[0] > 1.4 or best[5] > best[4] * 11: continue
        _, x, y, z, r, h = best; j = g.normal(0, .06, 2) * (side < 0); used.append((x, y, r)); L.small(side * (x + j[0]), y + j[1], z - .06, r, h + .06, seed + i, g.random() < .72, g.uniform(.4, 1.2))
    for i, (x, y, r, h) in enumerate(FLOOR): j = g.normal(0, .10, 2); used.append((x, y, r)); L.small(side * (x + j[0]), y + j[1], 0, r, h * g.uniform(.85, 1.15), seed + 60 + i, i % 5 != 3, 1.5)
    for i in range(900):
        x, y = g.uniform(p.W1 + .15, 14.6), g.uniform(6.0, 16.4); r = float(g.choice([.07, .09, .12, .16, .21], p=[.2, .28, .27, .17, .08]))
        if x < p.W1 + r + .05 or y < 6.4 + .9 * ss(12.5, 9.5, x) or not free(x, y, r, .07) or len(used) > 150: continue
        crowd = .5 + .5 * noise2(x * .8, y * .8, 9)
        if g.random() > .35 + .65 * crowd: continue
        h = r * g.uniform(2.5, 8.5) * (.7 + .6 * crowd); used.append((x, y, r)); L.small(side * x, y, D.z(x, y) - .05, r, h + .05, seed + 100 + i, g.random() < .45, g.uniform(.3, 1.3))
    return L


def blocks(L, D):
    """墙脚那几坨一人多粗的蜡烛，烧化的蜡一层压一层；顶上又插着小的。"""
    for i, (x, y, r, h, lit) in enumerate(BLOCKS):
        L.big(x, y, min(0, 0), r, h, 60 + i, lit=bool(lit), dome=.42 if i % 3 else .55, m=3.2, new=(13, .08, .66, .20, .135), old=(15, .45, 1.05, .125, .065), sheet=.07, taper=.18, foot=.28)
    for i, (x, y, r, z, h) in enumerate(((14.6, 6.1, .20, 2.74, .34), (13.1, 5.95, .17, 2.68, .38), (15.2, 6.5, .13, 2.70, .5), (12.75, 7.2, .15, 4.86, .65), (14.85, 7.3, .17, 4.98, .55), (12.3, 8.3, .22, 6.05, .95), (11.8, 7.2, .14, 3.28, .42), (12.05, 7.4, .10, 3.2, .7), (11.2, 7.85, .13, 2.38, .36), (13.4, 8.9, .16, 4.9, .7), (13.2, 9.25, .11, 4.8, .45), (15.7, 7.1, .16, 4.0, .6))): L.small(x, y, z, r, h, 400 + i, i % 5 != 3, 1.2)


# ---------- 挂着的蜡 ----------
def icicle(q, L, r, seed=0, n=9): u = np.linspace(0, 1, n); return tube(np.asarray(q, float) + np.c_[.04 * L * noise1(u * 1.7, seed) * u, .03 * L * noise1(u * 1.9, seed + 5) * u, -L * u], r * np.maximum((1 - u) ** .75 * (1 + .12 * noise1(u * 4.5, seed + 2)), .10), 8, up=(0, 1, 0))


def fringe(t, P, L, r, step, seed, lo=.15, off=(0, 0, 0), amp=None):
    """沿一条边挂一排蜡坠：几根长的带着一群短的，根上连成一条鼓起的边。"""
    P = np.asarray(P, float) + off; g = rng(seed * 17 + 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; at = lambda q: A(*[np.interp(q, s, P[:, i]) for i in range(3)]); w = lambda q: (.5 + .5 * noise1(q / (step * 7), seed)) ** 1.4 * (1 if amp is None else amp(q / s[-1])); n = max(8, int(s[-1] / .10)); C = np.stack([at(q) for q in np.linspace(0, s[-1], n)]); e = np.array([w(q) for q in np.linspace(0, s[-1], n)]); t.put(tube(C, r * (.9 + .9 * e) * (1 + .15 * noise1(np.arange(n) * .7, seed)), 9, up=(0, -1, 0))); x = g.uniform(0, step)
    while x < s[-1]: q = float(w(x)); l = L * (lo + (1 - lo) * q * g.uniform(.4, 1.15)); t.put(icicle(at(x) + [0, g.uniform(-.05, .05), r * .2], l, r * (.62 + .75 * q) * g.uniform(.7, 1.25), seed * 53 + int(x * 100))); x += step * g.uniform(.55, 1.5)


def hanging():
    """门拱上积着一层蜡，漫过圆棱往下挂；大柱柱头整个被蜡扣住；墙垛上一片片往下淌。"""
    t = Tub(); top = arch(2 * DW, DZS, DZT, 0, 60); y0 = YW - .42
    Q = shift(top, 1.80)[1:60]; s = np.linspace(0, 1, len(Q)); C = np.c_[Q[:, 0], np.full(len(Q), y0 - .06), Q[:, 1]]; R = .50 + .17 * noise1(s * 14, 8) + .08 * noise1(s * 37, 9); t.put(k.sweep(C, k.circle(1, 14), up=(0, -1, 0), scale=np.c_[R * 1.05, R]))                                              # 拱背上积着的一层
    for d, y, L, r, st, sd, lo_ in ((1.42, -.40, 3.0, .24, .38, 3, .18), (1.66, -.54, 1.8, .20, .30, 4, .16)): Q = shift(top, d)[3:60]; fringe(t, np.c_[Q[:, 0], np.full(len(Q), y0 + y), Q[:, 1]], L, r, st, sd, lo_, amp=lambda q: .40 + .60 * ss(0, .3, q))
    def head(cx, cy, R, zt, seed, L, n): t.put(tallow(R, L, seed, prof=[(0, zt + .05), (R + .42, zt + .06), (R + .54, zt - .10), (R + .52, zt - .35), (R + .40, zt - .8), (R + .24, zt - 1.4), (R + .12, zt - 2.0), (R + .06, zt - 2.6), (R + .03, zt - L)], new=(n, .16, .62, .20, .18), old=(n + 3, .25, .80, .12, .10), sheet=.20, skip=R + .2, foot=0, na=int(TAU * R / .055), ds=.05, bare=True), k.move((cx, cy, 0))); a = np.linspace(0, TAU, 70); fringe(t, np.c_[cx + (R + .56) * np.cos(a), cy + (R + .56) * np.sin(a), 0 * a + zt - .35], L * .42, .12 * R ** .5, .23, seed + 50, .2)
    head(p.COL_X, p.COL_Y, p.COL_R, p.COL_Z, 301, 6.2, 15); head(12.25, 20.75, .66, 29.4, 303, 4.2, 11)
    g = rng(9); u, z = np.meshgrid(np.linspace(9.55, 11.55, 60), np.linspace(41, 18.6, 330)); R_ = [(g.uniform(9.75, 11.35), g.uniform(-1, 9), g.uniform(4, 13.5), g.uniform(.16, .34), g.uniform(.14, .26), i) for i in range(26)]; h = runs(u, 41 - z, R_, None, 4.0); X = np.stack([u, p.YW - .28 - h, z], -1); m = k.grid(X[::-1]); F = m.Q[0]; ok = (h[::-1] > .012).reshape(-1); m.Q = [F[ok[F].any(1)]]; t.put(drop(m))                                               # 墙垛上的蜡
    R = p.COL_R + .01; b_, z = np.meshgrid(np.linspace(-1.22 * math.pi, -.38 * math.pi, 64), np.linspace(26.6, ZP, 330)); R_ = [(R * math.pi * g.uniform(-1.14, -.50), g.uniform(-1, 9), g.uniform(5, 17), g.uniform(.10, .24), g.uniform(.10, .20), 300 + i) for i in range(11)]; h = runs(b_ * R, 26.6 - z, R_, None, 4.0); X = np.stack([p.COL_X + (R + h) * np.cos(b_), p.COL_Y + (R + h) * np.sin(b_), z], -1); m = k.grid(X[::-1]); F = m.Q[0]; ok = (h[::-1] > .012).reshape(-1); m.Q = [F[ok[F].any(1)]]; t.put(drop(m))                                               # 顺着大柱靠门的一侧淌下来的几道
    return t.done()


def ledges(L):
    """柱子半腰上的小托座：一把小蜡烛插在上头，蜡漫过边往下挂。把烛光带到高处。返回石头那部分。"""
    g = rng(414); st = M()
    for i, (x, y, z, R, n) in enumerate(((13.62, 7.72, 9.7, .52, 6), (11.72, 19.75, 16.4, .56, 5), (13.72, 12.40, 9.9, .34, 4))):
        st.put(lathe([(.03, z - R * 1.9), (R * .22, z - R * 1.6), (R * .30, z - R * 1.2), (R * .62, z - R * .6), (R * .92, z - R * .22), (R, z - R * .16), (R, z)], 24), k.move((x, y, 0))); a = np.linspace(-math.pi - .6, .6, 40) if x > 13 else np.linspace(0, TAU, 44); L.wax.put(tallow(R * .98, R * 1.0, 880 + i, .16, 5, (9, .2, 1.3, .22, .16), (5, .3, 1.4, .13, .09), .2, foot=0, taper=-.5, by=R * 1.4, ds=.03, na=60), k.move((x, y, z - R * .86))); t = Tub(); fringe(t, np.c_[x + R * 1.04 * np.cos(a), y + R * 1.04 * np.sin(a), 0 * a + z + .02], R * 1.7, R * .10, R * .30, 890 + i, .25); L.wax.put(t.done())
        for j in range(n): b = TAU * (j + g.uniform(-.2, .2)) / n; q = R * (.62 if j else 0); L.small(x + q * math.cos(b), y + q * math.sin(b), z + .02, R * g.uniform(.15, .22), R * (g.uniform(.7, 1.5) if j else 2.0), 900 + 10 * i + j, True, 1.2)
    return st


def sill(L):
    """门脚：两边墙根的蜡漫到门板上，把门缝封死，再从这里流下台阶。"""
    for i, (x, y, r, h) in enumerate(((7.25, 22.55, .62, 2.3), (6.45, 22.85, .50, 1.35), (7.05, 21.75, .52, 1.25), (5.70, 22.95, .42, .80), (6.25, 21.95, .40, .62), (5.05, 22.75, .34, .42), (7.45, 21.05, .44, .85))): L.big(x, y, ZP, r, h, 950 + i, by=r, dome=.34, m=3.2, new=(8, .3, 1.8, .28, .17), old=(9, .8, 3, .17, .07), sheet=.25, taper=.22, foot=.40)
    g = rng(960); B = [(g.uniform(4.6, 7.6), g.uniform(21.2, 22.9), -math.pi / 2 + g.normal(.2, .5), g.uniform(.3, 1.1), g.uniform(.3, .6), g.uniform(.7, 1.3)) for _ in range(16)]; m = puddle(B, 2.8, 8.4, 20.3, 23.38, .05, .13, 9); L.wax.put(m, k.move((0, 0, ZP)))


def parts():
    D = Drift(); L = Lot(); blocks(L, D); T = Lot(); towers(T); st = ledges(T); sill(T); P = {'托座': both('拱廊', (st, '石')), '蜡_墙脚': L.parts('蜡_墙脚'), '蜡_塔': T.parts('蜡_塔'), '蜡_台座': both('蜡', (D.mesh(), '蜡'), (sides(), '蜡')), '蜡_地上': both('蜡', (floor_wax(), '蜡')), '蜡_台阶': both('蜡', (stairs(), '蜡')), '蜡_挂着': both('蜡', (hanging(), '蜡'))}; P['蜡_台阶'].dim, P['蜡_地上'].dim = .87, .90
    for side, n, sd in ((-1, '左', 500), (1, '右', 1500)): P['烛_' + n] = bank(D, side, sd).parts('烛_' + n, False)
    return P


if __name__ == '__main__':
    import time
    t = time.time(); P = parts()
    for n, q in P.items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T), m.arrays()[0].min(0).round(1), m.arrays()[0].max(0).round(1)) for m, x in q.meshes])
    print(round(time.time() - t, 1), 's')
