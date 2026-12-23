"""零碎：地上滚着的大线轴、积在地上像雪一样的线头、雕像脚下两层布台、大拱腿上挂着的布条。"""
import math, numpy as np
import plan as p, kit as k, drape
from plan import A, Part, here
from kit import M, rng, ss, noise1, unit, lathe, tube, grid, box
from slope import height


def spool(r, h, seed, full=1.0, cone=0.0, turns=26):
    """木芯线轴：两头木盘，当中一圈圈缠着线，线面微微鼓、有几圈松了。轴竖着，原点在正中。返回 (木, 线)。"""
    w, t = M(), M(); g = rng(seed); q = h / 2; w.put(lathe([(r * .30, -q), (r * .84, -q), (r * .90, -q + .012 * h), (r * .90, -q + .045 * h), (r * .84, -q + .060 * h), (r * .50, -q + .10 * h), (r * .50, q - .10 * h), (r * .84, q - .060 * h), (r * .90, q - .045 * h), (r * .90, q - .012 * h), (r * .84, q), (r * .30, q), (r * .27, q - .05 * h), (r * .27, -q + .05 * h)], 28, close=True))
    for z in (-q + .03 * h, q - .03 * h): w.put(lathe([(0, -.02 * h), (r * .28, -.02 * h), (r * .28, .02 * h), (0, .02 * h)], 14), k.move((0, 0, z * .86)), .25)
    n = turns * 6 + 1; z = np.linspace(-q + .062 * h, q - .062 * h, n); u = np.linspace(0, 1, n); prof = r * full * (.90 + .10 * np.sin(math.pi * u) ** .5 - cone * u) + r * .018 * np.abs(np.sin(math.pi * u * turns)) + r * .02 * noise1(u * 9, seed); prof[:3] = r * A(.5, .74, .86); prof[-3:] = r * A(.86, .74, .5) * (1 - cone); a = np.arange(33) * math.tau / 32; wob = 1 + .010 * noise1(np.add.outer(u * 14, a * .6), seed + 1); wob[:, -1] = wob[:, 0]; R = prof[:, None] * wob; t.put(grid(np.stack([R * np.cos(a), R * np.sin(a), np.repeat((z + .0)[:, None], 33, 1) + .012 * h * np.sin(a + seed) * np.sin(math.pi * u)[:, None]], -1), (.80 + .20 * np.abs(np.sin(math.pi * u * turns)))[:, None].repeat(33, 1).ravel()))
    return w, t


def tail(P, r=.014): return tube(k.curve(A(*P), 26), r, 5)


def lie(x, y, r, rz, z=0.0, tilt=0.0):
    """躺着的线轴：轴横过来，朝 rz 那个方向，搁在地上。"""
    c, s = math.cos(rz), math.sin(rz); ax = A(c * math.cos(tilt), s * math.cos(tilt), math.sin(tilt)); e1 = unit(np.cross(A(0, 0, 1), ax)); e2 = np.cross(ax, e1); o = np.eye(4); o[:3, 0], o[:3, 1], o[:3, 2], o[:3, 3] = e1, e2, ax, (x, y, z + r); return o


# 线轴：(哪一种, x, y, 朝向（度）, 斜多少度, 搁多高)。前面几只是照着图摆的，后面沿着山脚撒
NEAR = [('大', -6.75, 3.95, 4, 0, 0), ('中', -7.52, 3.42, 66, 52, .02), ('中', -8.05, 3.62, 24, 30, .52), ('小', -5.0, 4.6, 6, 0, 0), ('小', -4.35, 5.0, -28, 0, 0), ('小', -8.75, 3.42, 34, 22, .02), ('中锥', 8.55, 3.9, 3, 0, 0), ('小', 9.05, 4.15, 118, 26, .10), ('小', 7.85, 4.35, -6, 0, 0), ('中', 6.95, 4.6, 128, 38, .02), ('小锥', 7.0, 5.2, 80, 82, .22), ('小', 6.5, 4.8, 10, 0, 0), ('小锥', 5.75, 5.6, 96, 84, 0), ('小', 6.0, 5.1, -40, 0, 0), ('小', 5.2, 5.9, 4, 0, 0), ('小锥', 4.6, 6.6, 20, 0, 0)]
KIND = {'大': (.36, 1.02, 1, 1.0, 0.0), '中': (.29, .74, 2, 1.0, 0.0), '小': (.20, .50, 3, .96, .0), '中锥': (.27, .88, 4, .98, .10), '小锥': (.21, .55, 5, .96, .34)}


def scatter(seed=8):
    """沿着两边山脚和踏步前撒小线轴，越往里越密。"""
    g = rng(seed); out = []; free = lambda x, y, r: all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in taken); taken = [(x, y, KIND[n][1] * .5) for n, x, y, *_ in NEAR]
    for _ in range(3000):
        side = g.choice(['左', '右'], p=(.25, .75)); y = g.uniform(4.6, 15.0); x = (-5.0 + .12 * (y - 5)) if side == '左' else np.interp(y, [4.6, 7.5, 10.4, 13.3, 15], [7.4, 6.2, 4.7, 3.2, 2.6]); x += g.normal(0, .42) - (.45 if side == '右' else -.5); n = g.choice(['小', '小', '小锥', '中', '中锥']); r = KIND[n][1] * .5
        if float(height(A(x), A(y), side)[0]) > .16 or not free(x, y, r * .95): continue
        taken.append((x, y, r)); up = n.endswith('锥') and g.random() < .4; out.append((n, x, y, g.uniform(0, 360), 84 if up else 0, 0))
        if len(out) >= 46: break
    return out


def lint():
    """积在地上的线头：前沿毛毛的一道，往里一整片白，薄得能看见底下石板的缝。踏步上也落着。"""
    m = M(); g = rng(31); x = np.arange(-12.6, 12.6, .12); front = p.LINT_Y + .16 * noise1(x * .7, 1) + .10 * noise1(x * 2.3, 2) + .06 * noise1(x * 7, 3); t = np.r_[0, .02, .06, .14, .26, .42, .62, .82, 1] ** 1.0; Y = front[:, None] + (p.STEP_Y - .02 - front[:, None]) * t[None]; Z = .004 + .022 * ss(0, .3, Y - front[:, None]) * (1 + .6 * noise1(x[:, None] * 1.4 + Y * .9, 4)) + .02 * np.maximum(noise1(x[:, None] * .8 - Y * 1.1, 5), 0); Z[:, 0] = .001; X = np.repeat(x[:, None], len(t), 1); m.put(grid(np.stack([X, Y, Z], -1)[:, :], np.clip(.74 + .30 * ss(0, 1.6, Y - front[:, None]) + .08 * noise1(X * .9 + Y, 6), 0, 1.1).ravel()))
    for _ in range(420):                                                                                                 # 前沿外头零星的几缕
        a = g.uniform(0, 3.14); L = g.uniform(.10, .42); c = A(g.uniform(-9, 9.5), p.LINT_Y + g.normal(.25, .30), .006); q = np.linspace(-1, 1, 7); w = .035 * L / .3 * (1 - q ** 2) ** .5 + .004; d = A(math.cos(a), math.sin(a), 0); e = A(-d[1], d[0], 0); C = c + d * (q * L / 2)[:, None] + e * (.25 * L * noise1(q * 1.4, int(g.integers(999))))[:, None]; m.put(grid(np.stack([C - e * w[:, None], C + A(0, 0, .010), C + e * w[:, None]], 1)))
    for i in range(3):                                                                                                   # 踏步面上薄薄一层，断断续续
        y = p.STEP_Y + .42 * i; z = p.STEP_H / 3 * (i + 1); x = np.arange(-12.4, 9, .14); e = np.clip(.18 + .30 * noise1(x * .8, 20 + i) + .12 * noise1(x * 3, 30 + i), 0, .40); Y = np.stack([y + .41 - e, y + .41 - e * .5, y + .42 + 0 * x], 1); m.put(grid(np.stack([np.repeat(x[:, None], 3, 1), Y, np.stack([0 * x + z + .003, z + .02 + 0 * x, z + .02 + 0 * x], 1)], -1)))
    top = []; x = np.arange(-17, 9, .3); y = np.arange(p.STEP_Y + 1.0, 31, .5); X, Y = np.meshgrid(x, y, indexing='ij'); m.put(grid(np.stack([X, Y, p.STEP_H + .012 + .03 * noise1(X * .7 + Y * .5, 9)], -1), np.clip(.74 + .12 * noise1(X * .5 - Y * .4, 11), 0, 1).ravel())); return m


# 大拱腿上挂着的布条：(x, y, 顶多高, 多长, 多粗)
RAGS = [(-9.70, 4.42, 10.6, 3.6, .95), (-9.42, 4.52, 6.6, 2.6, .80), (9.42, 4.45, 11.8, 4.2, 1.0), (9.72, 4.45, 7.4, 5.2, 1.15), (10.45, 4.02, 7.9, 4.4, 1.15), (10.80, 4.05, 4.9, 2.2, .85), (-10.75, 4.02, 7.8, 2.6, .85)]
# 腿脚下的：(钉在哪 x、y、多高, [(往哪边淌（弧度）, 从钉子到半腰的几成处起头, 落地以后再拖多远, 摊多宽), ...])
FEET = [(-9.82, 3.98, 3.3, ((-.75, 1, .75, 1.3), (.80, 1, .9, 1.4), (.05, 1, .8, 1.3), (.45, .62, .9, 1.2), (-.35, .55, .8, 1.1), (.10, .34, .9, 1.2))), (-9.15, 3.86, 2.05, ((.75, 1, 1.0, 1.3), (-.30, 1, .8, 1.2), (.25, .6, 1.0, 1.2))), (10.42, 3.92, 2.0, ((-.85, 1, 1.0, 1.4), (.70, 1, .8, 1.3), (-.10, 1, .9, 1.4), (-.45, .6, 1.0, 1.2), (.30, .5, .8, 1.1))), (9.55, 3.88, 1.6, ((-.70, 1, 1.0, 1.3), (.35, 1, .8, 1.2), (-.15, .6, 1.0, 1.1))), (11.15, 3.86, 1.25, ((-.35, 1, .8, 1.1), (.60, 1, .7, 1.0)))]


def cascade(x, y, z, L, w, seed):
    """钉子上挂下来的一长串：一小片接一小片，上头那片盖着下头那片的根，边上全是尖角。"""
    g = rng(seed); n = max(3, round(L / .52)); out = []
    for i in reversed(range(n)):
        t = i / max(n - 1, 1); q = min(1.15, L * .55) * g.uniform(.8, 1.15) * (1 - .25 * t); c = z - t * (L - q); dx = lambda h: .07 * noise1(h * .9 + seed, 3); a = g.normal(0, .35) + .35 * (-1) ** i; m = np.linspace(0, 1, 5); wide = w * g.uniform(.34, .50) * (1 - .30 * t); out.append(drape.hang(np.stack([x + dx(c) + (dx(c - q) - dx(c)) * m + .05 * (-1) ** i * m, y - .05 - .010 * (n - i) - .03 * m, c - q * m], 1), (math.cos(a), math.sin(a), 0), [(0, .05), (.18, wide * .55), (.6, wide), (1, wide * .85)], int(g.integers(1 << 20)), n=3, zig=.42, tips=(2, 4), cap=.09, step=.05, amp=.62, tuck=.02))
    return out


def parts():
    P = {}; use = {}
    for n, x, y, a, t, z in NEAR + scatter(): use.setdefault(n, []).append(lie(x, y, KIND[n][0], math.radians(a), z, math.radians(t)))
    for n, at in use.items(): r, h, s, f, c = KIND[n]; w, t = spool(r, h, s, f, c); P['线轴_' + n] = Part('线轴', [(w, '轴木'), (t, '白线')], at)
    t = M(); [t.put(tail(q)) for q in (((-7.4, 3.62, .30), (-7.55, 3.5, .10), (-7.9, 3.42, .02), (-8.5, 3.5, .015), (-8.9, 3.4, .015)), ((-6.22, 3.95, .30), (-6.1, 3.7, .08), (-5.6, 3.55, .015), (-4.8, 3.7, .015), (-4.2, 3.5, .015)), ((8.1, 3.8, .2), (7.6, 3.6, .03), (6.9, 3.7, .015), (6.0, 3.55, .015)))]; P['线轴_线头'] = Part('线轴', [(t, '白线')])
    P['积线_地'] = Part('积线', [(lint(), '积线')]); g = rng(77); R = []; new = lambda: int(g.integers(1 << 20)); G = drape.Ground((-13.5, 1.5), (13.5, 6.5), lambda x, y: 0 * x)
    for i, q in enumerate(RAGS): R += [(m, str(g.choice(['白绸', '灰绸'], p=(.6, .4)))) for m in cascade(*q, 300 + i)]
    for x, y, z, F in FEET:                                                                                              # 腿脚下：从钉子上挂下来，落地摊开
        S = [(drape.fan, dict(x=x, y=y, L=far, seed=new(), W=(.1, w), n=int(g.integers(6, 9)), head=a, sway=.3, cap=.10, zig=.10, up=.015 + .012 * i + .05 * (f < 1), drop=(z * f, .03 + .13 * z * (1 - f), .05 + .13 * z), step=.06)) for i, (a, f, far, w) in enumerate(F)]; flat = drape.Ground((x - 4, y - 4), (x + 4, y + 3), lambda x, y: 0 * x); R += [(m, str(g.choice(['白绸', '灰绸', '蓝灰绸'], p=(.66, .22, .12)))) for m in drape.build(flat, [S], 99)]
    S = []
    for _ in range(46): q = g.choice([-1, 1]); x = q * g.uniform(7.8, 11.4) if g.random() < .5 else (g.uniform(-8.8, -4.2) if q < 0 else g.uniform(5.2, 9)); S.append((drape.fan, dict(x=x, y=g.uniform(3.5, 4.4), L=g.uniform(.5, 1.1), seed=new(), W=(.12, g.uniform(.35, .75)), n=int(g.integers(3, 6)), head=g.uniform(-1.5, 1.5), sway=.8, cap=.045, amp=.35, zig=.25, step=.06)))      # 山脚散着的小片，摊在地上
    R += [(m, str(g.choice(['白绸', '灰绸']))) for m in drape.build(G, [S[::2], S[1::2]], 9)]; out = {}
    for m, c in R: out.setdefault(c, M()).put(m)
    P.update({f'散布_{c}': Part('碎布', [(m, c)]) for c, m in out.items()}); return P
