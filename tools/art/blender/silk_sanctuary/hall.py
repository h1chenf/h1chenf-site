"""后殿：一圈壁柱、柱间一褶一褶的石墙、右墙五扇高窗、收到一点的拱肋、地面和踏步。
墙不砌成一格一格的，刻成从高处垂下来的石头帷幔：离远了看是哥特的密柱，走近了是布褶。这座殿本来就是给一块布盖的。"""
import math, numpy as np
import plan as p, kit as k
from plan import A, Part
from kit import M, rng, ss, noise1, unit, curve, tube, lathe, sweep, circle, flame, flame_arch, box, plate, grid
UP = A(0, 0, 1)
CTOP = 23.9                                    # 每个开间贴着墙的那道拱，最高到哪


def to(T): return lambda V: np.asarray(V, float) @ T[:3, :3].T + T[:3, 3]
def wall_arch(t): t = np.asarray(t, float); return p.ZCAP + (CTOP - p.ZCAP) * (1 - np.abs(2 * t - 1) ** 1.9) ** .62        # t 0..1 从左柱到右柱


def folds(w, seed, lo=.34, hi=.95, deep=.26):
    """一片帷幔的横截面：宽窄不一的褶，鼓的圆、缝里窄而深。返回 (u, y)，y 往屋里是负的。"""
    g = rng(seed); W = []
    while sum(W) < w: W.append(g.uniform(lo, hi) * (.55 if g.random() < .3 else 1))
    W = np.array(W) * w / sum(W); u, y, at = [], [], -w / 2
    for i, q in enumerate(W):
        d = deep * min(1, q / .62) * g.uniform(.75, 1.15); t = np.linspace(0, 1, 9)[:-1]; u += list(at + q * t); y += list(-d * np.sin(math.pi * t) ** .62 * (1 + .25 * (t - .5) * g.choice([-1, 1]))); at += q
    return np.array(u + [w / 2]), np.array(y + [0.])


def drape(w, seed, z0, ztop, rows=7, sway=.05, **kw):
    """帷幔墙：褶从上到下微微游动。ztop(u) 给每条褶顶到哪。"""
    u, y = folds(w, seed, **kw); zt = ztop(u); X = np.zeros((rows, len(u), 3)); t = np.linspace(0, 1, rows)
    for i, a in enumerate(t): z = z0 + (zt - z0) * a; q = noise1(z * .16 + u * .22, seed) * sway * math.sin(math.pi * a); X[i] = np.stack([np.clip(u + q, -w / 2, w / 2), y * (1 + .22 * noise1(z * .11 + u, seed + 3)), z], 1)
    return grid(X)


def shaft(r, z0, z1, sides=10, rings=()):
    """细长的圆柱，隔一段一道箍。"""
    prof = [(r, z0)]
    for z in rings: prof += [(r, z - .14), (r * 1.34, z - .10), (r * 1.42, z), (r * 1.34, z + .10), (r, z + .14)]
    return lathe(prof + [(r, z1)], sides)


def bell(r, h, s=14):
    """柱头：一道绞绳箍，上头一圈往外翻的布角。"""
    m = lathe([(r * 1.02, -.10 * h), (r * 1.28, -.06 * h), (r * 1.30, 0), (r * 1.05, .06 * h), (r * 1.08, .30 * h), (r * 1.32, .62 * h), (r * 1.72, .84 * h), (r * 1.80, .90 * h), (r * 1.80, h), (0, h)], s); n = 7
    for i in range(n):
        a = math.tau * i / n; t = np.linspace(0, 1, 7); w = .56 * r * np.sin(math.pi * np.minimum(t * .9 + .1, 1)) ** .6 * (1 - .4 * t); out = r * (1.05 + .85 * t ** 2.2); z = h * (.04 + .86 * t - .30 * np.maximum(t - .72, 0) ** 1.1); X = np.stack([np.stack([out - .10 * r * abs(q), w * q, z], 1) for q in (-1, -.4, 0, .4, 1)], 1); m.put(grid(X[:, ::-1]), k.move((0, 0, 0), 1, a)); m.put(grid(X), k.move((0, 0, 0), .985, a))
    return m


def column(ang, seed):
    """一根壁柱：当中一根粗的，前面、两边贴着几根细的，脚下一层层的座。朝殿心那边是 -y。"""
    m = M(); g = rng(seed); z1 = p.ZCAP
    m.put(shaft(.36, 0, z1, 14, (6.2 + g.uniform(-.2, .2), 12.6)), k.move((0, .02, 0)))
    for x, y, r in ((0, -.42, .155), (-.30, -.30, .115), (.30, -.30, .115), (-.46, -.06, .10), (.46, -.06, .10), (-.15, -.40, .06), (.15, -.40, .06)): m.put(shaft(r, 0, z1, 9, (6.2, 12.6) if r > .11 else ()), k.move((x, y, 0)))
    m.put(bell(.50, 1.05), k.move((0, -.10, z1 - .95))); m.put(lathe([(.88, 0), (.88, .55), (.80, .62), (.80, 1.05), (.70, 1.12), (.72, 1.25), (.62, 1.36), (.50, 1.42)], 8, math.pi / 8), k.move((0, -.10, 0)))
    return M().put(m, k.move((0, 0, 0), 1, ang))


RIB = A((-.17, .16), (-.17, .02), (-.11, -.04), (-.115, -.12), (-.075, -.17), (-.085, -.25), (-.05, -.31), (0, -.33), (.05, -.31), (.085, -.25), (.075, -.17), (.115, -.12), (.11, -.04), (.17, .02), (.17, .16))      # 肋的截面：往下鼓的一溜线脚
THIN = RIB * [.62, .62]


def vault():
    """每个开间一片拱面：贴墙那道拱上的每一点，各走一条弧收到殿心那一点。肋骑在上头，一个开间五根。"""
    web, big, thin = M(), M(), M(); s = np.linspace(0, 1, 26) ** 1.25; n = 17
    for j, (a, b, name) in enumerate(p.bays()):
        t = np.linspace(0, 1, n); e = lambda c: p.BOSS if c[1] > p.BOSS[1] else A(p.AXIS, c[1]); ea, eb = e(a), e(b); W = a + (b - a) * t[:, None]; E = ea + (eb - ea) * t[:, None]; zw = wall_arch(t); q = np.abs(2 * t - 1); P1 = 1.62 + .75 * q; P2 = .80 - .24 * q
        X = np.zeros((n, len(s), 3)); X[:, :, :2] = W[:, None] + (E - W)[:, None] * s[None, :, None]; X[:, :, 2] = zw[:, None] + (p.RIDGE - zw)[:, None] * (1 - (1 - s[None]) ** P1[:, None]) ** P2[:, None]; web.put(grid(X))
        for i in (0, 4, 8, 12) + ((16,) if j == len(p.bays()) - 1 else ()):
            P = X[i]; P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .02]]; hz = unit(np.r_[(E - W)[i], 0]); T = np.gradient(P, axis=0); T = unit(T); up = np.cross(np.cross(T, UP) if abs(T[0][2]) < .999 else np.cross(hz, UP), T); up = unit(np.where(np.linalg.norm(up, axis=1, keepdims=True) < 1e-6, -hz, up)); (big if i in (0, 16) else thin).put(sweep(P, RIB if i in (0, 16) else THIN, up=up))
    r = np.linspace(0, 1, 5); big.put(lathe([(0, -.95), (.35, -.90), (.55, -.62), (.95, -.50), (1.05, -.30), (.95, -.12), (.6, .1), (0, .1)], 16), k.move((*p.BOSS, p.RIDGE - .1))); return web, big, thin


def window():
    """一扇高窗，自己的坐标：u 横着，y 往外，z 向上。返回 (石框, 窗花, 玻璃)。"""
    w, z0, zs, zt = 2.75, p.SILL, p.HEAD, p.TIP; fr, tr, gl = M(), M(), M(); O = flame_arch(w, z0, zs, zt, 14)
    for d, y, r in ((.0, .0, .07), (.15, -.06, .07), (.36, -.13, .10)): L = k.offset(O, d); fr.put(k.rim(L, r, y, 8))
    a, b = O, k.offset(O, .42); n = len(O); fr.add(np.vstack([np.c_[a[:, 0], np.full(n, .20), a[:, 1]], np.c_[b[:, 0], np.full(n, -.12), b[:, 1]]]), np.stack([np.arange(n), (np.arange(n) + 1) % n, (np.arange(n) + 1) % n + n, np.arange(n) + n], 1))
    line = lambda P, r, y=.12: tr.put(tube(np.c_[np.asarray(P)[:, 0], np.full(len(P), y), np.asarray(P)[:, 1]], r, 7, up=(0, -1, 0)))
    line(A((0, z0), (0, zs + .1)), .085)
    for q in (-1, 1):
        t = np.linspace(0, 1, 13); line(np.stack([q * (w / 2 - (w / 2) * t), zs - .55 + 1.25 * np.sin(t * math.pi / 2) ** .8 * 1.0], 1), .06)                                                      # 两个小尖
        f = flame(.72, 1.7, 14, (q * .62, zs + .10), -.10 * q); tr.put(k.rim(f, .05, .12, 6))
        line(np.stack([q * w / 4 + 0 * t, z0 + (zs - .1 - z0) * t], 1), .035)
    tr.put(k.rim(flame(.62, 1.55, 14, (0, zs + 1.05)), .055, .12, 6))
    V, T = k.tri2d(k.resample(O, .5)); gl.add(np.c_[V[:, 0], np.full(len(V), .19), V[:, 1]], T); return fr, tr, gl


def parts():
    P = {}; low, up_, line, col = M(), M(), M(), M(); at = []; fr, tr, gl = window(); C = p.columns()
    for j, (a, b, name) in enumerate(p.bays()):
        w = np.linalg.norm(b - a); T = to(p.frame(a, b)); ba = lambda u, w=w: wall_arch(np.clip(u / w + .5, 0, 1))
        if name in p.WINDOWS:
            low.put(drape(w, 40 + j, .5, lambda u: 0 * u + 13.7), T); at.append(p.frame(a, b)); O = [[-w / 2, 13.9], [w / 2, 13.9], *[(x, float(ba(np.array(x)))) for x in np.linspace(w / 2, -w / 2, 21)]]; up_.put(plate(O, [k.offset(flame_arch(2.75, p.SILL, p.HEAD, p.TIP, 14), .36)], .10), lambda V, T=T: T(np.asarray(V) + [0, -.02, 0]))
        else: low.put(drape(w, 40 + j, .5, ba, rows=11, lo=.30, hi=1.05), T)
    # 窗台那一溜线脚、墙脚，绕殿一圈；没有窗的后墙上，窗台线脚收细成一道箍
    path = lambda z, off: np.vstack([np.c_[C + unit(np.c_[p.AXIS - C[:, 0], np.clip(p.BOSS[1] - C[:, 1], None, 0)]) * off, np.full(len(C), z)]]); sill = A((-.10, -.62), (.16, -.62), (.20, -.48), (.34, -.40), (.36, -.26), (.24, -.18), (.30, -.05), (.46, .06), (.46, .20), (.34, .27), (-.10, .30)); base = A((-.1, 0), (.42, 0), (.42, .34), (.30, .42), (.32, .58), (.20, .70), (-.1, .72)); n = len(p.WALL) - 1
    line.put(sweep(path(14.42, 0)[n:], sill * [-1, 1], up=UP)); line.put(sweep(path(14.42, 0)[:n + 1], sill * [-.55, .6], up=UP)); line.put(sweep(path(0, 0), base * [-1, 1], up=UP))
    for i, c in enumerate(C): d = p.BOSS - c if c[1] > p.BOSS[1] else A(p.AXIS - c[0], 0); col.put(column(math.atan2(d[1], d[0]) + math.pi / 2, 60 + i), k.move((*c, 0)))
    web, big, thin = vault(); P['后殿_帷幔墙'] = Part('后殿', [(low, '黑石')]); P['后殿_窗间墙'] = Part('后殿', [(up_, '黑石')]); P['后殿_线脚'] = Part('后殿', [(line, '黑石')]); P['后殿_壁柱'] = Part('后殿', [(col, '黑石')]); P['拱顶_面'] = Part('后殿', [(web, '拱面')]); P['拱顶_肋'] = Part('后殿', [(big, '肋石')]); P['拱顶_细肋'] = Part('后殿', [(thin, '肋石')])
    P['高窗_框'] = Part('后殿', [(fr, '黑石')], at); P['高窗_花'] = Part('后殿', [(tr, '黑石')], at); P['高窗_光'] = Part('窗光', [(gl, '窗')], at); return P
