"""蜡。天上的线把蜡一直引下来：先积在门顶那丛蜡柱上，漫过檐，挂成一排排坠子；再顺着门两边淌到台子上，把台阶外头那半边埋掉，
一层层漫过石座，淌到地上。点在各处的大蜡烛也烧化了，和它们连成一片。
每一堆是一缸（flow.Vat）：先摆石头和烛身，再一波波往外倒，先倒的长、薄，后倒的短、厚。都在门自己的坐标里倒，右边一份、左边镜像；小蜡烛左右各摆各的。"""
import math, numpy as np
import plan as p, kit as k, shrine, steps
from flow import Vat, TAU, table
from forms import Part
from kit import M, A, rng, ss, noise1, tube, lathe
from plan import ZL, ZM, VT, VM0, VM1, VF, SA, SB, DEEP, LEDGE, LEDGE_U, LO, PIER, INNER, OUTER, STEP, T
FRONT = -math.pi / 2                                       # 朝台阶脚那边
H = .055                                                   # 格子多细（米）。离镜头二三十米，一格还不到一个像素


# ---------- 大蜡烛、蜡塔、蜡堆 ----------
def turned(V, x, y, prof, q=.09, lump=0.0, seed=0):
    """绕着竖轴转出来的一坨蜡。prof [(半径, 高)...] 从下到上；lump：鼓得多不匀；q：和挨着的蜡化开多少。"""
    P = np.array(prof, float); R = P[:, 0].max() * (1 + lump); sl, X, Y, Z = V._at((x - R, y - R, P[:, 1].min()), (x + R, y + R, P[:, 1].max()), .35); rad = np.hypot(X - x, Y - y); z = Z.ravel()
    if not len(z) or not rad.size: return V
    if lump: a = np.arctan2(Y - y, X - x); rad = rad / (1 + lump * (.6 * np.sin(a * 3 + seed + 1.3 * np.sin(Z * .9 + seed)) + .4 * np.sin(a * 5 - 2 * seed + Z * .8)))
    s = np.linspace(0, float(rad.max()) + .01, int(rad.max() / V.h) + 2); T = table(P, s, z).astype(np.float32); i = np.clip(rad / (s[1] - s[0]), 0, len(s) - 1.001); j = i.astype(np.int32); f = (i - j).astype(np.float32); n = np.arange(len(z))[:, None, None]; return V._wax(sl, T[n, j] * (1 - f) + T[n, j + 1] * f, q)


def drips(x, y, R, z, w, L, g, gap=2.5, seed=0, pw=1.6):
    """一圈檐上挂下来的坠子。R：檐多宽；w：半宽；L：多长（米）；pw：大于 1 就是短的多、长的少。"""
    n = max(5, int(TAU * R / (gap * (w[0] + w[1]) / 2))); o = []
    for i in range(n): a = TAU * (i + g.uniform(.15, .85)) / n; r = g.uniform(*w); l = L[0] + (L[1] - L[0]) * g.random() ** pw; o.append(dict(x=x + R * .84 * math.cos(a), y=y + R * .84 * math.sin(a), z=z + .06, r=r, L=R * .3 + l, dx=math.cos(a), dy=math.sin(a), seed=seed * 50 + i, wob=.10, hang=l * 1.3, neck=.16, k=r * .4, wide=1.1, flat=.9))
    return o


class Side:
    """一道轮廓：从顶上沿着面走到地上。prof [(往外多少, 高)...] 从上到下。蜡条就贴着它往下挂。"""
    def __init__(s, prof, step=.05):
        P = np.array(prof, float); q = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s.n = int(q[-1] / step) + 2; s.s = np.linspace(0, q[-1], s.n); X = np.c_[np.interp(s.s, q, P[:, 0]), np.interp(s.s, q, P[:, 1])]
        for _ in range(6): X[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4
        T = np.gradient(X, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9; s.X, s.N = X, np.c_[-T[:, 1], T[:, 0]]                 # N：离开面的方向
    def at(s, t): f = lambda a: np.interp(t, s.s, a); return f(s.X[:, 0]), f(s.X[:, 1]), f(s.N[:, 0]), f(s.N[:, 1])
    def find(s, z): return float(s.s[np.argmax(s.X[:, 1] <= z)])         # 走到多高的地方是第几米


def feathers(V, side, where, F, ride=.12, proud=.32, k_=.022, melt=.34):
    """一条条贴着面垂下来的蜡，像羽毛一样一层压一层：头是圆的，往下收成一个尖，尖翘在下一层的头上；够得着地的不收尖，落地那一截压扁摊开、和旁边的化在一起，不然一个个圆头像脚趾。
    F：[(横着在哪, 从轮廓上第几米起, 多长, 半宽, 种子, 横着飘多少)...]；where(横, 往外多少) → (u, v)；proud：露在外头几成，露得多，条和条之间的沟才深；melt：离地多高开始化开。"""
    B = []
    for c, s0, l, w, sd, dr in F:
        s1 = min(s0 + l, side.s[-1]); m = max(6, int((s1 - s0) / (.42 * w)) + 2); q = np.linspace(s0, s1, m); t = np.linspace(0, 1, m); ends = s1 < side.s[-1] - .25; e = np.maximum(w * (.70 + .36 * ss(0, .10, t)) * (1 - (.82 if ends else .40) * t ** 1.4) * (1 + .13 * noise1(q / w * .55, sd)), V.h * .92); x, z, nx, nz = side.at(q); off = e * proud + ride * t - w * (proud + .10) * (1 - ss(0, .10, t)); u, v = where(c + dr * noise1(t * 1.6, sd + 1), x + off * nx); on = (1 - ss(.03, melt, z - side.X[-1, 1])) * (0 if ends else 1); B.append(np.c_[u, v, z + off * nz - on * e * .46, e * (1 + 1.1 * on), e * (1.22 - .84 * on), k_ + .10 * on])
    if B: V.blobs(np.vstack(B))
    return V


class Way:
    """一道蜡的正面在地上走的那条线。s：从头走了几米；out：离开正面往外几米（顺着走，外面在左手边）。"""
    def __init__(w, P, step=.05):
        from scipy.interpolate import CubicSpline
        from scipy.spatial import cKDTree
        P = np.array(P, float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; f = CubicSpline(q, P); X = f(np.linspace(0, q[-1], 4000)); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; w.L = l[-1]; w.s = np.arange(0, w.L, step); w.P = np.stack([np.interp(w.s, l, X[:, i]) for i in (0, 1)], 1); t = np.gradient(w.P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; w.N = np.c_[-t[:, 1], t[:, 0]]; w.tree = cKDTree(w.P)
    def at(w, s, out=0.0): f = lambda a: np.interp(s, w.s, a); return f(w.P[:, 0]) + out * f(w.N[:, 0]), f(w.P[:, 1]) + out * f(w.N[:, 1])
    def face(w, s): n = w.N[int(np.clip(np.searchsorted(w.s, s), 0, len(w.s) - 1))]; return math.atan2(n[1], n[0])         # 这儿的正面朝哪
    def find(w, X, Y): X, Y = np.broadcast_arrays(X, Y); d, i = w.tree.query(np.stack([X, Y], -1).reshape(-1, 2)); q = np.stack([X, Y], -1).reshape(-1, 2) - w.P[i]; o = np.where((q * w.N[i]).sum(1) >= 0, d, -d); return w.s[i].reshape(X.shape), o.reshape(X.shape)


def strands(V, side, where, F, k_=.010, ride=.05, thin=.62, melt=.30):
    """一条条挂下来的长蜡：头圆圆地漫过沿，往下越来越细；到底的收掉 thin 这么多、脚下摊开，够不着地的收成尖。和 feathers 的差别是条和条分得开，中间留一道沟。
    F：[(横着在哪, 从轮廓上第几米起, 多长, 半宽, 种子, 横着飘多少, 露在外头几成)...]"""
    B = []; floor = side.X[-1, 1]
    for c, s0, l, w, sd, dr, proud in F:
        s1 = min(s0 + l, side.s[-1]); m = max(8, int((s1 - s0) / (.34 * w)) + 2); q = np.linspace(s0, s1, m); t = np.linspace(0, 1, m); tip = s1 < side.s[-1] - .20; e = np.maximum(w * (.80 + .28 * ss(0, .05, t)) * (1 - (.86 if tip else thin) * t ** 1.05) * (1 + .11 * noise1(q / w * .40, sd)), V.h * .95); x, z, nx, nz = side.at(q); off = e * proud + ride * t - w * (proud + .10) * (1 - ss(0, .07, t)); n = noise1(t * 1.4, sd + 1); u, v = where(c + dr * (n - n[0]), x + off * nx); on = (1 - ss(.02, melt, z - floor)) * (not tip); B.append(np.c_[u, v, z + off * nz - on * e * .40, e * (1 + .9 * on), e * (1.25 - .85 * on), k_ + .07 * on])
    if B: V.blobs(np.vstack(B))
    return V


def curtain(V, w, H, s0, s1, seed, e=(.15, .24), z0=0.0, foot=.5, lean=.12, over=.30, tiers=((5.5, .95, .30, .55, .18, .50, .95), (5.0, .48, .30, .80, 0, .10, 1.0))):
    """一整面挂着长蜡的帘：蜡从沿上漫过来，一根挨一根挂到底。H(s)：沿有多高；z0：底在哪；e：蜡条半宽；lean、foot：越往下往外撇多少、脚下再摊出去多远；over：头从沿里头多远开始。
    三层：最里是一整张蜡皮；缝里垫一排细的，缩在后头，从沿下一截挂到底，不露黑洞；最外一层头是圆的，长短粗细都不一样。tiers 是再盖上去的几条：[(隔几个半宽一条, 多粗, 最短, 最长, 从多高起, 到多高, 露几成)...]"""
    pf = lambda h: [(-.60, h + .05), (-.16, h + .13), (.06, h + .04), (.14, h - .20), (.14 + lean * .4, z0 + (h - z0) * .55), (.14 + lean, z0 + (h - z0) * .22), (.14 + lean + foot * .22, z0 + .12), (.14 + lean + foot, z0 - .01)]
    a = np.linspace(s0, s1, 80); C = np.concatenate([np.stack(w.at(a, o), 1) for o in (lean + foot + .6, -1.9)]); g = rng(seed); m = sum(e) / 2; F = {}
    def skin(X, Y, Z):
        s, o = w.find(X, Y); h = np.maximum(H(s), z0 + .02); f = np.clip((Z - z0) / (h - z0), 0, 1); face = .04 + .45 * m + lean * (1 - f) + foot * .55 * np.exp(-np.maximum(Z - z0, 0) / .16) + .04 * noise1(s * 1.7 + Z * .3, seed); r = np.clip(o - face + .22, 0, .4); return np.maximum(np.maximum(Z - h - .07 - .04 * noise1(s * 1.4 + o, seed + 3) + r * r * .7, o - face), np.maximum(np.maximum(-1.6 - o, z0 - .25 - Z), np.maximum(s0 - s, s - s1)))
    V.slab(skin, (*C.min(0), z0 - .3), (*C.max(0), float(np.max(H(a))) + .4), .05)
    def add(c, at, l, r, sd, dr, proud): h = round(float(H(c)), 1); S = F.setdefault(h, (Side(pf(h)), [])); S[1].append((c, max(S[0].find(h + .06) + at, .05), l or S[0].s[-1], r, sd, dr, proud))
    n = int((s1 - s0) / (2.06 * m)); at = lambda i, j: s0 + (s1 - s0) * (i + .5 + g.uniform(-j, j)) / n
    for i in range(n): c = at(i, .15) + .5 * (s1 - s0) / n; add(c, (H(c) - z0) * g.uniform(.04, .38), 0, g.uniform(*e) * .74, seed * 131 + 5000 + i, .05, -.12)
    for i in range(n): c = at(i, .20); add(c, -over * g.uniform(.3, 1.0), 0 if g.random() < .5 else (H(c) - z0) * g.uniform(.55, .95) + over, float(np.clip(g.normal(m, (e[1] - e[0]) * .34), e[0], e[1] * 1.1)), seed * 131 + i, .06, g.uniform(.55, .85))
    for j, (gap, q, lo, hi, a0, a1, proud) in enumerate(tiers):
        for i in range(int((s1 - s0) / (gap * m))): c = g.uniform(s0, s1); h = H(c) - z0; add(c, g.uniform(a0, a1) * h, h * g.uniform(lo, hi) + .1, g.uniform(*e) * q, seed * 177 + 1000 * (j + 1) + i, .06, proud)
    for S, f in F.values(): strands(V, S, lambda c, o: w.at(c, o), f)
    return V


def slope(V, x, y, prof, seed, w=(.11, .20), L=(2.5, 7.0), face=FRONT, spread=.80):
    """绕着柱脚往下漫开的一大坡蜡：一股股从高处顺着坡淌下来，越往下越散。prof [(半径, 高)...] 从上到下。"""
    turned(V, x, y, [(a - min(.10, .16 * a), b) for a, b in prof[::-1]], .08, .05, seed); g = rng(seed); S = Side(prof); F = []
    for j in range(5):
        s = S.s[-1] * .72 * j / 5; R = max(float(S.at(s + .3)[0]), .3); n = max(4, int(TAU * spread * R / (.95 * sum(w))))
        for i in range(n): F.append((face + TAU * spread * ((i + g.uniform(.1, .9)) / n - .5), max(s + g.uniform(-.3, .5), .02), g.uniform(*L), g.uniform(*w) * (1 if g.random() < .65 else .6), seed * 41 + 300 * j + i, .10 / R, .5))
    return strands(V, S, lambda a, o: (x + o * np.cos(a), y + o * np.sin(a)), F, .016, thin=.45)


def roots(V, L):
    """蜡脚：从离地一截的地方往外一撇，贴着地摊出去，越走越细。L：[(x, y, 朝哪, 从多高起, 伸出去多远, 半径)...]"""
    t = np.linspace(0, 1, 26); return V.blobs(np.vstack([np.c_[x + l * t ** 1.9 * math.cos(a), y + l * t ** 1.9 * math.sin(a), z * (1 - t) ** 2.4 + .02 + r * (1 - .62 * t) * (1 - .5 * ss(.45, 1, t)) * .25, r * (1 - .62 * t), r * (1 - .62 * t) * (1 - .5 * ss(.45, 1, t)), .10 + 0 * t] for x, y, a, z, l, r in L]))


def spire(V, x, y, r, z0, z1, seed):
    """一座蜡塔：粗身子到 z1，肩上一圈挑出来的檐，再收成两截细的，各有一圈小檐，顶上一个尖，比肩高出三倍半径。返回要倒的坠子。"""
    g = rng(seed); a = g.uniform(.90, 1.14, 6); h = z1 - z0; P = [(1.24, z0), (1.05, z0 + .30 * h), (.92, z1 - .80 * r), (1.0, z1 - .40 * r), (1.26 * a[0], z1 - .06 * r), (1.24 * a[0], z1 + .05 * r), (.96, z1 + .26 * r), (.60, z1 + .46 * r), (.47, z1 + .64 * r), (.43, z1 + 1.12 * r), (.70 * a[1], z1 + 1.28 * r), (.67 * a[1], z1 + 1.38 * r), (.42, z1 + 1.58 * r), (.29, z1 + 1.85 * r), (.27, z1 + 2.25 * r), (.42 * a[2], z1 + 2.38 * r), (.36, z1 + 2.50 * r), (.18, z1 + 2.80 * r), (.06, z1 + 3.30 * r)]
    turned(V, x, y, [(q * r, z) for q, z in P], .08, .05, seed); return drips(x, y, 1.24 * a[0] * r, z1, (.075, .125), (.35, 1.0 + 1.6 * r), g, 2.5, seed=seed) + drips(x, y, .68 * a[1] * r, z1 + 1.32 * r, (.065, .095), (.25, .5 + .9 * r), g, 2.7, seed=seed + 1)


def drown(V, C, seed, w=(.10, .17), face=FRONT, floor=0.0, long=1.0, top=.90, gap=2.7, foot=0.0):
    """给一堆大蜡烛倒蜡，从高的往矮的倒。C：[(u, v, 半径, 底, 顶, ...)...]。w：淌痕半宽。top：从离轴几成半径的地方往外倒；foot：落到地上再往外摊多远。
    头一拨挨个绕一圈，从肩上一路淌到脚下；第二拨粗些、短些，压在上头；最后几道细的从口沿上挂下来。细过两格的会化没，别再往细里调。"""
    C = sorted(C, key=lambda a: -a[4]); W = [[], [], []]; g = rng(seed)
    for i, (x, y, r, z0, z1, *_) in enumerate(C):
        h = z1 - max(z0, floor); m = (w[0] + w[1]) / 2; round_ = TAU * r * 1.08
        for j, (n, q, lo, hi, e0, nk) in enumerate(((round_ / (m * gap), 1.0, .55 if not foot else .85, 1.25, top, .20), (round_ / (m * gap * 2.2), 1.25, .18, .62, top - .06, .25), (round_ / (m * gap * 2.6), .72, .10, .60, top - .20, .25))):
            n = max(4, int(n * (.8 if j else 1)))
            for t in range(n): a = face + TAU * .94 * ((t + g.uniform(.1, .9)) / n - .5); e = g.uniform(*w) * q * min(1, .55 + r); W[j].append(dict(x=x + r * e0 * math.cos(a), y=y + r * e0 * math.sin(a), z=z1 - r * .10 * (e0 > .8) - r * .16 * (top < .8), r=e, L=(r * (1 - e0) + h * g.uniform(lo, hi)) * long + foot * g.random() * (j == 0), dx=math.cos(a), dy=math.sin(a), seed=int(g.integers(1, 90000)), wob=.16 if top > .8 else .11, hang=1.2, wide=1.5, flat=1.0, neck=nk, tip=.36, k=e * .16))
    for L in W: g.shuffle(L); V.pour(L)


def candles(V, C, seed, cap=.46, foot=.14, lean=.05, taper=.16):
    """一批大蜡烛。C 里第六项是 1 的做成蜡塔。返回蜡塔檐上要挂的坠子。"""
    g = rng(seed); L = []
    for i, (x, y, r, z0, z1, *kind) in enumerate(C):
        if kind and kind[0]: L += spire(V, x, y, r, z0, z1, seed + i); continue
        V.candle(x, y, z0, r, z1 - z0, seed + i, cap=cap + .10 * (i % 3) - .1, taper=taper, dish=.32, q=.10, foot=foot, lean=tuple(g.normal(0, lean, 2)), rough=.05, sag=.28)
    return L


def ramp(V, u0, u1, v1, z1, v0, z0):
    """台阶边上斜着的矮墙：顶面从 (v1, z1) 斜到 (v0, z0)。只让蜡知道它在哪。"""
    sl, X, Y, Z = V._at((u0, v0, z0 - 1.2), (u1, v1, z1), .4); s = (z1 - z0) / (v1 - v0); d = np.maximum(np.maximum(np.maximum(u0 - X, X - u1), np.maximum(v0 - Y, Y - v1)), (Z - (z0 + (Y - v0) * s)) / math.hypot(1, s)); return V._stone(sl, d.astype(np.float32))
def coat(V, u0, u1, v1, z1, v0, z0, seed, n=26, thick=.07):
    """矮墙顶上凝着的一层，往两边挂。返回要倒的一股股。"""
    s = (z1 - z0) / (v1 - v0); n2 = noise1; V.slab(lambda X, Y, Z: np.maximum(np.maximum(np.maximum(u0 - .05 - X, X - u1 - .05), np.maximum(v0 - Y, Y - v1)), np.abs(Z - (z0 + (Y - v0) * s)) / math.hypot(1, s) - thick * (1 + .7 * n2(Y * 1.4 + X, seed))), (u0 - .3, v0, z0 - .3), (u1 + .3, v1, z1 + .5), .08); g = rng(seed); o = []
    for i in range(n): y = v0 + (v1 - v0) * (i + g.random()) / n; q = 1 if g.random() < .5 else -1; r = g.uniform(.075, .135); o.append(dict(x=(u0 + u1) / 2 + q * (u1 - u0) * .30, y=y, z=z0 + (y - v0) * s + thick, r=r, L=g.uniform(.45, 1.5), dx=q, dy=-.25, seed=seed * 70 + i, wob=.2, wide=1.4, hang=.5, neck=.25, flat=.9, k=r * .35))
    return o


def cap(V, u0, u1, v0, v1, z, seed, thick=.13, over=.10):
    """石座顶上盖着的一层旧蜡，漫过沿一点。"""
    n2 = k.noise1
    def fn(X, Y, Z): q = np.maximum(np.maximum(u0 - over - X, X - u1 - over), np.maximum(v0 - over - Y, Y - v1)); t = thick * (1 + .45 * n2(X * .9 + 3 * n2(Y * .5, seed), seed) + .30 * n2(Y * 1.3, seed + 2)); d = np.abs(Z - z + .06) - t; return np.where(q > 0, np.hypot(np.maximum(d, 0), q) + np.minimum(d, 0) * 0, np.maximum(d, q))
    return V.slab(fn, (u0 - .6, v0 - .6, z - .6), (u1 + .6, v1 + .2, z + .7), .10)


# ---------- 门里侧（靠殿心那边）的一堆 ----------
# (u, v, 半径, 底, 顶, 1 是蜡塔 0 是矮蜡烛)。蜡塔的尖比写的顶还高三倍半径
TALL = [(-6.05, -2.40, .86, 4.7, 14.2, 1), (-7.30, -2.60, .60, 4.7, 12.7, 1), (-5.35, -1.90, .55, 5.8, 12.0, 1), (-6.95, -3.60, .56, 4.7, 10.7, 1), (-5.75, -3.20, .50, 5.8, 9.6, 0), (-7.45, -4.55, .42, 4.7, 11.4, 1), (-8.15, -3.40, .46, 4.7, 9.8, 1), (-6.35, -4.40, .50, 4.7, 8.2, 0), (-5.20, -4.10, .40, 5.8, 7.9, 1), (-7.20, -5.40, .46, 4.6, 7.2, 0),       # 靠门的一丛
        (-8.90, -5.60, .50, 4.6, 11.2, 1), (-10.2, -5.90, .36, 4.6, 8.9, 1), (-8.30, -6.20, .38, 4.6, 7.5, 0), (-11.5, -6.70, .82, 3.6, 10.0, 1), (-9.60, -7.00, .42, 4.6, 7.9, 1), (-10.6, -7.50, .38, 4.6, 6.6, 0), (-9.20, -7.90, .32, 4.6, 5.9, 0), (-12.9, -7.50, .42, 2.2, 6.8, 1), (-8.40, -7.40, .36, 4.6, 5.8, 0), (-6.90, -6.60, .40, 4.6, 6.3, 0)]
LOWC = [(-11.7, -10.5, .34, 2.1, 4.6, 1), (-12.6, -10.9, .24, 2.1, 3.7, 0), (-12.75, -11.8, .18, 2.1, 3.2, 0), (-10.4, -11.2, .28, 2.1, 3.3, 0), (-9.00, -10.5, .36, 2.1, 4.2, 1), (-7.60, -11.4, .26, 2.1, 3.1, 0), (-9.90, -9.60, .40, 2.1, 5.1, 1), (-6.50, -10.2, .32, 2.1, 3.6, 1), (-8.30, -12.0, .20, 2.1, 2.9, 0)]
CROWN = (-7.15, -4.15, 18.0, .98)                           # 细柱上顶着的一圈蜡烛


def inner():
    """里侧那一堆：挨着门的一丛蜡塔最高，往殿心一层层矮下去；两层石座的沿上都挂满；漫到地上。返回 (网格, 缸)。"""
    V = Vat((-15.2, -14.8, -.12), (-3.1, .3, 19.8), .054); V.box((-30, 0, -1), (-5.9, 4, 40)); V.box((-30, VT, -1), (SA[0], 5, ZL)); V.box((-6.6, VM0 + .4, 0), (SA[0] + .1, VT, 3.0))
    for u0, u1, v0, v1, z in INNER: V.box((u0 - .15, v0 - .15, -1), (u1, v1 + 2, z))
    V.ground(lambda X, Y: np.where((X > SA[0] - .5) & (Y > VM0) & (Y < VT), ZM + (Y - VM0) / T * STEP + .5, np.where((X > SB[0] - .5) & (Y > VF) & (Y < VM1), (Y - VF) / T * STEP + .5, 0.0))); R1, R2 = (SA[0] - .50, SA[0] + .05, VT - .1, ZL + .79, VM0 + .5, ZM + .79 + STEP * .3), (SB[0] - .50, SB[0] + .05, VM1 - .1, ZM + .79, VF + .5, .79 + STEP * .3); ramp(V, *R1); ramp(V, *R2); V.soften(.05)
    for i, (u0, u1, v0, v1, z) in enumerate(INNER): cap(V, u0, u1 - .1, v0, v1 + 1.5, z, 11 + i, .13, .20)
    cap(V, -7.4, SA[0] - .5, VT, 0, ZL, 14, .16); u, v, z, R = CROWN; g = rng(5)
    for i, (a, b, r) in enumerate(((-.16, .05, .24), (.22, -.10, .20), (.04, .26, .18), (-.05, -.30, .17))): V.candle(u + a, v + b, 4.6, r, z - 4.7, 90 + i, cap=.3, taper=.10, dish=.1, q=.12, foot=.2, rough=.05)
    turned(V, u, v, [(.34, z - 1.6), (.40, z - .7), (.58, z - .30), (R * .90, z - .17), (R * 1.04, z), (R * .98, z + .14), (R * .6, z + .20), (0, z + .20)], .10, .05, 3); hang = candles(V, TALL, 60) + candles(V, LOWC, 160, foot=.10); drown(V, TALL, 700, (.10, .17), FRONT, 4.7); drown(V, LOWC, 800, (.08, .12)); V.pour(hang)
    for (u0, u1, v0, v1, z), s, z0 in zip(INNER, (31, 32), (2.3, 0)): w = Way([(q, v0 - .24) for q in np.linspace(u1 - .1, u0 + .8, 5)] + [(u0 - .12, v0 + .10)] + [(u0 - .24, q) for q in np.linspace(v0 + 1.1, v1, 4)]); curtain(V, w, lambda q: z + .17 + .10 * noise1(np.asarray(q) * 1.1, s), .1, w.L - .1, s, (.085, .15), z0, .35, .08, .22, ((8.0, .9, .25, .5, .15, .40, .9), (6.0, .46, .30, .80, 0, .10, 1.0)))
    L = drips(u, v, R * 1.05, z, (.10, .16), (.8, 3.6), g, 2.3, seed=9) + coat(V, *R1, 34, 22) + coat(V, *R2, 35, 20)
    for i in range(20): L.append(dict(x=g.uniform(-5.85, -5.2), y=-.1, z=g.uniform(14.0, 19.0), r=g.uniform(.08, .20), L=g.uniform(4, 12), seed=50 + i, wob=.14, neck=.4, k=.06))                  # 门边墙上淌下来的
    for i in range(40): x = g.uniform(-14.2, -5.6); y = -12.9 + g.uniform(-.2, .6) if x > -13.2 else g.uniform(-12.5, -8.5); w = g.uniform(.10, .22); a = FRONT + g.normal(0, .5) - .5 * (x < -12.6); L.append(dict(x=x, y=y, z=V.top(x, y) + w * .3, r=w, L=g.uniform(.4, 1.5), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a), by=-.3, seed=i + 300, wob=.5, wide=1.7, flat=.55, k=w * .6))
    V.pour(L); return V.mesh(.26, loose=.9), V


# ---------- 门外侧的一堆：从外侧那根柱上淌下来，漫过台沿，一道道往下跌，最后一大块挂到地上 ----------
# 一道道帘：(正面从哪走到哪 [(u, v)...], 沿多高, 高低差多少, 底在多高, 蜡条半宽, 往外撇多少, 脚下摊多远)
FALLS = {'后头': ([(15.0, -9.6), (13.4, -10.9), (11.6, -11.5), (9.9, -11.3), (8.9, -10.4), (8.6, -9.0), (8.6, -7.4)], 5.45, .40, 3.0, (.13, .21), .12, .4),
         '台沿': ([(9.4, -7.3), (8.0, -7.9), (6.6, -8.0), (5.4, -7.6), (4.7, -6.7), (4.4, -5.5), (4.3, -4.0)], 6.05, .22, 2.35, (.105, .18), .22, .9),
         '半截': ([(5.4, -6.9), (4.3, -7.2), (3.4, -6.9), (2.95, -6.1), (2.85, -4.6)], 4.3, .35, 2.35, (.10, .17), .18, .6),
         '大块': ([(15.5, -12.0), (14.4, -14.0), (12.9, -14.9), (11.4, -16.1), (9.9, -15.7), (8.6, -15.9), (7.75, -14.6), (7.65, -12.6), (7.75, -10.4), (7.8, -8.8)], 4.55, .48, 0, (.115, .205), .24, .8),
         '矮墙': ([(8.9, -14.5), (7.6, -15.2), (4.6, -15.3), (2.5, -15.3), (1.45, -15.1), (.98, -14.3), (.93, -12.0), (.98, -9.2)], 2.52, .09, 0, (.095, .16), .10, .45)}
CONE = (6.5, -2.1, [(.56, 12.3), (.70, 11.4), (.88, 10.2), (1.12, 9.0), (1.5, 8.0), (2.2, 7.1), (3.3, 6.45), (4.6, 6.1)])                 # 柱脚那一坡：位置、轮廓
SHAFT = [(8.05, -2.5, .46, 5.8, 10.9), (5.35, -3.1, .38, 5.8, 8.7), (7.2, -3.6, .36, 5.8, 9.7), (8.6, -3.9, .32, 5.8, 8.2), (6.1, -3.9, .26, 5.8, 7.7)]                 # 挨着那一坡的几支大蜡烛，不然那一坡像一顶尖帽子
POOL = [(2.4, -11.6, .34, 2.2, 3.5, 1), (4.4, -11.2, .42, 2.2, 4.3, 0), (5.7, -11.8, .30, 2.2, 3.4, 0), (3.2, -10.0, .36, 2.2, 4.5, 1), (1.9, -10.3, .28, 2.2, 3.9, 0), (1.75, -13.5, .20, 2.2, 2.9, 0), (6.4, -13.2, .24, 2.2, 3.1, 0)]
STUMPS = [(4.4, -.85, .30, 1.15), (5.0, -1.2, .20, .60), (6.2, -.95, .36, 1.65), (7.9, -1.0, .27, .95), (8.5, -1.35, .19, 1.5), (10.4, -.85, .22, .70)]      # 大块顶上烧剩的大蜡烛 (沿着正面第几米, 离正面多远, 半径, 露出多高)
TALLS = [(3.6, -.60, .09, 1.1), (4.9, -.55, .10, 1.8), (5.6, -.50, .08, 1.0), (6.9, -.60, .10, 1.7), (7.35, -.45, .085, 1.1), (8.0, -.45, .075, .7), (8.9, -.70, .10, 1.9), (9.4, -.50, .085, 1.2), (11.3, -.60, .09, 1.3), (12.6, -.70, .08, .9)]      # 大块顶上点着的 (第几米, 离正面多远, 半径, 多长)


def fall(n):
    """FALLS 里的一道：(线, 沿有多高的函数)。"""
    P, h, d, *_ = FALLS[n]; i = 90 + 5 * list(FALLS).index(n); return Way(P), lambda s: h + d * (.70 * noise1(np.asarray(s) * .75, i) + .60 * noise1(np.asarray(s) * 1.9, i + 1))


def outer():
    """外侧那一堆。返回 (网格, 缸)。"""
    V = Vat((.2, -18.2, -.12), (17.0, -.3, 13.4), .050); V.box((-30, VT, -1), (30, 5, ZL - .02)); V.box((PIER[0] - .45, PIER[1] - .45, 0), (PIER[0] + .45, 0, 16))
    for u0, u1, v0, v1, z in OUTER: V.box((u0 - .15, v0 - .15, -1), (u1, v1 + 2, z))
    V.ground(lambda X, Y: np.where((X < SA[1] + .5) & (Y > VM0) & (Y < VT), ZM + (Y - VM0) / T * STEP + .5 * (X > SA[1]), np.where((X < SB[1]) & (Y > VF) & (Y <= VM0), np.minimum(np.ceil((Y - VF) / T), p.N2) * STEP, 0.0))); R1 = (SA[1] - .05, SA[1] + .50, VT - .1, ZL + .79, VM0 + .5, ZM + .79 + STEP * .3); ramp(V, *R1); V.soften(.06)
    for i, (u0, u1, v0, v1, z) in enumerate(OUTER): cap(V, u0, u1, v0, v1 + 1.5, z, 21 + i, .13, .02)
    slope(V, *CONE, 260, (.10, .18)); g = rng(6)
    for i, (x, y, r, z0, z1) in enumerate(SHAFT): V.candle(x, y, z0, r * .97, z1 - z0 - .05, 270 + i, cap=.45, taper=.06, dish=.10, q=.10, foot=.1, rough=.03); slope(V, x, y, [(r * .45, z1 + .16), (r * .92, z1 + .04), (r * 1.06, z1 - .30), (r * 1.02, z1 - 1.0), (r * 1.12, z0 + .45 * (z1 - z0)), (r * 1.55, z0 + .5), (r * 2.3, z0 + .05)], 270 + i, (.055, .10), (1.2, 4.0), spread=.95)
    for i, (n, (_, _, _, z0, e, lean, foot)) in enumerate(FALLS.items()): w, H = fall(n); curtain(V, w, H, .1, w.L - .1, 301 + i, e, z0, foot, lean, .22 if n == '矮墙' else .34, *([((9.0, .9, .25, .5, .15, .40, .9), (6.0, .46, .30, .80, 0, .10, 1.0))] if n == '矮墙' else []))
    w, H = fall('大块'); roots(V, [(*map(float, w.at(s, .28)), w.face(s) + g.normal(0, .25), g.uniform(.7, 1.5), g.uniform(.6, 1.5), g.uniform(.13, .22)) for s in np.arange(3.2, w.L - 4.6, .62) + g.uniform(-.2, .2, len(np.arange(3.2, w.L - 4.6, .62)))])
    C = [(*map(float, w.at(s, o)), r, float(H(s)) - .5, float(H(s)) + h) for s, o, r, h in STUMPS]; candles(V, C, 380, foot=.10); drown(V, [(x, y, r, a + .35, b) for x, y, r, a, b in C], 381, (.055, .095), w.face(7.0), floor=0.0, long=1.05, gap=2.4)
    hang = candles(V, POOL, 360); drown(V, POOL, 1900, (.09, .14)); V.pour(hang); L = coat(V, *R1, 36, 22)
    for i in range(60): x = g.uniform(3.7, 13.5); y = (-15.75 if x < 7.4 else -16.6 + .50 * max(x - 10, 0)) + g.uniform(-.25, .25); w_ = g.uniform(.10, .22); a = FRONT + g.normal(0, .5); L.append(dict(x=x, y=y, z=.04 + w_ * .3, r=w_, L=g.uniform(.3, 1.3), dx=math.cos(a), dy=math.sin(a), bx=math.cos(a) * .6, by=-.35, seed=i + 500, wob=.5, wide=1.9, flat=.45, k=w_ * .6))                      # 地上摊开的一圈
    for i in range(12): x = g.uniform(.5, 1.4); y = g.uniform(-10.6, -7.8); w_ = g.uniform(.10, .16); L.append(dict(x=x + .6, y=y, z=V.top(x + .6, y) + w_ * .3, r=w_, L=g.uniform(.6, 1.7), dx=-.6, dy=-.8, seed=i + 700, wob=.4, wide=1.7, flat=.6, k=w_ * .6))                                       # 往台阶上漫的
    V.pour(L); return V.mesh(.26, loose=.9), V


# ---------- 檐上的 ----------
def eave():
    """门檐：一层厚蜡盖住檐面，往下挂满长短坠子，两头最长；檐角上的顺着门边淌下去。返回 (网格, 缸)。"""
    u0, u1 = LEDGE_U; V = Vat((u0 - 1.7, -2.7, 14.5), (21.4, 1.4, LEDGE + 2.2), .060); V.box((u0 - .45, -LO, LEDGE - .36), (u1 + .35, 9, LEDGE)); V.box((u0, 0, 0), (u1, 9, LEDGE)); V.box((u0 - .3, -.9, LEDGE - .62), (u1 + .2, 9, LEDGE - .3)); V.box((u1, .35, 0), (16, 9, 21.4)); V.box((u1 - .2, -.45, 21.0), (15.0, 9, 21.4)); V.box((14.6, .85, 0), (24, 9, 21.4)); V.box((14.4, .05, 21.0), (24, 9, 21.4)); V.box((PIER[0] - .45, PIER[1] - .45, 0), (PIER[0] + .45, 0, PIER[2])); V.box((PIER[0] - .8, PIER[1] - .8, PIER[2] - .3), (PIER[0] + .8, PIER[1] + .8, PIER[2])); V.soften(.05); g = rng(9)
    cap(V, u0 - .35, u1 + .3, -LO, 1.0, LEDGE, 51, .26, .14); cap(V, u1 + .2, 14.9, -.45, 1.0, 21.4, 52, .20, .12); cap(V, 14.6, 21.6, .05, 1.0, 21.4, 53, .20, .12); V.blobs([(PIER[0], PIER[1], PIER[2] + .05, .98, .30, .15)]); L = []
    for i in range(290):
        x = g.uniform(u0 - .3, u1 + .25); q = abs((x - 1.1) / 7.2); r = float(g.choice([.075, .105, .145, .20], p=[.30, .36, .24, .10])); fall = .8 + 2.0 * q ** 2.5 + 1.7 * (.5 + .5 * noise1(x * 1.1, 5)) ** 1.5; l = fall * g.uniform(.35, 1.0) + 6 * r; L.append(dict(x=x, y=-LO + g.uniform(.02, .6), z=LEDGE + .28, r=r, L=.6 + l, seed=i, wob=.10, hang=1.35 * l, neck=.12, k=r * .32, wide=1.15, dx=0, dy=-1))
    for i in range(130): x = g.uniform(u0, u1); r = g.uniform(.07, .12); l = g.uniform(.6, 2.6) * (.6 + .5 * abs((x - 1.1) / 7.2)); L.append(dict(x=x, y=-.86, z=LEDGE - .55, r=r, L=.2 + l, seed=1300 + i, wob=.10, hang=1.3 * l, neck=.12, k=r * .3, wide=1.1, dx=0, dy=-1))                  # 檐底下那道线脚上再挂一排，前后错开
    for e, a0 in ((u0 - .3, math.pi), (u1 + .2, 0)):
        for i in range(34): r = g.uniform(.08, .20); y = g.uniform(-LO, .4); L.append(dict(x=e, y=y, z=LEDGE + .25, r=r, L=g.uniform(1.5, 6.5), dx=math.cos(a0), dy=-.2, seed=300 + i + int(a0 * 50), wob=.12, hang=g.uniform(.4, 1) * 3.8, neck=.15, k=r * .5, wide=1.2))
    for i in range(116): r = g.uniform(.07, .16); x = g.uniform(u1 + .3, 21.0); L.append(dict(x=x, y=-.40 + .5 * (x > 14.9) + g.uniform(0, .4), z=21.65, r=r, L=g.uniform(1.2, 4.5), seed=500 + i, wob=.12, hang=g.uniform(.5, 1) * 3.4, neck=.15, k=r * .5, wide=1.2))
    for i in range(30): a = TAU * i / 30; r = g.uniform(.05, .12); L.append(dict(x=PIER[0] + .8 * math.cos(a), y=PIER[1] + .8 * math.sin(a), z=PIER[2] + .3, r=r, L=g.uniform(.6, 2.0), dx=math.cos(a), dy=math.sin(a), seed=600 + i, wob=.12, hang=g.uniform(.5, 1) * 1.6, neck=.2, k=r * .5, wide=1.2))
    for i in range(46): x = float(g.choice([g.uniform(u0 - .1, u0 + 1.0), g.uniform(u1 - 1.9, u1)], p=[.6, .4])); r = g.uniform(.08, .20); L.append(dict(x=x, y=-.12, z=g.uniform(20, 25.4), r=r, L=g.uniform(4, 11), seed=700 + i, wob=.14, neck=.4, k=r * .5))                      # 门两边墙上一道道
    V.pour(L); return V.mesh(.26), V


def run_down(V, S, X, g, drop=12, dip=False, w=1.0):
    """一支支蜡柱（S 是 shrine.shafts 那种表，X 是各自的截面）放进缸里，蜡从尖肩上出来，顺着竖沟往下，把一根根粘成一整丛。
    drop：一半的蜡往下错开多少米才出来；柱子矮的要给小，不然全挤在脚下，堆成一个平顶的墩子。dip：尖也裹上蜡；矮的几支露着尖，像兽爪的指甲。w：蜡条粗细乘几。"""
    for q in X:
        for a, b in zip(q[:-1], q[1:]):
            c0, c1 = a.mean(0), b.mean(0); r0, r1 = (np.linalg.norm(q[:, :2] - q.mean(0)[:2], axis=1).max() for q in (a, b)); n = max(1, int((c1[2] - c0[2]) / 1.4))
            for j in range(n): t0, t1 = j / n, (j + 1) / n; m = c0 + (c1 - c0) * (t0 + t1) / 2; V.lathe(m[0], m[1], [(r0 + (r1 - r0) * t0, c0[2] + (c1[2] - c0[2]) * t0), (r0 + (r1 - r0) * t1, c0[2] + (c1[2] - c0[2]) * t1)])
    V.soften(.08); L = []
    for q in X if dip else (): o = q.mean(1); r = np.linalg.norm(q[:, :, :2] - o[:, None, :2], axis=2).max(1); z = np.arange(o[4, 2], o[-1, 2], .06); V.blobs(np.stack([*(np.interp(z, o[:, 2], a) for a in (o[:, 0], o[:, 1])), z, *[np.interp(z, o[:, 2], r) + .035] * 2, np.full(len(z), .03)], 1))
    for i, (u, v, R, z1) in enumerate(S):
        for j in range(int((7 + 9 * R) / w)): z = z1 - R * g.uniform(3.2, 7.0) - (0 if g.random() < .5 else g.uniform(0, drop)); z = max(z, LEDGE + 2); q = u + (shrine.LEAN[0] - u) * .34 * (z - LEDGE) / 30, v + (shrine.LEAN[1] - v) * .34 * (z - LEDGE) / 30; a = FRONT + g.normal(0, .9); r = g.uniform(.10, .22) * w; L.append(dict(x=q[0] + R * 1.05 * math.cos(a), y=q[1] + R * 1.05 * math.sin(a), z=z, r=r, L=g.uniform(4, 17), dx=math.cos(a), dy=math.sin(a), seed=i * 40 + j, wob=.10, neck=.40, k=r * .6, wide=1.2, hang=.6))
    V.pour(L)


def crust():
    """檐上那丛蜡柱身上淌的；半腰凝出几道悬着的檐，下头挂坠子。"""
    V = Vat((-7.2, -1.9, LEDGE - .3), (10.0, 5.2, 58), .11); S = shrine.shafts(); g = rng(13); run_down(V, S, [shrine.stem(*q, 300 + i) for i, q in enumerate(S)], g); L = []
    for i, (u, v, z, w) in zip((2, 4), ((-1.6, -.1, 39.4, .85), (2.6, .0, 46.5, .9))):                                                                 # 半腰上几支收了头的：一圈挑出来的檐，上头一个尖
        turned(V, u, v, [(w * .50, z - 1.6 * w), (w * .62, z - .7 * w), (w * 1.02, z - .1 * w), (w * 1.06, z + .06 * w), (w * .80, z + .42 * w), (w * .50, z + .78 * w), (w * .40, z + 1.4 * w), (w * .62, z + 1.6 * w), (w * .36, z + 1.95 * w), (w * .24, z + 2.7 * w), (.10, z + 4.2 * w)], .12, .05, i); L += drips(u, v, w * 1.05, z, (.11, .18), (1.0, 4.6), g, 2.4, seed=2000 + i) + drips(u, v, w * .60, z + 1.55 * w, (.10, .13), (.4, 1.4), g, 2.6, seed=2050 + i)
    V.pour(L); return V.mesh(.22, loose=1.2), None


# 檐两头再站几支，一支比一支矮，尖都是烛焰的样子。这两处看得最清楚，别放带檐的蜡帽：檐下两个黑洞，远看像骷髅头；背后没有柱子的地方又像悬在半空
CORNER = [(6.08, -.42, .47, 38.8), (5.50, -.62, .33, 35.8), (6.72, .02, .36, 36.8), (7.42, .30, .45, 35.4), (6.62, -.72, .30, 33.6), (8.02, .30, .34, 33.0), (7.26, -.50, .26, 32.0), (-4.85, .0, .37, 36.2), (-5.42, .45, .30, 33.4), (-4.25, -.45, .27, 33.0)]


def corner():
    """檐两头那几支：(柱子, 淌在上头的蜡)。"""
    X = [shrine.stem(*q, 420 + i) for i, q in enumerate(CORNER)]; V = Vat((-6.4, -1.9, LEDGE - .3), (9.0, 1.9, 40.4), .05); run_down(V, CORNER, X, rng(23), 3.5, True, .62); return (shrine._join([shrine.c.shell(x) for x in X]), V.mesh(.06, loose=1.2)), None


def nook():
    """门洞里：拱顶下头挂着一排细长的，窗前垂着蜡帘。"""
    V = Vat((-3.9, 1.8, ZL - .1), (3.9, 5.0, 20.9), .07); V.box((-9, DEEP + .1, 0), (9, 9, 30)); V.box((-9, 0, 0), (9, 9, ZL)); g = rng(19); P = shrine.INN; P = P[P[:, 1] > 12]; L = []
    for i in range(80): j = int(g.integers(2, len(P) - 2)); r = g.uniform(.05, .13); u, z = P[j]; z = min(z, 20.4); L.append(dict(x=u * .97, y=DEEP + .05 - g.uniform(0, .1), z=z - .15, r=r, L=g.uniform(1.5, 9.5), seed=i, wob=.10, neck=.3, k=r * .5, hang=g.uniform(0, 1.0)))
    for q in (-1, 1): V.box((q * 1.86 - 1.45, DEEP - .42, ZL + .5), (q * 1.86 + 1.45, 9, ZL + .75))
    for i in range(30): r = g.uniform(.05, .11); L.append(dict(x=float(g.choice((-1, 1))) * (1.86 + g.uniform(-1.3, 1.3)), y=DEEP - .38, z=ZL + .85, r=r, L=g.uniform(.3, 1.1), seed=200 + i, wob=.15, hang=.4, k=r * .5))
    V.pour(L); return V.mesh(.30), None


# ---------- 小蜡烛 ----------
def taper(a, s):
    """一支粗 1 高 a 的小蜡烛：身子直，口沿塌了一点，肩上凝着几道，脚下一小圈。八条边，远看够圆。"""
    g = rng(int(a * 10) * 7 + s); n = 9; t = np.arange(n) * TAU / n; Z = np.array([-.2, .12, .5, a * .35, a * .62, a - 1.1, a - .35, a - .05, a + .02, a - .16]); R = np.array([1.75, 1.45, 1.10, 1.04, 1.0, 1.02, 1.08, .98, .70, .02]); run = np.cumsum(g.random(n) < .45) % 2; low = np.where(run > 0, g.uniform(.25, 1.0, n), 0) * (a - .6); X = []
    for z, r in zip(Z, R): e = r * (1 + .20 * (z > a - low) * (run > 0) * (z < a - .02) * (z > .3)); X.append(np.stack([e * np.cos(t), e * np.sin(t), np.full(n, z) + (.16 * np.sin(t + s) if z > a - .5 else 0)], -1))
    return k.grid(np.array(X)[:, np.r_[0:n, 0]])
SHAPES = [(a, s) for a in (3.0, 4.6, 6.6, 9.0, 12.0, 16.0) for s in range(3)]      # (高是粗的几倍, 第几种)


class Tub:
    """一堆网格，连同每个点有多暖（挨着火苗的地方）。"""
    def __init__(s): s.m, s.w = M(), []
    def put(s, m, xf=None, warm=0.0): s.w.append(np.broadcast_to(np.asarray(warm, np.float32), (m.n,)).copy()); s.m.put(m, xf); return s
    def done(s): s.m.warm = np.concatenate(s.w) if s.w else np.zeros(0, np.float32); return s.m


def fire(h, lean=0.0, n=7):
    """一朵火：下头圆、上头尖。连着一小截芯。"""
    t = np.linspace(0, 1, 8); R = h * .205 * np.sqrt(np.clip(t, 0, 1)) * (1 - t) ** .85 * 1.95; g = lathe(np.c_[np.maximum(R, 1e-4), t * h + h * .10], n, close=True); wick = tube([(0, 0, -h * .25), (h * .02, 0, h * .24)], [h * .035, h * .022], 4); return M().put(g, lambda V: V + np.c_[lean * V[:, 2] ** 2 / max(h, 1e-3), 0 * V[:, 2], 0 * V[:, 2]]), wick


class Lot:
    """攒一片小蜡烛：身子、芯、火，还有每朵火在哪。坐标都已经是世界的。"""
    KIT = {}
    def __init__(s): s.body, s.fire, s.wick, s.at = Tub(), M(), M(), []
    def light(s, o, h, big=1.0): f, w = fire(h, .10 * math.sin(o[0] * 9 + o[1] * 5)); s.fire.put(f, k.move(o)); s.wick.put(w, k.move(o)); s.at.append((*o, h * big))
    def small(s, o, r, h, seed, lit=True, lean=.03):
        """摆一支小的：挑一个长短差不多的样子，转个方向。"""
        x, y, z = o; g = rng(seed * 17 + 3); a = h / r; i = min(range(0, len(SHAPES), 3), key=lambda i: abs(math.log(SHAPES[i][0] / a))) + int(g.integers(0, 3)); V, T_ = s.KIT.setdefault(i, None) or s.KIT.__setitem__(i, (lambda m: (m.arrays()[0], m.arrays()[1]))(taper(*SHAPES[i]))) or s.KIT[i]; b = g.uniform(0, TAU); c, d = math.cos(b), math.sin(b); q = h / SHAPES[i][0]; V = np.c_[(V[:, 0] * c - V[:, 1] * d) * r, (V[:, 0] * d + V[:, 1] * c) * r, V[:, 2] * q]; e = g.normal(0, lean, 2); V[:, :2] += e * np.maximum(V[:, 2:], 0)
        s.body.put(M().add(V, T_), k.move((x, y, z)), (.95 if lit else .08) * np.exp(-np.maximum(h - V[:, 2], 0) / (r * 1.9 + .30)))
        if lit: s.light((x + e[0] * h, y + e[1] * h, z + h - r * .16), .30 * (r / .10) ** .5)
    def parts(s): o = Part('蜡', [(m, x) for m, x in ((s.body.done(), '烛'), (s.wick, '芯'), (s.fire, '火')) if m.n]); o.fires = np.array(s.at).reshape(-1, 4); return o


def tapers(side, tops, seed):
    """一边的小蜡烛：照图摆那几处，再往大蜡烛顶上、石座上补。tops：{哪一缸: 取高低的函数}。"""
    L = Lot(); g = rng(seed); left = side < 0; put = lambda u, v, z, r, h, i, lit=True: L.small(p.world(A(u, v, z), left), r, h, seed + i, lit)
    for i, (u, v, r, z0, z1, kind) in enumerate(TALL + LOWC):
        if kind:                                                                                                  # 蜡塔：尖上一支，肩上那圈檐再站几支
            put(u, v, tops['里'](u, v) - .10, .06 + .035 * r, g.uniform(.5, .8) + .3 * r, 10 * i)
            for j in range(int(1 + 5 * r)): a = FRONT + (j - 2.5 * r) * 1.1 + g.normal(0, .25); q = (u + 1.02 * r * math.cos(a), v + 1.02 * r * math.sin(a)); put(*q, tops['里'](*q) - .06, g.uniform(.055, .075), g.uniform(.40, .85), 10 * i + 1 + j, g.random() < .8)
        else:
            for j in range(1 + (r > .45)): e = r * .45 * (r > .45); a = g.uniform(0, TAU) + j * 2.4; q = (u + e * math.cos(a), v + e * math.sin(a)); s = np.clip(r * g.uniform(.16, .24), .07, .12); put(*q, tops['里'](*q) - .08, s, s * g.uniform(6.0, 12.0), 10 * i + j, g.random() < .85)
    u, v, z, R = CROWN
    for i in range(9): a = TAU * i / 9 + g.uniform(-.15, .15); e = R * (.72 if i else 0); q = (u + e * math.cos(a), v + e * math.sin(a)); put(*q, tops['里'](*q) - .05, .085, g.uniform(.9, 1.9), 400 + i, i % 3 != 2)
    for i, (u, v, r, z0, z1, kind) in enumerate(POOL): put(u, v, tops['外'](u, v) - .08, .06 + .05 * r, g.uniform(.6, 1.1), 500 + 10 * i, g.random() < .85)
    w = fall('大块')[0]
    for i, (s, o, r, h) in enumerate(TALLS): u, v = map(float, w.at(s, o)); put(u, v, tops['外'](u, v) - .10, r, h, 800 + i, i % 5 != 4)                                                  # 大块顶上那几支高的
    for i, (s, o, r, h) in enumerate(STUMPS): u, v = map(float, w.at(s, o)); put(u, v, tops['外'](u, v) - .06, .07, g.uniform(.16, .26), 830 + i, i % 3 != 1)
    for i, (u, v, r, h) in enumerate(((6.9, -7.3, .10, 1.5), (6.0, -7.0, .085, 1.0), (7.7, -7.2, .09, 1.2), (5.2, -6.7, .08, .8), (3.7, -6.3, .085, .9), (6.3, -2.3, .10, 1.4), (6.7, -2.0, .085, 1.0), (8.05, -2.5, .09, 1.3), (5.35, -3.1, .08, 1.0), (7.2, -3.6, .07, .8), (8.6, -3.9, .085, 1.2), (12.0, -10.9, .10, 1.7), (10.4, -10.8, .09, 1.2), (13.6, -10.2, .10, 1.5))): put(u, v, tops['外'](u, v) - .10, r, h, 850 + i, i % 4 != 3)                                                    # 台沿、柱脚、后头那几道上的
    for i in range(20):
        u, v = g.uniform(1.6, 7.0), g.uniform(-14.7, -9.4); z = tops['外'](u, v)
        if 2.2 < z < 4.5: r = g.uniform(.065, .10); put(u, v, z - .05, r, r * g.uniform(6, 14), 900 + i, g.random() < .6)
    for i in range(22):
        w = i % 2; u0, u1, v0, v1, z0 = INNER[w]; u, v = g.uniform(u0 + .3, u1 - .4), g.uniform(v0 + .25, v0 + 2.6); z = tops['里'](u, v)
        if z > z0 - .2: r = g.uniform(.065, .10); put(u, v, z - .05, r, r * g.uniform(6, 14), 1000 + i, g.random() < .6)
    for i in range(9): u = LEDGE_U[0] + .7 + 13.0 * (i + g.uniform(-.2, .2)) / 9; q = (u, -LO + .45); r = g.uniform(.10, .14); put(*q, tops['檐'](*q) - .06, r, g.uniform(1.0, 1.9), 1100 + i, i % 5 != 3)                                                              # 檐上那几支
    for i in range(5): a = TAU * i / 5 + .4; q = (PIER[0] + .48 * math.cos(a), PIER[1] + .48 * math.sin(a)); put(*q, tops['檐柱'](*q) - .05, .11, g.uniform(1.0, 2.1), 1200 + i, i != 3)                                                                    # 外侧柱头上那一把
    for i, (u, v, z, R) in enumerate(steps.small()[1]):                                                            # 高脚烛台上的
        for j in range(3 if R > .38 else 1): a = 2.1 * j + i; e = R * .5 * (j > 0); put(u + e * math.cos(a), v + e * math.sin(a), z - .03, .075, g.uniform(.6, 1.1) * (1 if j else 1.25), 1300 + 10 * i + j)
    for i, (u, v, h) in enumerate(((-.95, -1.6, .85), (-.45, -1.6, .55), (-1.35, -1.65, .5))): put(u, v, ZL + 1.86 * 1.12 - .02, .08, h, 1400 + i, i != 2)                                      # 供台上的
    for i in range(5): u, v = g.uniform(-14.6, -7.0), -13.6 + g.uniform(-.6, .3); q = tops['里'](u, v); r = g.uniform(.065, .09); q < 1.0 and put(u, v, max(q, 0) - .03, r, r * g.uniform(6, 11), 1600 + i, g.random() < .8)
    return L


def votives(L):
    """尽头墙脚下一圈小烛台，正中小座上一支粗的。"""
    g = rng(77); st = M()
    for i, a in enumerate(np.linspace(-1.02, 1.02, 27)):
        if abs(a) < .03: continue
        R = p.RW - 1.5 - g.uniform(0, 1.3); h = float(g.choice([.7, 1.1, 1.6])); o = A(R * math.sin(a), p.YC + R * math.cos(a), 0); st.put(shrine.stand(h, .16), k.move(o)); L.small(o + [0, 0, h - .03], .085, g.uniform(.6, 1.3), 3000 + i, g.random() < .7)
    return st


def _run(n): m, V = globals()[n](); return m, None if V is None else (V.S[::1], V.lo, V.h, V.n)


def _top(q):
    """缸里 (u, v) 处最上面有多高。"""
    S, lo, h, n = q
    def f(u, v, z1=None): i, j = (int(np.clip(round((w - lo[a]) / h), 0, n[a] - 1)) for a, w in ((0, u), (1, v))); c = S[:, j, i]; m = len(c) if z1 is None else int((z1 - lo[2]) / h); t = np.flatnonzero(c[:m] < 0); return float(lo[2] + h * t[-1]) if len(t) else 0.0
    return f


def parts():
    """六缸各倒各的，同时跑。"""
    import multiprocessing as mp
    with mp.get_context('fork').Pool(4) as pool: got = dict(zip(('inner', 'outer', 'eave', 'crust', 'nook', 'corner'), pool.map(_run, ('inner', 'outer', 'eave', 'crust', 'nook', 'corner'), 1)))
    tops = {'里': _top(got['inner'][1]), '外': _top(got['outer'][1]), '檐': _top(got['eave'][1])}; tops['檐柱'] = lambda u, v: tops['檐'](u, v, PIER[2] + 1.2); L, R = tapers(-1, tops, 5000), tapers(1, tops, 9000); L_ = Lot(); st = votives(L_)
    for a, u0, u1, d in (('eave', 8.2, 10.6, .55), ('outer', 9.5, 14.0, .12)): m = got[a][0]; V, _, _, C = m.arrays(); m.C = [C * (1 - d * ss(u0, u1, V[:, 0]))]                  # 越往外越沉在暗处
    P = {n: shrine.pair('蜡', (got[a][0], '蜡')) for n, a in (('蜡_里', 'inner'), ('蜡_外', 'outer'), ('蜡_檐', 'eave'), ('蜡_塔', 'crust'), ('蜡_门洞', 'nook'))}; P['蜡_檐角'] = shrine.pair('蜡', (got['corner'][0][0], '柱'), (got['corner'][0][1], '蜡')); return {**P, '烛_左': L.parts(), '烛_右': R.parts(), '墙脚烛': L_.parts(), '墙脚烛台': Part('小件', [(st, '墙石')])}


if __name__ == '__main__':
    import time
    t = time.time()
    for n, q in parts().items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
    print(round(time.time() - t, 1), 's')
