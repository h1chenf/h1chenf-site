"""大殿：一只罩在管风琴外头的大灯罩。柱子是罩子的骨，一根根往上收到顶上的圆孔；骨与骨之间绷着灯罩纸，光从骨边漏进来。
每种间、每种柱只做一份，按 plan 里的位置摆。返回 {名字: ([(网格, 材质)], [(3×3 轴, 原点), ...])}。"""
import math, numpy as np
import plan as p, kit as k, hall, carve as c
from plan import R, ZCAP, ZWALL, ZRING, RRING, WALL, PLAT, DAIS, STEP, TREAD, Y1, Y2, YC
from carve import ball, lace, crest
from kit import M, A, unit, rng, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d, noise1
SILL, WAIN = 5.3, 4.55                                  # 窗台、墙裙多高
WIN = {'直': dict(w=4.1, z0=SILL, zs=25.2, zt=32.8, n=3), '弯': dict(w=5.9, z0=SILL, zs=25.2, zt=33.2, n=4)}
ID = (np.eye(3), np.zeros(3))
HOOPS = (29.2, 33.0, 36.6, 38.9, 40.6)                 # 灯罩上一圈圈的箍有多高
OPEN = {'直': 6.3, '弯': 8.9}                            # 墙上那道拱多宽


def prof(n=40):
    """肋上均匀取的点：(离中轴多远, 高)。"""
    P = p._P; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); return np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])


# ---------- 柱和肋 ----------
def column():
    """一束柱：每根小柱各有各的座和两道腰箍，柱脚八面各刻一排小焰，柱头两层焰叶。局部 x 朝殿心。"""
    w, sv = M(), M(); z0, z1 = PLAT, ZCAP - .1; at = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a))); UP = A(0, 0, 1)
    w.put(lathe([(.64, z0), (.64, z1)], 20)); big = ((0, .25, .72), (48, .21, .72), (-48, .21, .72), (92, .25, .72), (-92, .25, .72), (140, .2, .7), (-140, .2, .7)); ft = z0 + 1.72
    for a, r, d in big + ((24, .085, .80), (-24, .085, .80), (70, .085, .80), (-70, .085, .80)):
        x, y = at(a, d); n = 12 if r > .1 else 8; w.put(tube([(x, y, z0 + 1.6), (x, y, z1 - 1.3)], r, n, up=(1, 0, 0))); w.put(lathe([(r * 1.5, 0), (r * 1.5, .09), (r * 1.22, .15), (r * 1.38, .23), (r * 1.22, .31), (r * 1.0, .40)], n), k.move((x, y, ft)))
        for z in (z0 + 8.6, z0 + 16.4): w.put(lathe([(r * .98, -.26), (r * 1.2, -.21), (r * 1.2, -.12), (r * 1.4, 0), (r * 1.2, .12), (r * 1.2, .21), (r * .98, .26)], n, close=True), k.move((x, y, z)))
    sv.put(tube([(1.03, 0, z0 + 1.75), (1.03, 0, z1 + .4)], .07, 10, up=(1, 0, 0)))                                                               # 正面一根细银柱，一直通到肋上
    w.put(lathe([(1.66, -.05), (1.66, z0 - .24), (1.72, z0 - .20), (1.72, z0 - .10), (1.62, z0 - .04), (1.58, z0)], 8, math.pi / 8)); w.put(lathe([(1.50, z0), (1.50, z0 + .30), (1.43, z0 + .36), (1.43, z0 + .42), (1.30, z0 + .50), (1.30, z0 + 1.16), (1.40, z0 + 1.22), (1.40, z0 + 1.32), (1.24, z0 + 1.42), (1.28, z0 + 1.50), (1.22, z0 + 1.60), (1.16, z0 + 1.74)], 8, math.pi / 8))
    for i in range(8):                                                                                 # 柱脚八面，每面三朵小焰
        a = 45 * i; d = A(*at(a, 1), 0); F = k.frame(d * 1.30 * math.cos(math.pi / 8), A(-d[1], d[0], 0), -d, UP); [(w.put(rim(resample(flame(.27, .54, 11, (x, z0 + .56)), .06), .017, 0, 6), F), w.put(c.spike(.10, .24, .3), lambda V, x=x, F=F: F(V + [x, 0, z0 + .66]))) for x in (-.31, 0, .31)]
    w.put(lathe([(.86, z1 - 1.78), (1.03, z1 - 1.73), (1.03, z1 - 1.62), (.92, z1 - 1.56), (.90, z1 - 1.0), (1.0, z1 - .55), (1.17, z1 - .24), (1.32, z1 - .08), (1.42, z1 - .02), (1.42, z1 + .09), (1.35, z1 + .14), (1.35, z1 + .22), (1.45, z1 + .27), (1.45, z1 + .37), (1.30, z1 + .43), (1.0, z1 + .45)], 24)); q = np.radians(np.arange(0, 360, 7.5)); w.put(c.beads(np.c_[1.06 * np.cos(q), 1.06 * np.sin(q), 0 * q + z1 - 1.675], .17, .052, True))
    for r, z, ww, hh, lean, o in ((.93, -1.55, .40, .82, .10, 0), (.96, -1.18, .46, 1.12, .30, 15)):                                          # 柱头：底下一圈矮的，上头一圈高的，错开半片，叶尖往外翻
        q = c.leaf(ww, hh, .62, 9); [w.put(q, k.frame((*at(a + o, r), z1 + z), A(-math.sin(math.radians(a + o)), math.cos(math.radians(a + o)), 0), -A(*at(a + o, 1), 0), unit(A(*at(a + o, lean), 1)))) for a in range(0, 360, 30)]
    return [(w, '石'), (sv, '银')]


def rib(pt, d, n=44):
    """一根肋：从柱头到圆孔。pt 柱心，d 朝殿心。世界坐标。"""
    st, sv = M(), M(); r, z = prof(n); D = A(*d, 0); P = A(*pt, 0) + D * (R - r)[:, None] + A(0, 0, 1) * z[:, None]; T = unit(np.gradient(P, axis=0)); N = D * T[:, 2:3] - A(0, 0, 1) * (T @ D)[:, None]; S = np.cross(D, A(0, 0, 1)); s = np.linspace(1, .55, n)
    st.put(sweep(P + N * .16, rect(.60, .84, .10), up=N, scale=s)); st.put(tube(P + N * .62 * s[:, None], .20 * s, 12, up=N)); sv.put(tube(P + N * .86 * s[:, None], .075 * s, 8, up=N))
    for q in (-1, 1): st.put(tube(P + N * .34 * s[:, None] + S * q * .33 * s[:, None], .10 * s, 8, up=N))
    for z_ in HOOPS: i = int(np.argmin(np.abs(z - z_))); e = s[i]; F = k.frame(P[i] + N[i] * .60 * e, S, N[i], T[i]); st.put(lathe(A([.19, -.34], [.27, -.28], [.27, -.18], [.36, -.06], [.36, .06], [.27, .18], [.27, .28], [.19, .34]) * [e, 1], 14, close=True), F); st.put(c.leaf(.34 * e, .80, .5, 9), k.frame(P[i] + N[i] * .84 * e - T[i] * .30, S, -N[i], -T[i]))                    # 灯罩的箍在这里系到骨上，结底下垂一片焰叶
    return [(st, '骨'), (sv, '银')]


# ---------- 一间：灯罩纸、墙、窗 ----------
def fine(w, h, n=24, c=(0, 0), lean=0.0):
    """和 kit.flame 一样的烛焰轮廓，底下圆的那一段点更密，大的窗花凑近看也没有折角。"""
    t = np.linspace(0, 1, n) ** 1.7; f = t ** .5 * (1 - t) ** 1.12; f = f / f.max() * w / 2; x = lean * h * t ** 2
    return np.vstack([np.stack([x + f, t * h], 1), np.stack([x - f, t * h], 1)[1:-1][::-1]]) + np.asarray(c, float)


def vault(b):
    """两根肋之间的灯罩纸。b.local 坐标。纸在肋边上亮一点（光从骨缝里漏）。"""
    r, z = prof(44); w = OPEN[b.kind]; L = b.L / 2; rr = (p.R * math.cos(math.radians(15)) + WALL if b.kind == '弯' else R + WALL); ridge = RRING + (p.ridge_r(z) - RRING) * (rr - RRING) / (R + WALL - RRING); d = b.local(np.array([*(b.d0), 0]) + b.o); pa, tr, sv = M(), M(), M()
    rib_ = A(-L, 0, 0) + d * (R - r)[:, None] + A(0, 0, 1) * z[:, None]; low = z < ZWALL; out = np.where(low[:, None], np.c_[-hall.archw(z, w, ZCAP, ZWALL), 0 * z + WALL, z], np.c_[0 * z, rr - ridge * 1.0 - (rr - WALL), z]); out[~low, 1] = WALL - (rr - ridge[~low]) * 1.0
    s = np.r_[0, .03, np.linspace(.09, 1, 10)]; X = rib_[:, None] + (out - rib_)[:, None] * s[None, :, None]; wd = np.linalg.norm(out - rib_, axis=1); b_ = np.sin(np.pi * s)[None] * (.055 * wd)[:, None]; X[..., 2] += b_ * .8; X[..., 1] += b_ * .6; c = 1 + .32 * np.exp(-(s[None] * wd[:, None]) / .55); pa.put(M().add(*_g(X), c.ravel()))
    q = ~low; tr.put(tube(out[q] - [0, .06, .12], np.linspace(.17, .10, q.sum()), 8)); lv = [0] + [int(np.argmin(np.abs(z - z0))) for z0 in HOOPS] + [len(z) - 1]; sa, ia = s, np.arange(len(z))
    def on(a, b, up=.09):                                                                              # 灯罩纸上的点：a 从肋（0）到脊（1），b 第几圈
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); i = np.clip(b.astype(int), 0, len(z) - 2); f = (b - i)[..., None]; R_ = lambda r_: np.stack([np.stack([np.interp(a_, sa, X[r, :, e]) for e in range(3)]) for a_, r in zip(a.ravel(), r_.ravel())]).reshape(*a.shape, 3); return R_(i) * (1 - f) + R_(i + 1) * f - A(0, up * .75, up)
    for i, z0 in zip(lv[1:-1], HOOPS): sv.put(tube(X[i] - [0, .10, .10], .05, 6))                                                          # 一圈圈的箍
    for n_, (i0, i1) in enumerate(zip(lv[:-1], lv[1:])):                                               # 箍和箍之间，每格灯罩纸上一朵焰形的骨，里头再一朵小的，尖上一颗珠
        if n_ < 1 or i1 - i0 < 2: continue
        for w_, u0, u1, r_ in ((.76, .03, .985, .050), (.40, .12, .66, .030)): F = resample(fine(w_, u1 - u0, 24, (.52, u0)), .07); P = on(F[:, 0], i0 + (i1 - i0) * F[:, 1]); wd_ = float(np.linalg.norm(X[i0, -1] - X[i0, 0])); tr.put(sweep(P, circle(r_ * min(1, .45 + wd_ / 7), 6), up=(0, -.6, -.8), closed=True))
        tr.put(ball(.085, 8), k.move(on(.52, i0 + (i1 - i0) * .985)))
    pa, tr, sv = (M().put(x).put(x, k.mirror_x) for x in (pa, tr, sv)); tr.put(lathe([(.02, -1.0), (.14, -.86), (.10, -.70), (.30, -.42), (.42, -.12), (.40, .16), (.20, .40)], 12), k.move((0, WALL - .10, ZWALL - .02)))                                  # 墙拱尖上的坠子，盖住几条肋碰头的地方
    return [(pa, '纸'), (tr, '骨'), (sv, '银')]


def _g(X): g = k.grid(X); V, Q, _, _ = g.arrays(); return V, Q


HEAD = {3: [(0, 25.32, 1.36, 5.65, 0), (1.27, 24.18, .98, 4.1, -.05), (.72, 23.72, .33, 1.45, 0), (1.80, 23.25, .25, 1.3, 0), (.88, 28.42, .44, 1.8, -.10)],
        4: [(0, 24.85, 1.70, 6.4, 0), (1.86, 24.25, 1.42, 5.0, -.08), (1.60, 23.05, .30, 1.15, 0), (2.62, 23.2, .29, 1.6, 0), (.98, 28.55, .50, 2.1, -.12)]}      # 窗头的焰：(离中线, 脚在多高, 宽, 高, 往里歪)


def tracery(w, z0, zs, zt, n):
    """一扇窗的花格：两层长格，每格收成焰尖；窗头一朵大焰，两边一朵朵小的把空处填满。返回一个个洞，前 2n 个是长格。"""
    m = .17; lw = (w - m * (n + 1)) / n; X = [(-w / 2 + m + lw / 2 + i * (lw + m)) for i in range(n)]; mid = z0 + (zs - z0) * .47; H = []
    for x in X: q = abs(x) / (w / 2); top = zs - .2 - 2.1 * q ** 1.5; H.append(flame_arch(lw, z0 + .18, mid - 1.5, mid - .05, 18, x)); H.append(flame_arch(lw, mid + .30, top - 1.5, top, 18, x))
    H += [fine(.25, .76, 16, ((a + b) / 2, mid - .90)) for a, b in zip(X[:-1], X[1:])]                 # 下层两格之间的三角里也开一朵小的
    for x, z, a, h, l in HEAD[n]:
        for q in ((-1, 1) if x else (1,)): F = fine(a, h, 30 if h > 3 else 20, (0, z), l) + [x, 0]; H.append(F if q > 0 else (F * [-1, 1])[::-1])
    return H


def wall(b):
    """墙、窗、墙裙。局部坐标：u 沿墙，v 往外。"""
    w = WIN[b.kind]; ww, z0, zs, zt, n = w['w'], w['z0'], w['zs'], w['zt'], w['n']; st, sv, bs, gl, dk = (M() for _ in range(5)); L = b.L; O = flame_arch(OPEN[b.kind] + .3, PLAT, ZCAP, ZWALL + .5, 22); E = L / 2 + .36; O[0, 0] = O[-1, 0] = -E; O[1, 0] = E; O = np.vstack([O[0], O[1], [E, ZCAP], O[2:-1], [-E, ZCAP]])
    big = [flame_arch(ww + 2 * d, z0 - .2 * d, zs, zt + 1.35 * d, 22) for d in (0, .42, .84)]
    wn = {'直': [-1.75, 0, 1.75], '弯': [-3.3, -1.1, 1.1, 3.3]}[b.kind]; ns = [flame_arch(1.25, PLAT + .75, 2.75, 4.05, 12, x) for x in wn]; UP = A(0, 0, 1)
    st.put(plate(resample(O, .7), [resample(big[2], .5)] + [resample(h, .22) for h in ns], .24, .30, 20), k.move((0, WALL + .12, 0)))
    for h, x in zip(ns, wn):                                                                           # 墙裙上的焰形龛：两圈线脚、一对小柱，里头一串叠焰
        st.put(rim(resample(h, .16), .055, WALL - .01, 8)); st.put(rim(resample(offset(h, .13), .16), .032, WALL - .01, 6)); V, T = tri2d(resample(offset(h, .06), .2), area=.03, minang=20); dk.add(np.c_[V[:, 0], np.full(len(V), WALL + .26), V[:, 1]], T); st.put(c.stack(.60, PLAT + .92, 3.55, 2, .026, WALL + .21, x))
        for e in (-1, 1): st.put(c.colonnette(1.30, .048, 9, 5, False), k.move((x + e * .725, WALL - .05, PLAT + .75)))
    for j in (1, 0): st.put(plate(resample(offset(big[j + 1], .55), .5), [resample(big[j], .35)], .32, .30, 20), k.move((0, WALL + .42 + .42 * (1 - j), 0)))
    for j, r in ((2, .15), (1, .12), (0, .11)):
        st.put(rim(resample(big[j], .4), r, WALL - .04 + .40 * (2 - j), 9)); sv.put(rim(resample(offset(big[j], r + .09), .5), .045, WALL - .03 + .40 * (2 - j), 6)); q = c.leaf(r * 2.0, r * 4.4, .6, 7)
        for e in (-1, 1): o = A(e * (ww / 2 + .42 * j), WALL - .04 + .40 * (2 - j), zs - .5); st.put(lathe([(r * .98, -.30), (r * 1.30, -.25), (r * 1.30, -.16), (r * 1.1, -.10), (r * 1.15, .25), (r * 1.6, .52), (r * 1.75, .60), (r * 1.75, .72), (r * .98, .78)], 10, close=True), k.move(o)); [st.put(q, k.frame(o + A(math.cos(a), math.sin(a), 0) * r * 1.05 + UP * -.08, A(-math.sin(a), math.cos(a), 0), -A(math.cos(a), math.sin(a), 0), UP)) for a in np.radians([-150, -90, -30])]          # 起拱的地方一圈焰叶
    H = tracery(ww, z0, zs, zt, n); yt = WALL + 1.12; bs.put(plate(resample(offset(big[0], .40), .35), [resample(q, .15) for q in H], .22, .05, 20), k.move((0, yt, 0)))
    for q in H: bs.put(rim(resample(q, .22), .045, yt - .12, 6))
    lw = (ww - .17 * (n + 1)) / n; yy = yt + .22; glow = lambda P: (lambda V, T: gl.add(np.c_[V[:, 0], np.full(len(V), yy - .015), V[:, 1]], T if _ccw(V, T) else T[:, ::-1], 1.07))(*tri2d(resample(P, .3)))
    for h in H[:2 * n]:                                                                                # 每格里头一串往上叠的烛焰，一朵的尖顶着上一朵的底，当中各垂一滴；焰里的窗纸比外头亮
        x = float(h[:, 0].mean()); a, e_ = float(h[:, 1].min()), float(h[:, 1].max()); m = max(2, round((e_ - a) / 2.0)); e = (e_ - a - .25) / m
        for i in range(m): F = fine(lw * .80, e * 1.02, 22, (x, a + .08 + e * i)); bs.put(rim(resample(F, .15), .030, yt - .05, 6)); glow(F); bs.put(rim(resample(fine(lw * .34, e * .50, 16, (x, a + .08 + e * (i + .16))), .1), .017, yt - .05, 5)); bs.put(c.ball(.055, 7), k.move((x, yt - .06, a + .08 + e * i)))
    mid = z0 + (zs - z0) * .47; bs.put(box((-ww / 2 - .05, yt - .22, mid + .05), (ww / 2 + .05, yt - .06, mid + .21), .04)); bs.put(c.crest(A([-ww / 2 + .1, yt - .15, mid + .20], [ww / 2 - .1, yt - .15, mid + .20]), lw / 4 + .04, .26, .10))                 # 两层之间的横档，上头立一排小焰
    for h in H[2 * n:]:
        f = h.mean(0); q = (h - f) * .60 + f - [0, .06 * np.ptp(h[:, 1])]; glow(h)
        if np.ptp(h[:, 1]) > 1.7: bs.put(rim(resample(q, .15), .030, yt - .04, 6)); bs.put(c.spike(np.ptp(q[:, 0]) * .30, np.ptp(q[:, 1]) * .42), k.move((float(q[0, 0]), yt - .04, float(q[:, 1].min()) + .2 * np.ptp(q[:, 1]))))
    for h in H[:2 * n]: x = float(h[:, 0].mean()); a, e_ = float(h[:, 1].min()), float(h[:, 1].max()); bs.put(hall.bars(lw, a, e_ - 1.45, e_, 1, 2.0, .016, x, yt + .03))
    pn = hall.panes(-ww / 2, ww / 2, z0, zt, ww, zs, 2 * n, 1.25, 7 + n); gl.put(pn, k.move((0, yy, 0)), .93)
    st.put(box((-L / 2, WALL - .34, WAIN - .05), (L / 2, WALL + .1, WAIN + .34), .08)); st.put(box((-L / 2, WALL - .24, WAIN - .20), (L / 2, WALL + .1, WAIN - .06), .04)); sv.put(tube([(-L / 2, WALL - .36, WAIN + .02), (L / 2, WALL - .36, WAIN + .02)], .045, 8)); B = A([-L / 2 + .9, WALL - .20, WAIN - .18], [L / 2 - .9, WALL - .20, WAIN - .18]); st.put(c.lace(B, .29, .27, .013))
    st.put(box((-L / 2, WALL - .20, PLAT), (L / 2, WALL + .1, PLAT + .42), .05)); st.put(box((-L / 2, WALL - .15, PLAT + .40), (L / 2, WALL + .1, PLAT + .54), .05)); st.put(box((-L / 2, WALL - .32, -.05), (L / 2, WALL + .2, PLAT + .03), .05))      # 墙裙的线脚，檐下一圈倒焰
    for x in {'直': (-2.62, -.875, .875, 2.62), '弯': (-4.4, -2.2, 0, 2.2, 4.4)}[b.kind]: st.put(c.colonnette(WAIN - .2 - PLAT - .5, .085, 10, 6), k.move((x, WALL - .11, PLAT + .52)))
    st.put(box((-ww / 2 - .9, WALL - .30, z0 - .42), (ww / 2 + .9, WALL + 1.2, z0 - .12), .06)); st.put(c.crest(A([-ww / 2 - .8, WALL - .20, z0 - .13], [ww / 2 + .8, WALL - .20, z0 - .13]), .36, .50, .15)); return [(st, '石'), (sv, '银'), (bs, '窗棂'), (gl, '窗光'), (dk, '石')]


def _ccw(V, T): a, b, d = V[T[0, 0]], V[T[0, 1]], V[T[0, 2]]; return (b[0] - a[0]) * (d[1] - a[1]) - (b[1] - a[1]) * (d[0] - a[0]) > 0


def ring():
    """顶上的圆孔：一圈箍，里头八根细辐，上头是天光。引线就是从这里垂下来的。"""
    st, sv, gl = M(), M(), M(); c = (0, YC, ZRING); prof_ = [(RRING - .28, -.35), (RRING + .10, -.55), (RRING + .42, -.40), (RRING + .50, -.05), (RRING + .30, .28), (RRING - .10, .38), (RRING - .30, .15), (RRING - .28, -.35)]; st.put(lathe(prof_[::-1], 48, close=True), k.move(c))
    for r, z, q in ((RRING - .34, -.30, .07), (RRING - .95, -.05, .045), (RRING - 1.7, .10, .04)): a = np.linspace(0, 2 * np.pi, 49)[:-1]; sv.put(sweep(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), 0 * a + c[2] + z], circle(q, 7), closed=True))
    for i in range(12): a = math.pi * i / 6; d = A(math.cos(a), math.sin(a), 0); sv.put(tube([A(*c) + d * .5 + [0, 0, .22], A(*c) + d * (RRING - .3) - [0, 0, .28]], .035, 6))
    q = np.linspace(0, 2 * np.pi, 73)[:-1]; E = lambda r, z: np.c_[c[0] + r * np.cos(q), c[1] + r * np.sin(q), 0 * q + c[2] + z]; st.put(lace(E(RRING + .16, -.52), .72, 1.05, .055, 1, True)); st.put(crest(E(RRING - .30, .15), .36, .45, None, -1, True))                 # 箍底下挂一圈倒焰
    gl.put(lathe([(0, 1.6), (4.6, 1.4), (6.4, -.2)], 32), k.move((c[0], c[1], c[2] + 1.0))); return [(st, '骨'), (sv, '银'), (gl, '窗光')]


def crown():
    """直的那一段，屋脊正当中一条通长的脊：两边的灯罩纸收在它上头。"""
    y0, y1 = p.STRAIGHT[-1] - .4, YC - RRING - .1; m = M(); w, r_ = RRING + .15, RRING + .30; m.put(box((-w, y0, ZRING + .1), (w, y1, ZRING + .5), .1)); on = lambda x: YC - math.sqrt(r_ ** 2 - x ** 2)
    O = np.vstack([[[-w, y1 - .2], [w, y1 - .2]], [[x, on(x)] for x in np.linspace(w, -w, 33)]]); m.put(plate(O, th=.36), lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1) + [0, 0, ZRING + .3])                               # 接到圆孔的箍上，两个角不漏天光
    [m.put(tube([(x, y0, ZRING), (x, max(y1, on(x)), ZRING)], r, 9)) for x, r in ((0, .28), (-RRING, .20), (RRING, .20), (-1.3, .12), (1.3, .12))]; [m.put(lathe([(.02, -1.5), (.16, -1.32), (.09, -1.12), (.34, -.74), (.55, -.30), (.50, .0), (.62, .10), (.62, .24), (.30, .34)], 14), k.move((0, y, ZRING - .05))) for y in p.STRAIGHT if y0 < y < y1]; return [(m, '骨')]


# ---------- 地 ----------
def slab(O, z0, z1, over=.045, r=.035):
    """一块平放的石板：O 是俯视轮廓（逆时针），上沿往外挑一点、倒圆。"""
    O = resample(O, .5); up = lambda V: np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); m = M(); t = .07; m.put(plate(offset(O, over - r), th=t), lambda V: up(V) + [0, 0, z1 - t / 2]); n = len(O); B = np.vstack([np.c_[O, np.full(n, z0)], np.c_[O, np.full(n, z1 - t * .8)]]); i = np.arange(n); j = (i + 1) % n
    m.add(B, np.stack([i, j, j + n, i + n], 1)); P = np.c_[offset(O, over - r), np.full(n, z1 - r)]; m.put(sweep(P, circle(r, 8), closed=True)); return m


def rrect(x, y0, y1, r, n=7):
    """前面两个角是圆的方块（俯视，逆时针），左右对称。"""
    a = np.linspace(0, np.pi / 2, n); R_ = np.c_[x - r + r * np.sin(a), y0 + r - r * np.cos(a)]; return np.vstack([R_, [[x, y1], [-x, y1]], (R_ * [-1, 1])[::-1]])


def ground():
    """地砖斜着铺（和图上一样是菱形格），每块带一圈内线；两侧五级台阶上到后半截，当中八级上到祭台。"""
    dk, lt, sv, st, bs = (M() for _ in range(5)); s = 3.3; d = s / math.sqrt(2)
    for i in range(-18, 19):
        for j in range(-18, 19):
            x, y = (i - j) * d, (i + j) * d
            if not (-22 < x < 22 and -9.5 < y < 13.4): continue
            q = s / 2 - .007; b = .012; sq = lambda e, z: A([0, -e * math.sqrt(2), z], [e * math.sqrt(2), 0, z], [0, e * math.sqrt(2), z], [-e * math.sqrt(2), 0, z]) + [x, y, 0]; V = np.vstack([sq(q, -.03), sq(q, -b), sq(q - b, 0)]); F = np.array([[a * 4 + c, a * 4 + (c + 1) % 4, (a + 1) * 4 + (c + 1) % 4, (a + 1) * 4 + c] for a in range(2) for c in range(4)] + [[8, 9, 10, 11]]); (dk if (i + j) % 2 else lt).add(V, F, np.repeat([.52, .68, 1.0], 4))
            if (i + j) % 2: e = q - .24; P = sq(e, .0015); sv.put(sweep(P, rect(.028, .004), closed=True))
    bs.put(box((-24, -9.5, -.2), (24, 13.5, -.009))); wall_ = R + 1.6
    for i in range(5): st.put(slab(A([-wall_, Y2 + TREAD * i], [wall_, Y2 + TREAD * i], [wall_, Y2 + TREAD * i + .9 if i < 4 else YC + R + 2], [-wall_, Y2 + TREAD * i + .9 if i < 4 else YC + R + 2]), 0, STEP * (i + 1)))
    for i in range(8): st.put(slab(rrect(7.75 - .27 * i, Y1 + TREAD * i, 14.0, 1.15), 0, STEP * (i + 1)))
    for i in range(8): a = np.linspace(0, np.pi / 2, 12); x, y, r = 7.75 - .27 * i - .13, Y1 + TREAD * i + .13, 1.02; R_ = np.c_[x - r + r * np.sin(a), y + r - r * np.cos(a)]; L = np.vstack([[[x, y + r + .5]], R_[::-1], (R_ * [-1, 1]), [[-x, y + r + .5]]]); sv.put(sweep(np.c_[L, np.full(len(L), STEP * (i + 1) + .0015)], rect(.022, .004)))                    # 每级踏面嵌一道细银线
    st.put(slab(rrect(11.7, 12.9, 24.5, 1.8), 0, DAIS - .004)); return [(dk, '地深'), (lt, '地浅'), (sv, '银线'), (st, '石阶'), (bs, '缝')]


def parts():
    P = {}; B = p.bays(); proto = {}
    for b in B:
        if b.kind not in proto: proto[b.kind] = (b, vault(b), wall(b))
    for kd, (b, v, w) in proto.items(): at = [x.mat() for x in B if x.kind == kd]; P['穹顶_' + kd] = (v, at); P['窗墙_' + kd] = (w, at)
    C = p.columns(); fr = lambda c, d: (np.stack([A(*d, 0), np.cross(A(0, 0, 1), A(*d, 0)), A(0, 0, 1)], 1), A(*c, 0)); P['柱'] = (column(), [fr(c, d) for c, d in C])
    P['肋'] = (rib((0, 0), A(1, 0)), [fr(c, d) for c, d in C]); P['圆孔'] = (ring(), [ID]); P['屋脊'] = (crown(), [ID]); P['地面'] = (ground(), [ID]); return P


if __name__ == '__main__':
    import time
    t = time.time(); P = parts(); n = 0
    for x, (L, at) in P.items():
        for m, ma in L: V, Q, T, _ = m.arrays(); n += (len(Q) * 2 + len(T)) * len(at); print(x, ma, len(V), '点', len(Q) * 2 + len(T), '三角 ×', len(at), V.min(0).round(1), V.max(0).round(1))
    print('共', n, '三角', round(time.time() - t, 1), 's')
