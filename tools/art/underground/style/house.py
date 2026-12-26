"""西南吊脚楼的零件：瓦顶、木架、墙、花格窗、灯笼、箱笼、石阶、铺路石。都按游戏里跑得动的面数直接搭，不做高模。
坐标：X 顺着街，Y 往里头，Z 朝上，米。每个零件是 (点, 面, 属性)；属性三列：深浅、自己多亮、苔。
形的规矩和蜡壳一样：一片压一片。瓦一垄压一垄，每垄的下沿厚一点、翘一点，头顶的光在那儿收成一道线；屋顶大、陡、沉，两头挑起来，底下的腿细。"""
import math, numpy as np
import kit as k
from kit import fbm, ss, unit
A = lambda *a: np.array(a, float)


# ---------- 攒东西 ----------
def tone(V, c=1.0, e=0.0, m=0.0): return np.stack([np.broadcast_to(np.asarray(q, float), (len(V),)) for q in (c, e, m)], 1)
def right(V, F):
    """一整块封口的东西：面都朝外。"""
    T = V[F] - V.mean(0); return F if np.einsum('ij,ij->', T[:, 0], np.cross(T[:, 1], T[:, 2])) > 0 else F[:, ::-1]
def face(X, to, c=1.0, e=0.0, m=0.0):
    """一片格子面，正面朝 to。c、e、m 可以给一格一格的数。"""
    X = np.asarray(X, float); V, F, _ = k.grid(X).tris(); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]).sum(0); q = [np.asarray(w, float).reshape(-1) if np.ndim(w) else w for w in (c, e, m)]; return V, F if n @ A(*to) > 0 else F[:, ::-1], tone(V, *q)
def solid(m, c=1.0, moss=0.0): V, F, K = m.tris(); return V, F, tone(V, K * c, 0, moss)
def join(L):
    L = [q for q in L if len(q[1])]; n = np.r_[0, np.cumsum([len(q[0]) for q in L])]; return np.vstack([q[0] for q in L]), np.vstack([np.asarray(q[1], np.int64) + a for q, a in zip(L, n)]), np.vstack([q[2] for q in L])
class Set:
    """一场的东西：名字 → 一堆零件。名字用“样子_哪一栋”，样子就是材质。"""
    def __init__(s): s.D = {}
    def put(s, name, part, xf=None, c=1.0):
        V, F, C = part; W = xf(V) if xf is not None else V
        if c != 1.0: C = C * [c, 1, 1]
        s.D.setdefault(name, []).append((W, F, C)); return s
    def parts(s): return {n: join(L) for n, L in s.D.items()}


# ---------- 条子：柱、枋、撑、栏杆 ----------
def rect(w, h, e=.012): w, h = w / 2, h / 2; e = min(e, w * .6, h * .6); return A((w, -h + e), (w, h - e), (w - e, h), (-w + e, h), (-w, h - e), (-w, -h + e), (-w + e, -h), (w - e, -h))
def bare(part, to=(0, 0, -1), lim=.55):
    """朝某个方向的面谁也看不见（石板的底、木板的背），去掉。"""
    V, F, C = part; n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; F = F[n @ A(*to) < lim]; u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(-1, 3), C[u]
def slab(w, h): w, h = w / 2, h / 2; return A((w, -h), (w, h), (-w, h), (-w, -h))
def disc(r, n=9): a = np.arange(n) * 2 * np.pi / n; return np.c_[r * np.cos(a), r * np.sin(a)]
def loft(P, S, up=(0, 0, 1), size=1.0, c=1.0, moss=0.0):
    """顺着一条线把截面 S 拉过去，两头封上。size：每一站放大几倍。"""
    P, S = np.asarray(P, float), np.asarray(S, float); m, n = len(P), len(S); t = unit(np.gradient(P, axis=0)); r = unit(np.cross(t, A(*up))); u = np.cross(r, t); z = np.broadcast_to(np.asarray(size, float).reshape(-1, 1, 1) if np.ndim(size) else np.full((1, 1, 1), float(size)), (m, 1, 1)); V = (P[:, None] + (r[:, None] * S[None, :, :1] + u[:, None] * S[None, :, 1:]) * z).reshape(-1, 3); i, j = np.arange(m - 1)[:, None], np.arange(n)[None]; q = (j + 1) % n; Q = np.stack([i * n + j, i * n + q, (i + 1) * n + q, (i + 1) * n + j], -1).reshape(-1, 4); f = np.arange(1, n - 1); F = np.vstack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]], np.c_[0 * f, f + 1, f], np.c_[0 * f, f, f + 1] + (m - 1) * n]); return V, right(V, F), tone(V, np.repeat(np.broadcast_to(np.asarray(c, float), (m,)), n) if np.ndim(c) else c, 0, moss)
def bar(a, b, w, h, up=(0, 0, 1), e=.012, c=1.0): return loft([a, b], rect(w, h, e) if e else slab(w, h), up, 1.0, c)
def post(x, y, z0, z1, r=.105, n=9, g=None, c=1.0):
    """一根柱子：不是车出来的，粗细、歪正都差一点。"""
    d = g.normal(0, .012, 2) if g is not None else A(0, 0); z = np.linspace(z0, z1, 4 if n > 6 else 2); u = (z - z0) / max(z1 - z0, 1e-6); return loft(np.c_[x + d[0] * u + (g.normal(0, .004, len(z)) if g is not None else 0), y + d[1] * u, z], disc(r, n), (0, 1, 0), 1.06 - .12 * u, c)


# ---------- 瓦顶 ----------
def _tiles(x, rib):
    """瓦垄：盖瓦是半圆的一条，底瓦是平的沟。返回 (盖瓦鼓多高 0..1, 离沟心多远 0..1, 第几垄)。"""
    p = x / rib; i = np.floor(p); f = p - i; return np.sqrt(np.clip(1 - ((f - .5) / .28) ** 2, 0, 1)), np.minimum(f, 1 - f) * 2, i.astype(int)
def roof(w, front, back, rise, seed=1, flick=.75, rib=.29, course=.40, level=2, sag=.16, single=False, lip=.050, horn=True, fine=1.0):
    """一座悬山顶。w：连两头挑出来的多宽；front、back：脊到前后檐各多远；rise：脊比檐高多少；flick：檐角挑多高。原点在脊正下方、前檐中间那么高。
    single：只有朝街的一坡（披檐）。level：2 近的，一垄垄瓦都是真的（fine：从檐口往上只做几成，再往上镜头看不见，留一片面挡光）；1 中间的，瓦垄粗一点；0 远的，只留一垄压一垄的横道。返回 {材质: 零件}。"""
    g = k.rng(seed); W = w / 2; steep = math.hypot(front, rise); rib, course = (rib, course) if level == 2 else (.46, .56)
    def surf(x, t, s):
        e = np.abs(x) / W; d = front if s < 0 else back; low = 0 if s < 0 else (back - front) * rise / front * .5; return s * d * t * (1 + .05 * e ** 4), (rise + low * 0) * (1 - t) * (1 - .30 * t) - (0 if single else sag * (1 - e ** 2) * (1 - t)) + flick * np.clip((e - .42) / .58, 0, 1) ** 2.3 * t ** 1.5 + (0 if single else .30 * flick * e ** 5 * (1 - t)) - low * t
    nr = max(2, round(w / rib)); rb = w / nr; cut = {2: (0, .20, .32, .5, .68, .80), 1: (0, .26, .5, .74), 0: (0,)}[level]; cols = np.r_[np.ravel(np.arange(nr)[:, None] + np.array(cut)), nr] * rb if level else np.linspace(0, w, 13); out = {}
    up_, off, rid = _tiles(cols, rb); up_ = up_ * (level > 0); X = cols - W; J = g.normal(0, .010, (40, nr + 1)); slip = (g.random((40, nr + 1)) < .035) * g.uniform(.05, .16, (40, nr + 1)); tn = 1 + g.normal(0, .16, (40, nr + 1)); n_ = lambda s: A(0, s * rise / steep, front / steep)
    tiles = []
    if not single: X_ = np.linspace(-W, W, 13); tiles.append(face(np.stack([np.stack([X_, *surf(X_, t, 1)], -1) for t in (0, .5, 1)]), n_(1), .8))          # 后坡镜头看不见，一片面，挡光用
    for s in (-1,):
        nc = max(2, round(steep / course)); rows, shade = [], []; j0 = min(int(round(nc * (1 - fine))), nc - 1)
        if j0: X_ = np.linspace(-W, W, 13); tiles.append(face(np.stack([np.stack([X_, *surf(X_, t, s)], -1) for t in np.linspace(0, j0 / nc, 3)]), n_(s), .8))
        for j in range(j0, nc):
            a, b = j / nc, (j + 1) / nc; bump = lip * (1.0 if s < 0 else .6)
            for t, h in ((a, 0.0), ((a + b) / 2, .55 * bump), (b - .004, bump)) if level else ((a, 0.0), (b - .004, bump * 1.3)):
                tt = np.clip(t + (slip[j, rid] * course / steep if h else 0), 0, 1.0); y, z = surf(X, tt, s); q = h + J[j, rid] * (level > 0) + up_ * .078; N = n_(s); rows.append(np.stack([X, y + N[1] * q, z + N[2] * q], -1)); shade.append(tn[j, rid] * (.62 + .5 * h / bump) * (.72 + .28 * np.where(up_ > 0, 1, .4 + .6 * off) if level else 1))
        y, z = surf(X, 1.0, s); q = bump; N = n_(s)
        if level:          # 檐口：盖瓦头是圆的，底瓦头往下垂一个尖
            low = .050 + .095 * np.clip(1 - off / .42, 0, 1) + .035 * up_; rows.append(np.stack([X, y + N[1] * q - .0 * s, z + N[2] * q + up_ * .078 - low - up_ * .078], -1)); shade.append(np.full(len(X), .95)); rows.append(np.stack([X, y - s * .05, z - low * .6], -1)); shade.append(np.full(len(X), .5))
        else: rows.append(np.stack([X, y, z - .12], -1)); shade.append(np.full(len(X), .7))
        tiles.append(face(np.stack(rows), n_(s), np.stack(shade)))
        Y = [surf(X[::4] if level else X, t, s) for t in (1.0, .72, .42, .05)]; X_ = X[::4] if level else X; under = [face(np.stack([np.stack([X_, y, z - (.075 if i == 0 else .10)], -1) for i, (y, z) in enumerate(Y)]), (0, -.3, -1), .8)]
        if not single: X_ = np.linspace(-W, W, 13); under.append(face(np.stack([np.stack([X_, *(np.array(surf(X_, t, 1)) - [[0], [.10]])], -1) for t in (.02, .35, .7, 1)]), (0, -.5, -1), .8))          # 后坡的底：从前头、从山墙边上看得见
        out['檐底'] = join(under)
        if level:
            L = []
            for x in np.arange(-W + .16, W - .1, .30 if level == 2 else .55): y, z = surf(np.full(3, x), np.array([.40, .72, .985]), s); L.append(loft(np.c_[np.full(3, x), y, z - .155], slab(.075, .115), (0, 0, 1), 1.0, .9 + .2 * g.random()))
            y, z = surf(X[::4], np.full(len(X[::4]), .955), s); L.append(loft(np.c_[X[::4], y, z - .10], slab(.05, .10), (0, 0, 1))); out['椽'] = join(L)
    out['瓦'] = join(tiles)
    if single: return out
    x = np.linspace(-W, W, 15 if level == 2 else 9 if level else 5); y, z = surf(x, 0 * x, -1); P = np.c_[x, 0 * x, z + .13]; L = []
    if horn:          # 脊两头接着往外、往上挑出去，收成一个尖
        u = np.linspace(.12, 1, 6 if level == 2 else 4); e = .62 + .06 * w; tip = np.c_[W + e * u, 0 * u, P[-1, 2] + (.10 * u + .62 * u ** 2.2) * e]; P = np.vstack([(tip * [-1, 1, 1])[::-1], P, tip]); size = np.r_[(1 - .80 * u)[::-1], np.ones(len(x)), 1 - .80 * u]
    else: size = 1.0
    L.append(loft(P, rect(.20, .36, .03) if level else slab(.24, .34), (0, 0, 1), size, 1.05))
    if level == 2: L += [loft(np.c_[P[:, :2], P[:, 2] + .19 * np.broadcast_to(size, len(P))], rect(.27, .055, .01), (0, 0, 1), size, 1.15), loft(np.c_[P[:, :2], P[:, 2] - .10 * np.broadcast_to(size, len(P))], rect(.30, .05, .01), (0, 0, 1), size, .9)]          # 脊上下两道线脚
    out['脊'] = join(L); L = []
    for sx in (-1, 1):          # 两头的博风板，跟着坡走
        for s in (-1, 1): t = np.linspace(0, 1, 7 if level == 2 else 4); y, z = surf(np.full(len(t), sx * (W - .03)), t, s); L.append(loft(np.c_[np.full(len(t), sx * (W - .04)), y, z - .13], rect(.055, .28, .012) if level == 2 else slab(.07, .28), (0, 0, 1), 1.0, .95))
    out['博风'] = join(L); return out


# ---------- 墙 ----------
def clay(L, h, g, seed, dark=1.0, cell=.17):
    """一块竹编夹泥墙：糊得不平，底下返潮，一道道雨痕，有几处泥掉了露出底下的竹编（纹里带）。"""
    nx, nz = max(3, round(L / cell) + 1), max(3, round(h / cell) + 1); x, z = np.meshgrid(np.linspace(0, L, nx), np.linspace(0, h, nz)); P = np.stack([x, 0 * x + seed, z], -1); d = .016 * fbm(P * 1.3, seed, 3); damp = ss(.75, .0, z + .30 * fbm(P * [1.6, 1, .8], seed + 1, 3)); run = ss(.10, .55, fbm(P * [5.0, 1, .5], seed + 2, 2)) * ss(0, .9, z / h); c = (1 + .16 * fbm(P * 1.1, seed + 3, 3) - .50 * damp - .20 * run) * dark; return face(np.stack([x, d, z], -1), (0, -1, 0), c, 0, .55 * damp ** 2)
def planks(L, h, g, wide=.20, dark=1.0, level=2):
    """竖着排的木板：宽窄、高低、深浅都差一点，板缝是黑的。"""
    if level < 2: return face([[[0, 0, 0], [L, 0, 0]], [[0, 0, h], [L, 0, h]]], (0, -1, 0), dark)
    n = max(2, round(L / wide)); q = np.r_[0, np.cumsum(g.uniform(.75, 1.25, n))]; q = q / q[-1] * L; L_ = []
    for a, b in zip(q, q[1:]): d = g.uniform(-.010, .010); a, b, e = a + .004, b - .004, .009; X = A((a, d + .05), (a, d + e), (a + e, d), (b - e, d), (b, d + e), (b, d + .05)); L_.append(face(np.stack([np.c_[X, np.full(6, z)] for z in (0, h)]), (0, -1, 0), dark * (1 + g.normal(0, .14))))          # 只要正面、两道倒角和板缝里的两侧
    return join(L_)
def lattice(w, h, g, glow=0.0, at=(.5, .35), wide=.55, torn=0.0, level=2, step=.095):
    """花格窗：一圈窗框，竖棂密、横枨三道一组，后头蒙一张纸。glow：屋里点着灯，纸有多亮；at：灯在窗的哪儿。返回 (木头, 纸)。原点左下角，外头朝 -Y。"""
    L = []; f = .055; r = lambda a, b, u, v, d=0.0: L.append(bar(a, b, u, v, (0, 1, 0), .006 if level == 2 else 0))
    for x in (f / 2, w - f / 2): r((x, 0, 0), (x, 0, h), f, .085)
    for z in (f / 2, h - f / 2): r((0, 0, z), (w, 0, z), f, .085)
    n = max(3, round((w - 2 * f) / (step if level == 2 else .16))); xs = np.linspace(f, w - f, n + 1)[1:-1]; [L.append(bar((x, .012, f), (x, .012, h - f), .022, .030, (0, 1, 0), 0)) for x in xs]
    if level == 2:
        for z0 in (.20, .50, .80): [L.append(bar((f, .004, h * z0 + dz), (w - f, .004, h * z0 + dz), .022, .026, (0, 1, 0), 0)) for dz in ((-.055, 0, .055) if h > .8 else (0,))]
    else: [L.append(bar((f, .004, h * z0), (w - f, .004, h * z0), .035, .03, (0, 1, 0), 0)) for z0 in (.33, .67)]
    a, b = (9, 9) if level == 2 else (4, 4); x, z = np.meshgrid(np.linspace(0, w, a), np.linspace(0, h, b)); far = np.hypot((x / w - at[0]) * w, (z / h - at[1]) * h * .85); e = glow * (.20 + .80 * np.exp(-(far / wide) ** 1.5)); return join(L), face(np.stack([x, 0 * x + .045, z], -1), (0, -1, 0), .9, e)


# ---------- 挂的、放的 ----------
def lantern(g, r=.165, h=.40, drop=.30, n=14):
    """没点的白纸灯笼：一圈圈竹篾撑出浅浅的棱，上下两个黑木圈，一根绳。原点是挂钩。返回 (纸, 木)。"""
    m = 13; u = np.linspace(0, 1, m); prof = r * (np.sin(np.pi * (.12 + .76 * u)) ** .62) * np.where(np.arange(m) % 2, .955, 1.0); a = np.linspace(0, 2 * np.pi, n + 1); z = -drop - h * (1 - u); X = np.stack([prof[:, None] * np.cos(a), prof[:, None] * np.sin(a), np.repeat(z[:, None], n + 1, 1)], -1); V, F, C = face(X, (0, 0, 0), np.repeat(np.where(np.arange(m) % 2, .86, 1.0)[:, None], n + 1, 1)); F = F if ((np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * (V[F].mean(1) * [1, 1, 0])).sum() > 0) else F[:, ::-1]
    ring = lambda z0, r0, d: solid(k.lathe([(r0, z0), (r0 * 1.06, z0 + d * .3), (r0 * 1.06, z0 + d * .7), (r0, z0 + d)], n)); return (V, F, C), join([ring(-drop - .012, prof[-1] * 1.02, .04), ring(-drop - h - .028, prof[0] * 1.02, .04), loft([(0, 0, 0), (0, 0, -drop + .03)], slab(.012, .012), (0, 1, 0))])
def trunk(g, w=.80, d=.50, h=.46):
    """竹编箱笼：鼓一点的盖，四角木包边，正面交叉贴着两道白封条，盖上长了苔。返回 (竹编, 木, 封条)。原点底面正中。"""
    body = k.block((-w / 2, -d / 2, 0), (w / 2, d / 2, h * .70), .03); x = np.linspace(-w / 2 - .015, w / 2 + .015, 9); y = np.linspace(-d / 2 - .015, d / 2 + .015, 5); X, Y = np.meshgrid(x, y); z = h * .70 + .012 + .13 * np.clip(1 - (2 * X / w) ** 4, 0, 1) ** .5 * np.clip(1 - (2 * Y / d) ** 4, 0, 1) ** .5; moss = np.clip(.35 + .9 * fbm(np.stack([X, Y, 0 * X], -1) * 4 + g.random() * 50, 7, 3), 0, 1); lid = [face(np.stack([X, Y, z], -1), (0, 0, 1), 1.0, 0, moss), solid(k.block((-w / 2 - .018, -d / 2 - .018, h * .60), (w / 2 + .018, d / 2 + .018, h * .70 + .02), .012), .8)]
    wood = [bar((sx * w * .5, sy * d * .5, 0), (sx * w * .5, sy * d * .5, h * .66), .05, .05, (0, 1, 0)) for sx in (-1, 1) for sy in (-1, 1)] + [bar((-w / 2, -d / 2 - .012, z), (w / 2, -d / 2 - .012, z), .03, .05) for z in (.05, h * .36)]
    seal = [face([[[-s * (w * .40), -d / 2 - .045, .06], [-s * (w * .40) + s * .07, -d / 2 - .045, .045]], [[0 - s * .035, -d / 2 - .050, h * .36], [s * .035, -d / 2 - .050, h * .35]], [[s * w * .36, -d / 2 - .040, h * .68], [s * (w * .36 + .07), -d / 2 - .040, h * .665]]], (0, -1, 0), 1.0) for s in (-1, 1)]; seal.append(face([[[-.045, -d / 2 - .055, h * .58], [.045, -d / 2 - .055, h * .58]], [[-.045, -d / 2 - .035, h * .80], [.045, -d / 2 - .035, h * .80]], [[-.045, -d / 2 + .13, h * .985], [.045, -d / 2 + .13, h * .985]]], (0, -.7, .7), .95)); return join([solid(body, .95)] + lid), join(wood), join(seal)
def cloth(w, h, g, seed, folds=5, deep=.05):
    """一幅晾着的布：从竿子上垂下来，褶子越往下越深，下沿不齐。原点左上角。"""
    n, m = max(12, int(folds * 6)), 9; u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m)); ph = 2 * np.pi * folds * (u + .05 * fbm(np.stack([u * 2, 0 * u, v], -1), seed, 2)); y = deep * (.35 + .9 * v) * np.sin(ph) + .05 * fbm(np.stack([u * 2, v * 2, 0 * u], -1), seed + 1, 2); z = -h * v * (1 + .05 * fbm(np.stack([u * 3, 0 * u, 0 * u], -1), seed + 2, 2)); x = w * u + .03 * np.cos(ph) * v; X = np.stack([x, y, z], -1); return join([face(X, (0, -1, 0), 1.0), face(X + [0, .008, 0], (0, 1, 0), 1.0)])


# ---------- 石头 ----------
def flags(x0, x1, y0, y1, seed, z=lambda x, y: 0 * x, size=(.55, .95), long=(.75, 1.7), gap=.020, thick=.10, rough=.010):
    """铺路石：一行行顺着街，长短错开，每块歪一点点，沿上磨圆了。"""
    g = k.rng(seed); L = []; y = y0
    while y < y1 - .1:
        d = min(g.uniform(*size), y1 - y); d = y1 - y if y1 - y - d < .25 else d; x = x0 - g.uniform(0, long[0])
        while x < x1:
            a = g.uniform(*long); lo, hi = max(x, x0), min(x + a, x1); x += a
            if hi - lo < .12: continue
            cx, cy = (lo + hi) / 2, y + d / 2; tx, ty = g.normal(0, .005, 2); h = float(z(np.array(cx), np.array(cy))) + g.normal(0, rough); V, F, C = solid(k.block((lo + gap / 2, y + gap / 2, -thick), (hi - gap / 2, y + d - gap / 2, 0), .022), 1 + g.normal(0, .13)); V = V + np.c_[0 * V[:, :2], h + (V[:, 0] - cx) * tx + (V[:, 1] - cy) * ty]; L.append(bare((V, F, C)))
        y += d
    return join(L)
def rubble(L, h, g, d=.35, size=.34, c=1.0):
    """垒起来的石墙：一层层大小不一的块石，外头不平。原点左下角，外头朝 -Y。"""
    out = []; z = 0.0
    while z < h - .06:
        t = min(size * g.uniform(.7, 1.2), h - z); t = h - z if h - z - t < .12 else t; x = 0.0
        while x < L - .02:
            a = min(size * g.uniform(1.0, 2.4), L - x); a = L - x if L - x - a < .15 else a; q = g.uniform(-.035, .035); out.append(bare(solid(k.block((x + .008, q, z + .006), (x + a - .008, d, z + t - .006), .030), c * (1 + g.normal(0, .15)), .35 * g.random() ** 3), (0, 1, 0))); x += a
        z += t
    return join(out)
def stairs(P, w, rise, run, g, c=1.0):
    """顺着 P（脚底中线，第一点最低）一级级往上的石阶，每级一整条石板，前沿磨圆。w：多宽。返回零件。"""
    P = np.asarray(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1))]; n = int(s[-1] / run); L = []
    for i in range(n):
        q = lambda a: A(np.interp(a, s, P[:, 0]), np.interp(a, s, P[:, 1])); a, b = q(i * run), q((i + 1) * run); t = unit(b - a); r = A(-t[1], t[0]); m = k.block((-w / 2 + g.normal(0, .03), 0, -.30), (w / 2 + g.normal(0, .03), run + .10, 0), .028); V, F, C = solid(m, c * (1 + g.normal(0, .12))); V = np.c_[a[0] - r[0] * V[:, 0] + t[0] * V[:, 1], a[1] - r[1] * V[:, 0] + t[1] * V[:, 1], V[:, 2] + P[0, 2] + (i + 1) * rise + g.normal(0, .006) + V[:, 0] * g.normal(0, .004)]; L.append(bare((V, right(V, F), C)))
    return join(L)
