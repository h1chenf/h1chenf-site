"""后厅：很深的一条大殿，一道道肋往里退，尽头一扇通高的大窗、两扇长窗、两个门龛。截面和进深是用户点过头的那一版，花窗照他图上的哥特样子重做。
侧墙只做右边，左边照镜子。墙上画的时候用 (沿墙几米, 沿墙往上几米, 往殿里几米)。
用法：hall.py          存 WORK/stage/厅.npz"""
import math, os, sys, numpy as np
import plan as p, kit as k
sys.path.append(os.path.join(p.HERE, '..', 'wind_gallery'))
import lace
from kit import M, ss, unit, fbm, lathe, move, plate
from walk import rod
from tower import door, leaf, curl
A = p.A; TAU = 2 * math.pi
Y0, BAY, NB = 9.0, 6.2, 6; YE = Y0 + BAY * NB          # 第一道肋、开间多深、几间；尽头的墙（46.2）
_P = k.spline(A((11.2, 0), (11.9, 5), (12.3, 10), (12.0, 15), (10.9, 20), (9.0, 24.5), (6.5, 28.6), (3.9, 32.0), (1.8, 34.8), (0, 38.6)), 24); _S = np.r_[0, np.cumsum(np.hypot(*np.diff(_P, axis=0).T))]; TOP = float(_S[-1]); _T = unit(np.gradient(_P, axis=0)); _N = np.c_[-_T[:, 1], _T[:, 0]]
up = lambda z: np.interp(z, _P[:, 1], _S)          # 多高 → 沿墙往上几米
def on(y, s, o=0.0): y, s, o = np.broadcast_arrays(*(np.asarray(q, float) for q in (y, s, o))); f = lambda Q: np.interp(s, _S, Q); return np.stack([f(_P[:, 0]) + o * f(_N[:, 0]), y, f(_P[:, 1]) + o * f(_N[:, 1])], -1)          # 右墙上一点
CORN, RING = 4.6, 17.6          # 墙裙上的线脚、起拱的地方


class Kit:
    def __init__(s): s.m = {}
    def __getitem__(s, n): return s.m.setdefault(n, M())
def wallrod(g, P, r, m=5): P = np.asarray(P, float); g.put(rod(on(P[:, 0], P[:, 1], P[:, 2]), r, m))
def band(g, y0, y1, z, prof, n=3): s = float(up(z)); Y = np.linspace(y0, y1, n); V, F, _ = k.grid(np.stack([on(Y, s + b, a) for a, b in prof], 1)).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 0].sum() < 0 else F[:, ::-1])


# ---------- 侧墙的一个开间 ----------
def bundle(g, y, near):
    """一道肋：一根粗的，两边各两根细的，从地上一直走到脊上。"""
    s = np.r_[1.2, np.linspace(3, TOP - .1, 30 if near else 18)]; z = np.zeros_like(s)
    for q, o, r, m in ((0, .62, .30, 10), (-.36, .42, .15, 7), (.36, .42, .15, 7), (-.60, .20, .09, 6), (.60, .20, .09, 6)): g.put(rod(on(y + q + z, s, o), r, m))
    V, F, _ = k.grid(np.stack([on(np.full(len(s), y + q), s, o) for q, o in ((-.78, -.1), (-.70, .12), (-.30, .38), (.30, .38), (.70, .12), (.78, -.1))], 1)).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 0].sum() < 0 else F[:, ::-1])
    g.put(lathe([(1.12, 0), (1.12, .50), (1.0, .60), (1.0, .95), (1.08, 1.02), (1.08, 1.12), (.90, 1.26), (.80, 1.45)], 8, math.pi / 8), move(on(y, 0, .34)))
    for h, r in ((CORN + .1, .84), (RING, .80), (11.0, .70)): C = on(y, up(h), .36); g.put(lathe([(r * .80, -.36), (r * 1.02, -.28), (r * 1.02, -.18), (r * .86, -.08), (r * .90, .06), (r * 1.10, .20), (r * 1.10, .32), (r * .82, .40)], 14), move(C))
def side(K, i):
    """第 i 间，从第 i 道肋到下一道。"""
    g, y0, y1 = K['石'], Y0 + BAY * i, Y0 + BAY * (i + 1); near = i >= 2; c = (y0 + y1) / 2; bundle(g, y0, near); W, z0, zs, zt = 1.05, 6.3, 13.6, 16.4; a = lambda h: float(up(h))
    if not near: V, F, _ = k.grid(np.stack([on(np.array([y0, c, y1]), s) for s in np.linspace(0, TOP, 14)])).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 0].sum() < 0 else F[:, ::-1]); return
    put = lambda m, o=0.0: g.put(m, lambda V: on(V[:, 0], V[:, 2], o - V[:, 1])); H = door(W, a(zs), a(zt), c, a(z0), 11); N = [door(.72, 2.35, 3.55, c + q, .55, 9) for q in (-1.78, 0, 1.78)]
    e = .55; put(plate(k.even(np.array([(y0 + e, 0), (y1 - e, 0), (y1 - e, a(RING)), (y0 + e, a(RING)), (y0 + e, 0)]), 1.2)[0][:-1], [H, *N], .35, area=.8))
    for n in N:          # 墙裙上三个小拱，前头各两根细柱
        for d, o, r in ((.04, .05, .06), (.15, .10, .075)): q = door(.72 + d, 2.35, 3.55 + d * 1.4, float(n[:, 0].mean()), .5, 9); wallrod(g, np.c_[q, np.full(len(q), o)], r)
    for q in (-2.65, -.89, .89, 2.65): x = c + q; [g.put(lathe([(r0 * 1.5, h0), (r0 * 1.5, h0 + .10), (r0, h0 + .16), (r0, h1 - .16), (r0 * 1.7, h1), (r0 * 1.7, h1 + .09)], 8), move(on(x, 0, .22) * [1, 1, 0])) for r0, h0, h1 in ((.085, .55, 2.35),)]
    band(g, y0, y1, 0, [(.02, .0), (.42, .0), (.42, .40), (.34, .48), (.02, .52)]); band(g, y0, y1, CORN, [(.0, -.30), (.10, -.26), (.12, -.14), (.30, -.04), (.34, .06), (.34, .20), (.22, .26), (.0, .32)]); band(g, y0, y1, RING, [(.0, -.24), (.14, -.18), (.18, -.04), (.26, .06), (.26, .18), (.0, .26)])
    for d, o, r in ((.05, .06, .08), (.24, .14, .10), (.44, .08, .07)): q = door(W + d, a(zs), a(zt) + d * 1.4, c, a(z0) - .1, 11); wallrod(g, np.c_[q, np.full(len(q), o)], r)
    L = [(lace.stem(c, a(z0), a(zs) + .2, 4), .055)] + [(lace.arc(c + t * W, a(zs) - .4, c + t * W / 2, a(zs) + .8, 66, 7), .045) for t in (-1, 1)] + [(lace.arc(c, a(zs) - .4, c + t * W / 2, a(zs) + .8, 66, 7), .045) for t in (-1, 1)] + [(lace.ring(c, a(zs) + 1.35, .42, 14), .045)] + [(np.array([(c - W, a(h)), (c + W, a(h))]), .025) for h in np.arange(z0 + 1.6, zs, 1.6)]; [wallrod(g, np.c_[P, np.full(len(P), -.18)], r, 4) for P, r in L]
    V = np.array([(c - W - .1, a(z0) - .1), (c + W + .1, a(z0) - .1), (c + W + .1, a(zt) + .1), (c - W - .1, a(zt) + .1)]); K['窗侧'].add(on(V[:, 0], V[:, 1], -.42), [[0, 2, 1], [0, 3, 2]])
    s = np.linspace(a(RING) + .1, TOP, 12); q = np.linspace(-1, 1, 7); X = np.stack([on(c + t * BAY / 2, s, -.40 * (1 - t * t)) for t in q], 1); V, F, _ = k.grid(X).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 0].sum() < 0 else F[:, ::-1])          # 拱顶
    for y, t in ((y0, 1), (y1, -1)):          # 从起拱的地方往当中撒开的细肋
        for m, r in ((.50, .10), (.27, .075)): v = np.linspace(0, 1, 12); S = a(RING) + (TOP - a(RING)) * v; g.put(rod(on(y + t * BAY * m * ss(-.1, 1.05, v) * 1.0, S, .12 - .30 * np.sin(np.pi * v) * (1 - abs(m - .25) * 2) * .6), r, 6))


# ---------- 尽头的墙 ----------
GW, GS, GT, GB = 2.85, 17.2, 25.3, .50          # 大窗：半宽、起弧、尖、底
LW, LS, LT, LB, LX = .875, 20.2, 23.8, 5.7, 7.95          # 两边的长窗
DOOR = 5.55          # 大窗底下那对门多高
def front(P, y=0.0): P = np.asarray(P, float); return np.c_[P[:, 0], np.full(len(P), YE - y), P[:, 1]]
def tracery():
    """大窗里的石花：[(线, 粗, 离墙面往外几米)]。"""
    S = GS; L = [(lace.stem(0, GB, S + .4, 6), .17, -.05)]
    for t in (-1, 1):
        c = t * GW / 2; L += [(lace.stem(c, GB, S - .4, 6), .115, -.10), (lace.sway(0, S + .2, t * .98, S + 3.0, 14), .13, -.05), (lace.arc(t * GW, S - .3, c, S + 3.1, 70, 14), .12, -.08), (lace.arc(0, S - .3, c, S + 3.1, 70, 14), .12, -.08), (lace.ring(c, S + 1.62, .80, 26), .085, -.10)]; L += [(q, .050, -.12) for q in lace.foils(c, S + 1.62, .74, 6, math.pi / 2)] + [(lace.ring(c, S + 1.62, .22, 12), .04, -.12)]
        for x0 in (0, c):
            x1 = x0 + t * GW / 2; m = (x0 + x1) / 2; L += [(lace.arc(x0, S - 1.5, m, S + .15, 68, 9), .075, -.12), (lace.arc(x1, S - 1.5, m, S + .15, 68, 9), .075, -.12)]; L += [(lace.arc(x, S - 1.5, (x + m) / 2, S - .62, 64, 6), .035, -.15) for x in (x0, x1)] + [(lace.arc(m, S - 1.5, (x + m) / 2, S - .62, 64, 6), .035, -.15) for x in (x0, x1)]
        L += [(lace.drop((t * 1.62, S + 3.0), (t * .62, S + 5.6), .34, -t * .10, 18), .065, -.10), (lace.drop((t * 2.45, S + 2.0), (t * 1.55, S + 4.2), .24, -t * .06, 16), .055, -.10), (lace.drop((t * .30, S + 5.9), (t * .12, S + 7.5), .16, 0, 12), .045, -.10), (lace.drop((t * .52, S + 1.9), (t * .16, S + 3.0), .16, 0, 12), .05, -.10)]
    L += [(lace.ring(0, S + 4.35, 1.10, 34), .10, -.08), (lace.ring(0, S + 4.35, .30, 14), .05, -.12)] + [(q, .055, -.12) for q in lace.foils(0, S + 4.35, 1.02, 8, math.pi / 2)]; return L
def end(K):
    g = K['石']; H = [door(GW, GS, GT, 0, GB, 19)] + [door(LW, LS, LT, t * LX, LB, 11) for t in (-1, 1)] + [door(1.45, 2.5, 4.05, t * LX, .30, 11) for t in (-1, 1)]; z = np.linspace(0, 38.4, 26); E = np.vstack([np.c_[np.interp(z, _P[:, 1], _P[:, 0]), z], np.c_[-np.interp(z, _P[:, 1], _P[:, 0]), z][::-1]]); g.put(plate(E, H, .9, area=1.6), lambda V: V + [0, YE, 0])
    r = lambda P, w, o, m=7: g.put(rod(front(P, o), w, m))
    for d, o, w in ((.10, .02, .13), (.38, .16, .15), (.72, .30, .19), (1.12, .22, .13), (1.42, .36, .16)): r(door(GW + d, GS, GT + d * 1.25, 0, .2, 19), w, o)
    r(door(4.75, 18.5, 31.6, 0, .2, 21), .22, .50, 8); r(door(5.15, 18.5, 32.6, 0, .2, 21), .12, .40)
    for P, w, o in tracery(): r(P, w, o, 6 if w > .06 else 4)
    for t in (-1, 1):
        for d, o, w in ((.06, .02, .08), (.26, .12, .10), (.50, .06, .08)): r(door(LW + d, LS, LT + d * 1.3, t * LX, LB - .1, 13), w, o)
        c = t * LX; L = [(lace.stem(c, LB, LS + .2, 5), .06)] + [(lace.arc(c + a * LW, LS - .5, c + a * LW / 2, LS + .9, 66, 8), .05) for a in (-1, 1)] + [(lace.arc(c, LS - .5, c + a * LW / 2, LS + .9, 66, 8), .05) for a in (-1, 1)] + [(lace.ring(c, LS + 1.45, .42, 16), .05)] + [(q, .03) for q in lace.foils(c, LS + 1.45, .38, 4, math.pi / 4)] + [(lace.sway(c + a * .1, LS + 1.9, c + a * .02, LT - .2, 6), .03) for a in (-1, 1)]; [r(P, w, -.14, 5) for P, w in L]; [r([(c - LW, h), (c + LW, h)], .026, -.16, 4) for h in np.arange(LB + 1.9, LS, 1.9)]; [r(lace.stem(c + a * LW / 3, LB, LS + .2, 3), .016, -.18, 4) for a in (-2, -1, 1, 2)]
        for d, o, w in ((.10, .02, .10), (.34, .12, .12)): r(door(1.45 + d, 2.5, 4.05 + d * 1.2, c, .1, 11), w, o)
        q = np.array([(c - 2.15, .1), (c - 2.15, 5.0), (c + 2.15, 5.0), (c + 2.15, .1)]); r(q, .12, .16); r(np.array([(c - 1.9, 4.72), (c + 1.9, 4.72)]), .05, .06)
        for a in (-1, 1): r(curl(c + a * 1.45, 4.30, .30, 1.3, 1.6, -a, 20), .04, .05, 5); r(lace.sway(c + a * 1.85, 3.1, c + a * 1.2, 4.55, 8), .04, .05, 5)
        for x in np.linspace(-1.2, 1.2, 7): r(lace.stem(c + x, .3, 2.5 + 1.4 * (1 - (abs(x) / 1.45) ** 1.6), 3), .025, -.45, 4)
        r([(c - 1.45, 2.5), (c + 1.45, 2.5)], .05, -.42, 5)
        for x, w in ((4.95, .22), (5.40, .13), (10.35, .20)): r(lace.stem(t * x, 1.1, 30 if x < 6 else 17, 8), w, .42, 9); [g.put(lathe([(w * 1.9, h - .3), (w * 2.3, h - .2), (w * 1.5, h), (w * 2.4, h + .22), (w * 2.4, h + .34), (w * 1.4, h + .42)], 12), move((t * x, YE - .42, 0))) for h in (1.0, 5.2, 18.4)]
        for x, zt in ((6.2, 27.6), (9.0, 26.2)): r(np.vstack([lace.arc(t * 5.2, 19.0, t * x, zt, 70, 12)]), .10, .30, 6)          # 往上撒开的细肋
        r(lace.arc(t * 10.4, 17.4, t * 7.6, 27.0, 66, 12), .10, .30, 6); r(lace.ring(t * 7.75, 26.2, .62, 18), .06, .06, 5)
    for a, b in ((-10.9, -3.0), (3.0, 10.9)):
        for h, prof in ((5.2, [(.0, -.22), (.12, -.16), (.16, -.02), (.26, .08), (.26, .20), (.0, .28)]), (0, [(.0, .0), (.62, .0), (.62, .34), (.50, .42), (.40, .46), (.40, .80), (.32, .90), (.0, .96)])): V, F, _ = k.grid(np.array([[(x, YE - o, h + v) for o, v in prof] for x in np.linspace(a, b, 4)])).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 1].sum() < 0 else F[:, ::-1])
    g.put(k.block((-3.1, YE - .55, 0), (3.1, YE + .1, .48), .05)); g.put(k.block((-3.6, YE - 1.05, 0), (3.6, YE - .5, .24), .05))
    s = np.linspace(up(1.0), TOP, 30); [K['石'].put(rod(np.stack([on(YE - q, s, o)[:, 0] * t, on(YE - q, s, o)[:, 1], on(YE - q, s, o)[:, 2]], -1), w, 7)) for t in (-1, 1) for q, o, w in ((.35, .45, .28), (.75, .25, .14))]
def glazing(K):
    """大窗和长窗的玻璃，后头是亮的；细的铅条。"""
    g = K['铅']; r = lambda P, w, o: g.put(rod(front(P, o), w, 4)); hi = lambda x: np.interp(abs(x), lace.arc(GW, GS, 0, GT, 68, 40)[::-1][:, 0], lace.arc(GW, GS, 0, GT, 68, 40)[::-1][:, 1])
    for h in np.arange(GB + 1.95, GS - 1.2, 1.95): r([(-GW, h), (GW, h)], .045, -.20)
    for c in (-1.5, -.5, .5, 1.5):
        for q in (-.38, -.19, 0, .19, .38): x = (c + q) * GW / 2; r(lace.stem(x, GB, GS - .9 + .5 * (1 - abs(q) * 2), 4), .022, -.22)
    G = K['窗']; n, m = 40, 24; z = np.linspace(GB, GT + .1, n); x = np.linspace(-GW, GW, m); G.put(k.grid(np.array([[(b, YE + .42, a) for b in x] for a in z])[::-1]))
    for t in (-1, 1): z = np.linspace(LB, LT + .1, 20); x = t * LX + np.linspace(-LW, LW, 6); K['窗'].put(k.grid(np.array([[(b, YE + .42, a) for b in x] for a in z])[::-1])); K['暗'].put(k.grid(np.array([[(b, YE + .88, a) for b in (t * LX - 1.6, t * LX + 1.6)] for a in (4.3, 2, 0)])))
def leaves():
    """大窗底下那对门：{名: (网格, 合页在哪, 往哪边开)}。合着的时候和窗是一片。"""
    o = {}
    for t, n in ((-1, '左'), (1, '右')):
        w = 1.40; g = M(); at = A(t * w, YE - .02, 0); r = lambda P, q, d=.0: g.put(rod(front(P, d) - at, q, 6)); x0, x1 = t * w, t * .02; r([(x0, GB), (x0, DOOR), (x1, DOOR), (x1, GB), (x0, GB)], .055); r([(x0, 2.3), (x1, 2.3)], .045); m = (x0 + x1) / 2; r(lace.drop((m, .75), (m, 2.1), .30, 0, 18), .03); r(lace.arc(x0 - t * .06, 4.1, m, 5.35, 66, 9), .035); r(lace.arc(x1 + t * .06, 4.1, m, 5.35, 66, 9), .035); [r(lace.stem(m + q * w, 2.3, DOOR - .05 - abs(q) * 1.6, 3), .018) for q in (-.34, -.17, 0, .17, .34)]; r([(t * .12, 2.7), (t * .12, 3.3)], .035, .10); o[f'窗门_{n}'] = (g, at, t)
    return o


def lamps_(K):
    """两边墙脚摆的几只小台子，顶上一颗珠：图上后厅两侧有。"""
    for u, d in ((351, 32.5), (379, 34), (333, 30.5), (1004, 34), (1026, 32.5), (1049, 30.5)):
        X = p.at(u, 0, d) * [1, 1, 0]; K['柱台'].put(lathe([(.20, 0), (.20, .07), (.13, .12), (.10, .30), (.16, .36), (.16, .42), (.07, .47), (.05, .56), (.10, .60), (.10, .64), (.03, .68), (.055, .74), (.004, .82)], 10), move(X))
def drapes():
    """后厅两侧从高处垂下来的旧布，底下往台心拖开。{名: 网格 (行, 列, 3)}。"""
    from drape import hang
    o = {}
    for i, (x0, x1, y, z1, w, sd) in enumerate(((-12.3, -10.0, 16.6, 26, .26, 1), (-11.9, -9.9, 24.0, 26, .24, 2), (-11.8, -10.2, 36.4, 24, .20, 5))):
        for t, s in ((-1, '左'), (1, '右')): P = hang(x0, x1, 0, z1, y, 46, 40, .62, w, sd + (9 if t > 0 else 0), .4); v = (z1 - P[..., 2]) / z1; e = np.linspace(0, 1, 46)[None]; P[..., 0] += 1.7 * v ** 6 * e + .35 * np.sin(np.pi * v) * e; P[..., 2] = np.maximum(P[..., 2], .015 + .02 * e); P = P if t < 0 else P[:, ::-1] * [-1, 1, 1]; o[f'旧布_{s}{i}'] = P
    return o


def build():
    K = Kit(); [side(K, i) for i in range(NB)]; mirror = lambda V: np.asarray(V, float) * [-1, 1, 1]; o = {f'厅_{n}_{s}': M().put(m, (lambda V: V) if s == '右' else mirror) for n, m in K.m.items() for s in '左右'}; E = Kit(); end(E); glazing(E); lamps_(E); o.update({f'厅_尽头_{n}': m for n, m in E.m.items()}); o['厅_脊'] = M().put(rod(np.array([(0, y, 37.9) for y in np.linspace(Y0, YE, 9)]), .30, 8)); return o


if __name__ == '__main__':
    os.makedirs(f'{p.WORK}/stage', exist_ok=True); o = build(); L = leaves(); o.update({n: M().put(g, lambda V, a=a: V + a) for n, (g, a, _) in L.items()}); k.save(f'{p.WORK}/stage/厅.npz', {n: g for n, g in o.items() if len(g)}); np.savez(f'{p.WORK}/stage/旧布.npz', **drapes())
