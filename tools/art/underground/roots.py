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
class Bundle(list):
    """只记下一根根怎么走、多粗，留着一起化开（fuse）。"""
    def take(s, P, R, seed, **q): s.append(dict(P=np.asarray(P, float), R=np.broadcast_to(np.asarray(R, float), (len(P),)).copy(), seed=seed, **q))
def put(m, P, R, seed, n=8, tone=1.0, **q): m.take(P, R, seed, **q) if isinstance(m, Bundle) else m.put(tube(P, R, seed, n, **q), None, tone)
def limb(m, P, R, seed, g, n=16, riders=4, tone=1.0, flute=.16, twist=.4, step=.2, thick=(.20, .42)):
    """一根粗的主根：身上盘着几条细的，时而鼓出来、时而陷进去，像拧过的老藤，不是一根光管子。"""
    P = np.asarray(P, float); R = np.broadcast_to(np.asarray(R, float), (len(P),)); put(m, P, R * .92, seed, n, tone, lump=.12, flute=flute, twist=twist); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(8, int(s[-1] / step))); C = np.stack([np.interp(e, s, P[:, i]) for i in range(3)], -1); Q = np.interp(e, s, R); _, E, U = frames(C)
    for i in range(riders): a = 2 * np.pi * (i + g.random()) / riders + g.choice([-1, 1]) * g.uniform(.15, .55) * e + 1.3 * noise1(e / 1.7 + 7 * i, seed + 300 + i); h = np.clip(.62 + .75 * noise1(e / 1.3 + 3 * i, seed + 330 + i), .12, 1.15); q = Q * g.uniform(*thick) * h; put(m, C + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (Q * .95 - q * .35)[:, None], q, seed + 360 + i, 7, tone * g.uniform(.92, 1.12), lump=.10, flute=.08)
def burning(V, hot):
    """每个点离火沟多近：沟里是 1，出了沟口很快淡掉。hot：fuse 记下来的 [(点, 半径, 多亮)]。"""
    from scipy.spatial import cKDTree
    P, R, S = (np.concatenate([q[i] for q in hot]) for i in range(3)); d, i = cKDTree(P).query(V, 4); return (S[i] * np.exp(-(np.maximum(d - .85 * R[i], 0) / (.35 * R[i] + .012)) ** 2)).max(1)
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
def crawl(m, skin, th, z0, z1, r, seed, g, n=7, step=.13, sway=.5, split=0, tip=True, out=0.0, spread=.9, tone=1.0, calm=None, sprout=0.0, way=None):
    """从 (方位 th, 高 z0) 顺着 skin(方位, 高)→点 往下爬到 z1；半径 r；split：半路分几回叉。sway：左右晃多少；calm：高过这里就几乎直着下，往下才散开；sprout：开头几成是从石缝里慢慢粗起来的（看得见头的时候用）；out：开头往外抬多少米，也可以是 高 → 抬多少；way：高 → 方位，照着它走，不自己晃。"""
    c = np.linspace(z0, z1, 90); q = 1.0 if calm is None else .18 + .82 * ss(calm + .9, calm - 1.8, c); a = way(c) if way else th + q * sway * (noise1(c * .55 + seed * 1.3, seed) - noise1(np.array([z0 * .55 + seed * 1.3]), seed)) + q * sway * .22 * (noise1(c * 1.7 + seed, seed + 5) - noise1(np.array([z0 * 1.7 + seed]), seed + 5)); Q = skin(a, c); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(6, int(s[-1] / step))); C, T = np.interp(e, s, c), np.interp(e, s, a); u = e / max(s[-1], 1e-6); q = r * (1 - .35 * u) * (np.clip((1 - u) / .22, .06, 1) ** .7 if tip else 1.0) * (np.clip(u / sprout, .15, 1) if sprout else 1.0); X = skin(T, C); d = 2e-2; N = unit(np.cross(skin(T + d, C) - X, skin(T, C + d) - X))
    for _ in range(5): N = unit(np.vstack([N[:1], (N[:-2] + 2 * N[1:-1] + N[2:]) / 4, N[-1:]]))          # 石头棱上朝向一跳一跳的，抹平了再往外抬，不然根会左右打折
    P = X + N * (q * .55 + (out(C) if callable(out) else out * (1 - u) ** .5))[:, None]
    for _ in range(2): P[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4          # 石头面上一跳一跳的棱，根不跟着折
    up = np.maximum(q * .40 + .022 - ((P - X) * N).sum(1), 0)          # 也别陷进石头里，断成一截截：两点当中要是有棱，两头一起抬高
    for w in (.25, .5, .75): Y = skin(T[:-1] * (1 - w) + T[1:] * w, C[:-1] * (1 - w) + C[1:] * w); M_ = unit(N[:-1] * (1 - w) + N[1:] * w); h = np.minimum(np.maximum(q[1:] * .40 + .022 - ((P[:-1] * (1 - w) + P[1:] * w - Y) * M_).sum(1), 0), .25); up[:-1] = np.maximum(up[:-1], h); up[1:] = np.maximum(up[1:], h)
    for _ in range(3): e_ = np.pad(np.maximum(np.maximum(up, np.r_[up[1:], up[-1]]), np.r_[up[0], up[:-1]]), 1, 'edge'); up = np.maximum(up, (e_[:-2] + 2 * e_[1:-1] + e_[2:]) / 4)          # 抬起来的地方前后带着一起抬，不出折
    P = P + N * up[:, None]
    put(m, P, q, seed, n, tone * g.uniform(.86, 1.08), lump=.10)
    for i in range(split): b = g.uniform(.25, .75); j = int(b * (len(C) - 1)); crawl(m, skin, T[j], C[j], C[j] - (C[j] - z1) * g.uniform(.55, 1.15), q[j] * g.uniform(.5, .75), seed * 7 + i + 1, g, max(5, n - 1), step, sway * spread * 1.6, max(0, split - 2), True, 0.0, spread, tone, calm)

def combed(m, skin, lane, count, z0, z1, r, seed, g, n=7, step=.16, weave=.9, over=.8, lift=0.0, split=1, spread=.5, tone=1.0, calm=None, vary=.22, sway=.25):
    """梳顺了的一大把：一根挨一根并着往下淌，要拐一起拐，偶尔搭到邻着的身上；越往下隔得越开，半路再分叉补上。lane(排在第几成 0..1, 多高) → 走到哪（skin 的头一个坐标）；z0()、z1()：这一根从多高到多高；weave：和邻着的互相穿插几个身位；over：一上一下错开几个半径；lift：开头那截往外支棱多少米，收成一个尖。"""
    for i in range(count):
        u = (i + .5 + g.uniform(-.3, .3)) / count; top, low, h = z0(), z1(), lift * g.uniform(.3, 1.2); way = lambda c: lane(u + weave / count * (noise1(c / 1.3 + 7.3 * i, seed + i) + .5 * noise1(c / .5 + 3.1 * i, seed + 900 + i)), c); up = lambda c: over * r * (1 + noise1(c / 1.1 + 5.7 * i, seed + 400 + i)) + h * ss(.9, 0, top - c) ** 1.6
        crawl(m, skin, None, top, low, r * float(np.clip(np.exp(g.normal(0, vary)), .5, 1.8)), seed + i, g, n, step, sway, split if split >= 1 else int(g.random() < split), True, up, spread, tone, calm, min(.5 / max(top - low, 1e-3), .5) if lift else 0.0, way)


# ---------- 几股拧在一起 ----------
def rope(m, P, wide, count, r, seed, g, n=7, turns=.35, flat=.6, loose=.35, step=None, tone=1.0, lift=0.0, vary=0.0, tail=0.0, head=0.0):
    """一束根顺着 P 走：每股在断面里绕着走、互相穿插。wide：束的半宽（数或逐点），flat：上下压扁几成，turns：每米绕几分之一圈，loose：乱多少，vary：粗细差多少（0 差不多粗，.6 几根粗的带一堆细的）；tail、head：收尾、开头那几米里各股长短不一地变细，看得见头的地方用。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; long = s[-1]; mm = max(8, int(long / (step or max(.10, r * 2.2)))); e = np.linspace(0, long, mm); C = np.stack([np.interp(e, s, P[:, i]) for i in range(3)], -1); W = np.interp(e, s, np.broadcast_to(np.asarray(wide, float), (len(P),))); T = unit(np.gradient(C, axis=0)); side = unit(np.cross(T, [0, 0, 1.0])); up = np.cross(side, T)
    if (np.abs(T[:, 2]) > .86).any(): _, side, up = frames(C); up = -up          # 有竖着走的一段：断面平着挪过去，不然会突然翻个身
    for i in range(count):
        a0 = 2 * np.pi * (i + g.random() * .7) / count; rho = math.sqrt(g.uniform(.12, 1)); a = a0 + turns * 2 * np.pi * e * g.choice([-1, 1], p=[.35, .65]) * g.uniform(.5, 1.3) + loose * 2.2 * noise1(e / 1.6 + i * 9.1, seed + i); q = np.clip(rho + loose * .8 * noise1(e / 1.1 + i * 5.3, seed + 50 + i), .05, 1.12); R = r * (float(np.clip(np.exp(g.normal(0, vary)), .35, 1.9)) if vary else g.uniform(.6, 1.35)) * (1 + .18 * noise1(e / .9 + i, seed + 90 + i)); X = C + side * (np.cos(a) * q * W)[:, None] + up * (np.sin(a) * q * W * flat + lift)[:, None]; w = 1.0
        for d, f in ((tail, e[-1] - e), (head, e)):
            if d: w = w * np.clip((f - d * .55 * g.random()) / (d * g.uniform(.4, 1)), 0, 1) ** .6
        j = np.nonzero(w > 0)[0] if tail or head else np.arange(len(e)); j = np.arange(max(j[0] - 1, 0), min(j[-1] + 2, len(e)));          # 两头各多带一圈细到头的，不然断口是平的
        put(m, X[j], np.broadcast_to(np.maximum(R * w, r * .05), (len(e),))[j], seed + 200 + i, n, tone * g.uniform(.84, 1.10) * (.86 + .14 * np.sin(a).mean()))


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


# ---------- 贴着崖面冻住的蜡瀑布 ----------
def cascade(wall, rough, domes, trails, seed, tris, cell=.045, deep=1.9, sheet=.8, mid=None, aprons=(), bury=.08, blur=0, strand=.19, gap=None, proud=.16):
    """一层层淌下来冻住的蜡，连成一整片：每一坨是个圆肩膀，肩膀上淌下几股，越来越细，化进下一坨里；背后贴着石头还有一层薄的。
    先在格子里把球、一股股的蜡化到一起（kit.melt），再蒙一层面。wall：rock.Wall；rough(沿墙几米, 高)：石头自己往外鼓多少；domes：[(沿墙几米, 顶多高, 多宽, 淌到多低)]；trails：[(沿墙几米, 从多高, 到多低, 多粗)]，单独贴着石头淌下去的细流；sheet：多宽的一坨背后才有那层薄的；mid：拿墙上多高的那一圈当底，不写就用当中的一坨；aprons：另外再铺几片薄的，写法和 domes 一样；bury：陷进石头里多深的才不要（石头减过面、边上收过，会比 rough 浅一点）；blur：蒙面以前抹匀几格，小疙瘩、小豁口就没了；strand：肩膀上隔几米淌下一股；gap：两股当中的缝、窟窿最深几米，再深的填上，不然看进去是一个个黑洞；proud：一坨坨往外探出多少，几成宽。
    返回 (点, 三角, 深浅和纹路)、front(沿墙几米, 高)：蜡面在哪，离它几米放灯用。"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    g = k.rng(seed); Q = np.array(domes, float); t = np.arange(Q[:, 0].min() - 1.0, Q[:, 0].max() + 1.0, cell); z = np.arange(min(Q[:, 3].min(), min(x[2] for x in trails)) - .3, Q[:, 1].max() + .4, cell); near, far = face(wall, 0.0), face(wall, 1.0); mid = float(np.median(Q[:, 1])) if mid is None else mid; R0 = near(t, 0 * t + mid); N0 = far(t, 0 * t + mid) - R0
    T, Z = np.meshgrid(t, z, indexing='ij'); lean = ((near(T, Z) - R0[:, None]) * N0[:, None]).sum(-1).astype(np.float32); hard = np.asarray(rough(T, Z), np.float32); calm = gaussian_filter(hard, 5); hug = np.maximum(calm, gaussian_filter(hard, 1.5)); o = np.arange(-.75, deep, cell); D = np.full((len(t), len(o), len(z)), 9.0, np.float32); O = o[None, :, None] + lean[:, None]          # O：离竖直的基准面几米，直直往下挂的东西在里头是直的
    ix = lambda a, x, r: slice(max(0, int(np.searchsorted(a, x - r))), int(np.searchsorted(a, x + r)) + 1); at = lambda F, a, b: float(F[min(len(t) - 1, max(0, int((a - t[0]) / cell))), min(len(z) - 1, max(0, int((b - z[0]) / cell)))])
    def ball(a, c, h, r, s=(1, 1, 1), m=.1):
        A_ = ix(t, a, r * s[0] + m + .1), slice(None), ix(z, h, r * s[2] + m + .1); q = np.sqrt(((t[A_[0], None, None] - a) / s[0]) ** 2 + ((O[A_[0]][:, :, A_[2]] - c) / s[1]) ** 2 + ((z[None, None, A_[2]] - h) / s[2]) ** 2); k.melt(D, A_, ((q - r) * min(s)).astype(np.float32), m)
    def rod(a, c, h, low, r, i, thin=.45, m=.10):          # 一股：从 h 直着淌到 low，梢头收尖
        B = ix(z, (h + low) / 2, (h - low) / 2); e = z[B]; f = np.clip((h - e) / (h - low), 0, 1); q = r * (1 - .30 * ss(.0, .6, f)) * np.clip((1 - f) / thin, 0, 1) ** .8 * (1 + .10 * noise1(e / .34 + i, seed + i)) * np.sqrt(np.clip(1 - np.clip(1 - (h - e) / (1.3 * r), 0, 1) ** 2, 0, 1)) - .004; w = .035 * ss(0, 1.2, h - e); x, y = a + w * noise1(e / 1.3 + i, seed + i + 5), c + w * noise1(e / 1.3 + 7.0 * i, seed + i + 6); A_ = ix(t, a, r + m + .12), slice(None), B
        k.melt(D, A_, (np.hypot(t[A_[0], None, None] - x, O[A_[0]][:, :, B] - y) - q).astype(np.float32), m)
    def trail(a, h, low, r, i):          # 一道贴着石头淌的细流
        B = ix(z, (h + low) / 2, (h - low) / 2); e = z[B]; x = a + .10 * noise1(e / 1.9 + i, seed + i) + .025 * noise1(e / .45 + i, seed + i + 1); y = gaussian_filter(map_coordinates(hug, [(x - t[0]) / cell, (e - z[0]) / cell], order=1, mode='nearest'), 3) + .06; f = (h - e) / (h - low); q = r * (1 + .35 * noise1(e / .5 + i, seed + i + 2)) * np.clip((1 - f) / .3, 0, 1) ** .6 * np.clip((h - e) / (4 * r) + .12, 0, 1) ** .7 - .004; A_ = ix(t, a, r + .45), slice(None), B; k.melt(D, A_, ((np.hypot(t[A_[0], None, None] - x, (o[None, :, None] - y) * 1.3) - q) * .8).astype(np.float32), .10)
    for i, (a, top, W, low) in enumerate([q for q in Q if q[2] > sheet] + list(aprons)): s = ix(t, a, .75 * W), slice(None), ix(z, (top + low) / 2, (top - low) / 2); u = np.abs(t[s[0], None] - a - .12 * W * noise1(z[None, s[2]] / .8 + i, seed + i)) / (.46 * W * (.35 + .65 * ss(low, low + .7 * (top - low), z[None, s[2]]))); skin = calm[s[0]][:, s[2]] + .24 - .30 * u ** 2 - .55 * (1 - ss(low, low + .55 * (top - low), z[None, s[2]])) - .55 * ss(top - 1.0 * W, top - .35 * W, z[None, s[2]]) - 2 * ss(1.15, 1.45, u); k.melt(D, s, ((o[None, :, None] - skin[:, None]) * .8).astype(np.float32), .12)          # 贴着石头的那层薄蜡
    for i, (a, top, W, low) in enumerate(Q):
        c = at(lean, a, top - .5 * W) + max(at(hard, a + e * W, top - .5 * W) for e in (-.3, 0, .3)) + proud * W; h = top - .42 * W; ball(a, c, h, .39 * W, (1, .95, 1.05), .12)
        for j in range(5 + int(5 * W)): b = g.uniform(-1.4, 1.4); r = W * g.uniform(.11, .21); v = g.uniform(.0, 1.1); q = .46 * W - .75 * r; ball(a + q * math.sin(b) * math.cos(v), c + q * math.cos(b) * math.cos(v), h + q * math.sin(v), r, (1, 1, g.uniform(1.0, 1.5)), .5 * r)          # 肩膀上几个小鼓包
        n = max(4, round(W / strand)); B = np.linspace(-1.5, 1.5, n) + g.normal(0, .10, n)
        for j, b in enumerate(B): r = W / n * g.uniform(.55, 1.05); rod(a + (.50 * W - .7 * r) * math.sin(b), c + (.48 * W - .7 * r) * math.cos(b), h + g.uniform(-.05, .22) * W, top - (top - low) * (g.uniform(.62, 1.0) - .22 * abs(math.sin(b))), r, 100 * i + j, g.uniform(.35, .65), .10)
        for j in range(int(11 * W)): b = g.uniform(-1.5, 1.5); r = g.uniform(.028, .06); rod(a + (.49 * W + .3 * r) * math.sin(b), c + (.47 * W + .3 * r) * math.cos(b), h - g.uniform(.0, .3) * W, h - .3 * W - (h - low) * g.uniform(.15, .75), r, 100 * i + 50 + j, .8, .05)          # 粗的上头再淌几道细的
        for j in range(1 + int(1.6 * W)): q = g.uniform(.05, .10); trail(a + g.uniform(-.4, .4) * W, top - .6 * W, low - g.uniform(-.6, 1.0), q, 100 * i + 80 + j)
    for i, (a, h, low, q) in enumerate(trails): trail(a, h, low, q, 9000 + i)
    if gap:          # 靠边的地方不填，免得填出一块方的
        from scipy.ndimage import binary_fill_holes, distance_transform_edt, grey_closing
        f = np.where(D < 0, o[None, :, None], -9).max(1); q = np.ogrid[-1:1:9j, -1:1:15j]; whole = binary_fill_holes(f > -9); c = grey_closing(f, footprint=q[0] ** 2 + q[1] ** 2 < 1.1); c = gaussian_filter(np.where(whole, c, 0), 1.5) / np.maximum(gaussian_filter(whole.astype(float), 1.5), .1) - gap - 1.2 * (1 - np.clip(distance_transform_edt(whole) / 9, 0, 1)); D = np.minimum(D, np.where(whole[:, None], (o[None, :, None] - c[:, None]) * .8, 9).astype(np.float32))
    TT, ZZ = t[:, None, None], z[None, None]; G = np.stack(np.broadcast_arrays(TT / .10, O / .10, ZZ / 1.1), -1); D -= .011 * fbm(G, seed, 2) + .016 * fbm(G * [.25, .25, .9], seed + 1, 2); D = gaussian_filter(np.minimum(D, .3), blur) if blur else D; V, F = k.nets(D); X = V * cell + [t[0], o[0], z[0]]; s_ = lambda B, P: map_coordinates(B, P.T, order=1, mode='nearest'); bare = X[:, 1] < s_(hard, V[:, [0, 2]]) - bury; F = F[~bare[F].all(1)]; soft = gaussian_filter(D, 2.6)
    X, F, _ = k.slim(X, F[:, ::-1], tris, agg=3); I = (X - [t[0], o[0], z[0]]) / cell; tone = np.clip(1 + .34 * s_(soft, I) / (2.6 * cell), .70, 1.10); out = X[:, 1] + s_(lean, I[:, [0, 2]]); W = np.stack([np.interp(X[:, 0], t, R0[:, i]) + np.interp(X[:, 0], t, N0[:, i]) * out for i in (0, 1)] + [X[:, 2]], -1)
    def front(a, h, off=.35): q = D[int((a - t[0]) / cell), :, int((h - z[0]) / cell)] < 0; i = int((a - t[0]) / cell); c = o[np.nonzero(q)[0].max()] if q.any() else at(hard, a, h); return A(*(R0[i, :2] + N0[i, :2] * (c + at(lean, a, h) + off)), h)
    return (W, F, np.c_[tone, -X[:, 2] / GRAIN[0], (X[:, 0] + .8 * X[:, 1]) / GRAIN[1]]), front


# ---------- 几根粗根化到一起 ----------
def _skin(P, R, seed, X, lump=.09, flute=.06, twist=0.0, ring=0.0, flat=None):
    """X 每一点离这根管子的面几米（里头是负的）、在第几米、绕到哪儿。鼓包、筋、皱和 tube 一样。"""
    from scipy.spatial import cKDTree
    T, E, U = frames(P); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; w = max(R.max(), .012); i = cKDTree(P).query(X)[1]; h = np.gradient(s)[i] * .5; t = np.clip(((X - P[i]) * T[i]).sum(1), -h, h); q = X - P[i] - T[i] * t[:, None]; m = 1.0
    if flat is not None: f = flat[i]; q = q / f[:, [0, 0, 1]]; m = f.min(1)
    e = s[i] + t; a = np.arctan2((q * U[i]).sum(1), (q * E[i]).sum(1)) - twist * e; c, d = np.cos(a), np.sin(a); f = fbm(np.stack([c * 1.7, d * 1.7, e / (w * 9)], -1) + seed * 3.7, seed, 3) if flute else 0; g = fbm(np.stack([e / (w * 5), c * .5, 0 * e + seed], -1), seed + 1, 2); r = np.interp(e, s, R) * (1 + lump * g + flute * f + (ring * (.65 * noise1(e / .105 + seed + .8 * d, seed) + .5 * noise1(e / .24 + .6 * c, seed + 3)) if ring else 0)); return (np.linalg.norm(q, axis=1) - r) * m, e, a
def fuse(tubes, lo=None, hi=None, cell=.036, soft=.10, legs=(), blobs=(), tris=None, eye=None, cuts=(), hot=None, blur=.65, rub=5):
    """一把粗根在格子里化到一起再蒙一层面：挨着的地方圆圆地连过去，像淌在一块冻住的蜡，不是一根根硬插进去的管子；埋在里头的面也没有了。
    tubes：[dict(P 中心线, R 半径, seed, k 化开几米, 和 tube 一样的 lump…)]；legs：[[(x, y, z, 半径)…]] 垂下来的一股股；blobs：[(x, y, z, 半长, 半宽, 厚, 转多少)] 摊在地上的；tris：减到多少个三角；
    blur、rub：蒙面前后抹几下，根和根当中的缝要利就抹少一点；
    cuts：从 eye 看出去的一条条缝 [(方向, 半宽几弧度, 多亮)…]，沿着它在蜡面上开一道沟，沟在哪记进 hot [(点, 半径, 多亮)]，配光的时候让沟里有火。返回 (点, 三角, 深浅和纹路)。"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    if lo is None: a = np.vstack([np.vstack([q['P'] - q['R'][:, None], q['P'] + q['R'][:, None]]) for q in tubes]); lo, hi = a.min(0) - 3 * cell, a.max(0) + 3 * cell
    lo = np.asarray(lo, float); n = np.ceil((np.asarray(hi, float) - lo) / cell).astype(int); D = np.full(n, 9.0, np.float32); who = np.full(n, -1, np.int16); B = 8; nb = -(-n // B); mid = np.stack(np.meshgrid(*[(np.arange(m) + .5) * B * cell for m in nb], indexing='ij'), -1).reshape(-1, 3) + lo; box = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3); fit = []
    from scipy.spatial import cKDTree
    for j, q in enumerate(tubes):          # 只算离这根近的那些小块
        q = dict(q); m = q.pop('k', soft); P, R = np.asarray(q.pop('P'), float), np.asarray(q.pop('R'), float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; e = np.linspace(0, s[-1], max(len(P), int(s[-1] / .03))); f = q.pop('flat', None); f = None if f is None else np.stack([np.interp(e, s, f[:, i]) for i in (0, 1)], -1); P, R = np.stack([np.interp(e, s, P[:, i]) for i in range(3)], -1), np.interp(e, s, R); fit.append((P, R, q, f)); d, i = cKDTree(P).query(mid); I = np.argwhere((d - R[i] * (1.4 if f is None else 2.0) < B * cell * .87 + m).reshape(nb)); I = (I[:, None] * B + box).reshape(-1, 3); I = I[(I < n).all(1)]; at = tuple(I.T); d = _skin(P, R, X=lo + I * cell, flat=f, **q)[0]; o = D[at]; h = np.clip(m - np.abs(o - d), 0, None) / m; near = d < o; w = who[at]; w[near] = j; who[at] = w; D[at] = np.minimum(o, d) - h * h * m * .25
    ax = [lo[i] + np.arange(n[i]) * cell for i in range(3)]; ix = lambda i, c, r: slice(max(0, int((c - r - lo[i]) / cell)), max(1, int((c + r - lo[i]) / cell) + 2)); G = lambda s: [ax[0][s[0], None, None], ax[1][None, s[1], None], ax[2][None, None, s[2]]]
    for L in legs:
        for a, b in zip(L[:-1], L[1:]): a, b = np.array(a, float), np.array(b, float); r = max(a[3], b[3]) + .10; s = tuple(ix(i, (a[i] + b[i]) / 2, abs(a[i] - b[i]) / 2 + r) for i in range(3)); X = G(s); v = b[:3] - a[:3]; t = np.clip(sum((X[i] - a[i]) * v[i] for i in range(3)) / (v @ v), 0, 1); k.melt(D, s, (np.sqrt(sum((X[i] - a[i] - t * v[i]) ** 2 for i in range(3))) - a[3] - (b[3] - a[3]) * t).astype(np.float32), .07)
    for x, y, z, long, wide, tall, turn in blobs: r = 1.4 * max(long, wide) + .1; s = ix(0, x, r), ix(1, y, r), ix(2, z, 2 * tall + .1); X = G(s); u, v = (X[0] - x) * math.cos(turn) + (X[1] - y) * math.sin(turn), (X[1] - y) * math.cos(turn) - (X[0] - x) * math.sin(turn); rag = 1 + .30 * fbm(np.stack(np.broadcast_arrays(X[0] * 6, X[1] * 6, 0 * X[0] + x), -1), 7, 3); k.melt(D, s, ((np.sqrt((u / long) ** 2 + (v / wide) ** 2 * rag + ((X[2] - z) / tall) ** 2) - 1) * tall * .9).astype(np.float32), .05)
    D = np.clip(D, -.25, .25)
    for d, w, s in cuts:
        a = np.r_[0, np.cumsum(np.linalg.norm(np.diff(d, axis=0), axis=1))]; e = np.linspace(0, a[-1], max(2, int(a[-1] * 7 / cell * 1.6))); d = np.stack([np.interp(e, a, d[:, i]) for i in range(3)], -1); w, s = np.interp(e, a, w), np.interp(e, a, s); t = np.arange(3.0, 14.0, cell * .6); Q = (eye + d[:, None] * t[None, :, None] - lo) / cell; v = map_coordinates(D, Q.reshape(-1, 3).T, order=1, mode='constant', cval=.25).reshape(len(d), -1); ok = (v < 0).any(1); j = (v < 0).argmax(1); P = eye + d * t[j][:, None]; r_ = w * t[j] * (1 + .45 * noise1(e * 7 / .11, 77 + len(hot)))
        for q, m in zip(P[ok], r_[ok]): b = tuple(ix(i, q[i], m + .04) for i in range(3)); X = G(b); c = m - np.sqrt(sum((X[i] - q[i]) ** 2 for i in range(3))); o = D[b]; h = np.clip(.02 - np.abs(o - c), 0, None) / .02; D[b] = np.maximum(o, c) + h * h * .005
        hot.append((P[ok], r_[ok], s[ok]))
    D = gaussian_filter(D, blur); V, F = k.nets(D)
    from scipy.sparse import coo_matrix, diags
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); M_ = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(V),) * 2).tocsr(); M_ = diags(1 / np.maximum(np.asarray(M_.sum(1)).ravel(), 1)) @ M_
    for h in (.55, -.57) * rub: V = V + h * (M_ @ V - V)          # 格子留下的一齿一齿的边抹平，不缩水
    if tris and len(F) > tris: V, F, _ = k.slim(V, F, tris, agg=7)
    X = lo + V * cell; at = tuple(np.clip(np.round(V).astype(int), 0, n - 1).T); w = who[at]; far = w < 0; w[far] = 0 if far.all() else w[~far][cKDTree(X[~far]).query(X[far])[1]] if far.any() else 0; f = w[F]; id_ = np.where((f[:, 0] == f[:, 1]) | (f[:, 0] == f[:, 2]), f[:, 0], f[:, 1]); key = F.astype(np.int64) * len(tubes) + id_[:, None]; u, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1, 3); v_, j_ = u // len(tubes), u % len(tubes); S, a = np.zeros(len(u)), np.zeros(len(u))
    for j in np.unique(j_): q = j_ == j; P, R, o, fl = fit[j]; _, S[q], a[q] = _skin(P, R, X=X[v_[q]], flat=fl, **o)
    ang = a[inv]; turn = np.round((ang - ang[:, :1]) / (2 * np.pi)).astype(np.int64); ks = inv * 8 + turn + 3; u2, i2 = np.unique(ks, return_inverse=True); c, t = u2 // 8, u2 % 8 - 3; lap = np.array([max(1, round(2 * np.pi * float(np.median(x[1])) / GRAIN[1])) for x in fit]); sd = np.array([x[2]['seed'] for x in fit]); j = j_[c]; tone = np.clip(1 + .30 * map_coordinates(gaussian_filter(D, 2.4), V[v_[c]].T, order=1, mode='nearest') / (2.4 * cell), .72, 1.08); return X[v_[c]], i2.reshape(-1, 3), np.c_[tone, S[c] / GRAIN[0] + sd[j] * .37, (a[c] - 2 * np.pi * t) / (2 * np.pi) * lap[j] + sd[j] * .61]


def riders(T, C, W, s, n, thick, g, seed, eye, k_=.022, turn=1.75, flat=None):
    """粗根身上盘着的几股：挨着排在朝镜头的那大半圈，顺着主根并着走、慢慢互相绞；两头沉进主根里去，不露尖。记进 T，跟主根一起化开（fuse）。C、W、s：主根的中心线、半径、第几米；thick：(几股粗的, 粗的多粗, 细的多粗)；eye：从哪边看；flat：主根压扁了，盘着的跟着扁。"""
    f = np.ones((len(s), 3)) if flat is None else flat[:, [0, 0, 1]]
    _, E, U = frames(C); e = s - s[0]; v = eye - C; to = np.unwrap(np.arctan2((v * U).sum(1), (v * E).sum(1))); order = g.permutation(n)
    for j in range(n): big_ = order[j] < thick[0]; a = .12 * e + to + turn * (2 * (j + g.uniform(.2, .8)) / n - 1) + .60 * noise1(s / 2.2 + 7 * j, 7000 + seed + j) + g.uniform(-.06, .06) * e; h = np.clip(.85 + .45 * noise1(s / 1.6 + 3 * j, 7300 + seed + j), .35, 1.15); q = W * g.uniform(*thick[1 if big_ else 2]) * h; sink = 1 - .45 * (1 - ss(0, .9, np.minimum(e, e[-1] - e + .4))); T.append(dict(P=C + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * ((W * 1.02 - q) * sink)[:, None] * f, R=q * f.min(1) ** .5, seed=7600 + seed + j, lump=.10, flute=.05, twist=.2, ring=.02 if big_ else 0, k=k_))


def threads(m, P, R, n, seed, g, eye, thick=(.15, .34), skip=2):
    """粗根面上贴着的细丝：跟着它走、慢慢绕，时而沉进去、时而浮出来。不化到一起，单独的五面细管子，便宜。"""
    P, R = np.asarray(P, float)[::skip], np.asarray(R, float)[::skip]
    if len(P) < 5: return
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; _, E, U = frames(P); v = eye - P; to = np.unwrap(np.arctan2((v * U).sum(1), (v * E).sum(1))); end = ss(0, .7, np.minimum(s, s[-1] - s))
    for j in range(n): a = to + 1.8 * (2 * (j + g.random()) / n - 1) + g.uniform(-.30, .30) * s + .8 * noise1(s / 1.4 + 7 * j, seed + j); q = np.clip(R * g.uniform(*thick), .014, .05) * (1 + .25 * noise1(s / .5 + j, seed + 20 + j)); h = R * (1.0 + .13 * noise1(s / .9 + 3 * j, seed + 40 + j)) - q * .25; put(m, P + (E * np.cos(a)[:, None] + U * np.sin(a)[:, None]) * (h * (.6 + .4 * end))[:, None], q * (.3 + .7 * end), seed + 60 + j, 5, g.uniform(.90, 1.10), lump=.10, flute=.0)


# ---------- 台阶上化开的蜡 ----------
def pool(blobs, legs, bodies, ground, lo, hi, seed, tris, cell=.022):
    """一滩滩的蜡、从沿口翻下去的一股股、粗根脚下洇开的一圈，全化到一起，再蒙一层面。
    blobs：[(x, y, z, 半长, 半宽, 厚, 转多少弧度, 这一级的前沿在路上第几米)]；legs：[((x, y, z, 半径), …)] 一串点连成的一股；bodies：[(点, 半径)] 粗根，蜡贴着它往上爬一点；ground(x, y) → (脚下多高, 路上第几米)。"""
    from scipy.ndimage import gaussian_filter, map_coordinates
    g = k.rng(seed); x, y, z = (np.arange(a, b, cell) for a, b in zip(lo, hi)); D = np.full((len(x), len(y), len(z)), 9.0, np.float32); X, Y = np.meshgrid(x, y, indexing='ij'); floor, along = ground(X, Y); ix = lambda a, c, r: slice(max(0, int(np.searchsorted(a, c - r))), max(1, int(np.searchsorted(a, c + r)) + 1)); rag = fbm(np.stack([X * 7, Y * 7, 0 * X], -1), seed, 3) + .5 * fbm(np.stack([X * 19, Y * 19, 0 * X], -1), seed + 1, 2)
    def cell_(a, r): return ix(x, a[0], r[0]), ix(y, a[1], r[1]), ix(z, a[2], r[2])
    for a, b, h, long, wide, thick, turn, front in blobs:          # 一滩是一大片加边上几个小的，边不齐
        for j in range(6): t = g.uniform(0, 2 * np.pi); q = 0 if j == 0 else g.uniform(.45, .95); m = 1.0 if j == 0 else g.uniform(.28, .55); u, v = q * long * math.cos(t), q * wide * math.sin(t); c = a + u * math.cos(turn) - v * math.sin(turn), b + u * math.sin(turn) + v * math.cos(turn); L, W, H = long * m, max(wide * m, .05), thick * (1 if j == 0 else g.uniform(.7, 1.25)); s = cell_((*c, h), (1.5 * max(L, W) + .05, 1.5 * max(L, W) + .05, 2.2 * H + .05)); dx, dy = x[s[0], None] - c[0], y[None, s[1]] - c[1]; e = np.hypot((dx * math.cos(turn) + dy * math.sin(turn)) / L, (dy * math.cos(turn) - dx * math.sin(turn)) / W) * (1 + .30 * rag[s[0], s[1]]); d = (np.sqrt(e[..., None] ** 2 + ((z[None, None, s[2]] - h) / H) ** 2) - 1) * H * .9; k.melt(D, s, np.maximum(d, (front - .035 - along[s[0], s[1]])[..., None]).astype(np.float32), .022)
    for leg in legs:
        for p, q in zip(leg[:-1], leg[1:]): p, q = np.array(p, float), np.array(q, float); r = max(p[3], q[3]) + .07; s = cell_((p[:3] + q[:3]) / 2, np.abs(p[:3] - q[:3]) / 2 + r); G = [x[s[0], None, None], y[None, s[1], None], z[None, None, s[2]]]; v = q[:3] - p[:3]; t = np.clip(sum((G[i] - p[i]) * v[i] for i in range(3)) / (v @ v), 0, 1); k.melt(D, s, (np.sqrt(sum((G[i] - p[i] - t * v[i]) ** 2 for i in range(3))) - p[3] - (q[3] - p[3]) * t).astype(np.float32), .035)
    B = np.full_like(D, 9.0)
    for P, R in bodies:
        for p, r in zip(P, R):
            if (p + r > lo).all() and (p - r < hi).all(): s = cell_(p, (r + .16,) * 3); B[s] = np.minimum(B[s], np.sqrt((x[s[0], None, None] - p[0]) ** 2 + (y[None, s[1], None] - p[1]) ** 2 + (z[None, None, s[2]] - p[2]) ** 2) - r)
    k.melt(D, (slice(None),) * 3, B, .11); D += .0035 * rag[..., None]; V, F = k.nets(D); at = lambda A_, Q: map_coordinates(A_, Q.T, order=1, mode='nearest'); W = V * cell + [x[0], y[0], z[0]]; bare = (W[:, 2] < at(floor, V[:, :2]) - .012) | (at(B, V) < .006); F = F[~bare[F].all(1)]; W, F, _ = k.slim(W, F, tris, agg=3); I = (W - [x[0], y[0], z[0]]) / cell
    return W, F, np.c_[np.clip(1 + .30 * at(gaussian_filter(D, 2.4), I) / (2.4 * cell), .72, 1.08), W[:, 0] / GRAIN[0], (W[:, 1] + W[:, 2]) / GRAIN[1]]
