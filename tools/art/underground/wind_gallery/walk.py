"""人走的地方：石台、台阶、栏杆、两段楼梯、小露台、窄桥、吊在半空的断环台，还有托着它们的撑架和墩子。"""
import math, numpy as np
import plan as p, kit as k, lace
from kit import M, ss, unit, fbm
from sdfkit import curve
A = p.A; TAU = 2 * math.pi


def flat(P, z, up=True, holes=(), area=None): V, T = k.tri2d(P, holes, area); a, b, c = (V[T[:, i]] for i in range(3)); s = (b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]; T = np.where(((s < 0) == up)[:, None], T[:, ::-1], T); return M().add(np.c_[V, np.full(len(V), z)], T)          # 平的一片
def ledge(P, prof, close=False):
    """沿一条边 P (x, y) 走一圈线脚 prof [(往右多少, 高)...]，折角斜接。"""
    P = np.asarray(P, float); d = np.diff(np.vstack([P, P[:1]]) if close else P, axis=0); d = unit(d); d1 = np.roll(d, 1, 0) if close else np.vstack([d[:1], d]); d2 = d if close else np.vstack([d, d[-1:]]); n1, n2 = np.c_[d1[:, 1], -d1[:, 0]], np.c_[d2[:, 1], -d2[:, 0]]; b = unit(n1 + n2); b = b / np.maximum((b * n1).sum(1), .5)[:, None]; X = np.stack([np.c_[P + b * o, np.full(len(P), z)] for o, z in prof], 1); X = np.concatenate([X, X[:1]]) if close else X; return k.grid(X)
def inset(P, d): t = unit(np.gradient(P, axis=0)); return P + np.c_[-t[:, 1], t[:, 0]] * d          # 整条边往左（墙那边）退 d


# ---------- 石台 ----------
FAR = np.array([(-3.4, 30.6), (-3.1, 33.0), (-2.2, 36.2), (-1.3, 37.6)])
def floor():
    """石台的地面，切成一米来宽的格子。"""
    E = p.RAIL[np.linspace(0, len(p.RAIL) - 1, 34).astype(int)] + [.26, 0]; W = p.EDGE; return flat(np.vstack([E, FAR, W[::-1] - np.c_[np.full(len(W), .9), np.zeros(len(W))]]), 0, area=1.2)
def rim():
    """石台临空的沿：一道道线脚，底下往里收成一只倒扣的灯罩。"""
    E = np.vstack([p.RAIL[np.linspace(0, len(p.RAIL) - 1, 34).astype(int)] + [.26, 0], FAR]); g = M(); g.put(ledge(E, [(-.02, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.20, -1.05), (-.95, -1.15), (-1.35, -4.0), (-2.2, -10.0), (-3.4, -17)])); q = np.linspace(6.8, p.NR - 1, 40); g.put(ledge(p.foot(q) + p.out(q) * (3.5 - .9 * ss(10.5, 13, q))[:, None], [(-3.0, 1.45), (-2.9, 0), (0, 0), (.05, -.03), (.05, -.22), (-.02, -.30), (-.05, -.55), (.10, -.72), (.10, -.86), (-.25, -1.10), (-1.0, -2.0), (-1.9, -3.8), (-2.6, -7.0), (-3.0, -12), (-3.2, -20)]))          # 石台走完以后，墙脚还有一道窄沿接着往前
    for C_, N_, pr in ((E[1::2], None, [(-.02, -1.0), (-.70, -1.25), (-1.12, -2.6), (-1.22, -4.0), (-2.05, -10), (-3.2, -17)]), (*(lambda s: (p.foot(s) + p.out(s) * (3.5 - .9 * ss(10.5, 13, s))[:, None], p.out(s)))(np.linspace(7.0, p.NR - 1.2, 22)), [(-.10, -1.0), (-.75, -2.0), (-1.70, -3.8), (-2.42, -7.0), (-2.82, -12), (-3.0, -19)])):          # 墙面上一道道往下收的肋，不然一大片光板
        T_ = unit(np.gradient(C_, axis=0)); N_ = np.c_[T_[:, 1], -T_[:, 0]] if N_ is None else N_
        for c, m in zip(C_, N_): q_ = k.spline(np.array([(*(c + m * o), z) for o, z in pr]), 3); g.put(rod(q_, np.interp(np.arange(len(q_)), [0, 2, len(q_) - 1], [.10, .24, .13]), 6))
    return g
def piers():
    """两只托着小露台的墩子：石头的身子一直往下，沉进云里。"""
    g = M(); s = lambda R, z: [(R * .60, z - 46), (R * .66, z - 22), (R * .72, z - 9.2), (R * .80, z - 8.6), (R * .94, z - 8.3), (R * .94, z - 7.9), (R * .82, z - 7.6), (R * .82, z - 7.0), (R * .87, z - 4.6), (R * .88, z - .6), (R * .90, z - .1)]
    for C, R, z in ((p.PIER, p.PIER_R, p.PIER_TOP), (p.PIER2, p.PIER2_R, p.PIER2_TOP)): g.put(k.lathe(s(R, z), 22), k.move((*C, 0))); [g.put(rod(np.array([(C[0] + R * o * math.cos(a), C[1] + R * o * math.sin(a), z + h) for o, h in ((.66, -30), (.70, -14), (.74, -9.6), (.86, -8.4))]), [.10, .13, .15, .20], 5)) for a in TAU * np.arange(14) / 14]
    return g
def steps():
    """左边的台阶：沿口探出来一点，磨圆了。"""
    E = p.resample(p.EDGE, .8); s = M()
    for j in range(p.STEP_N): P = inset(E, j * p.STEP_D); z0, z1 = j * p.STEP_H, (j + 1) * p.STEP_H; s.put(ledge(P, [(-p.STEP_D - .05 if j < p.STEP_N - 1 else -7.5, z1), (-.02, z1), (.03, z1 - .008), (.055, z1 - .03), (.055, z1 - .075), (.03, z1 - .10), (0, z1 - .115), (0, z0 - .01)]))
    return s


# ---------- 弯到路上去的小工具 ----------
class Way:
    """一条路。直着做好的东西 (沿路几米, 往右几米, 比路面高几米) 弯过去摆好。"""
    def __init__(s, P, n=200): C = curve(np.asarray(P, float), n); s.q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C[:, :2], axis=0), axis=1))]; s.C, s.L = C, float(s.q[-1]); s.T = unit(np.gradient(C[:, :2], s.q, axis=0)); s.N = np.c_[s.T[:, 1], -s.T[:, 0]]
    def at(s, u, v=0.0, z=0.0, level=False): u, v, z = np.broadcast_arrays(*(np.asarray(x, float) for x in (u, v, z))); f = lambda X: np.stack([np.interp(u, s.q, X[:, i]) for i in range(X.shape[1])], -1); C, N, T = f(s.C), f(s.N), f(s.T); e = np.where(u < 0, u, np.where(u > s.L, u - s.L, 0)); P = C.copy(); P[..., :2] += N * v[..., None] + T * e[..., None]; P[..., 2] = (0 if level else P[..., 2]) + z; return P
    def put(s, g, m, level=False): V, F, _ = m.tris(); return g.add(s.at(V[:, 0], V[:, 1], V[:, 2], level), F[:, ::-1])


def shut(m): V, F, _ = m.tris(); return M().add(V, k.outward(V, F))          # 一块块合着的壳：面一律朝外
def beam(S, U):
    """一根横着的料：截面 S [(往右, 高)…] 沿着 U 那几处扫过去，两头封口。"""
    S, U = np.asarray(S, float), np.asarray(U, float); n = len(S); X = np.stack([np.c_[np.full(n, u), S] for u in U]); X = np.concatenate([X, X[:, :1]], 1); g = k.grid(X); T = [[0, i, i + 1] for i in range(1, n - 1)]; [g.add(X[j, :n], T) for j in (0, -1)]; return shut(g)
def boxy(w, h, e, z=0.0): return [(-w / 2 + e, z), (w / 2 - e, z), (w / 2, z + e), (w / 2, z + h - e), (w / 2 - e, z + h), (-w / 2 + e, z + h), (-w / 2, z + h - e), (-w / 2, z + e)]          # 倒了边的长方截面
def hand(w, h, z): return [(-w * .34, z), (w * .34, z), (w * .38, z + h * .28), (w / 2, z + h * .42), (w / 2, z + h * .74), (w * .30, z + h), (-w * .30, z + h), (-w / 2, z + h * .74), (-w / 2, z + h * .42), (-w * .38, z + h * .28)]          # 扶手：顶上两道斜面，底下一道凹
def rod(C, r, m=5):
    """一根线、一根枝：C 中线，r 粗（一头一头可以不一样）。面不封口。"""
    C = np.asarray(C, float); T = unit(np.gradient(C, axis=0)); a = unit(np.cross(T, np.eye(3)[np.abs(T).max(0).argmin()])); b = np.cross(T, a); t = np.linspace(0, TAU, m + 1); r = np.broadcast_to(r, (len(C),))[:, None, None]; X = C[:, None] + r * (a[:, None] * np.cos(t)[None, :, None] + b[:, None] * np.sin(t)[None, :, None]); return k.grid(X, np.repeat(r.ravel(), m + 1))


# ---------- 栏杆 ----------
def newel(w, h, fine=2):
    """方柱：座、身、一叠压顶，头上一只浅盘托着一颗尖。w：身多宽，h：到扶手顶多高。"""
    sq = lambda q, z, e=.18: [(x * q / 2, y * q / 2, z) for x, y in ((-1 + 2 * e, -1), (1 - 2 * e, -1), (1, -1 + 2 * e), (1, 1 - 2 * e), (1 - 2 * e, 1), (-1 + 2 * e, 1), (-1, 1 - 2 * e), (-1, -1 + 2 * e))]
    R = [(1.24, -.03), (1.24, .12), (1.0, .17), (1.0, h - .10), (1.08, h - .06), (1.08, h - .02), (1.34, h + .030), (1.34, h + .072), (1.10, h + .092), (1.04, h + .108), (.50, h + .128)] if fine > 1 else [(1.2, -.03), (1.0, .15), (1.0, h - .06), (1.28, h + .02), (1.28, h + .07), (.5, h + .13)]; X = np.array([sq(w * q, z, .16 if q < 1.1 else .12) for q, z in R]); g = k.grid(np.concatenate([X, X[:, :1]], 1)); s = w / .27; t = h + (.128 if fine > 1 else .13)
    q = [(.050, -.02), (.052, .018), (.088, .050), (.112, .082), (.104, .098), (.048, .108), (.060, .128), (.052, .160), (.026, .225), (.002, .33)] if fine > 1 else [(.05, -.02), (.11, .07), (.04, .12), (.045, .15), (.002, .30)]; g.put(k.lathe([(a * s * .92, t + b * s * .78) for a, b in q], 8 if fine > 1 else 5)); return shut(g)
_P = {}
def panel(L, H, fine=2, r=.030, step=.52):
    """两根柱当中那一格镂空：一朵朵立着的烛焰，当中倒挂着小的，两面都看得见。底边在 0。"""
    key = (round(L, 1), round(H, 2), fine, r, step)
    if key not in _P:
        s = lace.Sheet(L, 0, H, .012 if fine > 1 else .015, .06)
        if fine > 1:          # 近处的：交叉的尖拱，拱肚里套着三瓣，拱肩里一只小圆
            n = max(2, round(L / .50)); w = L / n
            for j in range(-1, n + 1):
                x = j * w
                for t in (-1, 1): C = lace.arc(x + (t < 0) * w, .10, x + (t > 0) * w * 1.5 + (t < 0) * -.5 * w, H * .985, 68, 16); C = C[(C[:, 0] > -.02) & (C[:, 0] < L + .02)]; len(C) > 2 and s.bar(C, .0225, .035)
                if 0 < j < n: s.bar(lace.stem(x, -.02, H * .20, 3), .029, .04)
                if 0 <= j < n: [s.bar(q, .0135, .022) for q in lace.foils(x + w / 2, H * .36, w * .30, 3, math.pi / 2)]; s.bar(lace.ring(x + w / 2, H * .36, w * .315, 22), .0135, .022); s.bar(lace.stem(x + w / 2, -.02, H * .36 - w * .30, 3), .017, .03)
                if 0 <= j < n: s.bar(lace.ring(x + w * (.5 if n < 2 else 0) + .0, H * .80, w * .13, 14), .0125, .02) if j else None
            s.bar(np.array([(0, H * .985), (L, H * .985)]), .024, .03); s.bar(np.array([(0, .0), (L, .0)]), .024, .03)
        else:          # 远处的：交叉的尖拱，拱肩里一只小圆
            n = max(2, round(L / .46)); w = L / n; r = .017
            for j in range(-1, n + 1):
                x = j * w
                for t in (-1, 1): C = lace.arc(x + (t < 0) * w, -.02, x + (t > 0) * w * 1.5 + (t < 0) * -.5 * w, H * .98, 66, 10); C = C[(C[:, 0] > -.02) & (C[:, 0] < L + .02)]; len(C) > 2 and s.bar(C, r, .03)
                if 0 < j < n: s.bar(lace.stem(x, -.02, H * .5, 3), r * 1.2, .03)
            s.bar(np.array([(0, H * .97), (L, H * .97)]), r, .02)
        Q, up, _, F = s.cut(tol=.0085 if fine > 1 else .015, long=.6, step=.26 if fine > 1 else .5, small=.0006); t = .045; E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; m = len(Q); V = np.vstack([np.c_[Q[:, 0], t / 2 + .8 * up, Q[:, 1]], np.c_[Q[:, 0], -t / 2 - .8 * up, Q[:, 1]]]); D = {(a, b) for f in F for a, b in zip(f, np.roll(f, -1))}; e = np.array([(a, b) if (a, b) in D else (b, a) for a, b in e]); F2 = np.vstack([F[:, ::-1], F + m, np.c_[e[:, 0], e[:, 1], e[:, 1] + m], np.c_[e[:, 0], e[:, 1] + m, e[:, 0] + m]]); a, b, c = (V[F2[:, i]] for i in range(3)); vol = (np.cross(a - V.mean(0), b - V.mean(0)) * (c - V.mean(0))).sum(); _P[key] = (V, F2 if vol > 0 else F2[:, ::-1], L)
    return _P[key]
def fence(way, g, at, h, side=0.0, w=.27, fine=2, posts=None, lift=0.0, level=False):
    """顺着路立一道栏杆，柱在 at 那几处。返回时直接摆进 g。"""
    at = np.asarray(at, float); s = w / .27; m = M(); U = np.r_[at[0], np.concatenate([[a + .66 * w, *np.linspace(a + .40, b - .40, max(2, int((b - a) / .95))), b - .66 * w] if b - a > 1.0 else [(a + b) / 2] for a, b in zip(at[:-1], at[1:])]), at[-1]];          # 点都落在两根柱当中，离柱四十厘米再来一个：埋在柱里（转角上还有隔壁那根）的点是黑的，会把整截扶手带黑
    m.put(beam(boxy(.30 * s, .13, .025), U)); m.put(beam(hand(.21 * s, .14 * s, h - .14 * s), U))
    for a, b in zip(at[:-1], at[1:]):
        a, b = a + w * .5, b - w * .5
        if b - a > .3: V, F, L = panel(b - a, h - .14 * s - .12, fine); m.add(V * [(b - a) / L, max(s, .7), 1] + [a, 0, .125], F)
    for i, u in enumerate(at):
        if posts is None or posts[i]: q = newel(w, h, fine); V, F, _ = q.tris(); m.add(V + [u, 0, 0], F)
    V, F, _ = m.tris(); return way.put(g, M().add(V + [0, side, lift], F), level)


def rails():
    """石台临空那一边的栏杆。近处两根柱挨得近，照图上量的。"""
    g = M(); w = Way(np.c_[p.RAIL, 0 * p.RAIL[:, 0]]); at = np.interp([-15.3, -12.4, -9.45, -6.45, -5.25, -2.15, .9, 3.9, 6.9, 9.9, 12.9, 15.9, 18.9, 21.9, 24.9, 28.3], w.C[:, 1], w.q); fence(w, g, at[:8], p.RAIL_H, posts=[1] * 7 + [0]); fence(w, g, at[7:], p.RAIL_H, fine=1); return g


# ---------- 楼梯、小露台、窄桥 ----------
def flight(P, wide, fine=1, ends=((1, 1), (1, 1))):
    """一段楼梯。P：踏面中线，wide：(底下宽, 顶上宽)，ends：(左边, 右边) 两头立不立柱。返回 (踏步和斜梁, 栏杆)。"""
    w = Way(P); a, b = wide if np.ndim(wide) else (wide, wide); n = max(3, round((P[-1][2] - P[0][2]) / .172)); r = (P[-1][2] - P[0][2]) / n; zz = P[0][2] + r * np.arange(n + 1); q = np.interp(zz, w.C[:, 2], w.q); q[0], q[-1] = 0, w.L; W = lambda u: a + (b - a) * np.asarray(u) / w.L; g, f = M(), M()
    for i in range(n):          # 踏步：一块薄板探出来一点，底下一道立面。埋在踏板、斜梁、柱里的点是黑的，露出来的地方得另有点
        u0, u1 = q[i] - .045, q[i + 1] + .02; z = zz[i + 1]; h = float(W(q[i])) / 2; S = [(u0, z - .055), (u0, z - .012), (u0 + .012, z), (u1, z), (u1, z - .055), (q[i] + .04, z - .055), (q[i] + .04, z - r - .02), (q[i] + .01, z - r - .02), (q[i] + .01, z - r + .025), (q[i] + .01, z - .085), (q[i] + .01, z - .055), (u0, z - .055)]; X = np.array([[(u, v, y) for u, y in S] for v in (-h, .13 - h, 0, h - .13, h)]); m = k.grid(X); [m.add(X[j], [[0, 1, 2], [0, 2, 3], [0, 3, 4], [5, 6, 7], [5, 7, 8], [5, 8, 9], [5, 9, 10]]) for j in (0, 4)]; V, F, _ = m.tris(); F = k.outward(V, F); w.put(g, M().add(V, F), True)
    u = np.linspace(0, w.L, max(6, int(w.L / 1.0))); st = np.array([(-.10, .16), (.10, .16), (.13, .10), (.13, .04), (.08, .0), (.08, -.30), (.13, -.36), (.13, -.44), (0, -.54), (-.13, -.44), (-.13, -.36), (-.08, -.30), (-.08, .0), (-.13, .04), (-.13, .10)])
    for e, end in zip((-1, 1), ends):
        s = beam(st, u); V, F, _ = s.tris(); g_ = M().add(V, F); V[:, 1] += e * (W(V[:, 0]) / 2 + .03); w.put(g, M().add(V, F)); at = np.linspace(0, w.L, max(1, round(w.L / 1.95)) + 1); off = lambda x: e * (float(W(x)) / 2 + .03)
        for j, x in enumerate(at):
            if (j == 0 and not end[0]) or (j == len(at) - 1 and not end[1]): continue
            q_ = newel(.115, 1.05, 1); V, F, _ = q_.tris(); w.put(f, M().add(V + [x, off(x), .12], F))
        for x0, x1 in zip(at[:-1], at[1:]):          # 扶手是绷在柱上的一根粗绳，当中坠下来一点；底下几根细的交叉着
            t = A(0, .06, .28, .5, .72, .94, 1); v = np.array([off(x) for x in x0 + (x1 - x0) * t]); X = x0 + (x1 - x0) * t; w.put(f, rod(np.c_[X, v, 1.10 - .17 * 4 * t * (1 - t) * .5], .034, 5)); w.put(f, rod(np.c_[X, v, .62 - .10 * 4 * t * (1 - t)], .020, 4)); G = k.rng(int(x0 * 100) + 7 * (e + 1)); [w.put(f, rod(np.c_[np.linspace(x0 + (x1 - x0) * c, x0 + (x1 - x0) * np.clip(c + G.uniform(-.35, .35), .05, .95), 4), np.full(4, off(x0)), np.linspace(.18, 1.02, 4) + [0, .05, -.04, 0]], .013, 3)) for c in G.uniform(.08, .92, 4)]
    X = np.stack([w.at(u, v, -.38) for v in np.linspace(.5, -.5, 3)[:, None] * W(u)], 1); g.put(k.grid(X)); return g, f


def deck(P, z, skip=(), more=(), h=1.10, thick=1.0):
    """一块台面：板、一圈线脚、栏杆。skip：哪几条边不立栏杆（留给楼梯和桥）；more：另外补的几段。返回 (石, 地, 栏杆)。"""
    P = np.asarray(P, float); a = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1)); n = len(P); rev = a < 0; P = P[::-1] if rev else P; g, f = M(), M(); g.put(ledge(P, [(o, z - q * thick) for o, q in ((0, 0), (.06, .02), (.06, .10), (0, .14), (0, .27), (.08, .32), (.08, .40), (-.10, .48), (-.35, .52))], True)); g.put(flat(P + (P.mean(0) - P) * .10, z - .51 * thick, False))
    for i in range(n):
        j = (i + 1) % n; e = (n - 2 - i) % n if rev else i
        if e in skip: continue
        d = unit(P[j] - P[i]); q = A(d[1], -d[0]) * .14; a_, b_ = P[i] - q, P[j] - q; w = Way([[*a_, z], [*((a_ + b_) / 2), z], [*b_, z]], 12); fence(w, f, np.linspace(0, w.L, max(1, round(w.L / 1.9)) + 1), h, w=.17, fine=1)
    for a_, b_ in more: a_, b_ = np.asarray(a_, float), np.asarray(b_, float); w = Way([[*a_, z], [*((a_ + b_) / 2), z], [*b_, z]], 12); fence(w, f, [0, w.L], h, w=.17, fine=1)
    return g, flat(P, z + .006, area=.35), f          # 地面高六毫米，免得和楼梯最后一级抢


def arcade(f, X, spring, top, r, m=5, inner=.40, eye=.0, spandrel=.0):
    """一排尖拱，一根根圆棍弯出来的，正看侧看都有厚薄。X：一格格的边在横着第几米，spring：多高起弧，top：拱尖多高（数，或 横 → 高）。
    f(横, 高, 往外) → 点。inner：里头再套一道，矮几成；eye：拱尖底下的圆窗多大（几成格宽）；spandrel：两扇拱当中的小圆多大。"""
    g = M(); F = lambda v, x: float(v(x)) if callable(v) else float(v); put = lambda P, q, o=0.0, k_=m: g.put(rod(f(P[:, 0], P[:, 1], o), q, k_))
    for i, (a, b) in enumerate(zip(X[:-1], X[1:])):
        c, w = (a + b) / 2, b - a; t = F(top, c)
        for x, d in ((a, 1), (b, -1)):
            s = F(spring, x); P = lace.arc(x, s, c, t, 70, 8); put(P, np.linspace(r, r * .82, 8))
            if inner: P = lace.arc(x + d * r * .9, s - .02, c, t - inner * (t - s), 66, 7); put(P, np.linspace(r * .62, r * .5, 7), .3 * r, 4)
        if eye: s = (F(spring, a) + F(spring, b)) / 2; R = eye * w; put(lace.ring(c, t - .5 * inner * (t - s) - .10 * R, R, 11), r * .5, .2 * r, 4)
        if spandrel and i: R = spandrel * w; put(lace.ring(a, F(top, a) - 1.15 * R, R, 8), r * .48, .2 * r, 4)
    return g
def skin(Q, up, F, G, f, thick, crown=.7, back=True):
    """平面上裁好的花样贴到一张弯的面上。f(横, 竖, 往外) → 点。"""
    n = len(Q); E = np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; D = {(a, b) for t in F for a, b in zip(t, np.roll(t, -1))}; e = np.array([(a, b) if (a, b) in D else (b, a) for a, b in e]); V = np.vstack([f(Q[:, 0], Q[:, 1], thick / 2 + crown * up), f(Q[:, 0], Q[:, 1], -thick / 2 - (crown * up if back else 0 * up))]); F2 = np.vstack([F, np.c_[e[:, 1], e[:, 0], e[:, 0] + n], np.c_[e[:, 1], e[:, 0] + n, e[:, 1] + n]] + ([F[:, ::-1] + n] if back else [])); q = f(Q[:, 0], Q[:, 1], thick / 2 + crown * up + .05) - V[:n]; w = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); return M().add(V, F2 if (w * q[F[:, 0]]).sum() > 0 else F2[:, ::-1])
def seat(A0, B, r0, r1, n=10, m=7, lift=.75):
    """一根从底下长上来、往外翻出去托住台沿的撑架：脚下竖着，梢头平着伸出去。"""
    A0, B = A(*A0), A(*B); t = np.linspace(0, 1, n); C = np.c_[A0[0] + (B[0] - A0[0]) * t ** 2.2, A0[1] + (B[1] - A0[1]) * t ** 2.2, A0[2] + (B[2] - A0[2]) * (1 - (1 - t) ** (1 + lift))]; return rod(C, np.linspace(r0, r1, n), m)
def under(t, h, o):
    """小露台底下那只往外翻的罩子：下头是墩子的圆，上头是台沿的多边形。t：绕一圈几成，h：高。"""
    P = np.vstack([p.DECK, p.DECK[:1]]); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.asarray(t, float) % 1; h = np.asarray(h, float); c0 = p.DECK.mean(0); E = np.stack([np.interp(t * q[-1], q, P[:, i]) for i in (0, 1)], -1); E = E + (c0 - E) * .06; a = np.arctan2(E[..., 1] - c0[1], E[..., 0] - c0[0]); B = p.PIER + np.stack([np.cos(a), np.sin(a)], -1) * 1.75; v = np.clip((h - p.PIER_TOP) / (p.DECK_Z - .62 - p.PIER_TOP), 0, 1); v = (1 - (1 - v) ** .55) ** 1.25; X = B + (E - B) * v[..., None]; d = unit(E - c0); return np.concatenate([X + d * np.broadcast_to(o, X.shape[:-1])[..., None], np.broadcast_to(h, X.shape[:-1])[..., None]], -1)


def climb():
    """两段楼梯、转角台、小露台、窄桥，连着底下的撑架和镂空。返回 {名: 网格}。"""
    a, af = flight(p.FLIGHT1, p.WIDE1); b, bf = flight(p.FLIGHT2, p.WIDE2); c, cf = flight(p.BRIDGE, p.WIDE3); L, lt, lf = deck(p.LAND, p.LAND_Z, skip=(5,), thick=.62); D, dt, df = deck(p.DECK, p.DECK_Z, skip=(0, 5), more=[((14.45, 32.76), (15.1, 32.65)), ((12.0, 33.18), (10.72, 33.40))]); g, lacy = M(), M()
    # 第一段底下：一排尖拱，越往上越深，外侧一片；底边是一道弧
    w = Way(p.FLIGHT1); X = w.L; deep = lambda u: .42 + 3.3 * ss(.20 * X, .97 * X, u); off = lambda u: (p.WIDE1[0] + (p.WIDE1[1] - p.WIDE1[0]) * np.asarray(u) / X) / 2 + .03; f = lambda u, z, o: w.at(u, off(u) + o, z - .52); U = np.linspace(.20 * X, .965 * X, 13); lacy.put(arcade(f, U, lambda u: -.74 * deep(u), lambda u: -.05 * deep(u) - .02, .058, 6, .42, .16, .13)); x = np.linspace(.12 * X, .965 * X, 30); g.put(rod(f(x, -deep(x), 0 * x), .10, 7)); lacy.put(rod(f(x, -.74 * deep(x), 0 * x), .040, 5)); [lacy.put(rod(f(np.full(5, u), np.linspace(0, -deep(u), 5), np.zeros(5)), (.085 if i % 3 == 0 else .055), 6)) for i, u in enumerate(U)]; lacy.put(arcade(f, np.linspace(U[4], U[-1], 17), lambda u: -deep(u) + .04, lambda u: -.77 * deep(u), .032, 4, 0))
    def brace(y, to, r0):          # 从石台外头的墙上长出来，贴着栏杆外头直着往上，到台底下才弯出去托住
        x = float(p.rail_x(y)); to = A(*to); d = to[:2] - (x, y); K = [(x - 1.75, y, -9.0), (x + .10, y, -5.6), (x + .85, y, -2.4)]; K += [(x + .95 + .10 * d[0], y + .06 * d[1], .30 * to[2] - .3), (x + .95 + .42 * d[0], y + .42 * d[1], to[2] - .75 * (1 + .1 * abs(d[0])))] if to[2] > 2.8 else []; C = k.spline(A(*K, to), 5); r_ = np.linspace(r0 * 1.15, r0 * .62, len(C)); T = unit(np.gradient(C, axis=0)); s = unit(np.cross(T, A(-d[1], d[0], 0))); n = np.cross(T, s); [g.put(rod(C + (s * math.cos(q) + n * math.sin(q)) * (r_ * .60)[:, None], r_ * .56, 7)) for q in (.3, .3 + TAU / 3, .3 + 2 * TAU / 3)]
    [brace(11.6 + q, to, r0) for q, to, r0 in ((0, (5.3, 12.5, p.LAND_Z - .36), .27), (-.6, (3.0, 12.25, p.LAND_Z - .36), .20), (.9, (5.65, 14.6, p.LAND_Z - .36), .22))]
    for y in (16.0, 20.0): q = w.C[np.argmin(np.abs(w.C[:, 1] - y))]; brace(y, q + [.45, 0, -.60], .17)
    # 小露台底下：一圈树杈一样的撑架，当中是镂空
    E = p.resample(np.vstack([p.DECK, p.DECK[:1]]), 1.05)[:-1]; n = len(E); z = np.linspace(p.PIER_TOP + .4, p.DECK_Z - .66, 12)
    for i in range(0, n, 2):
        for t, r0 in ((0, .23), (1, .14)): v = np.linspace(0, 1, 12); C = under(np.full(12, i / n) + t / n * ss(.35, 1, v), z, .06); g.put(rod(C, np.linspace(r0, r0 * .5, 12), 7))
    per = float(np.linalg.norm(np.diff(np.vstack([p.DECK, p.DECK[:1]]), axis=0), axis=1).sum()); f = lambda x, h, o: under(np.asarray(x) / per, h, np.asarray(o) + .02); X = np.arange(n + 1) / n * per; lacy.put(arcade(f, X, 6.2, p.DECK_Z - .80, .060, 5, .42, .17, .15)); lacy.put(arcade(f, X[::2], 3.1, 5.55, .055, 5, .36, .12)); [lacy.put(rod(under(np.linspace(0, 1, 49), np.full(49, h), .02), r0, 5)) for h, r0 in ((6.2, .050), (3.1, .055), (p.DECK_Z - .70, .085))]
    for i in range(n):          # 台沿底下挂着的一颗颗坠子
        if i % 2 == 0: q = under(np.array([(i + .5) / n]), np.array([p.DECK_Z - .7]), .0)[0]; g.put(k.lathe([(.002, -.62), (.05, -.34), (.09, -.14), (.05, -.06), (.07, .02), (.05, .1)], 6), k.move(q))
    C2, R2, z2 = p.PIER2, p.PIER2_R + .55, p.PIER2_TOP - .35; b_ = np.linspace(-2.2, 1.5, 24); e_ = np.c_[C2[0] + R2 * np.cos(b_), C2[1] + R2 * np.sin(b_)]; low, lowf = M(), M(); low.put(ledge(e_, [(-1.6, z2), (0, z2), (.05, z2 - .03), (.05, z2 - .16), (-.04, z2 - .22), (-.10, z2 - .40), (-.60, z2 - .62), (-1.6, z2 - .7)])); q_ = Way(np.c_[C2[0] + (R2 - .12) * np.cos(b_), C2[1] + (R2 - .12) * np.sin(b_), np.full(24, z2)]); fence(q_, lowf, np.linspace(0, q_.L, 7), 1.0, w=.15, fine=1)          # 低处那个小墩外头的一圈栏杆
    return {'台_墩': piers(), '桥_小墩': low, '栏_小墩': lowf, '桥_长阶': a, '栏_长阶': af, '桥_陡阶': b, '栏_陡阶': bf, '桥_窄桥': c, '栏_窄桥': cf, '桥_转角': L, '桥_转角地': lt, '栏_转角': lf, '桥_露台': D, '桥_露台地': dt, '栏_露台': df, '桥_撑': g, '桥_花': lacy}


# ---------- 吊着的圆台 ----------
GAP = (math.radians(66), math.radians(98))          # 背着人的那一边断了一截：从几度到几度
STAYS = 78
def funnel(t, h, o=0.0):
    """圆台底下收成锭尖的那张面：台沿下头先鼓着收，再直直地收到底下的冠里。t：绕一圈几成，h：比台面低多少（负的）。"""
    T = p.TAIL - p.RING; h = np.asarray(h, float); v = np.clip(h / T[2], 0, 1); R = p.TAIL_R + (p.RING_R - .35 - p.TAIL_R) * ((1 - v) ** 1.22 * .80 + .20 * np.clip(1 - v / .20, 0, 1) ** 1.3) + o; a = np.asarray(t, float) * TAU; return p.RING + np.stack([T[0] * v + R * np.cos(a), T[1] * v + R * np.sin(a), np.broadcast_to(h, a.shape) + 0.0], -1)
def ring():
    """一圈能走的台面，当中一个洞，看得见底下的云。返回 {名: 网格}。"""
    C = p.RING; R, r = p.RING_R, p.RING_IN; n = 44; a = np.linspace(GAP[1], GAP[0] + TAU, n + 1); g, f, lacy, bone = M(), M(), M(), M()
    pf = A((R, 0), (R + .10, -.03), (R + .10, -.16), (R, -.21), (R - .03, -.46), (R + .07, -.52), (R + .07, -.62), (R - .10, -.72), (R - .30, -.92), (R - 1.0, -1.02), (r + .9, -1.02), (r + .2, -.80), (r - .10, -.62), (r - .10, -.10), (r, 0)); pf = p.resample(pf, .30); Q = np.linspace(r, R, 15)
    def at(q, h):          # 一圈点；两头是断口，参差着多出去几寸
        q, h = np.broadcast_arrays(np.asarray(q, float), np.asarray(h, float)); t = np.broadcast_to(a.reshape(-1, *[1] * q.ndim), (n + 1, *q.shape)).copy(); t[0] -= torn(q, h, 0) / q; t[-1] += torn(q, h, 1) / q; return C + np.stack([q * np.cos(t), q * np.sin(t), np.broadcast_to(h, t.shape)], -1)
    def torn(q, h, end): B = np.stack([q * .95 + 40 * end, h * 1.5, 0 * q], -1); return .16 + .30 * ss(-.35, .45, k.fbm(B, 5, 2)) + .10 * k.fbm(B * 3.1, 9, 2)
    top = k.grid(at(Q, .006)); g.put(k.grid(at(pf[:, 0], pf[:, 1])))
    import triangle
    E = np.vstack([pf, np.c_[Q[1:-1], np.full(13, .0)]]); i = np.arange(len(E)); T = triangle.triangulate(dict(vertices=E, segments=np.c_[i, np.roll(i, -1)]), 'pYYqa.05'); X = at(T['vertices'][:, 0], T['vertices'][:, 1]); cut = M()
    for j, s_ in ((0, -1), (n, 1)): f_ = T['triangles']; t = X[j][f_]; q = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]).sum(0) @ A(-math.sin(a[j]), math.cos(a[j]), 0) * s_; cut.add(X[j], f_ if q > 0 else f_[:, ::-1])          # 断面，朝断开的那边
    for b0, b1 in ((GAP[1] + .02, math.pi - .16), (math.pi + .16, GAP[0] + TAU - .02)): b = np.linspace(b0, b1, 40); w = Way(C + np.c_[(R - .16) * np.cos(b), (R - .16) * np.sin(b), 0 * b], 160); fence(w, f, np.linspace(0, w.L, round(w.L / 1.75) + 1), 1.12, w=.19, fine=1)
    b = np.linspace(GAP[1] + .1, GAP[0] + TAU - .1, 40); w = Way(C + np.c_[(r + .14) * np.cos(b), (r + .14) * np.sin(b), 0 * b], 100); fence(w, f, np.linspace(0, w.L, 9), 1.0, w=.15, fine=1)
    m = 24; per = m * 1.8; q_ = lambda x, h, o: funnel(np.asarray(x) / per, h, o); X = np.arange(m + 1) * 1.8; lacy.put(arcade(q_, X, -3.35, -1.10, .075, 6, .42, .165, .15)); lacy.put(arcade(q_, X[::2], -4.6, -1.30, .062, 5, 0)); [lacy.put(rod(funnel(np.linspace(0, 1, 73), np.full(73, h), .0), r0, 6)) for h, r0 in ((-1.02, .095), (-3.35, .045))]          # 台沿底下一圈尖拱：一道小的、一道大的，互相穿过去
    H = np.r_[-.95, -1.8, -2.8, -4.2, -6.5, -9, -12, -16, -20, (p.TAIL - C)[2] + .2]
    Y = np.r_[-1.05, -2.2, -3.6, -5.2, -8, -12.5, -17.5, (p.TAIL - C)[2] + .1]; [bone.put(rod(funnel(np.full(len(Y), i / 96), Y, -.03), np.interp(Y, [Y[-1], -9, -3.6, -1.0], [.034, .040, .050, .042]), 4)) for i in range(72) if i % 3]; [bone.put(rod(funnel(np.full(len(H), (i + .5) / 12), H, .02), np.interp(H, [H[-1], -5, -.9], [.055, .080, .125]), 6)) for i in range(12)]          # 当中的细弦、次一等的骨
    for i in range(12): bone.put(rod(funnel(np.full(len(H), i / 12), H, .05), np.interp(H, [H[-1], -5, -.9], [.09, .13, .22]), 8))
    for i in range(48):          # 沿上挂着的一颗颗坠子；断开的那一截没有沿，不挂
        a_ = TAU * (i + .5) / 48; h = .30 + .34 * (i % 4 == 0) + .12 * (i % 2); GAP[0] - .03 < a_ < GAP[1] + .03 or bone.put(k.lathe([(.002, -h), (.035, -h * .55), (.075, -h * .22), (.04, -.08), (.075, .0), (.05, .06)], 5), k.move(C + [(R + .02) * math.cos(a_), (R + .02) * math.sin(a_), -.60]))
    return {'桥_圆台': shut(g), '桥_断面': cut, '桥_圆台地': top, '栏_圆台': f, '桥_圆花': lacy, '桥_圆骨': bone}


def crowns():
    """上头吊线的冠、底下收线的冠：一圈圈尖朝外撇的焰围起来。"""
    g = M(); H, R = p.HUB, p.HUB_R; T, r = p.TAIL, p.TAIL_R; g.put(k.lathe([(R * .98, -.45), (R * 1.06, -.38), (R * 1.06, -.10), (R * .96, 0), (R * .96, .35), (R * 1.10, .45), (R * 1.10, .72), (R * .92, .80), (R * .80, 2.2), (R * .72, 2.7), (R * .80, 2.9), (R * .80, 3.15), (R * .55, 3.3), (R * .30, 3.9), (R * .24, 5.2), (.02, 5.6)], 18), k.move(H)); g.put(k.lathe([(.25, -6.2), (.30, -4.6), (r * .55, -4.0), (r * .62, -3.0), (r * .95, -2.5), (r * .98, -2.2), (r * .86, -2.05), (r * .86, -1.1), (r * 1.04, -.95), (r * 1.06, -.65), (r * .95, -.5), (r * .95, .05), (r * 1.05, .15), (r * 1.05, .38), (r * .9, .45)], 18), k.move(T))
    def spikes(C, q, n, w, h, z, tilt, turn=.5):          # 一圈尖叶：当中起一道棱
        for i in range(n):
            a = TAU * (i + turn) / n; d, s = A(math.cos(a), math.sin(a), 0), A(-math.sin(a), math.cos(a), 0); L = np.array([(0, 0), (.30, .55), (.62, .50), (1.0, 0)]); mid = [C + d * (q + tilt * abs(h) * v + .07 * (1 - v)) + [0, 0, z + h * v] for v, _ in L]; X = np.array([[m - s * w / 2 * e - d * .06, m + d * .05, m + s * w / 2 * e - d * .06, m - d * .11] for m, (_, e) in zip(mid, [(0, .55), (0, 1.0), (0, .72), (0, .02)])]); g.put(k.grid(np.concatenate([X, X[:, :1]], 1)))
    spikes(H, R * 1.06, 14, .52, 1.5, .5, .32); spikes(H, R * 1.05, 14, .34, -.9, -.35, .15, .0); spikes(T, r * .95, 12, .46, 1.35, .25, .10); spikes(T, r * 1.04, 7, .42, 3.3, -1.0, .30); spikes(T, r * .96, 11, .34, .95, -2.2, .25); return shut(g)
def hook():
    """最远那根肋的梢头弯过来，像挂灯的钩：圆台就吊在上头。"""
    i = 11; Z = float(p.top(i)); B = p.wall(i, Z, p.PROUD); d = B - p.wall(i, Z - 2, p.PROUD); H = p.HUB + [0, 0, 5.6]; C = curve(np.array([p.wall(i, Z - 5, p.PROUD), p.wall(i, Z - 2, p.PROUD), B, B + unit(d) * 5.0 + [0, -1.2, 1.2], (B + H) / 2 + [2.2, 0, 7.2], H + [1.0, 3.2, 5.6], H + [.2, .9, 3.2], H]), 26); T = unit(np.gradient(C, axis=0)); side = unit(np.cross(T, A(0, 0, 1))); r = np.linspace(.62, .34, len(C)); g = M()
    for a in range(3): q = a * TAU / 3 + np.linspace(0, 2.4, len(C)); n = unit(np.cross(side, T)); g.put(rod(C + (side * np.cos(q)[:, None] + n * np.sin(q)[:, None]) * (r * .62)[:, None], r * .60, 7))
    return g
