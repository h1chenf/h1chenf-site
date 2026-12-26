"""后厅：很深的一条大殿，一道道肋往里退，尽头一扇通高的大窗、两扇长窗、两个门龛。截面和进深是用户点过头的那一版，花窗照他图上的哥特样子重做。
侧墙只做右边，左边照镜子。墙上画的时候用 (沿墙几米, 沿墙往上几米, 往殿里几米)。
用法：hall.py          存 WORK/stage/厅.npz"""
import math, os, sys, numpy as np
import plan as p, kit as k
import lace
from kit import M, ss, unit, fbm, lathe, move, plate
from plan import rod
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
GW, GS, GT, GB = 2.85, 16.6, 21.0, .50          # 大窗：半宽、起弧、尖、底
LW, LS, LT, LB, LX = .74, 18.1, 19.9, 5.7, 8.1          # 两边的长窗
NX, NW, NS, NT = 8.8, 1.15, 3.1, 4.4          # 底下两个门龛：离中线多远、半宽、起弧、尖
def front(P, y=0.0): P = np.asarray(P, float); return np.c_[P[:, 0], np.full(len(P), YE - y), P[:, 1]]
def end(K):
    """墙、窗洞、一圈圈线脚。窗里的石花、铅条不用搭：六十米外头，onto.py 直接把用户图上的投过来。"""
    g = K['石']; H = [door(GW, GS, GT, 0, GB, 19)] + [door(LW, LS, LT, t * LX, LB, 11) for t in (-1, 1)] + [door(NW, NS, NT, t * NX, .30, 11) for t in (-1, 1)]; z = np.linspace(0, 38.4, 26); E = np.vstack([np.c_[np.interp(z, _P[:, 1], _P[:, 0]), z], np.c_[-np.interp(z, _P[:, 1], _P[:, 0]), z][::-1]]); g.put(plate(E, H, .9, area=1.6), lambda V: V + [0, YE, 0])
    r = lambda P, w, o, m=6: g.put(rod(front(P, o), w, m))
    for d, o, w in ((.10, .02, .13), (.38, .16, .15), (.72, .30, .19), (1.12, .22, .13), (1.42, .36, .16)): r(door(GW + d, GS, GT + d * 1.25, 0, .2, 15), w, o)
    r(door(4.70, 16.8, 23.6, 0, .2, 17), .22, .50, 7); r(door(5.10, 16.8, 24.4, 0, .2, 17), .12, .40)
    for t in (-1, 1):
        c = t * NX
        for d, o, w in ((.06, .02, .08), (.26, .12, .10), (.50, .06, .08)): r(door(LW + d, LS, LT + d * 1.3, t * LX, LB - .1, 11), w, o)
        for d, o, w in ((.10, .02, .10), (.34, .12, .12)): r(door(NW + d, NS, NT + d * 1.2, c, .1, 11), w, o)
        q = np.array([(c - 1.85, .1), (c - 1.85, 5.0), (c + 1.85, 5.0), (c + 1.85, .1)]); r(q, .12, .16); r(np.array([(c - 1.6, 4.78), (c + 1.6, 4.78)]), .05, .06)
        for x, w in ((4.95, .22), (5.40, .13), (10.35, .20)): r(lace.stem(t * x, 1.1, 30 if x < 6 else 17, 8), w, .42, 8); g.put(lathe([(w * 1.9, .7), (w * 2.3, .8), (w * 1.5, 1.0), (w * 2.0, 1.2), (w * 1.4, 1.4)], 10), move((t * x, YE - .42, 0)))
        for x, zt in ((6.2, 27.6), (9.0, 26.2)): r(np.vstack([lace.arc(t * 5.2, 19.0, t * x, zt, 70, 12)]), .10, .30, 6)          # 往上撒开的细肋
        r(lace.arc(t * 10.4, 17.4, t * 7.6, 27.0, 66, 12), .10, .30, 6)
    for a, b in ((-10.9, -3.0), (3.0, 10.9)):
        for h, prof in ((5.2, [(.0, -.22), (.12, -.16), (.16, -.02), (.26, .08), (.26, .20), (.0, .28)]), (0, [(.0, .0), (.62, .0), (.62, .34), (.50, .42), (.40, .46), (.40, .80), (.32, .90), (.0, .96)])): V, F, _ = k.grid(np.array([[(x, YE - o, h + v) for o, v in prof] for x in np.linspace(a, b, 4)])).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V, F if f[:, 1].sum() < 0 else F[:, ::-1])
    g.put(k.block((-3.1, YE - .55, 0), (3.1, YE + .1, .48), .05)); g.put(k.block((-3.6, YE - 1.05, 0), (3.6, YE - .5, .24), .05))
    for t in (-1, 1): V, F, _ = k.grid(np.stack([on(YE - q, np.linspace(0, TOP, 18), o) for q, o in ((.95, -.12), (.80, .06), (.40, .16), (-.12, .16))], 1)).tris(); f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); g.add(V * [t, 1, 1], F if (f[:, 0].sum() < 0) == (t > 0) else F[:, ::-1])          # 墙角：侧墙差半米才到头，从对面斜着看是一道漏黑的缝
    s = np.linspace(up(1.0), TOP, 30); [K['石'].put(rod(np.stack([on(YE - q, s, o)[:, 0] * t, on(YE - q, s, o)[:, 1], on(YE - q, s, o)[:, 2]], -1), w, 7)) for t in (-1, 1) for q, o, w in ((.35, .45, .28), (.75, .25, .14))]
LEAF, KNEE, DOOR = 1.50, 4.0, 6.3          # 大窗底下那对尖拱门：一扇多宽、从哪儿起弧、尖多高
ARCH = lambda d=0.0, n=13: door(LEAF + d, KNEE, DOOR + d * 1.5, 0, GB, n)
def glazing(K):
    """大窗和长窗的玻璃，一整片。大窗底下留出一对门的地方，门开了看得见外头。"""
    G = K['窗']; g = M(); g.put(plate([(-GW, GB), *ARCH(), (GW, GB), (GW, GT + .1), (-GW, GT + .1)], [], .02, area=1.6)); G.put(g, lambda V: V + [0, YE + .42, 0]); vista(K)
    for t in (-1, 1): G.put(k.grid(np.array([[(b, YE + .42, a) for b in np.linspace(t * LX - LW, t * LX + LW, 3)] for a in np.linspace(LB, LT + .1, 18)])[::-1])); K['暗'].put(k.grid(np.array([[(b, YE + .88, a) for b in (t * NX - 1.4, t * NX + 1.4)] for a in (4.8, 2, 0)])))
def taper(r, h, lean, n=8):
    """远处的一座烛塔：一支烛化下来，一圈圈蜡叠成底下宽、上头窄的一堆，顶上剩一小截，歪着口，一根灯芯。"""
    g = M(); a = A(math.cos(lean), math.sin(lean)); C = [(4.4, -.3), (3.1, .02), (2.35, .09), (1.95, .19), (2.05, .22), (1.55, .30), (1.32, .42), (1.40, .45), (1.02, .53), (.90, .64), (.98, .67), (.70, .73), (.66, .86), (.78, .89), (.66, .905), (.13, .895), (.11, .96), (.04, 1.0)]
    tip = lambda V: V + np.c_[0 * V[:, :2], (V[:, :2] @ a) * .7 * ss(.70 * h, .88 * h, V[:, 2])]; g.put(lathe([(r * a, h * b) for a, b in C], n), tip)
    for i, (at, long) in enumerate(((.895, .13), (.68, .16), (.46, .15), (.23, .13)) if n > 6 else ()): q = lean + 2.4 * i + .6; R = r * float(np.interp(at, [b for _, b in C[:14]], [a for a, _ in C[:14]])); g.put(lathe([(r * a, h * b) for a, b in ((.05, -long), (.24, .025 - long), (.20, .06 - long), (.34, -.02), (.12, .015))], 5), lambda V, q=q, R=R, at=at: tip(V * [1, 1, 1] + [R * math.cos(q), R * math.sin(q), h * at]))
    return g
def vista(K):
    """那对门外头：一条石桥伸进雾里，远处几座烛塔，一层比一层淡（多亮见 room.py 的 misty）。隔着六十米、一扇门看出去只有巴掌大，每样几十个面就够。"""
    g = K['外']; put = lambda x, y, h, r, s: [g.put(taper(r * a, h * b, 9 * x + y + i, 8 if i == 0 else 6), move((x + o * r, YE + y - abs(o) * .1, 0))) for i, (o, a, b) in enumerate(((0, 1, 1), (-2.3, .62, .44 + s), (2.1, .55, .60 - s)))]
    g.put(k.grid(np.array([[(x, YE + 44, z) for x in np.linspace(-12, 12, 9)] for z in np.r_[-4, np.linspace(0, 22, 14)]]))); g.put(k.grid(np.array([[(x, YE + y, GB - .06) for x in np.linspace(-1.5, 1.5, 4)] for y in np.r_[.6, 2, 4, 7, 11, 16, 22]])))
    for x, y, h, r, s in ((-1.75, 15, 4.6, .20, .0), (1.75, 18, 3.5, .17, .1), (-3.5, 17, 5.9, .24, .1), (3.9, 18, 5.4, .22, .0), (.52, 29, 7.3, .30, .04), (-2.3, 31, 5.6, .26, .12), (2.9, 32, 7.9, .32, .0), (-5.0, 32, 7.6, .32, .1), (1.75, 39, 5.4, .24, .1), (-.95, 40, 7.4, .30, .02), (-3.9, 40, 6.6, .28, .0)): put(x, y, h, r, s)
    for t in (-1, 1): [g.put(lathe([(.11, GB - .1), (.11, GB + .75), (.16, GB + .79), (.16, GB + .86), (.07, GB + .90), (.10, GB + 1.0), (.01, GB + 1.16)], 6), move((t * 1.12, YE + y, 0))) for y in (2.2, 4.2, 6.6, 9.4, 12.8, 17)]; g.put(k.block((t * 1.12 - .05, YE + 1.2, GB + .50), (t * 1.12 + .05, YE + 21, GB + .62), .01))
    f = K['框外']; f.put(rod(front(ARCH(-.05), -.56), .10, 7)); f.put(rod(front(ARCH(-.13), -.66), .05, 6)); f.put(k.block((-LEAF, YE + .5, GB - .3), (LEAF, YE + .75, GB + .05), .02))
def leaves():
    """大窗底下那对门：{名: (网格, 合页在哪, 往哪边开)}。合着的时候和窗是一片，花样也是投过来的。"""
    o = {}; a = ARCH(); top = np.argmax(a[:, 1])
    for t, n in ((-1, '左'), (1, '右')): h = a[:top + 1] if t < 0 else a[top:]; at = A(t * LEAF, YE + .36, 0); g = M(); g.put(plate(np.vstack([h, [(0, GB)]]) if t < 0 else np.vstack([[(0, GB)], h]), [], .06, back=True, area=.6), lambda V: V + [0, YE + .33, 0] - at); g.put(rod(front(h * [1 - .05 / LEAF, 1], -.32) - at, .05, 6)); g.put(rod(front([(t * .06, GB), (t * .06, DOOR - .15)], -.32) - at, .05, 6)); o[f'窗门_{n}'] = (g, at, t)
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
