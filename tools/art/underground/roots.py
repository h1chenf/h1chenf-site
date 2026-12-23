"""蜡根：单根的管子、顺着石头往下爬的、几股拧在一起的、从边上披下来的须子、倒挂的蜡棱、摊在石头上的蜡、从台阶沿挂下来的蜡。
蜡根石阶和蜡根桥共用。全是一根根扫出来的管子，直接就是游戏里用的面数：粗的圈数多，细的五六面。
每样都往一个 M（攒面用的）里放；点上的深浅：鼓的地方亮，沟里暗。"""
import math, numpy as np
import kit as k
from kit import M, fbm, noise1, ss, unit
A = lambda *a: np.array(a, float)
GRAIN = (1.5, .5)          # 纹_根 那张图：顺着根一铺几米、绕着根一铺几米


class Strands(M):
    """攒根用的。比 M 多带一份坐标：每个点顺着根走了几铺、绕着根转了几铺，着色器拿它让纤维顺着根长。tris() 的深浅是三列：深浅、顺着、绕着。"""
    def __init__(s): super().__init__(); s.U = []
    def put(s, m, xf=None, c=1.0): u = np.concatenate(m.U) if isinstance(m, Strands) else getattr(m, 'uv', None); super().put(m, xf, c); s.U.append(np.zeros((s.n - sum(len(x) for x in s.U), 2)) if u is None else u); return s
    def tris(s): V, F, C = super().tris(); return V, F, np.c_[C, np.concatenate(s.U)]


def frames(P):
    """沿线每一点的 (朝前, 横, 竖)，一路平着挪过去，不打转。"""
    T = unit(np.gradient(P, axis=0)); e = np.cross(T[0], [0, 0, 1.0]); e = e if np.linalg.norm(e) > .15 else np.cross(T[0], [0, 1.0, 0]); E = np.empty_like(P)
    for i, t in enumerate(T): e = e - (e @ t) * t; e = e / max(np.linalg.norm(e), 1e-9); E[i] = e
    return T, E, np.cross(T, E)
def tube(P, R, seed, n=8, lump=.09, flute=.06, twist=0.0, ring=0.0, flat=None):
    """一根根：P 中心线，R 每一点的半径。面上有顺着长的筋、一鼓一收的节；ring：横着一圈圈凝住的皱。flat：[(往旁边摊宽几倍, 上下压扁几成)] 逐点，根脚化在地上用。"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); T, E, U = frames(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = max(R.max(), .012); a = np.linspace(0, 2 * np.pi, n + 1); a2 = a[None] + twist * s[:, None]; c, d = np.cos(a2), np.sin(a2); S = np.broadcast_to(s[:, None], c.shape)
    f = fbm(np.stack([np.cos(a)[None] * 1.7 + 0 * S, np.sin(a)[None] * 1.7 + 0 * S, S / (w * 9)], -1) + seed * 3.7, seed, 3); g = fbm(np.stack([S / (w * 5), np.cos(a)[None] * .5 + 0 * S, 0 * S + seed], -1), seed + 1, 2); r = R[:, None] * (1 + lump * g + flute * f + (ring * (.65 * noise1(S / .105 + seed + .8 * np.sin(a)[None], seed) + .5 * noise1(S / .24 + .6 * np.cos(a)[None], seed + 3)) if ring else 0)); V = P[:, None] + r[..., None] * (c[..., None] * E[:, None] + d[..., None] * U[:, None]); V = V if flat is None else P[:, None] + (V - P[:, None]) * np.asarray(flat, float)[:, None][..., [0, 0, 1]]; V[:, -1] = V[:, 0]; m = k.grid(V, np.clip(1 + 1.5 * flute * f + .10 * g, .7, 1.2).ravel()); m.uv = np.stack([S / GRAIN[0] + seed * .37, np.broadcast_to(a / (2 * np.pi) * max(1, round(2 * np.pi * float(np.median(R)) / GRAIN[1])) + seed * .61, S.shape)], -1).reshape(-1, 2); return m
def put(m, P, R, seed, n=8, tone=1.0, **q): m.put(tube(P, R, seed, n, **q), None, tone)
def limb(m, P, R, seed, g, n=16, riders=4, tone=1.0, flute=.16, twist=.4, step=.2, thick=(.20, .42)):
    """一根粗的主根：身上盘着几条细的，时而鼓出来、时而陷进去，像拧过的老藤，不是一根光管子。"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); put(m, P, R * .92, seed, n, tone, lump=.12, flute=flute, twist=twist); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(8, int(s[-1] / step))); C = np.stack([np.interp(e, s, P[:, i]) for i in range(3)], -1); Q = np.interp(e, s, R); _, E, U = frames(C)
    for i in range(riders): a = 2 * np.pi * (i + g.random()) / riders + g.choice([-1, 1]) * g.uniform(.15, .55) * e + 1.3 * noise1(e / 1.7 + 7 * i, seed + 300 + i); h = np.clip(.62 + .75 * noise1(e / 1.3 + 3 * i, seed + 330 + i), .12, 1.15); q = Q * g.uniform(*thick) * h; put(m, C + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (Q * .95 - q * .35)[:, None], q, seed + 360 + i, 7, tone * g.uniform(.92, 1.12), lump=.10, flute=.08)
def seams(V, lines, wide=.05):
    """粗根挨着粗根的缝：每个点离第二近的那根有多近，贴着是 1，离开 wide 米淡掉。lines：[(中心线, 半径)]。"""
    from scipy.spatial import cKDTree
    D = []
    for P, R in lines: d, i = cKDTree(P).query(V); D.append(d - np.asarray(R)[i])
    a = np.sort(np.stack(D), 0)[1]; return np.exp(-(np.maximum(a, 0) / wide) ** 2)
def bend(K, m):
    """过控制点的光滑线，取 m 点，隔得一样远。K 可以多带几列（半径也一起插）。"""
    P = k.spline(np.asarray(K, float), 24); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1))]; e = np.linspace(0, s[-1], m); return np.stack([np.interp(e, s, P[:, i]) for i in range(P.shape[1])], -1)
def wander(P, amp, seed, long=1.2):
    """线揉弯一点：amp 几米，long 多长弯一次。"""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; return P + amp * np.stack([noise1(s / long + 13.7 * i, seed + i) for i in range(3)], -1)


# ---------- 顺着石头往下爬 ----------
def crawl(m, skin, th, z0, z1, r, seed, g, n=7, step=.13, sway=.5, split=0, tip=True, out=0.0, spread=.9, tone=1.0, calm=None, sprout=0.0):
    """从 (方位 th, 高 z0) 顺着 skin(方位, 高)→点 往下爬到 z1；半径 r；split：半路分几回叉。sway：左右晃多少；calm：高过这里就几乎直着下，往下才散开；sprout：开头几成是从石缝里慢慢粗起来的（看得见头的时候用）。"""
    c = np.linspace(z0, z1, 90); q = 1.0 if calm is None else .18 + .82 * ss(calm + .9, calm - 1.8, c); a = th + q * sway * (noise1(c * .55 + seed * 1.3, seed) - noise1(np.array([z0 * .55 + seed * 1.3]), seed)) + q * sway * .22 * (noise1(c * 1.7 + seed, seed + 5) - noise1(np.array([z0 * 1.7 + seed]), seed + 5)); Q = skin(a, c); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(6, int(s[-1] / step))); C, T = np.interp(e, s, c), np.interp(e, s, a); u = e / max(s[-1], 1e-6); q = r * (1 - .35 * u) * (np.clip((1 - u) / .22, .06, 1) ** .7 if tip else 1.0) * (np.clip(u / sprout, .15, 1) if sprout else 1.0); X = skin(T, C); d = 2e-2; N = unit(np.cross(skin(T + d, C) - X, skin(T, C + d) - X))
    for _ in range(5): N = unit(np.vstack([N[:1], (N[:-2] + 2 * N[1:-1] + N[2:]) / 4, N[-1:]]))          # 石头棱上朝向一跳一跳的，抹平了再往外抬，不然根会左右打折
    P = X + N * (q * .55 + out * (1 - u) ** .5)[:, None]
    for _ in range(2): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4          # 石头面上一跳一跳的棱，根不跟着折
    up = np.maximum(q * .40 + .022 - ((P - X) * N).sum(1), 0)          # 也别陷进石头里，断成一截截：两点当中要是有棱，两头一起抬高
    for w in (.25, .5, .75): Y = skin(T[:-1] * (1 - w) + T[1:] * w, C[:-1] * (1 - w) + C[1:] * w); M_ = unit(N[:-1] * (1 - w) + N[1:] * w); h = np.minimum(np.maximum(q[1:] * .40 + .022 - ((P[:-1] * (1 - w) + P[1:] * w - Y) * M_).sum(1), 0), .25); up[:-1] = np.maximum(up[:-1], h); up[1:] = np.maximum(up[1:], h)
    for _ in range(3): e_ = np.pad(np.maximum(np.maximum(up, np.r_[up[1:], up[-1]]), np.r_[up[0], up[:-1]]), 1, 'edge'); up = np.maximum(up, (e_[:-2] + 2 * e_[1:-1] + e_[2:]) / 4)          # 抬起来的地方前后带着一起抬，不出折
    P = P + N * up[:, None]
    put(m, P, q, seed, n, tone * g.uniform(.86, 1.08), lump=.10)
    for i in range(split): b = g.uniform(.25, .75); j = int(b * (len(C) - 1)); crawl(m, skin, T[j], C[j], C[j] - (C[j] - z1) * g.uniform(.55, 1.15), q[j] * g.uniform(.5, .75), seed * 7 + i + 1, g, max(5, n - 1), step, sway * spread * 1.6, max(0, split - 2), True, 0.0, spread, tone, calm)


# ---------- 几股拧在一起 ----------
def rope(m, P, wide, count, r, seed, g, n=7, turns=.35, flat=.6, loose=.35, step=None, tone=1.0, lift=0.0, vary=0.0, tail=0.0, head=0.0):
    """一束根顺着 P 走：每股在断面里绕着走、互相穿插。wide：束的半宽（数或逐点），flat：上下压扁几成，turns：每米绕几分之一圈，loose：乱多少，vary：粗细差多少（0 差不多粗，.6 几根粗的带一堆细的）；tail、head：收尾、开头那几米里各股长短不一地变细，看得见头的地方用。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; long = s[-1]; mm = max(8, int(long / (step or max(.10, r * 2.2)))); e = np.linspace(0, long, mm); C = np.stack([np.interp(e, s, P[:, i]) for i in range(3)], -1); W = np.interp(e, s, np.broadcast_to(np.asarray(wide, float), (len(P),))); T = unit(np.gradient(C, axis=0)); side = unit(np.cross(T, [0, 0, 1.0])); up = np.cross(side, T)
    if (np.abs(T[:, 2]) > .86).any(): _, side, up = frames(C); up = -up          # 有竖着走的一段：断面平着挪过去，不然会突然翻个身
    for i in range(count):
        a0 = 2 * np.pi * (i + g.random() * .7) / count; rho = math.sqrt(g.uniform(.12, 1)); a = a0 + turns * 2 * np.pi * e * g.choice([-1, 1], p=[.35, .65]) * g.uniform(.5, 1.3) + loose * 2.2 * noise1(e / 1.6 + i * 9.1, seed + i); q = np.clip(rho + loose * .8 * noise1(e / 1.1 + i * 5.3, seed + 50 + i), .05, 1.12); R = r * (float(np.clip(np.exp(g.normal(0, vary)), .35, 1.9)) if vary else g.uniform(.6, 1.35)) * (1 + .18 * noise1(e / .9 + i, seed + 90 + i)); X = C + side * (np.cos(a) * q * W)[:, None] + up * (np.sin(a) * q * W * flat + lift)[:, None]; w = 1.0
        for d, f in ((tail, e[-1] - e), (head, e)):
            if d: w = w * np.clip((f - d * .55 * g.random()) / (d * g.uniform(.4, 1)), 0, 1) ** .6
        j = np.nonzero(w > 0)[0] if tail or head else np.arange(len(e)); put(m, X[j], np.broadcast_to(np.maximum(R * w, r * .05), (len(e),))[j], seed + 200 + i, n, tone * g.uniform(.84, 1.10) * (.86 + .14 * np.sin(a).mean()))


# ---------- 披下来的须子 ----------
def fringe(m, P, out, count, long, r, seed, g, n=5, down=1.0, along=.5, tone=1.0, spread=1.0, lo=0.0, hi=1.0, floor=None, jitter=.18):
    """沿着 P 往外、往下披的细须，像鱼骨。out：往外的方向（逐点或一个），along：先顺着 P 走多少，down：垂得多厉害。"""
    P = np.asarray(P, float); T = unit(np.gradient(P, axis=0)); out = np.broadcast_to(np.asarray(out, float), P.shape)
    for i in range(count):
        u = g.uniform(lo, hi) * (len(P) - 1); j = int(u); f = u - j; j2 = min(j + 1, len(P) - 1); at = P[j] * (1 - f) + P[j2] * f; d = unit(out[j] * g.uniform(.5, 1.2) * spread + T[j] * along * g.uniform(.4, 1.6) + g.normal(0, jitter, 3)); L = long * g.uniform(.45, 1.35); t = np.linspace(0, 1, 10)[:, None]; X = at + d * L * (t - .35 * down * t ** 2) + A(0, 0, -1) * L * down * .75 * t ** 1.9; X = wander(X, .05 * L, seed + i, .5 * L)
        if floor is not None: X[:, 2] = np.maximum(X[:, 2], floor)
        put(m, X, r * g.uniform(.6, 1.3) * np.clip(1.05 - t[:, 0] ** 1.5, .06, 1), seed + i, n, tone * g.uniform(.85, 1.08), lump=.05, flute=.0)


# ---------- 倒挂的蜡棱 ----------
def icicle(m, at, long, r, seed, n=7, tone=1.0, lean=(0, 0), rings=None):
    """一根蜡棱：上头宽、往下越来越尖，一节一节微微鼓。"""
    u = np.linspace(0, 1, rings or max(8, min(22, int(long / .12)))); R = r * ((1 - u) ** .85 * .82 + .18 * (1 - u) ** 4) * (1 + .13 * noise1(u * long / .16 + seed, seed)) + .003; P = np.asarray(at, float) + np.stack([lean[0] * u * long, lean[1] * u * long, -u * long], -1); P[:, :2] += (.03 * long * np.stack([noise1(u * 2.2 + seed, seed + 3), noise1(u * 2.2 + 9 + seed, seed + 4)], -1)) * u[:, None]; put(m, P, R, seed, n, tone, lump=.0, flute=.10)
def comb(m, P, count, long, r, seed, g, n=6, mid=.5, tone=1.0, deep=.0):
    """一排蜡棱从 P 这条线上挂下来，当中的最长，两边短。deep：前后错开多少米。"""
    P = np.asarray(P, float)
    for i in range(count): u = np.clip(g.normal(mid, .27), 0, 1); j = u * (len(P) - 1); at = np.array([np.interp(j, np.arange(len(P)), P[:, c]) for c in range(3)]) + A(*g.normal(0, deep, 2), .05); h = long * (1 - .75 * abs(u - mid) * 2) * g.uniform(.35, 1.0) if i else long; icicle(m, at, max(h, .12), r * (.35 + .65 * (h / long) ** .5) * g.uniform(.7, 1.15), seed + i, n, tone * g.uniform(.85, 1.05))


# ---------- 摊开的蜡、挂下来的蜡 ----------
def puddle(m, at, size, seed, tall=.035, turn=0.0, tone=1.0, rings=5, n=26):
    """摊在平地上的一滩：边上圆，面上一圈圈凝住的皱。size：(长, 宽) 的一半。"""
    a = np.linspace(0, 2 * np.pi, n + 1); d = np.array([0, .35, .62, .82, .93, 1.0])[:rings + 1]; o = 1 + .62 * fbm(np.stack([np.cos(a) * 1.7, np.sin(a) * 1.7, 0 * a + seed], -1), seed, 3) + .14 * np.cos(a * 3 + seed); o[-1] = o[0]; h = np.array([1, .97, .90, .72, .45, -.15])[:rings + 1]; X = d[:, None] * o * np.cos(a) * size[0]; Y = d[:, None] * o * np.sin(a) * size[1]; Z = h[:, None] * tall * (1 + .35 * fbm(np.stack([X * 5, Y * 5, 0 * X], -1), seed + 1, 2)); c, s = math.cos(turn), math.sin(turn); V = np.stack([X * c - Y * s, X * s + Y * c, Z], -1) + at; V[:, -1] = V[:, 0]; m.put(k.grid(V[::-1]), None, tone)
def drip(m, at, down, out, r, seed, n=9, tone=1.0):
    """从台阶沿翻下来的一股：先贴着踏面爬到沿口，翻过去，当中细，落到下一级化开。at：沿口上的点，down：落多高，out：往外的方向。"""
    o = unit(np.asarray(out, float) * A(1, 1, 0)); K = [at - o * .16 + A(0, 0, -1.0 * r), at - o * .04 + A(0, 0, -.55 * r), at + o * .035 + A(0, 0, -.035), at + o * .055 + A(0, 0, -.30 * down), at + o * .06 + A(0, 0, -.72 * down), at + o * .075 + A(0, 0, -.97 * down)]; P = bend(np.array(K), 15); u = np.linspace(0, 1, 15); R = r * (np.interp(u, [0, .22, .4, .7, .88, 1], [1.2, 1.35, .90, .55, .80, 1.8]) + .08 * noise1(u * 6 + seed, seed)); put(m, P, R, seed, n, tone, lump=.05)
def melt(m, P, R, side, seed, wide=.5, tone=1.0, floor=None):
    """粗根贴着地的那一边化开一圈，边上伸出长短不一的指头。side：+1 右边，-1 左边（顺着 P 走）。floor：地有多高（逐点）。"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); T = unit(np.gradient(P, axis=0)); o = unit(np.cross(T, [0, 0, 1.0])) * side; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; z0 = P[:, 2] - R * .97 if floor is None else np.asarray(floor, float); f = np.clip(.55 + .55 * noise1(s / .13 + seed, seed) + .45 * noise1(s / .50 + seed, seed + 1), .22, 1.5); far = wide * f * np.minimum(1, np.minimum(s, s[-1] - s) / .4 + .05); rows = []
    for a, q in ((.10, 1.02), (-.30, 1.05), (-.62, 1.10)): rows.append(P + o * (R * q * np.cos(a))[:, None] + A(0, 0, 1) * (R * q * np.sin(a))[:, None])
    e = rows[-1]; top = e[:, 2] - z0
    T_ = (.028 + .052 * np.clip(f, 0, 1)) * (1 + .4 * noise1(s / .17 + 3, seed + 4))
    for u in (.12, .34, .58, .78, .92, 1.0): q = e + o * (far * u)[:, None]; q[:, 2] = z0 + np.maximum(top, .02) * (1 - u) ** 2.2 * .8 + T_ * max(1 - u ** 2.6, 0) ** .5 * (1 + .25 * noise1(s / .13 + 9 * u, seed + 2)) - .02 * (u == 1.0); rows.append(q)
    V = np.stack(rows); m.put(k.grid(V if side < 0 else V[:, ::-1]), None, tone)


def toes(m, P, R, floor, seed, g, count=12, reach=.45, tone=1.0):
    """粗根悬在台阶上头的地方，底下垂下来、落到踏面上化开的小趾。floor(x, y) → 那儿的踏面多高。"""
    P = np.asarray(P, float); R = np.asarray(R, float); T = unit(np.gradient(P, axis=0)); o = unit(np.cross(T, [0, 0, 1.0]))
    for i in range(count):
        j = int(g.uniform(.02, .98) * (len(P) - 1)); e = g.choice([-1, 1], p=[.35, .65]); a = g.uniform(.5, 1.25); at = P[j] + o[j] * e * R[j] * .90 * math.cos(a) - A(0, 0, 1) * R[j] * .90 * math.sin(a); z = float(floor(at[0], at[1])); h = at[2] - z
        if not .02 < h < reach: continue
        q = R[j] * g.uniform(.045, .11); out = o[j] * e * g.uniform(.03, .12); X = bend(np.array([at + A(0, 0, .6 * q), at + out * .5 - A(0, 0, .35 * h), at + out * .9 - A(0, 0, .8 * h), at + out * 1.2 - A(0, 0, h)]), 11); u = np.linspace(0, 1, 11); put(m, X, q * np.interp(u, [0, .35, .75, 1], [2.6, .8, .7, 1.8]), seed + i, 8, tone, lump=.05); puddle(m, at + out * 1.4 - A(0, 0, h - .004), (q * g.uniform(3.4, 7.0), q * g.uniform(2.0, 3.6)), seed + 50 + i, .03, g.uniform(-.4, .4), tone, 4, 18)


# ---------- 贴着崖面往下淌的一帘 ----------
def face(wall, off=.12, bump=None):
    """一面墙（rock.Wall）→ (沿墙几米, 多高) 的皮，给 crawl 用。bump：墙面自己往外鼓多少。"""
    def f(t, z):
        t, z = np.broadcast_arrays(np.asarray(t, float), np.asarray(z, float)); sh = t.shape; t, z = t.ravel(), z.ravel(); R = wall.up(np.clip(z, wall.Z[0], wall.Z[-1])); i = np.clip(np.interp(t, wall.s, np.arange(len(wall.s))), 0, len(wall.s) - 1.001); j = i.astype(int); w = (i - j)[:, None]; n = np.arange(len(z)); X = R[n, j] * (1 - w) + R[n, j + 1] * w; T = unit(R[n, np.minimum(j + 2, len(wall.s) - 1)] - R[n, np.maximum(j - 1, 0)]); return np.c_[X + np.c_[T[:, 1], -T[:, 0]] * (off + (bump(t, z) if bump else 0) * np.ones(len(t)))[:, None], z].reshape(*sh, 3)
    return f
def veil(m, skin, t0, wide, count, z0, z1, r, seed, g, n=5, step=.2, sway=.35, tone=1.0, split=1):
    """一帘根：当中密两边稀，各自弯弯地往下，长短不一。t0、wide：在墙上的位置和半宽（米）；z1：最长的到哪。"""
    for i in range(count): t = t0 + float(np.clip(g.normal(0, .5), -1.25, 1.25)) * wide; q = abs(t - t0) / wide; crawl(m, skin, t, z0, z1 + (z0 - z1) * (.04 + .34 * q * g.random()) * (g.random() < .35), r * g.uniform(.55, 1.35), seed + i, g, n, step, sway, split if g.random() < .4 else 0, True, .10 * g.random(), .8, tone)
def cascade(skin, t0, t1, z0, z1, seed, g, rough, step=(.065, .10), wide=(.11, .46), seg=(1.0, 3.8), thick=.46):
    """贴着崖面冻住的一整片蜡瀑布：一道道竖着的棱挨在一起，每道棱从上往下一截接一截，上头是圆肩膀，往下收成尖，搭在下一截上。是一整张皮，没有缝，也没有单个的坨。
    skin(沿墙几米, 高) → 点（平滑的墙）；rough(沿墙几米, 高)：石头自己往外鼓多少，蜡要盖过它；t0(z)、t1(z)：左右边在哪；返回 (点, 面, 深浅三列)。"""
    from scipy.ndimage import gaussian_filter, maximum_filter
    z = np.arange(z0, z1, -step[1]); a, b = float(np.min(t0(z))) - .3, float(np.max(t1(z))) + .3; t = np.arange(a, b, step[0]); T, Z = np.meshgrid(t, z); q = lambda u, v: np.stack([T / u, Z / v, 0 * T], -1); U = T + .13 * fbm(q(1.1, 2.6), seed, 2) + .03 * fbm(q(.3, .9), seed + 1, 2); e = [a - .6]
    while e[-1] < b + .6: e.append(e[-1] + g.uniform(*wide))
    e = np.array(e); n = len(e) - 1; j = np.clip(np.searchsorted(e, U) - 1, 0, n - 1); w = np.diff(e)[j]; x = 2 * (U - e[j]) / w - 1; H = np.zeros(T.shape); u = np.zeros(T.shape); m = int((z0 - z1) / seg[0]) + 3; group = np.cumsum(g.random(n) < .30); top = {}; cut = np.zeros((n, m))
    for i in range(n):          # 挨着的几道一起起头，当中的高、两边低
        k_ = group[i]; top.setdefault(k_, z0 + g.uniform(0, 2.0) - np.cumsum(np.r_[0, seg[0] + g.exponential((seg[1] - seg[0]) * .45, m - 1)])); mem = np.nonzero(group == k_)[0]; c = (i - mem.mean()) / max(len(mem), 1); cut[i] = top[k_] - .80 * c * c * len(mem) * .5 + g.normal(0, .24, m)
    d = cut[j] - Z[..., None]; i = (d > 0).sum(-1) - 1; i = np.clip(i, 0, m - 2); hi = np.take_along_axis(cut[j], i[..., None], -1)[..., 0]; lo = np.take_along_axis(cut[j], i[..., None] + 1, -1)[..., 0]; u = np.clip((hi - Z) / np.maximum(hi - lo, .2), 0, 1); f = 1.0 - .80 * ss(.10, 1.0, u); ridge = np.sqrt(np.clip(1 - (x / f) ** 2, 0, 1)) * w * .5 * f; under = np.sqrt(np.clip(1 - x * x, 0, 1)) * w * .17; H = .05 + np.maximum(ridge * 1.05 + thick * ss(-.01, .16, u) * (1 - u) ** 1.1 * (.55 + .45 * np.sqrt(np.clip(1 - x * x, 0, 1))), under) + .05 * fbm(q(.8, 1.6), seed + 2, 3); side = np.minimum(T - t0(z)[:, None], t1(z)[:, None] - T) + .22 * fbm(q(.6, 1.3), seed + 3, 2); B = rough(T, Z); B = gaussian_filter(maximum_filter(B, (int(.5 / step[1]), int(.5 / step[0]))), (.35 / step[1], .30 / step[0])); H = (H + B) * ss(-.1, .45, side) - .5 * ss(.12, -.2, side); P = skin(T, Z); N = unit(gaussian_filter(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)), (4, 6, 0))); N = N * np.sign(-N[..., 1].mean()); V = P + N * H[..., None]; V[..., 2] -= .10 * thick * u
    M_ = k.grid(V[::-1], (np.clip(.78 + 1.2 * (H - B - .12), .60, 1.12))[::-1].ravel()); X, F, C = M_.tris(); uv = np.stack([-Z[::-1] / GRAIN[0], U[::-1] / GRAIN[1]], -1).reshape(-1, 2); keep = (side[::-1].ravel()[F] > -.10).any(1); return X, F[keep], np.c_[C, uv]


# ---------- 一大片铺开的根 ----------
def fan(m, K, count, r, seed, g, n=7, mix=.55, vary=.6, depth=.22, rows=70, tone=1.0, tail=1.4, fix=None, out=(0, -1, 0), big=0, thick=3.0):
    """几条引导线当中铺满一片根，互相穿插着往外散。K：[每条引导线的控制点]，从左到右、点数一样多；big：里头有几根是粗的，粗几倍（thick）；mix：左右串几条线；depth：前后错开多少米；fix(点, 半径) → 点：收尾前再挪一下（贴着地、别挡路）。"""
    K = np.stack([bend(np.asarray(c, float), rows) for c in K]); u = np.linspace(0, 1, rows); o = unit(np.asarray(out, float)); order = np.r_[(np.arange(big) + .5) / max(big, 1) * count, g.permutation(count)]
    for i in range(count + big):
        fat = i < big; back = g.random() * (.5 if fat else 1); mx = mix * (.55 if fat else 1); w = (order[i] + (0 if fat else g.random())) / count * (len(K) - 1) + mx * noise1(u * 2.6 + 9.1 * i, seed + i) + .35 * mx * noise1(u * 8 + 5.3 * i, seed + 140 + i); w = np.clip(w, 0, len(K) - 1.001); j = w.astype(int); f = w - j; f = f * f * (3 - 2 * f); a = np.arange(rows); P = K[j, a] * (1 - f)[:, None] + K[j + 1, a] * f[:, None]
        P = P + o * (depth * (1 - 2 * back + .5 * noise1(u * 3 + 3.7 * i, seed + 280 + i)))[:, None]; q = r * (thick * g.uniform(.7, 1.35) if fat else float(np.clip(np.exp(g.normal(0, vary)), .35, 2.4))) * (1 + .20 * noise1(u * 9 + i, seed + 420 + i)); P = wander(P, .09 if fat else .07, seed + 560 + i, 1.1 if fat else .6); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = q * np.clip((s[-1] - s) / (tail * (2.2 if fat else g.uniform(.5, 1.6))), .08, 1) ** .7
        if fix is not None: P = fix(P, q)
        if fat: limb(m, P, q, seed + 700 + i, g, 11, 4, tone * g.uniform(.94, 1.08), .22, .4, .22, (.24, .46))
        else: put(m, P, q, seed + 700 + i, n + (q.max() > 1.5 * r) * 2, tone * g.uniform(.84, 1.10) * (1.04 - .22 * back), lump=.15, flute=.14)


# ---------- 贴着崖面冻住的蜡：一层圆肩膀底下一排长短不一的棱 ----------
def flowstone(m, skin, t0, t1, z0, z1, seed, g, rough, step=(.05, .07), wide=(.6, 1.5), long=(2.4, 5.4), gap=(1.9, 3.0), thick=.46, hang=.45, ends=0.0):
    """一层层淌下来冻住的蜡，整张皮。每一层是几个挨着的圆肩膀，肩膀上一粒粒小鼓包，从鼓包上往下拖出粗细长短不一的棱，搭在下一层肩膀上；有几根悬空挂出来。m：悬空的棱放哪；ends：上下两头参差几米。参数同 cascade：t0、t1 是左右边，rough 是石头自己鼓多少。返回 (点, 面, 深浅三列)。"""
    from scipy.ndimage import gaussian_filter, maximum_filter
    z = np.arange(z0, z1, -step[1]); a, b = float(np.min(t0(z))) - .3, float(np.max(t1(z))) + .3; t = np.arange(a, b, step[0]); T, Z = np.meshgrid(t, z); q = lambda u, v: np.stack([T / u, Z / v, 0 * T], -1); U = T + .035 * fbm(q(.9, 3.0), seed, 2) + .012 * fbm(q(.25, .9), seed + 1, 2); H = np.full(T.shape, .03) + .03 * fbm(q(.35, 2.2), seed + 2, 3); tips = []
    zt = z0 + .3
    while zt > z1 - .5:          # 一层
        lo, hi = float(np.interp(-zt, -z, t0(z))), float(np.interp(-zt, -z, t1(z))); c = lo + g.uniform(-.1, .35)
        while c < hi:
            W = g.uniform(*wide); L = g.uniform(*long); A_ = thick * g.uniform(.65, 1.15) * (W / wide[1]) ** .5; mid = c + W / 2; top = zt + g.normal(0, .42); s = (t > c - .3) & (t < c + W + .3); s = slice(*np.r_[np.nonzero(s)[0][[0, -1]], 0][:2]) if s.any() else slice(0, 0); u_, z_ = U[:, s], Z[:, s]
            x = (u_ - mid) / (W / 2); d = top - .30 * W * np.abs(x) ** 2.4 - z_; h = A_ * (1 - (1 - np.clip(d / (.60 * W), 0, 1)) ** 2) * np.clip(1 - np.abs(x) ** 3, 0, 1) * (1 - .80 * ss(.30 * W, .30 * W + 1.1, d)) * (1 - ss(L * .6, L * .9, d)); body_ = h
            n_ = max(3, int(W / g.uniform(.17, .26))); e = np.cumsum(np.exp(g.normal(0, .42, n_))); e = np.r_[0, e] / e[-1]
            for i in range(n_):          # 一粒圆头，底下拖一根棱，越往下越细
                w_ = (e[i + 1] - e[i]) * W * 1.25; ci = c + (e[i] + e[i + 1]) / 2 * W; xi = (ci - mid) / (W / 2); li = L * g.uniform(.35, 1.0) * (1 - .30 * abs(xi)); up = top - .30 * W * abs(xi) ** 2.4 - .55 * W * g.random() ** 1.4; v = (up - z_) / li; f = np.interp(np.clip((up - z_) / w_, 0, 9), [0, .55, 1.3, 9], [1, 1, .74, .74]) * (1 - .82 * np.clip(v, 0, 1) ** 1.2); y = (u_ - ci) / (w_ / 2 * f); ball = np.clip((up - z_) / (.75 * w_), 0, 1); r_ = np.sqrt(np.clip(1 - y * y, 0, 1)) * (1 - (1 - ball) ** 2) * w_ * .85 * f * (v < 1) * (v > 0); h = np.maximum(h, body_ + r_)
                hk = up - .30 * li
                if g.random() < hang and li > .8 and hk > z1 + .3 and float(t0(np.array([hk]))[0]) + .2 < ci < float(t1(np.array([hk]))[0]) - .2: tips.append((ci, hk, li * g.uniform(.75, 1.15), w_ * g.uniform(.24, .36), A_))
            H[:, s] = np.maximum(H[:, s], h); c += W * g.uniform(.72, .95)
        zt -= g.uniform(*gap)
    H = gaussian_filter(H, (.9, .6)); side = np.minimum(T - t0(z)[:, None], t1(z)[:, None] - T) + .30 * fbm(q(.5, 1.1), seed + 3, 3)
    if ends: w_ = ends * (.5 + 1.1 * fbm(q(.45, 9.0), seed + 4, 3)); side = np.minimum(side, .5 * np.minimum(z0 - Z - w_, Z - z1 - 1.6 * w_))          # 上下两头参差不齐地没进石头里，别像挂了块板
    B = rough(T, Z); B = gaussian_filter(maximum_filter(B, (int(.5 / step[1]), int(.5 / step[0]))), (.35 / step[1], .30 / step[0])); G = (H + B) * ss(-.1, .40, side) - .5 * ss(.12, -.2, side); P = skin(T, Z); N = unit(gaussian_filter(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)), (4, 6, 0))); N = N * np.sign(-N[..., 1].mean()); V = P + N * G[..., None]
    from scipy.interpolate import RegularGridInterpolator as RI
    I = RI((-z, t), G + .04, bounds_error=False, fill_value=None); J = RI((-z, t), np.concatenate([P, N], -1), bounds_error=False, fill_value=None)
    for i, (c, h, L, r_, A_) in enumerate(tips): k_ = J([(-h, c)])[0]; at = k_[:3] + k_[3:] * float(I([(-h, c)])[0]); icicle(m, at + A(0, 0, .12), L, r_, seed + 500 + i, 7, g.uniform(.9, 1.06))
    M_ = k.grid(V[::-1], (np.clip(.80 + .8 * (H - .10), .66, 1.14))[::-1].ravel()); X, F, C = M_.tris(); uv = np.stack([-Z[::-1] / GRAIN[0], U[::-1] / GRAIN[1]], -1).reshape(-1, 2); keep = (side[::-1].ravel()[F] > -.10).any(1); return X, F[keep], np.c_[C, uv]
