"""人走的路：石板、浅台阶、栏杆、烛台、檐口、石柱、平台、石拱门和门里往上的楼梯、开头出来的那个小门洞。
都按 (走到第几米, 往湖那边偏多少, 比路面高多少) 摆，最后由 plan.at 弯到路上。
用法：walk.py      存 WORK/路.npz 和 WORK/烛.npy（每朵火苗的位置，打灯用）"""
import math, sys, numpy as np
import plan as p
import kit as k
from kit import M, block, fbm, ss, unit
from plan import A
EDGE = 1.04                                   # 石板铺到离中线多远，再往外是路缘和栏杆
OPEN = (57.6, 66.6)                           # 外侧栏杆在这一段断开，通到平台
# 烛台：(第几米, 哪边)，1 = 湖这边。位置是从图上一朵朵火苗量的
CANDLES = [(4.0, 1), (7.0, 1), (9.9, 1), (14.0, -1), (18.0, 1), (23.0, 1), (24.0, -1), (28.7, 1), (32.6, 1), (33.6, -1), (40.6, -1), (41.6, 1), (47.6, -1), (49.7, 1), (52.8, -1), (57.0, -1), (58.4, 1), (66.8, 1), (67.4, -1), (73.4, 1), (81.9, 1), (81.9, -1), (87.9, 1), (87.7, -1), (92.5, 1), (92.8, -1), (97.0, 1), (101.4, -1), (102.4, 1), (108.7, 1), (112.0, -1), (113.2, 1), (117.0, 1)]
PIERS = [(20.0, 1), (36.8, 1), (45.4, 1), (62.6, 1), (77.6, 1), (84.8, -1), (95.0, 1), (104.8, 1), (106.0, 1), (97.4, -1), (110.6, 1), (106.4, -1), (115.0, 1)]          # 粗一点的方墩
PILLARS = [(92.6, -.55), (100.8, -.5), (109.6, -.35), (118.0, -.2)]          # 桥柱：(第几米, 偏湖那边多少)
WAY = lambda V: p.at(V[:, 0], V[:, 1], V[:, 2])          # (走, 偏, 高) → 世界
FIRES = []


# ---------- 小件 ----------
def sweep(prof, s, closed=False, jog=None):
    """断面 (偏, 高) 沿着路拉过去。s：每个断面在第几米；jog(s) 给每个断面再加一点 (偏, 高)。"""
    prof = np.asarray(prof, float); prof = np.vstack([prof, prof[:1]]) if closed else prof; V = np.zeros((len(s), len(prof), 3)); V[..., 0] = np.asarray(s)[:, None]; V[..., 1:] = prof
    if jog is not None: V[..., 1:] += jog
    return k.grid(V)
def turn(g, V, F, C, want):
    """按 want（每个面该朝哪边）把面翻正。"""
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); b = (n * want).sum(1) < 0; F = F.copy(); F[b] = F[b][:, ::-1]; return F


def stone(q, top, g, gap=.007, e=.026, deep=.07):
    """一块石板：俯视的轮廓 q（逆时针），四周让出缝，顶面倒边，微微翘一点。返回 M，坐标和 q 一样。"""
    q = np.asarray(q, float); n = len(q); c = q.mean(0); r = q - c; L = np.linalg.norm(r, axis=1, keepdims=True); a = c + r * (1 - (gap + g.random() * .006) / L); b = c + r * (1 - (gap + e * (1 + g.random((n, 1)) * .8)) / L); t = g.normal(0, .010, 2); up = top + g.normal(0, .006); z = lambda P: up + (P - c) @ t; V = np.vstack([np.c_[b, z(b)], np.c_[a, z(a) - e * .7], np.c_[a, np.full(n, top - deep)]]); i = np.arange(n); j = (i + 1) % n; tone = np.clip(1 + g.normal(0, .17), .58, 1.4); m = M()
    m.add(V, np.vstack([np.stack([i + n, j + n, j, i], 1), np.stack([i + 2 * n, j + 2 * n, j + n, i + n], 1)]), tone); m.T.append(np.stack([np.zeros(n - 2, int), np.arange(1, n - 1), np.arange(2, n)], 1) + 0); return m


# ---------- 石板 ----------
def paving(g, s0, s1):
    """一排排横着铺的石板，每排几块，宽窄不一，缝歪一点。台阶那段每级单独铺，前沿一条长石。"""
    out = M(); lines = []; s = s0
    def row(a, b, up, n=None, ea=.045, eb=.045):
        w = np.clip(np.exp(g.normal(0, .34, n or int(g.integers(3, 6)))), .5, 1.9); x = -EDGE + np.r_[0, np.cumsum(w / w.sum())] * 2 * EDGE; x2 = x + np.r_[0, g.normal(0, .035, len(x) - 2), 0]; wob = lambda v, x, e: e * k.noise1(x / .55 + v * 7.3, 41); sa, sb = wob(a, x, ea), wob(b, x2, eb)          # 前后两排共用一条缝，歪得一样，不会咧开
        for i in range(len(x) - 1): q = [(a + sa[i], x[i]), (b + sb[i], x2[i]), (b + sb[i + 1], x2[i + 1]), (a + sa[i + 1], x[i + 1])]; out.put(stone(np.array(q), up, g))
    while s < s1 - .2:
        on = p.STAIR[0] <= s < p.STAIR[1] - .1
        if on:          # 一级：前沿一条，后头铺满
            i = round((s - p.STAIR[0]) / p.TREAD); a = p.STAIR[0] + i * p.TREAD; b = a + p.TREAD; m = (a + b) / 2; base = float(p.ground(m)); up = lambda q: 0
            row(a + .02, b - .33, 0.0, None, .004, .01); row(b - .33, b - .005, .010, int(g.integers(2, 5)), .01, .006); s = b
        else: d = g.uniform(.46, .82); d = d if s + d < s1 - .3 and not (s < p.STAIR[0] < s + d + .3) else (min(s1, p.STAIR[0]) if s < p.STAIR[0] else s1) - s; row(s, s + d, 0.0); s += d
    V, F, C = out.tris(); lift = p.tread(np.clip(V[:, 0], 0, p.LONG)); V[:, 2] += lift; return V, F, C
def bed(s0, s1):
    """石板底下的灰缝；台阶那段连竖着的踢面一起。"""
    s = np.arange(s0, s1 + .01, .4); m = M().put(sweep([(EDGE + .05, -.022), (-EDGE - .05, -.022)], s)) if s1 <= p.STAIR[0] or s0 >= p.STAIR[1] else M(); n = round((p.STAIR[1] - p.STAIR[0]) / p.TREAD)
    if s0 < p.STAIR[1] and s1 > p.STAIR[0]:
        for i in range(n): a = p.STAIR[0] + i * p.TREAD; b = a + p.TREAD; h = p.tread(np.array([a + 1e-3, b - 1e-3])); nx = p.tread(b + 1e-3) if i < n - 1 else 0.0; m.add([(a, EDGE, h[0] - .022), (a, -EDGE, h[0] - .022), (b, -EDGE, h[1] - .022), (b, EDGE, h[1] - .022)], [[0, 1, 2, 3]], .8)
    return m


def risers(g):
    """台阶竖着的那面：一级几块石头，和踏面同一种料。"""
    m = M(); n = round((p.STAIR[1] - p.STAIR[0]) / p.TREAD)
    for i in range(n):
        b = p.STAIR[0] + (i + 1) * p.TREAD; top = p.tread(b - 1e-3) - .012; low = (p.tread(b + 1e-3) if i < n - 1 else 0.0) - .05; x = -EDGE + np.r_[0, np.cumsum(np.exp(g.normal(0, .3, 4)))]; x = -EDGE + (x - x[0]) / (x[-1] - x[0]) * 2 * EDGE
        for l, r in zip(x[:-1], x[1:]): o = g.normal(0, .004); m.add([(b - .004 + o, l + .006, top), (b - .004 + o, r - .006, top), (b - .004 + o, r - .006, low), (b - .004 + o, l + .006, low)], [[0, 1, 2, 3]], float(np.clip(1.05 + g.normal(0, .12), .75, 1.3)))
    V, F, C = m.tris(); return V, turn(None, V, F, C, A(1, 0, 0)), C


# ---------- 路缘、檐口、栏杆 ----------
KERB = [(EDGE, -.06), (EDGE, .085), (EDGE + .025, .11), (1.165, .115), (1.175, .235), (1.20, .26), (1.425, .26), (1.455, .23), (1.455, -.02)]          # 往外：路缘的亮边、栏杆的座
EAVE = [(1.455, -.02), (1.53, -.05), (1.59, -.10), (1.59, -.24), (1.51, -.30), (1.45, -.38), (1.45, -.56), (1.37, -.62), (1.31, -.80), (1.19, -.92), (.92, -1.0), (0, -1.05)]          # 檐口，一层层收到桥底
FLAME = np.array([(0, .02), (.075, .035), (.112, .10), (.108, .17), (.078, .235), (.036, .285), (0, .36), (-.036, .285), (-.078, .235), (-.108, .17), (-.112, .10), (-.075, .035)])          # 栏板上镂的烛焰
def spans(side):
    """这一边哪几段有栏杆。"""
    return [(0.0, p.LONG)] if side > 0 else [(0.0, OPEN[0]), (OPEN[1], p.LONG)]
def edge(g, side, s0, s1):
    """路缘和檐口：一块块石头接起来的，接缝处凹一道，有的石头往外错一点。"""
    b = [s0]
    while b[-1] < s1 - 2.0: b.append(b[-1] + g.uniform(1.0, 1.7))
    b[-1] = s1; s, j = [], []; prof = np.array(KERB + EAVE[1:]); n = len(prof); out = M()
    for a, c in zip(b[:-1], b[1:]):
        o = np.zeros((4, n, 2)); o[..., 0] = g.normal(0, .010); o[..., 1] = g.normal(0, .004); o[[0, 3], :, 0] -= .016; o[[0, 3], 1:7, 1] -= .012; cut = np.arange(n) > 8; o[:, cut, 0] += g.normal(0, .014); s += [a + .004, a + .03, c - .03, c - .004]; j.append(o)
        if g.random() < .16: q = g.integers(10, 13); j[-1][1:3, q:q + 2, 0] -= g.uniform(.03, .10)          # 磕掉一块檐口
    m = sweep(prof * [side, 1], np.array(s), jog=np.concatenate(j) * [side, 1]); V, F, C = m.tris(); k_ = np.tile(np.r_[.9, 1.22, 1.25, 1.2, np.full(n - 4, 1.0)], len(s)); F = F[:, ::-1] if side > 0 else F; return V, F, C * k_
_panel = {}
def panel(w):
    """一格栏板：两三朵镂空的烛焰，正反两面都有。坐标 (走, 厚, 高)，从 0 到 w。"""
    n = max(1, round((w - .06) / .30)); key = round(w, 2), n
    if key not in _panel:
        c = (np.arange(n) + .5) * w / n; H = [FLAME * [1.0, 1.12] + [x, .035] for x in c]; g = k.plate([(0, 0), (w, 0), (w, .475), (0, .475)], H, .085); V, F, _ = g.tris(); b = V.copy(); b[:, 1] = .085 - b[:, 1]; V2 = np.vstack([V, b]); F2 = np.vstack([F, F[:, ::-1] + len(V)]); q = np.abs(np.cross(V2[F2[:, 1]] - V2[F2[:, 0]], V2[F2[:, 2]] - V2[F2[:, 0]])[:, 1]) < 1e-9; q[:len(F)] = False; _panel[key] = V2 - [0, .0425, 0], F2[~q]
    return _panel[key]
def finial(g, kind):
    """望柱头：圆的、方的、烛焰的。"""
    if kind == 0: return k.lathe([(.055, 0), (.075, .02), (.05, .045), (.085, .08), (.10, .13), (.085, .18), (.04, .21), (0, .217)], 8, .39)
    if kind == 1: return block((-.10, -.10, .0), (.10, .10, .17), .03)
    return k.lathe([(.06, 0), (.08, .025), (.05, .05), (.09, .10), (.085, .155), (.045, .235), (0, .31)], 8, .39)
def post(g, big=False):
    if big: m = block((-.25, -.23, .22), (.25, .23, 1.02), .035); m.put(block((-.30, -.28, 1.0), (.30, .28, 1.12), .03)); return m.add([(-.27, -.25, 1.115), (.27, -.25, 1.115), (.27, .25, 1.115), (-.27, .25, 1.115), (0, 0, 1.24)], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])
    m = block((-.125, -.125, .22), (.125, .125, .86), .022); m.put(block((-.155, -.155, .845), (.155, .155, .905), .018)); return m.put(finial(g, int(g.integers(3))), lambda V: V + [0, 0, .90])
def rail(g, side, s0, s1, line=None):
    """一段栏杆。line：不沿着路、自己走的边（平台用），给 (s,偏,高)→世界 的函数。"""
    out = M(); stops = sorted([(s, 'c') for s, e in CANDLES if e == side and s0 < s < s1] + [(s, 'b') for s, e in PIERS if e == side and s0 < s < s1]) if line is None else []; b = [(s0 + .15, 'p')] + stops + [(s1 - .15, 'p')]; put = lambda m, s, c=1.0: out.put(m, lambda V: np.c_[V[:, 0] + s, V[:, 1] * side + 1.315 * side, V[:, 2]], c)
    for (a, ka), (c, kc) in zip(b[:-1], b[1:]):
        n = max(1, round((c - a) / 1.28)); q = np.linspace(a, c, n + 1)
        if ka == 'p' and a == b[0][0]: put(post(g), a)
        for i in range(n):
            l, r = q[i], q[i + 1]
            if i < n - 1: put(post(g), r + 0, np.clip(1 + g.normal(0, .08), .8, 1.2))
            la = .13 if i or ka == 'p' else .30; ra = .13 if i < n - 1 or kc == 'p' else .30; w = r - l - la - ra
            if w < .25: continue
            broke = g.random()
            if broke > .055: put(block((0, -.088, .725), (w, .088, .85), .022), l + la, np.clip(1.06 + g.normal(0, .07), .85, 1.25))          # 扶手
            if broke > .11 or broke < .03: V, F = panel(w); out.put(M().add(V + [0, 0, .255], F, np.clip(.80 + g.normal(0, .08), .6, 1.0)), lambda V: np.c_[V[:, 0] + l + la, V[:, 1] + 1.315 * side, V[:, 2]])          # 花板，偶尔缺一格
        if kc == 'b': put(post(g, True), c)
        elif kc == 'p' and c == b[-1][0]: put(post(g), c)
    return out


# ---------- 烛台 ----------
def torch(g):
    """石墩、铁冠、半截蜡烛、火苗。返回 {材质: M}，脚在原点。"""
    s = block((-.21, -.21, -.62), (.21, .21, .60), .03); s.put(block((-.26, -.26, .10), (.26, .26, .26), .025)); s.put(block((-.27, -.27, .56), (.27, .27, .68), .03)); s.put(k.lathe([(.16, .68), (.13, .74), (.19, .82), (.20, .85), (0, .85)], 8, .39))
    i = k.lathe([(.205, .86), (.225, .87), (.225, .905), (.205, .915), (.19, .905), (.19, .87)], 12, caps=False)
    for a in np.arange(5) * 2 * math.pi / 5 + g.random() * .4: c, z = math.cos(a), math.sin(a); t = g.uniform(.34, .50); i.put(k.lathe([(.026, 0), (.030, t * .4), (.019, t * .75), (0, t)], 4), lambda V, c=c, z=z: np.c_[V[:, 0] + c * (.20 + .22 * V[:, 2]), V[:, 1] + z * (.20 + .22 * V[:, 2]), V[:, 2] + .88])          # 五根往外张的爪
    h = g.uniform(.12, .30); w = k.lathe([(.098, .85), (.102, .87), (.078, .90), (.070, .85 + h * .7), (.076, .85 + h), (.055, .862 + h), (0, .85 + h - .012)], 9); w.put(k.lathe([(.024, 0), (.028, .05), (.018, h * .7), (0, h * .75)], 5), lambda V: V + [.066, .02, .87]); f = k.lathe([(0, 0), (.020, .018), (.036, .06), (.036, .10), (.022, .17), (.008, .235), (0, .27)], 7); return dict(石=s, 铁=i, 蜡=w, 火=f), .875 + h


def pillar(g, s, side, seed):
    """桥柱：三根石柱并成一束，柱头一层层放大托住桥。"""
    top = p.at(s, side, -1.02); T = p.along(s); N = A(-T[1], T[0]); X = lambda V: np.c_[top[:2] + V[:, :1] * T + V[:, 1:2] * N, V[:, 2]]; m = M(); z1 = top[2]
    for q, (x, y, r) in enumerate([(-.58, -.16, .66), (.55, -.26, .60), (.05, .52, .66)]):
        n = 10; a = np.arange(n) * 2 * math.pi / n + g.random() * 6; rr = r * (1 + .10 * np.cos(a * 5 + q) + g.normal(0, .05, n)); z = np.r_[-2.0, np.sort(np.linspace(-1.2, z1 - 1.35, 22) + g.uniform(-.25, .25, 22)), z1 - 1.3]; w = (1.18 - .18 * ss(-2, 5, z)) * (1 + .035 * k.noise1(z / 1.6, seed + q)); V = np.stack([x + (rr * np.cos(a))[None] * w[:, None], y + (rr * np.sin(a))[None] * w[:, None], np.repeat(z[:, None], n, 1)], -1); V[..., :2] += (.05 * np.stack([fbm(V / A(.8, .8, 1.6), seed + q, 3), fbm(V / A(.8, .8, 1.6) + 9, seed + q, 3)], -1)); V = np.concatenate([V, V[:, :1]], 1); m.put(k.grid(V), X)
    for lo, hi, h0, h1 in ((1.32, 1.12, -1.46, -1.16), (1.22, 1.02, -1.18, -.98), (1.50, 1.26, -1.0, -.55), (1.72, 1.40, -.56, .06)): m.put(block((-lo, -hi, h0), (lo, hi, h1), .06), lambda V: X(V + [0, 0, z1]))
    return m


# ---------- 平台 ----------
def cells(poly, size, seed, relax=3):
    """把一块多边形切成大小差不多的碎块（泰森多边形）。返回一串轮廓，逆时针。"""
    from scipy.spatial import Voronoi
    g = k.rng(seed); poly = np.asarray(poly, float); lo, hi = poly.min(0) - size * 2, poly.max(0) + size * 2; n = ((hi - lo) / size).astype(int); P = lo + (np.stack(np.meshgrid(*[np.arange(q) for q in n]), -1).reshape(-1, 2) + .5 + g.uniform(-.36, .36, (n[0] * n[1], 2))) * size; V = Voronoi(P); out = []
    for i in range(len(P)):
        r = V.regions[V.point_region[i]]
        if -1 in r or len(r) < 3: continue
        q = V.vertices[r]; c = q.mean(0); q = q[np.argsort(np.arctan2(*(q - c).T[::-1]))]; q = clip(q, poly)
        if len(q) >= 3 and area(q) > .06 * size * size: out.append(tidy(q, .09 * size))
    return out
def area(q): x, y = q.T; return .5 * float(x @ np.roll(y, -1) - y @ np.roll(x, -1))
def tidy(q, e):
    """挨得太近的角并掉。"""
    keep = [q[0]]; [keep.append(v) for v in q[1:] if np.linalg.norm(v - keep[-1]) > e]; return np.array(keep if len(keep) < 4 or np.linalg.norm(keep[0] - keep[-1]) > e else keep[:-1])
def beyond(q, a, n):
    """只留下 q 在过 a 点、朝 n 那一边的部分。"""
    d = (q - a) @ n; o = []
    for i in range(len(q)):
        j = (i + 1) % len(q)
        if d[i] >= 0: o.append(q[i])
        if d[i] * d[j] < 0: o.append(q[i] + (q[j] - q[i]) * d[i] / (d[i] - d[j]))
    return np.array(o) if len(o) > 2 else np.zeros((0, 2))
def clip(q, poly):
    """用凸一点的边把 q 裁到 poly 里（poly 逆时针；有凹角的地方裁得偏多一点，看不出来）。"""
    from scipy.spatial import ConvexHull
    for a, b in zip(poly, np.roll(poly, -1, 0)):
        n = A(-(b - a)[1], (b - a)[0]); d = (q - a) @ n
        if (d >= 0).all(): continue
        o = []
        for i in range(len(q)):
            j = (i + 1) % len(q)
            if d[i] >= 0: o.append(q[i])
            if d[i] * d[j] < 0: o.append(q[i] + (q[j] - q[i]) * d[i] / (d[i] - d[j]))
        q = np.array(o)
        if len(q) < 3: return np.zeros((0, 2))
    return q
def terrace(g):
    """接着石拱门的平台：碎石板地面、前沿的栏杆和檐口。返回 {材质: [(V,F,C)]}。"""
    P = p.TERRACE; hull = P[:-2]; out = dict(地=[], 石=[])
    m = M()
    for q in cells(hull, .74, 5):
        s = p._S[np.argmin(np.hypot(p._C[:, None, 0] - q[:, 0], p._C[:, None, 1] - q[:, 1]).min(1))]; o = p.at(s)[:2]; T = p.along(s); n = A(T[1], -T[0])
        if OPEN[0] - 1 < s < OPEN[1] + 1.5: q = beyond(q, o + n * (EDGE + .004), n)          # 路自己铺过的地方不再铺，齐着路边切
        if len(q) > 2 and area(q) > .012: m.put(stone(tidy(q, .05), 0.0, g, e=.025), lambda V: V + [0, 0, p.FLOOR])
    out['地'].append(m.tris()); q = np.vstack([hull, hull.mean(0)]); n = len(hull); out['缝'] = [(np.c_[q, np.full(n + 1, p.FLOOR - .04)], np.stack([np.arange(n), (np.arange(n) + 1) % n, np.full(n, n)], 1), np.full(n + 1, .8))]
    E = P[[1, 2, 3, 4]] ; E = np.vstack([P[0] + (P[1] - P[0]) * .3, E]); r = M()          # 前沿：从拱门左脚绕到桥头
    for i in range(len(E) - 1):
        a, b = E[i], E[i + 1]; L = float(np.linalg.norm(b - a)); T = (b - a) / L; N = A(T[1], -T[0]); f = lambda V, a=a, T=T, N=N: np.c_[a + V[:, :1] * T + V[:, 1:2] * N, V[:, 2] + p.FLOOR]          # 往外是 +y
        o = 1.315; s = np.unique(np.r_[np.arange(0, L, 1.3), L]); s = np.unique(np.r_[s, s[1:-1] + .03]); pr = np.array(KERB + EAVE[1:]) - [o, 0]; G = np.zeros((len(s), len(pr), 3)); G[..., 0] = s[:, None]; G[..., 1:] = pr; G[::2, :, 1] -= .012; q = k.grid(G); V, F, C = q.tris(); r.add(f(V), F, C * np.tile(np.r_[.9, 1.22, 1.25, 1.2, np.full(len(pr) - 4, 1.0)], len(s)))          # 沿边、朝外、朝上是个左手的架子，面不用再翻
        n = max(1, round(L / 1.25)); x = np.linspace(0, L, n + 1)
        for j in range(n + 1):
            if j < n or i == len(E) - 2: r.put(post(g, j == 0 and i > 0), lambda V: f(V + [x[j], 0, 0]))
            if j < n:
                e = .16 if j or not i else .29; w = x[j + 1] - x[j] - e - (.16 if j < n - 1 else .29)
                if w > .25: r.put(block((0, -.088, .725), (w, .088, .85), .022), lambda V: f(V + [x[j] + e, 0, 0]), 1.05); V, F = panel(w); r.put(M().add(V + [0, 0, .255], F, .92), lambda V: f(V + [x[j] + e, 0, 0]))
    out['石'].append(r.tris()); return out, E


# ---------- 石拱门 ----------
def gate(o, T, N, half, spring, crown, thick=1.0, frame=.62, seed=3):
    """石拱门框：几道细肋顺着圆拱绕一圈，柱脚有座。石头风化了，肋磨得一段粗一段细，偶尔缺一截。o 是门洞正中地面，T 沿墙，N 朝外。"""
    a = np.linspace(0, math.pi / 2, 15); R = crown - spring; arc = np.stack([half * np.cos(a), spring + R * np.sin(a)], 1); j = np.linspace(0, spring, 19)[:-1]; right = np.vstack([np.c_[np.full(18, half), j], arc]); L = np.vstack([right, right[:-1][::-1] * [-1, 1]]); d = unit(np.gradient(L, axis=0)); n = np.stack([d[:, 1], -d[:, 0]], -1); n[(len(L) - 1) // 2] = [0, 1]          # 往框外的方向
    prof = np.array([(0, -thick), (0, -.02), (.03, .05), (.09, .08), (.13, .03), (.15, -.04), (.19, -.04), (.21, .08), (.27, .14), (.32, .09), (.34, .0), (.38, .0), (.40, .13), (.47, .20), (.53, .14), (.56, .04), (frame, .0), (frame + .02, -.5)]); g = k.rng(seed); V = np.zeros((len(L), len(prof), 3)); V[..., [0, 2]] = L[:, None] + n[:, None] * prof[:, :1]; V[..., 1] = prof[:, 1]
    wear = fbm(np.stack([V[..., 0] * 1.1, prof[None, :, 0] * 9 + 0 * V[..., 0], V[..., 2] * 1.1], -1), seed + 5, 3); V[..., 1] += np.where(prof[:, 1] > .01, .055 * wear - .10 * np.clip(wear - .38, 0, 1) * 3, 0); V[..., [0, 2]] += n[:, None] * (.020 * fbm(V / .6, seed + 9, 2))[..., None]; m = M(); f = lambda V: np.c_[o[:2] + V[:, :1] * T + V[:, 1:2] * N, V[:, 2] + o[2]]
    q = k.grid(V); Vq, F, C = q.tris(); m.add(f(Vq), F, 1.08)
    for s in (-1, 1): c = s * (half + frame / 2); m.put(block((c - .40, -.3, 0), (c + .40, .34, .40), .05), f); m.put(block((c - .35, -.3, .38), (c + .35, .27, .62), .04), f, 1.05)          # 柱脚
    return m
def tube(o, T, N, half, spring, crown, path, seed, n=17):
    """门里头的洞：拱形的截面顺着 path [(往里, 偏右, 抬高, 放大)...] 往里走，壁是凿出来的，朝里。"""
    a = np.linspace(0, math.pi, n - 4); S = np.vstack([[(half, 0), (half, spring * .5)], np.c_[half * np.cos(a), spring + (crown - spring) * np.sin(a)], [(-half, spring * .5), (-half, 0)]]); Q = np.array(path, float); V = np.zeros((len(Q), len(S), 3)); V[..., 0] = S[:, 0] * Q[:, 3:4] + Q[:, 1:2]; V[..., 1] = -Q[:, :1]; V[..., 2] = S[:, 1] * (.5 + .5 * Q[:, 3:4]) + Q[:, 2:3]; r = unit(np.stack([S[:, 0], np.zeros(len(S)), S[:, 1] - spring * .6], -1)); V += r * (.22 * fbm(V / .9, seed, 3) * np.minimum(1, Q[:, :1] / 1.2))[..., None]; V = np.concatenate([V, V[:, :1]], 1); q = k.grid(V); Vq, F, C = q.tris(); f = lambda V: np.c_[o[:2] + V[:, :1] * T + V[:, 1:2] * N, V[:, 2] + o[2]]; W = f(Vq); c = W[F].mean(1); i = np.arange(len(Q)); mid = f(np.c_[Q[:, 1], -Q[:, 0], Q[:, 2] + spring * .55]); near = np.minimum(np.argmin(np.linalg.norm(c[:, None] - mid[None], axis=2), 1), len(Q) - 3); return W, turn(None, W, F, C, mid[near] - c), C * .9
def inner_stair(o, T, N):
    """门里往上的楼梯：十四级，越往上越窄，往右拐进黑里。"""
    m = M(); f = lambda V: np.c_[o[:2] + V[:, :1] * T + V[:, 1:2] * N, V[:, 2] + o[2]]
    for i in range(16): y = -.75 - i * .36; w = 1.42 - .030 * i; x = .10 + .0045 * i * i; m.put(block((x - w, y - .40, i * .20 - .25), (x + w, y, (i + 1) * .20), .02), f, 1.12)
    return m
def iron_gate(o, T, N):
    """半开着的铁门：竖条顶上是火苗尖。"""
    m = M(); a = math.radians(68); R = lambda V: np.c_[-1.50 + V[:, 0] * math.cos(a) + V[:, 1] * math.sin(a), -.55 - V[:, 0] * math.sin(a) + V[:, 1] * math.cos(a), V[:, 2]]; f = lambda V: np.c_[o[:2] + R(V)[:, :1] * T + R(V)[:, 1:2] * N, V[:, 2] + o[2]]
    for i in range(6): h = 3.5 + .5 * math.sin(i / 5 * math.pi * .5); m.put(k.lathe([(.022, .06), (.022, h), (.045, h + .10), (.03, h + .2), (0, h + .34)], 5), lambda V: f(V + [.06 + i * .26, 0, 0]))
    for z in (.30, 2.1, 3.3): m.put(block((0, -.02, z), (1.42, .02, z + .07), .008), f)
    return m


def build():
    g = k.rng(11); o = dict(地=[], 缝=[], 石=[], 柱=[], 铁=[], 蜡=[], 火=[], 洞=[], 门石=[], 门地=[], 门铁=[], 门洞=[], 门蜡=[]); way = lambda t: (WAY(t[0]), t[1], t[2])
    o['地'].append(way(paving(g, 0.0, p.LONG))); o['地'].append(way(risers(g))); [o['缝'].append(way(bed(a, b).tris())) for a, b in ((0, p.STAIR[0]), p.STAIR, (p.STAIR[1], p.LONG))]
    for e in (1, -1):
        for a, b in spans(e): o['石'].append(way(edge(g, e, a, b))); o['石'].append(way(rail(g, e, a, b).tris()))
    s = np.arange(OPEN[0], OPEN[1] + .2, .6); q = sweep(np.array(EAVE[1:]) * [-1, 1] * [.9, 1], s).tris(); o['石'].append(way(q))          # 平台底下那段桥底
    for s, e in CANDLES:
        t, h = torch(g); r = g.random() * 6; [o[n].append(((lambda V: (WAY(np.c_[V[:, 0] * math.cos(r) * (n != '石') + V[:, 0] * (n == '石') - V[:, 1] * math.sin(r) * (n != '石') + s, V[:, 0] * math.sin(r) * (n != '石') + V[:, 1] * (math.cos(r) if n != '石' else 1) + 1.27 * e, V[:, 2]])))(m.arrays()[0] if n != '火' else m.arrays()[0] + [0, 0, h]), m.tris()[1], m.tris()[2])) for n, m in t.items()]; FIRES.append((*p.at(s, 1.27 * e, h + .10), float(g.uniform(.88, 1.15)), 0.0))
    for i, (s, e) in enumerate(PILLARS): o['柱'].append(pillar(g, s, e, 60 + 7 * i).tris())
    t, E = terrace(g); [o[n].extend(v) for n, v in t.items()]
    base = A(*p.ARCH_MID, p.FLOOR); H = p.ARCH; o['门石'].append(gate(base, p.ARCH_T, p.ARCH_N, H['half'], H['spring'], H['crown']).tris()); o['门地'].append(inner_stair(base, p.ARCH_T, p.ARCH_N).tris()); o['门铁'].append(iron_gate(base, p.ARCH_T, p.ARCH_N).tris()); o['门洞'].append(tube(base, p.ARCH_T, p.ARCH_N, H['half'] + .06, H['spring'], H['crown'] + .1, [(-.02, 0, 0, 1), (1.0, 0, 0, 1.0), (2.0, .05, .5, .96), (3.2, .15, 1.2, .90), (4.6, .45, 2.0, .84), (6.0, 1.0, 2.8, .80), (7.4, 1.9, 3.4, .76), (8.6, 3.2, 3.8, .74)], 21))
    # 平台和拱门边上的几支：位置从图上量
    for x, y, h in [(-41.4, -23.0, .92), (-46.5, -20.2, .92), (-49.0, -19.0, .92), (-45.4, -14.6, .02), (-43.2, -12.2, .02), (-48.9, -19.2, .02), (-44.4, -17.0, .02)]: ground_candle(g, o, A(x, y, p.FLOOR + h))
    f = lambda x, y, z: A(*(p.ARCH_MID + p.ARCH_T * x + p.ARCH_N * y), p.FLOOR + z)
    for x, y, z in [(-1.30, -1.1, .20), (1.42, -1.5, .42), (-1.22, -2.9, 1.2), (1.35, -3.4, 1.6), (-1.0, -5.0, 2.4), (1.5, -5.6, 2.8)]: ground_candle(g, o, f(x, y, z), 1.2, '门蜡')
    for x, z in [(1, 1.35), (1, 2.45), (1, 3.5), (1, 4.45), (-1, 1.15), (-1, 2.9), (-1, 4.2), (0, p.ARCH['crown'] - .52)]:          # 门框里侧一串小烛，各有一小块托石
        x = x * (p.ARCH['half'] - .06); o['门石'].append(block((x * 1.10 - .12, -.05, z - .12), (x * 1.10 + .12, .42, z), .03).tris()); V, F, C = o['门石'][-1]; o['门石'][-1] = (np.array([f(*v) for v in V]), F[:, ::-1], C); ground_candle(g, o, f(x * 1.10 if x else 0, .30, z), .62, '门蜡')
    a = A(-60.6, 37.0, p._C[0, 2]); o['石'].append(gate(a, A(0, -1), A(1, 0), 1.75, 3.1, 4.6, frame=.5, seed=9).tris()); o['洞'].append(tube(a, A(0, -1), A(1, 0), 1.8, 3.1, 4.7, [(-.02, 0, 0, 1), (1.5, 0, 0, 1), (3.5, .2, 0, .95), (6, .9, 0, .9)], 33))          # 开头的小门洞
    out = {}
    for n, L in o.items():
        V, F, C, c = [], [], [], 0
        for v, f, q in L: V.append(np.asarray(v, float)); F.append(np.asarray(f, int) + c); C.append(np.broadcast_to(q, (len(v),))); c += len(v)
        out['路_' + n] = (np.vstack(V), np.vstack(F), np.concatenate(C), None)
    np.save(f'{p.WORK}/烛.npy', np.array(FIRES)); return out
def ground_candle(g, o, at, big=1.0, wax='蜡'):
    """直接立在石头上的蜡烛，底下一摊蜡。"""
    h = g.uniform(.16, .34) * big; w = k.lathe([(.20, 0), (.17, .018), (.09, .035), (.070, h * .6), (.074, h), (.05, h + .01), (0, h - .01)], 9, g.random()); f = k.lathe([(0, 0), (.020, .018), (.036, .06), (.036, .10), (.022, .17), (.008, .235), (0, .27)], 7)
    for n, m, z in (('蜡', w, 0), ('火', f, h + .01)): V, F, C = m.tris(); o[wax if n == '蜡' else n].append((V * (big, big, 1 if n == '蜡' else big) + at + [0, 0, z], F, C))
    FIRES.append((*(at + [0, 0, h + .12]), .8 * big, float(wax != '蜡')))          # 最后一个：是不是拱门里头的，跟着拱门一起剖


if __name__ == '__main__': k.save(f'{p.WORK}/路.npz', build()); print(len(FIRES), '朵火')
