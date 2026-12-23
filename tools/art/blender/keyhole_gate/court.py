"""大殿：冰镜一样的地、通到门前的台阶、两侧的廊台和拱廊、拱廊后头的侧廊、上层高窗、尽头那面墙、往上收进雾里的骨。
右边做一份，左边镜像。返回 {名字: Part}。"""
import math, numpy as np
import plan as p, kit as k, carve as c, forms as f
from forms import Part, both, I4, MX, UP, wall, back, arch, orders, mould, shift, Hole, pierced, shaft, rrect, tube, rim, resample
from kit import M, A, unit, rng, ss, sweep, lathe, box, curve
from plan import XW, TW, PIERS, BAYS, END, CORNER, PIER, SPRING, APEX, CORNICE, RAIL, XC, XA, TOP, ZL, ZP, YD, DW, DZS, DZT, STEP


# ---------- 地和台阶 ----------
def ground():
    """一整片磨得像冰的石头，没有棋盘格。细银线从台阶脚下撒开：是钥匙孔的光铺到地上的那条路。"""
    g = M(); X, Y = np.meshgrid(np.linspace(-34, 34, 69), np.linspace(-15, p.Y1 + 1, 28)); g.put(k.grid(np.stack([X, Y, 0 * X], -1))); ln = M(); y = np.linspace(p.Y1 - .02, -14, 40); t = (p.Y1 - y) / 24
    for x0, x1, r in ((4.2, 11.5, .030), (4.55, 12.6, .016), (0, 0, .016), (1.5, 3.6, .012), (2.9, 7.6, .012)):
        for q in (-1, 1) if x0 else (1,): ln.put(sweep(np.c_[q * (x0 + (x1 - x0) * (t + .9 * t * (1 - t) * -.5)), y, np.full(40, .004)], k.rect(r * 2, .008), up=UP))
    for R in (3.6, 7.4, 11.4, 15.6): a = np.linspace(-math.pi, 0, 61); ln.put(sweep(np.c_[1.30 * R * np.cos(a), p.Y1 + R * np.sin(a) * .92, 0 * a + .004], k.rect(.024, .008), up=UP))
    return {'地': Part('地面', [(g, '冰地')]), '地_银线': Part('地面', [(ln, '嵌银')])}


def flight(y0, n, tread, w, z0, name, nose=.045, r=.034):
    """一段台阶：每级的沿往外挑一点、倒圆，底下缩进去，沿上接得住光，沿下有一道影。"""
    P = [(y0 + .02, z0 - .02)]
    for i in range(n):
        y, z = y0 + i * tread, z0 + (i + 1) * STEP; P += [(y + .02, z - STEP + .004), (y + .02, z - 2.9 * r), (y + .005, z - 2.35 * r)] + [(y - nose + r + r * math.cos(a), z - r + r * math.sin(a)) for a in np.radians((-100, -140, 180, 140, 95))] + [(y + tread * .5, z)]
    P = np.array(P + [(y0 + n * tread + .06, z0 + n * STEP)]); X = np.linspace(-w, w, int(2 * w / .5) + 1); g = k.grid(np.stack([np.repeat(X[:, None], len(P), 1), np.repeat(P[None, :, 0], len(X), 0), np.repeat(P[None, :, 1], len(X), 0)], -1)); return Part('台阶', [(g, '石阶')])


def tiers():
    """台阶两旁一层层上去的石座，蜡烛都立在这上头。返回 [(x0, x1, y0, z)]，后头的压着前头的。"""
    return [(p.W1, 14.1, 9.4 + .82 * i, 2 * STEP * (i + 1)) for i in range(6)] + [(p.W1, XW + 1, p.YL - 1.2, ZL)] + [(11.4, 14.6, 9.1 + .95 * i, 1.35 + 2 * STEP * i) for i in range(5)] + [(12.9, XW + .5, 8.6 + 1.3 * i, 2.35 + .72 * i) for i in range(3)]


def height(x, y):
    """(x, y) 这里脚下的石头有多高：蜡烛和蜡都照这个落脚。"""
    x, y = abs(x), y
    if x < p.W1: return 0 if y < p.Y1 else min(p.N1, int((y - p.Y1) / p.T1) + 1) * STEP if y < p.Y2 or x > p.W2 else ZL + min(p.N2, int((y - p.Y2) / p.T2) + 1) * STEP
    z = 0
    for x0, x1, y0, h in tiers():
        if x0 <= x <= x1 and y >= y0: z = max(z, h)
    return max(z, ZL if (x > XW and y > PIERS[2] - 1) or y > p.YL - 1.2 else 0, ZP if y > p.Y2 + 1.2 and x < 11.2 else 0)


def platform():
    g = M(); t = .16
    for x0, x1, y0, z in tiers(): g.put(box((x0, y0, -.3), (x1, 21, z - t), .02)); g.put(box((x0 - .02, y0 - .07, z - t), (x1 + .05, 21, z), .045, 2))
    g.put(box((XW - .45, PIERS[2] - .95, -.3), (XA + 1, 30, ZL - .2), .02)); g.put(box((XW - .50, PIERS[2] - 1.03, ZL - .2), (XA + 1, 30, ZL), .05, 2))                 # 侧廊的地面
    a = M(); a.put(box((-XW, p.YL - .03, ZL - .3), (XW, 25, ZL - .002), .02)); a.put(box((-11.0, p.Y2 + 1.2, ZL - .1), (-p.W2 + .1, 26, ZP - .16), .02)); a.put(box((p.W2 - .1, p.Y2 + 1.2, ZL - .1), (11.0, 26, ZP - .16), .02)); a.put(box((-11.05, p.YP - .02, ZP - .16), (11.05, 26, ZP - .003), .05, 2)); a.put(box((-11.05, p.Y2 + 1.13, ZP - .16), (-p.W2 + .1, 26, ZP - .001), .05, 2)); a.put(box((p.W2 - .1, p.Y2 + 1.13, ZP - .16), (11.05, 26, ZP - .001), .05, 2))
    for i in range(3): a.put(box((p.W2 - .1, p.Y2 + 1.13 - .5 * (i + 1), ZL - .1), (11.05 - .0 * i, 24, ZP - .45 * (i + 1)), .04, 2)); a.put(box((-11.05, p.Y2 + 1.13 - .5 * (i + 1), ZL - .1), (-p.W2 + .1, 24, ZP - .45 * (i + 1)), .04, 2))
    return {'石座': both('台阶', (g, '石')), '门前台子': Part('台阶', [(a, '石')])}


# ---------- 柱墩 ----------
def sec(e): return rrect(2 * PIER - .16 + 2 * e, TW - .10 + 2 * e, .30 + e * .5)
FRONT = [(0, .10, .26), (-.36, .24, .15), (.36, .24, .15)]                                              # (u, v, 粗)：正面、两侧、背面各几根
SIDES = [(q * .52, v, r) for q in (-1, 1) for v, r in ((.46, .12), (.66, .09), (.85, .19), (1.04, .09), (1.24, .12))]; REAR = [(0, TW - .10, .26), (-.36, TW - .24, .15), (.36, TW - .24, .15)]


def pier(z0):
    """一座柱墩：十六根小柱抱着一个芯子。局部坐标，中心在 u=0，v 从 0 到 TW。"""
    g = M(); g.put(k.lathe([(.60, z0), (.60, SPRING)], 4, math.pi / 4), lambda V: V * [.88, 1.15, 1] + [0, TW / 2, 0]); rise = SPRING - z0
    for u, v, r in FRONT + SIDES + REAR: g.put(shaft(z0 + 1.1, SPRING - 1.0, r, 14 if r > .18 else 9, (z0 + rise * .52,), True, False), k.move((u, v, 0)))
    S = lambda e: sec(e) + [0, TW / 2]; g.put(f.base(S, z0, 1.25)); g.put(f.capital(S, SPRING + .05, 1.05, .30)); return g


def piers():
    """柱墩一座座摆开。站在地上的高，站在廊台上的矮。"""
    P, lo, hi = {}, pier(0.0), pier(ZL)
    for n, m, Y in (('柱墩_地上', lo, [y for y in PIERS if y < 5]), ('柱墩_台上', hi, [y for y in PIERS if y > 5])): P[n] = Part('拱廊', [(m, '石')], [q @ _wall4(XW, y) for y in Y for q in (I4, MX)])
    g = M(); z0 = ZL                                                                                     # 大柱：长在第三座柱墩正面，一直通到顶上，正面挂一串针芒
    for u, v, r in ((0, -.05, .36), (-.42, .16, .20), (.42, .16, .20), (-.24, -.20, .09), (.24, -.20, .09), (-.62, .40, .13), (.62, .40, .13)): g.put(shaft(z0 + .9, TOP, r, 18 if r > .3 else 10, (z0 + 6.2, CORNICE + .2, 27), True, False), k.move((u, v, 0)))
    S = lambda e: rrect(1.30 + 2 * e, .80 + 2 * e, .30) + [0, .10]; g.put(f.base(S, z0, 1.15)); g.put(f.capital(S, 29.2, 1.3, .30)); g.put(f.chain(z0 + 7.4, 28.0, .62, 1.55, 3), k.move((0, -.47, 0))); P['大柱'] = Part('拱廊', [(g, '石')], [q @ _wall4(XW, y) for y in (PIERS[0], PIERS[2]) for q in (I4, MX)]); return P


def _wall4(x, y=0.0, z=0.0):
    T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = (0, 1, 0), (1, 0, 0), (0, 0, 1), (x, y, z); return T


# ---------- 拱廊 ----------
def arcade():
    """一间间的拱：三层线脚往里收，拱肩上刻叠焰，上头一条檐、一排镂空的焰形栏杆。"""
    g = M(); W = wall(XW)
    for y0, y1 in BAYS:
        w, cc = y1 - y0 - 2 * PIER + .16, (y0 + y1) / 2; wide = w > 4; zt = APEX + (.9 if wide else 0); P = arch(w, SPRING, zt, cc, 30); n = 3; pr = orders(n, .165, .22, .065, .10); g.put(mould(P, pr), W); g.put(mould(P, [(0, n * .22), (.05, TW / 2), (0, TW - n * .22)]), W); g.put(mould(P, [(d, TW - v) for d, v in pr[::-1]]), W); g.put(tube(np.c_[P[:, 0], 0 * P[:, 0] + TW / 2, P[:, 1]], .10, 10, up=(0, 1, 0)), W)
        for v in (0, TW): g.put(pierced(y0, y1, SPRING, CORNICE - .7, Hole(w, SPRING, zt, cc, .59), v, 5, 8), W)
        O = shift(P, .68); g.put(tube(np.c_[O[:, 0], 0 * O[:, 0] - .02, O[:, 1]], .055, 8, up=(0, -1, 0)), W)                                            # 拱外沿一道圆棱
        for q in (-1, 1):                                                                               # 拱肩：一串叠焰，旁边一朵小的
            e = w / 2 + PIER - .08; g.put(c.stack(.50, SPRING + 1.3, CORNICE - 1.15, 3, .030, -.02, cc + q * (e - .30)), W); g.put(rim(resample(k.flame(.42, 1.35, 11, (cc + q * (e - .98), CORNICE - 2.55)), .1), .030, -.02, 6), W); g.put(c.spike(.13, .55, .3), lambda V, u=cc + q * (e - .98): W(V + [u, -.01, CORNICE - 2.3]))
            if wide: g.put(c.stack(.80, CORNICE - 2.6, CORNICE - 1.1, 1, .036, -.02, cc + q * (e - 1.75)), W)
    y0, y1 = PIERS[0], CORNER; pr = [(.02, -.92), (-.08, -.88), (-.08, -.74), (-.03, -.70), (-.03, -.42), (-.12, -.32), (-.22, -.22), (-.32, -.17), (-.32, -.02), (-.26, 0), (.9, 0)]; S = np.linspace(y0, y1, 57); g.put(k.grid(np.stack([np.stack([S, np.full(57, v), np.full(57, CORNICE + z)], -1) for v, z in pr], 1)), W)
    g.put(tube([(y0, -.10, CORNICE - .81), (y1, -.10, CORNICE - .81)], .05, 8), W); g.put(c.lace(A([y0 + .2, -.02, CORNICE - .92], [y1 - .2, -.02, CORNICE - .92]), .36, .40, .020), W); g.put(f.railing(y0, y1, CORNICE, RAIL), wall(XW - .10)); g.put(box((y0, 0, CORNICE - .02), (y1, 2.4, CORNICE + .02), 0), W); return {'拱廊': both('拱廊', (g, '石'))}


def upper():
    """上层的墙和高窗。近处两大间各开两扇，台阶旁边两小间各开一扇。"""
    g, br, gl = M(), M(), M(); W = wall(XC); w, z0, zs, zt = 2.35, 19.4, 31.2, 35.4; st, b, o = f.lancet(w, z0, zs, zt, 2, .7, .060); L = []
    for y0, y1 in BAYS + [(PIERS[-1], CORNER)]:
        cc = (y0 + y1) / 2; L += [(y0, cc, (y0 + cc) / 2 + .15), (cc, y1, (cc + y1) / 2 - .15)] if y1 - y0 > 6 else [(y0, y1, cc)]
    for y0, y1, cc in L:
        g.put(k.grid(np.stack([np.stack([np.linspace(y0, y1, 5), np.zeros(5), np.full(5, z)], -1) for z in (CORNICE, z0 - .3)], 0)[::-1]), W); g.put(pierced(y0, y1, z0 - .3, TOP, _tall(w, z0 - .3, zs, zt, cc, .50), 0, 4, 12), W)
        for m, x in ((g, st), (br, b), (gl, o)): m.put(x, lambda V, cc=cc: W(V + [cc, 0, 0]))
    for y in PIERS + (CORNER,): g.put(shaft(CORNICE, TOP, .26, 14, (24, 31), True, False), k.move((XC - .10, y, 0))); [g.put(shaft(CORNICE, TOP, .12, 9, (24, 31), True, False), k.move((XC - .06, y + q * .36, 0))) for q in (-1, 1)]
    g.put(tube([(PIERS[0], -.05, 38.2), (CORNER, -.05, 38.2)], .16, 8), W); return {'高窗': both('高窗', (g, '石'), (br, '窗棂'), (gl, '窗光'))}


def _tall(w, z0, zs, zt, cc, grow):
    """从 z0 起就开着的口。"""
    H = Hole(w, zs, zt, cc, grow); i = H.z > z0 + .01; H.z, H.w = np.r_[z0, H.z[i]], np.r_[w / 2 + grow, H.w[i]]; return H


# ---------- 侧廊 ----------
def aisle():
    """拱廊后头的侧廊：外墙一间一扇长窗，顶是一间间的十字拱，骨从柱头上撑开。里头暗、有雾，光只从外墙的窗进来。"""
    g, br, gl = M(), M(), M(); W = wall(XA); xa, xb = XW + TW - .1, XA; span = xb - xa; xc = (xa + xb) / 2; zs, zt = SPRING, 17.0; w, z0 = 2.2, 5.6; st, b, o = f.lancet(w, z0, 11.8, 14.6, 2, .5, .05); Y = list(PIERS) + [21.2, 25.6, 30.0]
    za, ha = f.halfw(span, zs, zt); T1 = lambda x: np.interp(np.abs(x - xc), ha[::-1], za[::-1])
    for y0, y1 in zip(Y[:-1], Y[1:]):
        cc = (y0 + y1) / 2; g.put(k.grid(np.stack([np.stack([np.linspace(y0, y1, 4), np.zeros(4), np.full(4, z)], -1) for z in (-.1, z0 - .3)], 0)[::-1]), W); g.put(pierced(y0, y1, z0 - .3, 17.6, _tall(w, z0 - .3, 11.8, 14.6, cc, .42), 0, 4, 8), W)
        for m, x in ((g, st), (br, b), (gl, o)): m.put(x, lambda V, cc=cc: W(V + [cc, 0, 0]))
        zb, hb = f.halfw(y1 - y0, zs, zt); T2 = lambda y: np.interp(np.abs(y - cc), hb[::-1], zb[::-1]); U, V_ = np.meshgrid(np.linspace(xa, xb, 25), np.linspace(y0, y1, 25)); Z = np.maximum(T1(U), T2(V_)); g.put(k.grid(np.stack([U, V_, Z + .12], -1)))
        s = np.linspace(0, 1, 25)
        for q in (0, 1): x, y = xa + (xb - xa) * s, (y0 + (y1 - y0) * s if q else y1 - (y1 - y0) * s); g.put(tube(np.c_[x, y, np.maximum(T1(x), T2(y)) + .02], .10, 8, up=(0, .3, 1)))
    for y in Y:
        z_ = 0 if y < 5 else ZL; O = arch(span, zs, zt, xc, 20); P = np.c_[O[:, 0], np.full(len(O), y), O[:, 1]]
        for r, d in ((.20, 0), (.09, -.21), (.09, .21)): g.put(tube(P + [0, d, .08 * (d != 0)], r, 10, up=(0, 1, 0)))
        g.put(shaft(z_, SPRING - .1, .24, 14, (z_ + 4,)), k.move((XA - .12, y, 0))); [g.put(shaft(z_, SPRING - .1, .11, 9, (z_ + 4,)), k.move((XA - .06, y + q * .33, 0))) for q in (-1, 1)]; g.put(lathe([(.24, -.9), (.34, -.5), (.48, -.12), (.52, -.10), (.52, 0), (.28, .06)], 16), k.move((XA - .12, y, SPRING)))
    g.put(box((XW - .2, 30, 0), (XA + .3, 30.3, 17.5))); return {'侧廊': both('侧廊', (g, '廊石'), (br, '窗棂'), (gl, '廊窗光'))}


# ---------- 尽头 ----------
def corner():
    """转角：一排粗细不一的小柱挨着往里折，凹处退得深；旁边一根刻了槽、通到顶的大柱，柱头上起骨。"""
    g = M(); C = [(14.55, 17.75, .24), (14.28, 18.15, .12), (14.12, 18.55, .20), (13.98, 18.95, .11), (13.98, 19.55, .30), (13.72, 19.95, .12), (13.55, 20.35, .20), (13.45, 20.85, .12), (13.42, 21.4, .26)]
    for x, y, r in C: g.put(shaft(ZL + .4, TOP, r, 14 if r > .18 else 9, (ZL + 6, CORNICE, 27), True, False), k.move((x, y, 0)))
    B = np.array([(x + .06, y + .03) for x, y, r in C]); Z = np.linspace(ZL, TOP, 40); g.put(k.grid(np.stack([np.c_[B, np.full(len(B), z)] for z in Z], 0)[::-1]))                                                                              # 小柱之间露出来的底
    S = lambda e: np.array([(14.9, 17.4 - e), (14.0 - e * .7, 17.7 - e * .7), (13.2 - e, 20.0), (13.1 - e, 22), (15, 22)])[::-1] if e < 0 else np.array([(14.9, 17.4 - e), (14.1 - e, 17.9 - e), (13.2 - e, 20.4 - e * .3), (13.1 - e, 22), (15, 22)])
    n, R = 14, .66; a = np.linspace(0, 2 * math.pi, n * 6, endpoint=False); rr = R * (1 - .085 * np.abs(np.sin(a * n / 2)) ** .7); Zf = np.r_[ZL + 1.6, np.linspace(ZL + 1.8, 27.8, 14), 28.0]; fl = M(); fl.put(c.shell(np.stack([np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a + z] for z in Zf]))); q = lambda e: (R + .02 + e) * np.c_[np.cos(a[::3]), np.sin(a[::3])]; fl.put(f.base(q, ZL, 1.6)); fl.put(f.capital(q, 29.4, 1.5, .36))
    [fl.put(lathe([(R * .98, -.10), (R * 1.12, -.07), (R * 1.12, .07), (R * .98, .10)], 28, close=True), k.move((0, 0, z))) for z in (27.7, 16.2, 16.5)]; g.put(fl, k.move((12.25, 20.75, 0))); return {'转角': both('尽头', (g, '石'))}


def endwall():
    """门两边的墙：靠里一条深的凹槽，再是一面贴着针芒的墙垛，最靠门的是大柱。"""
    g, dk = M(), M(); y = p.YW; z1 = TOP
    dk.put(k.grid(np.stack([np.stack([np.linspace(10.9, XW, 6), np.full(6, y + 1.2), np.full(6, z)], -1) for z in np.linspace(ZL, z1, 24)], 0)[::-1]))                 # 凹槽的底
    g.put(box((9.95, y - .30, ZP - 1.2), (11.15, y + 1.3, z1), .10, 2)); [g.put(shaft(ZP, z1, .13, 9, (ZP + 7, 27), True, False), k.move((x, y - .33, 0))) for x in (10.02, 11.08)]; [g.put(shaft(ZL, z1, r, 10, (ZP + 7, 27), True, False), k.move((x, y + .92, 0))) for x, r in ((11.40, .17), (11.70, .10), (12.9, .17), (12.6, .10))]; g.put(f.chain(ZP + 4, 35, .82, 2.3, 7), k.move((10.55, y - .37, 0)))
    m = pierced(-10.0, 10.0, ZP, z1, _tall(2 * DW, ZP, DZS, DZT, 0, 1.12), y, 7, 24); return {'尽头的墙': both('尽头', (g, '石'), (dk, '石暗')), '门上的墙': Part('尽头', [(m, '石')])}


def ribs():
    """往上收进雾里的骨：从大柱的头和转角起，往殿心弯，是灯罩的骨架。"""
    g = M(); z1 = 46.5
    def bow(P, r):
        P = curve(np.array(P, float), step=.7); s = np.linspace(1, .6, len(P)); g.put(tube(P, r * s, 12)); T = unit(np.gradient(P, axis=0)); N = np.cross(T, unit(np.cross(T, UP) + 1e-9)); [g.put(tube(P + N * r * .9 * s[:, None] + np.cross(T, N) * q * r * .75, r * .42 * s, 8)) for q in (-1, 1)]
    for y in (PIERS[0], PIERS[2]): bow([(XW + .05, y, 29), (XW - .3, y, 33), (XW - 2.0, y, 37.5), (XW - 6, y, 42), (0, y, z1)], .34)
    bow([(12.15, 20.75, 29.3), (11.9, 20.4, 33), (10.6, 19.4, 37.6), (7.0, 17, 42.2), (0, 14, z1)], .32); bow([(12.15, 20.75, 29.3), (12.3, 19.4, 34), (11.6, 16.6, 39), (8.4, 12.5, 43), (0, PIERS[2], z1)], .24); bow([(XW + .05, PIERS[2], 29), (XW - .3, 9.6, 34), (XW - 2.6, 12.0, 39), (8.0, 13.6, 43), (0, 14, z1)], .22); bow([(XW + .05, PIERS[2], 29), (XW - .3, 6.2, 34), (XW - 2.6, 3.4, 39), (8.0, 1.6, 43), (0, .4, z1)], .22)
    return {'骨': both('穹顶', (g, '石'))}


def parts():
    P = {**ground(), '下段台阶': flight(p.Y1, p.N1, p.T1, p.W1, 0.0, '下'), '上段台阶': flight(p.Y2, p.N2, p.T2, p.W2, ZL, '上')}
    for fn in (platform, piers, arcade, upper, aisle, corner, endwall, ribs): P |= fn()
    return P


if __name__ == '__main__':
    import time
    t = time.time(); P = parts()
    for n, q in P.items(): print(n, [(x, m.n, sum(len(a) for a in m.Q) * 2 + sum(len(a) for a in m.T)) for m, x in q.meshes], len(q.at or [0]))
    print(round(time.time() - t, 1), 's')
