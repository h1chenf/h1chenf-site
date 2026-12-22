"""蜡：从顶上那圈圆孔垂下来的引线往下浇，先在每座塔顶积成一顶帽，再顺着立柱淌到大檐，漫过檐口挂成蜡坠，两侧一直流到地上。
用法：melt.py [名字 ...]（不给名字就全做，四个一起跑，结果存 npz）。长度米，半径厘米。"""
import math, os, subprocess, sys, time, numpy as np
import plan as p, kit as k, organ, wax as w0
from plan import DAIS, PLAT
from organ import TOWERS, FLATS, LEDGE, CAN, DOOR
from kit import M, A, ss, noise1, rng, unit, curve
UP = A(0, 0, 1); ID = (np.eye(3), np.zeros(3))
drip = k.drip
LP = A((-12.7, 20.6), (-12.6, 19.6), (-11.7, 19.2), (-10.6, 19.4), (-10.0, 19.0), (-8.6, 18.3), (-7.5, 18.1), (-7.1, 17.6), (-6.0, 17.2), (-4.9, 17.6), (-4.5, 18.0), (-2.4, 18.0), (-1.9, 17.4), (-1.2, 16.7), (0, 16.4))
LX = np.r_[LP[1:, 0], -LP[1:-1, 0][::-1]]; LY = np.r_[LP[1:, 1], LP[1:-1, 1][::-1]]
yl = lambda x: np.interp(x, LX, LY) - .30                # 大檐的檐口在 x 处有多靠前


def tongue(P, r, end=1.0, side=None, flat=1.0):
    """一条往下淌的蜡：P 是走向，r 起头多粗。中段收细，梢头鼓成圆头。"""
    P = np.asarray(P, float); n = len(P); u = np.linspace(0, 1, n); R = r * (1 - .42 * ss(.1, .75, u)) * (1 + .07 * noise1(u * 5, int(abs(P[0, 0]) * 97) % 991)); R[-3:] = np.array([.66, .74, .52]) * r * end; return (P, R, None if flat == 1 else R * flat, side)


def fall(a, b, n=14, bow=0.0, seed=0, wob=.10):
    """从 a 到 b 往下走的线，bow 往台前鼓多少。"""
    u = np.linspace(0, 1, n); P = np.asarray(a, float) + (np.asarray(b, float) - a) * u[:, None]; P[:, 1] -= bow * np.sin(np.pi * np.minimum(u * 1.2, 1)) ; P[:, 0] += wob * noise1(u * 3.1, seed) * u; return P


def cap(name, side, seed):
    """一座塔顶上的蜡帽：一整坨扣下来，圆舌头搭在管子前头，两边的最长，和立柱上的蜡连成一股。"""
    x, y, _, z0, z1, zt, w = TOWERS[name]; x *= side; g = rng(seed); ch = []; hw = w / 2; cy = y + 1.0; u = np.linspace(0, 1, 16); H = zt - z1
    ch.append((np.c_[0 * u + x, 0 * u + cy, z1 - .30 + (H + .30) * u], 100 * (hw + .26) * np.interp(u, [0, .10, .25, .42, .62, .80, .93, 1], [.45, .92, 1.02, .93, .70, .46, .27, .12]), 100 * (hw + .10) * np.interp(u, [0, .10, .25, .42, .62, .80, .93, 1], [.45, .92, 1.02, .93, .70, .46, .27, .12]), A(1, 0, 0)))
    at = lambda a, e, z: A(x + (hw + e) * math.cos(a), cy + (hw - .02 + e) * math.sin(a), z); n = int(9 + 4 * w); big = min(1.0, w / 3.2)
    ch.append((A(*[at(a, .06, z1 + .32) for a in np.linspace(-1.04 * math.pi, .04 * math.pi, 26)]), 27 * (.6 + .4 * big), None, None))                                  # 塔顶那圈银檐整圈包住，别从蜡里露出两道缝
    for i in range(n):
        a = -math.pi * (i + .5 + g.uniform(-.25, .25)) / n; q = abs(math.cos(a)); L = (.55 + 2.6 * q ** 2.2 + g.uniform(-.2, .75)) * (.55 + .45 * big) * H / 2.6; r = g.uniform(24, 36) * (.62 + .38 * big); P = curve(A(at(a, -.62 * hw, z1 + H * .72), at(a, -.18, z1 + H * .36), at(a, .16, z1 + .16), at(a, .17, z1 - L * .5), at(a, .13, z1 - L)), 16); ch.append(tongue(P, r, 1.12))
        for j in range(g.integers(2, 5)): b = a + g.uniform(-.16, .16); ch.append(icicle(at(b, .15, z1 - L * g.uniform(.1, .85)), g.uniform(.5, 1.9) * (.55 + .45 * big), r * g.uniform(.30, .50), seed * 31 + i * 7 + j))
    for i in range(int(n * 1.3)): a = -math.pi * g.random(); q = g.uniform(.25, .9); ch.append(tongue(curve(A(at(a, -hw * .8 * q, zt - H * (.12 + .3 * q)), at(a, -hw * .25, z1 + H * .42), at(a, .02, z1 + H * .16)), 9), g.uniform(16, 26) * big, 1.2))      # 帽子上叠着的一道道
    return ch


def runs(name, side, seed, zb=None):
    """顺着塔两边的立柱往下淌，越往下越厚，和大檐上的蜡连上。"""
    x, y, _, z0, z1, zt, w = TOWERS[name]; x *= side; g = rng(seed + 77); ch = []; zb = z0 - .9 if zb is None else zb; big = min(1.0, w / 3.2)
    for q in (-1, 1):
        X = x + q * (w / 2 + .02); Y = y + .62; n = 22; z = np.linspace(z1 + .2, zb, n); u = np.linspace(0, 1, n); r = 100 * (.17 + .11 * big) * (1.20 - .52 * ss(0, .5, u) + .75 * ss(.62, 1, u)) * (1 + .13 * noise1(z * 1.3, seed + q)); ch.append((np.c_[X + .07 * noise1(z * .7, seed + 3 + q), Y - .22 * ss(.5, 1, u), z], r, None, None))
        for j in range(5): a = g.uniform(-.24, .24); t = g.uniform(0, .55); L = g.uniform(1.6, 6.0) * (z1 - zb) / 16; za = z1 + .1 - t * (z1 - zb); ch.append(tongue(np.c_[np.full(12, X + a) + .05 * noise1(np.linspace(0, 3, 12), seed + j), np.full(12, Y - .20 - .05 * j), np.linspace(za, max(zb, za - L), 12)], g.uniform(12, 20) * (.6 + .4 * big), 1.25))
    return ch


def strands(x, y, z1, z2, r, w, n, seed):
    """挂在两座塔中间的一股股：粗细、起头、长短都错开，只有一半淌到檐上，剩下的半路收成尖。"""
    g = rng(seed); ch = []; H = z1 - z2
    for i in range(n):
        f = (i + .5) / n * 2 - 1 + g.uniform(-.15, .15); long_ = i % 2 == 0; a = z1 - H * (g.uniform(0, .10) if long_ else g.uniform(.02, .30)); l = a - z2 if long_ else H * g.uniform(.28, .62); m = 20; u = np.linspace(0, 1, m); X = x + f * w / 2 + .09 * noise1(u * 3 + i, seed); e = np.interp(u, [0, .12, .5, .85, 1], [.45, .85, .72, .95, 1.15] if long_ else [.45, .9, .70, .36, .12]); ch.append((np.c_[X, y - .10 * (i % 2) - .05 * noise1(u * 4, seed + i), a - l * u], r * g.uniform(.75, 1.15) * e * (1 + .10 * noise1(u * H * .8, seed + 7 * i)), None, None))
        for j in range(3): k_ = g.uniform(.1, .8); ch.append(icicle(A(x + f * w / 2 + g.uniform(-.15, .15), y - .22, a - l * k_), g.uniform(.6, 1.8), r * g.uniform(.28, .42), seed * 9 + i * 4 + j))
    return ch


def swag(a, b, sag, r, seed, L=1.4, y=0):
    """两座塔之间搭着的一条蜡：中间往下坠，底下一排蜡坠。"""
    g = rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); d = float(np.linalg.norm((b - a)[:2])); n = max(12, int(d / .16)); u = np.linspace(0, 1, n); P = a + (b - a) * u[:, None]; P[:, 2] -= sag * 4 * u * (1 - u); R = r * (1 + .16 * noise1(u * d * 1.4, seed) + .25 * np.abs(2 * u - 1) ** 2); ch = [(P, R, R * 1.25, None), (P + [0, .30, .22], R * .9, None, None)]
    return ch + fringe(P - [0, r * .004, r * .006], L, r * .42, seed + 1, .15, .7, .26)


def bundle(x, y, z0, z1, rx, ry, L, seed, n=24):
    """塔脚垂下来的一束蜡：从管脚之间的一个尖起头，一道道顺着往外撇，过了檐口各自往下垂，一长一短错开，梢头都是尖的。
    z0 起头多高，z1 檐口多高，rx、ry 檐口处多宽多厚，L 檐口底下最长垂多少。"""
    g = rng(seed); H = z0 - z1; pr = lambda t: .08 + .92 * ss(-.12, 1.06, t) ** 1.15; u = np.linspace(0, 1, 12); ch = [(np.c_[0 * u + x, 0 * u + y + .12, z0 - .05 - (H + .35) * u], 100 * rx * .84 * pr(u) * np.where(u > .97, .8, 1), 100 * ry * .80 * pr(u) * np.where(u > .97, .8, 1), A(1, 0, 0))]
    for i in range(n):
        f = (i + .5 + g.uniform(-.3, .3)) / n * 2 - 1; a = -math.pi / 2 + f * 1.52; on = lambda t, e=0.0: A(x + (rx * pr(t) + e) * math.cos(a), y + (ry * pr(t) + e) * math.sin(a), z0 - H * t); t0 = g.uniform(0, .30) + .35 * (i % 3 == 1)
        l = L * (1 - .50 * abs(f) ** 1.5) * (g.uniform(.66, 1.10) if i % 2 else g.uniform(.20, .60)); cut = g.uniform(.80, 1.0); e = g.uniform(-.06, .10); P = [on(t, e * t) for t in np.linspace(t0, cut, 7)]; q = P[-1]; o = A(math.cos(a), math.sin(a), 0); P += [q + o * d - UP * l * v for d, v in ((.07, .22), (.05, .55), (.0, 1.0))]
        m = 20; P = curve(np.array(P), m); s_ = np.linspace(0, 1, m); h = np.interp(P[:, 2], [q[2] - l, q[2] - l * .45, q[2], q[2] + H], [.13, .52, 1.0, .42]); ch.append((P, 100 * g.uniform(.19, .30) * (rx / 2.2) ** .5 * h * (1 + .10 * noise1(s_ * 6, seed + i)), None, None))
        for j in range(3): t = g.uniform(.72, 1); w = on(t, .10) - UP * g.uniform(0, .5) * l * (t > .9); ch.append(icicle(w + A(g.uniform(-.14, .14), 0, 0), g.uniform(.45, 1.35) * (.5 + .25 * L), g.uniform(7, 13), seed * 13 + i * 5 + j))
    return ch


def icicle(q, L, r, seed=0, n=12):
    """一根蜡坠：根粗、往下收细，梢头是圆的。"""
    u = np.linspace(0, 1, n); P = np.asarray(q, float) + np.c_[.05 * L * noise1(u * 1.7, seed) * u, .03 * L * noise1(u * 1.9, seed + 5) * u, -L * u]; return P, r * np.maximum((1 - u) ** .72 * (1 + .10 * noise1(u * 4.5, seed + 2)), .20), None, None


def fringe(P, L, r, seed=0, step=.17, size=1.5, root=.34, lo=.16, ends=.35, deep=.10):
    """沿一条檐边密密挂下来的一排蜡坠：长短跟着起伏走，几根长的带着一群短的，根上连成一片。L：最长多长；size：起伏多宽。"""
    P = np.asarray(P, float); g = rng(seed * 17 + 3); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; D = s[-1]; at = lambda q: np.stack([np.interp(q, s, P[:, a]) for a in range(3)], -1); ch = []; n = max(6, int(D / .12)); q = np.linspace(0, D, n); w = lambda q: (.5 + .5 * noise1(np.asarray(q) / size, seed)) ** 1.3 * (ends + (1 - ends) * ss(0, .16, np.minimum(np.asarray(q), D - np.asarray(q)) / D)); C = at(q); h = root * L * (.35 + .65 * w(q))
    ch.append((C - UP * (h * .35)[:, None], r * .85 * (1 + .15 * noise1(q * 2.2, seed + 1)), 100 * h * .5 + r * .5, np.broadcast_to(unit(np.cross(unit(P[-1] - P[0]), UP)), C.shape))); x = g.uniform(0, step)
    while x < D:
        e = float(w(x)); l = L * (lo + (1 - lo) * e * g.uniform(.45, 1.12)); l = l * (1.35 if g.random() < .10 else 1); rr = r * (.50 + .55 * e) * g.uniform(.75, 1.2); ch.append(icicle(at(x) + [g.normal(0, .02), g.uniform(-deep, deep * .6), 0], l, rr, seed * 53 + int(x * 100))); x += step * g.uniform(.6, 1.5)
    return ch


def lumps(xa, xb, seed, zt=LEDGE, r=.62, step=.85, fwd=0.0, L=1.4):
    """大檐上漫过来的蜡：几道并着翻过檐口，各垂各的，底下带一排蜡坠。"""
    g = rng(seed); ch = []; n = max(1, round(abs(xb - xa) / step)); m = 14; u = np.linspace(0, 1, m)
    for i in range(n):
        x = xa + (xb - xa) * (i + .5 + g.uniform(-.18, .18)) / n; y = float(yl(x)) - fwd; R = r * g.uniform(.78, 1.22); d = R * g.uniform(1.3, 2.3)
        for f in (-.72, -.18, .30, .78):
            X = x + f * R + g.uniform(-.08, .08); up = R * g.uniform(.45, .95); l = d * g.uniform(.55, 1.35); q = g.uniform(-.06, .10); ch.append((curve(A([X, y + 1.2, zt + up * 1.1], [X, y + .35, zt + up * .8], [X, y - .10 - q, zt - .05], [X, y - .16 - q, zt - l * .6], [X, y - .10 - q, zt - l]), m), 100 * R * g.uniform(.40, .56) * np.interp(u, [0, .3, .6, .85, 1], [.5, 1.0, .88, .50, .18]), None, None))
        ch += fringe(A([x - R * .85, y - .10, zt - d * .35], [x, y - .16, zt - d * .62], [x + R * .85, y - .10, zt - d * .35]), L * g.uniform(.7, 1.25), 13 * (.7 + .5 * R), seed * 7 + i, .15, .7, .2)
    return ch


def rimwax(xa, xb, seed, L=2.0, r=15, z=LEDGE - .15, fwd=.05, **kw):
    """跟着大檐的边走的一排蜡坠。"""
    x = np.linspace(xa, xb, max(8, int(abs(xb - xa) / .2))); return fringe(np.c_[x, yl(x) - fwd, 0 * x + z], L, r, seed, **kw)


def roots(x, y, z0, side, seed, w, out=1.0):
    """塔边立柱上的蜡淌到檐上，像树根一样往外撇开。"""
    g = rng(seed); ch = []
    for i in range(6): t = (i + .5) / 6; q = side * (w / 2 + .05); o = side * out * (.15 + .95 * t) * g.uniform(.85, 1.15); h = g.uniform(2.0, 3.6) * (1 - .35 * t); ch.append((curve(A([x + q, y + .5, z0 + h], [x + q + o * .16, y + .34, z0 + h * .48], [x + q + o * .55, y + .12, z0 - .1], [x + q + o, y - .10, z0 - .95]), 14), g.uniform(22, 32) * (.7 + .3 * out) * np.interp(np.linspace(0, 1, 14), [0, .4, .8, 1], [.62, .8, 1.15, .8]), None, None))
    return ch


def veil(x, zt, L, seed, side, w=1.3, n=6, r=24, fwd=.3):
    """一幅搭下来的蜡帘：当中最长、两边短，每一股都从檐上起头，梢头收成尖尖的蜡坠。"""
    g = rng(seed); ch = []
    for i in range(n):
        q = (i + .5) / n * 2 - 1 + g.uniform(-.12, .12); l = L * (1 - .55 * abs(q) ** 1.3) * g.uniform(.80, 1.12); m = 18; t = np.linspace(0, 1, m); X = x + q * w / 2; y0 = float(yl(X)); z = zt + .50 - (l + .5) * t; d = np.clip((zt - z) / (LEDGE - DAIS), 0, 1); y = y0 + .75 - (.75 + fwd) * ss(0, .5 / (l + .5) + .06, t) - .62 * d ** 1.3 - .10 * (1 - abs(q)); R = r * g.uniform(.78, 1.2) * (1 - .30 * ss(.05, .45, t)) * np.interp(t, [0, .55, .80, .93, 1], [1, .92, .52, .24, .10]) * (1 + .10 * noise1(z * 1.1, seed + i)); ch.append((np.c_[side * (X + .12 * noise1(z * .45, seed + i)), y, z], np.maximum(R, 4.0), None, None))
        for j in range(3): k_ = int(g.integers(5, 15)); ch.append(icicle(A(side * (X + g.uniform(-.16, .16)), y[k_] - R[k_] * .004, z[k_]), g.uniform(.5, 1.7), g.uniform(7, 12), seed * 11 + i * 5 + j))
    return ch


def cascade(side, seed):
    """两侧的蜡瀑：靠外那半截一直淌到台子上，褶子又深又长；前头再一幅幅搭下来，长短不齐；往里那半截只挂到一半，露出后头的长龛。"""
    g = rng(seed); ch = lumps(side * 8.1, side * 12.6, seed + 1, LEDGE, .72, .90, .10, 1.8)
    for lay, (n, r0, back) in enumerate(((8, 56, 0), (9, 36, .26))):
        for i in range(n):
            u = (i + g.uniform(.15, .85)) / n; x = 9.95 + 2.85 * u; y = float(yl(x)); m = 24; t = np.linspace(0, 1, m); z = LEDGE - .2 + (DAIS - LEDGE + .2) * t; d = (LEDGE - z) / (LEDGE - DAIS); bump = .30 * noise1(z * .30, seed + 9 * i + lay) + .30 * (i % 2) - .15; fy = y - .10 - .50 * np.clip(d, 0, 1) ** 1.3 - back + bump; fx = x + .55 * (u - .25) * np.clip(d, 0, 1) ** 1.2 + .22 * noise1(z * .27, seed + i + 50 * lay)
            top = g.uniform(-.15, .55); over = np.c_[side * (fx[0] + A(-.25, -.12, -.03) * g.uniform(.4, 1.6)), fy[0] + A(1.5, .95, .32), LEDGE + top + A(.42, .34, .10)]; P = curve(np.vstack([over, np.c_[side * fx, fy, z][1:]]), m + 5); z = P[:, 2]; t = np.linspace(0, 1, m + 5)            # 从檐面上翻过来再往下淌，各翻各的，檐口才不是一条平线
            ch.append((P, r0 * g.uniform(.78, 1.25) * (1.02 - .36 * ss(.05, .5, t) + .46 * ss(.74, 1, t)) * (1 + .13 * noise1(z * .7, seed + 7 * i + lay)), None, None))
    for i, (x, L, w, r, f) in enumerate(((8.55, 4.6, 1.0, 20, .12), (9.45, 6.4, 1.3, 24, .22), (10.45, 8.6, 1.5, 26, .52), (11.35, 5.6, 1.4, 25, .62), (12.25, 9.0, 1.3, 27, .52), (10.95, 3.6, 1.6, 22, .74), (12.0, 3.0, 1.4, 21, .74), (9.0, 2.8, 1.2, 18, .34))): ch += veil(x + g.uniform(-.12, .12), LEDGE - .1, L * g.uniform(.9, 1.12), seed + 80 + i, side, w, 6 if w < 1.35 else 7, r, f)
    for i in range(6): y = 19.6 + .62 * i; z = np.linspace(LEDGE + .3, DAIS if i % 2 == 0 else g.uniform(3, 7), 18); ch.append(tongue(np.c_[side * (12.7 + .55 * np.linspace(0, 1, 18) ** 1.4), np.full(18, y), z], g.uniform(44, 62), 1.1))
    return ch + heap((side * 11.0, 17.5), 2.3, 1.1, DAIS, seed + 5, 1.0) + heap((side * 9.5, 17.3), 1.3, .55, DAIS, seed + 6, .9)


def heap(c, R, h, z, seed, squash=.8):
    """淌到地上堆起来的一堆：中间高，边上一圈圆头往外漫。"""
    g = rng(seed); ch = w0.pool(c, R, seed, 15, 13, squash, z, False, 2); u = np.linspace(0, 1, 8)
    for i in range(9 if h > .5 else 0): a, q = g.uniform(0, 2 * math.pi), .62 * R * g.random() ** .7 * (i > 0); e = h * (1 - .75 * q / (.62 * R + .01)) * g.uniform(.7, 1.1); r = g.uniform(30, 48) * R / 1.6; ch.append((np.c_[c[0] + q * math.cos(a) + 0 * u, c[1] + q * math.sin(a) * squash + 0 * u, z - .05 + e * u], r * (1 - .55 * u ** 1.6), None, None))
    return ch


def lintel(side, seed):
    """两扇门上头那道檐挂下来的一排。"""
    x = np.linspace(2.15, 4.95, 16); ch = fringe(np.c_[side * x, 0 * x + 18.2, 8.72 + .12 * noise1(x * 1.3, seed)], 2.5, 16, seed, .16, .9, .30); top = np.c_[side * x, 0 * x + 18.35, 8.95 + 0 * x]; ch.append((top, 34 * (1 + .25 * noise1(x * 1.8, seed + 2)), 26 * (1 + .25 * noise1(x * 1.8, seed + 2)), A(0, 1, 0))); return ch


def canopy(seed=0):
    """华盖上的蜡：每朵山花的尖上扣一小顶，顺着两边的骨淌进花与花之间的凹里，再从凹里漫过檐口挂下来；当中的短，露出里头的针。"""
    c = CAN; g = rng(seed); ch = []; at = lambda a, e, z: A((c['r'] + e) * math.cos(a), c['y'] + (c['r'] + e) * math.sin(a), z); zc = c['z']; G = organ.gables()
    for i, (a, w, h, z0) in enumerate(G):
        o, e = A(math.cos(a), math.sin(a), 0), A(-math.sin(a), math.cos(a), 0); base = at(a, .06, z0); f = k.flame(w, h, 22); lean = lambda P: P - o * (.16 * (P[:, 2] - z0))[:, None]; big = h / 1.85
        for q in (-1, 1):
            E = f[:23] * [q, 1]; m = 15; E = E[::-1][: 19]; P = curve(base + E[:, :1] * e + UP * E[:, 1:], m); P = lean(P) + o * .10; ch.append((P, 100 * (.10 + .10 * big) * np.interp(np.linspace(0, 1, m), [0, .1, .5, 1], [.55, .8, 1.05, 1.25]) * (1 + .16 * noise1(np.arange(m) * .8, seed + i * 3 + q)), None, None))
        for j in range(3 + 3 * (i == 3)): x = g.uniform(-.55, .55) * w * .5; zt = h * (.92 - 1.1 * abs(x) / w) * g.uniform(.72, 1.0); l = zt * g.uniform(.45, 1.05); t = np.linspace(0, 1, 12); P = base + e * x + UP * (zt - l * t)[:, None] + 0 * t[:, None]; ch.append((lean(P) + o * .09, 100 * g.uniform(.09, .15) * (.6 + .4 * big) * np.interp(t, [0, .25, .7, 1], [.5, 1, .8, .28]), None, None))                       # 面上淌下来的几道，不全盖住
    b = np.linspace(-math.pi * .99, -math.pi * .01, 44); edge = lambda e, z, z_=0: np.c_[(c['r'] + e) * np.cos(b), c['y'] + (c['r'] + e) * np.sin(b), 0 * b + zc + z + z_]; ch.append((edge(.20, .42, .07 * noise1(b * 5, seed)), 23 * (1 + .22 * noise1(b * 6, seed)), None, None))
    V = [-math.pi] + [(G[i][0] + G[i + 1][0]) / 2 for i in range(6)] + [0]
    for i, a in enumerate(V):                                                                          # 从凹里漫出来的
        for j in range(3): a_ = a + g.uniform(-.13, .13); R = g.uniform(.15, .25); l = g.uniform(.7, 2.3) * (.55 if i in (3, 4) else 1); ch.append((curve(A(at(a_, -.35, zc + 1.15), at(a_, .10, zc + .78), at(a_, .30, zc + .30), at(a_, .30, zc - l * .45), at(a_, .26, zc - l)), 15), 100 * R * np.interp(np.linspace(0, 1, 15), [0, .3, .55, .82, 1], [.55, 1.0, .82, .42, .14]), None, None))
    for lay, (e, L, r, st) in enumerate(((.34, 3.0, 14, .16), (.16, 2.0, 11, .17))): P = edge(e, .15); m = len(b) // 2; ch += fringe(P[:m - 2], L, r, seed + 11 + lay, st, .8, .24) + fringe(P[m + 2:], L, r, seed + 21 + lay, st, .8, .24) + fringe(P[m - 6:m + 6], L * .50, r * .9, seed + 31 + lay, st, .5, .24)
    return ch


def pier(side, seed):
    """石墩上淌下来的几道，和墩脚的一堆。"""
    g = rng(seed); ch = []; x = side * 5.75
    for q, L in ((-1.0, 5.6), (-.82, 3.2), (.95, 7.2), (.75, 4.0), (1.08, 9.0)): z = np.linspace(LEDGE - .2, LEDGE - .2 - L, 16); ch.append(tongue(np.c_[x + side * q + .06 * noise1(z * .8, seed), np.full(16, 17.12), z], g.uniform(20, 30), 1.2))
    for q in (-1.02, 1.0): z = np.linspace(LEDGE - .2, DAIS - .05, 26); u = np.linspace(0, 1, 26); ch.append((np.c_[x + side * (q + .05 * u) + .07 * noise1(z * .6, seed + 9), 17.10 - .28 * ss(.55, 1, u), z], g.uniform(19, 25) * (1.15 - .45 * ss(0, .5, u) + .75 * ss(.80, 1, u)), None, None))       # 一直淌到地上的两道
    return ch + w0.pool((side * 4.75, 16.75), 1.0, seed + 1, 13, 7, .7, DAIS, False, 2) + w0.pool((side * 6.8, 16.75), 1.0, seed + 2, 13, 7, .7, DAIS, False, 2)


# ---------- 蜡烛 ----------
def candles(L, seed, base=1.5, z=0.0):
    """L：[(x, y, 半径厘米, 高米)]。返回 (蜡, 芯, 火)。"""
    ch, wk, fl = [], M(), M(); g = rng(seed)
    for i, (x, y, r, h) in enumerate(L):
        ch += fat((x, y), r, h, seed * 7 + i, z, r > 42 or (r > 26 and g.random() < .3)) if r > 22 else w0.candle((x, y), r, h, seed * 7 + i, z, base)[0]; q = r / 100; top = A(x, y, z + h); wk.put(k.tube(curve(A([x, y, z + h - q * .2], [x + q * .02, y, z + h + q * .28], [x + q * .10, y, z + h + q * .46]), 6), np.linspace(q * .055, q * .035, 6), 6)); f = min(q, .12 + .30 * q); fl.put(flamelet(f * .22, f * 1.0), k.move((x + q * .06, y, z + h + q * .26)))
    return ch, wk, fl


def fat(c, r, h, seed, z=0.0, over=False):
    """粗大的蜡烛：口沿厚厚一圈、一边化低了，身上几道又宽又圆的蜡；over 是化得最凶的，整圈漫出来往下搭。"""
    g = rng(seed * 23 + 11); q = r / 100; c = A(c[0], c[1], z); a = np.linspace(0, 2 * np.pi, 33); a0 = g.uniform(-math.pi, 0); low = np.exp(-(((a - a0 + np.pi) % (2 * np.pi) - np.pi) / .7) ** 2); u = np.linspace(-.02, 1, 14); lean = A(*g.normal(0, .010, 2), 0) * h; at = lambda t: c + UP * (h * t) + lean * t * t
    ch = [(np.stack([at(t) for t in u]) - UP * q * .74, r * (1.05 - .07 * u + .025 * noise1(u * 5, seed)), None, None)]; top = at(1.0); ch.append((np.c_[top[0] + q * .82 * np.cos(a), top[1] + q * .82 * np.sin(a), top[2] - q * .12 + q * (.13 * noise1(a * 1.3, seed + 2) * np.sin(a / 2) - .30 * low)], r * .17 * (1 + .18 * np.sin(a * 3 + seed)), None, None))
    on = lambda b, zz, e: c + A(q * e * math.cos(b), q * e * math.sin(b), zz)
    for i, b in enumerate([a0, *(a0 + 2 * np.pi * (np.arange(1, 9) + g.uniform(-.35, .35, 8)) / 9)]):
        L = h * (g.uniform(.55, .95) if i == 0 else g.uniform(.10, .60) ** 1.2); m = 14; t = np.linspace(0, 1, m); w = r * (.30 if i == 0 else g.uniform(.12, .24)); b2 = b + .10 * noise1(t * 3, seed + i); z_ = h - q * .10 - L * t; P = np.stack([on(x, y_, .99 + .05 * min(1, k_ * 3)) for x, y_, k_ in zip(b2, z_, t)]); W = w * (1.1 - .42 * ss(0, .6, t)); W[-3:] = w * np.array([.86, .92, .60]); ch.append((P, W, None, None))
    if over:
        ch.append((np.c_[c[0] + q * .98 * np.cos(a), c[1] + q * .98 * np.sin(a), z + h - q * .22 + q * .10 * noise1(a * 2, seed + 4)], r * .24 * (1 + .2 * noise1(a * 2.2, seed + 5)), None, None))
        for i in range(11): b = 2 * math.pi * (i + g.uniform(-.3, .3)) / 11; L = h * g.uniform(.18, .55); t = np.linspace(0, 1, 12); w = r * g.uniform(.20, .32); P = np.stack([on(b + .05 * math.sin(3 * x + i), h - q * .15 - L * x, 1.03 + .06 * min(1, x * 3)) for x in t]); ch.append((P, w * np.interp(t, [0, .5, .85, 1], [1.0, .80, .78, .45]), None, None))
    return ch + w0.pool((c[0], c[1]), q * 1.35, seed, 9, max(3.0, r * .16), blobs=False, z=z)


def flamelet(r, h):
    t = np.linspace(0, 1, 12); f = np.sqrt(t) * (1 - t) ** .95; return k.lathe(np.c_[r * f / f.max() + 1e-3, h * t], 12)


def bank(side, seed):
    """台子两头的一片蜡烛，中间高两边矮，蜡漫过台沿挂下去。"""
    g = rng(seed); L = []
    for i in range(90):
        u = g.random(); x = 6.2 + 5.2 * u; y = 13.25 + 2.3 * g.random() + (.9 * max(0, (x - 10.2) / 1.4) ** 2); h = (.30 + 2.2 * math.exp(-((u - .30) / .28) ** 2) * g.uniform(.35, 1.0) + .5 * g.random()) * (.55 + .45 * (y - 13.2) / 2.3); r = g.uniform(8, 18)
        if all(math.hypot(x - a, y - b) > (r + c) * .0095 for a, b, c, _ in L): L.append((x, y, r, h))
    ch, wk, fl = candles([(side * x, y, r, h) for x, y, r, h in L], seed, 1.5, DAIS); O = np.array([(5.9, 12.9), (9.9, 12.9), (10.6, 13.03), (11.17, 13.43), (11.57, 14.0), (11.7, 14.7), (11.7, 16.4)]); C = curve(np.c_[O, 0 * O[:, 0] + DAIS + .02], step=.2); C[:, 0] *= side; C = C if side > 0 else C[::-1]
    o = unit(np.cross(np.gradient(C, axis=0), UP)); ch += [(C + UP * .03, 24 * (1 + .2 * noise1(np.arange(len(C)) * .3, seed)), 13, o)] + fringe(C + o * .10 - UP * .03, .95, 12, seed + 3, .19, .9, .30, .12, .8, .05); i = 2
    while i < len(C) - 2: R = g.uniform(.13, .30); d = g.uniform(.45, 1.12); q0 = C[i]; oo = o[i]; ch.append((curve(A(q0 - oo * .5 + UP * .10, q0 + oo * .10 + UP * .06, q0 + oo * (.13 + R * .4) - UP * d * .45, q0 + oo * (.12 + R * .4) - UP * d), 11), 100 * R * np.interp(np.linspace(0, 1, 11), [0, .4, .8, 1], [.8, 1, .82, .55]), None, None)); i += int(g.integers(2, 6))
    return ch, wk, fl


# 两角的大蜡烛，照图上的位置抄：(蜡烛顶在第几列, 第几行, 图上多宽, 立在多深)
LEFT = [(10, 342, 46, 5.4), (42, 357, 30, 5.8), (58, 396, 35, 4.9), (17, 433, 45, 4.4), (77, 428, 21, 5.3), (52, 466, 35, 4.2), (24, 494, 60, 3.4), (76, 498, 25, 4.5), (97, 515, 39, 3.6), (117, 531, 20, 4.3), (131, 546, 35, 3.5), (53, 564, 63, 2.3), (3, 582, 26, 2.1), (97, 583, 28, 2.6), (131, 577, 43, 2.7), (131, 604, 30, 2.0), (21, 631, 42, 1.35), (102, 629, 31, 1.5), (179, 625, 21, 3.0), (158, 638, 30, 1.9), (190, 642, 26, 2.2), (215, 657, 17, 1.8)]
RIGHT = [(1334, 409, 38, 5.6), (1319, 430, 44, 4.7), (1297, 463, 34, 4.4), (1332, 506, 40, 3.6), (1277, 499, 27, 4.9), (1268, 529, 40, 3.7), (1336, 540, 40, 2.7), (1309, 569, 66, 2.2), (1246, 566, 29, 3.9), (1229, 599, 31, 3.0), (1263, 612, 36, 2.6), (1194, 631, 33, 2.0), (1173, 610, 20, 3.6), (1268, 642, 33, 1.5), (1236, 653, 36, 1.6), (1336, 649, 42, 1.3), (1150, 642, 17, 2.7), (1213, 610, 22, 3.8), (1194, 676, 19, 1.3)]


def spot(L):
    out = []
    for u, v, wd, y in L: x, z = p.at_y(u, v, y); d = float((A(x, y, z) - p.CAM) @ p.FWD); out.append((x, y, wd / 2 / (p.F / d) * 100, z))
    return out


def pile(side, seed):
    """前头两角的大蜡烛堆：立在人走的那条线后头，不挡打斗；脚下的蜡往中间摊。"""
    L = spot(LEFT if side < 0 else RIGHT); ch, wk, fl = candles(L, seed, 1.25); g = rng(seed)
    for i, (x, y, R, h) in enumerate(((10.6, 3.6, 2.6, .9), (9.0, 2.7, 1.9, .45), (12.2, 2.6, 1.8, .6), (7.6, 3.1, 1.3, .25), (8.0, 2.2, 1.0, .16), (10.8, 1.95, 1.2, .3))): ch += heap((side * x, y), R, h, 0, seed + 20 + i, .62)
    return ch, wk, fl


def tri(ch, h, kk): return w0.mesh(ch, h, kk)


def organ_wax(part):
    ch = []
    if part == '中':
        ch = cap('中', 1, 3) + runs('中', 1, 4) + bundle(0, 17.05, 14.7, 11.7, 2.25, 1.45, 3.0, 6, 34) + canopy(7) + rimwax(-2.6, 2.6, 8, 2.1, 17, LEDGE - .35, .25, size=.9)
        for q in (-1, 1): ch += roots(0, 17.2, 13.2, q, 9 + q, 3.2, 1.25)
    else:
        q = -1 if part == '左' else 1; s = 100 if q < 0 else 200; X = lambda x, y, z: A(q * x, y, z)
        for i, n in enumerate(('旁', '里', '外', '边')): ch += cap(n, q, s + 10 * i)
        ch += runs('旁', q, s + 5) + runs('里', q, s + 6, 21.5) + runs('外', q, s + 7, 19.0) + runs('边', q, s + 8, 11.8)
        ch += swag(X(1.6, 17.9, 23.4), X(4.95, 18.3, 23.6), 1.7, 40, s + 20, 1.7) + swag(X(2.8, 20.9, 27.8), X(1.6, 20.6, 28.6), .4, 24, s + 21, 1.2) + swag(X(4.4, 21.2, 28.2), X(5.3, 19.4, 25.2), .5, 26, s + 25, 1.3) + swag(X(7.0, 18.5, 21.9), X(8.5, 19.2, 21.0), .5, 34, s + 22, 1.7) + swag(X(8.2, 19.2, 21.0), X(9.4, 19.6, 19.8), .3, 36, s + 26, 1.7) + swag(X(9.9, 19.9, 19.4), X(11.0, 19.7, 17.6), .5, 32, s + 23, 1.7)
        for i, (x, y, z1, z2, r, w, n) in enumerate(((8.95, 18.75, 20.8, 12.0, 25, .55, 5), (9.6, 19.1, 19.8, 12.0, 27, .60, 5), (10.3, 19.3, 18.8, 11.9, 26, .60, 5), (4.85, 18.35, 23.2, 12.4, 19, .30, 3), (7.25, 18.45, 21.6, 12.2, 19, .30, 3))): ch += strands(q * x, y, z1, z2, r, w, n, s + 70 + i)
        ch += bundle(q * 6.0, 17.85, 13.9, 11.6, 1.65, 1.15, 3.6, s + 30, 24) + roots(q * 6.0, 17.9, 12.7, q, s + 35, 2.3, .95) + roots(q * 6.0, 17.9, 12.7, -q, s + 36, 2.3, .85)
        x = np.linspace(1.4, 5.2, 20); ch.append((np.c_[q * x, yl(x) + .10, LEDGE + .28 + .10 * noise1(x * 1.7, s)], 52 * (1 + .24 * noise1(x * 1.5, s + 1)), 40 * (1 + .24 * noise1(x * 1.5, s + 1)), UP)); ch += lumps(q * 1.9, q * 4.9, s + 31, LEDGE + .25, .60, .66, .16, 1.7) + rimwax(q * 1.6, q * 4.9, s + 32, 2.2, 15, LEDGE - .30, .12, size=.8) + lumps(q * 7.1, q * 8.5, s + 33, LEDGE, .55, .75, .05, 1.8)
        for a, y, z0, e, w, o in ((9.2, 19.8, 12.7, 1, 1.9, .9), (9.2, 19.8, 12.7, -1, 1.9, .8), (11.7, 19.5, 12.9, 1, 1.8, .55), (11.7, 19.5, 12.9, -1, 1.8, .9), (11.7, 19.1, 13.1, 1, .4, .95), (9.2, 19.4, 12.9, -1, .3, .8)): ch += roots(q * a, y, z0, q * e, s + 36 + int(a) + e, w, o)            # 外边两座塔脚下的蜡往外摊，檐口就不是一条平线
        ch += lintel(q, s + 40) + cascade(q, s + 50) + pier(q, s + 60)
    return dict(蜡=tri(ch, 5.5, 9))


def small(f, *a, h=3.2, kk=5, floor=None):
    ch, wk, fl = f(*a); m = tri(ch, h, kk)
    if floor is not None: m.V = [np.c_[V[:, :2], np.maximum(V[:, 2], floor)] for V in m.V]                       # 埋在地板底下的压平
    return {'烛': m, '芯': wk, '火': fl}


JOBS = {'琴上的蜡_中': lambda: organ_wax('中'), '琴上的蜡_左': lambda: organ_wax('左'), '琴上的蜡_右': lambda: organ_wax('右'), '台上的蜡烛_左': lambda: small(bank, -1, 11), '台上的蜡烛_右': lambda: small(bank, 1, 12), '墙角的蜡烛_左': lambda: small(pile, -1, 21, h=3.0, kk=6, floor=-.02), '墙角的蜡烛_右': lambda: small(pile, 1, 22, h=3.0, kk=6, floor=-.02)}


def make(name):
    t = time.time(); out = {}
    for x, m in JOBS[name]().items():
        if m.V: V, Q, T, K = m.arrays(); out |= {x + '_V': V.astype(np.float32), x + '_Q': Q.astype(np.int32).reshape(-1, 4), x + '_T': T.astype(np.int32).reshape(-1, 3)}
    np.savez(f'{k.WORK}/{name}.npz', **out); print(name, {x[:-2]: len(v) for x, v in out.items() if x.endswith('_V')}, round(time.time() - t, 1), 's', flush=True)


def lit(tree, V, far=.36, k_=.26): return 1 + k_ * np.exp(-(tree.query(V, workers=-1)[0] / far) ** 1.2)


def parts():
    P = {}
    for n in JOBS:
        f = f'{k.WORK}/{n}.npz'
        if not os.path.exists(f): print('还没做：', n); continue
        z = np.load(f); L = []
        glow = None
        if '火_V' in z.files: from scipy.spatial import cKDTree; glow = cKDTree(z['火_V'][::6])
        for x in ('蜡', '烛', '芯', '火'):
            if x + '_V' in z.files:
                m = M(); V = z[x + '_V'].astype(float); m.add(V, z[x + '_Q']) if len(z[x + '_Q']) else None; m.add(V, z[x + '_T']) if len(z[x + '_T']) else None
                if x == '烛' and glow is not None: m.C = [q * lit(glow, v_) for q, v_ in zip(m.C, m.V)]                                                      # 蜡透光：挨着火的那一圈发亮
                L.append((m, x))
        P[n] = (L, [ID])
    return P


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 1: make(a[0])
    else:
        q = a or list(JOBS); run = []
        while q or run:
            while q and len(run) < 4: run.append(subprocess.Popen([sys.executable, __file__, q.pop(0)], env={**os.environ, 'OMP_NUM_THREADS': '2'}))
            time.sleep(.3); run = [r for r in run if r.poll() is None]
