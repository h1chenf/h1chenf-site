"""零碎：地上滚着的大线轴、积在地上像雪一样的线头、雕像脚下两层布台、大拱腿上挂着的布条。"""
import math, numpy as np
import plan as p, kit as k, drape
from plan import A, Part, here
from kit import M, rng, ss, noise1, unit, lathe, tube, grid, box
from slope import height, lip


def spool(r, h, seed, full=1.0, cone=0.0, turns=58):
    """木芯线轴：两头木盘，当中一圈圈缠着线，线面微微鼓、有几圈松了。轴竖着，原点在正中。返回 (木, 线)。"""
    w, t = M(), M(); g = rng(seed); q = h / 2; w.put(lathe([(r * .30, -q), (r * .84, -q), (r * .90, -q + .012 * h), (r * .90, -q + .045 * h), (r * .84, -q + .060 * h), (r * .50, -q + .10 * h), (r * .50, q - .10 * h), (r * .84, q - .060 * h), (r * .90, q - .045 * h), (r * .90, q - .012 * h), (r * .84, q), (r * .30, q), (r * .27, q - .05 * h), (r * .27, -q + .05 * h)], 28, close=True))
    for z in (-q + .03 * h, q - .03 * h): w.put(lathe([(0, -.02 * h), (r * .28, -.02 * h), (r * .28, .02 * h), (0, .02 * h)], 14), k.move((0, 0, z * .86)), .25)
    n = turns * 6 + 1; z = np.linspace(-q + .062 * h, q - .062 * h, n); u = np.linspace(0, 1, n); prof = r * full * (.90 + .10 * np.sin(math.pi * u) ** .5 - cone * u) + r * .010 * np.abs(np.sin(math.pi * u * turns)) + r * .030 * noise1(u * 7, seed) + r * .012 * noise1(u * 31, seed + 9); prof[:3] = r * A(.5, .74, .86); prof[-3:] = r * A(.86, .74, .5) * (1 - cone); a = np.arange(33) * math.tau / 32; wob = 1 + .010 * noise1(np.add.outer(u * 14, a * .6), seed + 1); wob[:, -1] = wob[:, 0]; R = prof[:, None] * wob; t.put(grid(np.stack([R * np.cos(a), R * np.sin(a), np.repeat((z + .0)[:, None], 33, 1) + .012 * h * np.sin(a + seed) * np.sin(math.pi * u)[:, None]], -1), (.80 + .20 * np.abs(np.sin(math.pi * u * turns)))[:, None].repeat(33, 1).ravel()))
    return w, t


def tail(P, r=.0055): return tube(k.curve(A(*P), 60) + np.c_[.05 * noise1(np.linspace(0, 9, 60), 3), .05 * noise1(np.linspace(0, 9, 60), 4), np.zeros(60)], r, 5)


def lie(x, y, r, rz, z=0.0, tilt=0.0):
    """躺着的线轴：轴横过来，朝 rz 那个方向，搁在地上。"""
    c, s = math.cos(rz), math.sin(rz); ax = A(c * math.cos(tilt), s * math.cos(tilt), math.sin(tilt)); e1 = unit(np.cross(A(0, 0, 1), ax)); e2 = np.cross(ax, e1); o = np.eye(4); o[:3, 0], o[:3, 1], o[:3, 2], o[:3, 3] = e1, e2, ax, (x, y, z + r); return o


# 线轴：(哪一种, x, y, 朝向（度）, 斜多少度, 搁多高)。前面几只是照着图摆的，后面沿着山脚撒
NEAR = [('大', -5.45, .06, 3, 0, 0), ('中', -6.35, .02, 62, 48, .02), ('中', -4.55, .10, -8, 0, 0), ('中', -7.55, 3.05, 24, 30, .10), ('小', -5.0, 4.6, 6, 0, 0), ('小', -4.35, 5.0, -28, 0, 0), ('小', -8.75, 3.0, 34, 22, .02), ('中', .62, .04, 6, 0, 0), ('小', 1.50, .10, -14, 0, 0), ('小', 2.2, 1.15, 24, 0, .02), ('中锥', 3.6, -1.62, 5, 0, 0), ('小锥', 5.0, -1.88, 70, 82, .10), ('小', 5.6, -1.86, -12, 0, 0), ('中', 2.7, 3.0, 128, 38, .02), ('小锥', 3.3, 4.4, 80, 82, .10)]      # 前面三只和中间那两只就在人走的线上，矮的先跳、高的后跳
KIND = {'大': (.36, 1.02, 1, 1.0, 0.0), '中': (.29, .74, 2, 1.0, 0.0), '小': (.20, .50, 3, .96, .0), '中锥': (.27, .88, 4, .98, .10), '小锥': (.21, .55, 5, .96, .34)}


def scatter(seed=8):
    """沿着两边山脚和踏步前撒小线轴，越往里越密。"""
    g = rng(seed); out = []; free = lambda x, y, r: all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in taken); taken = [(x, y, KIND[n][1] * .5) for n, x, y, *_ in NEAR]
    for _ in range(6000):
        side = g.choice(['左', '右'], p=(.25, .75)); y = g.uniform(3.4 if side == '左' else -1.8, 15.0); x = g.uniform(-10, -2) if side == '左' else g.uniform(0, 9); n = g.choice(['小', '小', '小锥', '中', '中锥']); r = KIND[n][1] * .5; H = height(x + A(0, .7, -.7, 0, 0), y + A(0, 0, 0, .7, -.7), side)
        if H[0] > .10 or H[1:].max() < .16 or (-.9 < y < .8) or (y < 0 and x < 6) or not free(x, y, r * .95): continue
        taken.append((x, y, r)); up = n.endswith('锥') and g.random() < .4; out.append((n, x, y, g.uniform(0, 360), 84 if up else 0, 0))
        if len(out) >= 52: break
    return out


def lint():
    """积在地上的线头：前沿毛毛的一道，往里一整片白，薄得能看见底下石板的缝。踏步上也落着。"""
    m = M(); g = rng(31); x = np.arange(-12.6, 12.6, .12); front = p.LINT_Y + .16 * noise1(x * .7, 1) + .10 * noise1(x * 2.3, 2) + .06 * noise1(x * 7, 3); t = np.r_[0, .02, .06, .14, .26, .42, .62, .82, 1] ** 1.0; Y = front[:, None] + (p.STEP_Y - .02 - front[:, None]) * t[None]; Z = .004 + .022 * ss(0, .3, Y - front[:, None]) * (1 + .6 * noise1(x[:, None] * 1.4 + Y * .9, 4)) + .02 * np.maximum(noise1(x[:, None] * .8 - Y * 1.1, 5), 0); Z[:, 0] = .001; X = np.repeat(x[:, None], len(t), 1); m.put(grid(np.stack([X, Y, Z], -1)[:, :], np.clip(.74 + .30 * ss(0, 1.6, Y - front[:, None]) + .08 * noise1(X * .9 + Y, 6), 0, 1.1).ravel()))
    for _ in range(420):                                                                                                 # 前沿外头零星的几缕
        a = g.uniform(0, 3.14); L = g.uniform(.10, .42); c = A(g.uniform(-9, 9.5), p.LINT_Y + g.normal(.25, .30), .006); q = np.linspace(-1, 1, 7); w = .035 * L / .3 * (1 - q ** 2) ** .5 + .004; d = A(math.cos(a), math.sin(a), 0); e = A(-d[1], d[0], 0); C = c + d * (q * L / 2)[:, None] + e * (.25 * L * noise1(q * 1.4, int(g.integers(999))))[:, None]; m.put(grid(np.stack([C - e * w[:, None], C + A(0, 0, .010), C + e * w[:, None]], 1)))
    for i in range(3):                                                                                                   # 踏步面上薄薄一层，断断续续
        y = p.STEP_Y + .42 * i; z = p.STEP_H / 3 * (i + 1); x = np.arange(-12.4, 9, .14); e = np.clip(.18 + .30 * noise1(x * .8, 20 + i) + .12 * noise1(x * 3, 30 + i), 0, .40); Y = np.stack([y + .41 - e, y + .41 - e * .5, y + .42 + 0 * x], 1); m.put(grid(np.stack([np.repeat(x[:, None], 3, 1), Y, np.stack([0 * x + z + .003, z + .02 + 0 * x, z + .02 + 0 * x], 1)], -1)))
    top = []; x = np.arange(-17, 9, .3); y = np.arange(p.STEP_Y + 1.0, 31, .5); X, Y = np.meshgrid(x, y, indexing='ij'); m.put(grid(np.stack([X, Y, p.STEP_H + .012 + .03 * noise1(X * .7 + Y * .5, 9)], -1), np.clip(.74 + .12 * noise1(X * .5 - Y * .4, 11), 0, 1).ravel())); return m


# 大拱腿上挂着的破布条：(x, y, 顶多高, 多长, 多宽)。照图：左边一条细的，右边三条
RAGS = [(-9.72, 4.30, 6.5, 2.0, .17), (9.36, 4.36, 11.5, 3.5, .24), (9.72, 4.24, 5.7, 3.9, .25), (10.16, 3.95, 7.0, 4.3, .30)]


def rag(x, y, z, L, w, seed):
    """钉子上挂下来的一条：上头拧成一股，往下散开，几层错着，边上全撕了。"""
    g = rng(seed); out = []
    for i in range(6): l = L * (1 - .13 * i) * g.uniform(.86, 1.0); h = 0 if i < 3 else g.uniform(.12, .42) * L; t = np.linspace(0, 1, 9); W = w * g.uniform(.40, .95); d = g.normal(0, .35) * w; P = np.stack([x + d * ss(0, .5, t) + .10 * w * noise1(t * 3, seed + i), y - .02 - .022 * i - .05 * np.sin(math.pi * t), z - h - (l - h) * t], 1); out.append((k_(P, W, g, i), str(g.choice(['白绸', '灰绸', '蓝灰绸'], p=(.6, .34, .06)))))
    return out
def k_(P, W, g, i): return drape.hang(P, (1, .25 * g.normal(), 0), [(0, .03), (.08, .35 * W), (g.uniform(.25, .5), W), (g.uniform(.6, .8), W * g.uniform(.5, .9)), (1, W * g.uniform(.4, .9))], int(g.integers(1 << 20)), n=int(g.integers(3, 6)), amp=.8, zig=.55, tips=(1, 4), cap=.10, res=8, step=.045)


def parts():
    P = {}; use = {}
    for n, x, y, a, t, z in NEAR + scatter(): use.setdefault(n, []).append(lie(x, y, KIND[n][0], math.radians(a), z, math.radians(t)))
    for n, at in use.items(): r, h, s, f, c = KIND[n]; w, t = spool(r, h, s, f, c); P['线轴_' + n] = Part('线轴', [(w, '轴木'), (t, '白线')], at)
    t = M(); [t.put(tail(q)) for q in (((-6.4, -.05, .30), (-6.6, -.25, .06), (-7.0, -.3, .015), (-7.6, -.1, .015), (-8.2, -.2, .015)), ((-4.95, -.2, .30), (-4.8, -.35, .06), (-4.2, -.4, .015), (-3.3, -.2, .015), (-2.6, -.35, .015)), ((.9, -.2, .3), (1.1, -.4, .04), (.4, -.6, .015), (-.5, -.45, .015)))]; P['线轴_线头'] = Part('线轴', [(t, '白线')])
    P['积线_地'] = Part('积线', [(lint(), '积线')]); g = rng(77); R = []; new = lambda: int(g.integers(1 << 20)); G = drape.Ground((-13.5, -3.5), (13.5, 10.5), lambda x, y: lip(y, 0 * x))
    for i, q in enumerate(RAGS): R += rag(*q, 300 + i)
    S = []
    while len(S) < 44:
        side = str(g.choice(['左', '右'], p=(.35, .65))); x, y = (g.uniform(-10, -4), g.uniform(3.0, 8)) if side == '左' else (g.uniform(1, 9), g.uniform(-2.1, 8)); H = height(x + A(0, .5, -.5, 0, 0), y + A(0, 0, 0, .5, -.5), side)
        if H[0] > .05 or H[1:].max() < .10: continue
        S.append((drape.fan, dict(x=x, y=y, L=g.uniform(.5, 1.1), seed=new(), W=(.12, g.uniform(.35, .75)), n=int(g.integers(3, 6)), head=g.uniform(-1.5, 1.5), sway=.8, cap=.045, amp=.35, zig=.25, step=.06)))      # 山脚散着的小片，摊在地上
    R += [(m, str(g.choice(['白绸', '灰绸']))) for m in drape.build(G, [S[::2], S[1::2]], p.EYES)]; out = {}
    for m, c in R: out.setdefault(c, M()).put(m)
    P.update({f'散布_{c}': Part('碎布', [(m, c)]) for c, m in out.items()}); return P
