"""前面的框景：大拱的两条腿（一层层退进去的石块）、贴在外头的拱肋和小铁灯、两头的铁栅门、台面和台沿、三级踏步。"""
import math, numpy as np
import plan as p, kit as k
from plan import A, Part, here
from kit import M, rng, ss, noise1, unit, tube, lathe, sweep, circle, flame, flame_arch, box, plate, grid


class Curve:
    """大拱的边：给弧长 s 和往外偏多少，得到 (x, z)。"""
    def __init__(s, fn, top, n=400):
        z = np.linspace(0, top, n); P = np.stack([fn(z), z], 1); s.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; T = unit(np.gradient(P, axis=0)); s.P, s.N = P, np.stack([T[:, 1], -T[:, 0]], 1); s.L = s.s[-1]
    def at(s, q, off=0.0): q = np.asarray(q, float); return np.stack([np.interp(q, s.s, s.P[:, i] + 0) + np.asarray(off) * np.interp(q, s.s, s.N[:, i]) for i in (0, 1)], -1)


MAIN = Curve(lambda z: p.jamb(z), 24.35)
WING = Curve(lambda z: 12.35 * (1 - np.clip(z / 19.8, 0, 1) ** 2.8) ** .92, 19.6)       # 外头那道矮一点的拱


def courses(c, off0, off1, y0, y1, h, seed, top=None, split=False, gap=.012, bevel=.035, lo=.80, hi=1.12):
    """沿着拱的边一皮一皮码上去的石块。每块长短、深浅、进出都差一点。"""
    g = rng(seed); m = M(); s = 0.0; top = top or c.L; i = 0
    while s < top - .2:
        e = min(top, s + h * g.uniform(.82, 1.2)); cuts = [off0, off1]
        if split and i % 2: cuts = [off0, off0 + (off1 - off0) * g.uniform(.35, .65), off1]
        for a, b in zip(cuts[:-1], cuts[1:]):
            d = g.uniform(-.012, .012); q = box((a + gap, y0 + d, s + gap), (b - gap, y1, e - gap), bevel, 2); m.put(q, lambda V: np.c_[c.at(V[:, 2], V[:, 0]) @ A((1, 0), (0, 0)) + np.c_[0 * V[:, 0], V[:, 1]], c.at(V[:, 2], V[:, 0])[:, 1]], g.uniform(lo, hi))
        s = e; i += 1
    return m


def rough(m, seed, L=.24, a=.011, b=.005):
    """手凿的石头：切细了再让面起伏一点，棱不是一条直线。"""
    m = k.refine(m, L, lambda c: c[..., 1] < p.ARCH_Y + 1.0); V, _, T, C = m.arrays(); s = V[:, 0] * 1.3 + V[:, 1] * 2.1; d = np.stack([noise1(V[:, 2] * 1.9 + s, seed) * a + noise1(V[:, 2] * 7.3 - s * 3, seed + 1) * b, noise1(V[:, 2] * 1.6 - s, seed + 2) * a + noise1(V[:, 2] * 6.1 + s * 3, seed + 3) * b, 0 * s], 1); return M().add(V + d, T, C)


def rolls(c, spec, top=None, step=.45, n=9):
    """沿着拱的边走的几道圆线脚。spec: [(偏多少, y, 半径)]。"""
    m = M(); s = np.linspace(0, top or c.L, int((top or c.L) / step))
    for off, y, r in spec: Q = c.at(s, off); m.put(tube(np.c_[Q[:, 0], np.full(len(s), y), Q[:, 1]], r, n, up=(0, -1, 0)))
    return m


def spear(h, r=.026):
    """铁栅的一根：杆子，顶上一朵焰形的矛尖。"""
    m = M(); m.put(tube([(0, 0, 0), (0, 0, h)], r, 6)); m.put(lathe([(r, h - .03), (r * 1.9, h), (r * 1.9, h + .03), (r, h + .06), (r * .9, h + .09), (r * 2.4, h + .17), (r * 2.0, h + .25), (r * .8, h + .40), (0, h + .52)], 6)); return m


def gate(w, h):
    """铁栅门：一排矛，三道横档，两边两根粗柱。"""
    m = M(); n = int(w / .235); g = rng(5); b = spear(h)
    for i in range(n + 1): x = -w / 2 + w * i / n; m.put(b if i % 2 else spear(h - .28), k.move((x, 0, 0)))
    for z in (.42, 1.95, h - .62): m.put(box((-w / 2 - .05, -.045, z), (w / 2 + .05, .045, z + .075), .012))
    for q in (-1, 1): m.put(lathe([(.10, 0), (.10, .2), (.062, .24), (.062, h - .3), (.10, h - .26), (.10, h - .14), (.05, h - .08), (.11, h + .10), (.09, h + .24), (.02, h + .52), (0, h + .60)], 8), k.move((q * w / 2, 0, 0)))
    m.put(box((-.13, -.09, 1.72), (.13, .09, 2.02), .02)); return m


def lamp(s=1.0):
    """挂在拱肋上的小铁灯，早就灭了。"""
    m = M(); m.put(lathe([(.02, .62), (.05, .58), (.17, .46), (.19, .43), (.15, .41), (.15, .39)], 6)); m.put(lathe([(.15, .02), (.19, -.01), (.17, -.05), (.06, -.12), (.02, -.24), (0, -.26)], 6)); m.put(tube([(0, 0, .60), (0, 0, .85)], .012, 5))
    for i in range(6): a = math.tau * i / 6; m.put(tube([(.145 * math.cos(a), .145 * math.sin(a), 0), (.150 * math.cos(a), .150 * math.sin(a), .41)], .012, 5))
    m.put(tube([(0, 0, .85), (0, .10, .95), (0, .42, .90)], .02, 6)); return M().put(m, k.move((0, 0, 0), s))


def gatewall():
    """栅门所在的那道墙：一块块石头，中间开一个焰形的门洞。自己的坐标：门洞正中 x=0。"""
    m = M(); g = rng(9); O = k.offset(flame_arch(3.1, -.2, 3.7, 5.9, 14), .10); from_ = lambda z: np.interp(z, O[1:len(O) // 2 + 2, 1], O[1:len(O) // 2 + 2, 0]) if z < O[:, 1].max() else 0; z = 0.0; i = 0
    while z < 17:
        h = g.uniform(.62, .92); half = max(0, from_(z), from_(z + h)) if z < 6.0 else 0
        for q in (-1, 1):
            x = half + (0 if half else 0); end = 3.6
            while x < end - .05: e = min(end, x + g.uniform(.85, 1.6)); e = end if end - e < .4 else e; m.put(box((q * (x + .008), g.uniform(-.015, .015), z + .008), (q * (e - .008), .55, z + h - .008), .03, 1), None, g.uniform(.78, 1.1)); x = e
        z += h; i += 1
    L = flame_arch(3.1, -.2, 3.7, 5.9, 16); [m.put(k.rim(k.offset(L, d), r, y, 8)) for d, y, r in ((.05, .06, .09), (.24, -.06, .11), (.44, .02, .07))]; return m


def deck():
    """台面：干净的黑石板，人在上头打。往后一直铺到踏步。"""
    g = rng(21); m = M(); y = p.FLOOR_FRONT + .32; i = 0
    while y < p.STEP_Y:
        d = 1.25 + .05 * (i % 3); e = min(y + d, p.STEP_Y + .1); x = -16 + g.uniform(0, 1.5)
        while x < 16: w = g.uniform(1.9, 3.1); m.put(box((x + .004, y + .004, -.12), (x + w - .004, e - .004, g.uniform(-.0025, 0)), .008), None, g.uniform(.86, 1.10)); x += w
        y = e; i += 1
    return m


def lip():
    """台沿的断面：最上一皮带圆边，往下一皮退进去一点，再往下没进黑里。"""
    g = rng(23); m = M(); y0 = p.FLOOR_FRONT
    for z1, z0, back, lo, hi, b in ((0, -.31, 0, 1.5, 3.2, .045), (-.33, -.92, .07, 1.1, 2.3, .03), (-.94, -1.62, .05, 1.2, 2.6, .03), (-1.64, -2.4, .06, 1.2, 2.6, .03)):
        x = -16 + g.uniform(0, 1.2)
        while x < 16: w = g.uniform(lo, hi); d = g.uniform(-.012, .012); m.put(box((x + .006, y0 + back + d, z0), (x + w - .006, y0 + 1.2 if z1 < 0 else y0 + .325, z1), b, 3), None, g.uniform(.80, 1.12)); x += w
    m.put(box((-16, y0 + .25, -2.4), (16, y0 + 1.4, -.13))); return m


def steps():
    """三级踏步，横贯整个殿。"""
    m = M(); g = rng(24); h = p.STEP_H / 3
    for i in range(3):
        y, x = p.STEP_Y + .42 * i, -20.0 + g.uniform(0, 1)
        while x < 10.5: w = g.uniform(1.8, 3.4); m.put(box((x + .004, y + g.uniform(-.006, .006), h * i - .1), (x + w - .004, y + (.62 if i < 2 else .9), h * (i + 1)), .018, 2), None, g.uniform(.85, 1.1)); x += w
    m.put(box((-20, p.STEP_Y + 1.7, p.STEP_H - .3), (10.6, 36.5, p.STEP_H - .012))); return m


def parts():
    P = {}; right = lambda m: M().put(m); wider = lambda V: np.asarray(V, float) + np.stack([p.jamb(np.clip(np.asarray(V)[:, 2], 0, 24.3), -1) + p.jamb(np.clip(np.asarray(V)[:, 2], 0, 24.3)), 0 * V[:, 0], 0 * V[:, 0]], 1); left = lambda m: M().put(k.mirrored(m), wider); both = lambda m: M().put(m).put(left(m)); y = p.ARCH_Y
    def leg(n):
        m = M(); [m.put(courses(MAIN, a, b, y + d, y + 2.1, h, n + i, split=c, gap=.0035, bevel=.007, lo=.88, hi=1.07)) for i, (a, b, d, h, c) in enumerate(((.24, .54, .62, .86, False), (.54, .82, .30, .70, False), (.82, 1.24, 0, .80, True), (1.24, 1.44, .20, .74, False)))]; return rough(m, n)
    P['前拱_石'] = Part('前拱', [(leg(31).put(left(leg(41))), '黑石近')])
    P['前拱_线脚'] = Part('前拱', [(both(rolls(MAIN, ((.02, y + .95, .10), (.14, y + .74, .070), (.23, y + .52, .050), (.54, y + .46, .045), (.82, y + .15, .050), (1.48, y + .16, .07), (1.59, y + .28, .05)))), '黑石近')])
    P['前拱_外肋'] = Part('前拱', [(both(rolls(WING, ((-.02, y - .45, .11), (.17, y - .62, .075), (.33, y - .72, .12), (.52, y - .66, .07), (.68, y - .50, .10), (.86, y - .34, .13)))), '黑石近')])
    foot = M()                                                                                                                                                     # 柱脚：两层台座，把线脚都收进去
    for z0, z1, d in ((0, .55, .20), (.55, .62, .14), (.62, 1.02, .10), (1.02, 1.12, .16)): foot.put(box((p.jamb(0) - .10 - d, y - d, z0), (p.jamb(0) + 1.5 + d, y + 2.0, z1), .03, 2)); foot.put(box((12.0 - d, y - .85 - d, z0), (13.45 + d, y + .1, z1), .03, 2))
    P['前拱_柱脚'] = Part('前拱', [(both(foot), '黑石近')]); gx = ((-1, 13.15), (1, 12.77)); P['栅门墙'] = Part('前拱', [(gatewall(), '黑石近')], [here(q * x, y + .62) for q, x in gx]); P['栅门'] = Part('前拱', [(gate(3.2, 3.5), '铁')], [here(q * x, y + .80) for q, x in gx])
    at = []
    for q, s in ((-1, 9.7), (-1, 11.0), (1, 9.4)): X = WING.at(s, .33); at.append(here(q * X[0], y - 1.25, X[1] - .5, 0, 1.25))
    P['小铁灯'] = Part('前拱', [(lamp(), '铁')], at); P['台面'] = Part('地面', [(deck(), '黑石地')]); P['台沿'] = Part('地面', [(lip(), '台沿石')]); P['踏步'] = Part('地面', [(steps(), '踏步石')]); return P
