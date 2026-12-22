"""大殿：一只罩在管风琴外头的大灯罩。柱子是罩子的骨，一根根往上收到顶上的圆孔；骨与骨之间绷着灯罩纸，光从骨边漏进来。
每种间、每种柱只做一份，按 plan 里的位置摆。返回 {名字: ([(网格, 材质)], [(3×3 轴, 原点), ...])}。"""
import math, numpy as np
import plan as p, kit as k, hall
from plan import R, ZCAP, ZWALL, ZRING, RRING, WALL, PLAT, DAIS, STEP, TREAD, Y1, Y2, YC
from kit import M, A, unit, rng, sweep, tube, lathe, box, rect, circle, flame, flame_arch, plate, rim, offset, resample, tri2d, noise1
SILL, WAIN = 5.3, 4.55                                  # 窗台、墙裙多高
WIN = {'直': dict(w=4.1, z0=SILL, zs=25.2, zt=32.8, n=3), '弯': dict(w=5.9, z0=SILL, zs=25.2, zt=33.2, n=4)}
ID = (np.eye(3), np.zeros(3))
OPEN = {'直': 6.3, '弯': 8.9}                            # 墙上那道拱多宽


def prof(n=40):
    """肋上均匀取的点：(离中轴多远, 高)。"""
    P = p._P; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.linspace(0, s[-1], n); return np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])


# ---------- 柱和肋 ----------
def column():
    """一束柱。局部 x 朝殿心。"""
    w, sv, dk = M(), M(), M(); z0, z1 = PLAT, ZCAP - .1; at = lambda a, r: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    w.put(lathe([(.64, z0), (.64, z1)], 20))
    for a, r, d in ((0, .25, .72), (48, .21, .72), (-48, .21, .72), (92, .25, .72), (-92, .25, .72), (140, .2, .7), (-140, .2, .7)): x, y = at(a, d); w.put(tube([(x, y, z0 + 1.6), (x, y, z1)], r, 12, up=(1, 0, 0)))
    for a, r, d in ((24, .085, .80), (-24, .085, .80), (70, .085, .80), (-70, .085, .80)): x, y = at(a, d); w.put(tube([(x, y, z0 + 1.6), (x, y, z1)], r, 8, up=(1, 0, 0)))
    sv.put(tube([(1.03, 0, z0 + 1.6), (1.03, 0, z1 + .4)], .085, 10, up=(1, 0, 0)))                                                              # 正面一根细银柱，一直通到肋上
    w.put(lathe([(1.66, -.05), (1.66, z0 - .10), (1.58, z0)], 8, math.pi / 8)); w.put(lathe([(1.50, z0), (1.50, z0 + .34), (1.42, z0 + .42), (1.30, z0 + .50), (1.30, z0 + 1.12), (1.38, z0 + 1.20), (1.38, z0 + 1.30), (1.20, z0 + 1.42), (1.24, z0 + 1.52), (1.12, z0 + 1.66), (.98, z0 + 1.78)], 8, math.pi / 8))
    w.put(lathe([(.86, z1 - 1.25), (1.02, z1 - 1.20), (1.02, z1 - 1.08), (.90, z1 - 1.02), (.92, z1 - .75), (1.05, z1 - .40), (1.24, z1 - .16), (1.34, z1 - .06), (1.42, z1), (1.42, z1 + .22), (1.30, z1 + .30), (1.0, z1 + .32)], 16, math.pi / 16))
    for i in range(16): a = 22.5 * i; x, y = at(a, .97); w.put(leaf(.30, .86), k.frame((x, y, z1 - 1.02), A(-math.sin(math.radians(a)), math.cos(math.radians(a)), 0), -A(math.cos(math.radians(a)), math.sin(math.radians(a)), 0), A(0, 0, 1)))   # 柱头一圈烛焰叶
    return [(w, '石'), (sv, '银')]


def leaf(w, h):
    """一片往外卷的烛焰叶，底在原点，正面朝 -y。"""
    t = np.linspace(0, 1, 7)[:, None]; s = np.linspace(-1, 1, 5)[None]; f = np.sqrt(np.clip(t, .03, 1)) * (1 - t) ** .8 * 1.75; return k.grid(np.stack(np.broadcast_arrays(s * f * w / 2, -(.02 + .30 * w / .3 * t ** 2.4) - .05 * (1 - s * s) * (1 - t), t * h), -1).transpose(1, 0, 2)[::-1])


def rib(pt, d, n=44):
    """一根肋：从柱头到圆孔。pt 柱心，d 朝殿心。世界坐标。"""
    st, sv = M(), M(); r, z = prof(n); D = A(*d, 0); P = A(*pt, 0) + D * (R - r)[:, None] + A(0, 0, 1) * z[:, None]; T = unit(np.gradient(P, axis=0)); N = D * T[:, 2:3] - A(0, 0, 1) * (T @ D)[:, None]; S = np.cross(D, A(0, 0, 1)); s = np.linspace(1, .55, n)
    st.put(sweep(P + N * .16, rect(.60, .84, .10), up=N, scale=s)); st.put(tube(P + N * .62 * s[:, None], .20 * s, 12, up=N)); sv.put(tube(P + N * .86 * s[:, None], .075 * s, 8, up=N))
    for q in (-1, 1): st.put(tube(P + N * .34 * s[:, None] + S * q * .33 * s[:, None], .10 * s, 8, up=N))
    return [(st, '骨'), (sv, '银')]


# ---------- 一间：灯罩纸、墙、窗 ----------
def vault(b):
    """两根肋之间的灯罩纸。b.local 坐标。纸在肋边上亮一点（光从骨缝里漏）。"""
    r, z = prof(44); w = OPEN[b.kind]; L = b.L / 2; rr = (p.R * math.cos(math.radians(15)) + WALL if b.kind == '弯' else R + WALL); ridge = RRING + (p.ridge_r(z) - RRING) * (rr - RRING) / (R + WALL - RRING); d = b.local(np.array([*(b.d0), 0]) + b.o); pa, tr, sv = M(), M(), M()
    rib_ = A(-L, 0, 0) + d * (R - r)[:, None] + A(0, 0, 1) * z[:, None]; low = z < ZWALL; out = np.where(low[:, None], np.c_[-hall.archw(z, w, ZCAP, ZWALL), 0 * z + WALL, z], np.c_[0 * z, rr - ridge * 1.0 - (rr - WALL), z]); out[~low, 1] = WALL - (rr - ridge[~low]) * 1.0
    s = np.r_[0, .03, np.linspace(.09, 1, 10)]; X = rib_[:, None] + (out - rib_)[:, None] * s[None, :, None]; wd = np.linalg.norm(out - rib_, axis=1); b_ = np.sin(np.pi * s)[None] * (.055 * wd)[:, None]; X[..., 2] += b_ * .8; X[..., 1] += b_ * .6; c = 1 + .32 * np.exp(-(s[None] * wd[:, None]) / .55); pa.put(M().add(*_g(X), c.ravel()))
    m = len(s) // 2 + 1
    tr.put(tube(X[:, m] - [0, .10, .08], np.linspace(.085, .05, len(z)), 7)); q = ~low; tr.put(tube(out[q] - [0, .06, .12], np.linspace(.17, .10, q.sum()), 8))
    for z0 in (29.2, 33.0, 36.6, 38.9, 40.6): i = int(np.argmin(np.abs(z - z0))); sv.put(tube(X[i] - [0, .10, .10], .05, 6))                                    # 灯罩上一圈圈的箍
    pa, tr, sv = (M().put(x).put(x, k.mirror_x) for x in (pa, tr, sv)); tr.put(lathe([(.02, -1.0), (.14, -.86), (.10, -.70), (.30, -.42), (.42, -.12), (.40, .16), (.20, .40)], 12), k.move((0, WALL - .10, ZWALL - .02)))                                  # 墙拱尖上的坠子，盖住几条肋碰头的地方
    return [(pa, '纸'), (tr, '骨'), (sv, '银')]


def _g(X): g = k.grid(X); V, Q, _, _ = g.arrays(); return V, Q


def tracery(w, z0, zs, zt, n):
    """一扇窗的花格：两层长格，每格收成焰尖；窗头一朵大焰，两边几朵小的。返回 (外框, 洞)。"""
    m = .17; lw = (w - m * (n + 1)) / n; X = [(-w / 2 + m + lw / 2 + i * (lw + m)) for i in range(n)]; mid = z0 + (zs - z0) * .47; H = []; h = zt - zs
    for x in X: q = abs(x) / (w / 2); top = zs - .2 - 2.1 * q ** 1.5; H.append(flame_arch(lw, z0 + .18, mid - 1.5, mid - .05, 9, x)); H.append(flame_arch(lw, mid + .30, top - 1.5, top, 9, x))
    H += [flame(w * .30, h * .70, 16, (0, zs + .12))] + [flame(w * .155, h * .40, 12, (q * w * .245, zs - .55 + .35 * (n == 3)), -q * .05) for q in (-1, 1)] + [flame(w * .085, h * .20, 10, (q * w * .145, zs - .28 + .1 * (n == 3)), 0) for q in ()]
    return H


def wall(b):
    """墙、窗、墙裙。局部坐标：u 沿墙，v 往外。"""
    w = WIN[b.kind]; ww, z0, zs, zt, n = w['w'], w['z0'], w['zs'], w['zt'], w['n']; st, sv, tr, gl, dk, bs = (M() for _ in range(6)); L = b.L; O = flame_arch(OPEN[b.kind] + .3, PLAT, ZCAP, ZWALL + .5, 22); E = L / 2 + .36; O[0, 0] = O[-1, 0] = -E; O[1, 0] = E; O = np.vstack([O[0], O[1], [E, ZCAP], O[2:-1], [-E, ZCAP]])
    big = [flame_arch(ww + 2 * d, z0 - .2 * d, zs, zt + 1.35 * d, 22) for d in (0, .42, .84)]
    wn = {'直': [-1.75, 0, 1.75], '弯': [-3.3, -1.1, 1.1, 3.3]}[b.kind]; ns = [flame_arch(1.25, PLAT + .75, 2.75, 4.05, 10, x) for x in wn]
    st.put(plate(resample(O, .9), [resample(big[2], .6)] + [resample(h, .3) for h in ns], .24, 1.4, 20), k.move((0, WALL + .12, 0)))
    for h in ns: sv.put(rim(resample(h, .2), .045, WALL - .02, 6)); V, T = tri2d(offset(h, .35)); dk.add(np.c_[V[:, 0], np.full(len(V), WALL + .34), V[:, 1]], T)
    for j in (1, 0): st.put(plate(resample(offset(big[j + 1], .55), .7), [resample(big[j], .5)], .32), k.move((0, WALL + .42 + .42 * (1 - j), 0)))
    for j, r in ((2, .15), (1, .12), (0, .11)): st.put(rim(resample(big[j], .4), r, WALL - .04 + .40 * (2 - j), 9)); sv.put(rim(resample(offset(big[j], r + .09), .5), .045, WALL - .03 + .40 * (2 - j), 6))
    H = tracery(ww, z0, zs, zt, n); yt = WALL + 1.12; bs.put(plate(resample(offset(big[0], .40), .4), [resample(q, .18) for q in H], .22), k.move((0, yt, 0)))
    for q in H: bs.put(rim(resample(q, .3), .045, yt - .12, 6))
    lw = (ww - .17 * (n + 1)) / n
    for h in H[:2 * n]:                                                                                # 每格里头一串往上叠的烛焰，一朵的尖顶着上一朵的底
        x = float(h[:, 0].mean()); a, c = float(h[:, 1].min()), float(h[:, 1].max()); m = max(2, round((c - a) / 2.0)); e = (c - a - .25) / m; [bs.put(rim(resample(flame(lw * .80, e * 1.02, 12, (x, a + .08 + e * i)), .17), .030, yt - .05, 6)) for i in range(m)]
    for h in H[2 * n:]: f = h.mean(0); bs.put(rim(resample((h - f) * .62 + f - [0, .1], .2), .035, yt - .04, 6))
    for h in H[:2 * n]: x = float(h[:, 0].mean()); a, c = float(h[:, 1].min()), float(h[:, 1].max()); bs.put(hall.bars(lw, a, c - 1.45, c, 1, 2.0, .020, x, yt + .03))
    yy = yt + .22; pn = hall.panes(-ww / 2, ww / 2, z0, zt, ww, zs, 2 * n, 1.25, 7 + n); gl.put(pn, k.move((0, yy, 0)))
    st.put(box((-L / 2, WALL - .34, WAIN - .05), (L / 2, WALL + .1, WAIN + .34), .08)); sv.put(tube([(-L / 2, WALL - .36, WAIN + .02), (L / 2, WALL - .36, WAIN + .02)], .06, 8)); st.put(box((-L / 2, WALL - .20, PLAT), (L / 2, WALL + .1, PLAT + .5), .06)); st.put(box((-L / 2, WALL - .32, -.05), (L / 2, WALL + .2, PLAT + .03), .05))      # 墙裙的线脚
    for x in {'直': (-2.62, -.875, .875, 2.62), '弯': (-4.4, -2.2, 0, 2.2, 4.4)}[b.kind]: st.put(tube([(x, WALL - .10, PLAT + .5), (x, WALL - .10, WAIN)], .10, 9))
    st.put(box((-ww / 2 - .9, WALL - .30, z0 - .42), (ww / 2 + .9, WALL + 1.2, z0 - .12), .06)); return [(st, '石'), (sv, '银'), (bs, '窗棂'), (gl, '窗光'), (dk, '暗')]


def ring():
    """顶上的圆孔：一圈箍，里头八根细辐，上头是天光。引线就是从这里垂下来的。"""
    st, sv, gl = M(), M(), M(); c = (0, YC, ZRING); prof_ = [(RRING - .28, -.35), (RRING + .10, -.55), (RRING + .42, -.40), (RRING + .50, -.05), (RRING + .30, .28), (RRING - .10, .38), (RRING - .30, .15), (RRING - .28, -.35)]; st.put(lathe(prof_[::-1], 48, close=True), k.move(c))
    for r, z, q in ((RRING - .34, -.30, .07), (RRING - .95, -.05, .045), (RRING - 1.7, .10, .04)): a = np.linspace(0, 2 * np.pi, 49)[:-1]; sv.put(sweep(np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), 0 * a + c[2] + z], circle(q, 7), closed=True))
    for i in range(12): a = math.pi * i / 6; d = A(math.cos(a), math.sin(a), 0); sv.put(tube([A(*c) + d * .5 + [0, 0, .22], A(*c) + d * (RRING - .3) - [0, 0, .28]], .035, 6))
    gl.put(lathe([(0, 1.6), (4.6, 1.4), (6.4, -.2)], 32), k.move((c[0], c[1], c[2] + 1.0))); return [(st, '骨'), (sv, '银'), (gl, '窗光')]


def crown():
    """直的那一段，屋脊正当中一条通长的脊：两边的灯罩纸收在它上头。"""
    y0, y1 = p.STRAIGHT[-1] - .4, YC - RRING - .1; m = M(); m.put(box((-RRING - .15, y0, ZRING + .1), (RRING + .15, y1, ZRING + .5), .1)); [m.put(tube([(x, y0, ZRING), (x, y1, ZRING)], r, 9)) for x, r in ((0, .28), (-RRING, .20), (RRING, .20), (-1.3, .12), (1.3, .12))]; return [(m, '骨')]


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
            q = s / 2 - .012; b = .018; sq = lambda e, z: A([0, -e * math.sqrt(2), z], [e * math.sqrt(2), 0, z], [0, e * math.sqrt(2), z], [-e * math.sqrt(2), 0, z]) + [x, y, 0]; V = np.vstack([sq(q, -.03), sq(q, -b), sq(q - b, 0)]); F = np.array([[a * 4 + c, a * 4 + (c + 1) % 4, (a + 1) * 4 + (c + 1) % 4, (a + 1) * 4 + c] for a in range(2) for c in range(4)] + [[8, 9, 10, 11]]); (dk if (i + j) % 2 else lt).add(V, F, np.repeat([.30, .40, 1.0], 4))
            if (i + j) % 2: e = q - .24; P = sq(e, .0015); sv.put(sweep(P, rect(.028, .004), closed=True))
    bs.put(box((-24, -9.5, -.2), (24, 13.5, -.025))); wall_ = R + 1.6
    for i in range(5): st.put(slab(A([-wall_, Y2 + TREAD * i], [wall_, Y2 + TREAD * i], [wall_, Y2 + TREAD * i + .9 if i < 4 else YC + R + 2], [-wall_, Y2 + TREAD * i + .9 if i < 4 else YC + R + 2]), 0, STEP * (i + 1)))
    for i in range(8): st.put(slab(rrect(7.75 - .27 * i, Y1 + TREAD * i, 14.0, 1.15), 0, STEP * (i + 1)))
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
