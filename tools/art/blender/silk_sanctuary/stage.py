"""给人走的地方里，线织的那座桥：从右边布山半腰搭起，弯弯地升到她手边，一直搭到左边。分三截，中间那截最后会被线拽上去，停在她脸前。
地面在 front.py，布山上那一级级在 slope.py 的 WALK。桥是单向的台子：从底下能跳上来。"""
import math, numpy as np
import plan as p, kit as k, figure, statue
from plan import A, Part
from kit import M, rng, ss, noise1, unit, tube
from cloths import Lay, STRIP, T44
PATH = k.curve(A((7.15, 0, 3.02), (6.5, 0, 3.06), (5.8, 0, 3.15), (5.0, 0, 3.27), (4.0, 0, 3.41), (3.0, 0, 3.53), (2.0, 0, 3.63), (1.0, 0, 3.71), (0, 0, 3.77), (-1.5, 0, 3.84), (-3.0, 0, 3.90), (-4.5, 0, 3.97), (-6.3, 0, 4.08)), 500)[:, [0, 2]]      # 人脚下那条线 (X, 高)，从右到左
CUTS = dict(右=(7.1, 3.35), 中=(3.25, -3.55), 左=(-3.65, -6.25))      # 三截各从哪到哪
WIDE = .28                                     # 桥面半宽（一个单位三米）
FACE = A(-5.35, 18.5, 12.66)                   # 中间那截最后停在哪：正中、脚下多高
level = lambda x: np.interp(-np.asarray(x, float), -PATH[:, 0], PATH[:, 1])      # 桥面在 x 处多高
MID = A(sum(CUTS['中']) / 2, 0, float(level(sum(CUTS['中']) / 2)))
SHIFT = FACE - MID


def put(u, y, h):
    """桥自己的坐标 → 世界：u 是 X，y 是进深，h 是离桥面多高（顺着桥面的法向）。桥面两边微微兜起来，两根吊线之间往下坠一点。"""
    u, y, h = np.broadcast_arrays(np.asarray(u, float), np.asarray(y, float), np.asarray(h, float)); e = .02; d = (level(u + e) - level(u - e)) / (2 * e); n = np.sqrt(1 + d * d); H = h + .045 * np.minimum(np.abs(y) / WIDE, 1.1) ** 2.5 - .030 * np.sin(math.pi * u / .62) ** 2 * (.6 + .4 * np.sin(u * 1.7)); return np.stack([u - d / n * H, y, level(u) + H / n], -1)


def weave(x0, x1, seed):
    """一截桥面：十来根绷着的粗线当经，撕碎的绸条一根压一根穿过去当纬，两边留着长短不齐的须。返回 (线, [(绸条, 颜色)])。"""
    g = rng(seed); lo, hi = min(x0, x1), max(x0, x1); rope, cloth = M(), {}
    for j, y in enumerate(np.linspace(-WIDE, WIDE, 11)):
        a, b = lo - g.uniform(.03, .16), hi + g.uniform(.03, .16); u = np.arange(a, b, .045); edge = j in (0, 10); q = np.maximum(np.maximum(lo - u, u - hi), 0); y1 = y + .012 * noise1(u * 1.3, seed + j) + .10 * q * noise1(u * 4, seed + j + 40); h = .011 * np.sin(math.pi * u / .072 + math.pi * j) * (q == 0) - .9 * q ** 1.5; rope.put(tube(put(u, y1, h - .006), (.024 if edge else g.uniform(.009, .014)) * (1 - .6 * np.minimum(q / .4, 1)), 6))
        if edge: [rope.put(tube(put(u, y1 + .021 * np.cos(u * 26 + f), h + .021 * np.sin(u * 26 + f)), .010 * (1 - .6 * np.minimum(q / .4, 1)), 5)) for f in (0, math.pi)]      # 边上那根外头再绞两股
    u0 = lo + .02; i = 0
    while u0 < hi - .02:
        w = g.uniform(.028, .080) * (1.5 if g.random() < .12 else 1); fr = [g.uniform(.02, .10) if g.random() < .62 else .10 + .75 * g.random() ** 2.2 for _ in range(2)]; col = str(g.choice(['白绸', '灰绸', '蓝灰绸'], p=(.62, .32, .06))); s = np.r_[-WIDE - fr[0] + np.linspace(0, fr[0], 7)[:-1], np.linspace(-WIDE, WIDE, 23), WIDE + np.linspace(0, fr[1], 7)[1:]]; q = np.maximum(np.abs(s) - WIDE, 0); f = np.where(s < 0, fr[0], fr[1]); y = np.sign(s) * np.where(q > 0, WIDE + .035 * (1 - np.exp(-q / .03)), np.abs(s)); h = np.where(q > 0, -(q - .035 * (1 - np.exp(-q / .03))) + .012, .012 * np.cos(math.pi * s / (WIDE / 5) + math.pi * i)); sway = q * (.55 * noise1(q * 3 + i, seed + 5) + g.normal(0, .12)) + .010 * noise1(s * 6, seed + i); half = w / 2 * (1 - .72 * ss(0, .06, q)) * (1 - (q / np.maximum(f, 1e-3)) ** 1.6 * .90) * (1 + .22 * noise1(s * 9, seed + 2 * i))
        R = [put(u0 + sway + e * half, y, h + b) for e, b in ((-1, -.004), (-.35, .007), (.3, .002), (1, -.003))]; X = np.stack(R, 1); m = k.grid(X, np.clip(.92 + .1 * noise1(s * 5, seed + i), .6, 1.05)[:, None].repeat(4, 1).ravel()); cloth.setdefault(col, M()).put(m); V, Q, _, C = m.arrays(); N = unit(np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 2]] - V[Q[:, 0]])).reshape(len(s) - 1, 3, 3); N = np.concatenate([N, N[-1:]]); N = np.concatenate([N, N[:, -1:]], 1).reshape(-1, 3); cloth[col].add(V - N * .004, Q[:, ::-1], C); u0 += w * (g.uniform(.85, 1.3) if noise1(np.array([u0 * 1.6]), seed + 77)[0] > -.25 else g.uniform(1.6, 3.2)); i += 1
    return rope, cloth


def rags(lay, x0, x1, seed):
    """桥底下拖着的：碎布条，和更多一根根垂着的断线。返回断线的网格。"""
    g = rng(seed); x = min(x0, x1) + .1; m = M()
    while x < max(x0, x1): L = g.uniform(.20, .50) if g.random() < .75 else g.uniform(.5, 1.0); lay.put(str(g.choice(STRIP)), T44(put(x, g.uniform(-.24, .22), -.03), g.normal(0, .8), A(g.uniform(.20, .42), g.uniform(.2, .35), L / 2.6), g.normal(0, .05))); x += g.uniform(.18, .60)
    for x in g.uniform(min(x0, x1), max(x0, x1), int(abs(x1 - x0) * 22)): L = .12 + .85 * g.random() ** 2; t = np.linspace(0, 1, 9); f = int(g.integers(999)); o = put(x, g.choice([-1, 1]) * WIDE * g.uniform(.5, 1.02), -.01); m.put(tube(o + np.stack([.10 * L * noise1(t * 2.5, f) * t, .06 * L * noise1(t * 2.5, f + 3) * t, -L * t], 1), g.uniform(.0028, .0050), 4, (0, 1, 0)))
    return m


def cable(a, b, sag=.0, r=.009, n=14): t = np.linspace(0, 1, n); P = np.asarray(a) + (np.asarray(b) - a) * t[:, None]; P[:, 2] -= 4 * sag * t * (1 - t); return tube(P, r, 5)
def her(n, g=None, d=.0): _, B = BODY; o = statue.place(statue.slim((B[n][0] - statue.HIP)[None]))[0]; return o if g is None else o + g.normal(0, d, 3)
BODY = figure.body()


def hangers(seed=5):
    """吊着桥的线，全拴在靠里那条边上，不从人前面过。两边两截：直直往上，和墙前那排经线一样；中间那截：一束束牵在她两只手上。返回 {哪截: 网格}。"""
    g = rng(seed); out = {n: M() for n in CUTS}; back = lambda x: put(x, WIDE, .02)
    for n, m in (('右', 9), ('左', 7)):
        for x in np.linspace(*CUTS[n], m + 2)[1:-1] + g.normal(0, .08, m):
            for e in range(int(g.integers(1, 4))): out[n].put(cable(back(x + .05 * e), A(x + g.normal(0, .12), 1.6 + g.normal(0, .3), 23.0), 0, g.uniform(.0035, .0060), 8))
    for i, x in enumerate(np.linspace(*CUTS['中'], 23)[1:-1]):
        w = 'L' if x > -.9 - .9 * (i % 3 - 1) else 'R'
        for e in range(int(g.integers(2, 4))): out['中'].put(cable(back(x + .06 * e + g.normal(0, .02)), her(str(g.choice(['mid2_', 'idx2_', 'rng2_', 'hand_'])) + w, g, .05), g.uniform(.02, .16), g.uniform(.0035, .0060), 22))
    for y in np.linspace(-WIDE, WIDE, 7):                                                                                  # 桥的左头：经线收成几股，斜着拴到左边大拱腿上
        a = put(CUTS['左'][1] - .1, y, -.01); b = A(float(p.jamb(5.7, -1)) - .05, 4.75 + .1 * y, 5.7 + .5 * y); t = np.linspace(0, 1, 16)[:, None]; m = a + (b - a) * t; out['左'].put(tube(m, g.uniform(.008, .013), 5))
    return out


def reeled(seed=6):
    """最后那一幕：中间那截被拽到她脸前。两头各一扇线往上往外散开，从她头发里和肩上牵出来。"""
    g = rng(seed); m = M(); head = her('head') + A(0, .3, 1.0)
    for x in np.linspace(*CUTS['中'], 21):
        for s in (-1, 1):
            a = put(x, s * WIDE, .02) + SHIFT; q = (x - MID[0]) / 3.4
            if abs(q) < .34: m.put(cable(a, her('head', g, .22) + A(1.0 * np.sign(q), .1, .7 + .6 * g.random()), .0, g.uniform(.0035, .0055)))
            else: m.put(cable(a, A(p.BOSS[0] + 7.5 * q + g.normal(0, .2), 21.5 + g.normal(0, .5), 25.5 + 3.2 * (1 - abs(q)) + g.normal(0, .3)), .0, g.uniform(.004, .006)))
    return m


def parts():
    P = {}; H = hangers()
    for i, (n, (a, b)) in enumerate(CUTS.items()):
        r, c = weave(a, b, 31 + 100 * i); lay = Lay(9 + i); r.put(rags(lay, a, b, 51 + i)); Q = {f'线桥_{n}': Part('线桥', [(r, '白线')] + [(m, x) for x, m in c.items()])} | {f'线桥_{n}_须{j}': x for j, x in enumerate(lay.parts('须', '线桥').values())}
        for q in Q.values(): q.move = SHIFT if n == '中' else None                              # 最后一幕要挪多少，出图的时候用
        P.update(Q); P[f'线桥_{n}_吊线'] = Part('线桥', [(H[n], '银线')])
    P['脸前_吊线'] = Part('脸前', [(reeled(), '银线')]); return P


if __name__ == '__main__': print(len(parts()), '件', '桥面', [(x, round(float(level(x)), 2)) for x in (7, 5, 3, 0, -3, -6)], '移动', SHIFT.round(2))
