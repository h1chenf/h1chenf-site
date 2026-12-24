"""大殿：冰镜一样的地、通到门前的台阶、两侧的廊台和拱廊、拱廊后头的侧廊、上层高窗、尽头那面墙、往上收进雾里的骨。
右边做一份，左边镜像。返回 {名字: Part}。"""
import math, numpy as np
import plan as p, kit as k, carve as c, forms as f
from forms import Part, both, I4, MX, UP, wall, back, arch, orders, mould, shift, Hole, pierced, shaft, bundle, rrect, tube, rim, resample
from kit import M, A, unit, rng, ss, sweep, lathe, box, curve
from plan import XW, TW, PIERS, BAYS, END, CORNER, PIER, SPRING, APEX, CORNICE, RAIL, XC, XA, TOP, ZL, ZP, YD, DW, DZS, DZT, STEP


# ---------- 地和台阶 ----------
def ground():
    """一整片磨得像冰的石头：没有砖缝、没有格子。纹理在 paint.py 里，从台阶脚下往人这边撒开。"""
    X, Y = np.meshgrid(np.linspace(-34, 34, 69), np.linspace(-15, p.Y1 + 1, 28)); return {'地': Part('地面', [(k.grid(np.stack([X, Y, 0 * X], -1)), '冰地')])}


def flight(y0, n, tread, w, z0, name, r=.030):
    """一段台阶：立面直上直下，棱倒圆，接住上头来的光，远看是一道细细的亮线。棱底下不挑出来，免得一级一道黑影。"""
    P = [(y0, z0 - .02)]
    for i in range(n): y, z = y0 + i * tread, z0 + (i + 1) * STEP; P += [(y + .012, z - STEP + .004), (y + .004, z - STEP + .03), (y, z - STEP * .5), (y, z - 1.4 * r)] + [(y + r - r * math.cos(a), z - r + r * math.sin(a)) for a in np.radians((0, 22, 45, 68, 90))] + [(y + tread * .45, z), (y + tread - .03, z)]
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
RODS = [(0, .10, .21), (-.26, .14, .085), (.26, .14, .085), (-.41, .22, .12), (.41, .22, .12), (0, TW - .10, .21), (-.30, TW - .20, .12), (.30, TW - .20, .12)] + [(q * .46, v, r) for q in (-1, 1) for v, r in ((.40, .070), (.54, .115), (.68, .070), (.82, .115), (.96, .070))]          # 一座柱墩里有哪些小柱 (u, v, 粗)


def pier(z0):
    """一座柱墩：一束小柱收在一起，从柱脚一直通到柱头，中间不断。局部坐标，中心在 u=0，v 从 0 到 TW。"""
    S = lambda e: sec(e) + [0, TW / 2]; return bundle(RODS, z0 + 1.0, SPRING - .95, (.94, TW - .32, .18, TW / 2), .036).put(f.base(S, z0, 1.25)).put(f.capital(S, SPRING + .05, 1.05, .30))


def piers():
    """柱墩一座座摆开。站在地上的高，站在廊台上的矮。"""
    P, lo, hi = {}, pier(0.0), pier(ZL)
    P['柱墩_地上'] = Part('拱廊', [(lo, '石')], [q @ _wall4(XW, y) for y in PIERS if y < 5 for q in (MX, I4)][::-1])
    for i, y in enumerate(y for y in PIERS if y > 5): P[f'柱墩_台上_{i + 1}'] = Part('拱廊', [(M().put(hi), '石')], [q @ _wall4(XW, y) for q in (I4, MX)])
    R = [(0, -.05, .34), (-.30, .02, .08), (.30, .02, .08), (-.46, .16, .17), (.46, .16, .17), (-.64, .36, .09), (.64, .36, .09)]; S = lambda e: rrect(1.30 + 2 * e, .80 + 2 * e, .30) + [0, .10]
    for n, z0, y in (('大柱', ZL, PIERS[2]), ('大柱_地上', 0.0, PIERS[1])):                                      # 大柱：长在柱墩正面，一直通到顶上，朝镜头那一面挂一串针芒
        g = M(); g.put(bundle(R, z0 + .9, TOP, (1.1, .6, .1, .45), .04)); g.put(f.base(S, z0, 1.15)); g.put(f.capital(S, 29.2, 1.3, .30)); d = unit(A(p.CAM[1] - y, p.CAM[0] - XW)); g.put(f.chain(z0 + 7.4, 28.0, .62, 1.55, 3), k.move((.38 * d[0] - .04 * d[1], .38 * d[1] + .04 * d[0], 0), 1, math.atan2(d[0], -d[1]))); P[n] = Part('拱廊', [(g, '石')], [q @ _wall4(XW, y) for q in (I4, MX)])
    return P


def _wall4(x, y=0.0, z=0.0):
    T = np.eye(4); T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = (0, 1, 0), (1, 0, 0), (0, 0, 1), (x, y, z); return T


# ---------- 拱廊 ----------
DEEP = .36                                                 # 拱肩比墙面凹进去多少


def spandrel(g, W, y0, y1, w, zt, n_):
    """拱肩：凹进去一层，里头塞一组大大小小的圆窗格，最大的挨着拱脚上头，越往角里越小。真凹下去的，不是画在墙上的线。"""
    cc = (y0 + y1) / 2; zc = CORNICE - .92; E = shift(arch(w, SPRING, zt, 0, 40), .70)[:41]; E = E[np.argsort(E[:, 1], kind='stable')]; x1 = (y1 - y0) / 2 - .12; half = lambda Z: np.interp(Z, E[:, 1], E[:, 0]); inside = lambda X, Z: (X > half(Z)) & (X < x1 - .30 * (y1 - y0 > 6)) & (Z < zc) & (Z > SPRING + .3)
    O, B = f.nest(inside, 0, (y1 - y0) / 2, SPRING, zc + .1, n_, .13, .055, .80)
    for q in (-1, 1):
        R = lambda V, q=q: W(np.c_[V[:, 0] * q + cc, V[:, 1], V[:, 2]]); C = resample(B[:-1], .16); g.put(M().put(f.rim(C if q > 0 else C, .060, .05, 8)).put(f.rim(C, .035, .20, 6)), R)
        for i, (x, z, r) in enumerate(O): g.put(f.rose(r, i % 2), lambda V, x=x, z=z: R(V + [x, .16, z]))


def arcade():
    """一间间的拱：四层线脚往里收，拱肩凹进去做镂空的圆窗格，上头一条干净的檐、一排镂空的焰形栏杆。"""
    g = M(); W = wall(XW)
    for y0, y1 in BAYS:
        w, cc = y1 - y0 - 2 * PIER + .16, (y0 + y1) / 2; wide = w > 4; zt = APEX + (.4 if wide else 0); P = arch(w, SPRING, zt, cc, 30); n, dv = 4, .135; pr = orders(n, .128, dv, .050, .10); g.put(mould(P, pr), W); g.put(mould(P, [(0, n * dv), (.05, TW / 2), (0, TW - n * dv)]), W); g.put(mould(P, [(d, TW - v) for d, v in pr[::-1]]), W); g.put(tube(np.c_[P[:, 0], 0 * P[:, 0] + TW / 2, P[:, 1]], .10, 10, up=(0, 1, 0)), W)
        for v in (DEEP, TW): g.put(pierced(y0, y1, SPRING, CORNICE - .7, Hole(w, SPRING, zt, cc, .59), v, 5, 8), W)
        X = np.stack([np.c_[Q[:, 0], np.full(len(Q), v), Q[:, 1]] for d, v in ((.60, 0), (.66, 0), (.70, .03), (.70, DEEP + .02)) for Q in (shift(P, d),)], 1); g.put(k.grid(X), W); O = shift(P, .63); g.put(tube(np.c_[O[:, 0], 0 * O[:, 0] - .03, O[:, 1]], .060, 8, up=(0, -1, 0)), W)                                # 拱外沿一道圆棱，凹下去的那圈侧面
        spandrel(g, W, y0, y1, w, zt, 11 if wide else 7)
    for y in PIERS: g.put(box((y - .13, -.02, SPRING), (y + .13, DEEP + .02, CORNICE - .8), .05, 2), W); g.put(tube([(y, -.05, SPRING), (y, -.05, CORNICE - .85)], .075, 10), W)                                           # 两间当中的一根竖棱
    y0, y1 = PIERS[0], CORNER; pr = [(DEEP + .02, -.98), (-.05, -.98), (-.08, -.95), (-.08, -.80), (-.03, -.76), (-.03, -.50), (-.07, -.44), (-.16, -.38), (-.16, -.30), (-.24, -.25), (-.33, -.19), (-.33, -.03), (-.28, 0), (.9, 0)]; S = np.linspace(y0, y1, 57); g.put(k.grid(np.stack([np.stack([S, np.full(57, v), np.full(57, CORNICE + z)], -1) for v, z in pr], 1)), W)
    for v, z, r in ((-.09, -.875, .055), (-.045, -.63, .030), (-.17, -.34, .045), (-.33, -.11, .080)): g.put(tube([(y0, v, CORNICE + z), (y1, v, CORNICE + z)], r, 10), W)
    n_ = int((y1 - y0) / .34); st = f.star(.17, .26, .30, 5)
    for i in range(n_): u = y0 + (i + .5) * (y1 - y0) / n_; g.put(st, lambda V, u=u: W(V + [u, -.03, CORNICE - .63]))                                # 檐底凹槽里一排小针芒
    g.put(f.railing(y0, y1, CORNICE, RAIL), wall(XW - .10)); g.put(box((y0, 0, CORNICE - .02), (y1, 2.4, CORNICE + .02), 0), W); return {'拱廊': both('拱廊', (g, '石'))}


def upper():
    """上层的墙和高窗。近处两大间各开两扇，台阶旁边两小间各开一扇。"""
    g, br, gl = M(), M(), M(); W = wall(XC); w, z0, zs, zt = 2.35, 19.4, 31.2, 35.4; st, b, o = f.lancet(w, z0, zs, zt, 2, .7, .062); L = []
    for y0, y1 in BAYS + [(PIERS[-1], CORNER)]:
        cc = (y0 + y1) / 2; L += [(y0, cc, (y0 + cc) / 2 + .15), (cc, y1, (cc + y1) / 2 - .15)] if y1 - y0 > 6 else [(y0, y1, cc)]
    for y0, y1, cc in L:
        g.put(k.grid(np.stack([np.stack([np.linspace(y0, y1, 5), np.zeros(5), np.full(5, z)], -1) for z in (CORNICE, z0 - .3)], 0)[::-1]), W); g.put(pierced(y0, y1, z0 - .3, TOP, _tall(w, z0 - .3, zs, zt, cc, .50), 0, 4, 12), W)
        for m, x in ((g, st), (br, b), (gl, o)): m.put(x, lambda V, cc=cc: W(V + [cc, 0, 0]))
    up = bundle([(0, -.10, .25), (-.25, -.02, .07), (.25, -.02, .07), (-.38, .02, .12), (.38, .02, .12)], CORNICE, TOP, (.8, .3, .05, .12), .04)
    for y in PIERS + (CORNER,): g.put(up, lambda V, y=y: W(V + [y, 0, 0]))
    g.put(tube([(PIERS[0], -.05, 38.2), (CORNER, -.05, 38.2)], .16, 8), W); return {'高窗': both('高窗', (g, '石'), (br, '窗棂'), (gl, '窗光'))}


def _tall(w, z0, zs, zt, cc, grow):
    """从 z0 起就开着的口。"""
    H = Hole(w, zs, zt, cc, grow); i = H.z > z0 + .01; H.z, H.w = np.r_[z0, H.z[i]], np.r_[w / 2 + grow, H.w[i]]; return H


# ---------- 侧廊 ----------
def aisle():
    """拱廊后头的侧廊：外墙一间一扇长窗，顶是一间间的十字拱，骨从柱头上撑开。里头暗、有雾，光只从外墙的窗进来。"""
    g, br, gl = M(), M(), M(); W = wall(XA); xa, xb = XW + TW - .1, XA; span = xb - xa; xc = (xa + xb) / 2; zs, zt = 11.7, 17.0; w, z0 = 2.2, 5.6; st, b, o = f.lancet(w, z0, 11.8, 14.6, 2, .5, .055); Y = list(PIERS) + [21.2, 25.6, 30.0]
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
        g.put(shaft(z_, zs - .1, .24, 14), k.move((XA - .12, y, 0))); [g.put(shaft(z_, zs - .1, .11, 9), k.move((XA - .06, y + q * .33, 0))) for q in (-1, 1)]; g.put(lathe([(.24, -.9), (.34, -.5), (.48, -.12), (.52, -.10), (.52, 0), (.28, .06)], 16), k.move((XA - .12, y, zs)))
    g.put(box((XW - .2, 30, 0), (XA + .3, 30.3, 17.5))); g.put(box((XW + .35, END - .3, 0), (XW + 1.6, 30, 17.6))); return {'侧廊': both('侧廊', (g, '廊石'), (br, '窗棂'), (gl, '廊窗光'))}


# ---------- 尽头 ----------
def corner():
    """转角：一排粗细不一的小柱挨着往里折，凹处退得深；旁边一根刻了槽、通到顶的大柱，柱头上起骨。"""
    g = M(); C = [(14.62, 17.72, .12), (14.46, 17.98, .28), (14.28, 18.34, .10), (14.14, 18.62, .16), (14.06, 18.92, .10), (13.96, 19.28, .32), (13.80, 19.68, .10), (13.66, 19.98, .16), (13.56, 20.30, .10), (13.44, 20.72, .30), (13.36, 21.10, .10)]
    g.put(bundle([(x, y, r) for x, y, r in C] + [(x + .30, y + .16, .36) for x, y, r in C], ZL + .3, TOP, None, .042, .04))
    S = lambda e: np.array([(14.9, 17.4 - e), (14.0 - e * .7, 17.7 - e * .7), (13.2 - e, 20.0), (13.1 - e, 22), (15, 22)])[::-1] if e < 0 else np.array([(14.9, 17.4 - e), (14.1 - e, 17.9 - e), (13.2 - e, 20.4 - e * .3), (13.1 - e, 22), (15, 22)])
    n, R = 14, .66; a = np.linspace(0, 2 * math.pi, n * 6, endpoint=False); rr = R * (1 - .085 * np.abs(np.sin(a * n / 2)) ** .7); Zf = np.r_[ZL + 1.6, np.linspace(ZL + 1.8, 27.8, 14), 28.0]; fl = M(); fl.put(c.shell(np.stack([np.c_[rr * np.cos(a), rr * np.sin(a), 0 * a + z] for z in Zf]))); q = lambda e: (R + .02 + e) * np.c_[np.cos(a[::3]), np.sin(a[::3])]; fl.put(f.base(q, ZL, 1.6)); fl.put(f.capital(q, 29.4, 1.5, .36))
    [fl.put(lathe([(R * .98, -.10), (R * 1.12, -.07), (R * 1.12, .07), (R * .98, .10)], 28, close=True), k.move((0, 0, z))) for z in (27.7, 16.2, 16.5)]; g.put(fl, k.move((12.25, 20.75, 0))); return {'转角': both('尽头', (g, '石'))}


def endwall():
    """门两边的墙：靠里一条深的凹槽，再是一面贴着针芒的墙垛，最靠门的是大柱。"""
    g, dk = M(), M(); y = p.YW; z1 = TOP
    dk.put(k.grid(np.stack([np.stack([np.linspace(10.9, XW, 6), np.full(6, y + 1.2), np.full(6, z)], -1) for z in np.linspace(ZL, z1, 24)], 0)[::-1]))                 # 凹槽的底
    g.put(box((9.95, y - .30, ZP - 1.2), (11.15, y + 1.3, z1), .10, 2)); [g.put(bundle([(x, y - .31, .13), (x + e * .17, y - .27, .07), (x - e * .17, y - .27, .06)], ZP, z1, None, .05)) for x, e in ((10.05, 1), (11.05, -1))]; g.put(bundle([(11.36, y + .92, .16), (11.60, y + 1.0, .08), (11.78, y + .98, .11), (12.02, y + 1.06, .07), (12.55, y + 1.0, .10), (12.80, y + .95, .16)], ZL, z1, None, .05)); g.put(f.chain(ZP + 4, 35, .82, 2.3, 7), k.move((10.55, y - .37, 0)))
    m = pierced(-10.0, 10.0, ZP, z1, _tall(2 * DW, ZP, DZS, DZT, 0, 1.12), y, 7, 24); return {'尽头的墙': both('尽头', (g, '石'), (dk, '石暗')), '门上的墙': Part('尽头', [(m, '石')])}


def ribs():
    """往上收进雾里的骨：从大柱的头和转角起，往殿心弯，是灯罩的骨架。"""
    g = M(); z1 = 46.5
    def bow(P, r):
        P = curve(np.array(P, float), step=.7); s = np.linspace(1, .6, len(P)); g.put(tube(P, r * s, 12)); T = unit(np.gradient(P, axis=0)); N = np.cross(T, unit(np.cross(T, UP) + 1e-9)); [g.put(tube(P + N * r * .9 * s[:, None] + np.cross(T, N) * q * r * .75, r * .42 * s, 8)) for q in (-1, 1)]
    for y in (PIERS[1], PIERS[2]): bow([(XW + .05, y, 29), (XW - .3, y, 33), (XW - 2.0, y, 37.5), (XW - 6, y, 42), (0, y, z1)], .34)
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
